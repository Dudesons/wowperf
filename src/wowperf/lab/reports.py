# ABOUTME: Lists the public pulls of one boss from its zone's reports, for a boss with no kill
# ABOUTME: board, such as one on the test server. Names no guild, and keeps nothing on disk.

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any, Literal, NamedTuple

from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.pagination import Execute
from wowperf.adapters.wcl.queries import ENCOUNTER_NAME_QUERY, zone_reports_query
from wowperf.lab.ceiling import Client
from wowperf.lab.provision import wait_for_reserve

PAGE = 20
"""How many reports a page asks for: the size the cost below was measured at."""

PAGE_POINTS = 20.0
"""What a page should cost: a point a report with its pulls of the boss nested, 20 points for 20
reports, measured 2026-12-29 (wcl-api skill, "A zone's public reports are listed with their
pulls of one boss")."""

DEFAULT_REPORTS = 5
"""How many reports holding the boss a listing looks for."""

DEFAULT_MOST = 2 * PAGE_POINTS
"""What a listing's pages may cost when nothing says otherwise: two of them."""

SAME_MS = 1000
"""How far apart two loggers may put the length of one pull, or the time between two pulls."""

CLOCK_MS = 60_000
"""How far apart two loggers' clocks may be. The first live listing, 2026-12-29, held one night
under two codes whose every pull started 9.7 s later by one clock than by the other, and
lasted the same to 50 ms."""

Stopped = Literal["found", "no more", "ceiling"]
"""Why a listing read no further page: it had found as many reports as asked for, the zone has
no more, or the next page would have passed the ceiling in points."""


class Boss(NamedTuple):
    """A boss as Warcraft Logs names it, and the zone its reports are listed under."""

    encounter_id: int
    name: str
    zone_id: int
    zone_name: str


class Pull(NamedTuple):
    """One pull of the boss: when it started, by the clock, and what the fight list says of it."""

    fight_id: int
    start_ms: int
    duration_ms: int
    difficulty: int
    size: int
    kill: bool
    percentage: float | None


class ReportPulls(NamedTuple):
    """One public report, by its code alone, and its pulls of the boss."""

    report_code: str
    start_ms: int
    pulls: tuple[Pull, ...]


class Listing(NamedTuple):
    """The reports kept, newest first, and how far the reading went: the pages read, the reports
    they listed, how many of those held a pull of the boss, and how many more were a night
    already found under another code."""

    boss: Boss
    reports: tuple[ReportPulls, ...]
    pages: int
    seen: int
    holding: int
    twice: int
    stopped: Stopped


def read_boss(execute: Execute, encounter_id: int) -> Boss:
    """The boss an encounter id names, and its zone: an id is typed by hand, and a test server's
    boss has one of its own."""
    payload = execute(ENCOUNTER_NAME_QUERY, {"encounterId": encounter_id})
    encounter = (payload.get("worldData") or {}).get("encounter")
    if encounter is None:
        raise WclError(f"Warcraft Logs has no encounter {encounter_id}")
    zone = encounter.get("zone")
    if zone is None:
        raise WclError(f"Warcraft Logs names no zone for encounter {encounter_id}")
    return Boss(int(encounter["id"]), str(encounter["name"]), int(zone["id"]), str(zone["name"]))


def _pulls(row: dict[str, Any]) -> ReportPulls:
    """A row's pulls of the boss, placed on the clock: a fight's times count from its report's
    start."""
    start = int(row["startTime"])
    return ReportPulls(
        str(row["code"]),
        start,
        tuple(
            Pull(
                fight_id=int(fight["id"]),
                start_ms=start + int(fight["startTime"]),
                duration_ms=int(fight["endTime"]) - int(fight["startTime"]),
                difficulty=int(fight["difficulty"]),
                size=int(fight["size"]),
                kill=bool(fight["kill"]),
                percentage=(
                    None if fight.get("fightPercentage") is None
                    else float(fight["fightPercentage"])
                ),
            )
            for fight in row.get("fights") or ()
        ),
    )


def same_night(one: ReportPulls, other: ReportPulls) -> bool:
    """Whether two reports are one night logged twice: as many pulls of the boss, each as long
    in both, and all of them later in one than in the other by the same time, which is what
    the two loggers' clocks differ by."""
    if len(one.pulls) != len(other.pulls):
        return False
    pairs = list(zip(one.pulls, other.pulls, strict=True))
    behind = [mine.start_ms - theirs.start_ms for mine, theirs in pairs]
    return (
        all(abs(mine.duration_ms - theirs.duration_ms) <= SAME_MS for mine, theirs in pairs)
        and all(abs(gap) <= CLOCK_MS for gap in behind)
        and max(behind) - min(behind) <= SAME_MS
    )


def list_reports(
    client: Client,
    boss: Boss,
    *,
    difficulty: int | None,
    count: int,
    most: float,
    reserve: float,
    sleep: Callable[[float], None],
    say: Callable[[str], None],
) -> Listing:
    """Read the zone's public reports page by page until `count` of them hold a pull of the
    boss, the zone has no more, or the next page's estimate would pass `most` points.

    The API states neither a total nor a last page for this list, only whether a page follows,
    and its rows are in no order of date: the newest `count` of what was found are kept. A night
    logged twice (`same_night`) is listed once, under the first code read. The ceiling counts
    the pages at their estimate, `PAGE_POINTS` each, and not the run's readings: a page is
    priced by the next request's answer, too late to stop it. Nothing read is kept on disk.
    """
    query = zone_reports_query(difficulty=difficulty is not None)
    variables: dict[str, Any] = {
        "zoneId": boss.zone_id, "encounterId": boss.encounter_id, "limit": PAGE,
    }
    if difficulty is not None:
        variables["difficulty"] = difficulty
    found: list[ReportPulls] = []
    pages = seen = twice = 0
    while True:
        if (pages + 1) * PAGE_POINTS > most:
            stopped: Stopped = "ceiling"
            break
        wait_for_reserve(client, reserve, sleep, say)
        payload = client.execute(query, {**variables, "page": pages + 1})
        answer = (payload.get("reportData") or {}).get("reports") or {}
        rows = answer.get("data")
        if not isinstance(rows, list):
            raise WclError(
                f"Warcraft Logs answered no list of the reports of zone {boss.zone_id}"
            )
        pages += 1
        seen += len(rows)
        for night in (_pulls(row) for row in rows):
            if not night.pulls:
                continue
            if any(same_night(night, held) for held in found):
                twice += 1
                continue
            found.append(night)
        if len(found) >= count:
            stopped = "found"
            break
        if not answer.get("has_more_pages"):
            stopped = "no more"
            break
    newest = sorted(found, key=lambda night: night.start_ms, reverse=True)[:count]
    return Listing(boss, tuple(newest), pages, seen, len(found), twice, stopped)


def _clock(milliseconds: int) -> datetime:
    return datetime.fromtimestamp(milliseconds / 1000, UTC)


def _length(milliseconds: int) -> str:
    minutes, seconds = divmod(milliseconds // 1000, 60)
    return f"{minutes}:{seconds:02d}"


def _ending(pull: Pull) -> str:
    """A kill, or the share of the fight left when the raid lost."""
    if pull.kill:
        return "kill"
    return "wipe" if pull.percentage is None else f"{pull.percentage:.1f}% left"


def pull_lines(listing: Listing) -> list[str]:
    """One line a pull, in columns: its report's code, its fight, its day by UTC, its
    difficulty, the raid's size, how it ended and how long it lasted."""
    pulls = [(night.report_code, pull) for night in listing.reports for pull in night.pulls]
    if not pulls:
        return []
    fight_width = max(len(str(pull.fight_id)) for _, pull in pulls)
    ending_width = max(len(_ending(pull)) for _, pull in pulls)
    return [
        f"{code}  fight {pull.fight_id:>{fight_width}}  {_clock(pull.start_ms):%Y-%m-%d}  "
        f"difficulty {pull.difficulty}  size {pull.size}  {_ending(pull):<{ending_width}}  "
        f"{_length(pull.duration_ms)}"
        for code, pull in pulls
    ]


def provision_command(listing: Listing) -> str | None:
    """The command that reads the first kill listed as another guild's pull, None with no kill."""
    for night in listing.reports:
        for pull in night.pulls:
            if pull.kill:
                return (
                    f"wowperf lab provision {night.report_code} --fight {pull.fight_id} --others"
                )
    return None


def reading_line(listing: Listing, most: float) -> str:
    """How far the reading went, and why it stopped where it did."""
    pages = listing.pages
    twice = (
        f", {listing.twice} more a night already listed under another code"
        if listing.twice else ""
    )
    line = (
        f"{pages} page{'' if pages == 1 else 's'} read: {listing.seen} reports, "
        f"{listing.holding} with a pull of the boss{twice}."
    )
    if listing.stopped == "no more":
        return f"{line} The zone has no more."
    if listing.stopped == "ceiling":
        return f"{line} The next page would pass --max-points {most:g}; the zone has more."
    return line


def listing_json(listing: Listing) -> dict[str, Any]:
    """The listing for a script: the same pulls, their times in ISO 8601 by UTC."""
    boss = listing.boss
    return {
        "boss": {"id": boss.encounter_id, "name": boss.name},
        "zone": {"id": boss.zone_id, "name": boss.zone_name},
        "reports": [
            {
                "code": night.report_code,
                "start": _clock(night.start_ms).isoformat(),
                "pulls": [
                    {
                        "fight": pull.fight_id,
                        "start": _clock(pull.start_ms).isoformat(),
                        "seconds": pull.duration_ms / 1000,
                        "difficulty": pull.difficulty,
                        "size": pull.size,
                        "kill": pull.kill,
                        "percentage": pull.percentage,
                    }
                    for pull in night.pulls
                ],
            }
            for night in listing.reports
        ],
        "pages": listing.pages,
        "seen": listing.seen,
        "holding": listing.holding,
        "logged_twice": listing.twice,
        "stopped": listing.stopped,
        "command": provision_command(listing),
    }


def boss_line(boss: Boss) -> str:
    """The boss and its zone, said first: the id was typed by hand."""
    return (
        f"{boss.name} (encounter {boss.encounter_id}), {boss.zone_name} (zone {boss.zone_id})"
    )


def asking_json(boss: Boss, count: int, most: float) -> dict[str, Any]:
    """What a listing would read at most and what a page of it should cost, reading none."""
    return {
        "boss": {"id": boss.encounter_id, "name": boss.name},
        "zone": {"id": boss.zone_id, "name": boss.zone_name},
        "page": {"reports": PAGE, "estimated_points": PAGE_POINTS},
        "count": count,
        "max_points": most,
        "pages_at_most": int(most // PAGE_POINTS),
    }


def asking_line(count: int, most: float) -> str:
    """The same, as a sentence."""
    pages = int(most // PAGE_POINTS)
    read = "page at most is" if pages == 1 else "pages at most are"
    hold = "report holds" if count == 1 else "reports hold"
    return (
        f"A page lists {PAGE} public reports of the zone with their pulls of the boss and "
        f"should cost about {PAGE_POINTS:g} points, a point a report. Under --max-points "
        f"{most:g}, {pages} {read} read, until {count} {hold} the boss."
    )

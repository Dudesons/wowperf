# ABOUTME: One of our nights a page asks for and no base holds, read from its report's fight list.
# ABOUTME: Refuses what would be paid for in vain; the command then fetches it as `provision` does.

from collections.abc import Callable, Mapping
from contextlib import closing
from pathlib import Path
from typing import Any, NamedTuple

import duckdb

from wowperf.adapters.wcl.ingest import IngestError, boss_fights
from wowperf.adapters.wcl.repository import read_report
from wowperf.lab.ceiling import OUR_PULL_POINTS
from wowperf.lab.night import BossPulls, choose_boss
from wowperf.lab.night_measures import nights_at, up_to
from wowperf.lab.nights import NightFacts
from wowperf.lab.plan_rows import read_difficulties
from wowperf.lab.player_rows import Raider
from wowperf.lab.provision import pull_here
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import open_reading
from wowperf.storage.budget import Client, fetching
from wowperf.storage.database import Connection
from wowperf.storage.opening import StoreError


class Known(NamedTuple):
    """What the bases say of a report and of us: the side it is held on, None where it is not, the
    names of our raiders, our nights by boss and difficulty, and by boss the difficulty of each."""

    side: str | None
    raiders: frozenset[str]
    nights: Mapping[tuple[int, int], tuple[NightFacts, ...]]
    difficulties: Mapping[int, Mapping[str, int]]

    def nights_with(
        self, encounter_id: int, difficulty: int, own: NightFacts
    ) -> tuple[NightFacts, ...]:
        """Our nights at the boss and difficulty up to `own`, which no base holds."""
        held = self.nights.get((encounter_id, difficulty), ())
        return up_to((*held, own), own.report_code)

    def difficulties_with(
        self, encounter_id: int, difficulty: int, own: NightFacts
    ) -> Mapping[str, int]:
        """The difficulty of each of our nights at the boss, `own`'s among them."""
        return {**self.difficulties.get(encounter_id, {}), own.report_code: difficulty}


NOTHING_KNOWN = Known(None, frozenset(), {}, {})


class Wanted(NamedTuple):
    """The night a page is drawn for: its report, the boss and the raider where they are named, and
    what the page itself would refuse, given the boss, the difficulty, the night and what is
    known."""

    report_code: str
    boss: int | None
    raider: str | None = None
    refuse: Callable[[int, int, NightFacts, Known], object] = (
        lambda boss, difficulty, night, known: None
    )


class Missing(NamedTuple):
    """The night as its fight list gives it: its boss pulls, those the raw store holds already, and
    what the others should cost."""

    pulls: int
    here: int
    points: float


def read_known(con: Connection, report_code: str) -> Known:
    """The side a report is held on, and, where it is held on none, what is known of us: a page of
    a night that is held asks nothing more."""
    side = con.execute(
        "SELECT min(side) FILTER (side = 'ours'), min(side) FROM fights WHERE report_code = ?",
        [report_code],
    ).fetchone()
    if side is not None and side[1] is not None:
        return Known(side[0] or side[1], frozenset(), {}, {})
    names = con.execute(
        "SELECT DISTINCT p.name FROM players p JOIN fights f "
        "ON f.report_code = p.report_code AND f.fight_id = p.fight_id WHERE f.side = 'ours'"
    ).fetchall()
    at = con.execute(
        "SELECT DISTINCT encounter_id, difficulty FROM fights WHERE side = 'ours'"
    ).fetchall()
    return Known(
        None,
        frozenset(str(name) for (name,) in names),
        {(boss, difficulty): nights_at(con, boss, difficulty) for boss, difficulty in at},
        {boss: read_difficulties(con, boss) for boss in {boss for boss, _ in at}},
    )


def known_here(database: Path, report_code: str) -> Known:
    """`read_known` of the local base, nothing where there is none. A damaged one is said as the
    other readers of that file say it."""
    if not database.is_file():
        return NOTHING_KNOWN
    with closing(open_reading(database)) as con:
        try:
            return read_known(con, report_code)
        except duckdb.Error as error:
            raise StoreError(f"Reading {database} failed: {error}") from error


def read_missing(client: Client, store: RawStore, wanted: Wanted, known: Known) -> Missing:
    """Read the report's fight list, the one request this makes, and refuse the night where its page
    could not be drawn or where nobody in it is known to be ours."""
    code = wanted.report_code
    report = read_report(fetching(client), code)
    fights = boss_fights(report["fights"])
    if not fights:
        raise ValueError(f"Report {code} holds no boss fight")
    # Any pull of the report without one would stop the fetch partway, after others were paid for.
    for fight in fights:
        if fight.get("difficulty") is None:
            raise IngestError(f"Fight {fight.get('id')} is a boss fight but carries no difficulty")
    # A raider's page is drawn at their latest pull where no boss is named, whatever the bosses.
    chosen = (
        None if wanted.raider is not None and wanted.boss is None
        else choose_boss(code, _bosses(fights), wanted.boss)
    )
    pulls = (
        fights if chosen is None
        else [fight for fight in fights if fight["encounterID"] == chosen.encounter_id]
    )
    names = {
        int(actor["id"]): Raider(str(actor["name"]), actor.get("server"))
        for actor in report["masterData"]["actors"]
    }

    def raiders(of: list[dict[str, Any]]) -> list[Raider]:
        seats = sorted({int(seat) for fight in of for seat in fight.get("friendlyPlayers") or ()})
        return [names[seat] for seat in seats if seat in names]

    # Before the raider, so that the refusal of a name lists no stranger.
    if known.raiders and not any(raider.name in known.raiders for raider in raiders(fights)):
        raise ValueError(
            f"None of the players of {code} is in a night of ours held here, so it is not read as "
            f"one: `wowperf lab provision {code}` reads it if it is"
        )
    if wanted.raider is not None:
        there = raiders(pulls)
        if not any(raider.is_called(wanted.raider) for raider in there):
            listing = ", ".join(sorted(raider.label for raider in there))
            at = "" if chosen is None else f" at {chosen.boss_name}"
            raise ValueError(
                f"Nobody in {code}{at} is named {wanted.raider}; it holds: {listing}"
            )
    if chosen is not None:
        first = min(pulls, key=lambda fight: float(fight["startTime"]))
        start = report.get("startTime")
        wanted.refuse(
            chosen.encounter_id, int(first["difficulty"]),
            NightFacts(report_code=code, report_start_ms=None if start is None else int(start)),
            known,
        )
    lacking = [fight for fight in fights if not pull_here(store, "ours", code, fight)]
    return Missing(len(fights), len(fights) - len(lacking), len(lacking) * OUR_PULL_POINTS)


def _bosses(fights: list[dict[str, Any]]) -> tuple[BossPulls, ...]:
    """The bosses of a fight list, as `bosses_in` lists those of a report held here."""
    names: dict[int, list[str]] = {}
    for fight in fights:
        names.setdefault(int(fight["encounterID"]), []).append(str(fight["name"]))
    return tuple(BossPulls(boss, called[0], len(called)) for boss, called in names.items())

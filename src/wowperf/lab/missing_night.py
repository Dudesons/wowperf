# ABOUTME: One of our nights a page asks for and no base holds, read from its report's fight list.
# ABOUTME: Refuses what would be paid for in vain; the command then fetches it as `provision` does.

from collections.abc import Callable
from datetime import date
from typing import Any, NamedTuple

from wowperf.adapters.wcl.ingest import boss_fights
from wowperf.adapters.wcl.repository import read_report
from wowperf.lab.ceiling import OUR_PULL_POINTS, Client
from wowperf.lab.database import Connection
from wowperf.lab.night import BossPulls, choose_boss
from wowperf.lab.nights import day_of
from wowperf.lab.player_rows import Raider
from wowperf.lab.provision import fetching, pull_here
from wowperf.lab.raw_store import RawStore


class Wanted(NamedTuple):
    """The night a page is drawn for: its report, the boss and the raider where they are named, and
    what the page itself would refuse, given the boss, the difficulty and the night's day."""

    report_code: str
    boss: int | None
    raider: str | None = None
    refuse: Callable[[int, int, date | None], object] = lambda boss, difficulty, day: None


class Known(NamedTuple):
    """What the bases say of a report and of us: the side it is held on, None where it is not, and
    the names of our raiders."""

    side: str | None
    raiders: frozenset[str]


NOTHING_KNOWN = Known(None, frozenset())


class Missing(NamedTuple):
    """The night as its fight list gives it: its boss pulls, those the raw store holds already, and
    what the others should cost."""

    pulls: int
    here: int
    points: float


def read_known(con: Connection, report_code: str) -> Known:
    side = con.execute(
        "SELECT min(side) FILTER (side = 'ours'), min(side) FROM fights WHERE report_code = ?",
        [report_code],
    ).fetchone()
    names = con.execute(
        "SELECT DISTINCT p.name FROM players p JOIN fights f "
        "ON f.report_code = p.report_code AND f.fight_id = p.fight_id WHERE f.side = 'ours'"
    ).fetchall()
    return Known(
        None if side is None else side[0] or side[1], frozenset(str(name) for (name,) in names)
    )


def read_missing(client: Client, store: RawStore, wanted: Wanted, known: Known) -> Missing:
    """Read the report's fight list, the one request this makes, and refuse the night where its page
    could not be drawn or where nobody in it is known to be ours."""
    code = wanted.report_code
    report = read_report(fetching(client), code)
    fights = boss_fights(report["fights"])
    if not fights:
        raise ValueError(f"Report {code} holds no boss fight")
    chosen = choose_boss(code, _bosses(fights), wanted.boss)
    pulls = [fight for fight in fights if fight["encounterID"] == chosen.encounter_id]
    names = {
        int(actor["id"]): Raider(str(actor["name"]), actor.get("server"))
        for actor in report["masterData"]["actors"]
    }

    def raiders(of: list[dict[str, Any]]) -> list[Raider]:
        seats = sorted({int(seat) for fight in of for seat in fight.get("friendlyPlayers") or ()})
        return [names[seat] for seat in seats if seat in names]

    if wanted.raider is not None:
        there = raiders(pulls)
        if not any(raider.is_called(wanted.raider) for raider in there):
            listing = ", ".join(sorted(raider.label for raider in there))
            raise ValueError(
                f"Nobody in {code} at {chosen.boss_name} is named {wanted.raider}; it holds: "
                f"{listing}"
            )
    if known.raiders and not any(raider.name in known.raiders for raider in raiders(fights)):
        raise ValueError(
            f"None of the players of {code} is in a night of ours held here, so it is not read as "
            f"one: `wowperf lab provision {code}` reads it if it is"
        )
    first = min(pulls, key=lambda fight: float(fight["startTime"]))
    wanted.refuse(chosen.encounter_id, int(first["difficulty"]), day_of(report.get("startTime")))
    lacking = [fight for fight in fights if not pull_here(store, "ours", code, fight)]
    return Missing(len(fights), len(fights) - len(lacking), len(lacking) * OUR_PULL_POINTS)


def _bosses(fights: list[dict[str, Any]]) -> tuple[BossPulls, ...]:
    """The bosses of a fight list, as `bosses_in` lists those of a report held here."""
    names: dict[int, list[str]] = {}
    for fight in fights:
        names.setdefault(int(fight["encounterID"]), []).append(str(fight["name"]))
    return tuple(BossPulls(boss, called[0], len(called)) for boss, called in names.items())

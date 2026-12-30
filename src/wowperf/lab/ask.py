# ABOUTME: Says what a draw of reference kills, or a report's pulls, would add and cost, fetching
# ABOUTME: none. Another repository shows the answer; the owner alone runs the command in it.

import math
import shlex
from collections.abc import Sequence
from pathlib import Path
from statistics import median
from typing import Any

from wowperf.adapters.wcl.ingest import boss_fights, select_raid_fight
from wowperf.adapters.wcl.repository import read_report
from wowperf.lab.ceiling import OUR_PULL_POINTS, POINTS_A_MINUTE, POINTS_FOR_DETAILS, estimate
from wowperf.lab.character_kills import held_kills
from wowperf.lab.comparable import ReferencePull
from wowperf.lab.level import OTHERS, asked_difficulty, read_choice, starting_point
from wowperf.lab.provision import pull_estimate, pull_here
from wowperf.lab.raw_store import RawStore, Side
from wowperf.storage.budget import DEFAULT_RESERVE, IN_HAND, Client, fetching
from wowperf.storage.database import Connection

FOR_THE_BOARD = 45
"""Points left for reading the kill board, on top of the kills: 12 were spent on Kith'ix's, and
two full brackets of Ula'tek's cost 20.20 and 16.15 (design
`2026-12-29-lab-strat-queries-design.md` section 4)."""

AT_LEAST = (
    "The board is not read, so which kills are missing is not known. Reading it costs 12 to 40 "
    "points more than the estimate."
)
CHOOSE = " Put how many points it may spend in place of <points>."
ALL_HERE = "The board is not read: a draw would add the kills it now shows nearer than these."
UNDETAILED = (
    " {} of the kills held lack their players' talents and stats, which a draw asks for alone; "
    "the estimate counts them."
)
NO_LENGTH = "No kill of this boss is held to tell how long one lasts, so the cost is not known."
OF_A_CHARACTER = (
    "What Warcraft Logs ranks for this character is not read, so how many kills are missing and "
    "their cost are not known. The command says both before it fetches a kill. Put the address "
    "of the character's page in place of <url>."
)


def _boss_name(con: Connection, encounter_id: int) -> str | None:
    """The boss's name as the pulls held of it say it, None where none is held."""
    row = con.execute(
        "SELECT max(boss_name) FROM fights WHERE encounter_id = ?", [encounter_id]
    ).fetchone()
    return None if row is None or row[0] is None else str(row[0])


def _median_length(con: Connection, encounter_id: int, difficulty: int) -> float | None:
    """How long the kills held of other guilds last there, in the middle, None with none held."""
    lengths = con.execute(
        f"SELECT end_ms - start_ms FROM fights WHERE {OTHERS} AND kill",
        [encounter_id, difficulty],
    ).fetchall()
    return median(length for (length,) in lengths) if lengths else None


def _undetailed(con: Connection, kills: Sequence[ReferencePull]) -> int:
    """How many of these kills were loaded without their players' details."""
    read = set(con.execute("SELECT report_code, fight_id FROM detail_pulls").fetchall())
    return sum((kill.report_code, kill.fight_id) not in read for kill in kills)


def _command(
    encounter_id: int,
    difficulty: int,
    options: list[str],
    most: float | None,
    reserve: float,
    data_dir: Path,
) -> str:
    """The command that fetches, whole: it is read far from the folder it is about. It always
    has a ceiling, left for its reader to write where the cost is not known."""
    parts = ["wowperf", "lab", "references", str(encounter_id), "--difficulty", str(difficulty)]
    parts += options
    parts += ["--max-points", "<points>" if most is None else f"{most:g}"]
    if reserve != DEFAULT_RESERVE:
        parts += ["--reserve", f"{reserve:g}"]
    return shlex.join([*parts, "--data-dir", data_dir.resolve().as_posix()])


def ask_for_kills(
    con: Connection,
    encounter_id: int,
    difficulty: int | None,
    item_level: float | None,
    count: int,
    most: float | None,
    reserve: float,
    data_dir: Path,
) -> dict[str, Any]:
    """How many of the `count` kills nearest our point are held, and what the others should cost,
    by the length of those held, with the players' details those held lack. The command's ceiling
    is `most`, or one that fits them all."""
    point = starting_point(con, encounter_id, difficulty, item_level)
    nearest = read_choice(con, point, count).nearest
    held, undetailed = len(nearest), _undetailed(con, nearest)
    missing = count - held
    length = _median_length(con, encounter_id, point.difficulty)
    points = (
        None if length is None
        else missing * estimate(length) + undetailed * POINTS_FOR_DETAILS
    )
    if most is None and points is not None:
        most = math.ceil((points + FOR_THE_BOARD + IN_HAND) / 10) * 10
    note = ALL_HERE
    if missing:
        note = AT_LEAST if points is not None else f"{AT_LEAST} {NO_LENGTH}"
        if most is None:
            note += CHOOSE
    if undetailed:
        note += UNDETAILED.format(undetailed)
    options = ["--count", str(count)]
    if item_level is not None:
        options += ["--item-level", f"{item_level:g}"]
    return {
        "boss": {"id": encounter_id, "name": _boss_name(con, encounter_id)},
        "difficulty": point.difficulty,
        "asked": count,
        "held": held,
        "missing": missing,
        "without_details": undetailed,
        "estimated_points": None if points is None else math.ceil(points),
        "note": note,
        "command": (
            _command(encounter_id, point.difficulty, options, most, reserve, data_dir)
            if missing or undetailed
            else None
        ),
    }


def ask_for_character(
    con: Connection,
    encounter_id: int,
    difficulty: int | None,
    name: str,
    most: float | None,
    reserve: float,
    data_dir: Path,
) -> dict[str, Any]:
    """How many kills of other guilds a character is in are held. Neither their name nor their
    page's address is in the answer, since it may be kept where the lab's rules do not reach."""
    level = asked_difficulty(con, encounter_id, difficulty)
    held = [
        kill for kill in held_kills(con, encounter_id, level, name) if kill.side == "others"
    ]
    return {
        "boss": {"id": encounter_id, "name": _boss_name(con, encounter_id)},
        "difficulty": level,
        "asked": None,
        "held": len(held),
        "missing": None,
        "estimated_points": None,
        "note": OF_A_CHARACTER + (CHOOSE if most is None else ""),
        "command": _command(
            encounter_id, level, ["--character", "<url>"], most, reserve, data_dir
        ),
    }


FOR_THE_REPORT = 4.0
"""Points left for a report's own lists, on top of its pulls: its fights for 2.01, its abilities
and its actors for 1.00 each (wcl-api skill, `references/cost.md`)."""

HELD_ASK_LITTLE = " A pull already here is asked only for what it lacks, which is not counted."
RATES: dict[Side, str] = {
    "ours": (
        f"A pull of ours is counted at {OUR_PULL_POINTS:g} points whatever its length, a sum of "
        "what its streams were measured at: one with many deaths costs more, a short one less."
    ),
    "others": (
        f"Another guild's pull is counted at {POINTS_A_MINUTE:g} points a minute of fight and "
        f"{POINTS_FOR_DETAILS:g} for its players' details."
    ),
}
"""What a pull is estimated at, by the side it is fetched for."""


def ask_for_pulls(
    client: Client,
    store: RawStore,
    report_code: str,
    fight_ids: Sequence[int],
    side: Side,
    most: float | None,
    reserve: float,
    data_dir: Path,
) -> dict[str, Any]:
    """How many of a report's boss pulls, or of those named, the raw store holds, and what the
    others should cost to fetch whole. The report's fight list is read for it, and kept nowhere:
    the one request this makes. The command's ceiling is `most`, or one that fits them all."""
    fights = read_report(fetching(client), report_code)["fights"]
    asked = tuple(dict.fromkeys(fight_ids)) or tuple(
        int(fight["id"]) for fight in boss_fights(fights)
    )
    if not asked:
        raise ValueError(f"Report {report_code} holds no boss fight")
    missing = [
        fight for fight in (select_raid_fight(fights, fight_id) for fight_id in asked)
        if not pull_here(store, side, report_code, fight)
    ]
    points = sum(pull_estimate(side, fight) for fight in missing)
    if most is None:
        most = math.ceil((points + FOR_THE_REPORT + IN_HAND) / 10) * 10
    parts = ["wowperf", "lab", "provision", report_code]
    for fight in missing:
        parts += ["--fight", str(fight["id"])]
    if side == "others":
        parts.append("--others")
    parts += ["--max-points", f"{most:g}"]
    if reserve != DEFAULT_RESERVE:
        parts += ["--reserve", f"{reserve:g}"]
    return {
        "report": report_code,
        "side": side,
        "asked": len(asked),
        "held": len(asked) - len(missing),
        "missing": len(missing),
        "fights": [int(fight["id"]) for fight in missing],
        "estimated_points": math.ceil(points),
        "note": RATES[side] + (HELD_ASK_LITTLE if len(missing) < len(asked) else ""),
        "command": (
            shlex.join([*parts, "--data-dir", data_dir.resolve().as_posix()]) if missing else None
        ),
    }

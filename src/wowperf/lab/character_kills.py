# ABOUTME: Loads the kills of one boss Warcraft Logs ranks for a character, as other guilds' kills.
# ABOUTME: They are kept apart, so no comparison reads them; one logged twice is loaded once.

import unicodedata
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

from wowperf.adapters.wcl.character_runs import (
    RankedRaidKill,
    RankedRaidKills,
    build_ranked_raid_kills,
)
from wowperf.adapters.wcl.queries import CHARACTER_KILLS_QUERY
from wowperf.lab.judge import load_catalogue
from wowperf.lab.level import our_reports
from wowperf.lab.raw_store import RawStore, Side
from wowperf.lab.references import (
    KillsOutcome,
    cost_line,
    count_undetailed,
    details_line,
    fetch_kills,
    kill_here,
    open_ours,
)
from wowperf.storage.budget import Client
from wowperf.storage.database import Connection
from wowperf.urls import CharacterRef

SAME_KILL_MS = 10_000
"""Two logs of one kill start this close by the clock, at most. Measured 2026-12-29 on one kill in
two logs: 0.4 s apart. Nobody ends a kill and starts another of the same boss in ten seconds."""

SAME_LENGTH_MS = 200
"""Two logs of one kill last this close, at most, whatever their clocks say: a logger's computer can
be wrong about the time. Measured 2026-12-29 on two kills, each in two logs: about 100 and 17 ms
apart, the second with 27 minutes between the two clocks. Of the 5,671 pairs of 107 Mythic Ula'tek
kills, 176 are this close, so the length alone does not say it."""

WRONG_CLOCK_MS = 12 * 60 * 60 * 1000
"""How far apart two clocks may be for a kill's length to be trusted over them: half a day. No
measurement sets it; it leaves a character's kills of two evenings apart."""


class Held(NamedTuple):
    """A kill the lab holds that a character is in, by its start on the clock and its length."""

    report_code: str
    fight_id: int
    side: Side
    start_time_ms: int
    duration_ms: int


def _same_name(name: str) -> str:
    """One spelling of a character's name: its page's address may write it in lower case."""
    return unicodedata.normalize("NFC", name).casefold()


def held_kills(
    con: Connection, encounter_id: int, difficulty: int, name: str
) -> tuple[Held, ...]:
    """Every kill held of the boss at the difficulty, on either side, with a player of this name.
    The realm is not read: a namesake would also have to be in a kill of the same boss that passes
    for theirs (`_same_kill`) to be taken for them."""
    rows = con.execute(
        "SELECT report_code, fight_id, side, report_start_ms + start_ms, end_ms - start_ms, name "
        "FROM fights JOIN players USING (report_code, fight_id) "
        "WHERE kill AND encounter_id = ? AND difficulty = ? AND report_start_ms IS NOT NULL",
        [encounter_id, difficulty],
    ).fetchall()
    return tuple(
        Held(str(code), int(fight_id), side, int(start), int(length))
        for code, fight_id, side, start, length, player in rows
        if _same_name(player) == _same_name(name)
    )


class LoggedKill(NamedTuple):
    """A ranked kill whose log is public, so that it can be fetched."""

    start_time_ms: int
    duration_ms: int
    report_code: str
    fight_id: int


class FoundKills(NamedTuple):
    """A character's ranked kills: those to load, newest first, and how many were set aside, as
    without a public log, as ours, as held under another report, and as ranked twice."""

    kills: tuple[LoggedKill, ...]
    unlogged: int
    ours: int
    elsewhere: int
    twice: int


def _same_kill(kill: RankedRaidKill, other: Held | LoggedKill) -> bool:
    """Whether two logs with one character in both are of one kill: they start together, or last as
    long as each other within half a day, one of the clocks being wrong."""
    apart = abs(kill.start_time_ms - other.start_time_ms)
    longer = abs(kill.duration_ms - other.duration_ms)
    return apart <= SAME_KILL_MS or (apart <= WRONG_CLOCK_MS and longer <= SAME_LENGTH_MS)


def sort_kills(
    ranked: RankedRaidKills, held: tuple[Held, ...], ours: frozenset[str]
) -> FoundKills:
    """Which of a character's ranked kills to load (design
    `2026-12-29-lab-strat-queries-design.md` section 4). The character is in every kill of both
    lists, and in one place at a time, so two of them at one moment are one kill (`_same_kill`)."""
    kept: list[LoggedKill] = []
    unlogged = of_ours = elsewhere = twice = 0
    here = {(kill.report_code, kill.fight_id) for kill in held if kill.side == "others"}
    for kill in sorted(ranked.kills, key=lambda kill: -kill.start_time_ms):
        near = [one.side for one in held if _same_kill(kill, one)]
        if kill.report_code is None or kill.fight_id is None:
            unlogged += 1
        elif kill.report_code in ours or "ours" in near:
            of_ours += 1
        elif near and (kill.report_code, kill.fight_id) not in here:
            elsewhere += 1
        elif any(_same_kill(kill, one) for one in kept):
            twice += 1
        else:
            kept.append(
                LoggedKill(
                    kill.start_time_ms, kill.duration_ms, kill.report_code, kill.fight_id
                )
            )
    return FoundKills(tuple(kept), unlogged, of_ours, elsewhere, twice)


class CharacterOutcome(NamedTuple):
    """What a character's ranking came to, and what became of the kills to load."""

    boss: str
    found: FoundKills
    kills: KillsOutcome


def _before_fetching(
    ranked: RankedRaidKills, difficulty: int, found: FoundKills, whole: list[LoggedKill],
    undetailed: int,
) -> list[str]:
    """What is said once the ranking is read, before a kill is fetched. It names nobody."""
    listed, asked = len(ranked.kills), len(found.kills)
    lines = [
        f"{ranked.boss}, difficulty {difficulty}: {listed} kill{'' if listed == 1 else 's'} "
        "ranked for this character, whatever the patch."
    ]
    if ranked.counted is not None and ranked.counted != listed:
        lines.append(f"The ranking counts {ranked.counted} kills and lists {listed}.")
    lines.append(
        f"{asked} kill{'' if asked == 1 else 's'} to load: {asked - len(whole)} already here, "
        f"{len(whole)} to fetch whole."
    )
    if whole:
        lines.append(cost_line(whole))
    if undetailed:
        lines.append(details_line(undetailed))
    return lines


def fetch_character(
    client: Client,
    store: RawStore,
    database: Path,
    character: CharacterRef,
    encounter_id: int,
    difficulty: int,
    *,
    reserve: float,
    sleep: Callable[[float], None],
    say: Callable[[str], None],
    now: Callable[[], datetime],
) -> CharacterOutcome:
    """Load every kill of the boss ranked for the character at the difficulty, whatever its raid
    size and patch, as another guild's (`fetch_kills`).

    They are kept apart from what our nights are read against, whatever the stored board pages
    name; one a draw chose, or comes to choose, is read there as any other. The ranking is not
    kept: it names guilds, and costs one point to ask again.
    """
    load_catalogue()
    payload = client.execute(
        CHARACTER_KILLS_QUERY,
        {
            "name": character.name,
            "serverSlug": character.realm,
            "serverRegion": character.region,
            "encounterId": encounter_id,
            "difficulty": difficulty,
        },
    )
    ranked = build_ranked_raid_kills(payload, encounter_id)
    if not ranked.kills:
        raise ValueError(
            f"Warcraft Logs ranks no kill of {ranked.boss} at difficulty {difficulty} for this "
            "character"
        )
    con = open_ours(database)
    try:
        held = held_kills(con, encounter_id, difficulty, character.name)
        ours = our_reports(con)
    finally:
        con.close()
    found = sort_kills(ranked, held, ours)
    whole = [kill for kill in found.kills if not kill_here(store, kill)]
    undetailed = count_undetailed(store, found.kills)
    for line in _before_fetching(ranked, difficulty, found, whole, undetailed):
        say(line)
    kills = fetch_kills(
        client, store, database, found.kills, drawn=False, reserve=reserve, sleep=sleep, say=say,
        now=now,
    )
    return CharacterOutcome(ranked.boss, found, kills)

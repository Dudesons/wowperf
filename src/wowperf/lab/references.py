# ABOUTME: Draws the kills of other guilds nearest our latest night at a boss, and fetches them.
# ABOUTME: Our point comes from the database, the board from the API; the choice reads the view.

from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

import httpx

from wowperf.adapters.wcl.client import RateLimitExceeded, WclClient
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.ingest import IngestError
from wowperf.lab.board import BoardDraw, draw_board
from wowperf.lab.boss import choose_difficulty
from wowperf.lab.comparable import (
    DEFAULT_COUNT,
    OurPoint,
    OurPull,
    ReferenceChoice,
    ReferencePull,
    choose,
    our_point,
)
from wowperf.lab.night import records
from wowperf.lab.provision import DEFAULT_RESERVE, provision_report
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import Connection, connect, load_into


def our_point_in(
    database: Path, encounter_id: int, difficulty: int | None
) -> tuple[OurPoint, frozenset[str]]:
    """Our latest night at the boss, by its report's start, at the difficulty named or at
    that of our latest pull of the boss; and every report of ours, none of which may be
    drawn as another guild's kill (design `2026-12-21-lab-references-design.md` section 4)."""
    if not database.exists():
        raise ValueError(
            f"There is no lab database at {database}; fetch a night of ours with "
            "`wowperf lab provision <report>` first"
        )
    con = connect(database)
    try:
        try:
            choice = choose_difficulty(con, encounter_id, difficulty)
        except ValueError as error:
            raise ValueError(
                f"{error}. `wowperf lab references` draws kills against our latest night at "
                "the boss, fetched with `wowperf lab provision <report>`"
            ) from error
        [(report_code,)] = con.execute(
            "SELECT report_code FROM fights "
            "WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? "
            "GROUP BY report_code "
            "ORDER BY max(coalesce(report_start_ms, 0)) DESC, report_code DESC LIMIT 1",
            [encounter_id, choice.difficulty],
        ).fetchall()
        pulls = con.execute(
            "SELECT f.size, i.item_level FROM fights f "
            "LEFT JOIN pull_item_levels i "
            "ON i.report_code = f.report_code AND i.fight_id = f.fight_id "
            "WHERE f.side = 'ours' AND f.report_code = ? AND f.encounter_id = ? "
            "AND f.difficulty = ? ORDER BY f.fight_id",
            [report_code, encounter_id, choice.difficulty],
        ).fetchall()
        ours = frozenset(
            str(code)
            for (code,) in con.execute(
                "SELECT DISTINCT report_code FROM fights WHERE side = 'ours'"
            ).fetchall()
        )
    finally:
        con.close()
    point = our_point(
        encounter_id,
        choice.difficulty,
        str(report_code),
        [OurPull(int(size), level) for size, level in pulls],
    )
    return point, ours


class Refused(NamedTuple):
    """A drawn kill that could not be fetched, and why."""

    report_code: str
    fight_id: int
    reason: str


class ReferencesOutcome(NamedTuple):
    """What a draw read, and what became of the kills it chose: fetched now, already in the
    raw store, or refused."""

    point: OurPoint
    draw: BoardDraw
    fetched: int
    already: int
    refused: tuple[Refused, ...]


def draw_references(
    client: WclClient,
    store: RawStore,
    database: Path,
    point: OurPoint,
    ours: frozenset[str],
    count: int = DEFAULT_COUNT,
    *,
    reserve: float = DEFAULT_RESERVE,
    sleep: Callable[[float], None],
    say: Callable[[str], None],
    now: Callable[[], datetime],
) -> ReferencesOutcome:
    """Draw the `count` kills nearest our point from the board, fetch each into the raw store
    as another guild's, and load it.

    A kill already on disk costs nothing. The reserve is read before each kill, and a kill
    refused for quota waits for the reset once, as `lab provision` does; refused again, the
    draw stops, and every kill loaded before it stays. A kill whose report cannot be read, a
    private one, one the API answers with an error, or one whose request fails over HTTP, is
    refused and counted, never replaced by the next candidate; only a spent quota stops the
    draw. A kill the loader names incomplete is said, with its reason, and left out of the
    choice.
    """
    draw = draw_board(client.execute, store, point, ours, count, now)
    fetched = 0
    already = 0
    refused: list[Refused] = []
    for kill in draw.chosen:
        try:
            outcome = provision_report(
                client,
                store,
                kill.report_code,
                fight_ids=(kill.fight_id,),
                side="others",
                reserve=reserve,
                sleep=sleep,
                say=say,
                now=now,
            )
        except RateLimitExceeded:
            raise
        except (IngestError, WclError, httpx.HTTPError) as error:
            refused.append(Refused(kill.report_code, kill.fight_id, str(error)))
            continue
        summary = load_into(database, store, "others", kill.report_code)
        for fight_id, reason in summary.incomplete:
            say(
                f"Kill {kill.report_code} fight {fight_id} was loaded incomplete and is "
                f"left out of the choice: {reason}"
            )
        if outcome.fetched:
            fetched += 1
        else:
            already += 1
    return ReferencesOutcome(point, draw, fetched, already, tuple(refused))


def read_choice(con: Connection, point: OurPoint, count: int = DEFAULT_COUNT) -> ReferenceChoice:
    """The kills our point is read against, chosen from every loaded reference kill."""
    kills = [
        ReferencePull(**row)
        for row in records(
            con,
            "SELECT report_code, fight_id, encounter_id, difficulty, size, wcl_partition, "
            "guild_id, kill_start_ms, duration_ms, item_level, first_drawn_at "
            "FROM reference_pulls",
            (),
        )
    ]
    return choose(kills, point, count)

# ABOUTME: Draws the kills of other guilds nearest our latest night at a boss, and fetches them.
# ABOUTME: Our point comes from the database through `lab/level.py`, the board from the API.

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
from wowperf.lab.comparable import DEFAULT_COUNT, OurPoint, our_point
from wowperf.lab.judge import load_catalogue
from wowperf.lab.level import our_pulls_at, our_reports
from wowperf.lab.provision import DEFAULT_RESERVE, provision_report
from wowperf.lab.raw_store import MalformedAnswer, RawStore
from wowperf.lab.store import LoadSummary, load_into, open_base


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
    con = open_base(database)
    try:
        try:
            choice = choose_difficulty(con, encounter_id, difficulty)
        except ValueError as error:
            raise ValueError(
                f"{error}. `wowperf lab references` draws kills against our latest night at "
                "the boss, fetched with `wowperf lab provision <report>`"
            ) from error
        report_code, pulls = our_pulls_at(con, encounter_id, choice.difficulty)
        ours = our_reports(con)
    finally:
        con.close()
    return our_point(encounter_id, choice.difficulty, report_code, pulls), ours


class Refused(NamedTuple):
    """A drawn kill that could not be fetched, and why."""

    report_code: str
    fight_id: int
    reason: str


class ReferencesOutcome(NamedTuple):
    """What a draw read, and what became of the kills it chose: fetched now, already in the
    raw store, or refused. `without_upkeep` counts the kills loaded without their buffs and
    their debuffs on enemies, and `without_enemy_places` those loaded without the places of
    their enemies' casters: a chosen kill's report is loaded whole, and may hold another kill
    that no draw has fetched those streams of."""

    point: OurPoint
    draw: BoardDraw
    fetched: int
    already: int
    refused: tuple[Refused, ...]
    without_upkeep: int = 0
    without_enemy_places: int = 0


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

    A kill already on disk is asked only for what it lacks, and costs nothing when it lacks
    nothing; one with nothing on disk saying when it ended is fetched whole again. The reserve
    is read before each kill, and a kill refused for quota waits for the reset once, as
    `lab provision` does; refused again, the draw stops, and every kill loaded before it stays. A
    kill whose report cannot be read, a private one, one the API answers with an error, one with
    a malformed answer, just fetched or already on disk, or one whose request fails over HTTP,
    is refused and counted, never replaced by the next candidate; only a spent quota stops the
    draw. A kill the loader names incomplete is said, with its reason, and left out of the
    choice.

    The lab's data files are read before the board is drawn: every kill is loaded under
    them, so a file the lab cannot apply refuses the draw before it spends anything.
    """
    load_catalogue()
    draw = draw_board(client.execute, store, point, ours, count, now)
    fetched = 0
    already = 0
    refused: list[Refused] = []
    summaries: dict[str, LoadSummary] = {}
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
        except (IngestError, WclError, httpx.HTTPError, MalformedAnswer) as error:
            refused.append(Refused(kill.report_code, kill.fight_id, str(error)))
            continue
        summary = load_into(database, store, "others", kill.report_code)
        for fight_id, reason in summary.incomplete:
            say(
                f"Kill {kill.report_code} fight {fight_id} was loaded incomplete and is "
                f"left out of the choice: {reason}"
            )
        # By report, so that one loaded for two of its kills is counted as its last load left it.
        summaries[kill.report_code] = summary
        if outcome.fetched:
            fetched += 1
        else:
            already += 1
    return ReferencesOutcome(
        point, draw, fetched, already, tuple(refused),
        sum(len(summary.without_upkeep) for summary in summaries.values()),
        sum(len(summary.without_enemy_places) for summary in summaries.values()),
    )

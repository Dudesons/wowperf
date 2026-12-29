# ABOUTME: Draws the kills of other guilds nearest a night of ours at a boss, and fetches them.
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
from wowperf.lab.comparable import DEFAULT_COUNT, Origin, OurPoint, ReferenceChoice, distance
from wowperf.lab.judge import load_catalogue
from wowperf.lab.level import our_reports, read_choice, starting_point
from wowperf.lab.provision import DEFAULT_RESERVE, provision_report
from wowperf.lab.raw_store import MalformedAnswer, RawStore
from wowperf.lab.store import LoadSummary, load_into, open_base


def our_point_in(
    database: Path, encounter_id: int, difficulty: int | None, item_level: float | None = None
) -> tuple[OurPoint, frozenset[str]]:
    """The point the boss's kills are drawn from, as `starting_point` finds it; and every report
    of ours, none of which may be drawn as another guild's kill (design
    `2026-12-21-lab-references-design.md` section 4)."""
    if not database.exists():
        raise ValueError(
            f"There is no lab database at {database}; fetch a night of ours with "
            "`wowperf lab provision <report>` first"
        )
    con = open_base(database)
    try:
        return starting_point(con, encounter_id, difficulty, item_level), our_reports(con)
    finally:
        con.close()


FROM = {
    Origin.AT_THE_BOSS: "our latest night at the boss, {report}: item level {level}, size {size}",
    Origin.ELSEWHERE: "our latest night at this difficulty, {report}, on another boss: "
    "item level {level}, size {size}",
    Origin.GIVEN: "the item level given, {level}, and size {size}, that of our latest night at "
    "this difficulty, {report}",
}
"""What a point is, by where it comes from."""


def point_text(point: OurPoint) -> str:
    return FROM[point.origin].format(
        report=point.report_code, level=f"{point.item_level:.2f}", size=point.size
    )


def before_fetching(
    draw: BoardDraw, point: OurPoint, on_disk: int, loaded: ReferenceChoice
) -> list[str]:
    """What a draw says once it has read the board, before it fetches a kill (design
    `2026-12-29-lab-prepare-boss-design.md` section 4): the boss, for a number typed wrong; how
    many kills are to be fetched whole, those with nothing on disk saying when they ended (a
    kill already here that lacks a stream is asked for that stream alone), and how near those
    already loaded sit, for a draw that would change little. It names no guild, server or
    player."""
    chosen = len(draw.chosen)
    lines = [
        f"{draw.boss}, difficulty {point.difficulty}, from {point_text(point)}.",
        f"{chosen} kill{'' if chosen == 1 else 's'} chosen: {on_disk} already here, "
        f"{chosen - on_disk} to fetch whole.",
    ]
    if loaded.nearest:
        count = len(loaded.nearest)
        farthest = max(distance(kill, point.item_level) for kill in loaded.nearest)
        nearest = "the nearest sits" if count == 1 else f"the {count} nearest sit"
        lines.append(
            f"Already loaded, in partition {loaded.partition}: {nearest} within "
            f"{farthest:.2f} of that item level."
        )
    if not draw.zone.low <= point.item_level <= draw.zone.high:
        other = "" if point.origin is Origin.AT_THE_BOSS else "; --item-level sets another"
        lines.append(
            f"That item level is outside the board's, {draw.zone.low:.2f} to "
            f"{draw.zone.high:.2f}{other}."
        )
    return lines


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


def _loaded_near(database: Path, point: OurPoint, count: int) -> ReferenceChoice:
    con = open_base(database)
    try:
        return read_choice(con, point, count)
    finally:
        con.close()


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

    What the draw is about to fetch is said first, once the board is read; it asks nothing.

    The lab's data files are read before the board is drawn: every kill is loaded under
    them, so a file the lab cannot apply refuses the draw before it spends anything.
    """
    load_catalogue()
    draw = draw_board(client.execute, store, point, ours, count, now)
    on_disk = sum(
        store.window("others", kill.report_code, kill.fight_id) is not None for kill in draw.chosen
    )
    for line in before_fetching(draw, point, on_disk, _loaded_near(database, point, count)):
        say(line)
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

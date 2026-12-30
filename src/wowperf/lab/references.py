# ABOUTME: Draws the kills of other guilds nearest a night of ours at a boss, and fetches them.
# ABOUTME: Our point comes from the database through `lab/level.py`, the board from the API.

import math
from collections.abc import Callable, Sequence
from datetime import datetime
from pathlib import Path
from typing import NamedTuple, Protocol

import httpx

from wowperf.adapters.wcl.client import RateLimitExceeded
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.ingest import IngestError
from wowperf.adapters.wcl.queries import PLAYER_DETAILS_QUERY
from wowperf.lab.board import BoardDraw, draw_board
from wowperf.lab.ceiling import POINTS_A_MINUTE, POINTS_FOR_DETAILS, estimate
from wowperf.lab.comparable import DEFAULT_COUNT, Origin, OurPoint, ReferenceChoice, distance
from wowperf.lab.judge import load_catalogue
from wowperf.lab.level import our_reports, read_choice, starting_point
from wowperf.lab.provision import details_variables, provision_report
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import LoadSummary, load_into, open_base
from wowperf.storage.budget import DEFAULT_RESERVE, IN_HAND, CeilingReached, Client, points_left
from wowperf.storage.database import Connection
from wowperf.storage.files import MalformedAnswer


def open_ours(database: Path) -> Connection:
    """The database open to write, refused where there is none rather than made empty."""
    if not database.exists():
        raise ValueError(
            f"There is no lab database at {database}; fetch a night of ours with "
            "`wowperf lab provision <report>` first"
        )
    return open_base(database)


def our_point_in(
    database: Path, encounter_id: int, difficulty: int | None, item_level: float | None = None
) -> tuple[OurPoint, frozenset[str]]:
    """The point the boss's kills are drawn from, as `starting_point` finds it; and every report
    of ours, none of which may be drawn as another guild's kill (design
    `2026-12-21-lab-references-design.md` section 4)."""
    con = open_ours(database)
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


class RankedKill(Protocol):
    """What fetching a kill needs to know of it, whichever ranking named it."""

    @property
    def report_code(self) -> str: ...

    @property
    def fight_id(self) -> int: ...

    @property
    def duration_ms(self) -> int: ...


def kill_here(store: RawStore, kill: RankedKill) -> bool:
    """Whether the raw store holds the kill: one with nothing on disk saying when it ended is
    fetched whole, whatever else of it is there."""
    return store.window("others", kill.report_code, kill.fight_id) is not None


def cost_line(kills: Sequence[RankedKill]) -> str:
    """What fetching these kills whole should cost."""
    points = sum(estimate(kill.duration_ms) for kill in kills)
    return (
        f"Fetching {'it' if len(kills) == 1 else 'them'} should cost about {math.ceil(points)} "
        f"points, at {POINTS_A_MINUTE:g} a minute of fight and {POINTS_FOR_DETAILS:g} a kill."
    )


def count_undetailed(store: RawStore, kills: Sequence[RankedKill]) -> int:
    """How many of these kills are here, and were fetched before their players' details were
    asked for."""
    return sum(
        kill_here(store, kill) and store.lookup(
            "others", PLAYER_DETAILS_QUERY, details_variables(kill.report_code, kill.fight_id)
        ) is None
        for kill in kills
    )


def details_line(count: int) -> str:
    """What the kills here that lack their players' details are about to be asked for."""
    return (
        f"{count} of those here lack{'s' if count == 1 else ''} the players' talents and stats, "
        f"fetched alone: about {count * POINTS_FOR_DETAILS:g} points."
    )


def before_fetching(
    draw: BoardDraw, point: OurPoint, whole: Sequence[RankedKill], loaded: ReferenceChoice,
    undetailed: int = 0,
) -> list[str]:
    """What a draw says once it has read the board, before it fetches a kill (design
    `2026-12-29-lab-prepare-boss-design.md` section 4): the boss, for a number typed wrong; how
    many kills are to be fetched whole, those with nothing on disk saying when they ended (a
    kill already here that lacks a stream is asked for that stream alone), and what that should
    cost; how many of those here, `undetailed`, are to be asked for their players' talents and
    stats; and how near those already loaded sit, for a draw that would change little. It names
    no guild, server or player."""
    chosen = len(draw.chosen)
    lines = [
        f"{draw.boss}, difficulty {point.difficulty}, from {point_text(point)}.",
        f"{chosen} kill{'' if chosen == 1 else 's'} chosen: {chosen - len(whole)} "
        f"already here, {len(whole)} to fetch whole.",
    ]
    if whole:
        lines.append(cost_line(whole))
    if undetailed:
        lines.append(details_line(undetailed))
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


class KillsOutcome(NamedTuple):
    """What became of the kills a run was to fetch: fetched now, already in the raw store,
    refused, or left out under the run's ceiling in points. `without_upkeep` counts the kills
    loaded without their buffs and their debuffs on enemies, `without_enemy_places` those
    loaded without the places of their enemies' casters, and `without_details` those loaded
    without their players' talents and stats: a kill's report is loaded whole, and may
    hold another kill that no run has fetched those streams of."""

    fetched: int
    already: int
    refused: tuple[Refused, ...]
    left: int
    without_upkeep: int
    without_enemy_places: int
    without_details: int


class ReferencesOutcome(NamedTuple):
    """What a draw read, and what became of the kills it chose."""

    point: OurPoint
    draw: BoardDraw
    kills: KillsOutcome


def _loaded_near(database: Path, point: OurPoint, count: int) -> ReferenceChoice:
    con = open_base(database)
    try:
        return read_choice(con, point, count)
    finally:
        con.close()


def fetch_kills(
    client: Client,
    store: RawStore,
    database: Path,
    kills: Sequence[RankedKill],
    *,
    drawn: bool,
    reserve: float,
    sleep: Callable[[float], None],
    say: Callable[[str], None],
    now: Callable[[], datetime],
) -> KillsOutcome:
    """Fetch each of these kills into the raw store as another guild's, and load it.

    A kill already on disk is asked only for what it lacks, and costs nothing when it lacks
    nothing; one with nothing on disk saying when it ended is fetched whole again. The reserve
    is read before each kill, and a kill refused for quota waits for the reset once, as
    `lab provision` does; refused again, the run stops, and every kill loaded before it stays. A
    kill whose report cannot be read, a private one, one the API answers with an error, one with
    a malformed answer, just fetched or already on disk, or one whose request fails over HTTP,
    is refused and counted, never replaced by another; only a spent quota stops the run. A kill
    the loader names incomplete is said, with its reason, and left out of the choice.

    Under a ceiling in points, a kill to fetch whole whose estimate does not fit in what is left
    is left out, and so is one that reaches the ceiling partway: what it had fetched stays on
    disk, and it is not loaded. The kills after it are still tried, since one already on disk may
    ask for nothing.

    `drawn` says that a draw of the board chose these kills, and so lets them into what our nights
    are read against. Otherwise each is kept apart from it, unless it was here already: a kill a
    draw chose before stays one.
    """
    fetched = 0
    already = 0
    left = 0
    refused: list[Refused] = []
    summaries: dict[str, LoadSummary] = {}
    for kill in kills:
        here = kill_here(store, kill)
        if not here and estimate(kill.duration_ms) > points_left(client) - IN_HAND:
            left += 1
            continue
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
        except CeilingReached:
            left += 1
            continue
        except (IngestError, WclError, httpx.HTTPError, MalformedAnswer) as error:
            refused.append(Refused(kill.report_code, kill.fight_id, str(error)))
            continue
        finally:
            # However the kill ended: one stopped partway is found here by the next run.
            if drawn or not here:
                store.set_apart(kill.report_code, kill.fight_id, apart=not drawn)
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
    return KillsOutcome(
        fetched, already, tuple(refused), left,
        sum(len(summary.without_upkeep) for summary in summaries.values()),
        sum(len(summary.without_enemy_places) for summary in summaries.values()),
        sum(len(summary.without_details) for summary in summaries.values()),
    )


def draw_references(
    client: Client,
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
    as another guild's, and load it (`fetch_kills`).

    What the draw is about to fetch, and what that should cost, is said first, once the board is
    read; it asks nothing.

    The lab's data files are read before the board is drawn: every kill is loaded under
    them, so a file the lab cannot apply refuses the draw before it spends anything.
    """
    load_catalogue()
    draw = draw_board(client.execute, store, point, ours, count, now)
    whole = [kill for kill in draw.chosen if not kill_here(store, kill)]
    undetailed = count_undetailed(store, draw.chosen)
    loaded = _loaded_near(database, point, count)
    for line in before_fetching(draw, point, whole, loaded, undetailed):
        say(line)
    kills = fetch_kills(
        client, store, database, draw.chosen, drawn=True, reserve=reserve, sleep=sleep, say=say,
        now=now,
    )
    return ReferencesOutcome(point, draw, kills)

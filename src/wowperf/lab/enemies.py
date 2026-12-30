# ABOUTME: Fetches, for chosen pulls already in the lab, where their enemies stood and what buffs
# ABOUTME: they held, says the cost first, and loads those pulls again. Ours or another guild's.

from collections.abc import Callable, Sequence
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Any, NamedTuple

from wowperf.adapters.wcl.ingest import select_raid_fight
from wowperf.adapters.wcl.pagination import Execute, fetch_all_events
from wowperf.adapters.wcl.queries import (
    DAMAGE_DONE_PLACES_QUERY,
    DAMAGE_DONE_QUERY,
    ENEMY_BUFFS_QUERY,
    operation_name,
)
from wowperf.adapters.wcl.repository import event_variables, read_report
from wowperf.lab.boss_rules import NO_BOSS_RULES, load_boss_rules
from wowperf.lab.provision import PROFILES, fetch_pull
from wowperf.lab.raw_store import SIDES, RawStore, ReplaySource, Side
from wowperf.lab.store import LoadSummary, load_into
from wowperf.storage.budget import (
    IN_HAND,
    CeilingReached,
    Client,
    fetching,
    points_left,
    record_fight,
    wait_for_reserve,
)
from wowperf.storage.files import NotInRawStore, Recording

PAGE_POINTS = 1.1
"""What a page of the damage we dealt costs with the places: 4.28 points for the 4 pages of one
kill, measured 2026-12-29. The pages are those of the stream without them, which the lab holds."""

BUFFS_POINTS = 1.25
"""What the buffs on a pull's enemies cost: one page, 1.22 points, measured on the same kill."""


class PullNotHere(ValueError):
    """A pull the lab does not hold whole, so that there is nothing to add its enemies to."""


class Wanted(NamedTuple):
    """One pull asked for, the queries it lacks an answer to, and what they should cost."""

    fight_id: int
    window: dict[str, Any]
    lacking: tuple[str, ...]
    points: float


class Asked(NamedTuple):
    """The pulls of one report a run is to read the enemies of, and which side holds them."""

    side: Side
    report_code: str
    pulls: tuple[Wanted, ...]


class EnemiesOutcome(NamedTuple):
    """How many pulls a run fetched something for, how many lacked nothing, how many it left
    out under its ceiling, and what each load gave, one for each pull it did not leave out."""

    fetched: int
    already: int
    left: int
    summaries: tuple[LoadSummary, ...]


def read_asked(store: RawStore, report_code: str, fight_ids: Sequence[int]) -> Asked:
    """What each of these pulls lacks, read from the raw store alone. One that is not here whole
    is refused, and the run with it. The fight list is the one the pull was fetched with."""
    chosen = tuple(dict.fromkeys(fight_ids))
    side = _side_of(store, report_code, chosen)
    return Asked(
        side, report_code,
        tuple(_wanted(store, side, report_code, fight_id) for fight_id in chosen),
    )


def fetch_enemies(
    client: Client,
    store: RawStore,
    database: Path,
    asked: Asked,
    *,
    reserve: float,
    sleep: Callable[[float], None],
    say: Callable[[str], None],
    now: Callable[[], datetime],
) -> EnemiesOutcome:
    """Fetch what these pulls lack of their enemies' places and buffs, and load them again.

    The buffs go first, being the cheaper. Under a ceiling in points, a pull whose estimate does
    not fit in what is left is left out. One that reaches the ceiling partway counts as left out
    too, and is loaded with what it has: the next run asks for the rest alone. Each pull is loaded
    before the next is asked for, so that whatever stops the run leaves those before it to read.
    """
    side, report_code, wanted = asked
    lacking = [pull for pull in wanted if pull.lacking]
    say(
        f"{len(lacking)} pull{'' if len(lacking) == 1 else 's'} to fetch, about "
        f"{sum(pull.points for pull in lacking):.0f} points; "
        f"{len(wanted) - len(lacking)} already there."
    )
    fetched = 0
    left = 0
    summaries: list[LoadSummary] = []
    for pull in wanted:
        if pull.lacking:
            if pull.points > points_left(client) - IN_HAND:
                left += 1
                continue
            wait_for_reserve(client, reserve, sleep, say)
            source = Recording(store.files(side), fetching(client), now)
            try:
                record_fight(client, source, pull.fight_id, partial(_ask, source, pull), sleep, say)
                fetched += 1
            except CeilingReached:
                left += 1
        summaries.append(
            load_into(database, store, side, report_code, fight_ids=(pull.fight_id,))
        )
    return EnemiesOutcome(fetched, len(wanted) - len(lacking), left, tuple(summaries))


def _ask(source: Execute, pull: Wanted) -> None:
    for query in pull.lacking:
        fetch_all_events(source, query, pull.window)


def _side_of(store: RawStore, report_code: str, fight_ids: Sequence[int]) -> Side:
    """The side of the raw store that holds these pulls: a report is ours or it is not."""
    for side in SIDES:
        if all(store.window(side, report_code, fight_id) for fight_id in fight_ids):
            return side
    raise PullNotHere(
        "The lab does not hold every pull asked for. Fetch one of ours with `wowperf lab "
        "provision <url> --fight N`, and another guild's kill with `wowperf lab references "
        "<encounter>`."
    )


def _wanted(store: RawStore, side: Side, report_code: str, fight_id: int) -> Wanted:
    """What one pull lacks. A page is estimated for each the stream holds without the places,
    but for those a stopped run had already fetched with them."""
    replay = ReplaySource(store, side)
    fight = select_raid_fight(read_report(replay, report_code)["fights"], fight_id)
    window = event_variables(report_code, fight)
    held = (window["startTime"], window["endTime"])
    if store.window(side, report_code, fight_id) != held:
        raise PullNotHere(
            f"Fight {fight_id} was fetched before it ended, so its enemies would be cut short "
            f"with it. {_again(side)}"
        )
    # Replayed whole, as its load will: one that lacks anything else would not load, and what
    # was paid for would be read by nobody.
    rules = load_boss_rules() if PROFILES[side].mechanics else NO_BOSS_RULES
    try:
        fetch_pull(replay, report_code, fight_id, PROFILES[side], rules=rules)
    except NotInRawStore:
        raise PullNotHere(f"Fight {fight_id} is not here whole. {_again(side)}") from None
    lacking = tuple(
        query for query in (ENEMY_BUFFS_QUERY, DAMAGE_DONE_PLACES_QUERY)
        if not _whole(replay, query, window)
    )
    points = BUFFS_POINTS if ENEMY_BUFFS_QUERY in lacking else 0.0
    if DAMAGE_DONE_PLACES_QUERY in lacking:
        pages = _pages(store, side, report_code, fight_id, DAMAGE_DONE_QUERY)
        done = _pages(store, side, report_code, fight_id, DAMAGE_DONE_PLACES_QUERY)
        points += max(pages - done, 1) * PAGE_POINTS
    return Wanted(fight_id, window, lacking, points)


def _again(side: Side) -> str:
    command = "provision <url> --fight N" if side == "ours" else "references <encounter>"
    return f"Run `wowperf lab {command}` first."


def _whole(replay: ReplaySource, query: str, window: dict[str, Any]) -> bool:
    try:
        fetch_all_events(replay, query, window)
    except NotInRawStore:
        return False
    return True


def _pages(store: RawStore, side: Side, report_code: str, fight_id: int, query: str) -> int:
    return len(store.entries(side, report_code, fight_id, str(operation_name(query))) or [])

# ABOUTME: Who starts a pull with a combat potion on: the rule, and the measure made of it.
# ABOUTME: Pure. A potion drunk before the pull shows as a buff already on when the pull starts.

from collections import defaultdict
from collections.abc import Iterable, Mapping
from enum import StrEnum
from types import MappingProxyType
from typing import NamedTuple

from wowperf.domain.season import Consumables
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, Part, PullKey, Unit
from wowperf.lab.player_measures import Seat

KEY = "prepull.damage"
"""The night's measure: the damage dealers' starts with a potion on."""

GROUP = "combat potion"
"""The core's group of consumables the potions are read from."""

DAMAGE = "damage"
"""The role a damage dealer has in the base."""

OPENING_MS = 30_000
"""How long a pull opens for: a potion drunk by then is late rather than missing. A shorter pull is
not read: a buff that outlasts it may leave the log no row."""


class Start(StrEnum):
    """How a player started a pull: a potion on already, one drunk in the opening instead, or
    neither."""

    BEFORE = "before"
    LATE = "late"
    NEITHER = "neither"


class Starter(NamedTuple):
    """A player at the start of one pull."""

    seat: Seat
    name: str
    server: str | None
    role: str | None
    start: Start


NO_STARTS: Mapping[Seat, Start] = MappingProxyType({})
"""No pull read."""


def start_of(first_ms: int | None) -> Start:
    """The start of a player whose first potion went on `first_ms` into the pull, None with
    none."""
    if first_ms is None or first_ms > OPENING_MS:
        return Start.NEITHER
    return Start.LATE if first_ms > 0 else Start.BEFORE


def combat_potions(consumables: Consumables) -> frozenset[int]:
    """The potions of the core's list. Without its group, everybody would read as starting with
    none."""
    for category in consumables.categories:
        if category.name == GROUP:
            return frozenset(category.ability_ids)
    raise ValueError(f"The consumables hold no {GROUP!r} group to read the pull's start with")


def share_before(starts: Iterable[Start]) -> Part:
    """How many of `starts` had a potion on, out of all of them."""
    found = list(starts)
    return Part(found.count(Start.BEFORE), len(found))


def prepull_measure(starters: Iterable[Starter]) -> Measure:
    by_pull: dict[PullKey, list[Start]] = defaultdict(list)
    for each in starters:
        if each.role == DAMAGE:
            by_pull[each.seat[0], each.seat[1]].append(each.start)
    return Measure(
        key=KEY, label="DPS partis avec une potion active", unit=Unit.PERCENT,
        better=Better.HIGHER, badge=Badge.DERIVED,
        parts={pull: share_before(starts) for pull, starts in by_pull.items()},
        against_kills=True,
    )

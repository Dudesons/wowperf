# ABOUTME: What hit a dying player, ability by ability: its hits, the largest, what they took.
# ABOUTME: Pure: the hits of a card's seconds in, amounts out; a page turns them into shares.

from collections.abc import Sequence
from typing import NamedTuple

from wowperf.domain.base import Frozen

LISTED_PERCENT = 1
"""An ability that took less of a life than this over a card's seconds is counted, not listed."""

MARKED_PERCENT = 8
"""A hit that cost at least this much of a life in health, shields aside, carries its ability's
icon on the curve, which draws the health alone."""


class Blow(NamedTuple):
    """One hit on the dying player: its ability, and the health and the shields it took."""

    ability_id: int
    took: int


class AbilityHits(Frozen):
    """One ability's hits over a card's seconds. `biggest` is its largest hit, `taken` what all
    of them took and `last` what those among the last of the life took, each in health and
    shields together."""

    ability_id: int
    hits: int
    biggest: int
    taken: int
    last: int


class WhatHit(Frozen):
    """The abilities listed, the one that took the most of the last of the life first, and how
    many others took too little to be listed."""

    rows: tuple[AbilityHits, ...] = ()
    small: int = 0


def last_blows(
    blows: Sequence[Blow],
    counted: int | None,
    one_blow: bool,
    killing_ability_id: int | None,
) -> frozenset[int] | None:
    """Which of `blows` took the last of the life, by position.

    Those the death's speed counts, `counted` of them from the end, or the
    killing blow alone for a death judged on it, `one_blow`. None where neither
    is known, or where `blows` holds none. A speed that counts more hits than
    the card holds takes all of them.
    """
    if counted is not None:
        return frozenset(range(max(0, len(blows) - counted), len(blows))) or None
    if one_blow:
        killing = [at for at, blow in enumerate(blows) if blow.ability_id == killing_ability_id]
        return frozenset(killing[-1:]) or None
    return None


def what_hit(blows: Sequence[Blow], last: frozenset[int] | None, life: int) -> WhatHit:
    """One row for each ability that took at least `LISTED_PERCENT` of `life`, the one that took
    the most of the last of the life first, then by what each took; the rest are counted."""
    found: dict[int, list[tuple[int, Blow]]] = {}
    for at, blow in enumerate(blows):
        found.setdefault(blow.ability_id, []).append((at, blow))
    totals = {ability: sum(blow.took for _, blow in each) for ability, each in found.items()}
    lasts = {
        ability: sum(blow.took for at, blow in each if at in (last or ()))
        for ability, each in found.items()
    }
    listed = [ability for ability in found if 100 * totals[ability] / life >= LISTED_PERCENT]
    return WhatHit(
        rows=tuple(
            AbilityHits(
                ability_id=ability,
                hits=len(found[ability]),
                biggest=max(blow.took for _, blow in found[ability]),
                taken=totals[ability],
                last=lasts[ability],
            )
            for ability in sorted(
                listed, key=lambda ability: (-lasts[ability], -totals[ability], ability)
            )
        ),
        small=len(found) - len(listed),
    )

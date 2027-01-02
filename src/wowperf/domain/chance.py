# ABOUTME: Tells a change from luck by dealing the values of two sides at random, many times.
# ABOUTME: Pure and repeatable: the same counts of values always give the same deals.

import math
import random
from collections.abc import Callable, Sequence
from functools import lru_cache

DEALS = 2_000
"""How many times the values of the two sides are dealt to them at random (design
`2026-12-22-lab-any-boss-design.md` section 7)."""

SEED = 20_261_222
"""The deals' seed, fixed so that the same database gives the same page."""


@lru_cache(maxsize=64)
def deals(before: int, now: int) -> tuple[tuple[tuple[int, ...], tuple[int, ...]], ...]:
    """`DEALS` ways to deal `before + now` values, by index, to a side of `before` values and one
    of `now`. Measures that have as many values on each side are judged on the same deals."""
    source = random.Random(SEED)
    values = range(before + now)
    dealt = []
    for _ in range(DEALS):
        order = source.sample(values, len(values))
        dealt.append((tuple(order[:before]), tuple(order[before:])))
    return tuple(dealt)


def as_large(
    gap: Callable[[Sequence[int], Sequence[int]], float], before: int, now: int
) -> int:
    """How many of the deals make a gap as large as the real one, either way. `gap` is that of two
    sides, each the indices of its values: the first `before` of them are really the one side's,
    and the `now` that follow the other's."""
    real = abs(gap(range(before), range(before, before + now)))
    return sum(
        (found := abs(gap(first, second))) > real or math.isclose(found, real, abs_tol=1e-9)
        for first, second in deals(before, now)
    )

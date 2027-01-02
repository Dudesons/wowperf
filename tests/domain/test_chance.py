# ABOUTME: Dealing values to two sides at random, to tell a real change from luck.
# ABOUTME: The same deals every time, each side keeping its size, and how many go as far.

from collections.abc import Sequence

from wowperf.domain.chance import DEALS, as_large, deals


def test_the_values_are_dealt_the_same_way_on_every_run() -> None:
    """Within a run the deals are kept, so they are dropped here between the two."""
    dealt = deals(3, 5)
    deals.cache_clear()

    assert deals(3, 5) == dealt
    assert len(dealt) == DEALS
    assert {(len(before), len(now)) for before, now in dealt} == {(3, 5)}
    assert {tuple(sorted(before + now)) for before, now in dealt} == {tuple(range(8))}


def moved(values: Sequence[float]) -> int:
    """How many deals move the mean as far as `values` did, its first half against its last."""
    half = len(values) // 2

    def gap(before: Sequence[int], now: Sequence[int]) -> float:
        return sum(values[i] for i in now) / half - sum(values[i] for i in before) / half

    return as_large(gap, half, half)


def test_every_deal_goes_as_far_as_no_change_at_all() -> None:
    assert moved([1.0] * 16) == DEALS


def test_a_change_no_deal_makes_by_luck_is_rare_whichever_way_it_goes() -> None:
    """Two deals in 12,870 set eight ones apart from eight zeros."""
    up, down = moved([0.0] * 8 + [1.0] * 8), moved([1.0] * 8 + [0.0] * 8)

    assert up == down <= DEALS // 1000


def test_a_gap_as_large_but_for_the_rounding_of_a_sum_counts() -> None:
    """Two values: every deal is the real one or its opposite."""
    assert moved([0.1 + 0.2, 0.9]) == DEALS

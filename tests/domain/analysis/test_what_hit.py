# ABOUTME: What hit a dying player: the rows by ability, their order, and what is too small to list.
# ABOUTME: Which hits took the last of the life, by the speed's count or by the killing blow.

from wowperf.domain.analysis.what_hit import (
    LISTED_PERCENT,
    AbilityHits,
    Blow,
    WhatHit,
    last_blows,
    what_hit,
)

LIFE = 1_000_000
VENOM = 900
ACID = 901
BITE = 902


def blows(*each: tuple[int, int]) -> list[Blow]:
    return [Blow(ability_id=ability, took=took) for ability, took in each]


def test_an_ability_has_one_row_with_its_hits_its_largest_and_what_they_took() -> None:
    found = what_hit(blows((VENOM, 100_000), (VENOM, 300_000), (VENOM, 50_000)), None, LIFE)

    assert found == WhatHit(
        rows=(AbilityHits(ability_id=VENOM, hits=3, biggest=300_000, taken=450_000, last=0),)
    )


def test_the_ability_that_took_the_most_of_the_last_of_the_life_comes_first() -> None:
    """Then by what each took over the card's seconds, then by its id."""
    hits = blows(
        (VENOM, 500_000), (ACID, 100_000), (BITE, 100_000), (ACID, 200_000), (VENOM, 100_000)
    )

    found = what_hit(hits, frozenset({3, 4}), LIFE)

    assert [(row.ability_id, row.taken, row.last) for row in found.rows] == [
        (ACID, 300_000, 200_000), (VENOM, 600_000, 100_000), (BITE, 100_000, 0),
    ]
    by_total = what_hit(blows((VENOM, 100_000), (ACID, 200_000), (BITE, 300_000)), None, LIFE)
    assert [row.ability_id for row in by_total.rows] == [BITE, ACID, VENOM]
    even = what_hit(blows((BITE, 100_000), (ACID, 100_000)), None, LIFE)
    assert [row.ability_id for row in even.rows] == [ACID, BITE]


def test_an_ability_under_a_percent_of_a_life_is_counted_and_not_listed() -> None:
    line = LIFE * LISTED_PERCENT // 100

    found = what_hit(blows((VENOM, 400_000), (ACID, line), (BITE, line - 1)), None, LIFE)

    assert LISTED_PERCENT == 1
    assert [row.ability_id for row in found.rows] == [VENOM, ACID]
    assert found.small == 1


def test_no_hit_gives_no_row() -> None:
    assert what_hit([], None, LIFE) == WhatHit()


def test_the_last_hits_are_those_the_speed_counts_from_the_end() -> None:
    hits = blows((VENOM, 1), (ACID, 1), (BITE, 1))

    assert last_blows(hits, 2, False, VENOM) == frozenset({1, 2})
    assert last_blows(hits, 5, False, VENOM) == frozenset({0, 1, 2})
    assert last_blows([], 2, False, VENOM) is None


def test_a_death_judged_on_one_blow_has_its_killing_ability_s_last_hit() -> None:
    hits = blows((VENOM, 1), (ACID, 1), (VENOM, 1), (BITE, 1))

    assert last_blows(hits, None, True, VENOM) == frozenset({2})
    assert last_blows(hits, None, True, 999) is None
    assert last_blows(hits, None, True, None) is None


def test_a_death_with_neither_a_speed_nor_one_blow_has_no_last_hit() -> None:
    assert last_blows(blows((VENOM, 1)), None, False, VENOM) is None

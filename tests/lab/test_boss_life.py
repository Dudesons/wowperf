# ABOUTME: Unit tests of the boss's life: the full life, the check on a pull, medians, stretches.
# ABOUTME: Every rule is held on both sides of its line; no database and no page.

import pytest

from wowperf.lab.boss_life import (
    LifeState,
    Moment,
    PullLife,
    PullTotal,
    Still,
    agrees,
    full_lives,
    life_left,
    median_line,
    night_state,
    read_pulls,
    still_stretches,
)


def total(n: int, dealt: int, stated: float | None, size: int = 20) -> PullTotal:
    return PullTotal(("n", n), size, dealt, stated)


def lived(*steps: float) -> PullLife:
    """A pull read at each of `steps`, five seconds apart, and lost five seconds after them."""
    return PullLife(steps=steps, end=Moment(5_000 * len(steps), steps[-1]), openings={})


ALIKE = [total(1, 600, 40.0), total(2, 500, 50.0), total(3, 800, 20.0)]
"""Three pulls that each say the boss has 1000 of life."""


def test_the_full_life_is_the_median_of_what_each_pull_says_of_it() -> None:
    assert full_lives([total(1, 600, 40.0), total(2, 500, 50.0), total(3, 990, 10.0)]) == {
        20: pytest.approx(1000)
    }


def test_a_pull_that_barely_hurt_the_boss_says_nothing_of_its_full_life() -> None:
    two = ALIKE[:2]

    assert full_lives([*two, total(3, 100, 90.0)]) == {20: pytest.approx(1000)}
    assert full_lives([*two, total(3, 99, 90.1)]) == {}


@pytest.mark.parametrize("silent", [total(3, 600, None), total(3, 0, 40.0)])
def test_a_pull_with_no_health_stated_or_no_damage_says_nothing_either(
    silent: PullTotal,
) -> None:
    assert full_lives([*ALIKE[:2], silent]) == {}


def test_each_raid_size_has_a_full_life_of_its_own_on_three_pulls_of_it() -> None:
    larger = [total(n, 1_200, 40.0, size=25) for n in (4, 5, 6)]

    assert full_lives([*ALIKE, *larger]) == {
        20: pytest.approx(1000), 25: pytest.approx(2000)
    }
    assert set(full_lives([*ALIKE, *larger[:2]])) == {20}


def test_the_life_left_is_what_was_not_dealt_and_never_below_none() -> None:
    assert life_left(250, 1000) == 75
    assert life_left(1_001, 1000) == 0


def test_a_pull_agrees_with_the_log_up_to_one_point_away() -> None:
    assert agrees(total(1, 600, 41.0), 1000)
    assert agrees(total(1, 600, 39.0), 1000)
    assert not agrees(total(1, 600, 41.1), 1000)
    assert not agrees(total(1, 600, None), 1000)


def test_a_kill_that_dealt_too_much_is_as_far_off_as_one_that_dealt_too_little() -> None:
    assert agrees(total(1, 1_005, 0.0), 1000)
    assert not agrees(total(1, 1_050, 0.0), 1000)


def test_a_pull_that_states_no_health_counts_as_one_that_does_not_agree() -> None:
    silent = [total(n, 600, None) for n in (2, 3)]

    assert night_state(silent, {20: 1000}) is LifeState.NOT_ONE_LIFE
    assert read_pulls([total(1, 600, 40.0), *silent], {20: 1000}) == {("n", 1): 1000}


def test_a_night_is_read_until_more_than_half_of_it_ends_elsewhere() -> None:
    right, wrong = total(1, 600, 40.0), total(2, 600, 70.0)

    assert night_state([right, wrong], {20: 1000}) is LifeState.READ
    assert night_state([right, wrong, wrong], {20: 1000}) is LifeState.NOT_ONE_LIFE


def test_a_night_with_no_full_life_known_has_too_few_pulls() -> None:
    assert night_state([total(1, 600, 40.0)], {}) is LifeState.TOO_FEW
    assert night_state([total(1, 600, 40.0)], {25: 1000}) is LifeState.TOO_FEW
    assert night_state([], {20: 1000}) is LifeState.TOO_FEW


def test_a_pull_at_a_size_no_full_life_is_known_for_does_not_weigh_on_the_night() -> None:
    odd = [total(n, 600, 40.0, size=25) for n in (3, 4)]

    assert night_state([total(1, 600, 40.0), *odd], {20: 1000}) is LifeState.READ
    assert night_state([total(1, 300, 40.0), *odd], {20: 1000}) is LifeState.NOT_ONE_LIFE


def test_the_pulls_read_are_those_that_agree_at_a_known_size() -> None:
    found = read_pulls(
        [total(1, 600, 40.0), total(2, 600, 70.0), total(3, 600, 40.0, size=25)], {20: 1000}
    )

    assert found == {("n", 1): 1000}


def test_a_median_is_over_the_pulls_still_going_and_stops_below_three() -> None:
    pulls = [lived(100, 90, 80, 70), lived(100, 80, 60, 50), lived(100, 70, 40), lived(100, 60)]

    assert median_line(pulls) == [(100, 4), (75, 4), (60, 3)]
    assert median_line([]) == []


def falling(*steps: float) -> list[Still]:
    return still_stretches([lived(*steps)])


def test_a_life_that_stands_still_for_thirty_seconds_is_a_stretch() -> None:
    assert falling(90, 80, *[70] * 7, 60) == [Still(10_000, 40_000)]
    assert falling(90, 80, *[70] * 6, 60) == []


def test_half_a_point_lost_ends_a_stretch_and_a_hair_less_does_not() -> None:
    assert falling(*[70] * 7, 69.51) == [Still(0, 35_000)]
    assert falling(*[70] * 7, 69.5) == [Still(0, 30_000)]


def test_two_stretches_apart_are_two() -> None:
    assert falling(*[70] * 7, 50, *[30] * 7) == [Still(0, 30_000), Still(40_000, 70_000)]


@pytest.mark.parametrize(
    "flat", [[70.0] * 12 + [69.9] * 13, [70.0] * 21 + [69.9] * 4], ids=["middle", "near_the_end"]
)
def test_a_small_loss_before_a_stretch_does_not_cut_its_end_off(flat: list[float]) -> None:
    """The two losses together make half a point, so no stretch holds both."""
    assert falling(80, 70.4, *flat) == [Still(10_000, 130_000)]


def test_a_slow_steady_loss_makes_stretches_end_to_end() -> None:
    steady = [70 - 0.07 * step for step in range(15)]

    assert falling(*steady) == [Still(0, 35_000), Still(35_000, 70_000)]


def test_the_stretches_are_read_on_the_kills_median_while_every_kill_is_going() -> None:
    """The kill that ends early is the lowest: past its end the median would jump up."""
    still = [lived(*[level] * 9) for level in (70, 60, 50, 45)]
    short = lived(*[40] * 7)

    assert still_stretches([*still, short]) == [Still(0, 30_000)]
    assert still_stretches([]) == []

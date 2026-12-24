# ABOUTME: How the lab states a figure: a median and its range, French numbers, shares of a life.
# ABOUTME: Pure formatting, checked on its edges: one value, an even count, none at all.

import pytest

from wowperf.lab.figures import (
    Badge,
    Spread,
    clock,
    count_text,
    is_zero,
    item_level_text,
    length_text,
    per_second_text,
    percent_text,
    rate_text,
    seconds_text,
    share,
    spread,
    states_a_figure,
    tenths_text,
    thousands_text,
)


def test_a_spread_is_the_median_and_the_range_as_shown() -> None:
    assert spread([60_000, 300_000, 120_000], clock) == Spread(
        median="2:00", low="1:00", high="5:00", count=3
    )


def test_the_median_of_an_even_count_sits_between_the_middle_two() -> None:
    assert spread([60_000, 120_000], clock) == Spread(
        median="1:30", low="1:00", high="2:00", count=2
    )


def test_a_spread_of_one_value_says_so_and_of_none_is_none() -> None:
    one = spread([42_000], clock)
    assert one is not None and one.count == 1
    assert spread([], clock) is None


def test_a_percentage_takes_the_french_decimal_comma() -> None:
    assert percent_text(12.34) == "12,3"
    assert percent_text(0.0) == "0,0"


def test_a_rate_to_a_tenth_tells_nothing_from_next_to_nothing() -> None:
    assert [tenths_text(value) for value in (0, 0.0, 0.04, 0.05001, 2, 1087.94, 11641.25)] == [
        "0", "0", "moins de 0,1", "0,1", "2,0", "1\u202f087,9", "11\u202f641,2",
    ]


def test_a_whole_number_has_its_thousands_apart() -> None:
    assert [thousands_text(count) for count in (0, 255, 13_094)] == ["0", "255", "13\u202f094"]


def test_seconds_are_whole_or_take_the_french_decimal_comma() -> None:
    assert seconds_text(15_000) == "15"
    assert seconds_text(7_500) == "7,5"
    assert seconds_text(12_500) == "12,5"


def test_a_length_of_time_is_said_as_the_raid_says_a_cooldown() -> None:
    assert [length_text(seconds) for seconds in (15, 59.6, 60, 90, 125, 360)] == [
        "15 s", "1 min", "1 min", "1 min 30", "2 min 05", "6 min"
    ]


def test_a_share_is_a_whole_percentage_or_nothing() -> None:
    assert share(400_000, 1_000_000) == 40
    assert share(None, 1_000_000) is None
    assert share(400_000, None) is None
    assert share(400_000, 0) is None


def test_the_badges_are_the_core_s_three_and_the_lab_s_exploratory() -> None:
    assert [badge.value for badge in Badge] == [
        "measured", "derived", "inferred", "exploratory"
    ]


def test_a_count_or_the_median_of_counts_is_whole_where_it_is() -> None:
    assert (count_text(4), count_text(2.5), count_text(0)) == ("4", "2,5", "0")


def test_an_item_level_has_two_decimals_and_the_decimal_comma() -> None:
    assert [item_level_text(value) for value in (335.45, 335.4, 700)] == [
        "335,45", "335,40", "700,00",
    ]


def test_a_rate_per_pull_has_two_decimals_and_the_decimal_comma() -> None:
    assert (rate_text(9, 22), rate_text(0, 3), rate_text(3, 3)) == ("0,41", "0,00", "1,00")


def test_damage_per_second_is_short_with_the_decimal_comma() -> None:
    assert per_second_text(1_234_567) == "1,23 M"
    assert per_second_text(45_300) == "45,3 k"
    assert (per_second_text(850), per_second_text(0)) == ("850", "0")


def test_the_unit_of_a_rate_is_chosen_from_the_figure_as_it_is_shown() -> None:
    assert [per_second_text(value) for value in (999, 999.6, 1_000, 999_999, 1_000_000)] == [
        "999", "1,0 k", "1,0 k", "1,00 M", "1,00 M",
    ]


def test_a_figure_is_zero_when_it_reads_as_nothing_at_all() -> None:
    assert all(is_zero(figure) for figure in (0, "0", "0,0", "0,00", "0,0 %"))
    assert not any(is_zero(figure) for figure in (1, 10, "10", "0,41", "100 %", "0:00", "—"))


@pytest.mark.parametrize(
    ("prose", "expected"),
    [
        ("Le boss frappe en P1, puis en P2.", False),
        ("Le boss frappe deux fois.", False),
        ("Le boss frappe 2 fois.", True),
        ("Le boss frappe en P10.", True),
        ("Première ligne,\npuis 3.", True),
        ("", False),
    ],
)
def test_prose_may_name_a_phase_and_no_other_figure(prose: str, expected: bool) -> None:
    assert states_a_figure(prose) is expected

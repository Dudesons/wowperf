# ABOUTME: How the lab states a figure: a median and its range, French numbers, shares of a life.
# ABOUTME: Pure formatting, checked on its edges: one value, an even count, none at all.

from wowperf.lab.figures import Badge, Spread, clock, percent_text, seconds_text, share, spread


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


def test_seconds_are_whole_or_take_the_french_decimal_comma() -> None:
    assert seconds_text(15_000) == "15"
    assert seconds_text(7_500) == "7,5"
    assert seconds_text(12_500) == "12,5"


def test_a_share_is_a_whole_percentage_or_nothing() -> None:
    assert share(400_000, 1_000_000) == 40
    assert share(None, 1_000_000) is None
    assert share(400_000, None) is None
    assert share(400_000, 0) is None


def test_the_badges_are_the_core_s_three_and_the_lab_s_exploratory() -> None:
    assert [badge.value for badge in Badge] == [
        "measured", "derived", "inferred", "exploratory"
    ]

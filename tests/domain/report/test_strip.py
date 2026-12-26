# ABOUTME: Behaviour tests for the range strip: where a sample's band, its median and ours sit.
# ABOUTME: Every position is a share of the strip's width, written out, so a template adds none.

from wowperf.domain.report.model import Strip
from wowperf.domain.report.strip import strip_of


def test_a_strip_runs_from_zero_to_the_sample_s_highest_value() -> None:
    found = strip_of(2.0, 3.0, (1.0, 5.0, 3.0))

    assert found == Strip(low="20.0", width="80.0", median="60.0", ours="40.0")


def test_ours_beyond_the_sample_s_highest_sets_the_scale() -> None:
    """The dot stays on the strip: ours is its right end, and the band shrinks before it."""
    found = strip_of(10.0, 3.0, (1.0, 3.0, 5.0))

    assert found == Strip(low="10.0", width="40.0", median="30.0", ours="100.0")


def test_a_position_is_written_with_one_decimal() -> None:
    found = strip_of(1.0, 3.0, (3.0,))

    assert found == Strip(low="100.0", width="0.0", median="100.0", ours="33.3")


def test_a_sample_with_no_value_has_no_strip() -> None:
    assert strip_of(2.0, 3.0, ()) is None


def test_figures_that_are_all_zero_have_no_strip() -> None:
    """A scale from zero to zero has no width to place anything on."""
    assert strip_of(0.0, 0.0, (0.0, 0.0)) is None

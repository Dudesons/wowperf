# ABOUTME: Unit tests of the cut: what of another guild's kill is read beside our shorter pulls.
# ABOUTME: A moment counts for the share of our pulls still there, and time for that share summed.

import pytest

from wowperf.lab.kill_cut import cut_at


def test_a_moment_counts_for_the_share_of_our_pulls_still_there() -> None:
    """A pull is still there at the very moment it ends: that is when it is lost."""
    cut = cut_at([40, 10, 20, 40])

    assert [cut.share(at) for at in (0, 10, 11, 20, 40, 41)] == [1, 1, 0.75, 0.75, 0.5, 0]


@pytest.mark.parametrize("spent", [5, 30, 40, 1_000])
def test_a_kill_s_time_is_that_share_summed_over_it(spent: int) -> None:
    cut = cut_at([40, 10, 20, 40])

    assert cut.lived(spent) == pytest.approx(sum(cut.share(at) for at in range(1, spent + 1)))


def test_nothing_of_a_kill_counts_where_none_of_our_pulls_came() -> None:
    cut = cut_at([])

    assert (cut.share(0), cut.lived(1_000)) == (0, 0)

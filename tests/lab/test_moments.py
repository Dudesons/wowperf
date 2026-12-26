# ABOUTME: A raider's nights read at tonight's moments: what changes with the pulls' length alone.
# ABOUTME: Pure arithmetic on hand-made pulls, each figure worked out beside it.

from collections.abc import Mapping, Sequence

import pytest

from wowperf.lab.measures import Part, PullKey, Unit, pooled
from wowperf.lab.moments import at_tonights_moments, in_steps, usual_by

A1, A2, B1, B2 = ("a", 1), ("a", 2), ("b", 1), ("b", 2)
Seen = Sequence[tuple[int, float]]


def burst(ms: int) -> list[tuple[int, float]]:
    """100 in the first second, then 10 a second."""
    return [(1_000 * at, 100.0 if at == 1 else 10.0) for at in range(1, ms // 1_000 + 1)]


def read(
    stays: Mapping[PullKey, int], seen: Mapping[PullKey, Seen]
) -> tuple[dict[PullKey, Part], dict[PullKey, Part]]:
    """The parts as they are, and at the moments of night b."""
    raw = {
        pull: Part(sum(amount for _, amount in seen.get(pull, ())), stay)
        for pull, stay in stays.items()
    }
    return raw, at_tonights_moments(raw, stays, seen, "b")


def rate(parts: Mapping[PullKey, Part], night: str) -> float | None:
    return pooled(Unit.PER_SECOND, [part for pull, part in parts.items() if pull[0] == night])


def test_the_same_play_over_longer_pulls_reads_the_same() -> None:
    stays = {A1: 5_000, A2: 5_000, B1: 20_000, B2: 20_000}

    raw, found = read(stays, {pull: burst(stay) for pull, stay in stays.items()})

    # 140 in 5 s and 290 in 20 s: the short night holds the burst and little else.
    assert (rate(raw, "a"), rate(raw, "b")) == (28, 14.5)
    assert rate(found, "a") == pytest.approx(14.5)


def test_tonight_s_figure_does_not_move() -> None:
    stays = {A1: 5_000, A2: 9_000, B1: 7_000, B2: 20_000}

    raw, found = read(
        stays, {A1: burst(5_000), A2: burst(3_000), B1: burst(7_000), B2: burst(9_000)}
    )

    assert rate(found, "b") == pytest.approx(rate(raw, "b"))
    assert rate(found, "a") != pytest.approx(rate(raw, "a"))


def test_a_night_twice_as_strong_reads_twice_as_strong() -> None:
    strong = [(at_ms, 2 * amount) for at_ms, amount in burst(5_000)]

    _, found = read({A1: 5_000, B1: 5_000}, {A1: burst(5_000), B1: strong})

    assert rate(found, "a") == pytest.approx(28)
    assert rate(found, "b") == pytest.approx(56)


def test_pulls_of_one_length_change_nothing() -> None:
    stays = {A1: 5_000, A2: 5_000, B1: 5_000}

    raw, found = read(stays, {A1: burst(5_000), B1: burst(2_000)})

    assert rate(found, "a") == pytest.approx(rate(raw, "a"))


def test_nothing_anywhere_keeps_the_zeros() -> None:
    raw, found = read({A1: 5_000, B1: 9_000}, {})

    assert found == raw


def test_a_night_gone_before_anything_happens_says_nothing() -> None:
    """It never saw the moments tonight's blow came in: a zero would read as doing better."""
    raw, found = read({A1: 1_000, B1: 9_000}, {B1: [(8_000, 1.0)]})

    assert rate(found, "a") is None
    assert rate(found, "b") == pytest.approx(rate(raw, "b"))


def test_what_an_earlier_night_saw_past_tonight_s_last_moment_is_left_out() -> None:
    """Tonight's pull was over by then, so that nothing is what both nights gave in its time."""
    _, found = read({A1: 9_000, B1: 1_000}, {A1: [(8_000, 1.0)]})

    assert (rate(found, "a"), rate(found, "b")) == (0, 0)


def test_what_happens_as_a_pull_ends_or_a_moment_later_counts_for_it() -> None:
    """The log may date a killing blow after the end that is read."""
    stays = {A1: 5_000, B1: 9_000}

    assert usual_by(stays, {A1: [(5_000, 1.0)]}) == {A1: 0.5, B1: 0.5}
    assert usual_by(stays, {A1: [(5_040, 1.0)]}) == {A1: 0.5, B1: 0.5}


def test_a_pull_that_is_not_read_counts_for_nothing() -> None:
    assert usual_by({A1: 5_000}, {A1: [(1_000, 1.0)], A2: [(1_000, 7.0)]}) == {A1: 1.0}


def test_a_stretch_is_told_second_by_second_and_keeps_its_length() -> None:
    found = in_steps([(500, 3_100), (9_000, 9_400)])

    assert found == [(1_500, 1_000), (2_500, 1_000), (3_100, 600), (9_400, 400)]

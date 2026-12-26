# ABOUTME: Unit tests of what a measure is: how its parts pool, how it reads, and its verdict.
# ABOUTME: The verdict is held on gaps that are real, on gaps luck makes, and where none can be.

import random

import pytest

from wowperf.lab.figures import Badge
from wowperf.lab.measures import (
    CHANCE_PERCENT,
    DEALS,
    MEDIANS,
    Better,
    Judgement,
    Measure,
    Part,
    PullKey,
    Unit,
    Verdict,
    deals,
    is_luck,
    judge,
    pooled,
    read_measure,
    value_text,
)


def pulls(night: str, count: int) -> list[PullKey]:
    return [(night, n) for n in range(1, count + 1)]


BEFORE, NOW = pulls("a", 12), pulls("b", 12)
EARLY, LATE = [60 + n for n in range(12)], [200 + n for n in range(12)]
"""Two nights' values in seconds, apart whatever the pull. No two are equal: the median of a
night that holds one value many times stays on it however the pulls are dealt."""


def measure(
    parts: dict[PullKey, Part],
    unit: Unit = Unit.CLOCK,
    better: Better = Better.HIGHER,
    against_kills: bool = False,
) -> Measure:
    return Measure(
        key="pull.loss", label="Moment de la perte", unit=unit, better=better,
        badge=Badge.DERIVED, parts=parts, against_kills=against_kills,
    )


def clocks(before: list[int], now: list[int]) -> dict[PullKey, Part]:
    """One value a pull, in seconds, for the first pulls of each night."""
    return {
        **{pull: Part(1_000 * s) for pull, s in zip(BEFORE, before, strict=False)},
        **{pull: Part(1_000 * s) for pull, s in zip(NOW, now, strict=False)},
    }


@pytest.mark.parametrize("unit", [Unit.CLOCK, Unit.LEVEL])
def test_one_value_a_pull_pools_as_a_median(unit: Unit) -> None:
    assert pooled(unit, [Part(10), Part(90), Part(20)]) == 20


@pytest.mark.parametrize(
    ("unit", "figure"),
    [
        (Unit.PERCENT, 25), (Unit.PER_HUNDRED, 25), (Unit.PER_TEN_MINUTES, 150_000),
        (Unit.PER_SECOND, 250), (Unit.PER_MINUTE, 15_000),
    ],
)
def test_amounts_pool_as_one_rate_over_all_they_are_out_of(unit: Unit, figure: float) -> None:
    """3 out of 12, and not the two pulls' own rates put together."""
    assert pooled(unit, [Part(0, 8), Part(3, 4)]) == figure


@pytest.mark.parametrize("unit", list(Unit))
def test_no_part_or_nothing_to_be_out_of_makes_no_figure(unit: Unit) -> None:
    assert pooled(unit, []) is None
    if unit not in MEDIANS:
        assert pooled(unit, [Part(0, 0)]) is None


@pytest.mark.parametrize(
    ("unit", "value", "text"),
    [
        (Unit.CLOCK, 160_213, "2:40"),
        (Unit.PERCENT, 16.83, "16,8 %"),
        (Unit.LEVEL, 64.27, "64,3 %"),
        (Unit.PER_HUNDRED, 2.68, "2,7"),
        (Unit.PER_TEN_MINUTES, 4.8, "4,8"),
        (Unit.PER_SECOND, 98_412.0, "98,4 k"),
        (Unit.PER_MINUTE, 12.34, "12,3"),
    ],
)
def test_a_figure_is_written_in_its_unit(unit: Unit, value: float, text: str) -> None:
    assert value_text(unit, value) == text


@pytest.mark.parametrize(
    ("better", "verdict"), [(Better.HIGHER, Verdict.BETTER), (Better.LOWER, Verdict.WORSE)]
)
def test_a_gap_no_deal_makes_again_has_a_verdict_by_the_better_side(
    better: Better, verdict: Verdict
) -> None:
    found = judge(measure(clocks(EARLY, LATE), better=better), BEFORE, NOW)

    assert found is not None
    assert found.verdict is verdict
    assert found.chance <= 1


@pytest.mark.parametrize(
    ("before", "now", "verdict"),
    [(EARLY, LATE, Verdict.MORE), (LATE, EARLY, Verdict.LESS), (EARLY, EARLY, Verdict.UNCLEAR)],
)
def test_a_measure_with_no_good_way_to_move_goes_up_or_down(
    before: list[int], now: list[int], verdict: Verdict
) -> None:
    found = judge(measure(clocks(before, now), better=Better.NEITHER), BEFORE, NOW)

    assert found is not None and found.verdict is verdict


def test_a_gap_luck_makes_is_unclear() -> None:
    parts = clocks([60 + 10 * n for n in range(12)], [65 + 10 * n for n in range(12)])

    found = judge(measure(parts), BEFORE, NOW)

    assert found is not None
    assert found.verdict is Verdict.UNCLEAR
    assert found.chance > CHANCE_PERCENT


def test_a_gap_that_exactly_the_last_deal_allowed_makes_is_not_luck() -> None:
    allowed = DEALS * CHANCE_PERCENT // 100

    assert not is_luck(allowed)
    assert is_luck(allowed + 1)


def test_two_nights_with_one_figure_are_unclear_and_every_deal_makes_as_large_a_gap() -> None:
    assert judge(measure(clocks([60] * 12, [60] * 12)), BEFORE, NOW) == Judgement(
        Verdict.UNCLEAR, 100
    )


def test_a_rate_is_judged_on_the_pulls_it_comes_from() -> None:
    """The same two rates, 50 and 10 per 100: spread over twelve pulls the gap is real, and
    held by one pull a night it is not."""
    spread = {
        **{pull: Part(5, 10) for pull in BEFORE},
        **{pull: Part(1, 10) for pull in NOW},
    }
    held_by_one = {BEFORE[0]: Part(60, 120), NOW[0]: Part(12, 120)}

    many = judge(measure(spread, Unit.PER_HUNDRED, Better.LOWER), BEFORE, NOW)
    few = judge(measure(held_by_one, Unit.PER_HUNDRED, Better.LOWER), BEFORE, NOW)

    assert many is not None
    assert many.verdict is Verdict.BETTER
    assert few == Judgement(Verdict.UNCLEAR, 100)


@pytest.mark.parametrize(("before", "now"), [([], [60, 61]), ([60, 61], []), ([], [])])
def test_a_night_with_no_figure_leaves_no_verdict(before: list[int], now: list[int]) -> None:
    assert judge(measure(clocks(before, now)), BEFORE, NOW) is None


def test_the_pulls_without_a_value_are_not_dealt() -> None:
    """One value each night: the only two deals swap them, however many pulls have none."""
    parts = {("a", 1): Part(60_000), ("b", 1): Part(90_000)}

    for before in (2, 20):
        assert judge(measure(parts), pulls("a", before), pulls("b", 20)) == Judgement(
            Verdict.UNCLEAR, 100
        )


@pytest.mark.parametrize("unit", [Unit.PERCENT, Unit.PER_HUNDRED, Unit.PER_TEN_MINUTES])
def test_a_part_out_of_nothing_is_not_dealt(unit: Unit) -> None:
    """A pull out of nothing says no more of a rate than a pull with no part."""
    held_by_one = {("a", 1): Part(1, 10), ("b", 1): Part(3, 10)}
    nothing = {("b", n): Part(0, 0) for n in range(2, 21)}

    assert judge(
        measure({**held_by_one, **nothing}, unit), pulls("a", 2), pulls("b", 20)
    ) == Judgement(Verdict.UNCLEAR, 100)


def test_the_pulls_without_a_value_make_no_verdict_of_their_own() -> None:
    """A phase 2 pulls of 25 reached, then 20 of 27. Dealt with the pulls that never reached
    it, two nights would rarely hold 2 values and 20, and this gap would pass for a real
    one."""
    before, now = pulls("a", 25), pulls("b", 27)
    values = [
        *zip(before, [55, 60], strict=False),
        *zip(now, range(50, 130, 4), strict=False),
    ]

    found = judge(measure({pull: Part(1_000 * s) for pull, s in values}), before, now)

    assert found is not None
    assert found.verdict is Verdict.UNCLEAR


def test_with_nothing_changed_a_phase_few_pulls_reached_is_rarely_given_a_verdict() -> None:
    """The page says about one measure in ten. Both nights draw their values from the same
    spread, and differ only in how many pulls have one: 2 of 25, then 20 of 27."""
    before, now = pulls("a", 25), pulls("b", 27)
    source = random.Random(1)
    verdicts = 0
    for _ in range(100):
        parts = {
            pull: Part(1_000 * source.lognormvariate(3.8, 0.7))
            for pull in (*before[:2], *now[:20])
        }
        found = judge(measure(parts), before, now)
        verdicts += found is not None and found.verdict is not Verdict.UNCLEAR

    assert verdicts <= 20


def test_the_pulls_are_dealt_the_same_way_on_every_run_of_the_lab() -> None:
    """One database gives one page. Within a run the deals are kept, so they are dropped here
    between the two."""
    dealt = deals(3, 5)
    deals.cache_clear()

    assert deals(3, 5) == dealt
    assert len(dealt) == DEALS
    assert {(len(before), len(now)) for before, now in dealt} == {(3, 5)}
    assert {tuple(sorted(before + now)) for before, now in dealt} == {tuple(range(8))}


@pytest.mark.parametrize(
    ("pulls_a_night", "had_it", "verdict"),
    [
        # 9.85 % of the deals: shown as 10, and still a verdict.
        (12, 4, Judgement(Verdict.BETTER, 10)),
        # 10.1 % of them: shown as 11, never as a 10 that has no verdict.
        (15, 4, Judgement(Verdict.UNCLEAR, 11)),
    ],
)
def test_the_chance_shown_is_on_the_same_side_of_the_line_as_the_verdict(
    pulls_a_night: int, had_it: int, verdict: Judgement
) -> None:
    """A thing `had_it` pulls of one night did, and none of the next, the lower the better."""
    before, now = pulls("a", pulls_a_night), pulls("b", pulls_a_night)
    parts = {pull: Part(pull in before[:had_it]) for pull in (*before, *now)}

    assert CHANCE_PERCENT == 10
    assert judge(measure(parts, Unit.PERCENT, Better.LOWER), before, now) == verdict


def test_two_gaps_that_differ_in_the_last_bit_are_one_gap() -> None:
    """3 of 6, then 2 of 9. Of the three deals, two make a gap of five eighteenths: the real
    one, and 1 of 6 against 4 of 9, which floating point writes a last bit short of it."""
    assert 100 * 4 / 9 - 100 * 1 / 6 < 100 * 3 / 6 - 100 * 2 / 9
    before, now = pulls("a", 1), pulls("b", 2)
    parts = {before[0]: Part(3, 6), now[0]: Part(1, 6), now[1]: Part(1, 3)}

    found = judge(measure(parts, Unit.PERCENT), before, now)

    assert found == Judgement(Verdict.UNCLEAR, 67)


def test_a_measure_is_read_on_each_night_and_its_verdict_on_the_two_last() -> None:
    older = pulls("z", 3)
    parts = {**clocks(EARLY, LATE), **{pull: Part(100_000) for pull in older}}

    reading = read_measure(measure(parts), [older, BEFORE, NOW])

    assert reading.nights == ("1:40", "1:06", "3:26")
    assert (reading.before, reading.now) == ("1:06", "3:26")
    assert (reading.verdict, reading.chance) == (Verdict.BETTER, 0)


def test_a_first_night_has_its_figure_and_no_verdict() -> None:
    reading = read_measure(measure(clocks([], LATE)), [NOW])

    assert (reading.nights, reading.before) == (("3:26",), None)
    assert (reading.verdict, reading.chance) == (None, None)


def test_the_kills_have_a_figure_only_where_the_measure_reads_them() -> None:
    kills = pulls("k", 3)
    parts = {**clocks([], LATE), **{pull: Part(100_000) for pull in kills}}

    assert read_measure(measure(parts, against_kills=True), [NOW], kills).kills == "1:40"
    assert read_measure(measure(parts, against_kills=True), [NOW]).kills is None
    assert read_measure(measure(parts), [NOW], kills).kills is None

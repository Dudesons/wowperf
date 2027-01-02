# ABOUTME: What becomes of each point of a note: waiting, judged once, or not judged and why.
# ABOUTME: Each edge is seen on both sides: eight keys, the note's day, luck, and which way.

from datetime import date
from typing import Any

import pytest

from tests.keys.drawn import a_key, a_measure, rows, the_sample
from wowperf.domain.chance import DEALS
from wowperf.domain.report.note import Note, NoteError, NoteStatus, WorkPoint
from wowperf.keys.followed import CHANCE_PERCENT, Followed, Outcome, opening_of
from wowperf.keys.page_model import KeysPage, build_page

DAY = date(2026, 12, 10)
"""The note's day. Key number n of `a_key` is played on the nth of that December."""


def a_page(before: list[float], after: list[float], **fields: Any) -> KeysPage:
    """A page of one measure beside the best, whose median is six. The keys of `before` end on the
    note's day, and those of `after` start on the next."""
    numbers = [*range(11 - len(before), 11), *range(11, 11 + len(after))]
    kind = fields.pop("kind", "best")
    return build_page(rows(
        [a_key(number) for number in numbers],
        [a_measure(number, ours=ours, kind=kind, **fields)
         for number, ours in zip(numbers, before + after, strict=True)],
        [the_sample(kind=kind)],
    ))


def a_note(measure: str | None = "boss.100", why: str = "W", **fields: Any) -> Note:
    return Note(**{
        "status": NoteStatus.VALIDATED, "headline": "H", "summary": "S",
        "work": (WorkPoint(title="T", why=why, measure=measure),), **fields,
    })


def followed(page: KeysPage, **fields: Any) -> Followed:
    found = opening_of("n", page, a_note(**fields), DAY).points[0].followed
    assert found is not None
    return found


LOW = [3.0, 3.2, 3.1, 2.9, 3.0, 3.1, 2.8, 3.2]
HIGH = [5.0, 5.2, 5.1, 4.9, 5.0, 5.1, 4.8, 5.2]


@pytest.mark.parametrize(
    ("before", "after", "outcome"),
    [
        (LOW, HIGH, Outcome.BETTER),
        (HIGH, LOW, Outcome.WORSE),
        # Better is towards the best from above too.
        ([15 - one for one in HIGH], [15 - one for one in LOW], Outcome.WORSE),
        ([15 - one for one in LOW], [15 - one for one in HIGH], Outcome.BETTER),
        (LOW, LOW[::-1], Outcome.UNCLEAR),
        # Past the best, it is the distance that tells: six is their median.
        ([3.0] * 8, [6.5] * 8, Outcome.BETTER),
        ([5.0] * 8, [9.0] * 8, Outcome.WORSE),
        ([5.9] * 8, [8.0] * 8, Outcome.WORSE),
        (LOW, [12.1 - one for one in LOW], Outcome.PASSED),
    ],
    ids=[
        "closer", "further", "further above", "closer from above", "no change",
        "past them and closer", "past them and further", "from near them to further",
        "as far on the other side",
    ],
)
def test_a_point_is_better_where_the_gap_to_the_best_closes(
    before: list[float], after: list[float], outcome: Outcome
) -> None:
    assert followed(a_page(before, after)).outcome is outcome


@pytest.mark.parametrize(
    ("before", "after", "outcome"),
    [
        (8, 7, Outcome.WAITING), (8, 8, Outcome.BETTER), (7, 8, Outcome.TOO_FEW_BEFORE),
        (7, 0, Outcome.TOO_FEW_BEFORE), (8, 0, Outcome.WAITING),
    ],
)
def test_eight_keys_are_needed_on_either_side_of_the_note(
    before: int, after: int, outcome: Outcome
) -> None:
    found = followed(a_page(LOW[:before], HIGH[:after]))

    assert (found.outcome, found.before, found.after) == (outcome, before, after)
    is_judged = outcome is Outcome.BETTER
    assert all(
        (one is not None) is is_judged for one in (found.gap_before, found.gap_after, found.chance)
    )


def test_a_point_is_judged_once_whatever_is_played_next() -> None:
    def judged(found: Followed) -> tuple[object, ...]:
        return found.outcome, found.after, found.gap_before, found.gap_after, found.chance

    once = judged(followed(a_page(LOW, HIGH)))

    assert judged(followed(a_page(LOW, HIGH + [0.0] * 5))) == once


def test_a_key_that_is_not_counted_is_on_neither_side() -> None:
    page = a_page(LOW, HIGH, players=7)

    found = followed(page)

    assert (found.outcome, found.before, found.after) == (Outcome.TOO_FEW_BEFORE, 0, 0)


def test_what_is_judged_is_the_gap_in_the_key_s_own_dungeon() -> None:
    """The same figure everywhere, where the best do less after the note."""
    numbers = range(3, 19)
    page = build_page(rows(
        [a_key(number) for number in numbers],
        [a_measure(number, ours=3.0, kind="best", their_median=6.0 if number <= 10 else 4.5,
                   their_low=2.0) for number in numbers],
        [the_sample(kind="best")],
    ))

    found = followed(page)

    assert found.outcome is Outcome.BETTER
    assert (found.gap_before, found.gap_after) == ("−3", "−1,5")


def test_a_gap_of_shares_is_in_points() -> None:
    shares = {"family": "buff", "their_median": 0.98, "their_low": 0.95, "their_high": 1.0}
    page = a_page([0.94] * 8, [0.97] * 8, **shares)

    found = followed(page, measure="buff.100")

    assert (found.ours, found.theirs) == ("95,5 %", "98 %")
    assert (found.gap_before, found.gap_after) == ("−4", "−1")


@pytest.mark.parametrize(
    ("before", "after", "texts"),
    [
        (4.76, 4.84, ("−1,24", "−1,16")),
        (4.761, 4.764, ("−1,239", "−1,236")),
        (5.5, 6.25, ("−0,5", "0,25")),
        (3.0, 6.0, ("−3", "0")),
    ],
)
def test_two_gaps_a_clear_verdict_sets_apart_never_read_the_same(
    before: float, after: float, texts: tuple[str, str]
) -> None:
    found = followed(a_page([before] * 8, [after] * 8))

    assert found.outcome is Outcome.BETTER
    assert (found.gap_before, found.gap_after) == texts


def test_a_gap_of_shares_has_one_decimal_even_under_a_point() -> None:
    shares = {"family": "buff", "their_median": 0.98, "their_low": 0.95, "their_high": 1.0}

    found = followed(a_page([0.9306] * 8, [0.9706] * 8, **shares), measure="buff.100")

    assert (found.gap_before, found.gap_after) == ("−4,9", "−0,9")


def test_every_key_before_the_note_counts_and_not_eight_of_them() -> None:
    page = a_page([0.0, *LOW, 2.0], HIGH)

    found = followed(page)

    assert (found.before, found.gap_before) == (10, "−3,37")


def test_a_percentage_just_over_the_line_is_not_rounded_onto_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def judged(large: int) -> Followed:
        monkeypatch.setattr("wowperf.keys.followed.as_large", lambda *_: large)
        return followed(a_page(LOW, HIGH))

    at, over = judged(DEALS * CHANCE_PERCENT // 100), judged(DEALS * CHANCE_PERCENT // 100 + 1)

    assert (at.outcome, at.chance) == (Outcome.BETTER, 5)
    assert (over.outcome, over.chance) == (Outcome.UNCLEAR, 6)


def test_beside_both_samples_the_character_s_figure_is_the_one_beside_the_best() -> None:
    numbers = range(3, 11)
    page = build_page(rows(
        [a_key(number) for number in numbers],
        [a_measure(number, kind=kind, their_median=median, ours=ours)
         for number in numbers for kind, median, ours in (("level", 5.5, 4.5), ("best", 6.0, 5.0))],
        [the_sample(), the_sample(kind="best")],
    ))

    opening = opening_of("n", page, a_note(why="{boss.100}"), DAY)

    [point] = opening.points
    assert point.followed is not None
    assert (point.followed.ours, point.followed.theirs, point.followed.tip) == ("5", "6", "best")
    assert point.why[0].text == "5" and opening.tips["boss.100"] == "best"


def test_the_chance_is_never_said_to_be_none() -> None:
    assert followed(a_page(LOW, HIGH)).chance == 1


def test_luck_is_what_more_than_five_deals_in_a_hundred_do() -> None:
    """Of the 12,870 ways to deal them, 7.7 % set at least as many of four apart, and 2.6 % at
    least as many of five."""
    def outcome(had_it: int) -> Followed:
        return followed(a_page([3.0] * 8, [5.0] * had_it + [3.0] * (8 - had_it)))

    four, five = outcome(4), outcome(5)

    assert four.outcome is Outcome.UNCLEAR and four.chance is not None and four.chance > 5
    assert five.outcome is Outcome.BETTER and five.chance is not None and five.chance <= 5


def test_a_draft_is_shown_and_not_judged() -> None:
    page = a_page(LOW, HIGH)

    opening = opening_of("n", page, a_note(status=NoteStatus.DRAFT), DAY)

    assert opening.is_draft
    [point] = opening.points
    assert point.followed is not None
    assert point.followed.outcome is Outcome.DRAFT
    assert point.followed.chance is None


def test_a_point_without_a_measure_is_followed_by_nothing() -> None:
    assert opening_of("n", a_page(LOW, []), a_note(measure=None), DAY).points[0].followed is None


def test_a_measure_beside_the_nearest_alone_is_shown_and_not_judged() -> None:
    found = followed(a_page(LOW, HIGH, kind="level"))

    assert (found.outcome, found.before) == (Outcome.TOO_FEW_BEFORE, 0)
    assert (found.ours, found.theirs, found.tip) == ("4", None, "level")


def test_the_figures_a_note_names_are_the_page_s() -> None:
    opening = opening_of(
        "n", a_page([3.0] * 8, []), a_note(why="{boss.100} contre {boss.100:best}."), DAY
    )

    assert [one.text for one in opening.points[0].why] == ["3", " contre ", "6", "."]


@pytest.mark.parametrize(
    ("fields", "said"),
    [
        ({"measure": "boss.999"}, "follows boss.999, no measure of this page"),
        ({"why": "{boss.999}"}, "names no measure of this page"),
        ({"why": "{boss.100:level}"}, "has no figure from the players near their score"),
    ],
)
def test_a_figure_the_page_does_not_have_is_refused(fields: dict[str, str], said: str) -> None:
    with pytest.raises(NoteError, match=said):
        opening_of("n", a_page(LOW, []), a_note(**fields), DAY)

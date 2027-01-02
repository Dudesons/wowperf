# ABOUTME: The night page's opening as a model: the two notes, the earlier nights, the groups.
# ABOUTME: Its order is the page's, and nothing in it is computed: the measures already were.

import pytest

from tests.lab.openings import measures, note, reading
from wowperf.lab.figures import Spread
from wowperf.lab.measures import Verdict
from wowperf.lab.night_model import KeyFigures
from wowperf.lab.notes import NoteStatus, Piece, WorkPoint
from wowperf.lab.opening_model import (
    COVERED_SENTENCE,
    LINE_SENTENCE,
    PLAN_SENTENCE,
    build_opening,
)

BEST = reading("pull.best", "50,0 %", "40,0 %", "30,0 %")
LOSS = reading("pull.loss", "2:00", "2:10", "2:20", verdict=Verdict.UNCLEAR, chance=40)
WAVES = reading("death.1.900", "4,0", "5,0", "1,0", kills="0,5", verdict=Verdict.BETTER, chance=3)
CONTACT = reading("death.1.901", "1,0", "1,0", "6,0", verdict=Verdict.WORSE, chance=1)
VENOM = reading("death.1.902", None, None, "2,0")
NIGHT = measures(BEST, LOSS, WAVES, CONTACT, VENOM, kills=12, is_record=True)


def spread(median: str) -> Spread:
    return Spread(median=median, low="0:01", high="9:59", count=3)


OLDER = KeyFigures(
    pulls=20, kills=0, best_wipe="50,0", duration=spread("3:00"), first_death=spread("1:00"),
    lost_at=spread("2:00"),
)
PREVIOUS = KeyFigures(
    pulls=1, kills=1, best_wipe=None, duration=spread("4:00"), first_death=None, lost_at=None
)
EARLIER = (OLDER, PREVIOUS)


def test_the_measures_are_grouped_by_verdict_and_the_best_wipe_is_in_no_group() -> None:
    opening = build_opening(NIGHT, EARLIER, None, None)

    assert [(group.verdict, group.readings) for group in opening.groups] == [
        (Verdict.BETTER, (WAVES,)), (Verdict.WORSE, (CONTACT,)), (Verdict.UNCLEAR, (LOSS,)),
        (None, (VENOM,)),
    ]


def test_a_night_that_is_not_over_has_its_figures_and_no_verdict() -> None:
    before = note(WorkPoint(title="Tenir", why="-", measure="pull.loss"))

    opening = build_opening(NIGHT, EARLIER, None, before, is_over=False)

    [group] = opening.groups
    unjudged = {"verdict": None, "chance": None}
    assert not opening.is_over
    assert group.verdict is None
    assert group.readings == tuple(
        each.model_copy(update=unjudged) for each in (LOSS, WAVES, CONTACT, VENOM)
    )
    assert opening.tips == group.readings
    assert opening.followed[0].reading == LOSS.model_copy(update=unjudged)


def test_a_group_with_no_measure_is_not_one() -> None:
    opening = build_opening(measures(BEST, LOSS), EARLIER, None, None)

    assert [group.verdict for group in opening.groups] == [Verdict.UNCLEAR]


def test_the_earlier_nights_come_nearest_first_with_a_dash_for_what_they_lack() -> None:
    nearest, oldest = build_opening(NIGHT, EARLIER, None, None).earlier

    assert (nearest.night.report_code, oldest.night.report_code) == ("n2", "n1")
    assert (nearest.pulls, nearest.kills, nearest.best_wipe) == ("1", "1", "—")
    assert (nearest.duration, nearest.first_death, nearest.lost_at) == ("4:00", "—", "—")
    assert (oldest.best_wipe, oldest.first_death, oldest.lost_at) == ("50,0 %", "1:00", "2:00")


def test_every_earlier_night_needs_its_figures() -> None:
    with pytest.raises(ValueError):
        build_opening(NIGHT, (OLDER,), None, None)


def test_a_first_night_has_no_earlier_night_and_no_verdict() -> None:
    first = measures(reading("pull.best", "30,0 %"), reading("pull.loss", "2:20"))

    opening = build_opening(first, (), None, None)

    assert opening.earlier == ()
    assert [group.verdict for group in opening.groups] == [None]


def test_without_a_note_the_opening_says_nothing_of_one() -> None:
    opening = build_opening(NIGHT, EARLIER, None, None)

    assert (opening.status, opening.headline) == (None, None)
    assert (opening.summary, opening.work, opening.followed) == ((), (), ())
    assert (opening.kills, opening.is_record) == (12, True)


def test_a_note_s_points_keep_their_order_and_carry_their_measure() -> None:
    tonight = note(
        WorkPoint(title="Le contact", why="Il tue {death.1.901} fois.", measure="death.1.901"),
        WorkPoint(title="Le placement", why="Le raid se resserre."),
        status=NoteStatus.DRAFT, summary="Le boss est à {pull.best}, contre {pull.best:before}.",
    )

    opening = build_opening(NIGHT, EARLIER, tonight, None)

    assert (opening.status, opening.headline) == (NoteStatus.DRAFT, "La deuxième série tient")
    assert opening.summary == (
        Piece(text="Le boss est à "), Piece(text="30,0 %", key="pull.best"),
        Piece(text=", contre "), Piece(text="40,0 %", key="pull.best", side="before"),
        Piece(text="."),
    )
    contact, placement = opening.work
    assert (contact.title, contact.reading) == ("Le contact", CONTACT)
    assert contact.why[1] == Piece(text="6,0", key="death.1.901")
    assert (placement.title, placement.reading) == ("Le placement", None)


def test_last_night_s_points_carry_what_their_measure_has_become() -> None:
    before = note(
        WorkPoint(title="Les vagues", why="-", measure="death.1.900"),
        WorkPoint(title="La phase", why="-", measure="phase.2.time"),
        WorkPoint(title="Le placement", why="-"),
    )

    opening = build_opening(NIGHT, EARLIER, None, before)

    assert [(point.title, point.is_measured, point.reading) for point in opening.followed] == [
        ("Les vagues", True, WAVES),
        # Its measure is not one of the night's readings.
        ("La phase", True, None),
        ("Le placement", False, None),
    ]


@pytest.mark.parametrize(
    ("measure", "is_passed"),
    [
        # The phase is still reached and its time no longer measured: the pulls get past it.
        ("phase.2.time", True),
        # No pull reached the third, the second's time is there, and the last is no phase's.
        ("phase.3.time", False),
        ("phase.4.time", False),
        ("death.2.7", False),
    ],
)
def test_a_followed_time_the_raid_now_passes_is_told_from_a_missing_one(
    measure: str, is_passed: bool
) -> None:
    night = measures(
        BEST, reading("phase.2.reached", "20,0 %", "80,0 %"),
        reading("phase.4.reached", "0,0 %", "20,0 %"), reading("phase.4.time", None, "0:10"),
    )
    before = note(WorkPoint(title="La phase", why="-", measure=measure))

    [point] = build_opening(night, EARLIER, None, before).followed

    assert point.is_passed is is_passed


def test_what_a_moment_is_opens_on_its_measure_whatever_the_phase() -> None:
    """Its label cannot say it, and no other measure has the words."""
    covered = (reading("covered.1", "70,0 %"), reading("covered", "70,0 %"))
    opening = build_opening(
        measures(*covered, reading("pull.loss", "2:20"), reading("eggs.lost.1", "3,0 %")),
        (), None, None,
    )

    assert opening.sentences == {"covered.1": COVERED_SENTENCE, "covered": COVERED_SENTENCE}
    assert not any(letter.isdigit() for letter in COVERED_SENTENCE)


def test_a_measure_of_the_plan_says_what_it_counts_and_a_line_s_what_it_was_read_with() -> None:
    keys = ("plan.1", "plan.12", "plan", "plan.rallying", "plan.dome_two")
    opening = build_opening(measures(*(reading(key, "70,0 %") for key in keys)), (), None, None)

    assert opening.sentences == {
        "plan.1": PLAN_SENTENCE, "plan.12": PLAN_SENTENCE, "plan": PLAN_SENTENCE,
        "plan.rallying": LINE_SENTENCE, "plan.dome_two": LINE_SENTENCE,
    }
    assert not any(letter.isdigit() for letter in PLAN_SENTENCE + LINE_SENTENCE)
    # The key does not say which of the two plans names the line, and the two are read apart.
    assert LINE_SENTENCE.endswith(
        "Pour une ligne du plan de la soirée, les soirées d'avant sont lues avec le même plan, "
        "qu'elles l'aient eu ou non. Une ligne du plan de la prochaine n'est lue que sur celle-ci "
        ": c'est d'où elle part."
    )


def test_the_best_wipe_has_a_tooltip_only_where_a_note_names_it() -> None:
    named = (
        build_opening(NIGHT, EARLIER, note(summary="{pull.best}"), None),
        build_opening(NIGHT, EARLIER, note(WorkPoint(title="-", why="{pull.best}")), None),
        build_opening(NIGHT, EARLIER, note(WorkPoint(title="-", why="-", measure="pull.best")),
                      None),
        build_opening(NIGHT, EARLIER, None,
                      note(WorkPoint(title="-", why="-", measure="pull.best"))),
    )

    assert all(opening.tips == NIGHT.readings for opening in named)
    assert build_opening(NIGHT, EARLIER, None, None).tips == NIGHT.readings[1:]

# ABOUTME: Unit tests for a pull's phase windows and its reach, held to the core's phase rule.
# ABOUTME: Transitions that go back, ids the list lacks, no phases, and the three outcomes.

import pytest

from wowperf.domain.phase_windows import phase_at
from wowperf.domain.phases import Phase, PhaseTransition
from wowperf.lab.reach import Outcome, PhaseWindow, Reach, phase_windows, reach_of

PHASES = (
    Phase(id=1, name="Stage One"),
    Phase(id=2, name="Stage Two"),
    Phase(id=3, name="Intermission", is_intermission=True),
)
START, END = 1_000_000, 1_300_000


def moves(*pairs: tuple[int, int]) -> tuple[PhaseTransition, ...]:
    """Transitions as (phase id, ms into the pull) pairs, report-relative as the log has them."""
    return tuple(PhaseTransition(id=phase, start_ms=START + at) for phase, at in pairs)


# Back and forth; listed out of time order; two at one instant; one a millisecond before
# the end. Each starts at the pull's start, as every measured transition list does.
TRANSITION_LISTS = [
    moves((1, 0), (2, 100_000), (1, 150_000), (2, 200_000)),
    moves((2, 100_000), (1, 0), (3, 250_000)),
    moves((1, 0), (2, 100_000), (3, 100_000)),
    moves((1, 0), (2, 299_999)),
]


def test_transitions_that_go_back_give_one_window_each_in_time_order() -> None:
    windows = phase_windows(
        PHASES, moves((1, 0), (2, 100_000), (1, 150_000), (2, 200_000)), END
    )

    assert windows == (
        PhaseWindow(
            phase_id=1, name="Stage One", is_intermission=False,
            start_ms=START, end_ms=START + 100_000,
        ),
        PhaseWindow(
            phase_id=2, name="Stage Two", is_intermission=False,
            start_ms=START + 100_000, end_ms=START + 150_000,
        ),
        PhaseWindow(
            phase_id=1, name="Stage One", is_intermission=False,
            start_ms=START + 150_000, end_ms=START + 200_000,
        ),
        PhaseWindow(
            phase_id=2, name="Stage Two", is_intermission=False,
            start_ms=START + 200_000, end_ms=END,
        ),
    )


def test_windows_are_read_by_time_not_by_their_order_in_the_list() -> None:
    windows = phase_windows(PHASES, moves((2, 100_000), (1, 0), (3, 200_000)), END)

    assert [window.phase_id for window in windows] == [1, 2, 3]
    assert windows[2].is_intermission


def test_a_phase_the_list_lacks_keeps_its_window_with_no_name() -> None:
    windows = phase_windows(PHASES, moves((1, 0), (9, 100_000)), END)

    assert windows[1] == PhaseWindow(
        phase_id=9, name=None, is_intermission=False, start_ms=START + 100_000, end_ms=END
    )


@pytest.mark.parametrize(
    ("phases", "transitions"), [((), moves((1, 0))), (PHASES, ())]
)
def test_a_boss_whose_log_names_no_phase_or_no_transition_has_no_window(
    phases: tuple[Phase, ...], transitions: tuple[PhaseTransition, ...]
) -> None:
    assert phase_windows(phases, transitions, END) == ()


def test_two_transitions_at_one_instant_leave_the_later_listed_one() -> None:
    windows = phase_windows(PHASES, moves((1, 0), (2, 100_000), (3, 100_000)), END)

    assert [(w.phase_id, w.start_ms - START, w.end_ms - START) for w in windows] == [
        (1, 0, 100_000), (3, 100_000, 300_000),
    ]


def test_a_transition_at_the_pull_s_end_or_after_it_opens_no_window() -> None:
    windows = phase_windows(PHASES, moves((1, 0), (2, 300_000), (3, 400_000)), END)

    assert [(window.phase_id, window.end_ms) for window in windows] == [(1, END)]


@pytest.mark.parametrize("transitions", TRANSITION_LISTS)
def test_every_instant_lies_in_the_window_of_the_phase_the_core_places_it_in(
    transitions: tuple[PhaseTransition, ...],
) -> None:
    windows = phase_windows(PHASES, transitions, END)

    for instant in range(START, END, 500):
        inside = [w.phase_id for w in windows if w.start_ms <= instant < w.end_ms]
        core = phase_at(PHASES, transitions, instant)
        assert inside == ([] if core is None else [core.id]), instant


def test_a_wipe_with_a_loss_is_lost_at_its_loss_in_the_phase_it_was_in() -> None:
    reach = reach_of(False, START, END, START + 180_000, PHASES, moves((1, 0), (2, 174_000)))

    assert reach == Reach(
        outcome=Outcome.LOST, reach_ms=180_000, phase_id=2, phase_name="Stage Two",
        since_phase_ms=6_000,
    )


def test_a_wipe_with_no_loss_was_reset_and_reaches_its_end() -> None:
    reach = reach_of(False, START, END, None, PHASES, moves((1, 0)))

    assert reach == Reach(
        outcome=Outcome.RESET, reach_ms=300_000, phase_id=1, phase_name="Stage One",
        since_phase_ms=300_000,
    )


def test_a_kill_reaches_its_end_even_where_a_loss_is_given() -> None:
    reach = reach_of(True, START, END, START + 50_000, PHASES, moves((1, 0), (2, 174_000)))

    assert reach == Reach(
        outcome=Outcome.KILL, reach_ms=300_000, phase_id=2, phase_name="Stage Two",
        since_phase_ms=126_000,
    )


def test_a_loss_at_the_instant_a_phase_opens_belongs_to_the_new_phase() -> None:
    reach = reach_of(False, START, END, START + 174_000, PHASES, moves((1, 0), (2, 174_000)))

    assert (reach.phase_id, reach.since_phase_ms) == (2, 0)


def test_the_phase_at_the_loss_is_not_the_last_phase_the_pull_reached() -> None:
    """Fights 16 and 19 of 17 December: lost in Stage One, then died on into Stage Two."""
    reach = reach_of(False, START, END, START + 137_500, PHASES, moves((1, 0), (2, 174_000)))

    assert (reach.phase_id, reach.phase_name) == (1, "Stage One")


def test_a_loss_after_the_pull_went_back_reads_the_phase_it_went_back_to() -> None:
    reach = reach_of(
        False, START, END, START + 160_000, PHASES, moves((1, 0), (2, 100_000), (1, 150_000))
    )

    assert (reach.phase_id, reach.since_phase_ms) == (1, 10_000)


def test_a_phase_the_list_lacks_keeps_its_id_and_no_name() -> None:
    reach = reach_of(False, START, END, START + 150_000, PHASES, moves((1, 0), (9, 100_000)))

    assert (reach.phase_id, reach.phase_name, reach.since_phase_ms) == (9, None, 50_000)


@pytest.mark.parametrize(
    ("phases", "transitions"),
    [((), moves((1, 0))), (PHASES, ()), (PHASES, moves((2, 100_000)))],
)
def test_no_phase_is_named_where_the_log_names_none_at_that_moment(
    phases: tuple[Phase, ...], transitions: tuple[PhaseTransition, ...]
) -> None:
    reach = reach_of(False, START, END, START + 50_000, phases, transitions)

    assert reach.reach_ms == 50_000
    assert (reach.phase_id, reach.phase_name, reach.since_phase_ms) == (None, None, None)


@pytest.mark.parametrize("transitions", TRANSITION_LISTS)
def test_the_phase_reached_is_the_one_the_core_places_the_moment_in(
    transitions: tuple[PhaseTransition, ...],
) -> None:
    for at in range(0, 300_001, 500):
        reach = reach_of(False, START, END, START + at, PHASES, transitions)
        core = phase_at(PHASES, transitions, START + at)
        assert reach.phase_id == (None if core is None else core.id), at

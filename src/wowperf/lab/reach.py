# ABOUTME: How far one pull got: its phase windows as the log names them, and its outcome.
# ABOUTME: Pure judgements read at load by the core's phase rule; the lab's SQL only counts them.

from collections.abc import Sequence
from enum import StrEnum

from wowperf.domain.base import Frozen
from wowperf.domain.phases import Phase, PhaseTransition


class Outcome(StrEnum):
    """How a pull ended (`docs/plans/2026-12-20-lab-across-nights-design.md` section 3).

    LOST is a wipe with a loss. RESET is a wipe abandoned before its loss, with no fourth
    death and no call. KILL is the boss's death, whatever deaths came before it.
    """

    LOST = "lost"
    RESET = "reset"
    KILL = "kill"


class PhaseWindow(Frozen):
    """One stretch of a pull spent in one phase, in report-relative milliseconds as `ts` is.

    `name` is None where the transition names an id the encounter's phase list lacks:
    the page reads it « phase inconnue » rather than guess.
    """

    phase_id: int
    name: str | None
    is_intermission: bool
    start_ms: int
    end_ms: int


class Reach(Frozen):
    """How far a pull got.

    `reach_ms` counts from the pull's start: the loss on a lost pull, the pull's end on a
    reset or a kill. The phase fields are None where the log names no phase at that moment.
    """

    outcome: Outcome
    reach_ms: int
    phase_id: int | None
    phase_name: str | None
    since_phase_ms: int | None


def _by_time(transitions: Sequence[PhaseTransition]) -> list[PhaseTransition]:
    # A stable sort: of two transitions at one instant, the later-listed one comes last
    # and wins, as it does in `phase_at`.
    return sorted(transitions, key=lambda transition: transition.start_ms)


def phase_windows(
    phases: Sequence[Phase], transitions: Sequence[PhaseTransition], end_ms: int
) -> tuple[PhaseWindow, ...]:
    """The pull cut at its transitions, read by time as `domain/phase_windows.phase_at` reads
    them: a transition list is not a ladder, so a phase may open more than once.

    Each window runs from its transition to the next one, or to the pull's end. A window
    of no length is dropped: two transitions at one instant leave the later-listed one's,
    and a transition at or after the pull's end opens nothing. A boss whose log names no
    phase, or no transition, has no window.
    """
    if not phases or not transitions:
        return ()
    by_id = {phase.id: phase for phase in phases}
    ordered = _by_time(transitions)
    windows: list[PhaseWindow] = []
    for index, transition in enumerate(ordered):
        following = ordered[index + 1].start_ms if index + 1 < len(ordered) else end_ms
        closes = min(following, end_ms)
        if closes <= transition.start_ms:
            continue
        phase = by_id.get(transition.id)
        windows.append(
            PhaseWindow(
                phase_id=transition.id,
                name=None if phase is None else phase.name,
                is_intermission=phase is not None and phase.is_intermission,
                start_ms=transition.start_ms,
                end_ms=closes,
            )
        )
    return tuple(windows)


def reach_of(
    kill: bool,
    start_ms: int,
    end_ms: int,
    loss_ms: int | None,
    phases: Sequence[Phase],
    transitions: Sequence[PhaseTransition],
) -> Reach:
    """How far the pull got, and the phase it was in at that moment.

    A kill reaches its end whatever deaths came before it; a wipe with no loss was reset,
    and reaches its end too. `loss_ms` is report-relative, as a death's `ts` is.

    The phase is the one the latest transition at or before the moment names, by
    `phase_at`'s rule, so a loss at the very instant a transition opens belongs to the new
    phase. `phase_at` answers None for an id the encounter's list lacks; here the id is
    kept with no name, as the windows keep it, so the rule is read here rather than called.
    """
    if kill:
        outcome, instant = Outcome.KILL, end_ms
    elif loss_ms is None:
        outcome, instant = Outcome.RESET, end_ms
    else:
        outcome, instant = Outcome.LOST, loss_ms
    opened = [t for t in _by_time(transitions) if t.start_ms <= instant] if phases else []
    if not opened:
        return Reach(
            outcome=outcome, reach_ms=instant - start_ms, phase_id=None, phase_name=None,
            since_phase_ms=None,
        )
    current = opened[-1]
    names = {phase.id: phase.name for phase in phases}
    return Reach(
        outcome=outcome,
        reach_ms=instant - start_ms,
        phase_id=current.id,
        phase_name=names.get(current.id),
        since_phase_ms=instant - current.start_ms,
    )

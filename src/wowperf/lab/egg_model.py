# ABOUTME: The eggs' sections of the night and boss pages: the facts read, and the pure builders.
# ABOUTME: Python counts, places and formats every figure; the templates write every sentence.

from collections import Counter
from collections.abc import Iterable
from enum import StrEnum

from wowperf.domain.base import Frozen
from wowperf.lab.egg_rules import EggRule
from wowperf.lab.eggs import EggCause, EggOutcome

HABIT_MIN = 4
"""The located pickups a carrier needs over the night before a quarter is called theirs
(design `2026-12-22-lab-eggs-design.md` section 6.7)."""


class EggFacts(Frozen):
    """One stored egg, its carrier named, its times in ms from its pull's start."""

    report_code: str
    fight_id: int
    series: int
    carrier: str | None
    applied_ms: int | None
    pickup_ms: int | None
    pickup_x: float | None
    pickup_y: float | None
    quarter: str | None
    also_quarters: tuple[str, ...]
    end_ms: int
    outcome: EggOutcome
    cause: EggCause | None


class ViperFacts(Frozen):
    """The adds of the boss's viper id that arrived in one pull's first Stage One, by the
    loss."""

    report_code: str
    fight_id: int
    arrived: int


class EggRows(Frozen):
    """Everything a page's eggs section reads: the boss's entry, its eggs and its vipers."""

    rule: EggRule
    eggs: tuple[EggFacts, ...] = ()
    vipers: tuple[ViperFacts, ...] = ()


class HabitState(StrEnum):
    SET = "set"
    TIE = "tie"
    FEW = "few"


class Habit(Frozen):
    """A carrier's habitual quarter over one night: set, tied between quarters, or not
    read from fewer than `HABIT_MIN` located pickups."""

    state: HabitState
    quarter: str | None
    pickups: int


def is_carried(egg: EggFacts) -> bool:
    """Whether someone took the egg. A carry still in hand at the loss is a carry and a
    pickup: only the outcomes leave it out, since none was read (design section 6.1)."""
    return egg.carrier is not None


def habits(eggs: Iterable[EggFacts]) -> dict[str, Habit]:
    """Each carrier's habit over `eggs`, one night's, both series together."""
    located: dict[str, Counter[str]] = {}
    for egg in eggs:
        if not is_carried(egg) or egg.carrier is None:
            continue
        counts = located.setdefault(egg.carrier, Counter())
        if egg.quarter is not None:
            counts[egg.quarter] += 1
    found: dict[str, Habit] = {}
    for carrier, counts in located.items():
        pickups = sum(counts.values())
        ranked = counts.most_common()
        if pickups < HABIT_MIN:
            found[carrier] = Habit(state=HabitState.FEW, quarter=None, pickups=pickups)
        elif len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
            found[carrier] = Habit(state=HabitState.TIE, quarter=None, pickups=pickups)
        else:
            found[carrier] = Habit(state=HabitState.SET, quarter=ranked[0][0], pickups=pickups)
    return found


def in_habit(egg: EggFacts, habit: Habit | None) -> bool | None:
    """Whether a pickup is in its carrier's habitual quarter, or on the line with it. None
    for a pickup with no position, or a carrier with no habitual quarter."""
    if egg.quarter is None or habit is None or habit.state is not HabitState.SET:
        return None
    return habit.quarter == egg.quarter or habit.quarter in egg.also_quarters

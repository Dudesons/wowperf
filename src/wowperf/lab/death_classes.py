# ABOUTME: How a death came, as the lab's pages say it: a deadly mechanic, one shot, or how fast.
# ABOUTME: Pure: a stored kind and the time the last of the life took in, one class out.

from collections.abc import Iterable
from enum import StrEnum

from wowperf.domain.analysis import death_kinds
from wowperf.domain.analysis.death_kinds import (
    FAST_TENTHS,
    ONE_HIT_SHARE,
    WINDOW_MS,
    WINDOW_SHARE,
    DeathKind,
    tenths,
)
from wowperf.domain.base import Frozen
from wowperf.lab.falls import LabKind


class DeathClass(StrEnum):
    """What the pages say of a death. A burst is one of two classes, by its time."""

    SCRIPTED = "scripted"
    ONE_SHOT = "one_shot"
    UNDER_ONE = "under_one"
    ONE_TO_THREE = "one_to_three"
    OVER_THREE = "over_three"
    FALL = "fall"
    UNJUDGED = "unjudged"


CLASS_ORDER = tuple(DeathClass)
"""The order the pages draw the classes in: from what leaves no time to what leaves the most,
then the fall, then the unknown."""


class DeathSpeed(Frozen):
    """How the last of a life went: in how many hits, and over how many seconds, to a tenth.
    `took` is None where those hits landed at the same instant."""

    hits: int
    took: str | None


def death_speed(took_ms: int | None, hits: int | None) -> DeathSpeed | None:
    """The speed of a death as the page writes it; None for a death with no time, as one judged
    on its killing blow alone."""
    if took_ms is None or hits is None:
        return None
    whole, tenth = divmod(tenths(took_ms), 10)
    return DeathSpeed(hits=hits, took=f"{whole},{tenth}" if whole or tenth else None)


def death_class(kind: LabKind, took_ms: int | None) -> DeathClass:
    """The class of a death of the stored `kind` that took `took_ms`. The line at a second is
    drawn on the figure the page writes. A burst with no time is unknown, never guessed. The
    rule is the core's, for every kind the core has; the fall is the lab's own."""
    if kind is LabKind.FALL:
        return DeathClass.FALL
    return DeathClass(death_kinds.death_class(DeathKind(kind.value), took_ms).value)


class ClassCount(Frozen):
    death_class: DeathClass
    count: int


def class_counts(classes: Iterable[DeathClass], reads_falls: bool) -> tuple[ClassCount, ...]:
    """Every class with its count. The unknown only when some death is in it, and the fall
    only on a boss whose `[wipe_call]` reads falls."""
    found = list(classes)
    counts = tuple(ClassCount(death_class=each, count=found.count(each)) for each in CLASS_ORDER)
    hidden_at_zero = {DeathClass.UNJUDGED}
    if not reads_falls:
        hidden_at_zero.add(DeathClass.FALL)
    return tuple(c for c in counts if c.count or c.death_class not in hidden_at_zero)


def classes_found(classes: Iterable[DeathClass]) -> tuple[ClassCount, ...]:
    """The classes some death is in, each with its count: the parts of a bar, or a line."""
    return tuple(c for c in class_counts(classes, reads_falls=True) if c.count)


class ClassRules(Frozen):
    """The lines the classes are drawn at, as the pages state them."""

    one_hit_percent: int
    window_percent: int
    fast_seconds: int
    window_seconds: int


CLASS_RULES = ClassRules(
    one_hit_percent=round(100 * ONE_HIT_SHARE),
    window_percent=round(100 * WINDOW_SHARE),
    fast_seconds=FAST_TENTHS // 10,
    window_seconds=WINDOW_MS // 1000,
)

# ABOUTME: What a measure of our pulls is: how its parts pool, how it reads, and its verdict.
# ABOUTME: Pure: every measure of the lab, a mechanic's included, is judged by this one rule.

import math
import random
from collections.abc import Mapping, Sequence
from enum import StrEnum
from functools import lru_cache
from statistics import median
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.figures import Badge, clock, per_second_text, percent_text
from wowperf.lab.nights import Night

PullKey = tuple[str, int]
"""A pull, by its report's code and its fight id."""

DEALS = 2_000
"""How many times the two nights' pulls are dealt to them at random (design
`2026-12-22-lab-any-boss-design.md` section 7)."""

CHANCE_PERCENT = 10
"""A gap is luck when more than this share of the deals make one as large."""

SEED = 20_261_222
"""The deals' seed, fixed so that the same database gives the same page."""


class Unit(StrEnum):
    """What a measure's figure is, which says how its parts pool.

    CLOCK is a moment or a length in ms and LEVEL a share in percent, one per pull, pooled as a
    median. The five others are an amount and what it is out of, pooled as a rate: a PERCENT,
    a count PER_HUNDRED, a count PER_MINUTE or PER_TEN_MINUTES of so many ms, or an amount
    PER_SECOND of them.
    """

    CLOCK = "clock"
    LEVEL = "level"
    PERCENT = "percent"
    PER_HUNDRED = "per_hundred"
    PER_MINUTE = "per_minute"
    PER_TEN_MINUTES = "per_ten_minutes"
    PER_SECOND = "per_second"


MEDIANS = frozenset({Unit.CLOCK, Unit.LEVEL})
"""The units whose figure is the median of the pulls', and not a rate."""

SCALE = {
    Unit.PERCENT: 100, Unit.PER_HUNDRED: 100, Unit.PER_MINUTE: 60_000,
    Unit.PER_TEN_MINUTES: 600_000, Unit.PER_SECOND: 1_000,
}
"""What a rate is multiplied by to be read in its unit."""


class Better(StrEnum):
    """Which way a measure improves. NEITHER is one that moves without getting better or worse,
    as how often a raider presses a spell: a raider's page has some, a night's has none."""

    HIGHER = "higher"
    LOWER = "lower"
    NEITHER = "neither"


class Part(NamedTuple):
    """What one pull gives a measure: an amount, and what it is out of where it is a rate."""

    amount: float
    out_of: float = 1


class Measure(Frozen):
    """One figure read on every pull that has it (design section 6).

    `key` names it in the measures file and in a note, and `label` on the page, in French.
    `parts` holds one part per pull; a pull it says nothing of has none. `against_kills` says
    the kills of other guilds are measured too.
    """

    key: str
    label: str
    unit: Unit
    better: Better
    badge: Badge
    parts: Mapping[PullKey, Part]
    against_kills: bool = False


class MeasuredAbility(Frozen):
    """An ability whose deaths are measured, in the phase it killed in. `key` is that measure's.
    `phase` is what the raid calls the phase, None with `phase_id` on a boss that names none."""

    key: str
    ability_id: int
    name: str | None
    phase_id: int | None
    phase: str | None


def pooled(unit: Unit, parts: Sequence[Part]) -> float | None:
    """The figure `parts` make together, or None where they say nothing."""
    if not parts or (unit not in MEDIANS and not sum(part.out_of for part in parts)):
        return None
    return _figure(unit, parts)


def _figure(unit: Unit, parts: Sequence[Part]) -> float:
    """The figure of parts that say something: at least one, and for a rate not all out of
    nothing."""
    if unit in MEDIANS:
        return median(part.amount for part in parts)
    return SCALE[unit] * sum(part.amount for part in parts) / sum(part.out_of for part in parts)


def value_text(unit: Unit, value: float) -> str:
    """A figure as the page and a note state it: "2:41", "16,8 %", "98,4 k" for an amount a
    second, or "4,8" for a count whose label says what it is out of."""
    if unit is Unit.CLOCK:
        return clock(value)
    if unit is Unit.PER_SECOND:
        return per_second_text(value)
    shown = percent_text(value)
    return f"{shown} %" if unit in (Unit.PERCENT, Unit.LEVEL) else shown


class Verdict(StrEnum):
    """How a night compares with the one before it. UNCLEAR is a gap that luck could make,
    which does not say that nothing changed. MORE and LESS are a measure's that has no good way
    to move."""

    BETTER = "better"
    WORSE = "worse"
    MORE = "more"
    LESS = "less"
    UNCLEAR = "unclear"


class Judgement(NamedTuple):
    """A verdict, and the percentage of the deals that made a gap as large, rounded up so that
    the figure shown is on the same side of `CHANCE_PERCENT` as the verdict."""

    verdict: Verdict
    chance: int


@lru_cache(maxsize=64)
def deals(before: int, now: int) -> tuple[tuple[tuple[int, ...], tuple[int, ...]], ...]:
    """`DEALS` ways to deal `before + now` pulls, by index, to a night of `before` pulls and
    one of `now`. Measures that have as many values on each night are judged on the same
    deals."""
    source = random.Random(SEED)
    pulls = range(before + now)
    dealt = []
    for _ in range(DEALS):
        order = source.sample(pulls, len(pulls))
        dealt.append((tuple(order[:before]), tuple(order[before:])))
    return tuple(dealt)


def is_luck(as_large: int) -> bool:
    """Whether luck explains a gap, `as_large` of the deals making one as large."""
    return 100 * as_large > CHANCE_PERCENT * DEALS


def _parts_of(measure: Measure, pulls: Sequence[PullKey]) -> list[Part]:
    """What `pulls` give the measure: a pull with no part, or with one out of nothing, has no
    value and is left out."""
    return [
        part for pull in pulls if (part := measure.parts.get(pull)) is not None and part.out_of
    ]


def judge(
    measure: Measure, before: Sequence[PullKey], now: Sequence[PullKey]
) -> Judgement | None:
    """The measure tonight against the night before (design section 7).

    The pulls of both nights that have a value are dealt to the two at random, each night
    keeping as many as it had. The gap between the nights stands where at most
    `CHANCE_PERCENT` of the deals make one as large. None where a night has no value.
    """
    earlier, later = _parts_of(measure, before), _parts_of(measure, now)
    if not earlier or not later:
        return None

    def gap(first: Sequence[Part], second: Sequence[Part]) -> float:
        return _figure(measure.unit, second) - _figure(measure.unit, first)

    real = gap(earlier, later)
    parts = [*earlier, *later]
    as_large = 0
    for first, second in deals(len(earlier), len(later)):
        found = abs(gap([parts[i] for i in first], [parts[i] for i in second]))
        as_large += found > abs(real) or math.isclose(found, abs(real), abs_tol=1e-9)
    chance = math.ceil(100 * as_large / DEALS)
    if is_luck(as_large):
        return Judgement(Verdict.UNCLEAR, chance)
    if measure.better is Better.NEITHER:
        return Judgement(Verdict.MORE if real > 0 else Verdict.LESS, chance)
    improved = real > 0 if measure.better is Better.HIGHER else real < 0
    return Judgement(Verdict.BETTER if improved else Verdict.WORSE, chance)


class Reading(Frozen):
    """One measure over the nights compared, every figure written out.

    `nights` holds one figure per night, the night the page is for last, None where that night
    has none. `chance` is the percentage of the deals that made as large a gap as the two last
    nights', None where they have no verdict.
    """

    key: str
    label: str
    better: Better
    badge: Badge
    nights: tuple[str | None, ...]
    kills: str | None = None
    verdict: Verdict | None = None
    chance: int | None = None

    @property
    def now(self) -> str | None:
        return self.nights[-1]

    @property
    def before(self) -> str | None:
        return self.nights[-2] if len(self.nights) > 1 else None


BEST = "pull.best"
"""The best wipe's key: a record, which no verdict judges (design section 7)."""


class Unread(Frozen):
    """Pulls of one night that a mechanic's measures leave out: this version of it did not
    read them. `title` is the mechanic's, as its section has it."""

    title: str
    night: Night
    pulls: int


class NightMeasures(Frozen):
    """Every measure of one night, with the two nights before it and the kills near it.

    `nights` ends on the page's own night. `kills` is how many kills of other guilds the
    figures of `Reading.kills` are read on. `is_record` says our best wipe tonight left the
    boss lower than any night of ours before it. `unread` counts the pulls of `nights` that a
    mechanic did not read: its measures are read on the others alone. `abilities` are those
    whose deaths `readings` measures, in the same order."""

    encounter_id: int
    boss: str
    difficulty: int
    nights: tuple[Night, ...]
    kills: int
    readings: tuple[Reading, ...]
    is_record: bool
    unread: tuple[Unread, ...]
    abilities: tuple[MeasuredAbility, ...] = ()


def read_measure(
    measure: Measure, nights: Sequence[Sequence[PullKey]], kills: Sequence[PullKey] = ()
) -> Reading:
    """The measure over the pulls of each night, the latest last, and over the kills it reads."""

    def figure(pulls: Sequence[PullKey]) -> str | None:
        value = pooled(measure.unit, _parts_of(measure, pulls))
        return None if value is None else value_text(measure.unit, value)

    judgement = judge(measure, nights[-2], nights[-1]) if len(nights) > 1 else None
    return Reading(
        key=measure.key,
        label=measure.label,
        better=measure.better,
        badge=measure.badge,
        nights=tuple(figure(pulls) for pulls in nights),
        kills=figure(kills) if measure.against_kills else None,
        verdict=None if judgement is None else judgement.verdict,
        chance=None if judgement is None else judgement.chance,
    )

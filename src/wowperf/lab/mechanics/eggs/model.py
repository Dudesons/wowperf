# ABOUTME: The eggs' sections of the night and boss pages: the facts read, and the pure builders.
# ABOUTME: Python counts, places and formats every figure; the templates write every sentence.

import math
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from enum import StrEnum

from wowperf.domain.base import Frozen
from wowperf.lab.figures import (
    Spread,
    clock,
    count_text,
    rate_text,
    seconds_text,
    share,
    spread,
)
from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
from wowperf.lab.mechanics.eggs.rules import EggRule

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
    hatched_after_stage_one: bool = False


class ViperFacts(Frozen):
    """The adds of the boss's viper id that arrived in one pull's first Stage One, by the
    loss."""

    report_code: str
    fight_id: int
    arrived: int


class EggRows(Frozen):
    """Everything a page's eggs section reads: the boss's `[eggs]`, its eggs and its vipers."""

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


# --- The night page


MAP_HALF_YARDS = 46.0
"""Every map's reach from the room's centre, the same on every pull (design section 7.1)."""

ROOM_APOTHEM_YARDS = 43.0
"""The drawn octagon's distance from its centre to a wall: a schematic of the room, its walls
facing the four quarters, drawn under the pickups and measured by nothing."""

CAUSE_ORDER = (
    EggCause.CONTACT, EggCause.WAVE, EggCause.VENOM, EggCause.DEATH, EggCause.UNKNOWN
)
"""The causes in the order every table and legend lists them."""

LOST = (EggOutcome.HATCHED, EggOutcome.CARRIER_DIED)
"""The outcomes of a carried egg that was lost: it hatched, or its carrier died with it."""


def map_point(rule: EggRule, x: float, y: float) -> tuple[float, float]:
    """Where a pickup sits on a map, as percentages from its left and its bottom: the room
    turned so that haut is up and droite is right, clamped to the map's edge."""
    up = math.radians(rule.quarter("haut").toward_deg)
    right = math.radians(rule.quarter("droite").toward_deg)
    dx, dy = x - rule.centre_x, y - rule.centre_y
    across = dx * math.cos(right) + dy * math.sin(right)
    along = dx * math.cos(up) + dy * math.sin(up)
    return _on_map(across), _on_map(along)


def _on_map(yards: float) -> float:
    return round(min(max(50 + 50 * yards / MAP_HALF_YARDS, 0.0), 100.0), 2)


def _svg(across: float, along: float) -> str:
    return f"{_on_map(across):g} {100 - _on_map(along):g}"


ROOM_OUTLINE = " ".join(
    _svg(radius * math.cos(angle), radius * math.sin(angle))
    for radius in [ROOM_APOTHEM_YARDS / math.cos(math.pi / 8)]
    for angle in (math.pi / 8 + k * math.pi / 4 for k in range(8))
)
"""The octagon's corners in the map's SVG frame, y down: its walls face the quarters."""

ROOM_ARMS = " ".join(
    f"M50 50 L{_svg(ROOM_APOTHEM_YARDS * math.cos(angle), ROOM_APOTHEM_YARDS * math.sin(angle))}"
    for angle in (math.pi / 4 + k * math.pi / 2 for k in range(4))
)
"""The X between the quarters, from the centre to the octagon's diagonal walls."""


class SeriesRow(Frozen):
    """One row of the night's table: one pull's eggs of one series."""

    fight_id: int
    attempt: int
    anchor: str
    series: int
    carried: int
    delivered: int
    lost: tuple[int, ...]
    ground: int
    out_of_habit: int


class EggMark(Frozen):
    """One located pickup on a pull's map."""

    tip_id: str
    left: float
    bottom: float
    diamond: bool
    tone: str
    hollow: bool
    ring: bool
    carrier: str
    series: int
    clock: str
    quarter: str
    also: tuple[str, ...]
    outcome: EggOutcome
    cause: EggCause | None
    habit: str | None


class EggMap(Frozen):
    """One pull's map, and the line under it."""

    fight_id: int
    attempt: int
    anchor: str
    marks: tuple[EggMark, ...]
    ground: int
    unplaced: int
    after_loss: int


class PlanRow(Frozen):
    """One quarter of one series: the plan's carriers beside the pickups a pull."""

    series: int
    quarter: str
    planned: int
    pickups: Spread | None


class CarrierRow(Frozen):
    """One carrier over the night."""

    carrier: str
    pickups: tuple[int, ...]
    habit: Habit
    in_habit: int | None
    lost: tuple[int, ...]


class NightEggs(Frozen):
    """The night page's « Les œufs de la P1 » section."""

    series: tuple[int, ...]
    causes: tuple[EggCause, ...]
    tones: tuple[str, ...]
    rows: tuple[SeriesRow, ...]
    maps: tuple[EggMap, ...]
    outline: str
    arms: str
    plan_shown: bool
    plan_difficulty: int
    plan: tuple[PlanRow, ...]
    carriers: tuple[CarrierRow, ...]
    hatched: int
    vipers: int
    habit_min: int
    series_gap: str
    pickup_within: str
    band_yards: str
    hatch_match: str
    dead_carrier: str


TONES = ("delivered", "lost", "after_loss")
"""A mark's colours, one per fate: a hue per cause would put six on a map, where any two
marks can sit side by side, and no six pass the palette validator's every-pair check. The
cause is in the table, the tooltip and the label."""


def tone_of(egg: EggFacts) -> str:
    """The colour a mark takes, its egg's fate: neutral for one delivered, one hue for one
    lost, whatever its cause, another for one still in hand at the loss."""
    if egg.outcome is EggOutcome.AFTER_LOSS:
        return "after_loss"
    return "lost" if egg.outcome in LOST else "delivered"


def _lost_by_cause(eggs: Iterable[EggFacts]) -> tuple[int, ...]:
    counts = Counter(egg.cause for egg in eggs if egg.outcome in LOST)
    return tuple(counts[cause] for cause in CAUSE_ORDER)


def _row(
    fight_id: int, attempt: int, series: int, eggs: Sequence[EggFacts],
    habit_of: Mapping[str, Habit],
) -> SeriesRow:
    carried = [egg for egg in eggs if is_carried(egg)]
    return SeriesRow(
        fight_id=fight_id,
        attempt=attempt,
        anchor=f"oeufs-p{fight_id}",
        series=series,
        carried=len(carried),
        delivered=sum(1 for egg in carried if egg.outcome is EggOutcome.DELIVERED),
        lost=_lost_by_cause(carried),
        ground=sum(1 for egg in eggs if egg.outcome is EggOutcome.GROUND),
        out_of_habit=sum(
            1 for egg in carried
            if egg.carrier is not None and in_habit(egg, habit_of.get(egg.carrier)) is False
        ),
    )


def _mark(rule: EggRule, egg: EggFacts, number: int, habit: Habit | None) -> EggMark | None:
    if egg.carrier is None or egg.pickup_x is None or egg.pickup_y is None:
        return None
    if egg.quarter is None or egg.pickup_ms is None:
        return None
    left, bottom = map_point(rule, egg.pickup_x, egg.pickup_y)
    out = in_habit(egg, habit) is False
    return EggMark(
        tip_id=f"tip-o{egg.fight_id}-{number}",
        left=left,
        bottom=bottom,
        diamond=egg.series > 1,
        tone=tone_of(egg),
        hollow=egg.outcome is EggOutcome.CARRIER_DIED,
        ring=out,
        carrier=egg.carrier,
        series=egg.series,
        clock=clock(egg.pickup_ms),
        quarter=egg.quarter,
        also=egg.also_quarters,
        outcome=egg.outcome,
        cause=egg.cause,
        habit=habit.quarter if out and habit is not None else None,
    )


def _map(
    rule: EggRule, fight_id: int, attempt: int, eggs: Sequence[EggFacts],
    habit_of: Mapping[str, Habit],
) -> EggMap:
    carried = [egg for egg in eggs if is_carried(egg)]
    marks = [
        mark
        for number, egg in enumerate(carried, start=1)
        if (mark := _mark(rule, egg, number, habit_of.get(egg.carrier or ""))) is not None
    ]
    return EggMap(
        fight_id=fight_id,
        attempt=attempt,
        anchor=f"oeufs-p{fight_id}",
        marks=tuple(marks),
        ground=sum(1 for egg in eggs if egg.outcome is EggOutcome.GROUND),
        unplaced=len(carried) - len(marks),
        after_loss=sum(1 for egg in eggs if egg.outcome is EggOutcome.AFTER_LOSS),
    )


def _plan(
    rule: EggRule, by_pull: Mapping[int, Sequence[EggFacts]], series: Sequence[int]
) -> tuple[PlanRow, ...]:
    rows: list[PlanRow] = []
    for number in series:
        holding = [
            [egg for egg in eggs if egg.series == number and is_carried(egg)]
            for eggs in by_pull.values()
            if any(egg.series == number for egg in eggs)
        ]
        rows.extend(
            PlanRow(
                series=number,
                quarter=quarter.name,
                planned=quarter.planned,
                pickups=spread(
                    [sum(1 for egg in eggs if egg.quarter == quarter.name) for eggs in holding],
                    count_text,
                ),
            )
            for quarter in rule.quarters
        )
    return tuple(rows)


def _carriers(
    eggs: Sequence[EggFacts], series: Sequence[int], habit_of: Mapping[str, Habit]
) -> tuple[CarrierRow, ...]:
    carried = [egg for egg in eggs if is_carried(egg)]
    names = sorted({egg.carrier for egg in carried if egg.carrier is not None})
    rows: list[CarrierRow] = []
    for name in names:
        own = [egg for egg in carried if egg.carrier == name]
        habit = habit_of[name]
        judged = [state for egg in own if (state := in_habit(egg, habit)) is not None]
        rows.append(
            CarrierRow(
                carrier=name,
                pickups=tuple(sum(1 for egg in own if egg.series == number) for number in series),
                habit=habit,
                in_habit=share(sum(judged), len(judged)) if judged else None,
                lost=_lost_by_cause(own),
            )
        )
    return tuple(rows)


def build_night_eggs(
    rows: EggRows, attempts: Mapping[int, int], difficulty: int
) -> NightEggs:
    """The night's eggs section. `attempts` numbers each pull of the night, by fight id, as
    the page's pull table does; a pull it does not number is left out."""
    rule = rows.rule
    by_pull: dict[int, list[EggFacts]] = {}
    for egg in rows.eggs:
        if egg.fight_id in attempts:
            by_pull.setdefault(egg.fight_id, []).append(egg)
    ordered = sorted(by_pull, key=lambda fight_id: attempts[fight_id])
    every = [egg for fight_id in ordered for egg in by_pull[fight_id]]
    habit_of = habits(every)
    series = tuple(sorted({egg.series for egg in every}))
    return NightEggs(
        series=series,
        causes=CAUSE_ORDER,
        tones=TONES,
        rows=tuple(
            _row(
                fight_id, attempts[fight_id], number,
                [egg for egg in by_pull[fight_id] if egg.series == number], habit_of,
            )
            for fight_id in ordered
            for number in sorted({egg.series for egg in by_pull[fight_id]})
        ),
        maps=tuple(
            _map(rule, fight_id, attempts[fight_id], by_pull[fight_id], habit_of)
            for fight_id in ordered
        ),
        outline=ROOM_OUTLINE,
        arms=ROOM_ARMS,
        plan_shown=difficulty == rule.plan_difficulty,
        plan_difficulty=rule.plan_difficulty,
        plan=_plan(rule, {fight_id: by_pull[fight_id] for fight_id in ordered}, series),
        carriers=_carriers(every, series, habit_of),
        # The vipers are counted in Stage One, so a hatch read past its end is left out.
        hatched=sum(
            1 for egg in every
            if egg.outcome in (EggOutcome.HATCHED, EggOutcome.GROUND)
            and not egg.hatched_after_stage_one
        ),
        vipers=sum(viper.arrived for viper in rows.vipers if viper.fight_id in attempts),
        habit_min=HABIT_MIN,
        series_gap=seconds_text(rule.series_gap_ms),
        pickup_within=seconds_text(rule.pickup_within_ms),
        band_yards=count_text(rule.band_yards),
        hatch_match=seconds_text(rule.hatch_match_ms),
        dead_carrier=seconds_text(rule.dead_carrier_ms),
    )


# --- The boss page


class BossEggSeries(Frozen):
    """One series across our nights, one value per night column."""

    series: int
    carried: tuple[Spread | None, ...]
    delivered: tuple[int | None, ...]
    lost: tuple[tuple[str | None, ...], ...]
    in_habit: tuple[int | None, ...]


class BossEggs(Frozen):
    """The boss page's « Les œufs de la P1 » section."""

    causes: tuple[EggCause, ...]
    series: tuple[BossEggSeries, ...]


def _night_series(eggs: Sequence[EggFacts], number: int) -> tuple[
    Spread | None, int | None, tuple[str | None, ...], int | None
]:
    habit_of = habits(eggs)
    by_pull: dict[int, list[EggFacts]] = {}
    for egg in eggs:
        if egg.series == number:
            by_pull.setdefault(egg.fight_id, []).append(egg)
    carried = [egg for pull in by_pull.values() for egg in pull if is_carried(egg)]
    ended = [egg for egg in carried if egg.outcome is not EggOutcome.AFTER_LOSS]
    judged = [
        state
        for egg in carried
        if egg.carrier is not None
        and (state := in_habit(egg, habit_of.get(egg.carrier))) is not None
    ]
    lost = _lost_by_cause(carried)
    pulls = len(by_pull)
    return (
        spread([sum(1 for egg in pull if is_carried(egg)) for pull in by_pull.values()],
               count_text),
        share(sum(1 for egg in ended if egg.outcome is EggOutcome.DELIVERED), len(ended)),
        tuple(rate_text(count, pulls) if pulls else None for count in lost),
        share(sum(judged), len(judged)) if judged else None,
    )


def build_boss_eggs(rows: EggRows, nights: Sequence[str]) -> BossEggs:
    """The boss page's eggs section: each series, one column per night in `nights`, report
    codes in the page's order. A night's habits are read over that night alone."""
    by_night: dict[str, list[EggFacts]] = {code: [] for code in nights}
    for egg in rows.eggs:
        if egg.report_code in by_night:
            by_night[egg.report_code].append(egg)
    numbers = sorted({egg.series for eggs in by_night.values() for egg in eggs})
    series: list[BossEggSeries] = []
    for number in numbers:
        columns = [_night_series(by_night[code], number) for code in nights]
        series.append(
            BossEggSeries(
                series=number,
                carried=tuple(column[0] for column in columns),
                delivered=tuple(column[1] for column in columns),
                lost=tuple(
                    tuple(column[2][index] for column in columns)
                    for index in range(len(CAUSE_ORDER))
                ),
                in_habit=tuple(column[3] for column in columns),
            )
        )
    return BossEggs(causes=CAUSE_ORDER, series=tuple(series))

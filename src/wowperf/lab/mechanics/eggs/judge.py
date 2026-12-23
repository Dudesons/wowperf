# ABOUTME: A boss's eggs in one pull: each carry of the shell, its series, pickup and quarter,
# ABOUTME: each hatch matched to a carry or left on the ground, and the cause of each egg lost.

import math
from collections.abc import Iterable, Mapping, Sequence
from enum import StrEnum
from typing import Any

from wowperf.domain.base import Frozen
from wowperf.lab.falls import Position
from wowperf.lab.mechanics.eggs.rules import EggRule, turn_between
from wowperf.lab.reach import PhaseWindow

Event = Mapping[str, Any]

STAGE_ONE = 1
"""The phase the eggs are read in, by its id in the log: the first (design
`2026-12-22-lab-eggs-design.md` section 6.1). The `stage_one_arrivals` view reads the same."""

REMOVAL = "removedebuff"


class EggOutcome(StrEnum):
    """How an egg ended (design section 4.2)."""

    DELIVERED = "delivered"
    HATCHED = "hatched"
    CARRIER_DIED = "carrier_died"
    AFTER_LOSS = "after_loss"
    GROUND = "ground"


class EggCause(StrEnum):
    """Why an egg was lost, hatched or with its carrier dead (design section 6.6)."""

    CONTACT = "contact"
    WAVE = "wave"
    VENOM = "venom"
    DEATH = "death"
    UNKNOWN = "unknown"


class CauseRead(StrEnum):
    """What a cause was read from: a debuff, the carrier's killing blow, or a hit."""

    DEBUFF = "debuff"
    KILLING_BLOW = "killing_blow"
    HIT = "hit"


class Carry(Frozen):
    """One application of the shell on one player, to its removal, report-relative. A shell
    the log never removes is held to the pull's end."""

    carrier_id: int
    applied_ms: int
    end_ms: int


class Pickup(Frozen):
    """Where a carry began: the carrier's position, in yards in the log's frame, its quarter,
    and the neighbouring quarters it is on the line with (design section 6.4)."""

    ms: int
    x: float
    y: float
    quarter: str
    also: tuple[str, ...]


class Egg(Frozen):
    """One carry, or one egg hatched on the ground, judged. A ground egg has no carrier, no
    application and no pickup, and ends at its hatch. `hatched_after_stage_one` marks a carry
    matched to a hatch read past Stage One's end."""

    series: int
    carrier_id: int | None
    applied_ms: int | None
    pickup: Pickup | None
    end_ms: int
    outcome: EggOutcome
    cause: EggCause | None
    cause_read: CauseRead | None
    hatched_after_stage_one: bool = False


def _at(event: Event) -> int:
    return int(event["timestamp"])


def _of(debuffs: Iterable[Event], ability: int) -> list[Event]:
    """The events of one ability, in time order; events at one instant keep their order."""
    return sorted((event for event in debuffs if event.get("abilityGameID") == ability), key=_at)


def stage_one(windows: Sequence[PhaseWindow]) -> PhaseWindow | None:
    """The pull's first window in the first phase, or None where the log names none. A wipe the
    log sends back to Stage One opens it again later; only the first window counts."""
    return next(
        (
            window
            for window in windows
            if window.phase_id == STAGE_ONE and not window.is_intermission
        ),
        None,
    )


def carries(
    rule: EggRule, debuffs: Iterable[Event], stage: PhaseWindow, end_ms: int, cut_ms: int
) -> tuple[Carry, ...]:
    """Every carry that counts, in the order applied: the shell applied on a player inside
    Stage One and no later than `cut_ms`, the pull's loss, held to its removal or to
    `end_ms`. A second application on a player already holding the shell opens nothing."""
    held: dict[int, int] = {}
    found: list[Carry] = []
    for event in _of(debuffs, rule.shell):
        target = int(event["targetID"])
        if event.get("type") == "applydebuff" and target not in held:
            held[target] = _at(event)
        elif event.get("type") == REMOVAL and target in held:
            found.append(Carry(carrier_id=target, applied_ms=held.pop(target), end_ms=_at(event)))
    found += [
        Carry(carrier_id=target, applied_ms=applied, end_ms=end_ms)
        for target, applied in held.items()
    ]
    return tuple(
        sorted(
            (
                carry
                for carry in found
                if stage.start_ms <= carry.applied_ms < stage.end_ms
                and carry.applied_ms <= cut_ms
            ),
            key=lambda carry: (carry.applied_ms, carry.carrier_id),
        )
    )


def series_of(counted: Sequence[Carry], gap_ms: int) -> tuple[int, ...]:
    """Each carry's series, the carries in the order applied: the first opens series 1, and a
    shell applied more than `gap_ms` after the previous carry's application opens the next.
    How long any shell was held plays no part."""
    numbers: list[int] = []
    previous_ms: int | None = None
    for carry in counted:
        if previous_ms is None:
            numbers.append(1)
        elif carry.applied_ms - previous_ms > gap_ms:
            numbers.append(numbers[-1] + 1)
        else:
            numbers.append(numbers[-1])
        previous_ms = carry.applied_ms
    return tuple(numbers)


def quarter_of(rule: EggRule, x: float, y: float) -> tuple[str, tuple[str, ...]]:
    """The quarter a point in yards falls in, by its angle around the centre, and the
    neighbouring quarters it is on the line with: within the band of the arm of the X between
    them, or of the centre, where it is on the line with all three others. A point exactly on
    an arm falls in the quarter listed first in the file."""
    dx, dy = x - rule.centre_x, y - rule.centre_y
    angle = math.degrees(math.atan2(dy, dx))
    home = min(rule.quarters, key=lambda quarter: abs(turn_between(angle, quarter.toward_deg)))
    others = [quarter for quarter in rule.quarters if quarter is not home]
    if math.hypot(dx, dy) < rule.band_yards:
        return home.name, tuple(quarter.name for quarter in others)
    also: list[str] = []
    for quarter in others:
        turn = turn_between(quarter.toward_deg, home.toward_deg)
        if not math.isclose(abs(turn), 90):
            continue
        arm = math.radians(home.toward_deg + turn / 2)
        if abs(dx * math.sin(arm) - dy * math.cos(arm)) < rule.band_yards:
            also.append(quarter.name)
    return home.name, tuple(also)


def pickup_of(rule: EggRule, carry: Carry, positions: Sequence[Position]) -> Pickup | None:
    """The carrier's first position at or after the application, within the rule's window,
    with its quarter; None where the log places them nowhere in it."""
    found = min(
        (
            position
            for position in positions
            if position.actor_id == carry.carrier_id
            and 0 <= position.ts - carry.applied_ms <= rule.pickup_within_ms
        ),
        key=lambda position: position.ts,
        default=None,
    )
    if found is None:
        return None
    x, y = found.x / 100, found.y / 100
    quarter, also = quarter_of(rule, x, y)
    return Pickup(ms=found.ts, x=x, y=y, quarter=quarter, also=also)


def hatches(
    rule: EggRule, debuffs: Iterable[Event], stage: PhaseWindow, until_ms: int = 0
) -> tuple[int, ...]:
    """Each hatch's moment, in order: the hatch's events but its removal, from Stage One's
    start, inside it or no later than `until_ms`, grouped while within the rule's window of
    the group's first; a group opens only at an instant where at least `hatch_min_players`
    players take it."""
    takers: dict[int, set[int]] = {}
    for event in _of(debuffs, rule.hatch):
        if event.get("type") == REMOVAL or _at(event) < stage.start_ms:
            continue
        if _at(event) < stage.end_ms or _at(event) <= until_ms:
            takers.setdefault(_at(event), set()).add(int(event["targetID"]))
    groups: list[int] = []
    for instant in sorted(takers):
        if groups and instant - groups[-1] <= rule.hatch_group_ms:
            continue
        if len(takers[instant]) >= rule.hatch_min_players:
            groups.append(instant)
    return tuple(groups)


def _death_near(rule: EggRule, deaths: Iterable[Event], carry: Carry) -> Event | None:
    """The carrier's death nearest the carry's end, within the rule's window either side."""
    near = [
        death
        for death in deaths
        if death.get("targetID") == carry.carrier_id
        and abs(_at(death) - carry.end_ms) <= rule.death_near_ms
    ]
    return min(near, key=lambda death: (abs(_at(death) - carry.end_ms), _at(death)), default=None)


def _cause_debuffs(rule: EggRule, debuffs: Iterable[Event], carry: Carry) -> set[int]:
    """The causes' debuffs on the carrier, any event but a removal, in the cause window."""
    return {
        int(event["abilityGameID"])
        for event in debuffs
        if event.get("abilityGameID") in rule.causes
        and event.get("targetID") == carry.carrier_id
        and event.get("type") != REMOVAL
        and -rule.cause_after_ms <= carry.end_ms - _at(event) <= rule.cause_before_ms
    }


def _causes(rule: EggRule) -> tuple[tuple[int, EggCause], ...]:
    return (
        (rule.contact, EggCause.CONTACT),
        (rule.wave, EggCause.WAVE),
        (rule.venom, EggCause.VENOM),
    )


def _cause(
    rule: EggRule,
    debuffs: Sequence[Event],
    hits: Sequence[Event],
    carry: Carry,
    died: Event | None,
) -> tuple[EggCause, CauseRead | None]:
    """Why a lost egg was lost, and what that was read from (design section 6.6)."""
    named = _cause_debuffs(rule, debuffs, carry)
    for ability, cause in _causes(rule):
        if ability in named:
            return cause, CauseRead.DEBUFF
    if died is not None:
        for ability, cause in _causes(rule):
            if died.get("killingAbilityGameID") == ability:
                return cause, CauseRead.KILLING_BLOW
    struck = {
        int(hit["abilityGameID"])
        for hit in hits
        if hit.get("abilityGameID") in rule.causes
        and hit.get("targetID") == carry.carrier_id
        and -rule.hit_after_ms <= carry.end_ms - _at(hit) <= rule.hit_before_ms
    }
    for ability, cause in _causes(rule):
        if ability in struck:
            return cause, CauseRead.HIT
    if died is not None:
        return EggCause.DEATH, None
    return EggCause.UNKNOWN, None


def _closest(
    groups: Sequence[int], taken: Sequence[bool], at: int, within: int, *, free: bool
) -> int | None:
    """The hatch nearest `at` within `within` either side, free or already taken as asked;
    of two as near, the earlier."""
    found = [
        index
        for index, moment in enumerate(groups)
        if taken[index] != free and abs(moment - at) <= within
    ]
    return min(found, key=lambda index: (abs(groups[index] - at), groups[index]), default=None)


def _first_after(groups: Sequence[int], taken: Sequence[bool], at: int, within: int) -> int | None:
    """The first free hatch from `at` to `within` after it."""
    return next(
        (
            index
            for index, moment in enumerate(groups)
            if not taken[index] and 0 <= moment - at <= within
        ),
        None,
    )


def _series_at(counted: Sequence[Carry], numbers: Sequence[int], moment: int) -> int:
    """The series of the latest carry applied at or before `moment`, or the first."""
    return next(
        (
            number
            for carry, number in zip(reversed(counted), reversed(numbers), strict=True)
            if carry.applied_ms <= moment
        ),
        1,
    )


def judge_eggs(
    rule: EggRule,
    debuffs: Sequence[Event],
    hits: Sequence[Event],
    deaths: Sequence[Event],
    positions: Sequence[Position],
    windows: Sequence[PhaseWindow],
    end_ms: int,
    cut_ms: int,
) -> tuple[Egg, ...]:
    """Every carry of the pull's Stage One, in the order applied, then every egg that hatched
    on the ground in Stage One before the loss, in time order. `cut_ms` is the pull's loss,
    or its end on a kill or a reset, report-relative as the events are; `end_ms` is the
    pull's end.

    Carries are matched in the order of their ends (design section 6.5): a free hatch within
    the matching window of the end; failing that, for a carrier dead near the end, a free hatch
    up to the dead carrier's window after it; failing that, for a carry with a cause's debuff
    in its window, a hatch another carry already took. A carry ending after the loss is judged
    no further.

    A carry judged is matched against the hatches up to its end plus the widest of those
    windows, even past Stage One's end. A hatch no carry takes is an egg on the ground only
    inside Stage One."""
    stage = stage_one(windows)
    if stage is None:
        return ()
    counted = carries(rule, debuffs, stage, end_ms, cut_ms)
    numbers = series_of(counted, rule.series_gap_ms)
    last_end_ms = max((carry.end_ms for carry in counted if carry.end_ms <= cut_ms), default=0)
    reach_ms = max(rule.hatch_match_ms, rule.dead_carrier_ms)
    groups = hatches(rule, debuffs, stage, last_end_ms + reach_ms)
    taken = [False] * len(groups)
    judged: dict[int, tuple[EggOutcome, EggCause | None, CauseRead | None]] = {}
    after_stage: set[int] = set()
    for index in sorted(range(len(counted)), key=lambda at: (counted[at].end_ms, at)):
        carry = counted[index]
        if carry.end_ms > cut_ms:
            judged[index] = (EggOutcome.AFTER_LOSS, None, None)
            continue
        died = _death_near(rule, deaths, carry)
        found = _closest(groups, taken, carry.end_ms, rule.hatch_match_ms, free=True)
        if found is None and died is not None:
            found = _first_after(groups, taken, carry.end_ms, rule.dead_carrier_ms)
        if found is None and _cause_debuffs(rule, debuffs, carry):
            found = _closest(groups, taken, carry.end_ms, rule.hatch_match_ms, free=False)
        if found is not None:
            taken[found] = True
            outcome = EggOutcome.HATCHED
            if groups[found] >= stage.end_ms:
                after_stage.add(index)
        elif died is not None:
            outcome = EggOutcome.CARRIER_DIED
        else:
            judged[index] = (EggOutcome.DELIVERED, None, None)
            continue
        cause, read = _cause(rule, debuffs, hits, carry, died)
        judged[index] = (outcome, cause, read)
    eggs = [
        Egg(
            series=number,
            carrier_id=carry.carrier_id,
            applied_ms=carry.applied_ms,
            pickup=pickup_of(rule, carry, positions),
            end_ms=carry.end_ms,
            outcome=judged[index][0],
            cause=judged[index][1],
            cause_read=judged[index][2],
            hatched_after_stage_one=index in after_stage,
        )
        for index, (carry, number) in enumerate(zip(counted, numbers, strict=True))
    ]
    eggs += [
        Egg(
            series=_series_at(counted, numbers, moment),
            carrier_id=None,
            applied_ms=None,
            pickup=None,
            end_ms=moment,
            outcome=EggOutcome.GROUND,
            cause=None,
            cause_read=None,
        )
        for moment, was_taken in zip(groups, taken, strict=True)
        if not was_taken and moment < stage.end_ms and moment <= cut_ms
    ]
    return tuple(eggs)

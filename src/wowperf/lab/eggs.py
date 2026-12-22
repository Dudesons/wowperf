# ABOUTME: A boss's eggs in one pull: each carry of the shell, its series, pickup and quarter,
# ABOUTME: each hatch matched to a carry or left on the ground, and the cause of each egg lost.

import math
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from wowperf.domain.base import Frozen
from wowperf.lab.egg_rules import EggRule
from wowperf.lab.falls import Position
from wowperf.lab.reach import PhaseWindow

Event = Mapping[str, Any]

STAGE_ONE = 1
"""The phase the eggs are read in, by its id in the log: the first (design
`2026-12-22-lab-eggs-design.md` section 6.1). The `stage_one_arrivals` view reads the same."""

REMOVAL = "removedebuff"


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
    shell applied more than `gap_ms` after the last moment any shell was held opens the next."""
    numbers: list[int] = []
    held_until: int | None = None
    for carry in counted:
        if held_until is None:
            numbers.append(1)
        elif carry.applied_ms - held_until > gap_ms:
            numbers.append(numbers[-1] + 1)
        else:
            numbers.append(numbers[-1])
        held_until = carry.end_ms if held_until is None else max(held_until, carry.end_ms)
    return tuple(numbers)


def _turn(a: float, b: float) -> float:
    """The angle from `b` to `a`, in degrees, folded into [-180, 180)."""
    return (a - b + 180) % 360 - 180


def quarter_of(rule: EggRule, x: float, y: float) -> tuple[str, tuple[str, ...]]:
    """The quarter a point in yards falls in, by its angle around the centre, and the
    neighbouring quarters it is on the line with: within the band of the arm of the X between
    them, or of the centre, where it is on the line with all three others. A point exactly on
    an arm falls in the quarter listed first in the file."""
    dx, dy = x - rule.centre_x, y - rule.centre_y
    angle = math.degrees(math.atan2(dy, dx))
    home = min(rule.quarters, key=lambda quarter: abs(_turn(angle, quarter.toward_deg)))
    others = [quarter for quarter in rule.quarters if quarter is not home]
    if math.hypot(dx, dy) < rule.band_yards:
        return home.name, tuple(quarter.name for quarter in others)
    also: list[str] = []
    for quarter in others:
        turn = _turn(quarter.toward_deg, home.toward_deg)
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

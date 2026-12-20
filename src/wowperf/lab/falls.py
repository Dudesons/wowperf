# ABOUTME: The lab's reading of a roster death past the core's: a fall into the void, and the call.
# ABOUTME: Pure: a pull, its positions and its boss's rule in; each death's kind and the loss out.

import math
from collections.abc import Iterable, Sequence
from enum import StrEnum
from statistics import median
from typing import Any

from wowperf.domain.analysis.death_kinds import DeathKind, DeathReading, read_deaths
from wowperf.domain.base import Frozen
from wowperf.domain.encounter import LoadedEncounter
from wowperf.lab.wipe_calls import WipeCallRule

EDGE_SHARE = 0.95
"""A player is at the room's edge at or beyond this share of the pull's distances from its centre.

Measured 2026-12-20 on 7 December's 25 Mythic wipes of The Coiled Altar: 183 of the 188
deaths naming no killing ability that had a position sat beyond it, and 55 of the 266
naming one did (`docs/plans/2026-12-20-lab-wipe-call-design.md` section 2.2).
"""

LOOK_BACK_MS = 5_000
"""How long before a death its player's last position may lie, both ends included.

On 7 December an unnamed death's last position came a median 2.2 s before it.
"""

CASCADE_ROSTER_SHARE = 0.25
"""A fall is in a cascade when this share of the pull's roster, rounded up, dies within
`CASCADE_HALF_WINDOW_MS` of it, the fall included: 5 of 20.

On 7 December it split 175 cascade falls from 13 isolated ones.
"""

CASCADE_HALF_WINDOW_MS = 7_500
"""How long before or after a fall its cascade's deaths are counted, both ends included."""

Row = dict[str, Any]


class LabKind(StrEnum):
    """The core's death kinds, and the one only the lab reads: a fall into the void.

    Each core kind keeps its value, so a stored kind reads the same under either.
    """

    SCRIPTED = "scripted"
    ONE_SHOT = "one_shot"
    BURST = "burst"
    ATTRITION = "attrition"
    FALL = "fall"
    UNJUDGED = "unjudged"


class LossReason(StrEnum):
    """Why a pull is lost where it is: its fourth roster death, or the wipe call before it."""

    FOURTH_DEATH = "fourth_death"
    WIPE_CALL = "wipe_call"


class Position(Frozen):
    """Where an actor stood at a moment, in hundredths of a yard."""

    actor_id: int | None
    ts: int
    x: int
    y: int


class Room(Frozen):
    """A pull's centre, the median of its positions, and its edge, `EDGE_SHARE` of the
    distances from that centre."""

    x: float
    y: float
    edge: float


class LabReading(Frozen):
    """One roster death as the lab stores it: the core's reading, the lab's kind, and the cut.

    `before_loss` and `is_loss` mean what they mean in `DeathReading`, with the loss
    moved to the call where the call comes first. The death at the call is the loss
    but is not counted: `is_loss` true, `before_loss` false. `loss_reason` is set on
    the loss's death alone.
    """

    reading: DeathReading
    kind: LabKind
    before_loss: bool
    is_loss: bool
    loss_reason: LossReason | None = None


def positions_of(casts: Iterable[Row], hits: Iterable[Row]) -> tuple[Position, ...]:
    """Every position in a pull's casts and hits taken, read as the `positions` view reads
    them (`store.py`): a cast places its caster on rows whose resourceActor is 1, a hit
    its victim on rows whose resourceActor is 2, and a row lacking either coordinate
    places nobody. `tests/lab/test_falls.py` holds the two readings equal."""
    placed = [(event.get("sourceID"), event) for event in casts if event.get("resourceActor") == 1]
    placed += [(event.get("targetID"), event) for event in hits if event.get("resourceActor") == 2]
    return tuple(
        Position(actor_id=actor_id, ts=event["timestamp"], x=event["x"], y=event["y"])
        for actor_id, event in placed
        if event.get("x") is not None and event.get("y") is not None
    )


def percentile(values: Sequence[float], share: float) -> float:
    """The value `share` of the way through `values` once sorted, interpolated linearly
    between the two around it: DuckDB's `quantile_cont`, and NumPy's default."""
    if not values:
        raise ValueError("A percentile needs at least one value")
    ordered = sorted(values)
    rank = share * (len(ordered) - 1)
    below = math.floor(rank)
    above = min(below + 1, len(ordered) - 1)
    return ordered[below] + (ordered[above] - ordered[below]) * (rank - below)


def room_of(positions: Sequence[Position]) -> Room | None:
    """The pull's centre, the median `x` and median `y` of every position, and its edge.
    None for a pull with no position at all."""
    if not positions:
        return None
    x = median(position.x for position in positions)
    y = median(position.y for position in positions)
    distances = [math.hypot(position.x - x, position.y - y) for position in positions]
    return Room(x=x, y=y, edge=percentile(distances, EDGE_SHARE))


def last_position(positions: Sequence[Position], actor_id: int, at_ms: int) -> Position | None:
    """The actor's latest position in the `LOOK_BACK_MS` up to a moment, both ends included."""
    seen = [
        position
        for position in positions
        if position.actor_id == actor_id and at_ms - LOOK_BACK_MS <= position.ts <= at_ms
    ]
    return max(seen, key=lambda position: position.ts, default=None)


def is_fall(reading: DeathReading, positions: Sequence[Position], room: Room | None) -> bool:
    """A death naming no killing ability, its player last seen at or past the room's edge.

    Only the core's unjudged reading is refined: a death that names its killing
    ability stays the core's, wherever it happened.
    """
    death = reading.death
    if reading.kind is not DeathKind.UNJUDGED or death.killing_blow_id or room is None:
        return False
    last = last_position(positions, death.actor_id, death.timestamp_ms)
    return last is not None and math.hypot(last.x - room.x, last.y - room.y) >= room.edge


def cascade_size(roster: int) -> int:
    """How many deaths make a cascade on a pull of this roster: a share, rounded up."""
    return math.ceil(CASCADE_ROSTER_SHARE * roster)


def _deaths_near(moments: Sequence[int], at_ms: int) -> int:
    """How many deaths come within the cascade's window either side of a moment."""
    return sum(1 for moment in moments if abs(moment - at_ms) <= CASCADE_HALF_WINDOW_MS)


def call_index(
    readings: Sequence[DeathReading], falls: Sequence[bool], roster: int, lead_ms: int
) -> int | None:
    """Which death the call is dated at, or None for a pull with no fall in a cascade.

    The call is the earliest fall that is in a cascade, or that comes at most
    `lead_ms` before the first fall in a cascade: a player who jumps a few seconds
    before the rest jumped at the call too.
    """
    moments = [reading.death.timestamp_ms for reading in readings]
    needed = cascade_size(roster)
    cascading = [
        index
        for index, fall in enumerate(falls)
        if fall and _deaths_near(moments, moments[index]) >= needed
    ]
    if not cascading:
        return None
    opening = moments[cascading[0]]
    return next(
        index for index, fall in enumerate(falls) if fall and opening - moments[index] <= lead_ms
    )


def read_lab_deaths(
    loaded: LoadedEncounter, positions: Sequence[Position], rule: WipeCallRule | None
) -> tuple[LabReading, ...]:
    """Every roster death of the pull, in the core's order, with the lab's kind and loss.

    Without a rule the core's reading stands: its kinds, and its loss at the fourth
    death. Under a rule (`fall` is the only suicide so far), an unnamed death at the
    room's edge is a fall, and a wipe is lost at its call or at its fourth death,
    whichever comes first; at one same death, the call. A kill reads its falls, and
    has no call and no loss.
    """
    readings = read_deaths(loaded)
    if rule is None:
        falls = [False] * len(readings)
    else:
        room = room_of(positions)
        falls = [is_fall(reading, positions, room) for reading in readings]
    fourth = next((index for index, reading in enumerate(readings) if reading.is_loss), None)
    call = (
        None
        if rule is None or loaded.encounter.kill
        else call_index(readings, falls, len(loaded.players), rule.lead_ms)
    )
    loss: int | None = None
    reason: LossReason | None = None
    counted = len(readings)
    if call is not None and (fourth is None or call <= fourth):
        loss, reason, counted = call, LossReason.WIPE_CALL, call
    elif fourth is not None:
        loss, reason, counted = fourth, LossReason.FOURTH_DEATH, fourth + 1
    return tuple(
        LabReading(
            reading=reading,
            kind=LabKind.FALL if fall else LabKind(reading.kind.value),
            before_loss=index < counted,
            is_loss=index == loss,
            loss_reason=reason if index == loss else None,
        )
        for index, (reading, fall) in enumerate(zip(readings, falls, strict=True))
    )

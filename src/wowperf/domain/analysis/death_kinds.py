# ABOUTME: How a death happened, read from the hits on the dying player.
# ABOUTME: Scripted, one-shot, burst or attrition, by fixed shares of one life; no boss knowledge.

from enum import StrEnum

from wowperf.domain.analysis.recap import lethal_hit
from wowperf.domain.analysis.wipe_call import death_order, lost_at, roster_deaths_in_order
from wowperf.domain.base import Frozen
from wowperf.domain.encounter import LoadedEncounter
from wowperf.domain.events import DamageTakenEvent, Death, HealthSample

ONE_HIT_SHARE = 0.8
"""One hit this large a share of a life, absorbed and overkill included, is a one-shot.

Kept from the hand extraction of 2026-12-17 (`docs/plans/2026-12-19-raid-lab-design.md`
section 10). The line sits in a sparse tail: moving it ten points either way moved 3 to 5
of that night's 108 deaths counted up to each pull's loss.
"""

WINDOW_MS = 3_000
"""How far back from the death the burst test sums what reached the player."""

WINDOW_SHARE = 0.7
"""This share of a life within `WINDOW_MS`, overkill excluded, is a burst.

The line sits in a dense region: most deaths of 2026-12-17 took about a whole life in
their last three seconds, so burst is the common case and attrition its tail. At 60, 70
and 80 % the 108 deaths counted up to each pull's loss split 93/6, 87/12 and 83/16
between the two.
"""


class DeathKind(StrEnum):
    """How a death happened. UNJUDGED is the explicit unknown, never a fifth way to die."""

    SCRIPTED = "scripted"
    ONE_SHOT = "one_shot"
    BURST = "burst"
    ATTRITION = "attrition"
    UNJUDGED = "unjudged"


class Judgement(Frozen):
    """How one death happened, and the figures it was judged from.

    Where the kind is UNJUDGED, `killing_hit` and `window_damage` are None.
    `max_hit_points` is None only when the log never read the player's health;
    with only the killing hit missing it is kept.
    """

    kind: DeathKind
    max_hit_points: int | None = None
    killing_hit: int | None = None
    window_damage: int | None = None


class DeathReading(Frozen):
    """One roster death, its place in the pull, and how it happened.

    `order` counts roster deaths from 1 in `death_order`. `before_loss` is true
    for every death up to and including the one the pull is lost at, and for
    every death of a pull that is not lost: the deaths a raid leader reads,
    before the raid jumps. `is_loss` marks the death the pull is lost at.

    The kind is a documented rule with lines that could be wrong, so a page
    badges it derived. Where the kind is UNJUDGED, `killing_hit` and
    `window_damage` are None. `max_hit_points` is None only when the log never
    read the player's health; with only the killing hit missing it is kept.
    """

    death: Death
    order: int
    before_loss: bool
    is_loss: bool
    kind: DeathKind
    max_hit_points: int | None = None
    killing_hit: int | None = None
    window_damage: int | None = None


def max_hit_points_at(
    samples: tuple[HealthSample, ...], actor_id: int, at_ms: int
) -> int | None:
    """The player's maximum health at a moment: the last reading at or before it.

    A reading comes from a cast the player made, so a player idle before dying
    may have none; their highest reading of the pull stands in. None means the
    log read their health at no point at all.
    """
    own = [sample for sample in samples if sample.actor_id == actor_id]
    before = [sample for sample in own if sample.timestamp_ms <= at_ms]
    if before:
        return max(before, key=lambda sample: sample.timestamp_ms).max_hit_points
    return max((sample.max_hit_points for sample in own), default=None)


def damage_in_window(damage_taken: tuple[DamageTakenEvent, ...], death: Death) -> int:
    """What reached the player in the `WINDOW_MS` up to the death: health damage and absorbs.

    Overkill is left out. It is damage past zero health, so counting it would
    let a lethal hit fill the window by itself and read every heavy blow as a
    burst.
    """
    start = death.timestamp_ms - WINDOW_MS
    return sum(
        hit.health_damage + hit.absorbed
        for hit in damage_taken
        if hit.actor_id == death.actor_id and start <= hit.timestamp_ms <= death.timestamp_ms
    )


def kind_of(lethal: DamageTakenEvent, window_damage: int, max_hit_points: int) -> DeathKind:
    """The four ways to die, tested in this order; the first that holds wins."""
    if lethal.overkill >= max_hit_points:
        return DeathKind.SCRIPTED
    whole_hit = lethal.health_damage + lethal.absorbed + lethal.overkill
    if whole_hit >= ONE_HIT_SHARE * max_hit_points:
        return DeathKind.ONE_SHOT
    if window_damage >= WINDOW_SHARE * max_hit_points:
        return DeathKind.BURST
    return DeathKind.ATTRITION


def read_deaths(loaded: LoadedEncounter) -> tuple[DeathReading, ...]:
    """Every roster death of the pull, in `death_order`, with its kind.

    The killing blow is `lethal_hit`'s, the one definition the death cards also
    read. Where it finds none, or the log never read the player's health, the
    death is UNJUDGED rather than guessed.
    """
    lost = lost_at(loaded)
    readings: list[DeathReading] = []
    for order, death in enumerate(roster_deaths_in_order(loaded), start=1):
        judged = judge_death(loaded.damage_taken, loaded.health_samples, death)
        readings.append(
            DeathReading(
                death=death,
                order=order,
                before_loss=lost is None or death_order(death) <= death_order(lost),
                is_loss=lost is not None and death_order(death) == death_order(lost),
                kind=judged.kind,
                max_hit_points=judged.max_hit_points,
                killing_hit=judged.killing_hit,
                window_damage=judged.window_damage,
            )
        )
    return tuple(readings)


def judge_death(
    damage_taken: tuple[DamageTakenEvent, ...],
    samples: tuple[HealthSample, ...],
    death: Death,
) -> Judgement:
    """How one death happened, on a raid pull or on a key.

    The killing blow is `lethal_hit`'s, the one definition the death cards also
    read. Where it finds none, or the log never read the player's health, the
    death is UNJUDGED rather than guessed.
    """
    lethal = lethal_hit(damage_taken, death)
    maximum = max_hit_points_at(samples, death.actor_id, death.timestamp_ms)
    if lethal is None or maximum is None:
        return Judgement(kind=DeathKind.UNJUDGED, max_hit_points=maximum)
    window = damage_in_window(damage_taken, death)
    return Judgement(
        kind=kind_of(lethal, window, maximum),
        max_hit_points=maximum,
        killing_hit=lethal.health_damage + lethal.absorbed + lethal.overkill,
        window_damage=window,
    )

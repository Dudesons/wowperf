# ABOUTME: How a death happened and how fast it came, read from the hits on the dying player.
# ABOUTME: Scripted, one-shot, burst or attrition, by fixed shares of one life; no boss knowledge.

from collections.abc import Sequence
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

SPEED_LOOK_BACK_MS = 60_000
"""How long before a death the hits that took its life are looked for. Ten seconds misses a few
slow deaths of the lab's base (read 2026-12-23, over every counted death of it)."""

FAST_TENTHS = 10
"""A burst is under a second when its time, as the page writes it, is under this many tenths.
Damage that lands once a second gathers deaths at one second, which a line at 1 000 ms would
cut in two (design `2026-12-23-lab-readability-design.md` section 4.1)."""


class DeathKind(StrEnum):
    """How a death happened. UNJUDGED is the explicit unknown, never a fifth way to die."""

    SCRIPTED = "scripted"
    ONE_SHOT = "one_shot"
    BURST = "burst"
    ATTRITION = "attrition"
    UNJUDGED = "unjudged"


class DeathClass(StrEnum):
    """What a page says of a death. A burst is one of two classes, by its time."""

    SCRIPTED = "scripted"
    ONE_SHOT = "one_shot"
    UNDER_ONE = "under_one"
    ONE_TO_THREE = "one_to_three"
    OVER_THREE = "over_three"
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


class LastOfLife(Frozen):
    """Over how long the last of a life went, and in how many hits."""

    took_ms: int
    hits: int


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


def last_of_life(
    damage_taken: Sequence[DamageTakenEvent],
    death: Death,
    kind: DeathKind,
    max_hit_points: int | None,
    previous_death_ms: int | None = None,
) -> LastOfLife | None:
    """How long the last `WINDOW_SHARE` of a life took to go, and how many hits took it.

    Read back from the death, the hits run to the one that makes the share,
    shields counted and overkill left out, as the burst test counts them. A
    life is read back `SPEED_LOOK_BACK_MS` at most, and never past
    `previous_death_ms`, the player's previous death of any kind. A hit that
    took neither health nor a shield is not one of them: a blow dodged, parried
    or met while immune is in the log too. Of two hits at one instant, the
    later in `damage_taken` is the nearer the death.

    None for a death judged on its killing blow alone, which says how it killed
    by itself, for an unjudged one, and where the hits read never make the
    share.
    """
    if kind not in (DeathKind.BURST, DeathKind.ATTRITION) or max_hit_points is None:
        return None
    since = death.timestamp_ms - SPEED_LOOK_BACK_MS
    own = sorted(
        (
            hit
            for hit in damage_taken
            if hit.actor_id == death.actor_id
            and since <= hit.timestamp_ms <= death.timestamp_ms
            and (previous_death_ms is None or hit.timestamp_ms > previous_death_ms)
            and hit.health_damage + hit.absorbed > 0
        ),
        key=lambda hit: hit.timestamp_ms,
    )
    lost = 0
    for hits, hit in enumerate(reversed(own), start=1):
        lost += hit.health_damage + hit.absorbed
        if lost >= WINDOW_SHARE * max_hit_points:
            return LastOfLife(took_ms=death.timestamp_ms - hit.timestamp_ms, hits=hits)
    return None


def tenths(took_ms: int) -> int:
    """A time in tenths of a second, a half rounded up."""
    return (took_ms + 50) // 100


def death_class(kind: DeathKind, took_ms: int | None) -> DeathClass:
    """The class of a death of `kind` whose last of a life took `took_ms`.

    The line at a second is drawn on the figure the page writes. A burst with
    no time is unknown, never guessed.
    """
    if kind is DeathKind.BURST:
        if took_ms is None:
            return DeathClass.UNJUDGED
        return DeathClass.UNDER_ONE if tenths(took_ms) < FAST_TENTHS else DeathClass.ONE_TO_THREE
    if kind is DeathKind.ATTRITION:
        return DeathClass.OVER_THREE
    return DeathClass(kind.value)

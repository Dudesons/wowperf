# ABOUTME: One raider's damage and buffs received, beside the players of their specialisation.
# ABOUTME: Pure: each player gives one figure, a kill's read at the moments the raider was alive.

from collections import defaultdict
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from statistics import median, quantiles
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.domain.comparison.sample import MIN_SAMPLE_FOR_AGGREGATE
from wowperf.lab.kill_cut import Cut, cut_at
from wowperf.lab.received import ReceivedRules

MIN_PEERS = MIN_SAMPLE_FOR_AGGREGATE
"""Below this many players no band is drawn (design `2026-12-25-lab-player-page-design.md`
section 3.3)."""

PHASE_FLOOR_MS = 10_000
"""A phase counts for a pull in which the player was alive this long in it, as the boss page
counts one."""

Seat = tuple[str, int, int]
"""One player in one pull: the report's code, the fight and the actor."""

Span = tuple[int, int]
"""A stretch of time, from one moment to another, in ms."""


class Alive(NamedTuple):
    """How long one player played one pull. `reach_ms` is the pull up to its loss, or its end on
    a kill; `alive_ms` ends at the player's first death where that came sooner. `phases` is
    `alive_ms` by phase, with None for what no phase covers: all of it on a boss that names
    none."""

    seat: Seat
    reach_ms: int
    alive_ms: int
    phases: Mapping[int | None, int]


class Dealt(NamedTuple):
    """What one player did to one type of enemy at one moment, while alive. `in_phase_ms` is how
    far into the phase it was, or into the pull where there is none."""

    seat: Seat
    phase_id: int | None
    in_phase_ms: int
    game_id: int
    damage: int


class Held(NamedTuple):
    """One stretch a buff sat on a player, in ms from the pull's start and within the time they
    were alive. `giver` is the class and specialisation of the player who gave it, None where
    the holder gave it to themself."""

    seat: Seat
    ability_id: int
    giver: tuple[str, str] | None
    start_ms: int
    end_ms: int


class PhaseDamage(Frozen):
    """One player's damage in one phase, over one pull or several, and the time it took. Both
    count a kill's moments for the share of the raider's pulls still there."""

    lived_ms: float
    total: float
    by_target: dict[int, float]


class PeerBand(Frozen):
    """The peers' figures: the median, the middle half, the whole range, and how many."""

    median: float
    low_half: float
    high_half: float
    low: float
    high: float
    count: int


def peer_band(values: Sequence[float]) -> PeerBand | None:
    """The band `values` make, None below `MIN_PEERS` of them."""
    if len(values) < MIN_PEERS:
        return None
    low_half, _, high_half = quantiles(values, n=4, method="inclusive")
    return PeerBand(
        median=median(values), low_half=low_half, high_half=high_half,
        low=min(values), high=max(values), count=len(values),
    )


def phase_cuts(pulls: Iterable[Alive]) -> dict[int | None, Cut]:
    """The cut the raider's pulls make in each phase, by how long they were alive in it. A pull
    in which they were there less than `PHASE_FLOOR_MS` does not count."""
    lengths: dict[int | None, list[int]] = defaultdict(list)
    for pull in pulls:
        for phase_id, ms in pull.phases.items():
            if ms >= PHASE_FLOOR_MS:
                lengths[phase_id].append(ms)
    return {phase_id: cut_at(found) for phase_id, found in lengths.items()}


def damage_by_seat(
    alive: Iterable[Alive],
    dealt: Iterable[Dealt],
    cuts: Mapping[int | None, Cut] | None = None,
) -> dict[Seat, dict[int | None, PhaseDamage]]:
    """What each player did in each phase that counts for them. With `cuts`, a moment counts for
    the share of the raider's pulls still in the phase then, and so does the time (design
    section 3.4); a phase the raider was in on no pull is left out."""
    lived: dict[tuple[Seat, int | None], float] = {}
    for pull in alive:
        for phase_id, ms in pull.phases.items():
            if ms >= PHASE_FLOOR_MS and (cuts is None or phase_id in cuts):
                counted = ms if cuts is None else cuts[phase_id].lived(ms)
                lived[pull.seat, phase_id] = counted
    targets: dict[tuple[Seat, int | None], dict[int, float]] = {
        key: defaultdict(float) for key in lived
    }
    for hit in dealt:
        found = targets.get((hit.seat, hit.phase_id))
        if found is not None:
            weight = 1.0 if cuts is None else cuts[hit.phase_id].share(hit.in_phase_ms)
            found[hit.game_id] += weight * hit.damage
    players: dict[Seat, dict[int | None, PhaseDamage]] = defaultdict(dict)
    for (seat, phase_id), lived_ms in lived.items():
        by_target = targets[seat, phase_id]
        players[seat][phase_id] = PhaseDamage(
            lived_ms=lived_ms, total=sum(by_target.values()), by_target=dict(by_target)
        )
    return dict(players)


def joined(spans: Iterable[Span]) -> list[Span]:
    """The stretches `spans` cover together, in order, none of them overlapping."""
    found: list[Span] = []
    for start_ms, end_ms in sorted(spans):
        if found and start_ms <= found[-1][1]:
            found[-1] = (found[-1][0], max(found[-1][1], end_ms))
        else:
            found.append((start_ms, end_ms))
    return found


def time_over(spans: Iterable[Span], cut: Cut | None = None) -> float:
    """How long `spans` cover together, in ms. With `cut`, a moment counts for the share of the
    raider's pulls in which they were still alive then."""

    def before(at_ms: int) -> float:
        return at_ms if cut is None else cut.lived(at_ms)

    return sum(before(end_ms) - before(start_ms) for start_ms, end_ms in joined(spans))


def time_under(
    bands: Iterable[Held],
    cut: Cut | None = None,
    lasts: Callable[[int], int | None] = lambda _: None,
) -> float:
    """How long the bands cover, in ms, as `time_over` counts it: two givers at once hold a buff
    on a player once. A band counts for no more than its ability lasts."""
    spans = []
    for band in bands:
        most = lasts(band.ability_id)
        end_ms = band.end_ms if most is None else min(band.end_ms, band.start_ms + most)
        spans.append((band.start_ms, end_ms))
    return time_over(spans, cut)


def raider_holds(
    rules: ReceivedRules, received: Iterable[Held], pulls: Collection[Seat]
) -> frozenset[int]:
    """The entries the raider receives on a night: those they held in at least half of `pulls`,
    their pulls whose buffs were read (design section 4.3)."""
    on: dict[int, set[Seat]] = defaultdict(set)
    for band in received:
        if band.giver is not None and band.seat in pulls:
            on[band.ability_id].add(band.seat)
    return frozenset(
        given.ability_id for given in rules.gives
        if on[given.ability_id] and 2 * len(on[given.ability_id]) >= len(pulls)
    )


def peers_hold(
    rules: ReceivedRules, received: Iterable[Held], peers: Iterable[Seat]
) -> dict[Seat, frozenset[int]]:
    """The entries each peer received: those another player gave them at all in their kill."""
    entries = {given.ability_id for given in rules.gives}
    found: dict[Seat, set[int]] = {seat: set() for seat in peers}
    for band in received:
        if band.giver is not None and band.ability_id in entries and band.seat in found:
            found[band.seat].add(band.ability_id)
    return {seat: frozenset(held) for seat, held in found.items()}


class Footing(StrEnum):
    """What the raider's damage can be set beside, or why it cannot."""

    EVEN = "even"
    """At least `MIN_PEERS` players received what the raider did."""
    UNEVEN = "uneven"
    """Fewer than that did."""
    UNREAD = "unread"
    """No pull of the raider's that night had its buffs read: their situation is not known."""
    FEW = "few"
    """Fewer than `MIN_PEERS` players of the specialisation in the kills."""
    NO_KILL = "no_kill"
    """No kill of another guild to read the night against."""


def footing(kills: int, peers: int, read: int, alike: int) -> Footing:
    """`kills` near the night, `peers` of the specialisation in them, `read` pulls of the raider's
    whose buffs were read, and `alike` peers in the raider's situation."""
    if not kills:
        return Footing.NO_KILL
    if peers < MIN_PEERS:
        return Footing.FEW
    if not read:
        return Footing.UNREAD
    return Footing.EVEN if alike >= MIN_PEERS else Footing.UNEVEN

# ABOUTME: How a raider moves: their silences while running or standing, and the runs of their own.
# ABOUTME: Pure. A run is theirs alone where both halves of the night's pulls set it apart.

from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from statistics import median, quantiles
from typing import NamedTuple

from wowperf.lab.player_measures import Seat, Span

SECOND_MS = 1_000

RUNNING_YARDS = 3.5
"""A second in which a player moved this far is spent running: half of the seven yards a
character runs in one. At 2 or 5 yards the running half says the same of a raider (design
`2026-12-26-lab-player-placement-design.md` section 4)."""

WINDOW_MS = 5_000
"""The stretches of a phase in which a raider's yards are set beside their peers'."""

LEAST_PULLS = 5
"""A raider's usual yards on one night are read on so many pulls."""

LEAST_HALF = 3
"""And a window sets them apart on so many of each half of them."""

LEAST_PEERS = 10
"""Nine peers in ten cannot be told on fewer."""

FURTHER_YARDS = 10
"""How far beyond the peers' median a run must be, in yards, to be worth a word."""


class Way(StrEnum):
    RUNNING = "running"
    STANDING = "standing"
    UNPLACED = "unplaced"


def by_way(silences: Iterable[Span], paces: Mapping[int, float]) -> dict[Way, list[Span]]:
    """The silences cut at each whole second of the pull, by what the player did in it. `paces`
    is how many yards they moved in each second whose place the log gives."""
    found: dict[Way, list[Span]] = {way: [] for way in Way}
    for start_ms, end_ms in silences:
        for second in range(start_ms // SECOND_MS, -(-end_ms // SECOND_MS)):
            pace = paces.get(second)
            way = (
                Way.UNPLACED if pace is None
                else Way.RUNNING if pace >= RUNNING_YARDS else Way.STANDING
            )
            found[way].append(
                (max(start_ms, second * SECOND_MS), min(end_ms, (second + 1) * SECOND_MS))
            )
    return found


class Run(NamedTuple):
    """How far one player moved in one window they lived whole. `at_ms` is where it starts in
    their pull."""

    seat: Seat
    phase_id: int | None
    window: int
    at_ms: int
    yards: float


class Moment(NamedTuple):
    """Windows in a row in which the raider runs apart from their peers, first and last."""

    phase_id: int | None
    first: int
    last: int


def tenth_from_the_top(values: Sequence[float]) -> float:
    """What nine in ten of `values` stay under."""
    return quantiles(values, n=10, method="inclusive")[-1]


def _by_window(runs: Iterable[Run]) -> dict[tuple[int | None, int], dict[Seat, float]]:
    found: dict[tuple[int | None, int], dict[Seat, float]] = defaultdict(dict)
    for run in runs:
        found[run.phase_id, run.window][run.seat] = run.yards
    return found


def _is_apart(mine: Mapping[Seat, float], peers: Collection[float]) -> bool:
    """Whether the raider's usual yards are beyond nine peers in ten, and by enough, over all
    their pulls and over each half of them. A half is every other pull of the night, so that a
    plan that changed in its middle stands in both."""
    pulls = [mine[seat] for seat in sorted(mine)]
    halves = pulls[::2], pulls[1::2]
    if min(map(len, halves)) < LEAST_HALF or len(peers) < LEAST_PEERS:
        return False
    values = list(peers)
    least = max(tenth_from_the_top(values), median(values) + FURTHER_YARDS)
    return all(median(each) >= least for each in (pulls, *halves))


def moments_of(mine: Iterable[Run], peers: Iterable[Run]) -> list[Moment]:
    """The raider's moments on one night, in the fight's order. `mine` are their runs of that
    night alone, on the page's specialisation, as the peers'. Two windows in a row are one
    moment as long as enough of both sides lived it whole to say how far they went."""
    beside = _by_window(peers)
    own = _by_window(mine)
    apart = [
        key for key, yards in own.items() if _is_apart(yards, beside.get(key, {}).values())
    ]
    found: list[Moment] = []
    pulls: set[Seat] = set()
    others: set[Seat] = set()
    for key in sorted(apart, key=lambda key: (key[0] is None, key[0] or 0, key[1])):
        phase_id, window = key
        lived, crowd = pulls & own[key].keys(), others & beside[key].keys()
        if (
            found and found[-1].phase_id == phase_id and found[-1].last == window - 1
            and len(lived) >= LEAST_PULLS and len(crowd) >= LEAST_PEERS
        ):
            found[-1] = found[-1]._replace(last=window)
            pulls, others = lived, crowd
        else:
            found.append(Moment(phase_id, window, window))
            pulls, others = set(own[key]), set(beside[key])
    return found


def yards_over(runs: Iterable[Run], moment: Moment) -> dict[Seat, float]:
    """How far each player moved over a whole moment, those who did not live all of it aside."""
    found: dict[Seat, list[float]] = defaultdict(list)
    for run in runs:
        if run.phase_id == moment.phase_id and moment.first <= run.window <= moment.last:
            found[run.seat].append(run.yards)
    whole = moment.last - moment.first + 1
    return {seat: sum(yards) for seat, yards in found.items() if len(yards) == whole}


def is_shared(one: Moment, others: Iterable[Moment]) -> bool:
    """Whether a teammate has a moment that touches this one."""
    return any(
        other.phase_id == one.phase_id and other.first <= one.last and one.first <= other.last
        for other in others
    )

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


def _by_window(runs: Iterable[Run]) -> dict[tuple[int | None, int], dict[Seat, Run]]:
    found: dict[tuple[int | None, int], dict[Seat, Run]] = defaultdict(dict)
    for run in runs:
        found[run.phase_id, run.window][run.seat] = run
    return found


def _is_told(pulls: int, peers: int) -> bool:
    """Whether enough of both sides lived a window whole for it to set the raider apart."""
    return pulls >= 2 * LEAST_HALF and peers >= LEAST_PEERS


def can_tell(mine: Iterable[Run], peers: Iterable[Run]) -> bool:
    """Whether a moment can be looked for at all: with no such window, that the page shows none
    says nothing of the raider."""
    beside = _by_window(peers)
    return any(
        _is_told(len(own), len(beside.get(key, ()))) for key, own in _by_window(mine).items()
    )


def _is_apart(mine: Mapping[Seat, Run], peers: Collection[Run]) -> bool:
    """Whether the raider's usual yards are beyond nine peers in ten, and by enough, over each
    half of their pulls, and so over all of them. A half is every other pull of the night, so
    that a plan that changed in its middle stands in both."""
    if not _is_told(len(mine), len(peers)):
        return False
    pulls = [mine[seat].yards for seat in sorted(mine)]
    values = [run.yards for run in peers]
    least = max(tenth_from_the_top(values), median(values) + FURTHER_YARDS)
    return all(median(each) >= least for each in (pulls[::2], pulls[1::2]))


def _going_on(
    seats: Collection[Seat], before: Mapping[Seat, Run], now: Mapping[Seat, Run]
) -> set[Seat]:
    """Those of `seats` whose window `now` follows the one before at once. The phase may have
    been left between the two."""
    return {
        seat for seat in seats
        if seat in now and now[seat].at_ms == before[seat].at_ms + WINDOW_MS
    }


def moments_of(mine: Iterable[Run], peers: Iterable[Run]) -> list[Moment]:
    """The raider's moments on one night, by when they come in the fight. `mine` are their runs
    of that night alone, on the page's specialisation, as the peers'. Two windows in a row are
    one moment as long as enough of both sides went through it whole and in one go."""
    own, beside = _by_window(mine), _by_window(peers)
    apart = [
        key for key, runs in own.items() if _is_apart(runs, beside.get(key, {}).values())
    ]
    found: list[tuple[Moment, set[Seat], set[Seat]]] = []
    for phase_id, window in sorted(apart, key=lambda key: (key[0] is None, key[0] or 0, key[1])):
        here = phase_id, window
        if found and found[-1][0][::2] == (phase_id, window - 1):
            before = phase_id, window - 1
            moment, pulls, others = found[-1]
            lived = _going_on(pulls, own[before], own[here])
            crowd = _going_on(others, beside[before], beside[here])
            if len(lived) >= LEAST_PULLS and len(crowd) >= LEAST_PEERS:
                found[-1] = moment._replace(last=window), lived, crowd
                continue
        found.append((Moment(phase_id, window, window), set(own[here]), set(beside[here])))

    def when(each: tuple[Moment, set[Seat], set[Seat]]) -> float:
        moment, pulls, _ = each
        return median(own[moment.phase_id, moment.first][seat].at_ms for seat in pulls)

    return [moment for moment, _, _ in sorted(found, key=when)]


def yards_over(runs: Iterable[Run], moment: Moment) -> dict[Seat, float]:
    """How far each player moved over a moment, those who did not live all of it in one go
    aside."""
    found: dict[Seat, list[Run]] = defaultdict(list)
    for run in runs:
        if run.phase_id == moment.phase_id and moment.first <= run.window <= moment.last:
            found[run.seat].append(run)
    more = moment.last - moment.first
    return {
        seat: sum(run.yards for run in each) for seat, each in found.items()
        if len(each) == more + 1
        and max(run.at_ms for run in each) - min(run.at_ms for run in each) == more * WINDOW_MS
    }


def is_shared(one: Moment, others: Iterable[Moment]) -> bool:
    """Whether a teammate has a moment that touches this one."""
    return any(
        other.phase_id == one.phase_id and other.first <= one.last and one.first <= other.last
        for other in others
    )

# ABOUTME: How a raider moves: their silences while running or standing, their own runs and leaps.
# ABOUTME: Pure. Either is theirs alone where both halves of the night's pulls set it apart.

import math
from collections import Counter, defaultdict
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from statistics import mean, median, quantiles
from typing import NamedTuple

from wowperf.lab.measures import PullKey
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

LEAP_YARDS = 14
"""A second in which a player moved this far is a leap or a throw: twice what a character runs
in one. The log does not tell the two apart (design `2026-12-26-lab-player-moments-design.md`
section 2)."""

LEAPING_LEAST = 1 / 2
"""A leap is the raider's habit in a window where it comes on this share of their pulls."""

PEERS_LEAPING_MOST = 1 / 4
"""And theirs alone where no more than this share of their peers leap in it too."""

SELDOM = 1 / 5
"""What comes in more than this share of the night's windows says nothing of one moment."""

SEEN_LEAST = 1 / 2
"""What a moment holds is what comes in it on this share of its pulls."""

SAME_PLACE_YARDS = 15
"""Two places of a boss nearer than this are one: it is struck from all around it."""

PLACE_PULLS = 3
"""A boss is drawn where it strikes on so many of the raider's pulls."""

Place = tuple[float, float]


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
    """How far one player moved in one window they lived whole, its leaps aside. `at_ms` is
    where it starts in their pull. `fastest` is the yards of its fastest second, `fastest_at`,
    counted from the pull's start. `held` is the enemy that strikes them as it opens, for a tank
    alone."""

    seat: Seat
    phase_id: int | None
    window: int
    at_ms: int
    yards: float
    fastest: float
    fastest_at: int
    held: int | None

    @property
    def has_leap(self) -> bool:
        return self.fastest >= LEAP_YARDS


class Swing(NamedTuple):
    """One melee hit a player took, and the type of the enemy that struck it."""

    at_ms: int
    game_id: int
    is_boss: bool


def held_in(swings: Iterable[Swing], start_ms: int, end_ms: int) -> int | None:
    """The enemy that struck a player most in a stretch, the latest of two that did as much. A
    boss counts before the adds that strike with it: they swing faster, and it is what the tank
    is there for."""
    met = [swing for swing in swings if start_ms <= swing.at_ms < end_ms]
    here = [swing for swing in met if swing.is_boss] or met
    counts = Counter(swing.game_id for swing in here)
    last = {swing.game_id: swing.at_ms for swing in here}
    return max(counts, key=lambda enemy: (counts[enemy], last[enemy]), default=None)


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


def alike(mine: Sequence[Run], *others: Sequence[Run]) -> list[list[Run]]:
    """`mine`, then each of `others`, on what is comparable: in each window, those whom the enemy
    that strikes the raider on most of their pulls strikes too. Only tanks have one."""
    usual = {}
    for key, runs in _by_window(mine).items():
        held = [runs[seat].held for seat in sorted(runs)]
        counts, last = Counter(held), {enemy: at for at, enemy in enumerate(held)}
        usual[key] = max(counts, key=lambda enemy: (counts[enemy], last[enemy]))
    return [
        [
            run for run in each
            if (run.phase_id, run.window) in usual
            and usual[run.phase_id, run.window] == run.held
        ]
        for each in (mine, *others)
    ]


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


def _halves(mine: Mapping[Seat, Run]) -> tuple[list[Run], list[Run]]:
    """The raider's pulls in two. A half is every other pull of the night, so that a plan that
    changed in its middle stands in both."""
    pulls = [mine[seat] for seat in sorted(mine)]
    return pulls[::2], pulls[1::2]


def _is_apart(mine: Mapping[Seat, Run], peers: Collection[Run]) -> bool:
    """Whether the raider's usual yards are beyond nine peers in ten, and by enough, over each
    half of their pulls, and so over all of them."""
    if not _is_told(len(mine), len(peers)):
        return False
    values = [run.yards for run in peers]
    least = max(tenth_from_the_top(values), median(values) + FURTHER_YARDS)
    return all(median(run.yards for run in half) >= least for half in _halves(mine))


def _leaps_apart(mine: Mapping[Seat, Run], peers: Collection[Run]) -> bool:
    """Whether the raider leaps, or is thrown, on enough of each half of their pulls, and few
    enough of their peers."""
    if not _is_told(len(mine), len(peers)):
        return False
    return (
        mean(run.has_leap for run in peers) <= PEERS_LEAPING_MOST
        and all(mean(run.has_leap for run in half) >= LEAPING_LEAST for half in _halves(mine))
    )


Windows = Mapping[tuple[int | None, int], Mapping[Seat, Run]]


def _set_apart(
    own: Windows, beside: Windows,
    is_apart: Callable[[Mapping[Seat, Run], Collection[Run]], bool],
) -> list[tuple[int | None, int]]:
    return sorted(
        (key for key, runs in own.items() if is_apart(runs, beside.get(key, {}).values())),
        key=lambda key: (key[0] is None, key[0] or 0, key[1]),
    )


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
    found: list[tuple[Moment, set[Seat], set[Seat]]] = []
    for phase_id, window in _set_apart(own, beside, _is_apart):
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


def leaps_of(mine: Iterable[Run], peers: Iterable[Run]) -> list[Moment]:
    """The windows of one night in which the raider alone leaps or is thrown, by when they come
    in the fight. Two in a row are two: a leap is over within the second."""
    own, beside = _by_window(mine), _by_window(peers)
    return sorted(
        (
            Moment(phase_id, window, window)
            for phase_id, window in _set_apart(own, beside, _leaps_apart)
        ),
        key=lambda moment: median(
            run.at_ms for run in own[moment.phase_id, moment.first].values()
        ),
    )


class Moves(NamedTuple):
    """Where one of the raid moves apart from their peers on one night."""

    runs: list[Moment]
    leaps: list[Moment]


def moves_of(mine: Sequence[Run], peers: Sequence[Run]) -> Moves:
    own, beside = alike(mine, peers)
    return Moves(moments_of(own, beside), leaps_of(own, beside))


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


Event = tuple[PullKey, str, int]
"""Something named that came in a pull, so many milliseconds into it."""


def seldom(events: Iterable[Event], lengths: Mapping[PullKey, int]) -> set[str]:
    """The names that come in few enough of the pulls' windows, counted from each pull's start,
    to say something of the moments they do come in. `lengths` is how long each is read."""
    windows = sum(length // WINDOW_MS for length in lengths.values())
    found: dict[str, set[tuple[PullKey, int]]] = defaultdict(set)
    for pull, name, at_ms in events:
        if at_ms < lengths[pull]:
            found[name].add((pull, at_ms // WINDOW_MS))
    return {name for name, met in found.items() if len(met) <= SELDOM * windows}


def seen_in(events: Iterable[Event], spans: Mapping[PullKey, Span]) -> list[str]:
    """The names that come within the span of enough of the pulls, by when they do."""
    first: dict[str, dict[PullKey, int]] = defaultdict(dict)
    for pull, name, at_ms in events:
        if pull in spans and spans[pull][0] <= at_ms < spans[pull][1]:
            since = at_ms - spans[pull][0]
            first[name][pull] = min(since, first[name].get(pull, since))
    kept = [name for name, met in first.items() if len(met) >= SEEN_LEAST * len(spans)]
    return sorted(kept, key=lambda name: (median(first[name].values()), name))


def near(one: Place, other: Place) -> bool:
    return math.dist(one, other) <= SAME_PLACE_YARDS


def common_place(places: Sequence[Place]) -> Place | None:
    """The middle of the places most of a boss's pulls agree on, None where too few do."""
    around = max(
        ([other for other in places if near(one, other)] for one in places), key=len, default=[]
    )
    if len(around) < PLACE_PULLS:
        return None
    return median(x for x, _ in around), median(y for _, y in around)

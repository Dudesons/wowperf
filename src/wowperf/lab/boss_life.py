# ABOUTME: The boss's life over a pull, rebuilt from the damage dealt to it, and checked.
# ABOUTME: Pure: the full life, the check on each pull, the medians, still stretches and adds.

import math
from collections.abc import Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from statistics import median
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.measures import PullKey

STEP_MS = 5_000
"""A life is read every five seconds."""

OFF_POINTS = 1
"""How far a pull's rebuilt life may end from the health the log states, in points."""

STATED_AT_MOST = 90
"""A pull that left the boss above this health says too little of its full life: the rounding of
the health stated weighs too much on it."""

LEAST_PULLS = 3
"""How many pulls a full life is read on at least, and a median over the pulls of a night; as many
killed copies for an add's."""

STILL_MS = 30_000
STILL_POINTS = 0.5
"""A life stands still while it loses less than this over at least so long."""

IN_TIME = 0.9
"""The time an add is judged by is the one within which this share of the kills' own died."""

MOST_KILLS = 0.5
"""An add matters where at least this share of the kills killed one."""


class PullTotal(NamedTuple):
    """All the damage one pull dealt to the boss, and the health the log states at its end."""

    pull: PullKey
    size: int
    dealt: int
    stated: float | None


class Moment(NamedTuple):
    """A moment of a pull, and the life left then, in percent."""

    at_ms: int
    left: float


class PullLife(Frozen):
    """The boss's life over one pull: every `STEP_MS` while it is not lost, at its loss, and at
    the opening of each phase it reached before it."""

    steps: tuple[float, ...]
    end: Moment
    openings: Mapping[int, Moment]


class LifeState(StrEnum):
    """Whether a night's lives are drawn: TOO_FEW is a boss with too few pulls to read its full
    life on, and NOT_ONE_LIFE a night whose stated health the damage does not rebuild, a pull that
    states none included: the boss has no single life, or its life changed between that night and
    the other pulls held, on which its full life is read too."""

    READ = "read"
    TOO_FEW = "too_few"
    NOT_ONE_LIFE = "not_one_life"


class NightLives(Frozen):
    """A night's pulls whose life is read, none unless its state is READ, and how many are left
    out: `unproven` do not end where the log says or state no health, and `unsized` are at a raid
    size with too few pulls to read a full life on."""

    state: LifeState
    pulls: Mapping[PullKey, PullLife] = {}
    unproven: int = 0
    unsized: int = 0


class BossLives(Frozen):
    """The boss's life on our nights, by report code, and on the kills beside them: none where
    fewer than `LEAST_PULLS` are read. `unread_kills` counts the kills asked for whose life is not
    read, whatever the reason, and whether or not the others are enough to be used."""

    nights: Mapping[str, NightLives]
    kills: Mapping[PullKey, PullLife]
    unread_kills: int = 0


def full_lives(totals: Iterable[PullTotal]) -> dict[int, float]:
    """The boss's full life by raid size: the median of what each pull says of it, over at least
    `LEAST_PULLS`. A pull that left the boss at 40 % dealt 60 % of it."""
    said: dict[int, list[float]] = {}
    for total in totals:
        if total.stated is not None and total.stated <= STATED_AT_MOST and total.dealt:
            said.setdefault(total.size, []).append(total.dealt / (1 - total.stated / 100))
    return {size: median(lives) for size, lives in said.items() if len(lives) >= LEAST_PULLS}


def life_left(dealt: int, full: float) -> float:
    """The life left once `dealt` is gone, in percent, never below none."""
    return max(0.0, 100 * (1 - dealt / full))


def agrees(total: PullTotal, full: float) -> bool:
    """Whether the pull ends where the log says it does. A pull that dealt more than the full life
    is as far off as one that dealt less, though its life is drawn at none."""
    return (
        total.stated is not None
        and abs(100 * (1 - total.dealt / full) - total.stated) <= OFF_POINTS
    )


def night_state(totals: Sequence[PullTotal], full: Mapping[int, float]) -> LifeState:
    """Whether the lives of a night's pulls can be drawn: not where more than half of those whose
    full life is known end elsewhere than the log says."""
    known = [total for total in totals if total.size in full]
    if not known:
        return LifeState.TOO_FEW
    off = sum(not agrees(total, full[total.size]) for total in known)
    return LifeState.NOT_ONE_LIFE if 2 * off > len(known) else LifeState.READ


def read_pulls(
    totals: Sequence[PullTotal], full: Mapping[int, float]
) -> dict[PullKey, float]:
    """The full life each pull is read against, for those that agree with the log."""
    return {
        total.pull: full[total.size]
        for total in totals
        if total.size in full and agrees(total, full[total.size])
    }


def median_line(pulls: Collection[PullLife], least: int = LEAST_PULLS) -> list[tuple[float, int]]:
    """The median life every `STEP_MS` over the pulls still going then, and how many they are. It
    stops where fewer than `least` are left."""
    line: list[tuple[float, int]] = []
    for step in range(max((len(pull.steps) for pull in pulls), default=0)):
        there = [pull.steps[step] for pull in pulls if step < len(pull.steps)]
        if len(there) < least:
            break
        line.append((median(there), len(there)))
    return line


class Still(NamedTuple):
    """A stretch over which the life of the kills stands still."""

    start_ms: int
    end_ms: int


def _still(line: Sequence[float], first: int, last: int) -> list[tuple[int, int]]:
    """The longest stretch between two steps over which `line` stands still, and those left on each
    side of it, in order. A loss slow enough makes several, end to end."""
    found = [
        (start, end)
        for start in range(first, last + 1)
        for end in range(start, last + 1)
        if (end - start) * STEP_MS >= STILL_MS and line[start] - line[end] < STILL_POINTS
    ]
    if not found:
        return []
    start, end = max(found, key=lambda each: each[1] - each[0])
    return [*_still(line, first, start), (start, end), *_still(line, end, last)]


def still_stretches(kills: Collection[PullLife]) -> list[Still]:
    """Where the median life of the kills loses less than `STILL_POINTS` over `STILL_MS` or more.
    It is read while every kill is going, so that a kill's end moves no median."""
    line = [left for left, _ in median_line(kills, least=len(kills))]
    return [
        Still(start * STEP_MS, end * STEP_MS) for start, end in _still(line, 0, len(line) - 1)
    ]


class AddCopy(NamedTuple):
    """One add that arrived by its pull's loss, all from the pull's start. `killed_ms` is None
    where it was not dead by then; `dealt` is the damage it had taken by the loss."""

    pull: PullKey
    game_id: int
    name: str | None
    size: int
    wave: int
    arrival_ms: int
    killed_ms: int | None
    reach_ms: int
    dealt: int

    @property
    def took_ms(self) -> int | None:
        return None if self.killed_ms is None else self.killed_ms - self.arrival_ms


class InTime(NamedTuple):
    """How many adds were killed in time, of those whose pull lasted that long after them."""

    killed: int
    judged: int


class AddSide(NamedTuple):
    """One side of a wave: the adds that arrived, the median time those killed took, and those
    killed in time, None where the kills say no time to judge by."""

    arrived: int
    took_ms: float | None
    in_time: InTime | None


class AddWave(NamedTuple):
    """One wave of a type, ours beside the kills'. `limit_ms` is the time it is judged by, and
    `left` the median life of our adds standing at the loss, in percent."""

    wave: int
    ours: AddSide
    kills: AddSide
    limit_ms: int | None
    standing: int
    left: float | None


class AddKind(NamedTuple):
    game_id: int
    name: str | None
    waves: tuple[AddWave, ...]


def time_limit(took: Sequence[int]) -> int | None:
    """The time within which `IN_TIME` of these deaths came, None below `LEAST_PULLS` of them."""
    if len(took) < LEAST_PULLS:
        return None
    return sorted(took)[math.ceil(IN_TIME * len(took)) - 1]


def _side(copies: Sequence[AddCopy], limit_ms: int | None) -> AddSide:
    took = [each.took_ms for each in copies if each.took_ms is not None]
    in_time = None
    if limit_ms is not None:
        judged = [each for each in copies if each.reach_ms - each.arrival_ms >= limit_ms]
        killed = sum(each.took_ms is not None and each.took_ms <= limit_ms for each in judged)
        in_time = InTime(killed, len(judged))
    return AddSide(len(copies), median(took) if took else None, in_time)


def _add_lives(copies: Iterable[AddCopy]) -> dict[tuple[int, int], float]:
    """The full life of each type by raid size: the median damage the copies killed had taken,
    over at least `LEAST_PULLS` of them."""
    dealt: dict[tuple[int, int], list[int]] = {}
    for copy in copies:
        if copy.killed_ms is not None and copy.dealt:
            dealt.setdefault((copy.game_id, copy.size), []).append(copy.dealt)
    return {key: median(found) for key, found in dealt.items() if len(found) >= LEAST_PULLS}


def adds_that_matter(
    ours: Sequence[AddCopy], kills: Sequence[AddCopy], beside: int
) -> tuple[AddKind, ...]:
    """The types at least `MOST_KILLS` of the kills killed one of, among those that came in a
    pull of ours, in the order they first come; each by wave, ours beside the kills'. `beside`
    is how many kills there are, whatever came in them."""
    killers: dict[int, set[PullKey]] = {}
    for copy in kills:
        if copy.killed_ms is not None:
            killers.setdefault(copy.game_id, set()).add(copy.pull)
    kept = {
        game_id for game_id, found in killers.items() if len(found) >= MOST_KILLS * beside
    }
    lives = _add_lives([*ours, *kills])
    by_type: dict[int, list[AddCopy]] = {}
    for copy in sorted(ours, key=lambda each: (each.arrival_ms, each.game_id)):
        if copy.game_id in kept:
            by_type.setdefault(copy.game_id, []).append(copy)
    return tuple(
        AddKind(
            game_id, copies[0].name,
            tuple(
                _wave(
                    wave,
                    [each for each in copies if each.wave == wave],
                    [e for e in kills if e.game_id == game_id and e.wave == wave],
                    lives,
                )
                for wave in sorted({each.wave for each in copies})
            ),
        )
        for game_id, copies in by_type.items()
    )


def _wave(
    wave: int, ours: Sequence[AddCopy], kills: Sequence[AddCopy],
    lives: Mapping[tuple[int, int], float],
) -> AddWave:
    limit = time_limit([each.took_ms for each in kills if each.took_ms is not None])
    standing = [each for each in ours if each.killed_ms is None]
    left = [
        life_left(each.dealt, lives[each.game_id, each.size])
        for each in standing
        if (each.game_id, each.size) in lives
    ]
    return AddWave(
        wave, _side(ours, limit), _side(kills, limit), limit, len(standing),
        median(left) if left else None,
    )

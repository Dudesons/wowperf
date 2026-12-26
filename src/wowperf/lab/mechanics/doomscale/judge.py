# ABOUTME: What became of each Doomscale egg of one pull: who took it, from where, and how it ended.
# ABOUTME: Pure, over moments and positions already read; the boss file's rule holds every figure.

import math
from collections.abc import Mapping, Sequence
from enum import StrEnum
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.mechanics.doomscale.rules import Corner, DoomscaleRule


class Fate(StrEnum):
    """What became of an egg (design `2026-12-26-lab-doomscale-design.md` section 4.2).

    HATCHED is an egg no one carried, GROUND one still there when the pull ended before its
    hatch. UNKNOWN is what the log does not show: how a carry ended, or an egg gone from the
    ground with nobody seen to take it.
    """

    DELIVERED = "delivered"
    CARRIER_DIED = "carrier_died"
    HATCHED = "hatched"
    GROUND = "ground"
    UNKNOWN = "unknown"


class Standing(NamedTuple):
    """Where a player was, in yards, `at_ms` into the pull."""

    at_ms: int
    x: float
    y: float


class PullLog(NamedTuple):
    """What the log says of one pull, each moment in ms from its start: when each kind of add
    appeared, when the shell struck each player and when they died, and where the players
    were: those struck, around their first strike, in `pickups`, and everyone in `roster`, each
    player's places in time order."""

    end_ms: int
    eggs: Sequence[int]
    weakened: Sequence[int] = ()
    ravenous: Sequence[int] = ()
    strikes: Mapping[int, Sequence[int]] = {}
    deaths: Mapping[int, Sequence[int]] = {}
    pickups: Mapping[int, Sequence[Standing]] = {}
    roster: Mapping[int, Sequence[Standing]] = {}


class Bystander(Frozen):
    """A player beside an egg as it hatched: how far, and how long they had been there."""

    player: int
    yards: float
    stood_ms: int


class Egg(Frozen):
    """One egg. `corner` is None where the log does not tell which it was. `player` carried it,
    between the shell's first strike and its last, and `ended_ms` is when it was delivered or
    hatched. `beside` is None where who stood there was not read: only an egg hatched on the
    ground of a known corner has it."""

    corner: str | None
    fate: Fate
    player: int | None = None
    taken_ms: int | None = None
    last_ms: int | None = None
    ended_ms: int | None = None
    beside: tuple[Bystander, ...] | None = None


class _Carry(NamedTuple):
    first_ms: int
    last_ms: int
    player: int


def _carries(rule: DoomscaleRule, strikes: Mapping[int, Sequence[int]]) -> list[_Carry]:
    """Each run of the shell's strikes on one player, the earliest first."""
    found: list[_Carry] = []
    for player, moments in strikes.items():
        runs: list[list[int]] = []
        for at_ms in sorted(moments):
            if runs and at_ms - runs[-1][-1] <= rule.strikes_apart_ms:
                runs[-1].append(at_ms)
            else:
                runs.append([at_ms])
        found.extend(_Carry(run[0], run[-1], player) for run in runs)
    return sorted(found)


def _yards(standing: Standing, corner: Corner) -> float:
    return math.dist((standing.x, standing.y), (corner.x, corner.y))


def _corner(rule: DoomscaleRule, first_ms: int, standings: Sequence[Standing]) -> str | None:
    """The corner the carrier came nearest to around the pickup: by the first strike a mage or
    an evoker has often leapt away from it."""
    reached = [
        (_yards(standing, corner), corner.name)
        for standing in standings
        if -rule.corner_before_ms <= standing.at_ms - first_ms <= rule.corner_after_ms
        for corner in rule.corners
    ]
    yards, name = min(reached, default=(math.inf, ""))
    return name if yards <= rule.corner_yards else None


class _Ends(NamedTuple):
    """How each carry ended, by its place in the list, and the eggs no carry explains."""

    carried: dict[int, tuple[Fate, int]]
    hatched: list[int]
    delivered: list[int]


def _ends(rule: DoomscaleRule, carries: Sequence[_Carry], log: PullLog) -> _Ends:
    """A hatch goes first to the carrier who died with it, and only then a delivery to the
    carry that ended the longest ago: a dead carrier delivers nothing."""
    ends = _Ends({}, [], [])
    for at_ms in sorted(log.ravenous):
        died = [
            (abs(death_ms - at_ms), index)
            for index, carry in enumerate(carries)
            if index not in ends.carried
            for death_ms in log.deaths.get(carry.player, ())
            if carry.first_ms <= death_ms <= carry.last_ms + rule.delivered_within_ms
            and abs(death_ms - at_ms) <= rule.dead_carrier_ms
        ]
        if died:
            ends.carried[min(died)[1]] = (Fate.CARRIER_DIED, at_ms)
        else:
            ends.hatched.append(at_ms)
    for at_ms in sorted(log.weakened):
        ended = [
            (carry.last_ms, index)
            for index, carry in enumerate(carries)
            if index not in ends.carried
            and 0 <= at_ms - carry.last_ms <= rule.delivered_within_ms
        ]
        if ended:
            ends.carried[min(ended)[1]] = (Fate.DELIVERED, at_ms)
        else:
            ends.delivered.append(at_ms)
    return ends


def _beside(rule: DoomscaleRule, corner: Corner, at_ms: int, log: PullLog) -> list[Bystander]:
    """The living players within reach of the corner at `at_ms`, the nearest first, each since
    they last came within it, and no earlier than their last death. A position older than the
    rule allows says nothing of now."""
    found = []
    for player, standings in log.roster.items():
        seen = [
            (standing.at_ms, _yards(standing, corner))
            for standing in standings
            if standing.at_ms <= at_ms
        ]
        if not seen:
            continue
        last_ms, yards = seen[-1]
        if at_ms - last_ms > rule.position_ms or yards > rule.near_yards:
            continue
        deaths = log.deaths.get(player, ())
        if any(last_ms <= death_ms <= at_ms for death_ms in deaths):
            continue
        since_ms = last_ms
        for moment_ms, away in reversed(seen):
            if away > rule.near_yards or since_ms - moment_ms > rule.position_ms:
                break
            if any(moment_ms <= death_ms <= since_ms for death_ms in deaths):
                break
            since_ms = moment_ms
        found.append(Bystander(player=player, yards=yards, stood_ms=at_ms - since_ms))
    return sorted(found, key=lambda each: (each.yards, each.player))


def hatch_of(rule: DoomscaleRule, eggs: Sequence[int]) -> int:
    """When the eggs left on the ground hatch, `eggs` being when each appeared."""
    return min(eggs) + rule.hatch_after_ms


def _never_carried(
    rule: DoomscaleRule, ends: _Ends, count: int, log: PullLog, corners: Sequence[Corner]
) -> list[Egg]:
    """The eggs with no carry: `count` of them, or more where the log shows more end. The log
    ties none to a corner. They take `corners`, those no carry left from, where there is one for
    each and which is which makes no difference."""
    ended = [
        *((Fate.HATCHED, at_ms) for at_ms in ends.hatched),
        *((Fate.DELIVERED, at_ms) for at_ms in ends.delivered),
    ]
    is_over = log.end_ms >= hatch_of(rule, log.eggs) + rule.hatch_within_ms
    silent = Fate.UNKNOWN if is_over else Fate.GROUND
    fates: list[tuple[Fate, int | None]] = [
        *ended, *((silent, None) for _ in range(count - len(ended)))
    ]
    moments = [at_ms for _, at_ms in ended]
    are_alike = len({fate for fate, _ in fates}) == 1 and (
        not moments or max(moments) - min(moments) <= rule.hatch_within_ms
    )
    placed: Sequence[Corner | None] = (
        corners if are_alike and len(corners) == len(fates) else [None] * len(fates)
    )
    return [
        Egg(
            corner=None if corner is None else corner.name, fate=fate, ended_ms=at_ms,
            beside=(
                tuple(_beside(rule, corner, at_ms, log))
                if corner is not None and fate is Fate.HATCHED and at_ms is not None
                and log.roster else None
            ),
        )
        for corner, (fate, at_ms) in zip(placed, fates, strict=True)
    ]


def judge_eggs(rule: DoomscaleRule, log: PullLog) -> tuple[Egg, ...]:
    """Every egg of a pull that saw them: those carried, the first taken first, then the
    others."""
    carries = _carries(rule, log.strikes)
    ends = _ends(rule, carries, log)
    carried = []
    for index, carry in enumerate(carries):
        fate, ended_ms = ends.carried.get(index, (Fate.UNKNOWN, None))
        carried.append(
            Egg(
                corner=_corner(rule, carry.first_ms, log.pickups.get(carry.player, ())),
                fate=fate, player=carry.player, taken_ms=carry.first_ms, last_ms=carry.last_ms,
                ended_ms=ended_ms,
            )
        )
    left_from = {egg.corner for egg in carried}
    corners = [corner for corner in rule.corners if corner.name not in left_from]
    return (*carried, *_never_carried(rule, ends, len(log.eggs) - len(carries), log, corners))

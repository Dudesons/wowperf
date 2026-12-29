# ABOUTME: The rules of the damage timeline: damage by second and source, blows, spells, effects.
# ABOUTME: Pure: hits, bands and starts of casts in, plain figures out; nothing here is drawn.

from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from math import ceil
from statistics import median
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.measures import PullKey

SECOND_MS = 1_000
"""The step of the timeline. A longer one puts two blows a few seconds apart in one."""

LEAST_PULLS = 3
"""A mean is drawn, and a blow, a spell or a phase marked, where this many pulls are there."""

BLOW_TIMES = 2.5
"""A blow is a second at this many times the median second, tanks left out."""

JOIN_SECONDS = 4
"""Blows at most this far apart are one group."""

CLUSTER_SECONDS = 15
"""Groups less than this apart share one button of the zoom."""

CAST_APART_MS = 6_000
"""Starts of one spell at most this far apart are one mark."""

LATE_MS = 1_500
"""An effect begins at most this long after the press that gives it."""

EARLY_MS = 300
"""And at most this long before it: the log can write the effect first."""

COLOURS = 6
"""How many sources have a colour of their own, the constant one apart."""

LISTED_PERCENT = 0.2
"""A source is in the menu from this share of the night's damage."""

CONSTANT_PERCENT = 80
"""A source that hits in this share of the seconds is there all the time: the heaviest of them is
drawn first, in a muted colour."""

TANK = "tank"


class Scope(StrEnum):
    """Who the damage is summed over, a player apart: see `player_scope`."""

    NO_TANKS = "st"
    RAID = "raid"
    TANKS = "tank"
    HEALERS = "heal"
    DAMAGE = "dps"


ROLE_SCOPES = {TANK: Scope.TANKS, "healer": Scope.HEALERS, "damage": Scope.DAMAGE}


def player_scope(player: int) -> str:
    return f"p{player}"


def scopes_of(role: str | None) -> tuple[Scope, ...]:
    """The groups a player of this role counts in. One whose role the log lacks is no tank."""
    own = () if role not in ROLE_SCOPES else (ROLE_SCOPES[role],)
    return (Scope.RAID, *own) if role == TANK else (Scope.RAID, Scope.NO_TANKS, *own)


class Struck(NamedTuple):
    """What one source took from one player in one second of a pull, a shield's part included,
    and how much of it by area hits."""

    pull: PullKey
    player: int
    source: str
    second: int
    amount: int
    area: int


class Sat(NamedTuple):
    """A pull as the timeline reads it: how far it goes, and the role of each player in it."""

    reach_ms: int
    roles: Mapping[int, str | None]


class Series(NamedTuple):
    """The damage a second of one scope, by source, and how many pulls each second is read on:
    none where too few are still going."""

    by_source: Mapping[str, Sequence[float]]
    pulls: Sequence[int]

    def total(self) -> list[float]:
        return [sum(each) for each in zip(*self.by_source.values(), strict=True)] or [
            0.0 for _ in self.pulls
        ]


def seconds_of(reaches_ms: Iterable[int]) -> int:
    """How many seconds the axis holds: up to the loss of the longest pull, one at least."""
    return max(1, ceil(max(reaches_ms) / SECOND_MS))


def read_series(
    struck: Iterable[Struck], pulls: Mapping[PullKey, Sat], seconds: int, *, is_alone: bool = False
) -> dict[str, Series]:
    """The damage of each scope, a mean over the pulls still going at the end of each second and
    holding someone of it: a player's is read on the pulls they were in. With `is_alone` it is one
    pull shown for itself: no mean, and its last second is kept, which its loss cuts short."""
    lengths = {
        key: ceil(sat.reach_ms / SECOND_MS) if is_alone else sat.reach_ms // SECOND_MS
        for key, sat in pulls.items()
    }
    seen: dict[str, set[PullKey]] = defaultdict(set)
    scopes: dict[tuple[PullKey, int], tuple[str, ...]] = {}
    for key, sat in pulls.items():
        for player, role in sat.roles.items():
            scopes[key, player] = (*scopes_of(role), player_scope(player))
            for scope in scopes[key, player]:
                seen[scope].add(key)
    going = {}
    for scope, keys in seen.items():
        there = [sum(lengths[key] > second for key in keys) for second in range(seconds)]
        going[scope] = [n if is_alone or n >= LEAST_PULLS else 0 for n in there]
    found: dict[str, dict[str, list[float]]] = {scope: {} for scope in seen}
    for hit in struck:
        if hit.second >= min(lengths.get(hit.pull, 0), seconds):
            continue
        for scope in scopes.get((hit.pull, hit.player), ()):
            n = going[scope][hit.second]
            if n:
                cells = found[scope].setdefault(hit.source, [0.0] * seconds)
                cells[hit.second] += hit.amount / n
    return {scope: Series(found[scope], going[scope]) for scope in seen}


class Sources(Frozen):
    """The night's sources: those in the menu, the heaviest first and every one with a colour among
    them, and which strike an area. The tones are the names that hold each colour, in its order,
    over the raid without its tanks and over the tanks: the muted colour of what is there all the
    time first, "" where none holds it."""

    listed: tuple[str, ...]
    area: frozenset[str]
    tones: tuple[str, ...]
    tank_tones: tuple[str, ...]
    shares: dict[str, float]


def _heaviest(amounts: Mapping[str, int]) -> list[str]:
    return sorted((each for each in amounts if amounts[each] > 0), key=lambda n: (-amounts[n], n))


def _constant(heaviest: Iterable[str], no_tanks: Series | None) -> str:
    """The first of the `heaviest` that hits in nearly every second drawn, or none, ""."""
    drawn = 0 if no_tanks is None else sum(map(bool, no_tanks.pulls))
    if no_tanks is None or not drawn:
        return ""
    return next(
        (
            name for name in heaviest
            if 100 * sum(map(bool, no_tanks.by_source.get(name, ()))) >= CONSTANT_PERCENT * drawn
        ),
        "",
    )


def read_sources(
    struck: Sequence[Struck], pulls: Mapping[PullKey, Sat], no_tanks: Series | None,
    killers: Iterable[str] = (),
) -> Sources:
    """The sources of our night. A source both families of colours show keeps its colour, and the
    tanks' own take those that are left. `no_tanks` is the night's curve without the tanks, and
    `killers` names what dealt each counted death: what dealt most has a colour, in the sixth's
    place where it is not among the six heaviest."""
    whole: dict[str, int] = defaultdict(int)
    area: dict[str, int] = defaultdict(int)
    rest: dict[str, int] = defaultdict(int)
    tanks: dict[str, int] = defaultdict(int)
    for hit in struck:
        whole[hit.source] += hit.amount
        area[hit.source] += hit.area
        is_tank = pulls[hit.pull].roles.get(hit.player) == TANK
        (tanks if is_tank else rest)[hit.source] += hit.amount
    everything = sum(whole.values()) or 1
    constant = _constant(_heaviest(rest)[:COLOURS + 1], no_tanks)
    tones = [name for name in _heaviest(rest) if name != constant][:COLOURS]
    dealt = Counter(name for name in killers if rest.get(name))
    deadliest = min(dealt, key=lambda name: (-dealt[name], -rest[name], name), default=constant)
    if deadliest not in (constant, *tones):
        tones[-1] = deadliest
    wanted = [name for name in _heaviest(tanks) if name != constant][:COLOURS]
    own = [name for name in wanted if name not in tones]
    tank_tones = [name if name in wanted else (own.pop(0) if own else "") for name in tones]
    coloured = {constant, *tones, *wanted}
    return Sources(
        listed=tuple(
            name for name in _heaviest(whole)
            if 100 * whole[name] >= LISTED_PERCENT * everything or name in coloured
        ),
        area=frozenset(name for name in whole if 2 * area[name] > whole[name]),
        tones=(constant, *tones), tank_tones=(constant, *tank_tones, *own),
        shares={name: 100 * whole[name] / everything for name in whole},
    )


class Blow(Frozen):
    """A group of blows: its seconds, and the source that takes most from us over them."""

    seconds: tuple[int, ...]
    source: str


def read_blows(read_on: Series, ours: Series) -> tuple[Blow, ...]:
    """The blows of the fight, read on `read_on`, the kills near us or our own pulls where there
    is none, and marked only where enough of ours are still going."""
    curve = read_on.total()
    known = [amount for amount, n in zip(curve, read_on.pulls, strict=True) if n]
    if not known or not median(known):
        return ()
    usual = median(known)
    groups: list[list[int]] = []
    for second, amount in enumerate(curve):
        if amount < BLOW_TIMES * usual or not ours.pulls[second]:
            continue
        if groups and second - groups[-1][-1] <= JOIN_SECONDS:
            groups[-1].append(second)
        else:
            groups.append([second])
    found = []
    for group in groups:
        weights = {
            name: sum(cells[second] for second in group) for name, cells in ours.by_source.items()
        }
        if any(weights.values()):
            named = min(weights, key=lambda name: (-weights[name], name))
            found.append(Blow(seconds=tuple(group), source=named))
    return tuple(found)


def clusters(blows: Sequence[Blow]) -> tuple[tuple[Blow, ...], ...]:
    """The groups of blows close enough for one button of the zoom."""
    found: list[list[Blow]] = []
    for blow in blows:
        if found and blow.seconds[0] - found[-1][-1].seconds[-1] < CLUSTER_SECONDS:
            found[-1].append(blow)
        else:
            found.append([blow])
    return tuple(tuple(each) for each in found)


def turns_of(starts_ms: Iterable[int]) -> list[int]:
    """The marks of one spell in one pull: the first of each run of starts close together."""
    found: list[int] = []
    last = None
    for at_ms in sorted(starts_ms):
        if last is None or at_ms - last > CAST_APART_MS:
            found.append(at_ms)
        last = at_ms
    return found


def common_spells(turns: Mapping[int, Mapping[str, Sequence[int]]]) -> frozenset[str]:
    """The spells that enough of our pulls saw. `turns` are each pull's marks by spell."""
    seen: dict[str, int] = defaultdict(int)
    for by_spell in turns.values():
        for name in by_spell:
            seen[name] += 1
    return frozenset(name for name, n in seen.items() if n >= LEAST_PULLS)


def night_turns(turns: Mapping[int, Mapping[str, Sequence[int]]]) -> list[tuple[int, str]]:
    """Each spell's marks over the night: the median moment of each of its turns that enough of
    our pulls saw. Two turns whose medians fall together are one mark."""
    by_turn: dict[tuple[str, int], list[int]] = defaultdict(list)
    for by_spell in turns.values():
        for name, marks in by_spell.items():
            for turn, at_ms in enumerate(marks):
                by_turn[name, turn].append(at_ms)
    found: list[tuple[int, str]] = []
    for at_ms, name in sorted(
        (round(median(each)), name) for (name, _), each in by_turn.items()
        if len(each) >= LEAST_PULLS
    ):
        if not any(other == name and at_ms - at <= CAST_APART_MS for at, other in found):
            found.append((at_ms, name))
    return found


class Band(NamedTuple):
    """A stretch an effect was up, from the pull's start. `giver` is None where the log names
    none of our players as the one who gave it: a zone on the ground gives its own effect."""

    from_ms: int
    to_ms: int
    ability_id: int
    giver: int | None


class Shown(NamedTuple):
    """A press as it is drawn, and how long its effect was seen, None where the log gives none.
    One from before the pull is at zero."""

    at_ms: int
    lasted_ms: int | None
    is_before: bool = False


def effects_of(
    presses_ms: Sequence[int], bands: Sequence[Band], player: int, ability_id: int, *,
    infers_before: bool,
) -> tuple[Shown, ...]:
    """The presses of one button in one pull, each with its effect. `bands` are those of the
    button's name on anyone. A band of the button's own id is its effect; with none, any of its
    name is, since the log can give the effect another id. With `infers_before`, an effect
    already up as the pull starts is a press from before, unless a press falls before its end:
    that one is the same press, by the rule of the raider's page (`cycle.with_presses_before`).
    Off for buttons whose effect can come without a press."""
    given = [band for band in bands if band.giver in (player, None)]
    own = sorted([band for band in given if band.ability_id == ability_id] or given)

    def until(first: Sequence[Band]) -> int | None:
        """The end of what `first` opened: a band that begins while it runs carries it on."""
        end = max((band.to_ms for band in first), default=None)
        for band in own:
            if end is not None and first[0].from_ms <= band.from_ms <= end:
                end = max(end, band.to_ms)
        return end

    found = []
    before = [band for band in own if band.from_ms <= 0 and band.giver == player]
    held_until = max((band.to_ms for band in before), default=None)
    is_unpressed = held_until is not None and all(at_ms > held_until for at_ms in presses_ms)
    if infers_before and is_unpressed:
        found.append(Shown(0, until(before), is_before=True))
    for at_ms in presses_ms:
        end = until([
            band for band in own if at_ms - EARLY_MS <= band.from_ms <= at_ms + LATE_MS
        ])
        found.append(Shown(at_ms, None if end is None or end <= at_ms else end - at_ms))
    return tuple(found)


def spent_by_step(
    pulls: Mapping[PullKey, tuple[int, Collection[int]]], seconds: int, step: int
) -> tuple[list[float], list[int]]:
    """The presses a pull in each step of `step` seconds, over the pulls still going at its end,
    and how many those are, none where too few. Each pull is its reach and its presses, in ms.
    A press dated before its pull's start is left out, as the reader's query leaves out the hits
    that lie outside their pull."""
    steps = seconds // step
    pulls_there = [
        sum(reach >= (index + 1) * step * SECOND_MS for reach, _ in pulls.values())
        for index in range(steps)
    ]
    going = [n if n >= LEAST_PULLS else 0 for n in pulls_there]
    rates = [0.0] * steps
    for reach, presses in pulls.values():
        for at_ms in presses:
            index = at_ms // (step * SECOND_MS)
            if 0 <= index < steps and going[index] and reach >= (index + 1) * step * SECOND_MS:
                rates[index] += 1 / going[index]
    return rates, going

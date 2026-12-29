# ABOUTME: What a pull made of each circle of a strategy: the cast that lands it, who was in.
# ABOUTME: Pure: places are read against the circle, and a blow that tells is believed first.

import math
from collections.abc import Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.player_rows import Raider
from wowperf.lab.strat import Cone, Kind, Meeting, Player, Side, When

NEAR_CAST_MS = 5_000
"""A cast this close to the strategy's hour is the one it speaks of (design
`2026-12-29-lab-strat-against-pulls-design.md` section 2)."""

EDGE_YARDS = 1.0
"""This close to the edge of a circle, either side, a player is neither in nor missing."""

Place = tuple[float, float]


class Cast(NamedTuple):
    """An enemy's cast as it ends, from the pull's start, and where its caster stood then, None
    where the log does not say."""

    at_ms: int
    caster: Place | None


class Presence(StrEnum):
    """Where a player was as a moment landed, in the order the states are tried."""

    ABSENT = "absent"
    DEAD = "dead"
    INSIDE = "inside"
    EDGE = "edge"
    ELSEWHERE = "elsewhere"
    UNKNOWN = "unknown"


class Stood(NamedTuple):
    """Where one player was. `off_yards` is how far outside the circle they stood, None inside it
    and where no place of theirs is known."""

    presence: Presence
    off_yards: float | None = None


class Shared(NamedTuple):
    """How many players stood in a circle by the size of its blow, `most` standing for that many
    or more."""

    players: int
    most: int


class Scene(Frozen):
    """What the log says of the raid as one cast lands: the `places` of those it places, by actor,
    and those `dead`. `struck` are the players its blow hit, None where that tells nothing, and
    `shared` how many stood in the circle by the blow's size, None where it does not say."""

    cast: Cast
    places: Mapping[int, Place]
    dead: frozenset[int] = frozenset()
    struck: frozenset[int] | None = None
    shared: Shared | None = None


class Landing(Frozen):
    """One circle on one pull. `stood` says where each player expected in it was, and `banned`
    each who was to leave it. `others` are the players inside whom nobody expected there, by
    actor. `inside` and `edge` count everyone alive the log places there."""

    at_ms: int
    side: str
    stood: Mapping[Player, Stood]
    banned: Mapping[Player, Stood]
    others: tuple[int, ...]
    inside: int
    edge: int
    unplaced: int
    shared: Shared | None

    @property
    def is_held(self) -> bool | None:
        """Whether everyone in the pull was where the strategy puts them, None where a place is
        missing to say it, or nobody it names was there. One at the edge is given the benefit of
        the doubt, and one who was not in the pull is held against nobody."""
        wrong = {Presence.DEAD, Presence.ELSEWHERE}
        if any(each.presence in wrong for each in self.stood.values()) or any(
            each.presence is Presence.INSIDE for each in self.banned.values()
        ):
            return False
        both = {each.presence for each in (*self.stood.values(), *self.banned.values())}
        return None if Presence.UNKNOWN in both or both <= {Presence.ABSENT} else True

    @property
    def is_doubtful(self) -> bool:
        """Whether the blow says another number of players than the places can."""
        if self.shared is None:
            return False
        players, most = self.shared
        there = self.inside + self.edge + self.unplaced
        return not min(self.inside, most) <= players <= there


def hour_of(when: When, zeros: Mapping[int, int]) -> int | None:
    """When a moment of the strategy falls on a pull, None where its zero never came."""
    if when.zero is None:
        return when.after_ms
    zero = zeros.get(when.zero)
    return None if zero is None else zero + when.after_ms


def casts_for(
    meetings: Sequence[Meeting], zeros: Mapping[int, int], casts: Mapping[int, Sequence[Cast]]
) -> dict[int, Cast]:
    """The cast that lands each circle on one pull, by the circle's rank. `casts` are the enemies'
    by spell. A cast belongs to the nearest hour that waits for its spell, and a circle takes the
    nearest of its own."""
    hours = {
        rank: hour for rank, each in enumerate(meetings)
        if each.spell is not None and (hour := hour_of(each.when, zeros)) is not None
    }
    found: dict[int, Cast] = {}
    for rank, hour in hours.items():
        spell = meetings[rank].spell
        assert spell is not None
        waiting = [each for other, each in hours.items() if meetings[other].spell == spell]
        own = [
            cast for cast in casts.get(spell, ())
            if abs(cast.at_ms - hour) <= NEAR_CAST_MS
            and abs(cast.at_ms - hour) == min(abs(cast.at_ms - each) for each in waiting)
        ]
        if own:
            found[rank] = min(own, key=lambda cast: (abs(cast.at_ms - hour), cast.at_ms))
    return found


def off_edge(place: Place, centre: Place, radius: float, cone: Cone | None = None) -> float:
    """How far outside the circle, or the part of it a cone takes, a place is, in yards: under
    zero inside it."""
    x, y = place[0] - centre[0], place[1] - centre[1]
    distance = math.hypot(x, y)
    ring = distance - radius
    if cone is None:
        return ring
    aside = abs((math.degrees(math.atan2(y, x)) - cone.direction + 180) % 360 - 180)
    past = min(90.0, max(-90.0, aside - cone.opening / 2))
    return max(ring, distance * math.sin(math.radians(past)))


def _centre(meeting: Meeting, side: Side, cast: Cast) -> Place | None:
    return cast.caster if meeting.around_caster else side.centre


def _off(place: Place | None, meeting: Meeting, side: Side, cast: Cast) -> float | None:
    """How far outside a side's circle a place is, None where one of the two is not known."""
    centre = _centre(meeting, side, cast)
    if place is None or centre is None or meeting.radius is None:
        return None
    return off_edge(place, centre, meeting.radius, side.cone)


def _is_at(place: Place, meeting: Meeting, side: Side, cast: Cast) -> bool:
    off = _off(place, meeting, side, cast)
    return off is not None and off <= 0


def side_of(meeting: Meeting, scene: Scene) -> Side:
    """The side the boss drew: the one whose centre is nearest the caster, or, where that says
    nothing, the one with the most players in it, the first of two as full."""
    if len(meeting.sides) == 1:
        return meeting.sides[0]
    centres = [side.centre for side in meeting.sides]
    caster = scene.cast.caster
    if caster is not None and all(centre is not None for centre in centres):
        away = [math.dist(caster, centre) for centre in centres if centre is not None]
        if away.count(min(away)) == 1:
            return meeting.sides[away.index(min(away))]
    return max(
        meeting.sides,
        key=lambda side: sum(
            _is_at(place, meeting, side, scene.cast) for place in scene.places.values()
        ),
    )


def _stood(meeting: Meeting, side: Side, scene: Scene, actor: int) -> Stood:
    """Where a player of the pull was. A blow that spares those inside says it of everyone, and a
    place only says how far."""
    if actor in scene.dead:
        return Stood(Presence.DEAD)
    off = _off(scene.places.get(actor), meeting, side, scene.cast)
    if scene.struck is not None:
        if actor not in scene.struck:
            return Stood(Presence.INSIDE)
        return Stood(Presence.ELSEWHERE, off if off is not None and off > 0 else None)
    if off is None:
        return Stood(Presence.UNKNOWN)
    if abs(off) <= EDGE_YARDS:
        return Stood(Presence.EDGE, max(off, 0))
    return Stood(Presence.INSIDE) if off < 0 else Stood(Presence.ELSEWHERE, off)


def called(player: Player, roster: Mapping[int, Raider]) -> list[int]:
    """The actors of a pull a player of the strategy may be, by any of their characters."""
    return [
        actor for actor, raider in roster.items() if any(raider.is_called(name) for name in player)
    ]


def _of(player: Player, roster: Mapping[int, Raider], everyone: Mapping[int, Stood]) -> Stood:
    """Where a player of the strategy was. Two players of the pull who answer to one name are
    nobody known."""
    actors = called(player, roster)
    if not actors:
        return Stood(Presence.ABSENT)
    return everyone[actors[0]] if len(actors) == 1 else Stood(Presence.UNKNOWN)


def _count(everyone: Iterable[Stood], presence: Presence) -> int:
    return sum(each.presence is presence for each in everyone)


def landing_of(meeting: Meeting, scene: Scene, roster: Mapping[int, Raider]) -> Landing:
    """What one pull made of a circle, as its cast lands. `roster` is the pull's players."""
    side = side_of(meeting, scene)
    everyone = {actor: _stood(meeting, side, scene, actor) for actor in roster}
    expected: Collection[int] = {
        actor for player in side.expected for actor in called(player, roster)
    }
    return Landing(
        at_ms=scene.cast.at_ms, side=side.name,
        stood={player: _of(player, roster, everyone) for player in side.expected},
        banned={player: _of(player, roster, everyone) for player in side.outside},
        others=() if meeting.kind is Kind.AVOID else tuple(
            actor for actor, each in everyone.items()
            if each.presence is Presence.INSIDE and actor not in expected
        ),
        inside=_count(everyone.values(), Presence.INSIDE),
        edge=_count(everyone.values(), Presence.EDGE),
        unplaced=_count(everyone.values(), Presence.UNKNOWN),
        shared=scene.shared,
    )

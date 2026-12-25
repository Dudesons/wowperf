# ABOUTME: Hits and raids built by hand, for the tests of the peaks' rule and of their reading.
# ABOUTME: A hit would take the whole of a life before reduction, unless a test says otherwise.

from collections.abc import Collection, Mapping, Sequence
from typing import Any

from wowperf.domain.season import DefensiveAbility, Defensives
from wowperf.lab.measures import MeasuredAbility, PullKey
from wowperf.lab.peaks import Fell, Raid, Raider, Strike

PULL: PullKey = ("n1", 1)
AT_MS = 200_000
"""When the peaks of these tests open, from the pull's start and into their phase alike."""

WALL = DefensiveAbility(ability_id=1, name="Shield Wall", cooldown_seconds=120)
CLOAK = DefensiveAbility(ability_id=2, name="Cloak of Shadows", cooldown_seconds=60)
SLOW = DefensiveAbility(ability_id=3, name="Lay on Hands", cooldown_seconds=300)
WALLED = Raider("damage", (WALL,))
LISTED = Defensives(entries=(("Warrior/Fury", (WALL, CLOAK, SLOW)),))
VEIN = MeasuredAbility(
    key="death.2.900", ability_id=900, name="Blight Vein", phase_id=2, phase="P2"
)


def strike(player: int, at_ms: int = AT_MS, **changes: Any) -> Strike:
    """A hit that would take the whole of a life before reduction, and took half of one."""
    return Strike(
        pull=PULL, player=player, phase_id=2, at_ms=at_ms, in_phase_ms=at_ms, raw=1_000,
        amount=500, absorbed=0, overkill=0, health=1_000, whole=1_000, worn=frozenset(),
    )._replace(**changes)


def blow(*players: int, at_ms: int = AT_MS, **changes: Any) -> list[Strike]:
    return [strike(player, at_ms, **changes) for player in players]


def raid(
    pulls: Collection[PullKey] = (PULL,),
    roster: Mapping[int, Raider] | None = None,
    deaths: Mapping[tuple[PullKey, int], Sequence[Fell]] | None = None,
    presses: Mapping[tuple[PullKey, int, int], Sequence[int]] | None = None,
    pressed: Mapping[tuple[str, int], Collection[int]] | None = None,
) -> Raid:
    """The same players in each pull: by default four, each with one defensive."""
    players = roster or {player: WALLED for player in (11, 12, 13, 14)}
    return Raid(
        rosters={pull: players for pull in pulls}, deaths=deaths or {}, presses=presses or {},
        pressed=pressed or {},
    )

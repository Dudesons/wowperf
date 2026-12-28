# ABOUTME: Hits, raids and peaks built by hand, for the tests of the rule, the view and the page.
# ABOUTME: `rich_peaks` has a card beside kills, and `lone_peaks` the same card with none.

from collections.abc import Collection, Mapping, Sequence
from typing import Any

from wowperf.domain.season import DefensiveAbility, Defensives
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, MeasuredAbility, PullKey, Unit
from wowperf.lab.nights import NightFacts, name_nights
from wowperf.lab.peak_rows import NightPeaks
from wowperf.lab.peaks import (
    AbilityPeaks,
    AtPeak,
    Fell,
    Peak,
    PeakSide,
    Raid,
    Raider,
    Readiness,
    Strike,
    Toll,
    Took,
)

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
    given_back_seconds: float | None = None,
) -> Raid:
    """The same players in each pull: by default four, each with one defensive. No length is
    held unless a test gives one, so a cooldown is read as it is where none is given back."""
    players = roster or {player: WALLED for player in (11, 12, 13, 14)}
    return Raid(
        rosters={pull: players for pull in pulls}, deaths=deaths or {}, presses=presses or {},
        pressed=pressed or {}, given_back_seconds=given_back_seconds,
    )


def _peak(fight_id: int, at_ms: int, *players: AtPeak) -> Peak:
    return Peak(
        pull=("n2", fight_id), at_ms=at_ms, in_phase_ms=at_ms - 100_000, players=players,
        absorbed=1, size=10,
    )


WALL_KEY, CLOAK_KEY = (1, "Shield Wall"), (2, "Cloak of Shadows")

PEAKS = (
    _peak(
        2, 217_000,
        AtPeak(player=11, state=Readiness.READY, left=(WALL_KEY, CLOAK_KEY), died=True, order=2),
        AtPeak(player=12, state=Readiness.ACTIVE),
        AtPeak(player=13, state=Readiness.USED, died=True),
    ),
    _peak(
        5, 219_000,
        AtPeak(player=11, state=Readiness.UNTOUCHED, left=(WALL_KEY,)),
        AtPeak(player=13, state=Readiness.UNKNOWN),
    ),
)
"""Two pulls: a death with a card and one after the loss, and a player the second never struck."""

OWN = PeakSide(
    ready=76.47, hurt=15.9, shields=5.94, dead_ready=Toll(0, 1), dead_without=Toll(2, 4)
)
KILLS = PeakSide(
    ready=91, hurt=None, shields=19.1, dead_ready=Toll(0, 763), dead_without=Toll(0, 0)
)

NIGHTS = name_nights([
    NightFacts(report_code="n1", report_start_ms=1_765_800_000_000),
    NightFacts(report_code="n2", report_start_ms=1_765_886_400_000),
])


def peaks_of_vein(**changes: Any) -> AbilityPeaks:
    fields: dict[str, Any] = {
        "ability": VEIN, "at_ms": 218_000, "took": Took(2, 3), "kills_took": Took(47, 50),
        "night": OWN, "before": OWN, "kills": KILLS, "peaks": PEAKS,
        "measure": Measure(
            key="ready.2.900", label="Défensif actif au pic de Blight Vein, en P2",
            unit=Unit.PERCENT, better=Better.HIGHER, badge=Badge.DERIVED, parts={},
            against_kills=True,
        ),
    }
    return AbilityPeaks(**fields | changes)


def night_of(*abilities: AbilityPeaks, kills: int = 50) -> NightPeaks:
    """The peaks of the second of two nights, on three players, two of whom share a name."""
    return NightPeaks(
        night=NIGHTS[1], before=NIGHTS[0], kills=kills, abilities=abilities,
        players={11: ("Emberkin", "Hyjal"), 12: ("Bríala", None), 13: ("Emberkin", "Ysondre")},
        specs={player: ("Warrior", "Fury") for player in (11, 12, 13)},
    )


def rich_peaks() -> NightPeaks:
    return night_of(peaks_of_vein())


def lone_peaks() -> NightPeaks:
    """The same with no night before, and no kill beside us."""
    return night_of(peaks_of_vein(before=None, kills_took=None, kills=None), kills=0)

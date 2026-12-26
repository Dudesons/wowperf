# ABOUTME: A night that reaches every state of a Doomscale egg, for the tests of the sections.
# ABOUTME: Three pulls drawn, one lost too early to be, and three kills beside them.

from tests.lab.mechanics.doomscale.pulls import (
    BRIALA,
    EMBERKIN,
    KILLS,
    KIRILLITSA,
    STONEWAKE,
    carried,
    hatched,
    judged,
    on_the_ground,
    rows_of,
)
from tests.lab.mechanics.doomscale.table import HATCH
from wowperf.lab.mechanics.doomscale.facts import DoomscaleRows
from wowperf.lab.mechanics.doomscale.judge import Bystander, Fate
from wowperf.lab.sections import MechanicFacts

LOST_WITH_AN_EGG = judged(
    3,
    carried("bas droite", KIRILLITSA, 258_000, 270_600, Fate.CARRIER_DIED, last_ms=270_000),
    carried("haut gauche", EMBERKIN, 260_000, 272_000, last_ms=271_000),
    hatched(
        "bas gauche",
        Bystander(player=BRIALA, yards=3.4, stood_ms=6_200),
        Bystander(player=STONEWAKE, yards=0.6, stood_ms=11_400),
    ),
    hatched("haut droite"),
    reach_ms=271_000,
)
"""Lost at 4:31: one egg hatched just before with its carrier, one delivered at 4:32, after
the loss, and two that nobody took, with two players beside one of them and nobody by the other."""

LOST_EARLIER = judged(
    1,
    carried("haut droite", STONEWAKE, 256_000, None, Fate.UNKNOWN, last_ms=262_000),
    on_the_ground("haut gauche"), on_the_ground("bas gauche"), on_the_ground("bas droite"),
    reach_ms=257_000,
    hatch_ms=HATCH + 500,
)
"""Lost at 4:17, a second after its only egg was taken, and over before the others hatch."""

CORNERS_UNKNOWN = judged(
    2,
    carried(None, EMBERKIN, 261_000, 270_000),
    hatched(None), hatched(None), hatched(None, at_ms=HATCH + 200),
)
"""An egg taken out of reach of every corner, so that nothing says where the others were."""

TOO_EARLY = judged(
    4, *(on_the_ground(name) for name in ("haut gauche", "haut droite")), reach_ms=200_000
)
"""Lost before any of its eggs was taken or hatched."""

ATTEMPTS = {1: 5, 2: 6, 3: 2, 4: 3}
"""The pull numbers of the night, by fight id: fight 3 was pulled first."""

NIGHT = rows_of(LOST_EARLIER, CORNERS_UNKNOWN, LOST_WITH_AN_EGG, TOO_EARLY, *KILLS)


def every_pull_read(rows: DoomscaleRows) -> tuple[MechanicFacts, ...]:
    """What a page reads of the eggs, which are read when it is written: none is left out."""
    return (
        MechanicFacts(
            mechanic="doomscale", read=len(rows.ours), other_version=0, never=0, facts=rows
        ),
    )

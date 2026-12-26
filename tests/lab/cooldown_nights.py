# ABOUTME: Nights of raid cooldowns built by hand, for the tests of the view and of the page.
# ABOUTME: `rich_cooldowns` has a marked moment beside kills, `lone_cooldowns` our bars alone.

from typing import Any

from wowperf.lab.cooldown_moments import (
    Bar,
    Chart,
    Moment,
    MomentReading,
    Reading,
    Spent,
    Stage,
    State,
)
from wowperf.lab.cooldown_rows import NightCooldowns
from wowperf.lab.nights import NightFacts, name_nights

HYMN, DOME, WINGS = 1, 2, 3
"""Two that heal, on either side of one that reduces damage. Nobody of ours has the last."""

EMBERKIN, BRIALA, NAMESAKE = 11, 12, 13

NIGHT = name_nights([NightFacts(report_code="n1", report_start_ms=1_765_800_000_000)])[0]

COVERED = MomentReading(
    moment=Moment(Stage(1), 5_000, 25_000), opens_ms=0, pulls=8, covered=8,
    spent=Spent(1.25, 0), kills_share=100, kills_spent=Spent(3, 0.04),
    kills_press={WINGS: 62.4, HYMN: 62.4}, is_bare=False,
    states={
        (EMBERKIN, HYMN): {State.PRESSED: 7, State.READY: 1},
        (EMBERKIN, DOME): {State.READY: 8},
        (BRIALA, DOME): {State.PRESSED: 3, State.READY: 5},
        (NAMESAKE, HYMN): {State.READY: 8},
    },
)
BARE = MomentReading(
    moment=Moment(Stage(2), 10_000, 20_000), opens_ms=95_000, pulls=6, covered=1,
    spent=Spent(0.2, 0.2), kills_share=68.9, kills_spent=Spent(1.4, 0.5),
    kills_press={DOME: 40, WINGS: 20.4}, is_bare=True,
    states={
        (EMBERKIN, HYMN): {State.RECHARGING: 6},
        (EMBERKIN, DOME): {State.READY: 3, State.RECHARGING: 2, State.DEAD: 1},
        (BRIALA, DOME): {State.PRESSED: 1, State.READY: 3, State.RECHARGING: 2},
        (NAMESAKE, HYMN): {State.READY: 5, State.RECHARGING: 1},
    },
)
CHARTS = (
    Chart(
        stage=Stage(1), opens_ms=0, length_ms=40_000,
        kills=(Bar(0, 50, {}), Bar(5_000, 50, {WINGS: 100, HYMN: 50})),
        ours=(Bar(0, 8, {HYMN: 6}), Bar(5_000, 8, {DOME: 16})),
    ),
    Chart(
        stage=Stage(2), opens_ms=95_000, length_ms=25_000,
        kills=(Bar(10_000, 48, {DOME: 24}),), ours=(Bar(0, 6, {}),),
    ),
)
READING = Reading(
    moments=(COVERED, BARE), later=2, charts=CHARTS,
    pressed={
        (EMBERKIN, HYMN): 7, (EMBERKIN, DOME): 2, (BRIALA, DOME): 4, (NAMESAKE, HYMN): 1,
    },
    measures=(), opens={Stage(1): 0, Stage(2): 95_000},
)
PHASES = {1: "P1", 2: "P2"}


def cooldowns_of(kills: int = 50, **changes: Any) -> NightCooldowns:
    """The night with its reading changed; two of its three players share a name."""
    return NightCooldowns(
        night=NIGHT, kills=kills, reading=READING.model_copy(update=changes),
        players={
            EMBERKIN: ("Emberkin", "Hyjal"), BRIALA: ("Bríala", None),
            NAMESAKE: ("Emberkin", "Ysondre"),
        },
        names={HYMN: "Long Hymn", DOME: "Grand Dome", WINGS: "Wings"},
        cooldowns={HYMN: (90, 120), DOME: (240,), WINGS: (120,)},
        reduces=frozenset({DOME}), icons={HYMN: "spell_x.jpg"}, pulls=(),
    )


def rich_cooldowns() -> NightCooldowns:
    return cooldowns_of()


def covered_cooldowns() -> NightCooldowns:
    """The same night with its first moment alone, which nothing marks."""
    return cooldowns_of(moments=(COVERED,), later=1)


def lone_cooldowns() -> NightCooldowns:
    """The same with no kill beside us."""
    return cooldowns_of(
        kills=0, moments=(), later=0,
        charts=tuple(chart.model_copy(update={"kills": ()}) for chart in CHARTS),
    )


def silent_cooldowns() -> NightCooldowns:
    """A night where nobody pressed a raid cooldown, beside kills that did."""
    return cooldowns_of(pressed={})

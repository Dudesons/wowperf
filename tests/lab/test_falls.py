# ABOUTME: The lab's falls and wipe call: the edge, the look-back, the cascade, the lead, the loss.
# ABOUTME: Hand-built pulls around one crowd of positions; the positions rule held to the view's.

from collections import Counter
from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.lab.fixture import CODE, provisioned
from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_POSITIONS_QUERY
from wowperf.domain.analysis.death_kinds import DeathKind, DeathReading
from wowperf.domain.encounter import Encounter, LoadedEncounter
from wowperf.domain.events import DamageTakenEvent, Death, HealthSample
from wowperf.domain.model import Player
from wowperf.lab.falls import (
    CASCADE_HALF_WINDOW_MS,
    CASCADE_ROSTER_SHARE,
    EDGE_SHARE,
    LOOK_BACK_MS,
    LabKind,
    LabReading,
    LossReason,
    Position,
    Room,
    cascade_size,
    is_fall,
    last_position,
    percentile,
    positions_of,
    read_lab_deaths,
    room_of,
)
from wowperf.lab.mechanics.eggs.rules import load_egg_rules
from wowperf.lab.provision import fetch_pull
from wowperf.lab.raw_store import ReplaySource
from wowperf.lab.store import connect, load_report
from wowperf.lab.wipe_calls import Suicide, WipeCallRule

NAMES = ("Emberkin", "Stonewake", "Bríala", "Кириллица")
LIFE = 1_000_000
VENOM = 900
RULE = WipeCallRule(encounter_id=3429, suicide=Suicide.FALL, lead_ms=15_000)
STANDER = 20
"""The crowd's player, who never dies."""
EDGE = 3_000
"""Thirty yards out, in hundredths of a yard: past every position of the crowd."""

FALL, ONE_SHOT, UNJUDGED = LabKind.FALL, LabKind.ONE_SHOT, LabKind.UNJUDGED

Fell = tuple[Death, Position | None]
Cut = tuple[LabKind, bool, bool, LossReason | None]

CALLED: Cut = (FALL, False, True, LossReason.WIPE_CALL)
"""The fall the call is dated at: the pull's loss, and not counted."""


def counted(kind: LabKind) -> Cut:
    return (kind, True, False, None)


def uncounted(kind: LabKind) -> Cut:
    return (kind, False, False, None)


def fourth(kind: LabKind) -> Cut:
    return (kind, True, True, LossReason.FOURTH_DEATH)


def crowd() -> list[Position]:
    """Forty positions of one living player, ten yards out on each of four sides.

    The centre is the origin: with the few deaths a test adds along the x axis,
    the median x and the median y both stay 0. The edge is at least 1000, so a
    death at the origin is inside it, and at most `EDGE`, the farthest position,
    so a death `EDGE` out is at or past it.
    """
    sides = ((1_000, 0), (-1_000, 0), (0, 1_000), (0, -1_000))
    return [Position(actor_id=STANDER, ts=0, x=x, y=y) for x, y in sides for _ in range(10)]


def unnamed(actor: int, at_ms: int) -> Death:
    return Death(
        player_name=NAMES[actor % 4], actor_id=actor, timestamp_ms=at_ms, killing_blow=""
    )


def named(actor: int, at_ms: int) -> Death:
    return Death(
        player_name=NAMES[actor % 4], actor_id=actor, timestamp_ms=at_ms,
        killing_blow="Venom Bolt", killing_blow_id=VENOM,
    )


def seen(actor: int, at_ms: int, x: int) -> Position:
    """The player last seen a second before `at_ms`, `x` out from the centre."""
    return Position(actor_id=actor, ts=at_ms - 1_000, x=x, y=0)


def jumped(actor: int, at_ms: int) -> Fell:
    """A death naming no killing ability, its player last seen at the room's edge."""
    return unnamed(actor, at_ms), seen(actor, at_ms, EDGE)


def died(actor: int, at_ms: int) -> Fell:
    """A one-shot naming its killing ability, its player last seen at the centre."""
    return named(actor, at_ms), seen(actor, at_ms, 0)


def cascade(first_actor: int, from_ms: int, count: int = 5) -> list[Fell]:
    """`count` players jumping a second apart: five make a cascade on a twenty-player pull."""
    return [jumped(first_actor + step, from_ms + 1_000 * step) for step in range(count)]


def a_pull(deaths: Sequence[Death], *, size: int = 20, kill: bool = False) -> LoadedEncounter:
    """A pull of `size` players, each read at full health at its start. Each death that
    names its killing ability has its hit in the log, nine tenths of a life: a one-shot."""
    players = tuple(
        Player(
            actor_id=actor, name=NAMES[actor % 4], class_name="Mage", spec="Frost",
            item_level=700,
        )
        for actor in range(1, size + 1)
    )
    encounter = Encounter(
        report_code="abc123", fight_id=7, encounter_id=3429, boss_name="The Coiled Altar",
        difficulty=5, partition=1, size=size, kill=kill, start_ms=0, end_ms=600_000,
        players=players,
    )
    hits = tuple(
        DamageTakenEvent(
            actor_id=death.actor_id, ability_id=VENOM, ability_name="Venom Bolt",
            amount=900_000, timestamp_ms=death.timestamp_ms, health_damage=900_000,
            absorbed=0, overkill=0,
        )
        for death in deaths
        if death.killing_blow_id
    )
    samples = tuple(
        HealthSample(
            actor_id=player.actor_id, timestamp_ms=0, hit_points=LIFE, max_hit_points=LIFE
        )
        for player in players
    )
    return LoadedEncounter(
        encounter=encounter, deaths=tuple(deaths), damage_taken=hits, health_samples=samples
    )


def read(
    *fell: Fell, size: int = 20, kill: bool = False, rule: WipeCallRule | None = RULE
) -> tuple[LabReading, ...]:
    positions = [*crowd(), *(position for _, position in fell if position is not None)]
    pull = a_pull([death for death, _ in fell], size=size, kill=kill)
    return read_lab_deaths(pull, positions, rule)


def cut(readings: Sequence[LabReading]) -> list[Cut]:
    """Each death as the page cuts it: its kind, whether it counts, the loss, and why."""
    return [(r.kind, r.before_loss, r.is_loss, r.loss_reason) for r in readings]


def test_the_lines_are_the_ones_the_design_measured() -> None:
    assert (EDGE_SHARE, LOOK_BACK_MS, CASCADE_ROSTER_SHARE, CASCADE_HALF_WINDOW_MS) == (
        0.95, 5_000, 0.25, 7_500
    )


def test_every_core_kind_keeps_its_value_among_the_lab_s() -> None:
    assert [kind.value for kind in LabKind] == [
        "scripted", "one_shot", "burst", "attrition", "fall", "unjudged"
    ]
    assert {kind.value for kind in DeathKind} <= {kind.value for kind in LabKind}


def test_the_positions_a_fall_reads_are_the_positions_view_s(tmp_path: Path) -> None:
    """One rule in two places, the view's SQL and `positions_of`, held equal on the fixture:
    a cast flagged 1 and a hit flagged 2 place someone; a hit flagged 1, and one with no
    flag, place nobody."""
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        view = Counter(
            con.execute("SELECT fight_id, actor_id, ts, x, y FROM positions").fetchall()
        )
    finally:
        con.close()
    source = ReplaySource(store, "ours")
    read_back: Counter[tuple[object, ...]] = Counter()
    for fight_id in (22, 30):
        pull = fetch_pull(source, CODE, fight_id, eggs=load_egg_rules())
        for position in positions_of(
            pull.events[CASTS_QUERY], pull.events[DAMAGE_TAKEN_POSITIONS_QUERY]
        ):
            read_back[(fight_id, position.actor_id, position.ts, position.x, position.y)] += 1

    assert read_back == view
    assert sum(view.values()) == 4


def test_a_percentile_interpolates_between_its_two_neighbours() -> None:
    assert percentile([0, 10], 0.95) == pytest.approx(9.5)
    assert percentile([3, 1, 2], 0.5) == 2
    assert percentile(list(range(1, 21)), 0.95) == pytest.approx(19.05)
    assert percentile([7], 0.95) == 7


def test_the_percentile_is_duckdb_s_quantile_cont(tmp_path: Path) -> None:
    con = connect(tmp_path / "lab.duckdb")
    try:
        row = con.execute(
            "SELECT quantile_cont(v::DOUBLE, 0.95) FROM "
            "(VALUES (1.0), (5.0), (9.0), (40.0), (2.5)) AS t(v)"
        ).fetchone()
    finally:
        con.close()

    assert row is not None
    assert percentile([1.0, 5.0, 9.0, 40.0, 2.5], EDGE_SHARE) == pytest.approx(row[0])


def test_a_percentile_of_nothing_is_refused() -> None:
    with pytest.raises(ValueError, match="at least one value"):
        percentile([], 0.95)


def test_the_room_s_centre_is_the_median_position_and_its_edge_the_95th_percentile() -> None:
    """x of 0, 10 and 40 put the centre at 10; the distances 10, 0 and 30 sorted give
    0, 10, 30, and the 95th percentile sits nine tenths of the way from 10 to 30."""
    room = room_of([Position(actor_id=1, ts=0, x=x, y=0) for x in (0, 10, 40)])

    assert room is not None
    assert (room.x, room.y) == (10, 0)
    assert room.edge == pytest.approx(28)


def test_a_pull_with_no_position_has_no_room() -> None:
    assert room_of([]) is None


def test_a_player_s_last_position_is_the_latest_in_the_five_seconds_up_to_the_death() -> None:
    positions = [
        Position(actor_id=1, ts=4_999, x=1, y=0),
        Position(actor_id=1, ts=9_000, x=2, y=0),
        Position(actor_id=2, ts=9_500, x=3, y=0),
        Position(actor_id=1, ts=10_001, x=4, y=0),
    ]

    assert last_position(positions, 1, 10_000) == positions[1]
    assert last_position(positions[:1], 1, 10_000) is None
    exactly = Position(actor_id=1, ts=10_000 - LOOK_BACK_MS, x=5, y=0)
    assert last_position([exactly], 1, 10_000) == exactly


def test_only_the_core_s_unjudged_reading_of_an_unnamed_death_can_be_a_fall() -> None:
    def reading(death: Death, kind: DeathKind = DeathKind.UNJUDGED) -> DeathReading:
        return DeathReading(death=death, order=1, before_loss=True, is_loss=False, kind=kind)

    at_edge = [seen(1, 60_000, EDGE)]
    room = Room(x=0, y=0, edge=EDGE)

    assert is_fall(reading(unnamed(1, 60_000)), at_edge, room)
    assert not is_fall(reading(unnamed(1, 60_000)), at_edge, Room(x=0, y=0, edge=EDGE + 1))
    assert not is_fall(reading(named(1, 60_000)), at_edge, room)
    assert not is_fall(reading(unnamed(1, 60_000), DeathKind.BURST), at_edge, room)
    assert not is_fall(reading(unnamed(1, 60_000)), at_edge, None)


def test_an_unnamed_death_at_the_room_s_edge_is_a_fall() -> None:
    assert cut(read(jumped(1, 60_000))) == [counted(FALL)]


def test_an_unnamed_death_inside_the_room_stays_unjudged() -> None:
    assert cut(read((unnamed(1, 60_000), seen(1, 60_000, 0)))) == [counted(UNJUDGED)]


def test_an_unnamed_death_with_no_position_in_the_look_back_stays_unjudged() -> None:
    too_early = Position(actor_id=1, ts=60_000 - LOOK_BACK_MS - 1, x=EDGE, y=0)
    just_in = Position(actor_id=1, ts=60_000 - LOOK_BACK_MS, x=EDGE, y=0)

    assert cut(read((unnamed(1, 60_000), None))) == [counted(UNJUDGED)]
    assert cut(read((unnamed(1, 60_000), too_early))) == [counted(UNJUDGED)]
    assert cut(read((unnamed(1, 60_000), just_in))) == [counted(FALL)]


def test_a_named_death_at_the_edge_keeps_the_core_s_kind() -> None:
    assert cut(read((named(1, 60_000), seen(1, 60_000, EDGE)))) == [counted(ONE_SHOT)]


def test_without_a_rule_the_core_s_reading_stands() -> None:
    assert cut(read(*cascade(1, 100_000), rule=None)) == [
        counted(UNJUDGED), counted(UNJUDGED), counted(UNJUDGED), fourth(UNJUDGED),
        uncounted(UNJUDGED),
    ]


def test_a_cascade_s_first_fall_is_the_call_and_is_not_counted() -> None:
    """Five falls from 100 s, a second apart: the first has all five within 7.5 s."""
    assert cut(read(died(1, 10_000), died(2, 20_000), *cascade(3, 100_000))) == [
        counted(ONE_SHOT), counted(ONE_SHOT), CALLED,
        uncounted(FALL), uncounted(FALL), uncounted(FALL), uncounted(FALL),
    ]


def test_a_pull_lost_at_its_fourth_death_before_its_call() -> None:
    deaths = [died(1, 10_000), died(2, 20_000), died(3, 30_000), died(4, 40_000)]

    assert cut(read(*deaths, *cascade(5, 100_000))) == [
        counted(ONE_SHOT), counted(ONE_SHOT), counted(ONE_SHOT), fourth(ONE_SHOT),
        *[uncounted(FALL)] * 5,
    ]


def test_a_call_on_the_fourth_death_itself_loses_the_pull_at_the_call() -> None:
    """Fight 9 of 7 December: its fourth death is the fall that opens its call."""
    deaths = [died(1, 10_000), died(2, 20_000), died(3, 30_000)]

    assert cut(read(*deaths, *cascade(4, 100_000))) == [
        counted(ONE_SHOT), counted(ONE_SHOT), counted(ONE_SHOT), CALLED,
        *[uncounted(FALL)] * 4,
    ]


def test_a_call_opening_the_pull_s_deaths_leaves_none_counted() -> None:
    """Fight 8 of 7 December. The fall at 50 s has four deaths within 7.5 s, one short of
    a cascade; the cascade opens at 55 s, five seconds later, within the lead."""
    assert cut(read(jumped(1, 50_000), *cascade(2, 55_000))) == [
        CALLED, *[uncounted(FALL)] * 5
    ]


def test_an_early_fall_at_most_the_lead_before_the_cascade_opens_the_call() -> None:
    assert cut(read(jumped(1, 50_000), *cascade(2, 65_000))) == [
        CALLED, *[uncounted(FALL)] * 5
    ]


def test_an_early_fall_longer_before_the_cascade_than_the_lead_is_a_counted_cause() -> None:
    assert cut(read(jumped(1, 50_000), *cascade(2, 65_001))) == [
        counted(FALL), CALLED, *[uncounted(FALL)] * 4
    ]


def test_a_cascade_of_named_deaths_does_not_date_a_call_from_a_lone_earlier_fall() -> None:
    """The call is a fall: five named deaths 10 s after a lone fall open no call, and the
    fall is a counted cause rather than a call that hides the cause."""
    deaths = [jumped(1, 50_000), *[died(n, 60_000 + 1_000 * (n - 2)) for n in range(2, 7)]]

    assert cut(read(*deaths)) == [
        counted(FALL), counted(ONE_SHOT), counted(ONE_SHOT), fourth(ONE_SHOT),
        uncounted(ONE_SHOT), uncounted(ONE_SHOT),
    ]


def test_a_cascade_counts_deaths_seven_and_a_half_seconds_either_side_of_the_fall() -> None:
    deaths = [
        died(1, 92_500), died(2, 95_000), jumped(3, 100_000), died(4, 105_000),
        died(5, 107_500),
    ]

    assert cut(read(*deaths)) == [
        counted(ONE_SHOT), counted(ONE_SHOT), CALLED, uncounted(ONE_SHOT), uncounted(ONE_SHOT)
    ]


def test_a_death_just_outside_the_window_is_not_in_the_cascade() -> None:
    deaths = [
        died(1, 92_499), died(2, 95_000), jumped(3, 100_000), died(4, 105_000),
        died(5, 107_500),
    ]

    assert cut(read(*deaths)) == [
        counted(ONE_SHOT), counted(ONE_SHOT), counted(FALL), fourth(ONE_SHOT),
        uncounted(ONE_SHOT),
    ]


def test_a_cascade_is_a_quarter_of_the_roster_rounded_up() -> None:
    assert [cascade_size(roster) for roster in (20, 15, 8, 2)] == [5, 4, 2, 1]


def test_the_cascade_is_measured_against_the_pull_s_own_roster() -> None:
    two = (jumped(1, 100_000), jumped(2, 101_000))

    assert cut(read(*two, size=8)) == [CALLED, uncounted(FALL)]
    assert cut(read(*two, size=20)) == [counted(FALL), counted(FALL)]


def test_a_kill_reads_its_falls_and_is_never_lost() -> None:
    assert cut(read(*cascade(1, 100_000), kill=True)) == [counted(FALL)] * 5

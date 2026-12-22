# ABOUTME: Reading the stored eggs and the vipers through the views, for our pulls of one boss
# ABOUTME: and one difficulty; the vipers counted in the first Stage One up to each pull's loss.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import (
    CODE,
    ENCOUNTER,
    fight,
    life,
    player,
    put,
    reach,
    stored_egg,
    window,
)
from wowperf.lab.boss import BossChoice, read_boss
from wowperf.lab.database import Connection
from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
from wowperf.lab.mechanics.eggs.model import EggFacts, ViperFacts
from wowperf.lab.mechanics.eggs.rules import NO_EGGS, load_egg_rules
from wowperf.lab.night import OURS, BossPulls, read_eggs, read_night
from wowperf.lab.store import connect

VIPER = 261_915
OTHER = "def456"
"""A second report, whose pull, actor and fight ids repeat those of the first."""


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        put(con, "fights", fight(1), fight(2), fight(3, side="others"), fight(4, difficulty=4),
            fight(1, report_code=OTHER))
        put(con, "players", player(1, 11, "Emberkin"), player(2, 12, "Stonewake"),
            player(3, 11, "Bríala"), player(4, 11, "Кириллица"),
            player(1, 11, "Stonewake", report_code=OTHER))
        put(
            con, "eggs",
            stored_egg(1, 1, 11, 20_000, "hatched", cause="wave", cause_read="debuff",
                       pickup_ms=10_400, pickup_x=9.9, pickup_y=1572.9, quarter="haut",
                       also_quarters=["droite"]),
            stored_egg(1, 1, None, 25_000, "ground"),
            stored_egg(2, 2, 12, 90_000, "delivered"),
            stored_egg(3, 1, 11, 20_000, "delivered"),
            stored_egg(4, 1, 11, 20_000, "delivered"),
            stored_egg(1, 1, 11, 20_000, "delivered", report_code=OTHER),
        )
        # Pull 1: Stage One to 100 s, Stage Two to 150 s, Stage One again; lost at 200 s.
        # Pull 2: an intermission numbered 1 for its first 10 s; lost at 30 s.
        put(
            con, "phase_windows",
            window(1, 0, 1, 0, 100_000), window(1, 1, 2, 100_000, 150_000),
            window(1, 2, 1, 150_000, 240_000),
            window(2, 0, 1, 0, 10_000, is_intermission=True), window(2, 1, 1, 10_000, 240_000),
            window(3, 0, 1, 0, 100_000), window(4, 0, 1, 0, 100_000),
            window(1, 0, 1, 0, 100_000, report_code=OTHER),
        )
        put(con, "pull_reach", reach(1, "lost", 200_000), reach(2, "lost", 30_000),
            reach(3, "lost", 200_000), reach(4, "lost", 200_000),
            reach(1, "lost", 200_000, report_code=OTHER))
        # Each pull's vipers are copies of one actor, told apart by instance.
        put(
            con, "add_lives",
            *(life(1, 61_000, n + 1, at, None, game_id=VIPER)
              for n, at in enumerate((0, 99_999, 100_000, 160_000))),
            life(1, 62_000, 1, 50_000, None),
            *(life(2, 63_000, n + 1, at, None, game_id=VIPER)
              for n, at in enumerate((5_000, 10_000, 30_000, 30_001))),
            life(3, 64_000, 1, 1_000, None, game_id=VIPER),
            life(4, 64_000, 1, 1_000, None, game_id=VIPER),
            life(1, 61_000, 1, 1_000, None, game_id=VIPER, report_code=OTHER),
        )
        yield con
    finally:
        con.close()


def test_the_eggs_are_read_from_our_pulls_of_one_report_and_difficulty_with_their_carriers(
    con: Connection,
) -> None:
    rule = load_egg_rules().rule_for(ENCOUNTER, 5)
    assert rule is not None

    rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])

    assert rows is not None
    assert rows.rule == rule
    assert rows.eggs == (
        EggFacts(
            report_code=CODE, fight_id=1, series=1, carrier="Emberkin", applied_ms=10_000,
            pickup_ms=10_400, pickup_x=9.9, pickup_y=1572.9, quarter="haut",
            also_quarters=("droite",), end_ms=20_000, outcome=EggOutcome.HATCHED,
            cause=EggCause.WAVE,
        ),
        EggFacts(
            report_code=CODE, fight_id=1, series=1, carrier=None, applied_ms=None,
            pickup_ms=None, pickup_x=None, pickup_y=None, quarter=None, also_quarters=(),
            end_ms=25_000, outcome=EggOutcome.GROUND, cause=None,
        ),
        EggFacts(
            report_code=CODE, fight_id=2, series=2, carrier="Stonewake", applied_ms=80_000,
            pickup_ms=None, pickup_x=None, pickup_y=None, quarter=None, also_quarters=(),
            end_ms=90_000, outcome=EggOutcome.DELIVERED, cause=None,
        ),
    )


def test_the_vipers_are_each_copy_arrived_in_our_first_stage_one_by_the_loss(
    con: Connection,
) -> None:
    """Pull 1 counts its arrivals at 0 and 99.999 s, not those of Stage Two or of its second
    Stage One; pull 2 counts those at 10 and 30 s, not the one in its intermission or the
    one after its loss. The other add type is not a viper, and no viper of another guild,
    difficulty or report is counted."""
    rule = load_egg_rules().rule_for(ENCOUNTER, 5)
    assert rule is not None

    rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])

    assert rows is not None
    assert rows.vipers == (
        ViperFacts(report_code=CODE, fight_id=1, arrived=2),
        ViperFacts(report_code=CODE, fight_id=2, arrived=2),
    )


def test_a_pull_s_eggs_are_read_in_the_order_applied_or_hatched_on_the_ground(
    con: Connection,
) -> None:
    put(con, "fights", fight(5))
    put(con, "players", player(5, 11, "Emberkin"), player(5, 12, "Stonewake"))
    put(
        con, "eggs",
        stored_egg(5, 1, 11, 20_000, "delivered"),
        stored_egg(5, 1, None, 8_000, "ground"),
        stored_egg(5, 1, 12, 30_000, "delivered", applied_ms=5_000),
    )
    rule = load_egg_rules().rule_for(ENCOUNTER, 5)
    assert rule is not None

    rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])

    assert rows is not None
    assert [(egg.carrier, egg.end_ms) for egg in rows.eggs if egg.fight_id == 5] == [
        ("Stonewake", 30_000), (None, 8_000), ("Emberkin", 20_000)
    ]


def test_an_egg_hatched_after_stage_one_is_read_as_such_on_its_report_alone(
    con: Connection,
) -> None:
    """The other report's egg has the same pull, carrier and application."""
    put(
        con, "eggs_hatched_after_stage_one",
        {"report_code": CODE, "fight_id": 1, "carrier_id": 11, "applied_ms": 10_000},
    )

    rows = read_boss(con, BossChoice(ENCOUNTER, "Ula'tek", 5), load_egg_rules())

    assert rows.eggs is not None
    assert [
        (egg.report_code, egg.fight_id, egg.carrier)
        for egg in rows.eggs.eggs
        if egg.hatched_after_stage_one
    ] == [(CODE, 1, "Emberkin")]


def test_the_late_hatch_marks_only_the_carry_it_was_recorded_for(con: Connection) -> None:
    """Each of the other three shares all but one of the marked carry's fight, carrier and
    application."""
    put(con, "fights", fight(8), fight(9))
    put(
        con, "eggs",
        stored_egg(8, 1, 11, 20_000, "delivered"),
        stored_egg(8, 1, 11, 60_000, "hatched"),
        stored_egg(8, 1, 12, 60_000, "delivered"),
        stored_egg(9, 1, 11, 60_000, "delivered"),
    )
    put(
        con, "eggs_hatched_after_stage_one",
        {"report_code": CODE, "fight_id": 8, "carrier_id": 11, "applied_ms": 50_000},
    )

    rows = con.execute(
        "SELECT fight_id, end_ms, outcome, hatched_after_stage_one FROM egg_detail "
        "WHERE fight_id IN (8, 9) ORDER BY fight_id, end_ms, outcome"
    ).fetchall()

    assert rows == [
        (8, 20_000, "delivered", False),
        (8, 60_000, "delivered", False),
        (8, 60_000, "hatched", True),
        (9, 60_000, "delivered", False),
    ]


def test_the_eggs_of_another_boss_are_not_read(con: Connection) -> None:
    put(con, "fights", fight(6, encounter_id=3000))
    put(con, "players", player(6, 11, "Emberkin"))
    put(con, "eggs", stored_egg(6, 1, 11, 20_000, "delivered"))
    rule = load_egg_rules().rule_for(ENCOUNTER, 5)
    assert rule is not None

    rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])

    assert rows is not None
    assert {egg.fight_id for egg in rows.eggs} == {1, 2}


def test_a_pull_opening_in_another_phase_counts_its_vipers_from_stage_one(
    con: Connection,
) -> None:
    put(con, "fights", fight(7))
    put(con, "phase_windows", window(7, 0, 2, 0, 50_000), window(7, 1, 1, 50_000, 240_000))
    put(con, "pull_reach", reach(7, "lost", 200_000))
    put(con, "add_lives", *(life(7, 65_000, n + 1, at, None, game_id=VIPER)
                            for n, at in enumerate((10_000, 60_000, 70_000))))
    rule = load_egg_rules().rule_for(ENCOUNTER, 5)
    assert rule is not None

    rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])

    assert rows is not None
    assert [viper for viper in rows.vipers if viper.fight_id == 7] == [
        ViperFacts(report_code=CODE, fight_id=7, arrived=2)
    ]


def test_a_boss_without_an_entry_reads_no_eggs(con: Connection) -> None:
    assert read_eggs(con, None, OURS, [CODE, ENCOUNTER, 5]) is None


def test_the_night_reads_its_eggs_under_the_entry_it_is_given(con: Connection) -> None:
    boss = BossPulls(ENCOUNTER, "Ula'tek", 2)

    with_eggs = read_night(con, CODE, boss, load_egg_rules())
    without = read_night(con, CODE, boss, NO_EGGS)

    assert with_eggs.eggs is not None and len(with_eggs.eggs.eggs) == 3
    assert without.eggs is None


def test_the_boss_reads_the_eggs_of_every_night_of_ours_at_its_difficulty(
    con: Connection,
) -> None:
    choice = BossChoice(ENCOUNTER, "Ula'tek", 5)

    with_eggs = read_boss(con, choice, load_egg_rules())

    assert with_eggs.eggs is not None
    assert [(egg.report_code, egg.fight_id, egg.carrier) for egg in with_eggs.eggs.eggs] == [
        (CODE, 1, "Emberkin"), (CODE, 1, None), (CODE, 2, "Stonewake"), ("def456", 1, "Stonewake")
    ]
    assert read_boss(con, choice).eggs is None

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
from wowperf.lab.egg_model import EggFacts, ViperFacts
from wowperf.lab.egg_rules import load_egg_rules
from wowperf.lab.eggs import EggCause, EggOutcome
from wowperf.lab.night import OURS, read_eggs
from wowperf.lab.store import Connection, connect

VIPER = 261_915


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        put(con, "fights", fight(1), fight(2), fight(3, side="others"), fight(4, difficulty=4))
        put(con, "players", player(1, 11, "Emberkin"), player(2, 12, "Stonewake"),
            player(3, 11, "Bríala"), player(4, 11, "Кириллица"))
        put(
            con, "eggs",
            stored_egg(1, 1, 11, 20_000, "hatched", cause="wave", cause_read="debuff",
                       pickup_ms=10_400, pickup_x=9.9, pickup_y=1572.9, quarter="haut",
                       also_quarters=["droite"]),
            stored_egg(1, 1, None, 25_000, "ground"),
            stored_egg(2, 2, 12, 90_000, "delivered"),
            stored_egg(3, 1, 11, 20_000, "delivered"),
            stored_egg(4, 1, 11, 20_000, "delivered"),
        )
        # Pull 1: Stage One to 100 s, Stage Two to 150 s, Stage One again; lost at 200 s.
        # Pull 2: an intermission numbered 1 for its first 10 s; lost at 30 s.
        put(
            con, "phase_windows",
            window(1, 0, 1, 0, 100_000), window(1, 1, 2, 100_000, 150_000),
            window(1, 2, 1, 150_000, 240_000),
            window(2, 0, 1, 0, 10_000, is_intermission=True), window(2, 1, 1, 10_000, 240_000),
        )
        put(con, "pull_reach", reach(1, "lost", 200_000), reach(2, "lost", 30_000))
        put(
            con, "add_lives",
            *(life(1, 61_000 + n, 1, at, None, game_id=VIPER)
              for n, at in enumerate((0, 99_999, 100_000, 160_000))),
            life(1, 62_000, 1, 50_000, None),
            *(life(2, 63_000 + n, 1, at, None, game_id=VIPER)
              for n, at in enumerate((5_000, 10_000, 30_000, 30_001))),
        )
        yield con
    finally:
        con.close()


def test_the_eggs_of_our_pulls_at_one_difficulty_are_read_with_their_carriers(
    con: Connection,
) -> None:
    rule = load_egg_rules().rule_for(ENCOUNTER)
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


def test_the_vipers_are_those_arrived_in_the_first_stage_one_by_the_loss(
    con: Connection,
) -> None:
    """Pull 1 counts its arrivals at 0 and 99.999 s, not those of Stage Two or of its second
    Stage One; pull 2 counts those at 10 and 30 s, not the one in its intermission or the
    one after its loss. The other add type is not a viper."""
    rule = load_egg_rules().rule_for(ENCOUNTER)
    assert rule is not None

    rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])

    assert rows is not None
    assert rows.vipers == (
        ViperFacts(report_code=CODE, fight_id=1, arrived=2),
        ViperFacts(report_code=CODE, fight_id=2, arrived=2),
    )


def test_a_boss_without_an_entry_reads_no_eggs(con: Connection) -> None:
    assert read_eggs(con, None, OURS, [CODE, ENCOUNTER, 5]) is None

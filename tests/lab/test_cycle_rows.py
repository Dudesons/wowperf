# ABOUTME: Reading what a raider's cycle is made of, from rows written straight in the database.
# ABOUTME: Their casts, the buffs they gave themself, their debuffs on enemies, and the adds' lives.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import (
    CODE,
    PULL_MS,
    ability,
    actor,
    buff_band,
    dealt,
    fight,
    life,
    player,
    put,
    window,
)
from wowperf.lab.cycle import Life, Row, Visit
from wowperf.lab.cycle_rows import CycleRows, Kept, OnEnemy, key_as_read, read_cycle
from wowperf.lab.player_measures import Alive
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

RUPTURE, ENVENOM, LUST = 1943, 32645, 2825
RAWLING, BOSS = 900_701, 900_702
SEAT = (CODE, 1, 11)
ALIVE = (Alive(SEAT, 200_000, 100_000, {1: 100_000}),)


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def one_pull(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(con, "players", player(1, 11, "Emberkin"), player(1, 12, "Stonewake"))
    put(
        con, "actors",
        actor(1, 11, "Emberkin", "Player"), actor(1, 12, "Stonewake", "Player"),
        actor(1, 13, "Imp", "Pet", pet_owner=11), actor(1, 14, "Wolf", "Pet", pet_owner=12),
        actor(1, 701, "Blightscale Rawling"), actor(1, 702, "Ula'tek", sub_type="Boss"),
    )
    put(
        con, "abilities",
        ability(RUPTURE, "Rupture"), ability(ENVENOM, "Envenom"), ability(LUST, "Bloodlust"),
    )

MUTILATE_FIRST, MUTILATE_LATER = 1329, 5374


def cast(
    seq: int, at_ms: int, source: int = 11, event_type: str = "cast", ability_id: int = RUPTURE
) -> dict[str, object]:
    return {
        "report_code": CODE, "fight_id": 1, "seq": seq, "ts": PULL_MS + at_ms,
        "event_type": event_type, "source_id": source, "ability_id": ability_id,
    }


def debuff(
    start_ms: int, end_ms: int, owner: int = 11, target: int = BOSS, instance: int = 0,
    ability_id: int = RUPTURE,
) -> dict[str, object]:
    return {
        "report_code": CODE, "fight_id": 1, "owner_id": owner, "ability_id": ability_id,
        "target_game_id": target, "target_instance": instance,
        "start_ms": PULL_MS + start_ms, "end_ms": PULL_MS + end_ms,
    }


def read(con: Connection) -> CycleRows:
    return read_cycle(con, ALIVE, {LUST})


def test_a_player_s_casts_are_read_while_alive_the_starts_of_casts_as_such(
    con: Connection,
) -> None:
    one_pull(con)
    put(
        con, "casts",
        cast(0, 1_000, event_type="begincast", ability_id=ENVENOM),
        cast(1, 2_000, ability_id=ENVENOM), cast(2, 100_000), cast(3, 100_001),
        cast(4, 3_000, source=12), cast(5, 4_000, ability_id=99),
        cast(6, 5_000, event_type="empowerend"),
    )

    # The one ability nobody names is a sign of life all the same, under no spell's name.
    assert read(con).casts == [
        Row(SEAT, 1_000, "Envenom", False, ENVENOM), Row(SEAT, 2_000, "Envenom", True, ENVENOM),
        Row(SEAT, 4_000, "", False, 99), Row(SEAT, 5_000, "Rupture", False, RUPTURE),
        Row(SEAT, 100_000, "Rupture", True, RUPTURE),
    ]


def test_a_buff_is_kept_up_by_whoever_gave_it_to_themself_or_their_pet_did(
    con: Connection,
) -> None:
    one_pull(con)
    put(
        con, "buff_bands",
        buff_band(1, 11, 11, ENVENOM, -500, 20_000),
        buff_band(1, 13, 11, ENVENOM, 90_000, 130_000),
        # Given by another player, or their pet, given to one, and once the raider was dead.
        buff_band(1, 12, 11, ENVENOM, 0, 50_000), buff_band(1, 14, 11, ENVENOM, 0, 50_000),
        buff_band(1, 11, 12, ENVENOM, 0, 50_000),
        buff_band(1, 11, 11, ENVENOM, 100_000, 110_000),
        # The haste of the whole raid has its line elsewhere on the page.
        buff_band(1, 11, 11, LUST, 0, 40_000),
    )

    assert read(con).kept == [
        Kept(SEAT, "Envenom", 0, 20_000), Kept(SEAT, "Envenom", 90_000, 100_000)
    ]


def test_a_player_s_debuffs_on_enemies_are_read_while_alive(con: Connection) -> None:
    one_pull(con)
    put(
        con, "enemy_debuff_bands",
        debuff(0, 30_000), debuff(90_000, 150_000, target=RAWLING, instance=3),
        debuff(0, 30_000, owner=12), debuff(100_000, 120_000),
    )

    rows = read(con)

    assert rows.on_enemies == [
        OnEnemy(SEAT, "Rupture", RAWLING, 3, 90_000, 100_000),
        OnEnemy(SEAT, "Rupture", BOSS, 0, 0, 30_000),
    ]
    assert (rows.enemies[BOSS].name, rows.enemies[BOSS].is_boss) == ("Ula'tek", True)
    assert not rows.enemies[RAWLING].is_boss


def test_the_adds_of_the_pulls_read_are_listed_with_their_deaths_and_no_others(
    con: Connection,
) -> None:
    one_pull(con)
    put(con, "add_lives", life(1, 701, 1, 5_000, 30_000), life(1, 701, 2, 6_000, None),
        life(2, 701, 1, 5_000, 30_000))

    pull = (CODE, 1)
    assert read(con).lives == [
        Life(pull, RAWLING, 1, 5_000, 30_000), Life(pull, RAWLING, 2, 6_000, None)
    ]


def test_each_window_of_a_phase_says_how_long_the_pull_had_lived_in_it(con: Connection) -> None:
    one_pull(con)
    put(
        con, "phase_windows",
        window(1, 0, 1, 0, 50_000), window(1, 1, 2, 50_000, 70_000),
        window(1, 2, 1, 70_000, 200_000),
    )

    assert read(con).visits == {
        (CODE, 1): [
            Visit(1, 0, 50_000, 0), Visit(2, 50_000, 70_000, 0),
            Visit(1, 70_000, 200_000, 50_000),
        ]
    }


def test_a_boss_is_there_in_each_window_from_the_raid_s_first_hit_to_its_last(
    con: Connection,
) -> None:
    one_pull(con)
    put(
        con, "phase_windows",
        window(1, 0, 1, 0, 50_000), window(1, 1, 2, 50_000, 70_000),
        window(1, 2, 1, 70_000, 200_000),
    )
    put(
        con, "damage_done",
        dealt(1, 0, 10_000, 11, 702, 5), dealt(1, 1, 30_000, 12, 702, 5),
        dealt(1, 2, 20_000, 12, 702, 5), dealt(1, 3, 80_000, 12, 702, 5),
        dealt(1, 4, 90_000, 14, 702, 5),
        # An add's life is told by its own table.
        dealt(1, 5, 10_000, 11, 701, 5),
    )

    assert read(con).hit == {((CODE, 1), BOSS): [(10_000, 30_000), (80_000, 90_000)]}


def test_a_spell_has_the_art_of_its_lowest_id(con: Connection) -> None:
    one_pull(con)
    put(con, "abilities", {**ability(27576, "Mutilate"), "icon": "echo.jpg"},
        {**ability(1329, "Mutilate"), "icon": "press.jpg"})
    put(con, "casts", cast(0, 1_000, ability_id=27576), cast(1, 1_000, ability_id=1329))

    spell = read(con).spells["Mutilate"]
    assert (spell.ability_id, spell.icon) == (1329, "press.jpg")


def test_a_measure_s_key_follows_its_spell_s_name(con: Connection) -> None:
    """A report read since lists the spell under a lower id, which now stands for its name."""
    put(con, "abilities", {**ability(MUTILATE_LATER, "Mutilate"), "report_code": CODE},
        {**ability(MUTILATE_FIRST, "Mutilate"), "report_code": "later"})
    rows = read(con)

    def today(key: str) -> str:
        return key_as_read(key, rows)

    for kind in ("casts", "cooldown", "first", "own", "on.702.1", "on.702"):
        assert today(f"player.{kind}.{MUTILATE_LATER}") == f"player.{kind}.{MUTILATE_FIRST}"
        assert today(f"player.{kind}.{MUTILATE_FIRST}") == f"player.{kind}.{MUTILATE_FIRST}"
    # These are keyed by the ability itself, and what nothing lists has no other key.
    for key in (f"player.hits.1.{MUTILATE_LATER}", f"player.defensive.{MUTILATE_LATER}",
                "player.casts.99", "player.silent", "player.rate.1.rest"):
        assert today(key) == key


def test_what_a_player_s_aura_table_lists_and_no_band_dates_was_there_before_the_pull(
    con: Connection,
) -> None:
    """The table is what the player gave. One given during the pull to a teammate alone was not
    on the player; one a teammate lost, that had it from before the pull, dates nothing."""
    one_pull(con)

    def aura(ability_id: int, actor_id: int = 11) -> dict[str, object]:
        return {
            "report_code": CODE, "fight_id": 1, "actor_id": actor_id, "ability_id": ability_id,
            "name": "as the table writes it", "start_ms": PULL_MS, "end_ms": PULL_MS + 200_000,
        }

    put(con, "abilities", ability(1784, "Stealth"))
    # The last is a teammate's own.
    put(con, "auras", aura(ENVENOM), aura(RUPTURE), aura(LUST), aura(1784, 12))
    put(
        con, "buff_bands", buff_band(1, 11, 12, RUPTURE, 10, 50_000),
        buff_band(1, 11, 12, ENVENOM, 0, 50_000),
    )

    assert read(con).carried == {(SEAT, "Envenom"), (SEAT, "Bloodlust")}
    # One on the player themself is dated, wherever it starts.
    put(con, "buff_bands", buff_band(1, 11, 11, ENVENOM, 0, 50_000))
    assert read(con).carried == {(SEAT, "Bloodlust")}

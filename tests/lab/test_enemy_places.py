# ABOUTME: Behaviour tests for where the enemies we hit stand, and for the buffs on them.
# ABOUTME: What each pull is asked for, what a load keeps of it, and what the views answer.

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.lab.fixture import ACTOR_ROWS, CODE, LabApi, as_it_was_before, provisioned
from tests.lab.rows import PULL_MS, ability, actor, enemy_cast, fight, life, put
from wowperf.adapters.wcl.queries import (
    DAMAGE_DONE_PLACES_QUERY,
    DAMAGE_DONE_QUERY,
    ENEMY_BUFFS_QUERY,
)
from wowperf.lab.enemies import BUFFS_POINTS, PAGE_POINTS, read_asked
from wowperf.lab.enemy_places import EVERY_MS, EnemyPlace, read_places
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import Side
from wowperf.lab.store import connect, load_into, open_reading, pull_tables
from wowperf.storage.database import Connection
from wowperf.storage.files import RawEntry

FLAGGED, FLAGLESS = "DamageDonePlaces.json.gz", "DamageDone.json.gz"
START = 1_000
"""Where fight 22 starts."""


def ask(database: Path, sql: str) -> list[tuple[Any, ...]]:
    con = open_reading(database)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def hit(at_ms: int, x: int, y: int, target: int = 701, copy: int | None = None) -> dict[str, Any]:
    row = {
        "timestamp": at_ms, "type": "damage", "sourceID": 11, "targetID": target,
        "resourceActor": 2, "x": x, "y": y,
    }
    return row if copy is None else {**row, "targetInstance": copy}


def test_a_copy_keeps_one_reading_in_each_stretch_of_time() -> None:
    events = [
        hit(1_000, 1, 1), hit(1_000 + EVERY_MS - 1, 5, 5), hit(1_000 + EVERY_MS, 10, 10),
        hit(1_050, 90, 90, copy=2), hit(1_060, 70, 70, target=702),
    ]

    assert read_places(events, ACTOR_ROWS) == (
        EnemyPlace(701, 0, 1_000, 1, 1),
        EnemyPlace(701, 2, 1_050, 90, 90),
        EnemyPlace(702, 0, 1_060, 70, 70),
        EnemyPlace(701, 0, 1_000 + EVERY_MS, 10, 10),
    )


def test_a_copy_keeps_its_last_hit_however_near_the_one_before() -> None:
    """It is where the copy was last seen, and most often where it died."""
    events = [hit(1_000, 1, 1), hit(1_050, 3, 3), hit(1_199, 9, 9), hit(1_100, 5, 5)]

    assert read_places(events, ACTOR_ROWS) == (
        EnemyPlace(701, 0, 1_000, 1, 1), EnemyPlace(701, 0, 1_199, 9, 9),
    )


def test_a_hit_the_log_places_at_the_origin_is_no_place() -> None:
    """Both noughts say that the log does not know; one alone is a place on an axis of the map."""
    events = [hit(1_000, 2_372, 119_122), hit(1_300, 0, 119_122), hit(1_600, 0, 0)]

    assert read_places(events, ACTOR_ROWS) == (
        EnemyPlace(701, 0, 1_000, 2_372, 119_122), EnemyPlace(701, 0, 1_300, 0, 119_122),
    )


def test_a_hit_that_places_no_enemy_leaves_no_reading() -> None:
    """On a player, on their pet, with no place, and with a place that is not the target's."""
    unplaced = {key: value for key, value in hit(1_000, 1, 1).items() if key != "x"}

    assert read_places(
        [hit(1_000, 1, 1, target=12), hit(1_000, 1, 1, target=13), unplaced,
         {**hit(1_000, 1, 1), "resourceActor": 1}],
        ACTOR_ROWS,
    ) == ()


@pytest.mark.parametrize("side", ["ours", "others"])
def test_a_pull_fetched_whole_asks_for_its_damage_once_with_the_places(
    tmp_path: Path, side: Side
) -> None:
    api = LabApi()

    provisioned(tmp_path / "raw", api=api, side=side)

    assert api.operations().count("DamageDonePlaces") == 1
    assert "DamageDone" not in api.operations()
    assert "EnemyBuffs" not in api.operations()


@pytest.mark.parametrize("side", ["ours", "others"])
def test_a_pull_already_here_without_the_places_is_not_paid_for_again(
    tmp_path: Path, side: Side
) -> None:
    store = as_it_was_before(tmp_path / "raw", side)
    api = LabApi()

    provision_report(
        api.client(), store, CODE, fight_ids=(22,), side=side, sleep=lambda _: None
    )

    assert not {"DamageDone", "DamageDonePlaces"} & set(api.operations())
    assert not (tmp_path / "raw" / side / CODE / "22" / FLAGGED).exists()


def test_a_pull_fetched_before_it_ended_is_asked_for_the_places_when_fetched_whole_again(
    tmp_path: Path,
) -> None:
    store = as_it_was_before(tmp_path / "raw", "ours")
    api = LabApi(ends={22: 390_000})

    provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=lambda _: None)

    pull = tmp_path / "raw" / "ours" / CODE / "22"
    assert "DamageDonePlaces" in api.operations() and "DamageDone" not in api.operations()
    assert (pull / FLAGGED).exists() and not (pull / FLAGLESS).exists()


def test_the_damage_loads_the_same_rows_with_the_places_and_without(tmp_path: Path) -> None:
    held = "SELECT * FROM damage_done ORDER BY seq"
    placed, bare = tmp_path / "placed.duckdb", tmp_path / "bare.duckdb"
    load_into(placed, provisioned(tmp_path / "raw"), "ours", CODE)
    summary = load_into(bare, as_it_was_before(tmp_path / "older", "ours"), "ours", CODE)

    assert summary.loaded == (22,)
    assert ask(placed, held) == ask(bare, held) != []
    assert ask(bare, "SELECT * FROM enemy_positions") == []
    assert ask(placed, "SELECT actor_id, instance, ts, x, y FROM enemy_positions") == [
        (701, 0, START + 1_800, -2_000, 5_000),
        (702, 0, START + 2_000, 100, -300),
        (702, 0, START + 2_100, 100, -300),
        (701, 2, START + 2_500, -2_400, 5_200),
        (701, 3, START + 250_000, -2_600, 5_300),
    ]


def test_the_places_with_a_page_missing_leave_the_pull_the_damage_it_had(tmp_path: Path) -> None:
    """What a fetch of the places stopped partway leaves beside the older stream."""
    store = as_it_was_before(tmp_path / "raw", "ours")
    [older] = store.entries("ours", CODE, 22, "DamageDone") or []
    cut = {"reportData": {"report": {"events": {
        "data": [hit(START + 100, 1, 1)], "nextPageTimestamp": START + 200,
    }}}}
    store.save("ours", [
        RawEntry(DAMAGE_DONE_PLACES_QUERY, older.variables, cut, older.fetched_at)
    ])

    assert load_into(tmp_path / "lab.duckdb", store, "ours", CODE).loaded == (22,)
    assert ask(tmp_path / "lab.duckdb", "SELECT count(*) FROM damage_done") == [(7,)]
    assert ask(tmp_path / "lab.duckdb", "SELECT * FROM enemy_positions") == []


def test_a_fetch_of_the_places_stopped_partway_is_not_gone_on_with_by_provision(
    tmp_path: Path,
) -> None:
    """Both streams have the same pages: the second of the older one is here, so the second of
    the one with the places is for `lab enemies` alone, and estimated as the one page it is."""
    store = as_it_was_before(tmp_path / "raw", "ours")
    [older] = store.entries("ours", CODE, 22, "DamageDone") or []
    rows = older.payload["reportData"]["report"]["events"]["data"]
    (tmp_path / "raw" / "ours" / CODE / "22" / FLAGLESS).unlink()
    second = {**older.variables, "startTime": START + 2_300}

    def answer(
        query: str, variables: dict[str, Any], data: list[Any], after: int | None
    ) -> RawEntry:
        events = {"data": data, "nextPageTimestamp": after}
        payload = {"reportData": {"report": {"events": events}}}
        return RawEntry(query, variables, payload, older.fetched_at)

    store.save("ours", [
        answer(DAMAGE_DONE_QUERY, older.variables, rows[1:6], START + 2_300),
        answer(DAMAGE_DONE_QUERY, second, [rows[0], rows[6]], None),
        answer(DAMAGE_DONE_PLACES_QUERY, older.variables, [], START + 2_300),
    ])
    api = LabApi()

    provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=lambda _: None)

    assert not {"DamageDone", "DamageDonePlaces"} & set(api.operations())
    [pull] = read_asked(store, CODE, (22,)).pulls
    assert pull.points == BUFFS_POINTS + PAGE_POINTS


def test_a_pull_with_neither_stream_is_incomplete_and_names_the_one_to_fetch(
    tmp_path: Path,
) -> None:
    store = provisioned(tmp_path / "raw")
    (tmp_path / "raw" / "ours" / CODE / "22" / FLAGGED).unlink()

    [(fight_id, reason)] = load_into(tmp_path / "lab.duckdb", store, "ours", CODE).incomplete

    assert fight_id == 22 and "DamageDonePlaces" in reason


def test_the_tables_belong_to_a_pull() -> None:
    assert {"enemy_positions", "enemy_buff_bands", "enemy_buff_pulls"} <= set(pull_tables())


def test_a_pull_asked_for_its_enemies_buffs_is_told_from_one_that_never_was(
    tmp_path: Path,
) -> None:
    database = tmp_path / "lab.duckdb"
    store = provisioned(tmp_path / "raw")
    load_into(database, store, "ours", CODE)
    never = ask(database, "SELECT * FROM enemy_buff_pulls")

    [window] = store.entries("ours", CODE, 22, "EnemyDeaths") or []
    nothing: dict[str, Any] = {"data": [], "nextPageTimestamp": None}
    empty = {"reportData": {"report": {"events": nothing}}}
    store.save("ours", [RawEntry(ENEMY_BUFFS_QUERY, window.variables, empty, window.fetched_at)])
    load_into(database, store, "ours", CODE)

    assert never == []
    assert ask(database, "SELECT fight_id, from_before, orphans, closed_at_end "
                         "FROM enemy_buff_pulls") == [(22, 0, 0, 0)]
    assert ask(database, "SELECT * FROM enemy_buff_bands") == []


# The questions, on rows built here.


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        put(con, "fights", fight(1))
        put(con, "actors", actor(1, 701, "Rawling"), actor(1, 702, "Priestess"))
        yield con
    finally:
        con.close()


def seen(at_ms: int, x: int, y: int, instance: int = 0, enemy: int = 701) -> dict[str, Any]:
    return {
        "report_code": "abc123", "fight_id": 1, "actor_id": enemy, "instance": instance,
        "ts": PULL_MS + at_ms, "x": x, "y": y,
    }


def test_an_enemy_is_placed_between_the_two_readings_around_the_moment(con: Connection) -> None:
    put(con, "enemy_positions", seen(10_000, 1_000, -400), seen(12_000, 2_000, 0),
        seen(10_000, 0, 0, instance=2), seen(11_000, 100, 0, instance=2))

    assert con.execute(
        "SELECT actor_id, instance, name, game_id, x, y, gap_ms FROM enemy_places_at(10_500) "
        "ORDER BY instance"
    ).fetchall() == [
        (701, 0, "Rawling", 900_701, 12.5, -3.0, 2_000),
        (701, 2, "Rawling", 900_701, 0.5, 0.0, 1_000),
    ]


def test_an_enemy_unseen_for_longer_than_the_gap_has_no_place(con: Connection) -> None:
    put(con, "enemy_positions", seen(10_000, 100, 0), seen(15_000, 200, 0),
        seen(10_000, 100, 0, instance=2), seen(15_001, 200, 0, instance=2))
    asked = "SELECT instance, x IS NULL FROM enemy_places_at"

    assert con.execute(f"{asked}(12_000) ORDER BY ALL").fetchall() == [(0, False), (2, True)]
    assert con.execute(f"{asked}(12_000, longest_gap_ms := 100) ORDER BY ALL").fetchall() == [
        (0, True), (2, True)
    ]


def test_an_enemy_not_yet_seen_or_already_gone_has_no_row(con: Connection) -> None:
    put(con, "enemy_positions", seen(10_000, 100, 0), seen(11_000, 200, 0))
    asked = "SELECT x FROM enemy_places_at"

    assert con.execute(f"{asked}(9_999)").fetchall() == []
    assert con.execute(f"{asked}(10_000)").fetchall() == [(1.0,)]
    assert con.execute(f"{asked}(11_000)").fetchall() == [(2.0,)]
    assert con.execute(f"{asked}(11_001)").fetchall() == []


def test_a_cast_places_an_enemy_nobody_hits(con: Connection) -> None:
    placed = {
        **enemy_cast(1, 0, 10_000, 910, source_id=702), "resource_actor": 1, "x": 300, "y": 0,
    }
    of_its_target = {**placed, "seq": 1, "ts": PULL_MS + 10_500, "resource_actor": 2, "x": 9_900}
    put(con, "enemy_cast_positions", placed, of_its_target)

    assert con.execute("SELECT actor_id, instance, x, source FROM enemy_track").fetchall() == [
        (702, 0, 300, "cast")
    ]


def test_no_question_places_or_names_a_player_on_the_enemies_side(con: Connection) -> None:
    """A player an enemy controls casts among the enemies, and may hold one of their buffs."""
    put(con, "actors", actor(1, 11, "Emberkin", "Player"))
    put(con, "enemy_cast_positions", *(
        {**enemy_cast(1, seq, at_ms, 910, source_id=11), "resource_actor": 1, "x": 300, "y": 0}
        for seq, at_ms in enumerate((10_000, 11_000))
    ))
    put(con, "enemy_buff_bands", {
        "report_code": "abc123", "fight_id": 1, "source_id": 11, "source_instance": 0,
        "target_id": 11, "target_instance": 0, "ability_id": 990,
        "start_ms": PULL_MS + 5_000, "end_ms": PULL_MS + 8_500,
    })

    assert con.execute("FROM enemy_track").fetchall() == []
    assert con.execute("FROM enemy_places_at(10_500)").fetchall() == []
    assert con.execute("SELECT holder_id, holder, giver FROM enemy_buffs").fetchall() == [
        (11, None, None)
    ]


def test_an_add_is_seen_first_and_last_beside_its_arrival_and_its_death(con: Connection) -> None:
    put(con, "add_lives", life(1, 701, 0, 9_500, 12_100), life(1, 701, 2, 20_000, None))
    put(con, "enemy_positions", seen(10_000, 1_000, -400), seen(12_000, 2_000, 300))

    assert con.execute(
        "SELECT name, instance, arrival_ms, first_ms, first_x, first_y, "
        "death_ms, last_ms, last_x, last_y FROM add_places ORDER BY instance"
    ).fetchall() == [
        ("Rawling", 0, 9_500, 10_000, 10.0, -4.0, 12_100, 12_000, 20.0, 3.0),
        ("Rawling", 2, 20_000, None, None, None, None, None, None, None),
    ]


def test_a_buff_on_an_enemy_says_which_copy_holds_it_and_who_gave_it(con: Connection) -> None:
    put(con, "abilities", ability(990, "Bulwark"))
    band = {
        "report_code": "abc123", "fight_id": 1, "source_id": 702, "source_instance": 0,
        "target_id": 701, "target_instance": 2, "ability_id": 990,
        "start_ms": PULL_MS + 5_000, "end_ms": PULL_MS + 8_500,
    }
    put(con, "enemy_buff_bands", band)

    assert con.execute(
        "SELECT ability_name, holder, holder_id, holder_instance, giver, start_s, end_s "
        "FROM enemy_buffs"
    ).fetchall() == [("Bulwark", "Rawling", 701, 2, "Priestess", 5.0, 8.5)]

# ABOUTME: Behaviour tests for the lab database: the schema, and a pull loaded from the raw store.
# ABOUTME: Rows keep positions and raw health; a reload replaces a pull; DuckDB's locking is pinned.

import subprocess
import sys
from pathlib import Path

import pytest

from tests.lab.fixture import CODE, provisioned
from wowperf.lab.raw_store import NotInRawStore, RawStore
from wowperf.lab.store import TABLES, connect, load_report

LOCK_PROBE = (
    "import sys\n"
    "import duckdb\n"
    "try:\n"
    "    duckdb.connect(sys.argv[1], read_only=True).close()\n"
    "except duckdb.Error:\n"
    "    sys.exit(3)\n"
)


def loaded_rows(tmp_path: Path, sql: str) -> list[tuple[object, ...]]:
    store = provisioned(tmp_path / "raw")
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        return con.execute(sql).fetchall()
    finally:
        con.close()


def test_connecting_creates_every_table_and_the_positions_view(tmp_path: Path) -> None:
    con = connect(tmp_path / "lab.duckdb")
    try:
        kinds = dict(
            con.execute(
                "SELECT table_name, table_type FROM information_schema.tables "
                "WHERE table_schema = 'main'"
            ).fetchall()
        )
        ts_type = con.execute(
            "SELECT data_type FROM information_schema.columns "
            "WHERE table_name = 'casts' AND column_name = 'ts'"
        ).fetchall()
    finally:
        con.close()

    assert {name for name, kind in kinds.items() if kind == "BASE TABLE"} == set(TABLES)
    assert {name for name, kind in kinds.items() if kind == "VIEW"} == {"positions"}
    assert ts_type == [("BIGINT",)]


def test_connecting_twice_keeps_the_schema_and_what_was_loaded(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw")
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
    finally:
        con.close()

    con = connect(tmp_path / "lab.duckdb")
    try:
        tables = con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'main' AND table_type = 'BASE TABLE'"
        ).fetchall()
        fights = con.execute("SELECT count(*) FROM fights").fetchall()
    finally:
        con.close()

    assert {name for (name,) in tables} == set(TABLES)
    assert fights == [(1,)]


def test_a_pull_is_one_fight_row_with_its_outcome_and_where_its_partition_came_from(
    tmp_path: Path,
) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT fight_id, side, encounter_id, boss_name, kill, size, start_ms, end_ms, "
        "report_start_ms, wcl_partition, partition_source FROM fights",
    )

    assert rows == [
        (22, "ours", 3421, "The Twin Fangs", True, 20, 1_000, 375_000, 0, 1, "report rankings")
    ]


def test_a_wipe_keeps_no_partition_it_did_not_read_from_the_report(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw", fight_ids=(30,))
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        rows = con.execute(
            "SELECT fight_id, kill, wcl_partition, partition_source FROM fights"
        ).fetchall()
    finally:
        con.close()

    assert rows == [(30, False, None, "data/season.toml")]


def test_players_carry_the_server_that_keys_them_across_reports(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT actor_id, name, server, class_name, spec, item_level FROM players "
        "ORDER BY actor_id",
    )

    assert rows == [
        (11, "Emberkin", "Hyjal", "Mage", "Arcane", 700),
        (12, "Stonewake", "Hyjal", "Warrior", "Protection", 702),
    ]


def test_casts_keep_the_position_and_health_that_ingestion_drops(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT seq, ts, event_type, source_id, ability_id, hit_points, max_hit_points, "
        "resource_actor, x, y FROM casts",
    )

    assert rows == [(0, 2_000, "cast", 11, 900, 700_000, 1_000_000, 1, 12_000, 34_000)]


def test_damage_taken_comes_from_the_stream_that_carries_positions(tmp_path: Path) -> None:
    """Every row of the flagged stream is kept as the log gave it, whatever its
    `resourceActor`: what a row's position locates is the positions view's call."""
    rows = loaded_rows(
        tmp_path,
        "SELECT ts, source_id, target_id, ability_id, amount, unmitigated_amount, absorbed, "
        "hit_type, is_aoe, buffs, resource_actor, hit_points, x, y FROM damage_taken "
        "ORDER BY seq",
    )

    assert rows == [
        (3_000, 701, 11, 900, 500, 650, 150, 1, False, "391395.", 2, 690_000, 12_100, 34_050),
        (3_200, 701, 12, 900, 800, 800, 0, 1, False, None, 1, 40_000_000, 20_000, 20_000),
        (3_400, 701, 11, 900, 300, 300, 0, 1, False, None, None, None, None, None),
    ]


def test_positions_come_from_casts_and_from_hits_taken(tmp_path: Path) -> None:
    """A hit places its victim only on a `resourceActor: 2` row. The fixture's
    `resourceActor: 1` hit carries a position too, but nothing has shown whose,
    so it places nobody."""
    rows = loaded_rows(tmp_path, "SELECT actor_id, ts, x, y, source FROM positions ORDER BY ts")

    assert rows == [(11, 2_000, 12_000, 34_000, "cast"), (11, 3_000, 12_100, 34_050, "hit")]


def test_aura_bands_are_one_row_per_band(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT actor_id, ability_id, name, start_ms, end_ms FROM auras ORDER BY actor_id",
    )

    assert rows == [
        (11, 2825, "Bloodlust", 10_011, 50_000),
        (12, 2825, "Bloodlust", 10_012, 50_000),
    ]


def test_every_other_stream_lands_in_its_own_table(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT (SELECT count(*) FROM deaths), (SELECT count(*) FROM enemy_casts), "
        "(SELECT count(*) FROM interrupts), (SELECT count(*) FROM healing), "
        "(SELECT count(*) FROM resurrections)",
    )

    assert rows == [(1, 1, 1, 1, 0)]


def test_a_death_keeps_who_died(tmp_path: Path) -> None:
    rows = loaded_rows(tmp_path, "SELECT ts, target_id FROM deaths")

    assert rows == [(5_000, 11)]


def test_an_interrupt_keeps_the_kick_and_the_spell_it_stopped(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT source_id, target_id, ability_id, interrupted_ability_id FROM interrupts",
    )

    assert rows == [(11, 701, 300, 950)]


def test_a_heal_keeps_its_healer_and_its_target(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path, "SELECT event_type, source_id, target_id, ability_id, amount FROM healing"
    )

    assert rows == [("heal", 12, 11, 774, 4_200)]


def test_abilities_are_loaded_once_per_report(tmp_path: Path) -> None:
    rows = loaded_rows(tmp_path, "SELECT ability_id, name, icon FROM abilities")

    assert rows == [(900, "Venom Bolt", "spell_x.jpg")]


def test_loading_twice_replaces_a_pull_rather_than_doubling_it(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw")
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        load_report(con, store, "ours", CODE)
        counts = con.execute(
            "SELECT (SELECT count(*) FROM fights), (SELECT count(*) FROM casts), "
            "(SELECT count(*) FROM abilities)"
        ).fetchall()
    finally:
        con.close()

    assert counts == [(1, 1, 1)]


def test_a_pull_missing_a_stream_is_reported_and_left_out(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
    (tmp_path / "raw" / "ours" / CODE / "30" / "Interrupts.json").unlink()
    con = connect(tmp_path / "lab.duckdb")
    try:
        summary = load_report(con, store, "ours", CODE)
        fights = con.execute("SELECT fight_id FROM fights").fetchall()
    finally:
        con.close()

    assert summary.loaded == (22,)
    assert [fight_id for fight_id, _ in summary.incomplete] == [30]
    assert "Interrupts" in summary.incomplete[0][1]
    assert fights == [(22,)]


def test_a_report_never_provisioned_says_how_to_fetch_it(tmp_path: Path) -> None:
    con = connect(tmp_path / "lab.duckdb")
    try:
        with pytest.raises(NotInRawStore, match="wowperf lab provision"):
            load_report(con, RawStore(tmp_path / "raw"), "ours", CODE)
    finally:
        con.close()


def test_a_second_process_cannot_open_the_database_while_a_writer_holds_it(
    tmp_path: Path,
) -> None:
    """Design section 7.5 plans the follow loop on this, so it is pinned here.

    While one process holds the file open for writing, another cannot open it
    even read-only; once the writer closes it, a reader can.
    """
    database = tmp_path / "lab.duckdb"
    command = [sys.executable, "-c", LOCK_PROBE, str(database)]
    writer = connect(database)
    try:
        refused = subprocess.run(command, capture_output=True, timeout=120, check=False)
    finally:
        writer.close()
    allowed = subprocess.run(command, capture_output=True, timeout=120, check=False)

    assert refused.returncode == 3
    assert allowed.returncode == 0

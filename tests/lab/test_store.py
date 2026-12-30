# ABOUTME: Behaviour tests for the lab database: the schema, and a pull loaded from the raw store.
# ABOUTME: Rows keep positions and raw health; a reload replaces a pull; DuckDB's locking is pinned.

import hashlib
import re
import subprocess
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import pytest

from tests.adapters.wcl.test_repository import raid_events
from tests.lab.boards import board_page, board_row, zone_payload
from tests.lab.fixture import (
    CAST_ROWS,
    CODE,
    LabApi,
    provisioned,
    store_document,
    stored_document,
)
from tests.lab.holding import held
from tests.lab.view_names import LAB_VIEWS
from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY, KILL_BOARD_QUERY
from wowperf.lab import store as lab_store
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore, file_name
from wowperf.lab.store import (
    SCHEMA_VERSION,
    connect,
    declared_tables,
    load_into,
    load_report,
    open_reading,
    windows_held,
)
from wowperf.storage.database import Connection
from wowperf.storage.files import DamagedRawFile, NotInRawStore, RawEntry
from wowperf.storage.opening import HELD_ELSEWHERE, DatabaseUnavailable, SchemaOutdated, StoreError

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

    assert {name for name, kind in kinds.items() if kind == "BASE TABLE"} == {
        *declared_tables(), "lab_schema"
    }
    assert {name for name, kind in kinds.items() if kind == "VIEW"} == set(LAB_VIEWS)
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

    assert {name for (name,) in tables} == {*declared_tables(), "lab_schema"}
    assert fights == [(1,)]


def digest_of(database: Path) -> str:
    return hashlib.sha256(database.read_bytes()).hexdigest()


def views_of(database: Path) -> dict[str, str]:
    """Each view and function the file holds, as DuckDB writes it back."""
    con = open_reading(database)
    try:
        return dict(con.execute(
            "SELECT view_name, sql FROM duckdb_views() WHERE NOT internal UNION ALL "
            "SELECT function_name, macro_definition FROM duckdb_functions() WHERE NOT internal"
        ).fetchall())
    finally:
        con.close()


def test_opening_a_database_that_lacks_nothing_leaves_it_as_it_was(tmp_path: Path) -> None:
    database = tmp_path / "lab.duckdb"
    connect(database).close()
    before = digest_of(database)

    connect(database).close()

    assert digest_of(database) == before


def test_the_order_of_the_columns_a_view_leaves_out_makes_nothing_again(tmp_path: Path) -> None:
    """DuckDB keeps them in no order: on Linux, one that has read the file again writes them back
    in another than the one that made the view."""
    database = tmp_path / "lab.duckdb"
    connect(database).close()
    whole = views_of(database)["enemy_spells"]
    left_out = re.findall(r"EXCLUDE \((.*?)\)", whole)
    turned = whole
    for names in left_out:
        turned = turned.replace(f"({names})", f"({', '.join(reversed(names.split(', ')))})")
    con = duckdb.connect(str(database))
    con.execute(turned.replace("CREATE VIEW", "CREATE OR REPLACE VIEW", 1))
    con.close()
    before = digest_of(database)
    assert max(len(names.split(", ")) for names in left_out) > 1

    connect(database).close()

    assert digest_of(database) == before


@pytest.mark.parametrize(
    "change",
    [
        "DROP VIEW positions",
        "CREATE OR REPLACE VIEW positions AS SELECT 1 AS x",
        "CREATE OR REPLACE VIEW egg_detail AS SELECT 1 AS x",
        "DROP TABLE lab_schema; CREATE TABLE lab_schema (version INTEGER); "
        f"INSERT INTO lab_schema VALUES ({SCHEMA_VERSION}); DROP VIEW positions",
    ],
    ids=["a view gone", "a view of another code", "a mechanic's", "no mark left"],
)
def test_a_view_that_is_not_this_code_s_is_made_again(tmp_path: Path, change: str) -> None:
    """Another version of the code may have opened the base since: what counts is what the file
    holds, not what this code last left in it."""
    database = tmp_path / "lab.duckdb"
    connect(database).close()
    whole = views_of(database)
    con = duckdb.connect(str(database))
    con.execute(change)
    con.close()
    assert views_of(database) != whole

    connect(database).close()

    assert views_of(database) == whole


@pytest.mark.parametrize("group", ["VIEWS", "QUESTION_VIEWS", "MACROS"])
def test_a_view_or_a_function_this_code_gains_reaches_a_database_made_before_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, group: str
) -> None:
    database = tmp_path / "lab.duckdb"
    connect(database).close()
    gained = ("", "SELECT 1 AS x", "") if group == "MACROS" else "SELECT 1 AS x"
    held = getattr(lab_store, group)
    monkeypatch.setattr(lab_store, group, {**held, "gained": gained})

    connect(database).close()

    assert "gained" in views_of(database)


def test_a_table_gone_from_a_database_is_made_again(tmp_path: Path) -> None:
    database = tmp_path / "lab.duckdb"
    connect(database).close()
    con = duckdb.connect(str(database))
    con.execute("DROP TABLE abilities")
    con.close()

    con = connect(database)
    try:
        assert con.execute("SELECT count(*) FROM abilities").fetchone() == (0,)
    finally:
        con.close()


def test_a_new_database_records_the_schema_version_it_was_made_under(tmp_path: Path) -> None:
    con = connect(tmp_path / "lab.duckdb")
    try:
        version = con.execute("SELECT version FROM lab_schema").fetchall()
    finally:
        con.close()

    assert version == [(SCHEMA_VERSION,)]


def test_a_database_from_before_versions_existed_is_refused_and_left_on_disk(
    tmp_path: Path,
) -> None:
    """Slice 1 wrote no version: a database holding its tables and no version table is
    version 1. The refusal says how to rebuild, deletes nothing, and lets go of the file."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("DROP TABLE lab_schema")
    con.close()

    with pytest.raises(SchemaOutdated, match="schema version 1") as refused:
        connect(database)
    probe = subprocess.run(
        [sys.executable, "-c", LOCK_PROBE, str(database)],
        capture_output=True, timeout=120, check=False,
    )

    assert "wowperf lab load" in str(refused.value)
    assert database.exists()
    assert probe.returncode == 0


def test_a_database_of_another_version_is_refused(tmp_path: Path) -> None:
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("UPDATE lab_schema SET version = ?", [SCHEMA_VERSION + 1])
    con.close()

    with pytest.raises(SchemaOutdated, match=f"schema version {SCHEMA_VERSION + 1}"):
        connect(database)


@pytest.mark.parametrize(
    "version",
    [2, 3, 4, 5, 6, 7, 8],
    ids=[
        "2: no loss reason and no wipe-call rule",
        "3: no phase window and no reach",
        "4: no actor, no hit we dealt, no enemy death and no add",
        "5: no reference kill",
        "6: no guild's oldest board kill and no partition's name",
        "7: no debuff and no egg",
        "8: no speed of a death and no other healer at it",
    ],
)
def test_a_database_of_an_earlier_version_is_refused_and_says_how_to_rebuild_it(
    tmp_path: Path, version: int
) -> None:
    """Rebuilt from the raw store, offline, never migrated: both sides by one command, and
    what a pull of ours lacks on disk by a provision."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("UPDATE lab_schema SET version = ?", [version])
    con.close()

    with pytest.raises(SchemaOutdated, match=f"schema version {version}") as refused:
        connect(database)

    refusal = str(refused.value)
    assert (
        "then run `wowperf lab load --all`, which rebuilds it offline from the raw store, our "
        "reports and the kills of other guilds, and fetches nothing."
    ) in refusal
    assert (
        "A pull of ours that it leaves out for want of an answer needs `wowperf lab provision "
        "<report>`, which fetches what is missing and spends quota."
    ) in refusal
    assert "lab references" not in refusal
    assert database.exists()


def test_an_outdated_database_is_a_store_error(tmp_path: Path) -> None:
    """The commands catch `StoreError`; an outdated database must reach them as one."""
    assert issubclass(SchemaOutdated, StoreError)


def test_a_pull_is_one_fight_row_with_its_outcome_and_where_its_partition_came_from(
    tmp_path: Path,
) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT fight_id, side, encounter_id, boss_name, difficulty, kill, size, "
        "fight_percentage, boss_percentage, last_phase, start_ms, end_ms, "
        "report_start_ms, wcl_partition, partition_source FROM fights",
    )

    assert rows == [
        (
            22, "ours", 3421, "The Twin Fangs", 4, True, 20, 0.01, 0.0, 2, 1_000, 375_000,
            0, 1, "report rankings",
        )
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


def test_a_spec_and_an_item_level_the_log_does_not_give_are_stored_as_null(
    tmp_path: Path,
) -> None:
    """The core reads an unknown spec as "" and an unknown item level as 0. The
    fight list gives the second player a null spec and no item level at all. A role is
    read off the spec, so an unknown spec has no role."""
    store = provisioned(tmp_path / "raw", fight_ids=(22,))

    def forget_the_second_player_s(document: dict[str, Any]) -> None:
        report = document["responses"][0]["payload"]["reportData"]["report"]
        fight = next(fight for fight in report["fights"] if fight["id"] == 22)
        fight["friendlySpecs"] = ["Arcane", None]
        fight["friendlyItemLevels"] = [700]

    rewrite(tmp_path / "raw" / "ours" / CODE / "Fights.json", forget_the_second_player_s)
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        rows = con.execute(
            "SELECT actor_id, spec, item_level, role FROM players ORDER BY actor_id"
        ).fetchall()
    finally:
        con.close()

    assert rows == [(11, "Arcane", 700, "damage"), (12, None, None, None)]


def test_casts_keep_the_position_and_health_that_ingestion_drops(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT seq, ts, event_type, source_id, target_id, target_instance, ability_id, "
        "hit_points, max_hit_points, resource_actor, x, y FROM casts",
    )

    assert rows == [
        (0, 2_000, "cast", 11, -1, 0, 900, 700_000, 1_000_000, 1, 12_000, 34_000)
    ]


def test_an_absent_instance_is_the_first_copy(tmp_path: Path) -> None:
    """The log leaves an instance out when it is the first copy (wcl-api, "Event
    streams `ingest.py` reads"), and the core reads it as 0; a NULL here would drop
    the row from every join on (actor, instance). The fixture's cast names no target
    instance."""
    rows = loaded_rows(tmp_path, "SELECT target_instance FROM casts")

    assert rows == [(0,)]


def test_damage_taken_comes_from_the_stream_that_carries_positions(tmp_path: Path) -> None:
    """Every row of the flagged stream is kept as the log gave it, whatever its
    `resourceActor`: what a row's position locates is the positions view's call."""
    rows = loaded_rows(
        tmp_path,
        "SELECT ts, source_id, source_instance, target_id, ability_id, amount, "
        "unmitigated_amount, absorbed, mitigated, overkill, hit_type, tick, is_aoe, buffs, "
        "resource_actor, hit_points, max_hit_points, x, y FROM damage_taken ORDER BY seq",
    )

    assert rows == [
        (
            3_000, 701, 2, 11, 900, 500, 650, 150, 120, None, 1, None, False, "391395.",
            2, 690_000, 1_000_000, 12_100, 34_050,
        ),
        (
            3_200, 701, 0, 12, 900, 800, 800, 0, None, None, 1, None, False, None,
            1, 40_000_000, 50_000_000, 20_000, 20_000,
        ),
        (
            3_400, 701, 0, 11, 900, 300, 300, 0, None, 25, 1, True, False, None,
            None, None, None, None, None,
        ),
    ]


def test_an_enemy_cast_keeps_its_caster_and_which_copy_cast_it(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT ts, event_type, source_id, source_instance, target_id, ability_id "
        "FROM enemy_casts",
    )

    assert rows == [(2_500, "cast", 701, 0, None, 950)]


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

    assert rows == [(1, 1, 1, 2, 1)]


def test_a_death_keeps_who_died_and_what_killed_them(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT ts, target_id, killer_id, killer_instance, killing_ability_id FROM deaths",
    )

    assert rows == [(5_000, 11, 701, 2, 900)]


def test_an_interrupt_keeps_the_kick_and_the_spell_it_stopped(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT event_type, source_id, target_id, target_instance, ability_id, "
        "interrupted_ability_id FROM interrupts",
    )

    assert rows == [("interrupt", 11, 701, 0, 300, 950)]


def test_a_heal_keeps_its_healer_and_its_target(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT event_type, source_id, target_id, ability_id, amount, soaked_ability_id, "
        "attacker_id FROM healing ORDER BY seq",
    )

    assert rows == [
        ("heal", 12, 11, 774, 4_200, None, None),
        ("absorbed", 11, 11, 1_100, 1_800, 900, 701),
    ]


def test_a_resurrection_keeps_who_was_brought_back_and_by_whom(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path, "SELECT ts, source_id, target_id, ability_id FROM resurrections"
    )

    assert rows == [(6_000, 12, 11, 1_200)]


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


def test_loading_a_named_pull_leaves_the_others_as_they_were(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        con.execute("UPDATE fights SET boss_name = 'as loaded before'")
        summary = load_report(con, store, "ours", CODE, fight_ids=(30,))
        names = con.execute("SELECT fight_id, boss_name FROM fights ORDER BY 1").fetchall()
        casts = con.execute("SELECT fight_id, count(*) FROM casts GROUP BY 1 ORDER BY 1").fetchall()
    finally:
        con.close()

    assert summary.loaded == (30,)
    assert names == [(22, "as loaded before"), (30, "Ula'tek")]
    assert casts == [(22, 1), (30, 1)]


def test_a_named_pull_that_is_not_on_disk_is_named_incomplete(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw", fight_ids=(22,))

    summary = load_into(tmp_path / "lab.duckdb", store, "ours", CODE, fight_ids=(30,))

    assert summary.loaded == ()
    assert [fight_id for fight_id, _ in summary.incomplete] == [30]


def test_the_windows_held_are_those_of_our_pulls_of_the_report(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
    database = tmp_path / "lab.duckdb"
    load_into(database, store, "ours", CODE)
    con = connect(database)
    try:
        con.execute("UPDATE fights SET side = 'others' WHERE fight_id = 30")
    finally:
        con.close()

    assert windows_held(database, CODE) == {22: (1_000, 375_000)}
    assert windows_held(database, "another") == {}


def test_asking_the_windows_held_leaves_the_database_as_it_was(tmp_path: Path) -> None:
    """`lab follow` asks at each look: it makes no view again, and writes nothing."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("DROP VIEW positions")
    con.close()
    before = database.read_bytes()

    assert windows_held(database, CODE) == {}

    assert database.read_bytes() == before


def test_a_database_not_made_yet_holds_no_window_and_is_not_made(tmp_path: Path) -> None:
    database = tmp_path / "lab.duckdb"

    assert windows_held(database, CODE) == {}
    assert not database.exists()


def test_windows_asked_of_a_database_that_cannot_be_opened_are_a_store_error(
    tmp_path: Path,
) -> None:
    database = tmp_path / "lab.duckdb"
    database.write_text("not a database", encoding="utf-8")

    with pytest.raises(StoreError, match="could not be opened"):
        windows_held(database, CODE)


@pytest.mark.parametrize(
    "stream", ["Interrupts", "DamageTakenPositions", "AuraTable", "Healing"]
)
def test_a_pull_missing_a_stream_is_reported_and_left_out(tmp_path: Path, stream: str) -> None:
    """The core's assembly finds a missing core stream; the lab's two own streams,
    the flagged damage taken and the aura tables, only the loader can miss."""
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
    (tmp_path / "raw" / "ours" / CODE / "30" / file_name(stream)).unlink()
    con = connect(tmp_path / "lab.duckdb")
    try:
        summary = load_report(con, store, "ours", CODE)
        fights = con.execute("SELECT fight_id FROM fights").fetchall()
    finally:
        con.close()

    assert summary.loaded == (22,)
    assert [fight_id for fight_id, _ in summary.incomplete] == [30]
    assert stream in summary.incomplete[0][1]
    assert fights == [(22,)]


def rewrite(path: Path, change: Callable[[dict[str, Any]], None]) -> None:
    """Edit a stored stream file in place, as an older build or a lost response leaves it."""
    document = stored_document(path)
    change(document)
    store_document(path, document)


def positions_under_an_older_text(document: dict[str, Any]) -> None:
    document["query"] = document["query"].replace("includeResources: true", "")


def auras_under_an_older_text(document: dict[str, Any]) -> None:
    document["query"] = document["query"].replace("onSelf: ", "")


def one_player_s_auras_lost(document: dict[str, Any]) -> None:
    document["responses"] = [
        response for response in document["responses"] if response["variables"]["actorId"] != 12
    ]


@pytest.mark.parametrize(
    ("stream", "change"),
    [
        ("DamageTakenPositions", positions_under_an_older_text),
        ("AuraTable", auras_under_an_older_text),
        ("AuraTable", one_player_s_auras_lost),
    ],
    ids=["positions under an older text", "auras under an older text", "one player's auras lost"],
)
def test_a_pull_whose_stored_stream_no_longer_answers_its_requests_is_left_out(
    tmp_path: Path, stream: str, change: Callable[[dict[str, Any]], None]
) -> None:
    """A file on disk is not an answer: the pull's requests are replayed exactly, so
    a stream stored under another query text, or short of one player, names the
    pull incomplete rather than loading it in part."""
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
    rewrite(tmp_path / "raw" / "ours" / CODE / "30" / file_name(stream), change)
    con = connect(tmp_path / "lab.duckdb")
    try:
        summary = load_report(con, store, "ours", CODE)
        fights = con.execute("SELECT DISTINCT fight_id FROM auras ORDER BY 1").fetchall()
    finally:
        con.close()

    assert summary.loaded == (22,)
    assert [fight_id for fight_id, _ in summary.incomplete] == [30]
    assert stream in summary.incomplete[0][1]
    assert fights == [(22,)]


def test_a_stored_page_from_another_window_is_not_loaded(tmp_path: Path) -> None:
    """Only the responses to the pull's own requests become rows: a page kept from a
    window the fight list no longer gives is not one of them."""
    store = provisioned(tmp_path / "raw", fight_ids=(22,))

    def add_a_page_from_another_window(document: dict[str, Any]) -> None:
        stored = document["responses"][0]
        other = {
            **stored,
            "variables": {**stored["variables"], "endTime": stored["variables"]["endTime"] + 1},
            "payload": raid_events([{**CAST_ROWS[0], "timestamp": 9_000}]),
        }
        document["responses"].append(other)

    rewrite(
        tmp_path / "raw" / "ours" / CODE / "22" / "Casts.json.gz", add_a_page_from_another_window
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        rows = con.execute("SELECT ts FROM casts").fetchall()
    finally:
        con.close()

    assert rows == [(2_000,)]


def test_a_table_whose_columns_sit_in_another_order_gets_each_value_in_its_own(
    tmp_path: Path,
) -> None:
    """A database made under an earlier schema keeps its tables as they were made:
    `CREATE TABLE IF NOT EXISTS` leaves an existing table alone."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("DROP TABLE abilities")
    con.execute(
        "CREATE TABLE abilities (report_code VARCHAR, ability_id BIGINT, icon VARCHAR, "
        "name VARCHAR)"
    )
    con.close()

    rows = loaded_rows(tmp_path, "SELECT ability_id, name, icon FROM abilities")

    assert rows == [(900, "Venom Bolt", "spell_x.jpg")]


def test_a_load_the_database_refuses_is_a_store_error(tmp_path: Path) -> None:
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    # Broken in a table no view reads: a view binds its columns when connect creates it.
    con.execute("DROP TABLE interrupts")
    con.execute("CREATE TABLE interrupts (report_code VARCHAR)")
    con.close()

    with pytest.raises(StoreError, match=f"Loading report {CODE} into"):
        load_into(database, provisioned(tmp_path / "raw"), "ours", CODE)


def test_a_database_that_cannot_be_opened_is_a_store_error(tmp_path: Path) -> None:
    with pytest.raises(StoreError, match="could not be opened"):
        load_into(tmp_path, RawStore(tmp_path / "raw"), "ours", CODE)


def test_a_connect_that_fails_lets_go_of_the_file(tmp_path: Path) -> None:
    """While the error is still in hand, another process can open the file: the
    connection that could not set the schema up was closed, not left holding it."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("DROP VIEW positions")
    con.execute("CREATE TABLE positions (actor_id INTEGER)")
    con.close()

    with pytest.raises(StoreError, match="could not be opened") as refused:
        load_into(database, RawStore(tmp_path / "raw"), "ours", CODE)
    probe = subprocess.run(
        [sys.executable, "-c", LOCK_PROBE, str(database)],
        capture_output=True, timeout=120, check=False,
    )

    assert probe.returncode == 0
    assert "positions" in str(refused.value)


def test_a_setup_cut_short_leaves_nothing_of_it_in_the_database(tmp_path: Path) -> None:
    """The tables and their version are written together or not at all: a database made in
    part would say it is at this version while lacking what the setup had not reached."""
    database = tmp_path / "lab.duckdb"
    con = duckdb.connect(str(database))
    con.execute("CREATE TABLE positions (actor_id INTEGER)")
    con.close()

    with pytest.raises(duckdb.Error, match="positions"):
        connect(database)

    con = duckdb.connect(str(database))
    try:
        left = con.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
        ).fetchall()
    finally:
        con.close()
    assert left == [("positions",)]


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


def test_our_hits_keep_their_target_s_copy_and_the_support_they_carry(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT seq, ts, source_id, source_instance, target_id, target_instance, ability_id, "
        "amount, absorbed, overkill, mitigated, unmitigated_amount, hit_type, tick, is_aoe, "
        "support_id, subtracts FROM damage_done ORDER BY seq",
    )

    # Fight 22 starts at 1 000; the fixture places its hits from there.
    assert rows == [
        (0, 3_500, 11, 0, 701, 2, 900, 1_000, 200, None, None, None, 1, None, False, None,
         None),
        (1, 2_800, 13, 1, 701, 0, 901, 400, None, None, None, None, 1, None, False, None,
         None),
        (2, 3_000, 12, 0, 702, 0, 902, 5_000, None, 0, 1_000, 6_000, 2, True, True, None,
         None),
        (3, 3_050, 11, 0, 702, 0, 900, 2_000, None, None, None, None, 1, None, False, None,
         None),
        (4, 3_100, 12, 0, 702, 0, 903, 300, None, None, None, None, 1, None, False, 11, True),
        (5, 3_200, 11, 0, 12, 0, 900, 50, None, None, None, None, 1, None, False, None, None),
        (6, 251_000, 11, 0, 701, 3, 900, 700, None, None, None, None, 1, None, False, None,
         None),
    ]


def test_an_enemy_death_keeps_which_copy_died_and_who_killed_it(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT fight_id, ts, source_id, target_id, target_instance, killer_id, "
        "killing_ability_id, ability_id FROM enemy_deaths",
    )

    assert rows == [(22, 3_800, -1, 701, 2, 11, 900, 0)]


def test_the_report_s_actors_are_kept_typed_with_each_pet_s_owner(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT actor_id, game_id, name, actor_type, sub_type, pet_owner FROM actors "
        "ORDER BY actor_id",
    )

    assert rows == [
        (-1, 0, "Environment", "NPC", "NPC", None),
        (11, None, "Emberkin", "Player", "Mage", None),
        (12, None, "Stonewake", "Player", "Warrior", None),
        (13, 900_013, "Imp", "Pet", "Pet", 11),
        (701, 900_001, "Blightscale Rawling", "NPC", "NPC", None),
        (702, 257_758, "Ula'tek", "NPC", "Boss", None),
    ]


def test_each_pull_carries_the_report_s_actors(tmp_path: Path) -> None:
    """Copied onto every pull, so that a pull's rows are deleted and replaced together."""
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        load_report(con, store, "ours", CODE)
        counts = con.execute(
            "SELECT fight_id, count(*) FROM actors GROUP BY fight_id ORDER BY fight_id"
        ).fetchall()
    finally:
        con.close()

    assert counts == [(22, 6), (30, 6)]


def loaded_reference(
    tmp_path: Path, sql: str, api: LabApi | None = None
) -> list[tuple[object, ...]]:
    """The fixture's kill, fight 22, provisioned and loaded as another guild's."""
    store = RawStore(tmp_path / "raw")
    provision_report(
        (api or LabApi()).client(), store, CODE, fight_ids=(22,), side="others",
        sleep=lambda _: None,
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        summary = load_report(con, store, "others", CODE)
        assert summary.loaded == (22,), summary.incomplete
        return con.execute(sql).fetchall()
    finally:
        con.close()


def test_a_reference_kill_loads_without_healing_or_auras(tmp_path: Path) -> None:
    """Neither is fetched for a reference (design `2026-12-21-lab-references-design.md`
    section 5.2), so neither is missing: the pull loads whole, its own streams in place."""
    rows = loaded_reference(
        tmp_path,
        "SELECT (SELECT count(*) FROM healing), (SELECT count(*) FROM auras), "
        "(SELECT count(*) FROM casts), (SELECT count(*) FROM damage_done), "
        "(SELECT count(*) FROM players)",
    )

    assert rows == [(0, 0, 1, 7, 2)]


def test_a_reference_kill_keeps_no_partition_since_it_reads_no_report_rankings(
    tmp_path: Path,
) -> None:
    """Without the report's rankings the core falls back to data/season.toml, as on a wipe,
    and the lab stores no partition from it. The partition a reference is compared on is the
    board's (design section 5.3)."""
    rows = loaded_reference(
        tmp_path, "SELECT fight_id, side, kill, wcl_partition, partition_source FROM fights"
    )

    assert rows == [(22, "others", True, None, "data/season.toml")]


def drawn(
    store: RawStore,
    when: datetime,
    rows: list[dict[str, Any]],
    partition: int = 2,
    bracket: int = 6,
) -> None:
    """One draw of the fixture boss's board: one page of `bracket` holding `rows`."""
    variables = {
        "encounterId": 3421, "difficulty": 4, "partition": partition, "bracket": bracket,
        "page": 1,
    }
    page = board_page(rows, more=False)
    fetched_at = when.isoformat(timespec="seconds")
    store.save_draw(
        3421, 4, when, f"bracket-{bracket}",
        [RawEntry(KILL_BOARD_QUERY, variables, page, fetched_at)],
    )


def zoned(store: RawStore, when: datetime, names: dict[int, str]) -> None:
    """One draw's zone of the fixture boss, naming each partition of `names` by its id."""
    payload = zone_payload()
    payload["worldData"]["encounter"]["zone"]["partitions"] = [
        {"id": partition, "name": name, "default": partition == max(names)}
        for partition, name in names.items()
    ]
    fetched_at = when.isoformat(timespec="seconds")
    store.save_draw(
        3421, 4, when, "EncounterZone",
        [RawEntry(ENCOUNTER_ZONE_QUERY, {"encounterId": 3421}, payload, fetched_at)],
    )


EARLIER = datetime(2026, 12, 14, 10, 0, tzinfo=UTC)
LATER = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)


def test_a_reference_kill_keeps_the_facts_of_the_earliest_draw_naming_it(
    tmp_path: Path,
) -> None:
    """Rebuilt by every load, one row however many draws name the kill (design
    `2026-12-21-lab-references-design.md` section 5.3)."""
    store = RawStore(tmp_path / "raw")
    drawn(store, LATER, [board_row("refkillA", 1, 701.4, 1_000, duration=300_000)], 3)
    drawn(store, EARLIER, [board_row("refkillA", 1, 701.0, 1_000)])
    provision_report(
        LabApi().client(), store, "refkillA", fight_ids=(22,), side="others",
        sleep=lambda _: None,
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "others", "refkillA")
        load_report(con, store, "others", "refkillA")
        kills = con.execute("SELECT * FROM reference_kills").fetchall()
        pulls = con.execute(
            "SELECT report_code, fight_id, size, wcl_partition, kill_start_ms, duration_ms, "
            "item_level, board_item_level FROM reference_pulls"
        ).fetchall()
    finally:
        con.close()

    assert kills == [
        ("refkillA", 22, 3421, 4, 2, 6, 1, 701.0, 374_000, 2, 1_000,
         "2026-12-14T10:00:00+00:00"),
    ]
    assert pulls == [("refkillA", 22, 20, 2, 1_000, 374_000, 701.0, 701.0)]


def test_a_pull_of_ours_keeps_no_reference_row_even_where_a_board_names_it(
    tmp_path: Path,
) -> None:
    store = provisioned(tmp_path / "raw")
    drawn(store, EARLIER, [board_row(CODE, 1, 701.0, 1_000)])
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        rows = con.execute(
            "SELECT (SELECT count(*) FROM fights), (SELECT count(*) FROM reference_kills)"
        ).fetchall()
    finally:
        con.close()

    assert rows == [(1, 0)]


def test_a_kill_of_another_guild_no_draw_names_is_no_reference(tmp_path: Path) -> None:
    rows = loaded_reference(
        tmp_path,
        "SELECT (SELECT count(*) FROM fights), (SELECT count(*) FROM reference_kills), "
        "(SELECT count(*) FROM reference_pulls)",
    )

    assert rows == [(1, 0, 0)]


def test_a_load_rebuilds_each_guild_s_oldest_board_kill_and_each_partition_s_name(
    tmp_path: Path,
) -> None:
    """Rebuilt whole from every draw by each load of another guild's report (design
    `2026-12-21-lab-references-later-kills-design.md` section 5): a draw saved between two
    loads counts at the second, and no row is kept twice. Guild 1's oldest kill moves to the
    later draw's bracket 5; guild 2's, at size 25, stands apart; and the later zone's name for
    partition 2 replaces the earlier one."""
    store = RawStore(tmp_path / "raw")
    drawn(store, EARLIER, [
        board_row("refkillA", 1, 701.0, 2_000), board_row("refkillB", 2, 701.0, 1_500, size=25),
    ])
    zoned(store, EARLIER, {1: "12.1", 2: "12.1.5 early"})
    provision_report(
        LabApi().client(), store, "refkillA", fight_ids=(22,), side="others",
        sleep=lambda _: None,
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "others", "refkillA")
        drawn(store, LATER, [board_row("refkillC", 1, 699.0, 1_000)], bracket=5)
        zoned(store, LATER, {1: "12.1", 2: "12.1.5"})
        load_report(con, store, "others", "refkillA")
        firsts = con.execute(
            "SELECT * FROM guild_first_kills ORDER BY guild_id"
        ).fetchall()
        names = con.execute("SELECT * FROM partitions ORDER BY wcl_partition").fetchall()
    finally:
        con.close()

    assert firsts == [(3421, 4, 2, 20, 1, 1_000), (3421, 4, 2, 25, 2, 1_500)]
    assert names == [(3421, 1, "12.1"), (3421, 2, "12.1.5")]


def test_a_load_of_another_guild_s_report_stops_on_a_malformed_board_page_by_its_file(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path / "raw")
    drawn(store, EARLIER, [{**board_row("refkillB", 2, 701.0, 1_000), "startTime": None}])
    provision_report(
        LabApi().client(), store, "refkillA", fight_ids=(22,), side="others",
        sleep=lambda _: None,
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        with pytest.raises(DamagedRawFile, match="kill board page") as refused:
            load_report(con, store, "others", "refkillA")
    finally:
        con.close()

    [kept] = (tmp_path / "raw" / "others" / "boards").rglob("bracket-6.json")
    assert str(kept) in str(refused.value)
    assert "`startTime`" in str(refused.value)


def test_a_load_of_our_own_report_leaves_the_board_tables_as_they_were(
    tmp_path: Path,
) -> None:
    """The board tables are rebuilt from the draws by a load of another guild's report only:
    a load of ours holds no draw, and would empty `guild_first_kills` if it rebuilt them."""
    store = RawStore(tmp_path / "raw")
    drawn(store, EARLIER, [board_row("refkillA", 1, 701.0, 2_000)])
    zoned(store, EARLIER, {1: "12.1", 2: "12.1.5"})
    provision_report(
        LabApi().client(), store, "refkillA", fight_ids=(22,), side="others",
        sleep=lambda _: None,
    )
    provision_report(
        LabApi().client(), store, CODE, fight_ids=(22,), sleep=lambda _: None
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "others", "refkillA")
        firsts = con.execute("SELECT * FROM guild_first_kills ORDER BY guild_id").fetchall()
        names = con.execute("SELECT * FROM partitions ORDER BY wcl_partition").fetchall()
        load_report(con, store, "ours", CODE)
        firsts_after = con.execute(
            "SELECT * FROM guild_first_kills ORDER BY guild_id"
        ).fetchall()
        names_after = con.execute("SELECT * FROM partitions ORDER BY wcl_partition").fetchall()
    finally:
        con.close()

    assert firsts == [(3421, 4, 2, 20, 1, 2_000)]
    assert firsts_after == firsts
    assert names == [(3421, 1, "12.1"), (3421, 2, "12.1.5")]
    assert names_after == names


def test_a_load_waits_for_a_reader_to_let_go_of_the_database(tmp_path: Path) -> None:
    database = tmp_path / "lab.duckdb"
    raw = provisioned(tmp_path / "raw")
    connect(database).close()

    with held(database, "reading", 1.5):
        summary = load_into(database, raw, "ours", CODE)

    assert summary.loaded == (22,)


def test_a_load_stops_waiting_and_says_the_database_is_held(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database = tmp_path / "lab.duckdb"
    raw = provisioned(tmp_path / "raw")
    connect(database).close()
    monkeypatch.setattr("wowperf.storage.opening.WAIT_SECONDS", 0.3)

    with held(database, "reading", 60), pytest.raises(DatabaseUnavailable) as refused:
        load_into(database, raw, "ours", CODE)

    assert any(said in str(refused.value) for said in HELD_ELSEWHERE)


def test_a_file_that_is_no_database_is_not_waited_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database = tmp_path / "lab.duckdb"
    database.write_text("not a database", encoding="utf-8")
    monkeypatch.setattr(
        "wowperf.storage.opening.time.sleep", lambda _: pytest.fail("waited on a file no one holds")
    )

    with pytest.raises(DatabaseUnavailable, match="could not be opened"):
        open_reading(database)


def test_a_reader_waits_for_a_load_to_finish(tmp_path: Path) -> None:
    database = tmp_path / "lab.duckdb"
    connect(database).close()

    with held(database, "writing", 1.5):
        con = open_reading(database)

    try:
        assert con.execute("SELECT count(*) FROM fights").fetchone() == (0,)
    finally:
        con.close()


def test_a_database_opened_to_read_takes_no_change(tmp_path: Path) -> None:
    database = tmp_path / "lab.duckdb"
    connect(database).close()
    before = database.read_bytes()

    con = open_reading(database)
    try:
        with pytest.raises(duckdb.Error, match="read-only"):
            con.execute("CREATE TABLE mine (a INTEGER)")
    finally:
        con.close()

    assert database.read_bytes() == before


def test_a_question_neither_reaches_the_network_nor_installs_an_extension(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DuckDB's defaults fetch the extension an address needs, then the address. Here it could
    fetch neither: it installs from an empty folder of this disk, into another, and the address
    is a port of this machine that nothing listens on."""
    database = tmp_path / "lab.duckdb"
    connect(database).close()
    repository, installed = tmp_path / "repository", tmp_path / "installed"
    repository.mkdir()
    installed.mkdir()
    opened = duckdb.connect

    def without_network(path: str, *, read_only: bool, config: Any = None) -> Connection:
        kept_here = {
            "custom_extension_repository": repository.as_posix(),
            "extension_directory": installed.as_posix(),
        }
        return opened(path, read_only=read_only, config={**(config or {}), **kept_here})

    monkeypatch.setattr("wowperf.storage.opening.duckdb.connect", without_network)

    con = open_reading(database)
    try:
        with pytest.raises(duckdb.Error) as refused:
            con.execute("SELECT * FROM 'https://127.0.0.1:1/rows.csv'")
        settings = con.execute(
            "SELECT current_setting('autoinstall_known_extensions'), "
            "current_setting('autoload_known_extensions')"
        ).fetchone()
    finally:
        con.close()

    assert "requires the extension httpfs to be loaded" in str(refused.value)
    assert settings == (False, False)
    assert list(installed.iterdir()) == []


def test_reading_refuses_a_database_of_another_schema_and_lets_go_of_it(tmp_path: Path) -> None:
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("UPDATE lab_schema SET version = 9")
    con.close()

    # Bound so that its traceback keeps alive the frame holding the connection: one left open
    # would otherwise be closed by garbage collection before the next line.
    with pytest.raises(SchemaOutdated, match="holds schema version 9") as refused:
        open_reading(database)

    duckdb.connect(str(database)).close()
    assert refused.value.__traceback__ is not None


def test_reading_where_there_is_no_database_makes_none(tmp_path: Path) -> None:
    with pytest.raises(DatabaseUnavailable, match="There is no lab database"):
        open_reading(tmp_path / "lab.duckdb")

    assert not (tmp_path / "lab.duckdb").exists()


def test_reading_refuses_a_database_the_lab_did_not_make(tmp_path: Path) -> None:
    duckdb.connect(str(tmp_path / "lab.duckdb")).close()

    with pytest.raises(DatabaseUnavailable, match="not one the lab made"):
        open_reading(tmp_path / "lab.duckdb")


def test_reading_refuses_a_database_whose_schema_cannot_be_read_and_lets_go_of_it(
    tmp_path: Path,
) -> None:
    database = tmp_path / "lab.duckdb"
    con = duckdb.connect(str(database))
    con.execute("CREATE TABLE lab_schema (other INTEGER)")
    con.close()

    # Bound so that its traceback keeps alive the frame holding the connection: one left open
    # would otherwise be closed by garbage collection before the next line.
    with pytest.raises(DatabaseUnavailable, match="could not be read") as refused:
        open_reading(database)

    duckdb.connect(str(database)).close()
    assert isinstance(refused.value.__cause__, duckdb.Error)

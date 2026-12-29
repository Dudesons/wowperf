# ABOUTME: Behaviour tests for a pull's bands in the lab database: buffs, and debuffs on enemies.
# ABOUTME: A pull whose streams the raw store lacks loads whole, with no band, and is named.

import gzip
import json
from pathlib import Path
from typing import Any

import pytest

from tests.lab.fixture import CODE, LabApi, provisioned
from wowperf.lab.bands import UPKEEP_VERSION
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import (
    CHEAT_DEATH_TABLES,
    SCHEMA_VERSION,
    UPKEEP_TABLES,
    LoadSummary,
    connect,
    load_into,
    pull_tables,
)

UPKEEP_FILES = ("EnemyDebuffs.json.gz", "PlayerBuffs.json.gz")

START, END = 1_000, 375_000
"""Fight 22's window. The fixture places a pull's buffs and debuffs from its start."""


def ask(database: Path, sql: str) -> list[tuple[object, ...]]:
    con = connect(database)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def rows_of(database: Path, fight_id: int, tables: tuple[str, ...]) -> dict[str, list[str]]:
    """Every row one pull has in these tables, whatever order the tables keep them in."""
    con = connect(database)
    try:
        return {
            table: sorted(
                repr(row) for row in con.execute(
                    f"SELECT * FROM {table} WHERE fight_id = ?", [fight_id]
                ).fetchall()
            )
            for table in tables
        }
    finally:
        con.close()


def load(tmp_path: Path, store: RawStore, side: Any = "ours") -> LoadSummary:
    return load_into(tmp_path / "lab.duckdb", store, side, CODE)


def test_the_three_tables_belong_to_a_pull() -> None:
    """Deleted and replaced with their pull, and purged with another guild's: a table left out
    would keep a reloaded pull's bands twice, and a purged kill's for good."""
    assert UPKEEP_TABLES == ("enemy_debuff_bands", "buff_bands", "upkeep_pulls")
    assert set(UPKEEP_TABLES) <= set(pull_tables())


def test_a_pull_s_debuffs_on_enemies_are_kept_as_bands_by_owner_and_enemy(
    tmp_path: Path,
) -> None:
    load(tmp_path, provisioned(tmp_path / "raw"))

    assert ask(
        tmp_path / "lab.duckdb",
        "SELECT report_code, fight_id, owner_id, ability_id, target_game_id, target_instance, "
        "start_ms, end_ms FROM enemy_debuff_bands ORDER BY ability_id",
    ) == [
        (CODE, 22, 11, 980, 900_001, 2, START + 2_000, START + 2_800),
        # The pet's, written as its owner's, and closed at the pull's end.
        (CODE, 22, 11, 981, 257_758, 0, START + 2_200, END),
    ]


def test_a_pull_s_buffs_are_kept_as_bands_by_giver_and_holder(tmp_path: Path) -> None:
    load(tmp_path, provisioned(tmp_path / "raw"))

    assert ask(
        tmp_path / "lab.duckdb",
        "SELECT report_code, fight_id, source_id, target_id, ability_id, start_ms, end_ms "
        "FROM buff_bands ORDER BY ability_id",
    ) == [
        # The pet's own, the pet kept as its giver.
        (CODE, 22, 13, 13, 901, START + 2_500, END),
        # On before the pull, so from its start.
        (CODE, 22, 11, 11, 1459, START, END),
        (CODE, 22, 12, 12, 6673, START, START + 1_500),
        # Given by the second player to the first.
        (CODE, 22, 12, 11, 10060, START + 2_000, START + 17_000),
    ]


def test_a_pull_read_has_one_row_of_tallies_each_under_its_own_name(tmp_path: Path) -> None:
    """The fixture's six counts are 1, 1, 1, 2, 1, 2: the two streams' are told apart by the
    buffs' two twos, and each stream's own by reading them beside `fixture.py`."""
    load(tmp_path, provisioned(tmp_path / "raw"))

    assert ask(
        tmp_path / "lab.duckdb",
        "SELECT report_code, fight_id, version, debuff_orphans, debuff_closed_at_end, "
        "debuff_unresolved, buff_from_before, buff_orphans, buff_closed_at_end FROM upkeep_pulls",
    ) == [(CODE, 22, UPKEEP_VERSION, 1, 1, 1, 2, 1, 2)]


def test_the_tallies_are_not_read_one_for_another(tmp_path: Path) -> None:
    """A pull whose every count differs: three debuffs left on, two rows on a player, and no
    orphan; three buffs carried in, two removed twice, one left on."""
    debuffs = [
        {"type": "applydebuff", "sourceID": 11, "targetID": 701, "abilityGameID": ability,
         "timestamp": 2_000}
        for ability in (980, 981, 982)
    ] + [
        {"type": kind, "sourceID": 12, "targetID": 11, "abilityGameID": 983, "timestamp": 2_500}
        for kind in ("applydebuff", "removedebuff")
    ]
    buffs = [
        {"type": "removebuff", "sourceID": 11, "targetID": 11, "abilityGameID": ability,
         "timestamp": at_ms}
        for ability, at_ms in ((1, 2_000), (2, 2_000), (1, 2_100), (2, 2_100))
    ] + [
        {"type": "refreshbuff", "sourceID": 12, "targetID": 12, "abilityGameID": 3,
         "timestamp": 2_200},
    ]
    api = LabApi(enemy_debuffs=debuffs, buffs=buffs)

    load(tmp_path, provisioned(tmp_path / "raw", api=api))

    assert ask(
        tmp_path / "lab.duckdb",
        "SELECT debuff_orphans, debuff_closed_at_end, debuff_unresolved, buff_from_before, "
        "buff_orphans, buff_closed_at_end FROM upkeep_pulls",
    ) == [(0, 3, 2, 3, 2, 1)]


@pytest.mark.parametrize(
    "lost",
    [UPKEEP_FILES[:1], UPKEEP_FILES[1:], UPKEEP_FILES],
    ids=["no debuffs on enemies", "no buffs", "neither"],
)
def test_a_pull_lacking_either_stream_loads_whole_with_no_band_and_is_named(
    tmp_path: Path, lost: tuple[str, ...]
) -> None:
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
    lost_with_them = (*UPKEEP_TABLES, *CHEAT_DEATH_TABLES)
    others = tuple(table for table in pull_tables() if table not in lost_with_them)
    load(tmp_path, store)
    whole = rows_of(tmp_path / "lab.duckdb", 30, others)
    assert all(rows_of(tmp_path / "lab.duckdb", 30, UPKEEP_TABLES).values())
    for name in lost:
        (tmp_path / "raw" / "ours" / CODE / "30" / name).unlink()

    summary = load(tmp_path, store)

    assert summary == LoadSummary(
        loaded=(22, 30), incomplete=(), without_upkeep=(30,), without_cheat_deaths=(30,)
    )
    database = tmp_path / "lab.duckdb"
    # The bands of the first load are gone with the streams: none is left to be read as held.
    assert rows_of(database, 30, UPKEEP_TABLES) == {table: [] for table in UPKEEP_TABLES}
    assert all(rows_of(database, 22, UPKEEP_TABLES).values())
    assert rows_of(database, 30, others) == whole
    assert any(whole["damage_done"]) and any(whole["fights"])


@pytest.mark.parametrize("name", UPKEEP_FILES, ids=["the debuffs on enemies", "the buffs"])
def test_a_malformed_page_of_either_stream_leaves_the_pull_out_by_its_file(
    tmp_path: Path, name: str
) -> None:
    """Only an answer never fetched lets a pull load without its bands: one on disk that
    cannot be read is named, with the file to delete."""
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
    malformed = tmp_path / "raw" / "ours" / CODE / "30" / name
    document = json.loads(gzip.decompress(malformed.read_bytes()))
    for response in document["responses"]:
        response["payload"] = {"reportData": {"report": {"events": None}}}
    malformed.write_bytes(gzip.compress(json.dumps(document).encode("utf-8")))

    summary = load(tmp_path, store)

    assert summary.loaded == (22,)
    [(fight_id, reason)] = summary.incomplete
    assert fight_id == 30 and str(malformed) in reason
    assert summary.malformed == (reason,)
    assert summary.without_upkeep == ()
    tables = ("fights", *UPKEEP_TABLES)
    assert rows_of(tmp_path / "lab.duckdb", 30, tables) == {table: [] for table in tables}


def test_a_pull_holding_both_streams_is_not_named(tmp_path: Path) -> None:
    summary = load(tmp_path, provisioned(tmp_path / "raw", fight_ids=(22, 30)))

    assert summary.without_upkeep == ()


def test_a_pull_loaded_twice_keeps_its_bands_once(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw")
    load(tmp_path, store)
    once = rows_of(tmp_path / "lab.duckdb", 22, UPKEEP_TABLES)

    load(tmp_path, store)

    assert rows_of(tmp_path / "lab.duckdb", 22, UPKEEP_TABLES) == once
    assert [len(rows) for rows in once.values()] == [2, 4, 1]


def test_a_kill_of_another_guild_has_its_bands_too(tmp_path: Path) -> None:
    store = RawStore(tmp_path / "raw")
    provision_report(
        LabApi().client(), store, CODE, fight_ids=(22,), side="others", sleep=lambda _: None
    )

    summary = load(tmp_path, store, "others")

    assert summary.without_upkeep == ()
    found = rows_of(tmp_path / "lab.duckdb", 22, UPKEEP_TABLES)
    assert [len(rows) for rows in found.values()] == [2, 4, 1]


def test_a_database_made_before_the_three_tables_is_given_them_and_not_refused(
    tmp_path: Path,
) -> None:
    """The three are accurate while empty, so the schema's version does not move: a database
    of this version that lacks them is opened, not refused, and a load fills them."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    for table in UPKEEP_TABLES:
        con.execute(f"DROP TABLE {table}")
    con.close()

    load(tmp_path, provisioned(tmp_path / "raw"))

    assert SCHEMA_VERSION == 11
    assert ask(database, "SELECT count(*) FROM buff_bands") == [(4,)]

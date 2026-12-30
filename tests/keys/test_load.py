# ABOUTME: The base filled from the raw answers: every table read back, and what is left out named.
# ABOUTME: Rebuilt whole or key by key, and as it was when a load fails.

from datetime import date, datetime
from pathlib import Path

import pytest

from tests.keys.fixture import (
    CODE,
    FIRST,
    MAGE,
    SECOND,
    WARRIOR,
    WHEN,
    KeysApi,
    files_under,
    no_wait,
)
from wowperf.keys import load
from wowperf.keys.fetch import fetch_keys
from wowperf.keys.load import LoadSummary, actor_of, forget_keys, load_keys
from wowperf.keys.people import KeyId, Person
from wowperf.keys.tables import KEY_TABLES, SCHEMA_VERSION, open_base, open_question
from wowperf.storage.files import RawFiles
from wowperf.storage.opening import SchemaOutdated, StoreError

ONE, TWO = KeyId(CODE, FIRST), KeyId(CODE, SECOND)
DAY = date(2026, 12, 30)
OURS = Person("eu", "argent-dawn", "Emberkin", "mine", DAY, {47: (ONE, TWO)})
GUEST = Person("eu", "hyjal", "Stonewake", "guest", DAY, {47: (ONE,)})


@pytest.fixture
def files(tmp_path: Path) -> RawFiles:
    """The raw store with both keys, whole."""
    kept = files_under(tmp_path)
    fetched = fetch_keys(
        KeysApi().client(), kept, [ONE, TWO], sleep=no_wait, now=lambda: WHEN
    )
    assert fetched.here == (ONE, TWO)
    return kept


@pytest.fixture
def base(tmp_path: Path) -> Path:
    return tmp_path / "keys.duckdb"


def ask(base: Path, sql: str) -> list[tuple[object, ...]]:
    con = open_question(base)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def test_every_table_is_filled_from_the_raw_answers(files: RawFiles, base: Path) -> None:
    summary = load_keys(base, files, [OURS, GUEST])

    assert summary == LoadSummary((ONE, TWO), (), ())
    one = f"report_code = '{CODE}' AND fight_id = {FIRST}"
    found = {
        table: ask(base, f"SELECT {columns} FROM {table} WHERE {one} ORDER BY ALL")
        for table, columns in {
            "keys": "zone_id, encounter_id, dungeon, keystone_level, affixes, started_at, "
            "start_ms, end_ms, keystone_time_ms, chests, forces_reached, forces_required",
            "packs": "pack, name, encounter_id, is_boss, killed, start_ms, end_ms, x, y, "
            "enemy_game_ids",
            "players": "actor_id, name, server, class_name, spec, role, item_level, talents, "
            "crit, haste, mastery, versatility",
            "casts": "seq, ts, pack, actor_id, ability_id, ability_name, target_id",
            "damage_taken": "seq, ts, pack, actor_id, source_id, ability_id, ability_name, "
            "amount, health_damage, absorbed, mitigated, buff_ids",
            "deaths": "seq, ts, pack, actor_id, killing_ability_id, killing_ability",
            "resurrections": "seq, ts, actor_id, caster_id, ability_id",
            "healing": "ts, actor_id, source_id, ability_id, amount, absorbed",
            "enemy_casts": "seq, ts, pack, source_id, ability_id, is_start",
            "enemy_deaths": "seq, ts, pack, actor_id, game_id, forces",
            "interrupts": "seq, ts, pack, actor_id, interrupted_ability_id, target_id, "
            "target_instance",
            "buff_bands": "actor_id, ability_id, ability_name, start_ms, end_ms",
            "debuff_bands": "actor_id, ability_id, ability_name, target_game_id, start_ms, "
            "end_ms",
            "damage_by_ability": "actor_id, player_name, ability_id, ability_name, amount",
            "missing_streams": "stream",
        }.items()
    }
    assert found == {
        "keys": [(47, 12660, "Den of Nalorakk", 16, ["Tyrannical", "Fortified"],
                  datetime(2023, 11, 14, 22, 13, 20), 0, 1_920_000, 1_909_000, 1, 744, 729)],
        "packs": [(0, "Trash", 0, False, True, 1_000, 5_000, 10, 20, [241874]),
                  (1, "Boss", 99001, True, True, 9_000, 20_000, 30, 40, [244889])],
        "players": [
            (MAGE, "Emberkin", "ArgentDawn", "Mage", "Arcane", "damage", 318, "C4DAAAAA",
             904, 1_200, 0, 0),
            (WARRIOR, "Stonewake", "Hyjal", "Warrior", "Protection", "tank", 321, None,
             None, None, None, None),
        ],
        "casts": [(0, 2_000, 0, MAGE, 100, "Arcane Blast", 699),
                  (1, 2_500, 0, WARRIOR, 101, "Unknown ability 101", None)],
        "damage_taken": [(0, 4_000, 0, MAGE, 699, 500, "Shadow Crash", 1_000, 700, 100, 200,
                          [774, 100])],
        "deaths": [(0, 4_800, 0, MAGE, 500, "Shadow Crash")],
        "resurrections": [(0, 9_000, MAGE, WARRIOR, 61999)],
        "healing": [(4_500, MAGE, WARRIOR, 774, 300, False)],
        "enemy_casts": [(0, 3_000, 0, 699, 200, True)],
        "enemy_deaths": [(0, 15_000, 1, 702, 244889, 35)],
        "interrupts": [(0, 3_500, 0, WARRIOR, 200, 699, 1)],
        "buff_bands": [(MAGE, 774, "Rejuvenation", 1_000, 4_000),
                       (WARRIOR, 774, "Rejuvenation", 1_000, 4_000)],
        "debuff_bands": [(WARRIOR, 55078, "Rend", 244889, 10_000, 15_000)],
        "damage_by_ability": [(MAGE, "Emberkin", 1, "Melee", 10),
                              (MAGE, "Emberkin", 100, "Arcane Blast", 900),
                              (WARRIOR, "Stonewake", 1, "Melee", 50)],
        "missing_streams": [],
    }
    assert set(found) | {"findings"} == set(KEY_TABLES)


def test_the_findings_are_the_core_s_each_with_its_badge(files: RawFiles, base: Path) -> None:
    load_keys(base, files, [OURS])

    badges = ask(base, "SELECT DISTINCT confidence FROM findings ORDER BY 1")
    assert badges and {one for (one,) in badges} <= {"measured", "derived", "inferred"}
    assert ask(base, "SELECT count(DISTINCT fight_id) FROM findings") == [(2,)]


def test_the_view_reads_each_character_s_keys_with_who_they_were(
    files: RawFiles, base: Path
) -> None:
    load_keys(base, files, [OURS, GUEST])

    assert ask(
        base,
        "SELECT character, kind, fight_id, keystone_level, spec, own_deaths, party_deaths "
        "FROM runs ORDER BY character, fight_id",
    ) == [
        ("Emberkin", "mine", FIRST, 16, "Arcane", 1, 1),
        ("Emberkin", "mine", SECOND, 15, "Arcane", 1, 1),
        ("Stonewake", "guest", FIRST, 16, "Protection", 0, 1),
    ]


def test_a_key_loaded_twice_has_its_rows_once(files: RawFiles, base: Path) -> None:
    load_keys(base, files, [OURS])
    before = {table: ask(base, f"SELECT * FROM {table} ORDER BY ALL") for table in KEY_TABLES}

    load_keys(base, files, [OURS], [TWO])

    assert before == {
        table: ask(base, f"SELECT * FROM {table} ORDER BY ALL") for table in KEY_TABLES
    }


def test_a_key_lacking_a_stream_it_can_do_without_is_loaded_and_named(
    files: RawFiles, base: Path
) -> None:
    (files.directory(CODE, FIRST) / "DamageByAbility.json.gz").unlink()

    summary = load_keys(base, files, [OURS])

    assert summary == LoadSummary((ONE, TWO), (), ((ONE, ("DamageByAbility",)),))
    assert ask(base, "SELECT fight_id, stream FROM missing_streams") == [
        (FIRST, "DamageByAbility")
    ]


@pytest.mark.parametrize("damage", ["missing", "broken"])
def test_a_key_that_cannot_be_read_is_named_and_its_old_rows_go(
    files: RawFiles, base: Path, damage: str
) -> None:
    load_keys(base, files, [OURS])
    stream = files.directory(CODE, FIRST) / "Casts.json.gz"
    if damage == "missing":
        stream.unlink()
    else:
        stream.write_bytes(b"not gzip")

    summary = load_keys(base, files, [OURS])

    assert summary.loaded == (TWO,)
    assert [key for key, _ in summary.left_out] == [ONE]
    assert "Casts" in summary.left_out[0][1]
    assert ask(base, "SELECT DISTINCT fight_id FROM casts") == [(SECOND,)]


def test_a_whole_load_forgets_a_key_no_longer_in_the_raw_store(
    files: RawFiles, base: Path
) -> None:
    load_keys(base, files, [OURS])
    files.remove_fight(CODE, FIRST)

    load_keys(base, files, [OURS])

    assert ask(base, "SELECT fight_id FROM keys") == [(SECOND,)]


def test_a_load_that_fails_leaves_the_base_as_it_was(
    files: RawFiles, base: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    load_keys(base, files, [OURS])

    def refuse(*_: object) -> None:
        raise RuntimeError("stopped")

    monkeypatch.setattr(load, "_put_people", refuse)
    with pytest.raises(RuntimeError, match="stopped"):
        load_keys(base, files, [])

    assert ask(base, "SELECT count(*) FROM keys") == [(2,)]
    assert ask(base, "SELECT name FROM people") == [("Emberkin",)]


def test_a_base_of_another_version_is_refused_with_how_to_rebuild_it(
    files: RawFiles, base: Path
) -> None:
    load_keys(base, files, [OURS])
    con = open_base(base)
    con.execute("UPDATE keys_schema SET version = ?", [SCHEMA_VERSION + 1])
    con.close()

    for opened in (lambda: load_keys(base, files, [OURS]), lambda: open_question(base)):
        with pytest.raises(SchemaOutdated, match="wowperf keys load"):
            opened()


def test_no_base_is_said_with_the_command_that_makes_one(base: Path) -> None:
    with pytest.raises(StoreError, match="wowperf keys add"):
        open_question(base)


def test_keys_are_forgotten_and_the_others_stay(files: RawFiles, base: Path) -> None:
    load_keys(base, files, [OURS, GUEST])

    forget_keys(base, [OURS._replace(keys={47: (TWO,)})], [ONE])

    assert ask(base, "SELECT name, fight_id FROM people_keys") == [("Emberkin", SECOND)]
    for table in ("keys", "casts", "findings"):
        assert ask(base, f"SELECT DISTINCT fight_id FROM {table}") == [(SECOND,)]


def member(actor: int, name: str, server: str | None) -> dict[str, object]:
    return {"actor_id": actor, "name": name, "server": server}


@pytest.mark.parametrize(
    ("players", "actor"),
    [
        ([member(1, "EMBERKIN", "Hyjal"), member(2, "Stonewake", None)], 1),
        ([member(1, "Emberkin", "Hyjal"), member(2, "Emberkin", "ArgentDawn")], 2),
        ([member(1, "Emberkin", "Hyjal"), member(2, "Emberkin", None)], None),
        ([member(2, "Stonewake", None)], None),
        ([], None),
    ],
    ids=["one of the name", "two, told by realm", "two, no realm", "renamed", "nobody"],
)
def test_who_a_character_is_in_a_party(
    players: list[dict[str, object]], actor: int | None
) -> None:
    assert actor_of(OURS, players) == actor

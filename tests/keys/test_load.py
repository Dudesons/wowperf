# ABOUTME: The base filled from the raw answers: every table read back, and what is left out named.
# ABOUTME: Rebuilt whole or key by key, and as it was when a load fails.

import copy
import gzip
import json
import os
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pytest

from tests.keys.fixture import (
    CODE,
    FIRST,
    MAGE,
    SECOND,
    WARRIOR,
    WHEN,
    KeysApi,
    a_sample,
    files_under,
    no_wait,
)
from wowperf.adapters.cache.disk import DiskCache
from wowperf.adapters.wcl.repository import WclRunRepository
from wowperf.cli import analyse_run
from wowperf.keys import load
from wowperf.keys.fetch import fetch_keys
from wowperf.keys.load import (
    LoadSummary,
    actor_of,
    classes_played,
    forget_keys,
    keys_to_load,
    load_keys,
)
from wowperf.keys.people import KeyId, Person
from wowperf.keys.raw import COMPLETED_BY
from wowperf.keys.tables import KEY_TABLES, SCHEMA_VERSION, open_base, open_question
from wowperf.storage.database import records
from wowperf.storage.files import RawFiles
from wowperf.storage.findings import finding_rows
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


def acting_again(data: dict[str, Any]) -> None:
    """The Mage acts on the enemy two seconds after their death."""
    data["report"]["events"]["data"].append(
        {"type": "cast", "sourceID": MAGE, "abilityGameID": 100, "timestamp": 6_800,
         "targetID": 699}
    )


def an_unnamed_debuff(data: dict[str, Any]) -> None:
    """A debuff the report's abilities do not name."""
    data["report"]["events"]["data"] += [
        {"type": kind, "abilityGameID": 55079, "sourceID": WARRIOR, "targetID": 702,
         "timestamp": at}
        for kind, at in (("applydebuff", 11_000), ("removedebuff", 12_000))
    ]


def test_every_table_is_filled_from_the_raw_answers(files: RawFiles, base: Path) -> None:
    rewrite(files, FIRST, "Casts", acting_again)
    rewrite(files, FIRST, "EnemyDebuffs", an_unnamed_debuff)

    summary = load_keys(base, files, [OURS, GUEST], ())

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
            "amount, health_damage, absorbed, mitigated, overkill, is_area, is_tick, buff_ids",
            "deaths": "seq, ts, pack, actor_id, killing_ability_id, killing_ability, "
            "seconds_until_next_action",
            "resurrections": "seq, ts, actor_id, caster_id, ability_id",
            "healing": "ts, actor_id, source_id, ability_id, amount, absorbed",
            "enemy_casts": "seq, ts, pack, source_id, source_instance, ability_id, is_start",
            "enemy_deaths": "seq, ts, pack, actor_id, game_id, forces",
            "interrupts": "seq, ts, pack, actor_id, interrupted_ability_id, target_id, "
            "target_instance",
            "buff_bands": "actor_id, ability_id, ability_name, start_ms, end_ms",
            "debuff_bands": "actor_id, ability_id, ability_name, target_game_id, "
            "target_instance, start_ms, end_ms",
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
                  (1, 2_500, 0, WARRIOR, 101, "Unknown ability 101", None),
                  (2, 6_800, None, MAGE, 100, "Arcane Blast", 699)],
        "damage_taken": [(0, 4_000, 0, MAGE, 699, 500, "Shadow Crash", 1_000, 700, 100, 200,
                          50, True, True, [774, 100])],
        "deaths": [(0, 4_800, 0, MAGE, 500, "Shadow Crash", 2.0)],
        "resurrections": [(0, 9_000, MAGE, WARRIOR, 61999)],
        "healing": [(4_500, MAGE, WARRIOR, 774, 300, False)],
        "enemy_casts": [(0, 3_000, 0, 699, 2, 200, True)],
        "enemy_deaths": [(0, 15_000, 1, 702, 244889, 35)],
        "interrupts": [(0, 3_500, 0, WARRIOR, 200, 699, 1)],
        "buff_bands": [(MAGE, 774, "Rejuvenation", 1_000, 4_000),
                       (WARRIOR, 774, "Rejuvenation", 1_000, 4_000)],
        "debuff_bands": [(WARRIOR, 55078, "Rend", 244889, 3, 10_000, 15_000),
                         (WARRIOR, 55079, "Unknown ability 55079", 244889, 0, 11_000, 12_000)],
        "damage_by_ability": [(MAGE, "Emberkin", 1, "Melee", 10),
                              (MAGE, "Emberkin", 100, "Arcane Blast", 900),
                              (WARRIOR, "Stonewake", 1, "Melee", 50)],
        "missing_streams": [],
    }
    assert set(found) | {"findings", "loaded_from"} == set(KEY_TABLES)


class RestorationApi(KeysApi):
    """The fixture's key with Emberkin a Restoration Druid: Ironbark, which they can cast on
    themself, pressed early; Tranquility; a heavy moment; and a death long after all three."""

    def answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        data = copy.deepcopy(super().answer(name, variables))
        if name not in ("Fights", "Casts", "Deaths", "DamageTaken"):
            return data
        report = data["reportData"]["report"]
        if name == "Fights":
            for one in report["fights"]:
                one["friendlySpecs"] = ["Restoration", "Protection"]
            report["masterData"]["actors"][0]["subType"] = "Druid"
            return data
        start = next(
            one["startTime"] for one in self.fights if one["id"] == variables["fightId"]
        )
        rows = report["events"]["data"]
        if name == "Casts":
            rows += [
                {"type": "cast", "sourceID": MAGE, "abilityGameID": ability,
                 "timestamp": start + at, "targetID": MAGE}
                for ability, at in ((102342, 2_600), (740, 2_700))
            ]
        elif name == "Deaths":
            rows[0]["timestamp"] = start + 200_000
        else:
            rows[0]["timestamp"] = start + 19_000
        return data


def test_the_findings_are_those_analyze_gives_for_the_key_each_with_its_badge(
    tmp_path: Path, base: Path
) -> None:
    files = files_under(tmp_path)
    fetch_keys(RestorationApi().client(), files, [ONE], sleep=no_wait, now=lambda: WHEN)
    cache = tmp_path / "cache"
    analysed = analyse_run(
        WclRunRepository(RestorationApi().client(), DiskCache(cache)), cache, CODE, FIRST,
        players=["Emberkin"], no_compare=True,
    )

    load_keys(base, files, [OURS], ())

    con = open_question(base)
    try:
        stored = records(con, "SELECT * FROM findings ORDER BY seq", [])
    finally:
        con.close()
    assert stored == finding_rows(analysed.findings, {"report_code": CODE, "fight_id": FIRST})
    by_id = {row["finding_id"]: row for row in stored}
    assert "Ironbark" in by_id["defensives.unused.emberkin"]["evidence"]
    assert "Tranquility" in by_id["healing.spikes"]["evidence"]
    assert {row["confidence"] for row in stored} <= {"measured", "derived", "inferred"}


def test_a_specialisation_or_item_level_the_log_does_not_give_is_stored_as_nothing(
    tmp_path: Path, base: Path
) -> None:
    class Silent(KeysApi):
        def answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
            data = copy.deepcopy(super().answer(name, variables))
            if name == "Fights":
                for one in data["reportData"]["report"]["fights"]:
                    one["friendlySpecs"] = ["", "Protection"]
                    one["friendlyItemLevels"] = [0, 321]
            return data

    files = files_under(tmp_path)
    fetch_keys(Silent().client(), files, [ONE], sleep=no_wait, now=lambda: WHEN)

    load_keys(base, files, [OURS], ())

    assert ask(base, "SELECT spec, role, item_level FROM players ORDER BY actor_id") == [
        (None, None, None),
        ("Protection", "tank", 321),
    ]
    assert classes_played(base, OURS) == {}


def rewrite(
    files: RawFiles, fight_id: int, stream: str, change: Callable[[dict[str, Any]], None]
) -> None:
    """Change the report of one stream's first answer, as it lies on disk."""
    path = files.directory(CODE, fight_id) / f"{stream}.json.gz"
    document = json.loads(gzip.decompress(path.read_bytes()))
    change(document["responses"][0]["payload"]["reportData"])
    path.write_bytes(gzip.compress(json.dumps(document).encode("utf-8")))


def test_a_death_with_no_killing_ability_names_none(files: RawFiles, base: Path) -> None:
    def unnamed(data: dict[str, Any]) -> None:
        del data["report"]["events"]["data"][0]["killingAbilityGameID"]

    rewrite(files, FIRST, "Deaths", unnamed)

    load_keys(base, files, [OURS], ())

    assert ask(
        base,
        f"SELECT killing_ability_id, killing_ability FROM deaths WHERE fight_id = {FIRST}",
    ) == [(None, None)]


def no_guid(data: dict[str, Any]) -> None:
    del data["report"]["onSelf"]["data"]["auras"][0]["guid"]


def null_event(data: dict[str, Any]) -> None:
    data["report"]["events"]["data"].append(None)


def null_report(data: dict[str, Any]) -> None:
    data["report"] = None


def no_sources(data: dict[str, Any]) -> None:
    del data["report"]["byAbility"]["data"]["entries"][0]["sources"]


def null_killing_ability(data: dict[str, Any]) -> None:
    data["report"]["events"]["data"][0]["killingAbilityGameID"] = None


@pytest.mark.parametrize(
    ("stream", "change", "error"),
    [
        ("AuraTable", no_guid, "KeyError: 'guid'"),
        ("Casts", null_event, "AttributeError: "),
        ("Talents", null_report, "TypeError: "),
        ("DamageByAbility", no_sources, "KeyError: 'sources'"),
        ("Deaths", null_killing_ability, "ValidationError: "),
    ],
)
def test_a_malformed_answer_leaves_out_its_key_alone(
    files: RawFiles, base: Path, stream: str,
    change: Callable[[dict[str, Any]], None], error: str,
) -> None:
    rewrite(files, FIRST, stream, change)

    summary = load_keys(base, files, [OURS], ())

    assert summary.loaded == (TWO,)
    ((key, reason),) = summary.left_out
    assert key == ONE
    assert reason.startswith(error)
    assert f"if the answers in {files.directory(CODE, FIRST)} are at fault" in reason
    assert "move that folder elsewhere" in reason and "delete" not in reason
    assert "put it back if Warcraft Logs no longer gives the report" in reason


def test_the_view_reads_each_character_s_keys_with_who_they_were(
    files: RawFiles, base: Path
) -> None:
    load_keys(base, files, [OURS, GUEST], ())

    assert ask(
        base,
        "SELECT character, kind, fight_id, keystone_level, spec, own_deaths, party_deaths "
        "FROM runs ORDER BY character, fight_id",
    ) == [
        ("Emberkin", "mine", FIRST, 16, "Arcane", 1, 1),
        ("Emberkin", "mine", SECOND, 15, "Arcane", 1, 1),
        ("Stonewake", "guest", FIRST, 16, "Protection", 0, 1),
    ]


def test_a_character_the_party_does_not_hold_has_their_key_and_no_figure_of_their_own(
    files: RawFiles, base: Path
) -> None:
    renamed = Person("eu", "hyjal", "Bríala", "mine", DAY, {47: (ONE,)})

    load_keys(base, files, [renamed], ())

    assert ask(
        base, "SELECT character, actor_id, spec, own_deaths, party_deaths FROM runs"
    ) == [("Bríala", None, None, None, 1)]


def test_a_key_loaded_twice_has_its_rows_once(files: RawFiles, base: Path) -> None:
    load_keys(base, files, [OURS], ())
    before = {table: ask(base, f"SELECT * FROM {table} ORDER BY ALL") for table in KEY_TABLES}

    load_keys(base, files, [OURS], (), [TWO])

    assert before == {
        table: ask(base, f"SELECT * FROM {table} ORDER BY ALL") for table in KEY_TABLES
    }


def test_a_key_lacking_a_stream_it_can_do_without_is_loaded_and_named(
    files: RawFiles, base: Path
) -> None:
    (files.directory(CODE, FIRST) / "DamageByAbility.json.gz").unlink()

    summary = load_keys(base, files, [OURS], ())

    assert summary == LoadSummary((ONE, TWO), (), ((ONE, ("DamageByAbility",)),))
    assert ask(base, "SELECT fight_id, stream FROM missing_streams") == [
        (FIRST, "DamageByAbility")
    ]


@pytest.mark.parametrize("damage", ["missing", "broken"])
def test_a_key_that_cannot_be_read_is_named_and_its_old_rows_go(
    files: RawFiles, base: Path, damage: str
) -> None:
    load_keys(base, files, [OURS], ())
    stream = files.directory(CODE, FIRST) / "Casts.json.gz"
    if damage == "missing":
        stream.unlink()
    else:
        stream.write_bytes(b"not gzip")

    summary = load_keys(base, files, [OURS], ())

    assert summary.loaded == (TWO,)
    assert [key for key, _ in summary.left_out] == [ONE]
    assert "Casts" in summary.left_out[0][1]
    assert "at fault" not in summary.left_out[0][1]
    assert ask(base, "SELECT DISTINCT fight_id FROM casts") == [(SECOND,)]


@pytest.mark.parametrize(
    ("loaded_before", "stream"), [(True, "Casts"), (False, "Casts"), (True, "DamageByAbility")]
)
def test_a_key_named_that_cannot_be_read_as_it_was_keeps_the_rows_it_had(
    files: RawFiles, base: Path, loaded_before: bool, stream: str
) -> None:
    load_keys(base, files, [OURS], (), [ONE, TWO] if loaded_before else [TWO])
    before = {table: ask(base, f"SELECT * FROM {table} ORDER BY ALL") for table in KEY_TABLES}
    (files.directory(CODE, FIRST) / f"{stream}.json.gz").unlink()

    summary = load_keys(base, files, [OURS], (), [ONE])

    assert summary.loaded == ()
    ((key, why),) = summary.outdated if loaded_before else summary.left_out
    assert key == ONE and stream in why and COMPLETED_BY in why
    assert (summary.left_out if loaded_before else summary.outdated) == ()
    assert before == {
        table: ask(base, f"SELECT * FROM {table} ORDER BY ALL") for table in KEY_TABLES
    }
    # What it was read from is not what is here: the next load tries again.
    assert keys_to_load(base, files, [OURS], (), (), ()) == {ONE}


def same_size(file: Path) -> None:
    """Write a file again, its bytes in another order."""
    file.write_bytes(file.read_bytes()[::-1])


def same_time(file: Path) -> None:
    """Write a file again a byte longer, and give it the time it had."""
    was = file.stat()
    file.write_bytes(file.read_bytes() + b"0")
    os.utime(file, ns=(was.st_atime_ns, was.st_mtime_ns))


@pytest.mark.parametrize("change", [same_size, same_time, Path.unlink])
def test_a_key_whose_answers_are_not_those_it_was_loaded_from_is_to_load(
    files: RawFiles, base: Path, change: Callable[[Path], None]
) -> None:
    load_keys(base, files, [OURS], ())
    assert keys_to_load(base, files, [OURS], (), (), ()) == frozenset()

    change(files.directory(CODE, FIRST) / "Casts.json.gz")

    assert keys_to_load(base, files, [OURS], (), (), ()) == {ONE}
    assert keys_to_load(base, files, [OURS], (), (), [ONE]) == frozenset()
    # The base holds it, though nobody does any longer.
    assert keys_to_load(base, files, [], (), (), ()) == {ONE}


def test_a_key_given_a_stream_it_lacked_is_to_load(files: RawFiles, base: Path) -> None:
    stream = files.directory(CODE, FIRST) / "Healing.json.gz"
    whole = stream.read_bytes()
    stream.unlink()
    load_keys(base, files, [OURS], ())
    stream.write_bytes(whole)

    assert keys_to_load(base, files, [OURS], (), (), ()) == {ONE}


def test_a_key_whose_rows_lacked_a_stream_already_is_loaded_again_without_it(
    files: RawFiles, base: Path
) -> None:
    folder = files.directory(CODE, FIRST)
    (folder / "DamageByAbility.json.gz").unlink()
    load_keys(base, files, [OURS], ())
    rewrite(files, FIRST, "Casts", acting_again)

    summary = load_keys(base, files, [OURS], (), [ONE])

    assert summary == LoadSummary((ONE,), (), ((ONE, ("DamageByAbility",)),))
    assert ask(base, f"SELECT count(*) FROM casts WHERE fight_id = {FIRST}") == [(3,)]


def test_a_key_here_for_a_comparison_alone_is_loaded_again_without_the_healing_it_had(
    files: RawFiles, base: Path
) -> None:
    load_keys(base, files, [OURS], ())
    (files.directory(CODE, FIRST) / "Healing.json.gz").unlink()

    summary = load_keys(base, files, [], (a_sample(ONE),), [ONE])

    assert summary == LoadSummary((ONE,), (), ())


def test_a_whole_load_forgets_a_key_no_longer_in_the_raw_store(
    files: RawFiles, base: Path
) -> None:
    load_keys(base, files, [OURS], ())
    files.remove_fight(CODE, FIRST)

    load_keys(base, files, [OURS], ())

    assert ask(base, "SELECT fight_id FROM keys") == [(SECOND,)]


def test_a_load_that_fails_leaves_the_base_as_it_was(
    files: RawFiles, base: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    load_keys(base, files, [OURS], ())
    files.remove_fight(CODE, FIRST)

    def refuse(*_: object) -> None:
        raise RuntimeError("stopped")

    monkeypatch.setattr(load, "_put_holders", refuse)
    with pytest.raises(RuntimeError, match="stopped"):
        load_keys(base, files, [], ())

    assert ask(base, "SELECT count(*) FROM keys") == [(2,)]
    assert ask(base, "SELECT name FROM people") == [("Emberkin",)]


@pytest.mark.parametrize("version", [1, SCHEMA_VERSION + 1])
def test_a_base_of_another_version_is_refused_with_how_to_rebuild_it(
    files: RawFiles, base: Path, version: int
) -> None:
    load_keys(base, files, [OURS], ())
    con = open_base(base)
    con.execute("UPDATE keys_schema SET version = ?", [version])
    con.close()

    for opened in (lambda: load_keys(base, files, [OURS], ()), lambda: open_question(base)):
        with pytest.raises(SchemaOutdated, match="wowperf keys load"):
            opened()


def test_no_base_is_said_with_the_command_that_makes_one(base: Path) -> None:
    with pytest.raises(StoreError, match="wowperf keys add"):
        open_question(base)


def test_keys_are_forgotten_and_the_others_stay(files: RawFiles, base: Path) -> None:
    load_keys(base, files, [OURS, GUEST], ())

    forget_keys(base, [OURS._replace(keys={47: (TWO,)})], (), [ONE])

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
    assert actor_of(OURS.name, OURS.realm, players) == actor


def test_a_sample_is_read_with_who_its_players_were(files: RawFiles, base: Path) -> None:
    short = a_sample(
        kind="best", wanted=10, unreadable=3, missing="the board holds no key with a public log"
    )
    summary = load_keys(base, files, [OURS], (a_sample(TWO), short))

    assert summary.lacking == ()
    assert ask(base, "SELECT * FROM samples ORDER BY kind DESC") == [
        ("eu", "argent-dawn", "Emberkin", 47, 12660, "Arcane", "level", "Den of Nalorakk", 16,
         "Mage", 460.0, 2, 1, 1, 0, None),
        ("eu", "argent-dawn", "Emberkin", 47, 12660, "Arcane", "best", "Den of Nalorakk", 16,
         "Mage", 460.0, 10, 0, 0, 3, "the board holds no key with a public log"),
    ]
    assert ask(
        base,
        "SELECT character, sample, sample_spec, player_name, player_server, score, drawn::VARCHAR, "
        "fight_id, keystone_level, zone_id, actor_id, class_name, spec, own_deaths, party_deaths "
        "FROM reference_runs",
    ) == [
        ("Emberkin", "level", "Arcane", "Stonewake", "Hyjal", 460.5, "2026-12-30", SECOND, 15, 47,
         WARRIOR, "Warrior", "Protection", 0, 1),
    ]


def test_only_a_key_here_to_be_compared_with_goes_without_its_healing_unsaid(
    tmp_path: Path, base: Path
) -> None:
    files = files_under(tmp_path / "unhealed")
    fetch_keys(
        KeysApi().client(), files, [ONE, TWO], sleep=no_wait, now=lambda: WHEN, unhealed={ONE, TWO}
    )

    summary = load_keys(base, files, [OURS._replace(keys={47: (ONE,)})], (a_sample(ONE, TWO),))

    assert summary.lacking == ((ONE, ("Healing",)),)
    assert ask(base, "SELECT fight_id, stream FROM missing_streams ORDER BY 1") == [
        (FIRST, "Healing"), (SECOND, "Healing"),
    ]


def test_the_tables_of_samples_say_what_the_file_says_now(files: RawFiles, base: Path) -> None:
    sample = a_sample(TWO, KeyId(CODE, 999), kind="best")
    abroad = sample.model_copy(update={
        "references": tuple(one.model_copy(update={"region": "us"}) for one in sample.references)
    })
    load_keys(base, files, [OURS], (abroad,))
    con = open_base(base)
    # A namesake from another realm: the realm of the player drawn tells the two apart.
    con.execute(
        "INSERT INTO players (report_code, fight_id, actor_id, name, server) "
        "VALUES (?, ?, 99, 'Stonewake', 'Archimonde')", [CODE, SECOND],
    )
    con.close()

    forget_keys(base, [OURS], (abroad,), [])

    # A key the base holds no rows of is in the sample, and not in the view.
    assert ask(base, "SELECT kind, fight_id, actor_id FROM reference_keys ORDER BY 2") == [
        ("best", SECOND, WARRIOR), ("best", 999, None),
    ]
    assert ask(
        base,
        "SELECT sample, realm, region, player_region, fight_id FROM reference_runs",
    ) == [("best", "argent-dawn", "eu", "us", SECOND)]

    forget_keys(base, [OURS], (), [])

    assert ask(base, "SELECT count(*) FROM samples") == [(0,)]
    assert ask(base, "SELECT count(*) FROM reference_keys") == [(0,)]


def test_a_sample_says_how_many_of_its_keys_the_base_holds(files: RawFiles, base: Path) -> None:
    sample, counts = a_sample(TWO, KeyId(CODE, 999)), "SELECT held, loaded FROM samples"

    load_keys(base, files, [OURS], (sample,))
    assert ask(base, counts) == [(2, 1)]

    forget_keys(base, [OURS], (sample,), [TWO])
    assert ask(base, counts) == [(2, 0)]

    load_keys(base, files, [OURS], (sample,), [TWO])
    assert ask(base, counts) == [(2, 1)]


def test_two_samples_of_two_seasons_are_told_apart(files: RawFiles, base: Path) -> None:
    load_keys(base, files, [OURS], (a_sample(TWO), a_sample(TWO, zone_id=46)))

    assert ask(base, "SELECT zone_id, held FROM samples ORDER BY 1") == [(46, 1), (47, 1)]
    assert ask(base, "SELECT zone_id, fight_id FROM reference_keys ORDER BY 1") == [
        (46, SECOND), (47, SECOND),
    ]
    assert ask(base, "SELECT sample_zone_id, fight_id FROM reference_runs ORDER BY 1") == [
        (46, SECOND), (47, SECOND),
    ]


def test_a_key_of_a_sample_alone_has_its_zone_and_its_other_gaps_named(
    files: RawFiles, base: Path
) -> None:
    (files.directory(CODE, SECOND) / "DamageByAbility.json.gz").unlink()

    summary = load_keys(base, files, [OURS._replace(keys={47: (ONE,)})], (a_sample(TWO),))

    assert summary.lacking == ((TWO, ("DamageByAbility",)),)
    assert ask(base, "SELECT fight_id, zone_id FROM keys ORDER BY 1") == [
        (FIRST, 47), (SECOND, 47),
    ]


def test_the_class_of_a_specialisation_is_read_from_the_keys_kept(
    files: RawFiles, base: Path
) -> None:
    load_keys(base, files, [OURS, GUEST], ())

    assert classes_played(base, OURS) == {"Arcane": "Mage"}
    assert classes_played(base, GUEST) == {"Protection": "Warrior"}

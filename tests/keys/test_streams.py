# ABOUTME: One key read through a payload source: every stream, and what it is read without.
# ABOUTME: Tests the party's damage by ability too, which comes from one table for everybody.

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.keys.fixture import CODE, FIRST, MAGE, SECOND, WARRIOR, KeysApi, files_under
from wowperf.adapters.wcl.queries import operation_name
from wowperf.domain.model import Player
from wowperf.keys.streams import AbilityDamage, build_damage_by_ability, read_key
from wowperf.storage.files import MalformedAnswer, NotInRawStore, RawEntry, Replay


def source(*lacking: str) -> Callable[[str, dict[str, Any]], dict[str, Any]]:
    """The fixture's answers, as a raw store without the streams named would give them."""
    api = KeysApi()

    def answer(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        name = operation_name(query)
        assert name is not None
        if name in lacking:
            raise NotInRawStore(f"{name} is not here", name)
        return api.answer(name, variables)

    return answer


def test_a_key_is_read_whole() -> None:
    read = read_key(source(), CODE, FIRST)

    assert read.lacking == ()
    assert read.loaded.run.keystone_level == 16
    assert read.loaded.run.affix_names == ("Tyrannical", "Fortified")
    assert [len(one.on_self) for one in read.loaded.auras] == [1, 1]
    assert read.servers == {MAGE: "ArgentDawn", WARRIOR: "Hyjal"}
    assert read.debuffs is not None and len(read.debuffs.events) == 2
    assert read.damage == (
        AbilityDamage(MAGE, "Emberkin", 100, "Arcane Blast", 900),
        AbilityDamage(WARRIOR, "Stonewake", 1, "Melee", 50),
        AbilityDamage(MAGE, "Emberkin", 1, "Melee", 10),
    )


def test_the_second_key_of_a_report_reads_its_own_window() -> None:
    answers = source()
    windows: dict[str, set[tuple[float, float]]] = {}

    def recording(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        if "startTime" in variables:
            name = operation_name(query)
            assert name is not None
            windows.setdefault(name, set()).add((variables["startTime"], variables["endTime"]))
        return answers(query, variables)

    read = read_key(recording, CODE, SECOND)

    assert [one.timestamp_ms for one in read.loaded.deaths] == [3_604_800]
    # Healing is asked for over the run-up of each death, and not over the key.
    assert {end for _, end in windows.pop("Healing")} == {3_604_800}
    second = next(one for one in KeysApi().fights if one["id"] == SECOND)
    assert {"Casts", "Deaths", "DamageTaken", "Resurrects", "EnemyDebuffs"} <= set(windows)
    assert set().union(*windows.values()) == {(second["startTime"], second["endTime"])}


def test_a_stored_damage_table_without_its_rows_is_refused_and_not_read_as_no_damage(
    tmp_path: Path,
) -> None:
    answers = source()
    stored: list[RawEntry] = []

    def recording(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        payload = answers(query, variables)
        stored.append(RawEntry(query, dict(variables), payload, "2026-12-30T20:00:00+00:00"))
        return payload

    read_key(recording, CODE, FIRST)
    emptied: dict[str, Any] = {"reportData": {"report": {"byAbility": {"data": {}}}}}
    files = files_under(tmp_path)
    files.save([
        one._replace(payload=emptied) if operation_name(one.query) == "DamageByAbility" else one
        for one in stored
    ])

    with pytest.raises(MalformedAnswer, match="byAbility.data.entries"):
        read_key(Replay(files), CODE, FIRST)


@pytest.mark.parametrize(
    ("name", "empty"),
    [
        ("Talents", lambda read: read.loaded.players[0].talent_import_string is None),
        ("PlayerDetails", lambda read: read.loaded.players[0].loadout is None),
        ("DamageDoneGraph", lambda read: read.loaded.damage_done == ()),
        ("Healing", lambda read: read.loaded.healing == ()),
        ("AuraTable", lambda read: read.loaded.auras == ()),
        ("EnemyDebuffs", lambda read: read.debuffs is None),
        ("DamageByAbility", lambda read: read.damage is None),
    ],
)
def test_a_key_is_read_without_a_stream_it_can_do_without_and_names_it(
    name: str, empty: Callable[[Any], bool]
) -> None:
    read = read_key(source(name), CODE, FIRST)

    assert read.lacking == (name,)
    assert empty(read)
    assert len(read.loaded.casts) == 2


def test_several_missing_streams_are_all_named() -> None:
    read = read_key(source("Talents", "Healing", "DamageByAbility"), CODE, FIRST)

    assert read.lacking == ("Talents", "Healing", "DamageByAbility")


@pytest.mark.parametrize("name", ["Fights", "Casts", "Deaths", "DamageTaken", "Resurrects"])
def test_a_key_is_not_read_without_a_stream_that_would_make_it_look_quiet(name: str) -> None:
    with pytest.raises(NotInRawStore, match=name):
        read_key(source(name), CODE, FIRST)


def test_affixes_read_as_their_ids_where_the_game_s_table_is_not_here() -> None:
    assert read_key(source("Affixes"), CODE, FIRST).loaded.run.affix_names == ("9", "10")


def test_damage_of_two_players_of_one_name_and_class_belongs_to_neither() -> None:
    twins = [
        Player(actor_id=one, name="Emberkin", class_name="Mage", spec="Fire", item_level=1)
        for one in (1, 2)
    ]
    payload = {"reportData": {"report": {"byAbility": {"data": {"entries": [
        {"guid": 5, "name": "Fireball",
         "sources": [{"name": "Emberkin", "type": "Mage", "total": 7}]},
    ]}}}}}

    assert build_damage_by_ability(payload, twins) == (
        AbilityDamage(None, "Emberkin", 5, "Fireball", 7),
    )

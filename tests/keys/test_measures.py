# ABOUTME: The measures of a character's keys beside their samples, as a load fills them.
# ABOUTME: What each figure is, which keys have none, and what makes a load measure one again.

from pathlib import Path
from typing import Any

import pytest

from tests.keys.compared import (
    EARLIER,
    OWN,
    PLAYED,
    ComparedApi,
    fetched,
    files_under,
    the_character,
    the_sample,
)
from wowperf.keys import load
from wowperf.keys.load import LoadSummary, forget_keys, load_keys
from wowperf.keys.people import KeyId, Person
from wowperf.keys.samples import Sample
from wowperf.keys.streams import read_key
from wowperf.keys.tables import open_question
from wowperf.storage.database import records


def loaded(
    root: Path, people: list[Person], samples: list[Sample], keys: list[KeyId] | None = None
) -> LoadSummary:
    return load_keys(root / "keys.duckdb", files_under(root), people, samples, keys)


def measures(root: Path, where: str = "true") -> list[dict[str, Any]]:
    con = open_question(root / "keys.duckdb")
    try:
        return records(con, f"SELECT * FROM measures WHERE {where} ORDER BY ALL", ())
    finally:
        con.close()


def compared(root: Path) -> set[tuple[int, str]]:
    """Each key that has measures, with the sample they are beside."""
    return {(one["fight_id"], one["kind"]) for one in measures(root)}


def test_a_key_s_casts_stand_beside_the_median_and_the_range_of_the_sample(
    tmp_path: Path,
) -> None:
    fetched(tmp_path, ComparedApi({2: 4, 11: 6, 12: 8, 13: 12, 14: 20}))

    loaded(tmp_path, [the_character()], [the_sample()])

    (boss,) = measures(tmp_path, "family = 'boss'")
    # Two minutes of boss: half as many a minute as were cast.
    assert boss == {
        "report_code": OWN.report_code, "fight_id": OWN.fight_id, "region": "eu",
        "realm": "argent-dawn", "name": "Emberkin", "zone_id": 47, "encounter_id": 12660,
        "spec": "Arcane", "kind": "level", "family": "boss", "ability_id": 100,
        "measure": "Arcane Blast", "icon": "spell_a.jpg", "ours": 2.0, "their_median": 5.0,
        "their_low": 3.0, "their_high": 10.0, "players": 4, "verdict": "below",
    }
    (trash,) = measures(tmp_path, "family = 'trash'")
    assert (trash["ours"], trash["their_low"]) == pytest.approx((4 / 1.5, 6 / 1.5))


def test_a_player_who_cast_it_less_than_the_core_s_floor_is_in_no_median(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi({11: 6, 12: 8, 13: 12, 14: 2}))

    loaded(tmp_path, [the_character()], [the_sample()])

    (boss,) = measures(tmp_path, "family = 'boss'")
    assert (boss["players"], boss["their_low"]) == (3, 3.0)


def test_a_player_their_own_party_does_not_hold_is_left_out(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi())
    sample = the_sample()
    lost = sample.references[0].model_copy(update={"name": "Bríala"})

    loaded(
        tmp_path, [the_character()],
        [sample.model_copy(update={"references": (lost, *sample.references[1:])})],
    )

    assert {one["players"] for one in measures(tmp_path)} == {3}


def test_every_family_has_its_measures(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi())

    loaded(tmp_path, [the_character()], [the_sample()])

    found = {(one["family"], one["measure"]): one for one in measures(tmp_path)}
    assert {family for family, _ in found} == {"boss", "trash", "key"}
    assert {
        name: (one["ours"], one["their_median"], one["verdict"])
        for (family, name), one in found.items() if family == "key"
    } == {
        "deaths": (1.0, 0.0, None),
        "party deaths": (1.0, 1.0, None),
        "interrupts": (0.0, 1.0, None),
        "minutes": (pytest.approx(1_909 / 60), pytest.approx(1_909 / 60), None),
        "item level": (318.0, 321.0, None),
    }


def test_a_length_is_left_out_beside_keys_of_another_level(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi(levels={OWN.fight_id: 15}))

    loaded(tmp_path, [the_character()], [the_sample()])

    names = {one["measure"] for one in measures(tmp_path, "family = 'key'")}
    assert names == {"deaths", "party deaths", "interrupts", "item level"}


@pytest.mark.parametrize(
    ("levels", "sample"),
    [
        ({OWN.fight_id: 14}, {}),
        ({}, {"spec": "Fire"}),
        ({}, {"encounter_id": 12661}),
        ({}, {"zone_id": 48}),
        ({}, {"realm": "hyjal"}),
    ],
    ids=["two levels under", "another specialisation", "another dungeon", "another season",
         "somebody else's"],
)
def test_a_key_that_is_not_the_sample_s_like_has_no_measure(
    tmp_path: Path, levels: dict[int, int], sample: dict[str, Any]
) -> None:
    fetched(tmp_path, ComparedApi(levels=levels))

    loaded(tmp_path, [the_character()], [the_sample(**sample)])

    assert measures(tmp_path) == []


def test_a_sample_of_two_players_gives_no_measure(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi())

    loaded(tmp_path, [the_character()], [the_sample(*PLAYED[:2])])

    assert measures(tmp_path) == []


def test_each_key_is_read_beside_each_sample(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi({11: 30}))

    loaded(
        tmp_path, [the_character(OWN, EARLIER)],
        [the_sample(*PLAYED[1:]), the_sample(kind="best")],
    )

    assert compared(tmp_path) == {
        (OWN.fight_id, "level"), (OWN.fight_id, "best"),
        (EARLIER.fight_id, "level"), (EARLIER.fight_id, "best"),
    }
    highest = {
        one["kind"]: one["their_high"]
        for one in measures(tmp_path, f"family = 'boss' AND fight_id = {OWN.fight_id}")
    }
    assert highest == {"level": 2.5, "best": 15.0}


def reads(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """The keys read to be compared, as each is: the load's own reading comes before it."""
    asked: list[int] = []
    real = read_key

    def read(source: Any, code: str, fight_id: int) -> Any:
        asked.append(fight_id)
        return real(source, code, fight_id)

    monkeypatch.setattr(load, "read_key", read)
    return asked


def test_a_load_measures_again_only_what_changed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fetched(tmp_path, ComparedApi())
    people, samples = [the_character(OWN, EARLIER)], [the_sample()]
    loaded(tmp_path, people, samples)
    before = measures(tmp_path)
    asked = reads(monkeypatch)

    loaded(tmp_path, people, samples, [])

    assert asked == []
    assert measures(tmp_path) == before != []

    loaded(tmp_path, people, samples, [EARLIER])

    # Loaded, then read again beside the sample's players, whose own keys are not loaded again.
    assert asked == [1, 11, 12, 13, 14, 1]
    assert measures(tmp_path) == before


def test_a_player_more_in_a_sample_measures_its_keys_again(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi())
    people = [the_character()]
    loaded(tmp_path, people, [the_sample(*PLAYED[:3])])
    assert {one["players"] for one in measures(tmp_path)} == {3}

    loaded(tmp_path, people, [the_sample()], [])

    assert {one["players"] for one in measures(tmp_path)} == {4}


def test_a_player_s_key_loaded_again_measures_every_key_beside_it(tmp_path: Path) -> None:
    api = ComparedApi({11: 30})
    fetched(tmp_path, api)
    people, samples = [the_character(OWN, EARLIER)], [the_sample()]
    loaded(tmp_path, people, samples)
    api.casts[11] = 40
    for one in files_under(tmp_path).directory(*PLAYED[0]).glob("*"):
        one.unlink()
    fetched(tmp_path, api)

    loaded(tmp_path, people, samples, [PLAYED[0]])

    assert [one["their_high"] for one in measures(tmp_path, "family = 'boss'")] == [20.0, 20.0]


def test_measures_go_with_their_key_and_with_their_sample(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi())
    both = [the_sample(), the_sample(kind="best")]
    loaded(tmp_path, [the_character(OWN, EARLIER)], both)

    forget_keys(tmp_path / "keys.duckdb", [the_character(OWN)], both, [EARLIER])
    assert compared(tmp_path) == {(OWN.fight_id, "level"), (OWN.fight_id, "best")}

    loaded(tmp_path, [the_character(OWN)], both[1:], [])
    assert compared(tmp_path) == {(OWN.fight_id, "best")}

    loaded(tmp_path, [], both[1:])
    assert compared(tmp_path) == set()


def damage(root: Path, key: KeyId) -> None:
    (files_under(root).directory(*key) / "Casts.json.gz").write_bytes(b"not gzip")


def test_a_player_whose_answers_are_damaged_since_is_left_out_and_named(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi())
    people, samples = [the_character(OWN, EARLIER)], [the_sample()]
    loaded(tmp_path, people, samples)
    damage(tmp_path, PLAYED[0])

    summary = loaded(tmp_path, people, samples, [OWN])

    assert summary.left_out == ()
    ((key, why),) = summary.unmeasured
    assert key == PLAYED[0] and "Casts" in why
    assert {one["players"] for one in measures(tmp_path, f"fight_id = {OWN.fight_id}")} == {3}


def test_an_own_key_whose_answers_are_damaged_since_is_named_and_the_others_measured(
    tmp_path: Path,
) -> None:
    fetched(tmp_path, ComparedApi())
    people, samples = [the_character(OWN, EARLIER)], [the_sample()]
    loaded(tmp_path, people, samples)
    damage(tmp_path, OWN)

    summary = loaded(tmp_path, people, samples, [PLAYED[0]])

    assert [key for key, _ in summary.unmeasured] == [OWN]
    assert compared(tmp_path) == {(EARLIER.fight_id, "level")}

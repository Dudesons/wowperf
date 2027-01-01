# ABOUTME: The measures of a character's keys beside their samples, as a load fills them.
# ABOUTME: What each figure is, which keys have none, and what makes a load measure one again.

from collections import Counter
from collections.abc import Callable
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
from tests.keys.fixture import MAGE, WARRIOR
from wowperf.keys import load
from wowperf.keys.load import LoadSummary, forget_keys, load_keys
from wowperf.keys.page_model import UNSORTED, build_page
from wowperf.keys.page_rows import read_page_rows
from wowperf.keys.people import KeyId, Person
from wowperf.keys.samples import Sample
from wowperf.keys.streams import read_key
from wowperf.keys.tables import open_question
from wowperf.storage.database import records
from wowperf.urls import CharacterRef


def loaded(
    root: Path, people: list[Person], samples: list[Sample], keys: list[KeyId] | None = None,
    say: Callable[[str], None] = lambda _: None,
) -> LoadSummary:
    return load_keys(root / "keys.duckdb", files_under(root), people, samples, keys, say=say)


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
        ({OWN.fight_id: 18}, {}),
        ({}, {"spec": "Fire"}),
        ({}, {"encounter_id": 12661}),
        ({}, {"zone_id": 48}),
        ({}, {"realm": "hyjal"}),
    ],
    ids=["two levels under", "two levels over", "another specialisation", "another dungeon",
         "another season", "somebody else's"],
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
    cast_again(tmp_path, api, PLAYED[0], 40)

    loaded(tmp_path, people, samples, [PLAYED[0]])

    assert [one["their_high"] for one in measures(tmp_path, "family = 'boss'")] == [20.0, 20.0]


def test_a_load_stopped_while_measuring_keeps_its_keys_and_no_measure_of_what_they_were(
    tmp_path: Path,
) -> None:
    api = ComparedApi({11: 30})
    fetched(tmp_path, api)
    people = [the_character(OWN, EARLIER)]
    samples = [the_sample(), the_sample(*PLAYED[1:], kind="best")]
    loaded(tmp_path, people, samples)
    cast_again(tmp_path, api, PLAYED[0], 40)
    said: list[str] = []

    with pytest.MonkeyPatch.context() as stopping:
        stopping.setattr(load, "measure_rows", stop)
        with pytest.raises(KeyboardInterrupt):
            loaded(tmp_path, people, samples, [PLAYED[0]], said.append)

    assert casts_of(tmp_path, PLAYED[0]) == 4 * 40
    # The other sample has no part in that key: what was measured beside it still holds.
    assert compared(tmp_path) == {(OWN.fight_id, "best"), (EARLIER.fight_id, "best")}
    (line,) = said
    assert line.startswith("Measuring 2 keys ") and "may take minutes" in line

    assert loaded(tmp_path, people, samples, []).loaded == ()

    highest = measures(tmp_path, "family = 'boss' AND kind = 'level'")
    assert [one["their_high"] for one in highest] == [20.0, 20.0]


def test_a_first_load_stopped_while_measuring_leaves_its_keys_to_the_next(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi())
    people, samples = [the_character()], [the_sample()]

    with pytest.MonkeyPatch.context() as stopping:
        stopping.setattr(load, "measure_rows", stop)
        with pytest.raises(KeyboardInterrupt):
            loaded(tmp_path, people, samples)

    assert measures(tmp_path) == [] == sides(tmp_path)
    assert casts_of(tmp_path, OWN) > 0
    loaded(tmp_path, people, samples, [])
    assert compared(tmp_path) == {(OWN.fight_id, "level")}


def test_a_load_with_nothing_to_measure_says_nothing_of_it(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi())
    people, samples, said = [the_character()], [the_sample()], list[str]()
    loaded(tmp_path, people, samples)

    loaded(tmp_path, people, samples, [], said.append)
    loaded(tmp_path, people, [], None, said.append)

    assert said == []


def stop(*_: object) -> None:
    """What Ctrl+C does to whatever this stands for."""
    raise KeyboardInterrupt


def cast_again(root: Path, api: ComparedApi, key: KeyId, count: int) -> None:
    """Fetch a key whole again, where its two players now cast this often."""
    api.casts[key.fight_id] = count
    for one in files_under(root).directory(*key).glob("*"):
        one.unlink()
    fetched(root, api)


def casts_of(root: Path, key: KeyId) -> int:
    """How many casts the base holds of a key."""
    con = open_question(root / "keys.duckdb")
    try:
        (row,) = records(
            con, "SELECT count(*) AS held FROM casts WHERE (report_code, fight_id) = (?, ?)", key
        )
        return int(row["held"])
    finally:
        con.close()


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


def damage(root: Path, key: KeyId) -> Callable[[], object]:
    """Spoil a key's casts on the disk, and give what puts them back."""
    file = files_under(root).directory(*key) / "Casts.json.gz"
    whole = file.read_bytes()
    file.write_bytes(b"not gzip")
    return lambda: file.write_bytes(whole)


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


def test_the_page_counts_the_players_each_key_was_measured_beside(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi())
    people, samples = [the_character(OWN, EARLIER)], [the_sample()]
    loaded(tmp_path, people, samples)
    damage(tmp_path, PLAYED[0])
    loaded(tmp_path, people, samples, [OWN])

    con = open_question(tmp_path / "keys.duckdb")
    try:
        found = read_page_rows(con, CharacterRef("eu", "argent-dawn", "emberkin", None), None, None)
    finally:
        con.close()
    page = build_page(found)

    # The sample still has its four players loaded: the damaged answers broke one reading alone.
    assert [one["loaded"] for one in found.samples] == [4]
    assert [one.beside["level"].players for one in page.keys] == [4, 3]
    (whole,) = [one for one in page.families if one.name == "key"]
    assert tuple(one.name for one in whole.leaning) == UNSORTED["key"]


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


def test_an_own_key_that_could_not_be_read_is_named_until_it_is_and_measured_then(
    tmp_path: Path,
) -> None:
    fetched(tmp_path, ComparedApi())
    people, samples = [the_character()], [the_sample()]
    loaded(tmp_path, people, samples)
    before = measures(tmp_path)
    repair = damage(tmp_path, OWN)

    for keys in ([PLAYED[0]], []):
        assert [key for key, _ in loaded(tmp_path, people, samples, keys).unmeasured] == [OWN]
        assert measures(tmp_path) == []

    repair()
    assert loaded(tmp_path, people, samples, []).unmeasured == ()
    assert measures(tmp_path) == before != []


def test_a_sample_s_key_that_could_not_be_read_is_named_until_it_is_and_counted_then(
    tmp_path: Path,
) -> None:
    fetched(tmp_path, ComparedApi())
    people, samples = [the_character()], [the_sample()]
    loaded(tmp_path, people, samples)
    before = measures(tmp_path)
    repair = damage(tmp_path, PLAYED[0])

    for keys in ([OWN], []):
        summary = loaded(tmp_path, people, samples, keys)
        assert [key for key, _ in summary.unmeasured] == [PLAYED[0]]
        assert {one["players"] for one in measures(tmp_path)} == {3}

    repair()
    assert loaded(tmp_path, people, samples, []).unmeasured == ()
    assert measures(tmp_path) == before


def party_of(root: Path, api: ComparedApi, key: KeyId, *party: int) -> None:
    """Fetch the report's list again, where this key's party is now these players alone."""
    for one in api.fights:
        if one["id"] == key.fight_id:
            places = [one["friendlyPlayers"].index(player) for player in party]
            for name in ("friendlyPlayers", "friendlySpecs", "friendlyItemLevels"):
                one[name] = [one[name][place] for place in places]
    (files_under(root).directory(*key).parent / "Fights.json.gz").unlink()
    fetched(root, api)


def test_a_sample_s_player_who_cannot_be_measured_is_named_and_the_others_counted(
    tmp_path: Path,
) -> None:
    api = ComparedApi()
    fetched(tmp_path, api)
    people, samples = [the_character()], [the_sample()]
    loaded(tmp_path, people, samples)
    party_of(tmp_path, api, PLAYED[0], MAGE)

    summary = loaded(tmp_path, people, samples, [OWN])

    assert summary.loaded == (OWN,)
    ((key, why),) = summary.unmeasured
    assert key == PLAYED[0]
    assert f"LookupError: no player {WARRIOR} in the party" in why
    # What to do about it, as for a key left out of the base.
    assert str(files_under(tmp_path).directory(*PLAYED[0])) in why
    assert {one["players"] for one in measures(tmp_path)} == {3}


def test_an_own_key_that_cannot_be_measured_is_named_and_the_others_measured(
    tmp_path: Path,
) -> None:
    api = ComparedApi()
    fetched(tmp_path, api)
    people, samples = [the_character(OWN, EARLIER)], [the_sample(), the_sample(kind="best")]
    loaded(tmp_path, people, samples)
    party_of(tmp_path, api, OWN, WARRIOR)

    summary = loaded(tmp_path, people, samples, [PLAYED[0]])

    ((key, why),) = summary.unmeasured
    assert key == OWN and f"LookupError: no player {MAGE} in the party" in why
    assert compared(tmp_path) == {(EARLIER.fight_id, "level"), (EARLIER.fight_id, "best")}


def test_a_stream_gone_from_the_disk_since_is_named_with_what_fetches_it(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi())
    people, samples = [the_character()], [the_sample()]
    loaded(tmp_path, people, samples)
    (files_under(tmp_path).directory(*PLAYED[0]) / "Casts.json.gz").unlink()

    ((key, why),) = loaded(tmp_path, people, samples, [OWN]).unmeasured

    assert key == PLAYED[0]
    assert "is not in the raw store" in why and "wowperf keys references" in why


def test_taking_keys_out_drops_the_measures_of_a_sample_that_changed_and_a_load_fills_them(
    tmp_path: Path,
) -> None:
    fetched(tmp_path, ComparedApi())
    people, base = [the_character()], tmp_path / "keys.duckdb"
    unchanged = the_sample(kind="best")
    loaded(tmp_path, people, [the_sample(*PLAYED[:3]), unchanged])

    # One player more, whose key the base holds already.
    forget_keys(base, people, [the_sample(), unchanged], [])
    assert compared(tmp_path) == {(OWN.fight_id, "best")}
    loaded(tmp_path, people, [the_sample(), unchanged], [])
    assert {one["players"] for one in measures(tmp_path, "kind = 'level'")} == {4}

    # One fewer, whose key goes: of the other sample too.
    fewer = [the_sample(*PLAYED[1:]), the_sample(*PLAYED[1:], kind="best")]
    forget_keys(base, people, fewer, [PLAYED[0]])
    assert measures(tmp_path) == []
    loaded(tmp_path, people, fewer, [])
    assert {(one["kind"], one["players"]) for one in measures(tmp_path)} == {
        ("level", 3), ("best", 3),
    }


def test_taking_a_key_out_leaves_it_in_no_row_of_what_was_measured(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi())
    loaded(tmp_path, [the_character()], [the_sample()])

    forget_keys(
        tmp_path / "keys.duckdb", [the_character()], [the_sample(*PLAYED[1:])], [PLAYED[0]]
    )

    assert sides(tmp_path) == []


def sides(root: Path) -> list[str]:
    con = open_question(root / "keys.duckdb")
    try:
        return [str(one["sides"]) for one in records(con, "SELECT sides FROM measured", ())]
    finally:
        con.close()


def test_what_was_measured_names_the_player_of_each_key_read(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi())

    loaded(tmp_path, [the_character()], [the_sample()])

    assert sides(tmp_path) == [
        f"{OWN} {MAGE} beside {', '.join(f'{one} {WARRIOR}' for one in PLAYED)}"
    ]


def test_a_sample_too_small_or_in_another_order_is_not_read_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fetched(tmp_path, ComparedApi())
    people = [the_character()]
    loaded(tmp_path, people, [the_sample(), the_sample(*PLAYED[:2], kind="best")])
    asked = reads(monkeypatch)

    loaded(
        tmp_path, people,
        [the_sample(*PLAYED[1::-1], kind="best"), the_sample(*reversed(PLAYED))], [],
    )

    assert asked == []


def test_each_sample_is_read_once_however_the_keys_of_two_dungeons_alternate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    here, there = 12660, 12661
    own = [EARLIER, OWN, *PLAYED[:2]]
    fetched(tmp_path, ComparedApi(encounters={2: there, 12: there, 14: there}))
    samples = [
        the_sample(PLAYED[2], encounter_id=here), the_sample(PLAYED[3], encounter_id=there),
    ]
    asked = reads(monkeypatch)

    loaded(tmp_path, [the_character(*own)], samples)

    assert len(sides(tmp_path)) == 4
    # Each once to be loaded, then once to be compared.
    assert Counter(asked) == {key.fight_id: 2 for key in [*own, *PLAYED[2:]]}


def test_a_spell_the_character_never_cast_has_a_row_where_the_sample_did(tmp_path: Path) -> None:
    fetched(tmp_path, ComparedApi({OWN.fight_id: 0}))

    loaded(tmp_path, [the_character()], [the_sample()])

    found = measures(tmp_path, "ability_id = 100")
    assert [(one["family"], one["ours"], one["their_median"], one["verdict"]) for one in found] == [
        ("boss", 0.0, 2.5, "unjudged"), ("trash", 0.0, pytest.approx(5 / 1.5), "unjudged"),
    ]

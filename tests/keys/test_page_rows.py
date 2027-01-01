# ABOUTME: Which keys, samples and measures a character's page reads of the base.
# ABOUTME: Its season and specialisation where none is asked for, and nobody else's rows.

from pathlib import Path
from typing import Any

import pytest

from wowperf.keys.page_rows import PageRows, read_page_rows
from wowperf.keys.tables import TABLES, open_base, open_question
from wowperf.storage.database import insert
from wowperf.urls import CharacterRef

EMBERKIN = CharacterRef("eu", "argent-dawn", "emberkin", None)


def write(base: Path, tables: dict[str, list[dict[str, Any]]]) -> None:
    con = open_base(base)
    try:
        for table, rows in tables.items():
            empty = {name: None for name, _ in TABLES[table]}
            insert(con, table, TABLES[table], [{**empty, **row} for row in rows])
    finally:
        con.close()


def a_base(base: Path, keys: list[tuple[str, int, str | None]]) -> None:
    """Emberkin's keys, one a day, each as its report, its zone and the specialisation played."""
    who = {"region": "eu", "realm": "argent-dawn", "name": "Emberkin"}
    other = {**who, "realm": "hyjal"}
    ids = [{"report_code": code, "fight_id": 7} for code, _, _ in keys]
    held = [{"report_code": code, "zone_id": zone, "spec": spec} for code, zone, spec in keys]
    of_samples = [
        {**whose, "zone_id": zone, "encounter_id": 1, "spec": spec, "kind": "level"}
        for whose in (who, other) for zone in (47, 48) for spec in ("Arcane", "Fire")
    ]
    write(base, {
        "people": [{**one, "kind": "mine", "added": "2026-12-30"} for one in (who, other)],
        "people_keys": [{**who, **one, "actor_id": 3} for one in ids],
        "keys": [
            {**one, "zone_id": each["zone_id"], "encounter_id": 1, "dungeon": "Murder Row",
             "keystone_level": 16, "started_at": f"2026-12-{day:02} 20:00:00"}
            for day, (one, each) in enumerate(zip(ids, held, strict=True), start=1)
        ],
        "players": [
            {**one, "actor_id": 3, "name": "EMBERKIN", "spec": each["spec"], "talents": "CODE"}
            for one, each in zip(ids, held, strict=True)
        ],
        "samples": of_samples,
        "measures": [{**one, **each} for one, each in zip(ids * 8, of_samples, strict=False)],
        "reference_keys": [
            {**one, "report_code": f"their{number}", "fight_id": 1, "actor_id": 9,
             "score": 400.0 + number, "drawn": "2026-12-31"}
            for number, one in enumerate(of_samples)
        ],
    })
    write(base, {
        "keys": [{"report_code": f"their{number}", "fight_id": 1} for number in range(10)],
        "players": [
            {"report_code": f"their{number}", "fight_id": 1, "actor_id": 9, "talents": f"T{number}"}
            for number in range(10)
        ],
        # Two players more in one of the samples, one with a better score and one with a lower.
        "reference_keys": [
            {**of_samples[3], "report_code": f"their{number}", "fight_id": 1, "actor_id": 9,
             "score": score, "drawn": "2026-12-31"}
            for number, score in ((8, 300.0), (9, 500.0))
        ] + [
            # And one the party of their key does not hold.
            {**of_samples[3], "report_code": "their0", "fight_id": 1, "score": 200.0,
             "drawn": "2026-12-31"}
        ],
    })


def read(
    base: Path, zone: int | None = None, spec: str | None = None, ref: CharacterRef = EMBERKIN
) -> PageRows:
    con = open_question(base)
    try:
        return read_page_rows(con, ref, zone, spec)
    finally:
        con.close()


@pytest.mark.parametrize(
    ("keys", "zone", "spec"),
    [
        ([("a", 48, "Fire"), ("b", 47, "Arcane")], 47, "Arcane"),
        ([("a", 47, "Arcane"), ("b", 47, "Arcane"), ("c", 47, "Fire")], 47, "Arcane"),
        ([("a", 47, "Fire"), ("b", 47, "Arcane")], 47, "Arcane"),
        ([("a", 47, "Arcane"), ("b", 47, "Fire")], 47, "Fire"),
        ([("a", 47, "Fire"), ("b", 47, None), ("c", 47, None)], 47, "Fire"),
    ],
    ids=["the latest season", "the most played", "the latest of two", "the other way round",
         "one the log does not give"],
)
def test_the_season_is_the_latest_and_the_specialisation_the_most_played(
    tmp_path: Path, keys: list[tuple[str, int, str | None]], zone: int, spec: str
) -> None:
    base = tmp_path / "keys.duckdb"
    a_base(base, keys)

    found = read(base)

    assert (found.zone_id, found.spec, found.character) == (zone, spec, "EMBERKIN")
    assert [one["report_code"] for one in found.keys] == [
        code for code, of, _ in keys if of == zone
    ]


def test_only_the_rows_of_the_character_the_season_and_the_specialisation_are_read(
    tmp_path: Path,
) -> None:
    base = tmp_path / "keys.duckdb"
    a_base(base, [("a", 47, "Arcane"), ("b", 48, "Fire")])

    found = read(base, 48, "Fire")

    for table in (found.samples, found.measures):
        assert [(one["realm"], one["zone_id"], one["spec"]) for one in table] == [
            ("argent-dawn", 48, "Fire")
        ]
    assert [one["talents"] for one in found.builds] == ["T9", "T3", "T8"]


def test_a_sample_says_how_many_of_its_players_are_found_in_their_keys(tmp_path: Path) -> None:
    base = tmp_path / "keys.duckdb"
    a_base(base, [("a", 47, "Arcane"), ("b", 48, "Fire")])

    assert [one["identified"] for one in read(base, 48, "Fire").samples] == [3]
    assert [one["identified"] for one in read(base, 47, "Arcane").samples] == [1]


def test_a_name_s_case_is_read_by_the_base_s_rule_everywhere(tmp_path: Path) -> None:
    """A dotted capital I: DuckDB's `lower` gives an i, and Python's own rules an i and a dot."""
    base = tmp_path / "keys.duckdb"
    a_base(base, [("a", 47, "Arcane")])

    found = read(base, ref=EMBERKIN._replace(name="EMBERK\u0130N"))

    assert [len(one) for one in (found.keys, found.samples, found.measures, found.builds)] == [
        1, 1, 1, 1
    ]


def test_the_streams_a_key_was_read_without_are_those_of_the_character_s_keys(
    tmp_path: Path,
) -> None:
    base = tmp_path / "keys.duckdb"
    a_base(base, [("a", 47, "Arcane"), ("b", 48, "Fire")])
    write(base, {"missing_streams": [
        {"report_code": code, "fight_id": fight_id, "stream": stream}
        for code, fight_id, stream in (
            ("b", 7, "Second"), ("b", 7, "First"), ("a", 7, "First"), ("their3", 1, "First")
        )
    ]})

    assert read(base, 48, "Fire").missing_streams == [
        {"report_code": "b", "fight_id": 7, "stream": stream} for stream in ("First", "Second")
    ]


def test_the_samples_and_the_measures_come_in_one_order(tmp_path: Path) -> None:
    base = tmp_path / "keys.duckdb"
    a_base(base, [("a", 48, "Fire")])
    whose = {"region": "eu", "realm": "argent-dawn", "name": "Emberkin", "zone_id": 48,
             "spec": "Fire"}
    sides = [(3, "level"), (2, "level"), (2, "best")]
    measures = [
        ("b", "level", "buff", 2, "Shield"), ("b", "level", "buff", 1, "Shield"),
        ("b", "level", "boss", 5, "Strike"), ("b", "level", "boss", 4, "Blast"),
        ("b", "best", "boss", 5, "Strike"), ("a", "level", "boss", 5, "Strike"),
    ]
    write(base, {
        "samples": [{**whose, "encounter_id": one, "kind": kind} for one, kind in sides],
        "measures": [
            {**whose, "encounter_id": 1, "report_code": code, "fight_id": 8, "kind": kind,
             "family": family, "ability_id": ability_id, "measure": name}
            for code, kind, family, ability_id, name in measures
        ],
    })

    found = read(base)

    assert [(one["encounter_id"], one["kind"]) for one in found.samples] == [
        (1, "level"), (2, "best"), (2, "level"), (3, "level")
    ]
    assert [
        (one["report_code"], one["kind"], one["family"], one["ability_id"], one["measure"])
        for one in found.measures if one["fight_id"] == 8
    ] == sorted(measures)


@pytest.mark.parametrize("spec", [None, "Fire"])
def test_a_season_whose_keys_name_no_specialisation_says_so(
    tmp_path: Path, spec: str | None
) -> None:
    base = tmp_path / "keys.duckdb"
    a_base(base, [("a", 47, "Arcane"), ("b", 48, None)])

    with pytest.raises(ValueError, match="of none of the keys .* in zone 48") as refused:
        read(base, 48, spec)

    assert "holds no key" not in str(refused.value)


@pytest.mark.parametrize(
    ("zone", "spec", "said"),
    [(49, None, "holds no key of emberkin in zone 49: those it holds are of 47, 48"),
     (48, "Arcane", "holds no key of emberkin in zone 48 as Arcane: it holds Fire")],
)
def test_a_season_or_a_specialisation_without_a_key_says_what_there_is(
    tmp_path: Path, zone: int, spec: str | None, said: str
) -> None:
    base = tmp_path / "keys.duckdb"
    a_base(base, [("a", 47, "Arcane"), ("b", 48, "Fire")])

    with pytest.raises(ValueError, match=said):
        read(base, zone, spec)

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
        ],
    })


def read(base: Path, zone: int | None = None, spec: str | None = None) -> PageRows:
    con = open_question(base)
    try:
        return read_page_rows(con, EMBERKIN, zone, spec)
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

# ABOUTME: The audit-data command end to end: committed data files against a test-written cache.
# ABOUTME: Offline by construction -- the command builds no client, so no request can be made.

import json
from pathlib import Path
from typing import Any

from typer.testing import CliRunner, Result

from tests.lab.rows import CODE, PULL_MS, ability, fight, player, put
from wowperf.adapters.config.toml import (
    load_consumables,
    load_defensives,
    load_externals,
    load_throughput_cooldowns,
)
from wowperf.cli import app
from wowperf.lab.store import connect

runner = CliRunner()


def a_page(directory: Path, name: str, report: dict[str, Any]) -> None:
    (directory / f"{name}.json").write_text(
        json.dumps({"reportData": {"report": report}}), encoding="utf-8"
    )


def audit(cache: Path) -> Result:
    """The command on a cache a test wrote, and on the lab's base beside it, if any: without
    `--data-dir` it would read the one of whoever runs the test."""
    return runner.invoke(
        app, ["audit-data", "--cache-dir", str(cache), "--data-dir", str(cache / "lab")]
    )


def ice_block_id(spec: str) -> int:
    [ice_block] = [one for one in load_defensives().for_spec("Mage", spec)
                   if one.name == "Ice Block"]
    return ice_block.ability_id


def test_an_entry_the_logs_cast_under_another_id_is_named_with_that_id(tmp_path: Path) -> None:
    # A made-up id, so the case holds whatever Ice Block's committed id is.
    other = 999_001
    a_page(tmp_path, "abilities", {"masterData": {
        "actors": [{"id": 5, "name": "Emberkin", "server": "Somewhere", "subType": "Mage"}],
        "abilities": [{"gameID": ice_block_id("Arcane"), "name": "Ice Block", "icon": "a.jpg"},
                      {"gameID": other, "name": "Ice Block", "icon": "a.jpg"},
                      # Named but never cast, so the cache holds two names and one cast id.
                      {"gameID": 999_002, "name": "Made-up Ward", "icon": "a.jpg"}],
    }})
    a_page(tmp_path, "casts", {"events": {"data": [
        {"timestamp": 1_000, "type": "cast", "sourceID": 5, "abilityGameID": other, "fight": 1},
        {"timestamp": 9_000, "type": "cast", "sourceID": 5, "abilityGameID": other, "fight": 1},
    ], "nextPageTimestamp": None}})

    result = audit(tmp_path)

    assert result.exit_code == 0, result.output
    lines = result.output.splitlines()
    arcane = (f"  Mage/Arcane  Ice Block  {ice_block_id('Arcane')}: never cast; "
              f"the logs cast it as {other} x2")
    frost = (f"  Mage/Frost  Ice Block  {ice_block_id('Frost')}: never cast; "
             f"the logs cast it as {other} x2")
    assert lines.count(arcane) == 1
    assert lines.count(frost) == 1
    assert "Read 2 cached pages: 1 distinct ability ids cast." in lines
    assert "Emberkin" not in result.output


def test_every_data_file_gets_its_heading_with_its_own_count(tmp_path: Path) -> None:
    # An empty cache casts nothing, so every entry of each file is never cast.
    counts = {
        file: sum(len(abilities) for _spec, abilities in collection)
        for file, collection in (
            ("defensives", load_defensives().entries),
            ("externals", load_externals().entries),
            ("throughput_cooldowns", load_throughput_cooldowns().entries),
        )
    }
    result = audit(tmp_path)
    headings = [line for line in result.output.splitlines()
                if not line.startswith(" ") and "entries never cast" in line]
    assert headings == [f"{file}: {n} of {n} entries never cast" for file, n in counts.items()]


def test_a_missing_cache_directory_is_refused(tmp_path: Path) -> None:
    result = runner.invoke(app, ["audit-data", "--cache-dir", str(tmp_path / "absent")])
    assert result.exit_code == 1
    assert "No cache directory at" in result.output


def test_with_a_lab_base_each_entry_is_read_against_its_own_specialisation(
    tmp_path: Path,
) -> None:
    other = 999_001
    (tmp_path / "lab").mkdir()
    con = connect(tmp_path / "lab" / "lab.duckdb")
    try:
        put(con, "fights", fight(1))
        put(con, "players", player(1, 11, "Emberkin", class_name="Mage", spec="Arcane"))
        put(con, "abilities", ability(other, "Ice Block"))
        put(con, "casts", {
            "report_code": CODE, "fight_id": 1, "seq": 1, "ts": PULL_MS + 1,
            "event_type": "cast", "source_id": 11, "ability_id": other,
        })
    finally:
        con.close()

    result = audit(tmp_path)

    assert result.exit_code == 0, result.output
    lines = result.output.splitlines()
    assert (
        f"  defensives  Mage/Arcane  Ice Block  {ice_block_id('Arcane')}: never cast; "
        f"they cast it as {other} x1"
    ) in lines
    assert not [line for line in lines if line.startswith("  defensives  Mage/Frost")]
    assert [line for line in lines if "nobody played" in line and "Mage/Frost" in line]
    assert lines[-1] == "Read 1 raid pulls: 1 specialisations played."
    assert "Emberkin" not in result.output


def test_with_a_lab_base_a_button_on_no_list_is_named(tmp_path: Path) -> None:
    leap, potion = 999_001, load_consumables().categories[0].ability_ids[0]
    (tmp_path / "lab").mkdir()
    con = connect(tmp_path / "lab" / "lab.duckdb")
    try:
        put(con, "fights", fight(1))
        put(con, "players", *(
            player(1, actor, f"Emberkin{actor}", class_name="Mage", spec="Arcane")
            for actor in range(11, 16)
        ))
        put(con, "abilities", ability(leap, "Made-up Leap"), ability(potion, "Made-up Potion"))
        put(con, "casts", *(
            {"report_code": CODE, "fight_id": 1, "seq": 100 * actor + place, "ts": PULL_MS + at_ms,
             "event_type": "cast", "source_id": actor, "ability_id": ability_id}
            for actor in range(11, 16)
            for place, (at_ms, ability_id) in enumerate(
                ((1_000, leap), (61_000, leap), (2_000, potion), (62_000, potion))
            )
        ))
    finally:
        con.close()

    lines = audit(tmp_path).output.splitlines()

    heading = "on no list: 1 button pressed at least 45 s apart by 5 players or more"
    at = lines.index(heading)
    assert lines[at + 1] == "  Mage/Arcane  Made-up Leap  999001 x10: 5 players, 60.0 s apart"
    assert lines[-1] == "Read 1 raid pulls: 1 specialisations played."


def test_with_no_lab_base_it_says_that_this_was_not_checked(tmp_path: Path) -> None:
    result = audit(tmp_path)
    assert result.exit_code == 0
    assert result.output.splitlines()[-1].startswith(
        "by specialisation: not checked, no raid lab database at "
    )


def test_a_lab_base_of_another_version_is_said_after_what_the_cache_told(tmp_path: Path) -> None:
    (tmp_path / "lab").mkdir()
    con = connect(tmp_path / "lab" / "lab.duckdb")
    con.execute("UPDATE lab_schema SET version = 1")
    con.close()
    result = audit(tmp_path)
    assert result.exit_code == 1
    assert "Read 0 cached pages" in result.output
    assert "by specialisation" not in result.output

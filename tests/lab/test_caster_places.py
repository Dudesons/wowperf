# ABOUTME: Behaviour tests for where an enemy stood as its cast ended, and which way it faced.
# ABOUTME: The table keeps the log's rows; the view places casters alone, and never guesses one.

import json
import math
from pathlib import Path
from typing import Any

import pytest

from tests.lab.fixture import CODE, LabApi, provisioned
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore, Side
from wowperf.lab.store import (
    SCHEMA_VERSION,
    LoadSummary,
    connect,
    load_into,
    open_reading,
    pull_tables,
)

START = 1_000
"""Where fight 22 starts. The fixture places a pull's enemy casts from it."""

FILE = "EnemyCastPositions.json"
TABLE = "enemy_cast_positions"


def ask(database: Path, sql: str) -> list[tuple[Any, ...]]:
    con = open_reading(database)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def rows_of(database: Path, fight_id: int, tables: tuple[str, ...]) -> dict[str, list[str]]:
    """Every row one pull has in these tables, whatever order the tables keep them in."""
    return {
        table: sorted(
            repr(row)
            for row in ask(database, f"SELECT * FROM {table} WHERE fight_id = {fight_id}")
        )
        for table in tables
    }


def load(tmp_path: Path, store: RawStore, side: Side = "ours") -> LoadSummary:
    return load_into(tmp_path / "lab.duckdb", store, side, CODE)


def a_cast(**fields: Any) -> dict[str, Any]:
    """An enemy's completed cast, with what a test adds to it."""
    return {
        "type": "cast", "sourceID": 702, "targetID": -1, "abilityGameID": 910,
        "timestamp": 2_000, **fields,
    }


def placed(tmp_path: Path, *events: dict[str, Any]) -> list[tuple[Any, ...]]:
    """The place and the direction the view gives each of these casts, in their order."""
    load(tmp_path, provisioned(tmp_path / "raw", api=LabApi(enemy_places=list(events))))
    return ask(tmp_path / "lab.duckdb", "SELECT x, y, direction FROM caster_places ORDER BY seq")


def test_the_table_belongs_to_a_pull() -> None:
    """Deleted and replaced with its pull, and purged with another guild's."""
    assert TABLE in pull_tables()


def test_the_table_keeps_the_log_s_rows_and_leaves_null_what_the_log_leaves_out(
    tmp_path: Path,
) -> None:
    load(tmp_path, provisioned(tmp_path / "raw"))

    assert ask(
        tmp_path / "lab.duckdb",
        "SELECT report_code, fight_id, seq, ts, event_type, source_id, source_instance, "
        f"target_id, ability_id, resource_actor, x, y, facing FROM {TABLE} ORDER BY seq",
    ) == [
        (CODE, 22, 0, START + 1_000, "begincast", 702, 0, -1, 910, None, None, None, None),
        (CODE, 22, 1, START + 2_500, "cast", 702, 0, -1, 910, 1, -4_100, 155_400, -157),
        # Given as nought by the log, so kept as nought.
        (CODE, 22, 2, START + 3_000, "cast", 701, 2, 11, 911, 1, 0, 0, 0),
        (CODE, 22, 3, START + 3_500, "cast", -1, 0, 12, 912, 2, 12_300, 34_100, -300),
        (CODE, 22, 4, START + 3_600, "cast", -1, 0, -1, 912, None, None, None, None),
    ]


def test_the_view_places_the_casters_alone_and_keeps_every_cast(tmp_path: Path) -> None:
    """A cast whose place is its target's has none here: under its caster's name, a player's
    place would read as an enemy's."""
    load(tmp_path, provisioned(tmp_path / "raw"))

    rows = ask(
        tmp_path / "lab.duckdb",
        "SELECT report_code, fight_id, seq, ts, event_type, source_id, source_instance, "
        "target_id, ability_id, x, y, direction FROM caster_places ORDER BY seq",
    )

    assert [row[:-1] for row in rows] == [
        (CODE, 22, 0, START + 1_000, "begincast", 702, 0, -1, 910, None, None),
        (CODE, 22, 1, START + 2_500, "cast", 702, 0, -1, 910, -4_100, 155_400),
        (CODE, 22, 2, START + 3_000, "cast", 701, 2, 11, 911, 0, 0),
        (CODE, 22, 3, START + 3_500, "cast", -1, 0, 12, 912, None, None),
        (CODE, 22, 4, START + 3_600, "cast", -1, 0, -1, 912, None, None),
    ]
    assert [row[-1] for row in rows] == [None, pytest.approx(1.57), 0.0, None, None]


@pytest.mark.parametrize(
    ("facing", "direction"),
    [
        (0, 0.0),
        (-157, 1.57),
        (-314, 3.14),
        (-471, 4.71),
        # Past one turn, as the log gives it: the same direction as within one.
        (-786, 7.86 - 2 * math.pi),
        (157, 2 * math.pi - 1.57),
        (786, 4 * math.pi - 7.86),
    ],
)
def test_a_direction_is_an_angle_within_one_turn_counted_from_the_x_axis(
    tmp_path: Path, facing: int, direction: float
) -> None:
    [(_, _, found)] = placed(tmp_path, a_cast(resourceActor=1, x=100, y=200, facing=facing))

    assert found == pytest.approx(direction)
    assert 0 <= found < 2 * math.pi


def test_a_direction_points_where_the_place_s_own_axes_do(tmp_path: Path) -> None:
    """Counted from +x towards +y: an enemy that faces a player further along y looks up."""
    [(_, _, up)] = placed(tmp_path, a_cast(resourceActor=1, x=0, y=0, facing=-157))

    assert math.cos(up) == pytest.approx(0, abs=0.01)
    assert math.sin(up) == pytest.approx(1, abs=0.01)


def test_a_caster_placed_without_a_direction_has_a_place_and_no_direction(
    tmp_path: Path,
) -> None:
    assert placed(
        tmp_path,
        a_cast(resourceActor=1, x=100, y=200),
        a_cast(resourceActor=1, facing=-157),
    ) == [(100, 200, None), (None, None, pytest.approx(1.57))]


def test_an_enemy_s_place_is_no_player_s(tmp_path: Path) -> None:
    """The `positions` view says where our players stood, and must not gain a row."""
    without = tmp_path / "without"
    load(without, provisioned(without / "raw", api=LabApi(enemy_places=[])))
    load(tmp_path, provisioned(tmp_path / "raw"))

    held = "SELECT * FROM positions ORDER BY ALL"
    assert ask(tmp_path / "lab.duckdb", held) == ask(without / "lab.duckdb", held) != []


def test_a_pull_lacking_the_stream_loads_whole_with_no_place_and_is_named(
    tmp_path: Path,
) -> None:
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
    others = tuple(table for table in pull_tables() if table != TABLE)
    database = tmp_path / "lab.duckdb"
    load(tmp_path, store)
    whole = rows_of(database, 30, others)
    assert rows_of(database, 30, (TABLE,))[TABLE]
    (tmp_path / "raw" / "ours" / CODE / "30" / FILE).unlink()

    summary = load(tmp_path, store)

    assert summary == LoadSummary(loaded=(22, 30), incomplete=(), without_enemy_places=(30,))
    # The places of the first load are gone with the stream: none is left to be read as held.
    assert rows_of(database, 30, (TABLE,)) == {TABLE: []}
    assert rows_of(database, 22, (TABLE,))[TABLE]
    assert rows_of(database, 30, others) == whole
    assert whole["enemy_casts"] and whole["buff_bands"]


def test_a_pull_lacking_its_buffs_keeps_its_places(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw")
    (tmp_path / "raw" / "ours" / CODE / "22" / "PlayerBuffs.json.gz").unlink()

    summary = load(tmp_path, store)

    assert (summary.without_upkeep, summary.without_enemy_places) == ((22,), ())
    assert ask(tmp_path / "lab.duckdb", f"SELECT count(*) FROM {TABLE}") == [(5,)]


def test_a_pull_with_no_enemy_cast_was_asked_and_is_not_named(tmp_path: Path) -> None:
    """An empty answer is one: only an answer never fetched leaves a pull without its places."""
    store = provisioned(tmp_path / "raw", api=LabApi(enemy_places=[]))

    assert load(tmp_path, store).without_enemy_places == ()


def test_a_malformed_page_leaves_the_pull_out_by_its_file(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
    malformed = tmp_path / "raw" / "ours" / CODE / "30" / FILE
    document = json.loads(malformed.read_text(encoding="utf-8"))
    for response in document["responses"]:
        response["payload"] = {"reportData": {"report": {"events": None}}}
    malformed.write_text(json.dumps(document), encoding="utf-8")

    summary = load(tmp_path, store)

    assert summary.loaded == (22,)
    [(fight_id, reason)] = summary.incomplete
    assert fight_id == 30 and str(malformed) in reason
    assert summary.malformed == (reason,)
    assert summary.without_enemy_places == ()
    assert rows_of(tmp_path / "lab.duckdb", 30, ("fights", TABLE)) == {"fights": [], TABLE: []}


def test_a_pull_loaded_twice_keeps_its_places_once(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw")
    load(tmp_path, store)
    once = rows_of(tmp_path / "lab.duckdb", 22, (TABLE,))

    load(tmp_path, store)

    assert rows_of(tmp_path / "lab.duckdb", 22, (TABLE,)) == once
    assert len(once[TABLE]) == 5


def test_a_kill_of_another_guild_has_its_places_too(tmp_path: Path) -> None:
    store = RawStore(tmp_path / "raw")
    provision_report(
        LabApi().client(), store, CODE, fight_ids=(22,), side="others", sleep=lambda _: None
    )

    summary = load(tmp_path, store, "others")

    assert summary.without_enemy_places == ()
    assert ask(
        tmp_path / "lab.duckdb",
        "SELECT x, y FROM caster_places WHERE x IS NOT NULL ORDER BY seq",
    ) == [(-4_100, 155_400), (0, 0)]


def test_a_database_made_before_the_table_is_given_it_and_not_refused(tmp_path: Path) -> None:
    """The table is accurate while empty, so the schema's version does not move: a project that
    reads the base keeps it, and the next load fills the table."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("DROP VIEW caster_places")
    con.execute(f"DROP TABLE {TABLE}")
    con.close()

    load(tmp_path, provisioned(tmp_path / "raw"))

    assert SCHEMA_VERSION == 12
    assert ask(database, "SELECT count(*) FROM caster_places") == [(5,)]


def test_the_question_the_table_answers(tmp_path: Path) -> None:
    """For this spell, where was its caster, and which way did it face: design section 3's
    query, on the fixture's boss."""
    load(tmp_path, provisioned(tmp_path / "raw"))

    [(at_ms, x, y, degrees)] = ask(
        tmp_path / "lab.duckdb",
        "SELECT p.ts - f.start_ms AS at_ms, p.x / 100.0 AS x, p.y / 100.0 AS y, "
        "degrees(p.direction) "
        "FROM caster_places p JOIN fights f USING (report_code, fight_id) "
        "WHERE p.ability_id = 910 AND p.event_type = 'cast'",
    )

    assert (at_ms, x, y) == (2_500, -41.0, 1_554.0)
    assert degrees == pytest.approx(89.95, abs=0.01)

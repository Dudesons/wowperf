# ABOUTME: Behaviour tests for the questions asked of the lab's base: what runs, and what is said.
# ABOUTME: Also what `--schema` says of the base, each view with the note its code carries.

import json
from collections.abc import Iterator
from pathlib import Path

import duckdb
import pytest

from tests.lab.rows import PULL_MS, actor, enemy_cast, fight, player, put, taken, window
from tests.lab.view_names import LAB_VIEWS
from wowperf.lab.query import functions, relations, view_notes
from wowperf.lab.questions import MACROS
from wowperf.lab.store import connect, declared_tables, open_question, open_reading
from wowperf.storage.database import Connection
from wowperf.storage.question import QueryRefused, one_select, read_answer, write_answer

THREE = "SELECT fight_id, boss_name FROM fights ORDER BY fight_id"


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        put(con, "fights", fight(1), fight(2), fight(3))
        yield con
    finally:
        con.close()


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT 1", "WITH a AS (SELECT 1) SELECT * FROM a", "FROM range(3)", "SELECT 1;",
        "SELECT 1; -- the end",
    ],
)
def test_one_statement_that_reads_is_kept_as_written(sql: str) -> None:
    assert one_select(sql, "lab query") == sql


@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO fights VALUES (1)", "WITH a AS (SELECT 1) INSERT INTO fights SELECT * FROM a",
        "DELETE FROM fights", "CREATE TABLE mine (a INTEGER)", "COPY fights TO 'fights.csv'",
        "ATTACH 'other.duckdb'", "SET threads = 1", "SELECT 1; SELECT 2", "", "-- nothing",
    ],
)
def test_anything_else_is_refused(sql: str) -> None:
    with pytest.raises(QueryRefused, match="one statement, a SELECT or a WITH"):
        one_select(sql, "lab query")


def test_a_statement_that_does_not_parse_is_refused_in_duckdb_s_words() -> None:
    with pytest.raises(QueryRefused, match="syntax error"):
        one_select("SELEC 1", "lab query")


@pytest.mark.parametrize(
    ("limit", "fights", "is_cut"), [(2, [1, 2], True), (3, [1, 2, 3], False)]
)
def test_an_answer_is_cut_at_the_limit_and_says_so(
    con: Connection, limit: int, fights: list[int], is_cut: bool
) -> None:
    answer = read_answer(con, THREE, limit=limit)

    assert answer.columns == ("fight_id", "boss_name")
    assert [row[0] for row in answer.rows] == fights
    assert answer.cut is is_cut


def test_a_column_the_base_lacks_is_said_in_duckdb_s_words(con: Connection) -> None:
    with pytest.raises(QueryRefused, match="guild_name"):
        read_answer(con, "SELECT guild_name FROM fights", limit=2)


@pytest.mark.parametrize("extension", [".csv", ".json", ".parquet"])
def test_an_answer_is_written_whole_whatever_ends_the_statement(
    con: Connection, tmp_path: Path, extension: str
) -> None:
    out = tmp_path / f"l'answer{extension}"

    written = write_answer(con, f"{THREE}; -- the end", out)

    assert written.rows == 3
    assert written.columns == (("fight_id", "INTEGER"), ("boss_name", "VARCHAR"))
    quoted = out.as_posix().replace("'", "''")
    assert con.execute(f"SELECT fight_id FROM '{quoted}'").fetchall() == [(1,), (2,), (3,)]


def test_a_table_of_the_owner_s_own_named_answer_is_not_written_for_the_answer(
    con: Connection, tmp_path: Path
) -> None:
    con.execute("CREATE TABLE answer AS SELECT 'the owner''s row' AS mine")

    write_answer(con, "SELECT 1 AS asked", tmp_path / "answer.json")

    assert json.loads((tmp_path / "answer.json").read_text(encoding="utf-8")) == [{"asked": 1}]


@pytest.mark.parametrize(
    ("sql", "target", "words"),
    [
        ("SELECT guild_name FROM fights", "answer.csv", "guild_name"),
        (THREE, "no-such-folder/answer.csv", "no-such-folder"),
    ],
)
def test_an_answer_duckdb_cannot_write_is_refused_in_its_words(
    con: Connection, tmp_path: Path, sql: str, target: str, words: str
) -> None:
    with pytest.raises(QueryRefused, match=words):
        write_answer(con, sql, tmp_path / target)

    assert not (tmp_path / target).exists()


def test_json_is_one_array_that_any_reader_takes(con: Connection, tmp_path: Path) -> None:
    write_answer(con, "SELECT fight_id FROM fights ORDER BY 1", tmp_path / "answer.json")

    assert json.loads((tmp_path / "answer.json").read_text(encoding="utf-8")) == [
        {"fight_id": 1}, {"fight_id": 2}, {"fight_id": 3},
    ]


@pytest.mark.parametrize("extension", ["csv", "json", "parquet"])
def test_what_a_question_uses_comes_with_duckdb_and_is_never_fetched(
    tmp_path: Path, extension: str
) -> None:
    """The base is opened to install and to load no extension, so each of these must be built in."""
    connect(tmp_path / "lab.duckdb").close()
    out = tmp_path / f"answer.{extension}"

    con = open_reading(tmp_path / "lab.duckdb")
    try:
        written = write_answer(
            con,
            "SELECT strftime(to_timestamp(0) AT TIME ZONE 'UTC', '%Y-%m-%d') AS day, "
            "list_sum(list_transform([1, 2], lambda n: n + 1)) AS total, "
            "regexp_matches('Emberkin', '^E') AS named, CAST('{\"a\": 7}' AS JSON)->>'a' AS held",
            out,
        )
        back = con.execute(f"SELECT day::VARCHAR, total, named, held::INT FROM '{out}'").fetchall()
    finally:
        con.close()

    assert written.rows == 1
    assert back == [("1970-01-01", 5, True, 7)]


FILE_READS = [
    "SELECT content FROM read_text('{folder}/outside.csv')",
    "FROM read_csv('{folder}/outside.csv')",
    "FROM '{folder}/outside.csv'",
    "FROM glob('{folder}/*')",
    "FROM query('FROM read_text(''{folder}/outside.csv'')')",
    "SELECT content FROM read_text('{folder}/lab.duckdb.tmp/../outside.csv')",
]
"""Questions that parse as one `SELECT` and read the disk beside the base."""


@pytest.mark.parametrize("sql", FILE_READS)
def test_a_question_reads_no_file_beside_the_base(
    con: Connection, tmp_path: Path, sql: str
) -> None:
    (tmp_path / "outside.csv").write_text("secret\nhush\n", encoding="utf-8")

    with pytest.raises(QueryRefused, match="Cannot access file") as refused:
        read_answer(con, one_select(sql.format(folder=tmp_path.as_posix()), "lab query"), limit=5)

    assert "hush" not in str(refused.value)


@pytest.mark.parametrize("sql", FILE_READS)
def test_an_answer_written_to_a_file_holds_nothing_read_beside_the_base(
    con: Connection, tmp_path: Path, sql: str
) -> None:
    (tmp_path / "outside.csv").write_text("secret\nhush\n", encoding="utf-8")
    out = tmp_path / "answer.csv"

    with pytest.raises(QueryRefused, match="Cannot access file"):
        write_answer(con, one_select(sql.format(folder=tmp_path.as_posix()), "lab query"), out)

    assert not out.exists()


@pytest.mark.parametrize("setting", ["lock_configuration = false", "threads = 1"])
def test_a_question_changes_no_setting(con: Connection, setting: str) -> None:
    """`one_select` refuses a `SET`; the connection does too, whatever reaches it."""
    with pytest.raises(QueryRefused, match="configuration has been locked"):
        read_answer(con, f"SET {setting}", limit=1)


@pytest.mark.parametrize("extension", [".csv", ".json", ".parquet"])
def test_an_answer_takes_the_place_of_the_one_before(
    con: Connection, tmp_path: Path, extension: str
) -> None:
    out = tmp_path / f"answer{extension}"
    out.write_text("the answer before", encoding="utf-8")

    write_answer(con, THREE, out)

    back = duckdb.connect()
    try:
        assert back.execute(f"SELECT fight_id FROM '{out.as_posix()}'").fetchall() == [
            (1,), (2,), (3,)
        ]
    finally:
        back.close()
    assert sorted(path.name for path in tmp_path.glob("*answer*")) == [out.name]


@pytest.mark.parametrize(
    "sql",
    [
        "WITH a AS (SELECT 1 AS x) SELECT * FROM a", "FROM range(1)", "VALUES (1)",
        "DESCRIBE lab_schema", "SELECT $$it's$$ AS said; -- the end",
    ],
)
def test_whatever_reads_can_be_written_too(con: Connection, tmp_path: Path, sql: str) -> None:
    out = tmp_path / "answer.csv"

    assert write_answer(con, one_select(sql, "lab query"), out).rows == 1


def test_a_folder_allowed_by_whoever_opened_the_base_stays_readable_alone(tmp_path: Path) -> None:
    """A base made of files, as a mirror's, allows its own folder before a question is asked."""
    inside, beside = tmp_path / "mirror", tmp_path / "mirror-2"
    inside.mkdir()
    beside.mkdir()
    for folder in (inside, beside):
        (folder / "fights.csv").write_text("fight_id\n1\n", encoding="utf-8")

    def ask(folder: Path) -> list[tuple[object, ...]]:
        con = duckdb.connect()
        try:
            con.execute(f"SET allowed_directories = ['{inside.as_posix()}']")
            return read_answer(con, f"FROM '{folder.as_posix()}/fights.csv'", limit=5).rows
        finally:
            con.close()

    assert ask(inside) == [(1,)]
    with pytest.raises(QueryRefused, match="Cannot access file"):
        ask(beside)


def test_a_file_of_another_kind_is_refused_and_nothing_is_written(
    con: Connection, tmp_path: Path
) -> None:
    with pytest.raises(QueryRefused, match=".csv, .json, .parquet"):
        write_answer(con, THREE, tmp_path / "answer.xlsx")

    assert not (tmp_path / "answer.xlsx").exists()


def test_the_schema_names_every_table_then_every_view_with_its_note(con: Connection) -> None:
    held = relations(con)

    assert {relation.name for relation in held if relation.is_view} == set(LAB_VIEWS)
    assert {relation.name for relation in held if not relation.is_view} == {
        *declared_tables(), "lab_schema",
    }
    assert [relation.is_view for relation in held] == sorted(relation.is_view for relation in held)
    assert [relation.name for relation in held if relation.is_view and not relation.note] == []
    fights = next(relation for relation in held if relation.name == "fights")
    assert fights.columns == declared_tables()["fights"]


def test_a_note_is_of_a_view_there_is() -> None:
    assert set(view_notes()) == set(LAB_VIEWS)


def test_the_schema_names_every_question_that_takes_a_moment(con: Connection) -> None:
    held = functions(con)

    assert [each.name for each in held] == sorted(MACROS)
    places = next(each for each in held if each.name == "player_places_at")
    assert places.parameters == "at_ms, longest_gap_ms := 2500"
    assert places.note == MACROS["player_places_at"].note
    assert places.columns[0] == ("report_code", "VARCHAR")
    assert places.columns[-2:] == (("x", "DOUBLE"), ("y", "DOUBLE"))


def test_a_base_no_command_wrote_since_has_no_question_to_name(con: Connection) -> None:
    for name in MACROS:
        con.execute(f"DROP MACRO TABLE {name}")

    assert functions(con) == ()


def test_no_question_gives_a_player_s_name_or_server(con: Connection) -> None:
    put(con, "players", player(1, 11, "Emberkin", class_name="Warrior", spec="Protection"))
    put(con, "actors", actor(1, 11, "Emberkin", "Player"), actor(1, 701, "Priestess"))
    put(
        con, "enemy_casts",
        enemy_cast(1, 0, 5_000, 900), enemy_cast(1, 1, 5_000, 900, source_id=11),
    )
    put(con, "damage_taken", taken(1, 0, 5_000, 11, 5, resource_actor=2, x=0, y=0, hit_points=1,
                                   max_hit_points=2))
    put(con, "casts", {
        "report_code": "abc123", "fight_id": 1, "seq": 0, "ts": PULL_MS + 5_000,
        "event_type": "cast", "source_id": 11, "ability_id": 97_462,
    })
    of_players = [
        "enemy_spells", "spell_hits", "spell_hit_counts", "cooldown_presses",
        "player_places_at(5_000)", "lowest_life(0, 9_000)",
    ]

    for asked in of_players:
        said = con.execute(f"FROM {asked} WHERE fight_id = 1").fetchall()
        assert said, asked
        assert "Emberkin" not in str(said) and "Hyjal" not in str(said), asked


def test_a_table_of_the_owner_s_own_is_listed_as_a_table(con: Connection) -> None:
    con.execute("CREATE TABLE my_notes (name VARCHAR)")

    mine = next(relation for relation in relations(con) if relation.name == "my_notes")

    assert mine.columns == (("name", "VARCHAR"),)
    assert not mine.is_view and mine.note == ""


def test_a_view_of_the_owner_s_own_is_listed_as_a_view(con: Connection) -> None:
    con.execute("CREATE VIEW my_view AS SELECT fight_id FROM fights")

    mine = next(relation for relation in relations(con) if relation.name == "my_view")

    assert mine.columns == (("fight_id", "INTEGER"),)
    assert mine.is_view and mine.note == ""


@pytest.fixture
def behind(tmp_path: Path) -> Path:
    """A base last opened to write by older code: a view, a function and a table that came since
    are not in it, and one of its views answers by a rule since changed."""
    path = tmp_path / "behind.duckdb"
    con = connect(path)
    try:
        put(con, "fights", fight(1))
        put(con, "phase_windows", window(1, 1, 2, 5_000, 9_000))
        con.execute("CREATE OR REPLACE VIEW phase_openings AS SELECT 'older' AS rule")
        con.execute("DROP VIEW wipe_summary")
        con.execute("DROP MACRO TABLE lowest_life")
        con.execute("DROP TABLE enemy_cast_positions")
        con.execute("CREATE VIEW my_view AS SELECT fight_id FROM fights")
    finally:
        con.close()
    return path


def test_a_question_is_asked_of_this_code_s_views_and_the_base_is_left_as_it_was(
    behind: Path,
) -> None:
    before = behind.read_bytes()
    con = open_question(behind)
    try:
        opened = con.execute("SELECT phase_id, opened_at_ms FROM phase_openings").fetchall()
        summed = con.execute("SELECT fight_id FROM wipe_summary").fetchall()
        lowest = con.execute("SELECT fight_id, life FROM lowest_life(0, 1_000)").fetchall()
        placed = con.execute("SELECT * FROM caster_places").fetchall()
        mine = con.execute("SELECT fight_id FROM my_view").fetchall()
    finally:
        con.close()

    assert (opened, summed, lowest, placed) == ([(2, 5_000)], [(1,)], [(1, None)], [])
    assert mine == [(1,)]
    assert behind.read_bytes() == before


def test_the_schema_of_a_base_behind_the_code_is_the_code_s(
    behind: Path, con: Connection
) -> None:
    asked = open_question(behind)
    try:
        held, taking = relations(asked), functions(asked)
    finally:
        asked.close()

    assert [each for each in held if each.name != "my_view"] == list(relations(con))
    assert taking == functions(con)


def test_a_question_still_changes_nothing(behind: Path) -> None:
    con = open_question(behind)
    try:
        with pytest.raises(duckdb.Error, match="read-only"):
            con.execute("DELETE FROM fights")
    finally:
        con.close()

# ABOUTME: Behaviour tests for the purge of other guilds' data: what is held, what goes, what stays.
# ABOUTME: A small lab of two bosses on both sides; our files are compared byte for byte.

import json
import os
import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import pytest

from tests.lab.boards import board_page, board_row, zone_payload
from tests.lab.fixture import CODE, LabApi, provisioned
from tests.lab.holding import held
from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY, FIGHTS_QUERY, KILL_BOARD_QUERY
from wowperf.lab.night import write_night_page
from wowperf.lab.provision import provision_report
from wowperf.lab.purge import Held, purge, read_holdings
from wowperf.lab.raw_store import RawEntry, RawStore
from wowperf.lab.store import (
    BOARD_TABLES,
    UPKEEP_TABLES,
    StoreError,
    connect,
    load_into,
    pull_tables,
)

TWINS, ULATEK = 3421, 3492
"""The bosses of the fixture's fights 22 and 30."""
BOTH, ONE = "refkillA", "refkillB"
"""Two reports of other guilds: the first holds a kill of each boss, the second one of the twins."""


def drawn(store: RawStore, encounter_id: int) -> None:
    """One draw of a boss's kill board, naming the kills of the two reports, and its zone."""
    when = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
    variables = {
        "encounterId": encounter_id, "difficulty": 4, "partition": 2, "bracket": 6, "page": 1,
    }
    rows = [board_row(BOTH, 1, 701.0, 1_000), board_row(ONE, 2, 701.0, 2_000)]
    page = RawEntry(KILL_BOARD_QUERY, variables, board_page(rows, more=False), when.isoformat())
    store.save_draw(encounter_id, 4, when, "bracket-6", [page])
    payload = zone_payload()
    payload["worldData"]["encounter"]["id"] = encounter_id
    zone = RawEntry(
        ENCOUNTER_ZONE_QUERY, {"encounterId": encounter_id}, payload, when.isoformat()
    )
    store.save_draw(encounter_id, 4, when, "EncounterZone", [zone])


def their_report(store: RawStore, code: str, fight_ids: tuple[int, ...]) -> None:
    provision_report(
        LabApi().client(), store, code, fight_ids=fight_ids, side="others", sleep=lambda _: None,
    )


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Our two pulls, then a draw of each boss and the three kills of two reports, all loaded."""
    root = tmp_path_factory.mktemp("lab")
    store = provisioned(root / "raw", fight_ids=(22, 30))
    drawn(store, TWINS)
    drawn(store, ULATEK)
    their_report(store, BOTH, (22, 30))
    their_report(store, ONE, (22,))
    load_into(root / "lab.duckdb", store, "ours", CODE)
    for code in (BOTH, ONE):
        load_into(root / "lab.duckdb", store, "others", code)
    return root


@pytest.fixture
def lab(built: Path, tmp_path: Path) -> tuple[RawStore, Path]:
    """A copy of the lab for one test to purge, in a folder whose name holds a quote."""
    root = tmp_path / "l'atelier"
    shutil.copytree(built, root)
    return RawStore(root / "raw"), root / "lab.duckdb"


def files(directory: Path) -> dict[str, bytes]:
    return {
        path.relative_to(directory).as_posix(): path.read_bytes()
        for path in directory.rglob("*") if path.is_file()
    }


@contextmanager
def immovable(directory: Path) -> Iterator[None]:
    """A directory that cannot be moved or removed: on Windows because a file in it is open, as
    another program can leave it, and elsewhere because its parent refuses a change."""
    if os.name == "nt":
        with next(path for path in directory.rglob("*") if path.is_file()).open("rb"):
            yield
        return
    directory.parent.chmod(0o555)
    try:
        yield
    finally:
        directory.parent.chmod(0o755)


def ask(database: Path, sql: str) -> list[tuple[object, ...]]:
    con = connect(database)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def rows_of(database: Path, code: str) -> dict[str, list[str]]:
    """Every row one report has, table by table, whatever order the tables keep them in."""
    con = connect(database)
    try:
        return {
            table: sorted(
                repr(row) for row in con.execute(
                    f"SELECT * FROM {table} WHERE report_code = ?", [code]
                ).fetchall()
            )
            for table in (*pull_tables(), "abilities")
        }
    finally:
        con.close()


def pulls(database: Path) -> list[tuple[object, ...]]:
    return ask(database, "SELECT report_code, fight_id FROM fights ORDER BY ALL")


def test_what_is_held_of_other_guilds_is_counted_boss_by_boss(lab: tuple[RawStore, Path]) -> None:
    store, database = lab
    others = store.root / "others"
    before = files(store.root)

    held = read_holdings(store, database)

    assert [(each.encounter_id, each.boss, each.kills, each.draws) for each in held.bosses] == [
        (TWINS, "The Twin Fangs", 2, 1), (ULATEK, "Ula'tek", 1, 1),
    ]
    assert held.unplaced == 0
    assert held.size == sum(len(content) for content in files(others).values())
    # The report of both bosses stays while one of them does, so what it holds for the whole
    # report counts for neither.
    twins, ulatek = held.bosses
    assert twins.size == sum(
        len(content) for directory in (others / BOTH / "22", others / ONE, others / "boards/3421-4")
        for content in files(directory).values()
    )
    assert ulatek.size == sum(
        len(content) for directory in (others / BOTH / "30", others / "boards/3492-4")
        for content in files(directory).values()
    )
    assert files(store.root) == before


def test_a_purge_removes_all_that_is_theirs_and_nothing_of_ours(
    lab: tuple[RawStore, Path],
) -> None:
    store, database = lab
    ours, kept = files(store.root / "ours"), rows_of(database, CODE)
    held = read_holdings(store, database)
    size = database.stat().st_size

    freed, unloaded = purge(store, database)

    assert files(store.root / "others") == {}
    assert (store.reports("others"), store.board_pages(lambda _: None)) == ((), [])
    assert files(store.root / "ours") == ours
    assert pulls(database) == [(CODE, 22), (CODE, 30)]
    assert rows_of(database, CODE) == kept
    assert all(any(rows) for rows in (kept["damage_taken"], kept["deaths"], kept["abilities"]))
    for code in (BOTH, ONE):
        assert not any(rows_of(database, code).values())
    for table in BOARD_TABLES:
        assert ask(database, f"SELECT count(*) FROM {table}") == [(0,)]
    assert (freed, unloaded) == (held.size + size - database.stat().st_size, ())
    assert read_holdings(store, database) == ((), 0, 0)
    assert sorted(path.name for path in database.parent.iterdir()) == ["lab.duckdb", "raw"]


def test_a_purge_leaves_the_notes_and_the_plans_beside_the_database(
    lab: tuple[RawStore, Path],
) -> None:
    store, database = lab
    for folder in ("notes", "plans"):
        path = database.parent / folder / f"{CODE}-{TWINS}.toml"
        path.parent.mkdir()
        path.write_text(f"# {folder}\n", encoding="utf-8")

    purge(store, database)

    assert [
        (database.parent / folder / f"{CODE}-{TWINS}.toml").read_text("utf-8")
        for folder in ("notes", "plans")
    ] == ["# notes\n", "# plans\n"]


def test_a_purge_takes_their_bands_their_tallies_and_their_places_and_keeps_ours(
    lab: tuple[RawStore, Path],
) -> None:
    """Held before, so that their absence after is the purge's doing and not an empty load's."""
    store, database = lab
    held = {code: rows_of(database, code) for code in (CODE, BOTH, ONE)}

    purge(store, database)

    for table in (*UPKEEP_TABLES, "enemy_cast_positions"):
        assert all(held[code][table] for code in (CODE, BOTH, ONE))
        assert rows_of(database, CODE)[table] == held[CODE][table]
        assert rows_of(database, BOTH)[table] == rows_of(database, ONE)[table] == []


def test_a_purge_of_one_boss_keeps_the_others_even_in_the_same_report(
    lab: tuple[RawStore, Path],
) -> None:
    store, database = lab
    others = store.root / "others"
    kept = {
        name: content for name, content in files(others).items()
        if not name.startswith((f"{BOTH}/30/", f"boards/{ULATEK}-"))
    }
    names = ask(database, f"SELECT count(*) FROM abilities WHERE report_code = '{BOTH}'")

    purge(store, database, ULATEK)

    assert files(others) == kept
    assert store.fight_ids("others", BOTH) == (22,)
    assert pulls(database) == [(CODE, 22), (CODE, 30), (BOTH, 22), (ONE, 22)]
    assert ask(database, f"SELECT count(*) FROM abilities WHERE report_code = '{BOTH}'") == names
    assert names != [(0,)]
    for table in BOARD_TABLES:
        assert ask(database, f"SELECT DISTINCT encounter_id FROM {table}") == [(TWINS,)]
    [left] = read_holdings(store, database).bosses
    assert (left.encounter_id, left.kills, left.draws) == (TWINS, 2, 1)


def test_a_report_goes_whole_with_the_last_of_its_pulls(lab: tuple[RawStore, Path]) -> None:
    store, database = lab

    purge(store, database, TWINS)

    assert store.reports("others") == (BOTH,)
    assert store.fight_ids("others", BOTH) == (30,)
    assert ask(database, f"SELECT count(*) FROM abilities WHERE report_code = '{ONE}'") == [(0,)]


def told(fights: object) -> str:
    """A fight list as the raw store keeps one, holding these fights."""
    report = {"fights": fights, "masterData": {"actors": []}}
    response = {
        "variables": {"code": ONE}, "fetched_at": "", "payload": {"reportData": {"report": report}},
    }
    return json.dumps({"operation": "Fights", "query": FIGHTS_QUERY, "responses": [response]})


@pytest.mark.parametrize("damage", [
    "", "{", '{"operation": "Fights"}', told(None), told([None]), told([{"id": 22}]),
    told([{"id": 22, "encounterID": None, "name": None}]),
    told([{"id": "x", "encounterID": TWINS, "name": "The Twin Fangs"}]),
])
def test_a_kill_whose_boss_no_file_says_goes_only_with_everything(
    lab: tuple[RawStore, Path], damage: str
) -> None:
    """Its fight list missing or unreadable, and the kill in no database. A report an
    interrupted draw left without a pull is one such kill."""
    store, database = lab
    fights = store.root / "others" / ONE / "Fights.json"
    if damage:
        fights.write_text(damage, encoding="utf-8")
    else:
        fights.unlink()
        shutil.rmtree(fights.parent / "22")
    database.unlink()

    held = read_holdings(store, database)
    assert ([each.kills for each in held.bosses], held.unplaced) == ([1, 1], 1)

    purge(store, database, TWINS)
    purge(store, database, ULATEK)
    assert store.reports("others") == (ONE,)
    assert read_holdings(store, database)[:2] == ((), 1)

    purge(store, database)
    assert store.reports("others") == ()


def test_the_database_says_the_boss_of_a_kill_whose_fight_list_is_gone(
    lab: tuple[RawStore, Path],
) -> None:
    store, database = lab
    (store.root / "others" / ONE / "Fights.json").unlink()

    held = read_holdings(store, database)

    assert ([each.kills for each in held.bosses], held.unplaced) == ([2, 1], 0)


def test_kills_left_in_the_database_alone_are_held_and_purged(lab: tuple[RawStore, Path]) -> None:
    store, database = lab
    shutil.rmtree(store.root / "others")

    held = read_holdings(store, database)
    assert held == (
        (Held(TWINS, "The Twin Fangs", 2, 0, 0), Held(ULATEK, "Ula'tek", 1, 0, 0)), 0, 0
    )

    purge(store, database)
    assert pulls(database) == [(CODE, 22), (CODE, 30)]


def test_without_a_database_the_files_go_and_none_is_made(lab: tuple[RawStore, Path]) -> None:
    store, database = lab
    database.unlink()

    purge(store, database)

    assert store.reports("others") == ()
    assert not database.exists()


def test_the_database_gives_its_space_back_and_keeps_the_owner_s_own_tables(
    lab: tuple[RawStore, Path], tmp_path: Path
) -> None:
    store, database = lab
    con = connect(database)
    try:
        con.execute("CREATE TABLE my_notes AS SELECT 'Emberkin' AS who, 7 AS n")
        con.execute(
            "INSERT INTO casts (report_code, fight_id, seq, ts, ability_id) "
            f"SELECT '{ONE}', 22, range, hash(range) % 1000000, hash(range + 1) % 1000000 "
            "FROM range(400000)"
        )
    finally:
        con.close()
    size = database.stat().st_size

    purge(store, database)

    # Emptied of four hundred thousand rows; an empty database already takes several megabytes.
    assert database.stat().st_size < size - 4_000_000
    assert ask(database, "SELECT * FROM my_notes") == [("Emberkin", 7)]
    # Its views came along: the pages are written from it as before.
    page = write_night_page(database, CODE, ULATEK, tmp_path / "out")
    assert page.path.exists()


def test_a_database_another_process_holds_stops_the_purge_before_any_file_goes(
    lab: tuple[RawStore, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    store, database = lab
    before = files(store.root)
    monkeypatch.setattr("wowperf.lab.store.WAIT_SECONDS", 0.3)

    with (
        held(database, "writing", 60),
        pytest.raises(StoreError, match="could not be opened"),
    ):
        purge(store, database)

    assert files(store.root) == before
    assert len(pulls(database)) == 5


def test_a_copy_that_cannot_be_opened_leaves_the_database_as_it_was_and_no_copy_behind(
    lab: tuple[RawStore, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The rows are deleted in a copy, opened as the database is. The refusal of that opening is
    told as any other failure to write afresh, and the copy goes."""
    store, database = lab
    before, rows = files(store.root), pulls(database)
    opened = duckdb.connect

    def refusing_the_copy(path: str = ":memory:", **options: Any) -> duckdb.DuckDBPyConnection:
        if path.endswith(".purging"):
            raise duckdb.IOException(f'IO Error: Cannot open file "{path}"')
        return opened(path, **options)

    monkeypatch.setattr("wowperf.lab.store.WAIT_SECONDS", 0.0)
    monkeypatch.setattr(duckdb, "connect", refusing_the_copy)

    with pytest.raises(StoreError, match="was left as it was.* Cannot open file"):
        purge(store, database)

    assert (files(store.root), pulls(database)) == (before, rows)
    assert sorted(path.name for path in database.parent.iterdir()) == ["lab.duckdb", "raw"]


def test_a_database_that_cannot_be_written_afresh_is_left_as_it_was_with_every_file(
    lab: tuple[RawStore, Path],
) -> None:
    """All or nothing: the rows go with the file that replaces it, and the raw files after. A
    table of the owner's own that refers to a kill refuses to let it go."""
    store, database = lab
    for sql in (
        "ALTER TABLE fights ADD PRIMARY KEY (report_code, fight_id)",
        "CREATE TABLE mine (code VARCHAR, fight INTEGER, "
        "FOREIGN KEY (code, fight) REFERENCES fights (report_code, fight_id))",
        f"INSERT INTO mine VALUES ('{ONE}', 22)",
    ):
        ask(database, sql)
    before, rows = files(store.root), pulls(database)

    with pytest.raises(StoreError, match="was left as it was.* foreign key") as raised:
        purge(store, database)

    # DuckDB's own message quotes the row it could not delete, its report's code included.
    assert ONE not in str(raised.value)
    assert (files(store.root), pulls(database)) == (before, rows)
    assert sorted(path.name for path in database.parent.iterdir()) == ["lab.duckdb", "raw"]

    ask(database, "DROP TABLE mine")
    purge(store, database)
    assert (files(store.root / "others"), pulls(database)) == ({}, [(CODE, 22), (CODE, 30)])


def test_what_a_purge_killed_while_writing_left_beside_the_database_goes(
    lab: tuple[RawStore, Path],
) -> None:
    store, database = lab
    for suffix in ("purging", "fresh"):
        database.with_name(f"{database.name}.{suffix}").write_bytes(b"half a file")

    purge(store, database)

    assert sorted(path.name for path in database.parent.iterdir()) == ["lab.duckdb", "raw"]


@pytest.mark.parametrize("encounter_id", [None, TWINS])
def test_a_report_open_elsewhere_stays_whole_and_the_same_purge_finishes(
    lab: tuple[RawStore, Path], encounter_id: int | None
) -> None:
    store, database = lab
    report = store.directory("others", ONE)
    before = files(report)

    with immovable(report), pytest.raises(StoreError, match="same command again") as raised:
        purge(store, database, encounter_id)

    assert ONE not in str(raised.value)
    assert files(report) == before
    assert TWINS in [each.encounter_id for each in read_holdings(store, database).bosses]

    purge(store, database, encounter_id)
    assert store.reports("others") == (() if encounter_id is None else (BOTH,))


def test_a_purge_of_everything_takes_what_no_report_code_names(
    lab: tuple[RawStore, Path],
) -> None:
    """A copy made by hand, a loose file, a board directory of another shape, and what a purge
    killed while it removed files had moved aside."""
    store, database = lab
    others = store.root / "others"
    shutil.copytree(others / ONE, others / f"{ONE} - Copy")
    (others / "loose.json").write_text("{}", encoding="utf-8")
    (others / "boards" / "odd").mkdir()
    (others / ".removed" / "0").mkdir(parents=True)
    (others / ".removed" / "0" / "Fights.json").write_text("{}", encoding="utf-8")

    assert read_holdings(store, database).size == sum(map(len, files(others).values()))
    purge(store, database)

    assert list(others.iterdir()) == []


def test_a_report_of_ours_that_was_loaded_as_theirs_is_named_to_be_loaded_again(
    lab: tuple[RawStore, Path],
) -> None:
    """Drawn from the board before it was fetched as ours: its rows were filed as another
    guild's, and go as such. A purge writes no row of ours, so it says which report to load."""
    store, database = lab
    kept, ours = rows_of(database, CODE), files(store.root / "ours")
    their_report(store, CODE, (22,))
    load_into(database, store, "others", CODE)
    assert (CODE, "others") in ask(database, "SELECT report_code, side FROM fights")

    assert purge(store, database).unloaded == (CODE,)

    assert (pulls(database), files(store.root / "ours")) == ([(CODE, 30)], ours)
    load_into(database, store, "ours", CODE)
    assert rows_of(database, CODE) == kept


def test_a_report_on_both_sides_that_is_loaded_as_ours_keeps_its_rows(
    lab: tuple[RawStore, Path],
) -> None:
    store, database = lab
    kept = rows_of(database, CODE)
    their_report(store, CODE, (22,))

    assert purge(store, database).unloaded == ()

    assert rows_of(database, CODE) == kept


def test_a_boss_whose_name_is_missing_is_held_without_one(lab: tuple[RawStore, Path]) -> None:
    store, database = lab
    database.unlink()
    shutil.rmtree(store.directory("others", BOTH))
    (store.directory("others", ONE) / "Fights.json").write_text(
        told([{"id": 22, "encounterID": TWINS, "name": None}]), encoding="utf-8"
    )

    assert [(each.encounter_id, each.boss) for each in read_holdings(store, database).bosses] == [
        (TWINS, None), (ULATEK, None)
    ]


def test_board_rows_left_in_the_database_alone_are_held(lab: tuple[RawStore, Path]) -> None:
    """They name reports of other guilds, whether or not a kill is loaded beside them."""
    store, database = lab
    shutil.rmtree(store.root / "others")
    ask(database, "DELETE FROM fights WHERE side = 'others'")

    assert [each.encounter_id for each in read_holdings(store, database).bosses] == [TWINS, ULATEK]

    purge(store, database)
    assert read_holdings(store, database) == ((), 0, 0)
    for table in BOARD_TABLES:
        assert ask(database, f"SELECT count(*) FROM {table}") == [(0,)]


def test_a_fight_list_that_cannot_be_opened_is_told_without_its_report(
    lab: tuple[RawStore, Path],
) -> None:
    store, database = lab
    fights = store.directory("others", ONE) / "Fights.json"
    fights.unlink()
    fights.mkdir()

    with pytest.raises(StoreError, match="A raw file of another guild could not be read") as raised:
        read_holdings(store, database)

    assert ONE not in str(raised.value)


def test_our_ability_names_stay_even_where_no_pull_of_ours_is_loaded(
    lab: tuple[RawStore, Path],
) -> None:
    store, database = lab
    second = store.root / "ours" / "ourSecond"
    shutil.copytree(store.root / "ours" / CODE, second)
    con = connect(database)
    try:
        con.execute(
            "INSERT INTO abilities (report_code, ability_id, name) VALUES ('ourSecond', 7, 'x')"
        )
    finally:
        con.close()

    purge(store, database)

    assert ask(database, "SELECT name FROM abilities WHERE report_code = 'ourSecond'") == [("x",)]


def test_a_database_of_another_version_is_said_to_need_deleting_first(
    lab: tuple[RawStore, Path],
) -> None:
    """Rebuilding it first, as a load advises, would load the kills this removes."""
    store, database = lab
    con = connect(database)
    try:
        con.execute("UPDATE lab_schema SET version = 1")
    finally:
        con.close()
    before = files(store.root)

    with pytest.raises(StoreError, match="Delete it, run this purge again, then"):
        purge(store, database)

    assert files(store.root) == before

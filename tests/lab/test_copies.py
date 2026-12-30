# ABOUTME: Behaviour tests for two copies of one report: what was read in each, and the two as one.
# ABOUTME: Each copy is a base's own, with some of its pulls or of its tables left out.

from collections.abc import Iterator

import pytest

from tests.lab.two_sides import BOTH, build_two_sides
from wowperf.lab import mechanics
from wowperf.lab.copies import READ, SILENT, Copy, has_all, held_copy, joined, read_parts
from wowperf.lab.database import Connection
from wowperf.lab.store import BOARD_TABLES, declared_tables, open_reading

OF_MECHANICS = {table for each in mechanics.MECHANICS for table in each.tables}
OF_REPORTS = {
    table: columns for table, columns in declared_tables().items() if table not in BOARD_TABLES
}
EVERY = {each.name for each in mechanics.MECHANICS}


@pytest.fixture(scope="module")
def con(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Connection]:
    opened = open_reading(build_two_sides(tmp_path_factory.mktemp("lab")) / "lab.duckdb")
    yield opened
    opened.close()


def of_both(*without: int, lacking: str = "") -> Copy:
    """The kills of one report of another guild, but for some, or for what a table holds."""
    tables = {table: columns for table, columns in OF_REPORTS.items() if table != lacking}
    return held_copy(BOTH, tables, EVERY, without)


def rows(con: Connection, copy: Copy) -> dict[str, list[tuple[object, ...]]]:
    found = {
        table: con.execute(f"SELECT * FROM ({query}) ORDER BY ALL").fetchall()
        for table, query in copy.rows.items()
    }
    return {table: each for table, each in found.items() if each}


def test_every_table_says_whether_it_tells_what_was_read() -> None:
    """A stream added later is listed on one side or the other, so that none is forgotten."""
    assert not set(READ) & SILENT
    assert set(READ) | SILENT == set(OF_REPORTS) - OF_MECHANICS


@pytest.mark.parametrize(
    ("one", "other", "expected"),
    [
        ({1: {("fights", ""): 1}}, {1: {("fights", ""): 1}}, True),
        ({1: {("fights", ""): 1}}, {}, True),
        ({1: {("fights", ""): 1}}, {2: {("fights", ""): 1}}, False),
        ({1: {("mechanic_pulls", "eggs"): 2}}, {1: {("mechanic_pulls", "eggs"): 1}}, True),
        ({1: {("mechanic_pulls", "eggs"): 1}}, {1: {("mechanic_pulls", "eggs"): 2}}, False),
        ({1: {("mechanic_pulls", "eggs"): 9}}, {1: {("mechanic_pulls", "other"): 1}}, False),
    ],
)
def test_a_copy_has_all_of_another_where_it_read_each_part_as_late(
    one: dict[int, dict[tuple[str, str], int]], other: dict[int, dict[tuple[str, str], int]],
    expected: bool,
) -> None:
    assert has_all(one, other) is expected


def test_a_copy_leaves_a_pull_out_of_every_table_but_the_spells_names(con: Connection) -> None:
    whole, less = rows(con, of_both()), rows(con, of_both(30))

    assert less["abilities"] == whole["abilities"]
    for table, every in whole.items():
        if table != "abilities":
            place = [name for name, _ in OF_REPORTS[table]].index("fight_id")
            assert less.get(table, []) == [row for row in every if row[place] != 30], table


def test_two_copies_with_a_pull_each_make_the_whole_report(con: Connection) -> None:
    here, there = of_both(30), of_both(22)

    both = joined(here, there, read_parts(con, here), read_parts(con, there))

    assert rows(con, both) == rows(con, of_both())


@pytest.mark.parametrize("poorer_here", [True, False])
def test_a_pull_comes_from_the_copy_that_read_more_of_it(
    con: Connection, poorer_here: bool
) -> None:
    whole, poorer = of_both(), of_both(lacking="upkeep_pulls")
    here, there = (poorer, whole) if poorer_here else (whole, poorer)

    both = joined(here, there, read_parts(con, here), read_parts(con, there))

    assert rows(con, both) == rows(con, whole)

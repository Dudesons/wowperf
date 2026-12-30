# ABOUTME: Whether a database holds a set of tables as they are declared, which decides a rebuild.
# ABOUTME: Columns and types count and their order does not, since rows are inserted by name.

from collections.abc import Iterator
from pathlib import Path

import duckdb
import pytest

from wowperf.storage.database import Connection, Tables, create_tables, holds

DECLARED: Tables = {
    "marks": (("report_code", "VARCHAR"), ("taken", "INTEGER")),
    "marks_late": (("quarters", "VARCHAR[]"),),
}


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    opened = duckdb.connect(str(tmp_path / "lab.duckdb"))
    try:
        create_tables(opened, DECLARED)
        yield opened
    finally:
        opened.close()


def test_a_database_holds_the_tables_it_was_just_given(con: Connection) -> None:
    assert holds(con, DECLARED)
    assert holds(con, {})


def test_the_order_of_the_columns_does_not_count(con: Connection) -> None:
    con.execute("DROP TABLE marks")
    con.execute("CREATE TABLE marks (taken INTEGER, report_code VARCHAR)")

    assert holds(con, DECLARED)


@pytest.mark.parametrize(
    "change",
    [
        "DROP TABLE marks_late",
        "ALTER TABLE marks DROP COLUMN taken",
        "ALTER TABLE marks ADD COLUMN ability BIGINT",
        "ALTER TABLE marks ALTER COLUMN taken TYPE BIGINT",
    ],
    ids=["a table missing", "a column missing", "a column more", "another type"],
)
def test_a_table_of_another_shape_is_not_held(con: Connection, change: str) -> None:
    con.execute(change)

    assert not holds(con, DECLARED)

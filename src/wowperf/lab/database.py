# ABOUTME: How the lab talks to DuckDB: a table's declaration, its rows, and rows read by name.
# ABOUTME: Names no table of its own, so the store and every mechanic declare theirs through it.

import json
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import duckdb

Column = tuple[str, str]
Tables = Mapping[str, tuple[Column, ...]]
"""Tables by name, each with its columns' names and types in the order they are declared."""

Row = dict[str, Any]
Connection = duckdb.DuckDBPyConnection
"""The database connection, named here so that tests need not import DuckDB."""

PULL_KEY: tuple[Column, ...] = (("report_code", "VARCHAR"), ("fight_id", "INTEGER"))
EVENT_KEY: tuple[Column, ...] = (*PULL_KEY, ("seq", "INTEGER"), ("ts", "BIGINT"))


def create_tables(con: Connection, tables: Tables) -> None:
    """Create each table the database does not hold; one it holds is left as it is."""
    for table, columns in tables.items():
        declared = ", ".join(f"{name} {kind}" for name, kind in columns)
        con.execute(f"CREATE TABLE IF NOT EXISTS {table} ({declared})")


def create_missing_tables(con: Connection, tables: Tables) -> None:
    """Create each table the database does not hold, empty and in this connection alone."""
    held = {
        name for (name,) in con.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
        ).fetchall()
    }
    for table, columns in tables.items():
        if table not in held:
            declared = ", ".join(f"{name} {kind}" for name, kind in columns)
            con.execute(f"CREATE TEMP TABLE {table} ({declared})")


def _made(temporary: bool) -> str:
    """How a view or a macro is made: in the database, or in this connection alone, where it
    answers in the place of the database's own of that name."""
    return "CREATE OR REPLACE TEMP" if temporary else "CREATE OR REPLACE"


def create_views(con: Connection, views: Mapping[str, str], *, temporary: bool = False) -> None:
    for name, body in views.items():
        con.execute(f"{_made(temporary)} VIEW {name} AS {body}")


def create_macros(
    con: Connection, macros: Mapping[str, tuple[str, str, str]], *, temporary: bool = False
) -> None:
    """Each a function that answers a table: its parameters, its body and its note."""
    for name, (parameters, body, _) in macros.items():
        con.execute(f"{_made(temporary)} MACRO {name}({parameters}) AS TABLE {body}")


def holds(con: Connection, tables: Tables) -> bool:
    """Whether the database holds every one of these tables with the columns declared here,
    names and types, in whatever order. A database attached beside it is another one."""
    found = con.execute(
        "SELECT table_name, column_name, data_type FROM information_schema.columns "
        "WHERE table_schema = 'main' AND table_catalog IN (current_database(), 'temp')"
    ).fetchall()
    held: dict[str, set[Column]] = {}
    for table, name, kind in found:
        held.setdefault(table, set()).add((name, kind))
    return all(held.get(table) == set(columns) for table, columns in tables.items())


def insert(con: Connection, table: str, columns: Sequence[Column], rows: Sequence[Row]) -> None:
    """Bulk-insert through a newline-delimited JSON file read with the declared types."""
    if not rows:
        return
    names = ", ".join(name for name, _ in columns)
    struct = ", ".join(f"'{name}': '{kind}'" for name, kind in columns)
    with tempfile.TemporaryDirectory() as directory:
        staging = Path(directory) / f"{table}.ndjson"
        with staging.open("w", encoding="utf-8") as stream:
            # Every column read by name, so that a mapper which forgets one fails
            # here rather than storing NULL for it.
            for row in rows:
                stream.write(json.dumps({name: row[name] for name, _ in columns}) + "\n")
        source = staging.as_posix().replace("'", "''")
        # Named on both sides, so that a table made in another column order, as
        # one made under an earlier schema may be, still receives each value in
        # its own column rather than by position.
        con.execute(
            f"INSERT INTO {table} ({names}) SELECT {names} FROM read_json('{source}', "
            f"format = 'newline_delimited', columns = {{{struct}}})"
        )


def records(con: Connection, sql: str, params: Sequence[object]) -> list[Row]:
    """Each row of a query as a dict keyed by its column names."""
    cursor = con.execute(sql, list(params))
    names = [column[0] for column in cursor.description or ()]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]

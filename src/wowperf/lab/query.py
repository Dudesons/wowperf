# ABOUTME: One read-only question to the lab's base: a single SELECT, its rows printed or written.
# ABOUTME: Also what the base holds, table by table and view by view, for whoever writes it.

from pathlib import Path
from typing import Any, NamedTuple

import duckdb

from wowperf.lab import mechanics
from wowperf.lab.database import Column, Connection
from wowperf.lab.store import POSITIONS_NOTE, StoreError, declared_tables
from wowperf.lab.views import VIEW_NOTES

FORMATS = {
    ".csv": "FORMAT csv, HEADER", ".json": "FORMAT json, ARRAY", ".parquet": "FORMAT parquet",
}
"""How an answer is written, by the extension of its file."""


class QueryRefused(StoreError):
    """A statement `lab query` does not run, or one the base could not answer."""


class Answer(NamedTuple):
    """The first rows of an answer, and whether it held more."""

    columns: tuple[str, ...]
    rows: list[tuple[Any, ...]]
    cut: bool


class Written(NamedTuple):
    """An answer written whole to a file: how many rows, and its columns."""

    rows: int
    columns: tuple[Column, ...]


class Relation(NamedTuple):
    """One table or one view of the base. `note` is empty for a table."""

    name: str
    is_view: bool
    note: str
    columns: tuple[Column, ...]


def one_select(sql: str) -> str:
    """The statement, or a `QueryRefused`: it takes one, and it only reads.

    DuckDB's own parser says so, and no base is open yet. It counts as a `SELECT` what only
    reads: `FROM fights`, `WITH`, `VALUES`, `DESCRIBE` and `SUMMARIZE` too.
    """
    try:
        statements = duckdb.extract_statements(sql)
    except duckdb.Error as error:
        raise QueryRefused(str(error)) from error
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise QueryRefused("lab query runs one statement, a SELECT or a WITH that reads")
    return sql


def file_format(out: Path) -> str:
    """How to write this file, or a `QueryRefused` naming the extensions there are."""
    try:
        return FORMATS[out.suffix.lower()]
    except KeyError:
        raise QueryRefused(f"{out} must end in one of {', '.join(FORMATS)}") from None


def read_answer(con: Connection, sql: str, limit: int) -> Answer:
    """The first `limit` rows of one statement's answer."""
    try:
        cursor = con.execute(sql)
        rows = cursor.fetchmany(limit + 1)
    except duckdb.Error as error:
        raise QueryRefused(str(error)) from error
    names = tuple(column[0] for column in cursor.description or ())
    return Answer(names, rows[:limit], len(rows) > limit)


def write_answer(con: Connection, sql: str, out: Path) -> Written:
    """Write one statement's whole answer to a file, in the format its extension names."""
    options = file_format(out)
    target = out.as_posix().replace("'", "''")
    try:
        # DuckDB finds `lab_query_answer` by its Python name, so the statement is never pasted
        # into another one, where a comment or a semicolon ending it would take the rest. A table
        # or a view of the base is found before a Python name, hence a name no table would have.
        lab_query_answer = con.sql(sql)
        copied = con.execute(
            f"COPY (FROM lab_query_answer) TO '{target}' ({options})"
        ).fetchone()
    except duckdb.Error as error:
        raise QueryRefused(str(error)) from error
    kinds = [str(kind) for kind in lab_query_answer.types]
    return Written(
        copied[0] if copied else 0, tuple(zip(lab_query_answer.columns, kinds, strict=True))
    )


def view_notes() -> dict[str, str]:
    """What each view of the lab holds, the mechanics' views included."""
    notes = {"positions": POSITIONS_NOTE, **VIEW_NOTES}
    for mechanic in mechanics.MECHANICS:
        notes.update(mechanic.view_notes)
    return notes


def relations(con: Connection) -> tuple[Relation, ...]:
    """Every table, then every view, by name, with its columns in their order. A table of the lab
    is one in the mirror too, where it is made of files (`mirror.py`)."""
    notes = view_notes()
    declared = declared_tables()
    views = {
        name
        for (name,) in con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'main' AND table_type = 'VIEW'"
        ).fetchall()
        if name not in declared
    }
    columns: dict[str, list[Column]] = {}
    for name, column, kind in con.execute(
        "SELECT table_name, column_name, data_type FROM information_schema.columns "
        "WHERE table_schema = 'main' ORDER BY table_name, ordinal_position"
    ).fetchall():
        columns.setdefault(name, []).append((column, kind))
    return tuple(
        Relation(name, name in views, notes.get(name, ""), tuple(columns[name]))
        for name in sorted(columns, key=lambda name: (name in views, name))
    )

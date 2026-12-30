# ABOUTME: One read-only question to the lab's base: a single SELECT, its rows printed or written.
# ABOUTME: Also what the base holds, its tables, its views and its functions, for whoever writes it.

from pathlib import Path
from typing import Any, NamedTuple

import duckdb

from wowperf.lab import mechanics
from wowperf.lab.listed_cooldowns import LISTED_NOTE
from wowperf.lab.questions import MACROS, QUESTION_NOTES
from wowperf.lab.store import POSITIONS_NOTE, declared_tables
from wowperf.lab.views import VIEW_NOTES
from wowperf.storage.database import Column, Connection
from wowperf.storage.opening import StoreError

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


class Function(NamedTuple):
    """One question of the base that takes a moment or a window, with the columns it answers."""

    name: str
    parameters: str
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


def _confine(con: Connection, out: Path | None = None) -> None:
    """Leave the connection the base and nothing else of the disk, for good: the statement that
    follows may come from someone else, and DuckDB reads any file named in a `SELECT`.

    `out` stays open to it, with the file DuckDB writes beside it before taking the place of one
    already there. So does any folder whoever opened the connection put in `allowed_directories`.
    A connection confined takes no other setting, this one's included: it answers one question.
    """
    if out is not None:
        allowed = (out, out.with_name(f"tmp_{out.name}"))
        con.execute("SET allowed_paths = $1", [[path.as_posix() for path in allowed]])
    con.execute("SET enable_external_access = false")
    con.execute("SET lock_configuration = true")


def read_answer(con: Connection, sql: str, limit: int) -> Answer:
    """The first `limit` rows of one statement's answer. The connection answers no other."""
    try:
        _confine(con)
        cursor = con.execute(sql)
        rows = cursor.fetchmany(limit + 1)
    except duckdb.Error as error:
        raise QueryRefused(str(error)) from error
    names = tuple(column[0] for column in cursor.description or ())
    return Answer(names, rows[:limit], len(rows) > limit)


def write_answer(con: Connection, sql: str, out: Path) -> Written:
    """Write one statement's whole answer to a file, in the format its extension names. The
    connection answers no other."""
    options = file_format(out)
    try:
        _confine(con, out)
        answer = con.sql(sql)
        # The statement is a parameter, never pasted into this one, where a comment or a semicolon
        # ending it would take the rest.
        copied = con.execute(
            f"COPY (FROM query($1)) TO $2 ({options})", [sql, out.as_posix()]
        ).fetchone()
    except duckdb.Error as error:
        raise QueryRefused(str(error)) from error
    kinds = [str(kind) for kind in answer.types]
    return Written(copied[0] if copied else 0, tuple(zip(answer.columns, kinds, strict=True)))


def view_notes() -> dict[str, str]:
    """What each view of the lab holds, the mechanics' views included."""
    notes = {
        "positions": POSITIONS_NOTE, "listed_cooldowns": LISTED_NOTE, **VIEW_NOTES, **QUESTION_NOTES
    }
    for mechanic in mechanics.MECHANICS:
        notes.update(mechanic.view_notes)
    return notes


def relations(con: Connection) -> tuple[Relation, ...]:
    """Every table, then every view, by name, with its columns in their order. A table of the lab
    is one in the mirror too, where it is made of files (`mirror.py`). Where the connection made its
    own of a name the base holds, its own is the one that answers, and the one told."""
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
        "WHERE table_schema = 'main' "
        "QUALIFY table_catalog = 'temp' "
        "OR NOT bool_or(table_catalog = 'temp') OVER (PARTITION BY table_name) "
        "ORDER BY table_name, ordinal_position"
    ).fetchall():
        columns.setdefault(name, []).append((column, kind))
    return tuple(
        Relation(name, name in views, notes.get(name, ""), tuple(columns[name]))
        for name in sorted(columns, key=lambda name: (name in views, name))
    )


def functions(con: Connection) -> tuple[Function, ...]:
    """Every function of the lab the connection holds, by name. One `open_reading` opened holds
    those the base was last given, and one `open_question` opened holds this code's."""
    held = {
        name
        for (name,) in con.execute(
            "SELECT function_name FROM duckdb_functions() "
            "WHERE function_type = 'table_macro' AND NOT internal"
        ).fetchall()
    }
    found = []
    for name in sorted(held & set(MACROS)):
        macro = MACROS[name]
        needed = ", ".join("NULL" for each in macro.parameters.split(", ") if ":=" not in each)
        described = con.execute(f"DESCRIBE SELECT * FROM {name}({needed})").fetchall()
        columns = tuple((column, kind) for column, kind, *_ in described)
        found.append(Function(name, macro.parameters, macro.note, columns))
    return tuple(found)

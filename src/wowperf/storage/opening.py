# ABOUTME: Opens a base of this project: made where it is missing, refused under another version.
# ABOUTME: Waits for a file another process holds, and can open one that nobody's question changes.

import hashlib
import re
import time
from collections.abc import Callable, Collection
from pathlib import Path
from typing import Any, NamedTuple, Protocol

import duckdb

from wowperf.storage.database import Connection, Tables, create_missing_tables, create_tables


class StoreError(Exception):
    """The database refused to open or to load. Carries DuckDB's own message."""


class SchemaOutdated(StoreError):
    """The database was made under another schema version than this code reads."""


class DatabaseUnavailable(StoreError):
    """The database file could not be opened, so nothing was read from it or written to it."""


HELD_ELSEWHERE = ("Cannot open file", "Could not set lock on file")
"""How DuckDB 2.0.1 begins its refusal of a file another process holds, on Windows and on Linux.
On Windows it then names that process only if it still holds the file by the time DuckDB looks,
so its name is no sign to go by. A file that is no database is refused in other words, and is not
worth waiting on."""

WAIT_SECONDS = 60.0
"""How long an opening waits for the file: loading one of our nights holds it some 35 s, and the
slowest question asked of the base took 7 s (measured 2026-12-28 on the owner's machine)."""

RETRY_SECONDS = 0.1

OFFLINE: dict[str, Any] = {
    "autoinstall_known_extensions": False, "autoload_known_extensions": False,
}
"""How a base is opened where a question written elsewhere runs. By default DuckDB answers `FROM
'https://...'` by downloading an extension into the user's home, loading it and making the
request, and a question is to do none of the three."""


class MakesViews(Protocol):
    """Makes every view and function of a base, in it or in this connection alone."""

    def __call__(self, con: Connection, *, temporary: bool = False) -> None: ...


class Blueprint(NamedTuple):
    """What one base holds and how it speaks of itself: the raid lab's, or the Mythic+ keys'.

    `tables` and `declared` are asked each time, since what they read may be another module's.
    `declared` is everything the code declares of the base, for the mark that says nothing is to
    be made (`_mark`)."""

    called: str
    """What a message calls the base, such as `lab database`."""
    maker: str
    """Who makes one, such as `the lab`."""
    versions: str
    """The table that records the schema version the base was made under."""
    version: int
    tables: Callable[[], Tables]
    declared: Callable[[], object]
    make_views: MakesViews
    outdated: Callable[[Path, int], str]
    """How to rebuild a base of another version."""
    missing: Callable[[Path], str]
    """What to do where there is no base."""
    writing: str
    """The command that may be holding the file, such as `wowperf lab load`."""
    unversioned: Callable[[Collection[str]], int | None] = lambda tables: None
    """The version of a base that records none, told from its tables, or None for a new one."""


def patiently(database: Path, opened: Callable[[], Connection]) -> Connection:
    """Open the database by `opened`, trying again while another process holds the file, up to
    `WAIT_SECONDS`; DuckDB's own refusal is raised after that, or at once for any other reason."""
    until = time.monotonic() + WAIT_SECONDS
    while True:
        try:
            return opened()
        except duckdb.IOException as error:
            held = database.is_file() and any(said in str(error) for said in HELD_ELSEWHERE)
            if not held or time.monotonic() >= until:
                raise
        time.sleep(RETRY_SECONDS)


def _schema_version(con: Connection, base: Blueprint) -> int | None:
    """The version the database was made under, or None for a new database."""
    tables = {
        name
        for (name,) in con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'main' AND table_type = 'BASE TABLE' "
            "AND table_catalog = current_database()"
        ).fetchall()
    }
    if base.versions in tables:
        row = con.execute(f"SELECT max(version) FROM {base.versions}").fetchone()
        return None if row is None or row[0] is None else int(row[0])
    return base.unversioned(tables)


_LEFT_OUT = re.compile(r"EXCLUDE \(([^)]*)\)")
"""The columns a view leaves out, as DuckDB writes the view back."""


def _settled(sql: str) -> str:
    """A view's text with the columns it leaves out in one order. DuckDB keeps them in none: on
    Linux it writes them back otherwise once the file has been read again."""
    return _LEFT_OUT.sub(lambda found: " ".join(sorted(found[1].split(", "))), sql)


def _mark(con: Connection, base: Blueprint) -> str:
    """What tells a database this code has nothing to make in: what the code declares, with the
    tables and views the database holds. Both, since a code that leaves no mark, or a hand, may
    have changed the database since.

    The functions it holds are left out: reading them costs more than the rest together, and a
    question, which alone asks them, makes its own."""
    held = con.execute(
        "SELECT table_name, sql FROM duckdb_tables() WHERE NOT internal UNION ALL "
        "SELECT view_name, sql FROM duckdb_views() WHERE NOT internal ORDER BY ALL"
    ).fetchall()
    settled = [(name, _settled(sql)) for name, sql in held]
    return hashlib.sha256(repr((base.declared(), settled)).encode("utf-8")).hexdigest()


def _marked(con: Connection, base: Blueprint) -> str | None:
    """The mark the last code to make this database's tables and views left in it."""
    row = con.execute(
        "SELECT comment FROM duckdb_tables() WHERE table_name = ? AND NOT internal",
        [base.versions],
    ).fetchone()
    return None if row is None else row[0]


def connect(path: Path, base: Blueprint) -> Connection:
    """Open a base, creating its tables and views where they are missing or are not those of
    this code (`_mark`).

    A database made under another schema version is refused with how to rebuild
    it. It is never deleted here: its owner may keep tables of their own in it.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    try:
        # One transaction for the whole setup: each statement left to commit alone waits for the
        # disk, some fifty times, and a setup cut short would leave a database made in part.
        con.execute("BEGIN TRANSACTION")
        found = _schema_version(con, base)
        if found is not None and found != base.version:
            raise SchemaOutdated(base.outdated(path, found))
        if found is None or _marked(con, base) != _mark(con, base):
            create_tables(con, base.tables())
            if found is None:
                con.execute(f"CREATE TABLE {base.versions} (version INTEGER)")
                con.execute(f"INSERT INTO {base.versions} VALUES (?)", [base.version])
            base.make_views(con)
            con.execute(f"COMMENT ON TABLE {base.versions} IS '{_mark(con, base)}'")
        con.execute("COMMIT")
    except BaseException:
        # An open connection holds the file's lock: one left behind by a failed
        # setup would lock every other process out for as long as it lived.
        con.close()
        raise
    return con


def open_base(database: Path, base: Blueprint) -> Connection:
    """`connect`, once no other process holds the file, with DuckDB's own refusal said as a
    `StoreError`: the file held for longer than `WAIT_SECONDS`, or no database at all."""
    try:
        return patiently(database, lambda: connect(database, base))
    except duckdb.Error as error:
        raise DatabaseUnavailable(
            f"The {base.called} at {database} could not be opened: {error}"
        ) from error


def open_reading(database: Path, base: Blueprint) -> Connection:
    """Open the database to read it alone, once no other process is writing it.

    Nothing is created: its tables and its views are those `connect` last made. One of another
    schema version is refused, as `connect` refuses it. What is asked of it cannot fetch anything
    from an address nor install an extension (`OFFLINE`).
    """
    if not database.is_file():
        raise DatabaseUnavailable(base.missing(database))
    try:
        con = patiently(
            database, lambda: duckdb.connect(str(database), read_only=True, config=OFFLINE)
        )
    except duckdb.Error as error:
        raise DatabaseUnavailable(
            f"The {base.called} at {database} could not be opened, and a `{base.writing}` may "
            f"be writing it: {error}"
        ) from error
    try:
        checked(con, database, base)
    except BaseException:
        con.close()
        raise
    return con


def checked(con: Connection, database: Path, base: Blueprint) -> None:
    """Refuse the database `con` is the current one of if it is no base of this kind, or was made
    under another schema version than this code reads. Nothing is written, and `con` is left
    open."""
    try:
        found = _schema_version(con, base)
    except duckdb.Error as error:
        raise DatabaseUnavailable(
            f"The schema version of the {base.called} at {database} could not be read: {error}"
        ) from error
    if found == base.version:
        return
    if found is None:
        raise DatabaseUnavailable(f"The database at {database} is not one {base.maker} made")
    raise SchemaOutdated(base.outdated(database, found))


def open_question(database: Path, base: Blueprint) -> Connection:
    """`open_reading`, with this code's own views and macros, and a table it declares and the
    database lacks, empty, as `connect` would have made them.

    They are this connection's alone, so that a question is answered by the rules of the code it
    is asked through, whatever code last wrote the database, and the file is left as it was."""
    con = open_reading(database, base)
    try:
        create_missing_tables(con, base.tables())
        base.make_views(con, temporary=True)
    except duckdb.Error as error:
        con.close()
        raise StoreError(
            f"The views of {base.maker} could not be made over the database at {database}: "
            f"{error}"
        ) from error
    return con

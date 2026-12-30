# ABOUTME: Changes a database by writing it afresh, so that no deleted row stays in its file.
# ABOUTME: The new file takes the old one's place in one move: whole, or not at all.

from collections.abc import Callable
from pathlib import Path

import duckdb


def _copy(database: Path, target: Path) -> None:
    """Write the database into a new file, every table and view of it, the owner's own
    included. The copy holds no trace of a row deleted before it."""
    con = duckdb.connect()
    try:
        for path, name, options in ((database, "held", " (READ_ONLY)"), (target, "copy", "")):
            quoted = path.as_posix().replace("'", "''")
            con.execute(f"ATTACH '{quoted}' AS {name}{options}")
        con.execute("COPY FROM DATABASE held TO copy")
    finally:
        con.close()


def rewrite(database: Path, change: Callable[[Path], None]) -> None:
    """Put a changed copy of this database in its place, in one move: until then it is not
    touched. `change` is given a copy to change, and that copy is copied again, since deleting
    rows leaves a file its size and their bytes in it. On any error the database is left as it
    was, both temporary files are removed and the error is let out."""
    working, fresh = (
        database.with_name(f"{database.name}.{suffix}") for suffix in ("purging", "fresh")
    )
    try:
        for path in (working, fresh):
            path.unlink(missing_ok=True)
        _copy(database, working)
        change(working)
        _copy(working, fresh)
        working.unlink()
        fresh.replace(database)
    except BaseException:
        for path in (working, fresh):
            path.unlink(missing_ok=True)
        raise

# ABOUTME: Changes a database by writing it afresh, so that no deleted row stays in its file.
# ABOUTME: The new file takes the old one's place in one move: whole, or not at all.

from collections.abc import Callable, Iterable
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
        # A small copy sits in its `.wal` until a checkpoint, and DuckDB 2.0.1 says nothing of
        # one that fails as the connection closes: asked for here, the failure raises.
        con.execute("CHECKPOINT copy")
    finally:
        con.close()


def _discard(paths: Iterable[Path]) -> None:
    """Remove these temporary files, each with the `.wal` DuckDB keeps beside it."""
    for path in paths:
        path.unlink(missing_ok=True)
        path.with_name(f"{path.name}.wal").unlink(missing_ok=True)


def rewrite(database: Path, change: Callable[[Path], None]) -> None:
    """Put a changed copy of this database in its place, in one move: until then it is not
    touched. `change` is given a copy to change, and that copy is copied again, since deleting
    rows leaves a file its size and their bytes in it. On any error the database is left as it
    was, both temporary files are removed and the error is let out."""
    working, fresh = (
        database.with_name(f"{database.name}.{suffix}") for suffix in ("purging", "fresh")
    )
    try:
        _discard((working, fresh))
        _copy(database, working)
        change(working)
        _copy(working, fresh)
        _discard((working,))
        fresh.replace(database)
    except BaseException:
        _discard((working, fresh))
        raise

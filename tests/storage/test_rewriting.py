# ABOUTME: A database changed by writing it afresh: whole, or left as it was.
# ABOUTME: Nothing is left beside it either way, not even what an earlier attempt left.

from pathlib import Path
from typing import Any

import duckdb
import pytest

from wowperf.storage.rewriting import rewrite


def a_base(tmp_path: Path) -> Path:
    database = tmp_path / "base.duckdb"
    con = duckdb.connect(str(database))
    try:
        con.execute("CREATE TABLE kept (name VARCHAR)")
        con.execute("INSERT INTO kept VALUES ('Emberkin'), ('Stonewake')")
    finally:
        con.close()
    return database


def names(database: Path) -> list[tuple[str]]:
    con = duckdb.connect(str(database), read_only=True)
    try:
        return con.execute("SELECT name FROM kept ORDER BY name").fetchall()
    finally:
        con.close()


def drop_one(database: Path) -> None:
    con = duckdb.connect(str(database))
    try:
        con.execute("DELETE FROM kept WHERE name = 'Stonewake'")
    finally:
        con.close()


def test_the_change_takes_the_place_of_the_database(tmp_path: Path) -> None:
    database = a_base(tmp_path)
    (tmp_path / "base.duckdb.purging").write_bytes(b"left by a process that was killed")
    (tmp_path / "base.duckdb.fresh").write_bytes(b"left by a process that was killed")
    (tmp_path / "base.duckdb.purging.wal").write_bytes(b"left by a process that was killed")
    (tmp_path / "base.duckdb.fresh.wal").write_bytes(b"left by a process that was killed")

    rewrite(database, drop_one)

    assert names(database) == [("Emberkin",)]
    assert [path.name for path in tmp_path.iterdir()] == ["base.duckdb"]


def test_the_log_a_change_leaves_beside_the_working_copy_goes_with_it(tmp_path: Path) -> None:
    database = a_base(tmp_path)

    def drop_without_checkpoint(working: Path) -> None:
        con = duckdb.connect(str(working))
        try:
            con.execute("PRAGMA disable_checkpoint_on_shutdown")
            con.execute("DELETE FROM kept WHERE name = 'Stonewake'")
        finally:
            con.close()
        assert working.with_name(f"{working.name}.wal").exists()

    rewrite(database, drop_without_checkpoint)

    assert names(database) == [("Emberkin",)]
    assert [path.name for path in tmp_path.iterdir()] == ["base.duckdb"]


def test_a_change_that_stops_leaves_the_database_as_it_was(tmp_path: Path) -> None:
    database = a_base(tmp_path)

    def stop_halfway(working: Path) -> None:
        drop_one(working)
        raise RuntimeError("stopped")

    with pytest.raises(RuntimeError, match="stopped"):
        rewrite(database, stop_halfway)

    assert names(database) == [("Emberkin",), ("Stonewake",)]
    assert [path.name for path in tmp_path.iterdir()] == ["base.duckdb"]


@pytest.mark.parametrize("copy", [1, 2], ids=["the working copy", "the fresh copy"])
def test_a_copy_that_cannot_reach_its_file_leaves_the_database_as_it_was(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, copy: int
) -> None:
    """As on a full disk. A small copy sits in its `.wal` until a checkpoint, and DuckDB says
    nothing of one that fails as the connection closes."""
    database = a_base(tmp_path)
    before = database.read_bytes()
    connect = duckdb.connect
    copies: list[duckdb.DuckDBPyConnection] = []

    def failing(*args: Any, **kwargs: Any) -> duckdb.DuckDBPyConnection:
        con = connect(*args, **kwargs)
        if not args:  # a copy is made by a connection to no file
            copies.append(con)
            if len(copies) == copy:
                con.execute("SET debug_checkpoint_abort = 'before_header'")
        return con

    monkeypatch.setattr(duckdb, "connect", failing)

    with pytest.raises(duckdb.Error):
        rewrite(database, drop_one)

    assert database.read_bytes() == before
    assert [path.name for path in tmp_path.iterdir()] == ["base.duckdb"]

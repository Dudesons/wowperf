# ABOUTME: A database changed by writing it afresh: whole, or left as it was.
# ABOUTME: Nothing is left beside it either way, not even what an earlier attempt left.

from pathlib import Path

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

    rewrite(database, drop_one)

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

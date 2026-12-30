# ABOUTME: Behaviour tests for two copies of one report: what was read in each, and the two as one.
# ABOUTME: Each copy is a base's own, with some of its pulls or of its tables left out.

from collections.abc import Iterator
from pathlib import Path

import duckdb
import pytest

from tests.lab.two_sides import BOTH, build_two_sides
from wowperf.lab import mechanics
from wowperf.lab.copies import (
    READ,
    SILENT,
    Copy,
    fetched_copy,
    has_all,
    held_copy,
    joined,
    read_parts,
)
from wowperf.lab.share import Shared
from wowperf.lab.store import BOARD_TABLES, declared_tables, open_reading
from wowperf.storage.database import Connection

OF_MECHANICS = {table for each in mechanics.MECHANICS for table in each.tables}
OF_REPORTS = {
    table: columns for table, columns in declared_tables().items() if table not in BOARD_TABLES
}
EVERY = {each.name for each in mechanics.MECHANICS}
EGGS = next(each for each in mechanics.MECHANICS if each.name == "eggs")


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


def bucket_night(root: Path, eggs_version: int) -> Copy:
    """The bucket's copy of a night of another guild's, whose one pull read the eggs at
    `eggs_version`, as a version of the mechanic that wrote it."""
    folder = f"others/{BOTH}/digest"
    file = root / folder / "mechanic_pulls.parquet"
    file.parent.mkdir(parents=True)
    duckdb.connect().execute(
        f"COPY (SELECT '{BOTH}' AS report_code, 22 AS fight_id, '{EGGS.name}' AS mechanic, "
        f"{eggs_version} AS version) TO '{file.as_posix()}' (FORMAT parquet)"
    )
    report = Shared(
        report_code=BOTH, side="others", digest="digest", folder=folder, pulls=1,
        encounters=(1,), mechanics={EGGS.name: eggs_version}, tables=("mechanic_pulls",),
    )
    return fetched_copy(root, report, ("mechanic_pulls",))


def our_eggs_at(version: int) -> Copy:
    """Our copy of the same night, its pull's eggs read at `version`."""
    return Copy({
        "mechanic_pulls": f"SELECT 22 AS fight_id, '{EGGS.name}' AS mechanic, {version} AS version"
    }, {EGGS.name})


def our_eggs_unread() -> Copy:
    """Our copy of the same night, with no row for the eggs."""
    return Copy({
        "mechanic_pulls": (
            f"SELECT 22 AS fight_id, '{EGGS.name}' AS mechanic, 1 AS version WHERE false"
        )
    }, {EGGS.name})


def test_a_bucket_copy_read_by_a_later_version_counts_that_part_only_when_every_row_is_asked(
    tmp_path: Path,
) -> None:
    """Without `every` a part another version read is left out, as a copy one draws rows from
    needs. Asked of a copy that is to be replaced whole, it counts, so that ours at the installed
    version is not taken for having all of it."""
    there = bucket_night(tmp_path, EGGS.version + 1)
    here = our_eggs_at(EGGS.version)
    con = duckdb.connect()

    assert read_parts(con, there) == {}
    counted = read_parts(con, there, every=True)
    assert counted == {22: {("mechanic_pulls", EGGS.name): EGGS.version + 1}}
    assert not has_all(read_parts(con, here), counted)


def test_a_bucket_copy_read_by_an_earlier_version_is_not_taken_for_all_of_ours_when_asked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The installed version is raised to 2 so that the earlier one is 1: at 0 every copy would
    have it, and the check would hold for no reason."""
    monkeypatch.setattr(EGGS, "version", 2)
    there = bucket_night(tmp_path, 1)
    here = our_eggs_unread()
    con = duckdb.connect()

    assert read_parts(con, there) == {}
    assert not has_all(read_parts(con, here), read_parts(con, there, every=True))

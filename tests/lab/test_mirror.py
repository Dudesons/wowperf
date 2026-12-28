# ABOUTME: Behaviour tests for an officer's mirror: the shared base read as the base itself is.
# ABOUTME: Every table and view is compared with the base's; then what is fetched, kept and dropped.

import json
import shutil
import sys
from collections.abc import Mapping
from pathlib import Path

import pytest
from obstore.store import LocalStore

from tests.lab.fixture import CODE
from tests.lab.two_sides import BOTH, ONE, build_two_sides
from wowperf.lab import mechanics
from wowperf.lab.bucket import Bucket, BucketError, BucketUnreachable
from wowperf.lab.database import Connection, insert
from wowperf.lab.mirror import bring_up_to_date, open_mirror
from wowperf.lab.query import relations
from wowperf.lab.share import export, withdraw
from wowperf.lab.store import (
    SCHEMA_VERSION,
    StoreError,
    connect,
    declared_tables,
    open_reading,
)
from wowperf.lab.views import VIEWS

TOP = f"v{SCHEMA_VERSION}"
VIEW_NAMES = ("positions", *VIEWS, *(view for m in mechanics.MECHANICS for view in m.views))


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The small lab of two sides, with a row in every table, and a bucket it was exported to."""
    root = build_two_sides(tmp_path_factory.mktemp("lab"))
    fill_empty_tables(root / "lab.duckdb")
    send(root / "lab.duckdb", Bucket(LocalStore(str(root / "bucket"), mkdir=True)))
    return root


@pytest.fixture
def lab(built: Path, tmp_path: Path) -> Path:
    """A copy of both for one test to change, in a folder whose name holds a quote."""
    root = tmp_path / "l'atelier"
    shutil.copytree(built, root, ignore=shutil.ignore_patterns("raw"))
    return root


ANY = {
    "VARCHAR": "any", "VARCHAR[]": ["any"], "INTEGER": 7, "BIGINT": 8, "DOUBLE": 0.5,
    "BOOLEAN": True,
}


def fill_empty_tables(database: Path) -> None:
    """One row of our pull 22 in each table the fixture's pulls leave empty, whatever it says:
    a table empty on both sides would read the same however it was shared."""
    con = connect(database)
    try:
        for table, columns in declared_tables().items():
            if con.execute(f"SELECT count(*) FROM {table}").fetchone() == (0,):
                row = {name: ANY[kind] for name, kind in columns}
                insert(con, table, columns, [{**row, "report_code": CODE, "fight_id": 22}])
    finally:
        con.close()


def send(database: Path, bucket: Bucket) -> None:
    con = open_reading(database)
    try:
        export(con, bucket)
    finally:
        con.close()


def shared(lab: Path) -> Bucket:
    return Bucket(LocalStore(str(lab / "bucket")))


class Unanswering(Bucket):
    """A bucket out of reach, as with no connection."""

    def read(self, name: str) -> bytes | None:
        raise BucketUnreachable("The bucket did not answer")


def content(con: Connection, name: str) -> tuple[list[tuple[str, str]], list[str]]:
    """A table's or a view's columns with their types, and its rows in no order."""
    cursor = con.execute(f"SELECT * FROM {name}")
    columns = [(column[0], str(column[1])) for column in cursor.description or ()]
    return columns, sorted(repr(row) for row in cursor.fetchall())


def rows(root: Path, bucket: Bucket, sql: str) -> list[tuple[object, ...]]:
    con = open_mirror(root, bring_up_to_date(bucket, root).manifest)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def folders(root: Path) -> set[str]:
    return {
        path.parent.relative_to(root).as_posix().rpartition("/")[0]
        for path in root.rglob("*.parquet")
    }


def test_every_table_and_view_reads_as_it_does_in_the_base(lab: Path) -> None:
    root = lab / "mirror"
    mirror = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
    base = open_reading(lab / "lab.duckdb")
    try:
        for name in (*declared_tables(), *VIEW_NAMES):
            assert content(mirror, name) == content(base, name), name
        # What the comparison above would pass on, were both sides empty.
        assert [name for name in declared_tables() if not content(base, name)[1]] == []
    finally:
        mirror.close()
        base.close()


def test_the_schema_reads_the_same_on_both_sides(lab: Path) -> None:
    root = lab / "mirror"
    mirror = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
    base = open_reading(lab / "lab.duckdb")
    try:
        assert relations(mirror) == tuple(
            relation for relation in relations(base) if relation.name != "lab_schema"
        )
    finally:
        mirror.close()
        base.close()


def test_a_mirror_up_to_date_fetches_nothing(lab: Path) -> None:
    first = bring_up_to_date(shared(lab), lab / "mirror")
    again = bring_up_to_date(shared(lab), lab / "mirror")

    # Three reports and the boards.
    assert (first.fetched, again.fetched) == (4, 0)
    assert not again.offline


def test_a_report_sent_again_is_read_with_its_new_rows_alone(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    con = connect(lab / "lab.duckdb")
    con.execute("UPDATE fights SET boss_name = 'Renamed' WHERE report_code = ?", [ONE])
    con.close()
    send(lab / "lab.duckdb", shared(lab))

    mirrored = bring_up_to_date(shared(lab), root)

    assert mirrored.fetched == 1
    assert rows(
        root, shared(lab), f"SELECT boss_name FROM fights WHERE report_code = '{ONE}'"
    ) == [("Renamed",)]


def test_a_report_taken_back_is_dropped_before_anything_is_read(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    assert folders(root) == {
        f"{TOP}/ours/{CODE}", f"{TOP}/others/{BOTH}", f"{TOP}/others/{ONE}", f"{TOP}/board",
    }
    withdraw(shared(lab))

    assert rows(root, shared(lab), "SELECT DISTINCT side FROM fights") == [("ours",)]
    assert folders(root) == {f"{TOP}/ours/{CODE}"}
    assert rows(root, shared(lab), "SELECT count(*) FROM guild_first_kills") == [(0,)]


def test_the_mirror_of_another_schema_version_goes_too(lab: Path) -> None:
    root = lab / "mirror"
    former = root / f"v{SCHEMA_VERSION - 1}" / "others" / BOTH / "abc"
    former.mkdir(parents=True)
    (former / "fights.parquet").write_bytes(b"rows")

    bring_up_to_date(shared(lab), root)

    assert [path.name for path in root.iterdir()] == [TOP]


def test_a_fetch_stopped_partway_is_fetched_again_whole(lab: Path) -> None:
    root = lab / "mirror"

    class Stopping(Bucket):
        def fetch(self, files: object) -> None:
            for path in dict(files).values():  # type: ignore[call-overload]
                path.write_bytes(b"half")
                raise BucketUnreachable("The bucket did not answer")

    with pytest.raises(BucketUnreachable):
        bring_up_to_date(Stopping(LocalStore(str(lab / "bucket"))), root)

    assert rows(root, shared(lab), "SELECT count(*) FROM fights") == [(5,)]


def test_a_mirror_half_brought_up_to_date_is_not_read_as_if_it_were_whole(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    con = connect(lab / "lab.duckdb")
    con.execute("UPDATE fights SET boss_name = 'Renamed' WHERE report_code = ?", [ONE])
    con.close()
    send(lab / "lab.duckdb", shared(lab))

    class Falling(Bucket):
        def fetch(self, files: object) -> None:
            raise BucketUnreachable("The bucket did not answer")

    with pytest.raises(BucketUnreachable):
        bring_up_to_date(Falling(LocalStore(str(lab / "bucket"))), root)

    with pytest.raises(BucketUnreachable):
        bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), root)


def test_a_mirror_up_to_date_is_not_written_again(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    before = {path: path.stat().st_mtime_ns for path in root.rglob("*")}

    bring_up_to_date(shared(lab), root)

    assert {path: path.stat().st_mtime_ns for path in root.rglob("*")} == before


def test_a_mirror_is_read_as_it_stands_where_the_bucket_does_not_answer(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    unanswering = Unanswering(LocalStore(str(lab / "bucket")))

    mirrored = bring_up_to_date(unanswering, root)

    assert mirrored.offline
    assert rows(root, unanswering, "SELECT count(*) FROM fights") == [(5,)]


def test_with_no_mirror_yet_a_bucket_that_does_not_answer_is_an_error(lab: Path) -> None:
    with pytest.raises(BucketUnreachable):
        bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), lab / "mirror")


def test_a_bucket_without_this_schema_version_names_those_it_has(lab: Path) -> None:
    (lab / "bucket" / TOP).rename(lab / "bucket" / "v9")

    with pytest.raises(BucketError, match=f"schema version {SCHEMA_VERSION}.* it holds: 9"):
        bring_up_to_date(shared(lab), lab / "mirror")


def test_an_empty_bucket_says_it_holds_none(lab: Path, tmp_path: Path) -> None:
    empty = Bucket(LocalStore(str(tmp_path / "empty"), mkdir=True))

    with pytest.raises(BucketError, match="it holds: none"):
        bring_up_to_date(empty, lab / "mirror")


def test_a_mechanic_s_rows_of_another_version_are_left_out(
    lab: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    eggs = next(mechanic for mechanic in mechanics.MECHANICS if "eggs" in mechanic.tables)
    root = lab / "mirror"
    assert rows(root, shared(lab), "SELECT count(*) > 0 FROM eggs") == [(True,)]

    monkeypatch.setattr(eggs, "version", 99)

    assert rows(root, shared(lab), "SELECT count(*) FROM eggs") == [(0,)]
    assert rows(root, shared(lab), "SELECT count(*) FROM fights") == [(5,)]


def former_report(root: Path) -> Path:
    """A folder of a report the manifest does not name, as one taken back leaves behind."""
    former = root / TOP / "others" / "gone" / "abc"
    former.mkdir(parents=True)
    (former / "fights.parquet").write_bytes(b"rows")
    return former


def test_a_report_taken_back_leaves_no_folder_that_names_it(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    withdraw(shared(lab))

    bring_up_to_date(shared(lab), root)

    assert sorted(path.name for path in (root / TOP).iterdir()) == ["manifest.json", "ours"]


def test_a_report_taken_back_that_cannot_be_removed_is_not_read(
    lab: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    withdraw(shared(lab))

    def held(path: Path) -> None:
        raise PermissionError(13, "Access is denied", str(path))

    with monkeypatch.context() as patched:
        patched.setattr(shutil, "rmtree", held)
        with pytest.raises(StoreError, match="Access is denied") as refused:
            bring_up_to_date(shared(lab), root)
    assert BOTH not in str(refused.value) and ONE not in str(refused.value)
    with pytest.raises(BucketUnreachable):
        bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), root)

    assert rows(root, shared(lab), "SELECT DISTINCT side FROM fights") == [("ours",)]
    assert folders(root) == {f"{TOP}/ours/{CODE}"}


def test_a_stray_file_inside_a_version_takes_no_named_folder_with_it(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    strays = [root / TOP / "stray.parquet", root / TOP / "others" / "stray.parquet"]
    for stray in strays:
        stray.write_bytes(b"rows")
    (root / TOP / "manifest.json").unlink()

    assert rows(root, shared(lab), "SELECT count(*) FROM fights") == [(5,)]
    assert not [stray for stray in strays if stray.exists()]


def test_a_stray_file_at_the_mirror_s_root_is_left_where_it_is(lab: Path) -> None:
    root = lab / "mirror"
    root.mkdir()
    (root / "answer.csv").write_text("an officer's own", encoding="utf-8")

    assert rows(root, shared(lab), "SELECT count(*) FROM fights") == [(5,)]
    assert (root / "answer.csv").read_text(encoding="utf-8") == "an officer's own"


def test_a_file_where_the_version_s_folder_goes_is_removed(lab: Path) -> None:
    root = lab / "mirror"
    root.mkdir()
    (root / TOP).write_bytes(b"not a folder")

    assert rows(root, shared(lab), "SELECT count(*) FROM fights") == [(5,)]


def linked(link: Path, target: Path) -> None:
    """A link to a folder: on Windows a junction, which takes no privilege."""
    if sys.platform == "win32":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


@pytest.mark.parametrize(
    "where", [f"v{SCHEMA_VERSION - 1}", TOP, f"{TOP}/others", f"{TOP}/others/gone"]
)
def test_a_link_out_of_the_mirror_is_removed_and_never_followed(lab: Path, where: str) -> None:
    root, outside = lab / "mirror", lab / "outside"
    (outside / "sub").mkdir(parents=True)
    kept = [outside / "mine.parquet", outside / "sub" / "mine.parquet"]
    for file in kept:
        file.write_bytes(b"mine")
    (root / where).parent.mkdir(parents=True, exist_ok=True)
    linked(root / where, outside)

    assert rows(root, shared(lab), "SELECT count(*) FROM fights") == [(5,)]

    assert sorted(path for path in outside.rglob("*")) == sorted([*kept, outside / "sub"])


def test_a_folder_that_lacks_a_file_is_fetched_again(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    [file] = (root / TOP / "others" / ONE).glob("*/fights.parquet")
    file.unlink()

    assert bring_up_to_date(shared(lab), root).fetched == 1
    assert file.is_file()


def test_a_file_that_cannot_be_written_is_said_in_the_lab_s_words(lab: Path) -> None:
    class Full(Bucket):
        def fetch(self, files: Mapping[str, Path]) -> None:
            raise OSError(28, "No space left on device")

    with pytest.raises(StoreError, match="No space left on device"):
        bring_up_to_date(Full(LocalStore(str(lab / "bucket"))), lab / "mirror")


KEPT_UNREADABLE = {
    "half written": b'{"reports": [{"report_code": "' + ONE.encode(),
    "another shape": json.dumps({"reports": ONE}).encode(),
}


@pytest.mark.parametrize("content_", KEPT_UNREADABLE.values(), ids=KEPT_UNREADABLE)
def test_a_kept_manifest_that_cannot_be_read_is_written_again(lab: Path, content_: bytes) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    (root / TOP / "manifest.json").write_bytes(content_)

    assert bring_up_to_date(shared(lab), root).fetched == 0
    assert bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), root).offline


@pytest.mark.parametrize("content_", KEPT_UNREADABLE.values(), ids=KEPT_UNREADABLE)
def test_a_kept_manifest_that_cannot_be_read_asks_for_a_connection(
    lab: Path, content_: bytes
) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    (root / TOP / "manifest.json").write_bytes(content_)

    with pytest.raises(StoreError, match="cannot be read.*with a connection") as refused:
        bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), root)
    assert ONE not in str(refused.value)


class Stopped(Exception):
    """A run cut at one of its calls to the bucket."""


class Stopping(Bucket):
    """Counts the calls, and stops at the n-th: before it, or with half its files fetched."""

    def __init__(self, folder: Path, stop_at: int) -> None:
        super().__init__(LocalStore(str(folder)))
        self._calls, self._stop_at = 0, stop_at

    def read(self, name: str) -> bytes | None:
        self._calls += 1
        if self._calls == self._stop_at:
            raise Stopped
        return super().read(name)

    def fetch(self, files: Mapping[str, Path]) -> None:
        self._calls += 1
        if self._calls == self._stop_at:
            super().fetch(dict(list(files.items())[: len(files) // 2]))
            raise Stopped
        super().fetch(files)


@pytest.mark.parametrize(("run", "calls"), [("first", 5), ("changed", 2)])
def test_a_fetch_stopped_at_any_call_is_finished_by_the_next(
    lab: Path, tmp_path: Path, run: str, calls: int
) -> None:
    start = tmp_path / "start"
    if run == "changed":
        bring_up_to_date(shared(lab), start)
        con = connect(lab / "lab.duckdb")
        con.execute("UPDATE fights SET boss_name = 'Renamed' WHERE report_code = ?", [ONE])
        con.close()
        send(lab / "lab.duckdb", shared(lab))
    base = open_reading(lab / "lab.duckdb")
    wanted = content(base, "fights")
    base.close()

    stopped = 0
    for call in range(1, calls + 2):
        root = tmp_path / f"cut{call}"
        if start.is_dir():
            shutil.copytree(start, root)
        try:
            bring_up_to_date(Stopping(lab / "bucket", call), root)
        except Stopped:
            stopped += 1
        mirror = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
        assert content(mirror, "fights") == wanted, call
        mirror.close()
        assert not list(root.rglob("*.partial")), call
        assert len(folders(root)) == 4, call

    assert stopped == calls

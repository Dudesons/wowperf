# ABOUTME: Behaviour tests for an officer's mirror: the shared base read as the base itself is.
# ABOUTME: Every table and view is compared with the base's; then what is fetched, kept and dropped.

import json
import shutil
import stat
import sys
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import duckdb
import pytest
from obstore.store import LocalStore

from tests.lab.fixture import CODE
from tests.lab.folder_bucket import FolderBucket
from tests.lab.links import linked
from tests.lab.rows import put
from tests.lab.two_sides import BOTH, ONE, build_two_sides
from tests.lab.view_names import LAB_VIEWS
from wowperf.lab import mechanics
from wowperf.lab.bucket import Bucket, BucketError, BucketUnreachable
from wowperf.lab.export import export
from wowperf.lab.mirror import (
    bring_up_to_date,
    drawing_from_mirror,
    drop_theirs,
    open_mirror,
    reading_mirror,
    theirs_in,
)
from wowperf.lab.query import functions, relations
from wowperf.lab.raw_store import RawStore
from wowperf.lab.share import change_manifest, withdraw
from wowperf.lab.store import SCHEMA_VERSION, connect, declared_tables, open_reading
from wowperf.storage.database import Connection, insert
from wowperf.storage.opening import StoreError
from wowperf.storage.question import QueryRefused, read_answer, write_answer

TOP = f"v{SCHEMA_VERSION}"


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The small lab of two sides, with a row in every table, and a bucket it was exported to."""
    root = build_two_sides(tmp_path_factory.mktemp("lab"))
    fill_empty_tables(root / "lab.duckdb")
    send(root / "lab.duckdb", FolderBucket(LocalStore(str(root / "bucket"), mkdir=True)))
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
        # The fixture's kills name no phase and press no listed cooldown, and a view reads each:
        # actor 12 is a Protection warrior, and 97462 their Rallying Cry.
        put(con, "phase_windows", {
            "report_code": CODE, "fight_id": 22, "seq": 0, "phase_id": 1, "start_ms": 1_000,
        })
        put(con, "casts", {
            "report_code": CODE, "fight_id": 22, "seq": 9_000, "ts": 2_000, "event_type": "cast",
            "source_id": 12, "ability_id": 97_462,
        })
    finally:
        con.close()


def send(database: Path, bucket: Bucket) -> None:
    con = open_reading(database)
    try:
        export(con, bucket, database.parent / ".sending", RawStore(database.parent / "raw"))
    finally:
        con.close()


def shared(lab: Path) -> Bucket:
    return FolderBucket(LocalStore(str(lab / "bucket")))


class Unanswering(FolderBucket):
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
        for name in (*declared_tables(), *LAB_VIEWS):
            assert content(mirror, name) == content(base, name), name
        # What the comparison above would pass on, were both sides empty.
        assert [name for name in declared_tables() if not content(base, name)[1]] == []
    finally:
        mirror.close()
        base.close()


@pytest.mark.parametrize("asked", ["player_places_at(5_000)", "lowest_life(0, 20_000)"])
def test_a_question_with_a_moment_reads_as_it_does_in_the_base(lab: Path, asked: str) -> None:
    root = lab / "mirror"
    mirror = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
    base = open_reading(lab / "lab.duckdb")
    try:
        assert content(mirror, asked) == content(base, asked)
        assert content(base, asked)[1]
        assert functions(mirror) == functions(base) != ()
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

    class Stopping(FolderBucket):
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

    class Falling(FolderBucket):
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
    empty = FolderBucket(LocalStore(str(tmp_path / "empty"), mkdir=True))

    with pytest.raises(BucketError, match="it holds: none"):
        bring_up_to_date(empty, lab / "mirror")


def emptied(lab: Path) -> Bucket:
    """The bucket as a purge leaves it where nobody sent a night of ours: this version's manifest
    is there, and names nothing."""
    bucket = shared(lab)
    change_manifest(bucket, SCHEMA_VERSION, lambda manifest: manifest.model_copy(update={
        "reports": manifest.theirs()
    }))
    return bucket


def test_a_manifest_that_names_nothing_is_no_base_to_read(lab: Path) -> None:
    withdraw(emptied(lab))

    with pytest.raises(
        BucketError, match=f"holds no base of schema version {SCHEMA_VERSION}.* it holds: none"
    ):
        bring_up_to_date(shared(lab), lab / "mirror")


def test_a_mirror_of_what_a_purge_emptied_loses_its_kills_and_is_not_read(lab: Path) -> None:
    root = lab / "mirror"
    bucket = emptied(lab)
    bring_up_to_date(bucket, root)
    assert folders(root)
    withdraw(bucket)

    with pytest.raises(BucketError, match="holds no base of schema version"):
        bring_up_to_date(bucket, root)

    assert folders(root) == set()
    # Nor is it an empty base once the bucket is out of reach.
    with pytest.raises(BucketUnreachable, match="held no base of schema version"):
        bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), root)


def test_kill_boards_alone_are_a_base_to_read(lab: Path) -> None:
    change_manifest(shared(lab), SCHEMA_VERSION, lambda manifest: manifest.model_copy(update={
        "reports": ()
    }))

    kills = "SELECT count(*) > 0 FROM guild_first_kills"
    assert rows(lab / "mirror", shared(lab), kills) == [(True,)]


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

    def held(path: Path, **_: object) -> None:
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
    class Full(FolderBucket):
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


class Stopping(FolderBucket):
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
        # A stop at the manifest's reading leaves the mirror as it was; a later one is marked.
        unanswering = Unanswering(LocalStore(str(lab / "bucket")))
        if 1 < call <= calls:
            assert (root / f"{TOP}.unfinished").exists(), call
            with pytest.raises(StoreError, match="with a connection"):
                bring_up_to_date(unanswering, root)
        elif call == 1 and run == "first":
            with pytest.raises(BucketUnreachable):
                bring_up_to_date(unanswering, root)
        else:
            assert bring_up_to_date(unanswering, root).offline, call
        mirror = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
        assert content(mirror, "fights") == wanted, call
        mirror.close()
        assert not list(root.rglob("*.partial")), call
        assert len(folders(root)) == 4, call
        assert not (root / f"{TOP}.unfinished").exists(), call

    assert stopped == calls


def test_a_folder_at_the_root_that_is_no_version_s_is_left(lab: Path) -> None:
    root = lab / "mirror"
    strays = [root / name / "2026" / "me.jpg" for name in ("photos", "v9-notes", "vault")]
    for stray in strays:
        stray.parent.mkdir(parents=True)
        stray.write_bytes(b"mine")

    assert rows(root, shared(lab), "SELECT count(*) FROM fights") == [(5,)]
    assert [stray.read_bytes() for stray in strays] == [b"mine"] * 3


def test_a_mirror_s_folder_that_is_a_link_is_refused_and_nothing_behind_it_touched(
    lab: Path,
) -> None:
    root, outside = lab / "mirror", lab / "outside"
    kept = [outside / "v1" / "mine.parquet", outside / TOP / "manifest.json"]
    for file in kept:
        file.parent.mkdir(parents=True)
        file.write_bytes(b"mine")
    linked(root, outside)

    for bucket in (shared(lab), Unanswering(LocalStore(str(lab / "bucket")))):
        with pytest.raises(StoreError, match="is a link"):
            bring_up_to_date(bucket, root)

    assert sorted(path for path in outside.rglob("*") if path.is_file()) == sorted(kept)
    assert [file.read_bytes() for file in kept] == [b"mine"] * 2


def test_a_mirror_s_folder_that_is_a_file_is_refused(lab: Path) -> None:
    root = lab / "mirror"
    root.write_bytes(b"mine")

    with pytest.raises(StoreError, match="is a file"):
        bring_up_to_date(shared(lab), root)

    assert root.read_bytes() == b"mine"


def test_a_version_s_folder_that_is_a_link_keeps_the_manifest_behind_it(lab: Path) -> None:
    root, outside = lab / "mirror", lab / "outside"
    outside.mkdir()
    (outside / "manifest.json").write_bytes(b"mine")
    root.mkdir()
    linked(root / TOP, outside)

    assert rows(root, shared(lab), "SELECT count(*) FROM fights") == [(5,)]
    assert (outside / "manifest.json").read_bytes() == b"mine"


@contextmanager
def held(file: Path) -> Iterator[None]:
    """Keep a file from being removed: Windows does while it is open, elsewhere its folder is
    closed to writing."""
    if sys.platform == "win32":
        with file.open("rb"):
            yield
    else:
        mode = file.parent.stat().st_mode
        file.parent.chmod(0o500)
        try:
            yield
        finally:
            file.parent.chmod(mode)


@pytest.mark.parametrize("kept_open", ["manifest.json", "the board's file"])
def test_a_report_taken_back_goes_whatever_else_is_held(lab: Path, kept_open: str) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    [board] = (root / TOP / "board").glob("*/partitions.parquet")
    file = root / TOP / "manifest.json" if kept_open == "manifest.json" else board
    withdraw(shared(lab))

    with held(file), pytest.raises(StoreError, match="could not be brought up to date"):
        bring_up_to_date(shared(lab), root)

    assert not list((root / TOP / "others").rglob("*.parquet"))
    unanswering = Unanswering(LocalStore(str(lab / "bucket")))
    if kept_open == "manifest.json":
        with pytest.raises(StoreError, match="with a connection") as refused:
            bring_up_to_date(unanswering, root)
        assert BOTH not in str(refused.value) and ONE not in str(refused.value)
    else:
        with pytest.raises(BucketUnreachable):
            bring_up_to_date(unanswering, root)
    assert rows(root, shared(lab), "SELECT DISTINCT side FROM fights") == [("ours",)]


def test_an_offline_mirror_that_lacks_a_file_is_refused(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    [file] = (root / TOP / "others" / ONE).glob("*/fights.parquet")
    file.unlink()

    with pytest.raises(StoreError, match="lacks.*with a connection") as refused:
        bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), root)
    assert ONE not in str(refused.value)


def their_fights(root: Path) -> Path:
    [file] = (root / TOP / "others" / BOTH).glob("*/fights.parquet")
    return file


DAMAGED = rf"file of the mirror at .* is missing or damaged: remove the folder .*{TOP} and ask"


@pytest.mark.parametrize("damage", ["the first file of a table is no Parquet", "a file is gone"])
def test_a_damaged_file_is_said_without_the_report_it_is_of(lab: Path, damage: str) -> None:
    root = lab / "mirror"
    manifest = bring_up_to_date(shared(lab), root).manifest
    if damage == "a file is gone":
        their_fights(root).unlink()
    else:
        # DuckDB reads the first file of a list at the opening, and ours come first.
        [first] = (root / TOP / "ours" / CODE).glob("*/fights.parquet")
        first.write_bytes(b"not Parquet at all, by any reading")

    with pytest.raises(StoreError, match=DAMAGED) as refused:
        open_mirror(root, manifest)

    assert not [code for code in (CODE, BOTH, ONE) if code in str(refused.value)]
    assert isinstance(refused.value.__cause__, duckdb.Error)


@pytest.mark.parametrize("damage", ["gone", "cut short"])
def test_a_file_damaged_after_the_opening_is_said_the_same(lab: Path, damage: str) -> None:
    root = lab / "mirror"
    con = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
    try:
        if damage == "gone":
            their_fights(root).unlink()
        else:
            their_fights(root).write_bytes(b"not Parquet at all, by any reading")

        with pytest.raises(StoreError, match=DAMAGED) as refused:
            with reading_mirror(con, root):
                con.execute("SELECT * FROM fights").fetchall()
    finally:
        con.close()

    assert BOTH not in str(refused.value) and ONE not in str(refused.value)
    assert isinstance(refused.value.__cause__, duckdb.Error)


def test_an_error_that_names_no_file_of_the_mirror_is_left_as_it_is(lab: Path) -> None:
    root = lab / "mirror"
    con = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
    try:
        with pytest.raises(duckdb.CatalogException), reading_mirror(con, root):
            con.execute("SELECT * FROM nothing")
    finally:
        con.close()


def naming_a_file(root: Path) -> str:
    return f'Cannot open file "{root.as_posix()}/{TOP}/others/{BOTH}/1/fights.parquet": in use'


@pytest.mark.parametrize("kind", [duckdb.IOException, StoreError])
def test_a_page_is_told_of_a_file_of_a_whole_mirror_without_its_name(
    lab: Path, kind: type[Exception]
) -> None:
    root = lab / "mirror"
    con = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
    try:
        with pytest.raises(StoreError) as refused, drawing_from_mirror(con, root):
            raise kind(naming_a_file(root).replace("/", "\\"))
    finally:
        con.close()

    assert str(refused.value) == (
        f"A file of the mirror at {root} could not be read: ask again, or keep to the local base "
        "with --source local"
    )
    assert isinstance(refused.value.__cause__, kind)


def test_a_page_is_told_of_any_other_error_of_duckdb_as_one_of_the_shared_base(lab: Path) -> None:
    root = lab / "mirror"
    con = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
    try:
        with pytest.raises(StoreError, match="^Reading the shared base failed: .*nothing") as said:
            with drawing_from_mirror(con, root):
                con.execute("SELECT * FROM nothing")
    finally:
        con.close()

    assert isinstance(said.value.__cause__, duckdb.CatalogException)


def test_a_page_is_told_any_other_refusal_as_it_is(lab: Path) -> None:
    root = lab / "mirror"
    refusal = StoreError("Report x is not in the lab database")
    con = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
    try:
        with pytest.raises(StoreError) as said, drawing_from_mirror(con, root):
            raise refusal
    finally:
        con.close()

    assert said.value is refusal


def test_a_page_is_told_of_a_damaged_file_as_a_question_is(lab: Path) -> None:
    root = lab / "mirror"
    con = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
    garble(their_fights(root))
    try:
        with pytest.raises(StoreError, match=DAMAGED), drawing_from_mirror(con, root):
            con.execute("SELECT * FROM fights").fetchall()
    finally:
        con.close()


def garble(file: Path) -> None:
    """Spoil the header of a Parquet file's first page. Its own first and last bytes stay, so
    DuckDB opens it, and names it nowhere in its error."""
    held = bytearray(file.read_bytes())
    held[4:12] = b"\xff" * 8
    file.write_bytes(held)


def garble_a_name(file: Path) -> None:
    """Spoil the name of a column. DuckDB's own words then quote bytes that are no UTF-8, which
    Python cannot read."""
    held = bytearray(file.read_bytes())
    held[held.index(b"boss_name")] = 0xDB
    file.write_bytes(held)


ASKED: dict[str, Callable[[Connection, Path], object]] = {
    "asked": lambda con, _: con.execute("SELECT * FROM fights").fetchall(),
    "read by question.py": lambda con, _: read_answer(con, "SELECT * FROM fights", 5),
    "written by question.py": lambda con, folder: write_answer(
        con, "SELECT * FROM fights", folder / "answer.csv"
    ),
}


@pytest.mark.parametrize("asked", list(ASKED))
def test_a_file_garbled_inside_is_said_the_same(lab: Path, asked: str) -> None:
    root = lab / "mirror"
    con = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
    garble(their_fights(root))
    try:
        with pytest.raises(StoreError, match=DAMAGED), reading_mirror(con, root):
            ASKED[asked](con, lab)
    finally:
        con.close()


def test_a_damaged_file_whose_error_python_cannot_read_is_said_the_same(lab: Path) -> None:
    root = lab / "mirror"
    manifest = bring_up_to_date(shared(lab), root).manifest
    con = open_mirror(root, manifest)
    garble_a_name(their_fights(root))
    try:
        with pytest.raises(StoreError, match=DAMAGED) as asked, reading_mirror(con, root):
            read_answer(con, "SELECT * FROM fights", 5)
    finally:
        con.close()
    assert isinstance(asked.value.__cause__, UnicodeDecodeError)

    [first] = (root / TOP / "ours" / CODE).glob("*/fights.parquet")
    garble_a_name(first)
    with pytest.raises(StoreError, match=DAMAGED) as opened:
        open_mirror(root, manifest)
    assert isinstance(opened.value.__cause__, UnicodeDecodeError)


@pytest.mark.parametrize(
    "asked",
    [
        "SELECT CAST('a' AS INTEGER) FROM fights",
        "SELECT 9223372036854775807 + fight_id FROM fights",
        "SELECT FROM FROM",
        "SELECT error('mine') FROM fights",
        "SELECT * FROM 'nothing_such.parquet'",
        "SELECT * FROM 'https://127.0.0.1:1/rows.csv'",
        "SELECT * FROM 'OWN'",
        "SELECT * FROM 'MIRROR/ours/*/*/fight.parquet'",
        "SELECT CAST('MIRROR/ours' AS INTEGER) FROM fights",
    ],
)
def test_an_error_of_the_question_itself_is_not_put_down_to_the_mirror(
    lab: Path, asked: str
) -> None:
    """An address and a file of the officer's own, spoilt the same way, raise the very class a
    garbled file of the mirror does. The last two name a place in the mirror themselves. The
    mirror is whole throughout."""
    root = lab / "mirror"
    con = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
    own = lab.parent / "own.parquet"
    shutil.copy(their_fights(root), own)
    garble(own)
    inside = (root / TOP).as_posix().replace("'", "''")
    question = asked.replace("OWN", own.as_posix()).replace("MIRROR", inside)
    try:
        with pytest.raises(duckdb.Error) as alone:
            con.execute(question).fetchall()
        with pytest.raises(duckdb.Error) as refused, reading_mirror(con, root):
            con.execute(question).fetchall()
    finally:
        con.close()
    assert (type(refused.value), str(refused.value)) == (type(alone.value), str(alone.value))


@pytest.mark.parametrize("place", ["absolute", "relative"])
def test_a_mirror_answers_once_the_disk_is_shut_off_and_nothing_beside_it_does(
    lab: Path, monkeypatch: pytest.MonkeyPatch, place: str
) -> None:
    """Shut off as whoever runs a question written elsewhere does. The mirror's folder is in one
    whose name holds a quote, and a file beside it has a name that begins with its own."""
    monkeypatch.chdir(lab)
    root = lab / "mirror" if place == "absolute" else Path("mirror")
    bring_up_to_date(shared(lab), root)
    beside = [root.with_name(name) for name in ("mirror.txt", "secret.txt")]
    for file in beside:
        file.write_text("mine", encoding="utf-8")
    con = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
    try:
        con.execute("SET enable_external_access = false")
        con.execute("SET lock_configuration = true")

        assert con.execute("SELECT count(*) FROM fights").fetchall() == [(5,)]
        for name in (*declared_tables(), *LAB_VIEWS):
            assert content(con, name)[1], name
        for file in beside:
            for written in (file.as_posix(), (root / ".." / file.name).as_posix()):
                with pytest.raises(duckdb.PermissionException):
                    con.execute("SELECT * FROM read_text($1)", [written]).fetchall()
    finally:
        con.close()


@pytest.mark.parametrize("place", ["absolute", "relative"])
def test_a_question_asked_by_query_py_gets_the_mirror_and_nothing_beside_it(
    lab: Path, monkeypatch: pytest.MonkeyPatch, place: str
) -> None:
    """Each on a connection of its own, which `read_answer` locks before the question runs."""
    monkeypatch.chdir(lab)
    root = lab / "mirror" if place == "absolute" else Path("mirror")
    manifest = bring_up_to_date(shared(lab), root).manifest
    beside = root.with_name("mirror.txt")
    beside.write_text("mine", encoding="utf-8")

    def ask(sql: str) -> list[tuple[Any, ...]]:
        con = open_mirror(root, manifest)
        try:
            with reading_mirror(con, root):
                return read_answer(con, sql, 5).rows
        finally:
            con.close()

    assert ask("SELECT count(*) FROM fights") == [(5,)]
    with pytest.raises(QueryRefused, match="Permission"):
        ask(f"SELECT * FROM read_text('{beside.as_posix().replace(chr(39), chr(39) * 2)}')")

    con = open_mirror(root, manifest)
    file = their_fights(root)
    garble(file)
    try:
        # Not the first file of its table, so that the opening does not meet it.
        assert con.execute("SELECT count(*) FROM damage_done").fetchall()
        with pytest.raises(StoreError, match=DAMAGED), reading_mirror(con, root):
            read_answer(con, "SELECT * FROM fights", 5)
    finally:
        con.close()
    with pytest.raises(StoreError, match=DAMAGED):
        ask("SELECT * FROM fights")


def of_theirs(root: Path) -> list[Path]:
    return [path for name in ("others", "board") for path in root.glob(f"v*/{name}/**/*.parquet")]


def test_theirs_go_from_every_version_of_the_mirror_which_is_not_read_until_brought_up(
    lab: Path,
) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    shutil.copytree(root / TOP, root / "v1")
    held = theirs_in(root)
    assert held.paths and held.kills() == 3

    drop_theirs(root)

    assert not of_theirs(root) and theirs_in(root).paths == ()
    assert list((root / TOP / "ours").rglob("*.parquet"))
    with pytest.raises(BucketUnreachable, match="was not brought up to date"):
        bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), root)
    # A cache: what the bucket still holds comes back.
    assert rows(root, shared(lab), "SELECT count(*) FROM fights") == [(5,)]


def test_a_mirror_without_a_kill_is_not_touched(lab: Path) -> None:
    root = lab / "mirror"
    assert theirs_in(root).paths == ()
    drop_theirs(root)
    assert not root.exists()
    withdraw(shared(lab))
    bring_up_to_date(shared(lab), root)

    drop_theirs(root)

    assert bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), root).offline


@pytest.mark.parametrize("linked_at", ["the mirror", "a version", "their folder"])
def test_theirs_are_dropped_without_following_a_link(lab: Path, linked_at: str) -> None:
    root, outside = lab / "mirror", lab / "outside"
    kept = outside / "others" / "mine.parquet"
    kept.parent.mkdir(parents=True)
    kept.write_bytes(b"mine")
    if linked_at == "the mirror":
        linked(root, outside)
        for asked in (theirs_in, drop_theirs):
            with pytest.raises(StoreError, match="is a link"):
                asked(root)
    else:
        link = root / TOP if linked_at == "a version" else root / TOP / "others"
        link.parent.mkdir(parents=True)
        linked(link, outside)
        assert theirs_in(root).paths
        drop_theirs(root)
        assert not link.exists() and theirs_in(root).paths == ()
    assert kept.read_bytes() == b"mine"


def test_a_file_of_theirs_that_cannot_be_removed_is_said_and_the_others_go(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    file = their_fights(root)

    with held(file), pytest.raises(StoreError, match="could not all be removed") as refused:
        drop_theirs(root)

    assert of_theirs(root) == [file] or sys.platform != "win32"
    assert BOTH not in str(refused.value)
    with pytest.raises(BucketUnreachable, match="was not brought up to date"):
        bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), root)
    drop_theirs(root)
    assert not of_theirs(root)


def test_a_question_to_the_mirror_neither_reaches_the_network_nor_installs_an_extension(
    lab: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """As on the base itself (`test_store.py`): DuckDB could fetch neither an extension, from an
    empty folder of this disk, nor the address, a port of this machine nothing listens on."""
    root = lab / "mirror"
    manifest = bring_up_to_date(shared(lab), root).manifest
    repository, installed = tmp_path / "repository", tmp_path / "installed"
    repository.mkdir()
    installed.mkdir()
    opened = duckdb.connect

    def without_network(*, config: Any = None) -> Connection:
        kept_here = {
            "custom_extension_repository": repository.as_posix(),
            "extension_directory": installed.as_posix(),
        }
        return opened(config={**(config or {}), **kept_here})

    monkeypatch.setattr("wowperf.lab.mirror.duckdb.connect", without_network)

    con = open_mirror(root, manifest)
    try:
        with pytest.raises(duckdb.Error) as refused:
            con.execute("SELECT * FROM 'https://127.0.0.1:1/rows.csv'")
        settings = con.execute(
            "SELECT current_setting('autoinstall_known_extensions'), "
            "current_setting('autoload_known_extensions')"
        ).fetchone()
    finally:
        con.close()

    assert "httpfs" in str(refused.value)
    assert settings == (False, False)
    assert not list(installed.iterdir())


def test_a_folder_named_as_a_partition_gives_the_rows_no_column(lab: Path) -> None:
    root = lab / "side=ours" / "mirror"

    assert rows(root, shared(lab), "SELECT DISTINCT side FROM fights ORDER BY side") == [
        ("others",), ("ours",),
    ]


def test_a_bucket_that_answers_no_manifest_is_not_taken_as_out_of_reach(lab: Path) -> None:
    class Falling(FolderBucket):
        def read(self, name: str) -> bytes | None:
            return None

        def folders(self) -> list[str]:
            raise BucketUnreachable("The bucket did not answer")

    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)

    with pytest.raises(BucketUnreachable):
        bring_up_to_date(Falling(LocalStore(str(lab / "bucket"))), root)


@contextmanager
def unreadable(file: Path) -> Iterator[None]:
    """Keep a file from being read: on Windows by opening it without sharing it, elsewhere by
    closing it to reading."""
    if sys.platform == "win32":
        import _winapi

        handle = _winapi.CreateFile(str(file), _winapi.GENERIC_READ, 0, 0, 3, 0, 0)
        try:
            yield
        finally:
            _winapi.CloseHandle(handle)
    else:
        mode = file.stat().st_mode
        file.chmod(0)
        try:
            yield
        finally:
            if file.exists():
                file.chmod(mode)


@contextmanager
def stuck(files: list[Path]) -> Iterator[None]:
    """Keep files from being removed: on Windows by making them read-only, elsewhere by closing
    their folders to writing."""
    held_paths = files if sys.platform == "win32" else list({file.parent for file in files})
    modes = {path: path.stat().st_mode for path in held_paths}
    for path in held_paths:
        path.chmod(stat.S_IREAD if sys.platform == "win32" else 0o500)
    try:
        yield
    finally:
        for path, mode in modes.items():
            path.chmod(mode)


def refused_offline(lab: Path, root: Path) -> None:
    with pytest.raises(StoreError, match="with a connection") as refused:
        bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), root)
    assert BOTH not in str(refused.value) and ONE not in str(refused.value)


def test_a_kept_manifest_held_without_sharing_does_not_save_a_report_taken_back(
    lab: Path,
) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    withdraw(shared(lab))

    with unreadable(root / TOP / "manifest.json"):
        try:
            bring_up_to_date(shared(lab), root)
        except StoreError:
            pass  # Where the lock keeps it from being removed too.

    assert not list((root / TOP / "others").rglob("*.parquet"))
    try:
        assert rows(root, Unanswering(LocalStore(str(lab / "bucket"))), "SELECT DISTINCT side "
                    "FROM fights") == [("ours",)]
    except StoreError as refused:
        assert "with a connection" in str(refused)


def test_a_report_taken_back_that_nothing_of_can_be_removed_is_not_read_offline(
    lab: Path,
) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    withdraw(shared(lab))
    kept = [root / TOP / "manifest.json", *(root / TOP / "others").rglob("*.parquet"),
            *(root / TOP / "board").rglob("*.parquet")]

    with stuck(kept), pytest.raises(StoreError, match="could not be brought up to date"):
        bring_up_to_date(shared(lab), root)

    assert all(file.is_file() for file in kept)
    refused_offline(lab, root)
    assert rows(root, shared(lab), "SELECT DISTINCT side FROM fights") == [("ours",)]


def test_a_mirror_marked_unfinished_is_read_only_once_brought_up_to_date(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    marker = root / f"{TOP}.unfinished"
    marker.touch()

    refused_offline(lab, root)

    assert bring_up_to_date(shared(lab), root).fetched == 0
    assert not marker.exists()
    assert bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), root).offline


def test_a_report_taken_back_goes_even_where_the_mirror_cannot_be_marked(
    lab: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    withdraw(shared(lab))
    # A folder to fetch again, which waits for the next ask.
    [ours] = (root / TOP / "ours" / CODE).glob("*/fights.parquet")
    ours.unlink()

    def full(path: Path, *_: object, **__: object) -> None:
        raise OSError(28, "No space left on device")

    with monkeypatch.context() as patched:
        patched.setattr(Path, "touch", full)
        with pytest.raises(StoreError, match="No space left on device") as refused:
            bring_up_to_date(shared(lab), root)

    assert BOTH not in str(refused.value) and ONE not in str(refused.value)
    assert [path.name for path in (root / TOP).iterdir()] == ["ours"]
    assert not ours.exists()
    with pytest.raises(BucketUnreachable):
        bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), root)
    assert rows(root, shared(lab), "SELECT DISTINCT side FROM fights") == [("ours",)]


def test_a_mark_that_cannot_be_removed_is_named(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    marker = root / f"{TOP}.unfinished"
    marker.touch()

    with held(marker), pytest.raises(StoreError, match="up to date, but") as refused:
        bring_up_to_date(shared(lab), root)

    assert str(marker) in str(refused.value)
    marker.unlink()
    assert bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), root).offline

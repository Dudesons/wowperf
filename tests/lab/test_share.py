# ABOUTME: Behaviour tests for the shared base: what an export sends, takes back and leaves alone.
# ABOUTME: A folder stands for the bucket: the same client writes both, the last hop aside.

import itertools
import json
import os
import re
import shutil
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from obstore.store import LocalStore

from tests.lab.fixture import CODE
from tests.lab.folder_bucket import FolderBucket
from tests.lab.links import linked
from tests.lab.two_sides import BOTH, ONE, TWINS, ULATEK, build_two_sides
from wowperf.lab.bucket import Bucket, BucketError, BucketUnreachable
from wowperf.lab.export import Exported, export
from wowperf.lab.raw_store import RawStore
from wowperf.lab.share import (
    Manifest,
    Withdrawn,
    finish_withdrawal,
    is_link,
    left_unsent,
    read_manifest,
    read_theirs,
    versions,
    withdraw,
)
from wowperf.lab.store import SCHEMA_VERSION, connect, open_reading
from wowperf.storage.opening import StoreError

TOP = f"v{SCHEMA_VERSION}"
RAW = RawStore(Path("no raw store"))


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_two_sides(tmp_path_factory.mktemp("lab"))


@pytest.fixture
def database(built: Path, tmp_path: Path) -> Path:
    """A copy of the base for one test to change, in a folder whose name holds a quote."""
    (tmp_path / "l'atelier").mkdir()
    return Path(shutil.copy(built / "lab.duckdb", tmp_path / "l'atelier" / "lab.duckdb"))


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    return tmp_path / "bucket"


@pytest.fixture
def bucket(folder: Path) -> Bucket:
    return FolderBucket(LocalStore(str(folder), mkdir=True))


def sent(database: Path, bucket: Bucket, *only: str, ours_only: bool = False) -> Exported:
    con = open_reading(database)
    try:
        return export(con, bucket, sending(database), RAW, only=only, ours_only=ours_only)[0]
    finally:
        con.close()


def sending(database: Path) -> Path:
    """The folder an export of this base writes its files in before they go."""
    return database.parent / ".sending"


def files(folder: Path) -> dict[str, int]:
    """Every file of the bucket, with when it was written."""
    return {
        path.relative_to(folder).as_posix(): path.stat().st_mtime_ns
        for path in folder.rglob("*") if path.is_file()
    }


def aged(folder: Path, name: str, days: float) -> None:
    """Make a file of the bucket this much older than it is."""
    path = folder / name
    then = path.stat().st_mtime - days * 86_400
    os.utime(path, (then, then))


def reports(folder: Path) -> set[str]:
    """The report each file belongs to, as its side and its code."""
    return {
        "/".join(name.split("/")[1:3]) for name in files(folder)
        if name.split("/")[1] in ("ours", "others")
    }


def manifest_of(bucket: Bucket) -> Manifest:
    manifest = read_manifest(bucket, SCHEMA_VERSION)
    assert manifest is not None
    return manifest


def test_an_export_sends_every_report_on_its_side_and_the_boards(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    exported = sent(database, bucket)

    assert (exported.ours, exported.others) == (1, 2)
    assert exported.size == sum(
        path.stat().st_size for path in folder.rglob("*.parquet")
    )
    assert reports(folder) == {f"ours/{CODE}", f"others/{BOTH}", f"others/{ONE}"}
    manifest = manifest_of(bucket)
    assert [(r.report_code, r.pulls, r.encounters) for r in manifest.reports] == [
        (CODE, 2, (TWINS, ULATEK)), (BOTH, 2, (TWINS, ULATEK)), (ONE, 1, (TWINS,)),
    ]
    assert manifest.board is not None
    assert manifest.board.tables == ("guild_first_kills", "partitions")


def test_the_manifest_names_exactly_the_files_there_are(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)

    manifest = manifest_of(bucket)
    assert manifest.board is not None
    named = [(report.folder, report.tables) for report in manifest.reports]
    named.append((manifest.board.folder, manifest.board.tables))
    assert set(files(folder)) == {
        f"{TOP}/manifest.json",
        *(f"{TOP}/{where}/{table}.parquet" for where, tables in named for table in tables),
    }


def test_an_export_run_twice_writes_nothing_the_second_time(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    before = files(folder)

    again = sent(database, bucket)

    assert again == Exported(0, 0, 0)
    assert files(folder) == before


def test_a_report_whose_rows_changed_is_sent_again_alone_and_its_former_files_go(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    before = files(folder)
    con = connect(database)
    con.execute("UPDATE deaths SET killer_id = 4242 WHERE report_code = ?", [ONE])
    assert con.execute(
        "SELECT count(*) FROM deaths WHERE report_code = ?", [ONE]
    ).fetchone() != (0,)
    con.close()

    exported = sent(database, bucket)

    assert (exported.ours, exported.others) == (0, 1)
    after = files(folder)
    assert not [name for name in before if f"/{ONE}/" in name and name in after]
    assert len([name for name in after if f"/{ONE}/" in name]) == len(
        [name for name in before if f"/{ONE}/" in name]
    )
    kept = {name for name in before if f"/{ONE}/" not in name and "manifest" not in name}
    assert {name: after[name] for name in kept} == {name: before[name] for name in kept}


def test_a_raised_mechanic_version_sends_again_only_the_reports_with_its_rows(
    database: Path, bucket: Bucket, monkeypatch: pytest.MonkeyPatch
) -> None:
    from wowperf.lab import mechanics

    eggs = mechanics.named("eggs")
    con = connect(database)
    con.execute("INSERT INTO eggs (report_code, fight_id) VALUES (?, 22)", [CODE])
    con.close()
    sent(database, bucket)
    assert {r.report_code: r.mechanics for r in manifest_of(bucket).reports} == {
        CODE: {"eggs": eggs.version}, BOTH: {}, ONE: {},
    }
    monkeypatch.setattr(eggs, "version", 99)

    exported = sent(database, bucket)

    assert (exported.ours, exported.others) == (1, 0)


def test_only_the_named_reports_are_sent(database: Path, bucket: Bucket, folder: Path) -> None:
    exported = sent(database, bucket, CODE)

    assert (exported.ours, exported.others) == (1, 0)
    assert reports(folder) == {f"ours/{CODE}"}
    assert manifest_of(bucket).board is None


def test_a_report_the_base_does_not_hold_is_refused_before_anything_is_sent(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    with pytest.raises(StoreError, match="^1 of the reports named is not in") as refused:
        sent(database, bucket, CODE, "nosuchreport")

    # It may be another guild's.
    assert "nosuchreport" not in str(refused.value)
    assert files(folder) == {}


def test_ours_only_sends_no_file_of_another_guild(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    exported = sent(database, bucket, ours_only=True)

    assert (exported.ours, exported.others) == (1, 0)
    assert {name.split("/")[1] for name in files(folder)} == {"ours", "manifest.json"}
    assert not any(code in (folder / TOP / "manifest.json").read_text() for code in (BOTH, ONE))


def test_ours_only_leaves_what_the_bucket_holds_of_other_guilds(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    before = files(folder)

    assert sent(database, bucket, ours_only=True) == Exported(0, 0, 0)

    assert files(folder) == before


def test_a_report_only_the_bucket_holds_is_left_there(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    con = connect(database)
    con.execute("DELETE FROM fights WHERE report_code = ?", [ONE])
    con.close()

    sent(database, bucket)

    assert f"others/{ONE}" in reports(folder)
    assert ONE in {report.report_code for report in manifest_of(bucket).reports}


def test_files_an_export_stopped_partway_had_sent_go_with_the_next(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    young, old = (f"{TOP}/ours/{CODE}/{name}/deaths.parquet" for name in ("young", "old"))
    for name in (young, old):
        bucket.write(name, b"half a night")
    aged(folder, young, 0.9)
    aged(folder, old, 1.1)

    sent(database, bucket)

    # The younger one may be somebody's, on its way.
    assert [name in files(folder) for name in (young, old)] == [True, False]


def test_an_export_over_a_lost_manifest_keeps_the_reports_of_ours_this_base_lacks(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    (folder / TOP / "manifest.json").unlink()
    names = [f"{TOP}/{where}/abc/deaths.parquet" for where in ("ours/nightZ", "others/refkillZ")]
    for name in names:
        bucket.write(name, b"another base's")
        aged(folder, name, 2)

    # The second export finds the manifest the first one made, which names neither.
    for _ in range(2):
        sent(database, bucket)

        assert [name in files(folder) for name in names] == [True, False]


def test_a_night_filed_here_as_another_guild_s_leaves_ours_in_the_bucket(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    """An officer who drew our own kill has it as another guild's."""
    sent(database, bucket)
    before = files(folder)
    con = connect(database)
    con.execute("UPDATE fights SET side = 'others' WHERE report_code = ?", [CODE])
    con.close()

    assert sent(database, bucket) == Exported(0, 0, 0, held_as_ours=1)

    assert files(folder) == before


def test_a_night_of_ours_takes_the_place_of_the_same_one_filed_as_another_guild_s(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    con = connect(database)
    con.execute("UPDATE fights SET side = 'others' WHERE report_code = ?", [CODE])
    con.close()
    sent(database, bucket)
    con = connect(database)
    con.execute("UPDATE fights SET side = 'ours' WHERE report_code = ?", [CODE])
    con.close()

    assert (sent(database, bucket).ours, len(manifest_of(bucket).reports)) == (1, 3)

    assert reports(folder) == {f"ours/{CODE}", f"others/{BOTH}", f"others/{ONE}"}


def test_an_export_stopped_between_two_reports_goes_on_from_there(
    database: Path, bucket: Bucket
) -> None:
    class Stopped(Exception):
        pass

    def stop(line: str) -> None:
        raise Stopped(line)

    con = open_reading(database)
    try:
        with pytest.raises(Stopped, match="report 1 of 3 done"):
            export(con, bucket, sending(database), RAW, say=stop)
    finally:
        con.close()
    assert [report.report_code for report in manifest_of(bucket).reports] == [CODE]

    exported = sent(database, bucket)

    assert (exported.ours, exported.others) == (0, 2)


@pytest.mark.parametrize("stopped_by", ["send", "write"])
def test_an_export_tells_of_a_report_before_any_of_its_files_goes(
    database: Path, folder: Path, stopped_by: str
) -> None:
    """Whoever is told keeps what this machine may have sent, so nothing goes untold of, however
    the export ends."""
    told: list[Manifest] = []
    bucket = Stopping(folder)
    con = open_reading(database)

    def note(manifest: Manifest) -> None:
        told.append(manifest)
        if len(told) == 2:
            bucket.stop_at_next(stopped_by)

    try:
        with pytest.raises(Stopped):
            export(con, bucket, sending(database), RAW, before_sending=note)
    finally:
        con.close()

    assert [[report.report_code for report in manifest.reports] for manifest in told] == [
        [CODE], [CODE, BOTH],
    ]
    assert all(manifest.written_at for manifest in told)
    assert reports(folder) == {f"ours/{CODE}", f"others/{BOTH}"}
    assert [report.report_code for report in manifest_of(bucket).reports] == [CODE]


def test_an_export_tells_of_a_report_s_former_rows_too_until_they_are_swept(
    database: Path, bucket: Bucket
) -> None:
    sent(database, bucket)
    former = {report.report_code: report.digest for report in manifest_of(bucket).reports}
    con = connect(database)
    con.execute("UPDATE deaths SET killer_id = 4242 WHERE report_code = ?", [ONE])
    con.close()
    told: list[Manifest] = []
    con = open_reading(database)
    try:
        _, manifest = export(con, bucket, sending(database), RAW, before_sending=told.append)
    finally:
        con.close()

    [only] = told
    [later] = [report.digest for report in manifest.reports if report.report_code == ONE]
    assert later != former[ONE]
    assert {r.digest for r in only.reports if r.report_code == ONE} == {former[ONE], later}


def test_a_withdrawal_says_what_is_left_of_each_version_once_it_is_swept(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    copied_to(folder, OLDER)
    left: list[Manifest] = []

    def note(manifest: Manifest) -> None:
        assert not of_others(folder, f"v{manifest.schema_version}")
        left.append(manifest)

    taken = withdraw(bucket, taken_back=note)

    assert taken == Withdrawn(3, board=True)
    assert [each.schema_version for each in left] == [SCHEMA_VERSION - 1, SCHEMA_VERSION]
    assert [[report.report_code for report in each.reports] for each in left] == [[CODE], [CODE]]


def test_an_export_tells_of_the_boards_and_nothing_where_nothing_goes(
    database: Path, bucket: Bucket
) -> None:
    told: list[Manifest] = []
    con = open_reading(database)
    try:
        _, manifest = export(con, bucket, sending(database), RAW, before_sending=told.append)
        assert len(told) == 4
        assert told[-1].board == manifest.board is not None
        assert told[-1].reports == manifest.reports

        export(con, bucket, sending(database), RAW, before_sending=told.append)
        assert len(told) == 4
    finally:
        con.close()


def test_a_withdrawal_leaves_no_kill_s_file_and_a_manifest_that_names_none(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)

    assert read_theirs(bucket).kills() == 3
    assert withdraw(bucket).kills == 3

    assert reports(folder) == {f"ours/{CODE}"}
    assert not [name for name in files(folder) if "/board/" in name]
    assert [report.report_code for report in manifest_of(bucket).reports] == [CODE]


def test_a_withdrawal_at_one_boss_leaves_the_reports_of_the_others(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)

    # The report that holds a kill of each boss goes whole.
    assert read_theirs(bucket).kills(ULATEK) == 2
    assert withdraw(bucket, ULATEK).kills == 2

    assert reports(folder) == {f"ours/{CODE}", f"others/{ONE}"}
    again = sent(database, bucket)
    assert (again.ours, again.others) == (0, 1)
    assert manifest_of(bucket).board is not None


def test_a_withdrawal_stopped_after_its_manifest_is_finished_by_the_same_one(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    left = {name for name in files(folder) if "/others/" in name}
    contents = {name: (folder / name).read_bytes() for name in left}
    withdraw(bucket)
    for name, content in contents.items():
        bucket.write(name, content)

    assert withdraw(bucket).kills == 0

    assert not [name for name in files(folder) if "/others/" in name]


def test_a_withdrawal_reaches_every_schema_version_the_bucket_holds(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    older = f"v{SCHEMA_VERSION - 1}"
    shutil.copytree(folder / TOP, folder / older)
    manifest = json.loads((folder / older / "manifest.json").read_text(encoding="utf-8"))
    manifest["schema_version"] = SCHEMA_VERSION - 1
    (folder / older / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    assert versions(bucket) == (SCHEMA_VERSION - 1, SCHEMA_VERSION)
    assert read_theirs(bucket).kills() == 3
    assert withdraw(bucket).kills == 3

    assert not [name for name in files(folder) if "/others/" in name or "/board/" in name]
    assert (folder / older / "ours" / CODE).is_dir()


def test_a_manifest_another_version_wrote_is_refused_by_its_name(bucket: Bucket) -> None:
    bucket.write(f"{TOP}/manifest.json", b'{"reports": "everything"}')

    with pytest.raises(BucketError, match=f"{TOP}/manifest.json in the bucket cannot be read"):
        read_manifest(bucket, SCHEMA_VERSION)


def test_a_manifest_cannot_name_a_folder_outside_its_own(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    path = folder / TOP / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["reports"][0]["folder"] = "ours/../../elsewhere"
    path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(BucketError, match="cannot be read"):
        read_manifest(bucket, SCHEMA_VERSION)


def test_a_stopped_withdrawal_is_finished_without_its_manifest_naming_a_kill(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    bucket.write(f"{TOP}/others/{ONE}/abandoned/deaths.parquet", b"a kill")
    before = {name for name in files(folder) if "abandoned" not in name}

    finish_withdrawal(bucket)

    assert set(files(folder)) == before


def test_files_no_manifest_ever_named_go_with_a_withdrawal(bucket: Bucket, folder: Path) -> None:
    bucket.write(f"{TOP}/others/{ONE}/abandoned/deaths.parquet", b"a kill")

    assert withdraw(bucket).kills == 0

    assert set(files(folder)) == {f"{TOP}/manifest.json"}


def test_a_mechanic_whose_tables_another_version_made_is_left_out(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    con = connect(database)
    con.execute("DROP VIEW IF EXISTS egg_carriers")
    con.execute("DROP TABLE eggs")
    con.execute("CREATE TABLE eggs (report_code VARCHAR, fight_id INTEGER, former INTEGER)")
    con.execute("INSERT INTO eggs VALUES (?, 22, 1)", [CODE])
    con.close()

    assert sent(database, bucket).ours == 1

    [ours] = [report for report in manifest_of(bucket).reports if report.side == "ours"]
    assert "eggs" not in ours.mechanics
    assert not [name for name in files(folder) if name.endswith("/eggs.parquet")]


OLDER = f"v{SCHEMA_VERSION - 1}"
UNREADABLE = b'{"reports": "everything"}'


def copied_to(folder: Path, name: str, manifest: bytes | None = None) -> None:
    """A copy of the current version's folder under another name, its manifest renumbered to it,
    or replaced by `manifest`."""
    shutil.copytree(folder / TOP, folder / name)
    path = folder / name / "manifest.json"
    if manifest is None:
        content = json.loads(path.read_text(encoding="utf-8"))
        content["schema_version"] = int(name[1:])
        manifest = json.dumps(content).encode("utf-8")
    path.write_bytes(manifest)


def under(folder: Path, top: str) -> set[str]:
    return {name for name in files(folder) if name.startswith(f"{top}/")}


def of_others(folder: Path, top: str) -> set[str]:
    return {name for name in under(folder, top) if "/others/" in name or "/board/" in name}


def edited(folder: Path, edit: Callable[[dict[str, Any]], None]) -> None:
    path = folder / TOP / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    edit(manifest)
    path.write_text(json.dumps(manifest), encoding="utf-8")


def test_a_manifest_that_says_another_version_than_its_folder_is_refused(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    shutil.copytree(folder / TOP, folder / OLDER)
    before = under(folder, OLDER)

    with pytest.raises(BucketError, match=f"{OLDER}/manifest.json .*says version {SCHEMA_VERSION}"):
        withdraw(bucket)

    assert under(folder, OLDER) == before
    assert not of_others(folder, TOP)


def test_an_unreadable_version_does_not_keep_the_others_from_being_withdrawn(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    copied_to(folder, "v1", UNREADABLE)
    copied_to(folder, OLDER, UNREADABLE)
    before = under(folder, "v1") | under(folder, OLDER)

    with pytest.raises(BucketError) as raised:
        withdraw(bucket)

    said = str(raised.value)
    assert "v1/manifest.json" in said and f"{OLDER}/manifest.json" in said
    assert "remove its folder from the bucket by hand" in said
    assert under(folder, "v1") | under(folder, OLDER) == before
    assert not of_others(folder, TOP)


def test_an_unreadable_version_does_not_keep_the_others_from_being_finished(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    copied_to(folder, OLDER, UNREADABLE)
    bucket.write(f"{TOP}/others/{ONE}/abandoned/deaths.parquet", b"a kill")

    with pytest.raises(BucketError, match=f"{OLDER}/manifest.json"):
        finish_withdrawal(bucket)

    assert not [name for name in under(folder, TOP) if "abandoned" in name]


def test_every_unreadable_version_is_named_by_a_count_of_kills(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    copied_to(folder, "v1", UNREADABLE)
    copied_to(folder, OLDER, UNREADABLE)

    unreadable = str(read_theirs(bucket).unreadable)

    assert re.search(f"v1/manifest.json.*{OLDER}/manifest.json", unreadable)


def test_ours_only_sends_our_reports_beside_an_unreadable_version(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    copied_to(folder, OLDER, UNREADABLE)
    con = connect(database)
    con.execute("UPDATE deaths SET killer_id = 4242 WHERE report_code = ?", [CODE])
    con.close()
    before = under(folder, OLDER)

    assert sent(database, bucket, ours_only=True).ours == 1

    assert under(folder, OLDER) == before


def test_ours_only_sends_nothing_over_an_unreadable_current_version(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    copied_to(folder, "v1", UNREADABLE)
    (folder / TOP / "manifest.json").write_bytes(UNREADABLE)
    before = under(folder, TOP)

    with pytest.raises(BucketError, match=f"{TOP}/manifest.json"):
        sent(database, bucket, ours_only=True)

    assert under(folder, TOP) == before


def test_a_bucket_that_does_not_answer_stops_a_withdrawal_at_once(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    class Silent(FolderBucket):
        def read_tagged(self, name: str) -> tuple[bytes, str] | None:
            if name.startswith(f"{OLDER}/"):
                raise BucketUnreachable("The bucket did not answer")
            return super().read_tagged(name)

    sent(database, bucket)
    copied_to(folder, OLDER)
    before = files(folder)

    with pytest.raises(BucketUnreachable):
        withdraw(Silent(LocalStore(str(folder))))

    assert files(folder) == before


@pytest.mark.parametrize("side", ["ours", "others"])
def test_a_refused_upload_names_no_report(
    database: Path, bucket: Bucket, folder: Path, side: str
) -> None:
    # A file where a folder should be: the store refuses every file under it.
    bucket.write(f"{TOP}/{side}", b"in the way")

    with pytest.raises(BucketError, match="could not write a file") as raised:
        sent(database, bucket)

    said = str(raised.value)
    assert BOTH not in said and ONE not in said and CODE not in said


def test_a_report_with_a_pull_of_ours_is_ours_whole(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    con = connect(database)
    con.execute("UPDATE fights SET side = 'others' WHERE report_code = ? AND fight_id = 30", [CODE])
    con.close()

    sent(database, bucket)

    [ours] = [report for report in manifest_of(bucket).reports if report.report_code == CODE]
    assert (ours.side, ours.pulls) == ("ours", 2)
    withdraw(bucket)
    assert reports(folder) == {f"ours/{CODE}"}


@pytest.mark.parametrize("where", ["a report's", "the board's"])
def test_a_manifest_cannot_name_a_table_that_is_a_path(
    database: Path, bucket: Bucket, folder: Path, where: str
) -> None:
    sent(database, bucket)

    def climb(manifest: dict[str, Any]) -> None:
        held = manifest["reports"][0] if where == "a report's" else manifest["board"]
        held["tables"][0] = "../elsewhere"

    edited(folder, climb)

    with pytest.raises(BucketError, match="cannot be read"):
        read_manifest(bucket, SCHEMA_VERSION)


@pytest.mark.parametrize("where", ["its own", "a report's", "the board's"])
def test_a_manifest_field_this_code_does_not_know_is_refused(
    database: Path, bucket: Bucket, folder: Path, where: str
) -> None:
    sent(database, bucket)

    def grow(manifest: dict[str, Any]) -> None:
        held = {
            "its own": manifest, "a report's": manifest["reports"][0],
            "the board's": manifest["board"],
        }[where]
        held["seals"] = 1

    edited(folder, grow)

    with pytest.raises(BucketError, match="a later wowperf wrote it"):
        read_manifest(bucket, SCHEMA_VERSION)
    with pytest.raises(BucketError, match="a later wowperf wrote it"):
        withdraw(bucket)


def test_an_export_meeting_a_later_wowperf_s_manifest_says_to_update(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    edited(folder, lambda manifest: manifest.update(seals=1))

    with pytest.raises(BucketError, match="a later wowperf wrote it; update wowperf"):
        sent(database, bucket)


def test_a_manifest_wrong_beyond_a_field_is_not_put_down_to_a_later_wowperf(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)

    def spoil(manifest: dict[str, Any]) -> None:
        manifest["seals"] = 1
        del manifest["written_at"]

    edited(folder, spoil)

    with pytest.raises(BucketError, match=f"{TOP}/manifest.json in the bucket cannot be read$"):
        read_manifest(bucket, SCHEMA_VERSION)


@pytest.mark.parametrize("name", [f"v0{SCHEMA_VERSION}", "v01"])
def test_a_version_s_folder_written_otherwise_is_named_and_left(
    database: Path, bucket: Bucket, folder: Path, name: str
) -> None:
    sent(database, bucket)
    copied_to(folder, name)
    before = under(folder, name)

    assert versions(bucket) == (SCHEMA_VERSION,)
    for asked in (withdraw, finish_withdrawal):
        with pytest.raises(BucketError, match=f"{name}/ is not how wowperf names"):
            asked(bucket)
    assert f"{name}/ is not how wowperf names" in str(read_theirs(bucket).unreadable)

    assert under(folder, name) == before
    assert not of_others(folder, TOP)


def test_a_kill_held_at_two_versions_counts_once_at_its_larger_count(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    copied_to(folder, OLDER)

    def fewer(manifest: dict[str, Any]) -> None:
        for report in manifest["reports"]:
            report["pulls"] = 1

    edited(folder, fewer)

    assert read_theirs(bucket).kills() == 3
    assert withdraw(bucket).kills == 3


def test_what_the_bucket_holds_of_theirs_is_read_and_nothing_is_changed(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    copied_to(folder, OLDER, UNREADABLE)
    before = files(folder)

    theirs = read_theirs(bucket)

    assert (theirs.kills(), theirs.kills(ULATEK), theirs.board) == (3, 2, True)
    assert not theirs.unnamed
    assert theirs.unreadable is not None and f"{OLDER}/manifest.json" in str(theirs.unreadable)
    assert files(folder) == before


@pytest.mark.parametrize(
    ("left", "unnamed"),
    [("others/refkillA/abandoned/deaths", True), ("board/abandoned/partitions", True),
     (f"ours/{CODE}/abandoned/deaths", False)],
    ids=["a kill", "the boards", "ours"],
)
def test_files_of_theirs_no_manifest_names_are_told_apart(
    database: Path, bucket: Bucket, left: str, unnamed: bool
) -> None:
    sent(database, bucket, ours_only=True)
    bucket.write(f"{TOP}/{left}.parquet", b"left there")

    theirs = read_theirs(bucket)

    assert (theirs.kills(), theirs.board, bool(theirs.unnamed)) == (0, False, unnamed)
    assert theirs.unreadable is None


@pytest.mark.parametrize("act", [withdraw, finish_withdrawal])
def test_a_version_that_lost_its_manifest_keeps_our_files(
    database: Path, bucket: Bucket, folder: Path, act: Callable[[Bucket], object]
) -> None:
    sent(database, bucket)
    (folder / TOP / "manifest.json").unlink()
    ours = {name for name in files(folder) if "/ours/" in name}
    assert ours and of_others(folder, TOP)

    act(bucket)

    assert set(files(folder)) == {*ours, f"{TOP}/manifest.json"}


def test_ours_only_refuses_a_named_report_of_another_guild_without_repeating_it(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    before = files(folder)

    with pytest.raises(StoreError, match="another guild") as raised:
        sent(database, bucket, CODE, ONE, ours_only=True)

    assert ONE not in str(raised.value)
    assert files(folder) == before


@pytest.mark.parametrize("table", ["casts", "partitions"])
def test_a_base_lacking_a_table_is_refused_with_the_command_that_adds_it(
    database: Path, bucket: Bucket, folder: Path, table: str
) -> None:
    con = connect(database)
    for view in con.execute("SELECT view_name FROM duckdb_views() WHERE NOT internal").fetchall():
        con.execute(f"DROP VIEW {view[0]}")
    con.execute(f"DROP TABLE {table}")
    con.close()

    with pytest.raises(StoreError) as raised:
        sent(database, bucket)

    said = str(raised.value)
    assert table in said and "wowperf lab load --all" in said
    assert "SELECT" not in said and "Catalog" not in said
    assert files(folder) == {}


def test_what_an_export_writes_before_it_goes_is_in_its_own_folder(
    database: Path, folder: Path
) -> None:
    """An export that is killed leaves there what it was sending, and nowhere else."""
    beside: list[Path] = []

    class Watched(FolderBucket):
        def send(self, files: Mapping[str, Path]) -> None:
            beside.extend(files.values())
            assert left_unsent(sending(database))
            super().send(files)

    sent(database, Watched(LocalStore(str(folder), mkdir=True)))

    assert beside and all(path.is_relative_to(sending(database)) for path in beside)
    assert not left_unsent(sending(database))


def test_an_export_starts_by_emptying_its_folder_even_with_nothing_to_send(
    database: Path, bucket: Bucket
) -> None:
    sent(database, bucket)
    left = sending(database) / "tmpabc" / "fights.parquet"
    left.parent.mkdir(parents=True)
    left.write_bytes(b"a kill")

    assert sent(database, bucket) == Exported(0, 0, 0)

    assert not left.exists()


@pytest.mark.parametrize("where", ["the folder", "inside it"])
def test_a_link_among_the_files_to_send_goes_alone(
    database: Path, bucket: Bucket, tmp_path: Path, where: str
) -> None:
    mine = tmp_path / "outside" / "sub" / "mine.parquet"
    mine.parent.mkdir(parents=True)
    mine.write_bytes(b"mine")
    link = sending(database) if where == "the folder" else sending(database) / "tmpabc"
    link.parent.mkdir(exist_ok=True)
    linked(link, tmp_path / "outside")
    assert left_unsent(sending(database)) == (where != "the folder")

    assert sent(database, bucket).ours == 1

    assert mine.read_bytes() == b"mine"
    assert [path.name for path in (tmp_path / "outside").iterdir()] == ["sub"]
    assert not is_link(link)


def test_a_board_whose_rows_changed_is_sent_again(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    former = manifest_of(bucket).board
    assert former is not None
    con = connect(database)
    con.execute("UPDATE guild_first_kills SET kill_start_ms = kill_start_ms - 1")
    con.close()

    exported = sent(database, bucket)

    board = manifest_of(bucket).board
    assert board is not None and board.folder != former.folder
    assert (exported.ours, exported.others) == (0, 0)
    assert exported.size > 0
    assert not [name for name in files(folder) if former.folder in name]


class Stopped(Exception):
    """A run cut at one of its calls to the bucket."""


class Stopping(FolderBucket):
    """Counts the calls, and stops at the n-th: before it, or halfway through what takes files."""

    def __init__(self, folder: Path, stop_at: int = 0) -> None:
        super().__init__(LocalStore(str(folder), mkdir=True))
        self._calls, self._stop_at, self._stop_in = 0, stop_at, ""

    def stop_at_next(self, call: str) -> None:
        """Stop at the next call of this name."""
        self._stop_in = call

    def _called(self, half: Callable[[], None] = lambda: None, call: str = "") -> None:
        self._calls += 1
        if self._calls == self._stop_at or (call and call == self._stop_in):
            half()
            raise Stopped

    def read(self, name: str) -> bytes | None:
        self._called()
        return super().read(name)

    def read_tagged(self, name: str) -> tuple[bytes, str] | None:
        self._called()
        return super().read_tagged(name)

    def write_over(self, name: str, content: bytes, tag: str | None) -> bool:
        self._called(call="write")
        return super().write_over(name, content, tag)

    def fetch(self, files: Mapping[str, Path]) -> None:
        self._called()
        super().fetch(files)

    def dates(self, folder: str) -> dict[str, datetime]:
        self._called()
        return super().dates(folder)

    def send(self, files: Mapping[str, Path]) -> None:
        some = dict(list(files.items())[: len(files) // 2])
        self._called(lambda: Bucket.send(self, some), "send")
        super().send(files)

    def names(self, folder: str) -> list[str]:
        self._called()
        return super().names(folder)

    def folders(self) -> list[str]:
        self._called()
        return super().folders()

    def remove(self, names: Sequence[str]) -> None:
        self._called(lambda: Bucket.remove(self, names[: len(names) // 2]))
        super().remove(names)


def every_named_file_is_there(folder: Path) -> None:
    for path in folder.glob("v*/manifest.json"):
        manifest = Manifest.model_validate_json(path.read_bytes())
        named = [(report.folder, report.tables) for report in manifest.reports]
        if manifest.board is not None:
            named.append((manifest.board.folder, manifest.board.tables))
        for where, tables in named:
            for table in tables:
                assert (path.parent / where / f"{table}.parquet").is_file(), (where, table)


def state(folder: Path) -> tuple[set[tuple[str, str]], object]:
    """The files, each by its report and its table, and what the manifests name, their dates and
    the folders' random parts aside."""
    manifests = {}
    for path in folder.glob("v*/manifest.json"):
        manifest = Manifest.model_validate_json(path.read_bytes())
        manifests[path.parent.name] = (
            {(report.report_code, report.digest) for report in manifest.reports},
            manifest.board and manifest.board.digest,
        )
    return {(name.rpartition("/")[0][:-8], Path(name).name) for name in files(folder)}, manifests


@pytest.mark.parametrize("run", ["first", "changed", "ours_only", "withdraw"])
def test_a_run_stopped_at_any_call_names_no_missing_file_and_the_next_one_finishes_it(
    database: Path, tmp_path: Path, run: str
) -> None:
    start, wanted, cut = tmp_path / "start", tmp_path / "wanted", tmp_path / "cut"
    start.mkdir()
    # Two reports, one of each side, are enough to stop between two of them, and cost less.
    con = connect(database)
    con.execute("DELETE FROM fights WHERE report_code = ?", [BOTH])
    con.close()
    if run != "first":
        sent(database, Stopping(start))
        con = connect(database)
        con.execute("UPDATE deaths SET killer_id = 4242 WHERE report_code IN (?, ?)", [CODE, ONE])
        con.execute("UPDATE guild_first_kills SET kill_start_ms = kill_start_ms - 1")
        con.close()
    con = open_reading(database)

    def act(bucket: Bucket) -> None:
        if run == "withdraw":
            withdraw(bucket)
        else:
            export(con, bucket, sending(database), RAW, ours_only=run == "ours_only")

    try:
        shutil.copytree(start, wanted)
        act(Stopping(wanted))
        for stop_at in itertools.count(1):
            shutil.rmtree(cut, ignore_errors=True)
            shutil.copytree(start, cut)
            try:
                act(Stopping(cut, stop_at))
                break
            except Stopped:
                every_named_file_is_there(cut)
            # A day later, what it had sent is nobody's.
            for name in files(cut):
                if "manifest" not in name:
                    aged(cut, name, 2)
            act(Stopping(cut))
            assert state(cut) == state(wanted), stop_at
    finally:
        con.close()
    assert stop_at > 4

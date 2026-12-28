# ABOUTME: Behaviour tests for the shared base: what an export sends, takes back and leaves alone.
# ABOUTME: A folder stands for the bucket: the same client writes both, the last hop aside.

import json
import shutil
from pathlib import Path

import pytest
from obstore.store import LocalStore

from tests.lab.fixture import CODE
from tests.lab.two_sides import BOTH, ONE, TWINS, ULATEK, build_two_sides
from wowperf.lab.bucket import Bucket, BucketError
from wowperf.lab.share import (
    Exported,
    Manifest,
    export,
    finish_withdrawal,
    read_manifest,
    shared_kills,
    versions,
    withdraw,
)
from wowperf.lab.store import SCHEMA_VERSION, StoreError, connect, open_reading

TOP = f"v{SCHEMA_VERSION}"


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
    return Bucket(LocalStore(str(folder), mkdir=True))


def sent(database: Path, bucket: Bucket, *only: str, ours_only: bool = False) -> Exported:
    con = open_reading(database)
    try:
        return export(con, bucket, only=only, ours_only=ours_only)[0]
    finally:
        con.close()


def files(folder: Path) -> dict[str, int]:
    """Every file of the bucket, with when it was written."""
    return {
        path.relative_to(folder).as_posix(): path.stat().st_mtime_ns
        for path in folder.rglob("*") if path.is_file()
    }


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

    assert (exported.ours, exported.others, exported.withdrawn) == (1, 2, 0)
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

    assert again == Exported(0, 0, 0, 0)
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


def test_a_report_read_under_another_version_of_a_mechanic_is_sent_again(
    database: Path, bucket: Bucket, monkeypatch: pytest.MonkeyPatch
) -> None:
    from wowperf.lab import mechanics

    sent(database, bucket)
    monkeypatch.setattr(mechanics.MECHANICS[0], "version", 99)

    assert sent(database, bucket).ours == 1


def test_only_the_named_reports_are_sent(database: Path, bucket: Bucket, folder: Path) -> None:
    exported = sent(database, bucket, CODE)

    assert (exported.ours, exported.others) == (1, 0)
    assert reports(folder) == {f"ours/{CODE}"}
    assert manifest_of(bucket).board is None


def test_a_report_the_base_does_not_hold_is_refused_before_anything_is_sent(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    with pytest.raises(StoreError, match="holds no report nosuchreport"):
        sent(database, bucket, CODE, "nosuchreport")

    assert files(folder) == {}


def test_ours_only_sends_no_file_of_another_guild(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    exported = sent(database, bucket, ours_only=True)

    assert (exported.ours, exported.others) == (1, 0)
    assert {name.split("/")[1] for name in files(folder)} == {"ours", "manifest.json"}
    assert not any(code in (folder / TOP / "manifest.json").read_text() for code in (BOTH, ONE))


def test_ours_only_takes_back_what_an_earlier_export_sent_of_them(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)

    exported = sent(database, bucket, ours_only=True)

    assert exported == Exported(0, 0, 0, 3)
    assert {name.split("/")[1] for name in files(folder)} == {"ours", "manifest.json"}
    assert shared_kills(bucket) == 0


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
    bucket.write(f"{TOP}/ours/{CODE}/abandoned/deaths.parquet", b"half a night")

    sent(database, bucket)

    assert not [name for name in files(folder) if "abandoned" in name]


def test_an_export_stopped_between_two_reports_goes_on_from_there(
    database: Path, bucket: Bucket
) -> None:
    class Stopped(Exception):
        pass

    def stop(line: str) -> None:
        raise Stopped(line)

    con = open_reading(database)
    try:
        with pytest.raises(Stopped, match="report 1 of 3 sent"):
            export(con, bucket, say=stop)
    finally:
        con.close()
    assert [report.report_code for report in manifest_of(bucket).reports] == [CODE]

    exported = sent(database, bucket)

    assert (exported.ours, exported.others) == (0, 2)


def test_a_withdrawal_leaves_no_kill_s_file_and_a_manifest_that_names_none(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)

    assert shared_kills(bucket) == 3
    assert withdraw(bucket) == 3

    assert reports(folder) == {f"ours/{CODE}"}
    assert not [name for name in files(folder) if "/board/" in name]
    assert [report.report_code for report in manifest_of(bucket).reports] == [CODE]


def test_a_withdrawal_at_one_boss_leaves_the_reports_of_the_others(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)

    # The report that holds a kill of each boss goes whole.
    assert shared_kills(bucket, ULATEK) == 2
    assert withdraw(bucket, ULATEK) == 2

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

    assert withdraw(bucket) == 0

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
    assert withdraw(bucket) == 6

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

    assert withdraw(bucket) == 0

    assert files(folder) == {}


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

# ABOUTME: End-to-end: a small lab shared through a real bucket, mirrored, and taken back from it.
# ABOUTME: Needs the WOWPERF_R2_ settings and an empty bucket of its own; spends no quota. e2e.

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from typer.testing import CliRunner

from tests.lab.two_sides import build_two_sides
from wowperf.adapters.config.dotenv import apply_dotenv
from wowperf.cli import app
from wowperf.lab.bucket import BUCKET, SETTINGS, Bucket, BucketError, open_bucket
from wowperf.lab.export import export
from wowperf.lab.mirror import bring_up_to_date, open_mirror
from wowperf.lab.raw_store import RawStore
from wowperf.lab.share import read_manifest, read_theirs, version_folder, withdraw
from wowperf.lab.store import BOARD_TABLES, SCHEMA_VERSION, open_reading

OWN = "WOWPERF_E2E_R2_BUCKET"
TOP = version_folder(SCHEMA_VERSION)
runner = CliRunner()


@pytest.fixture
def bucket(monkeypatch: pytest.MonkeyPatch) -> Iterator[Bucket]:
    """The end-to-end test's own bucket, never the one the raid's base is shared through. The
    settings name it for the whole test, so that a command run here reaches no other. It has to
    be empty, since the test takes kills out of it; what the test sent goes at its end."""
    apply_dotenv(Path.cwd() / ".env", os.environ)
    own = os.environ.get(OWN)
    if not own:
        pytest.fail(f"Set {OWN} to an empty bucket of its own, beside {', '.join(SETTINGS)}")
    if own == os.environ.get(BUCKET):
        pytest.fail(f"{OWN} names the bucket the base is shared through, which this test empties")
    monkeypatch.setenv(BUCKET, own)
    # With no traceback: one would print the settings, and the client's own words the bucket.
    try:
        opened = open_bucket(os.environ)
        assert opened is not None
        held = opened.names("")
    except BucketError as error:
        pytest.fail(f"Asked of the test's own bucket, {OWN}: {error}", pytrace=False)
    if held:
        pytest.fail(f"{OWN} must name an empty bucket: it holds files, and none was removed")
    yield opened
    opened.remove(opened.names(TOP))


@pytest.mark.e2e
def test_a_base_goes_through_the_bucket_and_its_kills_come_back_out(
    bucket: Bucket, tmp_path: Path
) -> None:
    root = build_two_sides(tmp_path / "lab")
    command = runner.invoke(app, ["lab", "export", "--data-dir", str(root)])
    assert command.exit_code == 0, command.output
    assert "1 of our reports and 2 of other guilds sent" in command.stdout
    assert "the kill boards' tables sent" in command.stdout

    asked = "SELECT side, count(*) AS pulls FROM fights GROUP BY side ORDER BY side"
    command = runner.invoke(
        app, ["lab", "query", asked, "--source", "bucket", "--data-dir", str(root)]
    )
    assert command.exit_code == 0, command.output
    assert command.stdout.splitlines() == ["side,pulls", "others,3", "ours,2"]

    base = open_reading(root / "lab.duckdb")
    try:
        again, _ = export(base, bucket, root / ".sending", RawStore(root / "raw"))
        assert (again.ours, again.others, again.size) == (0, 0, 0)

        mirrored = bring_up_to_date(bucket, tmp_path / "mirror")
        assert not mirrored.offline
        mirror = open_mirror(tmp_path / "mirror", mirrored.manifest)
        try:
            for name in ("fights", "damage_done", "positions", "death_detail", *BOARD_TABLES):
                every_row = f"SELECT * FROM {name} ORDER BY ALL"
                rows = base.execute(every_row).fetchall()
                assert rows
                assert mirror.execute(every_row).fetchall() == rows
        finally:
            mirror.close()
    finally:
        base.close()

    # A listing that saw nothing would satisfy every check of what has gone: see it see first.
    sent = bucket.names(TOP)
    for part in ("/ours/", "/others/", "/board/"):
        assert [name for name in sent if part in name]
    assert set(sent) <= set(bucket.names(""))
    ours = sorted(name for name in sent if "/ours/" in name)

    assert withdraw(bucket).kills == 3
    assert sorted(name for name in bucket.names(TOP) if "/ours/" in name) == ours
    theirs = read_theirs(bucket)
    assert theirs.unreadable is None and theirs.kills() == 0 and not theirs.unnamed
    assert not [name for name in bucket.names(TOP) if "/others/" in name or "/board/" in name]
    remembered = read_manifest(bucket, SCHEMA_VERSION)
    assert remembered is not None and remembered.withdrawn
    bucket.remove(bucket.names(TOP))
    assert bucket.names("") == []


@pytest.mark.e2e
def test_the_bucket_takes_a_write_only_over_what_was_read(bucket: Bucket) -> None:
    """What the memory of the other tests is trusted to do as the bucket does."""
    name = f"{TOP}/condition.json"

    assert bucket.write_over(name, b"1", None)
    assert not bucket.write_over(name, b"2", None)
    first = bucket.read_tagged(name)
    assert first is not None and first[0] == b"1"
    assert bucket.write_over(name, b"3", first[1])
    assert not bucket.write_over(name, b"4", first[1])
    second = bucket.read_tagged(name)
    assert second is not None and second[0] == b"3"
    bucket.remove([name])
    assert not bucket.write_over(name, b"5", second[1])
    assert bucket.read(name) is None

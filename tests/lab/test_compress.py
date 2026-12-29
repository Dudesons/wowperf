# ABOUTME: Behaviour tests for turning the raw store's plain JSON streams into compressed ones.
# ABOUTME: Nothing is removed before its compressed copy reads back to the same bytes.

import gzip
import json
import os
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from tests.lab.fixture import CODE, provisioned, uncompressed
from tests.lab.test_lab_cli import reference_kill
from wowperf.adapters.cache.disk import write_atomically
from wowperf.cli import app
from wowperf.lab.compress import FilesDiffer, compress, plain_files
from wowperf.lab.raw_store import COMPRESSED, RawStore

runner = CliRunner()

WRITE = "wowperf.lab.compress.write_atomically"
"""What writes a compressed file, replaced where a test has the disk fail."""


def plain_store(tmp_path: Path) -> RawStore:
    """One pull of ours and one kill of theirs, every stream of both in plain JSON."""
    provisioned(tmp_path / "raw")
    reference_kill(tmp_path)
    for path in list((tmp_path / "raw").rglob("*.gz")):
        uncompressed(path)
    return RawStore(tmp_path / "raw")


def contents(root: Path) -> dict[str, bytes]:
    """Every file under `root`, by its name without `.gz`, uncompressed."""
    return {
        path.relative_to(root).as_posix().removesuffix(".gz"): (
            gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes()
        )
        for path in root.rglob("*") if path.is_file()
    }


def lab_compress(tmp_path: Path, *options: str) -> Any:
    return runner.invoke(app, ["lab", "compress", *options, "--data-dir", str(tmp_path)])


def test_the_plain_files_of_both_sides_are_found_and_no_other(tmp_path: Path) -> None:
    """The streams kept as plain JSON on purpose are not among them, nor is a compressed one."""
    store = plain_store(tmp_path)
    casts = store.directory("ours", CODE, 22) / "Casts.json"
    compress(casts)

    found = {file.path.relative_to(store.root).as_posix() for file in plain_files(store)}

    # A pull is provisioned with the places in its damage, and so without the older stream.
    fetched = COMPRESSED - {"DamageDone"}
    lean = fetched - {"AuraTable", "Healing", "PlayerDetails"}
    assert found == {f"ours/{CODE}/22/{name}.json" for name in fetched - {"Casts"}} | {
        f"others/refkillA/22/{name}.json" for name in lean
    }


def test_compressing_a_file_keeps_its_very_bytes_and_removes_the_plain_one(
    tmp_path: Path,
) -> None:
    """Its bytes, not what they parse to: spaces a writer of another version left are kept."""
    plain = tmp_path / "Casts.json"
    held = json.dumps({"query": "q", "responses": [], "name": "Кириллица"}, indent=3) * 50
    plain.write_bytes(held.encode("utf-8"))

    freed = compress(plain)

    [path] = tmp_path.iterdir()
    assert path.name == "Casts.json.gz"
    assert gzip.decompress(path.read_bytes()) == held.encode("utf-8")
    assert path.read_bytes()[4:8] == bytes(4)
    assert freed == len(held.encode("utf-8")) - path.stat().st_size


def test_the_compressed_file_is_on_the_disk_before_the_plain_one_goes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A power cut could otherwise keep the removal and lose what was still in memory."""
    plain = tmp_path / "Casts.json"
    plain.write_text("{}", encoding="utf-8")
    seen: list[list[str]] = []
    flush = os.fsync

    def watched(handle: int) -> None:
        seen.append(sorted(path.name for path in tmp_path.iterdir()))
        flush(handle)

    monkeypatch.setattr(os, "fsync", watched)

    compress(plain)

    assert seen == [["Casts.json", "Casts.json.gz"]]


def test_a_compressed_file_that_does_not_read_back_is_dropped_and_the_plain_one_stays(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plain = tmp_path / "Casts.json"
    plain.write_text('{"query": "q"}', encoding="utf-8")

    def cut_short(path: Path, content: bytes) -> None:
        path.write_bytes(content[:-6])

    monkeypatch.setattr(WRITE, cut_short)

    with pytest.raises(OSError, match="does not read back"):
        compress(plain)

    assert [path.name for path in tmp_path.iterdir()] == ["Casts.json"]
    assert plain.read_text(encoding="utf-8") == '{"query": "q"}'


def test_a_conversion_stopped_before_the_plain_file_went_is_finished(tmp_path: Path) -> None:
    plain = tmp_path / "Casts.json"
    plain.write_text("{}", encoding="utf-8")
    (tmp_path / "Casts.json.gz").write_bytes(gzip.compress(b"{}"))

    freed = compress(plain)

    assert [path.name for path in tmp_path.iterdir()] == ["Casts.json.gz"]
    assert freed == 2


@pytest.mark.parametrize(
    "damage", [b"not gzip", gzip.compress(b"{}")[:-4], bytes(200)],
    ids=["not gzip", "cut short", "zeros, as a power cut leaves"],
)
def test_a_compressed_file_that_cannot_be_read_is_written_again_from_the_plain_one(
    tmp_path: Path, damage: bytes
) -> None:
    plain = tmp_path / "Casts.json"
    plain.write_text("{}", encoding="utf-8")
    packed = tmp_path / "Casts.json.gz"
    packed.write_bytes(damage)

    compress(plain)

    assert [path.name for path in tmp_path.iterdir()] == ["Casts.json.gz"]
    assert gzip.decompress(packed.read_bytes()) == b"{}"


def answers(*markers: int, query: str = "q") -> bytes:
    """A stream's file holding one answer per marker."""
    responses = [
        {"variables": {"startTime": n}, "fetched_at": "2026-12-19T20:00:00+00:00",
         "payload": {"n": n}}
        for n in markers
    ]
    return json.dumps({"query": query, "responses": responses}).encode("utf-8")


def test_a_plain_file_whose_every_answer_is_in_the_compressed_one_is_removed(
    tmp_path: Path,
) -> None:
    """A save that could not remove the plain file, another program having it open, leaves it
    behind a compressed one that holds more."""
    plain = tmp_path / "Casts.json"
    plain.write_bytes(answers(1))
    packed = tmp_path / "Casts.json.gz"
    packed.write_bytes(gzip.compress(answers(1, 2)))

    freed = compress(plain)

    assert [path.name for path in tmp_path.iterdir()] == ["Casts.json.gz"]
    assert gzip.decompress(packed.read_bytes()) == answers(1, 2)
    assert freed == len(answers(1))


@pytest.mark.parametrize(
    ("held", "other"),
    [
        (answers(1, 2), answers(1)),
        (answers(1), answers(1, 2, query="another text")),
        (b"{", answers(1)),
        (answers(1), b"[]"),
    ],
    ids=["one answer more", "another query text", "a damaged plain file", "another shape"],
)
def test_a_plain_file_that_holds_something_else_is_left_with_the_compressed_one(
    tmp_path: Path, held: bytes, other: bytes
) -> None:
    plain = tmp_path / "Casts.json"
    plain.write_bytes(held)
    packed = tmp_path / "Casts.json.gz"
    packed.write_bytes(gzip.compress(other))

    with pytest.raises(FilesDiffer, match="Casts.json"):
        compress(plain)

    assert plain.read_bytes() == held
    assert gzip.decompress(packed.read_bytes()) == other


def test_the_command_only_counts_without_yes(tmp_path: Path) -> None:
    store = plain_store(tmp_path)
    before = contents(store.root)

    result = lab_compress(tmp_path)

    assert result.exit_code == 0, result.stderr
    assert "Casts: 2 files, " in result.stdout
    assert "AuraTable: 1 file, " in result.stdout
    assert "In all, 15 files, " in result.stdout
    assert "Nothing was changed. Add --yes" in result.stdout
    assert contents(store.root) == before
    assert list(store.root.rglob("*.gz")) == []


def test_the_command_with_yes_compresses_every_file_and_loses_no_byte(tmp_path: Path) -> None:
    store = plain_store(tmp_path)
    before = contents(store.root)

    result = lab_compress(tmp_path, "--yes")
    again = lab_compress(tmp_path, "--yes")

    assert result.exit_code == 0, result.stderr
    assert "15 files compressed, " in result.stdout
    assert contents(store.root) == before
    assert len(list(store.root.rglob("*.gz"))) == 15
    assert plain_files(store) == ()
    assert again.exit_code == 0
    assert "holds no plain file to compress" in again.stdout


def test_the_command_names_two_files_that_differ_and_compresses_the_rest(tmp_path: Path) -> None:
    store = plain_store(tmp_path)
    packed = store.directory("ours", CODE, 22) / "Casts.json.gz"
    packed.write_bytes(gzip.compress(b"{}"))

    result = lab_compress(tmp_path, "--yes")

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    assert str(packed) in result.stderr
    assert "14 files compressed, " in result.stdout
    assert [file.path for file in plain_files(store)] == [packed.with_suffix("")]


def test_the_command_says_why_it_stopped_and_another_run_finishes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = plain_store(tmp_path)
    before = contents(store.root)
    written: list[Path] = []

    def full_after_three(path: Path, content: str | bytes) -> None:
        if len(written) == 3:
            raise OSError("No space left on device")
        written.append(path)
        write_atomically(path, content)

    monkeypatch.setattr(WRITE, full_after_three)
    stopped = lab_compress(tmp_path, "--yes")
    monkeypatch.setattr(WRITE, write_atomically)

    assert stopped.exit_code == 1
    assert "No space left on device" in stopped.stderr
    assert "3 of 15 files were compressed" in stopped.stderr
    assert "Run the same command again" in stopped.stderr
    assert contents(store.root) == before
    assert lab_compress(tmp_path, "--yes").exit_code == 0
    assert plain_files(store) == ()
    assert contents(store.root) == before


def test_the_command_over_no_lab_at_all_makes_nothing(tmp_path: Path) -> None:
    result = lab_compress(tmp_path / "none", "--yes")

    assert result.exit_code == 0, result.stderr
    assert not (tmp_path / "none").exists()

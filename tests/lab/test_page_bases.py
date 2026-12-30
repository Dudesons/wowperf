# ABOUTME: Command-level tests for where the lab's five pages are read from: the local base, the
# ABOUTME: shared one, or the two as one. The same page comes out, and which answered is said.

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from obstore.store import LocalStore
from typer.testing import CliRunner

from tests.lab.built_once import copy_of
from tests.lab.fixture import CODE, LabApi
from tests.lab.shared_night import build_kills_alone, build_night_alone, build_shared_night
from tests.lab.strat_files import write_strategy
from tests.lab.test_lab_cli import wire
from tests.lab.test_mirror import send
from tests.lab.two_sides import TWINS
from tests.test_cli import plain
from wowperf.cli import app
from wowperf.lab.bucket import Bucket, BucketError, BucketUnreachable

runner = CliRunner()

PAGES: dict[str, tuple[str, ...]] = {
    "night": ("night", CODE, "--boss", str(TWINS)),
    "player": ("player", "Emberkin", "--boss", str(TWINS)),
    "boss": ("boss", str(TWINS)),
    "plan": ("plan", CODE, "--boss", str(TWINS)),
    "strat": ("strat", CODE, "--boss", str(TWINS)),
}


@pytest.fixture(autouse=True)
def lab_api(monkeypatch: pytest.MonkeyPatch) -> LabApi:
    """Warcraft Logs, which no page here may ask anything of."""
    return wire(monkeypatch, LabApi())


class Refusing(Bucket):
    """A bucket that fails when it is asked anything."""

    def read(self, name: str) -> bytes | None:
        raise AssertionError(f"the shared base was asked for {name}")


class Away(Bucket):
    def read(self, name: str) -> bytes | None:
        raise BucketUnreachable("The bucket did not answer")


class Revoked(Bucket):
    def read(self, name: str) -> bytes | None:
        raise BucketError("The bucket refused the key")


def share(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, build: Callable[[Path], None],
    kind: type[Bucket] = Bucket,
) -> None:
    """Name a bucket that holds what `build` makes, exported."""
    root = tmp_path / "sender"
    root.mkdir()
    copy_of(build, root)
    folder = str(tmp_path / "bucket")
    send(root / "lab.duckdb", Bucket(LocalStore(folder, mkdir=True)))
    monkeypatch.setattr("wowperf.cli.shared_bucket", lambda: kind(LocalStore(folder)))


def a_lab(root: Path, build: Callable[[Path], None] | None) -> Path:
    root.mkdir()
    if build is not None:
        copy_of(build, root)
    return root


def draw(data_dir: Path, page: str, *options: str) -> Any:
    out = [] if page == "plan" else ["--out", str(data_dir / "out")]
    if page == "strat":
        named = write_strategy(data_dir / "strats", encounter=TWINS, difficulty=4)
        out += ["--strat", str(named)]
    return runner.invoke(
        app, ["lab", *PAGES[page], *options, *out, "--data-dir", str(data_dir)]
    )


def written(data_dir: Path) -> dict[str, bytes]:
    return {
        path.relative_to(data_dir).as_posix(): path.read_bytes()
        for folder in ("out", "plans") for path in (data_dir / folder).rglob("*")
        if path.is_file()
    }


SOURCES: dict[str, tuple[Callable[[Path], None] | None, Callable[[Path], None], str]] = {
    "the shared base alone": (None, build_shared_night, "the shared base answered"),
    "our night here, the kills there": (
        build_night_alone, build_kills_alone, "the local base and the shared one answered"
    ),
    "the kills here, our night there": (
        build_kills_alone, build_night_alone, "the local base and the shared one answered"
    ),
}


@pytest.mark.parametrize("source", SOURCES)
@pytest.mark.parametrize("page", PAGES)
def test_a_page_is_the_same_file_whichever_base_answers(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, lab_api: LabApi, page: str, source: str
) -> None:
    whole = a_lab(tmp_path / "whole", build_shared_night)
    assert draw(whole, page).exit_code == 0
    here, there, said = SOURCES[source]
    share(monkeypatch, tmp_path, there)
    other = a_lab(tmp_path / "other", here)
    lab_api.calls.clear()

    result = draw(other, page)

    assert result.exit_code == 0, result.stderr
    assert written(other) == written(whole) != {}
    if (page, source) == ("strat", "our night here, the kills there"):
        said = "the local base answered"
    assert said in result.stderr
    assert lab_api.calls == []


@pytest.mark.parametrize("page", PAGES)
def test_a_local_base_that_is_enough_asks_the_shared_one_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, page: str
) -> None:
    share(monkeypatch, tmp_path, build_shared_night, Refusing)

    result = draw(a_lab(tmp_path / "here", build_shared_night), page)

    assert result.exit_code == 0, result.stderr
    assert "the local base answered; --source bucket asks the shared one" in result.stderr


def test_with_no_bucket_named_a_night_without_kills_is_drawn_and_says_what_brings_them(
    tmp_path: Path
) -> None:
    result = draw(a_lab(tmp_path / "here", build_night_alone), "night")

    assert result.exit_code == 0, result.stderr
    assert "wowperf lab references" in result.stderr
    assert "answered" not in result.stderr


@pytest.mark.parametrize("why", [Away, Revoked])
def test_a_shared_base_that_cannot_be_read_leaves_the_page_to_the_local_one(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, why: type[Bucket]
) -> None:
    share(monkeypatch, tmp_path, build_shared_night, why)

    result = draw(a_lab(tmp_path / "here", build_night_alone), "night")

    assert result.exit_code == 0, result.stderr
    assert "the local base answered alone" in result.stderr
    assert "The bucket" in result.stderr


@pytest.mark.parametrize("why", [Away, Revoked])
@pytest.mark.parametrize("here", [None, build_kills_alone])
def test_a_shared_base_that_cannot_be_read_stops_a_page_the_local_one_lacks(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, lab_api: LabApi, why: type[Bucket],
    here: Callable[[Path], None] | None,
) -> None:
    share(monkeypatch, tmp_path, build_shared_night, why)
    root = a_lab(tmp_path / "here", here)
    lab_api.calls.clear()

    result = draw(root, "night")

    assert result.exit_code == 1
    assert "The bucket" in result.stderr
    assert lab_api.calls == []


@pytest.mark.parametrize("page", PAGES)
def test_the_local_source_named_asks_the_shared_base_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, page: str
) -> None:
    share(monkeypatch, tmp_path, build_shared_night, Refusing)

    result = draw(a_lab(tmp_path / "here", None), page, "--source", "local")

    assert result.exit_code == 1
    assert "There is no lab database" in plain(result.stderr)


def test_the_shared_source_named_leaves_the_local_base_out(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    share(monkeypatch, tmp_path, build_kills_alone)

    result = draw(a_lab(tmp_path / "here", build_shared_night), "night", "--source", "bucket")

    assert result.exit_code == 1
    assert "is not in the lab database" in plain(result.stderr)


def test_a_damaged_file_of_the_mirror_is_said_without_the_report_it_is_of(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    share(monkeypatch, tmp_path, build_kills_alone)
    here = a_lab(tmp_path / "here", build_night_alone)
    assert draw(here, "night").exit_code == 0
    [file] = here.glob("mirror/*/others/refkillB/*/damage_taken.parquet")
    file.write_bytes(b"not Parquet at all, by any reading")

    result = draw(here, "night")

    said = plain(result.stderr)
    assert result.exit_code == (0 if "answered alone" in said else 1)
    assert "missing or damaged" in said
    assert "refkill" not in result.stdout + result.stderr

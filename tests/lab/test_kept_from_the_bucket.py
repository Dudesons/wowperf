# ABOUTME: Holds `conftest.py`: no test of the lab gets the bucket a developer's settings name.
# ABOUTME: Where it failed, `lab purge --yes` in a test would empty the raid's own bucket.

import os
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

import wowperf.cli
from wowperf.cli import app
from wowperf.lab.bucket import SETTINGS, open_bucket

REPO_ROOT = Path(__file__).resolve().parents[2]
VALUES = ("https://nowhere.invalid", "a-bucket", "a-key", "a-secret")
NAMED = dict(zip(SETTINGS, VALUES, strict=True))

runner = CliRunner()


@pytest.fixture
def with_dotenv(tmp_path: Path) -> Path:
    """A folder whose `.env` holds the four settings."""
    written = "".join(f"{name}={value}\n" for name, value in NAMED.items())
    (tmp_path / ".env").write_text(written, encoding="utf-8")
    return tmp_path


@pytest.fixture
def named_twice(with_dotenv: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The four settings in the environment, and in the `.env` of the folder worked in."""
    for name, value in NAMED.items():
        monkeypatch.setenv(name, value)
    monkeypatch.chdir(with_dotenv)
    return with_dotenv


@pytest.mark.parametrize("folder", ["a folder with a .env", "the repository's root"])
def test_no_test_of_the_lab_gets_the_bucket_the_settings_name(
    named_twice: Path, monkeypatch: pytest.MonkeyPatch, folder: str
) -> None:
    if folder == "the repository's root":
        monkeypatch.chdir(REPO_ROOT)
    # What a command would open, were it not kept from it.
    assert open_bucket(os.environ) is not None

    assert wowperf.cli.shared_bucket() is None


@pytest.mark.parametrize("asked", [["export"], ["query", "SELECT 1", "--source", "bucket"]])
def test_no_command_of_the_lab_gets_it(named_twice: Path, asked: list[str]) -> None:
    result = runner.invoke(app, ["lab", *asked, "--data-dir", str(named_twice)])

    assert result.exit_code == 1
    assert "No bucket is named here" in result.stderr


def test_a_command_run_in_a_process_of_its_own_gets_no_bucket_either(with_dotenv: Path) -> None:
    """No replaced function follows it there: the environment holds settings no bucket opens on,
    and wins over the `.env` of the folder worked in."""
    result = subprocess.run(
        [sys.executable, "-c", "from wowperf.cli import shared_bucket; print(shared_bucket())"],
        capture_output=True, text=True, cwd=with_dotenv, check=False,
    )

    assert (result.returncode, result.stdout) == (1, "")
    assert "BucketError: WOWPERF_R2_ENDPOINT holds a space" in result.stderr


def test_a_test_that_undoes_its_own_changes_stays_kept_from_it(
    named_twice: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.undo()

    assert wowperf.cli.shared_bucket() is None
    assert not [name for name in SETTINGS if os.environ[name] == NAMED[name]]

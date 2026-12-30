# ABOUTME: End-to-end: the page of a night no base holds, fetched from Warcraft Logs, then drawn
# ABOUTME: again from the local base for no request. Marked e2e; spends about 70 points a pull.

import os
from pathlib import Path

import pytest
from typer.testing import CliRunner

from wowperf.adapters.config.dotenv import apply_dotenv
from wowperf.cli import app
from wowperf.lab.bucket import SETTINGS
from wowperf.urls import parse_report_url

SHORT = "WOWPERF_E2E_LAB_SHORT_REPORT"
runner = CliRunner()


@pytest.mark.e2e
def test_a_night_no_base_holds_is_fetched_drawn_and_then_read_for_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """No bucket is named for this test, whatever the `.env` says: a night the raid has shared
    would be read there, and one the bucket's silence hides is never fetched."""
    for name in SETTINGS:
        monkeypatch.setenv(name, "")
    apply_dotenv(Path.cwd() / ".env", os.environ)
    address = os.environ.get(SHORT)
    if not address:
        pytest.fail(f"Set {SHORT} in .env to a short report of one boss; see .env.example")
    code, _ = parse_report_url(address)
    command = ["lab", "night", code, "--data-dir", str(tmp_path), "--out", str(tmp_path / "out")]

    first = runner.invoke(app, command)

    assert first.exit_code == 0, first.stderr
    assert f"{code} is in no base here" in first.stderr
    assert "Rate limit:" in first.stderr
    [page] = (tmp_path / "out").glob("*.html")
    drawn = page.read_bytes()

    again = runner.invoke(app, command)

    assert again.exit_code == 0, again.stderr
    assert "Rate limit:" not in again.stderr
    assert page.read_bytes() == drawn

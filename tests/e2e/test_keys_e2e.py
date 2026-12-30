# ABOUTME: One real key kept by `wowperf keys add`, asked about offline, then removed.
# ABOUTME: Excluded from the default suite because it needs a network and spends API quota.

"""Asserts shapes and invariants only, never a name: the character is a real person, named only
in the untracked `.env`. The ceiling leaves room for the rankings and for one key."""

import csv
import io
import os
from pathlib import Path

import pytest
from typer.testing import CliRunner

from wowperf.adapters.config.dotenv import apply_dotenv
from wowperf.cli import app
from wowperf.keys.people import read_people
from wowperf.keys.tables import KEY_TABLES

pytestmark = pytest.mark.e2e

QUIET = {"deaths", "resurrections", "healing", "missing_streams"}
"""The tables a good key may leave empty: nobody died in it, or nothing is missing."""


def test_a_real_key_is_kept_asked_about_and_removed(tmp_path: Path) -> None:
    apply_dotenv(Path.cwd() / ".env", os.environ)
    url = os.environ.get("WOWPERF_E2E_CHARACTER")
    if not url:
        pytest.fail(
            "Set WOWPERF_E2E_CHARACTER in .env to a character URL with ?zone=<id>; "
            "see .env.example."
        )

    def keys(*arguments: str) -> str:
        result = CliRunner().invoke(app, ["keys", *arguments, "--data-dir", str(tmp_path)])
        assert result.exit_code == 0, f"{result.stderr}\n{result.exception!r}"
        return result.stdout

    added = keys("add", url, "--guest", "--max-points", "60", "--reserve", "0")
    assert "1 key loaded" in added

    counts = " UNION ALL ".join(f"SELECT '{table}', count(*) FROM {table}" for table in KEY_TABLES)
    rows = dict(list(csv.reader(io.StringIO(keys("query", counts))))[1:])
    assert {table for table, count in rows.items() if count == "0"} <= QUIET
    assert rows["players"] == "5"
    assert rows["missing_streams"] == "0"
    [_, known] = csv.reader(io.StringIO(keys("query", "SELECT count(actor_id) FROM people_keys")))
    assert known == ["1"], "the character was not found in the party of their own key"
    [_, apart] = csv.reader(io.StringIO(keys(
        "query",
        "SELECT count(*) FROM damage_by_ability WHERE actor_id IS NULL",
    )))
    assert apart == ["0"]

    assert "0 keys loaded" not in keys("load")
    keys("purge", "--character", url, "--yes")
    assert not any((tmp_path / "raw").glob("*/*"))
    assert read_people(tmp_path / "people.toml") == ()
    emptied = " UNION ALL ".join(
        f"SELECT '{table}', count(*) FROM {table}" for table in ("keys", "players", "people")
    )
    left = dict(list(csv.reader(io.StringIO(keys("query", emptied))))[1:])
    assert left == {"keys": "0", "players": "0", "people": "0"}

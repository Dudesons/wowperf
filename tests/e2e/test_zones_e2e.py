# ABOUTME: The list of zones against the live API: a raid the lab already reads must be in it.
# ABOUTME: Excluded from the default suite because it needs a network and spends API quota.

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from wowperf.cli import app

pytestmark = pytest.mark.e2e


# By its id, one zone is asked for; by a boss's name, the whole list is.
@pytest.mark.parametrize("sought", ["53", "kith'ix"])
def test_a_known_raid_is_found_with_its_bosses_and_its_difficulties(
    tmp_path: Path, sought: str
) -> None:
    result = CliRunner().invoke(app, ["zones", sought, "--json", "--cache-dir", str(tmp_path)])

    assert result.exit_code == 0, f"{result.stderr}\n{result.exception!r}"
    [zone] = json.loads(result.stdout)
    # Zone 53 and these two encounters are what the kill boards the lab draws were read at.
    assert zone["id"] == 53
    assert {3492, 3513} <= {boss["id"] for boss in zone["encounters"]}
    assert {3, 4, 5} <= {difficulty["id"] for difficulty in zone["difficulties"]}
    assert zone["expansion"]["name"]

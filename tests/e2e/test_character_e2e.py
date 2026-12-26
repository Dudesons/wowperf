# ABOUTME: The character command against the live API: one real character, every file it writes.
# ABOUTME: Excluded from the default suite because it needs a network and spends API quota.

"""Asserts shapes and invariants only, never a name: the character is a real person, named only
in the untracked `.env`."""

import json
import os
import re
from pathlib import Path

import pytest
from typer.testing import CliRunner

from wowperf.adapters.config.dotenv import apply_dotenv
from wowperf.cli import app
from wowperf.domain.character.patterns import DIRECTIONS_WITHHELD_ID
from wowperf.domain.report.character_figures import (
    DUNGEONS_LEFT_OUT,
    RUNS_READ,
    RUNS_TIMED,
    CharacterFigure,
)

pytestmark = pytest.mark.e2e


def test_character_writes_a_page_whose_every_finding_is_badged(tmp_path: Path) -> None:
    apply_dotenv(Path.cwd() / ".env", os.environ)
    url = os.environ.get("WOWPERF_E2E_CHARACTER")
    if not url:
        pytest.fail(
            "Set WOWPERF_E2E_CHARACTER in .env to a character URL with ?zone=<id>; "
            "see .env.example."
        )

    result = CliRunner().invoke(app, ["character", url, "--out", str(tmp_path)])

    assert result.exit_code == 0, f"{result.stderr}\n{result.exception!r}"
    [directory] = [one for one in tmp_path.iterdir() if one.is_dir()]
    payload = json.loads((directory / "character.json").read_text(encoding="utf-8"))
    assert (directory / "character.html").is_file()
    # Not `not payload["failed"]`: one run may legitimately fail live. But when every chosen
    # run fails the command still exits 0, and the loop below would then check nothing.
    assert payload["runs"], "no run loaded, so the checks below assert nothing"
    for run in payload["runs"]:
        assert (directory / run["findings_file"]).is_file()
        assert (directory / run["report_file"]).is_file()
    ids = [finding["id"] for finding in payload["findings"]]
    assert len(ids) == len(set(ids))
    for finding in payload["findings"]:
        assert finding["confidence"] in {"measured", "derived", "inferred"}
        is_direction = (
            finding["id"].startswith("character.direction.")
            and finding["id"] != DIRECTIONS_WITHHELD_ID
        )
        if is_direction:
            assert finding["quantifier"] == "every"

    page = (directory / "character.html").read_text(encoding="utf-8")
    # Every finding has exactly one place on the page, a card's or a row's: a link to it
    # from a note or from another finding lands, and lands once.
    for finding_id in ids:
        assert page.count(f'id="finding-{finding_id}"') == 1, finding_id

    figures = payload["figures"]
    keys = [figure["key"] for figure in figures]
    assert keys[:3] == [RUNS_READ, RUNS_TIMED, DUNGEONS_LEFT_OUT]
    assert len(keys) == len(set(keys))
    assert figures[0]["ours"] == str(len(payload["runs"]))
    for figure in figures:
        assert set(figure) == set(CharacterFigure.model_fields)
        assert figure["confidence"] in {"measured", "derived", "inferred"}
    # Each figure after the three counts is one row of the page's tables, and its finding
    # is the row's own anchor.
    rows = figures[3:]
    row_ids = re.findall(r'<tr id="finding-([^"]+)">', page)
    assert sorted(row_ids) == sorted(figure["finding_id"] for figure in rows)
    assert all(figure["finding_id"] in ids for figure in rows)
    assert ('<table class="run-rows">' in page) == bool(rows)
    # Not `assert rows`: a character whose runs agree on nothing has no row, and the page
    # is then right to draw no table. But a row must count its runs among those read.
    for figure in rows:
        counted = re.fullmatch(r"(\d+) of (\d+) runs", figure["ours"])
        assert counted is not None, figure["ours"]
        assert int(counted[1]) <= int(counted[2]) <= len(payload["runs"])

# ABOUTME: Command-level tests for `lab reports`: the lines it prints, its JSON, what `--ask`
# ABOUTME: sends, what it refuses before any request, and that it leaves nothing on disk.

import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from typer.testing import CliRunner

from tests.lab.zone_reports import BOSS, DAY, NIGHT, ZONE, ReportsApi, pull, report
from tests.test_cli import plain
from wowperf.cli import app

NIGHTS = [[
    report("testcodeOLDD", NIGHT - DAY, pull(12, 3_600_000, 95, percentage=7.5, size=14)),
    report("testcodeNEWW", NIGHT, pull(4, 600_000, 312.5, percentage=43.21),
           pull(7, 1_200_000, 401, kill=True)),
    report("testcodeNONE", NIGHT),
]]


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An empty working directory, so that a file the command left would be seen."""
    monkeypatch.chdir(tmp_path)
    return tmp_path


def invoke(api: ReportsApi, *args: str) -> Any:
    real_client = httpx.Client
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(httpx, "Client",
                   lambda *_, **__: real_client(transport=httpx.MockTransport(api.handler)))
        mp.setenv("WCL_CLIENT_ID", "id")
        mp.setenv("WCL_CLIENT_SECRET", "secret")
        return CliRunner().invoke(app, ["lab", "reports", *args])


def test_it_names_the_boss_then_lists_each_pull_then_the_command_for_the_first_kill(
    here: Path,
) -> None:
    result = invoke(ReportsApi(NIGHTS), str(BOSS))

    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines() == [
        "Azhemoth (encounter 53540), The Worldcore (PTR) (zone 60)",
        "testcodeNEWW  fight  4  2026-12-28  difficulty 4  size 20  43.2% left  5:12",
        "testcodeNEWW  fight  7  2026-12-28  difficulty 4  size 20  kill        6:41",
        "testcodeOLDD  fight 12  2026-12-27  difficulty 4  size 14  7.5% left   1:35",
        "The first kill listed, read as another guild's pull (add --ask to be told its cost "
        "first):",
        "  wowperf lab provision testcodeNEWW --fight 7 --others",
    ]


def test_how_far_it_read_and_what_it_spent_are_said_apart_from_the_answer(here: Path) -> None:
    result = invoke(ReportsApi(NIGHTS), str(BOSS))

    said = plain(result.stderr)
    assert "1 page read: 3 reports, 2 with a pull of the boss. The zone has no more." in said
    assert "Rate limit:" in said
    assert "ZoneReports" in said


def test_with_no_kill_listed_it_says_how_a_pull_is_read(here: Path) -> None:
    api = ReportsApi([[report("testcodeAAAA", NIGHT, pull(9, 0, 60))]])

    result = invoke(api, str(BOSS))

    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines()[-1] == (
        "No kill is listed. `wowperf lab provision <code> --fight N --others` reads a pull as "
        "another guild's."
    )


def test_json_carries_the_listing_and_nothing_else_on_stdout(here: Path) -> None:
    result = invoke(ReportsApi(NIGHTS), str(BOSS), "--json", "--count", "1")

    assert result.exit_code == 0, result.output
    answer = json.loads(result.stdout)
    assert answer["boss"] == {"id": BOSS, "name": "Azhemoth"}
    assert answer["zone"] == {"id": ZONE, "name": "The Worldcore (PTR)"}
    assert [one["code"] for one in answer["reports"]] == ["testcodeNEWW"]
    assert answer["command"] == "wowperf lab provision testcodeNEWW --fight 7 --others"


def test_the_options_reach_the_request_and_the_reading(here: Path) -> None:
    api = ReportsApi([NIGHTS[0], NIGHTS[0], NIGHTS[0]])

    result = invoke(api, str(BOSS), "--difficulty", "4", "--count", "9", "--max-points", "45")

    assert result.exit_code == 0, result.output
    pages = [variables for name, variables in api.calls if name == "ZoneReports"]
    assert [(one["page"], one["difficulty"]) for one in pages] == [(1, 4), (2, 4)]
    assert "The next page would pass --max-points 45; the zone has more." in plain(result.stderr)


def test_nothing_is_kept_on_disk(here: Path) -> None:
    invoke(ReportsApi(NIGHTS), str(BOSS))

    assert list(here.iterdir()) == []


def test_ask_sends_the_one_request_and_says_what_a_page_costs(here: Path) -> None:
    api = ReportsApi(NIGHTS)

    result = invoke(api, str(BOSS), "--ask")

    assert result.exit_code == 0, result.output
    assert [name for name in api.operations() if name != "RateLimit"] == ["EncounterName"]
    assert result.stdout.splitlines() == [
        "Azhemoth (encounter 53540), The Worldcore (PTR) (zone 60)",
        "A page lists 20 public reports of the zone with their pulls of the boss and should "
        "cost about 20 points, a point a report. Under --max-points 40, 2 pages at most are "
        "read, until 5 reports hold the boss.",
    ]


def test_ask_as_json_gives_the_same_figures(here: Path) -> None:
    result = invoke(ReportsApi(NIGHTS), str(BOSS), "--ask", "--json", "--max-points", "70")

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == {
        "boss": {"id": BOSS, "name": "Azhemoth"},
        "zone": {"id": ZONE, "name": "The Worldcore (PTR)"},
        "page": {"reports": 20, "estimated_points": 20},
        "count": 5,
        "max_points": 70,
        "pages_at_most": 3,
    }


def test_a_boss_no_report_listed_holds_is_an_error_after_saying_how_far_it_read(
    here: Path,
) -> None:
    result = invoke(ReportsApi([[report("testcodeNONE", NIGHT)]]), str(BOSS))

    assert result.exit_code == 1
    assert result.stdout.splitlines() == [
        "Azhemoth (encounter 53540), The Worldcore (PTR) (zone 60)"
    ]
    said = plain(result.stderr)
    assert "1 page read: 1 reports, 0 with a pull of the boss. The zone has no more." in said
    assert "No public report read holds a pull of this boss" in said
    assert "Rate limit:" in said


def test_an_encounter_warcraft_logs_does_not_know_is_an_error(here: Path) -> None:
    result = invoke(ReportsApi([], boss=False), str(BOSS))

    assert result.exit_code == 1
    assert result.stdout == ""
    assert "no encounter 53540" in result.stderr


@pytest.mark.parametrize(
    ("option", "value", "named"),
    [
        ("--count", "0", "--count"),
        ("--max-points", "19", "--max-points"),
        ("--max-points", "nan", "--max-points"),
        ("--reserve", "1", "--reserve"),
    ],
)
def test_an_option_it_cannot_honour_is_refused_before_any_request(
    here: Path, option: str, value: str, named: str
) -> None:
    api = ReportsApi(NIGHTS)

    result = invoke(api, str(BOSS), option, value)

    assert result.exit_code == 2
    assert named in plain(result.output)
    assert api.calls == []

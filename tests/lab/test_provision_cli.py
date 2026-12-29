# ABOUTME: Command-level tests for `lab provision`'s options: a pull read as another guild's,
# ABOUTME: what `--ask` reads and answers, and what a ceiling in points leaves out.

import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from tests.lab.fixture import CODE, LabApi, provisioned
from tests.lab.test_lab_cli import wire, wire_recording_every_request
from tests.test_cli import plain
from wowperf.cli import app
from wowperf.lab.level import our_reports
from wowperf.lab.store import open_reading, windows_held

runner = CliRunner()


@pytest.fixture
def lab_api(monkeypatch: pytest.MonkeyPatch) -> LabApi:
    return wire(monkeypatch, LabApi())


def provision(tmp_path: Path, *args: str) -> Any:
    return runner.invoke(app, ["lab", "provision", CODE, *args, "--data-dir", str(tmp_path)])


def rows(tmp_path: Path, question: str) -> list[tuple[Any, ...]]:
    con = open_reading(tmp_path / "lab.duckdb")
    try:
        return con.execute(question).fetchall()
    finally:
        con.close()


def test_others_without_a_fight_is_refused_before_any_request(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """It would read every boss pull of a stranger's night."""
    paths = wire_recording_every_request(monkeypatch)

    result = provision(tmp_path, "--others")

    assert result.exit_code == 1
    assert "--fight" in plain(result.stderr)
    assert paths == []
    assert not (tmp_path / "raw").exists()


def test_a_pull_read_with_others_is_filed_and_loaded_as_another_guild_s(
    lab_api: LabApi, tmp_path: Path
) -> None:
    result = provision(tmp_path, "--others", "--fight", "22")

    assert result.exit_code == 0, result.stderr
    assert f"1 pull of {CODE} loaded into" in result.stdout
    assert "as another guild's" in result.stdout
    assert (tmp_path / "raw" / "others" / CODE / "22").is_dir()
    assert not (tmp_path / "raw" / "ours").exists()
    assert rows(tmp_path, "SELECT fight_id, side FROM fights") == [(22, "others")]
    # The lean profile: no aura table, and no mechanic's request.
    assert "AuraTable" not in lab_api.operations()


def test_a_pull_read_with_others_is_no_night_of_ours_and_no_reference_kill(
    lab_api: LabApi, tmp_path: Path
) -> None:
    provision(tmp_path, "--others", "--fight", "22")

    con = open_reading(tmp_path / "lab.duckdb")
    try:
        assert our_reports(con) == frozenset()
    finally:
        con.close()
    assert windows_held(tmp_path / "lab.duckdb", CODE) == {}
    assert rows(tmp_path, "SELECT count(*) FROM reference_kills") == [(0,)]


def test_what_a_pull_of_theirs_is_never_asked_for_is_not_said_to_be_missing(
    lab_api: LabApi, tmp_path: Path
) -> None:
    result = provision(tmp_path, "--others", "--fight", "22")

    assert "cheat deaths" not in plain(result.stderr)


def test_with_others_a_fight_named_in_the_url_is_enough(lab_api: LabApi, tmp_path: Path) -> None:
    url = f"https://www.warcraftlogs.com/reports/{CODE}?fight=22"

    result = runner.invoke(
        app, ["lab", "provision", url, "--others", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    assert rows(tmp_path, "SELECT fight_id, side FROM fights") == [(22, "others")]


def test_a_report_of_ours_is_not_read_as_another_guild_s(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    provisioned(tmp_path / "raw")
    paths = wire_recording_every_request(monkeypatch)

    result = provision(tmp_path, "--others", "--fight", "30")

    assert result.exit_code == 1
    assert "one of ours" in plain(result.stderr)
    assert paths == []
    assert not (tmp_path / "raw" / "others").exists()


def test_ask_reads_the_fight_list_alone_and_keeps_nothing(
    lab_api: LabApi, tmp_path: Path
) -> None:
    result = provision(tmp_path, "--ask")

    assert result.exit_code == 0, result.stderr
    assert lab_api.operations() == ["RateLimit", "Fights", "RateLimit"]
    assert not (tmp_path / "raw").exists()
    assert not (tmp_path / "lab.duckdb").exists()
    assert "Rate limit:" in plain(result.stderr)


def test_ask_counts_every_boss_pull_of_ours_at_what_one_should_cost(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """Two boss pulls at 70 points each; the ceiling adds the report's lists and what is kept
    in hand, to the ten above."""
    answer = json.loads(provision(tmp_path, "--ask").stdout)

    assert answer["report"] == CODE
    assert answer["side"] == "ours"
    assert (answer["asked"], answer["held"], answer["missing"]) == (2, 0, 2)
    assert answer["fights"] == [22, 30]
    assert answer["estimated_points"] == 140
    assert "70 points" in answer["note"]
    assert answer["command"] == (
        f"wowperf lab provision {CODE} --fight 22 --fight 30 --max-points 160 "
        f"--data-dir {tmp_path.resolve().as_posix()}"
    )


def test_ask_prices_another_guild_s_pull_by_its_length(lab_api: LabApi, tmp_path: Path) -> None:
    """374 s at 6 points a minute, and 2 for the players' details: 39.4."""
    answer = json.loads(provision(tmp_path, "--ask", "--others", "--fight", "22").stdout)

    assert answer["side"] == "others"
    assert (answer["asked"], answer["held"], answer["missing"]) == (1, 0, 1)
    assert answer["estimated_points"] == 40
    assert "6 points a minute" in answer["note"]
    assert answer["command"] == (
        f"wowperf lab provision {CODE} --fight 22 --others --max-points 60 "
        f"--data-dir {tmp_path.resolve().as_posix()}"
    )


def test_ask_counts_a_pull_already_here_as_held(lab_api: LabApi, tmp_path: Path) -> None:
    provisioned(tmp_path / "raw", (22,))

    answer = json.loads(provision(tmp_path, "--ask", "--max-points", "90").stdout)

    assert (answer["asked"], answer["held"], answer["missing"]) == (2, 1, 1)
    assert answer["fights"] == [30]
    assert answer["estimated_points"] == 70
    assert "--fight 30 --max-points 90" in answer["command"]


def test_ask_has_no_command_where_every_pull_is_here(lab_api: LabApi, tmp_path: Path) -> None:
    provisioned(tmp_path / "raw", (22,))

    answer = json.loads(provision(tmp_path, "--ask", "--fight", "22").stdout)

    assert (answer["missing"], answer["estimated_points"], answer["command"]) == (0, 0, None)


def test_a_pull_whose_estimate_would_pass_the_ceiling_is_not_read(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """As in `test_provision_ceiling`: 45 points pay for fight 30 and not for fight 22."""
    result = provision(
        tmp_path, "--others", "--fight", "22", "--fight", "30", "--max-points", "45"
    )

    assert result.exit_code == 0, result.stderr
    assert lab_api.operations_of(22) == []
    assert "1 pull left out under --max-points 45: fight 22" in plain(result.stderr)
    assert rows(tmp_path, "SELECT fight_id FROM fights") == [(30,)]


def test_a_night_of_ours_left_out_whole_under_the_ceiling_fails(
    lab_api: LabApi, tmp_path: Path
) -> None:
    result = provision(tmp_path, "--max-points", "50")

    assert result.exit_code == 1
    said = plain(result.stderr)
    assert "2 pulls left out under --max-points 50: fights 22 and 30" in said
    assert f"No pull of {CODE} was loaded" in said
    assert "AuraTable" not in lab_api.operations()


def test_a_ceiling_met_on_the_report_s_own_lists_is_said_in_one_line(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    wire(monkeypatch, LabApi(spent=0.0, cost=4.0))

    result = provision(tmp_path, "--fight", "22", "--max-points", "9")

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    assert "--max-points 9 is reached" in plain(result.stderr)


def test_a_ceiling_under_which_nothing_could_be_sent_is_refused_before_any_request(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    paths = wire_recording_every_request(monkeypatch)

    result = provision(tmp_path, "--fight", "22", "--max-points", "8")

    assert result.exit_code == 2
    assert "--max-points" in plain(result.output)
    assert paths == []

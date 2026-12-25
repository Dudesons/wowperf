# ABOUTME: Behaviour tests for `wowperf lab follow`, offline, over a fake night that grows.
# ABOUTME: The real wiring runs end to end; only the waits are taken out, and Ctrl+C ends it.

import re
import time
from collections.abc import Callable
from pathlib import Path

import pytest
from typer.testing import CliRunner

from tests.lab.boss_files import BROKEN_EGGS, use_boss_files
from tests.lab.fixture import CODE, LabApi
from tests.lab.growing_night import GrowingNight
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_follow import FIRST, SECOND, ULATEK
from tests.lab.test_lab_cli import REPLACED, fights_in, outdate_the_eggs, wire
from tests.test_cli import plain
from wowperf.adapters.wcl.queries import LIVE_FIGHTS_QUERY
from wowperf.cli import _spent_so_far, app
from wowperf.lab.follow import LOOK

runner = CliRunner()


def stop_after(monkeypatch: pytest.MonkeyPatch, looks: int) -> list[float]:
    """Wait for nothing, and press Ctrl+C at the wait that follows the last of `looks`."""
    waits: list[float] = []

    def sleep(seconds: float) -> None:
        waits.append(seconds)
        if len(waits) == looks:
            raise KeyboardInterrupt

    monkeypatch.setattr(time, "sleep", sleep)
    return waits


def follow(data: Path, *options: str) -> list[str]:
    return ["lab", "follow", CODE, "--data-dir", str(data), "--out", str(data / "out"), *options]


def test_a_night_is_followed_until_ctrl_c_and_its_page_is_the_one_lab_night_writes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    wire(monkeypatch, GrowingNight({}, FIRST, SECOND))
    waits = stop_after(monkeypatch, looks=4)

    result = runner.invoke(app, follow(tmp_path))

    assert result.exit_code == 0, result.output
    assert waits == [LOOK] * 4
    assert fights_in(tmp_path / "lab.duckdb") == [(30,), (31,)]
    page = tmp_path / "out" / f"{CODE}-{ULATEK}.html"
    followed = page.read_text(encoding="utf-8")
    assert_self_contained(followed)
    ordinary = runner.invoke(
        app, ["lab", "night", CODE, "--data-dir", str(tmp_path), "--out", str(tmp_path / "out")]
    )
    assert ordinary.exit_code == 0, ordinary.stderr
    assert page.read_text(encoding="utf-8") == followed


def test_a_followed_night_is_said_pull_by_pull_and_loads_again_offline(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    api = wire(monkeypatch, GrowingNight({}, FIRST, SECOND))
    stop_after(monkeypatch, looks=4)

    result = runner.invoke(app, follow(tmp_path))

    assert result.exit_code == 0, result.output
    assert plain(result.stdout).count(f"1 pull of {CODE} loaded into") == 2
    asked = len(api.calls)
    again = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])
    assert again.exit_code == 0, again.stderr
    assert f"2 pulls of {CODE} loaded into" in plain(again.stdout)
    assert len(api.calls) == asked


def test_a_followed_pull_says_which_mechanic_s_tables_it_replaced(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    wire(monkeypatch, GrowingNight(FIRST))
    stop_after(monkeypatch, looks=1)
    outdate_the_eggs(tmp_path / "lab.duckdb")

    result = runner.invoke(app, follow(tmp_path))

    assert result.exit_code == 0, result.output
    assert plain(result.stderr).count(REPLACED) == 1
    assert "wowperf lab load --all" in plain(result.stderr)


def test_the_opening_and_reading_lines_say_when_and_the_spend_closes_the_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    api = wire(monkeypatch, GrowingNight(FIRST))
    stop_after(monkeypatch, looks=1)

    result = runner.invoke(app, follow(tmp_path))

    said = plain(result.stdout).splitlines()
    assert re.fullmatch(rf"\d\d:\d\d:\d\d Following {CODE}, a look every 15 s\. .*", said[0])
    [reading] = [line for line in said if "Reading fight 30, 1 of 1." in line]
    assert re.match(r"\d\d:\d\d:\d\d ", reading)
    spent = plain(result.stderr)
    assert re.search(r"Points spent: \d+\.\d\d, the last query not counted; ", spent)
    assert spent.index("Points spent:") < spent.index("Where they went:")
    assert "LiveFights" in spent
    # What the night cost is told without a request that a spent budget would hold up.
    assert "RateLimit" not in api.operations()


def test_the_boss_named_is_followed_alone(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    wire(monkeypatch, GrowingNight({22: (1_000, 200_000, False), **SECOND}))
    stop_after(monkeypatch, looks=1)

    result = runner.invoke(app, follow(tmp_path, "--boss", "3421"))

    assert result.exit_code == 0, result.output
    assert fights_in(tmp_path / "lab.duckdb") == [(22,)]


def test_the_reserve_asked_for_is_the_one_kept(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The fixture reports 100 of 3600 points spent."""
    wire(monkeypatch, GrowingNight(FIRST))
    stop_after(monkeypatch, looks=2)

    result = runner.invoke(app, follow(tmp_path, "--reserve", "0.98"))

    assert "the 98% reserve reached" in plain(result.stdout)


def test_a_private_report_is_refused_with_no_traceback(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    wire(monkeypatch, LabApi(private=True))
    # Were it let pass, the command would wait for real, a minute at a time, for an hour.
    stop_after(monkeypatch, looks=1)

    result = runner.invoke(app, follow(tmp_path))

    assert result.exit_code == 1
    said = plain(result.stderr)
    assert re.search(r"^\d\d:\d\d:\d\d .*was not found, or is not accessible", said, re.MULTILINE)
    assert "Traceback" not in result.output
    assert not (tmp_path / "lab.duckdb").exists()


def break_the_eggs(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[str]:
    use_boss_files(monkeypatch, tmp_path / "bosses", ulatek=BROKEN_EGGS)
    return []


@pytest.mark.parametrize(
    ("prepare", "code", "named"),
    [(break_the_eggs, 1, "[eggs]"), (lambda *_: ["--reserve", "1"], 2, "--reserve")],
    ids=["a broken boss file", "a reserve it cannot keep"],
)
def test_what_can_be_refused_beforehand_costs_no_request(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    prepare: Callable[[pytest.MonkeyPatch, Path], list[str]],
    code: int,
    named: str,
) -> None:
    api = wire(monkeypatch, GrowingNight(FIRST))
    options = prepare(monkeypatch, tmp_path)

    result = runner.invoke(app, follow(tmp_path, *options))

    assert result.exit_code == code, result.output
    assert named in plain(result.stderr)
    assert api.calls == []


SHARED = "what another command spent meanwhile is counted in it"


@pytest.mark.parametrize(
    ("readings", "expected"),
    [
        pytest.param(
            [100.0, 102.0],
            f"Points spent: 2.00, the last query not counted; {SHARED}; "
            "3498.00 of 3600 remain this hour.",
            id="no-reset",
        ),
        pytest.param(
            [3000.0, 3010.0, 5.0, 15.0],
            "Points spent: 20.00, the last query not counted, nor the last one before the "
            f"hourly reset; {SHARED}; 3585.00 of 3600 remain this hour.",
            id="one-reset",
        ),
        pytest.param(
            [3000.0, 3010.0, 5.0, 3400.0, 2.0, 12.0],
            "Points spent: 3415.00, the last query not counted, nor the last one before each "
            f"of the 2 hourly resets; {SHARED}; 3588.00 of 3600 remain this hour.",
            id="two-resets",
        ),
    ],
)
def test_the_spend_is_read_off_the_counter_each_query_carried(
    readings: list[float], expected: str
) -> None:
    api = LabApi()
    client = api.client()
    for spent in readings:
        api.spent = spent
        client.execute(LIVE_FIGHTS_QUERY, {"code": CODE})

    assert _spent_so_far(client) == expected


def test_a_spend_with_no_quota_reading_says_nothing_of_what_remains() -> None:
    expected = f"Points spent: 0.00, the last query not counted; {SHARED}."

    assert _spent_so_far(LabApi().client()) == expected

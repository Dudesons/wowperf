# ABOUTME: A strategy's reminders as the plan of raid cooldowns a night was held to.
# ABOUTME: Which nights it held, what is refused, and what the night page and `lab plan` say of it.

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from tests.lab.rows import ENCOUNTER, PULL_MS, enemy_cast, put
from tests.lab.strat_files import DOME, ECLIPSE, HYMN, strategy, write_strategy
from tests.lab.test_cooldown_rows import LISTED, MAGE, PRIEST, casts, measured, our_night
from tests.lab.test_cooldown_rows import read as read_cooldowns_of
from tests.lab.test_night_measures import DAY
from tests.test_cli import plain
from wowperf.cli import app
from wowperf.lab.cooldown_moments import Stage
from wowperf.lab.cooldown_plan import Plan, Plans
from wowperf.lab.night import write_night_page
from wowperf.lab.nights import NightFacts
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan_lines import Outcome
from wowperf.lab.plan_rows import plan_notices, read_plan_lines
from wowperf.lab.store import connect
from wowperf.lab.strat import parse_strategy
from wowperf.lab.strat_plan import StrategyPlans, strategy_asking, with_strategy
from wowperf.lab.strat_reminders import lines_of
from wowperf.storage.database import Connection

NIGHTS = ("aaaaBBBBccccDDD1", "aaaaBBBBccccDDD2", "aaaaBBBBccccDDD3")
"""Our nights of 2, 3 and 4 January 1970: `DAY` counts from the clock's start."""

runner = CliRunner()


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def three_nights(con: Connection) -> None:
    """Three nights of two pulls, whose eclipse ends at 104 s and at 106 s."""
    for day, code in enumerate(NIGHTS, start=1):
        our_night(con, code, day=day)
    put(con, "enemy_casts", *(
        enemy_cast(n, 1, at_ms, ECLIPSE, report_code=code)
        for code in NIGHTS for n, at_ms in ((1, 104_000), (2, 106_000), (2, 130_000))
    ))


def written(tmp_path: Path, day: str, **changes: Any) -> Path:
    return write_strategy(tmp_path / "strats", day, **changes)


def planned(con: Connection, tmp_path: Path, plans: Plans | None = None) -> StrategyPlans:
    night = NIGHTS[-1]
    return with_strategy(
        con, tmp_path, plans or Plans(), measured(con, night), read_cooldowns_of(con, night)
    )


def test_the_reminders_for_a_raid_cooldown_are_the_plan_of_the_night(
    con: Connection, tmp_path: Path
) -> None:
    three_nights(con)
    path = written(tmp_path, "1970-01-03")

    found = planned(con, tmp_path)

    plan = found.plans.in_force
    assert plan is not None and (plan.source, plan.night) == (path, NIGHTS[0])
    # The dome counts 12 s from the eclipse, 105 s in on the median pull, and Stage Two opens at
    # 100 s. The healers' reminder, the one with no button and the one of no list ask for nothing.
    assert [(each.stage, each.at_ms, each.player, each.cooldown) for each in plan.lines] == [
        (Stage(1), 50_000, "Emberkin", "Long Hymn"), (Stage(2), 17_000, "Stonewake", "Grand Dome"),
    ]
    assert plan.lines[1].others == ("Кириллица",)
    assert found.plans.held == {NIGHTS[1], NIGHTS[2]}
    assert found.notices == ()


def test_a_strategy_that_moves_no_raid_cooldown_goes_on_holding_the_raid(
    con: Connection, tmp_path: Path
) -> None:
    three_nights(con)
    written(tmp_path, "1970-01-02")
    written(tmp_path, "1970-01-04", moments=[])

    assert planned(con, tmp_path).plans.held == set(NIGHTS)

    moved = strategy()["reminders"]
    moved[0]["at_s"] = 60
    written(tmp_path, "1970-01-04", reminders=moved)

    assert planned(con, tmp_path).plans.held == {NIGHTS[2]}


def test_a_night_with_no_strategy_keeps_its_plans(con: Connection, tmp_path: Path) -> None:
    three_nights(con)
    written(tmp_path, "1970-01-05")
    plans = Plans(in_force=Plan(night=NIGHTS[0], status=NoteStatus.VALIDATED))

    assert planned(con, tmp_path, plans) == StrategyPlans(plans)


def test_a_strategy_that_asks_for_no_raid_cooldown_changes_nothing_and_is_said(
    con: Connection, tmp_path: Path
) -> None:
    three_nights(con)
    path = written(tmp_path, "1970-01-03", reminders=strategy()["reminders"][2:])
    plans = Plans(in_force=Plan(night=NIGHTS[0], status=NoteStatus.VALIDATED))

    assert planned(con, tmp_path, plans) == StrategyPlans(
        plans, (f"the strategy at {path} asks no player for a raid cooldown",)
    )


def test_a_plan_and_a_strategy_that_both_hold_a_night_are_refused_by_name(
    con: Connection, tmp_path: Path
) -> None:
    three_nights(con)
    path = written(tmp_path, "1970-01-03")
    plans = Plans(in_force=Plan(night=NIGHTS[0], status=NoteStatus.VALIDATED))

    with pytest.raises(ValueError) as refused:
        planned(con, tmp_path, plans)

    said = str(refused.value)
    assert str(path) in said and f"{NIGHTS[0]}-{ENCOUNTER}.toml" in said


def test_a_reminder_whose_zero_no_pull_casts_is_left_out_and_said(
    con: Connection, tmp_path: Path
) -> None:
    for day, code in enumerate(NIGHTS, start=1):
        our_night(con, code, day=day)
    written(tmp_path, "1970-01-03")

    found = planned(con, tmp_path)

    assert found.plans.in_force is not None
    assert [each.cooldown for each in found.plans.in_force.lines] == ["Long Hymn"]
    [said] = found.notices
    assert "Stonewake's 'DOME'" in said and str(ECLIPSE) in said


def test_the_lines_are_judged_as_a_plan_s_by_any_character(
    con: Connection, tmp_path: Path
) -> None:
    three_nights(con)
    casts(con, NIGHTS[2], 1, PRIEST, HYMN, 52_000)
    casts(con, NIGHTS[2], 1, MAGE, DOME, 130_000)
    path = written(tmp_path, "1970-01-03")
    night, cooldowns = measured(con, NIGHTS[2]), read_cooldowns_of(con, NIGHTS[2])
    phases = {1: "P1", 2: "P2"}

    lines = read_plan_lines(con, night, cooldowns, planned(con, tmp_path).plans, phases)

    assert lines.in_force is not None
    assert {
        rank: each.outcome for rank, each in lines.in_force.given[NIGHTS[2], 1].items()
    } == {0: Outcome.ON_TIME, 1: Outcome.LATE}
    assert lines.in_force.doubts == {}
    assert plan_notices(lines, tmp_path / "plans", ENCOUNTER)[0] == (
        f"the night was held to the raid cooldowns of the strategy at {path}"
    )


def test_a_reminder_counted_from_the_pull_is_judged_at_its_hour_whenever_the_phase_opens(
    con: Connection, tmp_path: Path
) -> None:
    # Stage Two opens at 100 s on the median pull, and at 80 s and 140 s on tonight's two.
    three_nights(con)
    for fight_id, opened_ms in ((1, 80_000), (2, 140_000)):
        con.execute(
            "UPDATE phase_windows SET start_ms = ? "
            "WHERE report_code = ? AND fight_id = ? AND phase_id = 2",
            [fight_id * PULL_MS + opened_ms, NIGHTS[2], fight_id],
        )
        con.execute(
            "UPDATE phase_windows SET end_ms = ? "
            "WHERE report_code = ? AND fight_id = ? AND phase_id = 1",
            [fight_id * PULL_MS + opened_ms, NIGHTS[2], fight_id],
        )
        casts(con, NIGHTS[2], fight_id, PRIEST, HYMN, 121_000)
    at_the_hour = [{**strategy()["reminders"][0], "at_s": 120}]
    written(tmp_path, "1970-01-03", reminders=at_the_hour)
    night, cooldowns = measured(con, NIGHTS[2]), read_cooldowns_of(con, NIGHTS[2])

    plans = planned(con, tmp_path).plans
    lines = read_plan_lines(con, night, cooldowns, plans, {1: "P1", 2: "P2"})

    assert plans.in_force is not None and lines.in_force is not None
    assert [line.stage for line in plans.in_force.lines] == [Stage(2)]
    assert [
        lines.in_force.given[NIGHTS[2], fight_id][0].outcome for fight_id in (1, 2)
    ] == [Outcome.ON_TIME, Outcome.ON_TIME]


def test_a_pull_with_no_phase_beside_those_that_have_some_dates_a_reminder_all_the_same() -> None:
    [hymn, *_] = parse_strategy(Path("x"), json.dumps(strategy())).reminders

    lines, undated = lines_of(
        [hymn], {HYMN: "Long Hymn"}, {Stage(None): 0, Stage(1): 0, Stage(2): 100_000}, {}
    )

    assert [(line.stage, line.at_ms) for line in lines] == [(Stage(1), 50_000)]
    assert undated == ()


def test_a_night_with_no_day_or_no_strategy_is_asked_for_nothing(tmp_path: Path) -> None:
    written(tmp_path, "1970-01-03")

    def asking(start_ms: int | None) -> bool:
        night = NightFacts(report_code="x", report_start_ms=start_ms)
        return strategy_asking(tmp_path, night, ENCOUNTER, 5, LISTED) is not None

    assert [asking(None), asking(DAY), asking(3 * DAY)] == [False, False, True]


REAL = [{
    "player": ["Emberkin"], "spell": 64843, "at_s": 50, "from": "pull", "text": "HYMN",
}]
"""A reminder for Divine Hymn, by the id the project lists."""


def test_the_night_page_words_the_reminders_and_lab_plan_leaves_them_to_raid_strats(
    con: Connection, tmp_path: Path
) -> None:
    our_night(con, NIGHTS[2], day=3)
    put(con, "abilities", {
        "report_code": NIGHTS[2], "ability_id": 64843, "name": "Divine Hymn", "icon": "x.jpg",
    })
    casts(con, NIGHTS[2], 1, PRIEST, 64843, 51_000)
    con.close()
    path = written(tmp_path, "1970-01-03", reminders=REAL)

    page = write_night_page(tmp_path / "lab.duckdb", NIGHTS[2], None, tmp_path / "o")
    drafted = runner.invoke(app, ["lab", "plan", NIGHTS[2], "--data-dir", str(tmp_path)])

    html = page.path.read_text("utf-8")
    assert "Les rappels de la strat du 03/01/1970" in html
    assert "Le plan, ligne par ligne" not in html
    assert "Écrit par le raid leader dans un fichier" not in html
    assert page.plans == (
        f"the night was held to the raid cooldowns of the strategy at {path}",
    )
    assert drafted.exit_code == 1
    assert "export them again" in " ".join(plain(drafted.stderr).split())
    assert not (tmp_path / "plans").exists()



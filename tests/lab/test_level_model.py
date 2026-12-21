# ABOUTME: Unit tests for the boss page's section of kills at our level: its states and figures.
# ABOUTME: Our night's facts and the kills' are built in the test; no guild is ever named.

from datetime import UTC, datetime
from typing import Any

import pytest

from tests.lab.test_boss_model import pull, two_nights
from wowperf.lab.boss_model import (
    BossRows,
    ChosenKill,
    ColumnTone,
    LevelHead,
    LevelRows,
    LevelState,
    build_boss_page,
)
from wowperf.lab.reach import Outcome


def kill(
    code: str, item_level: float, duration_ms: int, day: int, fastest: bool = False
) -> ChosenKill:
    """Another guild's kill, fight 1 of report `code`, killed at 20:00 UTC on `day` December."""
    start = datetime(2026, 12, day, 20, tzinfo=UTC)
    return ChosenKill(
        report_code=code, fight_id=1, kill_start_ms=int(start.timestamp() * 1000),
        duration_ms=duration_ms, item_level=item_level, fastest=fastest,
    )


# Five kills, the fastest quarter of them rounded up being two: ref2 and ref5.
KILLS = (
    kill("ref1", 335.35, 590_000, 1),
    kill("ref2", 335.55, 520_000, 15, fastest=True),
    kill("ref3", 335.45, 600_000, 3),
    kill("ref4", 335.40, 595_000, 4),
    kill("ref5", 335.50, 560_000, 9, fastest=True),
)


def drawn(**changes: Any) -> LevelRows:
    values: dict[str, Any] = {
        "state": LevelState.DRAWN, "report_code": "b17", "item_level": 335.45, "partition": 2,
        "kills": KILLS,
    }
    return LevelRows(**{**values, **changes})


def level_rows(level: LevelRows, **changes: Any) -> BossRows:
    """`two_nights`, the 17th the latest, read against `level`."""
    return two_nights(level=level, **changes)


def test_a_page_built_with_no_kill_loaded_says_so() -> None:
    level = build_boss_page(two_nights()).level

    assert (level.state, level.kills, level.min_kills) == (LevelState.NO_KILLS, 0, 3)
    assert (level.head, level.columns) == (None, ())


@pytest.mark.parametrize(
    ("rows", "kills"),
    [
        (LevelRows(state=LevelState.NO_ITEM_LEVEL), 0),
        (LevelRows(state=LevelState.TOO_FEW, item_level=335.45, partition=2, kills=KILLS[:2]), 2),
    ],
)
def test_below_a_drawn_comparison_the_section_says_only_why(rows: LevelRows, kills: int) -> None:
    level = build_boss_page(level_rows(rows)).level

    assert (level.state, level.kills, level.min_kills) == (rows.state, kills, 3)
    assert (level.head, level.columns) == (None, ())


def test_the_head_states_the_kills_their_levels_against_ours_their_days_and_partition() -> None:
    head = build_boss_page(level_rows(drawn())).level.head

    assert head == LevelHead(
        kills=5, fastest=2, low="335,35", high="335,55", ours="335,45",
        first="01/12/2026", last="15/12/2026", partition=2,
    )


def test_the_columns_are_every_pull_of_our_latest_night_then_the_kills_then_the_fastest() -> None:
    rows = level_rows(drawn())
    # A reset on the 17th counts in our column, as « Ce qui tue » and « Les adds » count it.
    rows = rows.model_copy(
        update={"pulls": (*rows.pulls, pull("b17", 6, Outcome.RESET, reach_ms=30_000))}
    )
    columns = build_boss_page(rows).level.columns

    assert [(c.tone, c.pulls) for c in columns] == [
        (ColumnTone.LATEST, 3), (ColumnTone.KILLS, 5), (ColumnTone.FASTEST, 2),
    ]
    assert columns[0].night is not None and columns[0].night.label == "17/12"
    assert columns[1].night is None and columns[2].night is None


@pytest.mark.parametrize(
    "changes", [{"item_level": None}, {"partition": None}, {"report_code": "zz9"}]
)
def test_a_drawn_comparison_without_our_night_its_level_or_a_partition_is_refused(
    changes: dict[str, Any],
) -> None:
    with pytest.raises(ValueError, match="our night on the page"):
        build_boss_page(level_rows(drawn(**changes)))

# ABOUTME: Reading our latest night's point and the kills chosen near it, from a lab database.
# ABOUTME: Rows are written straight in; another guild's player is never read back.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import CODE, fight, player, put
from wowperf.lab.comparable import OurPull
from wowperf.lab.level import our_pulls_at, our_reports
from wowperf.lab.store import Connection, connect

LATER = "def456"
"""A second report of ours, a day after `CODE`."""
DAY = 86_400_000


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def test_our_latest_night_is_the_report_started_last_with_each_pull_s_size_and_level(
    con: Connection,
) -> None:
    put(
        con, "fights",
        fight(1), fight(2, size=25),
        fight(3, report_code=LATER, report_start_ms=DAY),
        fight(4, report_code=LATER, report_start_ms=DAY),
        fight(5, report_code=LATER, report_start_ms=DAY, difficulty=4),
    )
    put(
        con, "players",
        player(3, 11, "Emberkin", report_code=LATER, item_level=700),
        player(3, 12, "Stonewake", report_code=LATER, item_level=702),
    )

    assert our_pulls_at(con, 3492, 5) == (LATER, [OurPull(20, 701.0), OurPull(20, None)])
    assert our_pulls_at(con, 3492, 4) == (LATER, [OurPull(20, None)])


def test_two_nights_started_at_once_are_told_apart_by_their_code(con: Connection) -> None:
    put(con, "fights", fight(1), fight(2, report_code="zz9"))

    assert our_pulls_at(con, 3492, 5)[0] == "zz9"


def test_our_reports_are_every_report_of_ours_whatever_the_boss(con: Connection) -> None:
    put(
        con, "fights",
        fight(1),
        fight(2, report_code=LATER, encounter_id=3429),
        fight(3, report_code="refkill", side="others"),
    )

    assert our_reports(con) == frozenset({CODE, LATER})

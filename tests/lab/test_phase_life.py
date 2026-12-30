# ABOUTME: The view `phase_life`: what was left of the boss as each phase of each pull opened.
# ABOUTME: Its rows, what it says of a pull already lost, and that it reads as the pages do.

from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from tests.lab.life_nights import boss_pull, steady, steady_night
from tests.lab.rows import CODE, ENCOUNTER
from wowperf.lab.boss_life import LifeState
from wowperf.lab.boss_life_rows import read_boss_lives
from wowperf.lab.store import connect
from wowperf.storage.database import Connection


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def rows(con: Connection, columns: str, where: str = "TRUE") -> list[tuple[Any, ...]]:
    return con.execute(
        f"SELECT {columns} FROM phase_life WHERE {where} ORDER BY report_code, fight_id, phase_id"
    ).fetchall()


def two_more(con: Connection) -> None:
    """Pulls 8 and 9, which with a third are enough to read a full life on."""
    for n in (8, 9):
        boss_pull(con, n, steady(40))


def test_each_phase_a_pull_opened_has_the_life_left_then(con: Connection) -> None:
    """A hit that lands as the phase opens is in, and one after it is not."""
    boss_pull(con, 1, [(5, 30), (100, 6), (101, 4)], lost_s=150)
    two_more(con)

    found = rows(con, "phase_id, phase_name, opened_at_ms, life_left", "fight_id = 1")

    assert found == [
        (1, "Stage One", 0, pytest.approx(100)), (2, "Stage Two", 100_000, pytest.approx(64)),
    ]


def test_a_row_says_which_pull_it_is_of(con: Connection) -> None:
    boss_pull(con, 1, steady(40), report_start_ms=1_798_054_200_000)
    boss_pull(con, 1, steady(100), code="k1", side="others", kill=True)
    two_more(con)

    found = rows(
        con, "report_code, fight_id, side, encounter_id, boss_name, difficulty, size, night",
        "fight_id = 1 AND phase_id = 2",
    )

    assert found == [
        (CODE, 1, "ours", ENCOUNTER, "Ula'tek", 5, 20, date(2026, 12, 23)),
        ("k1", 1, "others", ENCOUNTER, "Ula'tek", 5, 20, date(1970, 1, 1)),
    ]


def test_a_phase_opened_at_the_loss_or_past_it_is_kept_and_says_so(con: Connection) -> None:
    boss_pull(con, 1, steady(40), lost_s=101)
    boss_pull(con, 2, steady(40), lost_s=100)
    boss_pull(con, 3, steady(40), lost_s=60)

    found = rows(con, "fight_id, outcome, lost_at_ms, lost_by_then", "phase_id = 2")

    assert found == [
        (1, "lost", 101_000, False), (2, "lost", 100_000, True), (3, "lost", 60_000, True),
    ]


def test_a_kill_is_never_lost_even_where_its_last_phase_opens_as_it_ends(con: Connection) -> None:
    boss_pull(con, 1, steady(100), lost_s=100, kill=True)
    two_more(con)

    assert rows(con, "outcome, lost_at_ms, lost_by_then", "fight_id = 1 AND phase_id = 2") == [
        ("kill", None, False)
    ]


def test_a_pull_says_how_far_from_the_log_its_life_ends(con: Connection) -> None:
    """Its life when the phase opened is given all the same, and is not to be read."""
    steady_night(con, CODE, 40, 40, 40)
    boss_pull(con, 4, steady(40), stated=58.9)
    boss_pull(con, 5, steady(40), stated=62.0)
    boss_pull(con, 6, [(95, 40), (150, 5)], stated=None)

    found = rows(con, "fight_id, life_left, stated, off_by, readable", "phase_id = 2")

    assert found == [
        *((n, pytest.approx(60), 60, pytest.approx(0), True) for n in (1, 2, 3)),
        (4, pytest.approx(60), 58.9, pytest.approx(1.1), False),
        (5, pytest.approx(60), 62, pytest.approx(-2), False),
        (6, pytest.approx(60), 55, pytest.approx(0), True),
    ]


def test_a_pull_whose_health_the_log_does_not_state_is_not_to_be_read(con: Connection) -> None:
    steady_night(con, CODE, 40, 40, 40)
    boss_pull(con, 4, steady(40))
    con.execute("UPDATE fights SET boss_percentage = NULL WHERE fight_id = 4")

    assert rows(con, "life_left, off_by, readable", "fight_id = 4 AND phase_id = 2") == [
        (pytest.approx(60), None, False)
    ]


def test_too_few_pulls_at_a_size_leave_the_life_unknown(con: Connection) -> None:
    steady_night(con, CODE, 40, 40, 40)
    boss_pull(con, 4, steady(40), size=19)

    assert rows(con, "life_left, off_by, readable", "fight_id = 4 AND phase_id = 2") == [
        (None, None, False)
    ]


def test_a_pull_that_barely_hurt_the_boss_says_nothing_of_its_full_life(con: Connection) -> None:
    """Two pulls and one that left the boss above 90 % are not three to read a full life on."""
    steady_night(con, CODE, 40, 40, 9)

    assert {left for (left,) in rows(con, "life_left")} == {None}


def test_a_life_that_was_dealt_whole_and_more_is_none(con: Connection) -> None:
    steady_night(con, CODE, 40, 40, 40)
    boss_pull(con, 4, steady(110), stated=0.0)

    assert rows(con, "life_left, off_by", "fight_id = 4 AND phase_id = 2") == [
        (0, pytest.approx(-10))
    ]


def test_a_night_that_mostly_ends_elsewhere_is_not_to_be_read_at_all(con: Connection) -> None:
    """One of its pulls does end where the log says, by chance. A kill stands on its own."""
    steady_night(con, "sound", 40, 40, 40, 40)
    boss_pull(con, 1, steady(40))
    boss_pull(con, 2, steady(40), stated=20.0)
    boss_pull(con, 3, steady(40), stated=90.0)
    boss_pull(con, 1, steady(100), code="kills", side="others", kill=True)
    boss_pull(con, 2, steady(80), code="kills", side="others", kill=True, stated=0.0)
    boss_pull(con, 3, steady(80), code="kills", side="others", kill=True, stated=0.0)

    found = rows(con, "report_code, fight_id", "readable AND phase_id = 2")

    assert found == [("kills", 1), *(("sound", n) for n in (1, 2, 3, 4))]


def test_a_night_half_of_which_ends_elsewhere_is_still_read(con: Connection) -> None:
    steady_night(con, "sound", 40, 40, 40)
    boss_pull(con, 1, steady(40))
    boss_pull(con, 2, steady(40), stated=20.0)

    assert rows(con, "fight_id", f"readable AND phase_id = 2 AND report_code = '{CODE}'") == [(1,)]


def test_pulls_at_a_rare_size_do_not_count_against_their_night(con: Connection) -> None:
    """Nothing is known of theirs, so they do not end elsewhere than the log says."""
    steady_night(con, CODE, 40, 40, 40)
    for n, size in ((4, 16), (5, 17), (6, 18), (7, 19)):
        boss_pull(con, n, steady(40), size=size)

    assert rows(con, "fight_id", "readable AND phase_id = 2") == [(1,), (2,), (3,)]


def test_another_boss_or_difficulty_has_a_life_of_its_own(con: Connection) -> None:
    steady_night(con, CODE, 40, 40, 40)
    steady_night(con, "heroic", 20, 20, 20, stated=20.0, difficulty=4)
    steady_night(con, "other", 30, 30, 30, stated=40.0, encounter_id=3429)

    found = rows(con, "report_code, life_left", "fight_id = 1 AND phase_id = 2")

    assert found == [
        (CODE, pytest.approx(60)), ("heroic", pytest.approx(20)), ("other", pytest.approx(40)),
    ]


def test_the_view_reads_a_life_as_the_pages_do(con: Connection) -> None:
    """`boss_life.py` holds the rule in Python, and the pages read it: the two are held equal, on
    a sound night, a night with pulls left out, a night withheld, and kills."""
    boss_pull(con, 1, [(5, 13), (60, 20), (100, 3), (130, 11)], lost_s=140, code="sound")
    boss_pull(con, 2, [(7, 31), (99, 8)], lost_s=100, code="sound")
    boss_pull(con, 3, [(7, 5)], lost_s=60, code="sound")
    steady_night(con, CODE, 40, 37, 22)
    boss_pull(con, 4, steady(40), stated=30.0)
    boss_pull(con, 5, steady(40), size=19)
    for n, stated in enumerate((60.0, 10.0, 90.0), start=1):
        boss_pull(con, n, steady(40), stated=stated, code="withheld")
    kills = [(f"k{n}", 1) for n in range(1, 5)]
    for n, (code, _) in enumerate(kills):
        boss_pull(
            con, 1, [(50, 30 + n), (170, 70 - n)], phases_s=(0, 100, 160), code=code,
            side="others", kill=True,
        )
    boss_pull(con, 1, steady(80), code="k9", side="others", kill=True, stated=0.0)
    lives = read_boss_lives(con, ENCOUNTER, 5, ("sound", CODE, "withheld"), [*kills, ("k9", 1)])
    expected = {
        (*pull, phase_id): (opened.at_ms, pytest.approx(opened.left))
        for pulls in (*(night.pulls for night in lives.nights.values()), lives.kills)
        for pull, life in pulls.items()
        for phase_id, opened in life.openings.items()
    }

    found = rows(
        con, "report_code, fight_id, phase_id, opened_at_ms, life_left",
        "readable AND NOT lost_by_then",
    )

    assert lives.nights["withheld"].state is LifeState.NOT_ONE_LIFE
    assert {code for code, _, _ in expected} == {"sound", CODE, "k1", "k2", "k3", "k4"}
    assert {(code, n, phase): (at, left) for code, n, phase, at, left in found} == expected

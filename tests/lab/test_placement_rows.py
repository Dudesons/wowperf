# ABOUTME: Reading how players move, from casts and hits written straight in the database.
# ABOUTME: Yards second by second, the windows lived whole, and the raid's other raiders.

from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.lab.rows import PULL_MS, death, fight, player, put, reach, reference, window
from wowperf.lab.database import Connection
from wowperf.lab.placement import Moment
from wowperf.lab.placement_rows import Step, paces_of, read_placement, read_runs, read_steps
from wowperf.lab.player_measures import Alive
from wowperf.lab.player_rows import choose_player, read_player, read_teammates
from wowperf.lab.store import connect

NIGHT = "n1"
ME, MATE, SWITCHED = 11, 12, 13
SEAT = (NIGHT, 1, ME)
ALIVE = Alive(SEAT, 200_000, 100_000, {1: 100_000})


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def stood(
    code: str, fight_id: int, actor: int, places: Sequence[tuple[float, float]]
) -> list[dict[str, object]]:
    """A cast at each moment, in seconds from the pull's start, so many yards along the x axis."""
    return [
        {
            "report_code": code, "fight_id": fight_id, "seq": 1_000 * actor + at,
            "ts": fight_id * PULL_MS + round(1_000 * second), "event_type": "cast",
            "source_id": actor, "ability_id": 1, "resource_actor": 1,
            "x": round(100 * yards), "y": 0,
        }
        for at, (second, yards) in enumerate(places)
    ]


def steady(start: int, end: int, speed: float) -> list[tuple[float, float]]:
    return [(second, speed * (second - start)) for second in range(start, end)]


def one_pull(con: Connection, *places: tuple[float, float]) -> None:
    put(con, "fights", fight(1, report_code=NIGHT))
    put(con, "casts", *stood(NIGHT, 1, ME, places))


def test_a_second_s_place_is_the_middle_of_its_rows_and_its_yards_those_since_the_last(
    con: Connection,
) -> None:
    one_pull(con, (0, 0), (1.2, 4), (1.8, 6), (4, 14), (8, 20), (9, 21))

    # From the second to the fourth, nine yards in three seconds. The eighth is too long after.
    assert read_steps(con, [ALIVE]) == {
        SEAT: [
            Step(0, 0, 0, None), Step(1, 5, 0, 5), Step(4, 14, 0, 3), Step(8, 20, 0, None),
            Step(9, 21, 0, 1),
        ]
    }


def test_the_seconds_between_two_near_places_went_at_one_speed(con: Connection) -> None:
    one_pull(con, (0, 0), (2, 8), (4, 10), (8, 90), (9, 91))

    assert paces_of(read_steps(con, [ALIVE])[SEAT]) == {1: 4, 2: 4, 3: 1, 4: 1, 9: 1}
    # A window is told by the same seconds: four of the first, and one of the next.
    assert [(run.window, run.yards) for run in read_runs(con, [ALIVE])] == [(0, 12.5)]


def test_nothing_is_read_of_a_player_once_dead(con: Connection) -> None:
    one_pull(con, (99, 0), (100, 4), (101, 60))

    assert [step.second for step in read_steps(con, [ALIVE])[SEAT]] == [99, 100]


def test_a_window_counts_from_the_phase_s_start_and_goes_on_when_the_phase_comes_back(
    con: Connection,
) -> None:
    one_pull(con, *steady(0, 60, 2))
    put(
        con, "phase_windows",
        window(1, 0, 1, 12_000, 22_000, report_code=NIGHT),
        window(1, 1, 2, 22_000, 40_000, report_code=NIGHT),
        window(1, 2, 1, 40_000, 50_000, report_code=NIGHT),
    )

    found = [(run.phase_id, run.window, run.at_ms, run.yards) for run in read_runs(con, [ALIVE])]

    assert [run for run in found if run[0] == 1] == [
        (1, 0, 12_000, 10), (1, 1, 17_000, 10), (1, 2, 40_000, 10), (1, 3, 45_000, 10),
    ]
    # Stage Two lasts eighteen seconds: its fourth window is not lived whole.
    assert [run[1] for run in found if run[0] == 2] == [0, 1, 2]


def test_a_window_cut_by_the_end_of_a_stay_or_by_a_death_is_not_lived_whole(
    con: Connection,
) -> None:
    """Two stays of eight seconds: the second window holds the end of one and the start of the
    other. The third is whole, and they die in the fourth."""
    one_pull(con, *steady(0, 60, 2))
    put(
        con, "phase_windows",
        window(1, 0, 1, 0, 8_000, report_code=NIGHT),
        window(1, 1, 2, 8_000, 30_000, report_code=NIGHT),
        window(1, 2, 1, 30_000, 60_000, report_code=NIGHT),
    )

    found = read_runs(con, [ALIVE._replace(alive_ms=41_000)])

    assert [(run.window, run.at_ms) for run in found if run.phase_id == 1] == [
        (0, 0), (2, 32_000)
    ]


def test_a_window_started_in_a_stay_the_log_lost_them_in_is_not_lived_whole(
    con: Connection,
) -> None:
    """The second window opens on the last second of the first stay, where nothing places them,
    and four of its seconds, three with a pace, come thirty seconds into the pull."""
    one_pull(con, *steady(0, 5, 2), *steady(30, 60, 2))
    put(
        con, "phase_windows",
        window(1, 0, 1, 0, 6_000, report_code=NIGHT),
        window(1, 1, 2, 6_000, 30_000, report_code=NIGHT),
        window(1, 2, 1, 30_000, 60_000, report_code=NIGHT),
    )

    found = [run for run in read_runs(con, [ALIVE]) if run.phase_id == 1]

    assert [(run.window, run.at_ms) for run in found[:2]] == [(0, 0), (2, 34_000)]


def test_a_boss_that_names_no_phase_is_read_from_the_pull_s_start(con: Connection) -> None:
    one_pull(con, *steady(0, 12, 3))

    # The first second of the pull has no place before it, so its window rests on four.
    assert [(run.phase_id, run.window, run.at_ms, run.yards) for run in read_runs(
        con, [ALIVE._replace(alive_ms=11_000)]
    )] == [(None, 0, 0, 15), (None, 1, 5_000, 15)]


def test_a_window_the_player_died_in_or_hardly_has_a_place_in_is_left_out(
    con: Connection,
) -> None:
    # Two seconds of the second window have yards, three of the third, and they die in the fourth.
    one_pull(con, *steady(0, 7, 2), *steady(11, 20, 2))

    assert [run.window for run in read_runs(con, [ALIVE._replace(alive_ms=19_000)])] == [0, 2]


def a_night(con: Connection, pulls: int = 6, **changes: Any) -> None:
    """Pulls lost at 20 s in one phase. The raider and a teammate of another specialisation run
    fast in the second window, and a third teammate stands."""
    for n in range(1, pulls + 1):
        put(con, "fights", fight(n, report_code=NIGHT))
        put(con, "pull_reach", reach(n, "lost", 20_000, 1, report_code=NIGHT))
        put(con, "phase_windows", window(n, 0, 1, 0, 200_000, report_code=NIGHT))
        put(
            con, "players", player(n, ME, "Emberkin", report_code=NIGHT),
            player(n, MATE, "Stonewake", report_code=NIGHT, class_name="Rogue", spec="Outlaw"),
            player(n, SWITCHED, "Bríala", report_code=NIGHT, class_name="Warrior", spec="Arms"),
        )
        fast = [*steady(0, 5, 0), *steady(5, 10, 7), *[(s, 28.0) for s in range(10, 20)]]
        for actor, places in ((ME, fast), (MATE, fast), (SWITCHED, steady(0, 20, 0))):
            put(con, "casts", *stood(NIGHT, n, actor, places))


def kills(con: Connection, count: int = 10) -> None:
    """Kills near our level where nobody moves, with one player of each specialisation of ours."""
    for index in range(1, count + 1):
        code = f"k{index:02}"
        put(con, "fights", fight(1, report_code=code, side="others", kill=True))
        put(con, "reference_kills", reference(1, report_code=code, guild_id=index))
        put(con, "pull_reach", reach(1, "kill", 200_000, 1, report_code=code))
        put(con, "phase_windows", window(1, 0, 1, 0, 200_000, report_code=code))
        put(
            con, "players", player(1, 21, "Кириллица", report_code=code),
            player(1, 22, "Кириллица", report_code=code, class_name="Rogue", spec="Outlaw"),
            player(1, 23, "Кириллица", report_code=code, class_name="Warrior", spec="Arms"),
        )
        for actor in (21, 22, 23):
            put(con, "casts", *stood(code, 1, actor, steady(0, 20, 0)))


def test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show(
    con: Connection,
) -> None:
    a_night(con)
    kills(con)
    rows = read_player(con, choose_player(con, "Emberkin", None, None), set())

    found = read_placement(con, rows)

    # One who runs as the raider does, beside their own peers, and one who does not.
    assert sorted(map(list, found.others)) == [[], [Moment(1, 1, 1)]]
    assert {run.seat for run in found.runs} == {each.seat for each in (*rows.ours, *rows.peers)}
    assert set(found.steps) == {each.seat for each in (*rows.ours, *rows.peers)}


def test_a_teammate_is_read_as_their_own_page_would_read_them(con: Connection) -> None:
    """On the specialisation they played most, up to their first death, at the page's own
    difficulty, and apart from another raider of the same name."""
    a_night(con)
    kills(con)
    for n in range(7, 10):
        # A pull on another specialisation, and the raider's namesake of another server.
        put(con, "fights", fight(n, report_code=NIGHT))
        put(con, "pull_reach", reach(n, "lost", 20_000, 1, report_code=NIGHT))
        put(
            con, "players",
            player(n, SWITCHED, "Bríala", report_code=NIGHT, class_name="Warrior", spec="Fury"),
            player(n, ME, "Emberkin", report_code=NIGHT, server="Dalaran"),
            player(n, 14, "Emberkin", report_code=NIGHT, server="Kazzak"),
        )
    put(con, "fights", fight(10, report_code=NIGHT, difficulty=4))
    put(con, "pull_reach", reach(10, "lost", 20_000, 1, report_code=NIGHT))
    put(con, "players", player(10, MATE, "Stonewake", report_code=NIGHT, class_name="Rogue",
                               spec="Outlaw"))
    put(con, "death_kinds", death(1, MATE, 1, 9_000, report_code=NIGHT))
    choice = choose_player(con, "Emberkin-Hyjal", None, None)

    found = read_teammates(con, choice)

    pulls = sorted([(at.seat[2], at.seat[1], at.alive_ms) for at in each.ours] for each in found)
    assert pulls == [
        [(ME, n, 20_000) for n in range(7, 10)],
        [(MATE, 1, 9_000), *((MATE, n, 20_000) for n in range(2, 7))],
        [(SWITCHED, n, 20_000) for n in range(1, 7)],
        [(14, n, 20_000) for n in range(7, 10)],
    ]
    assert {len(each.peers) for each in found} == {10}


def test_with_no_kill_nobody_has_a_moment(con: Connection) -> None:
    a_night(con)
    rows = read_player(con, choose_player(con, "Emberkin", None, None), set())

    found = read_placement(con, rows)

    assert found.others == []
    assert {run.seat[2] for run in found.runs} == {ME}

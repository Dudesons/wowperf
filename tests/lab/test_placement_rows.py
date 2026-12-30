# ABOUTME: Reading how players move, from casts and hits written straight in the database.
# ABOUTME: Yards second by second, the windows lived whole, and the raid's other raiders.

from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.lab.rows import (
    PULL_MS,
    ability,
    actor,
    death,
    enemy_cast,
    fight,
    player,
    put,
    reach,
    reference,
    taken,
    window,
)
from wowperf.lab.placement import Moment, Moves, Swing
from wowperf.lab.placement_rows import (
    Step,
    Strike,
    paces_of,
    read_casts,
    read_hits,
    read_placement,
    read_runs,
    read_steps,
    read_strikes,
    read_swings,
)
from wowperf.lab.player_measures import Alive
from wowperf.lab.player_rows import choose_player, read_player, read_teammates
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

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
        for who, places in ((ME, fast), (MATE, fast), (SWITCHED, steady(0, 20, 0))):
            put(con, "casts", *stood(NIGHT, n, who, places))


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
        for who in (21, 22, 23):
            put(con, "casts", *stood(code, 1, who, steady(0, 20, 0)))


def test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show(
    con: Connection,
) -> None:
    a_night(con)
    kills(con)
    rows = read_player(con, choose_player(con, "Emberkin", None, None), set())

    found = read_placement(con, rows)

    # One who runs as the raider does, beside their own peers, and one who does not.
    assert sorted(found.others) == [Moves([], []), Moves([Moment(1, 1, 1)], [])]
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


def test_a_leap_is_no_part_of_a_window_s_yards_and_says_when_it_came(con: Connection) -> None:
    """Two yards a second, but fourteen in the seventh second of the pull."""
    one_pull(con, *steady(0, 7, 2), *((s, 26 + 2 * (s - 7)) for s in range(7, 15)))

    found = read_runs(con, [ALIVE])

    assert [(run.yards, run.fastest, run.has_leap) for run in found] == [
        (10, 2, False), (10, 14, True), (10, 2, False)
    ]
    assert found[1].fastest_at == 7


def test_the_first_of_two_seconds_as_fast_is_the_leap_s(con: Connection) -> None:
    one_pull(con, (4, 0), (5, 1), (6, 21), (7, 41), (8, 42), (9, 43))

    assert [run.fastest_at for run in read_runs(con, [ALIVE])] == [6]


def test_a_window_of_leaps_is_no_window(con: Connection) -> None:
    """Three seconds of it are leaps, and two are too few to say how far they ran."""
    one_pull(con, (0, 0), (1, 1), (2, 2), (3, 30), (4, 60), (5, 90), (6, 91), (7, 92), (8, 93))

    assert [run.window for run in read_runs(con, [ALIVE])] == [1]


TAIL, BOSS, ADD = 71, 72, 73


def a_tank(con: Connection, role: str = "tank") -> None:
    """A tank whom the tail strikes, then the boss, and once something the log does not list."""
    one_pull(con, *steady(0, 21, 1))
    put(con, "players", player(1, ME, "Emberkin", report_code=NIGHT, role=role))
    put(
        con, "actors",
        actor(1, TAIL, "Gore Rattle", report_code=NIGHT, game_id=701, sub_type="Boss"),
        actor(1, BOSS, "Ula'tek", report_code=NIGHT, game_id=702, sub_type="Boss"),
        actor(1, ADD, "Blightscale Rawling", report_code=NIGHT, game_id=703),
    )
    swings = [(1_000, TAIL, 1), (2_000, TAIL, 1), (6_000, BOSS, 1), (12_000, BOSS, 1),
              (13_000, ADD, 1), (14_000, TAIL, 900), (15_000, 79, 1), (150_000, BOSS, 1)]
    put(con, "damage_taken", *(
        taken(
            1, seq, at_ms, ME, 10, report_code=NIGHT, source_id=source, ability_id=ability_id,
            resource_actor=2, x=100 * seq, y=200,
        )
        for seq, (at_ms, source, ability_id) in enumerate(swings)
    ))


def test_who_strikes_a_tank_is_read_from_the_melee_hits_they_take(con: Connection) -> None:
    a_tank(con)

    assert read_swings(con, [ALIVE]) == {
        SEAT: [Swing(1_000, 701, True), Swing(2_000, 701, True), Swing(6_000, 702, True),
               Swing(12_000, 702, True), Swing(13_000, 703, False)]
    }
    # Nobody before the pull; then the tail, then the boss, over the ten seconds before each.
    assert [run.held for run in read_runs(con, [ALIVE._replace(alive_ms=20_000)])] == [
        None, 701, 701, 702
    ]


def test_only_a_tank_is_read_by_who_strikes_them(con: Connection) -> None:
    a_tank(con, role="damage")

    assert read_swings(con, [ALIVE]) == {}
    assert {run.held for run in read_runs(con, [ALIVE])} == {None}


def test_where_a_boss_strikes_is_where_the_player_it_hits_stands(con: Connection) -> None:
    """Whoever it is, and the bosses alone."""
    a_tank(con)
    put(con, "damage_taken", taken(
        1, 50, 7_000, MATE, 10, report_code=NIGHT, source_id=BOSS, ability_id=1,
        resource_actor=2, x=900, y=-300,
    ), taken(1, 51, 8_000, MATE, 10, report_code=NIGHT, source_id=BOSS, ability_id=1))

    assert read_strikes(con, [(NIGHT, 1), (NIGHT, 2)]) == {
        (NIGHT, 1): [
            Strike(701, 1_000, 0, 2), Strike(701, 2_000, 1, 2), Strike(702, 6_000, 2, 2),
            Strike(702, 7_000, 9, -3), Strike(702, 12_000, 3, 2), Strike(702, 150_000, 7, 2),
        ]
    }


def test_what_the_enemies_cast_is_kept_where_it_is_seldom_and_named(con: Connection) -> None:
    """A pull read for a hundred seconds, so twenty windows: four are a fifth of them."""
    one_pull(con)
    put(con, "abilities", *(
        {**ability(at, name), "report_code": NIGHT}
        for at, name in ((801, "Mephitic Thrash"), (802, "Spit"), (803, "Spit"), (805, "Zone"))
    ))
    put(
        con, "actors", actor(1, 701, "Gore Rattle", report_code=NIGHT),
        actor(1, -1, "Environment", report_code=NIGHT, game_id=0),
    )
    put(
        con, "enemy_casts",
        enemy_cast(1, 0, 45_900, 801, report_code=NIGHT),
        enemy_cast(1, 1, 44_000, 801, report_code=NIGHT, event_type="begincast"),
        enemy_cast(1, 2, 46_000, 804, report_code=NIGHT),
        enemy_cast(1, 3, 100_000, 801, report_code=NIGHT),
        # Filed under the environment, as a raider's own zone is.
        enemy_cast(1, 4, 46_000, 805, report_code=NIGHT, source_id=-1),
        *(enemy_cast(1, 10 + at, 5_000 * at, 802 + at % 2, report_code=NIGHT)
          for at in range(5)),
    )

    assert read_casts(con, [ALIVE]) == {
        "Mephitic Thrash": (801, [((NIGHT, 1), 45_900)]),
    }


def test_what_touches_the_raider_is_an_enemy_s_direct_hit_on_them(con: Connection) -> None:
    a_tank(con)
    put(con, "actors", actor(1, MATE, "Stonewake", report_code=NIGHT, actor_type="Player"))
    put(con, "abilities", *(
        {**ability(at, name), "report_code": NIGHT}
        for at, name in ((801, "Mephitic Thrash"), (802, "Poison"), (803, "Blessing"))
    ))
    put(
        con, "damage_taken",
        taken(1, 60, 45_900, ME, 10, report_code=NIGHT, source_id=TAIL, ability_id=801),
        taken(1, 61, 45_900, MATE, 10, report_code=NIGHT, source_id=TAIL, ability_id=801),
        taken(1, 62, 46_000, ME, 10, report_code=NIGHT, source_id=TAIL, ability_id=802, tick=True),
        taken(1, 63, 46_000, ME, 10, report_code=NIGHT, source_id=MATE, ability_id=803),
    )

    assert read_hits(con, [ALIVE]) == {"Mephitic Thrash": (801, [((NIGHT, 1), 45_900)])}


def test_the_enemies_the_block_speaks_of_have_their_names(con: Connection) -> None:
    a_tank(con)
    put(con, "pull_reach", reach(1, "lost", 100_000, 1, report_code=NIGHT))
    rows = read_player(con, choose_player(con, "Emberkin", None, None), set())

    found = read_placement(con, rows)

    assert {at: (each.name, each.is_boss) for at, each in found.enemies.items()} == {
        701: ("Gore Rattle", True), 702: ("Ula'tek", True), 703: ("Blightscale Rawling", False),
    }
    assert set(found.swings) == {SEAT} and set(found.strikes) == {(NIGHT, 1)}


def test_casts_and_hits_are_tonight_s_and_a_boss_is_placed_on_the_kills_too(
    con: Connection,
) -> None:
    a_night(con)
    kills(con)
    put(con, "fights", fight(1, report_code="n0", report_start_ms=-1))
    put(con, "pull_reach", reach(1, "lost", 100_000, 1, report_code="n0"))
    put(con, "phase_windows", window(1, 0, 1, 0, 200_000, report_code="n0"))
    put(con, "players", player(1, ME, "Emberkin", report_code="n0"))
    for seq, (code, ability_id, name) in enumerate(
        (("n0", 801, "Before"), (NIGHT, 802, "Tonight"), ("k01", 803, "Elsewhere"))
    ):
        who = 21 if code == "k01" else ME
        put(con, "abilities", {**ability(ability_id, name), "report_code": code})
        put(con, "actors", actor(1, 701, name, report_code=code, game_id=701 + seq,
                                 sub_type="Boss"))
        put(con, "enemy_casts", enemy_cast(1, 0, 6_000, ability_id, report_code=code))
        put(
            con, "damage_taken",
            taken(1, 0, 6_000, who, 10, report_code=code, source_id=701, ability_id=ability_id),
            taken(1, 1, 7_000, who, 10, report_code=code, source_id=701, ability_id=1,
                  resource_actor=2, x=0, y=0),
        )

    rows = read_player(con, choose_player(con, "Emberkin", None, NIGHT), set())
    assert {each.seat[0] for each in rows.ours} == {"n0", NIGHT}

    found = read_placement(con, rows)

    assert set(found.casts) == set(found.hits) == {"Tonight"}
    assert set(found.strikes) == {(NIGHT, 1), ("k01", 1)}
    # The raider is no tank: a boss is named for where it strikes alone.
    assert {game_id: each.name for game_id, each in found.enemies.items()} == {
        702: "Tonight", 703: "Elsewhere"
    }


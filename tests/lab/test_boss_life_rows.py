# ABOUTME: Reading the boss's life and the adds from a lab database: what counts, and up to when.
# ABOUTME: Rows are written straight in, on a boss of a million of life.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.life_nights import (
    BOSS,
    GUARD,
    HEART,
    PERCENT,
    RAIDER,
    boss_pull,
    steady,
    steady_night,
)
from tests.lab.rows import CODE, ENCOUNTER, actor, dealt, fight, life, put, reach
from wowperf.lab.boss_life import AddCopy, BossLives, LifeState, Moment, PullLife
from wowperf.lab.boss_life_rows import read_add_copies, read_boss_lives, read_totals
from wowperf.lab.measures import PullKey
from wowperf.lab.store import connect
from wowperf.storage.database import Connection


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def read(con: Connection, *nights: str, kills: tuple[PullKey, ...] = ()) -> BossLives:
    return read_boss_lives(con, ENCOUNTER, 5, nights or (CODE,), kills)


def life_of(con: Connection, fight_id: int = 1) -> PullLife:
    return read(con).nights[CODE].pulls[CODE, fight_id]


def two_more(con: Connection) -> None:
    """Pulls 8 and 9, which with a third are enough to read a full life on."""
    for n in (8, 9):
        boss_pull(con, n, steady(40))


def test_the_life_is_read_every_five_seconds_with_the_hits_landed_by_then(
    con: Connection,
) -> None:
    boss_pull(con, 1, [(4, 10), *[(5, 1)] * 5, *[(12, 1)] * 25], lost_s=17)
    two_more(con)

    found = life_of(con)

    # At 0, 5, 10 and 15 seconds: every hit of the fifth second is in by then. The hits of one
    # instant come in no set order, so they are many: a sum that stopped at one of them would
    # hardly ever stop at the last.
    assert found.steps == pytest.approx((100, 85, 85, 60))
    assert found.end == pytest.approx((17_000, 60))


def test_a_pull_lost_on_a_step_is_no_longer_going_at_it(con: Connection) -> None:
    boss_pull(con, 1, [(3, 40)], lost_s=15)
    two_more(con)

    assert life_of(con).steps == pytest.approx((100, 60, 60))


def test_the_life_stops_at_the_loss_and_is_checked_at_the_pull_s_end(con: Connection) -> None:
    """The raid went on hitting after its loss: the log's health counts it, the page does not."""
    boss_pull(con, 1, [(5, 30), (18, 10)], lost_s=15)
    two_more(con)

    assert life_of(con).end == pytest.approx((15_000, 70))


def test_every_unit_marked_as_a_boss_is_one_life_and_no_add_is_in_it(con: Connection) -> None:
    boss_pull(con, 1, [(5, 30)], stated=50.0)
    put(con, "actors", actor(1, HEART, "Heart", sub_type="Boss"), actor(1, GUARD, "Guard"))
    put(
        con, "damage_done",
        dealt(1, 101, 6_000, RAIDER, HEART, 20 * PERCENT),
        dealt(1, 102, 6_000, RAIDER, GUARD, 40 * PERCENT),
    )
    two_more(con)

    assert life_of(con).end.left == pytest.approx(50)


def test_a_hit_named_twice_a_shield_and_what_goes_past_a_death_take_no_life(
    con: Connection,
) -> None:
    boss_pull(con, 1, [(5, 30)])
    put(
        con, "damage_done",
        dealt(1, 101, 5_000, RAIDER, BOSS, 30 * PERCENT, subtracts=True),
        dealt(1, 102, 6_000, RAIDER, BOSS, 0, absorbed=20 * PERCENT, overkill=20 * PERCENT),
    )
    two_more(con)

    assert life_of(con).end.left == pytest.approx(70)


def test_a_phase_is_opened_before_the_loss_or_not_at_all(con: Connection) -> None:
    boss_pull(con, 1, [(95, 40), (120, 10)], lost_s=150)
    boss_pull(con, 2, steady(40), lost_s=100)
    boss_pull(con, 3, steady(40), lost_s=60)

    pulls = read(con).nights[CODE].pulls

    opened = pulls[CODE, 1].openings
    assert set(opened) == {1, 2} and opened[1] == Moment(0, 100)
    assert opened[2] == pytest.approx((100_000, 60))
    # Lost as Stage Two opens, and before it.
    assert set(pulls[CODE, 2].openings) == set(pulls[CODE, 3].openings) == {1}


def test_a_pull_that_ends_elsewhere_than_the_log_says_is_left_out(con: Connection) -> None:
    steady_night(con, CODE, 40, 40, 40)
    boss_pull(con, 4, steady(40), stated=30.0)

    night = read(con).nights[CODE]

    assert (night.state, night.unproven, night.unsized) == (LifeState.READ, 1, 0)
    assert set(night.pulls) == {(CODE, 1), (CODE, 2), (CODE, 3)}


def test_a_night_that_mostly_ends_elsewhere_has_no_life_read(con: Connection) -> None:
    """The other night is sound, and enough to know the full life by."""
    steady_night(con, "sound", 40, 40, 40, 40)
    boss_pull(con, 1, steady(40))
    boss_pull(con, 2, steady(40), stated=20.0)
    boss_pull(con, 3, steady(40), stated=90.0)

    found = read(con, "sound", CODE).nights

    assert found["sound"].state is LifeState.READ
    assert found[CODE].state is LifeState.NOT_ONE_LIFE
    assert found[CODE].pulls == {}
    # The first of its three pulls does end where the log says.
    assert (found[CODE].unproven, found[CODE].unsized) == (2, 0)


def test_two_pulls_are_too_few_to_know_the_full_life(con: Connection) -> None:
    steady_night(con, CODE, 40, 50)

    assert read(con).nights[CODE].state is LifeState.TOO_FEW


def test_a_pull_at_a_rare_raid_size_is_left_out_for_that(con: Connection) -> None:
    steady_night(con, CODE, 40, 40, 40)
    boss_pull(con, 4, steady(40), size=19)

    night = read(con).nights[CODE]

    assert (night.state, night.unproven, night.unsized) == (LifeState.READ, 0, 1)


def test_another_boss_or_difficulty_is_no_part_of_the_life(con: Connection) -> None:
    steady_night(con, CODE, 40, 50)
    boss_pull(con, 3, steady(40), difficulty=4)
    boss_pull(con, 4, steady(40), encounter_id=3429)

    assert [found.pull for found in read_totals(con, ENCOUNTER, 5)] == [(CODE, 1), (CODE, 2)]


def test_a_pull_that_hit_no_boss_is_read_with_all_its_life(con: Connection) -> None:
    steady_night(con, CODE, 40, 40, 40)
    put(con, "fights", fight(4, boss_percentage=100.0))
    put(con, "pull_reach", reach(4, "lost", 8_000))

    assert life_of(con, 4).steps == (100, 100)


def test_the_kills_read_are_those_asked_for_and_never_fewer_than_three(con: Connection) -> None:
    steady_night(con, CODE, 40)
    for n in range(1, 5):
        boss_pull(con, 1, steady(100), code=f"k{n}", side="others", kill=True)
    boss_pull(con, 1, steady(80), code="k5", side="others", kill=True, stated=0.0)
    sound, wrong = (("k1", 1), ("k2", 1), ("k3", 1)), ("k5", 1)

    found = read(con, kills=(*sound, wrong))

    # The full life is read on the five kills and on our pull, whichever are asked for.
    assert set(found.kills) == set(sound)
    assert found.unread_kills == 1
    assert set(found.nights) == {CODE} and set(found.nights[CODE].pulls) == {(CODE, 1)}
    assert read(con, kills=sound).unread_kills == 0


def test_the_kills_left_out_are_counted_where_too_few_remain_to_be_used(con: Connection) -> None:
    steady_night(con, CODE, 40)
    for n in range(1, 4):
        boss_pull(con, 1, steady(100), code=f"k{n}", side="others", kill=True)
    boss_pull(con, 1, steady(80), code="k5", side="others", kill=True, stated=0.0)
    boss_pull(con, 1, steady(100), code="k6", side="others", kill=True, size=25)

    found = read(con, kills=(("k1", 1), ("k2", 1), ("k5", 1), ("k6", 1)))

    # One does not end where the log says, and no full life is known at the size of the other.
    assert (found.kills, found.unread_kills) == ({}, 2)


def test_an_add_is_read_with_its_loss_its_size_and_what_it_had_taken(con: Connection) -> None:
    boss_pull(con, 1, steady(40), lost_s=60)
    put(con, "actors", actor(1, GUARD, "Doomscale Warden"))
    put(
        con, "add_lives",
        life(1, GUARD, 1, 10_000, 30_000), life(1, GUARD, 2, 20_000, 61_000, wave=2),
        life(1, GUARD, 3, 25_000, None, wave=2), life(1, GUARD, 4, 60_001, None, wave=3),
        life(1, GUARD, 5, 40_000, 60_000, wave=2), life(1, GUARD, 6, 60_000, None, wave=3),
    )
    put(
        con, "damage_done",
        dealt(1, 101, 15_000, RAIDER, GUARD, 70, target_instance=1),
        dealt(1, 102, 16_000, RAIDER, GUARD, 30, target_instance=1),
        dealt(1, 103, 16_000, RAIDER, GUARD, 30, target_instance=1, subtracts=True),
        dealt(1, 104, 60_000, RAIDER, GUARD, 40, target_instance=2),
        dealt(1, 105, 60_500, RAIDER, GUARD, 60, target_instance=2),
    )

    def warden(wave: int, arrival_ms: int, killed_ms: int | None, taken: int) -> AddCopy:
        return AddCopy(
            (CODE, 1), 900_000 + GUARD, "Doomscale Warden", 20, wave, arrival_ms, killed_ms,
            60_000, taken,
        )

    # The second died after the loss, so it was standing at it; the fourth had not come. The
    # fifth died and the last one came at the very moment of the loss, which counts both.
    assert read_add_copies(con, ENCOUNTER, 5, [(CODE, 1)]) == [
        warden(1, 10_000, 30_000, 100), warden(2, 20_000, None, 40), warden(2, 25_000, None, 0),
        warden(2, 40_000, 60_000, 0), warden(3, 60_000, None, 0),
    ]


def test_an_add_the_log_gives_no_instance_is_matched_with_its_hits(con: Connection) -> None:
    boss_pull(con, 1, steady(40))
    put(con, "actors", actor(1, GUARD, "Doomscale Warden"))
    put(con, "add_lives", life(1, GUARD, 0, 10_000, None))
    put(
        con, "damage_done",
        dealt(1, 101, 15_000, RAIDER, GUARD, 70, target_instance=None),
    )

    [found] = read_add_copies(con, ENCOUNTER, 5, [(CODE, 1)])

    assert found.dealt == 70


def test_only_the_adds_of_the_pulls_asked_for_are_read(con: Connection) -> None:
    for n in (1, 2):
        boss_pull(con, n, steady(40))
        put(con, "actors", actor(n, GUARD, "Doomscale Warden"))
        put(con, "add_lives", life(n, GUARD, 1, 10_000, None))

    assert [copy.pull for copy in read_add_copies(con, ENCOUNTER, 5, [(CODE, 2)])] == [(CODE, 2)]
    assert read_add_copies(con, ENCOUNTER, 5, []) == []

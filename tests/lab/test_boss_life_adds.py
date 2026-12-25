# ABOUTME: Unit tests of the adds that matter: which types, and what is counted of each wave.
# ABOUTME: An add that arrived too late to be judged is held against no one.

from typing import Any

from wowperf.lab.boss_life import AddCopy, AddKind, AddWave, InTime, adds_that_matter, time_limit


def add(n: int, arrival_s: int = 10, took_s: int | None = None, **changes: Any) -> AddCopy:
    """An add of our pull `n`, lost at 200 s, dead `took_s` after it came if it died."""
    given = {
        "pull": ("n", n), "game_id": 1, "name": "Shell Warden", "size": 20, "wave": 1,
        "arrival_ms": 1_000 * arrival_s,
        "killed_ms": None if took_s is None else 1_000 * (arrival_s + took_s),
        "reach_ms": 200_000, "dealt": 100 if took_s is not None else 0, **changes,
    }
    return AddCopy(**given)


def theirs(kill: int, took_s: int | None = 20, **changes: Any) -> AddCopy:
    return add(kill, took_s=took_s, **{"pull": ("k", kill), **changes})


KILLS = [theirs(kill, took_s=10 * kill) for kill in range(1, 11)]
"""Ten kills that each killed one, after 10 s to 100 s: nine in ten within 90 s."""


def kinds(ours: list[AddCopy], kills: list[AddCopy], beside: int = 10) -> tuple[AddKind, ...]:
    return adds_that_matter(ours, kills, beside)


def wave(ours: list[AddCopy], kills: list[AddCopy] = KILLS, beside: int = 10) -> AddWave:
    [kind] = kinds(ours, kills, beside)
    [found] = kind.waves
    return found


def test_the_time_to_judge_by_is_the_one_nine_in_ten_of_the_kills_took() -> None:
    assert time_limit([1_000 * s for s in (10, 1, 9, 2, 8, 3, 7, 4, 6, 5)]) == 9_000
    assert time_limit([5_000, 1_000, 3_000]) == 5_000
    assert time_limit([5_000, 1_000]) is None


def test_a_type_is_kept_from_half_of_the_kills_up() -> None:
    assert [kind.name for kind in kinds([add(1)], KILLS[:5])] == ["Shell Warden"]
    assert kinds([add(1)], KILLS[:4]) == ()


def test_two_killed_in_one_kill_are_one_kill() -> None:
    assert kinds([add(1)], [*KILLS[:4], theirs(4, took_s=30)]) == ()


def test_a_type_the_kills_met_and_left_alive_does_not_matter() -> None:
    assert kinds([add(1)], [theirs(kill, took_s=None) for kill in range(1, 11)]) == ()


def test_a_type_or_a_wave_we_never_met_is_not_listed() -> None:
    other = [theirs(kill, game_id=2) for kill in range(1, 11)]
    later = [theirs(kill, wave=2) for kill in range(1, 11)]

    [kind] = kinds([add(1)], [*KILLS, *other, *later])

    assert kind.game_id == 1
    assert [each.wave for each in kind.waves] == [1]


def test_types_come_in_the_order_they_arrive_and_waves_in_theirs() -> None:
    ours = [
        add(1, 90, wave=2), add(1, 40, game_id=2, name="Moult Hound"), add(1, 50),
    ]
    kills = [*KILLS, *(theirs(kill, game_id=2) for kill in range(1, 11))]

    found = kinds(ours, kills)

    assert [(kind.name, [each.wave for each in kind.waves]) for kind in found] == [
        ("Moult Hound", [1]), ("Shell Warden", [1, 2])
    ]


def test_an_add_is_judged_only_where_its_pull_left_the_time_to_kill_it() -> None:
    """Of the four, the pull lost at 200 s left the third 90 s exactly, and the fourth 89 s."""
    ours = [add(1, 10, took_s=90), add(2, 10, took_s=91), add(3, 110), add(4, 111)]

    found = wave(ours)

    assert found.limit_ms == 90_000
    assert found.ours.arrived == 4
    assert found.ours.in_time == InTime(killed=1, judged=3)


def test_an_add_killed_fast_in_a_pull_that_left_no_time_is_not_judged_either() -> None:
    assert wave([add(1, 150, took_s=5)]).ours.in_time == InTime(killed=0, judged=0)


def test_the_kills_are_judged_by_the_same_rule() -> None:
    assert wave([add(1)]).kills == (10, 55_000, InTime(killed=9, judged=10))


def test_with_too_few_deaths_in_the_kills_no_time_judges_the_wave() -> None:
    found = wave([add(1, took_s=20)], KILLS[:2], beside=2)

    assert found.limit_ms is None
    assert (found.ours.in_time, found.kills.in_time) == (None, None)
    assert found.ours.took_ms == 20_000


def test_the_time_to_kill_is_the_median_of_those_killed_alone() -> None:
    ours = [add(1, took_s=10), add(1, took_s=20), add(1, took_s=90), add(1)]

    assert wave(ours).ours.took_ms == 20_000
    assert wave([add(1)]).ours.took_ms is None


def test_the_life_left_at_the_loss_is_that_of_the_adds_still_standing() -> None:
    """Those killed took 100, so one that took 30 has 70 % left."""
    found = wave([add(1, took_s=10), add(1, dealt=30), add(2, dealt=50), add(3, dealt=80)])

    assert (found.standing, found.left) == (3, 50)


def test_an_add_s_life_is_read_at_its_own_raid_size() -> None:
    kills = [*KILLS, *(theirs(kill, size=25, dealt=200) for kill in range(1, 4))]

    assert wave([add(1, size=25, dealt=50)], kills).left == 75
    assert wave([add(1, size=30, dealt=50)], kills).left is None


def test_an_add_s_full_life_is_read_on_three_killed_copies_of_it() -> None:
    two = [theirs(kill, size=25, dealt=200) for kill in range(1, 3)]
    ours = [add(1, size=25, dealt=50)]

    short = wave(ours, [*KILLS, *two])
    enough = wave(ours, [*KILLS, *two, theirs(3, size=25, dealt=200)])

    assert (short.standing, short.left) == (1, None)
    assert (enough.standing, enough.left) == (1, 75)


def test_one_that_died_having_taken_nothing_says_nothing_of_its_life() -> None:
    """The copies killed took 100 each but for these: a median over all of them would be none."""
    healed = [theirs(kill, dealt=0) for kill in range(1, 21)]

    assert wave([add(1, dealt=50)], [*KILLS, *healed]).left == 50

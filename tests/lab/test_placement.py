# ABOUTME: Tests how a raider's silences are split and which of their runs are set apart.
# ABOUTME: On made-up tracks, on both sides of each threshold; no database.

from collections.abc import Sequence

import pytest

from wowperf.lab.placement import (
    Moment,
    Run,
    Swing,
    Way,
    alike,
    by_way,
    can_tell,
    common_place,
    held_in,
    is_shared,
    leaps_of,
    moments_of,
    moves_of,
    near,
    seen_in,
    seldom,
    tenth_from_the_top,
    yards_over,
)

ME, REF = "tonight", "ref"


def runs(
    who: str, yards: Sequence[float], window: int = 0, phase: int | None = 1, step: int = 1,
    late: int = 0, fastest: float = 0, held: int | None = None,
) -> list[Run]:
    """One player a pull, whose fight ids are `step` apart: the raider's in one report, each
    peer's in one of their own. The window starts `late` ms after its place in the phase."""
    return [
        Run(
            (who if who == ME else f"{who}{at:02}", 1 + step * at, 11), phase, window,
            5_000 * window + late, each, fastest, 0, held,
        )
        for at, each in enumerate(yards)
    ]


PEERS = runs(REF, range(10))
"""Ten peers who moved from 0 to 9 yards: a median of 4.5, and nine in ten under 8.1."""


def test_a_silence_is_cut_by_what_each_second_was_spent_on() -> None:
    assert by_way([(1_500, 5_200)], {1: 3.5, 2: 3.4, 4: 7.0, 5: 0.0}) == {
        Way.RUNNING: [(1_500, 2_000), (4_000, 5_000)],
        Way.STANDING: [(2_000, 3_000), (5_000, 5_200)],
        Way.UNPLACED: [(3_000, 4_000)],
    }


def test_a_silence_that_ends_on_a_second_leaves_no_empty_piece() -> None:
    assert by_way([(1_000, 3_000)], {}) == {
        Way.RUNNING: [], Way.STANDING: [], Way.UNPLACED: [(1_000, 2_000), (2_000, 3_000)]
    }


def test_a_run_beyond_the_peers_on_both_halves_of_the_pulls_is_a_moment() -> None:
    assert moments_of(runs(ME, [30] * 6), PEERS) == [Moment(1, 0, 0)]


@pytest.mark.parametrize(
    "yards", [[30, 5] * 4, [5, 30] * 4, [30] * 5, [14.4] * 6],
    ids=["one half", "the other half", "five pulls", "too near"],
)
def test_what_is_less_than_that_is_none(yards: list[float]) -> None:
    assert moments_of(runs(ME, yards), PEERS) == []


def test_the_halves_stay_even_where_every_fight_id_is_odd() -> None:
    assert moments_of(runs(ME, [30] * 6, step=2), PEERS) == [Moment(1, 0, 0)]


def test_ten_yards_over_the_median_is_enough() -> None:
    assert moments_of(runs(ME, [14.5] * 6), PEERS) == [Moment(1, 0, 0)]


def test_nine_peers_in_ten_must_be_passed_too() -> None:
    peers = runs(REF, [0, 1, 2, 3, 4, 5, 6, 7, 40, 40])

    assert moments_of(runs(ME, [30] * 6), peers) == []


def test_nine_peers_tell_nothing() -> None:
    assert moments_of(runs(ME, [30] * 6), PEERS[:9]) == []


def test_windows_in_a_row_are_one_moment_and_a_gap_or_a_phase_ends_it() -> None:
    at = ((3, 1, 0), (4, 1, 0), (6, 1, 0), (5, 2, 10_000), (6, None, 10_000))
    mine = [run for window, phase, late in at for run in runs(ME, [30] * 6, window, phase, 1, late)]
    peers = [
        run for window, phase, late in at for run in runs(REF, range(10), window, phase, 1, late)
    ]

    assert moments_of(mine, peers) == [
        Moment(1, 3, 4), Moment(1, 6, 6), Moment(2, 5, 5), Moment(None, 6, 6)
    ]


@pytest.mark.parametrize("who", [ME, REF])
def test_two_windows_too_few_lived_together_are_two_moments(who: str) -> None:
    """Each window has its pulls and its peers, and too few of either lived both."""

    def seats(name: str, yards: Sequence[float], window: int) -> list[Run]:
        found = runs(name, yards, window)
        if name != who or window == 0:
            return found
        return [run._replace(seat=(run.seat[0], run.seat[1] + 50, 11)) for run in found]

    mine = [run for window in (0, 1) for run in seats(ME, [30] * 6, window)]
    peers = [run for window in (0, 1) for run in seats(REF, range(10), window)]

    assert moments_of(mine, peers) == [Moment(1, 0, 0), Moment(1, 1, 1)]


def test_two_stays_in_a_phase_are_two_moments_and_the_fight_s_order_is_the_clock_s() -> None:
    """The phase is left after its fourth window and comes back a minute later, and an
    intermission of a higher number comes in between."""
    at = ((3, 1, 0), (4, 1, 60_000), (5, 1, 60_000), (0, 3, 30_000))
    mine = [run for window, phase, late in at for run in runs(ME, [30] * 6, window, phase, 1, late)]
    peers = [
        run for window, phase, late in at for run in runs(REF, range(10), window, phase, 1, late)
    ]

    assert moments_of(mine, peers) == [Moment(1, 3, 3), Moment(3, 0, 0), Moment(1, 4, 5)]
    # And a player whose pull left the phase in the middle of a moment did not live it whole.
    assert yards_over(
        [*runs(ME, [1, 1], 3), *runs(ME, [2], 4), *runs(ME, [0, 2], 4, late=9)[1:]],
        Moment(1, 3, 4),
    ) == {(ME, 1, 11): 3}


@pytest.mark.parametrize(
    ("pulls", "peers", "is_told"), [(6, 10, True), (5, 10, False), (6, 9, False), (0, 0, False)]
)
def test_a_moment_can_be_looked_for_where_enough_of_both_sides_share_a_window(
    pulls: int, peers: int, is_told: bool
) -> None:
    mine = [*runs(ME, [0] * pulls, 2), *runs(ME, [0] * 9, 3)]
    theirs = [*runs(REF, [0] * peers, 2), *runs(REF, [0] * 20, 4)]

    assert can_tell(mine, theirs) is is_told


def test_the_yards_of_a_moment_are_those_of_who_lived_it_whole() -> None:
    both = [*runs(ME, [10, 20], 3), *runs(ME, [5], 4), *runs(ME, [99], 4, phase=2)]

    assert yards_over(both, Moment(1, 3, 4)) == {(ME, 1, 11): 15}


def test_a_teammate_shares_a_moment_that_touches_theirs() -> None:
    assert is_shared(Moment(1, 3, 4), [Moment(1, 4, 6)])
    assert is_shared(Moment(1, 3, 4), [Moment(1, 1, 3)])
    assert not is_shared(Moment(1, 3, 4), [Moment(1, 5, 6), Moment(2, 3, 4)])


def test_nine_in_ten_stay_under_the_top_tenth() -> None:
    assert tenth_from_the_top([run.yards for run in PEERS]) == pytest.approx(8.1)


TAIL, BOSS = 71, 72


def leaping(who: str, leaps: Sequence[bool], window: int = 0) -> list[Run]:
    """One player a pull, whose fastest second is a leap or just under one."""
    return [
        run._replace(fastest=14 if leaps[at] else 13.9)
        for at, run in enumerate(runs(who, [5] * len(leaps), window))
    ]


NO_LEAP = leaping(REF, [False] * 10)


def test_a_leap_on_half_the_pulls_of_both_halves_and_few_peers_is_a_moment() -> None:
    assert leaps_of(leaping(ME, [True] * 6), NO_LEAP) == [Moment(1, 0, 0)]
    # Two of four on each half.
    assert leaps_of(leaping(ME, [True, True, False, False] * 2), NO_LEAP) == [Moment(1, 0, 0)]


@pytest.mark.parametrize(
    ("mine", "peers"),
    [
        ([True, False] * 4, [False] * 10),
        ([False, True] * 4, [False] * 10),
        ([True] * 5, [False] * 10),
        ([True] * 6, [False] * 9),
        ([True] * 6, [True] * 4 + [False] * 8),
    ],
    ids=["one half", "the other half", "five pulls", "nine peers", "a third of the peers"],
)
def test_what_is_less_than_that_is_no_leap_of_their_own(
    mine: list[bool], peers: list[bool]
) -> None:
    assert leaps_of(leaping(ME, mine), leaping(REF, peers)) == []


def test_a_quarter_of_the_peers_may_leap_too() -> None:
    peers = leaping(REF, [True] * 3 + [False] * 9)

    assert leaps_of(leaping(ME, [True] * 6), peers) == [Moment(1, 0, 0)]


def test_two_windows_of_leaps_are_two_moments_by_the_clock() -> None:
    mine = [run for window in (1, 0) for run in leaping(ME, [True] * 6, window)]
    peers = [run for window in (1, 0) for run in leaping(REF, [False] * 10, window)]

    assert leaps_of(mine, peers) == [Moment(1, 0, 0), Moment(1, 1, 1)]


def test_who_strikes_a_player_is_the_one_of_most_hits_and_the_latest_of_two() -> None:
    swings = [Swing(at, enemy, True) for at, enemy in (
        (0, BOSS), (1, TAIL), (2, TAIL), (3, BOSS), (9, BOSS)
    )]

    assert held_in(swings, 0, 3) == TAIL
    assert held_in(swings, 0, 4) == BOSS
    assert held_in(swings, 4, 9) is None


def test_a_boss_counts_before_the_adds_that_strike_with_it() -> None:
    swings = [Swing(0, 73, False), Swing(1, 73, False), Swing(2, BOSS, True), Swing(9, 73, False)]

    assert held_in(swings, 0, 9) == BOSS
    assert held_in(swings, 3, 10) == 73


def test_each_window_is_read_on_those_whom_the_raider_s_usual_enemy_strikes() -> None:
    mine = [*runs(ME, [30] * 4, held=TAIL), *runs(ME, [30] * 3, 1, held=BOSS)]
    astray = [run._replace(seat=(ME, 90, 11)) for run in runs(ME, [30], held=BOSS)]
    tail, boss = runs("tail", [1] * 3, held=TAIL), runs("boss", [1] * 3, held=BOSS)
    later = runs("tail", [1] * 3, 1, held=TAIL), runs("boss", [1] * 3, 1, held=BOSS)

    own, peers, before = alike(
        [*mine, *astray], [*tail, *boss, *later[0], *later[1]],
        runs("before", [7, 8], held=TAIL) + runs("other", [7], held=BOSS),
    )

    assert own == mine
    assert peers == [*tail, *later[1]]
    assert [run.yards for run in before] == [7, 8]


def test_a_window_the_raider_never_lived_has_no_usual_enemy() -> None:
    assert alike(runs(ME, [1]), runs(REF, [1], 4)) == [runs(ME, [1]), []]


def test_a_raider_s_runs_and_leaps_are_read_beside_those_the_same_enemy_strikes() -> None:
    """Ten peers on the tail who stand, and twenty on the boss who run and leap as the raider."""
    mine = [run._replace(fastest=20) for run in runs(ME, [30] * 6, held=TAIL)]
    crowd = [run._replace(fastest=20) for run in runs("boss", [30] * 20, held=BOSS)]

    assert moves_of(mine, [*runs(REF, range(10), held=TAIL), *crowd]) == (
        [Moment(1, 0, 0)], [Moment(1, 0, 0)]
    )


PULLS = [(ME, at) for at in range(4)]


def test_what_comes_all_the_time_says_nothing_of_a_moment() -> None:
    """Pulls of 50 seconds, so forty stretches in all: eight are a fifth of them."""
    events = [
        *((pull, "seldom", 5_000 * at + late) for pull in PULLS for at in (1, 4)
          for late in (0, 100)),
        *((pull, "often", 5_000 * at) for pull in PULLS for at in (1, 4)),
        (PULLS[0], "often", 45_000),
        # Past the end of what is read of the pull.
        (PULLS[0], "seldom", 50_000),
    ]

    assert seldom(events, dict.fromkeys(PULLS, 50_000)) == {"seldom"}


def test_what_is_seen_in_a_moment_is_on_half_of_its_pulls_in_order() -> None:
    spans = {pull: (10_000, 15_000) for pull in PULLS}
    events = [
        *((pull, "late", 14_999) for pull in PULLS),
        *((pull, "first", 10_000) for pull in PULLS[:2]),
        *((PULLS[0], "twice on one", at) for at in (11_000, 12_000)),
        *((pull, "after", 15_000) for pull in PULLS),
        ((ME, 99), "elsewhere", 11_000),
    ]

    assert seen_in(events, spans) == ["first", "late"]
    assert seen_in(events, {}) == []


def test_a_place_most_agree_on_is_the_middle_of_those_near_it() -> None:
    here, there = [(0.0, 0.0), (2.0, 0.0), (14.0, 0.0)], [(60.0, 0.0), (61.0, 0.0)]

    assert common_place([*there, *here]) == (2, 0)
    assert near((2, 0), (17, 0)) and not near((2, 0), (17.1, 0))
    # Three pulls at least must agree.
    assert common_place(there) is None and common_place([]) is None

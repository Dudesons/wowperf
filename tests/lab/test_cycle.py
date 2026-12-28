# ABOUTME: Unit tests of the cycle's rules: presses, what a cooldown allowed, silences and upkeep.
# ABOUTME: Each on numbers small enough to check by hand, ours whole and a kill's at our moments.

import pytest

from wowperf.lab.cycle import (
    Copy,
    Life,
    Row,
    Visit,
    allowed,
    in_phase,
    lives_of,
    only_as_listed,
    pressed,
    presses,
    silence,
    time_lived,
    time_up,
    types_that_die,
    unpressed_lengths,
    with_presses_before,
    without_echoes,
)
from wowperf.lab.kill_cut import cut_at
from wowperf.lab.player_measures import Seat, time_over

SEAT: Seat = ("ours", 1, 11)
PULL = ("ours", 1)
TWO_PULLS = cut_at([10_000, 30_000])
"""Two pulls of ours, one over at 10 s: from then on a kill's moment counts half."""


def cast(
    at_ms: int, name: str = "Mutilate", seat: Seat = SEAT, is_press: bool = True, at: int = 1329
) -> Row:
    return Row(seat, at_ms, name, is_press, at)


def test_the_rows_of_one_press_are_one_press_whatever_their_number() -> None:
    """The log writes a Mutilate three times, the last within 50 ms of the one before."""
    rows = [cast(1_000), cast(1_000), cast(1_049), cast(1_100), cast(2_000)]

    assert presses(rows) == {SEAT: {"Mutilate": [1_000, 1_100, 2_000]}}
    # Each is told from the row before it, not from the first of them.
    assert presses([cast(1_000), cast(1_040), cast(1_080)]) == {SEAT: {"Mutilate": [1_000]}}


def test_two_spells_or_two_players_at_once_are_two_presses() -> None:
    other = ("ours", 2, 11)
    rows = [cast(1_000), cast(1_000, "Envenom"), cast(1_000, seat=other)]

    assert presses(rows) == {
        SEAT: {"Mutilate": [1_000], "Envenom": [1_000]}, other: {"Mutilate": [1_000]}
    }


def test_the_start_of_a_cast_is_no_press() -> None:
    assert presses([cast(1_000, is_press=False), cast(2_500)]) == {SEAT: {"Mutilate": [2_500]}}


def test_the_pulses_of_a_channel_are_no_press_of_a_cooldown() -> None:
    """The log writes each pulse of a Divine Hymn as a cast, under an id of its own."""
    hymn, pulse = 64843, 64844
    rows = [
        cast(1_000, "Divine Hymn", at=hymn), cast(1_000, "Divine Hymn", at=pulse),
        cast(3_000, "Divine Hymn", at=pulse), cast(5_000, "Divine Hymn", at=pulse),
        cast(9_000, "Doom Winds", at=469270),
    ]

    assert presses(only_as_listed(rows, {"Divine Hymn": hymn, "Doom Winds": 384352})) == {
        # Doom Winds is never cast under the id listed: its rows are all there is to read.
        SEAT: {"Divine Hymn": [1_000], "Doom Winds": [9_000]}
    }


def test_a_spell_two_players_cast_under_two_ids_is_pressed_by_both() -> None:
    """A talent or a specialisation gives a player another id than the one listed, and not the
    listed one beside it."""
    guardian, other_guardian, other = 86659, 212641, ("ours", 2, 11)
    rows = [
        cast(1_000, "Guardian", at=guardian),
        cast(2_000, "Guardian", seat=other, at=other_guardian),
    ]

    assert only_as_listed(rows, {"Guardian": guardian}) == rows


CHARGE, LANDING = 100, 126664


def charges(count: int, echoed: int, after_ms: int = 700) -> list[Row]:
    """So many presses of Charge, `echoed` of them written again on landing."""
    return [
        *(cast(20_000 * n, "Charge", at=CHARGE) for n in range(count)),
        *(cast(20_000 * n + after_ms, "Charge", at=LANDING) for n in range(echoed)),
        *(cast(20_000 * n + 9_000, "Charge", at=LANDING) for n in range(echoed, count)),
    ]


@pytest.mark.parametrize(
    ("rows", "presses_left"),
    [(charges(5, 5), 5), (charges(5, 4), 5), (charges(5, 3), 10), (charges(5, 5, 1_001), 10)],
    ids=["always", "four times in five", "three in five", "over a second later"],
)
def test_an_id_that_trails_another_of_its_name_is_no_press(
    rows: list[Row], presses_left: int
) -> None:
    assert len(without_echoes(rows)) == presses_left


def test_a_spell_pressed_after_another_player_s_or_another_spell_is_no_echo() -> None:
    other = ("ours", 2, 11)
    rows = [
        cast(1_000, "Charge", at=CHARGE), cast(1_500, "Charge", seat=other, at=LANDING),
        cast(1_500, "Envenom", at=32645),
    ]

    assert sorted(without_echoes(rows)) == sorted(rows)


def test_two_ids_that_trail_each_other_are_both_kept() -> None:
    rows = [cast(500 * n, "Charge", at=(CHARGE, LANDING)[n % 2]) for n in range(20)]

    assert len(without_echoes(rows)) == 20


def test_the_start_of_a_cast_is_kept_whatever_it_trails() -> None:
    rows = [*charges(5, 5), cast(300, "Charge", is_press=False, at=LANDING)]

    assert len(without_echoes(rows)) == 6


def test_a_kill_s_press_counts_for_the_share_of_our_pulls_still_there() -> None:
    moments = [5_000, 10_000, 20_000, 40_000]

    assert pressed(moments) == 4
    assert pressed(moments, TWO_PULLS) == 1 + 1 + 0.5 + 0


@pytest.mark.parametrize(
    ("alive_ms", "charges", "times"),
    [(0, 1, 1), (59_999, 1, 1), (60_000, 1, 2), (185_000, 1, 4), (59_999, 2, 2), (60_000, 2, 3)],
)
def test_a_cooldown_allows_its_charges_and_one_more_each_time_it_is_over(
    alive_ms: int, charges: int, times: int
) -> None:
    assert allowed(alive_ms, 60_000, charges) == times


def test_a_kill_s_cooldown_is_allowed_what_our_pulls_would_have_allowed() -> None:
    """90 s and 150 s of ours allow 2 and 3: the peer, alive 130 s, is allowed 2 and 3 too."""
    cut = cut_at([90_000, 150_000])

    assert allowed(130_000, 60_000, 1, cut) == 2.5
    assert allowed(30_000, 60_000, 1, cut) == 1


def test_a_silence_is_a_gap_of_more_than_three_seconds_between_two_rows() -> None:
    assert silence([0, 3_000, 6_001, 7_000, 17_000], 18_000) == 3_001 + 10_000
    # Whatever the order the rows come in.
    assert silence([17_000, 1_000, 7_000], 18_000) == 6_000 + 10_000


def test_the_time_before_the_first_cast_and_after_the_last_is_silent_too() -> None:
    assert silence([5_000, 7_000], 20_000) == 5_000 + 13_000
    assert silence([3_000], 6_000) == 0
    assert silence([], 20_000) == 20_000


def test_an_effect_on_since_before_the_pull_is_a_press_at_its_start() -> None:
    """The log holds no row of it. The next press comes once the effect is over."""
    by_seat = {SEAT: {"Avatar": [60_000], "Feint": [5_000]}}

    assert with_presses_before(by_seat, [(SEAT, "Avatar", 20_000)]) == {
        SEAT: {"Avatar": [0, 60_000], "Feint": [5_000]}
    }
    assert with_presses_before({}, [(SEAT, "Avatar", 20_000)]) == {SEAT: {"Avatar": [0]}}
    # What was given is left as it was.
    assert by_seat[SEAT]["Avatar"] == [60_000]


def test_a_press_logged_while_that_effect_is_on_is_the_same_press() -> None:
    """The log writes The Hunt when the leap lands, its effect on since before the pull."""
    by_seat = {SEAT: {"The Hunt": [300, 90_000]}}

    assert with_presses_before(by_seat, [(SEAT, "The Hunt", 300)]) == by_seat


def test_two_effects_of_one_name_on_since_before_the_pull_are_one_press() -> None:
    held = [(SEAT, "Avatar", 4_000), (SEAT, "Avatar", 20_000)]

    assert with_presses_before({}, held) == {SEAT: {"Avatar": [0]}}


def test_an_effect_that_begins_with_no_press_near_comes_unpressed() -> None:
    """The press may be logged a little before the effect or after it. One of another player, of
    another spell, or the mere start of a cast gives nothing."""
    begun = [
        (SEAT, "Avatar", 30_000, 50_000), (SEAT, "Avatar", 90_000, 110_000),
        (SEAT, "Ascendance", 60_000, 66_000),
    ]
    rows = [
        cast(29_000, "Avatar"), cast(91_000, "Avatar"), cast(58_999, "Ascendance"),
        cast(61_001, "Ascendance"), cast(60_000, "Avatar"),
        cast(60_000, "Ascendance", seat=("ours", 2, 11)),
        cast(60_000, "Ascendance", is_press=False),
    ]

    assert unpressed_lengths(begun, rows) == {"Ascendance": 6_000}
    assert unpressed_lengths(begun, [*rows, cast(60_000, "Ascendance")]) == {}


def test_an_unpressed_effect_lasts_what_most_of_them_do_whoever_had_it() -> None:
    """One runs on into a press and is long: it is not how long they usually last."""
    other = ("theirs", 2, 11)
    begun = [
        (SEAT, "Ascendance", 30_000, 36_000), (other, "Ascendance", 40_000, 46_000),
        (other, "Ascendance", 90_000, 114_000),
        # Pressed, so no part of it.
        (SEAT, "Ascendance", 60_000, 78_000), (other, "Ascendance", 60_000, 78_000),
    ]
    rows = [cast(60_000, "Ascendance"), cast(60_000, "Ascendance", seat=other)]

    assert unpressed_lengths(begun, rows) == {"Ascendance": 6_000}


def test_a_kill_s_silence_counts_for_the_share_of_our_pulls_still_there() -> None:
    assert silence([0, 3_000, 5_000, 20_000], 20_000, TWO_PULLS) == 5_000 + 5_000


def test_time_covered_twice_is_covered_once() -> None:
    assert time_over([(0, 10_000), (5_000, 12_000), (20_000, 21_000)]) == 13_000
    assert time_over([(5_000, 20_000)], TWO_PULLS) == 5_000 + 5_000


def test_a_stretch_is_told_from_how_long_the_pull_had_lived_in_the_phase() -> None:
    """Stage One, come back to after 20 s of Stage Two."""
    visits = [Visit(1, 0, 50_000, 0), Visit(2, 50_000, 70_000, 0), Visit(1, 70_000, 90_000, 50_000)]

    assert in_phase([(40_000, 80_000)], visits, 1) == [(40_000, 50_000), (50_000, 60_000)]
    assert in_phase([(40_000, 80_000)], visits, 2) == [(0, 20_000)]
    assert in_phase([(40_000, 80_000)], visits, 3) == []


def test_a_type_is_read_where_the_log_gives_the_death_of_half_its_copies() -> None:
    lives = [
        Life(PULL, 701, 1, 0, 9_000), Life(PULL, 701, 2, 0, None),
        Life(PULL, 702, 1, 0, None), Life(PULL, 702, 2, 0, None), Life(PULL, 702, 3, 0, 9_000),
    ]

    assert types_that_die(lives) == {701}


def test_a_copy_lives_from_its_arrival_to_its_death_or_the_end_of_what_is_read() -> None:
    lives = [
        Life(PULL, 701, 1, 10_000, 30_000), Life(PULL, 701, 2, 20_000, None),
        # Dead after the raider, and arrived after them.
        Life(PULL, 701, 3, 40_000, 80_000), Life(PULL, 701, 4, 60_000, 70_000),
    ]

    assert lives_of(lives, 50_000) == {
        Copy(701, 1): [(10_000, 30_000)], Copy(701, 2): [(20_000, 50_000)],
        Copy(701, 3): [(40_000, 50_000)],
    }


def test_one_copy_logged_under_two_actors_is_one_copy() -> None:
    lives = [Life(PULL, 701, 1, 10_000, 30_000), Life(PULL, 701, 1, 25_000, 40_000)]

    assert lives_of(lives, 50_000) == {Copy(701, 1): [(10_000, 40_000)]}


def test_upkeep_on_a_type_is_the_time_covered_over_the_time_its_copies_lived() -> None:
    lives = {Copy(701, 1): [(0, 20_000)], Copy(701, 2): [(10_000, 40_000)], Copy(9, 1): [(0, 9)]}
    bands = {
        # Joined, and cut where the copy died.
        Copy(701, 1): [(5_000, 15_000), (10_000, 25_000)],
        # On a copy the log shows no life of.
        Copy(701, 7): [(0, 10_000)],
    }

    assert (time_up(701, bands, lives), time_lived(701, lives)) == (15_000, 50_000)
    # From 10 s on a moment counts half: 5 s, then 10 s of half; 10 s, 10 s of half, 20 of half.
    assert time_up(701, bands, lives, TWO_PULLS) == 10_000
    assert time_lived(701, lives, TWO_PULLS) == 25_000

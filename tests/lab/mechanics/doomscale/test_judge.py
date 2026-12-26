# ABOUTME: What became of each Doomscale egg, over moments and places written by hand.
# ABOUTME: Each rule at both sides of its border, each state reached, and who stood beside.

from collections.abc import Mapping, Sequence
from typing import Any

import pytest

from tests.lab.mechanics.doomscale.table import APPEARED, HATCH, RULE
from wowperf.lab.mechanics.doomscale.judge import (
    Bystander,
    Egg,
    Fate,
    PullLog,
    Standing,
    hatch_of,
    judge_eggs,
)

EMBERKIN, STONEWAKE, BRIALA, KIRILLITSA = 11, 12, 13, 14
"""Four players, by actor id."""
PLACES = {
    EMBERKIN: (-100, 100), STONEWAKE: (100, 100), BRIALA: (-100, -100), KIRILLITSA: (100, -100)
}
"""The corner each of them takes an egg from: high left, high right, low left, low right."""
CORNERS = ("haut gauche", "haut droite", "bas gauche", "bas droite")
TAKEN = 260_000
"""When an egg of these tests is taken: the shell's first strike."""


def log(**changes: Any) -> PullLog:
    """A pull with four eggs that goes on after their hatch."""
    return PullLog(**{"end_ms": HATCH + 20_000, "eggs": [APPEARED] * 4, **changes})


def strikes(first_ms: int = TAKEN, times: int = 6) -> list[int]:
    return [first_ms + 2_000 * n for n in range(times)]


LAST = strikes()[-1]


def at_corner(*players: int, at_ms: int = TAKEN) -> dict[int, list[Standing]]:
    return {player: [Standing(at_ms, *PLACES[player])] for player in players}


def carried(*players: int, **changes: Any) -> PullLog:
    """A pull whose eggs are taken from these players' corners, one a tenth of a second after
    the other."""
    return log(**{
        "strikes": {p: strikes(TAKEN + 100 * n) for n, p in enumerate(players)},
        "pickups": at_corner(*players), **changes,
    })


def first(found: PullLog) -> Egg:
    return judge_eggs(RULE, found)[0]


def test_an_egg_carried_from_its_corner_and_delivered() -> None:
    [egg, *others] = judge_eggs(RULE, carried(EMBERKIN, weakened=[LAST + 1_500]))

    assert egg == Egg(
        corner="haut gauche", fate=Fate.DELIVERED, player=EMBERKIN, taken_ms=TAKEN, last_ms=LAST,
        ended_ms=LAST + 1_500,
    )
    assert len(others) == 3


@pytest.mark.parametrize(("apart", "carries"), [(2_500, 1), (2_501, 2)])
def test_a_carry_is_a_run_of_strikes_no_further_apart_than_the_rule(
    apart: int, carries: int
) -> None:
    found = judge_eggs(RULE, log(strikes={EMBERKIN: [TAKEN + apart, TAKEN]}))

    assert [egg.taken_ms for egg in found if egg.player == EMBERKIN] == [TAKEN, TAKEN + apart][
        :carries
    ]


@pytest.mark.parametrize(
    ("at_ms", "corner"),
    [(-5_001, None), (-5_000, "haut droite"), (500, "haut droite"), (501, None)],
)
def test_the_corner_is_read_around_the_first_strike_alone(
    at_ms: int, corner: str | None
) -> None:
    places = at_corner(STONEWAKE, at_ms=TAKEN + at_ms)

    egg = first(log(strikes={STONEWAKE: strikes()}, pickups=places))

    assert egg.corner == corner


def test_a_carrier_who_leapt_away_took_the_egg_of_the_corner_they_came_nearest_to() -> None:
    """By the first strike they are nearer the high left corner than the one they left."""
    places = [
        Standing(TAKEN - 3_000, 95, 95), Standing(TAKEN - 1_000, 20, 100),
        Standing(TAKEN, -70, 100),
    ]

    egg = first(log(strikes={STONEWAKE: strikes()}, pickups={STONEWAKE: places}))

    assert egg.corner == "haut droite"


@pytest.mark.parametrize(("yards", "corner"), [(40, "bas droite"), (41, None)])
def test_a_carry_out_of_reach_of_every_corner_names_none(
    yards: int, corner: str | None
) -> None:
    places = {KIRILLITSA: [Standing(TAKEN, 100 - yards, -100)]}

    assert first(log(strikes={KIRILLITSA: strikes()}, pickups=places)).corner == corner


@pytest.mark.parametrize(
    ("after_ms", "fate"),
    [(-1, Fate.UNKNOWN), (0, Fate.DELIVERED), (3_200, Fate.DELIVERED), (3_201, Fate.UNKNOWN)],
)
def test_a_delivery_follows_the_last_strike_within_its_window(
    after_ms: int, fate: Fate
) -> None:
    egg = first(carried(EMBERKIN, weakened=[LAST + after_ms]))

    assert (egg.fate, egg.ended_ms) == (
        fate, LAST + after_ms if fate is Fate.DELIVERED else None
    )


def test_the_carries_come_in_the_order_the_eggs_were_taken() -> None:
    found = judge_eggs(RULE, log(strikes={STONEWAKE: strikes(TAKEN + 100), EMBERKIN: strikes()}))

    assert [egg.player for egg in found] == [EMBERKIN, STONEWAKE, None, None]


def test_deliveries_are_dealt_in_the_order_they_came_whatever_order_they_are_given_in() -> None:
    """Either carry could have been either delivery's."""
    found = judge_eggs(RULE, log(
        strikes={EMBERKIN: strikes(), STONEWAKE: strikes(TAKEN + 1_000)},
        weakened=[LAST + 2_500, LAST + 1_500],
    ))

    assert [(egg.player, egg.ended_ms) for egg in found[:2]] == [
        (EMBERKIN, LAST + 1_500), (STONEWAKE, LAST + 2_500)
    ]


def test_a_delivery_goes_to_the_carry_that_ended_the_longest_ago() -> None:
    """Both carries ended in time for the first delivery; Stonewake's ended first."""
    found = judge_eggs(RULE, log(
        strikes={EMBERKIN: strikes(TAKEN, 7), STONEWAKE: strikes(TAKEN + 1_000, 6)},
        weakened=[LAST + 3_000, LAST + 4_500], pickups=at_corner(EMBERKIN, STONEWAKE),
    ))

    assert {egg.player: egg.ended_ms for egg in found if egg.player} == {
        STONEWAKE: LAST + 3_000, EMBERKIN: LAST + 4_500
    }


@pytest.mark.parametrize(
    ("apart", "fate"),
    [(-501, Fate.UNKNOWN), (-500, Fate.CARRIER_DIED), (500, Fate.CARRIER_DIED),
     (501, Fate.UNKNOWN)],
)
def test_a_dead_carrier_s_egg_hatches_around_the_death(apart: int, fate: Fate) -> None:
    died = LAST + 1_000

    egg = first(carried(EMBERKIN, deaths={EMBERKIN: [died]}, ravenous=[died + apart]))

    assert (egg.fate, egg.ended_ms) == (
        fate, died + apart if fate is Fate.CARRIER_DIED else None
    )


@pytest.mark.parametrize(
    ("died", "fate"),
    [(TAKEN - 1, Fate.UNKNOWN), (TAKEN, Fate.CARRIER_DIED), (LAST + 3_200, Fate.CARRIER_DIED),
     (LAST + 3_201, Fate.UNKNOWN)],
)
def test_only_a_death_during_the_carry_or_just_after_it_loses_the_egg(
    died: int, fate: Fate
) -> None:
    assert first(carried(EMBERKIN, deaths={EMBERKIN: [died]}, ravenous=[died])).fate is fate


def test_a_carrier_who_dies_once_the_egg_is_delivered_has_lost_nothing() -> None:
    found = judge_eggs(RULE, carried(
        EMBERKIN, weakened=[LAST + 1_000], deaths={EMBERKIN: [LAST + 2_000]},
    ))

    assert found[0].fate is Fate.DELIVERED


def test_a_hatch_goes_to_the_carrier_whose_death_is_the_nearest() -> None:
    died = LAST + 1_000

    found = judge_eggs(RULE, carried(
        EMBERKIN, STONEWAKE, deaths={EMBERKIN: [died], STONEWAKE: [died + 400]},
        ravenous=[died + 350],
    ))

    assert [egg.fate for egg in found[:2]] == [Fate.UNKNOWN, Fate.CARRIER_DIED]


def test_a_dead_carrier_loses_one_egg_and_no_more() -> None:
    died = LAST + 1_000

    found = judge_eggs(RULE, carried(
        EMBERKIN, deaths={EMBERKIN: [died]}, ravenous=[died + 100, died],
    ))

    assert [(egg.fate, egg.ended_ms) for egg in found[:2]] == [
        (Fate.CARRIER_DIED, died), (Fate.HATCHED, died + 100)
    ]


def test_a_dead_carrier_delivers_nothing() -> None:
    """Emberkin's carry ended first, so the delivery would be theirs had they not died with
    their egg."""
    found = judge_eggs(RULE, log(
        strikes={EMBERKIN: strikes(TAKEN, 5), STONEWAKE: strikes()},
        pickups=at_corner(EMBERKIN, STONEWAKE),
        deaths={EMBERKIN: [LAST - 1_000]}, ravenous=[LAST - 900], weakened=[LAST + 500],
    ))

    assert {egg.player: egg.fate for egg in found if egg.player} == {
        EMBERKIN: Fate.CARRIER_DIED, STONEWAKE: Fate.DELIVERED
    }


def test_eggs_nobody_takes_hatch_on_the_ground_each_in_its_corner() -> None:
    found = judge_eggs(RULE, log(ravenous=[HATCH] * 4))

    assert [(egg.corner, egg.fate, egg.player, egg.ended_ms) for egg in found] == [
        (corner, Fate.HATCHED, None, HATCH) for corner in CORNERS
    ]


def test_the_hatch_is_counted_from_the_first_egg_to_appear() -> None:
    assert hatch_of(RULE, [APPEARED + 240, APPEARED, APPEARED + 80]) == HATCH


def test_an_egg_hatched_on_the_ground_takes_a_corner_no_carry_left_from() -> None:
    found = judge_eggs(RULE, carried(
        STONEWAKE, BRIALA, ravenous=[HATCH, HATCH + 200], weakened=[LAST + 1_000, LAST + 1_100],
    ))

    assert [(egg.corner, egg.fate) for egg in found] == [
        ("haut droite", Fate.DELIVERED), ("bas gauche", Fate.DELIVERED),
        ("haut gauche", Fate.HATCHED), ("bas droite", Fate.HATCHED),
    ]


@pytest.mark.parametrize(
    "ravenous",
    [[HATCH, HATCH], [HATCH, HATCH, HATCH + 201, HATCH]],
    ids=["some hatched and some did not", "one hatched apart"],
)
def test_where_which_egg_is_which_would_matter_the_corner_is_unknown(
    ravenous: list[int]
) -> None:
    found = judge_eggs(RULE, log(ravenous=ravenous))

    assert [egg.corner for egg in found] == [None] * 4
    assert [egg.beside for egg in found] == [None] * 4


def test_a_carry_from_an_unknown_corner_leaves_the_others_eggs_without_one() -> None:
    """Three eggs are left for four corners, any of which may be the one that was taken."""
    found = judge_eggs(RULE, log(
        strikes={EMBERKIN: strikes()}, weakened=[LAST + 1_000], ravenous=[HATCH] * 3,
    ))

    assert [(egg.corner, egg.fate) for egg in found] == [
        (None, Fate.DELIVERED), *[(None, Fate.HATCHED)] * 3
    ]


@pytest.mark.parametrize(
    ("end_ms", "fate"), [(HATCH + 199, Fate.GROUND), (HATCH + 200, Fate.UNKNOWN)]
)
def test_an_egg_the_log_says_nothing_of_was_on_the_ground_until_the_hatch_was_due(
    end_ms: int, fate: Fate
) -> None:
    """Past the hatch it did not hatch, so somebody took it and the log does not show who."""
    found = judge_eggs(RULE, log(end_ms=end_ms))

    assert [(egg.corner, egg.fate) for egg in found] == [(corner, fate) for corner in CORNERS]


def test_an_egg_delivered_without_a_carry_the_log_shows() -> None:
    """One kill of the real ones: three carries for four delivered eggs."""
    found = judge_eggs(RULE, carried(
        EMBERKIN, STONEWAKE, BRIALA,
        weakened=[LAST + 1_000, LAST + 1_100, LAST + 1_200, LAST + 9_000],
    ))

    assert [(egg.corner, egg.fate, egg.player) for egg in found] == [
        ("haut gauche", Fate.DELIVERED, EMBERKIN), ("haut droite", Fate.DELIVERED, STONEWAKE),
        ("bas gauche", Fate.DELIVERED, BRIALA), ("bas droite", Fate.DELIVERED, None),
    ]
    assert found[-1].ended_ms == LAST + 9_000


def hatched_with(
    roster: Mapping[int, Sequence[Standing]], deaths: Mapping[int, Sequence[int]] | None = None
) -> dict[str | None, tuple[Bystander, ...] | None]:
    """Who stood beside each egg, by corner, of a pull whose four eggs hatch together."""
    found = judge_eggs(
        RULE, log(ravenous=[HATCH] * 4, roster=roster, deaths=deaths or {})
    )
    return {egg.corner: egg.beside for egg in found}


def near(away: float, *before_ms: int) -> list[Standing]:
    """Places `away` yards from the high left corner, each this long before the hatch."""
    return [Standing(HATCH - before, -100 + away, 100) for before in before_ms]


def test_those_beside_an_egg_are_named_the_nearest_first_with_how_long_they_stood() -> None:
    found = hatched_with({
        EMBERKIN: near(12, 6_000, 3_500, 500), STONEWAKE: near(3, 1_000), BRIALA: near(150, 1_000),
    })

    assert found == {
        "haut gauche": (
            Bystander(player=STONEWAKE, yards=3, stood_ms=1_000),
            Bystander(player=EMBERKIN, yards=12, stood_ms=6_000),
        ),
        "haut droite": (), "bas gauche": (), "bas droite": (),
    }


@pytest.mark.parametrize(
    ("places", "is_there"),
    [(near(15, 0), True), (near(16, 0), False), (near(0, 3_000), True), (near(0, 3_001), False)],
    ids=["at the reach", "past it", "a position old enough to trust", "one too old"],
)
def test_beside_is_a_recent_position_within_reach(
    places: list[Standing], is_there: bool
) -> None:
    assert bool(hatched_with({EMBERKIN: places})["haut gauche"]) is is_there


def test_a_position_after_the_hatch_says_nothing_of_it() -> None:
    assert hatched_with({EMBERKIN: near(0, -1)})["haut gauche"] == ()


def test_the_dead_are_beside_nothing_and_those_brought_back_are() -> None:
    dead = hatched_with({EMBERKIN: near(2, 1_000)}, {EMBERKIN: [HATCH - 500]})
    back = hatched_with({EMBERKIN: near(2, 1_000)}, {EMBERKIN: [HATCH - 1_500]})

    assert dead["haut gauche"] == ()
    assert back["haut gauche"] == (Bystander(player=EMBERKIN, yards=2, stood_ms=1_000),)


@pytest.mark.parametrize(
    ("earlier", "stood_ms"),
    [(near(20, 3_000), 2_000), (near(2, 5_001), 2_000), (near(2, 5_000), 5_000)],
    ids=["came from outside", "too long without a position", "never lost sight of"],
)
def test_they_stood_there_since_they_last_came_within_reach(
    earlier: list[Standing], stood_ms: int
) -> None:
    found = hatched_with({EMBERKIN: [*near(2, 9_000), *earlier, *near(2, 2_000, 1_000)]})

    beside = found["haut gauche"]
    assert beside is not None
    assert [each.stood_ms for each in beside] == [stood_ms]


def test_where_no_position_was_read_nobody_is_said_to_be_absent() -> None:
    """A kill of another guild: who stood beside its eggs is not read."""
    assert set(hatched_with({}).values()) == {None}


def test_how_long_they_stood_does_not_go_back_past_their_own_death() -> None:
    """Seen every second within reach, dead and brought back where they died."""
    places = near(2, 6_000, 5_000, 4_000, 3_000, 2_000, 1_000)

    found = hatched_with({EMBERKIN: places}, {EMBERKIN: [HATCH - 3_500]})

    assert found["haut gauche"] == (Bystander(player=EMBERKIN, yards=2, stood_ms=3_000),)

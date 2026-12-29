# ABOUTME: A circle on one pull: which cast lands it, which side, and where each player stood.
# ABOUTME: Scenes are made by hand; every border is tried on both sides.

import json
from pathlib import Path
from typing import Any

import pytest

from tests.lab.strat_files import BLOW, BUBBLE, ECLIPSE, SOAK, strategy
from wowperf.lab.player_rows import Raider
from wowperf.lab.strat import Cone, Meeting, Strategy, When, parse_strategy
from wowperf.lab.strat_moments import (
    Cast,
    Landing,
    Presence,
    Scene,
    Shared,
    Stood,
    casts_for,
    hour_of,
    landing_of,
    off_edge,
    side_of,
)

EMBERKIN, STONEWAKE, BRIALA, OTHER = 11, 12, 13, 14
RAID = {
    EMBERKIN: Raider("Emberkin", "Hyjal"), STONEWAKE: Raider("Кириллица", "Hyjal"),
    BRIALA: Raider("Bríala", "Ysondre"),
}
RIGHT, LEFT = (24.0, 1542.4), (-24.0, 1563.4)
WHO_EMBERKIN, WHO_STONEWAKE, WHO_BRIALA = ("Emberkin",), ("Stonewake", "Кириллица"), ("Bríala",)


def parsed(document: dict[str, Any]) -> Strategy:
    return parse_strategy(Path("x"), json.dumps(document))


SOAKED, BUBBLED, BLOWN, WALL = parsed(strategy()).meetings


def beside(centre: tuple[float, float], yards: float) -> tuple[float, float]:
    return centre[0] + yards, centre[1]


def scene(caster: tuple[float, float] | None = (30.0, 1540.0), **changes: Any) -> Scene:
    return Scene(**{"cast": Cast(40_500, caster), "places": {}, **changes})


def landing(meeting: Meeting = SOAKED, **changes: Any) -> Landing:
    return landing_of(meeting, scene(**changes), RAID)


def test_an_hour_counts_from_the_pull_or_from_the_end_of_a_first_cast() -> None:
    assert hour_of(When(None, 40_400), {}) == 40_400
    assert hour_of(When(ECLIPSE, -3_000), {ECLIPSE: 170_000}) == 167_000
    assert hour_of(When(ECLIPSE, 5_000), {}) is None


def test_the_cast_nearest_the_hour_lands_the_circle_within_five_seconds() -> None:
    def landed(*at_ms: int) -> int | None:
        found = casts_for([SOAKED], {}, {SOAK: [Cast(at, None) for at in at_ms]})
        return found[0].at_ms if found else None

    assert landed(39_000, 41_000) == 41_000
    assert landed(35_400) == 35_400
    assert landed(45_400) == 45_400
    assert landed(35_399, 45_401) is None
    assert landed() is None


def test_a_cast_answers_one_of_two_hours_that_wait_for_its_spell() -> None:
    second = SOAKED.model_copy(update={"when": When(None, 43_400)})

    both = casts_for([SOAKED, second], {}, {SOAK: [Cast(40_500, None), Cast(43_300, None)]})
    one = casts_for([SOAKED, second], {}, {SOAK: [Cast(43_300, None)]})

    assert {rank: cast.at_ms for rank, cast in both.items()} == {0: 40_500, 1: 43_300}
    assert {rank: cast.at_ms for rank, cast in one.items()} == {1: 43_300}


def test_a_circle_with_no_spell_or_no_zero_waits_for_no_cast() -> None:
    casts = {BLOW: [Cast(5_000, None)], BUBBLE: [Cast(71_000, None)]}

    assert list(casts_for([BLOWN, WALL, BUBBLED], {}, casts)) == [2]
    assert casts_for([BLOWN], {ECLIPSE: 100}, casts)[0].at_ms == 5_000


def test_the_side_is_the_one_nearest_the_caster() -> None:
    there = {EMBERKIN: LEFT, BRIALA: LEFT}

    assert side_of(SOAKED, scene((30, 1540), places=there)).name == "Queue à droite"
    assert side_of(SOAKED, scene((-30, 1560), places=there)).name == "Queue à gauche"


def test_with_no_caster_to_ask_the_side_is_the_fullest() -> None:
    def side(meeting: Meeting = SOAKED, caster: Any = None, **places: Any) -> str:
        found = {RAID_IDS[name]: at for name, at in places.items()}
        return side_of(meeting, scene(caster, places=found)).name

    assert side(emberkin=LEFT) == "Queue à gauche"
    assert side(emberkin=LEFT, briala=beside(RIGHT, 9.5)) == "Queue à gauche"
    assert side() == "Queue à droite"
    same = SOAKED.model_copy(update={"sides": tuple(
        each.model_copy(update={"centre": RIGHT}) for each in SOAKED.sides
    )})
    assert side(same, (0, 0)) == "Queue à droite"


RAID_IDS = {"emberkin": EMBERKIN, "briala": BRIALA}


@pytest.mark.parametrize(
    ("yards", "stood"),
    [
        (0, Stood(Presence.INSIDE)), (8.3, Stood(Presence.INSIDE)),
        (8.5, Stood(Presence.EDGE, 0)), (10.3, Stood(Presence.EDGE, 0.9)),
        (10.5, Stood(Presence.ELSEWHERE, 1.1)),
    ],
)
def test_a_place_is_read_against_the_edge_of_the_circle(yards: float, stood: Stood) -> None:
    found = landing(places={EMBERKIN: beside(RIGHT, yards)}).stood[WHO_EMBERKIN]

    assert found.presence is stood.presence
    assert found.off_yards == pytest.approx(stood.off_yards)


def test_a_player_dead_unplaced_or_not_there_is_said_to_be_so_and_never_elsewhere() -> None:
    found = landing(places={STONEWAKE: RIGHT}, dead=frozenset({STONEWAKE}))
    assert found.stood == {
        WHO_EMBERKIN: Stood(Presence.UNKNOWN), WHO_STONEWAKE: Stood(Presence.DEAD),
    }
    assert (found.inside, found.unplaced) == (0, 2)

    without = landing_of(SOAKED, scene(places={BRIALA: RIGHT}), {BRIALA: RAID[BRIALA]})
    assert set(without.stood.values()) == {Stood(Presence.ABSENT)}


def test_two_players_who_answer_to_one_name_are_nobody_known() -> None:
    roster = {**RAID, OTHER: Raider("Emberkin", "Ysondre")}
    places = {EMBERKIN: RIGHT, OTHER: RIGHT}

    found = landing_of(SOAKED, scene(places=places), roster)

    assert found.stood[WHO_EMBERKIN] == Stood(Presence.UNKNOWN)
    assert found.others == ()


def test_those_inside_whom_nobody_expected_are_told_apart() -> None:
    found = landing(places={EMBERKIN: RIGHT, STONEWAKE: RIGHT, BRIALA: RIGHT})

    assert (found.side, found.others, found.inside) == ("Queue à droite", (BRIALA,), 3)
    assert landing(places={BRIALA: beside(RIGHT, 9)}).others == ()


@pytest.mark.parametrize(
    ("second", "held"),
    [(RIGHT, True), (beside(RIGHT, 9.4), True), (LEFT, False), (None, None)],
)
def test_a_circle_is_held_where_everyone_is_in_it_or_at_its_edge(
    second: tuple[float, float] | None, held: bool | None
) -> None:
    places = {EMBERKIN: RIGHT, **({} if second is None else {STONEWAKE: second})}

    assert landing(places=places).is_held is held


def test_a_player_who_was_not_in_the_pull_is_held_against_nobody() -> None:
    alone = {EMBERKIN: RAID[EMBERKIN]}

    assert landing_of(SOAKED, scene(places={EMBERKIN: RIGHT}), alone).is_held is True
    assert landing_of(SOAKED, scene(places={EMBERKIN: LEFT}), alone).is_held is False
    assert landing_of(SOAKED, scene(), {}).is_held is None


def test_one_missing_player_settles_it_whatever_is_unknown() -> None:
    assert landing(places={EMBERKIN: LEFT}).is_held is False
    assert landing(dead=frozenset({EMBERKIN})).is_held is False


def test_a_blow_that_spares_those_inside_is_believed_before_the_places() -> None:
    caster = (0.0, 1500.0)
    found = landing(
        BUBBLED, caster=caster, struck=frozenset({EMBERKIN, BRIALA}),
        places={EMBERKIN: beside(caster, 11.9), STONEWAKE: beside(caster, 30),
                BRIALA: beside(caster, 15)},
    )

    assert found.stood == {
        WHO_EMBERKIN: Stood(Presence.ELSEWHERE), WHO_STONEWAKE: Stood(Presence.INSIDE),
        WHO_BRIALA: Stood(Presence.ELSEWHERE, 3),
    }
    assert found.is_held is False
    assert landing(BUBBLED, struck=frozenset()).is_held is True


def test_a_circle_around_a_caster_nobody_places_places_nobody() -> None:
    found = landing(BUBBLED, caster=None, places={EMBERKIN: (0, 0)})

    assert found.stood[WHO_EMBERKIN] == Stood(Presence.UNKNOWN)


def test_a_blow_to_leave_is_held_when_its_own_are_in_and_the_others_out() -> None:
    front, behind = (0, 1560), (0, 1540)

    def found(emberkin: Any, briala: Any) -> Landing:
        return landing(BLOWN, places={EMBERKIN: emberkin, STONEWAKE: behind, BRIALA: briala})

    good = found(front, behind)
    assert {who: each.presence for who, each in good.banned.items()} == {
        WHO_STONEWAKE: Presence.ELSEWHERE, WHO_BRIALA: Presence.ELSEWHERE,
    }
    assert good.banned[WHO_BRIALA].off_yards == pytest.approx(12.9)
    assert (good.is_held, good.others) == (True, ())
    assert found(front, front).is_held is False
    assert found(behind, behind).is_held is False
    assert found(front, (0.0, 1552.9)).is_held is True


def test_a_cone_takes_its_part_of_the_circle_and_no_other() -> None:
    cone = Cone(90, 60)

    assert off_edge((0, 10), (0, 0), 20, cone) == pytest.approx(-5)
    assert off_edge((0, 25), (0, 0), 20, cone) == pytest.approx(5)
    assert off_edge((10, 0), (0, 0), 20, cone) == pytest.approx(10 * 0.8660, abs=1e-3)
    assert off_edge((0, -10), (0, 0), 20, cone) == pytest.approx(10)
    assert off_edge((-10, 0), (0, 0), 20, Cone(-180, 60)) == pytest.approx(-5)
    assert off_edge((10, 0), (0, 0), 20, Cone(0, 360)) == pytest.approx(-10)


@pytest.mark.parametrize(
    ("shared_by", "doubtful"), [(None, False), (0, True), (1, False), (3, False), (4, True)]
)
def test_the_blow_and_the_places_are_set_against_each_other(
    shared_by: int | None, doubtful: bool
) -> None:
    # One inside, one at the edge, one nowhere known: the places allow one to three.
    found = landing(
        places={EMBERKIN: RIGHT, STONEWAKE: beside(RIGHT, 9)},
        shared=None if shared_by is None else Shared(shared_by, 8),
    )

    assert (found.inside, found.edge, found.unplaced) == (1, 1, 1)
    assert found.is_doubtful is doubtful


def test_a_blow_that_counts_no_further_agrees_with_more_players_than_it_counts() -> None:
    places = {EMBERKIN: RIGHT, STONEWAKE: RIGHT, BRIALA: RIGHT}

    assert not landing(places=places, shared=Shared(2, 2)).is_doubtful
    assert landing(places=places, shared=Shared(1, 2)).is_doubtful

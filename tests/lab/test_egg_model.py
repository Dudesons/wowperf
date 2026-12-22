# ABOUTME: The eggs' page models built from hand-made facts: the habitual quarter, the map's frame,
# ABOUTME: the night's table, maps, plan and carriers, and the boss page's columns per night.

from typing import Any

import pytest

from wowperf.lab.egg_model import (
    HABIT_MIN,
    EggFacts,
    Habit,
    HabitState,
    habits,
    in_habit,
    is_carried,
)
from wowperf.lab.egg_rules import EggRule, load_egg_rules
from wowperf.lab.eggs import EggCause, EggOutcome

CODE = "abc123"
OTHER = "def456"


def shipped() -> EggRule:
    rule = load_egg_rules().rule_for(3492)
    assert rule is not None
    return rule


RULE = shipped()
CENTRE_X, CENTRE_Y = RULE.centre_x, RULE.centre_y
TOWARD = {"haut": (0.0, 20.0), "droite": (20.0, 0.0), "bas": (0.0, -20.0), "gauche": (-20.0, 0.0)}
"""A pickup 20 yards from the centre in each quarter, under the shipped entry's directions."""


def egg(
    fight_id: int,
    series: int,
    carrier: str | None,
    quarter: str | None,
    outcome: EggOutcome = EggOutcome.DELIVERED,
    cause: EggCause | None = None,
    **changes: Any,
) -> EggFacts:
    """One egg; a carried one is placed 20 yards into its quarter unless `changes` says."""
    across, along = TOWARD[quarter] if quarter is not None else (0.0, 0.0)
    fields: dict[str, Any] = {
        "report_code": CODE, "fight_id": fight_id, "series": series, "carrier": carrier,
        "applied_ms": None if carrier is None else 10_000,
        "pickup_ms": None if quarter is None else 10_400,
        "pickup_x": None if quarter is None else CENTRE_X + across,
        "pickup_y": None if quarter is None else CENTRE_Y + along,
        "quarter": quarter, "also_quarters": (), "end_ms": 20_000, "outcome": outcome,
        "cause": cause,
    }
    return EggFacts(**{**fields, **changes})


def test_a_carrier_s_habit_is_the_quarter_holding_most_of_four_located_pickups() -> None:
    eggs = [egg(1, 1, "Emberkin", "haut"), egg(2, 1, "Emberkin", "haut"),
            egg(3, 2, "Emberkin", "haut"), egg(4, 2, "Emberkin", "bas")]

    assert habits(eggs) == {
        "Emberkin": Habit(state=HabitState.SET, quarter="haut", pickups=4)
    }


def test_fewer_than_four_located_pickups_read_no_habit() -> None:
    eggs = [egg(1, 1, "Emberkin", "haut"), egg(2, 1, "Emberkin", "haut"),
            egg(3, 1, "Emberkin", "haut"), egg(4, 1, "Emberkin", None)]

    assert HABIT_MIN == 4
    assert habits(eggs)["Emberkin"] == Habit(state=HabitState.FEW, quarter=None, pickups=3)


def test_a_tie_between_quarters_reads_no_habit() -> None:
    eggs = [egg(n, 1, "Emberkin", quarter) for n, quarter in
            enumerate(("haut", "haut", "bas", "bas"), start=1)]

    assert habits(eggs)["Emberkin"] == Habit(state=HabitState.TIE, quarter=None, pickups=4)


def test_a_tie_among_the_runners_up_still_sets_the_habit() -> None:
    eggs = [egg(n, 1, "Emberkin", quarter) for n, quarter in
            enumerate(("haut", "haut", "bas", "droite"), start=1)]

    assert habits(eggs) == {"Emberkin": Habit(state=HabitState.SET, quarter="haut", pickups=4)}


def test_a_tie_for_the_most_among_three_quarters_reads_no_habit() -> None:
    eggs = [egg(n, 1, "Emberkin", quarter) for n, quarter in
            enumerate(("haut", "haut", "bas", "bas", "droite"), start=1)]

    assert habits(eggs) == {"Emberkin": Habit(state=HabitState.TIE, quarter=None, pickups=5)}


def test_more_than_four_located_pickups_still_set_the_habit() -> None:
    eggs = [egg(n, 1, "Emberkin", quarter) for n, quarter in
            enumerate(("haut", "haut", "haut", "haut", "bas"), start=1)]

    assert habits(eggs) == {"Emberkin": Habit(state=HabitState.SET, quarter="haut", pickups=5)}


def test_an_egg_in_hand_at_the_loss_is_carried_and_a_ground_egg_is_not() -> None:
    assert is_carried(egg(4, 1, "Emberkin", "haut", EggOutcome.AFTER_LOSS))
    assert not is_carried(egg(5, 1, None, None, EggOutcome.GROUND))


def test_an_egg_still_in_hand_at_the_loss_counts_for_the_habit_and_a_ground_egg_does_not() -> None:
    eggs = [
        *(egg(n, 1, "Emberkin", "haut") for n in range(1, 4)),
        egg(4, 1, "Emberkin", "haut", EggOutcome.AFTER_LOSS),
        egg(5, 1, None, None, EggOutcome.GROUND),
    ]

    assert habits(eggs) == {"Emberkin": Habit(state=HabitState.SET, quarter="haut", pickups=4)}


SET = Habit(state=HabitState.SET, quarter="haut", pickups=4)


@pytest.mark.parametrize(
    ("quarter", "also", "habit", "expected"),
    [
        ("haut", (), SET, True),
        ("droite", ("haut",), SET, True),
        ("droite", (), SET, False),
        ("droite", ("bas",), SET, False),
        (None, (), SET, None),
        ("haut", (), Habit(state=HabitState.TIE, quarter=None, pickups=4), None),
        ("haut", (), Habit(state=HabitState.FEW, quarter=None, pickups=1), None),
        ("haut", (), None, None),
    ],
    ids=["in it", "on the line with it", "out of it", "on the line with another",
         "no position", "a tie", "too few pickups", "no carrier habit"],
)
def test_a_pickup_is_out_of_the_habit_when_neither_its_quarter_nor_its_neighbour_is_it(
    quarter: str | None, also: tuple[str, ...], habit: Habit | None, expected: bool | None
) -> None:
    assert in_habit(egg(1, 1, "Emberkin", quarter, also_quarters=also), habit) is expected

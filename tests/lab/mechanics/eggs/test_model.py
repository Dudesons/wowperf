# ABOUTME: The eggs' page models built from hand-made facts: the habitual quarter, the map's frame,
# ABOUTME: the night's table, maps, plan and carriers, and the boss page's columns per night.

import math
import re
from typing import Any

import pytest

from wowperf.lab.figures import Spread
from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
from wowperf.lab.mechanics.eggs.model import (
    CAUSE_ORDER,
    HABIT_MIN,
    ROOM_ARMS,
    ROOM_OUTLINE,
    EggFacts,
    EggRows,
    Habit,
    HabitState,
    ViperFacts,
    build_boss_eggs,
    build_night_eggs,
    habits,
    in_habit,
    is_carried,
    map_point,
)
from wowperf.lab.mechanics.eggs.rules import EggRule, Quarter, load_egg_rules

CODE = "abc123"
OTHER = "def456"


def shipped() -> EggRule:
    rule = load_egg_rules().rule_for(3492, 5)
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


# --- The night page


@pytest.mark.parametrize(
    ("across", "along", "left", "bottom"),
    [(0, 0, 50.0, 50.0), (23, 0, 75.0, 50.0), (0, 23, 50.0, 75.0), (-46, -46, 0.0, 0.0),
     (60, 0, 100.0, 50.0)],
    ids=["the centre", "toward droite", "toward haut", "a corner", "beyond the edge"],
)
def test_the_map_puts_haut_up_and_droite_right_at_one_scale(
    across: float, along: float, left: float, bottom: float
) -> None:
    assert map_point(RULE, CENTRE_X + across, CENTRE_Y + along) == (left, bottom)


def test_the_map_turns_and_mirrors_the_room_as_its_entry_says() -> None:
    """haut faces 100 degrees and droite 190, the log's -x side: a pickup toward each still
    sits up and right on the map."""
    turned = RULE.model_copy(
        update={
            "centre_x": 0.0, "centre_y": 0.0,
            "quarters": (
                Quarter(name="haut", toward_deg=100, planned=2),
                Quarter(name="droite", toward_deg=190, planned=1),
                Quarter(name="bas", toward_deg=280, planned=4),
                Quarter(name="gauche", toward_deg=10, planned=1),
            ),
        }
    )
    up = (23 * math.cos(math.radians(100)), 23 * math.sin(math.radians(100)))
    right = (23 * math.cos(math.radians(190)), 23 * math.sin(math.radians(190)))

    assert map_point(turned, *up) == (50.0, 75.0)
    assert map_point(turned, *right) == (75.0, 50.0)


NIGHT = [
    egg(30, 1, "Emberkin", "haut"),
    egg(30, 1, "Stonewake", "bas", EggOutcome.HATCHED, EggCause.WAVE),
    egg(30, 1, None, None, EggOutcome.GROUND, end_ms=31_000),
    egg(30, 2, "Emberkin", None, applied_ms=90_000),
    egg(30, 2, "Stonewake", "gauche", EggOutcome.CARRIER_DIED, EggCause.DEATH, applied_ms=91_000),
    egg(30, 2, "Bríala", "droite", EggOutcome.AFTER_LOSS, applied_ms=92_000),
    egg(22, 1, "Emberkin", "haut"),
    egg(22, 1, "Stonewake", "droite", EggOutcome.HATCHED, EggCause.CONTACT),
    egg(22, 1, "Emberkin", "gauche", applied_ms=12_000),
    egg(22, 1, "Emberkin", "droite", also_quarters=("haut",), applied_ms=14_000),
]
"""Two pulls of one night: pull 22 is its first attempt, pull 30 its second. Emberkin has
four located pickups, two in haut: haut is theirs, the one in gauche is out of it and the one
on the line with haut is not. Stonewake's second egg is lost with them; Bríala's is still in
hand at the loss."""


def night(difficulty: int = 5, vipers: tuple[ViperFacts, ...] = ()) -> Any:
    return build_night_eggs(
        EggRows(rule=RULE, eggs=tuple(NIGHT), vipers=vipers), {22: 1, 30: 2}, difficulty
    )


def test_the_table_has_a_row_per_pull_and_series_in_attempt_order() -> None:
    rows = [(row.attempt, row.series, row.carried, row.delivered, row.lost, row.ground,
             row.out_of_habit) for row in night().rows]

    assert CAUSE_ORDER == (EggCause.CONTACT, EggCause.WAVE, EggCause.VENOM, EggCause.DEATH,
                           EggCause.UNKNOWN)
    assert rows == [
        (1, 1, 4, 3, (1, 0, 0, 0, 0), 0, 1),
        (2, 1, 2, 1, (0, 1, 0, 0, 0), 1, 0),
        (2, 2, 3, 1, (0, 0, 0, 1, 0), 0, 0),
    ]


def test_a_row_links_to_its_pull_s_map() -> None:
    page = night()

    assert [row.anchor for row in page.rows] == ["oeufs-p22", "oeufs-p30", "oeufs-p30"]
    assert [m.anchor for m in page.maps] == ["oeufs-p22", "oeufs-p30"]


def test_each_map_marks_its_located_carried_pickups_and_counts_the_rest_under_it() -> None:
    first, second = night().maps

    assert len(first.marks) == 4
    assert (second.ground, second.unplaced, second.after_loss) == (1, 1, 1)
    assert [(m.carrier, m.diamond, m.tone, m.hollow, m.cause) for m in second.marks] == [
        ("Emberkin", False, "delivered", False, None),
        ("Stonewake", False, "lost", False, EggCause.WAVE),
        ("Stonewake", True, "lost", True, EggCause.DEATH),
        ("Bríala", True, "after_loss", False, None),
    ]


def test_a_mark_is_coloured_by_its_egg_s_fate_and_never_by_its_cause() -> None:
    """Design section 7.1 asked for a hue per cause; on a map any two marks can sit side by
    side, and no six hues pass the palette validator's every-pair check. Three fates do."""
    assert night().tones == ("delivered", "lost", "after_loss")
    assert {
        (m.outcome, m.cause, m.tone) for page_map in night().maps for m in page_map.marks
    } == {
        (EggOutcome.DELIVERED, None, "delivered"),
        (EggOutcome.HATCHED, EggCause.CONTACT, "lost"),
        (EggOutcome.HATCHED, EggCause.WAVE, "lost"),
        (EggOutcome.CARRIER_DIED, EggCause.DEATH, "lost"),
        (EggOutcome.AFTER_LOSS, None, "after_loss"),
    }


def test_a_mark_out_of_its_carrier_s_habit_is_ringed_and_names_the_habit() -> None:
    marks = night().maps[0].marks

    assert [(m.quarter, m.also, m.ring, m.habit) for m in marks] == [
        ("haut", (), False, None),
        ("droite", (), False, None),
        ("gauche", (), True, "haut"),
        ("droite", ("haut",), False, None),
    ]


def test_an_egg_lost_with_its_carrier_is_hollow_in_the_colour_of_the_lost() -> None:
    lost = egg(30, 1, "Emberkin", "haut", EggOutcome.CARRIER_DIED, EggCause.VENOM)
    page = build_night_eggs(EggRows(rule=RULE, eggs=(lost,)), {30: 1}, 5)

    assert [(m.tone, m.hollow, m.cause) for m in page.maps[0].marks] == [
        ("lost", True, EggCause.VENOM)
    ]


def test_the_plan_is_compared_at_its_difficulty_alone() -> None:
    assert night(5).plan_shown is True
    assert night(4).plan_shown is False
    assert night(4).plan_difficulty == 5


def test_the_plan_lists_each_quarter_s_carriers_beside_its_pickups_a_pull() -> None:
    plan = [(row.series, row.quarter, row.planned, row.pickups) for row in night().plan]

    assert plan == [
        (1, "haut", 2, Spread(median="1", low="1", high="1", count=2)),
        (1, "droite", 1, Spread(median="1", low="0", high="2", count=2)),
        (1, "bas", 4, Spread(median="0,5", low="0", high="1", count=2)),
        (1, "gauche", 1, Spread(median="0,5", low="0", high="1", count=2)),
        (2, "haut", 2, Spread(median="0", low="0", high="0", count=1)),
        (2, "droite", 1, Spread(median="1", low="1", high="1", count=1)),
        (2, "bas", 4, Spread(median="0", low="0", high="0", count=1)),
        (2, "gauche", 1, Spread(median="1", low="1", high="1", count=1)),
    ]


def test_each_carrier_is_read_over_the_night() -> None:
    carriers = {row.carrier: row for row in night().carriers}

    assert list(carriers) == ["Bríala", "Emberkin", "Stonewake"]
    assert carriers["Emberkin"].pickups == (4, 1)
    assert carriers["Emberkin"].habit == Habit(state=HabitState.SET, quarter="haut", pickups=4)
    assert carriers["Emberkin"].in_habit == 75
    assert carriers["Stonewake"].habit.state is HabitState.FEW
    assert carriers["Stonewake"].in_habit is None
    assert carriers["Stonewake"].lost == (1, 1, 0, 1, 0)
    # Bríala's one egg, still in hand at the loss: a pickup, and no outcome.
    assert carriers["Bríala"].pickups == (0, 1)
    assert carriers["Bríala"].habit.state is HabitState.FEW
    assert carriers["Bríala"].lost == (0, 0, 0, 0, 0)


def test_the_cross_check_sets_the_hatches_read_beside_the_vipers_arrived() -> None:
    page = night(vipers=(ViperFacts(report_code=CODE, fight_id=30, arrived=2),
                         ViperFacts(report_code=CODE, fight_id=31, arrived=9)))

    assert (page.hatched, page.vipers) == (3, 2)


def test_the_cross_check_counts_no_hatch_after_stage_one() -> None:
    late = egg(30, 1, "Emberkin", "haut", EggOutcome.HATCHED, EggCause.WAVE,
               applied_ms=13_000, hatched_after_stage_one=True)
    page = build_night_eggs(EggRows(rule=RULE, eggs=(*NIGHT, late)), {22: 1, 30: 2}, 5)

    assert page.hatched == night().hatched == 3


def test_the_method_s_thresholds_come_from_the_entry() -> None:
    page = night()

    assert (page.series_gap, page.pickup_within, page.band_yards, page.hatch_match,
            page.dead_carrier, page.habit_min) == ("35", "1,5", "3", "0,12", "1,6", 4)


ONE_OF_EACH = tuple(
    egg(30, 1, "Emberkin", "haut", EggOutcome.HATCHED, cause, applied_ms=1_000 * n + k)
    for n, cause in enumerate(CAUSE_ORDER, start=1)
    for k in range(n)
)
"""One egg lost to contact, two to the wave, three to venom, four to a death and five to an
unknown cause, so that no two cause columns hold the same count."""


def test_each_cause_is_counted_in_its_own_column_by_pull_and_by_carrier() -> None:
    page = build_night_eggs(EggRows(rule=RULE, eggs=ONE_OF_EACH), {30: 1}, 5)

    assert page.rows[0].lost == (1, 2, 3, 4, 5)
    assert page.carriers[0].lost == (1, 2, 3, 4, 5)


def test_a_mark_sits_where_its_pickup_was_haut_up_and_droite_right() -> None:
    first, second = night().maps

    assert [(m.left, m.bottom) for m in first.marks] == [
        (50.0, 71.74), (71.74, 50.0), (28.26, 50.0), (71.74, 50.0)
    ]
    assert (second.marks[1].quarter, second.marks[1].left, second.marks[1].bottom) == (
        "bas", 50.0, 28.26
    )


def corners() -> list[tuple[float, float]]:
    """The drawn octagon's corners, in the map's SVG frame."""
    points = iter(float(value) for value in ROOM_OUTLINE.split())
    return list(zip(points, points, strict=True))


def test_the_x_runs_along_the_diagonals_one_arm_between_each_pair_of_quarters() -> None:
    ends = [(float(x), float(y)) for x, y in re.findall(r"L([\d.]+) ([\d.]+)", ROOM_ARMS)]

    assert sorted((x > 50, y > 50) for x, y in ends) == [
        (False, False), (False, True), (True, False), (True, True)
    ]
    assert all(abs(abs(x - 50) - abs(y - 50)) < 0.01 for x, y in ends)


def test_the_octagon_turns_a_wall_to_each_quarter() -> None:
    top = min(y for _, y in corners())
    right = max(x for x, _ in corners())

    assert sum(1 for _, y in corners() if y == top) == 2
    assert sum(1 for x, _ in corners() if x == right) == 2


def test_the_walls_facing_the_quarters_sit_43_yards_from_the_centre() -> None:
    # 43 yards up and right of the centre, on a map reaching 46: 50 + 50 * 43 / 46.
    assert min(y for _, y in corners()) == 3.26
    assert max(x for x, _ in corners()) == 96.74


# --- The boss page


def test_the_boss_page_reads_each_series_night_by_night() -> None:
    later = [e.model_copy(update={"report_code": OTHER}) for e in NIGHT if e.fight_id == 22]
    rows = EggRows(rule=RULE, eggs=(*NIGHT, *later))

    section = build_boss_eggs(rows, [CODE, OTHER])

    first, second = section.series
    assert first.series == 1
    assert first.carried == (
        Spread(median="3", low="2", high="4", count=2),
        Spread(median="4", low="4", high="4", count=1),
    )
    assert first.delivered == (67, 75)
    assert first.lost[0] == ("0,50", "1,00")
    assert first.lost[1] == ("0,50", "0,00")
    # The first night's series 1 holds four of Emberkin's pickups, three in haut or on its
    # line; the second night holds three, too few for a habit.
    assert first.in_habit == (75, None)
    # Series 2's three carries hold one still in hand at the loss: it is carried, and the
    # share delivered is read over the two whose outcome was read.
    assert second.carried == (Spread(median="3", low="3", high="3", count=1), None)
    assert second.delivered == (50, None)
    assert second.lost[3] == ("1,00", None)


def test_the_boss_page_s_carries_a_pull_are_a_median_and_its_range_never_a_mean() -> None:
    """Three pulls carrying one, one and four eggs: their median is one, their mean two."""
    eggs = tuple(
        egg(fight, 1, "Emberkin", "haut", applied_ms=1_000 * k)
        for fight, count in ((1, 1), (2, 1), (3, 4))
        for k in range(count)
    )

    section = build_boss_eggs(EggRows(rule=RULE, eggs=eggs), [CODE])

    assert section.series[0].carried == (Spread(median="1", low="1", high="4", count=3),)


def test_the_boss_page_reads_a_night_s_habit_over_both_series_together() -> None:
    """Haut is Emberkin's quarter only once both series are counted: series 1 alone holds
    three located pickups and series 2 one, too few for a habit."""
    eggs = (
        egg(1, 1, "Emberkin", "haut"),
        egg(1, 1, "Emberkin", "haut", applied_ms=11_000),
        egg(1, 1, "Emberkin", "bas", applied_ms=12_000),
        egg(1, 2, "Emberkin", "haut", applied_ms=90_000),
    )

    first, second = build_boss_eggs(EggRows(rule=RULE, eggs=eggs), [CODE]).series

    assert first.in_habit == (67,)
    assert second.in_habit == (100,)


def test_each_cause_is_counted_in_its_own_row_on_the_boss_page() -> None:
    section = build_boss_eggs(EggRows(rule=RULE, eggs=ONE_OF_EACH), [CODE])

    assert section.series[0].lost == (("1,00",), ("2,00",), ("3,00",), ("4,00",), ("5,00",))

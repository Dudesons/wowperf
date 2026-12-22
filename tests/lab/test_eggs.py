# ABOUTME: One pull's eggs judged from events built by hand: carries, series, pickups, quarters.
# ABOUTME: Then hatches, the matching, every outcome and cause, each threshold below, at, above.

from typing import Any

import pytest

from wowperf.lab.egg_rules import EggRule, Quarter
from wowperf.lab.eggs import (
    Carry,
    Pickup,
    carries,
    pickup_of,
    quarter_of,
    series_of,
    stage_one,
)
from wowperf.lab.falls import Position
from wowperf.lab.reach import PhaseWindow

SHELL, HATCH, CONTACT, WAVE, VENOM = 1307612, 1301268, 1307635, 1292403, 1297338

RULE = EggRule(
    encounter_id=3492, shell=SHELL, hatch=HATCH, contact=CONTACT, wave=WAVE, venom=VENOM,
    viper=261915, hatch_group_ms=30, hatch_min_players=2, hatch_match_ms=120,
    death_near_ms=300, dead_carrier_ms=1_600, cause_before_ms=600, cause_after_ms=60,
    hit_before_ms=350, hit_after_ms=250, pickup_within_ms=1_500, series_gap_ms=35_000,
    centre_x=0.0, centre_y=0.0, band_yards=3.0, calibrated="by hand",
    quarters=(
        Quarter(name="haut", toward_deg=45, planned=2),
        Quarter(name="gauche", toward_deg=135, planned=1),
        Quarter(name="bas", toward_deg=225, planned=4),
        Quarter(name="droite", toward_deg=315, planned=1),
    ),
    plan_difficulty=5,
)
"""A room centred on the origin whose quarters face the diagonals, so that the X's arms lie
on the axes and a distance to an arm is exact: the arm between haut and droite is +x."""

STAGE = PhaseWindow(
    phase_id=1, name="Stage One", is_intermission=False, start_ms=100_000, end_ms=300_000
)
WINDOWS = (
    STAGE,
    PhaseWindow(phase_id=2, name="Stage Two", is_intermission=False, start_ms=300_000,
                end_ms=350_000),
    PhaseWindow(phase_id=1, name="Stage One", is_intermission=False, start_ms=350_000,
                end_ms=400_000),
)
END = 400_000
"""The pull's end, report-relative."""

Event = dict[str, Any]


def debuff(ability: int, target: int, at: int, kind: str = "applydebuff") -> Event:
    return {"timestamp": at, "type": kind, "sourceID": 701, "targetID": target,
            "abilityGameID": ability, "fight": 30}


def shell(target: int, applied: int, removed: int | None) -> list[Event]:
    """A carry: the shell applied on `target`, and removed unless `removed` is None."""
    events = [debuff(SHELL, target, applied)]
    if removed is not None:
        events.append(debuff(SHELL, target, removed, "removedebuff"))
    return events


# --- Part one: the carry, the series, the pickup, the quarter


def test_stage_one_is_the_pull_s_first_window_in_the_first_phase() -> None:
    assert stage_one(WINDOWS) == STAGE
    assert stage_one(WINDOWS[1:2]) is None
    assert stage_one(()) is None


def test_an_intermission_numbered_one_is_not_stage_one() -> None:
    pause = STAGE.model_copy(update={"is_intermission": True})

    assert stage_one((pause, *WINDOWS[1:])) == WINDOWS[2]


def test_a_carry_runs_from_the_shell_s_application_to_its_removal() -> None:
    found = carries(RULE, shell(11, 110_000, 120_000), STAGE, END, END)

    assert found == (Carry(carrier_id=11, applied_ms=110_000, end_ms=120_000),)


def test_a_shell_never_removed_is_held_to_the_pull_s_end() -> None:
    found = carries(RULE, shell(11, 110_000, None), STAGE, END, END)

    assert found == (Carry(carrier_id=11, applied_ms=110_000, end_ms=END),)


def test_a_second_application_on_a_carrier_opens_no_second_carry() -> None:
    events = [*shell(11, 110_000, 120_000), debuff(SHELL, 11, 115_000)]

    assert carries(RULE, events, STAGE, END, END) == (
        Carry(carrier_id=11, applied_ms=110_000, end_ms=120_000),
    )


def test_a_refresh_or_a_stack_of_the_shell_is_no_carry() -> None:
    events = [
        *shell(11, 110_000, 120_000),
        debuff(SHELL, 12, 112_000, "refreshdebuff"),
        debuff(SHELL, 12, 113_000, "applydebuffstack"),
    ]

    assert [carry.carrier_id for carry in carries(RULE, events, STAGE, END, END)] == [11]


@pytest.mark.parametrize(
    ("applied", "counts"),
    [(99_999, False), (100_000, True), (299_999, True), (300_000, False), (360_000, False)],
    ids=["before stage one", "at its opening", "just before its close", "at its close",
         "in stage one again"],
)
def test_a_carry_counts_when_applied_inside_the_first_stage_one(
    applied: int, counts: bool
) -> None:
    found = carries(RULE, shell(11, applied, applied + 5_000), STAGE, END, END)

    assert bool(found) is counts


@pytest.mark.parametrize(
    ("cut", "counts"), [(149_999, False), (150_000, True), (150_001, True)],
    ids=["loss just before", "loss at the application", "loss just after"],
)
def test_a_carry_counts_when_applied_no_later_than_the_loss(cut: int, counts: bool) -> None:
    found = carries(RULE, shell(11, 150_000, 155_000), STAGE, END, cut)

    assert found == (
        (Carry(carrier_id=11, applied_ms=150_000, end_ms=155_000),) if counts else ()
    )


def test_a_shell_never_removed_is_held_past_the_loss_to_the_pull_s_end() -> None:
    assert carries(RULE, shell(11, 110_000, None), STAGE, END, 150_000) == (
        Carry(carrier_id=11, applied_ms=110_000, end_ms=END),
    )


def test_carries_are_listed_in_the_order_applied() -> None:
    events = [*shell(12, 130_000, 140_000), *shell(11, 110_000, 150_000)]

    assert [carry.carrier_id for carry in carries(RULE, events, STAGE, END, END)] == [11, 12]


def carry(applied: int, end: int, carrier: int = 11) -> Carry:
    return Carry(carrier_id=carrier, applied_ms=applied, end_ms=end)


@pytest.mark.parametrize(
    ("second", "series"),
    [(154_999, 1), (155_000, 1), (155_001, 2)],
    ids=["gap under 35 s", "gap of exactly 35 s", "gap over 35 s"],
)
def test_a_shell_more_than_the_gap_after_the_last_one_held_opens_a_series(
    second: int, series: int
) -> None:
    assert series_of((carry(110_000, 120_000), carry(second, second + 5_000)), 35_000) == (
        1, series,
    )


def test_the_gap_runs_from_the_latest_end_of_any_shell_before() -> None:
    """The second carry ends after the third, so the fourth's gap is read from the second's
    end: 36 s after the third's end, but 34 s after the second's."""
    counted = (
        carry(110_000, 115_000), carry(112_000, 140_000, 12), carry(113_000, 138_000, 13),
        carry(174_000, 180_000),
    )

    assert series_of(counted, 35_000) == (1, 1, 1, 1)


def test_a_shell_applied_while_another_is_held_is_in_its_series() -> None:
    assert series_of((carry(110_000, 200_000), carry(190_000, 195_000, 12)), 35_000) == (1, 1)


def test_a_third_series_opens_after_a_second_gap() -> None:
    counted = (carry(110_000, 120_000), carry(160_000, 170_000), carry(210_000, 220_000))

    assert series_of(counted, 35_000) == (1, 2, 3)


def place(actor: int, at: int, x_yards: float, y_yards: float) -> Position:
    return Position(actor_id=actor, ts=at, x=round(x_yards * 100), y=round(y_yards * 100))


@pytest.mark.parametrize(
    ("at", "found"),
    [(109_999, False), (110_000, True), (111_500, True), (111_501, False)],
    ids=["before the application", "at it", "at the window's close", "after it"],
)
def test_a_pickup_is_the_carrier_s_first_position_within_the_window(at: int, found: bool) -> None:
    pickup = pickup_of(RULE, carry(110_000, 120_000), (place(11, at, 10, 2),))

    assert pickup == (
        Pickup(ms=at, x=10.0, y=2.0, quarter="haut", also=("droite",)) if found else None
    )


def test_a_pickup_reads_the_earliest_position_of_the_carrier_alone() -> None:
    positions = (
        place(12, 110_100, -10, -10), place(11, 110_900, 10, -10), place(11, 110_400, 10, 10),
    )

    assert pickup_of(RULE, carry(110_000, 120_000), positions) == Pickup(
        ms=110_400, x=10.0, y=10.0, quarter="haut", also=()
    )


def test_a_pickup_s_position_is_read_in_yards() -> None:
    pickup = pickup_of(RULE, carry(110_000, 120_000), (Position(actor_id=11, ts=110_000,
                                                                x=-1_234, y=567),))

    assert pickup is not None
    assert (pickup.x, pickup.y) == (-12.34, 5.67)


@pytest.mark.parametrize(
    ("x", "y", "quarter"),
    [(10, 10, "haut"), (-10, 10, "gauche"), (-10, -10, "bas"), (10, -10, "droite")],
)
def test_a_pickup_falls_in_the_quarter_its_angle_faces(x: float, y: float, quarter: str) -> None:
    assert quarter_of(RULE, x, y) == (quarter, ())


@pytest.mark.parametrize(
    ("y", "also"),
    [(2.99, ("droite",)), (3.0, ()), (3.01, ())],
    ids=["inside the band", "at the band", "outside it"],
)
def test_a_pickup_within_the_band_of_an_arm_is_on_the_line_with_the_next_quarter(
    y: float, also: tuple[str, ...]
) -> None:
    assert quarter_of(RULE, 20, y) == ("haut", also)


def test_a_pickup_beside_an_arm_on_the_other_side_is_on_the_line_with_this_one() -> None:
    assert quarter_of(RULE, 20, -2.99) == ("droite", ("haut",))


@pytest.mark.parametrize(
    ("x", "also"),
    [(2.99, ("gauche", "bas", "droite")), (3.0, ("droite",))],
    ids=["inside the band of the centre", "at it"],
)
def test_a_pickup_at_the_centre_is_on_the_line_with_every_other_quarter(
    x: float, also: tuple[str, ...]
) -> None:
    """At (3, 0) the point is no longer at the centre but lies on the arm between haut and
    droite: the quarter listed first takes it, and the other is on the line."""
    assert quarter_of(RULE, x, 0) == ("haut", also)


def test_the_quarters_are_read_around_the_room_s_centre() -> None:
    moved = RULE.model_copy(update={"centre_x": -0.1, "centre_y": 1552.9})

    assert quarter_of(moved, -10.1, 1542.9) == ("bas", ())

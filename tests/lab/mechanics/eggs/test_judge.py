# ABOUTME: One pull's eggs judged from events built by hand: carries, series, pickups, quarters.
# ABOUTME: Then hatches, the matching, every outcome and cause, each threshold below, at, above.

from typing import Any

import pytest

from wowperf.lab.falls import Position
from wowperf.lab.mechanics.eggs.judge import (
    Carry,
    CauseRead,
    Egg,
    EggCause,
    EggOutcome,
    Pickup,
    carries,
    hatches,
    judge_eggs,
    pickup_of,
    quarter_of,
    series_of,
    stage_one,
)
from wowperf.lab.mechanics.eggs.rules import EggRule, Quarter
from wowperf.lab.reach import PhaseWindow

SHELL, HATCH, CONTACT, WAVE, VENOM = 1307612, 1301268, 1307635, 1292403, 1297338

RULE = EggRule(
    encounter_id=3492, difficulties=(5,),
    shell=SHELL, hatch=HATCH, contact=CONTACT, wave=WAVE, venom=VENOM,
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
    [(144_999, 1), (145_000, 1), (145_001, 2)],
    ids=["gap under 35 s", "gap of exactly 35 s", "gap over 35 s"],
)
def test_a_shell_more_than_the_gap_after_the_previous_application_opens_a_series(
    second: int, series: int
) -> None:
    assert series_of((carry(110_000, 120_000), carry(second, second + 5_000)), 35_000) == (
        1, series,
    )


def test_a_long_carry_held_across_the_gap_keeps_no_later_shell_in_its_series() -> None:
    """One shell is held long past the next pickups: those, applied 38 s after the last
    application, open the second series all the same."""
    counted = (carry(110_000, 228_000), carry(112_000, 120_000, 12), carry(150_000, 160_000, 13))

    assert series_of(counted, 35_000) == (1, 1, 2)


def test_a_shell_held_by_another_does_not_bind_the_next_to_its_series() -> None:
    assert series_of((carry(110_000, 200_000), carry(190_000, 195_000, 12)), 35_000) == (1, 2)


def test_shells_each_within_the_gap_of_the_last_stay_one_series_however_long_it_runs() -> None:
    counted = tuple(carry(at, at + 1_000, 11) for at in range(110_000, 158_000, 6_000))

    assert len(counted) == 8
    assert counted[-1].applied_ms - counted[0].applied_ms == 42_000
    assert series_of(counted, 35_000) == (1,) * 8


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


# --- Part two: the hatch, the matching, the outcome, the cause, the ground egg


def hatch(at: int, *targets: int) -> list[Event]:
    """An egg hatching: the membrane applied on each of `targets` at one instant."""
    return [debuff(HATCH, target, at) for target in targets]


def death(target: int, at: int, blow: int = 900) -> Event:
    return {"timestamp": at, "type": "death", "sourceID": -1, "targetID": target,
            "killingAbilityGameID": blow}


def hit(ability: int, target: int, at: int) -> Event:
    return {"timestamp": at, "type": "damage", "sourceID": 701, "targetID": target,
            "abilityGameID": ability, "amount": 1_000}


def judged(
    events: list[Event],
    *,
    hits: list[Event] | None = None,
    deaths: list[Event] | None = None,
    positions: tuple[Position, ...] = (),
    cut: int = END,
) -> tuple[Egg, ...]:
    return judge_eggs(RULE, events, hits or [], deaths or [], positions, WINDOWS, END, cut)


def outcomes(eggs: tuple[Egg, ...]) -> list[tuple[int | None, EggOutcome, EggCause | None,
                                                  CauseRead | None]]:
    return [(egg.carrier_id, egg.outcome, egg.cause, egg.cause_read) for egg in eggs]


def test_a_pull_whose_log_names_no_phase_has_no_eggs() -> None:
    events = shell(11, 110_000, 120_000)

    assert judge_eggs(RULE, events, [], [], (), (), END, END) == ()


def test_a_hatch_is_an_instant_two_players_take_the_membrane_at() -> None:
    assert hatches(RULE, hatch(150_000, 11, 12), STAGE) == (150_000,)


def test_one_player_taking_the_membrane_alone_opens_no_hatch() -> None:
    assert hatches(RULE, hatch(150_000, 11), STAGE) == ()


def test_one_player_taking_the_membrane_twice_at_one_instant_opens_no_hatch() -> None:
    assert hatches(RULE, hatch(150_000, 11, 11), STAGE) == ()


@pytest.mark.parametrize(
    ("later", "found"),
    [(150_029, (150_000,)), (150_030, (150_000,)), (150_031, (150_000, 150_031))],
    ids=["within the grouping", "at it", "beyond it"],
)
def test_events_within_the_grouping_of_a_hatch_s_first_are_the_same_hatch(
    later: int, found: tuple[int, ...]
) -> None:
    events = [*hatch(150_000, 11, 12), *hatch(later, 13, 14)]

    assert hatches(RULE, events, STAGE) == found


def test_a_group_s_window_runs_from_its_first_event_not_its_latest() -> None:
    events = [*hatch(150_000, 11, 12), *hatch(150_020, 13), *hatch(150_040, 14, 15)]

    assert hatches(RULE, events, STAGE) == (150_000, 150_040)


def test_a_lone_membrane_beyond_a_group_joins_nothing_and_opens_nothing() -> None:
    events = [*hatch(150_000, 11, 12), *hatch(150_050, 13), *hatch(150_070, 14, 15)]

    assert hatches(RULE, events, STAGE) == (150_000, 150_070)


def test_a_removal_of_the_membrane_is_no_hatch_and_a_refresh_or_stack_is() -> None:
    events = [
        debuff(HATCH, 11, 150_000, "removedebuff"), debuff(HATCH, 12, 150_000, "removedebuff"),
        debuff(HATCH, 11, 160_000, "refreshdebuff"), debuff(HATCH, 12, 160_000, "applydebuffstack"),
    ]

    assert hatches(RULE, events, STAGE) == (160_000,)


def test_by_default_a_hatch_outside_the_first_stage_one_is_not_read() -> None:
    events = [*hatch(99_000, 11, 12), *hatch(300_000, 11, 12), *hatch(360_000, 11, 12)]

    assert hatches(RULE, events, STAGE) == ()


def test_a_shell_removed_with_no_hatch_and_no_death_is_delivered() -> None:
    assert outcomes(judged(shell(11, 110_000, 120_000))) == [
        (11, EggOutcome.DELIVERED, None, None)
    ]


@pytest.mark.parametrize(
    ("at", "outcome"),
    [
        (119_880, EggOutcome.HATCHED), (119_879, EggOutcome.DELIVERED),
        (120_120, EggOutcome.HATCHED), (120_121, EggOutcome.DELIVERED),
    ],
    ids=["0.12 s before", "just over it before", "0.12 s after", "just over it after"],
)
def test_a_carry_takes_a_hatch_within_the_matching_window_of_its_end(
    at: int, outcome: EggOutcome
) -> None:
    eggs = judged([*shell(11, 110_000, 120_000), *hatch(at, 12, 13)])

    assert eggs[0].outcome is outcome


def test_a_carry_takes_the_nearest_free_hatch() -> None:
    events = [*shell(11, 110_000, 120_000), *hatch(119_950, 12, 13), *hatch(120_010, 12, 13)]
    eggs = judged(events)

    assert [(egg.outcome, egg.end_ms) for egg in eggs] == [
        (EggOutcome.HATCHED, 120_000), (EggOutcome.GROUND, 119_950)
    ]


def test_carries_are_matched_in_the_order_of_their_ends() -> None:
    """Both ends are near the one hatch: the carry that ended first takes it, and the other,
    with no cause's debuff, is delivered."""
    events = [
        *shell(11, 110_000, 120_100), *shell(12, 105_000, 120_050), *hatch(120_080, 13, 14),
    ]

    assert outcomes(judged(events)) == [
        (12, EggOutcome.HATCHED, EggCause.UNKNOWN, None),
        (11, EggOutcome.DELIVERED, None, None),
    ]


@pytest.mark.parametrize(
    ("died", "matched"),
    [(119_700, True), (119_699, False), (120_300, True), (120_301, False)],
    ids=["0.3 s before the end", "just over it before", "0.3 s after", "just over it after"],
)
def test_a_carrier_dead_near_the_end_takes_a_later_free_hatch(died: int, matched: bool) -> None:
    eggs = judged([*shell(11, 110_000, 120_000), *hatch(121_000, 12, 13)],
                  deaths=[death(11, died)])

    assert (eggs[0].outcome is EggOutcome.HATCHED) is matched


@pytest.mark.parametrize(
    ("at", "matched"),
    [(119_879, False), (120_121, True), (121_600, True), (121_601, False)],
    ids=["before the end", "just past the matching window", "1.6 s after", "just over it"],
)
def test_a_dead_carrier_s_hatch_is_read_up_to_the_window_after_the_end(
    at: int, matched: bool
) -> None:
    """Each hatch lies beyond the 0.12 s the first rule reads, so the dead carrier's rule
    alone can take it: after the end, up to 1.6 s after."""
    eggs = judged([*shell(11, 110_000, 120_000), *hatch(at, 12, 13)],
                  deaths=[death(11, 120_100)])

    assert (eggs[0].outcome is EggOutcome.HATCHED) is matched


def test_a_carrier_dead_near_the_end_with_no_hatch_is_carrier_died() -> None:
    eggs = judged(shell(11, 110_000, 120_000), deaths=[death(11, 120_000)])

    assert outcomes(eggs) == [(11, EggOutcome.CARRIER_DIED, EggCause.DEATH, None)]


def test_a_carrier_dead_far_from_the_end_with_no_hatch_is_delivered() -> None:
    eggs = judged(shell(11, 110_000, 120_000), deaths=[death(11, 125_000)])

    assert outcomes(eggs) == [(11, EggOutcome.DELIVERED, None, None)]


def test_another_player_s_death_is_not_the_carrier_s() -> None:
    eggs = judged(shell(11, 110_000, 120_000), deaths=[death(12, 120_000)])

    assert outcomes(eggs) == [(11, EggOutcome.DELIVERED, None, None)]


def test_two_eggs_broken_together_share_one_hatch_when_a_cause_landed_on_each() -> None:
    events = [
        *shell(11, 110_000, 120_000), *shell(12, 111_000, 120_010), *hatch(120_050, 13, 14),
        debuff(WAVE, 11, 119_990), debuff(WAVE, 12, 120_000),
    ]

    assert outcomes(judged(events)) == [
        (11, EggOutcome.HATCHED, EggCause.WAVE, CauseRead.DEBUFF),
        (12, EggOutcome.HATCHED, EggCause.WAVE, CauseRead.DEBUFF),
    ]


def test_without_a_cause_s_debuff_a_hatch_already_taken_is_not_shared() -> None:
    events = [
        *shell(11, 110_000, 120_000), *shell(12, 111_000, 120_010), *hatch(120_050, 13, 14),
        debuff(WAVE, 11, 119_990),
    ]

    assert outcomes(judged(events)) == [
        (11, EggOutcome.HATCHED, EggCause.WAVE, CauseRead.DEBUFF),
        (12, EggOutcome.DELIVERED, None, None),
    ]


def test_a_hatch_no_carry_took_is_an_egg_on_the_ground_in_the_series_of_its_time() -> None:
    events = [
        *shell(11, 110_000, 120_000), *shell(11, 170_000, 175_000), *hatch(140_000, 12, 13),
        *hatch(180_000, 12, 13), *hatch(105_000, 12, 13),
    ]
    ground = [(egg.series, egg.end_ms) for egg in judged(events) if egg.carrier_id is None]

    assert ground == [(1, 105_000), (1, 140_000), (2, 180_000)]


def test_a_ground_egg_has_no_carrier_no_pickup_and_no_cause() -> None:
    (egg,) = judged(hatch(140_000, 12, 13))

    assert egg == Egg(
        series=1, carrier_id=None, applied_ms=None, pickup=None, end_ms=140_000,
        outcome=EggOutcome.GROUND, cause=None, cause_read=None,
    )


@pytest.mark.parametrize(
    ("cut", "ground"), [(139_999, 0), (140_000, 1)],
    ids=["loss just before the hatch", "loss at it"],
)
def test_an_egg_on_the_ground_counts_up_to_the_loss(cut: int, ground: int) -> None:
    assert len(judged(hatch(140_000, 12, 13), cut=cut)) == ground


@pytest.mark.parametrize(
    ("cut", "outcome"),
    [(119_999, EggOutcome.AFTER_LOSS), (120_000, EggOutcome.HATCHED)],
    ids=["ended after the loss", "ended at it"],
)
def test_a_carry_ending_after_the_loss_is_judged_no_further(
    cut: int, outcome: EggOutcome
) -> None:
    eggs = judged([*shell(11, 110_000, 120_000), *hatch(120_000, 12, 13)], cut=cut)

    assert eggs[0].outcome is outcome
    assert [egg.outcome for egg in eggs[1:]] == []


def test_a_carry_after_the_loss_takes_no_hatch_and_has_no_cause() -> None:
    events = [*shell(11, 110_000, 120_000), *hatch(119_000, 12, 13), debuff(CONTACT, 11, 119_900)]

    assert outcomes(judged(events, cut=119_500)) == [
        (11, EggOutcome.AFTER_LOSS, None, None), (None, EggOutcome.GROUND, None, None)
    ]


def test_a_shell_never_removed_on_a_lost_pull_is_after_the_loss() -> None:
    assert outcomes(judged(shell(11, 110_000, None), cut=200_000)) == [
        (11, EggOutcome.AFTER_LOSS, None, None)
    ]


def test_a_shell_never_removed_on_a_pull_that_was_not_lost_is_judged_at_its_end() -> None:
    assert outcomes(judged(shell(11, 110_000, None))) == [(11, EggOutcome.DELIVERED, None, None)]


def lost(*extra: Event, deaths: list[Event] | None = None,
         hits: list[Event] | None = None) -> tuple[EggCause | None, CauseRead | None]:
    """The cause of one egg hatched at its carry's end, 120 000, with `extra` events."""
    eggs = judged([*shell(11, 110_000, 120_000), *hatch(120_000, 12, 13), *extra],
                  deaths=deaths, hits=hits)
    return eggs[0].cause, eggs[0].cause_read


@pytest.mark.parametrize(
    ("ability", "cause"),
    [(CONTACT, EggCause.CONTACT), (WAVE, EggCause.WAVE), (VENOM, EggCause.VENOM)],
)
def test_a_cause_s_debuff_on_the_carrier_names_the_cause(ability: int, cause: EggCause) -> None:
    assert lost(debuff(ability, 11, 119_800)) == (cause, CauseRead.DEBUFF)


PRECEDENCE = [
    (WAVE, VENOM, EggCause.WAVE),
    (CONTACT, WAVE, EggCause.CONTACT),
    (CONTACT, VENOM, EggCause.CONTACT),
]
PRECEDENCE_IDS = ["wave before venom", "contact before wave", "contact before venom"]


@pytest.mark.parametrize(("higher", "lower", "cause"), PRECEDENCE, ids=PRECEDENCE_IDS)
def test_a_cause_s_debuff_outranks_a_lower_one_landing_later_and_nearer_the_end(
    higher: int, lower: int, cause: EggCause
) -> None:
    """The higher cause lands 0.5 s before the end, the lower one 0.05 s after it: the order
    of the causes names the egg's, not which landed last or nearest the end."""
    assert lost(debuff(higher, 11, 119_500), debuff(lower, 11, 120_050)) == (
        cause, CauseRead.DEBUFF
    )


@pytest.mark.parametrize(
    ("at", "read"),
    [(119_399, False), (119_400, True), (120_060, True), (120_061, False)],
    ids=["over 0.6 s before", "0.6 s before", "0.06 s after", "over 0.06 s after"],
)
def test_a_cause_s_debuff_is_read_from_before_to_just_after_the_end(at: int, read: bool) -> None:
    assert lost(debuff(CONTACT, 11, at)) == (
        (EggCause.CONTACT, CauseRead.DEBUFF) if read else (EggCause.UNKNOWN, None)
    )


def test_a_cause_s_removal_or_its_landing_on_another_player_names_no_cause() -> None:
    assert lost(debuff(CONTACT, 11, 119_800, "removedebuff"), debuff(CONTACT, 12, 119_800)) == (
        EggCause.UNKNOWN, None
    )


def test_a_refreshed_cause_s_debuff_names_the_cause() -> None:
    assert lost(debuff(VENOM, 11, 119_800, "refreshdebuff")) == (EggCause.VENOM, CauseRead.DEBUFF)


@pytest.mark.parametrize(
    ("blow", "cause"),
    [(CONTACT, EggCause.CONTACT), (WAVE, EggCause.WAVE), (VENOM, EggCause.VENOM)],
)
def test_failing_a_debuff_the_carrier_s_killing_blow_names_the_cause(
    blow: int, cause: EggCause
) -> None:
    assert lost(deaths=[death(11, 120_100, blow)]) == (cause, CauseRead.KILLING_BLOW)


def test_a_debuff_comes_before_the_killing_blow() -> None:
    assert lost(debuff(VENOM, 11, 119_800), deaths=[death(11, 120_100, WAVE)]) == (
        EggCause.VENOM, CauseRead.DEBUFF
    )


@pytest.mark.parametrize(
    ("ability", "cause"),
    [(CONTACT, EggCause.CONTACT), (WAVE, EggCause.WAVE), (VENOM, EggCause.VENOM)],
)
def test_failing_both_a_hit_of_a_cause_names_it(ability: int, cause: EggCause) -> None:
    assert lost(hits=[hit(ability, 11, 119_900)]) == (cause, CauseRead.HIT)


@pytest.mark.parametrize(("higher", "lower", "cause"), PRECEDENCE, ids=PRECEDENCE_IDS)
def test_a_cause_s_hit_outranks_a_lower_one_landing_later_and_nearer_the_end(
    higher: int, lower: int, cause: EggCause
) -> None:
    """The higher cause strikes 0.3 s before the end, the lower one 0.2 s after it."""
    assert lost(hits=[hit(higher, 11, 119_700), hit(lower, 11, 120_200)]) == (
        cause, CauseRead.HIT
    )


@pytest.mark.parametrize(
    ("at", "read"),
    [(119_649, False), (119_650, True), (120_250, True), (120_251, False)],
    ids=["over 0.35 s before", "0.35 s before", "0.25 s after", "over 0.25 s after"],
)
def test_a_hit_is_read_from_before_to_after_the_end(at: int, read: bool) -> None:
    assert lost(hits=[hit(WAVE, 11, at)]) == (
        (EggCause.WAVE, CauseRead.HIT) if read else (EggCause.UNKNOWN, None)
    )


def test_a_killing_blow_comes_before_a_hit_landing_later_and_nearer_the_end() -> None:
    """The killing blow lands 0.2 s before the end, a hit of another cause 0.2 s after it."""
    assert lost(deaths=[death(11, 119_800, CONTACT)], hits=[hit(WAVE, 11, 120_200)]) == (
        EggCause.CONTACT, CauseRead.KILLING_BLOW
    )


def test_a_killing_blow_of_another_ability_falls_through_to_the_hits_then_the_death() -> None:
    assert lost(deaths=[death(11, 120_100)], hits=[hit(VENOM, 11, 119_900)]) == (
        EggCause.VENOM, CauseRead.HIT
    )
    assert lost(deaths=[death(11, 120_100)]) == (EggCause.DEATH, None)


def test_a_killing_blow_far_from_the_end_is_not_read() -> None:
    assert lost(deaths=[death(11, 120_301, CONTACT)]) == (EggCause.UNKNOWN, None)


def test_a_dead_carrier_s_egg_reads_the_same_chain() -> None:
    eggs = judged([*shell(11, 110_000, 120_000), debuff(VENOM, 11, 119_900)],
                  deaths=[death(11, 120_000)])

    assert outcomes(eggs) == [(11, EggOutcome.CARRIER_DIED, EggCause.VENOM, CauseRead.DEBUFF)]


def test_an_egg_keeps_its_series_its_application_and_its_pickup() -> None:
    eggs = judged(
        [*shell(11, 110_000, 120_000), *shell(12, 160_000, 170_000)],
        positions=(place(11, 110_200, -10, 10),),
    )

    assert [(egg.series, egg.carrier_id, egg.applied_ms, egg.pickup) for egg in eggs] == [
        (1, 11, 110_000, Pickup(ms=110_200, x=-10.0, y=10.0, quarter="gauche", also=())),
        (2, 12, 160_000, None),
    ]


# --- Part two: the order of the matching, the loss, and the bounds of each rule


def ends(eggs: tuple[Egg, ...]) -> list[tuple[EggOutcome, int]]:
    return [(egg.outcome, egg.end_ms) for egg in eggs]


def ground_series(eggs: tuple[Egg, ...]) -> list[tuple[int, int]]:
    return [(egg.series, egg.end_ms) for egg in eggs if egg.carrier_id is None]


def test_the_carry_that_ends_first_takes_the_hatch_though_it_was_applied_later() -> None:
    events = [
        *shell(11, 105_000, 120_100), *shell(12, 110_000, 120_050), *hatch(120_080, 13, 14),
    ]

    assert outcomes(judged(events)) == [
        (11, EggOutcome.DELIVERED, None, None),
        (12, EggOutcome.HATCHED, EggCause.UNKNOWN, None),
    ]


def test_a_dead_carrier_takes_a_hatch_near_the_end_before_a_later_one() -> None:
    events = [*shell(11, 110_000, 120_000), *hatch(119_950, 12, 13), *hatch(120_500, 12, 13)]

    assert ends(judged(events, deaths=[death(11, 120_000)])) == [
        (EggOutcome.HATCHED, 120_000), (EggOutcome.GROUND, 120_500)
    ]


def test_a_dead_carrier_takes_a_later_free_hatch_before_sharing_a_taken_one() -> None:
    events = [
        *shell(11, 110_000, 120_000), *shell(12, 111_000, 120_060), *hatch(120_050, 13, 14),
        *hatch(120_600, 13, 14), debuff(WAVE, 12, 120_000),
    ]

    assert [egg.outcome for egg in judged(events, deaths=[death(12, 120_060)])] == [
        EggOutcome.HATCHED, EggOutcome.HATCHED
    ]


def test_a_dead_carrier_takes_no_later_hatch_another_carry_holds() -> None:
    events = [*shell(11, 110_000, 120_000), *shell(12, 111_000, 120_050), *hatch(120_100, 13, 14)]

    assert outcomes(judged(events, deaths=[death(12, 120_050)])) == [
        (11, EggOutcome.HATCHED, EggCause.UNKNOWN, None),
        (12, EggOutcome.CARRIER_DIED, EggCause.DEATH, None),
    ]


def test_a_cause_s_hit_without_its_debuff_shares_no_hatch() -> None:
    events = [
        *shell(11, 110_000, 120_000), *shell(12, 111_000, 120_010), *hatch(120_050, 13, 14),
        debuff(WAVE, 11, 119_990),
    ]

    assert outcomes(judged(events, hits=[hit(WAVE, 12, 120_000)])) == [
        (11, EggOutcome.HATCHED, EggCause.WAVE, CauseRead.DEBUFF),
        (12, EggOutcome.DELIVERED, None, None),
    ]


def test_of_two_hatches_as_near_the_carry_takes_the_earlier() -> None:
    events = [*shell(11, 110_000, 120_000), *hatch(119_950, 12, 13), *hatch(120_050, 12, 13)]

    assert ends(judged(events)) == [
        (EggOutcome.HATCHED, 120_000), (EggOutcome.GROUND, 120_050)
    ]


def test_a_hatch_beside_a_carry_ending_after_the_loss_is_an_egg_on_the_ground() -> None:
    events = [*shell(11, 110_000, 120_000), *hatch(119_900, 12, 13)]

    assert outcomes(judged(events, cut=119_950)) == [
        (11, EggOutcome.AFTER_LOSS, None, None), (None, EggOutcome.GROUND, None, None)
    ]


def test_an_egg_after_the_loss_keeps_its_pickup() -> None:
    (egg,) = judged(
        shell(11, 110_000, None), cut=200_000, positions=(place(11, 110_200, -10, 10),)
    )

    assert (egg.outcome, egg.pickup) == (
        EggOutcome.AFTER_LOSS, Pickup(ms=110_200, x=-10.0, y=10.0, quarter="gauche", also=())
    )


def test_a_shell_applied_after_the_loss_is_no_egg() -> None:
    events = [*shell(11, 110_000, 120_000), *shell(12, 130_000, 140_000)]

    assert outcomes(judged(events, cut=125_000)) == [(11, EggOutcome.DELIVERED, None, None)]


def test_a_cause_s_hit_on_another_player_names_no_cause() -> None:
    assert lost(hits=[hit(WAVE, 12, 119_900)]) == (EggCause.UNKNOWN, None)


def test_a_hatch_at_stage_one_s_first_moment_is_read() -> None:
    assert [egg.end_ms for egg in judged(hatch(100_000, 12, 13))] == [100_000]


def test_a_hatch_more_than_the_fewest_players_take_is_still_a_hatch() -> None:
    assert [egg.end_ms for egg in judged(hatch(150_000, 11, 12, 13))] == [150_000]


def test_a_ground_egg_hatching_as_a_shell_is_applied_is_in_that_shell_s_series() -> None:
    events = [
        *shell(11, 110_000, 120_000), *shell(11, 170_000, 175_000), *hatch(170_000, 12, 13),
    ]

    assert ground_series(judged(events)) == [(2, 170_000)]


def test_a_ground_egg_hatching_while_a_shell_is_held_is_in_that_shell_s_series() -> None:
    events = [
        *shell(11, 110_000, 120_000), *shell(12, 170_000, 175_000), *hatch(172_000, 13, 14),
    ]

    assert ground_series(judged(events)) == [(2, 172_000)]


# --- Carries that outlive Stage One: the hatch is matched past its end, never left there


def test_a_carry_ending_after_stage_one_takes_the_hatch_at_its_end() -> None:
    eggs = judged([*shell(11, 290_000, 310_000), *hatch(310_100, 12, 13)])

    assert ends(eggs) == [(EggOutcome.HATCHED, 310_000)]
    assert eggs[0].hatched_after_stage_one


def test_a_carry_ending_after_stage_one_with_no_hatch_near_its_end_is_delivered() -> None:
    eggs = judged([*shell(11, 290_000, 310_000), *hatch(310_121, 12, 13)])

    assert ends(eggs) == [(EggOutcome.DELIVERED, 310_000)]
    assert not eggs[0].hatched_after_stage_one


@pytest.mark.parametrize("at", [300_000, 305_000], ids=["at stage one's close", "after it"])
def test_a_hatch_after_stage_one_that_no_carry_takes_is_no_egg_on_the_ground(at: int) -> None:
    eggs = judged([*shell(11, 290_000, 310_000), *hatch(at, 12, 13)])

    assert ends(eggs) == [(EggOutcome.DELIVERED, 310_000)]


def test_a_dead_carrier_s_hatch_is_read_past_stage_one_s_end() -> None:
    """The carrier dies 0.1 s before Stage One closes, and the egg hatches 1.6 s after."""
    eggs = judged([*shell(11, 280_000, 299_900), *hatch(301_500, 12, 13)],
                  deaths=[death(11, 299_900)])

    assert ends(eggs) == [(EggOutcome.HATCHED, 299_900)]
    assert eggs[0].hatched_after_stage_one


def test_a_carry_ending_at_the_loss_past_stage_one_still_takes_its_hatch() -> None:
    """The carrier is the death the pull is lost at, and the shell falls with them."""
    eggs = judged([*shell(11, 290_000, 310_000), *hatch(311_000, 12, 13)],
                  deaths=[death(11, 310_000)], cut=310_000)

    assert ends(eggs) == [(EggOutcome.HATCHED, 310_000)]
    assert eggs[0].hatched_after_stage_one


@pytest.mark.parametrize(
    ("at", "after"), [(299_999, False), (300_000, True)],
    ids=["just before stage one's close", "at it"],
)
def test_an_egg_says_whether_its_hatch_came_after_stage_one(at: int, after: bool) -> None:
    eggs = judged([*shell(11, 290_000, 299_950), *hatch(at, 12, 13)])

    assert [(egg.outcome, egg.hatched_after_stage_one) for egg in eggs] == [
        (EggOutcome.HATCHED, after)
    ]

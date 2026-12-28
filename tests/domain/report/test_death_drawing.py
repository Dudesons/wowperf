# ABOUTME: What a death card's curve and chips are drawn from: the shaded end, the icons over the
# ABOUTME: heavy hits, the bars of what covered, the points one can hover, and the chips by state.

import pytest

from tests.domain.report.test_build_frame import FETCHED, NO_CONSUMABLES, NO_DEFENSIVES
from tests.domain.report.test_death_events import COVERED, a_card, heal, press
from tests.domain.report.test_death_judgement import (
    ACID,
    BITE,
    DIES_AT,
    ROAR,
    VENOM,
    a_run_of,
    died,
    hit,
    reading,
)
from tests.domain.report.test_night_build import a_night
from wowperf.domain.analysis.recap import (
    COOLDOWN,
    DEAD,
    FADED,
    HELD,
    PRESSED,
    READY,
    UNJUDGED,
    UNSEEN,
    AbilityState,
)
from wowperf.domain.auras import Aura, AuraBand, PlayerAuras
from wowperf.domain.events import DamageTakenEvent
from wowperf.domain.report.deaths import _group, build_deaths
from wowperf.domain.report.health_curve import (
    COVER_LEGEND,
    MARK_LEGEND,
    MARK_LIFT,
    MARK_SIZE,
    MOMENT_LEGEND,
    MOMENT_WIDTH,
    PLOT_BOTTOM,
    PLOT_TOP,
    PLOT_X0,
    PLOT_X1,
    curve_x,
)
from wowperf.domain.report.model import AvailabilityGroup, CurveMark, HealthCurve
from wowperf.domain.report.night_build import build_night_report
from wowperf.domain.season import Roles


def curve_of(*hits: DamageTakenEvent) -> HealthCurve:
    curve = a_card(hits=hits).health_curve
    assert curve is not None
    return curve


def top_of(percent: float) -> float:
    """Where an unlifted icon's top edge sits over a life of that many percent."""
    return round(PLOT_BOTTOM - (PLOT_BOTTOM - PLOT_TOP) * percent / 100 - MARK_SIZE - 2, 1)


# The shaded zone of the last of the life.


def test_the_zone_runs_from_where_the_speed_starts_to_the_death() -> None:
    zone = curve_of(hit(55_000, 10_000), hit(58_800, 40_000), hit(DIES_AT, 30_000)).zone

    assert zone is not None
    assert zone.x == curve_x(58_800, died())
    assert round(zone.x + zone.width, 1) == PLOT_X1
    assert zone.legend == "The shaded band is the last of the life: 2 hits in 1.2 s."


def test_a_zone_that_starts_before_the_card_is_cut_at_its_left_edge() -> None:
    zone = curve_of(hit(45_000, 50_000), hit(55_000, 1_000), hit(DIES_AT, 30_000)).zone

    assert zone is not None
    assert (zone.x, zone.width) == (PLOT_X0, round(PLOT_X1 - PLOT_X0, 1))


def test_a_death_with_no_speed_has_no_zone() -> None:
    assert curve_of(hit(55_000, 10_000), hit(DIES_AT, 90_000)).zone is None


def test_a_life_that_went_in_no_time_the_card_can_write_has_no_zone() -> None:
    # Two hits forty milliseconds before the death: a band of two units would be
    # named by the legend and seen by nobody.
    card = a_card(hits=(hit(55_000, 1_000), hit(59_960, 40_000), hit(59_960, 40_000)))

    assert card.speed == "2 hits at the same instant"
    assert card.health_curve is not None
    assert card.health_curve.zone is None


# The icons over the hits that took a fair share of a life.


def test_a_hit_that_took_a_fair_share_of_a_life_is_marked_above_the_life_it_found() -> None:
    curve = curve_of(hit(52_000, 7_999, BITE), hit(54_000, 8_000, ACID), hit(56_000, 20_000, ROAR))

    assert curve.marks == (
        CurveMark(x=round(curve_x(54_000, died()) - MARK_SIZE / 2, 1), y=top_of(92),
                  ability_id=ACID),
        CurveMark(x=round(curve_x(56_000, died()) - MARK_SIZE / 2, 1), y=top_of(84),
                  ability_id=ROAR),
    )
    assert curve.mark_size == MARK_SIZE
    assert curve.mark_legend == MARK_LEGEND == (
        "An icon marks a hit that took 8% of a life or more."
    )


def test_the_icon_of_a_killing_blow_with_overkill_sits_over_the_life_that_was_left() -> None:
    # The arithmetic holds the life at 90% there; the blow says 40% was left.
    stated = curve_of(hit(52_000, 10_000, ACID), hit(DIES_AT, 40_000, overkill=5_000))
    unstated = curve_of(hit(52_000, 10_000, ACID), hit(DIES_AT, 40_000))

    assert [mark.y for mark in stated.marks] == [top_of(100), top_of(40)]
    assert [mark.y for mark in unstated.marks] == [top_of(100), top_of(90)]


def test_what_a_shield_took_of_a_hit_does_not_earn_it_an_icon() -> None:
    curve = curve_of(hit(54_000, 5_000, absorbed=50_000))

    assert (curve.marks, curve.mark_legend) == ((), "")


def test_a_hit_the_log_names_no_ability_for_has_no_icon_to_draw() -> None:
    assert curve_of(hit(54_000, 20_000, 0)).marks == ()


def test_a_hit_before_the_first_known_life_has_no_height_to_sit_at() -> None:
    card = a_card(hits=(hit(52_000, 20_000), hit(57_000, 20_000)), readings=(reading(55_000),))

    assert card.health_curve is not None
    assert [mark.x for mark in card.health_curve.marks] == [
        round(curve_x(57_000, died()) - MARK_SIZE / 2, 1)
    ]


def test_the_later_of_two_icons_too_near_is_lifted_and_never_more_than_three_times() -> None:
    curve = curve_of(*(hit(55_000 + 100 * at, 10_000) for at in range(6)), hit(58_000, 10_000))

    lifts = [
        round((top_of(100 - 10 * at) - mark.y) / MARK_LIFT) for at, mark in enumerate(curve.marks)
    ]
    assert lifts == [0, 1, 2, 3, 3, 3, 0]


def test_two_icons_a_whole_icon_apart_are_both_left_down() -> None:
    apart_ms = int(MARK_SIZE / (PLOT_X1 - PLOT_X0) * 10_000) + 5
    curve = curve_of(hit(55_000, 10_000, ROAR), hit(55_000 + apart_ms, 10_000, ACID))

    assert [mark.y for mark in curve.marks] == [top_of(100), top_of(90)]


# The bars of the windows a press covered.


def test_a_press_leaves_a_bar_over_its_window_under_the_plot() -> None:
    card = a_card(hits=(hit(55_000, 10_000),), casts=(press(57_000),), auras=(COVERED,))

    curve = card.health_curve
    assert curve is not None
    (bar,) = curve.covers
    row = next(row for row in card.timeline if row.kind == "cast")
    assert (bar.x, bar.width, bar.hover) == (row.cover_x, row.cover_width, "Icebound Fortitude")
    assert PLOT_BOTTOM < curve.cover_y < curve.cover_y + curve.cover_height < curve.tick_label_y
    assert curve.cover_legend == COVER_LEGEND


def test_two_presses_of_one_window_are_one_bar_and_no_press_is_none() -> None:
    twice = a_card(casts=(press(57_000), press(57_500)), auras=(COVERED,)).health_curve
    none = curve_of(hit(55_000, 10_000))

    assert twice is not None
    assert len(twice.covers) == 1
    assert (none.covers, none.cover_legend) == ((), "")


def test_two_windows_are_two_bars() -> None:
    other = PlayerAuras(actor_id=1, on_self=(
        *COVERED.on_self,
        Aura(ability_id=2, name="Vampiric Blood", total_uptime_ms=1_000, uses=1,
             bands=(AuraBand(start_ms=52_000, end_ms=53_000),)),
    ))
    second = press(52_000, "Vampiric Blood").model_copy(update={"ability_id": 2})
    curve = a_card(casts=(second, press(57_000)), auras=(other,)).health_curve

    assert curve is not None
    assert [bar.hover for bar in curve.covers] == ["Vampiric Blood", "Icebound Fortitude"]


# The points one can hover and click.


def test_every_listed_row_belongs_to_one_point_at_its_moment() -> None:
    card = a_card(
        heal(53_000, 1_000), heal(54_000, 1_000), heal(55_000, 0),
        hits=(hit(52_000, 60_000), hit(DIES_AT, 40_000)),
    )

    curve = card.health_curve
    assert curve is not None
    assert [moment.label for moment in curve.moments] == [
        "8.0 s before the death", "6.0 s before the death", "0.0 s before the death",
    ]
    assert [row for moment in curve.moments for row in moment.rows] == list(card.timeline)
    assert [moment.x + curve.moment_width / 2 for moment in curve.moments] == [
        pytest.approx(curve_x(at_ms, died()), abs=0.06) for at_ms in (52_000, 54_000, DIES_AT)
    ]
    assert curve.moment_width == MOMENT_WIDTH
    assert curve.moment_legend == MOMENT_LEGEND


def test_rows_of_one_instant_share_a_point_in_row_order() -> None:
    curve = curve_of(hit(55_010, 5_000, VENOM), hit(55_010, 6_000, ACID), hit(55_020, 7_000, BITE))

    (moment,) = curve.moments
    assert [row.ability_id for row in moment.rows] == [VENOM, ACID, BITE]


def test_two_points_never_cover_each_other_whole() -> None:
    # A hundredth of a second apart and written a tenth apart: placed at their
    # own milliseconds the first would be out of the pointer's reach.
    curve = curve_of(hit(55_845, 5_000), hit(55_855, 5_000))

    first, second = curve.moments
    assert second.x - first.x == pytest.approx((PLOT_X1 - PLOT_X0) / 100, abs=0.11)


def test_a_card_with_no_curve_has_no_point() -> None:
    assert a_card(hits=(hit(55_000, 1_000),), readings=()).health_curve is None


# The chips of the defensives, by state.

SOMEONE = 2


def a_group(*states: AbilityState, setting: str = "run") -> AvailabilityGroup:
    return _group("Defensives", states, {SOMEONE: "Emberkin"}, "", {}, setting=setting)


def a_state(state: str, seconds: float | None = None, name: str = "Barkskin") -> AbilityState:
    return AbilityState(name=name, state=state, seconds=seconds)


EACH_STATE = (
    a_state(DEAD), a_state(COOLDOWN, 37.0), a_state(PRESSED, 4.2), a_state(UNJUDGED),
    a_state(FADED, 6.0), a_state(UNSEEN), a_state(HELD, 3.0), a_state(READY),
)


def test_the_chips_come_by_state_what_could_still_be_pressed_first() -> None:
    lines = a_group(*EACH_STATE).lines

    assert [(line.state, line.label, [row.detail for row in line.rows]) for line in lines] == [
        ("ready", "Ready", [""]),
        ("unseen", "Not seen this run", [""]),
        ("held", "Pressed, still up", ["3.0 s before death"]),
        ("faded", "Pressed, over by then", ["6.0 s before death"]),
        ("pressed", "Pressed", ["4.2 s before death"]),
        ("cooldown", "On cooldown", ["at most 37 s left"]),
        ("dead", "Its holder was dead", [""]),
        ("unjudged", "Not judged", ["its base cooldown reaches before the run's first second"]),
    ]


def test_a_fight_s_chips_say_fight() -> None:
    lines = a_group(a_state(UNSEEN), a_state(UNJUDGED), setting="fight").lines

    assert lines[0].label == "Not seen this fight"
    assert lines[1].rows[0].detail == "its base cooldown reaches before the fight's first second"


def test_the_tools_of_one_state_share_its_line_in_the_group_s_own_order() -> None:
    owned = AbilityState(name="Ironbark", state=READY, owner_id=SOMEONE, seconds=3.0)
    (line,) = a_group(a_state(READY), owned).lines

    assert [(row.ability, row.owner, row.detail) for row in line.rows] == [
        ("Barkskin", "", ""), ("Ironbark", "Emberkin", "for at least 3.0 s"),
    ]


def test_the_rows_of_a_group_keep_their_whole_sentences() -> None:
    assert [row.detail for row in a_group(*EACH_STATE).rows] == [
        "its holder was dead", "at most 37 s left", "4.2 s before death",
        "not judged, its base cooldown reaches before the run's first second",
        "6.0 s before death, over by then", "not seen this run", "3.0 s before death, still up",
        "ready",
    ]


def test_an_empty_group_has_no_line() -> None:
    assert a_group().lines == ()


def test_a_group_says_which_heading_it_opens_on_the_card() -> None:
    own, consumables, externals = a_card().availability

    assert (own.heading, consumables.heading, externals.heading) == (
        "Their defensives", "", "What the others could give",
    )


# What the table of hits says over how long it counts, and which card is trimmed.


def test_the_table_of_hits_says_over_how_long_it_counts() -> None:
    hits = (hit(57_000, 30_000), hit(59_000, 40_000, ACID))
    alone = build_deaths(a_run_of(*hits), NO_DEFENSIVES, NO_CONSUMABLES)[0].what_hit
    again = build_deaths(
        a_run_of(*hits, deaths=(died(55_000), died())), NO_DEFENSIVES, NO_CONSUMABLES
    )[1].what_hit

    assert alone is not None and again is not None
    assert alone.taken_heading == "Life taken in 10 s"
    assert again.taken_heading == "Life taken since the previous death"


@pytest.mark.parametrize("trimmed", [False, True])
def test_a_card_says_whether_it_is_trimmed(trimmed: bool) -> None:
    assert a_card(trimmed=trimmed).is_trimmed is trimmed


@pytest.mark.parametrize(
    ("deep", "death_cards", "full"),
    [(frozenset(), True, False), (frozenset({11}), True, True), (frozenset(), False, False),
     (frozenset({99}), True, False)],
)
def test_a_night_says_whether_it_draws_a_full_card(
    deep: frozenset[int], death_cards: bool, full: bool
) -> None:
    report = build_night_report(
        a_night(bosses=(2, 1)), {}, FETCHED, NO_DEFENSIVES, NO_CONSUMABLES, Roles(),
        deep_fights=deep, death_cards=death_cards, findings_by_boss={},
    )

    assert report.draws_full_cards is full

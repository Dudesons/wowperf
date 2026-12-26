# ABOUTME: Behaviour tests for the death card's health curve: time on the x axis, a step between
# ABOUTME: events, and the log's own readings drawn apart from the arithmetic that joins them.

from tests.domain.analysis.test_recap_timeline import a_death, a_sample
from wowperf.domain.analysis.recap import HIT, RecapEvent
from wowperf.domain.report.health_curve import (
    DEATH_TICK,
    LINE_LEGEND,
    PLOT_BOTTOM,
    PLOT_TOP,
    PLOT_X0,
    PLOT_X1,
    READING_LEGEND,
    UNANCHORED_LINE_LEGEND,
    build_health_curve,
)
from wowperf.domain.report.model import CurvePoint, HealthCurve


def an_event(at_ms: int, percent: int | None, kind: str = HIT) -> RecapEvent:
    return RecapEvent(
        kind=kind, timestamp_ms=at_ms, ability_name="Snowdrift", health_percent=percent
    )


def test_the_curve_places_x_by_time_and_not_by_row_index() -> None:
    # One second into the ten-second window and one second before its end. Spaced
    # by index the two would sit at the axis's extremes; spaced by time they sit a
    # tenth in from each.
    curve = build_health_curve((an_event(51_000, 90), an_event(59_000, 10)), (), a_death())
    assert curve is not None
    span = PLOT_X1 - PLOT_X0
    assert [point.x for point in curve.points][:2] == [
        round(PLOT_X0 + span * 0.1, 1),
        round(PLOT_X0 + span * 0.9, 1),
    ]


def test_there_is_no_curve_when_no_event_carries_health() -> None:
    assert build_health_curve((an_event(51_000, None),), (), a_death()) is None


def test_a_reading_is_drawn_at_the_value_the_log_stated() -> None:
    # The line says 10% because a hit landed; the reading says 40% because that is
    # what the log carried. The dot must follow the log, not the arithmetic.
    curve = build_health_curve(
        (an_event(55_000, 10),), (a_sample(55_000, 40_000, maximum=100_000),), a_death()
    )
    assert curve is not None
    reading = curve.readings[0]
    assert (reading.x, reading.y, reading.percent) == (x_at(0.5), y_at(40), 40)
    # The line is at 10% that moment, so the dot sits off it. That gap is the drift
    # the card exists to show, and it has to come from the figures disagreeing
    # rather than from a dot placed at the wrong moment.
    assert curve.points[0] == CurvePoint(x=x_at(0.5), y=y_at(10))


def x_at(fraction: float) -> float:
    """Where a moment that far through the run-up sits, as the test's own arithmetic."""
    return round(PLOT_X0 + (PLOT_X1 - PLOT_X0) * fraction, 1)


def y_at(percent: int) -> float:
    return round(PLOT_BOTTOM - (PLOT_BOTTOM - PLOT_TOP) * percent / 100, 1)


def corners(curve: HealthCurve) -> list[tuple[float, float]]:
    return [(point.x, point.y) for point in curve.points]


def test_the_line_holds_its_value_until_the_next_event() -> None:
    # Level to the second event's moment, and only there down to its value: a
    # slope between them would claim a drain that nothing in the log measured.
    curve = build_health_curve((an_event(51_000, 90), an_event(59_000, 10)), (), a_death())
    assert curve is not None
    assert corners(curve)[:3] == [
        (x_at(0.1), y_at(90)),
        (x_at(0.9), y_at(90)),
        (x_at(0.9), y_at(10)),
    ]


def test_events_sharing_a_moment_add_no_level_run() -> None:
    curve = build_health_curve((an_event(55_000, 90), an_event(55_000, 30)), (), a_death())
    assert curve is not None
    assert corners(curve)[:2] == [(x_at(0.5), y_at(90)), (x_at(0.5), y_at(30))]


def test_the_line_runs_on_to_the_death_at_its_last_value_and_drops_there() -> None:
    # No row is the killing blow, so nothing says when the life went: it is held to
    # the death, which is the one moment known to have ended it.
    curve = build_health_curve((an_event(55_000, 30),), (), a_death())
    assert curve is not None
    assert corners(curve)[1:] == [(PLOT_X1, y_at(30)), (PLOT_X1, PLOT_BOTTOM)]


def test_the_line_runs_along_nothing_from_the_killing_blow_to_the_death() -> None:
    blow = an_event(59_000, 0).model_copy(update={"is_killing_blow": True})
    curve = build_health_curve((an_event(55_000, 30), blow), (), a_death())
    assert curve is not None
    assert corners(curve)[1:] == [
        (x_at(0.9), y_at(30)),
        (x_at(0.9), PLOT_BOTTOM),
        (PLOT_X1, PLOT_BOTTOM),
    ]


def test_the_line_is_set_to_the_life_a_killing_blow_says_was_left_before_it_drops() -> None:
    # Whether the arithmetic had it higher or lower.
    for before in (60, 10):
        blow = an_event(59_000, 0).model_copy(update={"is_killing_blow": True, "life_left": 30})
        curve = build_health_curve((an_event(55_000, before), blow), (), a_death())
        assert curve is not None
        assert corners(curve) == [
            (x_at(0.5), y_at(before)),
            (x_at(0.9), y_at(before)),
            (x_at(0.9), y_at(30)),
            (x_at(0.9), PLOT_BOTTOM),
            (PLOT_X1, PLOT_BOTTOM),
        ]


def test_both_line_legends_say_the_life_stops_at_nothing_and_ends_there() -> None:
    for legend in (LINE_LEGEND, UNANCHORED_LINE_LEGEND):
        assert "never under nothing" in legend
        assert "nothing at the death" in legend
        assert "set at a killing blow with overkill to what it took" in legend


def test_events_before_the_first_reading_are_not_drawn() -> None:
    curve = build_health_curve((an_event(51_000, None), an_event(55_000, 30)), (), a_death())
    assert curve is not None
    assert corners(curve)[0] == (x_at(0.5), y_at(30))


def test_the_axis_counts_down_to_the_death() -> None:
    curve = build_health_curve((an_event(55_000, 30),), (), a_death())
    assert curve is not None
    assert [tick.label for tick in curve.ticks] == ["10 s", "8 s", "6 s", "4 s", "2 s", "death"]
    assert [curve.ticks[0].x, curve.ticks[-1].x] == [PLOT_X0, PLOT_X1]


def test_the_guides_name_full_health_and_none() -> None:
    curve = build_health_curve((an_event(55_000, 30),), (), a_death())
    assert curve is not None
    assert [(guide.label, guide.y) for guide in curve.guides] == [
        ("100%", PLOT_TOP),
        ("0%", PLOT_BOTTOM),
    ]


def test_the_readings_and_the_line_carry_their_own_badges() -> None:
    curve = build_health_curve((an_event(55_000, 30),), (a_sample(55_000, 30_000),), a_death())
    assert curve is not None
    assert curve.line_badge is not None and curve.line_badge.label == "derived"
    assert curve.reading_badge is not None and curve.reading_badge.label == "measured"
    assert (curve.reading_legend, curve.line_legend) == (READING_LEGEND, LINE_LEGEND)


def test_a_curve_with_no_reading_of_its_own_claims_no_measurement() -> None:
    # Health here came from an anchor before the axis opens, so every point on
    # the line is arithmetic and nothing on the drawing was measured.
    curve = build_health_curve((an_event(55_000, 30),), (), a_death())
    assert curve is not None
    assert curve.reading_badge is None
    assert curve.reading_legend == ""
    assert curve.line_legend == UNANCHORED_LINE_LEGEND


def test_the_line_legend_explains_the_hover_marker_and_the_cover_window() -> None:
    # F11: a reader meets both the vertical hover marker and the translucent
    # cover window without being told what either is anywhere on the card.
    # Said on both forms of the line legend, since a row still lights a
    # marker (and a press its cover window) whether or not the curve itself
    # is anchored to a reading of its own.
    assert "marker" in LINE_LEGEND and "cover" in LINE_LEGEND
    assert "marker" in UNANCHORED_LINE_LEGEND and "cover" in UNANCHORED_LINE_LEGEND


def test_the_axis_labels_sit_clear_of_the_plot() -> None:
    # The template is handed these extents rather than the module's constants, and
    # a label placed inside the plot would cross the line it is there to label.
    curve = build_health_curve((an_event(55_000, 30),), (), a_death())
    assert curve is not None
    assert curve.label_x < curve.plot_x0 < curve.plot_x1
    assert curve.tick_label_y > curve.guides[-1].y


def test_the_time_labels_fit_inside_the_viewbox() -> None:
    # The rightmost label is centred on the axis's end, so half of it hangs past
    # that point and a plot drawn to the viewBox's edge clips the word "death".
    # The margin asked for here is a whole label wide rather than half of one, so
    # the last label is clear of the edge rather than touching it.
    curve = build_health_curve((an_event(55_000, 30),), (), a_death())
    assert curve is not None
    assert curve.width - curve.plot_x1 >= len(DEATH_TICK) * 5


def test_an_event_that_moves_nothing_adds_no_corner() -> None:
    # A cast, or a hit a shield swallowed whole, leaves health where it was. A
    # corner for it would put two identical vertices in the page and move the
    # shape a reader sees by nothing at all.
    held = (an_event(51_000, 90), an_event(53_000, 90), an_event(55_000, 90))
    curve = build_health_curve(held, (), a_death())
    assert curve is not None
    assert corners(curve) == [
        (x_at(0.1), y_at(90)), (PLOT_X1, y_at(90)), (PLOT_X1, PLOT_BOTTOM)
    ]


def test_there_is_no_curve_when_the_line_would_have_no_length() -> None:
    # The one event carrying health lands at the instant of death, so the line has
    # nowhere to run: only the drop to nothing is left, a stroke on the plot's own
    # edge, and the legend beside it would grade arithmetic that is not on the page.
    assert build_health_curve((an_event(60_000, 40),), (), a_death()) is None


def test_a_reading_that_agrees_with_the_arithmetic_sits_on_the_line() -> None:
    curve = build_health_curve(
        (an_event(55_000, 40),), (a_sample(55_000, 40_000, maximum=100_000),), a_death()
    )
    assert curve is not None
    reading = curve.readings[0]
    assert (reading.x, reading.y) == (curve.points[0].x, curve.points[0].y)

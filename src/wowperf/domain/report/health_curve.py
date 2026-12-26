# ABOUTME: One death's health across the run-up, in viewBox units the template only prints.
# ABOUTME: A step between events, and the log's own readings drawn apart from that arithmetic.

from collections.abc import Sequence

from wowperf.domain.analysis.death_kinds import LastOfLife, tenths
from wowperf.domain.analysis.recap import HIT, RecapEvent, health_percent, window_start
from wowperf.domain.analysis.what_hit import MARKED_PERCENT
from wowperf.domain.events import Death, HealthSample
from wowperf.domain.findings import Confidence
from wowperf.domain.report.frame import badge_for
from wowperf.domain.report.model import (
    CurveCover,
    CurveGuide,
    CurveMark,
    CurveMoment,
    CurvePoint,
    CurveReading,
    CurveTick,
    CurveZone,
    HealthCurve,
    RecapRow,
)

CURVE_WIDTH = 680.0
CURVE_HEIGHT = 148.0
PLOT_X0 = 40.0
"""Where the plot's left edge sits, leaving the health labels room outside it."""
PLOT_X1 = 648.0
"""Where its right edge sits, short of the viewBox so the last time label fits.

That label is centred on the axis's end, so half its width hangs past this
point. A plot drawn to the viewBox's own edge clips the word "death".
"""
PLOT_TOP = 14.0
"""The y of full health. The gap above it keeps a line at 100% off the viewBox edge."""
PLOT_BOTTOM = 116.0
"""The y of no health, with the x labels below it."""
LABEL_X = 34.0
"""Where the health labels end, right-aligned into the margin left of the plot."""
TICK_LABEL_Y = 136.0
"""The baseline of the time labels, below the plot and inside the viewBox."""

PRECISION = 1
"""Coordinates are rounded to a tenth of a viewBox unit.

The run timeline emits a handful of coordinates and leaves them unrounded. A
death card emits one per event of the run-up, which reaches seventy on a long
one, so unrounded binary fractions would fill both the page and its golden file
with digits no reader and no reviewer can use. A tenth of a unit is a fifth of
a pixel at the width this is drawn.
"""

TICK_SECONDS = 2.0
"""One time label every two seconds of the run-up: five of them plus the death."""

READING_LEGEND = "A dot is a health reading the log stated."
"""What a dot is, said beside the dots rather than in the provenance section.

A line is the most trusted shape on a page and about six of every seven points
on this one are computed, so each half of the drawing is graded where a reader
meets it.
"""

INTERACTION_LEGEND = (
    "Hovering or focusing a row of the table lights a marker at that row's own moment on the "
    "curve, and a defensive press also lights the window its buff covered."
)
"""What the vertical hover marker and the translucent cover window are, said once rather
than left for a reader to meet unexplained. True whether or not the curve is anchored to a
reading of its own -- a row lights its marker, and a press its cover window, either way --
so it closes both `LINE_LEGEND` and `UNANCHORED_LINE_LEGEND`."""

LINE_LEGEND = (
    f"Between dots the line is arithmetic: each hit subtracted, each heal added, never under "
    f"nothing, set at a killing blow with overkill to what it took, and nothing at the death. "
    f"{INTERACTION_LEGEND}"
)
"""What joins the dots, and the claim the derived badge grades."""

UNANCHORED_LINE_LEGEND = (
    f"The log stated this player's health at no moment this axis covers, so the whole "
    f"line is arithmetic from the last reading before it, never under nothing, set at a killing "
    f"blow with overkill to what it took, and nothing at the death. {INTERACTION_LEGEND}"
)
"""Said instead of the two sentences above when the run-up carried no reading.

Naming dots that are not drawn would have a reader hunting the axis for a
measurement it does not hold.
"""

MARK_SIZE = 11.0
"""The side of a hit's icon, in viewBox units: eighteen pixels at the width a card is drawn on
a 1280-pixel screen, the size of every other icon of the page. Two icons nearer than this would
cover each other."""
MARK_GAP = 2.0
"""Between an icon's lower edge and the life its hit found."""
MARK_LIFT = 12.0
MOST_LIFTS = 3
"""The later of two icons too near is drawn that much higher, and at most so many times."""

COVER_Y = PLOT_BOTTOM + 2
COVER_HEIGHT = 3.0
"""The bar of a covered window, between the plot and the time labels."""

MOMENT_WIDTH = 10.0
"""How wide a point answers the pointer. An instant is far too thin to aim at."""

ZONE_LEGEND = "The shaded band is the last of the life: {speed}."
MARK_LEGEND = f"An icon marks a hit that took {MARKED_PERCENT}% of a life or more."
COVER_LEGEND = "A bar under the plot is the window a press covered."
MOMENT_LEGEND = "A point on the curve shows its event, and a click goes to its row."

DEATH_TICK = "death"
"""The rightmost label. The axis counts down to the death, so its end is named, not zeroed:
"0 s" beside a line that stops there reads as a measurement rather than as the moment."""


def _x(timestamp_ms: int, start_ms: int, span_ms: int) -> float:
    return round(PLOT_X0 + (timestamp_ms - start_ms) / span_ms * (PLOT_X1 - PLOT_X0), PRECISION)


def curve_x(timestamp_ms: int, death: Death) -> float:
    """Where an instant of the run-up falls on the curve's axis.

    Exported so a recap row's marker and the curve's own points are placed by
    one piece of arithmetic. A row computing its own x would drift the first
    time the plot's margins changed.
    """
    start_ms = window_start(death)
    span_ms = death.timestamp_ms - start_ms
    return _x(timestamp_ms, start_ms, span_ms)


def _y(percent: int) -> float:
    return round(PLOT_BOTTOM - percent / 100 * (PLOT_BOTTOM - PLOT_TOP), PRECISION)


def _step(plotted: list[tuple[int, int]], start_ms: int, span_ms: int) -> tuple[CurvePoint, ...]:
    """Corners of a line that holds its value until an event moves it.

    Health does not drift between events under this reconstruction: it changes
    when something lands and holds otherwise. So the line runs level to the next
    event's moment and only there to its value, and a slope — which would claim
    a gradual drain nothing measured — never appears. Events sharing a moment
    add the drop alone, having no time between them to run level for. The last
    value carries on to the death for the same reason every other one is held,
    and drops to nothing there: the player died, which is the one thing known
    about their health at that moment. A line already at nothing since the
    killing blow has no drop left to draw.

    Only a change earns a corner. Most events of a run-up move nothing — a cast,
    a hit a shield swallowed whole — and a vertex apiece would land in the page
    for each of them without moving the drawn shape by a pixel.
    """
    points: list[CurvePoint] = []
    for timestamp_ms, percent in plotted:
        x, y = _x(timestamp_ms, start_ms, span_ms), _y(percent)
        if not points:
            points.append(CurvePoint(x=x, y=y))
            continue
        if y == points[-1].y:
            continue
        if x != points[-1].x:
            points.append(CurvePoint(x=x, y=points[-1].y))
        points.append(CurvePoint(x=x, y=y))
    if points[-1].x != PLOT_X1:
        points.append(CurvePoint(x=PLOT_X1, y=points[-1].y))
    if points[-1].y != PLOT_BOTTOM:
        points.append(CurvePoint(x=PLOT_X1, y=PLOT_BOTTOM))
    return tuple(points)


def _ticks(span_ms: int) -> tuple[CurveTick, ...]:
    """Time labels counting down to the death, which is named rather than numbered."""
    total = span_ms / 1000
    marks = []
    before = total
    while before > 0:
        marks.append(
            CurveTick(
                x=round(PLOT_X0 + (total - before) / total * (PLOT_X1 - PLOT_X0), PRECISION),
                label=f"{before:g} s",
            )
        )
        before -= TICK_SECONDS
    marks.append(CurveTick(x=PLOT_X1, label=DEATH_TICK))
    return tuple(marks)


def _guides() -> tuple[CurveGuide, ...]:
    """Full health and none, so a line's height is read against something."""
    return (CurveGuide(y=PLOT_TOP, label="100%"), CurveGuide(y=PLOT_BOTTOM, label="0%"))


def before_text(timestamp_ms: int, death: Death) -> str:
    """How long before the death an instant was, in seconds with one decimal."""
    return f"{(death.timestamp_ms - timestamp_ms) / 1000:.1f}"


def _zone(speed: LastOfLife | None, speed_text: str, death: Death) -> CurveZone | None:
    """The seconds the last of the life took to go, cut where the card begins.

    None where no speed is known, and where the time rounds to no tenth of a
    second: that band would be too thin to see, under a legend naming it.
    """
    if speed is None or not tenths(speed.took_ms):
        return None
    x = curve_x(max(death.timestamp_ms - speed.took_ms, window_start(death)), death)
    return CurveZone(
        x=x, width=round(PLOT_X1 - x, PRECISION), legend=ZONE_LEGEND.format(speed=speed_text)
    )


def _marks(
    events: tuple[RecapEvent, ...], death: Death, life: int | None
) -> tuple[CurveMark, ...]:
    """The icon of each hit that took a fair share of a life, over the life it found.

    That life is the one the line holds as the hit lands, or the one a killing
    blow sets it to. Before the first known life there is no line, so nothing to
    sit an icon on.
    """
    if life is None:
        return ()
    marks: list[CurveMark] = []
    found: int | None = None
    lifts, last_x = 0, 0.0
    for event in events:
        before, found = found, event.health_percent
        if event.kind != HIT or not event.ability_id or found is None:
            continue
        if 100 * event.amount / life < MARKED_PERCENT:
            continue
        x = curve_x(event.timestamp_ms, death)
        near = bool(marks) and x - last_x < MARK_SIZE
        lifts, last_x = (min(lifts + 1, MOST_LIFTS) if near else 0), x
        if event.life_left is not None:
            before = event.life_left
        elif before is None:
            before = min(found + round(100 * event.amount / life), 100)
        marks.append(
            CurveMark(
                x=round(x - MARK_SIZE / 2, PRECISION),
                y=round(_y(before) - MARK_GAP - MARK_SIZE - lifts * MARK_LIFT, PRECISION),
                ability_id=event.ability_id,
            )
        )
    return tuple(marks)


def with_rows(
    curve: HealthCurve, rows: Sequence[RecapRow], instants: Sequence[int], death: Death
) -> HealthCurve:
    """The curve with what its table's rows add to it: the covered windows and the points.

    `instants` are the rows' own moments, in step with `rows`. Those written as
    one tenth of a second are one point, set on that tenth: two points are then
    always a tenth apart, so neither lies whole under the other.
    """
    covers: dict[tuple[float, float], CurveCover] = {}
    by_tenth: dict[str, list[RecapRow]] = {}
    for row, at_ms in zip(rows, instants, strict=True):
        by_tenth.setdefault(before_text(at_ms, death), []).append(row)
        if row.cover_x is not None and row.cover_width is not None:
            window = (row.cover_x, row.cover_width)
            covers.setdefault(
                window, CurveCover(x=window[0], width=window[1], hover=row.ability)
            )
    return curve.model_copy(update={
        "covers": tuple(covers.values()),
        "cover_legend": COVER_LEGEND if covers else "",
        "moments": tuple(
            CurveMoment(
                x=round(
                    curve_x(death.timestamp_ms - round(float(before) * 1000), death)
                    - MOMENT_WIDTH / 2,
                    PRECISION,
                ),
                label=f"{before} s before the death",
                rows=tuple(shared),
            )
            for before, shared in by_tenth.items()
        ),
        "moment_legend": MOMENT_LEGEND if by_tenth else "",
    })


def build_health_curve(
    events: tuple[RecapEvent, ...],
    readings: tuple[HealthSample, ...],
    death: Death,
    *,
    life: int | None = None,
    speed: LastOfLife | None = None,
    speed_text: str = "",
) -> HealthCurve | None:
    """The run-up's health as a drawing, or None when the log reported none of it.

    The x axis is the whole run-up on every card, so two deaths are read against
    the same scale. The line begins at the first event carrying health rather
    than at the axis's edge: before that there is no reading to anchor the
    arithmetic, and a line drawn there would be invention.

    A line that begins at the death is no line: it has no time to run over, only
    the drop on the plot's own edge, and the legend beside it would grade
    arithmetic between moments that are not there. That card gets None and falls
    back to its table, the same as one the log reported nothing for.

    A killing blow that says how much life was left sets the line there before
    the drop.

    `life` is the maximum life a hit's share is read against, and marks none
    where it is unknown. `speed` is over how long the last of the life went, and
    `speed_text` the same in the card's own words. What the table's rows add,
    `with_rows` adds once they are built.
    """
    start_ms = window_start(death)
    span_ms = death.timestamp_ms - start_ms
    plotted: list[tuple[int, int]] = []
    for event in events:
        if event.health_percent is None:
            continue
        if event.life_left is not None:
            plotted.append((event.timestamp_ms, event.life_left))
        plotted.append((event.timestamp_ms, event.health_percent))
    if not plotted:
        return None
    dots = []
    for sample in readings:
        percent = health_percent(sample.hit_points, sample.max_hit_points)
        if percent is None:
            continue
        dots.append(
            CurveReading(
                x=_x(sample.timestamp_ms, start_ms, span_ms), y=_y(percent), percent=percent
            )
        )
    points = _step(plotted, start_ms, span_ms)
    if points[0].x == PLOT_X1:
        return None
    marks = _marks(events, death, life)
    return HealthCurve(
        width=CURVE_WIDTH,
        height=CURVE_HEIGHT,
        plot_x0=PLOT_X0,
        plot_x1=PLOT_X1,
        plot_y0=PLOT_TOP,
        plot_y1=PLOT_BOTTOM,
        plot_height=PLOT_BOTTOM - PLOT_TOP,
        label_x=LABEL_X,
        tick_label_y=TICK_LABEL_Y,
        points=points,
        readings=tuple(dots),
        ticks=_ticks(span_ms),
        guides=_guides(),
        reading_legend=READING_LEGEND if dots else "",
        line_legend=LINE_LEGEND if dots else UNANCHORED_LINE_LEGEND,
        line_badge=badge_for(Confidence.DERIVED),
        reading_badge=badge_for(Confidence.MEASURED) if dots else None,
        zone=_zone(speed, speed_text, death),
        marks=marks,
        mark_size=MARK_SIZE,
        mark_legend=MARK_LEGEND if marks else "",
        cover_y=COVER_Y,
        cover_height=COVER_HEIGHT,
        moment_width=MOMENT_WIDTH,
    )

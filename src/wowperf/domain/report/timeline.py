# ABOUTME: Both runs on one elapsed-time axis, in viewBox units the template only prints.
# ABOUTME: Every coordinate is computed here, so the SVG on the page decides nothing.

from collections.abc import Sequence

from wowperf.domain.comparison.sample import SpeedSample
from wowperf.domain.events import Death
from wowperf.domain.model import Run
from wowperf.domain.report.frame import format_seconds, run_seconds, run_start_ms
from wowperf.domain.report.model import (
    DeathCard,
    Section,
    SectionState,
    Timeline,
    TimelineBlock,
    TimelineDeath,
    TimelineTrack,
)

TIMELINE_WIDTH = 680.0
TIMELINE_HEIGHT = 208.0
TRACK_X0 = 46.0
TRACK_X1 = 656.0
MIN_BLOCK_WIDTH = 2.0
"""A pull narrower than this reads as nothing at all, so it is drawn at this width."""

TICK_SECONDS = 600
"""One axis label every ten minutes: enough to place a pull, few enough to stay legible."""

AXIS_TOP = 46.0
"""Where the tick lines start: just above the top track's caption."""

AXIS_BOTTOM_MARGIN = 32.0
"""Gap between the tick lines' foot and the viewBox's bottom edge."""

TICK_LABEL_MARGIN = 16.0
"""Gap between the tick labels' baseline and the viewBox's bottom edge."""

CAPTION_DY = -10.0
"""How far above its track's baseline a caption's text sits."""

CAPTION_UNITS_PER_CHARACTER = 6.0
"""A caption's drawn width per character, at the `.track-label` size of 12px.

Measured in Chromium against the report's own font stack, the same way
`player_timeline.LABEL_UNITS_PER_CHARACTER` was. A reference caption at its
real length draws 5.05 units a character; one whose report code is sixteen
capital Ws -- wider than any code Warcraft Logs issues -- draws 6.0. The wider
figure is the one kept, because the only question asked with it is whether the
longest caption still fits, and an average would answer a different one.

Crude on purpose, like its counterpart: it exists so a test can ask whether a
caption that grew still fits the track it is drawn over. The caption naming its
reference run already spends 594 of the track's 610 units at that worst case,
so there is no room left for another clause -- adding "at our keystone level"
to it measured 621, which runs off the drawing.
"""

BLOCK_HEIGHT = 26.0
"""Every block's height, shared by both tracks."""

OURS_BASELINE_Y = 58.0
"""The y at which our track's blocks and caption sit."""

THEIRS_BASELINE_Y = 132.0
"""The y at which the reference track's blocks and caption sit."""

DEATH_RADIUS = 3.5
"""A death's mark: small enough to stand between our caption and our blocks."""

DEATH_Y = OURS_BASELINE_Y - 4.0
"""Where a mark's centre sits: over our blocks and just clear of them."""

DEATH_LIFT = 8.0
"""How much higher a mark is drawn that would touch an earlier one: a little over its width."""

MOST_DEATH_LIFTS = 4
"""Five marks one over the other, for a group of five that died together."""

DEATHS_LEGEND = (
    "A dot over our blocks is a death, in the colour of how it came: a click opens its card."
)
"""What the marks over our track are, said only where there is one."""

COMPARED_TIMELINE_LEGEND = (
    "A thin outline marks a boss pull. A heavier outline marks a pack we pulled that the "
    "reference run skipped. A dashed, unfilled block is a pack the reference run pulled that "
    "we skipped."
)
"""What the marks mean when a reference track is drawn beside ours."""

LONE_TIMELINE_LEGEND = (
    "A thin outline marks a boss pull. Only this run is drawn: no reference in the sample ran "
    "our keystone level, and a pull lasts a different length of time at every level, so there "
    "is nothing here to compare against."
)
"""Why the second track is missing, said where a reader would look for it.

The marks that describe a reference — the heavier and dashed outlines — are
left out rather than explained, because no block on the page carries one.
"""


def _block_css_class(kind: str, is_boss: bool, track_class: str) -> str:
    """The whole class attribute for one block.

    `extra` gets its own tan fill but also a heavier outline, so the mark
    that matters most on this chart survives a colour-blind or greyscale
    reading rather than resting on hue alone. `skipped` is already
    unfilled and dashed, which is a shape difference and needs no help.
    """
    if kind == "extra":
        classes = ["block-extra"]
    elif kind == "skipped":
        classes = ["block-skipped"]
    else:
        classes = ["block", track_class] if track_class else ["block"]
    if is_boss:
        classes.append("block-boss")
    return " ".join(classes)


def _unmatched_packs(run: Run, indices: tuple[int, ...], kind: str) -> dict[int, str]:
    """Mark the pulls one route ran alone, skipping the ones that are not packs.

    An alignment reports every unmatched pull, and two shapes of pull are
    unmatched whatever either group did: one with no recorded enemies, which
    pairs with nothing, and one Warcraft Logs cut out of the middle of an
    engagement. `Pull.is_a_pack` names both. The legend promises that a marked
    block is a pack one group fought and the other did not, and
    `comparison.route` withholds those same pulls from the ledger, so marking
    one here would leave the picture asserting what the prose declines to.
    """
    packs = {pull.index for pull in run.pulls if pull.is_a_pack}
    return {index: kind for index in indices if index in packs}


def _blocks(
    run: Run, kinds: dict[int, str], scale: float, origin_ms: int, track_class: str = ""
) -> tuple[TimelineBlock, ...]:
    blocks = []
    for pull in run.pulls:
        kind = kinds.get(pull.index, "matched")
        blocks.append(
            TimelineBlock(
                label=pull.name,
                x=TRACK_X0 + (pull.start_ms - origin_ms) / 1000 * scale,
                width=max(pull.duration_seconds * scale, MIN_BLOCK_WIDTH),
                is_boss=pull.is_boss,
                kind=kind,
                css_class=_block_css_class(kind, pull.is_boss, track_class),
            )
        )
    return tuple(blocks)


def axis_scale(seconds: float, origin: float = TRACK_X0) -> float:
    """viewBox units per second for a drawing that fills the track width.

    `origin` is the x the axis starts at, and so what is left of the width for
    the track: a drawing that reserves a wider left margin than this file's own
    — the player timeline, which right-aligns a row label into one — passes its
    own origin and gets the scale for the narrower track that remains.

    A span of no length scales to zero rather than dividing by it: a run with
    one instantaneous pull is degenerate, not an error, and every coordinate
    derived from a zero scale collapses onto the axis origin where a reader can
    see there is nothing to read.
    """
    return (TRACK_X1 - origin) / seconds if seconds > 0 else 0.0


def axis_ticks(
    longest: float, scale: float, origin: float = TRACK_X0
) -> tuple[tuple[float, str], ...]:
    """One labelled mark every `TICK_SECONDS`, from `origin` to `longest`."""
    marks = []
    second = 0
    while second <= longest:
        label = format_seconds(float(second))
        assert label is not None  # a float input always formats to a string
        marks.append((origin + second * scale, label))
        second += TICK_SECONDS
    return tuple(marks)


def _timeline_caption(label: str, seconds: float, suffix: str = "") -> str:
    """State which span this caption measures, not just its length.

    `seconds` spans the first pull's start to the last pull's end. The
    header states a different, longer figure — `keystone_time_seconds`,
    which also counts the trip to the first pack and Blizzard's death
    penalties. Naming the span here keeps a reader from seeing two numbers
    for the same run and assuming one of them is wrong. `suffix`, when
    given, names the sample size a reference track was drawn from, so a
    reader never mistakes one picture for the whole sample, and the run
    itself, so they can tell whether it is the run the rows below name.

    That size is the eligible subset and never `len(sample.members)`: the
    track is drawn from the members whose keystone level matches ours, and
    a count over the whole sample would credit the picture to runs it could
    not have come from.
    """
    formatted = format_seconds(seconds)
    assert formatted is not None  # a float input always formats to a string
    base = f"{label} — {formatted} from first pull to last"
    return f"{base}, {suffix}" if suffix else base


def _death_marks(
    deaths: Sequence[tuple[Death, DeathCard]], scale: float, origin_ms: int
) -> tuple[TimelineDeath, ...]:
    """One mark per death over our track, lifted where it would touch an earlier one.

    A death is set on the axis our blocks are set on, and the hover states its
    moment as its card does. One logged before the first pull or after the last
    is held at that end of the track, which is where the drawing stops.

    A group that dies together dies within a few units of this axis, and a mark
    lying under another could not be pointed at: each takes the lowest level
    free at its moment, and the highest where none is.
    """
    marks: list[TimelineDeath] = []
    ends: list[float] = []
    for death, card in deaths:
        elapsed = max(death.timestamp_ms - origin_ms, 0) / 1000
        x = min(TRACK_X0 + elapsed * scale, TRACK_X1)
        free = (level for level, last in enumerate(ends) if abs(x - last) >= DEATH_LIFT)
        level = min(next(free, len(ends)), MOST_DEATH_LIFTS)
        ends[level:level + 1] = [x]
        marks.append(
            TimelineDeath(
                x=x,
                y=DEATH_Y - level * DEATH_LIFT,
                css_class=f"k-{card.death_class}",
                href=card.slug,
                hover=f"{card.player}, {format_seconds(elapsed)}, {card.class_label}",
            )
        )
    return tuple(marks)


def build_timeline(
    ours: Run,
    sample: SpeedSample | None,
    section: Section,
    deaths: Sequence[tuple[Death, DeathCard]] = (),
) -> Timeline:
    """Both runs on one elapsed-time axis, scaled so the longer one fills the width.

    The space between blocks is travel. That is why this layout exists: a
    per-pull table compares durations, and durations are rarely where a
    Mythic+ run loses its time.

    The reference track is drawn from `sample.duration_eligible`'s best-aligned
    member — highest `Alignment.matched_share`, compared pairwise and never
    averaged — and from no one else: a member outside that subset sits at a
    different keystone level, where `compare.duration` already refuses to print
    a number, and a picture of its pull lengths would draw exactly what that
    finding withheld. The member's `Alignment` was computed once, when the
    sample was built, and is used as-is here rather than recomputed.

    Our own track is drawn either way. Its blocks and the travel between them
    are measured on our own log and mean the same thing whether or not anyone
    else ran this keystone level; withholding them because no reference was
    comparable would hide a fact to protect a comparison that was never needed
    to state it. `legend` then says why the second track is missing.

    `deaths` are our run's, each with the card the page draws of it, oldest
    first: this function places them and reads nothing else of them. Our
    caption rises over the marks where some are lifted into its line.
    """
    if section.state is SectionState.WITHHELD:
        return Timeline(section=section, width=TIMELINE_WIDTH, height=TIMELINE_HEIGHT)

    eligible = sample.duration_eligible if sample is not None else ()
    member = (
        max(eligible, key=lambda candidate: candidate.alignment.matched_share)
        if eligible
        else None
    )

    our_seconds = run_seconds(ours)
    their_seconds = run_seconds(member.run) if member is not None else 0.0
    longest = max(our_seconds, their_seconds)
    scale = axis_scale(longest)

    our_kinds = (
        _unmatched_packs(ours, member.alignment.only_ours, "extra") if member else {}
    )

    theirs_track = None
    if member is not None and sample is not None:
        # Naming the run beside the span this caption already states is the one
        # place the report pairs an identified reference with a figure about it.
        # `ReferenceRecord` states the rule that forbids it in general and
        # carries the ruling that allows it here: one run on one picture is not
        # a table of many, and without the name a reader cannot tell whether
        # this drawing is of the same run the extra-pack rows below name, which
        # it need not be -- the two are chosen from different eligible sets.
        theirs_track = TimelineTrack(
            caption=_timeline_caption(
                "Reference",
                their_seconds,
                suffix=(
                    f"one of {len(eligible)} fast runs "
                    f"(report {member.row.report_code}, fight {member.row.fight_id})"
                ),
            ),
            baseline_y=THEIRS_BASELINE_Y,
            caption_y=THEIRS_BASELINE_Y,
            blocks=_blocks(
                member.run,
                _unmatched_packs(member.run, member.alignment.only_theirs, "skipped"),
                scale,
                run_start_ms(member.run),
                track_class="block-theirs",
            ),
        )

    marks = _death_marks(deaths, scale, run_start_ms(ours))
    highest_lift = DEATH_Y - min((mark.y for mark in marks), default=DEATH_Y)
    legend = COMPARED_TIMELINE_LEGEND if theirs_track else LONE_TIMELINE_LEGEND

    return Timeline(
        section=section,
        ours=TimelineTrack(
            caption=_timeline_caption("Ours", our_seconds),
            baseline_y=OURS_BASELINE_Y,
            caption_y=OURS_BASELINE_Y - highest_lift,
            blocks=_blocks(ours, our_kinds, scale, run_start_ms(ours)),
        ),
        theirs=theirs_track,
        deaths=marks,
        death_radius=DEATH_RADIUS,
        legend=f"{legend} {DEATHS_LEGEND}" if marks else legend,
        ticks=axis_ticks(longest, scale),
        width=TIMELINE_WIDTH,
        height=TIMELINE_HEIGHT,
        tick_y1=AXIS_TOP,
        tick_y2=TIMELINE_HEIGHT - AXIS_BOTTOM_MARGIN,
        tick_label_y=TIMELINE_HEIGHT - TICK_LABEL_MARGIN,
        caption_x=TRACK_X0,
        caption_dy=CAPTION_DY,
        block_height=BLOCK_HEIGHT,
    )

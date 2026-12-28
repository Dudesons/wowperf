# ABOUTME: Everything the HTML report shows, already formatted, as one frozen value.
# ABOUTME: No methods: a method here would be judgement the template could reach.

from collections.abc import Iterator
from enum import StrEnum

from wowperf.domain.base import Frozen


class SectionState(StrEnum):
    """Whether a section has data, or is reporting why it has none."""

    PRESENT = "present"
    WITHHELD = "withheld"


class Section(Frozen):
    """A section's state, and the reason when it has nothing to show.

    The reason is never written by the report: it is the detail of the
    `compare.*.unavailable` finding the comparison already emits.
    """

    state: SectionState
    reason: str = ""


class Badge(Frozen):
    """A confidence badge: a word plus a palette token, never a colour alone."""

    label: str
    tint: str


class TooltipLine(Frozen):
    """One labelled figure of a tooltip. Formatted here; the template prints it."""

    label: str
    value: str
    tier: Badge | None = None
    """Which confidence tier this line's figure belongs to, or None for measured --
    this tooltip's default and the one tier common enough that marking it would
    mark everything. Set only on a line that is not a measured sum: an inferred
    assumption from a data file, or a derived rate computed from the measured
    lines beside it. Rendered as a small marker beside the label, styled like
    the page's other badges but linking nowhere, since a tooltip is not a
    finding with its own row in Provenance."""


class Tooltip(Frozen):
    """What hovering an ability says: measured lines, and the caveat they need.

    A tooltip with no lines is never built: the panel exists to carry figures,
    and an empty one is a hover target that rewards nothing.
    """

    lines: tuple[TooltipLine, ...] = ()
    note: str = ""


class LedgerRow(Frozen):
    """One finding, formatted for display.

    `group_note` carries the explanation shared by a run of neighbouring rows
    that all gave the same one, and is set on the run's first row only; those
    rows then hold no `detail` of their own. Several findings of one family
    often differ in their figures and agree word for word on what the figures
    mean, and a reader who meets that paragraph four times learns to skip it.
    Which rows form a run is decided in `build.py`, so the template renders
    whichever of the two fields it is given and chooses nothing.

    `title` is the whole sentence and is what the compact summary pointer
    renders. The three `title_*` fields are that same sentence cut at the
    ability the finding names, for the card that draws an icon there:
    `title_before + title_ability + title_after == title` always holds. When
    the sentence was not cut, `title_before` carries all of it, the other two
    are empty, and `ability_id` is None, so the card has one shape to render
    and nothing to draw.
    """

    finding_id: str
    title: str
    title_before: str = ""
    title_ability: str = ""
    title_after: str = ""
    ability_id: int | None = None
    detail: str
    badge: Badge
    seconds: str | None = None
    nests_inside: str | None = None
    evidence: tuple[str, ...] = ()
    group_note: str = ""
    tooltip: Tooltip | None = None
    """The panel the heading's ability name reveals, or None where the finding
    earned none. Decided in `report/finding_tooltip.py` and looked up by
    `ledger_row`, which formats and never measures."""


class TimelineBlock(Frozen):
    """One pull, positioned in viewBox units. All arithmetic happened in build.py.

    `css_class` is the whole class attribute the template emits: `kind` and
    `is_boss` stay alongside it because tests key off them, not because the
    template still branches on them.
    """

    label: str
    x: float
    width: float
    is_boss: bool
    kind: str
    css_class: str = ""
    hover: str = ""
    """What the block's native SVG title says, where the drawing gives one.

    Separate from `label` because a boss band draws its label as visible text
    beside itself, and a duration belongs in the hover rather than across the
    chart. Empty on the run timeline's blocks, whose title is the pull's name
    alone.
    """


class TimelineTrack(Frozen):
    """One run's blocks, the y at which they sit, and the y their caption is placed from."""

    caption: str
    baseline_y: float = 0.0
    caption_y: float = 0.0
    blocks: tuple[TimelineBlock, ...] = ()


class TimelineDeath(Frozen):
    """One death of our run, as a mark over our track that links to its card.

    `x` and `y` are the mark's centre. `css_class` names the class of the death,
    which gives the mark its colour, and `href` is the card's slug.
    """

    x: float
    y: float
    css_class: str
    href: str
    hover: str


class Timeline(Frozen):
    """Both runs on one elapsed-time axis. Empty tracks when the section is withheld.

    Every coordinate the SVG needs lives here, on `TimelineTrack` or on
    `TimelineDeath`, so the template never computes one: `tick_y1`/`tick_y2`
    bound the tick lines, `tick_label_y` positions their text,
    `caption_x`/`caption_dy` place each track's caption, `block_height` is
    shared by every block and `death_radius` by every death's mark.
    """

    section: Section
    ours: TimelineTrack | None = None
    theirs: TimelineTrack | None = None
    deaths: tuple[TimelineDeath, ...] = ()
    # What the marks on the blocks mean, or why only one track is drawn. Written
    # here rather than in the template because it depends on whether a reference
    # was drawable, which is a judgement the renderer must not make.
    legend: str = ""
    ticks: tuple[tuple[float, str], ...] = ()
    width: float = 0.0
    height: float = 0.0
    tick_y1: float = 0.0
    tick_y2: float = 0.0
    tick_label_y: float = 0.0
    caption_x: float = 0.0
    caption_dy: float = 0.0
    block_height: float = 0.0
    death_radius: float = 0.0


class DamageBar(Frozen):
    """One bucket of damage taken, in viewBox units."""

    x: float
    width: float
    y: float
    height: float
    hover: str = ""
    """What this bucket holds, how wide it is, when it fell and which pull it fell
    in, as the plain text a native title carries."""


class DamageTrack(Frozen):
    """Damage taken over the run, bucketed and scaled to this player's own peak.

    Never to the group's. A shared scale across five players would rank them,
    which the postmortem design's §5.5 refuses.

    `baseline_y` is the foot the bars stand on; `label_y` is where the track's
    name sits, centred on the band the bars grow through rather than on that
    foot, so the name reads level with what it names. `axis_top_y` is the
    same peak drawn as a line rather than implied by the tallest bar's own
    top edge, running from `axis_x0` to `axis_x1` -- the same track origin
    and end every bar and span on the chart already starts and stops at, not
    the label gutter on one side or the viewBox edge on the other --
    `axis_top_label` names the figure that line stands for, and
    `bucket_caption` states the bucket width so a bar's meaning does not have
    to be guessed from its own thickness.
    """

    baseline_y: float = 0.0
    label_y: float = 0.0
    bars: tuple[DamageBar, ...] = ()
    peak_label: str = ""
    axis_top_y: float = 0.0
    axis_x0: float = 0.0
    axis_x1: float = 0.0
    axis_top_label: str = ""
    bucket_caption: str = ""


class Press(Frozen):
    """One cast of a tracked cooldown, placed on its row's axis.

    `x` is a left edge and it centres the mark on the instant: an SVG
    element's `x` is its left edge, so a mark placed flush with the instant
    would sit wholly to the right of the moment it marks.

    A press carried an `icon_x` beside it until 2026-09-12, for an icon drawn
    at each one. The icon now belongs to the row rather than to the press and
    is drawn once in the gutter -- see `PlayerTimeline.row_icon_x`.
    """

    x: float


class StateKey(Frozen):
    """One state the cooldown track paints, named in the class it is painted with.

    `css_class` is the same class the track's own rectangles carry, so a
    swatch takes the same rule as the rectangle it stands for and the key
    cannot drift from what it names.
    """

    label: str
    css_class: str


class Span(Frozen):
    """A stretch of a cooldown row, in viewBox units."""

    x: float
    width: float


class CooldownRow(Frozen):
    """One ability this player owns, and what the run did with it.

    `not_judged` covers the run's opening, where the log cannot say whether the
    ability was available: casts are fetched per fight, so a press before the
    timer started is invisible.

    `baseline_y` is the row's top edge, which every rect on it hangs from;
    `label_y` is the row's middle, where its name sits. They differ because a
    name drawn from the top edge would fall across the row above.

    `ready_ticks` marks the instant each `unavailable` span ends -- the
    moment the ability came back -- but only for a press whose cooldown
    finished before the axis did. A cooldown still running when the run ends
    gets no tick: the log never says the ability came back, so nothing is
    drawn claiming it did.
    """

    label: str
    ability_id: int | None = None
    tooltip: Tooltip | None = None
    """The row's figures: presses, the three states the run divides into, and
    the cover the buff earned.

    The row draws presses, cover, ready marks and unavailable stretches as
    bare rectangles against a single name, so this is the only place a reader
    can learn what those rectangles are worth.

    A native SVG title held these until 2026-09-12 and could state only the
    measured ones, having no badge to grade the rest with. A panel carries
    tiers, so the assumed figures can be stated and marked as assumed -- which
    is what promoting the row to a panel buys, and not merely a change of
    styling.
    """
    hit_top: float = 0.0
    """Where this row's hover strip starts, as a percentage of the chart's
    rendered height.

    Not a viewBox unit. The strip is HTML laid over the drawing, so it is
    positioned in the rendered box, and the two scales differ by whatever width
    the page was given. A percentage is exact at every width because the viewBox
    fixes the aspect ratio -- which is what lets the panel be placed without the
    script measuring anything, as the invariants require.
    """
    baseline_y: float = 0.0
    label_y: float = 0.0
    presses: tuple[Press, ...] = ()
    unavailable: tuple[Span, ...] = ()
    ready_ticks: tuple[float, ...] = ()
    not_judged: Span | None = None
    cover: tuple[Span, ...] = ()
    """Every stretch this ability's buff was actually up, from the aura table's
    own bands, clipped to the axis.

    Drawn at true scale and never floored: a five-second buff on a
    thirty-three-minute axis is about one and a half units wide, and widening it
    to make it visible would be a claim about duration the log did not make.
    Empty where no aura table was fetched for this player, where the table
    recorded no band for the ability, or where neither the ability's own id
    nor its name matched an aura the table carries -- `resolve_aura` tries the
    id first and the name second, because the table keys an aura on the buff
    it applies, not on the spell cast to apply it, and a few abilities cast as
    one spell and buff as another.
    """


class PlayerTimeline(Frozen):
    """One player's run on one axis. Every coordinate the SVG needs lives here.

    Each badge's caption is the claim it grades -- what the damage bars and
    press marks show, or what the dimming assumes -- so the words a reader
    checks against the drawing live beside the badge, not in the template.
    """

    section: Section
    title: str = ""
    width: float = 0.0
    height: float = 0.0
    pulls: tuple[TimelineBlock, ...] = ()
    band_y: float = 0.0
    column_height: float = 0.0
    pull_label_y: float = 0.0
    damage: DamageTrack | None = None
    # The same view model as `damage`: a track of bars scaled to this player's
    # own peak is the same object whichever direction the damage went.
    damage_done: DamageTrack | None = None
    # Why its track is not drawn, said where that track's caption would sit.
    # Empty whenever the track beside it is present: a caption and an
    # abstention about one track state opposite things. The two are separate
    # fields because the two absences are separate claims -- one about the
    # event log, one about the graph response.
    damage_abstention: str = ""
    damage_done_abstention: str = ""
    cooldowns: tuple[CooldownRow, ...] = ()
    ticks: tuple[tuple[float, str], ...] = ()
    tick_y1: float = 0.0
    tick_y2: float = 0.0
    tick_label_y: float = 0.0
    label_x: float = 0.0
    row_icon_x: float = 0.0
    """The left edge of every row's icon, drawn once in the gutter between the
    row's name and its track. One coordinate for the whole drawing, because
    every row's icon sits in the same column."""
    row_icon_size: float = 0.0
    """The icon's width and height, which are the same: it is square."""
    row_hit_height: float = 0.0
    """How tall every row's hover strip is, as a percentage of the chart's
    rendered height. One figure for the whole drawing, because every row is
    drawn the same height -- the same split `row_icon_size` already makes."""
    row_height: float = 0.0
    press_width: float = 0.0
    state_key: tuple[StateKey, ...] = ()
    legend: str = ""
    badge_measured: Badge | None = None
    badge_measured_caption: str = ""
    badge_inferred: Badge | None = None
    badge_inferred_caption: str = ""
    badge_derived: Badge | None = None
    badge_derived_caption: str = ""




class RecapRow(Frozen):
    """One event of a death's last seconds, or one run of heals and soaks, formatted.

    `kind` is one of "hit", "absorb", "heal", "cast", or "heals" for a run: a
    row class the template maps to colour and to nothing else. `health` is the
    reconstructed health after the event, or after a run's last one, as "62%",
    or "" before the first reading; `health_percent` is the same figure as a
    number, so the template can draw a bar without computing one. A share of the
    player's own health, never a duration.

    `ability_id` names the ability for an icon, or is None on a run and where
    the log named none. Zero is never used: the ability dictionary maps zero to
    "Unknown Ability" with a real icon file, so a zero would draw art beside a
    row nobody identified.

    `tooltip` is when the row happened, the life after it, and what the log
    recorded about it.
    """

    seconds_before: str
    kind: str
    ability: str
    heading: str = ""
    """What this row's panel is about, for a panel shown away from the row."""
    share: str = ""
    """What a hit took or heals gave, signed, as a share of the maximum life. "" on
    a row that did neither, and where that life is unknown."""
    detail: str = ""
    health: str = ""
    health_percent: int | None = None
    ability_id: int | None = None
    tooltip: Tooltip | None = None
    marker_id: str = ""
    """This row's own element id, shared with the marker it lights on the curve.

    Unique across the page: two deaths in one run each have a row zero, and the
    script resolves a marker by id.
    """
    marker_x: float | None = None
    """Where this row's moment falls on the curve, or None when there is no curve
    to place it on. In the curve's own coordinate space, from `curve_x`."""
    cover_x: float | None = None
    """The left edge of the window this press covered, in the curve's coordinate
    space, or None on a row that is not a press or whose buff the aura table
    never recorded. Drawn only where the log stated a band."""
    cover_width: float | None = None
    """How wide that window is, in the same coordinate space as `cover_x`.
    None exactly when `cover_x` is: the two are always set together."""


class CurvePoint(Frozen):
    """One corner of the health curve, in viewBox units. All arithmetic happened in the builder."""

    x: float
    y: float


class CurveReading(Frozen):
    """One health reading the log stated, drawn apart from the line that joins the events.

    The line is arithmetic — hits subtracted, heals added — between moments the
    log actually reported a figure. These are those moments, so they carry the
    measured badge while the line carries the derived one, and a dot sitting off
    the line is the drift between the two made visible rather than resolved in
    silence.
    """

    x: float
    y: float
    percent: int


class CurveTick(Frozen):
    """One mark on the health curve's time axis: where it sits and what it says."""

    x: float
    label: str


class CurveGuide(Frozen):
    """One horizontal line across the health curve, and the health it stands for."""

    y: float
    label: str


class CurveZone(Frozen):
    """The seconds over which the last of the life went, and the sentence that says so."""

    x: float
    width: float
    legend: str


class CurveMark(Frozen):
    """The icon of a hit that took a fair share of a life: its top left corner, in viewBox units."""

    x: float
    y: float
    ability_id: int


class CurveCover(Frozen):
    """One window a press covered, as a bar under the plot. `hover` names the press."""

    x: float
    width: float
    hover: str


class CurveMoment(Frozen):
    """One instant that holds a listed row: a point to hover, and to follow to its first row.

    `x` is the point's left edge. `rows` are the rows of the table at that
    instant, in the table's own order, and each lends the point its panel.
    `label` says when it was, for a reader who hears the page.
    """

    x: float
    label: str
    rows: tuple[RecapRow, ...]


class HealthCurve(Frozen):
    """A death's health across the run-up, as coordinates the template only prints.

    A card carries None rather than an empty curve when no event of the run-up
    reported health: an axis with no line on it reads as a flat line at zero.

    `mark_legend`, `cover_legend` and `moment_legend` say what an icon, a bar
    and a point are, each "" where the curve draws none.
    """

    width: float
    height: float
    plot_x0: float
    plot_x1: float
    plot_y0: float
    plot_y1: float
    plot_height: float
    """`plot_y1 - plot_y0`, computed once so a cover window's `<rect>` needs no
    arithmetic of its own to span the plot's full height."""
    label_x: float
    tick_label_y: float
    points: tuple[CurvePoint, ...] = ()
    readings: tuple[CurveReading, ...] = ()
    ticks: tuple[CurveTick, ...] = ()
    guides: tuple[CurveGuide, ...] = ()
    reading_legend: str = ""
    line_legend: str = ""
    line_badge: Badge | None = None
    reading_badge: Badge | None = None
    zone: CurveZone | None = None
    marks: tuple[CurveMark, ...] = ()
    mark_size: float = 0.0
    mark_legend: str = ""
    covers: tuple[CurveCover, ...] = ()
    cover_y: float = 0.0
    cover_height: float = 0.0
    cover_legend: str = ""
    moments: tuple[CurveMoment, ...] = ()
    moment_width: float = 0.0
    moment_legend: str = ""


class AvailabilityRow(Frozen):
    """One saving tool at the death. `state` is "pressed", "held", "faded", "ready",
    "cooldown", "unjudged", "unseen" or, for an external alone, "dead".

    `ability_id` is None on a consumable row, which names a cooldown group
    rather than one item, so those rows carry no icon.

    `tooltip` carries what the run measured about this ability -- its
    presses, its cover, and the derived mitigation-rate gap the design's
    section 5 requires to be offered as suggestive rather than attributed --
    or None where the dying player's own aura table names no matching buff.
    """

    ability: str
    state: str
    owner: str = ""
    detail: str = ""
    ability_id: int | None = None
    tooltip: Tooltip | None = None


class AvailabilityLine(Frozen):
    """The tools of one group that stood in one state, under that state's words.

    `rows` are the group's own, their detail cut of what `label` already says.
    """

    state: str
    label: str
    rows: tuple[AvailabilityRow, ...]


class AvailabilityGroup(Frozen):
    """One of the three availability groups: own defensives, consumables, teammates' externals.

    A trimmed card lists `rows`; a full card draws `lines`, the same tools by
    state. `heading` is the title of the part of a full card the group opens,
    or "" where it continues the part before it under its own `title`.

    A group with rows carries the inferred badge. A group with none and a
    `note` is empty for one of two reasons: a spec absent from a file, which
    the tool could say nothing about at all, or — for consumables — every
    category's cooldown window reaching back before the run began, which is a
    group that was checked and still has nothing to show. Either way the note
    says why; rendering both as blank would merge them with a checked group
    that found rows in the ready state.
    """

    title: str
    heading: str = ""
    rows: tuple[AvailabilityRow, ...] = ()
    lines: tuple[AvailabilityLine, ...] = ()
    badge: Badge | None = None
    note: str = ""


class HealerLine(Frozen):
    """One other healer at one death: who, what they were doing, where their cooldowns stood.

    `summary` is the sentence after the holder: alive or dead, the run-up's
    casts by where they were aimed, and the last cast at the dying player.
    `cooldowns` reuses the availability row with states of its own --
    "pressed", "ready", "within", "unjudged" or "dead" -- and never "cooldown":
    talents shorten some, so a press within the base cooldown is stated as the
    press it was. `note` says why the list is empty when it is.
    """

    holder: str
    summary: str
    cooldowns: tuple[AvailabilityRow, ...] = ()
    note: str = ""


class HealerGroup(Frozen):
    """The Healers group on a death card.

    `badge` is measured: the lines are counted straight off the cast stream.
    `cooldown_badge` is derived, and None when no line lists a cooldown. `note`
    states the limits of both, or, with no line, that no other healer was there.
    """

    title: str = "Healers"
    lines: tuple[HealerLine, ...] = ()
    badge: Badge | None = None
    cooldown_badge: Badge | None = None
    note: str = ""


class WhatHitRow(Frozen):
    """What one ability did to the dying player over the card's seconds.

    `largest`, `taken` and `last` are shares of a life, shields included: its
    largest hit, all its hits, and those among the last of the life, "" where it
    had no part in it. `width` is how wide its bar is beside the widest row's, in
    percent. `ability_id` is None where the log named no ability, as on a
    `RecapRow`.
    """

    ability: str
    ability_id: int | None = None
    hits: int
    largest: str
    taken: str
    width: float
    last: str = ""


class WhatHitTable(Frozen):
    """What hit the dying player, the ability that took the most of the end first.

    `has_last` is whether the hits that took the last of the life are known, so
    whether the column has anything to say. `small_note` counts the abilities
    that took too little to be a row, or is "" where there is none.
    `taken_heading` heads the column of what each took and says over how long.
    """

    rows: tuple[WhatHitRow, ...] = ()
    taken_heading: str = ""
    has_last: bool = False
    small_note: str = ""
    badge: Badge | None = None


class DeathCard(Frozen):
    """One death as a recap: what killed the player, what was up, how they came back.

    Every string is formatted by the builder. `timeline_summary` labels the table
    with what it holds and `timeline_note` says why it is empty when it is.
    `timeline_unlisted` counts the heals and soaks of nothing the table leaves
    out, "" where there is none. `share_badge` qualifies the rows' shares of a
    life, and is None where no row states one.
    `health_badge` is None when no event of the run-up, listed or not, carries
    health, and `health_note` then says why. `health_curve` is None then too,
    and on the rarer condition that the line would have no length to draw, so a
    card never carries an axis with nothing on it. `came_back` is one of the
    four return lines and always carries its badge.

    `killing_blow_id` names the ability in the heading for an icon, or is None
    where the log named none. Zero is never used: the ability dictionary maps
    zero to "Unknown Ability" with a real icon file, so a zero would draw art
    beside a killing blow nobody identified.

    `death_class` is a `DeathClass` value and `class_label` its words; `speed`
    says in how many hits and over how long the last of the life went, "" where
    no speed is known. The builder always sets `class_badge`. `sentence` states
    the figures of the run-up, "" with no badge where there is none to state.
    `what_hit` is None where the table would add nothing to the heading or has
    no life to set a hit against, and on a trimmed card.

    `is_trimmed` says the run-up was not read for this card, which the page
    then draws in its shorter form.
    """

    is_trimmed: bool = False
    player: str
    class_name: str
    when: str
    killing_blow: str
    killing_blow_id: int | None = None
    death_class: str = ""
    class_label: str = ""
    speed: str = ""
    class_badge: Badge | None = None
    sentence: str = ""
    sentence_badge: Badge | None = None
    what_hit: WhatHitTable | None = None
    timeline: tuple[RecapRow, ...] = ()
    timeline_summary: str = ""
    timeline_note: str = ""
    timeline_unlisted: str = ""
    share_badge: Badge | None = None
    health_badge: Badge | None = None
    health_curve: HealthCurve | None = None
    health_note: str = ""
    came_back: str = ""
    came_back_badge: Badge | None = None
    availability: tuple[AvailabilityGroup, ...] = ()
    healers: HealerGroup | None = None
    """The other healers' side of this death, or None where the card was built without the
    roles that say who heals."""
    slug: str = ""
    """A full card's own element id, unique within the report, so that a link can open it.

    Every marker id on the card is built from it too: a recap row and the mark
    it lights on the curve share that prefix, so the script can resolve one
    from the other. A trimmed card writes neither.
    """


class Strip(Frozen):
    """Where ours sits against a sample, as percentages of the strip's width.

    The strip runs from zero to the larger of ours and the sample's highest
    value. Each field is a position on it written out, "12.5" for 12.5%, so the
    template prints a coordinate and computes none.
    """

    low: str
    """The band's left edge: the sample's lowest value."""
    width: str
    """The band's width, from the sample's lowest value to its highest."""
    median: str
    """The tick: the sample's median."""
    ours: str
    """The dot: our own figure."""


class Method(Frozen):
    """A paragraph of method a table states once, for every row that would have repeated it.

    `label` is the verdict the paragraph is about, as the row's own column
    spells it, and `text` what the findings of that verdict all said.
    """

    label: str
    text: str


class ComparisonRow(Frozen):
    """One thing the comparison measured, formatted for a table cell.

    Strings, not floats: the template decides nothing, including how a number
    is spelled. `verdict` is the branch the comparison took -- below, above,
    level or unjudged -- and is what the row is styled by; `verdict_label` is
    the same branch spelled for a reader, and is what the row's own column
    holds. A tint carries no meaning alone: a reader who cannot separate the
    two colours, or who printed the page, reads the word instead.

    `ability_id` is None for a row that is not about an ability at all -- a
    secondary stat's share of the budget is the case -- and nullable rather
    than defaulted so that every caller says which it is building. A None
    draws no icon, which is what the `ability` macro already does for any id
    the CDN could not address.

    A row of a table that draws no figure columns, or no verdict, leaves those
    strings empty. The uptime tables state their judged figure, its range and
    its sample in cells, and the reach table judges nothing.

    A row one of the player's findings is about is that finding's place on the
    page: `finding_id` is its anchor and `tooltip` its panel, with what its
    evidence lines said as the panel's note. Both are empty on a row no finding
    is about, whatever its verdict. `strip` places the row's figure against the
    sample's range, and is None on a row with no figure to place.
    """

    ability_id: int | None
    name: str
    ours: str = ""
    theirs: str = ""
    spread: str = ""
    sample: str = ""
    verdict: str
    verdict_label: str = ""
    # One string per column `ComparisonTable.cell_headings` names, in its order.
    # Descriptive only: the row's verdict is the judgement, never a cell.
    cells: tuple[str, ...] = ()
    finding_id: str = ""
    tooltip: Tooltip | None = None
    strip: Strip | None = None


class ComparisonTable(Frozen):
    """One stretch's worth of measured figures, under its own denominator.

    The caption states the denominator because a rate per minute means nothing
    to a reader who cannot see how many minutes it came from, and the three
    tables never share one.
    """

    heading: str
    caption: str
    # Drawn beside the heading: every figure of a table is a division, so derived.
    badge: Badge
    # Drawn under the caption: what the findings its rows carry all said of their
    # method, once for each distinct paragraph. Empty where no row carries one.
    methods: tuple[Method, ...] = ()
    # Whether the row's own Ours, Median, Range and Sample columns are drawn. The
    # uptime tables draw their judged figure, its range and its sample as their
    # first three cells instead, then a cell per stretch.
    figures: bool = True
    # Whether the Verdict column is drawn. The reach table judges nothing.
    judged: bool = True
    # Extra column headings after the strip's column, which itself follows
    # Verdict, or Ability where no Verdict column is drawn: on the uptime
    # tables, Overall, Range and Sample, then a stretch or a boss each. Empty
    # for every other table, whose rows then end on the strip's cell.
    cell_headings: tuple[str, ...] = ()
    rows: tuple[ComparisonRow, ...] = ()
    # Drawn under the table: what its figures mean.
    note: str = ""
    # Drawn under the note: what its figures could not include. Empty when nothing
    # was left out.
    warning: str = ""


class PlayerCard(Frozen):
    """One player's measured facts.

    `damage_rows` states damage against the group median, never as avoidable:
    the log does not record whether a hit could have been dodged, and this card
    follows the analyser that refuses that framing.

    `stats_line` states a cast count over the pull time it happened in, e.g.
    "182 casts in 31:49 of pulls · 1 death · 7 interrupts" — never a
    percentage. A player casting faster than once a second exceeds the pull
    time itself under the model this is measured with, so a share of it would
    read as more than 100% activity. Its death and interrupt counts are
    already pluralised, so nothing about this line is decided by the template.
    """

    name: str
    class_name: str
    spec: str
    colour: str
    stats_line: str
    damage_rows: tuple[LedgerRow, ...] = ()
    spell_and_talent: Section
    spell_and_talent_rows: tuple[LedgerRow, ...] = ()
    pace_rows: tuple[LedgerRow, ...] = ()
    """This raider's own damage-pace finding or its notice, raid wipes only.

    Empty on every Mythic+ and night card: neither builds a `PaceSample` per
    player, so this field stays at its default there and the two pages this
    card is shared with are unchanged.
    """
    slug: str = ""
    """This player's fragment id, unique within the report.

    Derived from the disambiguated display name and suffixed with the
    roster's own index, because two names can reduce to the same slug and a
    duplicate id would give one player another's sub-tab.
    """
    timeline: PlayerTimeline | None = None
    """This player's own run, drawn.

    `None` only on a card built without one: the builder always supplies a
    timeline, withheld when it has nothing to draw.
    """
    comparison_tables: tuple[ComparisonTable, ...] = ()
    """Every figure this player's comparison measured. A row one of the player's
    findings is about carries that finding, which `spell_and_talent_rows` then
    leaves out. Empty for a player nobody compared."""


class Header(Frozen):
    """No percentile: nothing this project fetches produces our own player's rank."""

    dungeon: str
    keystone_level: int
    affixes: tuple[str, ...] = ()
    result: str = ""


class ReferenceRecord(Frozen):
    """One candidate the comparison considered, whether or not it was used.

    Carries a link and never a figure: the findings JSON and this report are
    kept forever, and a file that tabulates other players' durations and death
    counts is the corpus the 24-hour reference cache exists to avoid.

    **The rule governs the tabulation, and one exception is ruled and narrow.**
    The run timeline's reference caption names the run it drew beside the span
    it already stated -- "one of 3 fast runs (report abc123, fight 12)". That
    is one run on one picture, not a row in a table of many, and the reader
    needs it: the extra-pack rows below the drawing name their own run, the two
    are chosen from different eligible sets, and without the name there is no
    way to tell whether they are about the same run. Ruled 2026-09-12 and
    recorded in `docs/plans/2026-09-11-report-density-and-interaction-design.md`
    §4.4.

    What the rule still forbids is unchanged: no figure may join the fields
    below, so this record cannot become that table, and no reference player is
    ever named. `test_a_reference_record_has_no_field_for_a_figure` and
    `test_the_findings_json_names_no_reference_character` hold both halves.
    """

    report_code: str
    fight_id: int
    keystone_level: int
    url: str
    axis: str
    loaded: bool = True
    reason: str = ""
    # Every query this reference needed was already on disk, so nothing was
    # fetched for it. The reference cache is shared across analyses, and this
    # is where a report that discloses every candidate discloses that too.
    from_cache: bool = False
    # Whose comparison weighed this candidate, from `slugs_by_actor`. Empty on a
    # speed candidate: the route is compared once for the run, not per player.
    player_slug: str = ""
    # The same player as `player_slug`, spelled the way the page spells them,
    # from `display_names`. Empty on a speed candidate for the same reason.
    # This is a member of our own roster, whose name every card already prints,
    # so it tabulates nothing about anybody else -- the rule this record keeps
    # is about other players' runs, and it still carries a link and no figure.
    player_name: str = ""


class Provenance(Frozen):
    report_code: str
    fight_id: int
    fetched_at: str
    # Every candidate the comparison weighed, loaded or not, in the order `_samples`
    # considered it. A link and never a figure — see `ReferenceRecord`.
    references: tuple[ReferenceRecord, ...] = ()
    withheld: tuple[str, ...] = ()
    # Methods the page relied on that a reader might dispute, stated once here
    # rather than on every card: today, how a death card's health column is built.
    methods: tuple[str, ...] = ()


class Tile(Frozen):
    """One of the key's figures at the head of the Summary tab.

    `median` and `spread` are the sample's, each a whole phrase, and both are
    empty where the run was not compared or its sample is withheld: the tile
    then shows ours alone.
    """

    value: str
    label: str
    badge: Badge
    median: str = ""
    spread: str = ""


class Said(Frozen):
    """A stretch of a note's prose: words, or one figure written out.

    A figure carries the panel that says what it is and what stands beside it,
    under `heading`, its label. Words carry neither.
    """

    text: str
    tooltip: Tooltip | None = None
    heading: str = ""


class Followed(Frozen):
    """The figure a point to work on follows, as one line under it.

    `reference` is a whole phrase: the sample's median and whose it is, or that
    the figure has none beside it. `spread` and `verdict` are empty where the
    sample or the comparison gave none, and `finding_id` where no finding states
    the figure. `strip` places the figure against its sample's range, where it
    has one, and `mark` is the direction a verdict of below or above gives it:
    "below", "above", or empty for every other verdict and for none.
    """

    label: str
    badge: Badge
    ours: str
    reference: str
    spread: str = ""
    verdict: str = ""
    finding_id: str = ""
    strip: Strip | None = None
    mark: str = ""


class Point(Frozen):
    """One thing to work on, in the order its note gave it."""

    title: str
    why: tuple[Said, ...]
    follows: Followed | None = None


class Opening(Frozen):
    """What the Summary tab opens on: the key's figures, and what the note says.

    The tiles are there with or without a note. Without one `headline` is empty,
    `summary` and `work` hold nothing, and the page opens on its tiles under the
    dungeon's name: a page orders no priority by itself.
    """

    tiles: tuple[Tile, ...] = ()
    headline: str = ""
    is_draft: bool = False
    summary: tuple[Said, ...] = ()
    work: tuple[Point, ...] = ()


class Report(Frozen):
    header: Header
    # What the Summary tab opens on. Empty where the caller gave no figures.
    opening: Opening = Opening()
    ledger_decomposition: tuple[LedgerRow, ...]
    # The biggest timed losses, in the order the findings arrived. Each equals its
    # card on another tab; the Summary renders it as a link to that card, never as
    # a second card.
    summary_pointers: tuple[LedgerRow, ...] = ()
    timeline: Timeline
    # Withheld without a speed reference, with the reason the timeline reads too. The
    # rows beneath it that need no reference — gaps, trash — still render.
    route: Section
    # Gaps, downtime, the route comparison, trash and confounds: what the route cost.
    route_rows: tuple[LedgerRow, ...] = ()
    deaths: tuple[DeathCard, ...]
    # The death costs and what a dying player still had, beneath the death cards.
    death_rows: tuple[LedgerRow, ...] = ()
    interrupts: tuple[LedgerRow, ...]
    players: tuple[PlayerCard, ...]
    # Per-player rate rows — defensive and throughput — beneath the player cards.
    group_rows: tuple[LedgerRow, ...] = ()
    # Every finding no field above claimed — a structural catch-all, not a
    # whitelist of its own. See `build_observations`.
    observations: tuple[LedgerRow, ...]
    provenance: Provenance


def all_ledger_rows(report: Report) -> Iterator[LedgerRow]:
    """Every finding row on the page, including the two nested in each player card.

    One place names the sections, so a caller cannot reach eight of the nine and
    lose the ninth in silence: a row whose ability reaches the page without
    reaching the icon resolver draws nothing and reports nothing.
    """
    yield from report.ledger_decomposition
    yield from report.summary_pointers
    yield from report.route_rows
    yield from report.death_rows
    yield from report.interrupts
    yield from report.group_rows
    yield from report.observations
    for player in report.players:
        yield from player.damage_rows
        yield from player.spell_and_talent_rows
        yield from player.pace_rows

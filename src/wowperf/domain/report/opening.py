# ABOUTME: A run page's opening: the key's figures as tiles, and what the run's note says; and
# ABOUTME: the assembly of tiles and a note every page shares. Pure: the figures hold each value.

from collections.abc import Callable, Sequence
from typing import Protocol

from wowperf.domain.comparison.measures import Verdict
from wowperf.domain.findings import Confidence
from wowperf.domain.report.figures import Figure
from wowperf.domain.report.frame import badge_for
from wowperf.domain.report.model import (
    Followed,
    Opening,
    Point,
    Said,
    Tile,
    Tooltip,
    TooltipLine,
)
from wowperf.domain.report.note import (
    Figures,
    Note,
    NoteGrammar,
    NoteStatus,
    check_figures,
    parse_note,
    pieces,
)
from wowperf.domain.report.players import VERDICT_LABELS

RUN_GRAMMAR = NoteGrammar(
    ours="in this run",
    sides={"median": "as a sample's median"},
    scope="this run",
    example="{key.time} or {key.time:median}",
)
"""A run's note: `{key}` for the run's own figure, `{key:median}` for the median of the
sample it was set beside. No word of its prose may hold a digit."""

TILES = ("key.time", "key.deaths", "key.downtime", "key.kicks")
"""The figures drawn as tiles, in the page's order: the four the key has beside the fast
runs. A run that was not compared has the first two alone."""

MARKED = (Verdict.BELOW, Verdict.ABOVE)
"""The verdicts that say a direction, which a point's line marks beside the word. Level
and the two that judge nothing point nowhere."""

NO_REFERENCE = "no reference beside it"
"""What a figure's line says where nothing was drawn to set it beside: a cost is the run's
own, and a run that was not compared has its own figures only."""


def parse_run_note(source: str, text: str) -> Note:
    """The note `text` holds, refused where it says what a run's note may not. `source` is
    the file it was read from, which every refusal names."""
    return parse_note(source, text, RUN_GRAMMAR)


def _named(figures: Sequence[Figure]) -> Figures:
    return {figure.key: {None: figure.ours, "median": figure.median} for figure in figures}


def check_note(source: str, note: Note, figures: Sequence[Figure]) -> None:
    """Refuse a note that names a figure the run does not have, or a median it was not
    given: the page would otherwise be written with a hole in a sentence."""
    check_figures(source, note, _named(figures), RUN_GRAMMAR)


def _sample(figure: Figure) -> str:
    """Whose median stands beside the figure, and how many they were. The key's own figures
    are set beside the fast runs, a player's beside the top parses."""
    kind = "fast run" if figure.key.startswith("key.") else "top parse"
    return f"{figure.sample} {kind}{'' if figure.sample == 1 else 's'}"


def _spread(figure: Figure) -> str:
    return "" if figure.low is None else f"range {figure.low} to {figure.high}"


def _verdict(figure: Figure) -> str:
    return "" if figure.verdict is None else VERDICT_LABELS[figure.verdict]


def _tile(figure: Figure) -> Tile:
    return Tile(
        value=figure.ours,
        label=figure.label,
        badge=badge_for(figure.confidence),
        median="" if figure.median is None else f"median of {_sample(figure)}: {figure.median}",
        spread=_spread(figure),
    )


def _tooltip(figure: Figure) -> Tooltip:
    """What hovering a figure in the note's prose says: ours, then what stands beside it."""
    tier = None if figure.confidence is Confidence.MEASURED else badge_for(figure.confidence)
    lines = [TooltipLine(label="This run", value=figure.ours, tier=tier)]
    if figure.median is None:
        return Tooltip(lines=tuple(lines), note=f"With {NO_REFERENCE}.")
    lines.append(TooltipLine(label=f"Median of {_sample(figure)}", value=figure.median))
    lines.append(TooltipLine(label="Range", value=f"{figure.low} to {figure.high}"))
    if figure.verdict is not None:
        lines.append(TooltipLine(label="Against the sample", value=_verdict(figure)))
    return Tooltip(lines=tuple(lines))


class Named(Protocol):
    """A figure a note may name, whichever page it is of: its key, and the label its panel
    is headed by."""

    @property
    def key(self) -> str: ...

    @property
    def label(self) -> str: ...


def opening_of[F: Named](
    tiles: Sequence[Tile],
    note: Note | None,
    figures: Sequence[F],
    named: Figures,
    grammar: NoteGrammar,
    tooltip: Callable[[F], Tooltip],
    followed: Callable[[F], Followed],
) -> Opening:
    """A page's opening, from its tiles and its note: the one assembly every page that opens
    on a note shares.

    `figures` are the page's, `named` the same figures as the note's grammar reads them, and
    `tooltip` and `followed` what the page says of one figure in a panel and under a point.
    The note has been let through by `check_figures`; without one the opening is the tiles
    alone.
    """
    if note is None:
        return Opening(tiles=tuple(tiles))
    by_key = {figure.key: figure for figure in figures}

    def said(text: str) -> tuple[Said, ...]:
        return tuple(
            Said(text=piece.text)
            if piece.key is None
            else Said(
                text=piece.text, tooltip=tooltip(by_key[piece.key]),
                heading=by_key[piece.key].label,
            )
            for piece in pieces(text, named, grammar)
        )

    return Opening(
        tiles=tuple(tiles),
        headline=note.headline,
        is_draft=note.status is NoteStatus.DRAFT,
        summary=said(note.summary),
        work=tuple(
            Point(
                title=point.title,
                why=said(point.why),
                follows=None if point.measure is None else followed(by_key[point.measure]),
            )
            for point in note.work
        ),
    )


def _followed(figure: Figure) -> Followed:
    return Followed(
        label=figure.label,
        badge=badge_for(figure.confidence),
        ours=figure.ours,
        reference=(
            NO_REFERENCE
            if figure.median is None
            else f"median of {_sample(figure)} {figure.median}"
        ),
        spread=_spread(figure),
        verdict=_verdict(figure).lower(),
        finding_id=figure.finding_id or "",
        strip=figure.strip,
        mark=figure.verdict.value if figure.verdict in MARKED else "",
    )


def build_opening(figures: Sequence[Figure], note: Note | None) -> Opening:
    """What the Summary tab opens on. `figures` are the run's, and `note` the run's note,
    which `check_note` has let through; without one the opening is the tiles alone."""
    by_key = {figure.key: figure for figure in figures}
    tiles = tuple(_tile(by_key[key]) for key in TILES if key in by_key)
    return opening_of(tiles, note, figures, _named(figures), RUN_GRAMMAR, _tooltip, _followed)

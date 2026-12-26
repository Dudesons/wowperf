# ABOUTME: A character page's opening: three counts of its runs as tiles, and what its note says.
# ABOUTME: Pure: a note names a count across the runs or its median gap, and the figures hold both.

from collections.abc import Sequence

from wowperf.domain.findings import Confidence
from wowperf.domain.report.character_figures import (
    DUNGEONS_LEFT_OUT,
    RUNS_READ,
    RUNS_TIMED,
    CharacterFigure,
)
from wowperf.domain.report.frame import badge_for
from wowperf.domain.report.model import Followed, Opening, Tile, Tooltip, TooltipLine
from wowperf.domain.report.note import Figures, Note, NoteGrammar, check_figures, parse_note
from wowperf.domain.report.opening import opening_of

CHARACTER_GRAMMAR = NoteGrammar(
    ours="across these runs",
    sides={"gap": "as a median gap"},
    scope="these runs",
    example="{runs.read} or {cast.boss.12345:gap}",
)
"""A character's note: `{key}` for a count across the runs read, `{key:gap}` for the median
gap of a row of the page's tables. No word of its prose may hold a digit."""

TILES = (RUNS_READ, RUNS_TIMED, DUNGEONS_LEFT_OUT)
"""The figures drawn as tiles, in the page's order: what was read, how much of it was
timed, and what the season holds that was not read."""

NO_GAP = "no median gap"
"""What a figure's line says where it has no gap: a count of the runs is set beside
nothing, and a row no run sat on a side of has no run to take a gap over."""


def parse_character_note(source: str, text: str) -> Note:
    """The note `text` holds, refused where it says what a character's note may not.
    `source` is the file it was read from, which every refusal names."""
    return parse_note(source, text, CHARACTER_GRAMMAR)


def _named(figures: Sequence[CharacterFigure]) -> Figures:
    return {figure.key: {None: figure.ours, "gap": figure.gap} for figure in figures}


def check_character_note(source: str, note: Note, figures: Sequence[CharacterFigure]) -> None:
    """Refuse a note that names a figure the page does not have, or the gap of one that has
    none: the page would otherwise be written with a hole in a sentence."""
    check_figures(source, note, _named(figures), CHARACTER_GRAMMAR)


def _tile(figure: CharacterFigure) -> Tile:
    return Tile(value=figure.ours, label=figure.label, badge=badge_for(figure.confidence))


def _tooltip(figure: CharacterFigure) -> Tooltip:
    """What hovering a figure in the note's prose says. A row's says the side it sits on
    and in how many runs, its median gap, and in how many runs the run's own comparison
    judged it there; a count of the runs says the count."""
    tier = None if figure.confidence is Confidence.MEASURED else badge_for(figure.confidence)
    if figure.side is None or figure.marked is None:
        return Tooltip(
            lines=(TooltipLine(label="These runs", value=figure.ours, tier=tier),),
            note=f"With {NO_GAP}.",
        )
    side = figure.side.value
    lines = [TooltipLine(label=f"Runs {side} top parses", value=figure.ours, tier=tier)]
    if figure.gap is not None:
        lines.append(TooltipLine(label="Median gap", value=figure.gap))
    lines.append(
        TooltipLine(label=f"Judged {side} by the run's own comparison", value=figure.marked)
    )
    return Tooltip(lines=tuple(lines), note="" if figure.gap is not None else f"With {NO_GAP}.")


def _followed(figure: CharacterFigure) -> Followed:
    side = "" if figure.side is None else figure.side.value
    return Followed(
        label=figure.label,
        badge=badge_for(figure.confidence),
        ours=figure.ours,
        reference=NO_GAP if figure.gap is None else f"median gap {figure.gap}",
        verdict=side,
        finding_id=figure.finding_id or "",
        mark=side,
    )


def build_character_opening(figures: Sequence[CharacterFigure], note: Note | None) -> Opening:
    """What a character page's Summary opens on. `figures` are the page's, and `note` the
    character's note, which `check_character_note` has let through; without one the opening
    is the tiles alone."""
    by_key = {figure.key: figure for figure in figures}
    tiles = tuple(_tile(by_key[key]) for key in TILES if key in by_key)
    return opening_of(
        tiles, note, figures, _named(figures), CHARACTER_GRAMMAR, _tooltip, _followed
    )

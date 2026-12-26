# ABOUTME: A night's note: where its file is, and what a note may name on a night page.
# ABOUTME: The note's own rules are the core's; the lab gives them its sides and its measures.

from collections.abc import Mapping
from pathlib import Path

from wowperf.domain.report import note as rules
from wowperf.domain.report.note import (
    Figures,
    Note,
    NoteError,
    NoteGrammar,
    NoteStatus,
    Piece,
    WorkPoint,
)
from wowperf.lab.figures import PHASE_NAME
from wowperf.lab.measures import Reading

__all__ = [
    "GRAMMAR",
    "Note",
    "NoteError",
    "NoteStatus",
    "Piece",
    "WorkPoint",
    "check_figures",
    "note_path",
    "pieces",
    "read_note",
]

GRAMMAR = NoteGrammar(
    ours="tonight",
    sides={"before": "on the night before", "kills": "from the kills"},
    scope="this night",
    example="{pull.loss} or {pull.loss:before}",
    spared=PHASE_NAME,
)
"""A night's note: `{key}` for tonight's figure, `{key:before}` for the night before's,
`{key:kills}` for the kills'. A phase's name is the one digit its prose may write."""


def note_path(directory: Path, report_code: str, encounter_id: int) -> Path:
    return directory / f"{report_code}-{encounter_id}.toml"


def read_note(path: Path, grammar: NoteGrammar = GRAMMAR) -> Note | None:
    """The note at `path`, or None where there is no such file. `grammar` is what it may name: a
    night's, unless told."""
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise NoteError(f"{path} is not valid TOML: {error}") from error
    return rules.parse_note(str(path), text, grammar)


def _figures(readings: Mapping[str, Reading]) -> Figures:
    return {
        key: {None: reading.now, "before": reading.before, "kills": reading.kills}
        for key, reading in readings.items()
    }


def check_figures(path: Path, note: Note, readings: Mapping[str, Reading]) -> None:
    """Refuse a note that names a measure the night does not have, or a figure it does not
    give: the page would otherwise be written with a hole in a sentence."""
    rules.check_figures(str(path), note, _figures(readings), GRAMMAR)


def pieces(text: str, readings: Mapping[str, Reading]) -> tuple[Piece, ...]:
    """A note's prose cut at the figures it names, each written out."""
    return rules.pieces(text, _figures(readings), GRAMMAR)

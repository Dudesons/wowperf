# ABOUTME: A raider's note: where its file is, what it may name, and whom it may not.
# ABOUTME: The note's own rules are the core's; the page it opens is handed to one person.

import re
import unicodedata
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path

from wowperf.domain.report import note as rules
from wowperf.domain.report.note import Figures, Note, NoteError, NoteGrammar, Piece
from wowperf.lab.figures import PHASE_NAME
from wowperf.lab.measures import Reading

PLAYERS = "players"
"""The directory of the raiders' notes, under the nights'."""


class OwnFigure(Reading):
    """A raider's measure over the nights, with what stands beside it: the peers' median, or the
    median of the raid's others and the kills' players added up. None where there is none."""

    peers: str | None = None
    raid: str | None = None


GRAMMAR = NoteGrammar(
    ours="tonight",
    sides={
        "before": "on the night before", "peers": "from the peers",
        "raid": "from the raid's others", "kills": "from the kills",
    },
    scope="this page",
    example="{player.deaths} or {player.deaths:before}",
    spared=PHASE_NAME,
)
"""`{key}` for the raider's figure tonight, and one side for each other figure a page has. A
phase's name is the one digit its prose may write."""


def player_note_path(directory: Path, player: str, report_code: str, encounter_id: int) -> Path:
    """Where the note is, under the `directory` of the notes. `player` is the raider's name as
    their page's own file has it."""
    return directory / PLAYERS / f"{player}-{report_code}-{encounter_id}.toml"


def _figures(readings: Mapping[str, OwnFigure]) -> Figures:
    return {
        key: {
            None: reading.now, "before": reading.before, "peers": reading.peers,
            "raid": reading.raid, "kills": reading.kills,
        }
        for key, reading in readings.items()
    }


def check_figures(path: Path, note: Note, readings: Mapping[str, OwnFigure]) -> None:
    """Refuse a note that names a measure the page does not have, or a figure it does not
    give."""
    rules.check_figures(str(path), note, _figures(readings), GRAMMAR)


def pieces(text: str, readings: Mapping[str, OwnFigure]) -> tuple[Piece, ...]:
    """A note's prose cut at the figures it names, each written out."""
    return rules.pieces(text, _figures(readings), GRAMMAR)


def with_keys(note: Note, renamed: Callable[[str], str]) -> Note:
    """The note, each measure it names under the key `renamed` gives it."""

    def prose(text: str) -> str:
        return re.sub(r"(?<=\{)[a-z0-9_.]+", lambda found: renamed(found.group()), text)

    return note.model_copy(update={
        "summary": prose(note.summary),
        "work": tuple(
            point.model_copy(update={
                "why": prose(point.why),
                "measure": None if point.measure is None else renamed(point.measure),
            })
            for point in note.work
        ),
    })


def prose_of(note: Note) -> tuple[str, ...]:
    """All that a note says."""
    return (
        note.headline, note.summary,
        *(text for point in note.work for text in (point.title, point.why)),
    )


def check_names(path: Path, texts: Iterable[str], others: Iterable[str]) -> None:
    """Refuse a note whose `texts` name one of the `others`, our raiders whom the page is not
    for. A name counts whole and with its capitals, so that a word it is part of passes."""
    said = unicodedata.normalize("NFC", "\n".join(texts))
    named = sorted(
        name for name in set(others)
        if re.search(rf"(?<!\w){re.escape(unicodedata.normalize('NFC', name))}(?!\w)", said)
    )
    if named:
        raise NoteError(
            f"{path} names {', '.join(named)}: the page is handed to one raider, and names no "
            "other of ours"
        )

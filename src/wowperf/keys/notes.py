# ABOUTME: A character's notes: where their files are, which one their page opens on.
# ABOUTME: A note's own rules are the core's; what one may name here is a figure of the page.

import re
from datetime import date
from pathlib import Path
from typing import NamedTuple

from wowperf.domain.report.note import Note, NoteError, NoteGrammar, parse_note
from wowperf.keys.people import file_stem
from wowperf.urls import CharacterRef

NOTES = "notes"
"""The directory of the notes, under the data folder: one folder a character."""

GRAMMAR = NoteGrammar(
    ours="of the character",
    sides={"best": "from the best players", "level": "from the players near their score"},
    scope="this page",
    example="{buff.195181} or {buff.195181:best}",
)
"""`{key}` is the character's figure, as their page gives it, and a side is a sample's."""

_NAMED = re.compile(r"(\d+)-(.+)-(\d{4}-\d{2}-\d{2})\.toml")


class NoteFile(NamedTuple):
    """A note's file, and what its name says: the season, the specialisation in small letters, and
    the day that divides the keys it judges from those it was drawn from."""

    path: Path
    zone_id: int
    spec: str
    day: date


def notes_folder(data_dir: Path, ref: CharacterRef) -> Path:
    return data_dir / NOTES / file_stem(ref)


def _read_name(path: Path) -> NoteFile:
    named = _NAMED.fullmatch(path.name)
    try:
        if named is None:
            raise ValueError("another form")
        return NoteFile(path, int(named[1]), named[2].casefold(), date.fromisoformat(named[3]))
    except ValueError as error:
        raise NoteError(
            f"{path}: a note is named <zone>-<specialisation>-<year>-<month>-<day>.toml, as "
            "47-blood-2027-01-02.toml: its day says which keys it judges"
        ) from error


def latest_note(folder: Path, zone_id: int, spec: str) -> NoteFile | None:
    """The latest note of one season and one specialisation, or None. Every `.toml` file there is
    a note: one whose name does not say its day is refused, or a slip would give a page without
    its note."""
    of_page = [
        one for one in map(_read_name, sorted(folder.glob("*.toml")))
        if (one.zone_id, one.spec) == (zone_id, spec.casefold())
    ]
    return max(of_page, key=lambda one: one.day, default=None)


def parse_keys_note(source: str, text: str) -> Note:
    """The note `text` holds. `source` is its file, which every refusal names."""
    return parse_note(source, text, GRAMMAR)

# ABOUTME: A night's note: the headline, the summary and the points to work on, from a TOML file.
# ABOUTME: It states no figure of its own: a digit is refused, and a measure is named in braces.

import re
import tomllib
from collections.abc import Iterator, Mapping
from enum import StrEnum
from pathlib import Path
from typing import Any

from wowperf.domain.base import Frozen
from wowperf.domain.report.narrative import lines_with_digits
from wowperf.lab.measures import Reading


class NoteError(ValueError):
    """A note says what it may not, or names a figure the night does not have. The message
    names the file, and the line where there is one to name."""


class NoteStatus(StrEnum):
    """DRAFT until the raid leader has agreed to the note, VALIDATED from then on. The lab
    reads a note and never writes one."""

    DRAFT = "draft"
    VALIDATED = "validated"


class WorkPoint(Frozen):
    """One thing to work on. `measure` is the key of the measure that will say whether it
    moved; without one, nothing will."""

    title: str
    why: str
    measure: str | None = None


class Note(Frozen):
    """What a note says, its figures still named rather than written."""

    status: NoteStatus
    headline: str
    summary: str
    work: tuple[WorkPoint, ...] = ()


class Piece(Frozen):
    """A stretch of a note's prose: words, or the figure of the measure `key` names."""

    text: str
    key: str | None = None


PLACEHOLDER = re.compile(r"\{([a-z0-9_.]+)(?::(before|kills))?\}")
"""A figure's name in a note: `{key}` for tonight's, `{key:before}` for the night before's,
`{key:kills}` for the kills'."""

PHASE_NAME = re.compile(r"\bP[1-9]\b")
"""A phase as the raid calls it: the one digit a note may write."""

FIELDS = {"status", "headline", "summary", "work"}
POINT_FIELDS = {"title", "why", "measure"}


def note_path(directory: Path, report_code: str, encounter_id: int) -> Path:
    return directory / f"{report_code}-{encounter_id}.toml"


def read_note(path: Path) -> Note | None:
    """The note at `path`, or None where there is no such file."""
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8")
        document = tomllib.loads(text)
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise NoteError(f"{path} is not valid TOML: {error}") from error
    return _note(path, text, document)


def _note(path: Path, text: str, document: dict[str, Any]) -> Note:
    _refuse_unknown(path, "the note", document, FIELDS)
    status = _text(path, "the note", document, "status")
    if status not in tuple(NoteStatus):
        raise NoteError(f'{path}: status must be "draft" or "validated", not {status!r}')
    work = document.get("work", [])
    if not isinstance(work, list) or not all(isinstance(point, dict) for point in work):
        raise NoteError(f"{path}: each point to work on must be a table, [[work]]")
    points = []
    for number, table in enumerate(work, start=1):
        where = f"point {number} of [[work]]"
        _refuse_unknown(path, where, table, POINT_FIELDS)
        points.append(
            WorkPoint(
                title=_text(path, where, table, "title"),
                why=_text(path, where, table, "why"),
                measure=_text(path, where, table, "measure") if "measure" in table else None,
            )
        )
    note = Note(
        status=NoteStatus(status),
        headline=_text(path, "the note", document, "headline"),
        summary=_text(path, "the note", document, "summary"),
        work=tuple(points),
    )
    refused = [
        f"{_place(path, text, line)}: {why}: {line.strip()}" for line, why in _refusals(note)
    ]
    if refused:
        raise NoteError("\n".join(refused))
    return note


def _prose(note: Note) -> tuple[str, ...]:
    """What may name a figure: the summary, and why each point is worked on."""
    return (note.summary, *(point.why for point in note.work))


def _refusals(note: Note) -> Iterator[tuple[str, str]]:
    """Each line of the note's prose that says what it may not, and why.

    A point's title comes back on the next night's page, where a figure of its own night
    would pass for that one's, and the headline is the page's title: neither names one."""
    titles = (note.headline, *(point.title for point in note.work))
    for text, is_title in (
        *((title, True) for title in titles), *((prose, False) for prose in _prose(note))
    ):
        lines = text.splitlines()
        unnamed = PLACEHOLDER.sub("", text)
        for number, line in enumerate((text if is_title else unnamed).splitlines()):
            if "{" in line or "}" in line:
                yield lines[number], (
                    "a headline or a title names no figure" if is_title
                    else "braces hold a measure's key, as {pull.loss} or {pull.loss:before}"
                )
        for number, _ in lines_with_digits(PHASE_NAME.sub("", unnamed)):
            yield lines[number - 1], (
                "a note states no figure of its own, it names a measure in braces"
            )


def _place(path: Path, text: str, line: str) -> str:
    """The file and the line of `text` that holds `line`, or the file alone where the line is
    written another way there, with an escape."""
    for number, raw in enumerate(text.splitlines(), start=1):
        if line in raw:
            return f"{path}, line {number}"
    return str(path)


def _refuse_unknown(path: Path, where: str, table: dict[str, Any], known: set[str]) -> None:
    unknown = sorted(set(table) - known)
    if unknown:
        raise NoteError(f"{path}: {where} has no field {', '.join(unknown)}")


def _text(path: Path, where: str, table: dict[str, Any], field: str) -> str:
    value = table.get(field)
    if not isinstance(value, str) or not value.strip():
        raise NoteError(f"{path}: {where} needs a {field}, as text")
    return value


WHEN = {None: "tonight", "before": "on the night before", "kills": "from the kills"}


def _figure(readings: Mapping[str, Reading], key: str, when: str | None) -> str | None:
    reading = readings[key]
    return {None: reading.now, "before": reading.before, "kills": reading.kills}[when]


def check_figures(path: Path, note: Note, readings: Mapping[str, Reading]) -> None:
    """Refuse a note that names a measure the night does not have, or a figure it does not
    give: the page would otherwise be written with a hole in a sentence."""
    refused = [
        f"{path}: the point « {point.title} » follows {point.measure}, no measure of this night"
        for point in note.work
        if point.measure is not None and point.measure not in readings
    ]
    for text in _prose(note):
        for named in PLACEHOLDER.finditer(text):
            key, when = named[1], named[2]
            if key not in readings:
                refused.append(f"{path}: {named[0]} names no measure of this night")
            elif _figure(readings, key, when) is None:
                refused.append(f"{path}: {named[0]} has no figure {WHEN[when]}")
    if refused:
        raise NoteError("\n".join(refused))


def pieces(text: str, readings: Mapping[str, Reading]) -> tuple[Piece, ...]:
    """A note's prose cut at the figures it names, each written out. `check_figures` has let
    the note through."""
    found: list[Piece] = []
    end = 0
    for named in PLACEHOLDER.finditer(text):
        found.append(Piece(text=text[end : named.start()]))
        found.append(Piece(text=_figure(readings, named[1], named[2]) or "", key=named[1]))
        end = named.end()
    found.append(Piece(text=text[end:]))
    return tuple(piece for piece in found if piece.text)

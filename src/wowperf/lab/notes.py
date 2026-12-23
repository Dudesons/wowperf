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
        text = path.read_text(encoding="utf-8-sig")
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
    refused = list(_refusals(path, text, note))
    if refused:
        raise NoteError("\n".join(refused))
    return note


def _prose(note: Note) -> tuple[str, ...]:
    """What may name a figure: the summary, and why each point is worked on."""
    return (note.summary, *(point.why for point in note.work))


def _refusals(path: Path, text: str, note: Note) -> Iterator[str]:
    """Each line of the note that says what it may not, named with its file and line.

    A point's title comes back on the next night's page, where a figure of its own night
    would pass for that one's, and the headline is the page's title: neither names one."""
    lines = text.splitlines()
    points = list(enumerate(note.work, start=1))
    fields = [("headline", 1, 1, note.headline, True)]
    fields += [("title", len(points), number, point.title, True) for number, point in points]
    fields += [("summary", 1, 1, note.summary, False)]
    fields += [("why", len(points), number, point.why, False) for number, point in points]
    for key, total, number, value, is_title in fields:
        for rank, line, why in _line_refusals(value, is_title):
            place = _place(lines, key, total, number, value, rank)
            where = str(path) if place is None else f"{path}, line {place}"
            yield f"{where}: {why}: {line.strip()}"


def _line_refusals(value: str, is_title: bool) -> Iterator[tuple[int, str, str]]:
    """Each line of one field's value that says what it may not, as its rank among the
    value's lines, the line itself and why. A line that holds braces is refused for them
    alone."""
    for rank, line in enumerate(value.splitlines()):
        checked = line if is_title else PLACEHOLDER.sub("", line)
        if "{" in checked or "}" in checked:
            why = (
                "a headline or a title names no figure"
                if is_title
                else "braces hold a measure's key, as {pull.loss} or {pull.loss:before}"
            )
        elif lines_with_digits(PHASE_NAME.sub("", PLACEHOLDER.sub("", line))):
            why = "a note states no figure of its own, it names a measure in braces"
        else:
            continue
        yield rank, line, why


def _place(
    lines: list[str], key: str, total: int, number: int, value: str, rank: int
) -> int | None:
    """The line of the file, counting from 1, where line `rank` of a field's value is written.

    The field's assignments are the lines that assign it, whatever the spaces around its equals
    sign. Where there are not `total` of them, no assignment can be told apart, and None is
    returned: the file alone is named. A single-line value is written on its assignment line.
    A value in triple quotes is looked for between its opening quotes and the line that closes
    them, and a line not written as it is there names the assignment line."""
    assigned = [index for index, line in enumerate(lines) if re.match(rf"\s*{key}\s*=", line)]
    if len(assigned) != total:
        return None
    start = assigned[number - 1]
    opening = lines[start].split("=", 1)[1].lstrip()
    quote = opening[:3]
    if quote not in ('"""', "'''"):
        return start + 1
    if quote in opening[3:]:
        close = start
    else:
        close = next((i for i in range(start + 1, len(lines)) if quote in lines[i]), len(lines) - 1)
    found = _written_places(lines, value.splitlines(), start, close + 1)[rank]
    return (start if found is None else found) + 1


def _written_places(lines: list[str], written: list[str], start: int, end: int) -> list[int | None]:
    """The index of each of a field's lines within `lines[start:end]`, in order. Each line is
    looked for after the line before it, so two lines that are alike, or one inside the other,
    keep their own places. A line not written as it is in the file has none."""
    places: list[int | None] = []
    cursor = start
    for line in written:
        found = None
        if line.strip():
            found = next((index for index in range(cursor, end) if line in lines[index]), None)
        places.append(found)
        if found is not None:
            cursor = found + 1
    return places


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
    the note through; a figure the night does not give is still refused here, never written
    as a gap."""
    found: list[Piece] = []
    end = 0
    for named in PLACEHOLDER.finditer(text):
        figure = _figure(readings, named[1], named[2])
        if figure is None:
            raise NoteError(f"{named[0]} has no figure {WHEN[named[2]]}")
        found.append(Piece(text=text[end : named.start()]))
        found.append(Piece(text=figure, key=named[1]))
        end = named.end()
    found.append(Piece(text=text[end:]))
    return tuple(piece for piece in found if piece.text)

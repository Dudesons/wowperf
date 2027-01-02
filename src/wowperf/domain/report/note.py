# ABOUTME: A note: a headline, a summary and points to work on, read from the text of a TOML file.
# ABOUTME: It states no figure of its own: a digit is refused, and a figure is named in braces.

import re
import tomllib
from collections.abc import Iterator, Mapping
from enum import StrEnum
from typing import Any

from wowperf.domain.base import Frozen
from wowperf.domain.report.narrative import lines_with_digits


class NoteError(ValueError):
    """A note says what it may not, or names a figure its page does not have. The message
    names the file, and the line where there is one to name."""


class NoteStatus(StrEnum):
    """DRAFT until the note's reader has agreed to it, VALIDATED from then on. A command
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
    """A stretch of a note's prose: words, or the figure of the measure `key` names, which is our
    own where `side` is None."""

    text: str
    key: str | None = None
    side: str | None = None


class NoteGrammar(Frozen):
    """What a note may name on one kind of page, as that page's command declares it.

    `{key}` is our own figure, and `ours` the words a refusal names it by. `sides` holds every
    other figure a key has, by the word written after the colon, `{key:side}`, with the words
    a refusal names that one by. `scope` is what the note is about and `example` the braces a
    refusal shows. `spared` matches the words that may hold a digit, where there are any."""

    ours: str
    sides: Mapping[str, str]
    scope: str
    example: str
    spared: re.Pattern[str] | None = None


Figures = Mapping[str, Mapping[str | None, str | None]]
"""Each key a note may name, with its figure on every side, written out: ours under None.
A side with nothing to show holds None, or is not there."""

FIELDS = {"status", "headline", "summary", "work"}
POINT_FIELDS = {"title", "why", "measure"}


def _placeholder(grammar: NoteGrammar) -> re.Pattern[str]:
    """A figure's name in a note: `{key}` for ours, `{key:side}` for one of the grammar's
    sides. A side the grammar does not hold makes no placeholder, and its braces are refused;
    a grammar with no side takes nothing after a colon, not even nothing."""
    sides = "|".join(re.escape(side) for side in grammar.sides) or "(?!)"
    return re.compile(r"\{([a-z0-9_.]+)(?::(" + sides + r"))?\}")


def _states_a_figure(prose: str, grammar: NoteGrammar) -> bool:
    spared = prose if grammar.spared is None else grammar.spared.sub("", prose)
    return bool(lines_with_digits(spared))


def parse_note(source: str, text: str, grammar: NoteGrammar) -> Note:
    """The note `text` holds. `source` is the file it was read from, which every refusal
    names."""
    try:
        document = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise NoteError(f"{source} is not valid TOML: {error}") from error
    _refuse_unknown(source, "the note", document, FIELDS)
    status = _text(source, "the note", document, "status")
    if status not in tuple(NoteStatus):
        raise NoteError(f'{source}: status must be "draft" or "validated", not {status!r}')
    work = document.get("work", [])
    if not isinstance(work, list) or not all(isinstance(point, dict) for point in work):
        raise NoteError(f"{source}: each point to work on must be a table, [[work]]")
    points = []
    for number, table in enumerate(work, start=1):
        where = f"point {number} of [[work]]"
        _refuse_unknown(source, where, table, POINT_FIELDS)
        points.append(
            WorkPoint(
                title=_text(source, where, table, "title"),
                why=_text(source, where, table, "why"),
                measure=_text(source, where, table, "measure") if "measure" in table else None,
            )
        )
    note = Note(
        status=NoteStatus(status),
        headline=_text(source, "the note", document, "headline"),
        summary=_text(source, "the note", document, "summary"),
        work=tuple(points),
    )
    refused = list(_refusals(source, text, note, grammar))
    if refused:
        raise NoteError("\n".join(refused))
    return note


def _prose(note: Note) -> tuple[str, ...]:
    """What may name a figure: the summary, and why each point is worked on."""
    return (note.summary, *(point.why for point in note.work))


def _refusals(source: str, text: str, note: Note, grammar: NoteGrammar) -> Iterator[str]:
    """Each line of the note that says what it may not, named with its file and line.

    A point's title comes back on a later page, where a figure of its own page would pass
    for that one's, and the headline is the page's title: neither names one."""
    lines = text.splitlines()
    points = list(enumerate(note.work, start=1))
    fields = [("headline", 1, 1, note.headline, True)]
    fields += [("title", len(points), number, point.title, True) for number, point in points]
    fields += [("summary", 1, 1, note.summary, False)]
    fields += [("why", len(points), number, point.why, False) for number, point in points]
    for key, total, number, value, is_title in fields:
        for rank, line, why in _line_refusals(value, is_title, grammar):
            place = _place(lines, key, total, number, value, rank)
            where = source if place is None else f"{source}, line {place}"
            yield f"{where}: {why}: {line.strip()}"


def _line_refusals(
    value: str, is_title: bool, grammar: NoteGrammar
) -> Iterator[tuple[int, str, str]]:
    """Each line of one field's value that says what it may not, as its rank among the
    value's lines, the line itself and why. A line that holds braces is refused for them
    alone."""
    placeholder = _placeholder(grammar)
    for rank, line in enumerate(value.splitlines()):
        checked = line if is_title else placeholder.sub("", line)
        if "{" in checked or "}" in checked:
            why = (
                "a headline or a title names no figure"
                if is_title
                else f"braces hold a measure's key, as {grammar.example}"
            )
        elif _states_a_figure(placeholder.sub("", line), grammar):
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


def _refuse_unknown(source: str, where: str, table: dict[str, Any], known: set[str]) -> None:
    unknown = sorted(set(table) - known)
    if unknown:
        raise NoteError(f"{source}: {where} has no field {', '.join(unknown)}")


def _text(source: str, where: str, table: dict[str, Any], field: str) -> str:
    value = table.get(field)
    if not isinstance(value, str) or not value.strip():
        raise NoteError(f"{source}: {where} needs a {field}, as text")
    return value


def _side(grammar: NoteGrammar, side: str | None) -> str:
    return grammar.ours if side is None else grammar.sides[side]


def check_figures(source: str, note: Note, figures: Figures, grammar: NoteGrammar) -> None:
    """Refuse a note that names a measure its page does not have, or a figure it does not
    give: the page would otherwise be written with a hole in a sentence."""
    refused = [
        f"{source}: the point « {point.title} » follows {point.measure}, "
        f"no measure of {grammar.scope}"
        for point in note.work
        if point.measure is not None and point.measure not in figures
    ]
    for text in _prose(note):
        for named in _placeholder(grammar).finditer(text):
            key, side = named[1], named[2]
            if key not in figures:
                refused.append(f"{source}: {named[0]} names no measure of {grammar.scope}")
            elif figures[key].get(side) is None:
                refused.append(f"{source}: {named[0]} has no figure {_side(grammar, side)}")
    if refused:
        raise NoteError("\n".join(refused))


def pieces(text: str, figures: Figures, grammar: NoteGrammar) -> tuple[Piece, ...]:
    """A note's prose cut at the figures it names, each written out. `check_figures` has let
    the note through; a figure the page does not give is still refused here, never written
    as a gap."""
    found: list[Piece] = []
    end = 0
    for named in _placeholder(grammar).finditer(text):
        figure = figures[named[1]].get(named[2])
        if figure is None:
            raise NoteError(f"{named[0]} has no figure {_side(grammar, named[2])}")
        found.append(Piece(text=text[end : named.start()]))
        found.append(Piece(text=figure, key=named[1], side=named[2]))
        end = named.end()
    found.append(Piece(text=text[end:]))
    return tuple(piece for piece in found if piece.text)

# The Mythic+ opening, slice 1a: the note's rules move to the core — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Put the rules of a note — what it may say, what it is refused for, how its prose is cut at the figures it names — in the core's domain, so that a run page can read a note later, and leave the raid lab reading its own notes through them with nothing changed for its reader.

**Architecture:** A new pure module, `src/wowperf/domain/report/note.py`, holds the note's types, its parsing from text, its refusals, `check_figures` and `pieces`. What differs from one kind of page to another is data the caller hands in: a `NoteGrammar` (the sides a figure has, the words a refusal uses, the words that may hold a digit) and the figures themselves, as a mapping from key to side to text. `src/wowperf/lab/notes.py` shrinks to the lab's grammar, the file's path, the file's reading, and two thin wrappers that turn the lab's `Reading`s into that mapping.

**Tech Stack:** Python 3.12, uv, pydantic (the domain's `Frozen`), `tomllib`, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-24-mplus-opening-design.md`, §6 (« The move ») and §10 item 1 (a). This is a refactoring: it changes no behaviour. Slice 1b (the figures) is its own plan, `2026-12-25-mplus-opening-1b-figures-plan.md`, and neither waits on the other. The test counts below are those of `main` at `40ab68d5`; if `main` has moved, compare by difference.

**How this plan was checked:** the move was built in a throwaway copy of the repository, and the code below is copied from it by a script, not retyped.

- The lab's 51 tests of the note pass with their file untouched, and so do the other 105 that read a note or a boundary (`test_night_opening`, `test_opening_model`, `test_opening_page`, `test_skills`, `test_boundaries`, `test_narrative`).
- The whole offline suite passed with the move and the core's twelve new tests: 5,677 tests, against 5,665 on `main`. The lab's two new tests were written after that run and pass in their file, which makes the 5,679 of Task 3.
- The lint and the types are clean.
- 21 one-line defects were made in turn, 14 in the new module and 7 in the lab's: a side the grammar lacks taken as a placeholder, a digit spared that should not be, a figure read from the wrong side, a missing figure written as a gap, the lab's kills read from the night before. The tests noticed 20 at first. The one missed — the lab's grammar given a side that is not a night's — had no test on `main` either, and is why Task 1 exists; with it, all 21 are noticed.
- Three real night pages were written before and after from a copy of the owner's database, offline: each of the three nights whose note is validated. The three pages (2.4 to 2.6 MB) and their three `measures.json` files are the same bytes.
- The first run of the new tests found one defect in the first draft, kept below as a test: a grammar with no side took `{key:}` as a placeholder.
- Not done: the end-to-end tests were not run, since they spend quota. The boss page was not written again: it reads no note.

## Conflicts found

Each is a place where the design and the code disagree, or where the design leaves a choice open. The plan picks one side and says why.

1. **« `lab/notes.py` keeps `note_path` and its lookup over `Reading` » (§6).** It keeps `read_note` too. Reading a file is I/O, which nothing under `domain/` does; the core's function takes the file's text and the name to call it by in a refusal.
2. **« The lab's tests pass unchanged » (§6).** They import nine names from `wowperf.lab.notes`. For the file to stay as it is, `lab/notes.py` names the core's types in its `__all__` and keeps `check_figures` and `pieces` under their signatures, as wrappers of three lines. `lab/night.py` and `lab/opening_model.py` keep their imports and are not touched.
3. **« The wording that names a side in a refusal » (§6)** is not all a refusal says that is the lab's. Two refusals also say « this night », and one shows a lab key as its example, `{pull.loss:before}`. The grammar carries those two as well, `scope` and `example`. The word « measure » stays in every refusal on both stacks: it is the name of the note's own field.
4. **« The words that may hold a digit » (§6)** are given as a compiled pattern, `spared`, and the lab hands its `PHASE_NAME`. `lab/figures.py` keeps `states_a_figure`, which the glossary still uses; both read the one `lines_with_digits` and the one `PHASE_NAME`.
5. **The module's `PLACEHOLDER` constant goes.** The pattern is built from the grammar's sides at each use. Nothing outside `lab/notes.py` read it.
6. **A key's alphabet stays `[a-z0-9_.]`.** Slice 1b keeps its keys inside it, and says so in its own plan.
7. **« Checked on the real ones under `out/lab/` » (§6).** Nothing is written under `out/lab/` or `lab-data/` without the owner's yes. Task 3 writes the pages to a scratch folder, from a copy of the database.
8. **One test of the lab is added, none is changed.** It pins that a night's note has the night before and the kills and no other side, which the move turns from a pattern into data (Task 1).

## Global Constraints

- **The domain layer performs no I/O**: `domain/report/note.py` imports nothing that reads a file, and takes text. `tests/test_boundaries.py` reads its imports.
- **The core never imports the lab.** The new module imports `wowperf.domain` only.
- **A refactoring changes no behaviour**: every refusal the lab prints keeps its text to the character, and `tests/lab/test_notes.py` keeps every test it has.
- **The pages `lab night` writes are the same bytes before and after.**
- **Never write under `lab-data/` or `out/lab/`**: Task 3 works on a copy, in a scratch folder outside the repository.
- **No real name** in a test, a commit or the pull request: the fixtures' names are `Emberkin`, `Stonewake`, `Bríala`, `Кириллица`. The pages Task 3 writes hold real names and stay in the scratch folder.
- English for code, comments, tests, commits and the pull request. Commit messages in plain ASCII, no `feat:` prefix, the body saying why.
- `uv` is the only toolchain. Never `--no-verify`.
- One pull request, two commits (Tasks 1 and 2). Task 3 commits nothing.

## File structure

| File | Change | Responsibility after |
| --- | --- | --- |
| `src/wowperf/domain/report/note.py` | Create | A note's types, its parsing from text, its refusals, `check_figures`, `pieces`; the `NoteGrammar` and `Figures` its callers hand in |
| `src/wowperf/lab/notes.py` | Rewrite | The lab's grammar, a note's path, a note's reading from its file, the lookup over `Reading` |
| `tests/domain/report/test_note.py` | Create | The rules under a grammar that is not the lab's |
| `tests/lab/test_notes.py` | Add one test | The lab's grammar, through the lab's wrappers |
| `CLAUDE.md` | One sentence | Where the refusal lives |

---

### Task 1: Pin the sides a night's note has

Before the move, the sides a note may name are a pattern in `lab/notes.py`; after it, they are a table the lab hands to the core. Nothing on `main` says that a side of another page is refused in a night's note. This test does, and it passes before the move as after.

**Files:**
- Test: `tests/lab/test_notes.py` (after `test_a_misspelt_placeholder_is_refused_once_for_its_braces`)

**Interfaces:**
- Consumes: `written`, `WHOLE`, `read_note`, `NoteError` — all in that test file today.
- Produces: nothing a later task calls.

- [ ] **Step 1: The state before**

Run: `uv run pytest tests/lab/test_notes.py tests/lab/test_night_opening.py tests/lab/test_opening_model.py tests/lab/test_opening_page.py tests/test_skills.py tests/test_boundaries.py tests/domain/report/test_narrative.py -q`
Expected: `156 passed`.

- [ ] **Step 2: Write the real pages as they are today**

`<scratch>` is a folder outside the repository. Copy the database and the notes, then write the page of every night that has a note:

```bash
mkdir -p <scratch>/lab-data
cp lab-data/lab.duckdb <scratch>/lab-data/
cp -r lab-data/notes <scratch>/lab-data/
for note in <scratch>/lab-data/notes/*.toml; do
  code=$(basename "$note" .toml); code=${code%-*}
  uv run wowperf lab night "$code" --data-dir <scratch>/lab-data --out <scratch>/before
done
```

Expected: one `page written to …` line per note, and under `<scratch>/before` one `.html` and one `.measures.json` per note. The file name of a note is `<report code>-<encounter id>.toml`; a report with notes for two bosses needs `--boss` and is written twice. On 25 December the folder held three notes, one boss each.

- [ ] **Step 3: Write the test**

In `tests/lab/test_notes.py`, after `test_a_misspelt_placeholder_is_refused_once_for_its_braces`:

```python
@pytest.mark.parametrize("side", ["median", "gap"])
def test_a_side_of_another_kind_of_page_is_not_a_night_s(tmp_path: Path, side: str) -> None:
    path = written(
        tmp_path, WHOLE.replace("{eggs.lost.2:before}", "{eggs.lost.2:" + side + "}")
    )

    with pytest.raises(NoteError, match=re.escape("braces hold a measure's key")):
        read_note(path)
```

- [ ] **Step 4: Run it**

Run: `uv run pytest tests/lab/test_notes.py -q`
Expected: `53 passed`. It passes today: the lab's pattern takes `before` and `kills` alone. It is here so that Task 2 cannot widen the lab's sides unseen.

- [ ] **Step 5: Commit**

```bash
git add tests/lab/test_notes.py
git commit -F <a file holding the message below>
```

```
Pin the sides a night's note may name

A night's note names tonight's figure, the night before's and the
kills'. That is a pattern today and becomes a table once the note's
rules move to the core, where a run's note will have a side of its own.
Nothing said that a night's note refuses one.
```

---

### Task 2: Move the note's rules to the core

**Files:**
- Create: `src/wowperf/domain/report/note.py`
- Create: `tests/domain/report/test_note.py`
- Rewrite: `src/wowperf/lab/notes.py`
- Modify: `CLAUDE.md` (the paragraph on the lab's note, « `notes.py` refuses one that does. »)

**Interfaces:**
- Consumes: `wowperf.domain.base.Frozen`; `wowperf.domain.report.narrative.lines_with_digits(text) -> tuple[tuple[int, str], ...]`; `wowperf.lab.figures.PHASE_NAME`; `wowperf.lab.measures.Reading` with its `now`, `before` and `kills`.
- Produces, in `wowperf.domain.report.note`:
  - `NoteError(ValueError)`, `NoteStatus` (`DRAFT`, `VALIDATED`), `WorkPoint(title, why, measure=None)`, `Note(status, headline, summary, work=())`, `Piece(text, key=None)` — as they are in `lab/notes.py` today;
  - `NoteGrammar(ours: str, sides: Mapping[str, str], scope: str, example: str, spared: re.Pattern[str] | None = None)`;
  - `Figures = Mapping[str, Mapping[str | None, str | None]]` — key, then side (ours under `None`), then the figure as text;
  - `parse_note(source: str, text: str, grammar: NoteGrammar) -> Note`;
  - `check_figures(source: str, note: Note, figures: Figures, grammar: NoteGrammar) -> None`;
  - `pieces(text: str, figures: Figures, grammar: NoteGrammar) -> tuple[Piece, ...]`.
- Keeps, in `wowperf.lab.notes`, under the signatures of today: `note_path(directory, report_code, encounter_id) -> Path`, `read_note(path) -> Note | None`, `check_figures(path, note, readings) -> None`, `pieces(text, readings) -> tuple[Piece, ...]`, and the names `Note`, `NoteError`, `NoteStatus`, `Piece`, `WorkPoint`. Adds `GRAMMAR`.

Slice 1c will give `analyze --note` a grammar of its own, `sides={"median": …}`, and build its `Figures` from the `Figure`s of slice 1b. Nothing of that is written here.

- [ ] **Step 1: Write the core's tests**

Create `tests/domain/report/test_note.py`:

```python
# ABOUTME: A note's rules under a grammar that is not the lab's: its sides, its words, its digits.
# ABOUTME: The lab's own grammar is exercised by tests/lab/test_notes.py, through its wrappers.

import re

import pytest

from wowperf.domain.report.note import (
    Figures,
    Note,
    NoteError,
    NoteGrammar,
    NoteStatus,
    Piece,
    WorkPoint,
    check_figures,
    parse_note,
    pieces,
)

RUN = NoteGrammar(
    ours="in this run",
    sides={"median": "among the fast runs"},
    scope="this run",
    example="{key.time} or {key.time:median}",
)

WHOLE = '''status = "draft"
headline = "The time went inside the pulls"
summary = "The key took {key.time}, against {key.time:median}."

[[work]]
title = "Fewer deaths on trash"
why = "{key.deaths} deaths, where the fast runs have {key.deaths:median}."
measure = "key.deaths"
'''

FIGURES: Figures = {
    "key.time": {None: "31:04", "median": "27:40"},
    "key.deaths": {None: "nine", "median": None},
    "key.kicks": {None: "a dozen"},
}


def test_a_note_is_read_from_text_and_its_figures_are_still_named() -> None:
    assert parse_note("note.toml", WHOLE, RUN) == Note(
        status=NoteStatus.DRAFT,
        headline="The time went inside the pulls",
        summary="The key took {key.time}, against {key.time:median}.",
        work=(
            WorkPoint(
                title="Fewer deaths on trash",
                why="{key.deaths} deaths, where the fast runs have {key.deaths:median}.",
                measure="key.deaths",
            ),
        ),
    )


def test_text_that_is_not_toml_is_refused_by_its_source_s_name() -> None:
    with pytest.raises(NoteError, match=r"^note\.toml is not valid TOML"):
        parse_note("note.toml", "status = ", RUN)


def test_a_side_the_grammar_does_not_hold_is_refused_for_its_braces() -> None:
    text = WHOLE.replace("{key.time:median}", "{key.time:kills}")

    with pytest.raises(NoteError) as refused:
        parse_note("note.toml", text, RUN)

    assert str(refused.value) == (
        "note.toml, line 3: braces hold a measure's key, as {key.time} or {key.time:median}: "
        "The key took {key.time}, against {key.time:kills}."
    )


def test_a_grammar_with_no_side_takes_the_bare_key_and_refuses_a_colon() -> None:
    alone = NoteGrammar(ours="here", sides={}, scope="this page", example="{key.time}")
    bare = WHOLE.replace(", against {key.time:median}", "").replace(
        ", where the fast runs have {key.deaths:median}", ""
    )

    assert parse_note("note.toml", bare, alone).summary == "The key took {key.time}."
    with pytest.raises(NoteError, match=re.escape("as {key.time}: The key took {key.time:}.")):
        parse_note("note.toml", bare.replace("{key.time}", "{key.time:}"), alone)


def test_a_digit_is_refused_unless_the_grammar_spares_its_word() -> None:
    text = WHOLE.replace("The key took", "In P2 the key took")
    sparing = RUN.model_copy(update={"spared": re.compile(r"\bP[1-9]\b")})

    assert parse_note("note.toml", text, sparing).summary.startswith("In P2")
    with pytest.raises(NoteError) as refused:
        parse_note("note.toml", text, RUN)

    assert str(refused.value) == (
        "note.toml, line 3: a note states no figure of its own, it names a measure in braces: "
        "In P2 the key took {key.time}, against {key.time:median}."
    )


def test_a_spared_word_spares_no_other_digit() -> None:
    sparing = RUN.model_copy(update={"spared": re.compile(r"\bP[1-9]\b")})

    with pytest.raises(NoteError, match="states no figure of its own"):
        parse_note("note.toml", WHOLE.replace("The key took", "In P2, 3 deaths and"), sparing)


def test_a_figure_the_page_lacks_is_refused_in_the_grammar_s_words() -> None:
    note = parse_note("note.toml", WHOLE.replace("{key.time}", "{key.route}"), RUN)

    with pytest.raises(NoteError) as refused:
        check_figures("note.toml", note, FIGURES, RUN)

    assert str(refused.value).splitlines() == [
        "note.toml: {key.route} names no measure of this run",
        "note.toml: {key.deaths:median} has no figure among the fast runs",
    ]


def test_a_point_that_follows_no_measure_of_the_page_is_refused() -> None:
    note = parse_note("note.toml", WHOLE.replace('"key.deaths"', '"key.route"'), RUN)

    with pytest.raises(NoteError, match="« Fewer deaths on trash » follows key.route, "
                       "no measure of this run"):
        check_figures("note.toml", note, FIGURES, RUN)


def test_a_side_a_key_does_not_carry_is_a_figure_it_does_not_give() -> None:
    note = parse_note("note.toml", WHOLE.replace("{key.time:median}", "{key.kicks:median}"), RUN)

    with pytest.raises(NoteError, match=re.escape("{key.kicks:median} has no figure among")):
        check_figures("note.toml", note, FIGURES, RUN)


def test_a_note_whose_figures_the_page_has_goes_through() -> None:
    whole = {**FIGURES, "key.deaths": {None: "nine", "median": "four"}}

    check_figures("note.toml", parse_note("note.toml", WHOLE, RUN), whole, RUN)


def test_prose_is_cut_at_its_figures_each_from_its_own_side() -> None:
    assert pieces("The key took {key.time}, against {key.time:median}.", FIGURES, RUN) == (
        Piece(text="The key took "),
        Piece(text="31:04", key="key.time"),
        Piece(text=", against "),
        Piece(text="27:40", key="key.time"),
        Piece(text="."),
    )


def test_our_own_missing_figure_is_named_by_the_grammar_s_word_for_ours() -> None:
    with pytest.raises(NoteError, match=re.escape("{key.time} has no figure in this run")):
        pieces("It took {key.time}.", {"key.time": {None: None}}, RUN)
```

- [ ] **Step 2: See them fail**

Run: `uv run pytest tests/domain/report/test_note.py -q`
Expected: an error at collection, `ModuleNotFoundError: No module named 'wowperf.domain.report.note'`.

- [ ] **Step 3: Write the core's module**

Create `src/wowperf/domain/report/note.py`. From `class NoteError` to `_text`, the body is today's `lab/notes.py` with `path: Path` turned into `source: str`, the grammar handed down, and every refusal that named the lab's night or its sides reading those words from it; `_place` and `_written_places` are moved as they are.

```python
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
    """A stretch of a note's prose: words, or the figure of the measure `key` names."""

    text: str
    key: str | None = None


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
        found.append(Piece(text=figure, key=named[1]))
        end = named.end()
    found.append(Piece(text=text[end:]))
    return tuple(piece for piece in found if piece.text)
```

- [ ] **Step 4: See the core's tests pass**

Run: `uv run pytest tests/domain/report/test_note.py -q`
Expected: `12 passed`.

- [ ] **Step 5: Rewrite the lab's module**

Replace the whole of `src/wowperf/lab/notes.py` with:

```python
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


def read_note(path: Path) -> Note | None:
    """The note at `path`, or None where there is no such file."""
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise NoteError(f"{path} is not valid TOML: {error}") from error
    return rules.parse_note(str(path), text, GRAMMAR)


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
```

The comments the old file held are in the core's module now, on the code they describe. `__all__` is what lets `tests/lab/` and `lab/night.py` keep importing the types from here; without it the lint reports them as unused imports.

- [ ] **Step 6: See the lab's tests pass, untouched**

Run: `uv run pytest tests/lab/test_notes.py tests/lab/test_night_opening.py tests/lab/test_opening_model.py tests/lab/test_opening_page.py tests/test_skills.py tests/test_boundaries.py tests/domain/report/test_narrative.py tests/domain/report/test_note.py -q`
Expected: `170 passed`: the 156 of Task 1, its two, and the core's twelve.

Run: `git status --short tests/`
Expected: `?? tests/domain/report/test_note.py` and nothing else: no test of the lab changed in this task.

- [ ] **Step 7: Say where the refusal lives**

In `CLAUDE.md`, in the paragraph on the lab's note, replace:

```
note names a measure in braces and states no figure itself, as the narrative of a run does not;
`notes.py` refuses one that does.
```

with:

```
note names a measure in braces and states no figure itself, as the narrative of a run does not.
The rules are the core's, `domain/report/note.py`, which refuses one that does; `lab/notes.py`
gives them the sides a night has, and reads the file.
```

- [ ] **Step 8: Lint, types, and the lab's whole suite**

Run: `uv run ruff check .` — Expected: `All checks passed!`
Run: `uv run mypy` — Expected: `Success: no issues found in 494 source files`, two more than today.
Run: `uv run pytest tests/lab tests/domain/report tests/test_boundaries.py tests/test_skills.py -q` — Expected: all pass.

- [ ] **Step 9: Commit**

```bash
git add src/wowperf/domain/report/note.py src/wowperf/lab/notes.py tests/domain/report/test_note.py CLAUDE.md
git commit -F <a file holding the message below>
```

```
Move the note's rules to the core's domain

A run page will open on a note as a night page of the lab does. What a
note may say, what it is refused for and how its prose is cut at the
figures it names are the same on both; what differs is which sides a
figure has and what a refusal calls them. The rules go to the core,
and each kind of page hands them a grammar and its figures.

The lab keeps its file's path, its reading, and the lookup over its
measures. No refusal changes a character, and the pages lab night
writes are the same bytes.
```

---

### Task 3: The whole suite, and the real pages

Nothing is committed in this task.

- [ ] **Step 1: The whole offline suite**

Run: `uv run pytest -q`
Expected: `5679 passed, 29 deselected`, in about six minutes: 14 more than `main`. The 29 are the end-to-end tests, which are not run.

- [ ] **Step 2: Write the real pages again**

```bash
for note in <scratch>/lab-data/notes/*.toml; do
  code=$(basename "$note" .toml); code=${code%-*}
  uv run wowperf lab night "$code" --data-dir <scratch>/lab-data --out <scratch>/after
done
```

- [ ] **Step 3: Compare them**

```bash
for file in <scratch>/before/*; do
  cmp "$file" "<scratch>/after/$(basename "$file")" && echo "same $(basename "$file" | cut -c18-)"
done
```

Expected: one `same` line per file, pages and `measures.json` alike, and no line from `cmp`. A page that differs is a defect of the move: find the refusal or the piece that changed before going further. The `cut` keeps the report's code out of the terminal's output; a page's own content is never printed.

- [ ] **Step 4: Report**

In the pull request's description: the counts of Steps 1 and 3, the sizes of the pages compared, that the end-to-end tests were not run, and Conflict 3 — the grammar carries two things the design did not list, `scope` and `example` — for the owner to read.

## What comes next, and is not in this plan

- **Slice 1b**, the figures, in its own plan.
- **Slice 1c**: `--note` on `analyze`, with a grammar whose one side is `median`, and its `Figures` built from the figures of 1b. It waits on the second slice of the common base, since it writes a template.

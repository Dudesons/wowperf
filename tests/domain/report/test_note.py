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
        Piece(text="27:40", key="key.time", side="median"),
        Piece(text="."),
    )


def test_our_own_missing_figure_is_named_by_the_grammar_s_word_for_ours() -> None:
    with pytest.raises(NoteError, match=re.escape("{key.time} has no figure in this run")):
        pieces("It took {key.time}.", {"key.time": {None: None}}, RUN)

# ABOUTME: Behaviour tests for a character page's opening: three counts as tiles, and its note.
# ABOUTME: A note names a count across the runs or its median gap, and states no figure itself.

import pytest

from wowperf.domain.comparison.measures import Verdict
from wowperf.domain.findings import Confidence
from wowperf.domain.report.character_figures import CharacterFigure
from wowperf.domain.report.character_opening import (
    CHARACTER_GRAMMAR,
    NO_GAP,
    build_character_opening,
    check_character_note,
    parse_character_note,
)
from wowperf.domain.report.model import Badge, Opening, Said, Tile, TooltipLine
from wowperf.domain.report.note import Note, NoteError

DERIVED = Badge(label="derived", tint="badge-derived")
MEASURED = Badge(label="measured", tint="badge-measured")


def a_count(key: str, label: str, ours: str) -> CharacterFigure:
    return CharacterFigure(key=key, label=label, ours=ours, confidence=Confidence.MEASURED)


READ = a_count("runs.read", "Runs read", "8")
TIMED = a_count("runs.timed", "Runs timed", "7")
LEFT_OUT = a_count("dungeons.left_out", "Dungeons left out", "1")
STRIKE = CharacterFigure(
    key="cast.boss.433895",
    label="Vampiric Strike, casts a minute on bosses: runs below top parses",
    ours="8 of 8 runs", gap="32%", confidence=Confidence.DERIVED,
    finding_id="character.direction.boss.433895", side=Verdict.BELOW, marked="5 of 8 runs",
)
PLAGUE = CharacterFigure(
    key="debuff.55078",
    label="Blood Plague, uptime on enemies: runs above top parses",
    ours="5 of 7 runs", gap="12 points", confidence=Confidence.DERIVED,
    finding_id="character.repeat.compare.uptime.debuff.55078", side=Verdict.ABOVE,
    marked="4 of 7 runs",
)
SHARED = CharacterFigure(
    key="debuff.1", label="Mortal Wounds, uptime on enemies: runs below top parses",
    ours="0 of 0 runs", confidence=Confidence.DERIVED,
    finding_id="character.repeat.compare.uptime.debuff.1", side=Verdict.BELOW,
    marked="0 of 0 runs",
)
# Not in the page's order: the tiles are picked by key, never by where they stand.
FIGURES = (PLAGUE, LEFT_OUT, STRIKE, TIMED, SHARED, READ)

NOTE = """\
status = "draft"
headline = "The same button is short in every key"
summary = "Of {runs.read} runs read, {runs.timed} were timed."

[[work]]
title = "Cast Vampiric Strike more often on bosses"
why = "It sat under the top parses in {cast.boss.433895}, by {cast.boss.433895:gap}."
measure = "cast.boss.433895"

[[work]]
title = "Play the dungeon that was left out"
why = "{dungeons.left_out} has no run to read."
measure = "dungeons.left_out"

[[work]]
title = "Ask the group about the route"
why = "Nothing in these runs measures it."
"""


def a_note(text: str = NOTE) -> Note:
    return parse_character_note("character.note.toml", text)


def opening(text: str = NOTE, figures: tuple[CharacterFigure, ...] = FIGURES) -> Opening:
    return build_character_opening(figures, a_note(text))


def test_the_tiles_are_the_three_counts_of_the_runs_in_the_page_s_order() -> None:
    assert build_character_opening(FIGURES, None).tiles == (
        Tile(value="8", label="Runs read", badge=MEASURED),
        Tile(value="7", label="Runs timed", badge=MEASURED),
        Tile(value="1", label="Dungeons left out", badge=MEASURED),
    )


def test_without_a_note_the_opening_is_its_tiles_and_orders_nothing() -> None:
    found = build_character_opening(FIGURES, None)

    assert (found.headline, found.is_draft, found.summary, found.work) == ("", False, (), ())


def test_a_note_gives_the_opening_its_headline_and_keeps_the_tiles() -> None:
    found = opening()

    assert found.headline == "The same button is short in every key"
    assert [tile.label for tile in found.tiles] == ["Runs read", "Runs timed", "Dungeons left out"]


def test_a_draft_is_marked_and_a_validated_note_is_not() -> None:
    assert opening().is_draft is True
    assert opening(NOTE.replace('"draft"', '"validated"')).is_draft is False


def test_a_key_is_written_as_its_count_and_its_gap_as_the_median_gap() -> None:
    assert [part.text for part in opening().summary] == [
        "Of ", "8", " runs read, ", "7", " were timed.",
    ]
    assert [part.text for part in opening().work[0].why] == [
        "It sat under the top parses in ", "8 of 8 runs", ", by ", "32%", ".",
    ]


def test_a_row_s_figure_in_the_prose_says_its_side_its_gap_and_how_many_runs_marked_it() -> None:
    _, count, _, gap, _ = opening().work[0].why

    assert count.heading == "Vampiric Strike, casts a minute on bosses: runs below top parses"
    assert count.tooltip is not None
    assert count.tooltip.lines == (
        TooltipLine(label="Runs below top parses", value="8 of 8 runs", tier=DERIVED),
        TooltipLine(label="Median gap", value="32%"),
        TooltipLine(label="Judged below by the run's own comparison", value="5 of 8 runs"),
    )
    assert count.tooltip.note == ""
    # The count and its gap are one figure: the two say the same thing.
    assert gap.tooltip == count.tooltip and gap.heading == count.heading


def test_a_row_above_says_above_in_its_panel() -> None:
    text = NOTE.replace("cast.boss.433895", "debuff.55078")

    panel = opening(text).work[0].why[1].tooltip

    assert panel is not None
    assert [line.label for line in panel.lines] == [
        "Runs above top parses", "Median gap", "Judged above by the run's own comparison",
    ]


def test_a_count_of_the_runs_in_the_prose_says_that_it_has_no_gap() -> None:
    words, count, *_ = opening().summary

    assert words == Said(text="Of ")
    assert count.heading == "Runs read"
    assert count.tooltip is not None
    # A measured figure is the panel's default tier, and is not marked.
    assert count.tooltip.lines == (TooltipLine(label="These runs", value="8"),)
    assert count.tooltip.note == f"With {NO_GAP}."


def test_the_points_keep_the_note_s_order() -> None:
    assert [point.title for point in opening().work] == [
        "Cast Vampiric Strike more often on bosses",
        "Play the dungeon that was left out",
        "Ask the group about the route",
    ]


def test_a_point_is_followed_by_its_row_s_count_gap_side_and_finding() -> None:
    follows = opening().work[0].follows

    assert follows is not None
    assert follows.model_dump() == {
        "label": "Vampiric Strike, casts a minute on bosses: runs below top parses",
        "badge": {"label": "derived", "tint": "badge-derived"},
        "ours": "8 of 8 runs",
        "reference": "median gap 32%",
        "spread": "",
        "verdict": "below",
        "finding_id": "character.direction.boss.433895",
        "strip": None,
        "mark": "below",
    }


def test_a_point_following_a_row_above_is_marked_above() -> None:
    follows = opening(NOTE.replace("cast.boss.433895", "debuff.55078")).work[0].follows

    assert follows is not None
    assert (follows.verdict, follows.mark, follows.reference) == (
        "above", "above", "median gap 12 points")


def test_a_point_following_a_count_of_the_runs_has_no_gap_and_says_so() -> None:
    follows = opening().work[1].follows

    assert follows is not None
    assert (follows.ours, follows.reference) == ("1", NO_GAP)
    assert (follows.verdict, follows.mark, follows.finding_id) == ("", "", "")
    assert follows.badge == MEASURED


def test_a_point_following_a_row_no_run_counted_for_says_it_has_no_gap() -> None:
    follows = opening(NOTE.replace('measure = "cast.boss.433895"',
                                   'measure = "debuff.1"')).work[0].follows

    assert follows is not None
    assert (follows.ours, follows.reference, follows.mark) == ("0 of 0 runs", NO_GAP, "below")


def test_a_point_that_names_no_figure_is_followed_by_none() -> None:
    assert opening().work[2].follows is None


def test_a_note_that_names_what_the_page_has_is_let_through() -> None:
    check_character_note("character.note.toml", a_note(), FIGURES)


def test_a_note_naming_a_figure_the_page_does_not_have_is_refused() -> None:
    with pytest.raises(NoteError) as refused:
        check_character_note("character.note.toml", a_note(), (READ, TIMED, LEFT_OUT))

    assert str(refused.value).splitlines() == [
        "character.note.toml: the point « Cast Vampiric Strike more often on bosses » follows "
        "cast.boss.433895, no measure of these runs",
        "character.note.toml: {cast.boss.433895} names no measure of these runs",
        "character.note.toml: {cast.boss.433895:gap} names no measure of these runs",
    ]


def test_a_gap_named_on_a_count_of_the_runs_is_refused() -> None:
    note = a_note(NOTE.replace("{runs.timed}", "{runs.timed:gap}"))

    with pytest.raises(NoteError) as refused:
        check_character_note("character.note.toml", note, FIGURES)

    assert str(refused.value) == (
        "character.note.toml: {runs.timed:gap} has no figure as a median gap"
    )


def test_a_gap_named_on_a_row_no_run_counted_for_is_refused() -> None:
    note = a_note(NOTE.replace("{cast.boss.433895:gap}", "{debuff.1:gap}"))

    with pytest.raises(NoteError) as refused:
        check_character_note("character.note.toml", note, FIGURES)

    assert str(refused.value) == "character.note.toml: {debuff.1:gap} has no figure as a median gap"


def test_a_character_s_note_states_no_figure_of_its_own() -> None:
    with pytest.raises(NoteError) as refused:
        parse_character_note("character.note.toml", NOTE.replace("Of {runs.read}", "Of 8"))

    assert str(refused.value) == (
        "character.note.toml, line 3: a note states no figure of its own, it names a measure "
        "in braces: Of 8 runs read, {runs.timed} were timed."
    )


def test_a_character_s_note_takes_no_side_but_the_gap() -> None:
    # `median` is a run's side: across runs there is no one sample to take a median of.
    text = NOTE.replace("{cast.boss.433895:gap}", "{cast.boss.433895:median}")

    with pytest.raises(NoteError) as refused:
        parse_character_note("character.note.toml", text)

    assert f"braces hold a measure's key, as {CHARACTER_GRAMMAR.example}" in str(refused.value)


def test_the_example_a_refusal_shows_is_one_the_grammar_reads() -> None:
    text = NOTE.replace("Of {runs.read} runs read, {runs.timed} were timed.",
                        f"Written as {CHARACTER_GRAMMAR.example}.")

    note = a_note(text)

    # Both of its braces are placeholders: one names a count, the other a gap.
    with pytest.raises(NoteError) as refused:
        check_character_note("character.note.toml", note, (STRIKE, LEFT_OUT))
    assert str(refused.value).splitlines() == [
        "character.note.toml: {runs.read} names no measure of these runs",
        "character.note.toml: {cast.boss.12345:gap} names no measure of these runs",
    ]

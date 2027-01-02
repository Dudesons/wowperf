# ABOUTME: A raider's note: where it is, which figures it may name, and whom it may not name.
# ABOUTME: The rules every note follows are tested with the core's; these are a raider's own.

from pathlib import Path

import pytest

from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better
from wowperf.lab.notes import Note, NoteError, NoteStatus, Piece, WorkPoint, read_note
from wowperf.lab.player_notes import (
    GRAMMAR,
    OwnFigure,
    check_figures,
    check_names,
    pieces,
    player_note_path,
    prose_of,
    with_keys,
)

HERE = Path("note.toml")
FIGURES = {
    each.key: each for each in (
        OwnFigure(key="player.damage.1", label="-", better=Better.HIGHER, badge=Badge.DERIVED,
                  nights=("40,0 k", "50,0 k"), peers="60,0 k"),
        OwnFigure(key="player.deaths", label="-", better=Better.LOWER, badge=Badge.DERIVED,
                  nights=("30,0", "20,0"), raid="25,0", kills="10,0"),
    )
}


def note(
    summary: str = "La suite.", title: str = "Un point", why: str = "-",
    measure: str | None = None, headline: str = "Tu tiens",
) -> Note:
    return Note(status=NoteStatus.DRAFT, headline=headline, summary=summary,
                work=(WorkPoint(title=title, why=why, measure=measure),))


def test_a_note_is_named_as_the_page_and_its_night_are() -> None:
    found = player_note_path(Path("notes"), "emberkin", "abc123", 3492)

    assert found == Path("notes") / "players" / "emberkin-abc123-3492.toml"


def test_each_side_a_figure_has_can_be_named() -> None:
    text = ("{player.damage.1} contre {player.damage.1:before}, {player.damage.1:peers} chez les "
            "pairs, {player.deaths:raid} et {player.deaths:kills}.")

    check_figures(HERE, note(text), FIGURES)
    assert "".join(piece.text for piece in pieces(text, FIGURES)) == (
        "50,0 k contre 40,0 k, 60,0 k chez les pairs, 25,0 et 10,0."
    )
    assert pieces("{player.deaths:raid}", FIGURES) == (
        Piece(text="25,0", key="player.deaths", side="raid"),
    )


@pytest.mark.parametrize(
    ("said", "why"),
    [
        (note("{player.damage.1:raid}"), "has no figure from the raid's others"),
        (note("{player.damage.1:kills}"), "has no figure from the kills"),
        (note("{player.deaths:peers}"), "has no figure from the peers"),
        (note("{player.casts.9}"), "names no measure of this page"),
        (note(measure="player.casts.9"), "no measure of this page"),
    ],
)
def test_a_figure_the_page_does_not_have_is_refused(said: Note, why: str) -> None:
    with pytest.raises(NoteError, match=why):
        check_figures(HERE, said, FIGURES)


def test_a_note_states_no_figure_of_its_own_and_may_say_a_phase(tmp_path: Path) -> None:
    path = tmp_path / "note.toml"
    lines = 'status = "draft"\nheadline = "Tu tiens la P2"\nsummary = "{summary}"\n'
    path.write_text(lines.replace("{summary}", "{player.deaths:raid} en P1."), encoding="utf-8")
    assert read_note(path, GRAMMAR) is not None

    path.write_text(lines.replace("{summary}", "Tu fais 40 k."), encoding="utf-8")
    with pytest.raises(NoteError, match="line 3: a note states no figure of its own"):
        read_note(path, GRAMMAR)


@pytest.mark.parametrize(
    "said",
    [
        note("Va voir Stonewake."), note(why="Comme Stonewake, plus tôt."),
        note(title="Suivre Stonewake"), note(headline="Stonewake et toi"),
    ],
)
def test_a_note_that_names_another_of_our_raiders_is_refused(said: Note) -> None:
    with pytest.raises(NoteError, match=r"note\.toml names Stonewake: the page is handed to one"):
        check_names(HERE, prose_of(said), ["Stonewake", "Bríala"])


def test_a_name_is_told_whatever_way_its_accent_is_written() -> None:
    with pytest.raises(NoteError, match="names Bríala"):
        check_names(HERE, prose_of(note("Demande à Bri\u0301ala.")), ["Bríala"])


@pytest.mark.parametrize("text", ["Le stonewake.", "Stonewakes", "Briala"])
def test_a_word_that_is_not_the_whole_name_passes(text: str) -> None:
    check_names(HERE, prose_of(note(text)), ["Stonewake", "Bríala"])


def test_a_note_names_a_measure_under_the_key_it_has_today() -> None:
    """The words, the titles and the sides stay as they are."""
    said = note(
        "player.casts.500 : {player.casts.500}", title="{player.casts.500}",
        why="{player.casts.500:before} en P1", measure="player.casts.500",
    )

    found = with_keys(said, lambda key: key.replace("500", "499"))

    assert found == note(
        "player.casts.500 : {player.casts.499}", title="{player.casts.500}",
        why="{player.casts.499:before} en P1", measure="player.casts.499",
    )
    assert with_keys(note(), str.upper) == note()

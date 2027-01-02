# ABOUTME: Reading a night's note: what it may say, what it is refused for, and where.
# ABOUTME: A figure is named by its measure, never written, and one the night lacks is refused.

import re
from pathlib import Path

import pytest

from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Reading
from wowperf.lab.notes import (
    Note,
    NoteError,
    NoteStatus,
    Piece,
    WorkPoint,
    check_figures,
    note_path,
    pieces,
    read_note,
)

WHOLE = '''status = "draft"
headline = "La deuxième série tient en P1"
summary = "On perd {eggs.lost.2} de la série, contre {eggs.lost.2:before}."

[[work]]
title = "Les vagues en P1"
why = "Elles tuent {death.1.900} fois, contre {death.1.900:kills}."
measure = "death.1.900"

[[work]]
title = "Le placement en P2"
why = "Le raid se resserre."
'''


def reading(key: str, *nights: str | None, kills: str | None = None) -> Reading:
    return Reading(
        key=key, label=key, better=Better.LOWER, badge=Badge.DERIVED, nights=nights, kills=kills
    )


READINGS = {
    found.key: found
    for found in (
        reading("eggs.lost.2", "39,4 %", "16,8 %"),
        reading("death.1.900", "4,4", "4,8", kills="0,8"),
    )
}


def written(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "abc123-3492.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_a_note_is_named_by_its_report_and_its_boss() -> None:
    assert note_path(Path("notes"), "abc123", 3492) == Path("notes/abc123-3492.toml")


def test_a_whole_note_is_read_and_its_figures_are_still_named(tmp_path: Path) -> None:
    note = read_note(written(tmp_path, WHOLE))

    assert note == Note(
        status=NoteStatus.DRAFT,
        headline="La deuxième série tient en P1",
        summary="On perd {eggs.lost.2} de la série, contre {eggs.lost.2:before}.",
        work=(
            WorkPoint(
                title="Les vagues en P1",
                why="Elles tuent {death.1.900} fois, contre {death.1.900:kills}.",
                measure="death.1.900",
            ),
            WorkPoint(title="Le placement en P2", why="Le raid se resserre."),
        ),
    )


def test_no_file_is_no_note(tmp_path: Path) -> None:
    assert read_note(tmp_path / "abc123-3492.toml") is None


def test_a_validated_note_with_no_point_to_work_on_is_a_note(tmp_path: Path) -> None:
    text = WHOLE.split("\n[[work]]")[0].replace('"draft"', '"validated"')

    note = read_note(written(tmp_path, text))

    assert note is not None
    assert (note.status, note.work) == (NoteStatus.VALIDATED, ())


@pytest.mark.parametrize(
    ("old", "new", "line", "why"),
    [
        ("On perd {eggs.lost.2} de", "On perd 17 % de", 3, "states no figure of its own"),
        ("tient en P1", "tient 2 fois", 2, "states no figure of its own"),
        ("Les vagues en P1", "Les vagues en P12", 6, "states no figure of its own"),
        ("Elles tuent", "Les 20 joueurs :", 7, "states no figure of its own"),
        ("tient en P1", "tient en MP5", 2, "states no figure of its own"),
        ("Elles tuent", "Elles} tuent", 7, "braces hold a measure's key"),
        ("Les vagues en P1", "Les vagues, {death.1.900}", 6, "a title names no figure"),
        ("tient en P1", "tient, {eggs.lost.2}", 2, "a title names no figure"),
        ("{eggs.lost.2}", "{eggs.lost.2:after}", 3, "braces hold a measure's key"),
        ("{death.1.900:kills}", "{death.1.900:kills", 7, "braces hold a measure's key"),
    ],
)
def test_prose_a_note_may_not_hold_is_refused_and_its_line_named(
    tmp_path: Path, old: str, new: str, line: int, why: str
) -> None:
    assert WHOLE.count(old) == 1
    path = written(tmp_path, WHOLE.replace(old, new))

    with pytest.raises(NoteError) as refusal:
        read_note(path)

    assert f"{path}, line {line}: " in str(refusal.value)
    assert why in str(refusal.value)


def test_a_title_that_repeats_its_reason_word_for_word_still_names_no_figure(
    tmp_path: Path,
) -> None:
    text = WHOLE.replace('"Le placement en P2"', '"On perd {pull.loss}"').replace(
        '"Le raid se resserre."', '"On perd {pull.loss}"'
    )

    with pytest.raises(NoteError, match="line 11: a headline or a title names no figure"):
        read_note(written(tmp_path, text))


def test_every_line_refused_is_named_at_once(tmp_path: Path) -> None:
    text = WHOLE.replace("de la série", "des 9").replace("se resserre", "perd 3 joueurs")

    with pytest.raises(NoteError) as refusal:
        read_note(written(tmp_path, text))

    assert re.findall(r"line (\d+)", str(refusal.value)) == ["3", "12"]


def test_a_digit_on_a_later_line_of_a_long_summary_names_that_line(tmp_path: Path) -> None:
    text = WHOLE.replace(
        '"On perd {eggs.lost.2} de la série, contre {eggs.lost.2:before}."',
        '"""\nOn perd {eggs.lost.2}.\nPuis 4 pulls."""',
    )

    with pytest.raises(NoteError, match=r"line 5: .*Puis 4 pulls"):
        read_note(written(tmp_path, text))


@pytest.mark.parametrize(
    ("text", "why"),
    [
        ("status = ", "not valid TOML"),
        (WHOLE.replace('"draft"', '"final"'), "status must be"),
        (WHOLE.replace('status = "draft"\n', ""), "needs a status"),
        (WHOLE.replace('headline = "La deuxième série tient en P1"\n', ""), "needs a headline"),
        (WHOLE.replace("title = ", "titre = ", 1), "point 1 of [[work]] has no field titre"),
        (WHOLE.replace('why = "Le raid se resserre."\n', ""), "point 2 of [[work]] needs a why"),
        (WHOLE.replace('"Le raid se resserre."', '" "'), "point 2 of [[work]] needs a why"),
        (WHOLE.replace('measure = "death.1.900"', "measure = 4"), "needs a measure, as text"),
        (WHOLE.replace("summary =", "resume = 1\nsummary ="), "the note has no field resume"),
        ('status = "draft"\nheadline = "a"\nsummary = "b"\nwork = "c"\n', "must be a table"),
    ],
)
def test_a_note_that_is_not_one_is_refused_by_name(
    tmp_path: Path, text: str, why: str
) -> None:
    path = written(tmp_path, text)

    with pytest.raises(NoteError) as refusal:
        read_note(path)

    assert str(path) in str(refusal.value) and why in str(refusal.value)


def test_a_file_that_is_not_utf_8_is_refused_by_name(tmp_path: Path) -> None:
    path = tmp_path / "abc123-3492.toml"
    path.write_bytes(WHOLE.encode("utf-16"))

    with pytest.raises(NoteError, match="abc123-3492.toml is not valid TOML"):
        read_note(path)


def checked(tmp_path: Path, text: str) -> None:
    path = written(tmp_path, text)
    note = read_note(path)
    assert note is not None
    check_figures(path, note, READINGS)


def test_a_note_whose_figures_the_night_has_goes_through(tmp_path: Path) -> None:
    checked(tmp_path, WHOLE)


@pytest.mark.parametrize(
    ("old", "new", "why"),
    [
        ("{eggs.lost.2:before}", "{eggs.lost.3:before}",
         "{eggs.lost.3:before} names no measure of this night"),
        ("{eggs.lost.2:before}", "{eggs.lost.2:kills}",
         "{eggs.lost.2:kills} has no figure from the kills"),
        ('measure = "death.1.900"', 'measure = "death.2.900"',
         "« Les vagues en P1 » follows death.2.900, no measure of this night"),
    ],
)
def test_a_figure_the_night_does_not_have_is_refused(
    tmp_path: Path, old: str, new: str, why: str
) -> None:
    with pytest.raises(NoteError) as refusal:
        checked(tmp_path, WHOLE.replace(old, new))

    assert why in str(refusal.value)


def test_a_first_night_has_no_night_before_to_quote(tmp_path: Path) -> None:
    path = written(tmp_path, WHOLE.replace("{death.1.900:kills}", "le reste"))
    note = read_note(path)
    assert note is not None
    first = {key: reading(key, "4,8") for key in READINGS}

    with pytest.raises(NoteError) as refusal:
        check_figures(path, note, first)

    assert str(refusal.value) == (
        f"{path}: {{eggs.lost.2:before}} has no figure on the night before"
    )


def test_prose_is_cut_at_its_figures_and_each_keeps_its_measure() -> None:
    assert pieces("{eggs.lost.2} perdus, contre {death.1.900:kills}.", READINGS) == (
        Piece(text="16,8 %", key="eggs.lost.2"), Piece(text=" perdus, contre "),
        Piece(text="0,8", key="death.1.900", side="kills"), Piece(text="."),
    )
    assert pieces("Le raid se resserre.", READINGS) == (Piece(text="Le raid se resserre."),)


def test_a_title_that_repeats_a_legal_summary_names_its_own_line(tmp_path: Path) -> None:
    text = WHOLE.replace('"Les vagues en P1"', '"{eggs.lost.2}"')
    path = written(tmp_path, text)

    with pytest.raises(NoteError) as refusal:
        read_note(path)

    assert f"{path}, line 6: a headline or a title names no figure" in str(refusal.value)


def test_a_comment_repeating_a_refused_sentence_is_not_the_line_named(tmp_path: Path) -> None:
    text = "# On perd 9 pulls\n" + WHOLE.replace(
        'headline = "La deuxième série tient en P1"', 'headline = "On perd 9 pulls"'
    )
    path = written(tmp_path, text)

    with pytest.raises(NoteError) as refusal:
        read_note(path)

    assert f"{path}, line 3: " in str(refusal.value)


def test_a_refused_why_written_with_an_escape_names_its_field_line(tmp_path: Path) -> None:
    text = WHOLE.replace(
        'why = "Elles tuent {death.1.900} fois, contre {death.1.900:kills}."',
        'why = "Le \\"mur\\" tue 3 fois"',
    )
    path = written(tmp_path, text)

    with pytest.raises(NoteError) as refusal:
        read_note(path)

    assert f"{path}, line 7: a note states no figure" in str(refusal.value)


def test_two_refused_lines_of_one_summary_each_name_their_own_line(tmp_path: Path) -> None:
    text = WHOLE.replace(
        'summary = "On perd {eggs.lost.2} de la série, contre {eggs.lost.2:before}."',
        'summary = """\nOn a 9 pulls.\n9 pulls."""',
    )

    with pytest.raises(NoteError) as refusal:
        read_note(written(tmp_path, text))

    assert re.findall(r"line (\d+)", str(refusal.value)) == ["4", "5"]


def test_two_points_with_the_same_refused_why_each_name_their_own_line(tmp_path: Path) -> None:
    text = WHOLE.replace(
        'why = "Elles tuent {death.1.900} fois, contre {death.1.900:kills}."',
        'why = "Le raid 3 fois."',
    ).replace('why = "Le raid se resserre."', 'why = "Le raid 3 fois."')

    with pytest.raises(NoteError) as refusal:
        read_note(written(tmp_path, text))

    assert re.findall(r"line (\d+)", str(refusal.value)) == ["7", "12"]


def test_a_refused_point_written_inline_names_the_file_alone(tmp_path: Path) -> None:
    path = written(
        tmp_path,
        'status = "draft"\nheadline = "La deuxième série"\n'
        'summary = "On perd {eggs.lost.2}."\n'
        'work = [{title = "Il y a 3 vagues", why = "Le raid se resserre."}]\n',
    )

    with pytest.raises(NoteError) as refusal:
        read_note(path)

    assert str(refusal.value).startswith(f"{path}: a note states no figure")


def test_a_note_saved_with_a_byte_order_mark_is_read(tmp_path: Path) -> None:
    path = tmp_path / "abc123-3492.toml"
    path.write_text("\ufeff" + WHOLE, encoding="utf-8")

    note = read_note(path)

    assert note is not None
    assert note.headline == "La deuxième série tient en P1"
    assert note.work[1] == WorkPoint(title="Le placement en P2", why="Le raid se resserre.")


def test_a_misspelt_placeholder_is_refused_once_for_its_braces(tmp_path: Path) -> None:
    path = written(tmp_path, WHOLE.replace("{eggs.lost.2}", "{eggs.lost.2:after}"))

    with pytest.raises(NoteError) as refusal:
        read_note(path)

    lines = str(refusal.value).splitlines()
    assert len(lines) == 1
    assert f"{path}, line 3: braces hold a measure's key" in lines[0]


@pytest.mark.parametrize("side", ["median", "gap"])
def test_a_side_of_another_kind_of_page_is_not_a_night_s(tmp_path: Path, side: str) -> None:
    path = written(
        tmp_path, WHOLE.replace("{eggs.lost.2:before}", "{eggs.lost.2:" + side + "}")
    )

    with pytest.raises(NoteError, match=re.escape("braces hold a measure's key")):
        read_note(path)


def test_a_figure_the_night_lacks_is_refused_when_prose_is_cut() -> None:
    missing = re.escape("{eggs.lost.2:kills} has no figure from the kills")

    with pytest.raises(NoteError, match=missing):
        pieces("On perd {eggs.lost.2:kills}.", READINGS)


@pytest.mark.parametrize(
    ("old", "new", "line"),
    [
        ('title = "Les vagues en P1"', 'title="Les 3 vagues"', 6),
        (
            'why = "Elles tuent {death.1.900} fois, contre {death.1.900:kills}."',
            'why   = "Le raid 3 fois."',
            7,
        ),
        (
            'why = "Elles tuent {death.1.900} fois, contre {death.1.900:kills}."',
            '"why" = "Le raid 3 fois."',
            None,
        ),
        ('headline = "La deuxième série tient en P1"', 'headline  = "On perd 3"', 2),
    ],
)
def test_a_refusal_names_its_line_however_its_field_is_spelled(
    tmp_path: Path, old: str, new: str, line: int | None
) -> None:
    path = written(tmp_path, WHOLE.replace(old, new))

    with pytest.raises(NoteError) as refusal:
        read_note(path)

    where = f"{path}: " if line is None else f"{path}, line {line}: "
    assert where in str(refusal.value)


def test_every_title_in_single_quotes_names_its_own_line(tmp_path: Path) -> None:
    text = WHOLE.replace('title = "Les vagues en P1"', "title='Les 3 vagues'").replace(
        'title = "Le placement en P2"', "title='Le 4 fois'"
    )

    with pytest.raises(NoteError) as refusal:
        read_note(written(tmp_path, text))

    assert re.findall(r"line (\d+)", str(refusal.value)) == ["6", "11"]


def test_a_summary_with_an_escape_names_its_line_not_a_comment_after_it(tmp_path: Path) -> None:
    text = WHOLE.replace(
        'summary = "On perd {eggs.lost.2} de la série, contre {eggs.lost.2:before}."',
        'summary = "Le \\"mur\\" 3"\n# après: Le "mur" 3',
    )
    path = written(tmp_path, text)

    with pytest.raises(NoteError) as refusal:
        read_note(path)

    assert f"{path}, line 3: " in str(refusal.value)


def test_a_headline_with_an_escape_names_its_line_not_a_comment_after_it(tmp_path: Path) -> None:
    text = 'status = "draft"\nsummary = "Le \\"mur\\" 3"\nheadline="x"\n# Le "mur" 3\n'
    path = written(tmp_path, text)

    with pytest.raises(NoteError) as refusal:
        read_note(path)

    assert f"{path}, line 2: " in str(refusal.value)


def test_a_long_summary_with_an_escaped_line_names_no_comment_that_repeats_it(
    tmp_path: Path,
) -> None:
    text = WHOLE.replace(
        'summary = "On perd {eggs.lost.2} de la série, contre {eggs.lost.2:before}."',
        'summary = """\nOn a \\"mur\\" 3.\nPuis 4 pulls."""\n# On a "mur" 3.',
    )

    with pytest.raises(NoteError) as refusal:
        read_note(written(tmp_path, text))

    assert re.findall(r"line (\d+)", str(refusal.value)) == ["3", "5"]

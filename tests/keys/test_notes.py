# ABOUTME: Where a character's notes are, which one their page opens on, and what one may name.
# ABOUTME: A slip in a file's name is refused: it would give a page without its note.

from datetime import date
from pathlib import Path

import pytest

from wowperf.domain.report.note import NoteError
from wowperf.keys.notes import latest_note, notes_folder, parse_keys_note
from wowperf.urls import CharacterRef

REF = CharacterRef(region="eu", realm="argent-dawn", name="Emberkin", zone_id=None)


def written(folder: Path, *names: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        (folder / name).write_text("", encoding="utf-8")
    return folder


def test_a_character_has_one_folder_however_the_address_writes_their_name(tmp_path: Path) -> None:
    folder = notes_folder(tmp_path, REF)

    assert folder == tmp_path / "notes" / "eu-argent-dawn-emberkin"
    assert notes_folder(tmp_path, REF._replace(name="EMBERKIN")) == folder


def test_the_latest_of_the_season_and_the_specialisation_is_read(tmp_path: Path) -> None:
    folder = written(
        tmp_path, "47-blood-2026-12-01.toml", "47-blood-2027-01-02.toml",
        "48-blood-2027-02-01.toml", "47-frost-2027-03-01.toml", "read me.txt",
    )

    found = latest_note(folder, 47, "Blood")

    assert found is not None
    assert (found.path.name, found.day) == ("47-blood-2027-01-02.toml", date(2027, 1, 2))
    assert latest_note(folder, 49, "Blood") is None


def test_no_folder_is_no_note(tmp_path: Path) -> None:
    assert latest_note(tmp_path / "nowhere", 47, "Blood") is None


@pytest.mark.parametrize(
    "name", ["47-blood.toml", "blood-2027-01-02.toml", "47-blood-2027-02-30.toml", "note.toml"]
)
def test_a_file_not_named_as_a_note_is_refused_by_its_path(tmp_path: Path, name: str) -> None:
    folder = written(tmp_path, "47-blood-2026-12-01.toml", name)

    with pytest.raises(NoteError, match="<zone>-<specialisation>-<year>-<month>-<day>.toml") as no:
        latest_note(folder, 47, "Blood")
    assert str(folder / name) in str(no.value)


def note_saying(why: str) -> str:
    return (
        'status = "draft"\nheadline = "H"\nsummary = "S"\n'
        f'[[work]]\ntitle = "T"\nwhy = "{why}"\nmeasure = "buff.1"\n'
    )


def test_a_note_names_a_figure_of_the_page_and_either_sample_s() -> None:
    note = parse_keys_note("n", note_saying("{buff.1}, {buff.1:best} et {key.party_deaths:level}"))

    assert note.work[0].measure == "buff.1"


@pytest.mark.parametrize("why", ["94 %", "{buff.1:before}"])
def test_a_note_states_no_figure_and_names_no_other_side(why: str) -> None:
    with pytest.raises(NoteError, match="n, line 6"):
        parse_keys_note("n", note_saying(why))

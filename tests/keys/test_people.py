# ABOUTME: The file of people: written, read back, and refused where a hand broke it.
# ABOUTME: Also how one character takes the place of who they were, whatever their name's case.

from datetime import date
from pathlib import Path

import pytest

from wowperf.keys.people import (
    KeyId,
    PeopleFileError,
    Person,
    keep,
    read_people,
    with_key,
    write_people,
)
from wowperf.urls import CharacterRef

DAY = date(2026, 12, 30)
OURS = Person("eu", "argent-dawn", "Bríala", "mine", DAY, {47: (KeyId("abc123", 36),)})
GUEST = Person("eu", "гордунни", "Кириллица", "guest", DAY, {})


def test_what_is_written_is_read_back(tmp_path: Path) -> None:
    write_people(tmp_path / "keys" / "people.toml", [OURS, GUEST])

    assert read_people(tmp_path / "keys" / "people.toml") == (OURS, GUEST)


def test_no_file_is_nobody(tmp_path: Path) -> None:
    assert read_people(tmp_path / "people.toml") == ()


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("not toml", "cannot be read"),
        ('[[character]]\nregion = "eu"', "lacks its 'realm'|lacks its 'kind'"),
        ('[[character]]\nregion="eu"\nrealm="r"\nname="n"\nkind="friend"\nadded=2026-12-30',
         "must be mine or guest"),
        ('[[character]]\nregion="eu"\nrealm="r"\nname="n"\nkind="mine"\nadded="today"',
         "must be a day"),
        ('[[character]]\nregion="eu"\nrealm="r"\nname="n"\nkind="mine"\nadded=2026-12-30\n'
         '[character.keys]\n47=["../36"]', "is not a key"),
    ],
)
def test_a_file_a_hand_broke_is_refused_by_its_name(
    tmp_path: Path, text: str, said: str
) -> None:
    path = tmp_path / "people.toml"
    path.write_text(text, encoding="utf-8")

    with pytest.raises(PeopleFileError, match=said) as refused:
        read_people(path)

    assert str(path) in str(refused.value)


def test_a_key_is_added_once() -> None:
    more = with_key(OURS, 47, KeyId("abc123", 40))

    assert more.held == {KeyId("abc123", 36), KeyId("abc123", 40)}
    assert with_key(more, 47, KeyId("abc123", 40)) == more


def test_a_character_takes_the_place_of_who_they_were() -> None:
    renamed_case = OURS._replace(name="BRÍALA", keys={})

    assert keep([OURS, GUEST], renamed_case) == (renamed_case, GUEST)
    assert keep([OURS], GUEST) == (OURS, GUEST)
    assert OURS.is_at(CharacterRef("eu", "argent-dawn", "bríala", None))

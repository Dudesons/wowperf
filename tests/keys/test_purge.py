# ABOUTME: A guest removed: their keys, but for those kept for somebody else too.
# ABOUTME: Finished by the same command when it stopped, and never applied to one's own keys.

from datetime import date
from pathlib import Path

import pytest

from tests.keys.fixture import CODE, FIRST, SECOND, WHEN, KeysApi, files_under, no_wait
from wowperf.keys import purge
from wowperf.keys.fetch import fetch_keys, refresh_fight_list
from wowperf.keys.load import load_keys
from wowperf.keys.people import KeyId, Person, read_people, write_people
from wowperf.keys.purge import leaving, remove_guest
from wowperf.keys.tables import open_question
from wowperf.urls import CharacterRef

ONE, TWO = KeyId(CODE, FIRST), KeyId(CODE, SECOND)
DAY = date(2026, 12, 30)
OURS = Person("eu", "argent-dawn", "Emberkin", "mine", DAY, {47: (ONE,)})
GUEST = Person("eu", "hyjal", "Stonewake", "guest", DAY, {47: (ONE, TWO)})
THEM = CharacterRef("eu", "hyjal", "stonewake", None)


def test_a_key_kept_for_somebody_else_too_stays() -> None:
    assert leaving([OURS, GUEST], THEM) == (GUEST, (TWO,), (ONE,))


def test_one_s_own_character_is_not_removed() -> None:
    with pytest.raises(ValueError, match="kept as yours"):
        leaving([OURS], CharacterRef("eu", "argent-dawn", "Emberkin", None))


def test_nobody_of_that_name_is_said() -> None:
    with pytest.raises(ValueError, match="No key is kept for stonewake"):
        leaving([OURS], THEM)


def test_a_guest_leaves_the_raw_store_the_base_and_the_file_even_after_a_stop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files, path, base = files_under(tmp_path), tmp_path / "people.toml", tmp_path / "keys.duckdb"
    fetch_keys(KeysApi().client(), files, [ONE, TWO], sleep=no_wait, now=lambda: WHEN)
    people = (OURS, GUEST)
    write_people(path, people)
    load_keys(base, files, people)

    def stop(*_: object) -> None:
        raise OSError("the disk is full")

    with monkeypatch.context() as broken:
        broken.setattr(purge, "forget_keys", stop)
        with pytest.raises(OSError, match="full"):
            remove_guest(path, base, files, people, leaving(people, THEM))
    assert read_people(path) == people

    remove_guest(path, base, files, people, leaving(read_people(path), THEM))

    assert read_people(path) == (OURS,)
    assert files.fight_ids(CODE) == (FIRST,)
    con = open_question(base)
    try:
        assert con.execute("SELECT fight_id FROM keys").fetchall() == [(FIRST,)]
        assert con.execute("SELECT name FROM people").fetchall() == [("Emberkin",)]
    finally:
        con.close()


def test_a_key_that_was_never_fetched_leaves_nothing_of_its_report(tmp_path: Path) -> None:
    """As under a ceiling: the report's own answers came, and none of the key's."""
    api, files = KeysApi(), files_under(tmp_path)
    refresh_fight_list(api.client(), files, CODE, lambda: WHEN)
    assert files.directory(CODE, None).is_dir()

    remove_guest(
        tmp_path / "people.toml", tmp_path / "keys.duckdb", files, [GUEST],
        leaving([GUEST], THEM),
    )

    assert not files.directory(CODE, None).exists()


def test_a_guest_s_last_key_takes_its_report_s_folder_with_it(tmp_path: Path) -> None:
    files = files_under(tmp_path)
    fetch_keys(KeysApi().client(), files, [ONE, TWO], sleep=no_wait, now=lambda: WHEN)

    remove_guest(
        tmp_path / "people.toml", tmp_path / "keys.duckdb", files, [GUEST],
        leaving([GUEST], THEM),
    )

    assert files.reports() == ()
    assert not (tmp_path / "keys.duckdb").exists()

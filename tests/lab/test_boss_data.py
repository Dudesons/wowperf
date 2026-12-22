# ABOUTME: The lab's boss files: one per boss, each with its encounter and its tables, or refused.
# ABOUTME: Each refusal names the file, so that the owner finds what to fix.

from pathlib import Path

import pytest

from tests.lab.boss_files import boss_files
from wowperf.lab.boss_data import BossDataError, read_boss_files, table_place


def test_each_file_is_one_boss_with_its_tables_by_name(tmp_path: Path) -> None:
    directory = boss_files(
        tmp_path / "bosses",
        second="encounter_id = 22\n",
        first="encounter_id = 11\n\n[one]\na = 1\n\n[two]\n",
    )

    first, second = read_boss_files(directory)

    assert (first.path, first.encounter_id, first.tables) == (
        directory / "first.toml", 11, {"one": {"a": 1}, "two": {}}
    )
    assert (second.encounter_id, second.tables) == (22, {})


def test_a_directory_with_no_file_holds_no_boss(tmp_path: Path) -> None:
    assert read_boss_files(boss_files(tmp_path / "bosses")) == ()


def test_a_missing_directory_is_named(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="No boss files at .*absent"):
        read_boss_files(tmp_path / "absent")


def test_a_refusal_is_a_value_error_which_the_commands_report() -> None:
    assert issubclass(BossDataError, ValueError)


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("[eggs]\n", "has no encounter_id"),
        ('encounter_id = "3492"\n', "encounter_id must be a whole number, not '3492'"),
        ("encounter_id = true\n", "encounter_id must be a whole number, not True"),
        ("encounter_id = 3492\neggs = 3\n", "eggs must be a table, [eggs]"),
        ("encounter_id = 3492\n[[eggs]]\na = 1\n", "eggs must be a table, [eggs]"),
        ("encounter_id = 3492\n[eggs\n", "is not valid TOML"),
    ],
    ids=["no encounter", "encounter as text", "encounter as a boolean", "a number for a table",
         "tables for a table", "not TOML"],
)
def test_a_file_that_cannot_be_read_is_refused_by_name(
    tmp_path: Path, text: str, said: str
) -> None:
    directory = boss_files(tmp_path / "bosses", broken=text, whole="encounter_id = 11\n")

    with pytest.raises(BossDataError) as refused:
        read_boss_files(directory)

    assert str(directory / "broken.toml") in str(refused.value)
    assert said in str(refused.value)


def test_two_files_for_one_boss_are_refused_naming_both(tmp_path: Path) -> None:
    directory = boss_files(
        tmp_path / "bosses", one="encounter_id = 3492\n", other="encounter_id = 3492\n"
    )

    with pytest.raises(BossDataError) as refused:
        read_boss_files(directory)

    assert str(directory / "other.toml") in str(refused.value)
    assert "repeats encounter 3492, which one.toml is already for" in str(refused.value)


def test_a_table_is_placed_by_its_file_and_its_name(tmp_path: Path) -> None:
    [file] = read_boss_files(boss_files(tmp_path / "bosses", a="encounter_id = 1\n[eggs]\n"))

    assert table_place(file, "eggs") == f"{file.path}, [eggs]"

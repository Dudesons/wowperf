# ABOUTME: Reads one of the raid lab's boss data files: its [[boss]] entries, and how to name one.
# ABOUTME: Shared by wipe_calls.py and egg_rules.py, which each judge their own entries.

import tomllib
from datetime import date
from pathlib import Path
from typing import Any


def boss_entries(path: Path, refusal: type[ValueError]) -> list[dict[str, Any]]:
    """Every [[boss]] table of the file at `path`, in file order. A file that is missing is a
    `FileNotFoundError`; one that is not TOML, or whose `boss` is not a list of tables, is
    refused with `refusal`, naming the file."""
    if not path.is_file():
        raise FileNotFoundError(f"No data file at {path}")
    try:
        with path.open("rb") as handle:
            document = tomllib.load(handle)
    except tomllib.TOMLDecodeError as error:
        raise refusal(f"{path} is not valid TOML: {error}") from error
    entries = document.get("boss", [])
    if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
        raise refusal(f"{path}: `boss` must be a list of [[boss]] tables")
    return entries


def entry_place(path: Path, number: int, entry: dict[str, Any]) -> str:
    """How a refusal names an entry: the file, the entry's place in it, and its boss when known."""
    encounter = entry.get("encounter_id")
    if isinstance(encounter, int) and not isinstance(encounter, bool):
        return f"{path}, entry {number} (encounter {encounter})"
    return f"{path}, entry {number}"


def is_date(text: str) -> bool:
    """Whether `text` is a date written as the data files write one, "2026-12-20"."""
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True

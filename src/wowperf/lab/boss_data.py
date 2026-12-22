# ABOUTME: Reads one of the raid lab's boss data files: its [[boss]] entries, and shared checks.
# ABOUTME: Shared by wipe_calls.py and mechanics/eggs/rules.py, which each judge their own fields.

import math
import tomllib
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any, Protocol


class BossRule(Protocol):
    """What one judged entry holds, whatever else it does: the boss it is for."""

    @property
    def encounter_id(self) -> int: ...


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


def one_per_boss[Rule: BossRule](
    path: Path, refusal: type[ValueError], judge: Callable[[str, dict[str, Any]], Rule]
) -> tuple[Rule, ...]:
    """Every entry of the file at `path` as `judge` reads it, given how to name the entry and
    the entry itself. The first entry `judge` refuses, or that repeats a boss, refuses the
    whole file."""
    rules: list[Rule] = []
    for number, entry in enumerate(boss_entries(path, refusal), start=1):
        where = entry_place(path, number, entry)
        rule = judge(where, entry)
        if any(known.encounter_id == rule.encounter_id for known in rules):
            raise refusal(f"{where} repeats encounter {rule.encounter_id}: one entry per boss")
        rules.append(rule)
    return tuple(rules)


def is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def is_whole(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def require(
    where: str,
    table: dict[str, Any],
    fields: tuple[str, ...],
    refusal: type[ValueError],
    prefix: str = "",
) -> None:
    """Refuse a table that lacks any of `fields`, naming each after `prefix`."""
    missing = [f"{prefix}{field}" for field in fields if field not in table]
    if missing:
        raise refusal(f"{where} has no {', '.join(missing)}")


def encounter_of(where: str, entry: dict[str, Any], refusal: type[ValueError]) -> int:
    encounter = entry["encounter_id"]
    if not is_whole(encounter):
        raise refusal(f"{where}: encounter_id must be a whole number, not {encounter!r}")
    return int(encounter)


def check_verified(where: str, entry: dict[str, Any], refusal: type[ValueError]) -> None:
    """Refuse an entry whose `verified` is not the date it was measured on."""
    verified = entry["verified"]
    if not isinstance(verified, str) or not is_date(verified):
        raise refusal(f'{where}: verified must be a date written "YYYY-MM-DD", not {verified!r}')


def milliseconds(
    where: str, entry: dict[str, Any], field: str, refusal: type[ValueError]
) -> int:
    """`field`'s positive number of seconds, in milliseconds."""
    seconds = entry[field]
    if not is_number(seconds) or round(float(seconds) * 1000) <= 0:
        raise refusal(f"{where}: {field} must be a positive number of seconds, not {seconds!r}")
    return round(float(seconds) * 1000)

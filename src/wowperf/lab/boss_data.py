# ABOUTME: Reads the raid lab's boss files, one TOML file per boss, and holds their shared checks.
# ABOUTME: Each table's reader judges its fields: wipe_calls.py, glossary.py, or its mechanic.

import math
import tomllib
from datetime import date
from pathlib import Path
from typing import Any, NamedTuple

from wowperf.adapters.config.toml import DATA_DIR

BOSSES_DIR = DATA_DIR / "lab" / "bosses"


class BossDataError(ValueError):
    """A boss file, or the file of the defensives' sentences, holds what the lab cannot apply.
    The message names the file and, in a boss file, the table."""


class BossFile(NamedTuple):
    """One boss's file: where it is, the boss it is for, and its tables by name."""

    path: Path
    encounter_id: int
    tables: dict[str, dict[str, Any]]


def read_boss_files(directory: Path | None = None) -> tuple[BossFile, ...]:
    """Every boss file of `directory`, or of `BOSSES_DIR` as it stands at the call, by file
    name. A directory that is missing is a `FileNotFoundError`: the lab ships its boss files,
    so their absence is an installation at fault, not a lab that knows no boss. A boss with
    no file is no error, and the first file that cannot be read refuses them all."""
    source = BOSSES_DIR if directory is None else directory
    if not source.is_dir():
        raise FileNotFoundError(f"No boss files at {source}")
    files: list[BossFile] = []
    for path in sorted(source.glob("*.toml")):
        file = _boss_file(path)
        twin = next((known for known in files if known.encounter_id == file.encounter_id), None)
        if twin is not None:
            raise BossDataError(
                f"{path} repeats encounter {file.encounter_id}, which {twin.path.name} is "
                "already for: one file per boss"
            )
        files.append(file)
    return tuple(files)


def read_document(path: Path) -> dict[str, Any]:
    """The whole of a data file of the lab's own."""
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise BossDataError(f"{path} is not valid TOML: {error}") from error


def _boss_file(path: Path) -> BossFile:
    document = read_document(path)
    if "encounter_id" not in document:
        raise BossDataError(f"{path} has no encounter_id")
    encounter = document.pop("encounter_id")
    if not is_whole(encounter):
        raise BossDataError(f"{path}: encounter_id must be a whole number, not {encounter!r}")
    for name, table in document.items():
        if not isinstance(table, dict):
            raise BossDataError(
                f"{path}: {name} must be a table, [{name}]; beside its tables, a boss file "
                "holds its encounter_id alone"
            )
    return BossFile(path, encounter, document)


def table_place(file: BossFile, name: str) -> str:
    """How a refusal names a table: the file and the table's name."""
    return f"{file.path}, [{name}]"


def is_date(text: str) -> bool:
    """Whether `text` is a date written as the data files write one, "2026-12-20"."""
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def is_whole(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def require(where: str, table: dict[str, Any], fields: tuple[str, ...], prefix: str = "") -> None:
    """Refuse a table that lacks any of `fields`, naming each after `prefix`."""
    missing = [f"{prefix}{field}" for field in fields if field not in table]
    if missing:
        raise BossDataError(f"{where} has no {', '.join(missing)}")


def check_verified(where: str, table: dict[str, Any]) -> None:
    """Refuse a table whose `verified` is not the date it was measured on."""
    verified = table["verified"]
    if not isinstance(verified, str) or not is_date(verified):
        raise BossDataError(
            f'{where}: verified must be a date written "YYYY-MM-DD", not {verified!r}'
        )


def check_ids(where: str, table: dict[str, Any], fields: tuple[str, ...]) -> None:
    """Refuse a table one of whose `fields` is not an id of the game."""
    for field in fields:
        if not is_whole(table[field]) or table[field] <= 0:
            raise BossDataError(
                f"{where}: {field} must be a positive whole number, not {table[field]!r}"
            )


def difficulties_of(where: str, table: dict[str, Any]) -> tuple[int, ...]:
    """The difficulties whose logs the table was checked against."""
    difficulties = table["difficulties"]
    if (
        not isinstance(difficulties, list)
        or not difficulties
        or not all(map(is_whole, difficulties))
        or len(set(difficulties)) != len(difficulties)
    ):
        raise BossDataError(
            f"{where}: difficulties must be a list of one or more whole numbers, each once, "
            f"not {difficulties!r}"
        )
    return tuple(difficulties)


def milliseconds(where: str, table: dict[str, Any], field: str) -> int:
    """`field`'s positive number of seconds, in milliseconds."""
    seconds = table[field]
    if not is_number(seconds) or round(float(seconds) * 1000) <= 0:
        raise BossDataError(
            f"{where}: {field} must be a positive number of seconds, not {seconds!r}"
        )
    return round(float(seconds) * 1000)

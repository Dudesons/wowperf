# ABOUTME: The name and the tree of each talent of the game, from data/lab/talents.toml.
# ABOUTME: Pure once read. A talent the file does not hold has no name, and none is guessed.

from collections.abc import Mapping
from enum import StrEnum
from pathlib import Path
from typing import Any, NamedTuple

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.lab.boss_data import (
    BossDataError,
    check_ids,
    check_verified,
    read_document,
    require,
)

TALENTS_PATH = DATA_DIR / "lab" / "talents.toml"

HERO_TREES = "hero_trees"
SPELL, NAME = "spell", "name"


class Tree(StrEnum):
    CLASS = "class"
    SPEC = "spec"
    HERO = "hero"


FIELDS = ("build", "verified", HERO_TREES, *Tree)


class Talent(NamedTuple):
    """One talent: its number in the log, its name, the spell it gives and the tree it is in."""

    entry_id: int
    name: str
    spell_id: int
    tree: Tree


class TalentNames(NamedTuple):
    """The talents by their number, the hero trees by that of the talent that chooses one, and
    the build of the game both were read in."""

    build: str
    talents: Mapping[int, Talent]
    hero_trees: Mapping[int, str]


NO_TALENT_NAMES = TalentNames("", {}, {})


def _text(where: str, field: str, value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BossDataError(f"{where}: {field} must be a text, not {value!r}")
    return value


def _entries(where: str, name: str, table: Any) -> dict[int, Any]:
    if not isinstance(table, dict):
        raise BossDataError(f"{where}: {name} must be a table, not {table!r}")
    for key in table:
        if not key.isdecimal() or str(int(key)) != key:
            raise BossDataError(f"{where}, [{name}]: {key} must be keyed by a game id")
    return {int(key): value for key, value in table.items()}


def load_talent_names(path: Path | None = None) -> TalentNames:
    """The names, from `path` or from `TALENTS_PATH`, which the lab ships."""
    source = TALENTS_PATH if path is None else path
    if not source.is_file():
        raise FileNotFoundError(f"No talent names at {source}")
    where = str(source)
    document = read_document(source)
    require(where, document, FIELDS)
    unread = sorted(document.keys() - set(FIELDS))
    if unread:
        raise BossDataError(f"{where}: {', '.join(unread)} is read by nothing")
    check_verified(where, document)
    hero_trees = {
        entry_id: _text(f"{where}, [{HERO_TREES}], {entry_id}", NAME, name)
        for entry_id, name in _entries(where, HERO_TREES, document[HERO_TREES]).items()
    }
    talents: dict[int, Talent] = {}
    for tree in Tree:
        for entry_id, fields in _entries(where, tree, document[tree]).items():
            place = f"{where}, [{tree}], {entry_id}"
            if entry_id in talents or entry_id in hero_trees:
                raise BossDataError(f"{place}: {entry_id} is given twice")
            if not isinstance(fields, dict):
                raise BossDataError(f"{place} must be a table, not {fields!r}")
            require(place, fields, (SPELL, NAME))
            check_ids(place, fields, (SPELL,))
            talents[entry_id] = Talent(
                entry_id, _text(place, NAME, fields[NAME]), fields[SPELL], tree
            )
    return TalentNames(_text(where, "build", document["build"]), talents, hero_trees)

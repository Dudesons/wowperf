# ABOUTME: The file of the characters followed: whose they are, since when, and their keys.
# ABOUTME: The raw answers say nothing of who a key is kept for, so this file alone does.

import json
import re
import tomllib
from collections.abc import Iterable, Mapping
from datetime import date
from pathlib import Path
from typing import Literal, NamedTuple, get_args

from wowperf.adapters.cache.disk import write_atomically
from wowperf.urls import REPORT_CODE, CharacterRef

Kind = Literal["mine", "guest"]


class KeyId(NamedTuple):
    """One key, by its report and its fight there."""

    report_code: str
    fight_id: int

    def __str__(self) -> str:
        return f"{self.report_code}/{self.fight_id}"


def same_character(region: str, realm: str, name: str, ref: CharacterRef) -> bool:
    """Whether a character kept under these is the one at this address."""
    return (region, realm, name.casefold()) == (ref.region, ref.realm, ref.name.casefold())


def file_stem(ref: CharacterRef) -> str:
    """What names the files and folders about one character, however the address writes the
    capitals of their name."""
    return f"{ref.region}-{ref.realm}-{ref.name.casefold()}"


class Person(NamedTuple):
    """One character followed, and their keys by the zone they were ranked in."""

    region: str
    realm: str
    name: str
    kind: Kind
    added: date
    keys: Mapping[int, tuple[KeyId, ...]]

    def is_at(self, ref: CharacterRef) -> bool:
        return same_character(self.region, self.realm, self.name, ref)

    @property
    def held(self) -> frozenset[KeyId]:
        return frozenset(key for keys in self.keys.values() for key in keys)


class PeopleFileError(ValueError):
    """A file of people that cannot be read as one."""


def _key(value: object) -> KeyId:
    match = re.fullmatch(rf"({REPORT_CODE.pattern})/(\d+)", str(value))
    if match is None:
        raise ValueError(f"{value!r} is not a key, written <report>/<fight>")
    return KeyId(match[1], int(match[2]))


def _text(row: Mapping[str, object], field: str) -> str:
    value = row[field]
    if not isinstance(value, str):
        raise ValueError(f"{field} is {value!r}, and must be text")
    return value


def _zone(zone: str, listed: object) -> tuple[int, tuple[KeyId, ...]]:
    if not zone.isdecimal():
        raise ValueError(f"{zone!r} is not a zone's id")
    if not isinstance(listed, list):
        raise ValueError(f"zone {zone} must list its keys")
    return int(zone), tuple(_key(one) for one in listed)


def _person(row: Mapping[str, object]) -> Person:
    for field in row:
        if field not in Person._fields:
            raise ValueError(f"{field!r} is not a field of a character")
    for field in ("region", "realm", "name", "kind", "added"):
        if field not in row:
            raise ValueError(f"lacks its {field!r}")
    kind, added, keys = row["kind"], row["added"], row.get("keys", {})
    if kind not in get_args(Kind):
        raise ValueError(f"kind is {kind!r}, and must be mine or guest")
    if type(added) is not date:
        raise ValueError(f"added is {added!r}, and must be a day, such as 2026-12-30")
    if not isinstance(keys, dict):
        raise ValueError("keys must name the keys of each zone")
    return Person(
        _text(row, "region").lower(), _text(row, "realm").lower(), _text(row, "name"),
        "mine" if kind == "mine" else "guest", added,
        dict(_zone(zone, listed) for zone, listed in keys.items()),
    )


def _people(document: Mapping[str, object]) -> tuple[Person, ...]:
    for name in document:
        if name != "character":
            raise ValueError(f"{name!r} is not something this file holds")
    rows = document.get("character", [])
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("each character is written under [[character]]")
    people: list[Person] = []
    for number, row in enumerate(rows, start=1):
        name = row.get("name")
        who = name if isinstance(name, str) and name else f"character {number}"
        try:
            person = _person(row)
        except ValueError as error:
            raise ValueError(f"{who}: {error}") from error
        ref = CharacterRef(person.region, person.realm, person.name, None)
        if any(one.is_at(ref) for one in people):
            raise ValueError(f"{who} ({person.region}, {person.realm}) is there twice")
        people.append(person)
    return tuple(people)


def read_people(path: Path) -> tuple[Person, ...]:
    """Everybody followed, in the file's order; nobody where there is no file.

    Whatever is not understood is refused: the next write would erase it."""
    if not path.exists():
        return ()
    try:
        return _people(tomllib.loads(path.read_text(encoding="utf-8-sig")))
    except ValueError as error:
        # TOMLDecodeError and UnicodeDecodeError both subclass ValueError.
        raise PeopleFileError(f"{path} cannot be read: {error}") from error


def write_people(path: Path, people: Iterable[Person]) -> None:
    """Write the file whole. A comment a hand left in it is not kept."""
    lines = [
        "# The characters whose Mythic+ keys are kept here, written by `wowperf keys`.",
        "# Under [character.keys], each zone's id names the keys kept: <report>/<fight>.",
    ]
    for one in people:
        lines += [
            "",
            "[[character]]",
            # A JSON string is a TOML basic string.
            *(
                f"{field} = {json.dumps(value, ensure_ascii=False)}"
                for field, value in (
                    ("region", one.region), ("realm", one.realm), ("name", one.name),
                    ("kind", one.kind),
                )
            ),
            f"added = {one.added.isoformat()}",
            "",
            "[character.keys]",
        ]
        for zone, keys in sorted(one.keys.items()):
            lines.append(f"{zone} = [")
            lines += [f'    "{key}",' for key in sorted(keys)]
            lines.append("]")
    path.parent.mkdir(parents=True, exist_ok=True)
    write_atomically(path, "\n".join(lines) + "\n")


def with_key(person: Person, zone_id: int, key: KeyId) -> Person:
    """The same character, with one key more."""
    kept = person.keys.get(zone_id, ())
    return person if key in kept else person._replace(
        keys={**person.keys, zone_id: (*kept, key)}
    )


def keep(people: Iterable[Person], person: Person) -> tuple[Person, ...]:
    """Everybody, `person` taking the place of who they were, or the last one."""
    ref = CharacterRef(person.region, person.realm, person.name, None)
    others = list(people)
    for number, one in enumerate(others):
        if one.is_at(ref):
            others[number] = person
            return tuple(others)
    return (*others, person)

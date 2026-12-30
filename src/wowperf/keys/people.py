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


class Person(NamedTuple):
    """One character followed, and their keys by the zone they were ranked in."""

    region: str
    realm: str
    name: str
    kind: Kind
    added: date
    keys: Mapping[int, tuple[KeyId, ...]]

    def is_at(self, ref: CharacterRef) -> bool:
        return (self.region, self.realm, self.name.casefold()) == (
            ref.region, ref.realm, ref.name.casefold()
        )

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


def _person(row: Mapping[str, object]) -> Person:
    kind, added, keys = row["kind"], row["added"], row.get("keys", {})
    if kind not in get_args(Kind):
        raise ValueError(f"kind is {kind!r}, and must be mine or guest")
    if type(added) is not date:
        raise ValueError(f"added is {added!r}, and must be a day, such as 2026-12-30")
    if not isinstance(keys, dict):
        raise ValueError("keys must name the keys of each zone")
    return Person(
        str(row["region"]), str(row["realm"]), str(row["name"]),
        "mine" if kind == "mine" else "guest", added,
        {int(zone): tuple(_key(one) for one in listed) for zone, listed in keys.items()},
    )


def read_people(path: Path) -> tuple[Person, ...]:
    """Everybody followed, in the file's order; nobody where there is no file."""
    if not path.exists():
        return ()
    try:
        document = tomllib.loads(path.read_text(encoding="utf-8-sig"))
        return tuple(_person(row) for row in document.get("character", ()))
    except KeyError as error:
        raise PeopleFileError(f"{path}: a character lacks its {error}") from error
    except (ValueError, TypeError, AttributeError) as error:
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

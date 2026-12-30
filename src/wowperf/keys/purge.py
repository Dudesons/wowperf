# ABOUTME: Takes one guest out: their keys, but for those kept for somebody else too.
# ABOUTME: Counts before it removes, and can be run again where it was stopped.

from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

from wowperf.keys.load import forget_keys
from wowperf.keys.people import KeyId, Person, write_people
from wowperf.storage.files import RawFiles
from wowperf.urls import CharacterRef


class Leaving(NamedTuple):
    """What goes with a guest, and what stays although it is theirs."""

    person: Person
    keys: tuple[KeyId, ...]
    shared: tuple[KeyId, ...]


def leaving(people: Sequence[Person], ref: CharacterRef) -> Leaving:
    """The keys that go with this guest: theirs, and nobody else's."""
    found = next((one for one in people if one.is_at(ref)), None)
    if found is None:
        raise ValueError(f"No key is kept for {ref.name} ({ref.region}, {ref.realm})")
    if found.kind == "mine":
        raise ValueError(
            f"{found.name} is kept as yours, not as a guest: nothing is removed. Set their kind "
            "to guest in people.toml first if that is what you want"
        )
    others = frozenset(key for one in people if one is not found for key in one.held)
    return Leaving(
        found, tuple(sorted(found.held - others)), tuple(sorted(found.held & others))
    )


def remove_guest(
    path: Path, database: Path, files: RawFiles, people: Sequence[Person], gone: Leaving
) -> None:
    """Remove the guest: the raw answers, the rows, and last their name, so that a removal that
    stopped is finished by the same command."""
    staying = [one for one in people if one != gone.person]
    for key in gone.keys:
        files.remove_fight(*key)
    forget_keys(database, staying, gone.keys)
    write_people(path, staying)

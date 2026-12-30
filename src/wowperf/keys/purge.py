# ABOUTME: Takes one guest out: their keys, but for those kept for somebody else too.
# ABOUTME: Counts before it removes, and can be run again where it was stopped.

from collections.abc import Collection, Sequence
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.keys.load import forget_keys
from wowperf.keys.people import KeyId, Person, write_people
from wowperf.keys.tables import open_base
from wowperf.storage.files import RawFiles
from wowperf.storage.opening import StoreError
from wowperf.storage.rewriting import rewrite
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
        elsewhere = "".join(
            f"; one of that name is kept at {one.region}, {one.realm}"
            for one in people if one.name.casefold() == ref.name.casefold()
        )
        raise ValueError(f"No key is kept for {ref.name} ({ref.region}, {ref.realm}){elsewhere}")
    if found.kind == "mine":
        raise ValueError(
            f"{found.name} is kept as yours, not as a guest: nothing is removed. Set their kind "
            "to guest in people.toml first if that is what you want"
        )
    others = frozenset(key for one in people if one is not found for key in one.held)
    return Leaving(
        found, tuple(sorted(found.held - others)), tuple(sorted(found.held & others))
    )


def on_disk(files: RawFiles, keys: Sequence[KeyId]) -> int:
    """How many of these keys the raw store holds anything of."""
    return sum(files.directory(*key).is_dir() for key in keys)


def remove_purged(
    files: RawFiles, before: Sequence[Person], now: Sequence[Person], touched: Collection[KeyId]
) -> frozenset[KeyId]:
    """Deal with characters followed when a fetch began who are not any more, and return the
    keys that were theirs and are nobody's now, which are not to be loaded.

    Of those the fetch touched, the ones of a guest are removed, which finishes a purge made
    meanwhile. Nothing of a character kept as mine is ever removed: `keys purge` refuses to, so
    their going is a change made to the file by hand, and their answers stay."""
    refs = [CharacterRef(one.region, one.realm, one.name, None) for one in before]
    gone = [
        one for one, ref in zip(before, refs, strict=True)
        if not any(other.is_at(ref) for other in now)
    ]
    held = frozenset(key for one in now for key in one.held)
    mine = frozenset(key for one in gone if one.kind == "mine" for key in one.held)
    guests = frozenset(key for one in gone if one.kind == "guest" for key in one.held)
    for key in (guests - mine - held) & frozenset(touched):
        files.remove_fight(*key)
    return (mine | guests) - held


def remove_guest(
    path: Path, database: Path, files: RawFiles, people: Sequence[Person], gone: Leaving
) -> None:
    """Remove the guest: the base first, then the raw answers, and last their name.

    The base goes whole or not at all, written afresh so that no byte of theirs stays in it, and
    one that cannot be opened is refused before anything is removed. Their name goes last, so
    that a removal that stopped is finished by the same command. A report's own answers go with
    its last fetched key."""
    staying = [one for one in people if one != gone.person]
    if database.exists():
        # Refused here by its own path, under another version or held, before anything goes.
        open_base(database).close()
        try:
            rewrite(database, lambda working: forget_keys(working, staying, gone.keys))
        except (duckdb.Error, StoreError, OSError) as error:
            # What failed inside was working on a copy, gone by now: the reader is told of
            # the base alone.
            said = str(error)
            for suffix in ("purging", "fresh"):
                said = said.replace(f"{database.name}.{suffix}", database.name)
            raise StoreError(
                f"Writing the base of keys at {database} without {gone.person.name} failed, and "
                f"it was left as it was, as was every raw file: {said}"
            ) from error
    for key in gone.keys:
        files.remove_fight(*key)
    write_people(path, staying)

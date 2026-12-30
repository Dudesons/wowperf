# ABOUTME: Takes out a guest, or the players of samples, with the keys nobody else needs.
# ABOUTME: Counts before it removes, and can be run again where it was stopped.

from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.keys.load import forget_keys
from wowperf.keys.people import KeyId, Person, write_people
from wowperf.keys.samples import Sample, held_by, write_samples
from wowperf.keys.tables import open_base
from wowperf.storage.files import RawFiles
from wowperf.storage.opening import StoreError
from wowperf.storage.rewriting import rewrite
from wowperf.urls import CharacterRef


class Leaving(NamedTuple):
    """What a removal takes. `who` it is about, the keys that go, those that stay since somebody
    else needs them, and who and what is left once it is done."""

    who: str
    keys: tuple[KeyId, ...]
    shared: tuple[KeyId, ...]
    people: tuple[Person, ...]
    samples: tuple[Sample, ...]


def _leaving(
    who: str, gone_people: Sequence[Person], gone_samples: Sequence[Sample],
    people: Sequence[Person], samples: Sequence[Sample],
) -> Leaving:
    left_people = tuple(one for one in people if one not in gone_people)
    left_samples = tuple(one for one in samples if one not in gone_samples)
    theirs = held_by(gone_people, gone_samples)
    needed = held_by(left_people, left_samples)
    return Leaving(
        who, tuple(sorted(theirs - needed)), tuple(sorted(theirs & needed)),
        left_people, left_samples,
    )


def _found(people: Sequence[Person], ref: CharacterRef) -> Person:
    found = next((one for one in people if one.is_at(ref)), None)
    if found is None:
        elsewhere = "".join(
            f"; one of that name is kept at {one.region}, {one.realm}"
            for one in people if one.name.casefold() == ref.name.casefold()
        )
        raise ValueError(f"No key is kept for {ref.name} ({ref.region}, {ref.realm}){elsewhere}")
    return found


def leaving(
    people: Sequence[Person], samples: Sequence[Sample], ref: CharacterRef
) -> Leaving:
    """What goes with this guest: their keys and their samples, but for the keys somebody else
    needs."""
    found = _found(people, ref)
    if found.kind == "mine":
        raise ValueError(
            f"{found.name} is kept as yours, not as a guest: nothing is removed. Set their kind "
            "to guest in people.toml first if that is what you want"
        )
    theirs = [one for one in samples if one.is_for(found)]
    return _leaving(found.name, [found], theirs, people, samples)


def references_leaving(
    people: Sequence[Person], samples: Sequence[Sample], ref: CharacterRef | None = None,
    zone_id: int | None = None,
) -> Leaving:
    """What goes with every sample, or with those of one character or of one season."""
    person = None if ref is None else _found(people, ref)
    chosen = [
        one for one in samples
        if (person is None or one.is_for(person)) and zone_id in (None, one.zone_id)
    ]
    return _leaving(
        "every sample" if person is None else f"the samples of {person.name}", [], chosen,
        people, samples,
    )


def dropping(
    people: Sequence[Person], samples: Sequence[Sample], person: Person,
    dropped: Sequence[Sample],
) -> Leaving:
    """What goes with samples that are to be drawn again."""
    return _leaving(f"the samples of {person.name}", [], dropped, people, samples)


def on_disk(files: RawFiles, keys: Sequence[KeyId]) -> int:
    """How many of these keys the raw store holds anything of."""
    return sum(files.directory(*key).is_dir() for key in keys)


def remove(
    people_file: Path, samples_file: Path, database: Path, files: RawFiles, gone: Leaving
) -> None:
    """Remove what leaves: the base first, then the raw answers, then the samples, and last the
    name of a guest.

    The base goes whole or not at all, written afresh so that no byte of theirs stays in it, and
    one that cannot be opened is refused before anything is removed. The files that say what is
    kept go last, so that a removal that stopped is finished by the same command. A report's own
    answers go with its last fetched key."""
    if database.exists():
        # Refused here by its own path, under another version or held, before anything goes.
        open_base(database).close()
        try:
            rewrite(
                database,
                lambda working: forget_keys(working, gone.people, gone.samples, gone.keys),
            )
        except (duckdb.Error, StoreError, OSError) as error:
            # What failed inside was working on a copy, gone by now: the reader is told of
            # the base alone.
            said = str(error)
            for suffix in ("purging", "fresh"):
                said = said.replace(f"{database.name}.{suffix}", database.name)
            raise StoreError(
                f"Writing the base of keys at {database} without {gone.who} failed, and "
                f"it was left as it was, as was every raw file: {said}"
            ) from error
    for key in gone.keys:
        files.remove_fight(*key)
    if samples_file.exists():
        write_samples(samples_file, gone.samples)
    write_people(people_file, gone.people)

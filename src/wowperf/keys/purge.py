# ABOUTME: Takes out a guest, or the players of samples, with the keys nobody else needs.
# ABOUTME: Counts before it removes, and can be run again where it was stopped.

from collections.abc import Collection, Sequence
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.keys.load import base_names, forget_keys
from wowperf.keys.people import KeyId, Person, read_people, write_people
from wowperf.keys.samples import Sample, held_by, read_samples, write_samples
from wowperf.keys.tables import open_base
from wowperf.storage.files import RawFiles
from wowperf.storage.opening import StoreError
from wowperf.storage.rewriting import rewrite
from wowperf.urls import CharacterRef


class Leaving(NamedTuple):
    """What a removal takes. `who` it is about, the keys that go, those that stay since somebody
    else needs them, who and what is left once it is done, and how many samples go."""

    who: str
    keys: tuple[KeyId, ...]
    shared: tuple[KeyId, ...]
    people: tuple[Person, ...]
    samples: tuple[Sample, ...]
    samples_gone: int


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
        left_people, left_samples, len(samples) - len(left_samples),
    )


def _unknown(people: Sequence[Person], ref: CharacterRef) -> ValueError:
    elsewhere = "".join(
        f"; one of that name is kept at {one.region}, {one.realm}"
        for one in people if one.name.casefold() == ref.name.casefold()
    )
    return ValueError(f"No key is kept for {ref.name} ({ref.region}, {ref.realm}){elsewhere}")


def leaving(
    people: Sequence[Person], samples: Sequence[Sample], ref: CharacterRef
) -> Leaving:
    """What goes with this guest: their keys and their samples, but for the keys somebody else
    needs."""
    found = next((one for one in people if one.is_at(ref)), None)
    if found is None:
        raise _unknown(people, ref)
    if found.kind == "mine":
        raise ValueError(
            f"{found.name} is kept as yours, not as a guest: nothing is removed. Set their kind "
            "to guest in people.toml first if that is what you want"
        )
    theirs = [one for one in samples if one.is_for(found)]
    return _leaving(found.name, [found], theirs, people, samples)


def _none_kept(theirs: Sequence[Sample], name: str | None, zone_id: int | None) -> ValueError:
    """The refusal of a choice that holds no sample: `theirs` are those of the character it
    names, or every one."""
    of_zone = "" if zone_id is None else f" of zone {zone_id}"
    for_them = "" if name is None else f" for {name}"
    said = f"No sample{of_zone} is kept{for_them}"
    zones = sorted({one.zone_id for one in theirs})
    if zones:
        kept = "those kept" if name is None else "those kept for them"
        numbers = ", ".join(str(one) for one in zones)
        said += f": {kept} are of {'zone' if len(zones) == 1 else 'zones'} {numbers}"
    return ValueError(said)


def references_leaving(
    people: Sequence[Person], samples: Sequence[Sample], ref: CharacterRef | None = None,
    zone_id: int | None = None,
) -> Leaving:
    """What goes with every sample, or with those of one character or of one season. A
    character's samples are found by the address, whether or not they are still followed."""
    theirs = [one for one in samples if ref is None or one.is_at(ref)]
    name = None
    if ref is not None:
        person = next((one for one in people if one.is_at(ref)), None)
        if person is None and not theirs:
            raise _unknown(people, ref)
        name = theirs[0].name if person is None else person.name
    chosen = [one for one in theirs if zone_id in (None, one.zone_id)]
    if not chosen:
        raise _none_kept(theirs, name, zone_id)
    who = "every sample" if name is None else f"the samples of {name}"
    if zone_id is not None:
        who += f" of zone {zone_id}" if name is None else f" in zone {zone_id}"
    return _leaving(who, [], chosen, people, samples)


def dropping(
    people: Sequence[Person], samples: Sequence[Sample], person: Person,
    dropped: Sequence[Sample],
) -> Leaving:
    """What goes with samples that are to be drawn again."""
    return _leaving(f"the samples of {person.name}", [], dropped, people, samples)


def losing(
    people: Sequence[Person], samples: Sequence[Sample], refused: Collection[KeyId]
) -> Leaving:
    """What goes with players whose key Warcraft Logs refused, `samples` no longer holding
    them."""
    lost, needed = frozenset(refused), held_by(people, samples)
    return Leaving(
        "the players whose key was refused", tuple(sorted(lost - needed)),
        tuple(sorted(lost & needed)), tuple(people), tuple(samples), 0,
    )


def on_disk(files: RawFiles, keys: Sequence[KeyId]) -> int:
    """How many of these keys the raw store holds anything of."""
    return sum(files.directory(*key).is_dir() for key in keys)


def take_out(
    database: Path, files: RawFiles, gone: Leaving, *, where_named: bool = False
) -> None:
    """Take the keys that go out of the base, then out of the raw store. The files that say what
    is kept are the caller's to write, and last: until then they still name the keys, and the
    same command finishes what was stopped.

    The base goes whole or not at all, written afresh so that no byte of theirs stays in it, and
    one that cannot be opened is refused before anything is removed. With `where_named`, a base
    that says nothing of these keys is left as it is. A report's own answers go with its last
    fetched key."""
    if database.exists() and (not where_named or base_names(database, gone.keys)):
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


def remove(
    people_file: Path, samples_file: Path, database: Path, files: RawFiles, gone: Leaving
) -> None:
    """Remove what leaves: the base first, then the raw answers (`take_out`), then the samples,
    and last the name of a guest. Each file is written only where what it holds changes: writing
    loses what a hand added to it."""
    take_out(database, files, gone)
    if read_samples(samples_file) != gone.samples:
        write_samples(samples_file, gone.samples)
    if read_people(people_file) != gone.people:
        write_people(people_file, gone.people)

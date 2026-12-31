# ABOUTME: The file of the samples: which players each character is compared with, and their keys.
# ABOUTME: The raw answers say nothing of why a key is kept, so this file alone does.

from collections.abc import Collection, Iterable, Sequence
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from wowperf.adapters.cache.disk import write_atomically
from wowperf.keys.board import BoardRow
from wowperf.keys.people import KeyId, Person, same_character
from wowperf.urls import REPORT_CODE, CharacterRef

Kind = Literal["level", "best"]
"""The two samples: the players nearest the character's score in their region, and the first of
the world's board."""


class _Strict(BaseModel):
    """Whatever the file holds that is not understood is refused: the next write would erase it."""

    model_config = ConfigDict(frozen=True, extra="forbid")


class Reference(_Strict):
    """One player of a sample, by their row on the board, and the day they were taken."""

    report_code: Annotated[str, Field(pattern=rf"^(?:{REPORT_CODE.pattern})$")]
    fight_id: Annotated[int, Field(gt=0)]
    name: str
    server: str
    region: str
    score: float
    start_time_ms: int
    duration_ms: int
    drawn: date

    @property
    def key(self) -> KeyId:
        return KeyId(self.report_code, self.fight_id)

    @property
    def row(self) -> BoardRow:
        return BoardRow(
            self.name, self.server, self.region, self.score, self.start_time_ms,
            self.duration_ms, self.key,
        )


def reference(row: BoardRow, drawn: date) -> Reference:
    fields = row._asdict()
    key = fields.pop("key")
    return Reference(**fields, **key._asdict(), drawn=drawn)


class Sample(_Strict):
    """One sample of one character: at one dungeon, one key level and one specialisation.

    `score` is the character's own when its first players were drawn, and `wanted` the most
    players ever asked for. `unreadable` counts those drawn whose key was refused before the base
    held it, and who were replaced where the board held another. `missing` says why the board
    gave nobody, or why none it gave is held: a sample with no player always says it."""

    region: str
    realm: str
    name: str
    zone_id: int
    encounter_id: int
    dungeon: str
    keystone_level: int
    class_name: str
    spec: str
    kind: Kind
    score: float
    wanted: int
    unreadable: int = 0
    missing: str = ""
    references: tuple[Reference, ...] = ()

    def is_at(self, ref: CharacterRef) -> bool:
        return same_character(self.region, self.realm, self.name, ref)

    def is_for(self, person: Person) -> bool:
        return self.is_at(CharacterRef(person.region, person.realm, person.name, None))

    @property
    def slot(self) -> tuple[str, str, str, int, int, str, Kind]:
        """What a character has one sample of, at one level at a time. Each zone, a season's, has
        its own, and they stand side by side until they are purged."""
        return (
            self.region, self.realm, self.name.casefold(), self.zone_id, self.encounter_id,
            self.spec, self.kind,
        )

    @property
    def held(self) -> frozenset[KeyId]:
        return frozenset(one.key for one in self.references)


class _File(_Strict):
    samples: tuple[Sample, ...]


class SamplesFileError(ValueError):
    """A file of samples that cannot be read as one."""


def read_samples(path: Path) -> tuple[Sample, ...]:
    """Every sample drawn, in the file's order; none where there is no file."""
    if not path.exists():
        return ()
    try:
        samples = _File.model_validate_json(path.read_bytes()).samples
    except ValidationError as error:
        first = error.errors()[0]
        where = ".".join(str(part) for part in first["loc"])
        raise SamplesFileError(
            f"{path} cannot be read: {f'{where}: ' if where else ''}{first['msg']}"
        ) from error
    if len({one.slot for one in samples}) != len(samples):
        raise SamplesFileError(f"{path} cannot be read: it holds one sample twice")
    return samples


def write_samples(path: Path, samples: Iterable[Sample]) -> None:
    """Write the file whole."""
    path.parent.mkdir(parents=True, exist_ok=True)
    write_atomically(path, _File(samples=tuple(samples)).model_dump_json(indent=1) + "\n")


def put(samples: Sequence[Sample], sample: Sample) -> tuple[Sample, ...]:
    """Every sample, this one taking the place of the one it was, or the last."""
    others = list(samples)
    for number, one in enumerate(others):
        if one.slot == sample.slot:
            others[number] = sample
            return tuple(others)
    return (*others, sample)


def held_by(people: Iterable[Person], samples: Iterable[Sample]) -> frozenset[KeyId]:
    """Every key somebody followed holds, or a sample."""
    return frozenset().union(*(one.held for one in people), *(one.held for one in samples))


def only_references(people: Iterable[Person], samples: Iterable[Sample]) -> frozenset[KeyId]:
    """The keys here for a comparison alone."""
    return held_by((), samples) - held_by(people, ())


def zones_of(people: Collection[Person], samples: Collection[Sample]) -> dict[KeyId, int]:
    """The zone each key was ranked in, as whoever it is kept for says."""
    return {
        **{key: one.zone_id for one in samples for key in one.held},
        **{key: zone for one in people for zone, keys in one.keys.items() for key in keys},
    }

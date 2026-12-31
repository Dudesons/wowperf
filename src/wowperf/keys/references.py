# ABOUTME: Draws a character's two samples at each dungeon, and fetches the keys of their players.
# ABOUTME: A sample stays as drawn until the character's key level changes; one cut short goes on.

import time
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from datetime import UTC, date, datetime
from itertools import islice
from typing import NamedTuple

import httpx

from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.pagination import Execute
from wowperf.domain.character.model import RankedRun, Zone
from wowperf.keys.board import LAST_PAGE, Board, BoardRow, best_rows, rows_near
from wowperf.keys.draw import Start, nearest_first, usable
from wowperf.keys.fetch import fetch_keys
from wowperf.keys.people import KeyId, Person
from wowperf.keys.purge import Leaving, losing
from wowperf.keys.samples import Kind, Sample, only_references, put, reference
from wowperf.storage.budget import CeilingReached, Client
from wowperf.storage.files import RawFiles

REFERENCE_POINTS = 27.0
"""What one reference costs to fetch: 26.7 over 30 real ones, measured 2026-12-30, without the
healing before its deaths, which only the death cards of a key of one's own read."""

SPARE = 3
"""How many rows are read for each player wanted: some are of a key already taken, and some of
one that cannot be read."""

KINDS: tuple[Kind, ...] = ("level", "best")

STOPS = (CeilingReached, WclError, httpx.HTTPError)
"""What stops a board from being read, and no fault of ours."""


class Drawing:
    """One sample as it stands, and the board its next players come from, read only once one is
    needed."""

    def __init__(
        self, sample: Sample, start: Start, board: Board, person: Person,
        own: Sequence[RankedRun],
    ) -> None:
        self.sample = sample
        self._start = start
        self._board = board
        self._person = person
        self._own = own
        self._rows: Iterator[BoardRow] | None = None
        self._lost: list[BoardRow] = []

    def _read(self) -> Sequence[BoardRow]:
        """The rows in the order they are taken, saying in the sample why there are none."""
        wanted, missing = self.sample.wanted * SPARE, ""
        rows: Sequence[BoardRow] | None
        if self.sample.kind == "best":
            rows = best_rows(self._board, wanted)
        else:
            rows = rows_near(self._board, self._start.score, wanted)
        if rows is None:
            bottom = self._board.page(LAST_PAGE).bottom
            missing = (
                f"the {LAST_PAGE * 100} keys the board gives at most stop at a score of "
                f"{bottom:.1f}, above the character's {self._start.score:.1f}"
            )
        elif not rows:
            missing = "the board holds no key with a public log"
        # The board is walked from its start again, over whoever an earlier run could not read.
        self.sample = self.sample.model_copy(
            update={"missing": missing, "unreadable": len(self._lost)}
        )
        if self.sample.kind == "best":
            return rows or ()
        return nearest_first(rows or (), self._start)

    def fill(self, today: date) -> None:
        """Take players until the sample has as many as wanted, or the rows read hold no more."""
        short = self.sample.wanted - len(self.sample.references)
        if short <= 0:
            return
        if self._rows is None:
            self._rows = usable(
                self._read(), self._person, self._own,
                [*(one.row for one in self.sample.references), *self._lost],
            )
        found = tuple(reference(row, today) for row in islice(self._rows, short))
        self.sample = self.sample.model_copy(
            update={"references": (*self.sample.references, *found)}
        )

    def drop(self, keys: Collection[KeyId]) -> None:
        """Leave out the players whose key was refused, count them, and draw none of them
        again."""
        lost = [one.row for one in self.sample.references if one.key in keys]
        self._lost += lost
        self.sample = self.sample.model_copy(update={
            "references": tuple(
                one for one in self.sample.references if one.key not in keys
            ),
            "unreadable": self.sample.unreadable + len(lost),
        })


def outdated(
    samples: Sequence[Sample], person: Person, zone_id: int, spec: str,
    starts: Mapping[int, Start],
) -> tuple[Sample, ...]:
    """The character's samples drawn at another key level than their best key is at now, or in
    another season of the same dungeon."""
    return tuple(
        one for one in samples
        if one.is_for(person) and one.spec == spec and one.encounter_id in starts
        and (one.zone_id, one.keystone_level)
        != (zone_id, starts[one.encounter_id].keystone_level)
    )


def drawings(
    ask: Execute, person: Person, zone: Zone, class_name: str, spec: str,
    starts: Mapping[int, Start], ranked: Sequence[RankedRun], samples: Sequence[Sample],
    count: int,
) -> list[Drawing]:
    """Both samples of each dungeon the character has a best key in, as `samples` holds them, or
    empty. Nothing is asked for yet."""
    held = {one.slot: one for one in samples}
    found = []
    for dungeon in zone.dungeons:
        start = starts.get(dungeon.encounter_id)
        if start is None:
            continue
        own = [run for run in ranked if run.encounter_id == dungeon.encounter_id]
        for kind in KINDS:
            empty = Sample(
                region=person.region, realm=person.realm, name=person.name,
                zone_id=zone.zone_id, encounter_id=dungeon.encounter_id, dungeon=dungeon.name,
                keystone_level=start.keystone_level, class_name=class_name, spec=spec, kind=kind,
                score=start.score, wanted=count,
            )
            sample = held.get(empty.slot, empty)
            board = Board(
                ask, dungeon.encounter_id, start.keystone_level, class_name, spec,
                person.region if kind == "level" else None,
            )
            found.append(Drawing(
                sample.model_copy(update={"wanted": max(count, len(sample.references))}),
                start, board, person, own,
            ))
    return found


class Fetching(NamedTuple):
    """What became of the samples' keys: every sample as it now stands, the keys that got an
    answer, those left for another run, those not fetched whole though nobody refused them, with
    why, and those Warcraft Logs refused, whose players were left. `stopped` is what stopped a
    board from being read again, and the run with it."""

    samples: tuple[Sample, ...]
    renewed: frozenset[KeyId]
    left: frozenset[KeyId]
    unfetched: tuple[tuple[KeyId, str], ...]
    refused: tuple[tuple[KeyId, str], ...]
    stopped: Exception | None


def _utc_now() -> datetime:
    return datetime.now(UTC)


def fetch_samples(
    client: Client,
    files: RawFiles,
    people: Sequence[Person],
    samples: Sequence[Sample],
    drawn: Sequence[Drawing],
    write: Callable[[tuple[Sample, ...]], None],
    take_out: Callable[[Leaving], None],
    *,
    reserve: float,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None],
    now: Callable[[], datetime] = _utc_now,
    answered: Callable[[], None] = lambda: None,
) -> Fetching:
    """Fetch the keys of these samples, one sample after another, and replace each player whose
    key Warcraft Logs refused by the next of the board, until more are lost than are wanted.

    `write` is given every sample before a key of it is fetched, so that no key is ever here for
    nobody. A key refused goes by `take_out`, before `write` is given samples that no longer name
    it: a run stopped between the two leaves a name without a log, which the next run asks for
    again, and never another player's log that no purge finds. A key that failed otherwise stays
    in its sample with its answers, for the next run: the fault may be the network's, or this
    program's own. The first key that does not fit under a ceiling ends the run, as does a board
    that cannot be read again: what is left is in the file."""
    standing = tuple(samples)
    for drawing in drawn:
        standing = put(standing, drawing.sample)
    write(standing)
    here: set[KeyId] = set()
    renewed: set[KeyId] = set()
    left: set[KeyId] = set()
    faulty: set[KeyId] = set()
    unfetched: dict[KeyId, str] = {}
    refused: dict[KeyId, str] = {}
    stopped: Exception | None = None
    for drawing in drawn:
        replaced = 0
        while True:
            asked = [
                one.key for one in drawing.sample.references
                if one.key not in here and one.key not in faulty
            ]
            if left or stopped or not asked:
                left |= set(asked)
                break
            fetched = fetch_keys(
                client, files, asked, reserve=reserve, sleep=sleep, say=say, now=now,
                answered=answered, unhealed=only_references(people, standing),
            )
            here |= set(fetched.here)
            renewed |= set(fetched.renewed)
            left |= set(fetched.left)
            lost = frozenset(asked) & frozenset(fetched.refused)
            for key, why in fetched.failed:
                # Not every one was asked for here: another key of a report may have moved.
                (refused if key in lost else unfetched)[key] = why
            faulty |= {key for key, _ in fetched.failed if key in asked and key not in lost}
            if not lost:
                break
            drawing.drop(lost)
            replaced += len(lost)
            if replaced <= drawing.sample.wanted and not left:
                try:
                    drawing.fill(now().date())
                except STOPS as error:
                    stopped = error
            standing = put(standing, drawing.sample)
            take_out(losing(people, standing, lost))
            write(standing)
    return Fetching(
        standing, frozenset(renewed), frozenset(left),
        tuple(one for one in unfetched.items() if one[0] not in refused),
        tuple(refused.items()), stopped,
    )

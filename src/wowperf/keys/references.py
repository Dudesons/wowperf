# ABOUTME: Draws a character's two samples at each dungeon, and fetches the keys of their players.
# ABOUTME: A sample stays as drawn until the character's key level changes; one cut short goes on.

import time
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from datetime import date
from itertools import islice
from typing import NamedTuple

import httpx

from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.pagination import Execute
from wowperf.domain.character.model import RankedRun, Zone
from wowperf.domain.character.selection import choose_spec
from wowperf.keys.board import LAST_PAGE, Board, BoardRow, best_rows, rows_near
from wowperf.keys.draw import Start, nearest_first, usable
from wowperf.keys.fetch import fetch_keys
from wowperf.keys.people import KeyId, Person
from wowperf.keys.raw import is_fetched
from wowperf.keys.samples import (
    Kind,
    Reference,
    Sample,
    held_by,
    only_references,
    put,
    reference,
)
from wowperf.storage.budget import CeilingReached, Client
from wowperf.storage.files import RawFiles

REFERENCE_POINTS = 27.0
"""What one reference costs to fetch: 26.7 over 30 real ones, measured 2026-12-30, without the
healing before its deaths, which only the death cards of a key of one's own read."""

BOARD_POINTS = 3.0
"""About what one sample's board costs to read: its pages are a point each, and three are few."""

SPARE = 3
"""How many rows are read for each player wanted: some are of a key already taken, and some of
one that cannot be read."""

KINDS: tuple[Kind, ...] = ("level", "best")

ONLY_THEIRS = "every row read on the board is the character's own, or of a key they were in"
NONE_READABLE = "no player drawn has a key that could be read"

STOPS = (CeilingReached, WclError, httpx.HTTPError)
"""What stops a board from being read, and no fault of ours."""


class Drawing:
    """One sample as it stands, and the board its next players come from, read only once one is
    needed. `begun` says that the file held it already."""

    def __init__(
        self, sample: Sample, start: Start, board: Board, person: Person,
        own: Sequence[RankedRun], *, begun: bool,
    ) -> None:
        self.sample = sample
        self.begun = begun
        self._start = start
        self._board = board
        self._person = person
        self._own = own
        self._rows: Iterator[BoardRow] | None = None
        self._lost: list[BoardRow] = []
        self._no_rows = sample.missing

    @property
    def read(self) -> bool:
        """Whether its board was read."""
        return self._rows is not None

    @property
    def short(self) -> bool:
        return len(self.sample.references) < self.sample.wanted

    @property
    def gave_up(self) -> bool:
        """Whether more players were lost than are wanted, so that no more are drawn."""
        return len(self._lost) > self.sample.wanted

    def _hold(self, references: tuple[Reference, ...], unreadable: int) -> None:
        """Have the sample hold these players, and say why where there is none."""
        missing = self._no_rows
        if not references and not missing:
            missing = NONE_READABLE if unreadable else ONLY_THEIRS
        self.sample = self.sample.model_copy(update={
            "references": references, "unreadable": unreadable, "missing": missing,
        })

    def _read(self) -> Sequence[BoardRow]:
        """The rows in the order they are taken, keeping why there are none."""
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
        self._no_rows = missing
        if self.sample.kind == "best":
            return rows or ()
        return nearest_first(rows or (), self._start)

    def fill(self, today: date) -> None:
        """Take players until the sample has as many as wanted, or the rows read hold no more."""
        if not self.short:
            return
        if self._rows is None:
            self._rows = usable(
                self._read(), self._person, self._own,
                [*(one.row for one in self.sample.references), *self._lost],
            )
        held = self.sample.references
        found = islice(self._rows, self.sample.wanted - len(held))
        # The board is walked from its start in each run, over whoever an earlier one could not
        # read: they are counted once.
        self._hold((*held, *(reference(row, today) for row in found)), len(self._lost))

    def drop(self, keys: Collection[KeyId]) -> bool:
        """Leave out the players whose key was refused, count them, and draw none of them
        again. Whether there was one."""
        held = self.sample.references
        lost = [one.row for one in held if one.key in keys]
        if lost:
            self._lost += lost
            self._hold(
                tuple(one for one in held if one.key not in keys),
                self.sample.unreadable + len(lost),
            )
        return bool(lost)


def compared_spec(
    ranked: Sequence[RankedRun], kept: Sequence[RankedRun], requested: str | None
) -> str:
    """The specialisation compared: the one asked for, or the one most of the keys kept are in.
    `kept` are those of `ranked` that are kept."""
    asked = None if requested is None else choose_spec(ranked, requested)
    if ranked and not kept:
        raise ValueError(
            "None of the keys kept is ranked any longer: `wowperf keys add` keeps those that are"
        )
    if asked is not None and all(run.spec != asked for run in kept):
        raise ValueError(
            f"No key as {asked} is kept, though some are ranked: `wowperf keys add --level N` "
            "keeps those of a level"
        )
    return asked or choose_spec(kept, None)


def notices(
    zone: Zone, kept: Sequence[RankedRun], spec: str, best: Mapping[int, Start],
    best_logged: Mapping[int, Start],
) -> Iterator[str]:
    """What to know of the keys the samples are drawn from, by dungeon: that there is none, or
    that the character has a better one with a log. `best` and `best_logged` are `starts`'."""
    for dungeon in zone.dungeons:
        start, better = (one.get(dungeon.encounter_id) for one in (best, best_logged))
        if start is None:
            unscored = any(
                (run.encounter_id, run.spec) == (dungeon.encounter_id, spec) for run in kept
            )
            why = f"no key as {spec} is kept"
            if unscored:
                why = f"the keys kept as {spec} have no score"
            yield f"{dungeon.name}: {why}, so nothing is drawn"
        elif better is not None and better.key != start.key:
            yield (
                f"{dungeon.name}: their best key with a log, a +{better.keystone_level} at "
                f"{better.score:.1f}, is not kept, and the +{start.keystone_level} at "
                f"{start.score:.1f} is compared instead: `wowperf keys add --level "
                f"{better.keystone_level}` keeps it"
            )


def descents(
    replaced: Iterable[Sample], kept: Sequence[RankedRun], best: Mapping[int, Start]
) -> Iterator[str]:
    """Why samples of a higher key level than the character's best one now are drawn again, by
    dungeon. `replaced` are the samples that go, `kept` the keys kept that are still ranked, and
    `best` is `starts`'."""
    went = dict.fromkeys(
        (one.dungeon, one.encounter_id, one.spec, one.keystone_level) for one in replaced
    )
    for dungeon, encounter_id, spec, level in went:
        now = best[encounter_id].keystone_level
        if now >= level:
            continue
        ranked = any(
            (run.encounter_id, run.spec, run.keystone_level) == (encounter_id, spec, level)
            for run in kept
        )
        why = "" if ranked else f": no +{level} kept is ranked with a public log any longer"
        yield (
            f"{dungeon}: their best key kept is now a +{now}, and its samples were drawn at "
            f"+{level}{why}"
        )


def drawings(
    ask: Execute, person: Person, zone: Zone, class_name: str, spec: str,
    starts: Mapping[int, Start], ranked: Sequence[RankedRun], samples: Sequence[Sample],
    count: int,
) -> list[Drawing]:
    """Both samples of each dungeon the character has a best key in, as `samples` holds them at
    the level of that key, or empty. Nothing is asked for yet.

    One that holds players is completed around the score they were drawn at, and a smaller
    `count` leaves what it wanted, so that it still says it came up short. One that holds none
    is drawn around the score of today, for as many players as are asked for now."""
    held = {(one.slot, one.keystone_level): one for one in samples}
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
            begun = held.get((empty.slot, empty.keystone_level))
            sample = begun or empty
            score, wanted = start.score, count
            if sample.references:
                score, wanted = sample.score, max(count, sample.wanted)
            board = Board(
                ask, dungeon.encounter_id, start.keystone_level, class_name, spec,
                person.region if kind == "level" else None,
            )
            found.append(Drawing(
                sample.model_copy(update={"wanted": wanted, "score": score}),
                start._replace(score=score), board, person, own, begun=begun is not None,
            ))
    return found


class Draw(NamedTuple):
    """What became of a draw: the samples drawn, those whose board was not read, which are as the
    file has them, and what stopped the reading."""

    drawn: tuple[Drawing, ...]
    undrawn: tuple[Drawing, ...]
    stopped: Exception | None

    @property
    def error(self) -> Exception | None:
        """What Warcraft Logs, or the way to it, failed by. A ceiling is no failure."""
        return None if isinstance(self.stopped, CeilingReached) else self.stopped

    def over(self, samples: Iterable[Sample]) -> tuple[Sample, ...]:
        """These samples, with those drawn in their places."""
        return placed(samples, self.drawn)

    def replaced(self, samples: Iterable[Sample]) -> tuple[Sample, ...]:
        """Those of these samples that one drawn here replaces: the same, at another key level.
        One whose board was not read stays until it is."""
        levels = {one.sample.slot: one.sample.keystone_level for one in self.drawn}
        return tuple(
            one for one in samples if levels.get(one.slot, one.keystone_level) != one.keystone_level
        )


def placed(samples: Iterable[Sample], drawn: Iterable[Drawing]) -> tuple[Sample, ...]:
    standing = tuple(samples)
    for drawing in drawn:
        standing = put(standing, drawing.sample)
    return standing


def draw(asked: Sequence[Drawing], today: date) -> Draw:
    """Fill these samples, as far as the boards can be read: a ceiling leaves those that need
    one, and an error ends the reading.

    A sample the file does not hold yet goes first. One that came up short reads its board at
    every run, and under the same ceiling would keep the others from ever being drawn."""
    undrawn, stopped = [], None
    for one in sorted(asked, key=lambda one: one.begun):
        if stopped is not None and not isinstance(stopped, CeilingReached):
            undrawn.append(one)
            continue
        try:
            one.fill(today)
        except STOPS as error:
            undrawn.append(one)
            stopped = error
    return Draw(tuple(one for one in asked if one not in undrawn), tuple(undrawn), stopped)


class Fetching(NamedTuple):
    """What became of the samples' keys: every sample as it now stands, the keys that got an
    answer, those left for another run, those not fetched whole whose players stay, with why, and
    those refused before the base held them, whose players were left. `stopped` is what stopped a
    board from being read again, and the run with it."""

    samples: tuple[Sample, ...]
    renewed: frozenset[KeyId]
    left: frozenset[KeyId]
    unfetched: tuple[tuple[KeyId, str], ...]
    refused: tuple[tuple[KeyId, str], ...]
    stopped: Exception | None


def fetch_samples(
    client: Client,
    files: RawFiles,
    people: Sequence[Person],
    samples: Sequence[Sample],
    drawn: Sequence[Drawing],
    write: Callable[[tuple[Sample, ...]], None],
    loaded: Collection[KeyId],
    *,
    today: date,
    reserve: float,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None],
    answered: Callable[[], None] = lambda: None,
) -> Fetching:
    """Fetch the keys of these samples, one sample after another, and replace each player whose
    key was refused by the next of the board, in every one of these samples that holds them, until
    a sample has lost more than it wants.

    Whatever fails, a key of `loaded`, those the base holds, stays in its sample with its rows and
    its answers: a report archived since takes nothing from what was read of it.

    `write` is given every sample before a key of it is fetched, so that no key is ever here for
    nobody. A key refused leaves the disk before `write` is given samples that no longer name it:
    a run stopped between the two leaves a name without a log, which the next run asks for
    again, and never another player's log that no purge finds. A key that failed otherwise stays
    in its sample with its answers, for the next run: the fault may be the network's, or this
    program's own. The first key that does not fit under a ceiling ends the run, as does a board
    that cannot be read again: what is left is in the file."""
    standing = placed(samples, drawn)
    write(standing)
    here: set[KeyId] = set()
    renewed: set[KeyId] = set()
    left: set[KeyId] = set()
    faulty: set[KeyId] = set()
    unfetched: dict[KeyId, str] = {}
    refused: dict[KeyId, str] = {}
    stopped: Exception | None = None
    for drawing in drawn:
        while True:
            asked = [
                one.key for one in drawing.sample.references
                if one.key not in here and one.key not in faulty
            ]
            if left or stopped or not asked:
                # A key here is left for nothing, whether this run came to it or not.
                left |= {key for key in asked if not is_fetched(files, key)}
                break
            fetched = fetch_keys(
                client, files, asked, reserve=reserve, sleep=sleep, say=say,
                answered=answered, unhealed=only_references(people, standing),
            )
            here |= set(fetched.here)
            renewed |= set(fetched.renewed)
            left |= set(fetched.left)
            lost = (frozenset(asked) & frozenset(fetched.refused)) - frozenset(loaded)
            for key, why in fetched.failed:
                # Not every one was asked for here: another key of a report may have moved.
                (refused if key in lost else unfetched)[key] = why
            faulty |= {key for key, _ in fetched.failed if key in asked and key not in lost}
            if not lost:
                break
            for one in [one for one in drawn if one.drop(lost)]:
                if not (one.gave_up or left or stopped):
                    try:
                        one.fill(today)
                    except STOPS as error:
                        stopped = error
                standing = put(standing, one.sample)
            for key in lost - held_by(people, standing):
                files.remove_fight(*key)
            write(standing)
    return Fetching(
        standing, frozenset(renewed), frozenset(left),
        tuple(one for one in unfetched.items() if one[0] not in refused),
        tuple(refused.items()), stopped,
    )

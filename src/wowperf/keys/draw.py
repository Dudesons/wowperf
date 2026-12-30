# ABOUTME: Chooses the players a character is compared with, from the rows of a board.
# ABOUTME: One key a player and one player a key; never the character, nor a key they were in.

import re
import unicodedata
from collections.abc import Collection, Iterable, Iterator, Sequence
from typing import NamedTuple

from wowperf.domain.character.model import RankedRun
from wowperf.keys.board import BoardRow, gap
from wowperf.keys.people import KeyId, Person

SAME_START_MS = 60_000
"""How far apart two logs may put the start of one key: each is dated by its logger's clock.

A logger whose clock is minutes off gives a second key: a character's own ranked keys carry no
duration here to tell it by."""

SAME_LENGTH_MS = 200
"""How far apart two logs may put the length of one key. In the cached rankings answers, read
2026-12-31, 8 pairs of rows at one level and score under different reports start 0.15 to 35 s
apart and last 4 to 117 ms apart."""


def plain(name: str) -> str:
    """A realm as unaccented letters and digits alone: a page's address says
    `confrerie-du-thorium` where a board says `Confrérie du Thorium`. A realm whose address is in
    another script than its name stays unmatched."""
    # Decomposed, an accent is a mark of its own, which is no letter and so goes with the rest.
    return re.sub(r"[\W_]", "", unicodedata.normalize("NFKD", name.casefold()))


class Start(NamedTuple):
    """The key a dungeon's samples are drawn from: the character's best there."""

    key: KeyId
    encounter_id: int
    keystone_level: int
    score: float
    start_time_ms: int


def starts(
    runs: Iterable[RankedRun], spec: str, kept: Collection[KeyId]
) -> tuple[dict[int, Start], dict[int, Start]]:
    """The character's best key in each dungeon, by score, for one specialisation: first of those
    kept, then of all that have a public log. Two keys of one score give the later one."""

    def best(among: Iterable[Start]) -> dict[int, Start]:
        found: dict[int, Start] = {}
        for one in sorted(among, key=lambda one: (one.score, one.start_time_ms)):
            found[one.encounter_id] = one
        return found

    logged = [
        Start(
            KeyId(run.report_code, run.fight_id), run.encounter_id, run.keystone_level,
            run.score, run.start_time_ms,
        )
        for run in runs
        if run.spec == spec and run.score is not None
        and run.report_code is not None and run.fight_id is not None
    ]
    return best(one for one in logged if one.key in kept), best(logged)


def nearest_first(rows: Iterable[BoardRow], start: Start) -> list[BoardRow]:
    """By distance in score, to a tenth, then by how near in time the key was played."""
    return sorted(
        rows,
        key=lambda row: (
            gap(row.score, start.score), abs(row.start_time_ms - start.start_time_ms), row.key
        ),
    )


def _one_key(row: BoardRow, other: BoardRow) -> bool:
    """Whether two rows are of one key, which two players may each have logged."""
    return row.key == other.key or (
        abs(row.duration_ms - other.duration_ms) <= SAME_LENGTH_MS
        and abs(row.start_time_ms - other.start_time_ms) <= SAME_START_MS
    )


def usable(
    rows: Iterable[BoardRow], person: Person, own: Sequence[RankedRun], taken: Iterable[BoardRow]
) -> Iterator[BoardRow]:
    """The rows a sample may take, in their order. `own` is every key the character is ranked for
    in this dungeon, and `taken` the rows the sample holds already."""
    keys = {(run.report_code, run.fight_id) for run in own}
    seen = list(taken)
    for row in rows:
        theirs = (row.region, plain(row.server), row.name.casefold()) == (
            person.region, plain(person.realm), person.name.casefold()
        )
        with_them = row.key in keys or any(
            abs(row.start_time_ms - run.start_time_ms) <= SAME_START_MS for run in own
        )
        again = any(
            _one_key(row, one) or (row.name, row.server, row.region) == (
                one.name, one.server, one.region
            )
            for one in seen
        )
        if theirs or with_them or again:
            continue
        seen.append(row)
        yield row

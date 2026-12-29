# ABOUTME: Chooses the kills of other guilds our latest night is read against, from plain values.
# ABOUTME: Same boss, size and patch, one kill per guild, the nearest our item level, the fastest.

import math
import statistics
from collections import Counter
from collections.abc import Iterable, Sequence
from enum import StrEnum
from typing import NamedTuple, Protocol

DEFAULT_COUNT = 50
"""How many kills nearest our item level are drawn and chosen: the owner's default (design
`2026-12-21-lab-references-design.md` section 2, decision 3)."""

MIN_KILLS = 3
"""Below this many kills no comparison is drawn, as the core draws none below three
comparable members (design section 6)."""

TIE_DIGITS = 6
"""Distances are rounded to this many decimals before they are compared. A raid's mean item
level moves in steps of 0.05, and two kills 0.05 either side of ours can differ in the
fourteenth digit: float noise, not the rule, would break their tie."""


class Kill(Protocol):
    """What the ranking reads of a kill: a board's row at the draw, a loaded pull at the
    choice."""

    @property
    def report_code(self) -> str: ...

    @property
    def fight_id(self) -> int: ...

    @property
    def guild_id(self) -> int: ...

    @property
    def kill_start_ms(self) -> int: ...

    @property
    def item_level(self) -> float: ...


def distance(kill: Kill, item_level: float) -> float:
    """How far the kill's item level sits from ours."""
    return round(abs(kill.item_level - item_level), TIE_DIGITS)


def _age(kill: Kill) -> tuple[int, str, int]:
    return (kill.kill_start_ms, kill.report_code, kill.fight_id)


def oldest_per_guild[K: Kill](kills: Iterable[K]) -> list[K]:
    """One kill per guild: its oldest, then by report code and fight id."""
    oldest: dict[int, K] = {}
    for kill in kills:
        held = oldest.get(kill.guild_id)
        if held is None or _age(kill) < _age(held):
            oldest[kill.guild_id] = kill
    return list(oldest.values())


def nearest[K: Kill](kills: Iterable[K], item_level: float) -> list[K]:
    """Nearest our item level first. Ties go to the most recent kill, then to the report code
    and the fight id, so the order is the same on every run."""
    return sorted(
        kills,
        key=lambda kill: (
            distance(kill, item_level), -kill.kill_start_ms, kill.report_code, kill.fight_id
        ),
    )


class OurPull(NamedTuple):
    """One pull of our latest night: its raid size, and its players' mean item level where
    the log gives one."""

    size: int
    item_level: float | None


class Origin(StrEnum):
    """Where a point comes from: our latest night at the boss, our latest night at the
    difficulty where we have not pulled the boss at it, or that night's size beside an item
    level given by hand."""

    AT_THE_BOSS = "at_the_boss"
    ELSEWHERE = "elsewhere"
    GIVEN = "given"


class OurPoint(NamedTuple):
    """What the kills are drawn and chosen against: a night of ours, `report_code`, as `origin`
    says it was found."""

    encounter_id: int
    difficulty: int
    report_code: str
    item_level: float
    size: int
    origin: Origin = Origin.AT_THE_BOSS


def night_size(pulls: Sequence[OurPull]) -> int:
    """The raid size most of a night's pulls had, the larger on a tie."""
    sizes = Counter(pull.size for pull in pulls)
    return max(sizes, key=lambda value: (sizes[value], value))


def our_point(
    encounter_id: int, difficulty: int, report_code: str, pulls: Sequence[OurPull],
    origin: Origin = Origin.AT_THE_BOSS,
) -> OurPoint:
    """The median, over the night's pulls, of each pull's mean item level, and the night's raid
    size."""
    levels = [pull.item_level for pull in pulls if pull.item_level is not None]
    if not levels:
        raise ValueError(
            f"Our night {report_code} carries no item level, so no kill of boss {encounter_id} "
            "can be drawn near it"
        )
    return OurPoint(
        encounter_id, difficulty, report_code, statistics.median(levels), night_size(pulls), origin
    )


class ReferencePull(NamedTuple):
    """One loaded kill of another guild, as the view `reference_pulls` lists it.
    `board_start_ms` is its start as the board gave it, and `guild_first_start_ms` that of
    its guild's oldest kill on the board, None where no stored page names the guild."""

    report_code: str
    fight_id: int
    encounter_id: int
    difficulty: int
    size: int
    wcl_partition: int
    guild_id: int
    kill_start_ms: int
    duration_ms: int
    item_level: float
    first_drawn_at: str
    board_start_ms: int
    guild_first_start_ms: int | None


def _later_kill(kill: ReferencePull) -> bool:
    """Whether the board shows the kill's guild an older kill (design
    `2026-12-21-lab-references-later-kills-design.md` section 6). Both starts are the board's
    own, so a kill that is its guild's oldest is never older than itself."""
    first = kill.guild_first_start_ms
    return first is not None and first < kill.board_start_ms


class ReferenceChoice(NamedTuple):
    """The kills our latest night is read against: the nearest, and the fastest quarter of
    them. `partition` is that of the latest draw, None when no kill of the boss is loaded."""

    partition: int | None
    nearest: tuple[ReferencePull, ...]
    fastest: tuple[ReferencePull, ...]

    @property
    def drawn(self) -> bool:
        """Whether there are enough kills to draw a comparison at all."""
        return len(self.nearest) >= MIN_KILLS


def choose(
    kills: Iterable[ReferencePull], point: OurPoint, count: int = DEFAULT_COUNT
) -> ReferenceChoice:
    """Design section 6, in its order: the same boss, difficulty and size, and the partition
    of the latest draw; a kill whose guild has an older kill on the board set aside; per
    guild, its oldest kill; the `count` nearest our item level; and the fastest quarter of
    those, rounded up, by fight duration."""
    boss = [
        kill
        for kill in kills
        if kill.encounter_id == point.encounter_id and kill.difficulty == point.difficulty
    ]
    if not boss:
        return ReferenceChoice(None, (), ())
    partition = max(boss, key=lambda kill: kill.first_drawn_at).wcl_partition
    comparable = [
        kill
        for kill in boss
        if kill.size == point.size and kill.wcl_partition == partition and not _later_kill(kill)
    ]
    chosen = tuple(nearest(oldest_per_guild(comparable), point.item_level)[:count])
    if len(chosen) < MIN_KILLS:
        return ReferenceChoice(partition, chosen, ())
    by_speed = sorted(chosen, key=lambda kill: (kill.duration_ms, kill.report_code, kill.fight_id))
    return ReferenceChoice(partition, chosen, tuple(by_speed[: math.ceil(len(chosen) / 4)]))

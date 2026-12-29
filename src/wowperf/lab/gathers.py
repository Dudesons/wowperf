# ABOUTME: What one boss's blows say of the circles its raid gathers in: how many, or who was out.
# ABOUTME: The [gathers] table of a boss's file; a boss without one is read by places alone.

from collections.abc import Mapping
from typing import Any

from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import (
    BossDataError,
    check_ids,
    check_verified,
    difficulties_of,
    is_number,
    is_whole,
    require,
)

FIELDS = ("verified", "difficulties", "soaks", "shelters")
SOAK_FIELDS = ("cast", "hit", "empty", "step_percent", "most")
SHELTER_FIELDS = ("cast", "hit")

NEAR_STEP = 0.25
"""How far from a whole number of players a blow may read, in steps, and still say it. The 606
measured on 2026-12-29 fall on whole numbers."""


class Soak(Frozen):
    """A blow that strikes the whole raid, lighter by `step_percent` of `empty` for each player in
    the circle, up to `most`. `empty` is what it deals each player, before any reduction, with
    nobody in it."""

    cast: int
    hit: int
    empty: int
    step_percent: float
    most: int

    def shared_by(self, unmitigated: int) -> int | None:
        """How many players stood in the circle, by the blow, `most` standing for that many or
        more. None where the blow is none of those the rule knows."""
        steps = (self.empty - unmitigated) / (self.empty * self.step_percent / 100)
        players = round(steps)
        if abs(steps - players) > NEAR_STEP or not 0 <= players <= self.most:
            return None
        return players


class Shelter(Frozen):
    """A circle whose blow strikes those outside it alone."""

    cast: int
    hit: int


class Gathers(Frozen):
    """The circles of one boss that the log's blows tell of, by the enemies' cast."""

    difficulties: tuple[int, ...] = ()
    soaks: Mapping[int, Soak] = {}
    shelters: Mapping[int, Shelter] = {}


NO_GATHERS = Gathers()


def _tables(where: str, table: dict[str, Any], name: str) -> list[dict[str, Any]]:
    tables = table[name]
    if not isinstance(tables, list) or not all(isinstance(each, dict) for each in tables):
        raise BossDataError(f"{where}: {name} must be a list of tables, not {tables!r}")
    return tables


def _checked(where: str, table: dict[str, Any], fields: tuple[str, ...]) -> None:
    require(where, table, fields)
    for name in table:
        if name not in fields:
            raise BossDataError(f"{where}: {name} is read by nothing; it holds {', '.join(fields)}")
    check_ids(where, table, ("cast", "hit"))


def _soak(where: str, table: dict[str, Any]) -> Soak:
    _checked(where, table, SOAK_FIELDS)
    for name in ("empty", "most"):
        if not is_whole(table[name]) or table[name] <= 0:
            raise BossDataError(
                f"{where}: {name} must be a positive whole number, not {table[name]!r}"
            )
    step = table["step_percent"]
    if not is_number(step) or not 0 < step * table["most"] < 100:
        raise BossDataError(
            f"{where}: step_percent must be a share of the blow that {table['most']} players "
            f"do not bring to nothing, not {step!r}"
        )
    return Soak(**table)


def _shelter(where: str, table: dict[str, Any]) -> Shelter:
    _checked(where, table, SHELTER_FIELDS)
    return Shelter(**table)


def gathers(where: str, table: dict[str, Any]) -> Gathers:
    """The rule a boss's `[gathers]` states."""
    require(where, table, FIELDS)
    for name in table:
        if name not in FIELDS:
            raise BossDataError(f"{where}: {name} is read by nothing; it holds {', '.join(FIELDS)}")
    check_verified(where, table)
    soaks = [
        _soak(f"{where}, soak {number}", each)
        for number, each in enumerate(_tables(where, table, "soaks"), start=1)
    ]
    shelters = [
        _shelter(f"{where}, shelter {number}", each)
        for number, each in enumerate(_tables(where, table, "shelters"), start=1)
    ]
    casts = [*(each.cast for each in soaks), *(each.cast for each in shelters)]
    twice = sorted({cast for cast in casts if casts.count(cast) > 1})
    if twice:
        raise BossDataError(f"{where}: {', '.join(map(str, twice))} is there twice")
    return Gathers(
        difficulties=difficulties_of(where, table),
        soaks={each.cast: each for each in soaks},
        shelters={each.cast: each for each in shelters},
    )

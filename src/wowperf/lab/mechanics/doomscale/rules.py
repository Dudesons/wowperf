# ABOUTME: The raid lab's boss knowledge of the Doomscale eggs: ids, windows, reaches, corners.
# ABOUTME: Read from a boss file's [doomscale]; a table the lab cannot apply refuses the load.

from typing import Any

from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import (
    BossDataError,
    check_ids,
    check_verified,
    difficulties_of,
    is_number,
    milliseconds,
    require,
)

IDS = ("egg", "weakened", "ravenous", "shell")
WINDOWS = (
    "hatch_after_seconds", "hatch_within_seconds", "strikes_apart_seconds",
    "delivered_within_seconds", "dead_carrier_seconds", "corner_before_seconds",
    "corner_after_seconds", "position_seconds",
)
REACHES = ("corner_yards", "near_yards")
FIELDS = ("verified", "difficulties", *IDS, *WINDOWS, *REACHES, "corners")


class Corner(Frozen):
    """Where an egg appears, as the page names it, in yards in the log's frame."""

    name: str
    x: float
    y: float


class DoomscaleRule(Frozen):
    """One boss's table, its windows in milliseconds and its reaches in yards."""

    difficulties: tuple[int, ...]
    egg: int
    weakened: int
    ravenous: int
    shell: int
    hatch_after_ms: int
    hatch_within_ms: int
    strikes_apart_ms: int
    delivered_within_ms: int
    dead_carrier_ms: int
    corner_before_ms: int
    corner_after_ms: int
    position_ms: int
    corner_yards: float
    near_yards: float
    corners: tuple[Corner, ...]


def _yards(where: str, table: dict[str, Any], field: str) -> float:
    yards = table[field]
    if not is_number(yards) or yards <= 0:
        raise BossDataError(
            f"{where}: {field} must be a positive number of yards, not {yards!r}"
        )
    return float(yards)


def _corners(where: str, table: dict[str, Any]) -> tuple[Corner, ...]:
    listed = table["corners"]
    if not isinstance(listed, list) or not listed or not all(
        isinstance(corner, dict)
        and isinstance(corner.get("name"), str)
        and isinstance(corner.get("at"), list)
        and len(corner["at"]) == 2
        and all(map(is_number, corner["at"]))
        for corner in listed
    ):
        raise BossDataError(
            f"{where}: corners must be tables, each with a name and an at of two numbers of "
            "yards, x and y"
        )
    names = [corner["name"] for corner in listed]
    if len(set(names)) != len(names) or not all(name.strip() for name in names):
        raise BossDataError(f"{where}: corners must each have a name of their own")
    return tuple(
        Corner(name=corner["name"], x=float(corner["at"][0]), y=float(corner["at"][1]))
        for corner in listed
    )


def doomscale_rule(where: str, table: dict[str, Any]) -> DoomscaleRule:
    """The rule a boss file's [doomscale] holds, `where` naming it in a refusal."""
    require(where, table, FIELDS)
    check_verified(where, table)
    difficulties = difficulties_of(where, table)
    check_ids(where, table, IDS)
    windows = {field: milliseconds(where, table, field) for field in WINDOWS}
    return DoomscaleRule(
        difficulties=difficulties,
        egg=table["egg"],
        weakened=table["weakened"],
        ravenous=table["ravenous"],
        shell=table["shell"],
        hatch_after_ms=windows["hatch_after_seconds"],
        hatch_within_ms=windows["hatch_within_seconds"],
        strikes_apart_ms=windows["strikes_apart_seconds"],
        delivered_within_ms=windows["delivered_within_seconds"],
        dead_carrier_ms=windows["dead_carrier_seconds"],
        corner_before_ms=windows["corner_before_seconds"],
        corner_after_ms=windows["corner_after_seconds"],
        position_ms=windows["position_seconds"],
        corner_yards=_yards(where, table, "corner_yards"),
        near_yards=_yards(where, table, "near_yards"),
        corners=_corners(where, table),
    )

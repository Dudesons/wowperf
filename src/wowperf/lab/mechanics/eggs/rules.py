# ABOUTME: The raid lab's boss knowledge of the eggs a raid carries: ids, windows, room and plan.
# ABOUTME: Read from a boss file's [eggs]; a table the lab cannot apply refuses the load.

import math
from typing import Any

from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import (
    BossDataError,
    check_verified,
    is_number,
    is_whole,
    milliseconds,
    require,
)

IDS = ("shell", "hatch", "contact", "wave", "venom", "viper")
WINDOWS = (
    "hatch_group_seconds", "hatch_match_seconds", "death_near_seconds", "dead_carrier_seconds",
    "cause_before_seconds", "cause_after_seconds", "hit_before_seconds", "hit_after_seconds",
    "pickup_within_seconds", "series_gap_seconds",
)
FIELDS = ("verified", *IDS, *WINDOWS, "hatch_min_players", "difficulties", "room", "plan")
ROOM_FIELDS = ("centre", "band_yards", "calibrated", "quarters")
PLAN_FIELDS = ("difficulty", "carriers")
QUARTER_NAMES = ("haut", "droite", "bas", "gauche")
"""The plan's quarters, named for where the page's map draws them: haut on the boss's side,
droite to its right. The map turns the room by these names, so a table uses all four."""


class Quarter(Frozen):
    """One quarter of the room: the direction it faces from the centre, in degrees
    counter-clockwise from the log's +x, and the carriers the plan puts in it."""

    name: str
    toward_deg: float
    planned: int


class EggRule(Frozen):
    """One boss's table, its windows in milliseconds and its room in yards."""

    difficulties: tuple[int, ...]
    shell: int
    hatch: int
    contact: int
    wave: int
    venom: int
    viper: int
    hatch_group_ms: int
    hatch_min_players: int
    hatch_match_ms: int
    death_near_ms: int
    dead_carrier_ms: int
    cause_before_ms: int
    cause_after_ms: int
    hit_before_ms: int
    hit_after_ms: int
    pickup_within_ms: int
    series_gap_ms: int
    centre_x: float
    centre_y: float
    band_yards: float
    calibrated: str
    quarters: tuple[Quarter, ...]
    plan_difficulty: int

    @property
    def causes(self) -> tuple[int, int, int]:
        """The causes' ids in the order a cause is read: contact, wave, venom."""
        return (self.contact, self.wave, self.venom)

    def quarter(self, name: str) -> Quarter:
        return next(quarter for quarter in self.quarters if quarter.name == name)


def egg_filter(rule: EggRule) -> str:
    """The server-side filter of the players' debuff stream: the shell, the hatch and the
    three causes, in that order (design `2026-12-22-lab-eggs-design.md` section 4.1)."""
    ids = (rule.shell, rule.hatch, *rule.causes)
    return f"ability.id in ({', '.join(str(ability) for ability in ids)})"


def _table(where: str, table: dict[str, Any], name: str) -> dict[str, Any]:
    inner = table[name]
    if not isinstance(inner, dict):
        raise BossDataError(f"{where}: {name} must be a table, not {inner!r}")
    return inner


def turn_between(a: float, b: float) -> float:
    """The angle from `b` to `a`, in degrees, folded into [-180, 180)."""
    return (a - b + 180) % 360 - 180


def _quarters(where: str, room: dict[str, Any], plan: dict[str, Any]) -> tuple[Quarter, ...]:
    listed = room["quarters"]
    if (
        not isinstance(listed, list)
        or len(listed) != len(QUARTER_NAMES)
        or not all(
            isinstance(quarter, dict)
            and isinstance(quarter.get("name"), str)
            and is_number(quarter.get("toward_deg"))
            for quarter in listed
        )
    ):
        raise BossDataError(
            f"{where}: room.quarters must be four tables, each with a name and a toward_deg"
        )
    names = [quarter["name"] for quarter in listed]
    if sorted(names) != sorted(QUARTER_NAMES):
        raise BossDataError(
            f"{where}: room.quarters must be named haut, droite, bas and gauche, each once, "
            f"not {', '.join(names)}"
        )
    toward = {quarter["name"]: float(quarter["toward_deg"]) for quarter in listed}
    faced = sorted(direction % 360 for direction in toward.values())
    gaps = [
        later - earlier
        for earlier, later in zip(faced, [*faced[1:], faced[0] + 360], strict=True)
    ]
    if not all(math.isclose(gap, 90) for gap in gaps):
        raise BossDataError(
            f"{where}: room.quarters must face four directions 90 degrees apart, not "
            f"{', '.join(f'{name} {toward[name]:g}' for name in names)}"
        )
    if not math.isclose(abs(turn_between(toward["bas"], toward["haut"])), 180):
        raise BossDataError(f"{where}: room.quarters must put bas opposite haut")
    carriers = plan["carriers"]
    if not isinstance(carriers, dict):
        raise BossDataError(f"{where}: plan.carriers must be a table, not {carriers!r}")
    unknown = [name for name in carriers if name not in toward]
    if unknown:
        raise BossDataError(
            f"{where}: plan.carriers names {', '.join(unknown)}, which room.quarters does not"
        )
    missing = [name for name in names if name not in carriers]
    if missing:
        raise BossDataError(f"{where} has no plan.carriers.{', plan.carriers.'.join(missing)}")
    for name in names:
        planned = carriers[name]
        if not is_whole(planned) or planned < 0:
            raise BossDataError(
                f"{where}: plan.carriers.{name} must be a whole number of carriers, zero or "
                f"more, not {planned!r}"
            )
    return tuple(
        Quarter(name=name, toward_deg=toward[name], planned=carriers[name]) for name in names
    )


def egg_rule(where: str, table: dict[str, Any]) -> EggRule:
    """The rule a boss file's [eggs] holds, `where` naming it in a refusal. A load read under
    a broken one would store eggs judged by the wrong rule."""
    require(where, table, FIELDS)
    check_verified(where, table)
    difficulties = table["difficulties"]
    if (
        not isinstance(difficulties, list)
        or not difficulties
        or not all(map(is_whole, difficulties))
        or len(set(difficulties)) != len(difficulties)
    ):
        raise BossDataError(
            f"{where}: difficulties must be a list of one or more whole numbers, each once, "
            f"not {difficulties!r}"
        )
    for field in IDS:
        if not is_whole(table[field]) or table[field] <= 0:
            raise BossDataError(
                f"{where}: {field} must be a positive whole number, not {table[field]!r}"
            )
    windows = {field: milliseconds(where, table, field) for field in WINDOWS}
    minimum = table["hatch_min_players"]
    if not is_whole(minimum) or minimum < 1:
        raise BossDataError(
            f"{where}: hatch_min_players must be a whole number of players, one or more, "
            f"not {minimum!r}"
        )
    room = _table(where, table, "room")
    require(where, room, ROOM_FIELDS, "room.")
    centre = room["centre"]
    if not isinstance(centre, list) or len(centre) != 2 or not all(map(is_number, centre)):
        raise BossDataError(
            f"{where}: room.centre must be two numbers of yards, x and y, not {centre!r}"
        )
    band = room["band_yards"]
    if not is_number(band) or band <= 0:
        raise BossDataError(
            f"{where}: room.band_yards must be a positive number of yards, not {band!r}"
        )
    calibrated = room["calibrated"]
    if not isinstance(calibrated, str) or not calibrated.strip():
        raise BossDataError(f"{where}: room.calibrated must say how the room was calibrated")
    plan = _table(where, table, "plan")
    require(where, plan, PLAN_FIELDS, "plan.")
    difficulty = plan["difficulty"]
    if not is_whole(difficulty):
        raise BossDataError(
            f"{where}: plan.difficulty must be a whole number, not {difficulty!r}"
        )
    if difficulty not in difficulties:
        listed = ", ".join(str(level) for level in difficulties)
        raise BossDataError(
            f"{where}: plan.difficulty must be one of the table's difficulties ({listed}), "
            f"not {difficulty}"
        )
    return EggRule(
        difficulties=tuple(difficulties),
        shell=table["shell"],
        hatch=table["hatch"],
        contact=table["contact"],
        wave=table["wave"],
        venom=table["venom"],
        viper=table["viper"],
        hatch_group_ms=windows["hatch_group_seconds"],
        hatch_min_players=minimum,
        hatch_match_ms=windows["hatch_match_seconds"],
        death_near_ms=windows["death_near_seconds"],
        dead_carrier_ms=windows["dead_carrier_seconds"],
        cause_before_ms=windows["cause_before_seconds"],
        cause_after_ms=windows["cause_after_seconds"],
        hit_before_ms=windows["hit_before_seconds"],
        hit_after_ms=windows["hit_after_seconds"],
        pickup_within_ms=windows["pickup_within_seconds"],
        series_gap_ms=windows["series_gap_seconds"],
        centre_x=float(centre[0]),
        centre_y=float(centre[1]),
        band_yards=float(band),
        calibrated=calibrated,
        quarters=_quarters(where, room, plan),
        plan_difficulty=difficulty,
    )

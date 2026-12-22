# ABOUTME: The raid lab's boss knowledge of the eggs a raid carries: ids, windows, room and plan.
# ABOUTME: Read from data/lab/eggs.toml; an entry the lab cannot apply refuses the load.

import math
from pathlib import Path
from typing import Any

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import boss_entries, entry_place, is_date

EGGS_PATH = DATA_DIR / "lab" / "eggs.toml"
IDS = ("shell", "hatch", "contact", "wave", "venom", "viper")
WINDOWS = (
    "hatch_group_seconds", "hatch_match_seconds", "death_near_seconds", "dead_carrier_seconds",
    "cause_before_seconds", "cause_after_seconds", "hit_before_seconds", "hit_after_seconds",
    "pickup_within_seconds", "series_gap_seconds",
)
FIELDS = ("encounter_id", "verified", *IDS, *WINDOWS, "hatch_min_players", "room", "plan")
ROOM_FIELDS = ("centre", "band_yards", "calibrated", "quarters")
PLAN_FIELDS = ("difficulty", "carriers")
QUARTER_NAMES = ("haut", "droite", "bas", "gauche")
"""The plan's quarters, named for where the page's map draws them: haut on the boss's side,
droite to its right. The map turns the room by these names, so an entry uses all four."""


class Quarter(Frozen):
    """One quarter of the room: the direction it faces from the centre, in degrees
    counter-clockwise from the log's +x, and the carriers the plan puts in it."""

    name: str
    toward_deg: float
    planned: int


class EggRule(Frozen):
    """One boss's entry, its windows in milliseconds and its room in yards."""

    encounter_id: int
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


class EggRules(Frozen):
    """Every boss whose eggs the lab reads. A boss without an entry has no eggs."""

    rules: tuple[EggRule, ...] = ()

    def rule_for(self, encounter_id: int) -> EggRule | None:
        return next((rule for rule in self.rules if rule.encounter_id == encounter_id), None)


NO_EGGS = EggRules()
"""No boss's entry: what a page reader is given when it is to draw no eggs section."""


class EggRulesError(ValueError):
    """The data file holds what the lab cannot apply. The message names the file and the entry."""


def egg_filter(rule: EggRule) -> str:
    """The server-side filter of the players' debuff stream: the shell, the hatch and the
    three causes, in that order (design `2026-12-22-lab-eggs-design.md` section 4.1)."""
    ids = (rule.shell, rule.hatch, *rule.causes)
    return f"ability.id in ({', '.join(str(ability) for ability in ids)})"


def load_egg_rules(path: Path | None = None) -> EggRules:
    """Read every boss's entry from `path`, or from `EGGS_PATH` as it stands at the call.
    The first entry the lab cannot apply refuses the whole file: a load read under a broken
    entry would store eggs judged by the wrong rule."""
    source = EGGS_PATH if path is None else path
    rules: list[EggRule] = []
    for number, entry in enumerate(boss_entries(source, EggRulesError), start=1):
        rule = _rule(source, number, entry)
        if any(known.encounter_id == rule.encounter_id for known in rules):
            raise EggRulesError(
                f"{entry_place(source, number, entry)} repeats encounter {rule.encounter_id}: "
                "one entry per boss"
            )
        rules.append(rule)
    return EggRules(rules=tuple(rules))


def _is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def _is_whole(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require(where: str, table: dict[str, Any], fields: tuple[str, ...], prefix: str) -> None:
    missing = [f"{prefix}{field}" for field in fields if field not in table]
    if missing:
        raise EggRulesError(f"{where} has no {', '.join(missing)}")


def _table(where: str, entry: dict[str, Any], name: str) -> dict[str, Any]:
    table = entry[name]
    if not isinstance(table, dict):
        raise EggRulesError(f"{where}: {name} must be a table, not {table!r}")
    return table


def _milliseconds(where: str, entry: dict[str, Any], field: str) -> int:
    seconds = entry[field]
    if not _is_number(seconds) or round(float(seconds) * 1000) <= 0:
        raise EggRulesError(
            f"{where}: {field} must be a positive number of seconds, not {seconds!r}"
        )
    return round(float(seconds) * 1000)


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
            and _is_number(quarter.get("toward_deg"))
            for quarter in listed
        )
    ):
        raise EggRulesError(
            f"{where}: room.quarters must be four tables, each with a name and a toward_deg"
        )
    names = [quarter["name"] for quarter in listed]
    if sorted(names) != sorted(QUARTER_NAMES):
        raise EggRulesError(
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
        raise EggRulesError(
            f"{where}: room.quarters must face four directions 90 degrees apart, not "
            f"{', '.join(f'{name} {toward[name]:g}' for name in names)}"
        )
    if not math.isclose(abs(turn_between(toward["bas"], toward["haut"])), 180):
        raise EggRulesError(f"{where}: room.quarters must put bas opposite haut")
    carriers = plan["carriers"]
    if not isinstance(carriers, dict):
        raise EggRulesError(f"{where}: plan.carriers must be a table, not {carriers!r}")
    unknown = [name for name in carriers if name not in toward]
    if unknown:
        raise EggRulesError(
            f"{where}: plan.carriers names {', '.join(unknown)}, which room.quarters does not"
        )
    missing = [name for name in names if name not in carriers]
    if missing:
        raise EggRulesError(f"{where} has no plan.carriers.{', plan.carriers.'.join(missing)}")
    for name in names:
        planned = carriers[name]
        if not _is_whole(planned) or planned < 0:
            raise EggRulesError(
                f"{where}: plan.carriers.{name} must be a whole number of carriers, zero or "
                f"more, not {planned!r}"
            )
    return tuple(
        Quarter(name=name, toward_deg=toward[name], planned=carriers[name]) for name in names
    )


def _rule(path: Path, number: int, entry: dict[str, Any]) -> EggRule:
    where = entry_place(path, number, entry)
    _require(where, entry, FIELDS, "")
    encounter = entry["encounter_id"]
    if not _is_whole(encounter):
        raise EggRulesError(f"{where}: encounter_id must be a whole number, not {encounter!r}")
    verified = entry["verified"]
    if not isinstance(verified, str) or not is_date(verified):
        raise EggRulesError(
            f'{where}: verified must be a date written "YYYY-MM-DD", not {verified!r}'
        )
    for field in IDS:
        if not _is_whole(entry[field]) or entry[field] <= 0:
            raise EggRulesError(
                f"{where}: {field} must be a positive whole number, not {entry[field]!r}"
            )
    windows = {field: _milliseconds(where, entry, field) for field in WINDOWS}
    minimum = entry["hatch_min_players"]
    if not _is_whole(minimum) or minimum < 1:
        raise EggRulesError(
            f"{where}: hatch_min_players must be a whole number of players, one or more, "
            f"not {minimum!r}"
        )
    room = _table(where, entry, "room")
    _require(where, room, ROOM_FIELDS, "room.")
    centre = room["centre"]
    if not isinstance(centre, list) or len(centre) != 2 or not all(map(_is_number, centre)):
        raise EggRulesError(
            f"{where}: room.centre must be two numbers of yards, x and y, not {centre!r}"
        )
    band = room["band_yards"]
    if not _is_number(band) or band <= 0:
        raise EggRulesError(
            f"{where}: room.band_yards must be a positive number of yards, not {band!r}"
        )
    calibrated = room["calibrated"]
    if not isinstance(calibrated, str) or not calibrated.strip():
        raise EggRulesError(f"{where}: room.calibrated must say how the room was calibrated")
    plan = _table(where, entry, "plan")
    _require(where, plan, PLAN_FIELDS, "plan.")
    difficulty = plan["difficulty"]
    if not _is_whole(difficulty):
        raise EggRulesError(
            f"{where}: plan.difficulty must be a whole number, not {difficulty!r}"
        )
    return EggRule(
        encounter_id=encounter,
        shell=entry["shell"],
        hatch=entry["hatch"],
        contact=entry["contact"],
        wave=entry["wave"],
        venom=entry["venom"],
        viper=entry["viper"],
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

# ABOUTME: The raid's strategy for a boss, as raid-strats exports it: circles, players, reminders.
# ABOUTME: Refuses a file it cannot read whole, and says which one a night was held to.

import json
import re
from collections.abc import Callable, Iterator
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Any, NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import is_date, is_number, is_whole

STRATS = "strats"
"""The directory of the strategies, beside the database: they name the raid's players, and are
never the repository's."""

FORMAT = 1
"""The one format there is (design `2026-12-29-lab-strat-against-pulls-design.md` section 3)."""

FILE_NAME = re.compile(r"(\d+)-(.+)\.json")

PULL = "pull"

DAY = "%d/%m/%Y"
"""How a page writes the day of a strategy."""


class StrategyError(ValueError):
    """A strategy says what it may not. The message names the file and where in it, once for each
    thing refused."""


class Kind(StrEnum):
    """What a circle asks: to be in it, or to leave it."""

    GATHER = "gather"
    AVOID = "avoid"


Player = tuple[str, ...]
"""One player, by the names of their characters: one may play a second one."""


class When(NamedTuple):
    """A moment of the strategy: so long after the pull or, where `zero` names a spell of the
    enemies, after the end of its first cast."""

    zero: int | None
    after_ms: int


class Cone(NamedTuple):
    """The part of a circle a blow takes: where it points, counter-clockwise from the log's +x,
    and how wide it opens, in degrees."""

    direction: float
    opening: float


class Side(Frozen):
    """One of the places a moment may take, drawn at random by the boss: its centre in the log's
    yards, None where the room was never measured, who is to be in it and who is to be out."""

    name: str
    centre: tuple[float, float] | None
    expected: tuple[Player, ...]
    outside: tuple[Player, ...] = ()
    cone: Cone | None = None


class Meeting(Frozen):
    """One circle of the strategy at one moment. `spell` is the enemies' cast that says when it
    lands, None where nobody knows which, and `around_caster` puts the circle where the caster
    stood rather than at a side's centre. `radius` is None in a room nobody measured."""

    name: str
    kind: Kind
    spell: int | None
    when: When
    radius: float | None
    around_caster: bool
    sides: tuple[Side, ...]

    @property
    def is_placed(self) -> bool:
        """Whether the strategy says where the circle is and how wide, whatever the side."""
        return self.radius is not None and (
            self.around_caster or all(side.centre is not None for side in self.sides)
        )


class Reminder(Frozen):
    """One reminder. `player` is empty where it is to a role or a group, and `spell` None where it
    asks for no button."""

    player: Player
    spell: int | None
    when: When
    text: str


class Strategy(Frozen):
    """One strategy, as written on one day. `source` is its file."""

    source: Path
    encounter_id: int
    difficulty: int
    written: date
    meetings: tuple[Meeting, ...] = ()
    reminders: tuple[Reminder, ...] = ()


Check = Callable[[Any], str | None]
"""What is wrong with a value, None where nothing is."""


def _is_id(value: Any) -> str | None:
    if is_whole(value) and value > 0:
        return None
    return f"must be an id of the game, a whole number, not {value!r}"


def _is_text(value: Any) -> str | None:
    if isinstance(value, str) and value.strip():
        return None
    return f"must be a text, not {value!r}"


def _is_number(value: Any) -> str | None:
    return None if is_number(value) else f"must be a number, not {value!r}"


def _is_length(value: Any) -> str | None:
    if is_number(value) and value > 0:
        return None
    return f"must be a positive number, not {value!r}"


def _is_maybe_length(value: Any) -> str | None:
    return None if value is None else _is_length(value)


def _is_flag(value: Any) -> str | None:
    return None if isinstance(value, bool) else f"must be true or false, not {value!r}"


def _is_kind(value: Any) -> str | None:
    if isinstance(value, str) and value in tuple(Kind):
        return None
    return f'must be "gather" or "avoid", not {value!r}'


def _is_zero(value: Any) -> str | None:
    if value == PULL or (
        isinstance(value, dict) and set(value) == {"spell"} and _is_id(value["spell"]) is None
    ):
        return None
    return f'must be "pull" or {{"spell": id}}, not {value!r}'


def _is_place(value: Any) -> str | None:
    if value is None or (
        isinstance(value, list) and len(value) == 2 and all(map(is_number, value))
    ):
        return None
    return f"must be [x, y] in yards, or null, not {value!r}"


def _is_cone(value: Any) -> str | None:
    if (
        isinstance(value, list) and len(value) == 2 and all(map(is_number, value))
        and 0 < value[1] <= 360
    ):
        return None
    return f"must be [direction, opening] in degrees, not {value!r}"


def _is_player(value: Any) -> str | None:
    if isinstance(value, list) and value and all(_is_text(each) is None for each in value):
        return None
    return f"must be the list of one player's characters, not {value!r}"


def _are_players(value: Any) -> str | None:
    if not isinstance(value, list):
        return f"must be a list of players, not {value!r}"
    return next((f"holds a player who {wrong}" for each in value if (wrong := _is_player(each))),
                None)


def _is_maybe_player(value: Any) -> str | None:
    return None if value == [] else _is_player(value)


def _is_list(value: Any) -> str | None:
    if isinstance(value, list) and all(isinstance(each, dict) for each in value):
        return None
    return "must be a list of objects"


def _is_format(value: Any) -> str | None:
    if is_whole(value) and value == FORMAT:
        return None
    return f"must be {FORMAT}, the one this lab reads, not {value!r}"


def _is_day(value: Any) -> str | None:
    if isinstance(value, str) and len(value) == 10 and is_date(value):
        return None
    return f'must be a day written "YYYY-MM-DD", not {value!r}'


DOCUMENT: dict[str, Check] = {
    "format": _is_format, "encounter": _is_id, "difficulty": _is_id, "written": _is_day,
    "moments": _is_list, "reminders": _is_list,
}
MOMENT: dict[str, Check] = {
    "name": _is_text, "kind": _is_kind, "spell": _is_id, "at_s": _is_number, "from": _is_zero,
    "radius_yd": _is_maybe_length, "around_caster": _is_flag, "sides": _is_list,
}
SIDE: dict[str, Check] = {
    "name": _is_text, "at_yd": _is_place, "expected": _are_players, "outside": _are_players,
    "cone": _is_cone,
}
REMINDER: dict[str, Check] = {
    "player": _is_maybe_player, "spell": _is_id, "at_s": _is_number, "from": _is_zero,
    "text": _is_text,
}


def _faults(
    what: str, table: dict[str, Any], checks: dict[str, Check], spared: tuple[str, ...] = ()
) -> Iterator[str]:
    """Everything one object may not say. `spared` are the fields it may leave out."""
    for name in table:
        if name not in checks:
            yield f"{what} has no field {name}; it holds {', '.join(checks)}"
    for name, check in checks.items():
        if name in table:
            wrong = check(table[name])
            if wrong is not None:
                yield f"{name} {wrong}"
        elif name not in spared:
            yield f"this {what.split(' ')[-1]} has no {name}"
    if table.get("from") == PULL and is_number(table.get("at_s")) and table["at_s"] < 0:
        yield f"at_s counts from the pull, and may not be before it: {table['at_s']!r}"


def _moment_faults(table: dict[str, Any]) -> Iterator[str]:
    yield from _faults("a moment", table, MOMENT, ("spell", "around_caster"))
    sides = table.get("sides")
    if _is_list(sides) is not None:
        return
    if not sides:
        yield "sides must hold one side or more"
    names = [side.get("name") for side in sides or ()]
    for name in dict.fromkeys(names):
        if isinstance(name, str) and names.count(name) > 1:
            yield f"two sides are named {name!r}"
    for number, side in enumerate(sides or (), start=1):
        for fault in _faults("a side", side, SIDE, ("outside", "cone")):
            yield f"side {number}: {fault}"


def _all_faults(document: dict[str, Any]) -> Iterator[str]:
    yield from _faults("a strategy", document, DOCUMENT)
    for field, faults in (
        ("moments", _moment_faults),
        ("reminders", lambda table: _faults("a reminder", table, REMINDER, ("spell",))),
    ):
        tables = document.get(field)
        if _is_list(tables) is not None:
            continue
        for number, table in enumerate(tables or (), start=1):
            for fault in faults(table):
                yield f"{field}, number {number}: {fault}"


def _when(table: dict[str, Any]) -> When:
    zero = table["from"]
    return When(
        zero=None if zero == PULL else zero["spell"], after_ms=round(1_000 * table["at_s"])
    )


def _players(tables: list[list[str]]) -> tuple[Player, ...]:
    return tuple(_player(names) for names in tables)


def _player(names: list[str]) -> Player:
    return tuple(name.strip() for name in names)


def _side(table: dict[str, Any]) -> Side:
    at, cone = table["at_yd"], table.get("cone")
    return Side(
        name=table["name"].strip(), centre=None if at is None else (at[0], at[1]),
        expected=_players(table["expected"]), outside=_players(table.get("outside", [])),
        cone=None if cone is None else Cone(cone[0], cone[1]),
    )


def _meeting(table: dict[str, Any]) -> Meeting:
    return Meeting(
        name=table["name"].strip(), kind=Kind(table["kind"]), spell=table.get("spell"),
        when=_when(table), radius=table["radius_yd"],
        around_caster=table.get("around_caster", False), sides=tuple(map(_side, table["sides"])),
    )


def _reminder(table: dict[str, Any]) -> Reminder:
    return Reminder(
        player=_player(table["player"]), spell=table.get("spell"), when=_when(table),
        text=table["text"].strip(),
    )


def _repeats(reminders: tuple[Reminder, ...]) -> Iterator[str]:
    """The reminders that ask a player for the button an earlier one asks them for, then too."""
    asked: set[tuple[frozenset[str], int, When]] = set()
    for number, each in enumerate(reminders, start=1):
        if each.spell is None or not each.player:
            continue
        asks = (frozenset(name.casefold() for name in each.player), each.spell, each.when)
        if asks in asked:
            yield f"reminders, number {number}: an earlier one asks for the same thing"
        asked.add(asks)


def parse_strategy(source: Path, text: str) -> Strategy:
    """The strategy `text` holds. `source` is its file, which every refusal names."""
    try:
        document = json.loads(text)
    except json.JSONDecodeError as error:
        raise StrategyError(f"{source} is not valid JSON: {error}") from error
    if not isinstance(document, dict):
        raise StrategyError(f"{source} must hold one object")
    refused = list(_all_faults(document))
    if not refused:
        found = Strategy(
            source=source, encounter_id=document["encounter"], difficulty=document["difficulty"],
            written=date.fromisoformat(document["written"]),
            meetings=tuple(map(_meeting, document["moments"])),
            reminders=tuple(map(_reminder, document["reminders"])),
        )
        refused = list(_repeats(found.reminders))
        if not refused:
            return found
    raise StrategyError("\n".join(f"{source}: {fault}" for fault in refused))


def read_strategy(path: Path) -> Strategy:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise StrategyError(f"{path} is not valid JSON: {error}") from error
    return parse_strategy(path, text)


def strategy_path(directory: Path, encounter_id: int, written: date) -> Path:
    return directory / f"{encounter_id}-{written.isoformat()}.json"


def _written_for(directory: Path, encounter_id: int) -> list[date]:
    """The days `directory` holds a strategy of the boss for, the latest first."""
    found = []
    for path in sorted(directory.glob("*.json")):
        named = FILE_NAME.fullmatch(path.name)
        if named is None or named[1] != str(encounter_id):
            continue
        wrong = _is_day(named[2])
        if wrong is not None:
            raise StrategyError(f"{path}: what follows the boss in its name {wrong}")
        found.append(date.fromisoformat(named[2]))
    return sorted(found, reverse=True)


def strategy_on(
    directory: Path, encounter_id: int, difficulty: int, day: date
) -> Strategy | None:
    """The strategy a night of `day` was held to at a boss and difficulty: the latest written on
    that day or before it. None where there is none."""
    for written in _written_for(directory, encounter_id):
        if written > day:
            continue
        path = strategy_path(directory, encounter_id, written)
        found = read_strategy(path)
        if (found.encounter_id, found.written) != (encounter_id, written):
            raise StrategyError(
                f"{path} is named for boss {encounter_id} on {written}, and says boss "
                f"{found.encounter_id} on {found.written}"
            )
        if found.difficulty == difficulty:
            return found
    return None

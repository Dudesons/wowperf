# ABOUTME: The raid's plan of raid cooldowns: where its file is, what it may say, which one holds.
# ABOUTME: The raid leader's own file, beside the database; what became of it is read elsewhere.

import re
import tomllib
from collections import Counter
from collections.abc import Collection, Iterator, Sequence
from datetime import date
from pathlib import Path
from typing import Any, NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import is_whole
from wowperf.lab.cooldown_moments import Stage
from wowperf.lab.notes import NoteStatus
from wowperf.lab.player_rows import Raider

PLANS = "plans"
"""The directory of the plans, beside the database: they name the raid's players, and are never
the repository's."""

FIELDS = ("status", "line")
LINE_FIELDS = ("phase", "visit", "at", "player", "cooldown", "measure")
NEEDED = ("at", "player", "cooldown")

CLOCK = re.compile(r"(\d{1,2}):([0-5]\d)")
MEASURE = re.compile(r"[a-z_]+")
HEADER = re.compile(r"\s*\[\[\s*line\s*\]\]")


class PlanError(ValueError):
    """A plan says what it may not. The message names the file, and the line where it can be
    told, once for each thing refused. A line that repeats an earlier one is told only where no
    line has another fault."""


Asks = tuple[Stage, int, str, str]
"""What a line asks for: when, from the opening of its stage, whose button, and which."""


class PlanLine(Frozen):
    """One raid cooldown asked for: whose, and when, from the opening of its stage. `player` is
    `Name`, or `Name-Server`, as written, and `others` the other characters they may come with,
    which a strategy alone states. So does `pull_ms`, the hour of a reminder counted from the
    pull: each pull is asked at that hour, whenever its phase opened. `measure` names the measure
    the line has of its own."""

    stage: Stage
    at_ms: int
    player: str
    cooldown: str
    measure: str | None = None
    others: tuple[str, ...] = ()
    pull_ms: int | None = None

    def is_for(self, raider: Raider) -> bool:
        """Whether a raider is the player the line asks, by any of their characters."""
        return any(raider.is_called(name) for name in (self.player, *self.others))

    @property
    def asks(self) -> Asks:
        """What the line asks for, its measure aside."""
        return self.stage, self.at_ms, self.player.casefold(), self.cooldown


class Plan(Frozen):
    """A plan, its lines in the file's order. `night` is the report it is named after: it asks
    from our next night on, once validated. One made of a strategy's reminders has the
    strategy's file as its `source` and the day it was `written`."""

    night: str
    status: NoteStatus
    lines: tuple[PlanLine, ...] = ()
    source: Path | None = None
    written: date | None = None

    @property
    def asks(self) -> frozenset[Asks]:
        """What the plan asks for, whatever the order of its lines and their measures."""
        return frozenset(line.asks for line in self.lines)


class Plans(Frozen):
    """The plans one night's page reads. `in_force` is what the night was asked for, and `held`
    the nights that were asked for the same, this one among them, by this plan or by those just
    before it that ask for the same. `following` is the plan named after the night itself, a
    draft or not."""

    in_force: Plan | None = None
    held: frozenset[str] = frozenset()
    following: Plan | None = None


class _Fault(NamedTuple):
    """What a line may not say, and the field that says it, None where one is missing."""

    field: str | None
    why: str


def plan_path(directory: Path, report_code: str, encounter_id: int) -> Path:
    return directory / f"{report_code}-{encounter_id}.toml"


def _faults(table: dict[str, Any], cooldowns: Collection[str]) -> Iterator[_Fault]:
    """Everything one line may not say. `cooldowns` names every raid cooldown there is."""
    for name in table:
        if name not in LINE_FIELDS:
            yield _Fault(name, f"a line has no field {name}; it holds {', '.join(LINE_FIELDS)}")
    for name in NEEDED:
        if name not in table:
            yield _Fault(None, f"this line has no {name}")
    for name in ("phase", "visit"):
        if name in table and (not is_whole(table[name]) or table[name] < 1):
            yield _Fault(name, f"{name} must be a whole number from 1 on, not {table[name]!r}")
    if "visit" in table and "phase" not in table:
        yield _Fault("visit", "visit counts the times in a phase, and this line names no phase")
    at = table.get("at", "0:00")
    if not isinstance(at, str) or not CLOCK.fullmatch(at):
        yield _Fault("at", f'at must be minutes and seconds, as "2:10", not {at!r}')
    player = table.get("player", "someone")
    if not isinstance(player, str) or not player.strip():
        yield _Fault("player", f'player must be "Name" or "Name-Server", not {player!r}')
    cooldown = table.get("cooldown")
    if "cooldown" in table and not (isinstance(cooldown, str) and cooldown in cooldowns):
        yield _Fault(
            "cooldown",
            f"{cooldown!r} is no raid cooldown; there are {', '.join(sorted(cooldowns))}",
        )
    measure = table.get("measure", "one")
    if not isinstance(measure, str) or not MEASURE.fullmatch(measure):
        yield _Fault(
            "measure", f"measure must be lower-case letters and underscores, not {measure!r}"
        )


def _line(table: dict[str, Any]) -> PlanLine:
    minutes, seconds = table["at"].split(":")
    return PlanLine(
        stage=Stage(table.get("phase"), table.get("visit", 1)),
        at_ms=1_000 * (60 * int(minutes) + int(seconds)),
        player=table["player"].strip(), cooldown=table["cooldown"], measure=table.get("measure"),
    )


def _place(text: str, total: int, number: int, field: str | None) -> int | None:
    """The line of the file, counting from 1, where [[line]] `number` states `field`, or opens
    where it states it nowhere. None where the file has not `total` such headers to count."""
    lines = text.splitlines()
    opens = [index for index, each in enumerate(lines) if HEADER.match(each)]
    if len(opens) != total:
        return None
    start = opens[number - 1]
    end = opens[number] if number < total else len(lines)
    stated = (
        index for index in range(start + 1, end)
        if field is not None and re.match(rf"\s*{re.escape(field)}\s*=", lines[index])
    )
    return next(stated, start) + 1


def _repeats(lines: Sequence[PlanLine]) -> Iterator[tuple[int, _Fault]]:
    """The lines that ask again for what an earlier one does, and those that take its measure's
    name, each by its number."""
    asked: Counter[Asks] = Counter()
    named: Counter[str] = Counter()
    for number, line in enumerate(lines, start=1):
        if asked[line.asks]:
            yield number, _Fault(None, "an earlier line asks for the same thing")
        asked[line.asks] += 1
        if line.measure is not None:
            if named[line.measure]:
                yield number, _Fault(
                    "measure", f"an earlier line has the measure {line.measure!r} already"
                )
            named[line.measure] += 1


def parse_plan(source: str, night: str, text: str, cooldowns: Collection[str]) -> Plan:
    """The plan `text` holds, named after `night`. `source` is its file, which every refusal
    names, and `cooldowns` the names of the raid cooldowns there are."""
    try:
        document = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise PlanError(f"{source} is not valid TOML: {error}") from error
    refused = [
        f"{source}: a plan has no field {name}; it holds {', '.join(FIELDS)}"
        for name in document if name not in FIELDS
    ]
    status = document.get("status", "")
    if status not in tuple(NoteStatus):
        refused.append(f'{source}: status must be "draft" or "validated", not {status!r}')
    tables = document.get("line", [])
    if not isinstance(tables, list) or not all(isinstance(each, dict) for each in tables):
        raise PlanError("\n".join([*refused, f"{source}: each line must be a table, [[line]]"]))
    found = [
        (number, fault)
        for number, table in enumerate(tables, start=1) for fault in _faults(table, cooldowns)
    ]
    lines = () if found else tuple(map(_line, tables))
    for number, fault in found or _repeats(lines):
        place = _place(text, len(tables), number, fault.field)
        where = f"[[line]] {number}" if place is None else f"line {place}"
        refused.append(f"{source}, {where}: {fault.why}")
    if refused:
        raise PlanError("\n".join(refused))
    return Plan(night=night, status=NoteStatus(status), lines=lines)


def read_plan(
    directory: Path, night: str, encounter_id: int, cooldowns: Collection[str]
) -> Plan | None:
    """The plan named after one of our nights, or None where there is no such file."""
    path = plan_path(directory, night, encounter_id)
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise PlanError(f"{path} is not valid TOML: {error}") from error
    return parse_plan(str(path), night, text, cooldowns)


def plans_of(
    directory: Path, encounter_id: int, nights: Sequence[str], named: Collection[str],
    cooldowns: Collection[str],
) -> Plans:
    """The plans of the last of `nights`, which are ours at one boss and difficulty, in order.
    `named` are those a plan of that difficulty may be named after: a night whose first pull was
    at another has its plan there.

    The plan in force is the validated one named after the latest of the nights before. Every
    night since that one was held to it, for a later plan would be in force instead. A validated
    plan before it that asks for the same extends that to the nights after its own, for a plan is
    often copied only to name a measure in it. The first that asks for something else ends the
    walk back; a draft or a night with no plan is passed over."""
    following = read_plan(directory, nights[-1], encounter_id, cooldowns)
    in_force: Plan | None = None
    held: frozenset[str] = frozenset()
    for rank in reversed(range(len(nights) - 1)):
        if nights[rank] not in named:
            continue
        plan = read_plan(directory, nights[rank], encounter_id, cooldowns)
        if plan is None or plan.status is not NoteStatus.VALIDATED:
            continue
        if in_force is None:
            in_force = plan
        elif plan.asks != in_force.asks:
            break
        held = frozenset(nights[rank + 1:])
    return Plans(in_force=in_force, held=held, following=following)

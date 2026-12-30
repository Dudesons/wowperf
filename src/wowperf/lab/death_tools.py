# ABOUTME: What each player still had at their counted deaths: every death in one column, once.
# ABOUTME: Pure: the states the log gives in, one row per player out, defensives then consumables.

from collections import Counter
from collections.abc import Iterable, Sequence
from enum import StrEnum

from wowperf.domain.analysis.recap import COOLDOWN, FADED, HELD, PRESSED, READY, UNSEEN
from wowperf.domain.base import Frozen

Player = tuple[str, str | None]
"""A player, by name and server."""

ToolKey = tuple[int | None, str]
"""One of a player's tools, by ability id and name."""


class Tool(Frozen):
    """One defensive or consumable of the dying player, and its state at the death."""

    ability_id: int | None
    ability: str
    state: str

    @property
    def key(self) -> ToolKey:
        """A consumable is a category and has no id: its name tells it apart."""
        return (self.ability_id, self.ability)


class DeathTools(Frozen):
    """One counted death, with what the log says of the player's own tools at it."""

    player: str
    server: str | None
    tools: tuple[Tool, ...]

    def state_of(self, key: ToolKey) -> str | None:
        """The state of that tool at this death, None where the log says nothing of it."""
        return next((tool.state for tool in self.tools if tool.key == key), None)


class NamedTool(Frozen):
    """A tool a row names, with how many of the row's deaths it concerns."""

    ability_id: int | None
    ability: str
    deaths: int


class DefensiveRow(Frozen):
    """Counted deaths, each in one column. `named` are the defensives left at a death of the
    first two, each once, with every death it was left at: ready, or not touched of the pull."""

    player: str
    server: str | None
    deaths: int
    ready: int
    untouched: int
    active: int
    used: int
    unknown: int
    named: tuple[NamedTool, ...]


class DefensiveTable(Frozen):
    rows: tuple[DefensiveRow, ...]
    total: DefensiveRow


class ConsumableRow(Frozen):
    """The deaths at which the log says something of the player's consumables, each in one
    column. `named` are those that were ready."""

    player: str
    server: str | None
    deaths: int
    ready: int
    drunk: int
    cooldown: int
    named: tuple[NamedTool, ...]


class ConsumableTable(Frozen):
    """`deaths` are the night's counted deaths, and `unsaid` those the log says nothing of."""

    rows: tuple[ConsumableRow, ...]
    deaths: int
    unsaid: int


class _Column(StrEnum):
    READY = "ready"
    UNTOUCHED = "untouched"
    ACTIVE = "active"
    USED = "used"
    UNKNOWN = "unknown"


def by_player[DeathT: DeathTools](deaths: Iterable[DeathT]) -> dict[Player, list[DeathT]]:
    found: dict[Player, list[DeathT]] = {}
    for death in deaths:
        found.setdefault((death.player, death.server), []).append(death)
    return found


def used_tools(deaths: Iterable[DeathTools]) -> set[ToolKey]:
    """The tools one player pressed in some pull they died in, or had by their talents. One never
    seen at any of `deaths`, all theirs, is left out: a talent not taken looks like a button never
    pressed."""
    return {tool.key for death in deaths for tool in death.tools if tool.state != UNSEEN}


def _defensive_column(tools: Sequence[Tool]) -> _Column:
    """The first column that fits, from the left. `tools` are those the player used at some
    death of the night: one of them never pressed in this pull was probably available, though a
    talent can change between two pulls."""
    states = {tool.state for tool in tools}
    if READY in states:
        return _Column.READY
    if UNSEEN in states:
        return _Column.UNTOUCHED
    if HELD in states:
        return _Column.ACTIVE
    if states and states <= {FADED, COOLDOWN}:
        return _Column.USED
    return _Column.UNKNOWN


def _named(tools: Iterable[Tool]) -> tuple[NamedTool, ...]:
    """The tools, the one of the most deaths first."""
    counts = Counter(tool.key for tool in tools)
    return tuple(
        NamedTool(ability_id=ability_id, ability=ability, deaths=deaths)
        for (ability_id, ability), deaths in sorted(
            counts.items(), key=lambda pair: (-pair[1], pair[0][1], pair[0][0] or 0)
        )
    )


def _defensive_row(player: Player, deaths: Sequence[DeathTools]) -> DefensiveRow:
    used = used_tools(deaths)
    owned = [[tool for tool in death.tools if tool.key in used] for death in deaths]
    columns = Counter(_defensive_column(tools) for tools in owned)
    name, server = player
    return DefensiveRow(
        player=name, server=server, deaths=len(deaths),
        ready=columns[_Column.READY], untouched=columns[_Column.UNTOUCHED],
        active=columns[_Column.ACTIVE], used=columns[_Column.USED],
        unknown=columns[_Column.UNKNOWN],
        named=_named(
            tool for tools in owned for tool in tools if tool.state in (READY, UNSEEN)
        ),
    )


def defensive_table(deaths: Sequence[DeathTools]) -> DefensiveTable:
    """One row per player who died, the most deaths with a defensive ready first. `deaths` hold
    the players' own defensives."""
    rows = sorted(
        (_defensive_row(player, found) for player, found in by_player(deaths).items()),
        key=lambda row: (
            -row.ready, -row.untouched, -row.deaths, row.player, row.server or ""
        ),
    )
    return DefensiveTable(
        rows=tuple(rows),
        total=DefensiveRow(
            player="", server=None, deaths=len(deaths),
            ready=sum(row.ready for row in rows), untouched=sum(row.untouched for row in rows),
            active=sum(row.active for row in rows), used=sum(row.used for row in rows),
            unknown=sum(row.unknown for row in rows), named=(),
        ),
    )


def _consumable_row(player: Player, deaths: Sequence[DeathTools]) -> ConsumableRow:
    columns = Counter(
        next(
            state for state in (READY, PRESSED, COOLDOWN)
            if state in {tool.state for tool in death.tools}
        )
        for death in deaths
    )
    name, server = player
    return ConsumableRow(
        player=name, server=server, deaths=len(deaths), ready=columns[READY],
        drunk=columns[PRESSED], cooldown=columns[COOLDOWN],
        named=_named(
            tool for death in deaths for tool in death.tools if tool.state == READY
        ),
    )


def consumable_table(deaths: Sequence[DeathTools]) -> ConsumableTable:
    """One row per player, over the deaths at which one of their consumables was ready, drunk or
    on cooldown. The log shows a consumable only when it is drunk, so at the others it says
    nothing: not that one was left. `deaths` hold the players' own consumables."""
    said = [
        death for death in deaths
        if any(tool.state in (READY, PRESSED, COOLDOWN) for tool in death.tools)
    ]
    rows = sorted(
        (_consumable_row(player, found) for player, found in by_player(said).items()),
        key=lambda row: (-row.ready, -row.deaths, row.player, row.server or ""),
    )
    return ConsumableTable(
        rows=tuple(rows), deaths=len(deaths), unsaid=len(deaths) - len(said)
    )

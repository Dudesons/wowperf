# ABOUTME: What the damage timeline's template lays down: panes, charts, rows, names and panels.
# ABOUTME: Frozen shapes alone; `timeline_model.py` fills them, every place and text written out.

from typing import NamedTuple

from wowperf.domain.base import Frozen


class Panel(Frozen):
    """A tooltip: a title over its lines."""

    tip_id: str
    title: str
    icon: str | None
    lines: tuple[str, ...]


class Option(Frozen):
    """One choice of a list. `is_group` says that it is no single player."""

    key: str
    label: str
    is_group: bool = False


class OptionGroup(Frozen):
    label: str
    options: tuple[Option, ...]


class Chip(Frozen):
    """A source of the legend, with its colour, over the raid or over the tanks."""

    key: str
    name: str
    tone: int
    is_tank: bool
    tip_id: str


class Zoom(Frozen):
    """A button that shows a part of the fight, in seconds."""

    from_second: int
    to_second: int
    label: str


class Tick(Frozen):
    """A mark of the axis. `rank` is 0 on a half minute, 1 on ten seconds and 2 on five."""

    left: str
    clock: str
    rank: int


class Area(Frozen):
    """One source's area, in its colour, or in that of the others where `tone` is None."""

    tone: int | None
    tip_id: str
    path: str


class Alone(Frozen):
    """One source, or one family of them, drawn alone."""

    key: str
    path: str


class Level(Frozen):
    bottom: str
    text: str


class Strip(NamedTuple):
    second: int
    tip_id: str


class Mark(NamedTuple):
    left: str
    tip_id: str


class KillsLine(Frozen):
    """The kills' lines a chart borrows, `scope`'s, brought down to one player by `scale`."""

    scope: str
    scale: str
    keys: tuple[str, ...]


class Chart(Frozen):
    """The damage of one scope. `said` is what stands in its place where there is none, and
    `is_tank` says it is drawn with the tanks' colours."""

    scope: str
    height: int = 1
    areas: tuple[Area, ...] = ()
    alone: tuple[Alone, ...] = ()
    levels: tuple[Level, ...] = ()
    kills: KillsLine | None = None
    strips: tuple[Strip, ...] = ()
    falls: tuple[Mark, ...] = ()
    said: str | None = None
    is_tank: bool = False


class Name(Frozen):
    """A name placed at its moment. `scope` and `href` are a death's: its player and its card."""

    text: str
    side: str
    is_flipped: bool
    top: int
    tip_id: str
    scope: str | None = None
    href: str | None = None


class Names(Frozen):
    height: int
    names: tuple[Name, ...]


class Dot(Frozen):
    """A death of the night."""

    left: str
    bottom: int
    label: str
    is_loss: bool
    scope: str | None
    href: str
    tip_id: str


class Dots(Frozen):
    height: int
    dots: tuple[Dot, ...]


class Press(Frozen):
    """A press in a pull: its effect, and its recharge at the base cooldown."""

    left: str
    effect: str
    recharge: str
    tip_id: str


class ButtonRow(Frozen):
    """One button. Over the night it has its marks, and in a pull its presses, or in either
    `said`, why it has none."""

    player: str
    name: str
    icon: str | None
    tip_id: str
    marks: tuple[Mark, ...] = ()
    presses: tuple[Press, ...] = ()
    said: str | None = None


class OwnRows(Frozen):
    """The defensives of one player."""

    scope: str
    player: str
    rows: tuple[ButtonRow, ...]


class SpentBar(Frozen):
    left: str
    width: str
    height: str
    tip_id: str


class SpentRow(Frozen):
    is_ours: bool
    bars: tuple[SpentBar, ...]


class Pane(Frozen):
    """The night, or one pull. `end` is where a pull is lost, and None on the night."""

    key: str
    end: str | None
    openings: tuple[str, ...]
    charts: tuple[Chart, ...]
    deaths: Names | None
    piles: Dots | None
    losses: tuple[Mark, ...]
    casts: Names
    spent: tuple[SpentRow, ...]
    own: tuple[OwnRows, ...]
    reducing: tuple[ButtonRow, ...]
    healing: tuple[ButtonRow, ...]
    lines: tuple[tuple[str, str], ...]


class Spot(Frozen):
    """Where a death's card leads on the timeline: the pane of its pull, its player's scope, and
    the seconds around it."""

    pane: str
    scope: str
    from_second: int
    to_second: int


class TimelineView(Frozen):
    """The section. `spots` holds where each card leads, by its key. `kills` counts the kills
    near us, and `kill_lines` are their paths, by scope and by scope and source. `reviewed` is the
    day the owner last read the sentences on the players' spells."""

    seconds: int
    pulls: int
    kills: int
    panes: tuple[Pane, ...]
    choices: tuple[Option, ...]
    who: tuple[OptionGroup, ...]
    sources: tuple[OptionGroup, ...]
    chips: tuple[Chip, ...]
    zooms: tuple[Zoom, ...]
    ticks: tuple[Tick, ...]
    blow_marks: tuple[str, ...]
    blow_width: str
    blows: Names
    kill_lines: tuple[Alone, ...]
    panels: tuple[Panel, ...]
    reviewed: str | None
    spots: dict[str, Spot]

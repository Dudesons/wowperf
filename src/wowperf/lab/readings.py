# ABOUTME: One figure of a raider's page: theirs on each night, beside their peers or the raid.
# ABOUTME: Pure. Where each stands on its drawing, and how each is written; it judges nothing.

from collections.abc import Iterable, Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.lab.contacts import is_enough
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, Part, PullKey, Unit, pooled, value_text
from wowperf.lab.nights import Night
from wowperf.lab.player_measures import PeerBand, Seat, peer_band


class Mark(Frozen):
    """The raider's figure on one night, and where it stands on its row's drawing, in percent of
    the width. `text` and `left` are None on a night that has none."""

    night: Night
    text: str | None
    left: float | None


class Band(Frozen):
    """The peers' figures as the page writes them, and where they stand on the drawing."""

    median: str
    low_half: str
    high_half: str
    low: str
    high: str
    count: int
    left: float
    width: float
    middle: float


class OwnReading(Frozen):
    """One measure of the raider's on each night, the page's own last: `marks` as they are drawn,
    and `values` as they are, None on a night that has none. `usual` is the one figure they are
    set beside, None where there is none."""

    measure: Measure
    marks: tuple[Mark, ...]
    values: tuple[float | None, ...]
    usual: float | None

    @property
    def key(self) -> str:
        return self.measure.key

    @property
    def label(self) -> str:
        return self.measure.label

    @property
    def unit(self) -> Unit:
        return self.measure.unit

    @property
    def badge(self) -> Badge:
        return self.measure.badge

    @property
    def weight(self) -> float:
        """The higher of tonight's figure and the usual one, by which rows are kept and
        ordered."""
        return max(self.values[-1] or 0.0, self.usual or 0.0)


class Reading(OwnReading):
    """A figure beside the peers' band, None where too few of them have it. `usual` is their
    median."""

    band: Band | None


class Crowd(Frozen):
    """The middle of the raid's others of a role, and where it stands on the drawing. Their range
    is a player's own figure, so nothing holds it."""

    median: str
    low_half: str
    high_half: str
    count: int
    left: float
    width: float
    middle: float


class Together(Frozen):
    """The one figure so many players of the kills make, added up."""

    text: str
    count: int
    left: float


class AmongReading(OwnReading):
    """A figure beside the raid's others and beside the kills' players, each None where there is
    too little of them. `usual` is the kills'."""

    raid: Crowd | None
    kills: Together | None


NAMELESS = "PNJ sans nom"
"""An enemy the log does not name, in a row's label."""


class PhaseName(Frozen):
    """A phase as the raid calls it. `phase_id` is None for what no phase covers, and `is_whole`
    says that nothing is covered: the boss names no phase."""

    phase_id: int | None
    name: str | None
    is_whole: bool

    @property
    def where(self) -> str:
        """The phase as a label's ending, empty where nothing is told apart."""
        if self.is_whole:
            return ""
        if self.phase_id is None:
            return ", hors phase"
        return f", {self.name or 'phase inconnue'}"


def phase_names(
    phase_ids: Iterable[int | None], names: Mapping[int, str]
) -> list[PhaseName]:
    """The phases in the boss's order, what no phase covers last."""
    in_order = sorted(phase_ids, key=lambda phase_id: (phase_id is None, phase_id or 0))
    return [
        PhaseName(
            phase_id=phase_id, name=None if phase_id is None else names.get(phase_id),
            is_whole=in_order == [None],
        )
        for phase_id in in_order
    ]


class SpellName(Frozen):
    name: str
    icon: str | None


class TargetKind(Frozen):
    """A type of enemy, or with no `game_id` the rest of them together."""

    game_id: int | None
    name: str | None
    is_boss: bool = False
    shares_name: bool = False


def pull_of(seat: Seat) -> PullKey:
    return seat[0], seat[1]


def _place(value: float, top: float) -> float:
    return round(100 * value / top, 2) if top > 0 else 0.0


def _figures(measure: Measure, nights: Sequence[Night], least: int = 0) -> list[float | None]:
    """The raider's figure on each night, None on one that says nothing, or whose parts are out
    of less than `least` together."""
    by_night = [
        [part for (code, _), part in measure.parts.items() if code == night.report_code]
        for night in nights
    ]
    return [
        pooled(measure.unit, parts)
        if is_enough(sum(part.out_of for part in parts), least) else None
        for parts in by_night
    ]


def _marks(
    figures: Sequence[float | None], nights: Sequence[Night], unit: Unit, top: float
) -> tuple[Mark, ...]:
    return tuple(
        Mark(
            night=night,
            text=None if figure is None else value_text(unit, figure),
            left=None if figure is None else max(_place(figure, top), 0.0),
        )
        for night, figure in zip(nights, figures, strict=True)
    )


def read_beside(
    measure: Measure, nights: Sequence[Night], peers: Iterable[float]
) -> Reading:
    """A measure of the raider's on each night, beside what each peer's own figure is, in the
    measure's unit. The drawing starts at zero and ends at the highest of what it shows: the
    marks and the middle half. The range past it is written, not drawn."""
    figures = _figures(measure, nights)
    found = peer_band(list(peers))
    top = max(
        [figure for figure in figures if figure is not None]
        + ([] if found is None else [found.high_half]),
        default=0.0,
    )
    return Reading(
        measure=measure, marks=_marks(figures, nights, measure.unit, top), values=tuple(figures),
        usual=None if found is None else found.median,
        band=None if found is None else _band(found, measure.unit, top),
    )


def _band(found: PeerBand, unit: Unit, top: float) -> Band:
    left = max(_place(found.low_half, top), 0.0)
    return Band(
        median=value_text(unit, found.median),
        low_half=value_text(unit, found.low_half), high_half=value_text(unit, found.high_half),
        low=value_text(unit, found.low), high=value_text(unit, found.high), count=found.count,
        left=left, width=round(max(_place(found.high_half, top) - left, 0.0), 2),
        middle=max(_place(found.median, top), 0.0),
    )


def read_among(
    measure: Measure,
    nights: Sequence[Night],
    others: Sequence[float],
    kills: tuple[Part, int] | None,
    least: int = 0,
) -> AmongReading:
    """A measure of the raider's on each night, beside what each of the raid's `others` makes, in
    the measure's unit, and beside the `kills`' players added up, with how many they are. A
    figure out of less than `least` is none, theirs as the raider's. Drawn as `read_beside`."""
    figures = _figures(measure, nights, least)
    found = peer_band(others)
    theirs = None
    if kills is not None and is_enough(kills[0].out_of, least):
        theirs = pooled(measure.unit, [kills[0]])
    top = max(
        [figure for figure in (*figures, theirs) if figure is not None]
        + ([] if found is None else [found.high_half]),
        default=0.0,
    )
    crowd = None
    if found is not None:
        drawn = _band(found, measure.unit, top)
        crowd = Crowd(
            median=drawn.median, low_half=drawn.low_half, high_half=drawn.high_half,
            count=drawn.count, left=drawn.left, width=drawn.width, middle=drawn.middle,
        )
    return AmongReading(
        measure=measure, marks=_marks(figures, nights, measure.unit, top), values=tuple(figures),
        usual=theirs, raid=crowd,
        kills=None if kills is None or theirs is None else Together(
            text=value_text(measure.unit, theirs), count=kills[1], left=_place(theirs, top)
        ),
    )


def key_of(*names: object) -> str:
    return ".".join(["player", *(str(name) for name in names if name is not None)])


def measure_of(key: str, label: str, unit: Unit, parts: Mapping[PullKey, Part]) -> Measure:
    """A measure with no good way to move: `player_moves.py` names the few that have one."""
    return Measure(
        key=key, label=label, unit=unit, better=Better.NEITHER, badge=Badge.DERIVED, parts=parts
    )


def percent_of(part: float, whole: float) -> float | None:
    return 100 * part / whole if whole > 0 else None


def known(values: Iterable[float | None]) -> list[float]:
    return [value for value in values if value is not None]

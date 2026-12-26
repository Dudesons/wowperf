# ABOUTME: One figure of a raider's page: theirs on each night, beside the band their peers make.
# ABOUTME: Pure. Where each stands on its drawing, and how each is written; it judges nothing.

from collections.abc import Iterable, Mapping, Sequence

from wowperf.domain.base import Frozen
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


class Reading(Frozen):
    """One figure: the raider's on each night, the page's own last, beside the peers' band, None
    where too few of them have it. `weight` is the higher of tonight's figure and the peers'
    median, by which rows are kept and ordered."""

    key: str
    label: str
    unit: Unit
    badge: Badge
    marks: tuple[Mark, ...]
    band: Band | None
    weight: float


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


def read_beside(
    measure: Measure, nights: Sequence[Night], peers: Iterable[float]
) -> Reading:
    """A measure of the raider's on each night, beside what each peer's own figure is, in the
    measure's unit. The drawing starts at zero and ends at the highest of what it shows: the
    marks and the middle half. The range past it is written, not drawn."""
    figures = [
        pooled(
            measure.unit,
            [part for (code, _), part in measure.parts.items() if code == night.report_code],
        )
        for night in nights
    ]
    found = peer_band(list(peers))
    top = max(
        [figure for figure in figures if figure is not None]
        + ([] if found is None else [found.high_half]),
        default=0.0,
    )
    return Reading(
        key=measure.key, label=measure.label, unit=measure.unit, badge=measure.badge,
        marks=tuple(
            Mark(
                night=night,
                text=None if figure is None else value_text(measure.unit, figure),
                left=None if figure is None else max(_place(figure, top), 0.0),
            )
            for night, figure in zip(nights, figures, strict=True)
        ),
        band=None if found is None else _band(found, measure.unit, top),
        weight=max(figures[-1] or 0.0, 0.0 if found is None else found.median),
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


def key_of(*names: object) -> str:
    return ".".join(["player", *(str(name) for name in names if name is not None)])


def measure_of(key: str, label: str, unit: Unit, parts: Mapping[PullKey, Part]) -> Measure:
    # No verdict is read from it yet, so which way is better is never asked of it.
    return Measure(
        key=key, label=label, unit=unit, better=Better.HIGHER, badge=Badge.DERIVED, parts=parts
    )


def percent_of(part: float, whole: float) -> float | None:
    return 100 * part / whole if whole > 0 else None


def known(values: Iterable[float | None]) -> list[float]:
    return [value for value in values if value is not None]

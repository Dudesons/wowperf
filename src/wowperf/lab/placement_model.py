# ABOUTME: The view model of how a raider moves, in French: silent running or standing, and runs.
# ABOUTME: Pure. It sets their runs beside their peers', counts who shares one, and blames nothing.

import math
from collections.abc import Callable, Mapping, Sequence
from enum import StrEnum
from statistics import median

from wowperf.domain.base import Frozen
from wowperf.lab.cycle import shared, signs_of, silences
from wowperf.lab.cycle_model import Side
from wowperf.lab.cycle_rows import CycleRows
from wowperf.lab.figures import clock, percent_text
from wowperf.lab.kill_cut import Cut
from wowperf.lab.measures import Part, Unit
from wowperf.lab.moments import in_steps
from wowperf.lab.nights import Night
from wowperf.lab.placement import (
    FURTHER_YARDS,
    LEAST_HALF,
    LEAST_PEERS,
    LEAST_PULLS,
    RUNNING_YARDS,
    SECOND_MS,
    WINDOW_MS,
    Moment,
    Way,
    by_way,
    can_tell,
    is_shared,
    moments_of,
    tenth_from_the_top,
    yards_over,
)
from wowperf.lab.placement_rows import LOST_SECONDS, PLACED_SECONDS, PlacementRows, Step, paces_of
from wowperf.lab.player_measures import Alive, Seat, Span, time_over
from wowperf.lab.player_rows import PlayerRows
from wowperf.lab.readings import PhaseName, Reading, key_of

UNPLACED_MOST = 1 / 3
"""A silence with more than this share of it unplaced is not split."""

WAY_PULLS = 3
"""A point of the raider's usual way is the middle of so many pulls at least."""

MAP_MARGIN_YARDS = 2
MAP_LEAST_YARDS = 24
"""The narrowest frame drawn, so that the bar of `SCALE_YARDS` fits in it."""

SCALE_YARDS = 10
YARD_PX = 7
"""How large a yard is drawn, at most: the page may be narrower."""


class Spot(Frozen):
    """A place on a map, in yards from the frame's left and top."""

    left: float
    top: float


class RunMap(Frozen):
    """The raider's usual way through a moment, one place a second, and where each peer stands
    as it ends. The frame is in yards; `scale` is how wide `scale_yards` is, in percent of it."""

    width: float
    height: float
    width_px: int
    scale: float
    way: tuple[Spot, ...]
    peers: tuple[Spot, ...]
    scale_yards: int = SCALE_YARDS


class MomentRow(Frozen):
    """A stretch in which the raider runs beyond their peers. `yards` is theirs on each night,
    the page's own last, None on one with too few pulls. `silent` and `peers_silent` are seconds
    of it without a cast. `mates` is how many of the raid run apart from their own peers then."""

    clock: str
    seconds: int
    phase: PhaseName
    yards: tuple[str | None, ...]
    peers_middle: str
    peers_most: str
    peers_count: int
    silent: str
    peers_silent: str
    mates: int
    map: RunMap | None


class RunFooting(StrEnum):
    """Whether the page can say where the raider runs more than their peers, and why not."""

    READ = "read"
    NO_KILL = "no_kill"
    FEW_PEERS = "few_peers"
    FEW_PULLS = "few_pulls"
    UNTOLD = "untold"
    """Enough of both on the night, and no window with enough of both."""


class PlacementBlock(Frozen):
    """`is_split` says that the silence of the page's night has places enough to be cut in two,
    and `unplaced` is the share of it that has none, None where there is no silence."""

    running: Reading
    standing: Reading
    is_split: bool
    unplaced: str | None
    footing: RunFooting
    moments: tuple[MomentRow, ...]
    running_yards: str = f"{RUNNING_YARDS:g}".replace(".", ",")
    lost_seconds: int = LOST_SECONDS
    placed_seconds: int = PLACED_SECONDS
    window_seconds: int = WINDOW_MS // SECOND_MS
    further_yards: int = FURTHER_YARDS
    least_peers: int = LEAST_PEERS
    least_half: int = LEAST_HALF

    @property
    def readings(self) -> tuple[Reading, ...]:
        """Every figure of the block that a note can follow, in its order."""
        return self.running, self.standing


class _Silences:
    """Each player's silences, cut by what they were doing. A night of the raider's, or a peer,
    with too much of it unplaced is not split."""

    def __init__(self, rows: PlayerRows, cycle: CycleRows, placed: PlacementRows) -> None:
        signs = signs_of(cycle.casts)
        self.whole: dict[Seat, list[Span]] = {}
        self.ways: dict[Seat, dict[Way, list[Span]]] = {}
        for each in (*rows.ours, *rows.peers):
            self.whole[each.seat] = silences(signs.get(each.seat, ()), each.alive_ms)
            self.ways[each.seat] = by_way(
                self.whole[each.seat], paces_of(placed.steps.get(each.seat, ()))
            )
        self.nights: dict[str, list[Seat]] = {}
        for each in rows.ours:
            self.nights.setdefault(each.seat[0], []).append(each.seat)

    def unplaced(self, seats: Sequence[Seat]) -> float | None:
        """The share of the silence of `seats` that no place says anything of."""
        spent = sum(time_over(self.whole[seat]) for seat in seats)
        lost = sum(time_over(self.ways[seat][Way.UNPLACED]) for seat in seats)
        return lost / spent if spent else None

    def is_split(self, seats: Sequence[Seat]) -> bool:
        return (self.unplaced(seats) or 0) <= UNPLACED_MOST

    def reading(self, side: Side, way: Way, label: str) -> Reading:
        """As the page reads the whole silence, on the same time and at the same moments. The
        earlier nights are read at tonight's: with none of tonight's, they say nothing."""
        last = side.nights[-1].report_code
        kept = {
            night for night, seats in self.nights.items()
            if self.is_split(seats) and self.is_split(self.nights[last])
        }

        def figure(each: Alive, cut: Cut | None) -> Part | None:
            is_told = each.seat[0] in kept if cut is None else self.is_split([each.seat])
            if not is_told:
                return None
            lived = each.alive_ms if cut is None else cut.lived(each.alive_ms)
            return Part(time_over(self.ways[each.seat][way], cut), lived)

        return side.read(
            key_of("silent", way.value), label, Unit.PERCENT, figure,
            seen=lambda each: (each.alive_ms, in_steps(self.ways[each.seat][way])),
        )


def _map_of(way: Sequence[tuple[float, float]], peers: Sequence[tuple[float, float]]) -> RunMap:
    """The smallest frame that holds everything, a margin around it. The log's y goes up, the
    page's down."""
    across = [x for x, _ in (*way, *peers)]
    along = [y for _, y in (*way, *peers)]

    def frame(values: Sequence[float]) -> tuple[float, float]:
        size = max(max(values) - min(values) + 2 * MAP_MARGIN_YARDS, MAP_LEAST_YARDS)
        return (max(values) + min(values) - size) / 2, size

    left, width = frame(across)
    bottom, height = frame(along)

    def spots(places: Sequence[tuple[float, float]]) -> tuple[Spot, ...]:
        return tuple(
            Spot(left=round(x - left, 1), top=round(bottom + height - y, 1)) for x, y in places
        )

    return RunMap(
        width=round(width, 1), height=round(height, 1), width_px=math.ceil(width * YARD_PX),
        scale=round(100 * SCALE_YARDS / width, 1), way=spots(way), peers=spots(peers),
    )


class _Moments:
    """What the page says of each moment, from the raider's runs and their peers'."""

    def __init__(
        self, rows: PlayerRows, placed: PlacementRows, nights: Sequence[Night],
        silent: Mapping[Seat, Sequence[Span]],
    ) -> None:
        peers = {each.seat for each in rows.peers}
        self.nights, self.silent, self.others = nights, silent, placed.others
        self.steps = placed.steps
        self.peers = [run for run in placed.runs if run.seat in peers]
        self.ours = [run for run in placed.runs if run.seat not in peers]
        self.mine = [run for run in self.ours if run.seat[0] == nights[-1].report_code]
        self.starts = {(run.seat, run.phase_id, run.window): run.at_ms for run in placed.runs}

    def _span(self, seat: Seat, moment: Moment) -> Span:
        """When it is in the pull of a player who lived it whole, and so in one go."""
        start_ms = self.starts[seat, moment.phase_id, moment.first]
        return start_ms, start_ms + (moment.last - moment.first + 1) * WINDOW_MS

    def _quiet(self, seat: Seat, moment: Moment) -> float:
        """Seconds of it without a cast."""
        return time_over(shared(self.silent[seat], [self._span(seat, moment)])) / SECOND_MS

    def _seconds(self, seat: Seat, moment: Moment) -> range:
        """The seconds of the pull that start in it."""
        start_ms, end_ms = self._span(seat, moment)
        return range(-(-start_ms // SECOND_MS), -(-end_ms // SECOND_MS))

    def _map(
        self, moment: Moment, mine: Sequence[Seat], peers: Sequence[Seat]
    ) -> RunMap | None:
        at: dict[Seat, dict[int, Step]] = {
            seat: {step.second: step for step in self.steps.get(seat, ())}
            for seat in (*mine, *peers)
        }
        way = []
        for seconds in zip(*(self._seconds(seat, moment) for seat in mine), strict=True):
            here = [
                at[seat][second] for seat, second in zip(mine, seconds, strict=True)
                if second in at[seat]
            ]
            if len(here) >= WAY_PULLS:
                way.append((median(step.x for step in here), median(step.y for step in here)))
        ends = []
        for seat in peers:
            last = self._seconds(seat, moment)[-1]
            latest = [
                at[seat][second] for second in range(last, last - LOST_SECONDS, -1)
                if second in at[seat]
            ]
            if latest:
                ends.append((latest[0].x, latest[0].y))
        return _map_of(way, ends) if way else None

    def row(self, moment: Moment, name: Callable[[int | None], PhaseName]) -> MomentRow:
        mine, theirs = yards_over(self.mine, moment), yards_over(self.peers, moment)
        by_night = [
            [
                yards for seat, yards in yards_over(self.ours, moment).items()
                if seat[0] == night.report_code
            ]
            for night in self.nights
        ]
        peers = list(theirs.values())
        return MomentRow(
            clock=clock(median(self._span(seat, moment)[0] for seat in mine)),
            seconds=(moment.last - moment.first + 1) * WINDOW_MS // SECOND_MS,
            phase=name(moment.phase_id),
            yards=tuple(
                f"{median(found):.0f}" if len(found) >= LEAST_PULLS else None
                for found in by_night
            ),
            peers_middle=f"{median(peers):.0f}",
            peers_most=f"{tenth_from_the_top(peers):.0f}",
            peers_count=len(peers),
            silent=percent_text(median(self._quiet(seat, moment) for seat in mine)),
            peers_silent=percent_text(median(self._quiet(seat, moment) for seat in theirs)),
            mates=sum(is_shared(moment, others) for others in self.others),
            map=self._map(moment, sorted(mine), sorted(theirs)),
        )


def _footing(rows: PlayerRows, pulls: int, is_told: bool) -> RunFooting:
    if not rows.kills:
        return RunFooting.NO_KILL
    if len(rows.peers) < LEAST_PEERS:
        return RunFooting.FEW_PEERS
    if pulls < 2 * LEAST_HALF:
        return RunFooting.FEW_PULLS
    return RunFooting.READ if is_told else RunFooting.UNTOLD


def build_placement(
    rows: PlayerRows, placed: PlacementRows, cycle: CycleRows, nights: Sequence[Night],
    phases: Mapping[int, str],
) -> PlacementBlock:
    """The block on how the raider moves. `nights` are those the page has a column for."""
    cut = _Silences(rows, cycle, placed)
    side = Side(rows.ours, rows.peers, nights)
    tonight = [each.seat for each in side.tonight]
    unplaced = cut.unplaced(tonight)
    moments = _Moments(rows, placed, nights, cut.whole)

    def name(phase_id: int | None) -> PhaseName:
        return PhaseName(
            phase_id=phase_id, name=None if phase_id is None else phases.get(phase_id),
            is_whole=not phases,
        )

    return PlacementBlock(
        running=cut.reading(side, Way.RUNNING, "Temps en vie sans lancer, en courant"),
        standing=cut.reading(side, Way.STANDING, "Temps en vie sans lancer, à l'arrêt"),
        is_split=cut.is_split(tonight),
        unplaced=None if unplaced is None else f"{percent_text(100 * unplaced)} %",
        footing=_footing(rows, len(tonight), can_tell(moments.mine, moments.peers)),
        moments=tuple(
            moments.row(moment, name) for moment in moments_of(moments.mine, moments.peers)
        ),
    )

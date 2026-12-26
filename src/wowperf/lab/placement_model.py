# ABOUTME: The view model of how a raider moves, in French: silent running or standing, runs, leaps.
# ABOUTME: Pure. It says what a moment is tied to and counts who shares it, and blames nothing.

import math
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from enum import StrEnum
from statistics import median
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.cycle import shared, signs_of, silences
from wowperf.lab.cycle_model import Side
from wowperf.lab.cycle_rows import CycleRows
from wowperf.lab.figures import clock, percent_text
from wowperf.lab.kill_cut import Cut
from wowperf.lab.measures import Part, PullKey, Unit
from wowperf.lab.moments import in_steps
from wowperf.lab.nights import Night
from wowperf.lab.placement import (
    FURTHER_YARDS,
    LEAP_YARDS,
    LEAST_HALF,
    LEAST_PEERS,
    LEAST_PULLS,
    RUNNING_YARDS,
    SAME_PLACE_YARDS,
    SECOND_MS,
    SEEN_LEAST,
    WINDOW_MS,
    Event,
    Moment,
    Place,
    Run,
    Way,
    alike,
    by_way,
    can_tell,
    common_place,
    held_in,
    is_shared,
    leaps_of,
    moments_of,
    near,
    seen_in,
    tenth_from_the_top,
    yards_over,
)
from wowperf.lab.placement_rows import (
    LOST_SECONDS,
    PLACED_SECONDS,
    PlacementRows,
    Seen,
    Step,
    paces_of,
)
from wowperf.lab.player_measures import Alive, Dealt, Seat, Span, time_over
from wowperf.lab.player_rows import PlayerRows, shared_names
from wowperf.lab.readings import PhaseName, Reading, TargetKind, key_of, pull_of

UNPLACED_MOST = 1 / 3
"""A silence with more than this share of it unplaced is not split."""

WAY_PULLS = 3
"""A point of the raider's usual way is the middle of so many pulls at least."""

MAP_MARGIN_YARDS = 2
MAP_AROUND_YARDS = 20
"""A peer further than this from the raider's way and the bosses is counted, not drawn: on the
other side of a room of two hundred yards, they would leave nothing to see of the way."""

MAP_LEAST_YARDS = 24
"""The narrowest frame drawn, so that the bar of `SCALE_YARDS` fits in it."""

AROUND_MS = 10_000
"""Whom a raider fights, and where a boss strikes, is read on so long around a moment."""

THROWN_MS = 2_000
"""What strikes a player as they leap is read from so long before that second to its end: a
place is the middle of a second's rows, and a throw takes a moment to move them."""

LEAP_AROUND = 2
"""A leap is drawn from so many seconds before its own to as many after."""

DOT_SHARE = 1 / 70
"""How large a dot is, as a share of the frame's width, so that a wide map keeps them visible."""

DOT_LEAST_YARDS = 0.6

SCALE_YARDS = 10
YARD_PX = 9
"""How large a yard is drawn, at most: the page may be narrower."""


class Spot(Frozen):
    """A place on a map, in yards from the frame's left and top. `by_leap` says that the raider
    came to it in one leap or throw."""

    left: float
    top: float
    by_leap: bool = False


class BossMark(Frozen):
    """Where a boss strikes on most of the pulls drawn, in percent of the frame."""

    name: str | None
    left: float
    top: float


class RunMap(Frozen):
    """The raider's usual way through a moment, one place a second, where each peer stands as
    it ends, and where the bosses strike. The frame is in yards; `scale` is how wide
    `scale_yards` is, in percent of it, and `far` how many peers are out of it. It is drawn on
    `pulls` of the raider's `of_pulls`, those whose bosses strike at the places marked."""

    width: float
    height: float
    width_px: int
    scale: float
    dot: float
    way: tuple[Spot, ...]
    peers: tuple[Spot, ...]
    far: int
    bosses: tuple[BossMark, ...]
    pulls: int
    of_pulls: int
    scale_yards: int = SCALE_YARDS

    @property
    def steps(self) -> tuple[tuple[Spot, Spot], ...]:
        """Each second of the way, from its place to the next."""
        return tuple(zip(self.way, self.way[1:], strict=False))


class Named(Frozen):
    """An ability by its name, and the id its tooltip is under."""

    name: str
    ability_id: int


class Around(Frozen):
    """What surrounds a moment: `cast` is what the enemies cast in it, and `before` and `after`
    whom the raider fights just then, None where their pulls do not agree."""

    cast: tuple[Named, ...]
    before: TargetKind | None
    after: TargetKind | None


class MovedRow(Frozen):
    """A moment in which the raider moves unlike their peers. `mates` is how many of the raid
    are apart from their own peers in the same way."""

    at_ms: float
    clock: str
    phase: PhaseName
    around: Around
    mates: int
    map: RunMap | None


class LeapRow(MovedRow):
    """One in which the raider leaps, or is thrown, and few of their peers. `leaps` is on how
    many of their pulls on each night, the page's own last, None on one with too few. `hits` is
    what strikes them as they do, and `yards` how far it takes them in a second."""

    leaps: tuple[str | None, ...]
    peers_leaps: str
    yards: str
    hits: tuple[Named, ...]


class MomentRow(MovedRow):
    """One in which the raider runs beyond their peers. `yards` is theirs on each night,
    the page's own last, None on one with too few pulls. `silent` and `peers_silent` are seconds
    of it without a cast."""

    seconds: int
    yards: tuple[str | None, ...]
    peers_middle: str
    peers_most: str
    peers_count: int
    silent: str
    peers_silent: str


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
    and `unplaced` is the share of it that has none, None where there is no silence. `is_tank`
    says that the peers of a moment are those the same enemy strikes."""

    running: Reading
    standing: Reading
    is_split: bool
    unplaced: str | None
    footing: RunFooting
    is_tank: bool
    moments: tuple[MomentRow, ...]
    leaps: tuple[LeapRow, ...]
    running_yards: str = f"{RUNNING_YARDS:g}".replace(".", ",")
    lost_seconds: int = LOST_SECONDS
    placed_seconds: int = PLACED_SECONDS
    window_seconds: int = WINDOW_MS // SECOND_MS
    further_yards: int = FURTHER_YARDS
    least_peers: int = LEAST_PEERS
    least_half: int = LEAST_HALF
    leap_yards: int = LEAP_YARDS
    leap_around: int = LEAP_AROUND
    around_seconds: int = AROUND_MS // SECOND_MS
    same_place_yards: int = SAME_PLACE_YARDS

    @property
    def readings(self) -> tuple[Reading, ...]:
        """Every figure of the block that a note can follow, in its order."""
        return self.running, self.standing

    @property
    def ability_ids(self) -> frozenset[int]:
        """The abilities the block names."""
        rows: list[MovedRow] = [*self.moments, *self.leaps]
        return frozenset(
            each.ability_id for names in (
                *(row.around.cast for row in rows), *(row.hits for row in self.leaps)
            ) for each in names
        )

    @property
    def drawn(self) -> tuple[MovedRow, ...]:
        """The moments of both kinds that have a map, by when they come."""
        rows: list[MovedRow] = [*self.moments, *self.leaps]
        return tuple(
            sorted((row for row in rows if row.map is not None), key=lambda row: row.at_ms)
        )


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


class _Drawn(NamedTuple):
    """What a map is drawn from, in the log's yards."""

    way: Sequence[tuple[Place, bool]]
    peers: Sequence[Place]
    bosses: Mapping[int, Place]
    pulls: int
    of_pulls: int


def _map_of(drawn: _Drawn, names: Mapping[int, str | None]) -> RunMap:
    """The smallest frame that holds the way, the bosses and the peers not too far from them, a
    margin around it. The log's y goes up, the page's down."""
    ours = [*(place for place, _ in drawn.way), *drawn.bosses.values()]
    peers = [
        peer for peer in drawn.peers
        if all(
            min(place[axis] for place in ours) - MAP_AROUND_YARDS <= peer[axis]
            <= max(place[axis] for place in ours) + MAP_AROUND_YARDS
            for axis in (0, 1)
        )
    ]
    places = [*ours, *peers]

    def frame(values: Sequence[float]) -> tuple[float, float]:
        size = max(max(values) - min(values) + 2 * MAP_MARGIN_YARDS, MAP_LEAST_YARDS)
        return (max(values) + min(values) - size) / 2, size

    left, width = frame([x for x, _ in places])
    bottom, height = frame([y for _, y in places])

    def spot(place: Place, by_leap: bool = False) -> Spot:
        return Spot(
            left=round(place[0] - left, 1), top=round(bottom + height - place[1], 1),
            by_leap=by_leap,
        )

    return RunMap(
        width=round(width, 1), height=round(height, 1), width_px=math.ceil(width * YARD_PX),
        scale=round(100 * SCALE_YARDS / width, 1),
        dot=round(max(DOT_LEAST_YARDS, width * DOT_SHARE), 2),
        way=tuple(spot(place, by_leap) for place, by_leap in drawn.way),
        peers=tuple(spot(place) for place in peers), far=len(drawn.peers) - len(peers),
        bosses=tuple(
            BossMark(
                name=names.get(game_id), left=round(100 * (x - left) / width, 1),
                top=round(100 * (bottom + height - y) / height, 1),
            )
            for game_id, (x, y) in sorted(drawn.bosses.items())
        ),
        pulls=drawn.pulls, of_pulls=drawn.of_pulls,
    )


def _agreed(found: Sequence[int | None]) -> int | None:
    """What enough of the pulls say, None where they do not agree."""
    counts = Counter(each for each in found if each is not None)
    most = max(counts, key=lambda each: (counts[each], each), default=None)
    return most if most is not None and counts[most] >= SEEN_LEAST * len(found) else None


class _Moments:
    """What the page says of each moment, from the raider's pulls and their peers'."""

    def __init__(
        self, rows: PlayerRows, placed: PlacementRows, nights: Sequence[Night],
        silent: Mapping[Seat, Sequence[Span]], phases: Mapping[int, str],
    ) -> None:
        self.rows, self.placed, self.nights = rows, placed, nights
        self.silent, self.phases = silent, phases
        peers = {each.seat for each in rows.peers}
        ours = [run for run in placed.runs if run.seat not in peers]
        self.mine, self.peers, self.ours = alike(
            [run for run in ours if run.seat[0] == nights[-1].report_code],
            [run for run in placed.runs if run.seat in peers], ours,
        )
        self.at = {(run.seat, run.phase_id, run.window): run for run in placed.runs}
        self.enemies = {**rows.enemies, **placed.enemies}
        self.shared = shared_names(self.enemies)
        self.dealt: dict[Seat, list[Dealt]] = {}
        for hit in rows.dealt:
            self.dealt.setdefault(hit.seat, []).append(hit)

    def _span(self, seat: Seat, moment: Moment) -> Span:
        """When it is in the pull of a player who lived it whole, and so in one go."""
        start_ms = self.at[seat, moment.phase_id, moment.first].at_ms
        return start_ms, start_ms + (moment.last - moment.first + 1) * WINDOW_MS

    def _quiet(self, seat: Seat, moment: Moment) -> float:
        """Seconds of it without a cast."""
        return time_over(shared(self.silent[seat], [self._span(seat, moment)])) / SECOND_MS

    def _seconds(self, seat: Seat, moment: Moment) -> range:
        """The seconds of the pull that start in it."""
        start_ms, end_ms = self._span(seat, moment)
        return range(-(-start_ms // SECOND_MS), -(-end_ms // SECOND_MS))

    def _bosses(self, seat: Seat, moment: Moment) -> dict[int, Place]:
        """Where each boss of the player's pull strikes at the hit nearest the moment, the
        latest of several in it."""
        start_ms, end_ms = self._span(seat, moment)
        found: dict[int, tuple[int, Place]] = {}
        for strike in self.placed.strikes.get(pull_of(seat), ()):
            away = max(start_ms - strike.at_ms, strike.at_ms - end_ms, 0)
            if away <= AROUND_MS and (
                strike.game_id not in found or away <= found[strike.game_id][0]
            ):
                found[strike.game_id] = away, (strike.x, strike.y)
        return {game_id: place for game_id, (_, place) in found.items()}

    def _map(
        self, moment: Moment, mine: Sequence[Seat], peers: Sequence[Seat],
        leapt: Mapping[Seat, int] | None = None,
    ) -> RunMap | None:
        """Drawn on the pulls and the kills whose bosses strike where they do on most of the
        raider's: a room taken from its other side is another map. A run is drawn from the second
        before it. `leapt` is the second the raider leaps in on each pull of a leap, which is
        drawn around that second, whenever it comes in the moment: the middle of leaps that do
        not come together would show none."""
        struck = {seat: self._bosses(seat, moment) for seat in (*mine, *peers)}
        marks = {
            game_id: place
            for game_id in sorted({each for seat in mine for each in struck[seat]})
            if (place := common_place(
                [struck[seat][game_id] for seat in mine if game_id in struck[seat]]
            ))
        }

        def kept(seats: Sequence[Seat]) -> list[Seat]:
            return [
                seat for seat in seats
                if all(
                    near(place, marks[game_id]) for game_id, place in struck[seat].items()
                    if game_id in marks
                )
            ]

        own, others = kept(mine), kept(peers)
        at: dict[Seat, dict[int, Step]] = {
            seat: {step.second: step for step in self.placed.steps.get(seat, ())}
            for seat in (*own, *others)
        }

        def seconds_of(seat: Seat) -> range:
            if leapt is not None:
                return range(leapt[seat] - LEAP_AROUND, leapt[seat] + LEAP_AROUND + 1)
            inside = self._seconds(seat, moment)
            return range(inside[0] - 1, inside[-1] + 1)

        places: dict[int, Place] = {}
        for index, seconds in enumerate(zip(*map(seconds_of, own), strict=True)):
            here = [
                at[seat][second] for seat, second in zip(own, seconds, strict=True)
                if second in at[seat]
            ]
            if len(here) >= WAY_PULLS:
                places[index] = median(step.x for step in here), median(step.y for step in here)
        way = [
            (place, index - 1 in places and (
                (leapt is not None and index == LEAP_AROUND)
                or math.dist(place, places[index - 1]) >= LEAP_YARDS
            ))
            for index, place in places.items()
        ]
        # How far into the moment the raider's way ends, which is where the peers are looked for.
        ends_at = median(
            seconds_of(seat)[-1] - self._seconds(seat, moment)[0] for seat in mine
        )
        ends = []
        for seat in others:
            last = self._seconds(seat, moment)[0] + round(ends_at)
            latest = [
                at[seat][second] for second in range(last, last - LOST_SECONDS, -1)
                if second in at[seat]
            ]
            if latest:
                ends.append((latest[0].x, latest[0].y))
        if not way:
            return None
        return _map_of(
            _Drawn(way, ends, marks, len(own), len(mine)),
            {game_id: enemy.name for game_id, enemy in self.enemies.items()},
        )

    def _seen(
        self, abilities: Mapping[str, Seen], spans: Mapping[PullKey, Span]
    ) -> tuple[Named, ...]:
        events: Iterable[Event] = (
            (pull, name, at_ms) for name, seen in abilities.items() for pull, at_ms in seen.at
        )
        return tuple(
            Named(name=name, ability_id=abilities[name].ability_id)
            for name in seen_in(events, spans)
        )

    def _dealt_most(self, seat: Seat, phase_id: int | None, span: Span) -> int | None:
        """The enemy that takes most of the player's damage in a stretch of a phase."""
        found: Counter[int] = Counter()
        for hit in self.dealt.get(seat, ()):
            if hit.phase_id == phase_id and span[0] <= hit.in_phase_ms < span[1]:
                found[hit.game_id] += hit.damage
        return max(found, key=lambda enemy: (found[enemy], enemy), default=None)

    def _fought(self, moment: Moment, stretches: Mapping[Seat, Span]) -> TargetKind | None:
        """Whom the raider fights in a stretch of each of their pulls: who strikes them for a
        tank, and whom they strike for the others, but the healers."""
        if self.rows.role == "healer":
            return None
        found = []
        for seat, (start_ms, end_ms) in stretches.items():
            if self.rows.role == "tank":
                found.append(held_in(self.placed.swings.get(seat, ()), start_ms, end_ms))
            else:
                # Damage is known by how far into the phase it was dealt.
                into = moment.first * WINDOW_MS - self._span(seat, moment)[0]
                found.append(
                    self._dealt_most(seat, moment.phase_id, (start_ms + into, end_ms + into))
                )
        game_id = _agreed(found)
        if game_id is None:
            return None
        enemy = self.enemies[game_id]
        return TargetKind(
            game_id=game_id, name=enemy.name, is_boss=enemy.is_boss,
            shares_name=enemy.name in self.shared,
        )

    def _by_night(self, moment: Moment) -> list[dict[Seat, float]]:
        """The raider's yards over it, by night and pull."""
        found = yards_over(self.ours, moment)
        return [
            {seat: yards for seat, yards in found.items() if seat[0] == night.report_code}
            for night in self.nights
        ]

    def _phase(self, moment: Moment) -> PhaseName:
        phase_id = moment.phase_id
        return PhaseName(
            phase_id=phase_id, name=None if phase_id is None else self.phases.get(phase_id),
            is_whole=not self.phases,
        )

    def _around(
        self, moment: Moment, lived: Iterable[Seat], spans: Mapping[Seat, Span]
    ) -> Around:
        """`lived` are the pulls that lived the moment, and `spans` when the raider moved on
        each: the moment, or a leap's second on those where they leapt."""
        return Around(
            cast=self._seen(
                self.placed.casts, {pull_of(seat): self._span(seat, moment) for seat in lived}
            ),
            before=self._fought(
                moment, {seat: (start - AROUND_MS, start) for seat, (start, _) in spans.items()}
            ),
            after=self._fought(
                moment, {seat: (end, end + AROUND_MS) for seat, (_, end) in spans.items()}
            ),
        )

    def run(self, moment: Moment) -> MomentRow:
        mine, theirs = yards_over(self.mine, moment), yards_over(self.peers, moment)
        peers = list(theirs.values())
        at_ms = median(self._span(seat, moment)[0] for seat in mine)
        return MomentRow(
            at_ms=at_ms, clock=clock(at_ms), phase=self._phase(moment),
            around=self._around(
                moment, mine, {seat: self._span(seat, moment) for seat in sorted(mine)}
            ),
            seconds=(moment.last - moment.first + 1) * WINDOW_MS // SECOND_MS,
            yards=tuple(
                f"{median(found.values()):.0f}" if len(found) >= LEAST_PULLS else None
                for found in self._by_night(moment)
            ),
            peers_middle=f"{median(peers):.0f}",
            peers_most=f"{tenth_from_the_top(peers):.0f}",
            peers_count=len(peers),
            silent=percent_text(median(self._quiet(seat, moment) for seat in mine)),
            peers_silent=percent_text(median(self._quiet(seat, moment) for seat in theirs)),
            mates=sum(is_shared(moment, others.runs) for others in self.placed.others),
            map=self._map(moment, sorted(mine), sorted(theirs)),
        )

    def leap(self, moment: Moment, runs: Sequence[Moment]) -> LeapRow:
        """`runs` are the moments that have a row and a map of their own: one that holds this
        leap draws it already."""
        mine, theirs = sorted(yards_over(self.mine, moment)), yards_over(self.peers, moment)

        def run_of(seat: Seat) -> Run:
            return self.at[seat, moment.phase_id, moment.first]

        def out_of(seats: Iterable[Seat]) -> str:
            leapt = [run_of(seat).has_leap for seat in seats]
            return f"{sum(leapt)} sur {len(leapt)}"

        leapt = [run_of(seat) for seat in mine if run_of(seat).has_leap]
        at_ms = median(run.fastest_at * SECOND_MS for run in leapt)
        return LeapRow(
            at_ms=at_ms, clock=clock(at_ms), phase=self._phase(moment),
            around=self._around(moment, mine, {
                run.seat: (run.fastest_at * SECOND_MS, (run.fastest_at + 1) * SECOND_MS)
                for run in leapt
            }),
            leaps=tuple(
                out_of(found) if len(found) >= LEAST_PULLS else None
                for found in self._by_night(moment)
            ),
            peers_leaps=out_of(theirs),
            yards=f"{median(run.fastest for run in leapt):.0f}",
            hits=self._seen(
                self.placed.hits,
                {
                    pull_of(run.seat): (
                        run.fastest_at * SECOND_MS - THROWN_MS, (run.fastest_at + 1) * SECOND_MS
                    )
                    for run in leapt
                },
            ),
            mates=sum(is_shared(moment, others.leaps) for others in self.placed.others),
            map=None if is_shared(moment, runs) else self._map(
                moment, [run.seat for run in leapt], sorted(theirs),
                {run.seat: run.fastest_at for run in leapt},
            ),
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
    moments = _Moments(rows, placed, nights, cut.whole, phases)
    runs = moments_of(moments.mine, moments.peers)
    return PlacementBlock(
        running=cut.reading(side, Way.RUNNING, "Temps en vie sans lancer, en courant"),
        standing=cut.reading(side, Way.STANDING, "Temps en vie sans lancer, à l'arrêt"),
        is_split=cut.is_split(tonight),
        unplaced=None if unplaced is None else f"{percent_text(100 * unplaced)} %",
        footing=_footing(rows, len(tonight), can_tell(moments.mine, moments.peers)),
        is_tank=rows.role == "tank",
        moments=tuple(moments.run(moment) for moment in runs),
        leaps=tuple(
            moments.leap(moment, runs) for moment in leaps_of(moments.mine, moments.peers)
        ),
    )

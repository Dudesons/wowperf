# ABOUTME: The boss's life as the night page draws it: its curve, its key moments and its adds.
# ABOUTME: Pure: every figure written out and every coordinate computed; the template words them.

import math
from collections.abc import Mapping, Sequence
from statistics import median

from wowperf.domain.base import Frozen
from wowperf.lab.boss_life import (
    IN_TIME,
    LEAST_PULLS,
    MOST_KILLS,
    OFF_POINTS,
    STATED_AT_MOST,
    STEP_MS,
    STILL_MS,
    STILL_POINTS,
    AddCopy,
    AddKind,
    AddSide,
    AddWave,
    BossLives,
    LifeState,
    Moment,
    NightLives,
    PullLife,
    adds_that_matter,
    median_line,
    still_stretches,
)
from wowperf.lab.figures import Spread, clock, percent_text, seconds_text, share, spread
from wowperf.lab.glossary import Glossary
from wowperf.lab.night_model import (
    RULE_GAP_PERMILLE,
    RULE_PX,
    NightPage,
    PullRow,
    Tick,
    at_left,
    lanes,
    ticks,
)
from wowperf.lab.nights import Night
from wowperf.lab.reach import Outcome
from wowperf.lab.spell_facts import Mob, mob_tips

LEVEL_POINTS = 10
"""The curve's scale is marked every so many points, and its foot stands on one of them."""


class LifeRules(Frozen):
    """The section's rules, as the page states them."""

    step_seconds: int
    off_points: int
    least_pulls: int
    taken_percent: int
    still_seconds: int
    still_points: str
    in_time_percent: int
    kills_percent: int


LIFE_RULES = LifeRules(
    step_seconds=STEP_MS // 1000,
    off_points=OFF_POINTS,
    least_pulls=LEAST_PULLS,
    taken_percent=100 - STATED_AT_MOST,
    still_seconds=STILL_MS // 1000,
    still_points=percent_text(STILL_POINTS),
    in_time_percent=round(100 * IN_TIME),
    kills_percent=round(100 * MOST_KILLS),
)


class LifeRows(Frozen):
    """What the section reads: the boss's life on the night and the one before it, the page's
    own last, and on the kills beside them; and every add of that night and of those kills."""

    nights: tuple[Night, ...]
    lives: BossLives
    adds: tuple[AddCopy, ...] = ()


class Level(Frozen):
    top: float
    percent: int


class PullCurve(Frozen):
    """One pull's life up to its loss, or its end where it has none, and the mark it ends on."""

    attempt: int
    outcome: Outcome
    link: str
    points: str
    left: float
    top: float
    clock: str
    percent: str
    tip_id: str


class NightAt(Frozen):
    """The median life of a night's pulls still going at a moment, and how many they are."""

    percent: str
    pulls: int


class LifeStrip(Frozen):
    """One step of the curve: its hover strip, and what its tooltip says."""

    tip_id: str
    left: float
    width: float
    clock: str
    ours: NightAt | None
    before: NightAt | None
    kills: Spread | None


class PhaseRule(Frozen):
    """Where a phase opens, at the median of our pulls that opened it. `top` is where its name
    stands above the curve, in pixels."""

    name: str
    left: float
    top: int


class Curve(Frozen):
    """The curve, every coordinate in a 100 by 100 box. `band` runs along the highest kills and
    back along the lowest; it and `kills` are empty without kills, `before` without a night.
    `rule_height` is that of the names of the phases above it, in pixels."""

    ticks: tuple[Tick, ...]
    levels: tuple[Level, ...]
    rules: tuple[PhaseRule, ...]
    rule_height: int
    band: str
    kills: str
    before: str
    ours: str
    pulls: tuple[PullCurve, ...]
    strips: tuple[LifeStrip, ...]


class StillText(Frozen):
    start: str
    end: str


class KeyMoment(Frozen):
    """The opening of a phase. `within` counts our pulls at or below the highest kill, None
    where either side has none."""

    phase: str
    ours_opening: str | None
    kills_opening: str | None
    ours: NightAt | None
    before: NightAt | None
    kills: Spread | None
    within: int | None


class SideCell(Frozen):
    """One side of a wave: `killed` in time out of those `judged`, all None where none is."""

    took: str | None
    killed: int | None = None
    judged: int | None = None
    percent: int | None = None


class WaveRow(Frozen):
    wave: int
    arrived: int
    ours: SideCell
    kills: SideCell
    limit: str | None
    standing: int
    left: str | None


class AddTable(Frozen):
    game_id: int
    name: str | None
    shares_name: bool
    waves: tuple[WaveRow, ...]


class BossLifeView(Frozen):
    """The section. Below `LifeState.READ` it has its state alone. `kills` is how many kills it
    is read against, none where they are too few, and `unread_kills` how many more are near us and
    left out because their life is not read. `before` is the night before ours where a life of it
    is read, and `unread_before` that night where none is; both are None on a first night."""

    state: LifeState
    night: Night
    before: Night | None = None
    unread_before: Night | None = None
    pulls: int = 0
    unproven: int = 0
    unsized: int = 0
    kills: int = 0
    unread_kills: int = 0
    curve: Curve | None = None
    still: tuple[StillText, ...] = ()
    moments: tuple[KeyMoment, ...] = ()
    adds: tuple[AddTable, ...] = ()
    mobs: dict[int, Mob] = {}


def _points(line: Sequence[tuple[float, float]]) -> str:
    return " ".join(f"{left:g},{top:g}" for left, top in line)


class _Box:
    """The curve's box: time runs across to `axis_ms`, and the life down from 100 % to `foot`."""

    def __init__(self, axis_ms: int, lowest: float) -> None:
        self.axis_ms = axis_ms
        self.foot = min(LEVEL_POINTS * math.floor(lowest / LEVEL_POINTS), 100 - LEVEL_POINTS)

    def top(self, left: float) -> float:
        return round(100 * (100 - left) / (100 - self.foot), 2)

    def at(self, moment: Moment) -> tuple[float, float]:
        return at_left(moment.at_ms, self.axis_ms), self.top(moment.left)

    def line(self, lives: Sequence[float]) -> list[tuple[float, float]]:
        """The points of a life read every step. The caller cuts it where the axis ends."""
        return [self.at(Moment(step * STEP_MS, left)) for step, left in enumerate(lives)]

    def levels(self) -> tuple[Level, ...]:
        return tuple(
            Level(top=self.top(percent), percent=percent)
            for percent in range(100, self.foot - 1, -LEVEL_POINTS)
        )


def _night_at(line: Sequence[tuple[float, int]], step: int) -> NightAt | None:
    if step >= len(line):
        return None
    left, pulls = line[step]
    return NightAt(percent=percent_text(left), pulls=pulls)


def _outcome(row: PullRow) -> Outcome:
    if row.kill:
        return Outcome.KILL
    return Outcome.RESET if row.lost_clock is None else Outcome.LOST


def _pull_curve(box: _Box, row: PullRow, life: PullLife) -> PullCurve:
    left, top = box.at(life.end)
    return PullCurve(
        attempt=row.attempt, outcome=_outcome(row), link=row.link,
        points=_points([*box.line(life.steps), (left, top)]),
        left=left, top=top, clock=clock(life.end.at_ms), percent=percent_text(life.end.left),
        tip_id=f"tip-life-pull-{row.attempt}",
    )


def _rules(
    pulls: Sequence[PullLife], phases: Mapping[int, str], axis_ms: int
) -> tuple[PhaseRule, ...]:
    """A rule for each phase a pull of ours opened past its start, the earliest first."""
    openings: dict[int, list[int]] = {}
    for pull in pulls:
        for phase_id, opened in pull.openings.items():
            if opened.at_ms > 0 and phase_id in phases:
                openings.setdefault(phase_id, []).append(opened.at_ms)
    in_order = sorted((median(found), phase_id) for phase_id, found in openings.items())
    lines = lanes([opened_ms for opened_ms, _ in in_order], RULE_GAP_PERMILLE, axis_ms)
    return tuple(
        PhaseRule(name=phases[phase_id], left=at_left(opened_ms, axis_ms), top=line * RULE_PX)
        for (opened_ms, phase_id), line in zip(in_order, lines, strict=True)
    )


def _curve(
    ours: Mapping[int, PullLife], before: Sequence[PullLife], kills: Sequence[PullLife],
    rows: Sequence[PullRow], phases: Mapping[int, str],
) -> Curve:
    pulls = list(ours.values())
    axis_ms = max(pull.end.at_ms for pull in pulls) or 1
    steps = math.ceil(axis_ms / STEP_MS)
    now = median_line(pulls)
    # The axis ends on our longest pull: the night before is cut there, so that the foot is read
    # on every point of it that is drawn.
    earlier = median_line(before)[: axis_ms // STEP_MS + 1]
    # Every kill is read for as long as all of them are going: past the end of the shortest, the
    # band would change hands.
    going = min((len(kill.steps) for kill in kills), default=0)
    theirs = [[kill.steps[step] for kill in kills] for step in range(min(steps, going))]
    box = _Box(
        axis_ms,
        min(
            *(pull.end.left for pull in pulls), *(left for left, _ in earlier),
            *(min(step) for step in theirs), 100.0,
        ),
    )
    highest = box.line([max(step) for step in theirs])
    lowest = box.line([min(step) for step in theirs])
    rules = _rules(pulls, phases, axis_ms)
    return Curve(
        ticks=ticks(axis_ms),
        levels=box.levels(),
        rules=rules,
        rule_height=max((rule.top for rule in rules), default=0) + RULE_PX,
        band=_points([*highest, *reversed(lowest)]),
        kills=_points(box.line([median(step) for step in theirs])),
        before=_points(box.line([left for left, _ in earlier])),
        ours=_points(box.line([left for left, _ in now])),
        pulls=tuple(
            _pull_curve(box, row, ours[row.fight_id]) for row in rows if row.fight_id in ours
        ),
        strips=tuple(
            LifeStrip(
                tip_id=f"tip-life-{step}",
                left=at_left(step * STEP_MS, axis_ms),
                width=round(
                    min(at_left(STEP_MS, axis_ms), 100 - at_left(step * STEP_MS, axis_ms)), 2
                ),
                clock=clock(step * STEP_MS),
                ours=_night_at(now, step),
                before=_night_at(earlier, step),
                kills=spread(theirs[step], percent_text) if step < len(theirs) else None,
            )
            for step in range(steps)
        ),
    )


def _opened(pulls: Sequence[PullLife], phase_id: int) -> list[Moment]:
    return [pull.openings[phase_id] for pull in pulls if phase_id in pull.openings]


def _over(moments: Sequence[Moment]) -> NightAt | None:
    if not moments:
        return None
    return NightAt(
        percent=percent_text(median(moment.left for moment in moments)), pulls=len(moments)
    )


def _when(moments: Sequence[Moment]) -> str | None:
    return clock(median(moment.at_ms for moment in moments)) if moments else None


def _moments(
    ours: Sequence[PullLife], before: Sequence[PullLife], kills: Sequence[PullLife],
    phases: Mapping[int, str],
) -> tuple[KeyMoment, ...]:
    """A row for each phase past the first that a pull of ours, tonight or the night before, or a
    kill opened."""
    rows = []
    for phase_id in sorted(phases)[1:]:
        mine, earlier, theirs = (_opened(pulls, phase_id) for pulls in (ours, before, kills))
        if not (mine or earlier or theirs):
            continue
        # The page prints tenths, and the rebuilt life is good to a tenth of a point at best.
        highest = max((round(moment.left, 1) for moment in theirs), default=None)
        rows.append(
            KeyMoment(
                phase=phases[phase_id],
                ours_opening=_when(mine), kills_opening=_when(theirs),
                ours=_over(mine), before=_over(earlier),
                kills=spread([moment.left for moment in theirs], percent_text),
                within=(
                    None if highest is None or not mine
                    else sum(round(moment.left, 1) <= highest for moment in mine)
                ),
            )
        )
    return tuple(rows)


def _seconds(ms: float | None) -> str | None:
    return None if ms is None else seconds_text(100 * round(ms / 100))


def _side(side: AddSide) -> SideCell:
    took = _seconds(side.took_ms)
    if side.in_time is None or not side.in_time.judged:
        return SideCell(took=took)
    killed, judged = side.in_time
    return SideCell(took=took, killed=killed, judged=judged, percent=share(killed, judged))


def _life_left(left: float | None) -> str | None:
    """The life of an add still standing, whole, and never written as none."""
    if left is None:
        return None
    return "moins de 1" if left < 1 else f"{left:.0f}"


def _wave(wave: AddWave) -> WaveRow:
    return WaveRow(
        wave=wave.wave, arrived=wave.ours.arrived, ours=_side(wave.ours),
        kills=_side(wave.kills), limit=_seconds(wave.limit_ms), standing=wave.standing,
        left=_life_left(wave.left),
    )


def _tables(kinds: Sequence[AddKind]) -> tuple[AddTable, ...]:
    names = [kind.name for kind in kinds]
    return tuple(
        AddTable(
            game_id=kind.game_id, name=kind.name,
            shares_name=kind.name is not None and names.count(kind.name) > 1,
            waves=tuple(_wave(wave) for wave in kind.waves),
        )
        for kind in kinds
    )


def build_boss_life(
    rows: LifeRows, page: NightPage, phases: Mapping[int, str], glossary: Glossary
) -> BossLifeView:
    """The section of `page`'s night. `phases` is what the raid calls each phase, by its id."""
    night, before = rows.nights[-1], rows.nights[-2] if len(rows.nights) > 1 else None
    lives: NightLives = rows.lives.nights[night.report_code]
    if lives.state is not LifeState.READ:
        return BossLifeView(state=lives.state, night=night)
    ours = {fight_id: life for (_, fight_id), life in lives.pulls.items()}
    earlier = (
        [] if before is None else list(rows.lives.nights[before.report_code].pulls.values())
    )
    kills = list(rows.lives.kills.values())
    curve = _curve(ours, earlier, kills, page.pulls, phases)
    longest = max(life.end.at_ms for life in ours.values())
    tables = _tables(
        adds_that_matter(
            [copy for copy in rows.adds if copy.pull in lives.pulls],
            [copy for copy in rows.adds if copy.pull in rows.lives.kills],
            len(kills),
        )
    )
    return BossLifeView(
        state=lives.state, night=night, before=before if earlier else None,
        unread_before=None if earlier else before,
        pulls=len(ours), unproven=lives.unproven, unsized=lives.unsized, kills=len(kills),
        unread_kills=rows.lives.unread_kills,
        curve=curve,
        still=tuple(
            StillText(start=clock(each.start_ms), end=clock(each.end_ms))
            for each in still_stretches(kills)
            if each.start_ms < longest
        ),
        moments=_moments(list(ours.values()), earlier, kills, phases),
        adds=tables,
        mobs=mob_tips({table.game_id: table.name for table in tables}, (), glossary),
    )

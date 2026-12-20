# ABOUTME: The boss page's view model, and the pure builder that fills it from the lab's rows.
# ABOUTME: Our nights at one boss side by side: where pulls are lost, what kills, each player.

from collections.abc import Sequence
from datetime import UTC, datetime
from enum import StrEnum
from statistics import median
from typing import NamedTuple

from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
from wowperf.domain.base import Frozen
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import Spread, clock, percent_text, spread
from wowperf.lab.night_model import (
    REPORT_URL,
    Tick,
    at_left,
    ticks,
)
from wowperf.lab.reach import Outcome


class NightFacts(Frozen):
    """One report of ours holding pulls of the boss at the page's difficulty."""

    report_code: str
    report_start_ms: int | None


class ReachFacts(Frozen):
    """One pull and how far it got, as the `boss_pulls` view reads it."""

    report_code: str
    fight_id: int
    start_ms: int
    end_ms: int
    boss_percentage: float | None
    deaths_before_loss: int
    outcome: Outcome
    reach_ms: int
    phase_id: int | None
    phase_name: str | None
    since_phase_ms: int | None
    loss_kind: LabKind | None
    loss_ability: str | None


class OpeningFacts(Frozen):
    """When one phase first opened in one pull, from the `phase_openings` view."""

    report_code: str
    fight_id: int
    phase_id: int
    name: str | None
    opened_at_ms: int


class CountedDeathFacts(Frozen):
    """One death counted before its pull's loss, from the `counted_deaths` view."""

    report_code: str
    fight_id: int
    name: str | None
    server: str | None
    death_order: int
    at_ms: int
    kind: LabKind
    killing_ability_id: int | None
    ability_name: str | None
    own_ready: bool


class PlayerPullsFacts(Frozen):
    """The pulls one player played in one report, from the `player_pulls` view."""

    report_code: str
    name: str
    server: str | None
    pulls: int
    role: str | None


class BossRows(Frozen):
    """Everything the page reads for one boss at one difficulty, our side only.

    `reads_falls` is whether any of its pulls was read under a rule that reads falls.
    """

    encounter_id: int
    boss: str
    difficulty: int
    nights: tuple[NightFacts, ...]
    pulls: tuple[ReachFacts, ...]
    openings: tuple[OpeningFacts, ...]
    deaths: tuple[CountedDeathFacts, ...]
    players: tuple[PlayerPullsFacts, ...]
    reads_falls: bool


# --- The nights and their heads


class Tone(StrEnum):
    """A night's colour: the latest, the one before it, and every older one."""

    LATEST = "latest"
    PREVIOUS = "previous"
    OLDER = "older"


class Night(Frozen):
    report_code: str
    label: str
    tone: Tone
    link: str


class PhaseTag(Frozen):
    """A phase as the page names it. No id: the log named no phase at that moment. An id
    with no name: the encounter's phase list lacks it."""

    phase_id: int | None
    name: str | None


class PullMark(Frozen):
    """One pull as every chart and its tooltip name it: `clock` is its reach."""

    tip_id: str
    night: Night
    rank: int
    fight_id: int
    link: str
    outcome: Outcome
    clock: str
    phase: PhaseTag
    since_clock: str | None
    loss_kind: LabKind | None
    loss_ability: str | None
    deaths_before_loss: int
    boss_percent: str | None


class NightHead(Frozen):
    """One night's line of the opening table. `best` is its latest loss."""

    night: Night
    pulls: int
    lost: int
    resets: int
    kills: int
    lost_at: Spread | None
    best: PullMark | None


class _NightPulls(NamedTuple):
    """One night with its pulls in the order they were pulled, each with its mark."""

    night: Night
    pulls: tuple[ReachFacts, ...]
    marks: tuple[PullMark, ...]


def _date(report_start_ms: int | None) -> str | None:
    """The night's day and month, read in UTC as the night page reads its date."""
    if report_start_ms is None:
        return None
    return datetime.fromtimestamp(report_start_ms / 1000, tz=UTC).strftime("%d/%m")


def _nights(facts: Sequence[NightFacts]) -> tuple[Night, ...]:
    """Every night by date, the latest last. A night is named by its date, with its report
    code where another night shares the date, and by its code alone where the report gave no
    start; such a night sorts first."""
    ordered = sorted(
        facts,
        key=lambda n: (n.report_start_ms is not None, n.report_start_ms or 0, n.report_code),
    )
    dates = [_date(night.report_start_ms) for night in ordered]
    shared = {date for date in dates if date is not None and dates.count(date) > 1}
    last = len(ordered) - 1
    nights = []
    for index, (night, date) in enumerate(zip(ordered, dates, strict=True)):
        if date is None:
            label = night.report_code
        elif date in shared:
            label = f"{date} · {night.report_code}"
        else:
            label = date
        tone = (
            Tone.LATEST if index == last else Tone.PREVIOUS if index == last - 1 else Tone.OLDER
        )
        nights.append(
            Night(
                report_code=night.report_code, label=label, tone=tone,
                link=f"{REPORT_URL}{night.report_code}",
            )
        )
    return tuple(nights)


def _mark(night_index: int, night: Night, rank: int, pull: ReachFacts) -> PullMark:
    return PullMark(
        tip_id=f"tip-n{night_index}-p{pull.fight_id}",
        night=night,
        rank=rank,
        fight_id=pull.fight_id,
        link=f"{night.link}#fight={pull.fight_id}",
        outcome=pull.outcome,
        clock=clock(pull.reach_ms),
        phase=PhaseTag(phase_id=pull.phase_id, name=pull.phase_name),
        # Only a phase opened after the pull began says how long it had run.
        since_clock=(
            clock(pull.since_phase_ms)
            if pull.since_phase_ms is not None and pull.since_phase_ms < pull.reach_ms
            else None
        ),
        loss_kind=pull.loss_kind,
        loss_ability=pull.loss_ability,
        deaths_before_loss=pull.deaths_before_loss,
        boss_percent=(
            None if pull.outcome is Outcome.KILL or pull.boss_percentage is None
            else percent_text(pull.boss_percentage)
        ),
    )


def _by_night(nights: Sequence[Night], pulls: Sequence[ReachFacts]) -> tuple[_NightPulls, ...]:
    groups = []
    for index, night in enumerate(nights):
        own = sorted(
            (pull for pull in pulls if pull.report_code == night.report_code),
            key=lambda pull: pull.start_ms,
        )
        groups.append(
            _NightPulls(
                night=night,
                pulls=tuple(own),
                marks=tuple(
                    _mark(index, night, rank, pull) for rank, pull in enumerate(own, start=1)
                ),
            )
        )
    return tuple(groups)


def _lost(group: _NightPulls) -> list[tuple[ReachFacts, PullMark]]:
    return [
        (pull, mark)
        for pull, mark in zip(group.pulls, group.marks, strict=True)
        if pull.outcome is Outcome.LOST
    ]


def _count(group: _NightPulls, outcome: Outcome) -> int:
    return sum(1 for pull in group.pulls if pull.outcome is outcome)


def _head(group: _NightPulls) -> NightHead:
    lost = _lost(group)
    best = max(lost, key=lambda found: (found[0].reach_ms, -found[1].rank), default=None)
    return NightHead(
        night=group.night,
        pulls=len(group.pulls),
        lost=len(lost),
        resets=_count(group, Outcome.RESET),
        kills=_count(group, Outcome.KILL),
        lost_at=spread([pull.reach_ms for pull, _ in lost], clock),
        best=None if best is None else best[1],
    )


# --- The wall

DOT_GAP_PERMILLE = 12
"""Two lost pulls closer than this, in thousandths of the time axis, sit in separate lanes
of the dot strip, so that no dot hides another."""
LANE_PX = 12
"""The height of one lane of the dot strip, in pixels."""
RULE_GAP_PERMILLE = 250
"""Two phase names closer than this, in thousandths of the time axis, sit on separate lines
above the chart, so that no name runs over another."""
RULE_PX = 16
"""The height of one line of phase names, in pixels."""


class Rule(Frozen):
    """Where a phase opens, at its median opening over every pull that reached it."""

    phase: PhaseTag
    left: float
    top: int
    opening: Spread
    tip_id: str


class SurvivalLine(Frozen):
    """One night's share of pulls still standing, second by second, as SVG points in a
    100 by 100 box. `counted` is its lost pulls and its kills."""

    night: Night
    points: str
    counted: int


class CrossLine(Frozen):
    night: Night
    standing: int
    counted: int
    percent: int


class CrossStrip(Frozen):
    """One second of the survival chart: its hover strip, and what its tooltip says."""

    tip_id: str
    left: float
    width: float
    clock: str
    lines: tuple[CrossLine, ...]


class Dot(Frozen):
    pull: PullMark
    left: float
    top: int


class DotRow(Frozen):
    night: Night
    dots: tuple[Dot, ...]
    height: int
    resets: int
    kills: int


class MultiPoint(Frozen):
    pull: PullMark
    left: float
    bottom: float


class Panel(Frozen):
    night: Night
    points: tuple[MultiPoint, ...]


class PhaseCell(Frozen):
    """A night's pulls lost in one phase: how many, their share of the night's pulls, and
    when into the pull."""

    lost: int
    percent: int
    moment: Spread | None


class NightPhases(Frozen):
    night: Night
    cells: tuple[PhaseCell, ...]


class Wall(Frozen):
    """Where each night's pulls were lost, and in which phase (design section 4.2)."""

    axis_clock: str
    ticks: tuple[Tick, ...]
    rules: tuple[Rule, ...]
    rule_height: int
    survival: tuple[SurvivalLine, ...]
    resets: int
    strips: tuple[CrossStrip, ...]
    dots: tuple[DotRow, ...]
    panels: tuple[Panel, ...]
    phases: tuple[PhaseTag, ...]
    phase_rows: tuple[NightPhases, ...]


def _lanes(moments: Sequence[float], gap_permille: int, axis_ms: int) -> list[int]:
    """The lane of each moment, taken in ascending order: the first lane whose last moment
    lies at least `gap_permille` thousandths of the axis before it, or a new lane below."""
    lasts: list[float] = []
    found = []
    for moment in moments:
        lane = next(
            (
                index for index, last in enumerate(lasts)
                if 1000 * (moment - last) >= gap_permille * axis_ms
            ),
            len(lasts),
        )
        if lane == len(lasts):
            lasts.append(moment)
        else:
            lasts[lane] = moment
        found.append(lane)
    return found


def _rules(openings: Sequence[OpeningFacts], axis_ms: int) -> tuple[Rule, ...]:
    """A rule for every phase whose median opening comes after the pull's start, the
    earliest first: the phase every pull opens on marks nothing."""
    by_phase: dict[int, list[OpeningFacts]] = {}
    for opening in openings:
        by_phase.setdefault(opening.phase_id, []).append(opening)
    opened_late = []
    for phase_id, found in by_phase.items():
        moments = [opening.opened_at_ms for opening in found]
        middle = median(moments)
        opened = spread(moments, clock)
        if middle > 0 and opened is not None:
            name = next((o.name for o in found if o.name is not None), None)
            opened_late.append((middle, phase_id, name, opened))
    opened_late.sort(key=lambda late: (late[0], late[1]))
    lanes = _lanes([late[0] for late in opened_late], RULE_GAP_PERMILLE, axis_ms)
    return tuple(
        Rule(
            phase=PhaseTag(phase_id=phase_id, name=name),
            left=at_left(middle, axis_ms),
            top=lane * RULE_PX,
            opening=opened,
            tip_id=f"tip-r{phase_id}",
        )
        for (middle, phase_id, name, opened), lane in zip(opened_late, lanes, strict=True)
    )


def _standing(losses: Sequence[int], counted: int, second: int) -> int:
    """The pulls still standing at `second`: a pull lost at or before that instant is down."""
    return counted - sum(1 for lost_ms in losses if lost_ms <= second * 1000)


def _curve(losses: Sequence[int], counted: int, seconds: int) -> str:
    """A step line in a 100 by 100 box, from full at the top: down a step at each second a
    pull was lost."""
    points: list[tuple[float, float]] = []
    for second in range(seconds + 1):
        x = at_left(second, seconds)
        y = round(100 - 100 * _standing(losses, counted, second) / counted, 2)
        if points and points[-1][1] != y:
            points.append((x, points[-1][1]))
        if not points or points[-1][1] != y:
            points.append((x, y))
    if points[-1][0] != 100.0:
        points.append((100.0, points[-1][1]))
    return " ".join(f"{x:g},{y:g}" for x, y in points)


def _survival(
    groups: Sequence[_NightPulls], axis_ms: int
) -> tuple[tuple[SurvivalLine, ...], tuple[CrossStrip, ...]]:
    """Each night's curve, over its lost pulls and its kills, and one crosshair strip for
    each second of the axis. A reset is left out: abandoned, it was neither lost nor won.
    A night of resets alone has no curve, and with no curve there is nothing to cross."""
    seconds = axis_ms // 1000
    drawn = []
    for group in groups:
        losses = sorted(pull.reach_ms for pull, _ in _lost(group))
        total = len(losses) + _count(group, Outcome.KILL)
        if total:
            drawn.append((group, losses, total))
    lines = tuple(
        SurvivalLine(night=group.night, points=_curve(losses, total, seconds), counted=total)
        for group, losses, total in drawn
    )
    strips = []
    for second in range(seconds if drawn else 0):
        crossing = []
        for group, losses, total in drawn:
            standing = _standing(losses, total, second)
            crossing.append(
                CrossLine(
                    night=group.night, standing=standing, counted=total,
                    percent=round(100 * standing / total),
                )
            )
        strips.append(
            CrossStrip(
                tip_id=f"tip-s{second}",
                left=at_left(second * 1000, axis_ms),
                width=at_left(1000, axis_ms),
                clock=clock(second * 1000),
                lines=tuple(crossing),
            )
        )
    return lines, tuple(strips)


def _dot_row(group: _NightPulls, axis_ms: int) -> DotRow:
    """The night's lost pulls at their loss. A dot too close to the last one of every lane
    opens a lane below them."""
    lost = sorted(_lost(group), key=lambda found: (found[0].reach_ms, found[1].rank))
    lanes = _lanes([pull.reach_ms for pull, _ in lost], DOT_GAP_PERMILLE, axis_ms)
    return DotRow(
        night=group.night,
        dots=tuple(
            Dot(pull=mark, left=at_left(pull.reach_ms, axis_ms), top=lane * LANE_PX)
            for (pull, mark), lane in zip(lost, lanes, strict=True)
        ),
        height=(max(lanes, default=0) + 1) * LANE_PX,
        resets=_count(group, Outcome.RESET),
        kills=_count(group, Outcome.KILL),
    )


def _panel(group: _NightPulls, axis_ms: int) -> Panel:
    """Every pull of the night, in the order pulled, at its reach."""
    pulls = len(group.pulls)
    return Panel(
        night=group.night,
        points=tuple(
            MultiPoint(
                pull=mark,
                left=at_left(mark.rank - 0.5, pulls),
                bottom=at_left(pull.reach_ms, axis_ms),
            )
            for pull, mark in zip(group.pulls, group.marks, strict=True)
        ),
    )


def _phase_key(phase: PhaseTag) -> tuple[bool, int]:
    """Phases by id, as the encounter numbers them, and « sans phase » last."""
    return (phase.phase_id is None, phase.phase_id or 0)


def _phases(groups: Sequence[_NightPulls]) -> tuple[PhaseTag, ...]:
    """Every phase some pull was lost in, named as the first pull that names it."""
    names: dict[int | None, str | None] = {}
    for group in groups:
        for pull, _ in _lost(group):
            if names.get(pull.phase_id) is None:
                names[pull.phase_id] = pull.phase_name
    return tuple(
        sorted(
            (PhaseTag(phase_id=phase_id, name=name) for phase_id, name in names.items()),
            key=_phase_key,
        )
    )


def _phase_row(group: _NightPulls, phases: Sequence[PhaseTag]) -> NightPhases:
    cells = []
    for phase in phases:
        moments = [pull.reach_ms for pull, _ in _lost(group) if pull.phase_id == phase.phase_id]
        cells.append(
            PhaseCell(
                lost=len(moments),
                percent=round(100 * len(moments) / len(group.pulls)),
                moment=spread(moments, clock),
            )
        )
    return NightPhases(night=group.night, cells=tuple(cells))


def _wall(groups: Sequence[_NightPulls], openings: Sequence[OpeningFacts]) -> Wall:
    """The time axis runs to the longest pull, rounded up to a whole second."""
    longest = max((pull.end_ms - pull.start_ms for g in groups for pull in g.pulls), default=0)
    axis_ms = 1000 * max(-(-longest // 1000), 1)
    survival, strips = _survival(groups, axis_ms)
    phases = _phases(groups)
    rules = _rules(openings, axis_ms)
    return Wall(
        axis_clock=clock(axis_ms),
        ticks=ticks(axis_ms),
        rules=rules,
        rule_height=max((rule.top for rule in rules), default=0) + RULE_PX,
        survival=survival,
        resets=sum(_count(group, Outcome.RESET) for group in groups),
        strips=strips,
        dots=tuple(_dot_row(group, axis_ms) for group in groups),
        panels=tuple(_panel(group, axis_ms) for group in groups),
        phases=phases,
        phase_rows=tuple(_phase_row(group, phases) for group in groups if group.pulls),
    )


# --- The page


class BossPage(Frozen):
    encounter_id: int
    boss: str
    difficulty: int
    nights: tuple[Night, ...]
    heads: tuple[NightHead, ...]
    pulls: int
    kills: int
    call_deaths: int
    wall: Wall


def build_boss_page(rows: BossRows) -> BossPage:
    nights = _nights(rows.nights)
    groups = _by_night(nights, rows.pulls)
    return BossPage(
        encounter_id=rows.encounter_id,
        boss=rows.boss,
        difficulty=rows.difficulty,
        nights=nights,
        heads=tuple(_head(group) for group in groups),
        pulls=sum(len(group.pulls) for group in groups),
        kills=sum(_count(group, Outcome.KILL) for group in groups),
        call_deaths=WIPE_CALL_DEATHS,
        wall=_wall(groups, rows.openings),
    )

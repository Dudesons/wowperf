# ABOUTME: The boss page's view model, and the pure builder that fills it from the lab's rows.
# ABOUTME: Our nights at one boss side by side: the wall, what kills, adds, damage, players.

from collections import Counter
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime
from enum import StrEnum
from statistics import median
from typing import NamedTuple, Protocol

from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
from wowperf.domain.base import Frozen
from wowperf.lab import mechanics
from wowperf.lab.adds import WAVE_GAP_MS, AddState
from wowperf.lab.comparable import DEFAULT_COUNT, MIN_KILLS
from wowperf.lab.death_classes import (
    CLASS_ORDER,
    ClassCount,
    DeathClass,
    class_counts,
    classes_found,
    death_class,
)
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import (
    Spread,
    clock,
    count_text,
    item_level_text,
    per_second_text,
    percent_text,
    rate_text,
    seconds_text,
    share,
    spread,
)
from wowperf.lab.glossary import NO_GLOSSARY, Glossary
from wowperf.lab.night_model import RULE_GAP_PERMILLE, RULE_PX, Tick, at_left, lanes, ticks
from wowperf.lab.nights import Night, NightFacts, name_nights
from wowperf.lab.reach import Outcome
from wowperf.lab.sections import MechanicFacts, MechanicSection, section
from wowperf.lab.spell_facts import Mob, MobFacts, Spell, SpellFacts, mob_tips, spell_tips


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
    loss_took_ms: int | None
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
    took_ms: int | None
    killing_ability_id: int | None
    ability_name: str | None
    own_ready: bool

    @property
    def death_class(self) -> DeathClass:
        return death_class(self.kind, self.took_ms)


class PlayerPullsFacts(Frozen):
    """The pulls one player played in one report, from the `player_pulls` view."""

    report_code: str
    name: str
    server: str | None
    pulls: int
    role: str | None


class AddLifeFacts(Frozen):
    """One add's life in one pull, from the `boss_adds` view; times from the pull's start."""

    report_code: str
    fight_id: int
    actor_id: int
    game_id: int
    name: str | None
    instance: int
    arrival_ms: int
    death_ms: int | None
    wave: int
    state_at_loss: AddState


class PhaseTimeFacts(Frozen):
    """How long one pull spent in one phase before its loss, from the `phase_time` view."""

    report_code: str
    fight_id: int
    phase_id: int | None
    phase_name: str | None
    spent_ms: int


class TargetDamageFacts(Frozen):
    """Our damage to one NPC type in one phase of one pull, from the `target_damage` view."""

    report_code: str
    fight_id: int
    phase_id: int | None
    game_id: int
    name: str | None
    is_boss: bool
    damage: int


class PlayerDamageFacts(Frozen):
    """One player's damage to one NPC type in one phase over one night, from the
    `player_damage` view."""

    report_code: str
    name: str
    server: str | None
    phase_id: int | None
    game_id: int
    is_boss: bool
    damage: int


class LevelState(StrEnum):
    """Whether the kills of other guilds can be read against our latest night, or why not
    (design `2026-12-21-lab-references-design.md` section 6): no kill of the boss is loaded
    at the difficulty, our night carries no item level to choose by, fewer than three kills
    are comparable, or the comparison is drawn."""

    NO_KILLS = "no_kills"
    NO_ITEM_LEVEL = "no_item_level"
    TOO_FEW = "too_few"
    DRAWN = "drawn"


class ChosenKill(Frozen):
    """One kill of another guild our latest night is read against, as the choice lists it;
    `fastest` where it is one of the fastest quarter."""

    report_code: str
    fight_id: int
    kill_start_ms: int
    duration_ms: int
    item_level: float
    fastest: bool


class LevelRows(Frozen):
    """The kills of other guilds our latest night is read against, and their rows; nothing
    here names a guild, a server or a player. `report_code` and `item_level` are our night
    and its point, `partition` the latest draw's, and `partition_name` its name where a
    draw's zone gave one. Below a drawn comparison the rows stay empty."""

    state: LevelState = LevelState.NO_KILLS
    report_code: str | None = None
    item_level: float | None = None
    partition: int | None = None
    partition_name: str | None = None
    kills: tuple[ChosenKill, ...] = ()
    pulls: tuple[ReachFacts, ...] = ()
    openings: tuple[OpeningFacts, ...] = ()
    deaths: tuple[CountedDeathFacts, ...] = ()
    adds: tuple[AddLifeFacts, ...] = ()
    phase_time: tuple[PhaseTimeFacts, ...] = ()
    targets: tuple[TargetDamageFacts, ...] = ()


class BossRows(Frozen):
    """Everything the page reads for one boss at one difficulty: our side, and the kills of
    other guilds our latest night is read against.

    `reads_falls` is whether any of its pulls was read under a rule that reads falls. The
    rows of part 3b default to none, so that a page built without them states no add, and
    `level` defaults to no kill loaded. `spells` and `mobs` are read over our own pulls.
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
    adds: tuple[AddLifeFacts, ...] = ()
    phase_time: tuple[PhaseTimeFacts, ...] = ()
    targets: tuple[TargetDamageFacts, ...] = ()
    player_damage: tuple[PlayerDamageFacts, ...] = ()
    level: LevelRows = LevelRows()
    mechanics: tuple[MechanicFacts, ...] = ()
    spells: tuple[SpellFacts, ...] = ()
    mobs: tuple[MobFacts, ...] = ()
    glossary: Glossary = NO_GLOSSARY


# --- The nights and their heads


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
    loss_class: DeathClass | None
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
        loss_class=(
            None if pull.loss_kind is None else death_class(pull.loss_kind, pull.loss_took_ms)
        ),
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


WIDE_NIGHTS = 4
"""The nights the two tables of four columns a night show, the latest. A fifth would no longer
fit on a 1,440 px screen (design `2026-12-23-lab-readability-design.md` section 3)."""


class _Keyed(Protocol):
    """A row of one pull: the report and the fight it belongs to."""

    @property
    def report_code(self) -> str: ...

    @property
    def fight_id(self) -> int: ...


def _within[R: _Keyed](rows: Iterable[R], keys: frozenset[tuple[str, int]]) -> list[R]:
    """The rows of the pulls `keys` names."""
    return [row for row in rows if (row.report_code, row.fight_id) in keys]


class _Column(NamedTuple):
    """A group of pulls a figure is counted over: a night's, or on the section of kills one
    of its columns. `pulls` counts them, and `keys` names each by report code and fight id."""

    pulls: int
    keys: frozenset[tuple[str, int]]


def _column(pulls: Iterable[ReachFacts]) -> _Column:
    found = list(pulls)
    return _Column(len(found), frozenset((pull.report_code, pull.fight_id) for pull in found))


# --- The wall

DOT_GAP_PERMILLE = 12
"""Two lost pulls closer than this, in thousandths of the time axis, sit in separate lanes
of the dot strip, so that no dot hides another."""
LANE_PX = 12
"""The height of one lane of the dot strip, in pixels."""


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


def _latest_names(
    named: Iterable[tuple[str, int | None, str | None]], nights: Sequence[Night]
) -> dict[int | None, str]:
    """Each phase id's name as the latest night that names it gives it, `nights` running
    oldest first: the rule and the phase table agree whatever order the rows came in."""
    order = {night.report_code: index for index, night in enumerate(nights)}
    names: dict[int | None, str] = {}
    for _, phase_id, name in sorted(named, key=lambda found: order.get(found[0], -1)):
        if name is not None:
            names[phase_id] = name
    return names


def _shared(names: Sequence[str | None]) -> list[bool]:
    """Whether each name is borne by another entry of the list too."""
    return [name is not None and names.count(name) > 1 for name in names]


def _rules(
    openings: Sequence[OpeningFacts], nights: Sequence[Night], axis_ms: int
) -> tuple[Rule, ...]:
    """A rule for every phase whose median opening comes after the pull's start, the
    earliest first: the phase every pull opens on marks nothing."""
    names = _latest_names(((o.report_code, o.phase_id, o.name) for o in openings), nights)
    by_phase: dict[int, list[OpeningFacts]] = {}
    for opening in openings:
        by_phase.setdefault(opening.phase_id, []).append(opening)
    opened_late = []
    for phase_id, found in by_phase.items():
        moments = [opening.opened_at_ms for opening in found]
        middle = median(moments)
        opened = spread(moments, clock)
        if middle > 0 and opened is not None:
            opened_late.append((middle, phase_id, names.get(phase_id), opened))
    opened_late.sort(key=lambda late: (late[0], late[1]))
    lines = lanes([late[0] for late in opened_late], RULE_GAP_PERMILLE, axis_ms)
    return tuple(
        Rule(
            phase=PhaseTag(phase_id=phase_id, name=name),
            left=at_left(middle, axis_ms),
            top=line * RULE_PX,
            opening=opened,
            tip_id=f"tip-r{phase_id}",
        )
        for (middle, phase_id, name, opened), line in zip(opened_late, lines, strict=True)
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
    placed = lanes([pull.reach_ms for pull, _ in lost], DOT_GAP_PERMILLE, axis_ms)
    return DotRow(
        night=group.night,
        dots=tuple(
            Dot(pull=mark, left=at_left(pull.reach_ms, axis_ms), top=lane * LANE_PX)
            for (pull, mark), lane in zip(lost, placed, strict=True)
        ),
        height=(max(placed, default=0) + 1) * LANE_PX,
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
    """Every phase some pull was lost in, named as the latest night that names it does."""
    lost = [pull for group in groups for pull, _ in _lost(group)]
    names = _latest_names(
        ((pull.report_code, pull.phase_id, pull.phase_name) for pull in lost),
        [group.night for group in groups],
    )
    return tuple(
        sorted(
            (
                PhaseTag(phase_id=phase_id, name=names.get(phase_id))
                for phase_id in {pull.phase_id for pull in lost}
            ),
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


def _axis_ms(groups: Sequence[_NightPulls]) -> int:
    """The page's time axis, the wall's and the lane chart's: it runs to the longest pull,
    rounded up to a whole second."""
    longest = max((pull.end_ms - pull.start_ms for g in groups for pull in g.pulls), default=0)
    return 1000 * max(-(-longest // 1000), 1)


def _wall(
    groups: Sequence[_NightPulls],
    nights: Sequence[Night],
    openings: Sequence[OpeningFacts],
    axis_ms: int,
) -> Wall:
    survival, strips = _survival(groups, axis_ms)
    phases = _phases(groups)
    rules = _rules(openings, nights, axis_ms)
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


# --- What kills before the loss

KILLER_PERCENT = 5
"""A killing ability has a row of its own where it makes at least this share of one night's
counted deaths; the rest fold into « autres » (design section 4.3)."""


class ClassPart(Frozen):
    death_class: DeathClass
    count: int
    percent: int
    tip_id: str


class ClassBar(Frozen):
    """One night's counted deaths by class, and the median of its pulls' counted deaths."""

    night: Night
    parts: tuple[ClassPart, ...]
    deaths: int
    per_pull: Spread | None


class KillerCell(Frozen):
    """One killing ability on one night. `percent` is None on a night with no counted death;
    `width` is its share against the largest share of the grid, and `at` when it kills, from the
    start of each pull. « autres » has no `at`: its abilities have nothing in common."""

    count: int
    percent: int | None
    width: float
    rate: str
    tip_id: str | None
    classes: tuple[ClassCount, ...]
    first: int
    fights: tuple[int, ...]
    at: Spread | None


class KillerLine(Frozen):
    ability: str | None
    ability_id: int | None
    is_fall: bool
    is_rest: bool
    cells: tuple[KillerCell, ...]


class Killing(Frozen):
    """What killed before each loss, night beside night (design section 4.3)."""

    legend: tuple[ClassCount, ...]
    bars: tuple[ClassBar, ...]
    killers: tuple[KillerLine, ...]
    killer_percent: int


def _class_parts(
    deaths: Sequence[CountedDeathFacts], tip_prefix: str
) -> tuple[ClassPart, ...]:
    """Deaths as the parts of one bar of their classes, each part its share."""
    return tuple(
        ClassPart(
            death_class=found.death_class, count=found.count,
            percent=round(100 * found.count / len(deaths)),
            tip_id=f"{tip_prefix}-{found.death_class.value}",
        )
        for found in classes_found(death.death_class for death in deaths)
    )


def _class_bar(
    index: int, group: _NightPulls, deaths: Sequence[CountedDeathFacts]
) -> ClassBar:
    """The night's counted deaths as one bar of their classes, each part its share."""
    return ClassBar(
        night=group.night,
        parts=_class_parts(deaths, f"tip-b{index}"),
        deaths=len(deaths),
        per_pull=spread([pull.deaths_before_loss for pull in group.pulls], count_text),
    )


_KillerKey = tuple[int, int]
FALL_KEY: _KillerKey = (1, 0)
UNNAMED_KEY: _KillerKey = (2, 0)


def _killer_key(death: CountedDeathFacts) -> _KillerKey:
    """A killing ability by id, which holds across reports. Falls and unnamed deaths each
    have a row of their own, the falls before the unnamed, as on the night page."""
    if death.kind is LabKind.FALL:
        return FALL_KEY
    if death.killing_ability_id is None:
        return UNNAMED_KEY
    return (0, death.killing_ability_id)


def _killer_name(parts: Sequence[Sequence[CountedDeathFacts]]) -> str | None:
    """The ability's name as the last group that names it gives it: the latest night, or on the
    section of kills the last column, the fastest, then the kills, then ours."""
    for part in reversed(parts):
        for death in part:
            if death.ability_name is not None:
                return death.ability_name
    return None


def _killer_cell(
    part: Sequence[CountedDeathFacts], total: int, pulls: int, largest: float, tip_id: str,
    timed: bool,
) -> KillerCell:
    count = len(part)
    return KillerCell(
        count=count,
        percent=share(count, total),
        width=at_left(count / total, largest) if count else 0.0,
        rate=rate_text(count, pulls),
        tip_id=tip_id if count else None,
        classes=classes_found(death.death_class for death in part),
        first=sum(1 for death in part if death.death_order == 1),
        fights=tuple(sorted({death.fight_id for death in part})),
        at=spread([death.at_ms for death in part], clock) if timed else None,
    )


def _killers(
    pulls: Sequence[int],
    night_deaths: Sequence[Sequence[CountedDeathFacts]],
    prefix: str = "k",
    lead: int = -1,
) -> tuple[KillerLine, ...]:
    """A row for each ability making at least `KILLER_PERCENT` of one group's counted
    deaths, the largest in the group at `lead` first, then « autres » for the rest. A group is
    a night, the latest leading, or on the section of kills a column, ours leading, or the
    nearest kills where the kills are alone; `pulls` counts each group's pulls. Of two
    abilities as large in the lead group, the one with more deaths in all the groups first; the
    tiebreak sums every column's deaths, so on the section the fastest, already among the kills,
    count twice."""
    totals = [len(deaths) for deaths in night_deaths]
    keyed: dict[_KillerKey, list[list[CountedDeathFacts]]] = {}
    for index, deaths in enumerate(night_deaths):
        for death in deaths:
            keyed.setdefault(_killer_key(death), [[] for _ in pulls])[index].append(death)
    kept = sorted(
        (
            key for key, parts in keyed.items()
            if any(
                part and 100 * len(part) >= KILLER_PERCENT * total
                for part, total in zip(parts, totals, strict=True)
            )
        ),
        key=lambda key: (
            -len(keyed[key][lead]),
            -sum(len(part) for part in keyed[key]),
            _killer_name(keyed[key]) or "",
            key,
        ),
    )
    rows: list[tuple[str | None, _KillerKey | None, list[list[CountedDeathFacts]]]] = [
        (_killer_name(keyed[key]), key, keyed[key]) for key in kept
    ]
    rest = [
        [death for key, parts in keyed.items() if key not in kept for death in parts[index]]
        for index in range(len(pulls))
    ]
    if any(rest):
        rows.append((None, None, rest))
    largest = max(
        (
            len(part) / total
            for *_, parts in rows
            for part, total in zip(parts, totals, strict=True)
            if total
        ),
        default=0.0,
    )
    return tuple(
        KillerLine(
            ability=ability,
            ability_id=None if key in (None, FALL_KEY, UNNAMED_KEY) else key[1],
            is_fall=key == FALL_KEY,
            is_rest=key is None,
            cells=tuple(
                _killer_cell(
                    part, total, count, largest or 1.0, f"tip-{prefix}{line}-n{index}",
                    timed=key is not None,
                )
                for index, (count, part, total) in enumerate(
                    zip(pulls, parts, totals, strict=True)
                )
            ),
        )
        for line, (ability, key, parts) in enumerate(rows)
    )


def _killing(
    groups: Sequence[_NightPulls], deaths: Sequence[CountedDeathFacts], reads_falls: bool
) -> Killing:
    night_deaths = [
        [death for death in deaths if death.report_code == group.night.report_code]
        for group in groups
    ]
    return Killing(
        legend=class_counts((death.death_class for death in deaths), reads_falls),
        bars=tuple(
            _class_bar(index, group, found)
            for index, (group, found) in enumerate(zip(groups, night_deaths, strict=True))
        ),
        killers=_killers([len(group.pulls) for group in groups], night_deaths),
        killer_percent=KILLER_PERCENT,
    )


# --- The players

ROLE_ORDER: tuple[str | None, ...] = ("tank", "healer", "damage", None)
"""The roles the lab stores (`Roles.role_of`), in the page's order; None is a player whose
spec the log never gave."""


class DeathLine(Frozen):
    rank: int
    fight_id: int
    clock: str
    ability: str | None
    death_class: DeathClass
    first: bool
    ready: bool


class PlayerNight(Frozen):
    """One player on one night; `pulls` is None where they did not play it."""

    pulls: int | None
    per_pull: str | None
    deaths: int
    first: int
    ready: int
    tip_id: str | None
    lines: tuple[DeathLine, ...]


class PlayerLine(Frozen):
    """`shares_name` where another player on the page has the same name on another server,
    so the page names the server too."""

    name: str
    server: str | None
    shares_name: bool
    nights: tuple[PlayerNight, ...]


class RoleGroup(Frozen):
    role: str | None
    players: tuple[PlayerLine, ...]


def _player_night(
    played: PlayerPullsFacts | None,
    died: Sequence[CountedDeathFacts],
    ranks: dict[tuple[str, int], int],
    tip_id: str,
) -> PlayerNight:
    """`died` in the order the night lived them: by pull, then by death within it."""
    if played is None:
        return PlayerNight(
            pulls=None, per_pull=None, deaths=0, first=0, ready=0, tip_id=None, lines=()
        )
    lines = tuple(
        DeathLine(
            rank=ranks[(death.report_code, death.fight_id)],
            fight_id=death.fight_id,
            clock=clock(death.at_ms),
            ability=death.ability_name,
            death_class=death.death_class,
            first=death.death_order == 1,
            ready=death.own_ready,
        )
        for death in sorted(
            died, key=lambda death: (ranks[(death.report_code, death.fight_id)], death.death_order)
        )
    )
    return PlayerNight(
        pulls=played.pulls,
        per_pull=rate_text(len(died), played.pulls),
        deaths=len(died),
        first=sum(1 for line in lines if line.first),
        ready=sum(1 for line in lines if line.ready),
        tip_id=tip_id if lines else None,
        lines=lines,
    )


class _Member(NamedTuple):
    """A player of the page: a name and a server, with the role of their latest night that
    gives one, and `place` their place by name among every player of the page."""

    place: int
    name: str
    server: str | None
    role: str | None
    shares_name: bool


def _roster(codes: Sequence[str], players: Sequence[PlayerPullsFacts]) -> list[_Member]:
    """Every player of the page's nights, by name then server. A player is a name and a
    server: one renamed or moved is another player. The role is their latest night's known
    one."""
    keys = sorted(
        {(p.name, p.server) for p in players if p.report_code in codes},
        key=lambda key: (key[0], key[1] or ""),
    )
    shared = _shared([name for name, _ in keys])
    members = []
    for index, (name, server) in enumerate(keys):
        known = [
            p for p in players
            if (p.name, p.server) == (name, server) and p.role is not None
            and p.report_code in codes
        ]
        latest = max(known, key=lambda p: codes.index(p.report_code), default=None)
        role = latest.role if latest is not None and latest.role in ROLE_ORDER else None
        members.append(_Member(index, name, server, role, shared[index]))
    return members


def _roles(
    groups: Sequence[_NightPulls],
    players: Sequence[PlayerPullsFacts],
    deaths: Sequence[CountedDeathFacts],
) -> tuple[RoleGroup, ...]:
    """Every player of the `WIDE_NIGHTS` latest nights by role, then by name, with a night's
    figures for each of those nights. A player is a name and a server: one renamed or moved is
    another player. The role is their latest known one, of every night."""
    codes = [group.night.report_code for group in groups]
    shown = codes[-WIDE_NIGHTS:]
    ranks = {
        (pull.report_code, pull.fight_id): mark.rank
        for group in groups
        for pull, mark in zip(group.pulls, group.marks, strict=True)
    }
    by_role: dict[str | None, list[PlayerLine]] = {}
    for member in _roster(codes, players):
        key = (member.name, member.server)
        own = [p for p in players if (p.name, p.server) == key]
        if not any(p.report_code in shown for p in own):
            continue
        nights = tuple(
            _player_night(
                next((p for p in own if p.report_code == code), None),
                [
                    death for death in deaths
                    if death.report_code == code and (death.name, death.server) == key
                ],
                ranks,
                f"tip-j{member.place}-n{night_index}",
            )
            for night_index, code in enumerate(shown)
        )
        line = PlayerLine(
            name=member.name,
            server=member.server,
            shares_name=member.shares_name,
            nights=nights,
        )
        by_role.setdefault(member.role, []).append(line)
    return tuple(
        RoleGroup(role=role, players=tuple(by_role[role]))
        for role in ROLE_ORDER
        if role in by_role
    )


# --- The adds

TRACK_PX = 6
"""The height of one track of a lane of the lane chart: the bars of one pull that overlap
in time take separate tracks, so that no bar hides another."""


class WaveCell(Frozen):
    """One wave of one type on one night, over the adds that arrived before their pull's
    loss: `pulls` of the night's `night_pulls` saw one, `arrived` came, `killed` is the
    share of them killed before the loss, and `life` runs over those killed."""

    pulls: int
    night_pulls: int
    arrived: int
    per_pull: Spread | None
    killed: int | None
    arrival: Spread | None
    life: Spread | None
    tip_id: str | None


class WaveLine(Frozen):
    wave: int
    cells: tuple[WaveCell, ...]


class AddBar(Frozen):
    """One add on its pull's lane, from its arrival to its death, or to the pull's end."""

    tip_id: str
    left: float
    width: float
    top: int
    wave: int
    arrival: str
    end: str
    life: str
    died: bool
    after_loss: bool


class AddLane(Frozen):
    """One pull's adds of one type; `loss_left` marks the loss of a lost pull."""

    pull: PullMark
    height: int
    loss_left: float | None
    bars: tuple[AddBar, ...]


class AddType(Frozen):
    """One NPC type: its waves, night beside night, and its lane chart. `shares_name` where
    another type on the page bears the same name, so the page names its game id too."""

    game_id: int
    name: str | None
    shares_name: bool
    arrived: int
    after_loss: int
    waves: tuple[WaveLine, ...]
    lanes: tuple[AddLane, ...]


class Adds(Frozen):
    types: tuple[AddType, ...]
    wave_gap: str


def _before_loss(life: AddLifeFacts) -> bool:
    return life.state_at_loss is not AddState.AFTER_LOSS


def _wave_cell(night_pulls: int, lives: Sequence[AddLifeFacts], tip_id: str) -> WaveCell:
    arrived = [life for life in lives if _before_loss(life)]
    per_pull = Counter((life.report_code, life.fight_id) for life in arrived)
    killed = [life for life in arrived if life.state_at_loss is AddState.KILLED]
    return WaveCell(
        pulls=len(per_pull),
        night_pulls=night_pulls,
        arrived=len(arrived),
        per_pull=spread(sorted(per_pull.values()), count_text),
        killed=share(len(killed), len(arrived)),
        arrival=spread([life.arrival_ms for life in arrived], clock),
        life=spread(
            [life.death_ms - life.arrival_ms for life in killed if life.death_ms is not None],
            clock,
        ),
        tip_id=tip_id if arrived else None,
    )


def _waves(
    columns: Sequence[_Column], own: Sequence[AddLifeFacts], type_index: int, prefix: str = "w"
) -> tuple[WaveLine, ...]:
    """Every wave in which some add of the type arrived before its pull's loss, with a cell
    for each group of pulls: a night, or on the section of kills a column."""
    numbers = sorted({life.wave for life in own if _before_loss(life)})
    return tuple(
        WaveLine(
            wave=wave,
            cells=tuple(
                _wave_cell(
                    column.pulls,
                    [life for life in _within(own, column.keys) if life.wave == wave],
                    f"tip-{prefix}{type_index}-{wave}-n{index}",
                )
                for index, column in enumerate(columns)
            ),
        )
        for wave in numbers
    )


def _tracks(spans: Sequence[tuple[int, int]]) -> list[int]:
    """The track of each span, taken in order of its start: the first track whose last span
    ended at or before it starts, or a new track below them."""
    ends: list[int] = []
    found = []
    for start, end in spans:
        track = next((index for index, last in enumerate(ends) if last <= start), len(ends))
        if track == len(ends):
            ends.append(end)
        else:
            ends[track] = end
        found.append(track)
    return found


def _lane(
    night_index: int,
    pull: ReachFacts,
    mark: PullMark,
    own: Sequence[AddLifeFacts],
    type_index: int,
    axis_ms: int,
) -> AddLane:
    """One pull's adds of the type, in order of arrival."""
    length = pull.end_ms - pull.start_ms
    lives = sorted(
        (
            life for life in own
            if (life.report_code, life.fight_id) == (pull.report_code, pull.fight_id)
        ),
        key=lambda life: (life.arrival_ms, life.actor_id, life.instance),
    )
    spans = [
        (life.arrival_ms, length if life.death_ms is None else life.death_ms) for life in lives
    ]
    tracks = _tracks(spans)
    return AddLane(
        pull=mark,
        height=(max(tracks, default=0) + 1) * TRACK_PX,
        loss_left=at_left(pull.reach_ms, axis_ms) if pull.outcome is Outcome.LOST else None,
        bars=tuple(
            AddBar(
                tip_id=f"tip-a{type_index}-n{night_index}-p{pull.fight_id}-{index}",
                left=at_left(start, axis_ms),
                width=at_left(end - start, axis_ms),
                top=track * TRACK_PX,
                wave=life.wave,
                arrival=clock(start),
                end=clock(end),
                life=clock(end - start),
                died=life.death_ms is not None,
                after_loss=not _before_loss(life),
            )
            for index, (life, (start, end), track) in enumerate(
                zip(lives, spans, tracks, strict=True)
            )
        ),
    )


def _adds(groups: Sequence[_NightPulls], lives: Sequence[AddLifeFacts], axis_ms: int) -> Adds:
    """Every NPC type of which some add arrived before its pull's loss, the most arrivals
    first, named as the latest night that names it does. Its waves are those of the
    `WIDE_NIGHTS` latest nights, and its lanes every pull's."""
    names = _latest_names(
        ((life.report_code, life.game_id, life.name) for life in lives),
        [group.night for group in groups],
    )
    by_type: dict[int, list[AddLifeFacts]] = {}
    for life in lives:
        by_type.setdefault(life.game_id, []).append(life)
    arrived = {
        game_id: sum(1 for life in own if _before_loss(life)) for game_id, own in by_type.items()
    }
    shown = sorted(
        (game_id for game_id, count in arrived.items() if count),
        key=lambda game_id: (-arrived[game_id], names.get(game_id) or "", game_id),
    )
    shared = _shared([names.get(game_id) for game_id in shown])
    columns = [_column(group.pulls) for group in groups[-WIDE_NIGHTS:]]
    recent = frozenset(key for column in columns for key in column.keys)
    return Adds(
        types=tuple(
            AddType(
                game_id=game_id,
                name=names.get(game_id),
                shares_name=shared[type_index],
                arrived=arrived[game_id],
                after_loss=len(by_type[game_id]) - arrived[game_id],
                waves=_waves(columns, _within(by_type[game_id], recent), type_index),
                lanes=tuple(
                    _lane(night_index, pull, mark, by_type[game_id], type_index, axis_ms)
                    for night_index, group in enumerate(groups)
                    for pull, mark in zip(group.pulls, group.marks, strict=True)
                ),
            )
            for type_index, game_id in enumerate(shown)
        ),
        wave_gap=seconds_text(WAVE_GAP_MS),
    )


# --- Damage by target and phase

PHASE_FLOOR_MS = 10_000
"""A pull counts in a phase's median damage per second only once it spent this long in the
phase before its loss (design `2026-12-20-lab-across-nights-design.md` section 5.4): over a few
seconds, a handful of hits would read as a rate."""


class TargetCell(Frozen):
    """One target in one phase on one night: damage per second over the night's pulls that
    spent the floor or more in the phase, a pull that dealt it nothing counting 0."""

    rate: Spread | None
    tip_id: str | None


class TargetLine(Frozen):
    """One target of one phase. `part_of_boss` marks any target whose type is not among the
    add types the judge found: an actor Warcraft Logs types `Boss`, an NPC the add judgement
    leaves out for bearing a boss's name (design section 13), or an NPC the add rule dropped
    for a non-positive id or game id. It heads the table with the bosses."""

    game_id: int
    name: str | None
    part_of_boss: bool
    shares_name: bool
    cells: tuple[TargetCell, ...]


class PhaseTargets(Frozen):
    phase: PhaseTag
    targets: tuple[TargetLine, ...]


class ShareLine(Frozen):
    """One player's share of their damage dealt to one add type, phase by phase and, within
    a phase, night by night; None where they dealt nothing in that phase that night."""

    name: str
    server: str | None
    shares_name: bool
    cells: tuple[int | None, ...]


class ShareGroup(Frozen):
    role: str | None
    players: tuple[ShareLine, ...]


class AddShares(Frozen):
    game_id: int
    name: str | None
    shares_name: bool
    groups: tuple[ShareGroup, ...]


class Damage(Frozen):
    """`phases` heads every table of the section; `floor` is the floor in seconds."""

    phases: tuple[PhaseTag, ...]
    raid: tuple[PhaseTargets, ...]
    shares: tuple[AddShares, ...]
    floor: str


def _damage_phases(
    nights: Sequence[Night], spent: Sequence[PhaseTimeFacts]
) -> tuple[PhaseTag, ...]:
    """Every phase some pull spent the floor or more in, by id with « sans phase » last,
    named as the latest night that names it does."""
    kept = [row for row in spent if row.spent_ms >= PHASE_FLOOR_MS]
    names = _latest_names(
        ((row.report_code, row.phase_id, row.phase_name) for row in kept), nights
    )
    return tuple(
        sorted(
            (
                PhaseTag(phase_id=phase_id, name=names.get(phase_id))
                for phase_id in {row.phase_id for row in kept}
            ),
            key=_phase_key,
        )
    )


def _rate(
    timed: Sequence[PhaseTimeFacts],
    dealt: dict[tuple[str, int, int | None, int], int],
    game_id: int,
) -> Spread | None:
    """Damage per second on one target in one phase, over the pulls whose rows of that
    phase `timed` holds, each spent the floor or more in it; a pull that dealt the target
    nothing counts 0."""
    return spread(
        [
            1000 * dealt.get((row.report_code, row.fight_id, row.phase_id, game_id), 0)
            / row.spent_ms
            for row in timed
        ],
        per_second_text,
    )


def _raid(
    columns: Sequence[_Column],
    phases: Sequence[PhaseTag],
    spent: Sequence[PhaseTimeFacts],
    targets: Sequence[TargetDamageFacts],
    names: dict[int | None, str],
    add_types: frozenset[int],
    prefix: str = "d",
) -> tuple[PhaseTargets, ...]:
    """Per phase, each target hit in it: the parts of the boss first, every target that
    is no add type the judge found, then by the damage it took over every row given, then by
    name, with a cell for each group of pulls: a night, or on the section of kills a column.
    A target whose type is not among `add_types` is a part of the boss: a `Boss` actor, an
    NPC bearing a boss's name, or an NPC the add rule dropped for a non-positive id or game
    id."""
    dealt = {(t.report_code, t.fight_id, t.phase_id, t.game_id): t.damage for t in targets}
    shown = {phase.phase_id for phase in phases}
    listed = sorted({target.game_id for target in targets if target.phase_id in shown})
    shared = dict(zip(listed, _shared([names.get(game_id) for game_id in listed]), strict=True))
    tables = []
    for phase_index, phase in enumerate(phases):
        timed = [
            row for row in spent
            if row.phase_id == phase.phase_id and row.spent_ms >= PHASE_FLOOR_MS
        ]
        taken: Counter[int] = Counter()
        for target in targets:
            if target.phase_id == phase.phase_id:
                taken[target.game_id] += target.damage
        order = sorted(
            taken,
            key=lambda game_id: (
                game_id in add_types, -taken[game_id], names.get(game_id) or "", game_id
            ),
        )
        lines = []
        for target_index, game_id in enumerate(order):
            cells = []
            for index, column in enumerate(columns):
                rate = _rate(_within(timed, column.keys), dealt, game_id)
                cells.append(
                    TargetCell(
                        rate=rate,
                        tip_id=(
                            None if rate is None
                            else f"tip-{prefix}{phase_index}-{target_index}-n{index}"
                        ),
                    )
                )
            lines.append(
                TargetLine(
                    game_id=game_id, name=names.get(game_id),
                    part_of_boss=game_id not in add_types,
                    shares_name=shared[game_id], cells=tuple(cells),
                )
            )
        tables.append(PhaseTargets(phase=phase, targets=tuple(lines)))
    return tuple(tables)


def _shares(
    groups: Sequence[_NightPulls],
    phases: Sequence[PhaseTag],
    players: Sequence[PlayerPullsFacts],
    damage: Sequence[PlayerDamageFacts],
    names: dict[int | None, str],
    add_types: frozenset[int],
) -> tuple[AddShares, ...]:
    """Per add type the judge found, each player's share of their own damage that went to
    it, as a ratio of the night's sums: the most damaged type first. A target that is no add
    type, a part of the boss, has no table of its own and still counts in each player's
    whole, their damage to every NPC."""
    codes = [group.night.report_code for group in groups]
    whole: Counter[tuple[str, str, str | None, int | None]] = Counter()
    taken: Counter[int] = Counter()
    part: dict[tuple[str, str, str | None, int | None, int], int] = {}
    for row in damage:
        whole[(row.report_code, row.name, row.server, row.phase_id)] += row.damage
        part[(row.report_code, row.name, row.server, row.phase_id, row.game_id)] = row.damage
        if row.game_id in add_types:
            taken[row.game_id] += row.damage
    order = sorted(
        taken, key=lambda game_id: (-taken[game_id], names.get(game_id) or "", game_id)
    )
    shared = _shared([names.get(game_id) for game_id in order])
    roster = _roster(codes, players)
    tables = []
    for type_index, game_id in enumerate(order):
        by_role: dict[str | None, list[ShareLine]] = {}
        for member in roster:
            cells = tuple(
                share(
                    part.get((code, member.name, member.server, phase.phase_id, game_id), 0),
                    whole.get((code, member.name, member.server, phase.phase_id)),
                )
                for phase in phases
                for code in codes
            )
            by_role.setdefault(member.role, []).append(
                ShareLine(
                    name=member.name, server=member.server, shares_name=member.shares_name,
                    cells=cells,
                )
            )
        tables.append(
            AddShares(
                game_id=game_id,
                name=names.get(game_id),
                shares_name=shared[type_index],
                groups=tuple(
                    ShareGroup(role=role, players=tuple(by_role[role]))
                    for role in ROLE_ORDER
                    if role in by_role
                ),
            )
        )
    return tuple(tables)


def _damage(
    groups: Sequence[_NightPulls],
    spent: Sequence[PhaseTimeFacts],
    targets: Sequence[TargetDamageFacts],
    damage: Sequence[PlayerDamageFacts],
    players: Sequence[PlayerPullsFacts],
    add_types: frozenset[int],
) -> Damage:
    """The damage section. `add_types` are the game ids of the page's add lives: the
    targets the judge found to be adds, the rule of `adds.add_types` read once, at load."""
    nights = [group.night for group in groups]
    phases = _damage_phases(nights, spent)
    names = _latest_names(((t.report_code, t.game_id, t.name) for t in targets), nights)
    return Damage(
        phases=phases,
        raid=_raid(
            [_column(group.pulls) for group in groups], phases, spent, targets, names, add_types
        ),
        # With no phase to head its columns, a table of shares would have none.
        shares=_shares(groups, phases, players, damage, names, add_types) if phases else (),
        floor=seconds_text(PHASE_FLOOR_MS),
    )


# --- Face aux kills de notre niveau


class ColumnTone(StrEnum):
    """A column's colour: our latest night's, the kills', or the fastest quarter's, paler."""

    LATEST = "latest"
    KILLS = "kills"
    FASTEST = "fastest"


class LevelColumn(Frozen):
    """One column of the section: our latest night, named by `night`, or a group of kills;
    `pulls` counts its pulls, or its kills."""

    tone: ColumnTone
    night: Night | None
    pulls: int


class LevelHead(Frozen):
    """What the section reads: how many kills, and how many of them are the fastest; the
    item levels they span against ours; the days they were killed on; the partition of the
    board they were drawn from, by its name, or by its number where no draw kept a name."""

    kills: int
    fastest: int
    low: str
    high: str
    ours: str
    first: str
    last: str
    partition: str


class SpreadCell(Frozen):
    """One column's figure: a median and its range, or None where the column has none, and
    the tooltip that states them."""

    spread: Spread | None
    tip_id: str | None


class OurTempo(Frozen):
    """One phase on our latest night. `reached` pulls opened it by their loss, or by their
    end, `percent` of the night's; `opening` is when, over them; `lost` is when the pulls
    lost in it were lost. On « sans phase », which no pull opens, `reached` is None."""

    opening: Spread | None
    reached: int | None
    percent: int | None
    lost: Spread | None
    tip_id: str


class KillTempo(Frozen):
    """One phase over a group of kills: when it opened, and the time spent in it."""

    opening: Spread | None
    spent: Spread | None
    tip_id: str | None


class TempoLine(Frozen):
    """One phase. `ours` is None on a boss we never pulled."""

    phase: PhaseTag
    ours: OurTempo | None
    kills: tuple[KillTempo, ...]


class LevelClassBar(Frozen):
    """One column's deaths by class: before the loss for us, over the whole kill for the
    kills."""

    column: LevelColumn
    parts: tuple[ClassPart, ...]
    deaths: int


class LevelDeaths(Frozen):
    per_pull: tuple[SpreadCell, ...]
    legend: tuple[ClassCount, ...]
    bars: tuple[LevelClassBar, ...]
    killers: tuple[KillerLine, ...]
    killer_percent: int


class LevelAddType(Frozen):
    """One add type, as the page names it, its waves aligned by number across the columns.
    Beside our nights it is a type of « Les adds »; on the page of a boss we never pulled, one
    the kills met."""

    game_id: int
    name: str | None
    shares_name: bool
    waves: tuple[WaveLine, ...]


class AddName(Frozen):
    """A type only the kills met: named below the table, not tabled."""

    game_id: int
    name: str | None
    shares_name: bool


class Level(Frozen):
    """The section « Face aux kills de notre niveau » (design
    `2026-12-21-lab-references-design.md` section 7). Below a drawn comparison only `state`
    and `kills` speak: they say why there is none."""

    state: LevelState
    kills: int
    min_kills: int
    max_kills: int
    head: LevelHead | None = None
    columns: tuple[LevelColumn, ...] = ()
    tempo: tuple[TempoLine, ...] = ()
    durations: tuple[SpreadCell, ...] = ()
    adds: tuple[LevelAddType, ...] = ()
    kill_only: tuple[AddName, ...] = ()
    damage: tuple[PhaseTargets, ...] = ()
    deaths: LevelDeaths | None = None


def _day(ms: int) -> str:
    """A kill's day, read in UTC as a night's is, with its year: the kills span months."""
    return datetime.fromtimestamp(ms / 1000, tz=UTC).strftime("%d/%m/%Y")


def _level_head(
    kills: Sequence[ChosenKill], item_level: float, partition: int, name: str | None
) -> LevelHead:
    levels = [kill.item_level for kill in kills]
    starts = [kill.kill_start_ms for kill in kills]
    return LevelHead(
        kills=len(kills),
        fastest=sum(1 for kill in kills if kill.fastest),
        low=item_level_text(min(levels)),
        high=item_level_text(max(levels)),
        ours=item_level_text(item_level),
        first=_day(min(starts)),
        last=_day(max(starts)),
        partition=str(partition) if name is None else name,
    )


def _kill_columns(kills: Sequence[ChosenKill]) -> list[tuple[LevelColumn, _Column]]:
    """The kills nearest our item level, and the fastest quarter of them."""
    nearest = _Column(len(kills), frozenset((k.report_code, k.fight_id) for k in kills))
    quick = [kill for kill in kills if kill.fastest]
    fastest = _Column(len(quick), frozenset((k.report_code, k.fight_id) for k in quick))
    return [
        (LevelColumn(tone=ColumnTone.KILLS, night=None, pulls=nearest.pulls), nearest),
        (LevelColumn(tone=ColumnTone.FASTEST, night=None, pulls=fastest.pulls), fastest),
    ]


def _level_columns(
    pulls: Sequence[ReachFacts], latest: Night, kills: Sequence[ChosenKill]
) -> list[tuple[LevelColumn, _Column]]:
    """Our latest night, every pull of it as « Ce qui tue » and « Les adds » count them; then
    the kills' columns. The night is the one the reader took our point from: the latest by its
    report's start, then its code."""
    ours = _column(pull for pull in pulls if pull.report_code == latest.report_code)
    return [
        (LevelColumn(tone=ColumnTone.LATEST, night=latest, pulls=ours.pulls), ours),
        *_kill_columns(kills),
    ]


def _union(columns: Sequence[tuple[LevelColumn, _Column]]) -> frozenset[tuple[str, int]]:
    """Every pull of the section: ours and the kills; the fastest are among the kills."""
    return frozenset(key for _, column in columns for key in column.keys)


def _apart(
    columns: Sequence[tuple[LevelColumn, _Column]],
) -> tuple[_Column | None, list[_Column]]:
    """Our night's column, None on a boss we never pulled, and the kills'."""
    ours = next((column for head, column in columns if head.night is not None), None)
    return ours, [column for head, column in columns if head.night is None]


def _our_tempo(
    index: int, phase: PhaseTag, pulls: Sequence[ReachFacts], openings: Sequence[OpeningFacts]
) -> OurTempo:
    reach = {(pull.report_code, pull.fight_id): pull.reach_ms for pull in pulls}
    opened = [
        opening.opened_at_ms
        for opening in _within(openings, frozenset(reach))
        if opening.phase_id == phase.phase_id
        and opening.opened_at_ms <= reach[(opening.report_code, opening.fight_id)]
    ]
    lost = [
        pull.reach_ms
        for pull in pulls
        if pull.outcome is Outcome.LOST and pull.phase_id == phase.phase_id
    ]
    reached = None if phase.phase_id is None else len(opened)
    return OurTempo(
        opening=spread(opened, clock),
        reached=reached,
        percent=None if reached is None else share(reached, len(pulls)),
        lost=spread(lost, clock),
        tip_id=f"tip-vt{index}-n0",
    )


def _kill_tempo(
    index: int,
    column_index: int,
    phase: PhaseTag,
    column: _Column,
    openings: Sequence[OpeningFacts],
    spent: Sequence[PhaseTimeFacts],
) -> KillTempo:
    opening = spread(
        [o.opened_at_ms for o in _within(openings, column.keys) if o.phase_id == phase.phase_id],
        clock,
    )
    time = spread(
        [s.spent_ms for s in _within(spent, column.keys) if s.phase_id == phase.phase_id], clock
    )
    return KillTempo(
        opening=opening,
        spent=time,
        tip_id=None if opening is None and time is None else f"tip-vt{index}-n{column_index}",
    )


def _tempo(
    columns: Sequence[tuple[LevelColumn, _Column]],
    pulls: Sequence[ReachFacts],
    openings: Sequence[OpeningFacts],
    spent: Sequence[PhaseTimeFacts],
    nights: Sequence[Night],
) -> tuple[TempoLine, ...]:
    """A line for each phase some column opened, or some pull of ours was lost in: by id,
    with « sans phase » last, named as our latest night names it, else as the kills do."""
    ours, kills = _apart(columns)
    our_pulls = [] if ours is None else _within(pulls, ours.keys)
    seen = _within(openings, _union(columns))
    lost = [pull for pull in our_pulls if pull.outcome is Outcome.LOST]
    named: list[tuple[str, int | None, str | None]] = [
        *((o.report_code, o.phase_id, o.name) for o in seen),
        *((p.report_code, p.phase_id, p.phase_name) for p in lost),
    ]
    names = _latest_names(named, nights)
    ids: set[int | None] = {*(o.phase_id for o in seen), *(p.phase_id for p in lost)}
    phases = sorted(
        (PhaseTag(phase_id=phase_id, name=names.get(phase_id)) for phase_id in ids),
        key=_phase_key,
    )
    return tuple(
        TempoLine(
            phase=phase,
            ours=None if ours is None else _our_tempo(index, phase, our_pulls, openings),
            kills=tuple(
                _kill_tempo(index, column_index, phase, column, openings, spent)
                for column_index, column in enumerate(kills, start=1)
            ),
        )
        for index, phase in enumerate(phases)
    )


def _durations(
    columns: Sequence[tuple[LevelColumn, _Column]],
    pulls: Sequence[ReachFacts],
    kills: Sequence[ChosenKill],
) -> tuple[SpreadCell, ...]:
    """How long a kill took: ours, where the section has our night and it holds one, then each
    group of kills'."""
    ours, groups = _apart(columns)
    lengths = {(kill.report_code, kill.fight_id): kill.duration_ms for kill in kills}
    cells = [spread([lengths[key] for key in column.keys], clock) for column in groups]
    if ours is not None:
        won = [
            pull.reach_ms for pull in _within(pulls, ours.keys) if pull.outcome is Outcome.KILL
        ]
        cells.insert(0, spread(won, clock))
    return tuple(
        SpreadCell(spread=cell, tip_id=None if cell is None else f"tip-vu-n{index}")
        for index, cell in enumerate(cells)
    )


def _level_adds(
    columns: Sequence[tuple[LevelColumn, _Column]],
    types: Sequence[AddType],
    lives: Sequence[AddLifeFacts],
) -> tuple[tuple[LevelAddType, ...], tuple[AddName, ...]]:
    """The types of « Les adds » some pull of the section met before its loss or its end, in
    the page's order and named as it names them; then the types only the kills met, the most
    arrivals first."""
    by_type: dict[int, list[AddLifeFacts]] = {}
    for life in _within(lives, _union(columns)):
        if _before_loss(life):
            by_type.setdefault(life.game_id, []).append(life)
    groups = [column for _, column in columns]
    met = [kind for kind in types if kind.game_id in by_type]
    tabled = tuple(
        LevelAddType(
            game_id=kind.game_id,
            name=kind.name,
            shares_name=kind.shares_name,
            waves=_waves(groups, by_type[kind.game_id], type_index, "vw"),
        )
        for type_index, kind in enumerate(met)
    )
    page = {kind.game_id for kind in types}
    names = _latest_names(((life.report_code, life.game_id, life.name) for life in lives), [])
    others = sorted(
        (game_id for game_id in by_type if game_id not in page),
        key=lambda game_id: (-len(by_type[game_id]), names.get(game_id) or "", game_id),
    )
    shared = _shared(
        [*(kind.name for kind in types), *(names.get(game_id) for game_id in others)]
    )[len(types):]
    return tabled, tuple(
        AddName(game_id=game_id, name=names.get(game_id), shares_name=shares)
        for game_id, shares in zip(others, shared, strict=True)
    )


def _kill_adds(
    columns: Sequence[tuple[LevelColumn, _Column]], lives: Sequence[AddLifeFacts]
) -> tuple[LevelAddType, ...]:
    """Every type the kills met before their end, the most arrivals first."""
    by_type: dict[int, list[AddLifeFacts]] = {}
    for life in lives:
        if _before_loss(life):
            by_type.setdefault(life.game_id, []).append(life)
    names = _latest_names(((life.report_code, life.game_id, life.name) for life in lives), [])
    met = sorted(
        by_type, key=lambda game_id: (-len(by_type[game_id]), names.get(game_id) or "", game_id)
    )
    groups = [column for _, column in columns]
    return tuple(
        LevelAddType(
            game_id=game_id, name=names.get(game_id), shares_name=shares,
            waves=_waves(groups, by_type[game_id], index, "vw"),
        )
        for index, (game_id, shares) in enumerate(
            zip(met, _shared([names.get(game_id) for game_id in met]), strict=True)
        )
    )


def _level_damage(
    columns: Sequence[tuple[LevelColumn, _Column]],
    nights: Sequence[Night],
    spent: Sequence[PhaseTimeFacts],
    targets: Sequence[TargetDamageFacts],
    add_types: frozenset[int],
) -> tuple[PhaseTargets, ...]:
    """Damage per second on each target, phase by phase, by part 3b's rules, over the pulls of
    the section: the phases some column spent the floor in, the parts of the boss first."""
    keys = _union(columns)
    timed = _within(spent, keys)
    hit = _within(targets, keys)
    names = _latest_names(((t.report_code, t.game_id, t.name) for t in hit), nights)
    return _raid(
        [column for _, column in columns], _damage_phases(nights, timed), timed, hit, names,
        add_types, "vd",
    )


def _level_deaths(
    columns: Sequence[tuple[LevelColumn, _Column]],
    pulls: Sequence[ReachFacts],
    deaths: Sequence[CountedDeathFacts],
    reads_falls: bool,
) -> LevelDeaths:
    """Each column's deaths: per pull, by class, and by killing ability, the first leading."""
    found = [_within(deaths, column.keys) for _, column in columns]
    per_pull = [
        spread([pull.deaths_before_loss for pull in _within(pulls, column.keys)], count_text)
        for _, column in columns
    ]
    return LevelDeaths(
        per_pull=tuple(
            SpreadCell(spread=cell, tip_id=None if cell is None else f"tip-vm-n{index}")
            for index, cell in enumerate(per_pull)
        ),
        legend=class_counts(
            (death.death_class for death in _within(deaths, _union(columns))), reads_falls
        ),
        bars=tuple(
            LevelClassBar(
                column=column, parts=_class_parts(own, f"tip-vb{index}"), deaths=len(own)
            )
            for index, ((column, _), own) in enumerate(zip(columns, found, strict=True))
        ),
        killers=_killers([column.pulls for _, column in columns], found, "vk", 0),
        killer_percent=KILLER_PERCENT,
    )


def _level(rows: BossRows, nights: Sequence[Night], types: Sequence[AddType]) -> Level:
    level = rows.level
    if level.state is not LevelState.DRAWN:
        return Level(
            state=level.state, kills=len(level.kills), min_kills=MIN_KILLS,
            max_kills=DEFAULT_COUNT,
        )
    ours = next((night for night in nights if night.report_code == level.report_code), None)
    if ours is None or level.item_level is None or level.partition is None:
        raise ValueError(
            "A drawn comparison needs our night on the page, its item level and the draw's "
            "partition"
        )
    columns = _level_columns(rows.pulls, ours, level.kills)
    pulls = (*rows.pulls, *level.pulls)
    lives = (*rows.adds, *level.adds)
    adds, kill_only = _level_adds(columns, types, lives)
    return Level(
        state=level.state,
        kills=len(level.kills),
        min_kills=MIN_KILLS,
        max_kills=DEFAULT_COUNT,
        head=_level_head(level.kills, level.item_level, level.partition, level.partition_name),
        columns=tuple(column for column, _ in columns),
        tempo=_tempo(
            columns, pulls, (*rows.openings, *level.openings),
            (*rows.phase_time, *level.phase_time), nights,
        ),
        durations=_durations(columns, pulls, level.kills),
        adds=adds,
        kill_only=kill_only,
        damage=_level_damage(
            columns, nights, (*rows.phase_time, *level.phase_time),
            (*rows.targets, *level.targets), frozenset(life.game_id for life in lives),
        ),
        deaths=_level_deaths(
            columns, pulls, (*rows.deaths, *level.deaths), rows.reads_falls
        ),
    )


def build_kills_level(level: LevelRows, reads_falls: bool) -> Level:
    """The section's tables over the kills alone, for a boss we never pulled: each figure as the
    section reads it, without our column (design `2026-12-29-lab-prepare-boss-design.md`
    section 5). The caller has checked that the comparison is drawn."""
    if level.item_level is None or level.partition is None:
        raise ValueError("The kills of a boss we never pulled need a point and a partition")
    columns = _kill_columns(level.kills)
    return Level(
        state=level.state,
        kills=len(level.kills),
        min_kills=MIN_KILLS,
        max_kills=DEFAULT_COUNT,
        head=_level_head(level.kills, level.item_level, level.partition, level.partition_name),
        columns=tuple(column for column, _ in columns),
        tempo=_tempo(columns, level.pulls, level.openings, level.phase_time, []),
        durations=_durations(columns, level.pulls, level.kills),
        adds=_kill_adds(columns, level.adds),
        damage=_level_damage(
            columns, [], level.phase_time, level.targets,
            frozenset(life.game_id for life in level.adds),
        ),
        deaths=_level_deaths(columns, level.pulls, level.deaths, reads_falls),
    )


# --- The page


class BossPage(Frozen):
    """The page. `wide_nights` are the nights « Les joueurs » and « Les adds » show, the
    latest, and `left_out` counts the others; everything else shows every one of `nights`.
    `classes` are the classes of death a legend of the page shows, each explained once.
    `spells` and `mobs` hold the tooltip of each ability and monster the page names, by its
    id, where there is something to say; `reviewed` is the day the owner last read the
    boss's sentences, None where it has none."""

    encounter_id: int
    boss: str
    difficulty: int
    nights: tuple[Night, ...]
    wide_nights: tuple[Night, ...]
    left_out: int
    heads: tuple[NightHead, ...]
    pulls: int
    kills: int
    call_deaths: int
    wall: Wall
    killing: Killing
    classes: tuple[DeathClass, ...]
    roles: tuple[RoleGroup, ...]
    reads_falls: bool
    adds: Adds
    damage: Damage
    level: Level
    spells: dict[int, Spell]
    mobs: dict[int, Mob]
    reviewed: str | None
    mechanics: tuple[MechanicSection, ...] = ()


def _sections(
    read: Sequence[MechanicFacts], nights: Sequence[str]
) -> tuple[MechanicSection, ...]:
    """Each mechanic's section, one column per night, in the page's order."""
    return tuple(
        section(
            facts,
            None
            if facts.facts is None
            else mechanics.named(facts.mechanic).boss_view(facts.facts, nights),
        )
        for facts in read
    )


def _shown_classes(killing: Killing, level: Level) -> tuple[DeathClass, ...]:
    """The classes our legend or the kills' shows, in the order the pages draw them."""
    others = () if level.deaths is None else level.deaths.legend
    shown = {found.death_class for found in (*killing.legend, *others)}
    return tuple(each for each in CLASS_ORDER if each in shown)


def _killing_spells(killing: Killing, level: Level) -> dict[int, str]:
    """The abilities our table of killers names, or the one facing the kills."""
    others = () if level.deaths is None else level.deaths.killers
    return {
        line.ability_id: line.ability
        for line in (*killing.killers, *others)
        if line.ability_id is not None and line.ability is not None
    }


def _named_mobs(adds: Adds, damage: Damage, level: Level) -> dict[int, str | None]:
    """The monsters a heading or a row of the page names: the adds, the targets, and those
    only the kills met."""
    named: tuple[AddType | LevelAddType | AddName | TargetLine, ...] = (
        *adds.types, *level.adds, *level.kill_only,
        *(target for table in (*damage.raid, *level.damage) for target in table.targets),
    )
    return {each.game_id: each.name for each in named}


def build_boss_page(rows: BossRows) -> BossPage:
    nights = name_nights(rows.nights)
    groups = _by_night(nights, rows.pulls)
    axis_ms = _axis_ms(groups)
    adds = _adds(groups, rows.adds, axis_ms)
    killing = _killing(groups, rows.deaths, rows.reads_falls)
    level = _level(rows, nights, adds.types)
    damage = _damage(
        groups, rows.phase_time, rows.targets, rows.player_damage, rows.players,
        frozenset(life.game_id for life in rows.adds),
    )
    return BossPage(
        encounter_id=rows.encounter_id,
        boss=rows.boss,
        difficulty=rows.difficulty,
        nights=nights,
        wide_nights=nights[-WIDE_NIGHTS:],
        left_out=len(nights[:-WIDE_NIGHTS]),
        heads=tuple(_head(group) for group in groups),
        pulls=sum(len(group.pulls) for group in groups),
        kills=sum(_count(group, Outcome.KILL) for group in groups),
        call_deaths=WIPE_CALL_DEATHS,
        wall=_wall(groups, nights, rows.openings, axis_ms),
        killing=killing,
        classes=_shown_classes(killing, level),
        roles=_roles(groups, rows.players, rows.deaths),
        reads_falls=rows.reads_falls,
        adds=adds,
        damage=damage,
        level=level,
        spells=spell_tips(
            _killing_spells(killing, level), rows.spells,
            ((death.killing_ability_id, death.death_class) for death in rows.deaths),
            rows.glossary,
        ),
        mobs=mob_tips(_named_mobs(adds, damage, level), rows.mobs, rows.glossary),
        reviewed=rows.glossary.reviewed,
        mechanics=_sections(rows.mechanics, [night.report_code for night in nights]),
    )

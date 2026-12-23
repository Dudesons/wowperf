# ABOUTME: The night page's view model, and the pure builder that fills it from the lab's rows.
# ABOUTME: Python computes and formats every figure; the template writes every sentence, in French.

from collections.abc import Iterable, Sequence
from datetime import UTC, datetime

from wowperf.domain.analysis.death_kinds import ONE_HIT_SHARE, WINDOW_MS, WINDOW_SHARE
from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
from wowperf.domain.base import Frozen
from wowperf.lab import mechanics
from wowperf.lab.falls import (
    CASCADE_HALF_WINDOW_MS,
    CASCADE_ROSTER_SHARE,
    EDGE_SHARE,
    LOOK_BACK_MS,
    LabKind,
    LossReason,
)
from wowperf.lab.figures import Spread, clock, percent_text, seconds_text, share, spread
from wowperf.lab.nights import REPORT_URL
from wowperf.lab.sections import MechanicFacts, MechanicSection, section
from wowperf.lab.wipe_calls import Suicide

KIND_ORDER = (
    LabKind.SCRIPTED, LabKind.ONE_SHOT, LabKind.BURST, LabKind.ATTRITION, LabKind.FALL,
    LabKind.UNJUDGED,
)
TICK_MS = 60_000


class PullFacts(Frozen):
    """One pull, as the `wipe_summary` view reads it."""

    fight_id: int
    kill: bool
    boss_percentage: float | None
    start_ms: int
    end_ms: int
    deaths_before_loss: int
    lost_at_ms: int | None
    loss_reason: LossReason | None


class DeathFacts(Frozen):
    """One death counted before its pull's loss, as the `death_detail` view reads it."""

    fight_id: int
    order: int
    at_ms: int
    is_loss: bool
    kind: LabKind
    player: str
    ability: str | None
    max_hit_points: int | None
    killing_hit: int | None
    window_damage: int | None


class KillerFacts(Frozen):
    """One killing ability's deaths before the loss, by kind, from `killing_abilities`.
    A fall names no ability, so falls sit in the row whose ability is None."""

    ability: str | None
    ability_id: int | None = None
    scripted: int
    one_shot: int
    burst: int
    attrition: int
    fall: int
    unjudged: int


class PooledFacts(Frozen):
    """One player's defensive or consumable, its states pooled over the night's deaths."""

    group: str
    player: str
    ability: str
    ability_id: int | None = None
    deaths: int
    ready: int
    held: int
    faded: int
    pressed: int
    cooldown: int
    unjudged: int
    unseen: int


class NightRows(Frozen):
    """Everything the page reads for one boss on one night, our side only.

    `left_out` names the boss's pulls at another difficulty than its first
    pull's: the page leaves them out, and the command says so.

    `suicide` and `lead_ms` are the wipe-call rule the boss's pulls were read under,
    both None for a boss whose file holds no `[wipe_call]`.
    """

    report_code: str
    boss: str
    difficulty: int
    report_start_ms: int | None
    pulls: tuple[PullFacts, ...]
    deaths: tuple[DeathFacts, ...]
    killers: tuple[KillerFacts, ...]
    pooled: tuple[PooledFacts, ...]
    left_out: tuple[int, ...]
    suicide: Suicide | None
    lead_ms: int | None
    mechanics: tuple[MechanicFacts, ...] = ()


class Mark(Frozen):
    tip_id: str
    left: float
    kind: LabKind
    order: int
    clock: str
    player: str
    ability: str | None
    is_loss: bool
    hit_share: int | None
    window_share: int | None


class PullRow(Frozen):
    fight_id: int
    attempt: int
    tip_id: str
    link: str
    duration: str
    width: float
    kill: bool
    boss_percent: str | None
    deaths_before_loss: int
    lost_clock: str | None
    lost_left: float | None
    loss_reason: LossReason | None
    marks: tuple[Mark, ...]


class KindCount(Frozen):
    kind: LabKind
    count: int


class KillerRow(Frozen):
    ability: str | None
    is_fall: bool
    deaths: int
    width: float
    kinds: tuple[KindCount, ...]


class Tick(Frozen):
    left: float
    clock: str


class KeyFigures(Frozen):
    """The header's figures over one night's pulls: this page's, and those of the nights before
    it beneath them."""

    pulls: int
    kills: int
    best_wipe: str | None
    duration: Spread | None
    first_death: Spread | None
    lost_at: Spread | None


class NightPage(Frozen):
    """The page, every figure formatted; its stated rules come from the code applying them."""

    report_code: str
    report_link: str
    boss: str
    difficulty: int
    date: str | None
    pulls: tuple[PullRow, ...]
    figures: KeyFigures
    kind_counts: tuple[KindCount, ...]
    killers: tuple[KillerRow, ...]
    defensives: tuple[PooledFacts, ...]
    consumables: tuple[PooledFacts, ...]
    ticks: tuple[Tick, ...]
    call_deaths: int
    one_hit_percent: int
    window_percent: int
    window_seconds: int
    run_up_seconds: int
    suicide: Suicide | None
    call_lead: str | None
    edge_percentile: int
    look_back_seconds: int
    cascade_percent: int
    cascade_seconds: str
    mechanics: tuple[MechanicSection, ...] = ()


def at_left(ms: float, axis_ms: float) -> float:
    """Where a moment, or a length, sits along an axis, as a percentage of its width."""
    return round(100 * ms / axis_ms, 2)


def _marks(pull: PullFacts, deaths: Sequence[DeathFacts], axis_ms: int) -> tuple[Mark, ...]:
    return tuple(
        Mark(
            tip_id=f"tip-d{pull.fight_id}-{death.order}",
            left=at_left(death.at_ms, axis_ms),
            kind=death.kind,
            order=death.order,
            clock=clock(death.at_ms),
            player=death.player,
            ability=death.ability,
            is_loss=death.is_loss,
            hit_share=share(death.killing_hit, death.max_hit_points),
            window_share=share(death.window_damage, death.max_hit_points),
        )
        for death in sorted(deaths, key=lambda death: death.order)
    )


def _pull_row(
    attempt: int,
    pull: PullFacts,
    deaths: Sequence[DeathFacts],
    report_code: str,
    axis_ms: int,
) -> PullRow:
    length = pull.end_ms - pull.start_ms
    lost = pull.lost_at_ms
    return PullRow(
        fight_id=pull.fight_id,
        attempt=attempt,
        tip_id=f"tip-p{pull.fight_id}",
        link=f"{REPORT_URL}{report_code}#fight={pull.fight_id}",
        duration=clock(length),
        width=at_left(length, axis_ms),
        kill=pull.kill,
        boss_percent=(
            None if pull.kill or pull.boss_percentage is None
            else percent_text(pull.boss_percentage)
        ),
        deaths_before_loss=pull.deaths_before_loss,
        lost_clock=None if lost is None else clock(lost),
        lost_left=None if lost is None else at_left(lost, axis_ms),
        loss_reason=pull.loss_reason,
        marks=_marks(pull, deaths, axis_ms),
    )


def kind_counts(kinds: Iterable[LabKind], reads_falls: bool) -> tuple[KindCount, ...]:
    """Every kind with its count. The unknown only when some death reads as it, and the
    fall only on a boss whose `[wipe_call]` reads falls."""
    found = list(kinds)
    counts = tuple(KindCount(kind=kind, count=found.count(kind)) for kind in KIND_ORDER)
    hidden_at_zero = {LabKind.UNJUDGED} if reads_falls else {LabKind.UNJUDGED, LabKind.FALL}
    return tuple(c for c in counts if c.count or c.kind not in hidden_at_zero)


def _kinds_of(killer: KillerFacts) -> tuple[KindCount, ...]:
    found = {
        LabKind.SCRIPTED: killer.scripted,
        LabKind.ONE_SHOT: killer.one_shot,
        LabKind.BURST: killer.burst,
        LabKind.ATTRITION: killer.attrition,
        LabKind.FALL: killer.fall,
        LabKind.UNJUDGED: killer.unjudged,
    }
    return tuple(KindCount(kind=kind, count=found[kind]) for kind in KIND_ORDER if found[kind])


def _id_key(ability_id: int | None) -> tuple[bool, int]:
    """An ability id as a sort key that makes no id a tie: a missing one sorts first."""
    return (ability_id is not None, ability_id or 0)


def _split_falls(killer: KillerFacts) -> tuple[KillerFacts, ...]:
    """A killer's falls as a row of their own: a fall names no ability, and is not an
    unnamed one. The rest stays, unless nothing is left of it."""
    if not killer.fall:
        return (killer,)
    falls = KillerFacts(
        ability=None, ability_id=None, scripted=0, one_shot=0, burst=0, attrition=0,
        fall=killer.fall, unjudged=0,
    )
    rest = killer.model_copy(update={"fall": 0})
    return (falls, rest) if _kinds_of(rest) else (falls,)


def _killer_rows(killers: Sequence[KillerFacts]) -> tuple[KillerRow, ...]:
    """Largest first, each bar as wide as its share of the largest; falls on a bar of their
    own, before an unnamed bar of the same count."""
    split = [part for killer in killers for part in _split_falls(killer)]
    totals = [(sum(count.count for count in _kinds_of(k)), k) for k in split]
    largest = max((total for total, _ in totals), default=0)
    ordered = sorted(
        totals,
        key=lambda pair: (
            -pair[0], pair[1].ability or "", _id_key(pair[1].ability_id), not pair[1].fall
        ),
    )
    return tuple(
        KillerRow(
            ability=killer.ability, is_fall=bool(killer.fall), deaths=total,
            width=at_left(total, largest), kinds=_kinds_of(killer),
        )
        for total, killer in ordered
    )


def _pooled(pooled: Sequence[PooledFacts], group: str) -> tuple[PooledFacts, ...]:
    """One group's rows, readiest first. A tool never seen at any of its deaths is left out:
    a talent not taken looks exactly like a button never pressed."""
    rows = [row for row in pooled if row.group == group and row.unseen < row.deaths]
    return tuple(
        sorted(
            rows,
            key=lambda row: (
                -row.ready, -row.deaths, row.player, row.ability, _id_key(row.ability_id)
            ),
        )
    )


def ticks(axis_ms: int) -> tuple[Tick, ...]:
    return tuple(
        Tick(left=at_left(ms, axis_ms), clock=clock(ms)) for ms in range(0, axis_ms + 1, TICK_MS)
    )


def _date(report_start_ms: int | None) -> str | None:
    """The night's date, read in UTC: a European raid logs its start the same day there."""
    if report_start_ms is None:
        return None
    return datetime.fromtimestamp(report_start_ms / 1000, tz=UTC).strftime("%d/%m/%Y")


def _sections(rows: NightRows, attempts: dict[int, int]) -> tuple[MechanicSection, ...]:
    """Each mechanic's section, `attempts` numbering the pulls as the pull table does."""
    return tuple(
        section(
            facts,
            None
            if facts.facts is None
            else mechanics.named(facts.mechanic).night_view(
                facts.facts, attempts, rows.difficulty
            ),
        )
        for facts in rows.mechanics
    )


def key_figures(pulls: Sequence[PullFacts], deaths: Sequence[DeathFacts]) -> KeyFigures:
    wipes = [
        percent
        for pull in pulls
        if not pull.kill and (percent := pull.boss_percentage) is not None
    ]
    losses = [lost for pull in pulls if (lost := pull.lost_at_ms) is not None]
    return KeyFigures(
        pulls=len(pulls),
        kills=sum(1 for pull in pulls if pull.kill),
        best_wipe=percent_text(min(wipes)) if wipes else None,
        duration=spread([pull.end_ms - pull.start_ms for pull in pulls], clock),
        first_death=spread([death.at_ms for death in deaths if death.order == 1], clock),
        lost_at=spread(losses, clock),
    )


def build_night_page(rows: NightRows) -> NightPage:
    pulls = sorted(rows.pulls, key=lambda pull: pull.start_ms)
    axis_ms = max((pull.end_ms - pull.start_ms for pull in pulls), default=0) or 1
    by_fight: dict[int, list[DeathFacts]] = {}
    for death in rows.deaths:
        by_fight.setdefault(death.fight_id, []).append(death)
    return NightPage(
        report_code=rows.report_code,
        report_link=f"{REPORT_URL}{rows.report_code}",
        boss=rows.boss,
        difficulty=rows.difficulty,
        date=_date(rows.report_start_ms),
        pulls=tuple(
            _pull_row(attempt, pull, by_fight.get(pull.fight_id, []), rows.report_code, axis_ms)
            for attempt, pull in enumerate(pulls, start=1)
        ),
        figures=key_figures(pulls, rows.deaths),
        kind_counts=kind_counts(
            (death.kind for death in rows.deaths), reads_falls=rows.suicide is Suicide.FALL
        ),
        killers=_killer_rows(rows.killers),
        defensives=_pooled(rows.pooled, "own"),
        consumables=_pooled(rows.pooled, "consumable"),
        ticks=ticks(axis_ms),
        call_deaths=WIPE_CALL_DEATHS,
        one_hit_percent=round(100 * ONE_HIT_SHARE),
        window_percent=round(100 * WINDOW_SHARE),
        window_seconds=WINDOW_MS // 1000,
        run_up_seconds=round(RUN_UP_SECONDS),
        suicide=rows.suicide,
        call_lead=None if rows.lead_ms is None else seconds_text(rows.lead_ms),
        edge_percentile=round(100 * EDGE_SHARE),
        look_back_seconds=LOOK_BACK_MS // 1000,
        cascade_percent=round(100 * CASCADE_ROSTER_SHARE),
        cascade_seconds=seconds_text(CASCADE_HALF_WINDOW_MS),
        mechanics=_sections(
            rows, {pull.fight_id: attempt for attempt, pull in enumerate(pulls, start=1)}
        ),
    )

# ABOUTME: The night page's view model, and the pure builder that fills it from the lab's rows.
# ABOUTME: Python computes and formats every figure; the template writes every sentence, in French.

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime

from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
from wowperf.domain.base import Frozen
from wowperf.domain.season import Defensives
from wowperf.lab import mechanics
from wowperf.lab.card_rows import NO_CARD_ROWS, CardRows
from wowperf.lab.contacts_model import NO_CONTACTS, ContactsView
from wowperf.lab.death_classes import (
    ClassCount,
    DeathClass,
    DeathSpeed,
    class_counts,
    classes_found,
    death_class,
    death_speed,
)
from wowperf.lab.death_tools import (
    ConsumableTable,
    DefensiveTable,
    Tool,
    consumable_table,
    defensive_table,
)
from wowperf.lab.defensive_tips import (
    NO_DEFENSIVES,
    DeathPlace,
    DefensiveTip,
    OwnDeath,
    OwnTool,
    defensive_tips,
)
from wowperf.lab.falls import (
    CASCADE_HALF_WINDOW_MS,
    CASCADE_ROSTER_SHARE,
    EDGE_SHARE,
    LOOK_BACK_MS,
    LabKind,
    LossReason,
)
from wowperf.lab.figures import Spread, clock, percent_text, seconds_text, share, spread
from wowperf.lab.glossary import NO_GLOSSARY, Glossary
from wowperf.lab.nights import REPORT_URL
from wowperf.lab.reductions import FatalBlow, Removed
from wowperf.lab.sections import MechanicFacts, MechanicSection, section
from wowperf.lab.spell_facts import Spell, SpellFacts, spell_tips
from wowperf.lab.wipe_calls import Suicide

TICK_MS = 60_000

RULE_GAP_PERMILLE = 250
"""Two phase names closer than this, in thousandths of the time axis, sit on separate lines
above the chart, so that no name runs over another."""
RULE_PX = 16
"""The height of one line of phase names, in pixels."""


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
    """One death counted before its pull's loss, as the `death_detail` view reads it, and the
    phase it came in, None where the log had none open."""

    fight_id: int
    order: int
    at_ms: int
    is_loss: bool
    kind: LabKind
    player: str
    server: str | None
    class_name: str | None
    spec: str | None
    ability: str | None
    ability_id: int | None
    max_hit_points: int | None
    killing_hit: int | None
    window_damage: int | None
    took_ms: int | None
    hits: int | None
    phase_id: int | None = None

    @property
    def death_class(self) -> DeathClass:
        return death_class(self.kind, self.took_ms)


class ToolFacts(Frozen):
    """The state, at one counted death, of one of the player's own defensives, `group` "own",
    or of one of their consumables, `group` "consumable". `seconds` goes with the state: since
    when it was ready or pressed, or until it is back."""

    fight_id: int
    order: int
    group: str
    ability_id: int | None
    ability: str
    state: str
    seconds: float | None = None


class PooledFacts(Frozen):
    """One player's defensive, its states pooled over the night's deaths."""

    player: str
    server: str | None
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

    @property
    def unknown(self) -> int:
        """Pressed, or not judged: either way the log does not say if it covered the blow."""
        return self.pressed + self.unjudged


class NightRows(Frozen):
    """Everything the page reads for one boss on one night, our side only.

    `left_out` names the boss's pulls at another difficulty than its first
    pull's: the page leaves them out, and the command says so.

    `suicide` and `lead_ms` are the wipe-call rule the boss's pulls were read under,
    both None for a boss whose file holds no `[wipe_call]`.

    `base_defensives` is the project's list, for the cooldowns the tooltips state, and
    `defensive_sentences` what the lab says of each defensive. `removed` is what our hits say
    each takes off, and `blows` the hits that killed.

    `cards` is what the death cards read beside the rest, and `phases` the name of each phase the
    boss's pulls went through, by its id.
    """

    report_code: str
    boss: str
    difficulty: int
    report_start_ms: int | None
    pulls: tuple[PullFacts, ...]
    deaths: tuple[DeathFacts, ...]
    tools: tuple[ToolFacts, ...]
    pooled: tuple[PooledFacts, ...]
    left_out: tuple[int, ...]
    suicide: Suicide | None
    lead_ms: int | None
    mechanics: tuple[MechanicFacts, ...] = ()
    spells: tuple[SpellFacts, ...] = ()
    glossary: Glossary = NO_GLOSSARY
    base_defensives: Defensives = NO_DEFENSIVES
    defensive_sentences: Glossary = NO_GLOSSARY
    removed: tuple[Removed, ...] = ()
    blows: tuple[FatalBlow, ...] = ()
    cards: CardRows = NO_CARD_ROWS
    phases: dict[int, str] = {}


class Mark(Frozen):
    tip_id: str
    left: float
    death_class: DeathClass
    order: int
    clock: str
    player: str
    ability: str | None
    ability_id: int | None
    is_loss: bool
    hit_share: int | None
    window_share: int | None
    speed: DeathSpeed | None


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


def killer_key(is_fall: bool, ability_id: int | None) -> str:
    """What the deaths of one bar of « Ce qui tue » share, as the page's links name it."""
    if is_fall:
        return "chute"
    return "sans-nom" if ability_id is None else str(ability_id)


class KillerRow(Frozen):
    ability: str | None
    ability_id: int | None
    is_fall: bool
    deaths: int
    width: float
    classes: tuple[ClassCount, ...]

    @property
    def key(self) -> str:
        return killer_key(self.is_fall, self.ability_id)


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
    """The page, every figure formatted; its stated rules come from the code applying them.
    `spells` holds the tooltip of each ability it names by its id, and `reviewed` the day the
    owner last read the boss's sentences, None where it has none. `defensive_tips` and
    `defensives_reviewed` are the same for the players' own defensives. `contacts` is the
    section on how often each measured ability hits us."""

    report_code: str
    report_link: str
    boss: str
    difficulty: int
    date: str | None
    pulls: tuple[PullRow, ...]
    figures: KeyFigures
    classes: tuple[ClassCount, ...]
    killers: tuple[KillerRow, ...]
    defensives: DefensiveTable
    pooled: tuple[PooledFacts, ...]
    defensive_tips: dict[OwnTool, DefensiveTip]
    defensives_reviewed: str | None
    consumables: ConsumableTable
    ticks: tuple[Tick, ...]
    call_deaths: int
    run_up_seconds: int
    suicide: Suicide | None
    call_lead: str | None
    edge_percentile: int
    look_back_seconds: int
    cascade_percent: int
    cascade_seconds: str
    spells: dict[int, Spell]
    reviewed: str | None
    contacts: ContactsView = NO_CONTACTS
    mechanics: tuple[MechanicSection, ...] = ()


def at_left(ms: float, axis_ms: float) -> float:
    """Where a moment, or a length, sits along an axis, as a percentage of its width."""
    return round(100 * ms / axis_ms, 2)


def _marks(pull: PullFacts, deaths: Sequence[DeathFacts], axis_ms: int) -> tuple[Mark, ...]:
    return tuple(
        Mark(
            tip_id=f"tip-d{pull.fight_id}-{death.order}",
            left=at_left(death.at_ms, axis_ms),
            death_class=death.death_class,
            order=death.order,
            clock=clock(death.at_ms),
            player=death.player,
            ability=death.ability,
            ability_id=death.ability_id,
            is_loss=death.is_loss,
            hit_share=share(death.killing_hit, death.max_hit_points),
            window_share=share(death.window_damage, death.max_hit_points),
            speed=death_speed(death.took_ms, death.hits),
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


def _id_key(ability_id: int | None) -> tuple[bool, int]:
    """An ability id as a sort key that makes no id a tie: a missing one sorts first."""
    return (ability_id is not None, ability_id or 0)


def _killer_rows(deaths: Sequence[DeathFacts]) -> tuple[KillerRow, ...]:
    """One bar for each killing ability, the largest first, each as wide as its share of the
    largest. A fall names no ability, and is not an unnamed one: falls have a bar of their
    own, before an unnamed bar of the same count."""
    killers: dict[tuple[bool, int | None], list[DeathFacts]] = {}
    for death in deaths:
        killers.setdefault((death.kind is LabKind.FALL, death.ability_id), []).append(death)
    largest = max((len(killed) for killed in killers.values()), default=0)
    ordered = sorted(
        killers.items(),
        key=lambda pair: (
            -len(pair[1]), pair[1][0].ability or "", _id_key(pair[0][1]), not pair[0][0]
        ),
    )
    return tuple(
        KillerRow(
            ability=killed[0].ability, ability_id=ability_id, is_fall=is_fall,
            deaths=len(killed),
            width=at_left(len(killed), largest),
            classes=classes_found(death.death_class for death in killed),
        )
        for (is_fall, ability_id), killed in ordered
    )


def _with_tools(
    rows: NightRows, group: str, attempts: Mapping[int, int]
) -> tuple[OwnDeath, ...]:
    """Each counted death with its player's tools of `group` at it, none where the log says
    nothing. `attempts` numbers the pulls as the page does."""
    tools: dict[tuple[int, int], list[Tool]] = {}
    for tool in rows.tools:
        if tool.group == group:
            tools.setdefault((tool.fight_id, tool.order), []).append(
                Tool(ability_id=tool.ability_id, ability=tool.ability, state=tool.state)
            )
    blows = {(blow.fight_id, blow.order): blow for blow in rows.blows}
    return tuple(
        OwnDeath(
            player=death.player, server=death.server, class_name=death.class_name,
            spec=death.spec, tools=tuple(tools.get((death.fight_id, death.order), ())),
            place=DeathPlace(
                attempt=attempts[death.fight_id], clock=clock(death.at_ms),
                ability=death.ability, death_class=death.death_class,
            ),
            blow=blows.get((death.fight_id, death.order)),
        )
        for death in rows.deaths
    )


def _pooled(pooled: Sequence[PooledFacts]) -> tuple[PooledFacts, ...]:
    """The night's defensives, readiest first. One never seen at any of its deaths is left out:
    a talent not taken looks exactly like a button never pressed."""
    return tuple(
        sorted(
            (row for row in pooled if row.unseen < row.deaths),
            key=lambda row: (
                -row.ready, -row.deaths, row.player, row.ability, _id_key(row.ability_id)
            ),
        )
    )


def ticks(axis_ms: int) -> tuple[Tick, ...]:
    return tuple(
        Tick(left=at_left(ms, axis_ms), clock=clock(ms)) for ms in range(0, axis_ms + 1, TICK_MS)
    )


def lanes(moments: Sequence[float], gap_permille: int, axis_ms: int) -> list[int]:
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


def _named_spells(
    deaths: Sequence[DeathFacts], contacts: ContactsView, cards: CardRows
) -> Mapping[int, str]:
    """Every ability the page names, by id: what killed tonight, what the contacts measure, which
    may have killed on another night alone, what came just before them, and what hit a player in
    the last seconds before a death."""
    hit = {each.ability_id: each.ability for each in cards.hits if each.ability is not None}
    before = {
        each.ability_id: each.ability
        for row in contacts.rows if row.before is not None
        for each in row.before.abilities if each.ability is not None
    }
    measured = {
        row.ability_id: row.ability for row in contacts.rows if row.ability is not None
    }
    return hit | before | measured | {
        death.ability_id: death.ability
        for death in deaths
        if death.ability_id is not None and death.ability is not None
    }


def build_night_page(rows: NightRows, contacts: ContactsView = NO_CONTACTS) -> NightPage:
    pulls = sorted(rows.pulls, key=lambda pull: pull.start_ms)
    axis_ms = max((pull.end_ms - pull.start_ms for pull in pulls), default=0) or 1
    attempts = {pull.fight_id: attempt for attempt, pull in enumerate(pulls, start=1)}
    by_fight: dict[int, list[DeathFacts]] = {}
    for death in rows.deaths:
        by_fight.setdefault(death.fight_id, []).append(death)
    own = _with_tools(rows, "own", attempts)
    return NightPage(
        report_code=rows.report_code,
        report_link=f"{REPORT_URL}{rows.report_code}",
        boss=rows.boss,
        difficulty=rows.difficulty,
        date=_date(rows.report_start_ms),
        pulls=tuple(
            _pull_row(
                attempts[pull.fight_id], pull, by_fight.get(pull.fight_id, []),
                rows.report_code, axis_ms,
            )
            for pull in pulls
        ),
        figures=key_figures(pulls, rows.deaths),
        classes=class_counts(
            (death.death_class for death in rows.deaths),
            reads_falls=rows.suicide is Suicide.FALL,
        ),
        killers=_killer_rows(rows.deaths),
        defensives=defensive_table(own),
        pooled=_pooled(rows.pooled),
        defensive_tips=defensive_tips(
            own, rows.base_defensives, rows.defensive_sentences, rows.removed
        ),
        defensives_reviewed=rows.defensive_sentences.reviewed,
        consumables=consumable_table(_with_tools(rows, "consumable", attempts)),
        ticks=ticks(axis_ms),
        call_deaths=WIPE_CALL_DEATHS,
        run_up_seconds=round(RUN_UP_SECONDS),
        suicide=rows.suicide,
        call_lead=None if rows.lead_ms is None else seconds_text(rows.lead_ms),
        edge_percentile=round(100 * EDGE_SHARE),
        look_back_seconds=LOOK_BACK_MS // 1000,
        cascade_percent=round(100 * CASCADE_ROSTER_SHARE),
        cascade_seconds=seconds_text(CASCADE_HALF_WINDOW_MS),
        spells=spell_tips(
            _named_spells(rows.deaths, contacts, rows.cards), rows.spells,
            ((death.ability_id, death.death_class) for death in rows.deaths), rows.glossary,
        ),
        reviewed=rows.glossary.reviewed,
        contacts=contacts,
        mechanics=_sections(rows, attempts),
    )

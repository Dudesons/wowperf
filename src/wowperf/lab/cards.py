# ABOUTME: One card for each counted death of a night: the life, what hit, what was left to press.
# ABOUTME: Pure: the night's rows in, frozen cards out, every figure written here and tested here.

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from typing import NamedTuple

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.analysis.death_kinds import LastOfLife
from wowperf.domain.analysis.recap import (
    ABSORB,
    CAST,
    COOLDOWN,
    FADED,
    HEAL,
    HELD,
    HIT,
    KIND_ORDER,
    PRESSED,
    READY,
    UNJUDGED,
    UNSEEN,
    RecapEvent,
    latest_blow,
    with_health,
)
from wowperf.domain.analysis.what_hit import (
    LISTED_PERCENT,
    MARKED_PERCENT,
    Blow,
    last_blows,
    what_hit,
)
from wowperf.domain.base import Frozen
from wowperf.domain.events import Death, HealthSample
from wowperf.domain.report.health_curve import build_health_curve
from wowperf.domain.report.model import HealthCurve
from wowperf.lab.base_measures import death_key
from wowperf.lab.card_events import CardEvents, SpellArt, build_events
from wowperf.lab.card_healers import HealerRow, build_healers
from wowperf.lab.card_rows import (
    RUN_UP_MS,
    CheatFacts,
    ExternalFacts,
    HealerCooldownFacts,
    HealerFacts,
    HealFacts,
    HitFacts,
    LastSecondsFact,
    PressFacts,
)
from wowperf.lab.cheat_deaths import QUIET, TRIGGERED, UNTAKEN
from wowperf.lab.cooldowns_model import NO_COOLDOWNS, CooldownsView
from wowperf.lab.death_classes import DeathClass, DeathSpeed, death_speed
from wowperf.lab.death_tools import Player
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import clock, length_text, percent_text
from wowperf.lab.glossary import NO_GLOSSARY, Glossary
from wowperf.lab.night_model import DeathFacts, NightPage, NightRows, ToolFacts, killer_key

OWN_STATES = (READY, UNSEEN, HELD, FADED, PRESSED, COOLDOWN, UNJUDGED)
"""The lines of the player's own defensives, in the order a card draws them."""

GIVEN_STATES = (READY, UNSEEN, PRESSED)
"""Those of what the others could give. The other states are counted, and name no one."""

UNKNOWN_PHASE = "phase inconnue"
"""What `kit.phase_label` says of a phase the log names by its id alone."""


class CardRules(Frozen):
    """The lines the cards are drawn at, as the page states them."""

    listed_percent: int
    marked_percent: int


CARD_RULES = CardRules(listed_percent=LISTED_PERCENT, marked_percent=MARKED_PERCENT)


class HitRow(Frozen):
    """What one ability did over a card's seconds, in percent of a life. `width` is how wide its
    bar is beside the widest. `last` is what it took of the last of the life: None where it had
    no part in it."""

    ability: str | None
    ability_id: int
    hits: int
    biggest: str
    taken: str
    width: float
    last: str | None


class CardTool(Frozen):
    """A defensive or a consumable at a death. `tip_id` is the night page's own tooltip of it,
    None where it has none. `owner` is who could give it, None for the player's own. `seconds`
    goes with the state: since when it was ready or pressed, or until it is back."""

    ability: str
    icon: str | None
    tip_id: str | None
    owner: str | None
    seconds: str | None


class ToolLine(Frozen):
    state: str
    tools: tuple[CardTool, ...]


class Rest(Frozen):
    """What the others could not give, or could for all the log says, counted without names."""

    cooldown: int
    dead: int
    unjudged: int


class Card(Frozen):
    """One death. `key` is its pull's number on the page then its own, and its address in it.

    `first_life` and `first_at` are the first reading of the life and how long before the death
    it was, both None where the log states none. `fatal` is what the killing blow took, None
    unless the log gives that blow, it cost some health and it leaves the player's stated life at
    none. `taken`, `healed` and `shielded` are None, and `rows` empty, where the log
    gives no hit, or no life to set one against. `has_last` is whether the hits that took the last
    of the life are known, and `small` counts the abilities left out of `rows`."""

    key: str
    order: int
    clock: str
    phase_key: str
    phase: str | None
    death_class: DeathClass
    speed: DeathSpeed | None
    player: str
    player_key: str
    spec: str | None
    ability: str | None
    ability_id: int | None
    killer_key: str
    first_life: str | None
    first_at: str | None
    fatal: str | None
    taken: str | None
    healed: str | None
    shielded: str | None
    curve: HealthCurve | None
    has_last: bool
    rows: tuple[HitRow, ...]
    small: int
    events: CardEvents
    own: tuple[ToolLine, ...]
    cheats: tuple[ToolLine, ...]
    given: tuple[ToolLine, ...]
    rest: Rest
    healers: tuple[HealerRow, ...]


class PullCards(Frozen):
    """The cards of one pull, under its title."""

    attempt: int
    duration: str
    kill: bool
    boss_percent: str | None
    cards: tuple[Card, ...]


class Choice(Frozen):
    key: str
    label: str


class SameDeaths(Frozen):
    """How many deaths one ability made in one phase, `phase` the key of its choice, empty on a
    boss that names none."""

    deaths: int
    phase: str


class CheatTip(Frozen):
    """A talent that keeps its player alive by itself. `sentence` is None where nobody wrote
    one."""

    tip_id: str
    name: str
    icon: str | None
    sentence: str | None
    recharge: str


class DeathsView(Frozen):
    """The night's second view: every counted death, one card each. `player_keys` finds a player
    of the night page among them, and `measured` the deaths behind the measure of an ability, by
    its key. `cheats` are the cheat deaths the cards name, `unread` counts the pulls whose cards
    name none because they were never read for them, and `reviewed` is the day the owner last read
    the sentences on them, None while some are not read."""

    deaths: int
    pulls: tuple[PullCards, ...]
    players: tuple[Choice, ...]
    phases: tuple[Choice, ...]
    player_keys: dict[Player, str]
    measured: dict[str, SameDeaths]
    cheats: tuple[CheatTip, ...] = ()
    unread: int = 0
    reviewed: str | None = None


def percent(value: float) -> str:
    """A share of a life, whole. One under a hundredth is not written as none."""
    return "moins de 1" if 0 < value < 1 else str(round(value))


def _blow(death: DeathFacts, hits: Sequence[HitFacts]) -> HitFacts | None:
    """The killing blow among a card's hits, by the core's rule. None where the death names no
    ability, where none of `hits` is one of its, or where the one found states that it left the
    player some life: it did not kill, and the log does not show the hit that did."""
    blow = latest_blow([hit for hit in hits if hit.ability_id == death.ability_id])
    return None if blow is None or blow.life else blow


def _last_hits(
    death: DeathFacts, hits: Sequence[HitFacts], blow: HitFacts | None
) -> frozenset[int] | None:
    """Which of `hits` took the last of the life, by position: those the death's class counts,
    or `blow` for a death judged on it alone. None where neither is known, or where `hits` holds
    none. The count is the one the core's `last_of_life` made at load, in its order."""
    if death.kind in (LabKind.ONE_SHOT, LabKind.SCRIPTED):
        return frozenset(at for at, hit in enumerate(hits) if hit is blow) or None
    return last_blows(_blows(hits), death.hits)


def _blows(hits: Sequence[HitFacts]) -> list[Blow]:
    return [Blow(ability_id=hit.ability_id, took=hit.took) for hit in hits]


def _life_found(hit: HitFacts) -> str | None:
    """The life a hit found, as written, one above its maximum read at the maximum. None where
    the log states none."""
    if hit.life is None or hit.max_life is None:
        return None
    return percent(min(100.0, 100 * (hit.life + hit.lost) / hit.max_life))


def _walk(
    hits: Sequence[HitFacts], blow: HitFacts | None, heals: Sequence[HealFacts],
    presses: Sequence[PressFacts],
) -> tuple[RecapEvent, ...]:
    """A card's events in the order the core's recap gives them, each with the life after it as
    the core walks it. A hit that states the player's life is a reading taken after it, and the
    only kind the lab gives: before the first of them the walk states no life. A heal's source is
    its caster, None where no player cast it."""
    events = [
        RecapEvent(
            kind=HIT, timestamp_ms=hit.timestamp_ms, ability_name=hit.ability or "",
            ability_id=hit.ability_id, amount=hit.lost, absorbed=hit.absorbed,
            unmitigated=hit.struck, mitigated=hit.mitigated, overkill=hit.overkill,
            is_area=hit.is_area, is_tick=hit.is_tick, is_killing_blow=hit is blow,
            hit_points=hit.life, max_hit_points=hit.max_life,
        )
        for hit in hits
    ]
    events += [
        RecapEvent(
            kind=ABSORB if heal.is_soak else HEAL, timestamp_ms=heal.timestamp_ms,
            ability_name=heal.ability or "", ability_id=heal.ability_id, amount=heal.amount,
            source_id=heal.caster_id,
        )
        for heal in heals
    ]
    events += [
        RecapEvent(
            kind=CAST, timestamp_ms=press.timestamp_ms, ability_name=press.ability,
            ability_id=press.ability_id,
        )
        for press in presses
    ]
    events.sort(key=lambda event: (event.timestamp_ms, KIND_ORDER[event.kind]))
    return with_health(tuple(events), (), 0)


def _at_death(death: DeathFacts) -> Death:
    """The death as the core reads one, on the card's own clock."""
    return Death(
        player_name=death.player, actor_id=0, timestamp_ms=RUN_UP_MS,
        killing_blow=death.ability or "",
    )


def _curve(
    death: DeathFacts, hits: Sequence[HitFacts], events: tuple[RecapEvent, ...], life: int | None
) -> HealthCurve | None:
    """The core's drawing of the walk, its dots the lives the hits state. None where the log
    states none before the death. Its legends are English, and the page prints none of them."""
    at_death = _at_death(death)
    readings = tuple(
        HealthSample(
            actor_id=at_death.actor_id, timestamp_ms=hit.timestamp_ms, hit_points=hit.life,
            max_hit_points=hit.max_life,
        )
        for hit in hits
        if hit.life is not None and hit.max_life is not None
    )
    speed = (
        None
        if death.took_ms is None or death.hits is None
        else LastOfLife(took_ms=death.took_ms, hits=death.hits)
    )
    return build_health_curve(events, readings, at_death, life=life, speed=speed)


def _rows(
    hits: Sequence[HitFacts], last: frozenset[int] | None, life: int
) -> tuple[tuple[HitRow, ...], int]:
    """One row for each ability, the one that took the most of the last of the life first, then
    by what each took over the card's seconds; and how many took too little to be listed."""
    found = what_hit(_blows(hits), last, life)
    names: dict[int, str | None] = {}
    for hit in hits:
        names.setdefault(hit.ability_id, hit.ability)
    widest = max((row.taken for row in found.rows), default=1)
    return tuple(
        HitRow(
            ability=names[row.ability_id],
            ability_id=row.ability_id,
            hits=row.hits,
            biggest=percent(100 * row.biggest / life),
            taken=percent(100 * row.taken / life),
            width=round(100 * row.taken / widest, 1),
            last=percent(100 * row.last / life) if row.last else None,
        )
        for row in found.rows
    ), found.small


def _seconds(state: str, seconds: float | None) -> str | None:
    if seconds is None:
        return None
    return length_text(seconds) if state == COOLDOWN else f"{percent_text(seconds)} s"


def _own_lines(
    death: DeathFacts, tools: Sequence[ToolFacts], page: NightPage, icons: CdnIcons
) -> tuple[ToolLine, ...]:
    """The player's defensives and consumables, by state. A defensive the night page leaves out,
    never pressed at any of their deaths, is left out here too."""
    found: dict[str, list[CardTool]] = {}
    for tool in tools:
        tip = page.defensive_tips.get(
            (death.player, death.server, tool.ability_id, tool.ability)
        )
        if tool.group == "own" and tip is None:
            continue
        found.setdefault(tool.state, []).append(
            CardTool(
                ability=tool.ability,
                icon=None if tool.ability_id is None else icons.url(tool.ability_id),
                tip_id=None if tip is None else tip.tip_id,
                owner=None,
                seconds=_seconds(tool.state, tool.seconds),
            )
        )
    return tuple(
        ToolLine(state=state, tools=tuple(found[state])) for state in OWN_STATES if state in found
    )


def _cheat_lines(cheats: Sequence[CheatFacts], icons: CdnIcons) -> tuple[ToolLine, ...]:
    """The cheat deaths the player could have, by what the log says of each."""
    found: dict[str, list[CardTool]] = {}
    for each in cheats:
        found.setdefault(each.state, []).append(CardTool(
            ability=each.ability, icon=icons.url(each.spell_id), tip_id=_cheat_tip(each.spell_id),
            owner=None,
            seconds=None if each.ago_ms is None else f"{percent_text(each.ago_ms / 1000)} s",
        ))
    return tuple(
        ToolLine(state=state, tools=tuple(found[state]))
        for state in (TRIGGERED, QUIET, UNTAKEN) if state in found
    )


def _cheat_tip(spell_id: int) -> str:
    return f"tip-cheat-{spell_id}"


def _cheat_tips(
    cheats: Iterable[CheatFacts], icons: CdnIcons, buttons: Glossary
) -> tuple[CheatTip, ...]:
    """One panel for each of them, whatever the number of cards that name it."""
    named = {each.spell_id: each for each in cheats}
    return tuple(
        CheatTip(
            tip_id=_cheat_tip(spell_id), name=each.ability, icon=icons.url(spell_id),
            sentence=buttons.spell(spell_id), recharge=length_text(each.recharge_ms / 1000),
        )
        for spell_id, each in sorted(named.items(), key=lambda pair: pair[1].ability)
    )


ExternalKey = tuple[str, str | None, int | None, str]
"""A defensive a player can give: their name and server, then the ability's id and name."""


def _external_key(external: ExternalFacts) -> ExternalKey:
    return external.owner, external.owner_server, external.ability_id, external.ability


def _given_lines(
    externals: Sequence[ExternalFacts], pressed: frozenset[ExternalKey], icons: CdnIcons
) -> tuple[tuple[ToolLine, ...], Rest]:
    """What the others could give, by state, and the count of the rest. One its owner never
    pressed at any counted death of the night, so not in `pressed`, is left out: a talent not
    taken looks like a button never pressed. A dead owner could give nothing, but what they gave
    just before is said."""
    found: dict[str, list[CardTool]] = {}
    rest: Counter[str] = Counter()
    for external in externals:
        if external.state == UNSEEN and _external_key(external) not in pressed:
            continue
        if external.owner_dead and external.state != PRESSED:
            rest["dead"] += 1
        elif external.state in GIVEN_STATES:
            found.setdefault(external.state, []).append(
                CardTool(
                    ability=external.ability,
                    icon=None if external.ability_id is None else icons.url(external.ability_id),
                    tip_id=None,
                    owner=external.owner,
                    seconds=_seconds(external.state, external.seconds),
                )
            )
        else:
            rest[external.state] += 1
    return tuple(
        ToolLine(state=state, tools=tuple(found[state]))
        for state in GIVEN_STATES
        if state in found
    ), Rest(cooldown=rest[COOLDOWN], dead=rest["dead"], unjudged=rest[UNJUDGED])


def _phase_key(phase_id: int | None) -> str:
    return "" if phase_id is None else str(phase_id)


def _phase_name(phases: Mapping[int, str], phase_id: int) -> str:
    """A phase no pull spent time in before its loss has no name: a pull may be lost at the very
    instant one opens."""
    return phases.get(phase_id, UNKNOWN_PHASE)


def _player_choices(deaths: Sequence[DeathFacts]) -> tuple[tuple[Choice, ...], dict[Player, str]]:
    """Each player who died, by name, with a key of their own. Two who share a name are told
    apart by their servers, in the words of the boss page where one is not known."""
    players = sorted(
        {(death.player, death.server) for death in deaths},
        key=lambda player: (player[0].casefold(), player[0], player[1] or ""),
    )
    shared = Counter(name for name, _ in players)
    keys = {player: str(rank) for rank, player in enumerate(players, start=1)}
    return tuple(
        Choice(
            key=keys[name, server],
            label=f"{name} ({server or 'serveur inconnu'})" if shared[name] > 1 else name,
        )
        for name, server in players
    ), keys


DeathKey = tuple[int, int]
"""A death by its pull's fight and its rank in it."""


def _by_death[
    Fact: LastSecondsFact | ToolFacts | ExternalFacts | HealerFacts | HealerCooldownFacts
    | CheatFacts
](facts: Iterable[Fact]) -> dict[DeathKey, list[Fact]]:
    found: dict[DeathKey, list[Fact]] = {}
    for fact in facts:
        found.setdefault((fact.fight_id, fact.order), []).append(fact)
    return found


class _Night(NamedTuple):
    """What every card of a night is drawn from, by death where it is a death's. `raid_tips` is
    the page's tooltip of each raid cooldown it has one for, by ability id."""

    page: NightPage
    phases: Mapping[int, str]
    hits: Mapping[DeathKey, list[HitFacts]]
    heals: Mapping[DeathKey, list[HealFacts]]
    presses: Mapping[DeathKey, list[PressFacts]]
    tools: Mapping[DeathKey, list[ToolFacts]]
    externals: Mapping[DeathKey, list[ExternalFacts]]
    pressed: frozenset[ExternalKey]
    cheats: Mapping[DeathKey, list[CheatFacts]]
    healers: Mapping[DeathKey, list[HealerFacts]]
    healer_cooldowns: Mapping[DeathKey, list[HealerCooldownFacts]]
    raid_tips: Mapping[int, str]
    icons: CdnIcons
    player_keys: Mapping[Player, str]

    def raid_art(self, ability_id: int) -> SpellArt:
        return SpellArt(icon=self.icons.url(ability_id), tip_id=self.raid_tips.get(ability_id))


def card_key(attempt: int, order: int) -> str:
    """What names a death on the page: its pull, as the page numbers it, and its rank in it."""
    return f"{attempt}-{order}"


def _drawn(
    night: _Night, key: str, death: DeathFacts, blow: HitFacts | None, life: int | None
) -> tuple[HealthCurve | None, CardEvents]:
    """The curve of the card `key` and the list of its events, both read from one walk."""
    at = (death.fight_id, death.order)
    hits, heals = night.hits.get(at, []), night.heals.get(at, [])
    presses = night.presses.get(at, [])
    events = _walk(hits, blow, heals, presses)
    curve = _curve(death, hits, events, life)
    return curve, build_events(
        key, events, curve, _at_death(death), life,
        casters={
            heal.caster_id: heal.caster
            for heal in heals
            if heal.caster_id is not None and heal.caster is not None
        },
        held=frozenset(
            tool.ability_id
            for tool in night.tools.get(at, [])
            if tool.group == "own" and tool.state == HELD and tool.ability_id is not None
        ),
        covered={
            (press.timestamp_ms, press.ability_id): (
                RUN_UP_MS - press.covered_ago_ms[0], RUN_UP_MS - press.covered_ago_ms[1]
            )
            for press in presses
            if press.covered_ago_ms is not None
        },
        art={
            **{
                press.ability_id: SpellArt(icon=night.icons.url(press.ability_id))
                for press in presses
            },
            **{
                hit.ability_id: SpellArt(icon=known.icon, tip_id=known.tip_id)
                for hit in hits
                if (known := night.page.spells.get(hit.ability_id)) is not None
            },
        },
    )


def _fatal(blow: HitFacts | None) -> str | None:
    if blow is None or blow.life != 0 or not blow.lost:
        return None
    return _life_found(blow)


def _card(night: _Night, attempt: int, death: DeathFacts) -> Card:
    at = (death.fight_id, death.order)
    hits = night.hits.get(at, [])
    heals = night.heals.get(at, [])
    first = next((hit for hit in hits if hit.life is not None), None)
    life = death.max_hit_points or max(
        (hit.max_life for hit in hits if hit.max_life is not None), default=None
    )
    blow = _blow(death, hits)
    last = _last_hits(death, hits, blow)
    rows, small = ((), 0) if life is None else _rows(hits, last, life)
    given, rest = _given_lines(night.externals.get(at, []), night.pressed, night.icons)

    key = card_key(attempt, death.order)
    curve, events = _drawn(night, key, death, blow, life)

    def share(part: int) -> str | None:
        return None if life is None or not hits else percent(100 * part / life)

    return Card(
        key=key,
        order=death.order,
        clock=clock(death.at_ms),
        phase_key=_phase_key(death.phase_id),
        phase=None if death.phase_id is None else _phase_name(night.phases, death.phase_id),
        death_class=death.death_class,
        speed=death_speed(death.took_ms, death.hits),
        player=death.player,
        player_key=night.player_keys[death.player, death.server],
        spec=death.spec or death.class_name,
        ability=death.ability,
        ability_id=death.ability_id,
        killer_key=killer_key(death.kind is LabKind.FALL, death.ability_id),
        first_life=None if first is None else _life_found(first),
        first_at=None if first is None else percent_text(first.ago_ms / 1000),
        fatal=_fatal(blow),
        taken=share(sum(hit.took for hit in hits)),
        healed=share(sum(heal.amount for heal in heals if not heal.is_soak)),
        shielded=share(sum(heal.amount for heal in heals if heal.is_soak)),
        curve=curve,
        has_last=last is not None,
        rows=rows,
        small=small,
        events=events,
        own=_own_lines(death, night.tools.get(at, []), night.page, night.icons),
        cheats=_cheat_lines(night.cheats.get(at, []), night.icons),
        given=given,
        rest=rest,
        healers=build_healers(
            night.healers.get(at, []), night.healer_cooldowns.get(at, []), night.raid_art
        ),
    )


def build_deaths(
    rows: NightRows, page: NightPage, raid: CooldownsView = NO_COOLDOWNS,
    buttons: Glossary = NO_GLOSSARY,
) -> DeathsView | None:
    """The night's deaths as `page` numbers its pulls and names its spells and defensives, and as
    `raid` names the raid's cooldowns. `buttons` are the sentences on the players' spells. None on
    a night where nobody died before a loss."""
    if not rows.deaths:
        return None
    players, player_keys = _player_choices(rows.deaths)
    night = _Night(
        page=page,
        phases=rows.phases,
        hits=_by_death(rows.cards.hits),
        heals=_by_death(rows.cards.heals),
        presses=_by_death(rows.cards.presses),
        tools=_by_death(rows.tools),
        externals=_by_death(rows.cards.externals),
        pressed=frozenset(
            _external_key(each) for each in rows.cards.externals if each.state != UNSEEN
        ),
        cheats=_by_death(rows.cards.cheats),
        healers=_by_death(rows.cards.healers),
        healer_cooldowns=_by_death(rows.cards.healer_cooldowns),
        raid_tips={tip.spell.ability_id: tip.spell.tip_id for tip in raid.tips},
        icons=CdnIcons(rows.cards.icons),
        player_keys=player_keys,
    )
    by_fight: dict[int, list[DeathFacts]] = {}
    for death in sorted(rows.deaths, key=lambda death: death.order):
        by_fight.setdefault(death.fight_id, []).append(death)
    phases = {death.phase_id for death in rows.deaths if death.phase_id is not None}
    same = Counter(
        (death.phase_id, death.ability_id) for death in rows.deaths
        if death.ability_id is not None
    )
    return DeathsView(
        deaths=len(rows.deaths),
        pulls=tuple(
            PullCards(
                attempt=pull.attempt, duration=pull.duration, kill=pull.kill,
                boss_percent=pull.boss_percent,
                cards=tuple(_card(night, pull.attempt, death) for death in by_fight[pull.fight_id]),
            )
            for pull in page.pulls
            if pull.fight_id in by_fight
        ),
        players=players,
        phases=tuple(
            Choice(key=_phase_key(phase_id), label=_phase_name(rows.phases, phase_id))
            for phase_id in sorted(phases)
        ),
        player_keys=player_keys,
        measured={
            death_key(phase_id, ability_id): SameDeaths(deaths=deaths, phase=_phase_key(phase_id))
            for (phase_id, ability_id), deaths in same.items()
        },
        cheats=_cheat_tips(rows.cards.cheats, night.icons, buttons), unread=rows.cards.unread,
        reviewed=buttons.reviewed,
    )

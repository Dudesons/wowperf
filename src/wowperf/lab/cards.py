# ABOUTME: One card for each counted death of a night: the life, what hit, what was left to press.
# ABOUTME: Pure: the night's rows in, frozen cards out, every figure written here and tested here.

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from typing import NamedTuple

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.analysis.recap import (
    COOLDOWN,
    FADED,
    HELD,
    PRESSED,
    READY,
    UNJUDGED,
    UNSEEN,
)
from wowperf.domain.base import Frozen
from wowperf.lab.base_measures import death_key
from wowperf.lab.card_rows import RUN_UP_MS, ExternalFacts, HealedFacts, HitFacts
from wowperf.lab.death_classes import DeathClass, DeathSpeed, death_speed
from wowperf.lab.death_tools import Player
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import clock, length_text, percent_text, tenths_text
from wowperf.lab.night_model import DeathFacts, NightPage, NightRows, ToolFacts, killer_key
from wowperf.lab.spell_facts import Spell

LISTED_PERCENT = 1
"""An ability that took less of a life than this over a card's seconds is counted, not listed."""

MARKED_PERCENT = 8
"""A hit that cost at least this much of a life in health, shields aside, carries its ability's
icon on the curve, which draws the health alone."""

ICON_WIDTH = 2.6
"""Two icons nearer than this, in percent of the curve's width, would cover each other."""

ICON_LIFT_PX = 24
MOST_LIFTS = 3
"""The later of the two is then drawn that much higher, and at most so many times."""

OWN_STATES = (READY, UNSEEN, HELD, FADED, PRESSED, COOLDOWN, UNJUDGED)
"""The lines of the player's own defensives, in the order a card draws them."""

GIVEN_STATES = (READY, UNSEEN, PRESSED)
"""Those of what the others could give. The other states are counted, and name no one."""

UNKNOWN_PHASE = "phase inconnue"
"""What `kit.phase_label` says of a phase the log names by its id alone."""


class CardRules(Frozen):
    """The lines the cards are drawn at, as the page states them."""

    listed_percent: int


CARD_RULES = CardRules(listed_percent=LISTED_PERCENT)


class CurveMark(Frozen):
    """A hit's icon on the curve, `lift` pixels above the life the hit found."""

    left: float
    top: float
    lift: int
    ability_id: int
    icon: str


class LifeCurve(Frozen):
    """The life over a card's seconds, in percent of the player's own at each reading, as the
    points of an SVG a hundred by a hundred: `line`, and the `area` under it. `fall_left` is
    where the last of the life starts to go, None where a single blow took it or none is known."""

    line: str
    area: str
    marks: tuple[CurveMark, ...]
    fall_left: float | None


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


class EachHit(Frozen):
    """One hit: how long before the death, what it took and the life left after it, None where
    the log does not state the player's."""

    before: str
    ability: str | None
    ability_id: int
    taken: str
    life: str | None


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
    it was, both None where the log states none. `fatal` is what the last blow took, None unless
    it is the ability the death names, cost some health and leaves the player's stated life at
    none. `taken`, `healed` and `shielded` are None, and `rows` and `each` empty, where the log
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
    curve: LifeCurve | None
    has_last: bool
    rows: tuple[HitRow, ...]
    small: int
    each: tuple[EachHit, ...]
    own: tuple[ToolLine, ...]
    given: tuple[ToolLine, ...]
    rest: Rest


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


class DeathsView(Frozen):
    """The night's second view: every counted death, one card each. `player_keys` finds a player
    of the night page among them, and `measured` the deaths behind the measure of an ability, by
    its key."""

    deaths: int
    pulls: tuple[PullCards, ...]
    players: tuple[Choice, ...]
    phases: tuple[Choice, ...]
    player_keys: dict[Player, str]
    measured: dict[str, SameDeaths]


def percent(value: float) -> str:
    """A share of a life, whole. One under a hundredth is not written as none."""
    return "moins de 1" if 0 < value < 1 else str(round(value))


def _last_hits(death: DeathFacts, hits: Sequence[HitFacts]) -> frozenset[int] | None:
    """Which of `hits` took the last of the life, by position: those the death's class counts,
    or the killing blow of a death judged on it alone. None where neither is known, or where
    `hits` holds none. They are the ones `death_speed` counts back from, in its order."""
    if death.hits is not None:
        return frozenset(range(max(0, len(hits) - death.hits), len(hits))) or None
    if death.kind in (LabKind.ONE_SHOT, LabKind.SCRIPTED):
        blows = [at for at, hit in enumerate(hits) if hit.ability_id == death.ability_id]
        return frozenset(blows[-1:]) or None
    return None


def _left(ago_ms: int) -> float:
    return round(100 * (RUN_UP_MS - min(ago_ms, RUN_UP_MS)) / RUN_UP_MS, 2)


def _life(hit: HitFacts) -> tuple[float, float] | None:
    """The life a hit found and the life it left, in percent, one above its maximum read at the
    maximum. None where the log states none."""
    if hit.life is None or hit.max_life is None:
        return None
    found, after = hit.life + hit.lost, hit.life
    return min(100.0, 100 * found / hit.max_life), min(100.0, 100 * after / hit.max_life)


def _curve(
    death: DeathFacts, hits: Sequence[HitFacts], spells: Mapping[int, Spell]
) -> LifeCurve | None:
    """Two points for each hit that states the player's life: what it found and what it left.
    None with fewer than two readings."""
    points: list[tuple[float, float]] = []
    marks: list[CurveMark] = []
    readings = 0
    for hit in hits:
        life = _life(hit)
        if life is None:
            continue
        readings += 1
        left = _left(hit.ago_ms)
        found, after = life
        points += [(left, round(100 - found, 2)), (left, round(100 - after, 2))]
        spell = spells.get(hit.ability_id)
        if found - after < MARKED_PERCENT or spell is None or spell.icon is None:
            continue
        near = bool(marks) and left - marks[-1].left < ICON_WIDTH
        lift = min(marks[-1].lift + ICON_LIFT_PX, MOST_LIFTS * ICON_LIFT_PX) if near else 0
        marks.append(
            CurveMark(
                left=left, top=round(100 - found, 2), lift=lift, ability_id=hit.ability_id,
                icon=spell.icon,
            )
        )
    if readings < 2:
        return None
    line = " ".join(f"{left:g},{top:g}" for left, top in points)
    return LifeCurve(
        line=line,
        area=f"{points[0][0]:g},100 {line} {points[-1][0]:g},100",
        marks=tuple(marks),
        fall_left=None if not death.took_ms else _left(death.took_ms),
    )


def _rows(
    hits: Sequence[HitFacts], last: frozenset[int] | None, life: int
) -> tuple[tuple[HitRow, ...], int]:
    """One row for each ability, the one that took the most of the last of the life first, then
    by what each took over the card's seconds; and how many took too little to be listed."""
    found: dict[int, list[tuple[int, HitFacts]]] = {}
    for at, hit in enumerate(hits):
        found.setdefault(hit.ability_id, []).append((at, hit))
    totals = {ability: sum(hit.took for _, hit in each) for ability, each in found.items()}
    lasts = {
        ability: sum(hit.took for at, hit in each if at in (last or ()))
        for ability, each in found.items()
    }
    listed = [
        ability for ability in found if 100 * totals[ability] / life >= LISTED_PERCENT
    ]
    widest = max((totals[ability] for ability in listed), default=1)
    return tuple(
        HitRow(
            ability=found[ability][0][1].ability,
            ability_id=ability,
            hits=len(found[ability]),
            biggest=percent(100 * max(hit.took for _, hit in found[ability]) / life),
            taken=percent(100 * totals[ability] / life),
            width=round(100 * totals[ability] / widest, 1),
            last=percent(100 * lasts[ability] / life) if lasts[ability] else None,
        )
        for ability in sorted(
            listed, key=lambda ability: (-lasts[ability], -totals[ability], ability)
        )
    ), len(found) - len(listed)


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


def _by_death[Fact: HitFacts | ToolFacts | ExternalFacts](
    facts: Iterable[Fact],
) -> dict[DeathKey, list[Fact]]:
    found: dict[DeathKey, list[Fact]] = {}
    for fact in facts:
        found.setdefault((fact.fight_id, fact.order), []).append(fact)
    return found


class _Night(NamedTuple):
    """What every card of a night is drawn from, by death where it is a death's."""

    page: NightPage
    phases: Mapping[int, str]
    hits: Mapping[DeathKey, list[HitFacts]]
    healed: Mapping[DeathKey, HealedFacts]
    tools: Mapping[DeathKey, list[ToolFacts]]
    externals: Mapping[DeathKey, list[ExternalFacts]]
    pressed: frozenset[ExternalKey]
    icons: CdnIcons
    player_keys: Mapping[Player, str]


def _life_left(hit: HitFacts, *, before: bool = False) -> str | None:
    """The life a hit left, or found when `before`, as written; None where the log states none."""
    life = _life(hit)
    if life is None:
        return None
    found, after = life
    return percent(found if before else after)


def _each(hits: Sequence[HitFacts], life: int | None) -> tuple[EachHit, ...]:
    if life is None:
        return ()
    return tuple(
        EachHit(
            before=percent_text(hit.ago_ms / 1000),
            ability=hit.ability,
            ability_id=hit.ability_id,
            taken=tenths_text(100 * hit.took / life),
            life=_life_left(hit),
        )
        for hit in hits
    )


def _fatal(death: DeathFacts, hits: Sequence[HitFacts]) -> str | None:
    if not hits:
        return None
    last = hits[-1]
    if last.ability_id != death.ability_id or last.life != 0 or not last.lost:
        return None
    return _life_left(last, before=True)


def _card(night: _Night, attempt: int, death: DeathFacts) -> Card:
    at = (death.fight_id, death.order)
    hits = night.hits.get(at, [])
    healed = night.healed.get(at)
    first = next((hit for hit in hits if hit.life is not None), None)
    life = death.max_hit_points or max(
        (hit.max_life for hit in hits if hit.max_life is not None), default=None
    )
    last = _last_hits(death, hits)
    rows, small = ((), 0) if life is None else _rows(hits, last, life)
    given, rest = _given_lines(night.externals.get(at, []), night.pressed, night.icons)

    def share(part: int) -> str | None:
        return None if life is None or not hits else percent(100 * part / life)

    return Card(
        key=f"{attempt}-{death.order}",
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
        first_life=None if first is None else _life_left(first, before=True),
        first_at=None if first is None else percent_text(first.ago_ms / 1000),
        fatal=_fatal(death, hits),
        taken=share(sum(hit.took for hit in hits)),
        healed=share(0 if healed is None else healed.healed),
        shielded=share(0 if healed is None else healed.shielded),
        curve=_curve(death, hits, night.page.spells),
        has_last=last is not None,
        rows=rows,
        small=small,
        each=_each(hits, life),
        own=_own_lines(death, night.tools.get(at, []), night.page, night.icons),
        given=given,
        rest=rest,
    )


def build_deaths(rows: NightRows, page: NightPage) -> DeathsView | None:
    """The night's deaths as `page` numbers its pulls and names its spells and defensives. None
    on a night where nobody died before a loss."""
    if not rows.deaths:
        return None
    players, player_keys = _player_choices(rows.deaths)
    night = _Night(
        page=page,
        phases=rows.phases,
        hits=_by_death(rows.cards.hits),
        healed={(each.fight_id, each.order): each for each in rows.cards.healed},
        tools=_by_death(rows.tools),
        externals=_by_death(rows.cards.externals),
        pressed=frozenset(
            _external_key(each) for each in rows.cards.externals if each.state != UNSEEN
        ),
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
    )

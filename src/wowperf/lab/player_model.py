# ABOUTME: A raider's page as a view model, in French: situation, damage, cycle, survival, moves.
# ABOUTME: Pure. It sets a night beside the peers and the raid's others, and judges nothing.

import json
from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.domain.season import CooldownAbility, Defensives, ThroughputCooldowns
from wowperf.lab.build_rows import NO_BUILDS, BuildRows
from wowperf.lab.builds_model import BuildBlock, build_builds
from wowperf.lab.cycle import only_as_listed, presses, without_echoes
from wowperf.lab.cycle_model import CycleBlock, build_cycle
from wowperf.lab.cycle_rows import CycleRows
from wowperf.lab.figures import clock
from wowperf.lab.kill_cut import cut_at
from wowperf.lab.measures import Better, Part, PullKey, Unit
from wowperf.lab.measures import Reading as Judged
from wowperf.lab.moments import Happened, at_tonights_moments
from wowperf.lab.nights import Night, name_nights
from wowperf.lab.placement_model import PlacementBlock, build_placement
from wowperf.lab.placement_rows import PlacementRows
from wowperf.lab.player_measures import (
    MIN_PEERS,
    PHASE_FLOOR_MS,
    Dealt,
    Footing,
    Held,
    PhaseDamage,
    Seat,
    damage_by_seat,
    footing,
    peer_band,
    peers_hold,
    phase_cuts,
    raider_holds,
    time_under,
)
from wowperf.lab.player_rows import Enemy, PlayerRows, shared_names
from wowperf.lab.player_spells import NO_SENTENCES, Explained, PlayerSentences, explain
from wowperf.lab.prepull import NO_STARTS, Start
from wowperf.lab.prepull_model import OwnStart, build_own_start
from wowperf.lab.readings import (
    NAMELESS,
    AmongReading,
    PhaseName,
    Reading,
    TargetKind,
    key_of,
    known,
    measure_of,
    percent_of,
    phase_names,
    pull_of,
    read_beside,
)
from wowperf.lab.received import ReceivedRules
from wowperf.lab.specs import SpecNames
from wowperf.lab.spell_facts import Mob, Spell
from wowperf.lab.survival_model import SurvivalBlock, build_survival
from wowperf.lab.survival_rows import SurvivalRows
from wowperf.lab.talents import NO_TALENT_NAMES, TalentNames

SHARE_FLOOR = 2
"""A type of enemy has its row where it takes this share of the damage, in percent, tonight or
in the peers' median. The rest of them are one row together."""

RECEIVED_FLOOR = 10
"""A buff received has its row where it is on for this share of the time alive, in percent,
tonight or in the peers' median."""

HEALER = "healer"
"""The role whose page has no damage block, as the lab stores it."""

GIVERS = 3
"""How many kinds of giver a buff's row names, those that gave it most."""


class PhaseRow(Frozen):
    """The raider's damage in one phase: over how many pulls of the night, and how long alive."""

    phase: PhaseName
    pulls: int
    lived: str
    rate: Reading


class TargetRow(Frozen):
    target: TargetKind
    share: Reading
    rate: Reading


class PhaseTargets(Frozen):
    phase: PhaseName
    rows: tuple[TargetRow, ...]


class DamageBlock(Frozen):
    phases: tuple[PhaseRow, ...]
    targets: tuple[PhaseTargets, ...]


class ReceivedRow(Frozen):
    """A buff other players gave, and who: tonight's givers, or with `is_peers_own` the peers',
    where the raider had none. `more` counts the kinds of giver left unnamed. `counts` says it
    changes the comparison."""

    ability_id: int
    name: str
    givers: tuple[str, ...]
    more: int
    is_peers_own: bool
    counts: bool
    time: Reading


class NightSituation(Frozen):
    """What the raider received on one night, of the buffs that change the comparison, by name;
    None where none of its pulls had its buffs read."""

    night: Night
    received: tuple[str, ...] | None


class OtherSpecPulls(Frozen):
    """`label` is None where the log gives those pulls no specialisation."""

    night: Night
    label: str | None
    pulls: int


class PeerGroup(Frozen):
    """Who the figures are set beside. `alike` counts the peers in the raider's situation, among
    the `read` whose buffs are known; `label` names them all and `alike_label` those."""

    kills: int
    count: int
    read: int
    alike: int
    label: str
    alike_label: str


class PlayerPage(Frozen):
    """`spells` are the abilities that hit the raider and what is cast at a moment told, by id;
    `explained` the players' own spells the page names, by the name it writes."""

    name: str
    label: str
    is_healer: bool
    boss: str
    difficulty: int
    encounter_id: int
    night: Night
    nights: tuple[Night, ...]
    pulls: int
    pulls_read: int
    absent: tuple[Night, ...]
    other_specs: tuple[OtherSpecPulls, ...]
    left_out: int
    item_level: int | None
    peers_item_level: float | None
    after_death: Reading
    peers: PeerGroup
    footing: Footing
    given: tuple[str, ...]
    situations: tuple[NightSituation, ...]
    raid_wide_name: str
    raid_wide: Reading
    received: tuple[ReceivedRow, ...]
    damage: DamageBlock | None
    start: OwnStart | None
    cycle: CycleBlock
    survival: SurvivalBlock
    placement: PlacementBlock
    builds: BuildBlock | None
    mobs: dict[int, Mob]
    spells: dict[int, Spell]
    explained: dict[str, Explained]
    sentences: PlayerSentences
    min_peers: int = MIN_PEERS
    phase_floor: int = PHASE_FLOOR_MS // 1000
    share_floor: int = SHARE_FLOOR
    received_floor: int = RECEIVED_FLOOR


Targets = Collection[int] | None
"""The types of enemy a row counts the damage on, by game id: with None, all of them."""


def _amount(found: PhaseDamage, targets: Targets) -> float:
    if targets is None:
        return found.total
    return sum(found.by_target.get(game_id, 0) for game_id in targets)


class _Phase:
    """One phase's damage: ours by pull, and the peers' at our moments. A rate is read beside
    the peers in the raider's situation, `alike`, and a share beside them all. `dealt` is the
    raider's own hits there."""

    def __init__(
        self, name: PhaseName, nights: Sequence[Night], ours: Mapping[Seat, PhaseDamage],
        peers: Mapping[Seat, PhaseDamage], alike: frozenset[Seat], dealt: Iterable[Dealt],
        asked: Collection[str],
    ) -> None:
        self.name, self.nights, self.ours, self.asked = name, nights, ours, asked
        self.on: dict[int, dict[PullKey, list[tuple[int, float]]]] = defaultdict(
            lambda: defaultdict(list)
        )
        for hit in dealt:
            self.on[hit.game_id][pull_of(hit.seat)].append((hit.in_phase_ms, hit.damage))
        self.peers = list(peers.values())
        self.alike = [found for seat, found in peers.items() if seat in alike]
        self.tonight = [
            found for seat, found in ours.items() if seat[0] == nights[-1].report_code
        ]

    def happened(self, targets: Targets) -> Happened:
        found: dict[PullKey, list[tuple[int, float]]] = defaultdict(list)
        for game_id in self.on if targets is None else targets:
            for pull, hits in self.on.get(game_id, {}).items():
                found[pull] += hits
        return found

    def rate(self, key: str, label: str, targets: Targets, *names: object) -> Reading:
        """Every night is read at tonight's moments (`moments.py`)."""
        parts = at_tonights_moments(
            {
                pull_of(seat): Part(_amount(found, targets), found.lived_ms)
                for seat, found in self.ours.items()
            },
            {pull_of(seat): int(found.lived_ms) for seat, found in self.ours.items()},
            self.happened(targets), self.nights[-1].report_code,
        )
        return read_beside(
            measure_of(
                key_of(key, self.name.phase_id, *names), f"{label}{self.name.where}",
                Unit.PER_SECOND, parts,
            ),
            self.nights,
            [1000 * _amount(found, targets) / found.lived_ms for found in self.alike],
        )

    def share(self, key: str, label: str, targets: Targets, *names: object) -> Reading:
        parts = {
            pull_of(seat): Part(_amount(found, targets), found.total)
            for seat, found in self.ours.items()
        }
        return read_beside(
            measure_of(
                key_of(key, self.name.phase_id, *names), f"{label}{self.name.where}",
                Unit.PERCENT, parts,
            ),
            self.nights,
            known(percent_of(_amount(found, targets), found.total) for found in self.peers),
        )

    def target(self, target: TargetKind, name: str, targets: Targets) -> TargetRow:
        key = "rest" if target.game_id is None else target.game_id
        return TargetRow(
            target=target,
            share=self.share("share", f"Part des dégâts sur {name}", targets, key),
            rate=self.rate("rate", f"Dégâts par seconde sur {name}", targets, key),
        )

    def targets(self, enemies: Mapping[int, Enemy], shared: frozenset[str | None]) -> PhaseTargets:
        """A row for each type that takes enough of the damage or whose measure is `asked` for,
        the most first, and one for the rest of them, those met on an earlier night alone
        included."""
        met = sorted({
            game_id for found in (*self.ours.values(), *self.peers) for game_id in found.by_target
        })
        rows = [
            self.target(
                TargetKind(
                    game_id=game_id, name=enemies[game_id].name,
                    is_boss=enemies[game_id].is_boss, shares_name=enemies[game_id].name in shared,
                ),
                enemies[game_id].name or NAMELESS, [game_id],
            )
            for game_id in met
        ]
        kept = sorted(
            (
                row for row in rows
                if row.share.weight >= SHARE_FLOOR or {row.share.key, row.rate.key} & {*self.asked}
            ),
            key=lambda row: -row.share.weight,
        )
        left = [game_id for game_id in met if game_id not in {row.target.game_id for row in kept}]
        if left:
            kept.append(self.target(TargetKind(game_id=None, name=None), "le reste", left))
        return PhaseTargets(phase=self.name, rows=tuple(kept))


def _damage_block(
    rows: PlayerRows, nights: Sequence[Night], alike: frozenset[Seat],
    phases: Mapping[int, str], asked: Collection[str],
) -> DamageBlock:
    """The raider's damage a second alive by phase, then by type of enemy in each."""
    cuts = phase_cuts(
        each for each in rows.ours if each.seat[0] == nights[-1].report_code
    )
    ours = damage_by_seat(rows.ours, rows.dealt)
    peers = damage_by_seat(rows.peers, rows.dealt, cuts)
    shared = shared_names(rows.enemies)
    mine = {each.seat for each in rows.ours}
    dealt: dict[int | None, list[Dealt]] = defaultdict(list)
    for hit in rows.dealt:
        if hit.seat in mine:
            dealt[hit.phase_id].append(hit)
    read = [
        _Phase(
            name, nights,
            {
                seat: found[name.phase_id] for seat, found in ours.items()
                if name.phase_id in found
            },
            {
                seat: found[name.phase_id] for seat, found in peers.items()
                if name.phase_id in found
            },
            alike,
            [
                hit for hit in dealt[name.phase_id]
                if name.phase_id in ours.get(hit.seat, {})
            ],
            asked,
        )
        for name in phase_names(cuts, phases)
    ]
    return DamageBlock(
        phases=tuple(
            PhaseRow(
                phase=phase.name, pulls=len(phase.tonight),
                lived=clock(sum(found.lived_ms for found in phase.tonight)),
                rate=phase.rate("damage", "Dégâts par seconde en vie", None),
            )
            for phase in read
        ),
        targets=tuple(phase.targets(rows.enemies, shared) for phase in read),
    )


class _Buffs:
    """The time each player spent under a buff, ours whole and the peers' at our moments."""

    def __init__(self, rows: PlayerRows, rules: ReceivedRules, tonight: str) -> None:
        self.lasts = {given.ability_id: given.lasts_ms for given in rules.gives}.get
        self.ours = [each for each in rows.ours if each.seat in rows.read]
        self.peers = [each for each in rows.peers if each.seat in rows.read]
        self.cut = cut_at(
            [each.alive_ms for each in self.ours if each.seat[0] == tonight]
        )

    def read(
        self, key: str, label: str, nights: Sequence[Night],
        bands: Mapping[Seat, Sequence[Held]],
    ) -> Reading:
        return read_beside(
            measure_of(
                key, label, Unit.PERCENT,
                {
                    pull_of(each.seat): Part(
                        time_under(bands.get(each.seat, ()), lasts=self.lasts), each.alive_ms
                    )
                    for each in self.ours
                },
            ),
            nights,
            known(
                percent_of(
                    time_under(bands.get(each.seat, ()), self.cut, self.lasts),
                    self.cut.lived(each.alive_ms),
                )
                for each in self.peers
            ),
        )


def _by_seat(bands: Iterable[Held]) -> dict[Seat, list[Held]]:
    found: dict[Seat, list[Held]] = {}
    for band in bands:
        found.setdefault(band.seat, []).append(band)
    return found


def _received(
    rows: PlayerRows, rules: ReceivedRules, names: SpecNames, nights: Sequence[Night],
    buffs: _Buffs, asked: Collection[str],
) -> tuple[ReceivedRow, ...]:
    """The buffs other players gave: those that change the comparison first, on or not, then the
    others by how long they are on, those whose key is `asked` included. The haste of the whole
    raid has a line of its own."""
    tonight = nights[-1].report_code
    peers = {each.seat for each in rows.peers}
    counting = {given.ability_id: given.name for given in rules.gives}
    by_ability: dict[int, list[Held]] = {ability_id: [] for ability_id in counting}
    for band in rows.held:
        if (
            band.giver is not None and band.seat in rows.read
            and band.ability_id not in rules.raid_wide.ability_ids
        ):
            by_ability.setdefault(band.ability_id, []).append(band)
    found = []
    for ability_id, bands in by_ability.items():
        name = counting.get(ability_id) or rows.abilities.get(ability_id)
        if name is None:
            continue
        reading = buffs.read(
            key_of("received", ability_id), f"Temps en vie sous {name}", nights, _by_seat(bands)
        )
        is_seldom = reading.weight < RECEIVED_FLOOR and reading.key not in asked
        if ability_id not in counting and is_seldom:
            continue
        mine = [band for band in bands if band.seat[0] == tonight]
        theirs = [band for band in bands if band.seat in peers]
        givers = Counter(
            names.label(*band.giver) for band in (mine or theirs) if band.giver is not None
        )
        ranked = [label for label, _ in sorted(givers.items(), key=lambda g: (-g[1], g[0]))]
        found.append(
            (
                (ability_id not in counting, -reading.weight, name, ability_id),
                ReceivedRow(
                    ability_id=ability_id, name=name, givers=tuple(ranked[:GIVERS]),
                    more=max(len(ranked) - GIVERS, 0), is_peers_own=bool(ranked) and not mine,
                    counts=ability_id in counting, time=reading,
                ),
            )
        )
    return tuple(row for _, row in sorted(found, key=lambda each: each[0]))


def _after_death(rows: PlayerRows, nights: Sequence[Night]) -> Reading:
    """The share of each pull, up to its loss, that came after the raider's first death: what the
    page does not read. It is not the time spent dead, since a player may be brought back."""
    cut = cut_at(
        [each.reach_ms for each in rows.ours if each.seat[0] == nights[-1].report_code]
    )
    return read_beside(
        measure_of(
            key_of("after_death"), "Part du pull après la première mort", Unit.PERCENT,
            {
                pull_of(each.seat): Part(each.reach_ms - each.alive_ms, each.reach_ms)
                for each in rows.ours
            },
        ),
        nights,
        known(
            percent_of(
                cut.lived(each.reach_ms) - cut.lived(each.alive_ms), cut.lived(each.reach_ms)
            )
            for each in rows.peers
        ),
    )


def _middle(levels: Sequence[int]) -> float | None:
    band = peer_band(levels)
    return None if band is None else band.median


def played_nights(rows: PlayerRows) -> tuple[Night, ...]:
    """The nights the page has a column for, its own last: one the raider did not play, or played
    on another specialisation alone, has none."""
    with_pulls = {each.seat[0] for each in rows.ours}
    return tuple(
        night for night in name_nights(rows.nights) if night.report_code in with_pulls
    )


def _written(
    cycle: CycleBlock, survival: SurvivalBlock, received: Iterable[ReceivedRow], is_read: bool
) -> list[tuple[str, int | None]]:
    """Every player's spell the page writes, with its id where the row holds one. What is kept up
    and what is received have a table only where some of the night's buffs were read."""
    pressed = [
        *(row.spell for row in (*cycle.spells, *cycle.other_spells)),
        *(row.spell for row in cycle.cooldowns), *(row.spell for row in survival.defensives),
    ]
    kept_up = [
        *(group.spell for group in (*cycle.dots, *cycle.other_dots)),
        *(row.spell for row in (*cycle.own, *cycle.other_own)),
    ] if is_read else []
    given = [(row.name, row.ability_id) for row in received] if is_read else []
    return [*((spell.name, None) for spell in (*pressed, *kept_up)), *given]


def build_player_page(
    rows: PlayerRows,
    rules: ReceivedRules,
    names: SpecNames,
    phases: Mapping[int, str],
    mobs: Mapping[int, Mob],
    cycle: CycleRows,
    cooldowns: ThroughputCooldowns,
    survival: SurvivalRows,
    placed: PlacementRows,
    defensives: Defensives,
    spells: Mapping[int, Spell],
    asked: Collection[str] = (),
    sentences: PlayerSentences = NO_SENTENCES,
    starts: Mapping[Seat, Start] = NO_STARTS,
    builds: BuildRows = NO_BUILDS,
    talents: TalentNames = NO_TALENT_NAMES,
) -> PlayerPage:
    """The page's own view model. A measure whose key is `asked`, since a note follows it, keeps
    its row where it would have been too small for one. `starts` says of each pull read whether a
    potion was on as it started. `builds` holds everyone's talents and ratings, and `talents`
    their names."""
    named = {night.report_code: night for night in name_nights(rows.nights)}
    nights = played_nights(rows)
    tonight = nights[-1].report_code
    mine = [each for each in rows.ours if each.seat[0] == tonight]
    buffs = _Buffs(rows, rules, tonight)

    holds: dict[str, frozenset[int] | None] = {}
    for night in nights:
        seats = {each.seat for each in buffs.ours if each.seat[0] == night.report_code}
        holds[night.report_code] = raider_holds(rules, rows.held, seats) if seats else None
    now = holds[tonight]
    peers = peers_hold(rules, rows.held, [each.seat for each in buffs.peers])
    alike = frozenset(seat for seat, held in peers.items() if held == now)
    read = sum(each.seat in rows.read for each in mine)
    count = len(rows.peers)

    def received(held: frozenset[int] | None) -> tuple[str, ...] | None:
        if held is None:
            return None
        return tuple(given.name for given in rules.gives if given.ability_id in held)

    def as_pressed(listed: Iterable[CooldownAbility]) -> dict[str, CooldownAbility]:
        return {cycle.names.get(each.ability_id, each.name): each for each in listed}

    timed = as_pressed(cooldowns.for_spec(rows.class_name, rows.spec))
    guarding = as_pressed(defensives.for_spec(rows.class_name, rows.spec))
    by_seat = presses(
        without_echoes(
            only_as_listed(
                cycle.casts,
                {name: each.ability_id for name, each in {**guarding, **timed}.items()},
            )
        )
    )

    levels = [rows.item_levels[each.seat] for each in mine if each.seat in rows.item_levels]
    raid_wide = [band for band in rows.held if band.ability_id in rules.raid_wide.ability_ids]
    is_healer = rows.role == HEALER
    placement = build_placement(rows, placed, cycle, nights, phases)
    # Of all that is cast in the night, the page names what comes in a moment it tells.
    unsaid = {
        seen.ability_id for seen in (*placed.casts.values(), *placed.hits.values())
    } - placement.ability_ids - set(survival.names)
    built = build_builds(
        rows.ours, rows.peers, rows.kills, nights[-1].report_code, builds, talents
    )
    given_to = _received(rows, rules, names, nights, buffs, asked)
    played = build_cycle(rows, cycle, by_seat, timed, guarding.keys(), nights, phases, asked)
    survived = build_survival(rows, survival, cycle, by_seat, guarding, nights, phases, asked)
    return PlayerPage(
        name=rows.choice.raider.name,
        label=names.label(rows.class_name, rows.spec),
        is_healer=is_healer,
        boss=rows.choice.boss_name,
        difficulty=rows.choice.difficulty,
        encounter_id=rows.choice.encounter_id,
        night=nights[-1],
        nights=nights,
        pulls=len(mine),
        pulls_read=read,
        absent=tuple(named[code] for code in rows.absent),
        other_specs=tuple(
            OtherSpecPulls(
                night=named[other.report_code], pulls=other.pulls,
                label=None if other.spec is None
                else names.label(rows.class_name, other.spec),
            )
            for other in rows.other_specs
        ),
        left_out=len(rows.choice.left_out),
        item_level=levels[-1] if levels else None,
        peers_item_level=_middle(
            [rows.item_levels[each.seat] for each in rows.peers if each.seat in rows.item_levels]
        ),
        after_death=_after_death(rows, nights),
        peers=PeerGroup(
            kills=rows.kills, count=count, read=len(buffs.peers), alike=len(alike),
            label=names.label(rows.class_name, rows.spec, count),
            alike_label=names.label(rows.class_name, rows.spec, len(alike)),
        ),
        footing=footing(rows.kills, count, read, len(alike)),
        given=tuple(given.name for given in rules.gives),
        situations=tuple(
            NightSituation(night=night, received=received(holds[night.report_code]))
            for night in nights
        ),
        raid_wide_name=rules.raid_wide.name,
        raid_wide=buffs.read(
            key_of("raid_wide"), f"Temps en vie sous {rules.raid_wide.name}", nights,
            _by_seat(raid_wide),
        ),
        received=given_to,
        damage=None if is_healer else _damage_block(rows, nights, alike, phases, asked),
        start=build_own_start(rows.ours, rows.peers, starts, nights),
        cycle=played,
        survival=survived,
        placement=placement,
        builds=built,
        mobs=dict(mobs),
        spells={
            ability_id: spell for ability_id, spell in spells.items() if ability_id not in unsaid
        },
        explained=explain(
            [
                *_written(played, survived, given_to, read > 0),
                *(() if built is None else built.spells),
            ],
            cycle, sentences,
        ),
        sentences=sentences,
    )


def readings_of(page: PlayerPage) -> list[Reading | AmongReading]:
    """Every figure of the page, in its order."""
    damage = page.damage or DamageBlock(phases=(), targets=())
    return [
        page.after_death,
        page.raid_wide,
        *(row.time for row in page.received),
        *(row.rate for row in damage.phases),
        *(
            reading for table in damage.targets for row in table.rows
            for reading in (row.share, row.rate)
        ),
        *(() if page.start is None else (page.start.share,)),
        *page.cycle.readings,
        *page.survival.readings,
        *page.placement.readings,
    ]


def _beside(reading: Reading | AmongReading) -> dict[str, object]:
    """What a figure is set beside, as the page writes it."""
    drawn = {"left", "width", "middle"}
    sides = (
        {"peers": reading.band} if isinstance(reading, Reading)
        else {"raid": reading.raid, "kills": reading.kills}
    )
    return {
        name: None if side is None else side.model_dump(mode="json", exclude=drawn)
        for name, side in sides.items()
    }


def as_json(page: PlayerPage, judged: Mapping[str, Judged]) -> str:
    """The page's measures, each figure as the page writes it: the raider's on each night, in
    the order of `nights`, the page's own last, and what it is beside: the peers' band, or for
    their survival the raid's others of their role and the kills' players added up. `judged` is
    each measure as it moved: `better` is null where it has no good way to, and `verdict` and
    `chance` where nothing judges it."""
    return json.dumps(
        {
            "player": page.name,
            "report": page.night.report_code,
            "encounter_id": page.encounter_id,
            "boss": page.boss,
            "difficulty": page.difficulty,
            "nights": [
                {
                    "report": each.night.report_code, "label": each.night.label,
                    "received": each.received,
                }
                for each in page.situations
            ],
            "peers": page.peers.model_dump(mode="json"),
            "footing": page.footing.value,
            "builds": None if page.builds is None else page.builds.model_dump(mode="json"),
            "measures": [
                {
                    "key": reading.key, "label": reading.label, "badge": reading.badge.value,
                    "better": None if judged[reading.key].better is Better.NEITHER
                    else judged[reading.key].better.value,
                    "nights": [mark.text for mark in reading.marks],
                    **_beside(reading),
                    "verdict": judged[reading.key].verdict,
                    "chance": judged[reading.key].chance,
                }
                for reading in readings_of(page)
            ],
        },
        ensure_ascii=False,
        indent=2,
    )

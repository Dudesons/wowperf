# ABOUTME: The view model of a raider's page, in French: their situation, then their damage.
# ABOUTME: Pure. It sets a night beside the peers' median and middle half, and judges nothing.

import json
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.lab.figures import Badge, clock
from wowperf.lab.kill_cut import cut_at
from wowperf.lab.measures import Better, Measure, Part, PullKey, Unit, pooled, value_text
from wowperf.lab.nights import Night, name_nights
from wowperf.lab.player_measures import (
    MIN_PEERS,
    PHASE_FLOOR_MS,
    Footing,
    Held,
    PeerBand,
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
from wowperf.lab.player_rows import Enemy, PlayerRows
from wowperf.lab.received import ReceivedRules
from wowperf.lab.specs import SpecNames
from wowperf.lab.spell_facts import Mob

SHARE_FLOOR = 2
"""A type of enemy has its row where it takes this share of the damage, in percent, tonight or
in the peers' median. The rest of them are one row together."""

RECEIVED_FLOOR = 10
"""A buff received has its row where it is on for this share of the time alive, in percent,
tonight or in the peers' median."""

NAMELESS = "PNJ sans nom"

HEALER = "healer"
"""The role whose page has no damage block, as the lab stores it."""

GIVERS = 3
"""How many kinds of giver a buff's row names, those that gave it most."""


class Mark(Frozen):
    """The raider's figure on one night, and where it stands on its row's drawing, in percent of
    the width. `text` and `left` are None on a night that has none."""

    night: Night
    text: str | None
    left: float | None


class Band(Frozen):
    """The peers' figures as the page writes them, and where they stand on the drawing."""

    median: str
    low_half: str
    high_half: str
    low: str
    high: str
    count: int
    left: float
    width: float
    middle: float


class Reading(Frozen):
    """One figure: the raider's on each night, the page's own last, beside the peers' band, None
    where too few of them have it. `weight` is the higher of tonight's figure and the peers'
    median, by which rows are kept and ordered."""

    key: str
    label: str
    unit: Unit
    badge: Badge
    marks: tuple[Mark, ...]
    band: Band | None
    weight: float


class PhaseName(Frozen):
    """A phase as the raid calls it. `phase_id` is None for what no phase covers, and `is_whole`
    says that nothing is covered: the boss names no phase."""

    phase_id: int | None
    name: str | None
    is_whole: bool


class PhaseRow(Frozen):
    """The raider's damage in one phase: over how many pulls of the night, and how long alive."""

    phase: PhaseName
    pulls: int
    lived: str
    rate: Reading


class TargetKind(Frozen):
    """A type of enemy, or with no `game_id` the rest of them together."""

    game_id: int | None
    name: str | None
    is_boss: bool = False
    shares_name: bool = False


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
    mobs: dict[int, Mob]
    min_peers: int = MIN_PEERS
    phase_floor: int = PHASE_FLOOR_MS // 1000
    share_floor: int = SHARE_FLOOR
    received_floor: int = RECEIVED_FLOOR


def _pull(seat: Seat) -> PullKey:
    return seat[0], seat[1]


def _place(value: float, top: float) -> float:
    return round(100 * value / top, 2) if top > 0 else 0.0


def read_beside(
    measure: Measure, nights: Sequence[Night], peers: Iterable[float]
) -> Reading:
    """A measure of the raider's on each night, beside what each peer's own figure is, in the
    measure's unit. The drawing starts at zero and ends at the highest of what it shows: the
    marks and the middle half. The range past it is written, not drawn."""
    figures = [
        pooled(
            measure.unit,
            [part for (code, _), part in measure.parts.items() if code == night.report_code],
        )
        for night in nights
    ]
    found = peer_band(list(peers))
    top = max(
        [figure for figure in figures if figure is not None]
        + ([] if found is None else [found.high_half]),
        default=0.0,
    )
    return Reading(
        key=measure.key, label=measure.label, unit=measure.unit, badge=measure.badge,
        marks=tuple(
            Mark(
                night=night,
                text=None if figure is None else value_text(measure.unit, figure),
                left=None if figure is None else max(_place(figure, top), 0.0),
            )
            for night, figure in zip(nights, figures, strict=True)
        ),
        band=None if found is None else _band(found, measure.unit, top),
        weight=max(figures[-1] or 0.0, 0.0 if found is None else found.median),
    )


def _band(found: PeerBand, unit: Unit, top: float) -> Band:
    left = max(_place(found.low_half, top), 0.0)
    return Band(
        median=value_text(unit, found.median),
        low_half=value_text(unit, found.low_half), high_half=value_text(unit, found.high_half),
        low=value_text(unit, found.low), high=value_text(unit, found.high), count=found.count,
        left=left, width=round(max(_place(found.high_half, top) - left, 0.0), 2),
        middle=max(_place(found.median, top), 0.0),
    )


def _key(*names: object) -> str:
    return ".".join(["player", *(str(name) for name in names if name is not None)])


def _measure(key: str, label: str, unit: Unit, parts: Mapping[PullKey, Part]) -> Measure:
    # No verdict is read from it yet, so which way is better is never asked of it.
    return Measure(
        key=key, label=label, unit=unit, better=Better.HIGHER, badge=Badge.DERIVED, parts=parts
    )


def _percent(part: float, whole: float) -> float | None:
    return 100 * part / whole if whole > 0 else None


def _known(values: Iterable[float | None]) -> list[float]:
    return [value for value in values if value is not None]


Amount = Callable[[PhaseDamage], float]
"""What a row counts of a player's damage in a phase: all of it, or what one type took."""


class _Phase:
    """One phase's damage: ours by pull, and the peers' at our moments. A rate is read beside
    the peers in the raider's situation, `alike`, and a share beside them all."""

    def __init__(
        self, name: PhaseName, nights: Sequence[Night], ours: Mapping[Seat, PhaseDamage],
        peers: Mapping[Seat, PhaseDamage], alike: frozenset[Seat],
    ) -> None:
        self.name, self.nights, self.ours = name, nights, ours
        self.peers = list(peers.values())
        self.alike = [found for seat, found in peers.items() if seat in alike]
        self.tonight = [
            found for seat, found in ours.items() if seat[0] == nights[-1].report_code
        ]
        if name.is_whole:
            self.where = ""
        elif name.phase_id is None:
            self.where = ", hors phase"
        else:
            self.where = f", {name.name or 'phase inconnue'}"

    def rate(self, key: str, label: str, amount: Amount, *names: object) -> Reading:
        parts = {
            _pull(seat): Part(amount(found), found.lived_ms) for seat, found in self.ours.items()
        }
        return read_beside(
            _measure(
                _key(key, self.name.phase_id, *names), f"{label}{self.where}", Unit.PER_SECOND,
                parts,
            ),
            self.nights,
            [1000 * amount(found) / found.lived_ms for found in self.alike],
        )

    def share(self, key: str, label: str, amount: Amount, *names: object) -> Reading:
        parts = {
            _pull(seat): Part(amount(found), found.total) for seat, found in self.ours.items()
        }
        return read_beside(
            _measure(
                _key(key, self.name.phase_id, *names), f"{label}{self.where}", Unit.PERCENT, parts
            ),
            self.nights,
            _known(_percent(amount(found), found.total) for found in self.peers),
        )

    def target(self, target: TargetKind, name: str, amount: Amount) -> TargetRow:
        key = "rest" if target.game_id is None else target.game_id
        return TargetRow(
            target=target,
            share=self.share("share", f"Part des dégâts sur {name}", amount, key),
            rate=self.rate("rate", f"Dégâts par seconde sur {name}", amount, key),
        )

    def targets(self, enemies: Mapping[int, Enemy], shared: frozenset[str | None]) -> PhaseTargets:
        """A row for each type that takes enough of the damage, the most first, and one for the
        rest of them, those met on an earlier night alone included."""
        met = sorted({
            game_id for found in (*self.ours.values(), *self.peers) for game_id in found.by_target
        })

        def on(game_id: int) -> Amount:
            return lambda found: found.by_target.get(game_id, 0)

        rows = [
            self.target(
                TargetKind(
                    game_id=game_id, name=enemies[game_id].name,
                    is_boss=enemies[game_id].is_boss, shares_name=enemies[game_id].name in shared,
                ),
                enemies[game_id].name or NAMELESS, on(game_id),
            )
            for game_id in met
        ]
        kept = sorted(
            (row for row in rows if row.share.weight >= SHARE_FLOOR),
            key=lambda row: -row.share.weight,
        )
        left = [on(game_id) for game_id in met
                if game_id not in {row.target.game_id for row in kept}]
        if left:
            kept.append(
                self.target(
                    TargetKind(game_id=None, name=None), "le reste",
                    lambda found: sum(amount(found) for amount in left),
                )
            )
        return PhaseTargets(phase=self.name, rows=tuple(kept))


def _damage_block(
    rows: PlayerRows, nights: Sequence[Night], alike: frozenset[Seat],
    phases: Mapping[int, str],
) -> DamageBlock:
    """The raider's damage a second alive by phase, then by type of enemy in each."""
    cuts = phase_cuts(
        each for each in rows.ours if each.seat[0] == nights[-1].report_code
    )
    ours = damage_by_seat(rows.ours, rows.dealt)
    peers = damage_by_seat(rows.peers, rows.dealt, cuts)
    in_order = sorted(cuts, key=lambda phase_id: (phase_id is None, phase_id or 0))
    names = Counter(enemy.name for enemy in rows.enemies.values())
    shared = frozenset(name for name, count in names.items() if count > 1)
    read = [
        _Phase(
            PhaseName(
                phase_id=phase_id, name=None if phase_id is None else phases.get(phase_id),
                is_whole=in_order == [None],
            ),
            nights,
            {seat: found[phase_id] for seat, found in ours.items() if phase_id in found},
            {seat: found[phase_id] for seat, found in peers.items() if phase_id in found},
            alike,
        )
        for phase_id in in_order
    ]
    return DamageBlock(
        phases=tuple(
            PhaseRow(
                phase=phase.name, pulls=len(phase.tonight),
                lived=clock(sum(found.lived_ms for found in phase.tonight)),
                rate=phase.rate("damage", "Dégâts par seconde en vie", lambda found: found.total),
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
            _measure(
                key, label, Unit.PERCENT,
                {
                    _pull(each.seat): Part(
                        time_under(bands.get(each.seat, ()), lasts=self.lasts), each.alive_ms
                    )
                    for each in self.ours
                },
            ),
            nights,
            _known(
                _percent(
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
    buffs: _Buffs,
) -> tuple[ReceivedRow, ...]:
    """The buffs other players gave: those that change the comparison first, on or not, then the
    others by how long they are on. The haste of the whole raid has a line of its own."""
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
            _key("received", ability_id), f"Temps en vie sous {name}", nights, _by_seat(bands)
        )
        if ability_id not in counting and reading.weight < RECEIVED_FLOOR:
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
        _measure(
            _key("after_death"), "Part du pull après la première mort", Unit.PERCENT,
            {
                _pull(each.seat): Part(each.reach_ms - each.alive_ms, each.reach_ms)
                for each in rows.ours
            },
        ),
        nights,
        _known(
            _percent(
                cut.lived(each.reach_ms) - cut.lived(each.alive_ms), cut.lived(each.reach_ms)
            )
            for each in rows.peers
        ),
    )


def _middle(levels: Sequence[int]) -> float | None:
    band = peer_band(levels)
    return None if band is None else band.median


def build_player_page(
    rows: PlayerRows,
    rules: ReceivedRules,
    names: SpecNames,
    phases: Mapping[int, str],
    mobs: Mapping[int, Mob],
) -> PlayerPage:
    named = {night.report_code: night for night in name_nights(rows.nights)}
    # A night the raider did not play, or played on another specialisation alone, has no column.
    with_pulls = {each.seat[0] for each in rows.ours}
    nights = [night for night in named.values() if night.report_code in with_pulls]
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

    levels = [rows.item_levels[each.seat] for each in mine if each.seat in rows.item_levels]
    raid_wide = [band for band in rows.held if band.ability_id in rules.raid_wide.ability_ids]
    is_healer = rows.role == HEALER
    return PlayerPage(
        name=rows.choice.raider.name,
        label=names.label(rows.class_name, rows.spec),
        is_healer=is_healer,
        boss=rows.choice.boss_name,
        difficulty=rows.choice.difficulty,
        encounter_id=rows.choice.encounter_id,
        night=nights[-1],
        nights=tuple(nights),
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
            _key("raid_wide"), f"Temps en vie sous {rules.raid_wide.name}", nights,
            _by_seat(raid_wide),
        ),
        received=_received(rows, rules, names, nights, buffs),
        damage=None if is_healer else _damage_block(rows, nights, alike, phases),
        mobs=dict(mobs),
    )


def readings_of(page: PlayerPage) -> list[Reading]:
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
    ]


def as_json(page: PlayerPage) -> str:
    """The page's measures, each figure as the page writes it: the raider's on each night, in
    the order of `nights`, the page's own last, and the peers' band."""
    drawn = {"left", "width", "middle"}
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
            "measures": [
                {
                    "key": reading.key, "label": reading.label, "badge": reading.badge.value,
                    "nights": [mark.text for mark in reading.marks],
                    "peers": None if reading.band is None
                    else reading.band.model_dump(mode="json", exclude=drawn),
                }
                for reading in readings_of(page)
            ],
        },
        ensure_ascii=False,
        indent=2,
    )

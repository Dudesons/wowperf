# ABOUTME: The view model of a raider's cycle, in French: spells, cooldowns, silences and upkeep.
# ABOUTME: Pure. Each figure stands beside every peer's, whatever they received; nothing is judged.

from collections import defaultdict
from collections.abc import Callable, Collection, Mapping, Sequence

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.base import Frozen
from wowperf.domain.season import CooldownAbility
from wowperf.lab.cycle import (
    ECHO_MS,
    SILENCE_MS,
    Copy,
    Presses,
    allowed,
    in_phase,
    lives_of,
    pressed,
    shared,
    signs_of,
    silence,
    silences,
    time_lived,
    time_up,
    types_that_die,
    unpressed_lengths,
    usual,
    with_presses_before,
)
from wowperf.lab.cycle_rows import CycleRows
from wowperf.lab.figures import length_text
from wowperf.lab.kill_cut import Cut, cut_at
from wowperf.lab.measures import SCALE, Part, Unit
from wowperf.lab.moments import Seen, in_steps, parts_of
from wowperf.lab.nights import Night
from wowperf.lab.player_measures import (
    PHASE_FLOOR_MS,
    Alive,
    Seat,
    Span,
    joined,
    phase_cuts,
    time_over,
)
from wowperf.lab.player_rows import PlayerRows, shared_names
from wowperf.lab.readings import (
    NAMELESS,
    PhaseName,
    Reading,
    SpellName,
    TargetKind,
    key_of,
    measure_of,
    phase_names,
    pull_of,
    read_beside,
)

CAST_FLOOR = 1
"""A spell pressed this many times a minute, tonight or in the peers' median, is in the table.
The others are folded under it."""

UPKEEP_FLOOR = 10
"""A debuff or a buff has its row where it is up this share of the time, in percent, tonight or
in the peers' median: the core's floor (`domain/comparison/uptime.py`)."""

KEPT_UP = 50
"""An effect is one to keep up where the peers' median has it on for this share of the time, in
percent. Below, it is a cooldown's window or a potion's, and longer is not better. What the
raider had on as long the night before keeps its row too, however little is left of it."""


class SpellRow(Frozen):
    """How often a spell is pressed. `is_unpressed` says the raider never did tonight."""

    spell: SpellName
    is_unpressed: bool
    rate: Reading


class CooldownRow(Frozen):
    """A damage cooldown: its presses over what its base length, `lasts`, allowed, and when the
    first came. The band is that of the peers who pressed it at all."""

    spell: SpellName
    lasts: str
    is_unpressed: bool
    used: Reading
    first: Reading


class UpkeepRow(Frozen):
    """A debuff on one boss in one phase, or with no `phase` on one type of add."""

    target: TargetKind
    phase: PhaseName | None
    time: Reading


class UpkeepGroup(Frozen):
    spell: SpellName
    rows: tuple[UpkeepRow, ...]


class OwnRow(Frozen):
    spell: SpellName
    time: Reading


class CycleBlock(Frozen):
    """What bears the name of a spell pressed is in `dots` and `own`, the rest in the `other_`
    ones. `not_read` names the types of add hit whose deaths the log does not give."""

    spells: tuple[SpellRow, ...]
    other_spells: tuple[SpellRow, ...]
    cooldowns: tuple[CooldownRow, ...]
    silent: Reading
    dots: tuple[UpkeepGroup, ...]
    other_dots: tuple[UpkeepGroup, ...]
    own: tuple[OwnRow, ...]
    other_own: tuple[OwnRow, ...]
    not_read: tuple[str, ...]
    upkeep_floor: int = UPKEEP_FLOOR
    silence_seconds: int = SILENCE_MS // 1000
    echo_ms: int = ECHO_MS

    @property
    def readings(self) -> tuple[Reading, ...]:
        """Every figure of the block, in its order."""
        return (
            *(row.rate for row in (*self.spells, *self.other_spells)),
            *(reading for row in self.cooldowns for reading in (row.used, row.first)),
            self.silent,
            *(row.time for group in (*self.dots, *self.other_dots) for row in group.rows),
            *(row.time for row in (*self.own, *self.other_own)),
        )


Figure = Callable[[Alive, Cut | None], Part | None]
"""What one player gives a row over their pull: an amount and what it is out of, whole for the
raider and at their moments, given as the cut, for a peer. None where it says nothing of them."""


class Side:
    """The raider's pulls and the peers that a row is read on, and the cut those pulls make."""

    def __init__(
        self, ours: Sequence[Alive], peers: Sequence[Alive], nights: Sequence[Night]
    ) -> None:
        self.ours, self.peers, self.nights = ours, peers, nights
        self.tonight = [each for each in ours if each.seat[0] == nights[-1].report_code]
        self.cut = cut_at(each.alive_ms for each in self.tonight)
        last = {night.report_code for night in nights[-2:]}
        self.lately = [each for each in ours if each.seat[0] in last]
        """Their pulls of tonight and of the night before."""

    def read(
        self, key: str, label: str, unit: Unit, figure: Figure, cut: Cut | None = None,
        seen: Seen | None = None,
    ) -> Reading:
        """`seen` is what the figure counts as it happens, where it does (`moments.py`)."""
        theirs = [figure(each, self.cut if cut is None else cut) for each in self.peers]
        return read_beside(
            measure_of(
                key, label, unit,
                parts_of(
                    self.ours, lambda each: figure(each, None), self.nights[-1].report_code, seen
                ),
            ),
            self.nights,
            [
                part.amount if unit is Unit.CLOCK else SCALE[unit] * part.amount / part.out_of
                for part in theirs if part is not None and part.out_of > 0
            ],
        )


def _lived(each: Alive, cut: Cut | None) -> float:
    return each.alive_ms if cut is None else cut.lived(each.alive_ms)


class _Casts:
    """Who pressed what, and when, the spells named `elsewhere` on the page aside. Those `asked`
    for by name have their row, pressed or not."""

    def __init__(
        self, rows: CycleRows, side: Side, by_seat: Presses, elsewhere: Collection[str],
        asked: Collection[str],
    ) -> None:
        self.side, self.by_seat = side, by_seat
        self.signs = signs_of(rows.casts)
        self.tonight = {
            name for each in side.tonight for name in self.by_seat.get(each.seat, {})
        }
        self.pressed = self.tonight | usual(
            (
                name for each in side.peers
                for name, moments in self.by_seat.get(each.seat, {}).items()
                if pressed(moments, side.cut) > 0
            ),
            len(side.peers),
        )
        self.names = (self.pressed | set(asked)) - set(elsewhere)
        self.known = self.pressed | {
            name for each in side.lately for name in self.by_seat.get(each.seat, {})
        }
        """What the raider pressed the night before too: a cooldown or an effect they gave up."""

    def moments(self, each: Alive, name: str) -> Sequence[int]:
        return self.by_seat.get(each.seat, {}).get(name, ())

    def rate(self, key: str, name: str) -> Reading:
        return self.side.read(
            key, f"{name} par minute en vie", Unit.PER_MINUTE,
            lambda each, cut: Part(pressed(self.moments(each, name), cut), _lived(each, cut)),
            seen=lambda each: (
                each.alive_ms, [(at_ms, 1) for at_ms in self.moments(each, name)]
            ),
        )

    def used(self, key: str, name: str, ability: CooldownAbility) -> Reading:
        """A peer who never pressed it may not have it: they are no measure of it."""

        def figure(each: Alive, cut: Cut | None) -> Part | None:
            moments = self.moments(each, name)
            if cut is not None and not moments:
                return None
            return Part(
                pressed(moments, cut),
                allowed(each.alive_ms, 1000 * ability.cooldown_seconds, ability.charges, cut),
            )

        return self.side.read(
            key, f"{name} : appuis sur ce que son temps de recharge permettait", Unit.PERCENT,
            figure,
        )

    def first(self, key: str, name: str) -> Reading:
        def figure(each: Alive, cut: Cut | None) -> Part | None:
            moments = self.moments(each, name)
            if not moments or (cut is not None and not cut.share(moments[0])):
                return None
            return Part(moments[0])

        return self.side.read(key, f"Premier appui sur {name}", Unit.CLOCK, figure)

    def silent(self) -> Reading:
        return self.side.read(
            key_of("silent"), "Temps en vie sans lancer de sort", Unit.PERCENT,
            lambda each, cut: Part(
                silence(self.signs.get(each.seat, ()), each.alive_ms, cut), _lived(each, cut)
            ),
            seen=lambda each: (
                each.alive_ms,
                in_steps(silences(self.signs.get(each.seat, ()), each.alive_ms)),
            ),
        )


class _Upkeep:
    """What each player kept up, on the pulls whose bands were read alone. The buffs `asked` for
    by name have their row, seen or not."""

    def __init__(
        self, rows: CycleRows, side: Side, phases: Mapping[int, str], asked: Collection[str]
    ) -> None:
        self.rows, self.side = rows, side
        self.cuts = phase_cuts(side.tonight)
        self.phases = [
            name for name in phase_names(self.cuts, phases)
            # What no phase covers is no stretch of the fight to keep anything up in.
            if name.phase_id is not None or name.is_whole
        ]
        self.kept: dict[tuple[Seat, str], list[Span]] = defaultdict(list)
        for own in rows.kept:
            self.kept[own.seat, own.name].append((own.start_ms, own.end_ms))
        lately = {each.seat for each in side.lately}
        peers = {each.seat for each in side.peers}
        self.on_themselves = {name for seat, name in self.kept if seat in lately} | usual(
            (name for seat, name in self.kept if seat in peers), len(peers)
        ) | set(asked)
        self.on: dict[tuple[Seat, str, int], dict[Copy, list[Span]]] = defaultdict(dict)
        for band in rows.on_enemies:
            self.on[band.seat, band.name, band.game_id].setdefault(
                Copy(band.game_id, band.instance), []
            ).append((band.start_ms, band.end_ms))
        by_pull = defaultdict(list)
        for life in rows.lives:
            by_pull[life.pull].append(life)
        self.lives = {
            each.seat: lives_of(by_pull[pull_of(each.seat)], each.alive_ms)
            for each in (*side.ours, *side.peers)
        }
        self.lived: dict[tuple[Seat, int, bool], float] = {}

    def on_boss(self, key: str, name: str, target: TargetKind, phase: PhaseName) -> Reading:
        """The share of the phase it was up for while the raid hit the boss, whichever copy of the
        boss held it. A pull that hit it for less than `PHASE_FLOOR_MS` there does not count."""
        game_id, phase_id = target.game_id or 0, phase.phase_id

        def within(each: Alive, spans: Sequence[Span]) -> list[Span]:
            if phase_id is None:
                return joined(spans)
            return in_phase(spans, self.rows.visits.get(pull_of(each.seat), ()), phase_id)

        def figure(each: Alive, cut: Cut | None) -> Part | None:
            there = within(
                each,
                shared(
                    self.rows.hit.get((pull_of(each.seat), game_id), ()), [(0, each.alive_ms)]
                ),
            )
            if time_over(there) < PHASE_FLOOR_MS:
                return None
            spans = [
                span for held in self.on.get((each.seat, name, game_id), {}).values()
                for span in held
            ]
            up = shared(joined(within(each, spans)), there)
            return Part(time_over(up, cut), time_over(there, cut))

        return self.side.read(
            key, f"Part du temps avec {name} sur {target.name or NAMELESS}{phase.where}",
            Unit.PERCENT, figure, self.cuts[phase_id],
        )

    def on_adds(self, key: str, name: str, target: TargetKind) -> Reading:
        """The share of its copies' lives it was up for, all of them together."""
        game_id = target.game_id or 0

        def figure(each: Alive, cut: Cut | None) -> Part | None:
            asked = (each.seat, game_id, cut is None)
            if asked not in self.lived:
                self.lived[asked] = time_lived(game_id, self.lives[each.seat], cut)
            bands = self.on.get((each.seat, name, game_id), {})
            return Part(time_up(game_id, bands, self.lives[each.seat], cut), self.lived[asked])

        return self.side.read(
            key, f"Part du temps avec {name} sur {target.name or NAMELESS}", Unit.PERCENT, figure
        )

    def on_self(self, key: str, name: str) -> Reading:
        """The share of the time alive it was up for. One put on before the pull and never
        touched has no band: a pull of ours whose aura table lists it all the same says nothing,
        nor does a peer without a band, whose kill has no such table."""

        def figure(each: Alive, cut: Cut | None) -> Part | None:
            spans = self.kept.get((each.seat, name), ())
            if not spans and (cut is not None or (each.seat, name) in self.rows.carried):
                return None
            return Part(time_over(spans, cut), _lived(each, cut))

        return self.side.read(key, f"Part du temps avec {name} sur toi", Unit.PERCENT, figure)


def _has_row(reading: Reading, asked: Collection[str], is_theirs: bool) -> bool:
    """Whether an effect is on long enough for a row: tonight, for the peers, or the night before
    where the raider presses it themself, unless a note asks for it anyway."""
    before = reading.values[-2] if is_theirs and len(reading.values) > 1 else None
    return (
        reading.weight >= UPKEEP_FLOOR or reading.key in asked
        or (before is not None and before >= KEPT_UP)
    )


def build_cycle(
    rows: PlayerRows, cycle: CycleRows, by_seat: Presses,
    cooldowns: Mapping[str, CooldownAbility], defensives: Collection[str],
    nights: Sequence[Night], phases: Mapping[int, str], asked: Collection[str] = (),
) -> CycleBlock:
    """The block, `nights` being the page's own columns, its night last, `by_seat` when each
    player pressed each spell, and `cooldowns` the damage ones by the name they are pressed
    under. The `defensives` have their rows in the block on survival. A measure whose key is
    `asked` keeps its row, under a floor or at zero. A cooldown whose own effect was on as the
    pull started was pressed before it, unless it was gone within the time that effect lasts
    when it comes to the raider or to a peer without a press."""
    effects = [band for band in cycle.kept if band.name in cooldowns]
    unpressed = unpressed_lengths(
        (
            (band.seat, band.name, band.start_ms, band.end_ms) for band in effects
            if band.start_ms > 0
        ),
        cycle.casts,
    )
    by_seat = with_presses_before(
        by_seat,
        (
            (band.seat, band.name, band.end_ms) for band in effects
            if band.start_ms == 0 and band.end_ms > unpressed.get(band.name, 0)
        ),
    )
    icons = CdnIcons({
        spell.ability_id: spell.icon for spell in cycle.spells.values() if spell.icon
    })

    def spell(name: str) -> SpellName:
        return SpellName(name=name, icon=icons.url(cycle.spells[name].ability_id))

    def key(kind: str, name: str, *where: object) -> str:
        return key_of(kind, *where, cycle.spells[name].ability_id)

    def followed(*kinds: str) -> set[str]:
        return {name for name in cycle.spells if any(key(kind, name) in asked for kind in kinds)}

    casts = _Casts(
        cycle, Side(rows.ours, rows.peers, nights), by_seat, defensives,
        followed("casts", "cooldown", "first"),
    )
    timed = {
        name: ability for name, ability in cooldowns.items()
        if name in casts.names or name in casts.known - set(defensives)
    }
    spells = sorted(
        (
            SpellRow(
                spell=spell(name), is_unpressed=name not in casts.tonight,
                rate=casts.rate(key("casts", name), name),
            )
            for name in casts.names - timed.keys()
        ),
        key=lambda row: (-row.rate.weight, row.spell.name),
    )

    upkeep = _Upkeep(
        cycle,
        Side(
            [each for each in rows.ours if each.seat in rows.read],
            [each for each in rows.peers if each.seat in rows.read], nights,
        ),
        phases, followed("own"),
    )
    read_on = types_that_die(cycle.lives)
    shared_by_two = shared_names(cycle.enemies)
    met: dict[str, set[int]] = defaultdict(set)
    for band in cycle.on_enemies:
        met[band.name].add(band.game_id)
    hit = {band.game_id for band in cycle.on_enemies}
    groups = []
    for name, targets in met.items():
        found = []
        for game_id in sorted(targets & cycle.enemies.keys()):
            enemy = cycle.enemies[game_id]
            target = TargetKind(
                game_id=game_id, name=enemy.name, is_boss=enemy.is_boss,
                shares_name=enemy.name in shared_by_two,
            )
            if enemy.is_boss:
                found += [
                    UpkeepRow(
                        target=target, phase=phase,
                        time=upkeep.on_boss(
                            key("on", name, game_id, phase.phase_id), name, target, phase
                        ),
                    )
                    for phase in upkeep.phases
                ]
            elif game_id in read_on:
                found.append(
                    UpkeepRow(
                        target=target, phase=None,
                        time=upkeep.on_adds(key("on", name, game_id), name, target),
                    )
                )
        kept = sorted(
            (
                row for row in found
                # An enemy the raider did not meet tonight is nothing to keep a debuff on.
                if row.time.marks[-1].text is not None
                and _has_row(row.time, asked, name in casts.known)
            ),
            key=lambda row: -row.time.weight,
        )
        if kept:
            groups.append(UpkeepGroup(spell=spell(name), rows=tuple(kept)))
    groups.sort(key=lambda group: (-group.rows[0].time.weight, group.spell.name))

    own = sorted(
        (
            row for row in (
                OwnRow(spell=spell(name), time=upkeep.on_self(key("own", name), name))
                for name in upkeep.on_themselves
            ) if _has_row(row.time, asked, row.spell.name in casts.known)
        ),
        key=lambda row: (-row.time.weight, row.spell.name),
    )
    return CycleBlock(
        spells=tuple(row for row in spells if row.rate.weight >= CAST_FLOOR),
        other_spells=tuple(row for row in spells if row.rate.weight < CAST_FLOOR),
        cooldowns=tuple(
            CooldownRow(
                spell=spell(name), lasts=length_text(ability.cooldown_seconds),
                is_unpressed=name not in casts.tonight,
                used=casts.used(key("cooldown", name), name, ability),
                first=casts.first(key("first", name), name),
            )
            for name, ability in timed.items()
        ),
        silent=casts.silent(),
        dots=tuple(group for group in groups if group.spell.name in casts.known),
        other_dots=tuple(group for group in groups if group.spell.name not in casts.known),
        own=tuple(row for row in own if row.spell.name in casts.known),
        other_own=tuple(row for row in own if row.spell.name not in casts.known),
        not_read=tuple(sorted({
            enemy.name for game_id, enemy in cycle.enemies.items()
            if game_id in hit and enemy.name is not None
            and not enemy.is_boss and game_id not in read_on
        })),
    )

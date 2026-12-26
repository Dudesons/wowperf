# ABOUTME: The view model of a raider's survival, in French: deaths, defensives and hits taken.
# ABOUTME: Pure. Each figure stands beside the raid's others of their role and the kills' players.

from collections import Counter
from collections.abc import Callable, Collection, Mapping, Sequence

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.analysis.recap import READY
from wowperf.domain.base import Frozen
from wowperf.domain.season import CooldownAbility
from wowperf.lab.contacts import HURT_PERCENT, LEAST_CONTACTS, Contact
from wowperf.lab.cycle import Presses, pressed, usual
from wowperf.lab.cycle_rows import CycleRows
from wowperf.lab.death_classes import DeathClass, DeathSpeed, death_class, death_speed
from wowperf.lab.death_tools import DeathTools, used_tools
from wowperf.lab.defensive_tips import cooldown_text
from wowperf.lab.figures import clock
from wowperf.lab.kill_cut import Cut, cut_at
from wowperf.lab.measures import SCALE, MeasuredAbility, Part, Unit
from wowperf.lab.moments import Seen, parts_of
from wowperf.lab.nights import REPORT_URL, Night
from wowperf.lab.player_measures import Alive, Seat, phase_cuts
from wowperf.lab.player_rows import PlayerRows
from wowperf.lab.readings import (
    AmongReading,
    PhaseName,
    SpellName,
    key_of,
    measure_of,
    phase_names,
    read_among,
)
from wowperf.lab.survival import (
    Left,
    added_up,
    causes_of,
    companions,
    hits_taken,
    hurt_among,
    left_at,
    while_alive,
)
from wowperf.lab.survival_rows import OwnDeath, SurvivalRows


class NightDeaths(Frozen):
    """How often the raider died on one night, over the pulls they played."""

    night: Night
    deaths: int
    pulls: int


class CauseRow(Frozen):
    """An ability that killed the raider, `ability` being None for the deaths the log gives no
    killing blow, and how often on each night, the page's own last."""

    ability_id: int | None
    ability: str | None
    deaths: tuple[int, ...]


class DeathRow(Frozen):
    """One death of the page's night. `defensives` are what was left of the raider's own, and
    `consumables` those that were ready."""

    attempt: int
    link: str
    clock: str
    phase: str | None
    ability_id: int | None
    ability: str | None
    death_class: DeathClass
    speed: DeathSpeed | None
    defensives: Left
    consumables: tuple[str, ...]


class DefensiveRow(Frozen):
    """How often a defensive is pressed, beside the players of the specialisation alone.
    `presses` are the raider's tonight, and `pressers` the peers who pressed it at all."""

    spell: SpellName
    lasts: str
    presses: int
    pressers: int
    is_unpressed: bool
    rate: AmongReading


class HitRow(Frozen):
    """How often an ability touches the raider in a phase, and how often it finds them already
    hurt: `hurt` of the `known` contacts whose victim's life the log gives. `is_counted` is
    False where no pull tonight has them alive in the phase for long enough to count."""

    ability_id: int
    ability: str | None
    phase: PhaseName
    is_counted: bool
    contacts: int
    rate: AmongReading
    hurt: int
    known: int
    hurt_share: AmongReading


class SurvivalBlock(Frozen):
    """`others` are the raid's players of the raider's `role` they are read beside, and
    `role_peers` the kills' players of it. `died` counts the raider's deaths tonight."""

    role: str | None
    others: int
    role_peers: int
    died: int
    deaths: AmongReading
    nights: tuple[NightDeaths, ...]
    causes: tuple[CauseRow, ...]
    listed: tuple[DeathRow, ...]
    classes: tuple[DeathClass, ...]
    defensives: tuple[DefensiveRow, ...]
    hits: tuple[HitRow, ...]
    hurt_percent: int = HURT_PERCENT
    least_contacts: int = LEAST_CONTACTS

    @property
    def readings(self) -> tuple[AmongReading, ...]:
        """Every figure of the block, in its order."""
        return (
            self.deaths,
            *(row.rate for row in self.defensives),
            *(reading for row in self.hits for reading in (row.rate, row.hurt_share)),
        )


Figure = Callable[[Alive, Cut | None], Part | None]
"""What one player gives a row over one pull: ours whole, a kill's at the raider's moments, given
as the cut. None where it says nothing of them."""


class _Beside:
    """The raider's pulls, the raid's others and the kills' players a row is read beside."""

    def __init__(
        self, ours: Sequence[Alive], others: Sequence[Sequence[Alive]], kills: Sequence[Alive],
        nights: Sequence[Night],
    ) -> None:
        self.ours, self.others, self.kills, self.nights = ours, others, kills, nights

    def read(
        self, key: str, label: str, unit: Unit, figure: Figure, cut: Cut, least: int = 0,
        seen: Seen | None = None,
    ) -> AmongReading:
        """`seen` is what the figure counts as it happens, where it does (`moments.py`)."""

        def together(pulls: Sequence[Alive]) -> Part:
            parts = [part for each in pulls if (part := figure(each, None)) is not None]
            return Part(sum(part.amount for part in parts), sum(part.out_of for part in parts))

        theirs = [together(pulls) for pulls in self.others]
        return read_among(
            measure_of(
                key, label, unit,
                parts_of(
                    self.ours, lambda each: figure(each, None), self.nights[-1].report_code, seen
                ),
            ),
            self.nights,
            [
                SCALE[unit] * part.amount / part.out_of
                for part in theirs if part.out_of > 0 and part.out_of >= least
            ],
            added_up(figure(each, cut) for each in self.kills),
            least,
        )


def _listed(
    own: Sequence[OwnDeath], names: Mapping[int, str], phases: Mapping[int, str], report_code: str
) -> tuple[DeathRow, ...]:
    used = used_tools(
        DeathTools(player="", server=None, tools=death.defensives) for death in own
    )
    return tuple(
        DeathRow(
            attempt=death.attempt, link=f"{REPORT_URL}{report_code}#fight={death.fight_id}",
            clock=clock(death.at_ms),
            phase=None if death.phase_id is None else phases.get(death.phase_id),
            ability_id=death.ability_id,
            ability=None if death.ability_id is None else names.get(death.ability_id),
            death_class=death_class(death.kind, death.took_ms),
            speed=death_speed(death.took_ms, death.hits),
            defensives=left_at(death.defensives, used),
            consumables=tuple(
                tool.ability for tool in death.consumables if tool.state == READY
            ),
        )
        for death in own
    )


def _defensives(
    rows: PlayerRows, cycle: CycleRows, by_seat: Presses,
    listed: Mapping[str, CooldownAbility], tonight: Sequence[Alive], nights: Sequence[Night],
    asked: Collection[str],
) -> tuple[DefensiveRow, ...]:
    """Each defensive of the specialisation pressed tonight, or by half the peers at the moments
    the raider was alive, and those whose key is `asked`."""
    cut = cut_at(each.alive_ms for each in tonight)
    beside = _Beside(rows.ours, (), rows.peers, nights)
    icons = CdnIcons({
        spell.ability_id: spell.icon for spell in cycle.spells.values() if spell.icon
    })

    def moments(each: Alive, name: str) -> Sequence[int]:
        return by_seat.get(each.seat, {}).get(name, ())

    pressers = Counter(
        name for each in rows.peers for name in listed if pressed(moments(each, name), cut) > 0
    )
    usually = usual(pressers.elements(), len(rows.peers))
    found = []
    for name, ability in listed.items():
        key = key_of("defensive", ability.ability_id)
        presses = sum(len(moments(each, name)) for each in tonight)
        if not presses and name not in usually and key not in asked:
            continue

        def figure(each: Alive, cut: Cut | None, name: str = name) -> Part:
            lived = each.alive_ms if cut is None else cut.lived(each.alive_ms)
            return Part(pressed(moments(each, name), cut), lived)

        def seen(each: Alive, name: str = name) -> tuple[int, list[tuple[int, float]]]:
            return each.alive_ms, [(at_ms, 1) for at_ms in moments(each, name)]

        found.append(
            DefensiveRow(
                spell=SpellName(name=name, icon=icons.url(cycle.spells[name].ability_id)),
                lasts=cooldown_text(ability.cooldown_seconds, ability.charges),
                presses=presses, pressers=pressers[name], is_unpressed=not presses,
                rate=beside.read(
                    key, f"{name} : appuis pour 10 minutes en vie", Unit.PER_TEN_MINUTES,
                    figure, cut, seen=seen,
                ),
            )
        )
    return tuple(sorted(found, key=lambda row: (-row.rate.weight, row.spell.name)))


def build_survival(
    rows: PlayerRows,
    survival: SurvivalRows,
    cycle: CycleRows,
    by_seat: Presses,
    defensives: Mapping[str, CooldownAbility],
    nights: Sequence[Night],
    phases: Mapping[int, str],
    asked: Collection[str] = (),
) -> SurvivalBlock:
    """The block, `nights` being the page's own columns, its night last, `by_seat` when each
    player pressed each spell, and `defensives` the specialisation's by the name they are
    pressed under. A defensive whose key is `asked` has its row, pressed or not."""
    code = nights[-1].report_code
    tonight = [each for each in rows.ours if each.seat[0] == code]
    others = companions(survival.mates, len(tonight))
    beside = _Beside(rows.ours, others, survival.role_peers, nights)

    died: dict[Seat, list[int]] = {}
    for death in survival.deaths:
        died.setdefault(death.seat, []).append(death.at_ms)
    ours = {each.seat for each in rows.ours}
    own = [death for death in survival.deaths if death.seat in ours]
    listed = _listed(survival.own, survival.names, phases, code)

    cuts = phase_cuts(tonight)
    everyone = [*rows.ours, *(each for pulls in others for each in pulls), *survival.role_peers]
    places = {
        name.phase_id: name
        for name in phase_names(
            {phase_id for each in tonight for phase_id in each.phases}
            | {ability.phase_id for ability in survival.abilities},
            phases,
        )
    }

    def hit_row(ability: MeasuredAbility) -> HitRow:
        phase_id, ability_id = ability.phase_id, ability.ability_id
        found = while_alive(survival.contacts.get((phase_id, ability_id), ()), everyone)
        cut, phase = cuts.get(phase_id, cut_at(())), places[phase_id]
        name = ability.name or "Capacité non nommée"

        def of(each: Alive) -> Sequence[Contact]:
            return found.get(each.seat, ())

        def rate(each: Alive, cut: Cut | None) -> Part | None:
            return hits_taken(each, of(each), phase_id, cut)

        def hurt(each: Alive, cut: Cut | None) -> Part | None:
            # A phase counts for the two figures alike.
            return None if rate(each, cut) is None else hurt_among(of(each), cut)

        counted = [each for each in tonight if rate(each, None) is not None]
        tolls = [hurt_among(of(each)) for each in counted]
        return HitRow(
            ability_id=ability_id, ability=ability.name, phase=phase, is_counted=bool(counted),
            contacts=sum(len(of(each)) for each in counted),
            rate=beside.read(
                key_of("hits", phase_id, ability_id),
                f"{name}{phase.where} : coups pour 10 minutes en vie", Unit.PER_TEN_MINUTES,
                rate, cut,
                seen=lambda each: (
                    each.phases.get(phase_id, 0),
                    [(contact.in_phase_ms, 1) for contact in of(each)],
                ),
            ),
            hurt=int(sum(toll.amount for toll in tolls)),
            known=int(sum(toll.out_of for toll in tolls)),
            hurt_share=beside.read(
                key_of("hurt", phase_id, ability_id),
                f"{name}{phase.where} : coups reçus déjà blessé", Unit.PERCENT, hurt, cut,
                LEAST_CONTACTS,
            ),
        )

    return SurvivalBlock(
        role=rows.role, others=len(others), role_peers=len(survival.role_peers),
        died=sum(len(died.get(each.seat, ())) for each in tonight),
        deaths=beside.read(
            key_of("deaths"), "Morts avant la perte, pour 100 pulls", Unit.PER_HUNDRED,
            lambda each, cut: Part(pressed(died.get(each.seat, ()), cut), 1),
            # What is counted ends the raider's own time: the pulls' ends cut a kill.
            cut_at(each.reach_ms for each in tonight),
            seen=lambda each: (
                each.reach_ms, [(at_ms, 1) for at_ms in died.get(each.seat, ())]
            ),
        ),
        nights=tuple(
            NightDeaths(
                night=night,
                deaths=sum(death.seat[0] == night.report_code for death in own),
                pulls=sum(each.seat[0] == night.report_code for each in rows.ours),
            )
            for night in nights
        ),
        causes=tuple(
            CauseRow(
                ability_id=cause.ability_id,
                ability=None if cause.ability_id is None
                else survival.names.get(cause.ability_id),
                deaths=cause.deaths,
            )
            for cause in causes_of(own, [night.report_code for night in nights])
        ),
        listed=listed,
        classes=tuple(dict.fromkeys(row.death_class for row in listed)),
        defensives=_defensives(rows, cycle, by_seat, defensives, tonight, nights, asked),
        hits=tuple(hit_row(ability) for ability in survival.abilities),
    )

# ABOUTME: One raider's nights, their peers and the raid as facts, for the tests of the page.
# ABOUTME: Each builder fills what a test leaves out; no database, and the sanctioned names only.

import math
from collections.abc import Collection, Mapping, Sequence
from typing import Any

from wowperf.domain.season import (
    CooldownAbility,
    DefensiveAbility,
    Defensives,
    ThroughputCooldowns,
)
from wowperf.lab.build_rows import NO_BUILDS, BuildRows
from wowperf.lab.contacts import Contact
from wowperf.lab.cycle import Life, Row, Visit
from wowperf.lab.cycle_rows import CycleRows, Kept, OnEnemy, Spell
from wowperf.lab.death_tools import Tool
from wowperf.lab.falls import LabKind
from wowperf.lab.measures import MeasuredAbility
from wowperf.lab.named import NO_TERMS, Term
from wowperf.lab.nights import NightFacts
from wowperf.lab.notes import Note
from wowperf.lab.pages.render import render_player_page
from wowperf.lab.placement import SECOND_MS, WINDOW_MS, Run
from wowperf.lab.placement_rows import PlacementRows, Step
from wowperf.lab.player_measures import Alive, Dealt, Held, Seat
from wowperf.lab.player_model import PlayerPage, build_player_page
from wowperf.lab.player_moves import build_player_opening, read_moves
from wowperf.lab.player_rows import Enemy, PlayerChoice, PlayerRows, Raider
from wowperf.lab.player_spells import NO_SENTENCES, PlayerSentences
from wowperf.lab.prepull import NO_STARTS, Start
from wowperf.lab.received import Given, RaidWide, ReceivedRules
from wowperf.lab.specs import load_spec_names
from wowperf.lab.spell_facts import Spell as SpellTip
from wowperf.lab.survival_rows import OwnDeath, SurvivalRows
from wowperf.lab.talents import NO_TALENT_NAMES, TalentNames

BEFORE, TONIGHT = "before", "tonight"
DAY = 86_400_000
INFUSION, LUST, SHOUT = 10060, 2825, 6673
RAWLING, BOSS, CLUTCH = 701, 702, 703
PRIEST, WARRIOR = ("Priest", "Holy"), ("Warrior", "Arms")
PHASES = {1: "P1", 2: "P2"}
RUPTURE, GARROTE, KINGSBANE, POISON = "Rupture", "Garrote", "Kingsbane", "Deadly Poison"
SHIV = "Shiv"
"""A cooldown of two charges."""
SPELLS = {RUPTURE: 1943, GARROTE: 703, KINGSBANE: 385627, POISON: 2818, SHIV: 5938,
          "Ice Block": 45438, "Ice Barrier": 11426}
COOLDOWNS = ThroughputCooldowns(
    entries=(
        ("Mage/Frost", (
            CooldownAbility(ability_id=385627, name="Kingsbane", cooldown_seconds=60.0),
            CooldownAbility(ability_id=5938, name="Shiv", cooldown_seconds=60.0, charges=2),
        )),
        ("Mage/Fire", (
            CooldownAbility(ability_id=703, name="Garrote", cooldown_seconds=60.0),
        )),
    )
)
BLOCK, BARRIER = "Ice Block", "Ice Barrier"
"""Defensives, the second without a listing for another specialisation."""
VENOM, WAVES = 900, 901
"""Abilities the night's page measures, each in its phase."""
DEFENSIVES = Defensives(
    entries=(
        ("Mage/Frost", (
            DefensiveAbility(ability_id=45438, name=BLOCK, cooldown_seconds=240.0),
            DefensiveAbility(ability_id=11426, name=BARRIER, cooldown_seconds=25.0),
        )),
    )
)
RULES = ReceivedRules(
    gives=(Given(ability_id=INFUSION, name="Infusion de puissance", lasts_ms=15_000),),
    raid_wide=RaidWide(name="Bloodlust ou équivalent", ability_ids=frozenset({LUST})),
)


def ours(fight_id: int, night: str = TONIGHT) -> Seat:
    return (night, fight_id, 11)


def peer(index: int) -> Seat:
    return (f"ref{index}", 1, 21)


def lived(seat: Seat, p1: int = 100_000, p2: int = 0, reach_ms: int | None = None) -> Alive:
    phases: dict[int | None, int] = {1: p1} if not p2 else {1: p1, 2: p2}
    return Alive(seat, p1 + p2 if reach_ms is None else reach_ms, p1 + p2, phases)


def hit(seat: Seat, damage: int, target: int = BOSS, phase: int = 1, at_ms: int = 1_000) -> Dealt:
    return Dealt(seat, phase, at_ms, target, damage)


def buff(
    seat: Seat, start_ms: int, end_ms: int, ability_id: int = INFUSION,
    giver: tuple[str, str] | None = PRIEST,
) -> Held:
    return Held(seat, ability_id, giver, start_ms, end_ms)


PEERS_HELD = [buff(peer(n), 0, 90_000, SHOUT, WARRIOR) for n in range(4)]
"""A shout each of four peers had from a warrior."""


def facts(
    mine: Sequence[Alive], peers: Sequence[Alive] = (), dealt: Sequence[Dealt] = (),
    held: Sequence[Held] = (), **changes: Any,
) -> PlayerRows:
    """A Frost Mage's nights, every pull's buffs read unless `changes` says."""
    everyone = [*mine, *peers]
    return PlayerRows(
        **{
            "choice": PlayerChoice(Raider("Emberkin", "Hyjal"), TONIGHT, 3492, "Ula'tek", 5),
            "class_name": "Mage", "spec": "Frost", "role": "damage",
            "nights": (NightFacts(report_code=BEFORE, report_start_ms=0),
                       NightFacts(report_code=TONIGHT, report_start_ms=DAY)),
            "absent": (), "other_specs": (), "kills": len(peers), "ours": tuple(mine),
            "peers": tuple(peers), "item_levels": {each.seat: 700 for each in everyone},
            "read": frozenset(each.seat for each in everyone), "dealt": dealt, "held": held,
            "abilities": {SHOUT: "Battle Shout"},
            "enemies": {RAWLING: Enemy("Blightscale Rawling", False),
                        BOSS: Enemy("Ula'tek", True), CLUTCH: Enemy(None, False)},
            **changes,
        }
    )


def press(seat: Seat, at_ms: int, name: str = RUPTURE) -> Row:
    return Row(seat, at_ms, name, True, SPELLS[name])


def presses_of(seat: Seat, count: int, name: str = RUPTURE) -> list[Row]:
    """So many presses, a second apart from the pull's start."""
    return [press(seat, 1_000 * at, name) for at in range(count)]


def kept(seat: Seat, start_ms: int, end_ms: int, name: str = RUPTURE) -> Kept:
    return Kept(seat, name, start_ms, end_ms)


def on(
    seat: Seat, start_ms: int, end_ms: int, name: str = RUPTURE, target: int = BOSS,
    instance: int = 0,
) -> OnEnemy:
    return OnEnemy(seat, name, target, instance, start_ms, end_ms)


def add(seat: Seat, instance: int, arrival_ms: int, death_ms: int | None) -> Life:
    return Life((seat[0], seat[1]), RAWLING, instance, arrival_ms, death_ms)


def cycle(**given: Any) -> CycleRows:
    """What the cycle is made of, nothing but what `given` says. The spells are those above."""
    return CycleRows(
        **{
            "casts": (), "kept": (), "on_enemies": (), "lives": (), "visits": {}, "hit": {},
            "carried": frozenset(),
            "spells": {name: Spell(at, "art.jpg") for name, at in SPELLS.items()},
            "names": {at: name for name, at in SPELLS.items()},
            "enemies": {RAWLING: Enemy("Blightscale Rawling", False),
                        BOSS: Enemy("Ula'tek", True), CLUTCH: Enemy(None, False)},
            **given,
        }
    )


def stage_one(seats: Sequence[Seat], ms: int = 1_000_000) -> dict[tuple[str, int], list[Visit]]:
    """Each pull in Stage One from its start."""
    return {(seat[0], seat[1]): [Visit(1, 0, ms, 0)] for seat in seats}


def hit_whole(
    seats: Sequence[Seat], ms: int = 1_000_000
) -> dict[tuple[tuple[str, int], int], list[tuple[int, int]]]:
    """The boss of each pull, hit from the pull's start on."""
    return {((seat[0], seat[1]), BOSS): [(0, ms)] for seat in seats}


def mate(actor: int, fight_id: int = 1) -> Seat:
    """Another of the raid, in the raider's pull of tonight."""
    return (TONIGHT, fight_id, actor)


def other(index: int) -> Seat:
    """A player of the raider's role in another guild's kill, of any specialisation."""
    return (f"ref{index}", 1, 31)


def measured(ability_id: int = VENOM, phase_id: int | None = 1) -> MeasuredAbility:
    return MeasuredAbility(
        key=f"death.{phase_id}.{ability_id}", ability_id=ability_id,
        name={VENOM: "Venom Bolt", WAVES: "Caustic Waves"}[ability_id], phase_id=phase_id,
        phase=None if phase_id is None else PHASES[phase_id],
    )


def touches(
    seat: Seat, count: int, phase_id: int | None = 1, before: float | None = 90.0,
    at_ms: int = 1_000,
) -> list[Contact]:
    """So many contacts, a second apart from `at_ms` into the pull and into the phase."""
    return [
        Contact(
            pull=(seat[0], seat[1]), player=seat[2], phase_id=phase_id,
            at_ms=at_ms + 1_000 * at, in_phase_ms=at_ms + 1_000 * at, x=None, y=None, hits=1,
            whole=None, taken=None, before=before,
        )
        for at in range(count)
    ]


def own_death(fight_id: int = 1, at_ms: int = 50_000, **changes: Any) -> OwnDeath:
    """One of the raider's deaths of tonight, whose place `changes` says, with nothing left."""
    return OwnDeath(
        **{
            "fight_id": fight_id, "attempt": fight_id, "at_ms": at_ms, "phase_id": 1,
            "ability_id": VENOM, "kind": LabKind.BURST, "took_ms": 800, "hits": 3,
            "defensives": (), "consumables": (), **changes,
        }
    )


def tool(name: str, state: str, ability_id: int | None = None) -> Tool:
    return Tool(ability_id=SPELLS.get(name, ability_id), ability=name, state=state)


def survival(**given: Any) -> SurvivalRows:
    """How the raider survives, nothing but what `given` says."""
    return SurvivalRows(
        **{
            "mates": (), "role_peers": (), "deaths": (), "own": (), "abilities": (),
            "contacts": {}, "names": {VENOM: "Venom Bolt", WAVES: "Caustic Waves"},
            "spells": (), **given,
        }
    )


def track(seat: Seat, places: Sequence[tuple[float, float]]) -> list[Step]:
    """Where a player was, one place a second from the pull's start, and their yards since the
    last one."""
    return [
        Step(at, x, y, None if not at else math.dist((x, y), places[at - 1]))
        for at, (x, y) in enumerate(places)
    ]


def run(
    seat: Seat, yards: float, window: int = 0, phase_id: int | None = 1, fastest: float = 0,
    held: int | None = None,
) -> Run:
    """A window whose fastest second is its second one."""
    at_ms = window * WINDOW_MS
    return Run(seat, phase_id, window, at_ms, yards, fastest, at_ms // SECOND_MS + 1, held)


def placement(**given: Any) -> PlacementRows:
    """How everyone moves, nothing but what `given` says."""
    return PlacementRows(
        **{
            "steps": {}, "runs": (), "others": (), "swings": {}, "enemies": {}, "strikes": {},
            "casts": {}, "hits": {}, **given,
        }
    )


def page_of(
    rows: PlayerRows, played: CycleRows | None = None, survived: SurvivalRows | None = None,
    asked: Collection[str] = (), placed: PlacementRows | None = None,
    spells: Mapping[int, SpellTip] | None = None,
    sentences: PlayerSentences = NO_SENTENCES,
    starts: Mapping[Seat, Start] = NO_STARTS,
    builds: BuildRows = NO_BUILDS, talents: TalentNames = NO_TALENT_NAMES,
) -> PlayerPage:
    return build_player_page(
        rows, RULES, load_spec_names(), PHASES, {}, played or cycle(), COOLDOWNS,
        survived or survival(), placed or placement(), DEFENSIVES, spells or {}, asked,
        sentences, starts, builds, talents,
    )


def html_of(
    page: PlayerPage, note: Note | None = None, previous: Note | None = None,
    lexicon: Mapping[str, Term] = NO_TERMS,
) -> str:
    """The page as drawn, on its note and the validated one before where they are given."""
    asked = [] if previous is None else [point.measure or "" for point in previous.work]
    return render_player_page(
        page, build_player_opening(page, read_moves(page, asked), note, previous, lexicon)
    )

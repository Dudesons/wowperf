# ABOUTME: One raider's nights and their peers as facts, for the tests of the page and its model.
# ABOUTME: Each builder fills what a test leaves out; no database, and the sanctioned names only.

from collections.abc import Sequence
from typing import Any

from wowperf.lab.nights import NightFacts
from wowperf.lab.player_measures import Alive, Dealt, Held, Seat
from wowperf.lab.player_model import PlayerPage, build_player_page
from wowperf.lab.player_rows import Enemy, PlayerChoice, PlayerRows, Raider
from wowperf.lab.received import Given, RaidWide, ReceivedRules
from wowperf.lab.specs import load_spec_names

BEFORE, TONIGHT = "before", "tonight"
DAY = 86_400_000
INFUSION, LUST, SHOUT = 10060, 2825, 6673
RAWLING, BOSS, CLUTCH = 701, 702, 703
PRIEST, WARRIOR = ("Priest", "Holy"), ("Warrior", "Arms")
PHASES = {1: "P1", 2: "P2"}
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


def page_of(rows: PlayerRows) -> PlayerPage:
    return build_player_page(rows, RULES, load_spec_names(), PHASES, {})

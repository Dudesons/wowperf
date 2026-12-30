# ABOUTME: Rows written straight into a lab database, for the tests of its views and readers.
# ABOUTME: Each builder fills the columns a test leaves out, with the sanctioned names only.

from typing import Any

from wowperf.lab.store import declared_tables
from wowperf.storage.database import Connection

CODE = "abc123"
ENCOUNTER = 3492
PULL_MS = 1_000_000
"""Pull `n` starts at `n * PULL_MS`, so that a moment into a pull is easy to place."""
PHASES = {1: "Stage One", 2: "Stage Two"}

Row = dict[str, Any]


def put(con: Connection, table: str, *rows: Row) -> None:
    """Insert each row with every column of the table named; a column left out is NULL.

    All in one statement: a row inserted alone is a commit of its own, which waits for the disk."""
    names = [name for name, _ in declared_tables()[table]]
    for row in rows:
        unknown = sorted(set(row) - set(names))
        assert not unknown, f"{table} has no column {unknown}"
    if not rows:
        return
    values = f"({', '.join('?' for _ in names)})"
    con.execute(
        f"INSERT INTO {table} ({', '.join(names)}) VALUES {', '.join(values for _ in rows)}",
        [row.get(name) for row in rows for name in names],
    )


def fight(fight_id: int, **changes: Any) -> Row:
    start = fight_id * PULL_MS
    return {
        "report_code": CODE, "fight_id": fight_id, "side": "ours", "encounter_id": ENCOUNTER,
        "boss_name": "Ula'tek", "difficulty": 5, "size": 20, "kill": False,
        "fight_percentage": 40.0, "boss_percentage": 30.0, "last_phase": 1,
        "start_ms": start, "end_ms": start + 240_000, "report_start_ms": 0,
        "wcl_partition": None, "partition_source": "report rankings", **changes,
    }


def player(fight_id: int, actor_id: int, name: str, **changes: Any) -> Row:
    return {
        "report_code": CODE, "fight_id": fight_id, "actor_id": actor_id, "name": name,
        "server": "Hyjal", "class_name": "Mage", "spec": "Frost", "item_level": 700,
        "role": "damage", **changes,
    }


def mechanic_pull(fight_id: int, mechanic: str, version: int, **changes: Any) -> Row:
    return {
        "report_code": CODE, "fight_id": fight_id, "mechanic": mechanic, "version": version,
        **changes,
    }


def ability(ability_id: int, name: str) -> Row:
    return {"report_code": CODE, "ability_id": ability_id, "name": name, "icon": "spell_x.jpg"}


def death(
    fight_id: int, actor_id: int, order: int, at_ms: int, kind: str = "burst", **changes: Any
) -> Row:
    """A roster death, with no speed unless `changes` gives its `took_ms` and its `hits`."""
    return {
        "report_code": CODE, "fight_id": fight_id, "actor_id": actor_id,
        "ts": fight_id * PULL_MS + at_ms, "death_order": order, "before_loss": True,
        "is_loss": False, "kind": kind, "max_hit_points": 1_000_000, "killing_hit": 400_000,
        "window_damage": 800_000, "killing_ability_id": 900, "took_ms": None, "hits": None,
        **changes,
    }


def taken(
    fight_id: int, seq: int, at_ms: int, target: int, amount: int, **changes: Any
) -> Row:
    """A hit a player took, `at_ms` into the pull, dealt by actor 701."""
    return {
        "report_code": CODE, "fight_id": fight_id, "seq": seq,
        "ts": fight_id * PULL_MS + at_ms, "source_id": 701, "source_instance": 0,
        "target_id": target, "ability_id": 900, "amount": amount,
        "unmitigated_amount": None, "absorbed": None, "mitigated": None, "overkill": None,
        "hit_type": 1, "tick": False, "is_aoe": False, "buffs": None, "resource_actor": None,
        "hit_points": None, "max_hit_points": None, "x": None, "y": None, **changes,
    }


def enemy_cast(fight_id: int, seq: int, at_ms: int, ability_id: int, **changes: Any) -> Row:
    """What an enemy, actor 701, casts `at_ms` into the pull."""
    return {
        "report_code": CODE, "fight_id": fight_id, "seq": seq,
        "ts": fight_id * PULL_MS + at_ms, "event_type": "cast", "source_id": 701,
        "source_instance": 0, "target_id": None, "ability_id": ability_id, **changes,
    }


def state(
    fight_id: int, actor_id: int, at_ms: int, name: str, value: str, **changes: Any
) -> Row:
    return {
        "report_code": CODE, "fight_id": fight_id, "actor_id": actor_id,
        "ts": fight_id * PULL_MS + at_ms, "grp": "own", "owner_id": None, "ability_id": None,
        "name": name, "state": value, "seconds": None, **changes,
    }


def window(
    fight_id: int, seq: int, phase_id: int, start_ms: int, end_ms: int, **changes: Any
) -> Row:
    """A phase window, its times given from the pull's start and stored report-relative."""
    start = fight_id * PULL_MS
    return {
        "report_code": CODE, "fight_id": fight_id, "seq": seq, "phase_id": phase_id,
        "name": PHASES.get(phase_id), "is_intermission": False,
        "start_ms": start + start_ms, "end_ms": start + end_ms, **changes,
    }


def reach(
    fight_id: int, outcome: str, reach_ms: int, phase_id: int | None = 1, **changes: Any
) -> Row:
    """How far a pull got, in a phase open since the pull's start unless `changes` says."""
    return {
        "report_code": CODE, "fight_id": fight_id, "outcome": outcome, "reach_ms": reach_ms,
        "phase_id": phase_id, "phase_name": None if phase_id is None else PHASES.get(phase_id),
        "since_phase_ms": None if phase_id is None else reach_ms, **changes,
    }


def actor(
    fight_id: int, actor_id: int, name: str, actor_type: str = "NPC", **changes: Any
) -> Row:
    """An actor of the report, as each pull carries it. Its game id is `900_000 + actor_id`
    unless `changes` says: the fixture's own, which no NPC of the game is claimed to have."""
    return {
        "report_code": CODE, "fight_id": fight_id, "actor_id": actor_id,
        "game_id": 900_000 + actor_id, "name": name, "actor_type": actor_type,
        "sub_type": "NPC" if actor_type == "NPC" else actor_type, "pet_owner": None,
        **changes,
    }


def dealt(
    fight_id: int, seq: int, at_ms: int, source: int, target: int, amount: int,
    **changes: Any,
) -> Row:
    """A hit we dealt, `at_ms` into the pull, on the first copy of its target."""
    return {
        "report_code": CODE, "fight_id": fight_id, "seq": seq,
        "ts": fight_id * PULL_MS + at_ms, "source_id": source, "source_instance": 0,
        "target_id": target, "target_instance": 0, "ability_id": 900, "amount": amount,
        "absorbed": None, "overkill": None, "mitigated": None, "unmitigated_amount": None,
        "hit_type": 1, "tick": None, "is_aoe": False, "support_id": None, "subtracts": None,
        **changes,
    }


def buff_band(
    fight_id: int, source: int, target: int, ability_id: int, start_ms: int, end_ms: int,
    **changes: Any,
) -> Row:
    """A stretch a buff sat on a player, its times given from the pull's start and stored
    report-relative."""
    start = fight_id * PULL_MS
    return {
        "report_code": CODE, "fight_id": fight_id, "source_id": source, "target_id": target,
        "ability_id": ability_id, "start_ms": start + start_ms, "end_ms": start + end_ms,
        **changes,
    }


def upkeep(fight_id: int, **changes: Any) -> Row:
    """A pull whose buffs, and debuffs on enemies, were read."""
    return {"report_code": CODE, "fight_id": fight_id, "version": 1, **changes}


def life(
    fight_id: int, actor_id: int, instance: int, arrival_ms: int, death_ms: int | None,
    wave: int = 1, state_at_loss: str = "alive", **changes: Any,
) -> Row:
    """One add's life, its times from the pull's start as the loader stores them."""
    return {
        "report_code": CODE, "fight_id": fight_id, "actor_id": actor_id,
        "game_id": 900_000 + actor_id, "instance": instance, "arrival_ms": arrival_ms,
        "death_ms": death_ms, "wave": wave, "state_at_loss": state_at_loss, **changes,
    }


def reference(fight_id: int, **changes: Any) -> Row:
    """Another guild's kill as the board named it: pull `fight_id` of report `CODE`."""
    return {
        "report_code": CODE, "fight_id": fight_id, "encounter_id": ENCOUNTER, "difficulty": 5,
        "wcl_partition": 2, "bracket": 22, "guild_id": 1, "board_item_level": 335.45,
        "duration_ms": 580_000, "deaths": 2, "kill_start_ms": fight_id * PULL_MS,
        "first_drawn_at": "2026-12-21T10:00:00+00:00", **changes,
    }


def first_kill(guild_id: int, kill_start_ms: int, **changes: Any) -> Row:
    """A guild's oldest kill on the board, at the fixture boss, Mythic, partition 2, size 20."""
    return {
        "encounter_id": ENCOUNTER, "difficulty": 5, "wcl_partition": 2, "size": 20,
        "guild_id": guild_id, "kill_start_ms": kill_start_ms, **changes,
    }


def partition(wcl_partition: int, name: str, **changes: Any) -> Row:
    """A partition of the board at the fixture boss, as a draw's zone named it."""
    return {"encounter_id": ENCOUNTER, "wcl_partition": wcl_partition, "name": name, **changes}


def stored_egg(
    fight_id: int, series: int, carrier_id: int | None, end_ms: int, outcome: str,
    **changes: Any,
) -> Row:
    """One stored egg, its times from the pull's start: carried for ten seconds unless
    `changes` says, or on the ground when it has no carrier."""
    return {
        "report_code": CODE, "fight_id": fight_id, "series": series, "carrier_id": carrier_id,
        "applied_ms": None if carrier_id is None else end_ms - 10_000, "pickup_ms": None,
        "pickup_x": None, "pickup_y": None, "quarter": None, "also_quarters": [],
        "end_ms": end_ms, "outcome": outcome, "cause": None, "cause_read": None, **changes,
    }

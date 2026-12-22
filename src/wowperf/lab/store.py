# ABOUTME: The raid lab's DuckDB schema, and the loader that fills it from the raw store.
# ABOUTME: Rows keep what ingestion drops; beside them, the core's judgements of each pull.

import json
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

import duckdb

from wowperf.adapters.wcl.ingest import IngestError, build_player_auras
from wowperf.adapters.wcl.queries import (
    CASTS_QUERY,
    DAMAGE_DONE_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DEATHS_QUERY,
    ENEMY_CASTS_QUERY,
    ENEMY_DEATHS_QUERY,
    HEALING_QUERY,
    INTERRUPTS_QUERY,
    PLAYER_DEBUFFS_QUERY,
    RESURRECTS_QUERY,
)
from wowperf.adapters.wcl.repository import read_ability_dictionary, read_report
from wowperf.lab.board import KillFacts, first_kills, kill_facts, partition_names
from wowperf.lab.judge import Catalogue, judge_pull, load_catalogue
from wowperf.lab.provision import PROFILES, fetch_pull
from wowperf.lab.raw_store import NotInRawStore, RawEntry, RawStore, ReplaySource, Side
from wowperf.lab.views import VIEWS

Column = tuple[str, str]
Row = dict[str, Any]
Connection = duckdb.DuckDBPyConnection
"""The database connection, named here so that tests need not import DuckDB."""

PULL_KEY: tuple[Column, ...] = (("report_code", "VARCHAR"), ("fight_id", "INTEGER"))
EVENT_KEY: tuple[Column, ...] = (*PULL_KEY, ("seq", "INTEGER"), ("ts", "BIGINT"))

# Declared, never inferred: inference typed some ids HUGEINT in the spike (design
# section 10). Timestamps are milliseconds, as the log gives them, and stay so.
TABLES: dict[str, tuple[Column, ...]] = {
    "fights": (
        *PULL_KEY,
        ("side", "VARCHAR"),
        ("encounter_id", "INTEGER"),
        ("boss_name", "VARCHAR"),
        ("difficulty", "INTEGER"),
        ("size", "INTEGER"),
        ("kill", "BOOLEAN"),
        ("fight_percentage", "DOUBLE"),
        ("boss_percentage", "DOUBLE"),
        ("last_phase", "INTEGER"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
        ("report_start_ms", "BIGINT"),
        ("wcl_partition", "INTEGER"),
        ("partition_source", "VARCHAR"),
        # The wipe-call rule the pull's deaths were read under (`lab/wipe_calls.py`),
        # NULL for a boss without an entry: the page states the rule applied, not one
        # edited in the data file since.
        ("wipe_call_suicide", "VARCHAR"),
        ("wipe_call_lead_ms", "BIGINT"),
    ),
    "players": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("name", "VARCHAR"),
        ("server", "VARCHAR"),
        ("class_name", "VARCHAR"),
        ("spec", "VARCHAR"),
        ("item_level", "INTEGER"),
        ("role", "VARCHAR"),
    ),
    "abilities": (
        ("report_code", "VARCHAR"),
        ("ability_id", "BIGINT"),
        ("name", "VARCHAR"),
        ("icon", "VARCHAR"),
    ),
    "casts": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("hit_points", "BIGINT"),
        ("max_hit_points", "BIGINT"),
        ("resource_actor", "INTEGER"),
        ("x", "INTEGER"),
        ("y", "INTEGER"),
    ),
    "enemy_casts": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("target_id", "INTEGER"),
        ("ability_id", "BIGINT"),
    ),
    "deaths": (
        *EVENT_KEY,
        ("target_id", "INTEGER"),
        ("killer_id", "INTEGER"),
        ("killer_instance", "INTEGER"),
        ("killing_ability_id", "BIGINT"),
    ),
    "damage_taken": (
        *EVENT_KEY,
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("target_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("amount", "BIGINT"),
        ("unmitigated_amount", "BIGINT"),
        ("absorbed", "BIGINT"),
        ("mitigated", "BIGINT"),
        ("overkill", "BIGINT"),
        ("hit_type", "INTEGER"),
        ("tick", "BOOLEAN"),
        ("is_aoe", "BOOLEAN"),
        ("buffs", "VARCHAR"),
        ("resource_actor", "INTEGER"),
        ("hit_points", "BIGINT"),
        ("max_hit_points", "BIGINT"),
        ("x", "INTEGER"),
        ("y", "INTEGER"),
    ),
    "interrupts": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("interrupted_ability_id", "BIGINT"),
    ),
    "resurrections": (
        *EVENT_KEY,
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("ability_id", "BIGINT"),
    ),
    # Not a pull's healing. Only what landed on a dying player in the run-up to each
    # of their deaths: the core fetches the stream scoped to that player, over the
    # windows `healing_windows` cuts. A pull without deaths has no rows here.
    # `seq` counts through those windows one after another, player by player, so
    # it is not time order across them: order by `(ts, seq)`.
    "healing": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("amount", "BIGINT"),
        ("soaked_ability_id", "BIGINT"),
        ("attacker_id", "INTEGER"),
    ),
    "auras": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("name", "VARCHAR"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
    ),
    # One row per finding the core returns for the pull, in its order. Evidence and
    # facts are kept as JSON text: SQL reads them with `CAST(evidence AS JSON)`.
    "findings": (
        *PULL_KEY,
        ("seq", "INTEGER"),
        ("finding_id", "VARCHAR"),
        ("title", "VARCHAR"),
        ("detail", "VARCHAR"),
        ("confidence", "VARCHAR"),
        ("seconds_lost", "DOUBLE"),
        ("evidence", "VARCHAR"),
        ("facts", "VARCHAR"),
        ("pull_index", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("ability_name", "VARCHAR"),
        ("quantifier", "VARCHAR"),
        ("player_slug", "VARCHAR"),
    ),
    # Every roster death, with how it happened: the core's kind
    # (`domain/analysis/death_kinds.py`), refined into a fall on a boss whose entry
    # reads falls (`lab/falls.py`). `before_loss` is the cut the night page counts up
    # to; every death is kept. `loss_reason` is set on the death the pull is lost at:
    # `fourth_death`, or `wipe_call` where the call came first, and that death is then
    # not counted.
    "death_kinds": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("ts", "BIGINT"),
        ("death_order", "INTEGER"),
        ("before_loss", "BOOLEAN"),
        ("is_loss", "BOOLEAN"),
        ("kind", "VARCHAR"),
        ("max_hit_points", "BIGINT"),
        ("killing_hit", "BIGINT"),
        ("window_damage", "BIGINT"),
        ("killing_ability_id", "BIGINT"),
        ("loss_reason", "VARCHAR"),
    ),
    # At each roster death, every saving tool in the death card's seven states.
    # `grp` is own, consumable or external; a death is (pull, actor_id, ts).
    "death_defensives": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("ts", "BIGINT"),
        ("grp", "VARCHAR"),
        ("owner_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("name", "VARCHAR"),
        ("state", "VARCHAR"),
        ("seconds", "DOUBLE"),
    ),
    # A pull cut into the phases its log names (`lab/reach.py`, by the core's `phase_at`
    # rule), report-relative as `ts` is. A boss whose log names no phase has no row; a
    # transition naming an id the encounter's list lacks has a row with no name.
    "phase_windows": (
        *PULL_KEY,
        ("seq", "INTEGER"),
        ("phase_id", "INTEGER"),
        ("name", "VARCHAR"),
        ("is_intermission", "BOOLEAN"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
    ),
    # How far each pull got (`lab/reach.py`): lost, reset or kill, the moment reached in ms
    # from the pull's start, and the phase it was in then, with how long it had been open.
    "pull_reach": (
        *PULL_KEY,
        ("outcome", "VARCHAR"),
        ("reach_ms", "BIGINT"),
        ("phase_id", "INTEGER"),
        ("phase_name", "VARCHAR"),
        ("since_phase_ms", "BIGINT"),
    ),
    # The report's actors, copied onto each of its pulls so that a pull's rows are deleted
    # and replaced together. `actor_type` is the log's `type`: Player, Pet or NPC; an NPC's
    # `sub_type` reads Boss, NPC or Unknown; a pet names its owner.
    "actors": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("game_id", "BIGINT"),
        ("name", "VARCHAR"),
        ("actor_type", "VARCHAR"),
        ("sub_type", "VARCHAR"),
        ("pet_owner", "INTEGER"),
    ),
    # Every hit our side dealt. A row whose `subtracts` is true is a second attribution of
    # damage another row already counts: its source is the supporting player, `support_id`
    # the actor supported (wcl-api skill, "What the damage-done stream sums to").
    "damage_done": (
        *EVENT_KEY,
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("amount", "BIGINT"),
        ("absorbed", "BIGINT"),
        ("overkill", "BIGINT"),
        ("mitigated", "BIGINT"),
        ("unmitigated_amount", "BIGINT"),
        ("hit_type", "INTEGER"),
        ("tick", "BOOLEAN"),
        ("is_aoe", "BOOLEAN"),
        ("support_id", "INTEGER"),
        ("subtracts", "BOOLEAN"),
    ),
    "enemy_deaths": (
        *EVENT_KEY,
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("killer_id", "INTEGER"),
        ("killing_ability_id", "BIGINT"),
        ("ability_id", "BIGINT"),
    ),
    # The debuffs our players took of the abilities `data/lab/eggs.toml` names for the
    # pull's boss: an egg's shell, its hatching, and what breaks one. Empty on a boss with
    # no entry, at a difficulty the boss's entry does not list, and on another guild's kill,
    # which asks for none.
    "debuffs": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("ability_id", "BIGINT"),
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("stack", "INTEGER"),
    ),
    # Each add's life in its pull (`lab/adds.py`), in ms from the pull's start as `reach_ms`
    # is: first seen, dead (NULL where the log shows no death), its wave among the arrivals
    # of its type, and where it stood at the pull's loss, or its end on a kill or a reset.
    "add_lives": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("game_id", "BIGINT"),
        ("instance", "INTEGER"),
        ("arrival_ms", "BIGINT"),
        ("death_ms", "BIGINT"),
        ("wave", "INTEGER"),
        ("state_at_loss", "VARCHAR"),
    ),
    # Each egg of the pull's first Stage One (`lab/eggs.py`), in ms from the pull's start
    # as `reach_ms` is: a carried egg from its shell's application, an egg on the ground
    # from its hatching alone, with no carrier, pickup or cause. The pickup is in yards.
    # `also_quarters` lists the quarters a pickup on the line also borders, empty when
    # none does. `cause` and `cause_read` are NULL on an egg delivered, on the ground or
    # carried past the loss.
    "eggs": (
        *PULL_KEY,
        ("series", "INTEGER"),
        ("carrier_id", "INTEGER"),
        ("applied_ms", "BIGINT"),
        ("pickup_ms", "BIGINT"),
        ("pickup_x", "DOUBLE"),
        ("pickup_y", "DOUBLE"),
        ("quarter", "VARCHAR"),
        ("also_quarters", "VARCHAR[]"),
        ("end_ms", "BIGINT"),
        ("outcome", "VARCHAR"),
        ("cause", "VARCHAR"),
        ("cause_read", "VARCHAR"),
    ),
    # The carried eggs of `eggs` whose hatch was read past Stage One's end, by carrier and
    # application: the vipers are counted in Stage One, so the cross-check leaves these out.
    "eggs_hatched_after_stage_one": (
        *PULL_KEY,
        ("carrier_id", "INTEGER"),
        ("applied_ms", "BIGINT"),
    ),
    # Another guild's kill as the board named it (`lab/board.py`), with the facts of the
    # earliest draw naming it: its guild is an id, never a name. Rebuilt by every load from
    # the draws the raw store keeps; a pull of ours never has one.
    "reference_kills": (
        *PULL_KEY,
        ("encounter_id", "INTEGER"),
        ("difficulty", "INTEGER"),
        ("wcl_partition", "INTEGER"),
        ("bracket", "INTEGER"),
        ("guild_id", "BIGINT"),
        ("board_item_level", "DOUBLE"),
        ("duration_ms", "BIGINT"),
        ("deaths", "INTEGER"),
        ("kill_start_ms", "BIGINT"),
        ("first_drawn_at", "VARCHAR"),
    ),
    # Each guild's oldest kill on the stored board pages, by boss, difficulty, partition and
    # raid size, and each partition's name as the latest draw's zone gives it (design
    # `2026-12-21-lab-references-later-kills-design.md` section 5): a guild is an id, never a
    # name. Rebuilt whole from the draws by every load of another guild's report; no pull has
    # a row.
    "guild_first_kills": (
        ("encounter_id", "INTEGER"),
        ("difficulty", "INTEGER"),
        ("wcl_partition", "INTEGER"),
        ("size", "INTEGER"),
        ("guild_id", "BIGINT"),
        ("kill_start_ms", "BIGINT"),
    ),
    "partitions": (
        ("encounter_id", "INTEGER"),
        ("wcl_partition", "INTEGER"),
        ("name", "VARCHAR"),
    ),
}

BOARD_TABLES = ("guild_first_kills", "partitions")
"""The tables a load rebuilds whole from the stored draws, rather than pull by pull."""

PULL_TABLES = tuple(table for table in TABLES if table not in ("abilities", *BOARD_TABLES))

# Where a player stood, in hundredths of a yard: a cast places its caster on rows
# whose resourceActor is 1, a hit places its victim on rows whose resourceActor
# is 2 (`.claude/skills/wcl-api/SKILL.md`, "Positions, and what the resource
# flag adds").
# `falls.positions_of` reads the same rule in Python; `tests/lab/test_falls.py` holds
# the two equal.
POSITIONS_VIEW = """
CREATE OR REPLACE VIEW positions AS
SELECT report_code, fight_id, source_id AS actor_id, ts, x, y, 'cast' AS source
FROM casts
WHERE resource_actor = 1 AND x IS NOT NULL AND y IS NOT NULL
UNION ALL
SELECT report_code, fight_id, target_id AS actor_id, ts, x, y, 'hit' AS source
FROM damage_taken
WHERE resource_actor = 2 AND x IS NOT NULL AND y IS NOT NULL
"""
SCHEMA_VERSION = 8
"""Raised whenever a table changes shape. A database of another version is refused,
not migrated: the raw store keeps every response, so rebuilding it spends nothing, except
for a pull of ours provisioned before a request it now makes existed, such as version 8's
players' debuffs; `lab load` names such a pull incomplete, and the next `lab provision`
fetches that answer alone.
Version 1 is slice 1's, which recorded no version. Version 3 added each death's loss
reason and the wipe-call rule each pull was read under. Version 4 added each pull's phase
windows and how far it got. Version 5 added the report's actors, the hits we dealt, the
enemies' deaths and each add's life. Version 6 added the kills of other guilds a board
draw named. Version 7 added each guild's oldest kill on the board and each partition's
name. Version 8 added our players' debuffs, each egg of Stage One and which of them hatched
after it. A table that is accurate while empty raises no version: `connect()` adds it, so a
file of the same version may lack it until it is next opened."""


class StoreError(Exception):
    """The database refused to open or to load. Carries DuckDB's own message."""


class SchemaOutdated(StoreError):
    """The database was made under another schema version than this code reads."""


class LoadSummary(NamedTuple):
    loaded: tuple[int, ...]
    incomplete: tuple[tuple[int, str], ...]


# The log leaves an instance out when it is the first copy, and the core reads a
# missing one as 0 (`.claude/skills/wcl-api/SKILL.md`, "Event streams `ingest.py`
# reads"). Stored as 0, so that a join on (actor, instance) finds the first copy.
# Every other absent field stays NULL: absent is not zero.
def _cast_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "source_id": event.get("sourceID"),
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance") or 0,
        "ability_id": event.get("abilityGameID"),
        "hit_points": event.get("hitPoints"),
        "max_hit_points": event.get("maxHitPoints"),
        "resource_actor": event.get("resourceActor"),
        "x": event.get("x"),
        "y": event.get("y"),
    }


def _enemy_cast_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "source_id": event.get("sourceID"),
        "source_instance": event.get("sourceInstance") or 0,
        "target_id": event.get("targetID"),
        "ability_id": event.get("abilityGameID"),
    }


def _death_row(event: Row) -> Row:
    return {
        "target_id": event.get("targetID"),
        "killer_id": event.get("killerID"),
        "killer_instance": event.get("killerInstance") or 0,
        "killing_ability_id": event.get("killingAbilityGameID"),
    }


def _damage_row(event: Row) -> Row:
    return {
        "source_id": event.get("sourceID"),
        "source_instance": event.get("sourceInstance") or 0,
        "target_id": event.get("targetID"),
        "ability_id": event.get("abilityGameID"),
        "amount": event.get("amount"),
        "unmitigated_amount": event.get("unmitigatedAmount"),
        "absorbed": event.get("absorbed"),
        "mitigated": event.get("mitigated"),
        "overkill": event.get("overkill"),
        "hit_type": event.get("hitType"),
        "tick": event.get("tick"),
        "is_aoe": event.get("isAoE"),
        "buffs": event.get("buffs"),
        "resource_actor": event.get("resourceActor"),
        "hit_points": event.get("hitPoints"),
        "max_hit_points": event.get("maxHitPoints"),
        "x": event.get("x"),
        "y": event.get("y"),
    }


def _interrupt_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "source_id": event.get("sourceID"),
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance") or 0,
        "ability_id": event.get("abilityGameID"),
        "interrupted_ability_id": event.get("extraAbilityGameID"),
    }


def _resurrection_row(event: Row) -> Row:
    return {
        "source_id": event.get("sourceID"),
        "target_id": event.get("targetID"),
        "ability_id": event.get("abilityGameID"),
    }


def _healing_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "source_id": event.get("sourceID"),
        "target_id": event.get("targetID"),
        "ability_id": event.get("abilityGameID"),
        "amount": event.get("amount"),
        "soaked_ability_id": event.get("extraAbilityGameID"),
        "attacker_id": event.get("attackerID"),
    }


def _damage_done_row(event: Row) -> Row:
    return {
        "source_id": event.get("sourceID"),
        "source_instance": event.get("sourceInstance") or 0,
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance") or 0,
        "ability_id": event.get("abilityGameID"),
        "amount": event.get("amount"),
        "absorbed": event.get("absorbed"),
        "overkill": event.get("overkill"),
        "mitigated": event.get("mitigated"),
        "unmitigated_amount": event.get("unmitigatedAmount"),
        "hit_type": event.get("hitType"),
        "tick": event.get("tick"),
        "is_aoe": event.get("isAoE"),
        "support_id": event.get("supportID"),
        "subtracts": event.get("subtractsFromSupportedActor"),
    }


def _enemy_death_row(event: Row) -> Row:
    return {
        "source_id": event.get("sourceID"),
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance") or 0,
        "killer_id": event.get("killerID"),
        "killing_ability_id": event.get("killingAbilityGameID"),
        "ability_id": event.get("abilityGameID"),
    }


def _debuff_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "ability_id": event.get("abilityGameID"),
        "source_id": event.get("sourceID"),
        "source_instance": event.get("sourceInstance") or 0,
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance") or 0,
        "stack": event.get("stack"),
    }


def _actor_row(actor: Row) -> Row:
    return {
        "actor_id": actor.get("id"),
        "game_id": actor.get("gameID"),
        "name": actor.get("name"),
        "actor_type": actor.get("type"),
        "sub_type": actor.get("subType"),
        "pet_owner": actor.get("petOwner"),
    }


# Which query's events fill which table. Healing is asked for only around deaths,
# so a pull without deaths reads none and is still whole.
EVENT_STREAMS: tuple[tuple[str, str, Callable[[Row], Row]], ...] = (
    ("casts", CASTS_QUERY, _cast_row),
    ("enemy_casts", ENEMY_CASTS_QUERY, _enemy_cast_row),
    ("deaths", DEATHS_QUERY, _death_row),
    ("damage_taken", DAMAGE_TAKEN_POSITIONS_QUERY, _damage_row),
    ("interrupts", INTERRUPTS_QUERY, _interrupt_row),
    ("resurrections", RESURRECTS_QUERY, _resurrection_row),
    ("healing", HEALING_QUERY, _healing_row),
    ("damage_done", DAMAGE_DONE_QUERY, _damage_done_row),
    ("enemy_deaths", ENEMY_DEATHS_QUERY, _enemy_death_row),
    ("debuffs", PLAYER_DEBUFFS_QUERY, _debuff_row),
)


def _schema_version(con: Connection) -> int | None:
    """The version the database was made under, or None for a new database."""
    tables = {
        name
        for (name,) in con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'main' AND table_type = 'BASE TABLE'"
        ).fetchall()
    }
    if "lab_schema" in tables:
        row = con.execute("SELECT max(version) FROM lab_schema").fetchone()
        return None if row is None or row[0] is None else int(row[0])
    # Slice 1 made its tables and recorded no version.
    return 1 if "fights" in tables else None


def connect(path: Path) -> Connection:
    """Open the lab database, creating its tables and views where they are missing.

    A database made under another schema version is refused with how to rebuild
    it. It is never deleted here: the owner may keep tables of his own in it.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    try:
        found = _schema_version(con)
        if found is not None and found != SCHEMA_VERSION:
            raise SchemaOutdated(
                f"The lab database at {path} holds schema version {found}, and this wowperf "
                f"reads version {SCHEMA_VERSION}. Delete {path}, then run `wowperf lab load "
                "<report>` for each report of ours in the raw store, which rebuilds the "
                "database offline and fetches nothing. A pull of ours that it leaves out for want "
                "of an answer needs `wowperf lab provision <report>`, which fetches what is "
                "missing and spends quota, before any `lab references` for its boss. Then run "
                "`wowperf lab references <encounter> "
                "--difficulty <N>` for each boss and difficulty whose kills of other guilds you "
                "drew. It reads the kill board again and spends quota: each kill it chooses that "
                "is already on disk is loaded without fetching it, and each kill the board now "
                "offers nearer our item level is fetched. It is not deleted for you, because it "
                "may hold tables of your own."
            )
        for table, columns in TABLES.items():
            declared = ", ".join(f"{name} {kind}" for name, kind in columns)
            con.execute(f"CREATE TABLE IF NOT EXISTS {table} ({declared})")
        if found is None:
            con.execute("CREATE TABLE lab_schema (version INTEGER)")
            con.execute("INSERT INTO lab_schema VALUES (?)", [SCHEMA_VERSION])
        con.execute(POSITIONS_VIEW)
        for name, body in VIEWS.items():
            con.execute(f"CREATE OR REPLACE VIEW {name} AS {body}")
    except BaseException:
        # An open connection holds the file's lock: one left behind by a failed
        # setup would lock every other process out for as long as it lived.
        con.close()
        raise
    return con


def _insert(con: duckdb.DuckDBPyConnection, table: str, rows: list[Row]) -> None:
    """Bulk-insert through a newline-delimited JSON file read with the declared types."""
    if not rows:
        return
    columns = TABLES[table]
    names = ", ".join(name for name, _ in columns)
    struct = ", ".join(f"'{name}': '{kind}'" for name, kind in columns)
    with tempfile.TemporaryDirectory() as directory:
        staging = Path(directory) / f"{table}.ndjson"
        with staging.open("w", encoding="utf-8") as stream:
            # Every column read by name, so that a mapper which forgets one fails
            # here rather than storing NULL for it.
            for row in rows:
                stream.write(json.dumps({name: row[name] for name, _ in columns}) + "\n")
        source = staging.as_posix().replace("'", "''")
        # Named on both sides, so that a table made in another column order, as
        # one made under an earlier schema may be, still receives each value in
        # its own column rather than by position.
        con.execute(
            f"INSERT INTO {table} ({names}) SELECT {names} FROM read_json('{source}', "
            f"format = 'newline_delimited', columns = {{{struct}}})"
        )


def _reference_row(facts: KillFacts) -> Row:
    return {
        "report_code": facts.report_code,
        "fight_id": facts.fight_id,
        "encounter_id": facts.encounter_id,
        "difficulty": facts.difficulty,
        "wcl_partition": facts.partition,
        "bracket": facts.bracket,
        "guild_id": facts.guild_id,
        "board_item_level": facts.item_level,
        "duration_ms": facts.duration_ms,
        "deaths": facts.deaths,
        "kill_start_ms": facts.kill_start_ms,
        "first_drawn_at": facts.first_drawn_at,
    }


def _pull_rows(
    side: Side,
    source: ReplaySource,
    report: dict[str, Any],
    report_code: str,
    fight_id: int,
    catalogue: Catalogue,
    named: dict[tuple[str, int], KillFacts],
) -> dict[str, list[Row]]:
    pull = fetch_pull(source, report_code, fight_id, PROFILES[side], eggs=catalogue.eggs)
    loaded = pull.loaded
    encounter = loaded.encounter
    key: Row = {"report_code": report_code, "fight_id": fight_id}
    rule = catalogue.wipe_calls.rule_for(encounter.encounter_id)
    actors = (report.get("masterData") or {}).get("actors") or []
    servers = {int(actor["id"]): actor.get("server") for actor in actors}

    rows: dict[str, list[Row]] = {
        "fights": [
            {
                **key,
                "side": side,
                "encounter_id": encounter.encounter_id,
                "boss_name": encounter.boss_name,
                "difficulty": encounter.difficulty,
                "size": encounter.size,
                "kill": encounter.kill,
                "fight_percentage": encounter.fight_percentage,
                "boss_percentage": encounter.boss_percentage,
                "last_phase": encounter.last_phase,
                "start_ms": encounter.start_ms,
                "end_ms": encounter.end_ms,
                "report_start_ms": report.get("startTime"),
                # Kept only when the report's own rankings row gave it. On a wipe
                # the core falls back to data/season.toml, whose value the lab
                # design records as stale (section 6.4), and a known-wrong value
                # would read as a measured one.
                "wcl_partition": (
                    encounter.partition if loaded.partition_source == "report rankings" else None
                ),
                "partition_source": loaded.partition_source,
                "wipe_call_suicide": None if rule is None else rule.suicide.value,
                "wipe_call_lead_ms": None if rule is None else rule.lead_ms,
            }
        ],
        "players": [
            {
                **key,
                "actor_id": player.actor_id,
                "name": player.name,
                "server": servers.get(player.actor_id),
                "class_name": player.class_name,
                # The core reads a spec or item level the log does not give as ""
                # and 0; stored, those would read as values.
                "spec": player.spec or None,
                "item_level": player.item_level or None,
                # Read off the spec: an unknown spec has no role, not "damage".
                "role": (
                    catalogue.roles.role_of(player.class_name, player.spec)
                    if player.spec
                    else None
                ),
            }
            for player in encounter.players
        ],
    }

    for table, query, row_of in EVENT_STREAMS:
        rows[table] = [
            {**key, "seq": seq, "ts": event.get("timestamp"), **row_of(event)}
            for seq, event in enumerate(pull.events[query])
        ]

    rows["auras"] = [
        {
            **key,
            "actor_id": actor_id,
            "ability_id": aura.ability_id,
            "name": aura.name,
            "start_ms": band.start_ms,
            "end_ms": band.end_ms,
        }
        for actor_id, aura_table in pull.auras.items()
        for aura in build_player_auras(aura_table, actor_id).on_self
        for band in aura.bands
    ]
    rows["actors"] = [{**key, **_actor_row(actor)} for actor in pull.actors]
    facts = named.get((report_code, fight_id))
    rows["reference_kills"] = [] if facts is None else [_reference_row(facts)]
    rows.update(judge_pull(pull, catalogue, key))
    return rows


def _replace_board(
    con: duckdb.DuckDBPyConnection, pages: list[RawEntry], zones: list[RawEntry]
) -> None:
    """Rebuild `guild_first_kills` and `partitions` whole from every draw kept, so that a
    draw read since the last load is counted and none is counted twice."""
    for table in BOARD_TABLES:
        con.execute(f"DELETE FROM {table}")
    _insert(
        con,
        "guild_first_kills",
        [
            {"encounter_id": kill.encounter_id, "difficulty": kill.difficulty,
             "wcl_partition": kill.partition, "size": kill.size, "guild_id": kill.guild_id,
             "kill_start_ms": kill.kill_start_ms}
            for kill in first_kills(pages)
        ],
    )
    _insert(
        con,
        "partitions",
        [
            {"encounter_id": encounter_id, "wcl_partition": partition, "name": name}
            for (encounter_id, partition), name in partition_names(zones).items()
        ],
    )


def load_report(
    con: duckdb.DuckDBPyConnection, store: RawStore, side: Side, report_code: str
) -> LoadSummary:
    """Replace one report's rows with what its raw store holds, in one transaction.

    A pull whose streams are not all on disk is left out and named, rather than
    loaded in part: a missing stream would read as a quiet pull. Each pull is
    replayed through `fetch_pull`, the provisioner's own definition of a whole
    pull, so a request with no answer on disk under its exact query text and
    variables, whether a page, a window or one player's aura table, is a
    missing stream.

    Each pull loaded is also judged (`judge.py`): the class data those judgements
    read is loaded once for the report. Another guild's pull is also given the facts of
    the earliest board draw naming it, read once for the report from every draw kept, and
    each guild's oldest board kill and each partition's name are rebuilt from those draws.
    """
    source = ReplaySource(store, side)
    try:
        report = read_report(source, report_code)
    except NotInRawStore as error:
        raise NotInRawStore(
            f"Report {report_code} is not in the raw store at {store.root}; fetch it with "
            f"`wowperf lab provision {report_code}` first"
        ) from error
    names, icons = read_ability_dictionary(source, report_code)
    icon_of = dict(icons)
    catalogue = load_catalogue()
    pages = store.board_pages() if side == "others" else []
    named = kill_facts(pages)

    loaded: list[int] = []
    incomplete: list[tuple[int, str]] = []
    con.execute("BEGIN TRANSACTION")
    try:
        if side == "others":
            _replace_board(con, pages, store.board_zones())
        con.execute("DELETE FROM abilities WHERE report_code = ?", [report_code])
        _insert(
            con,
            "abilities",
            [
                {"report_code": report_code, "ability_id": ability_id, "name": name,
                 "icon": icon_of.get(ability_id)}
                for ability_id, name in names.items()
            ],
        )
        for fight_id in store.fight_ids(side, report_code):
            for table in PULL_TABLES:
                con.execute(
                    f"DELETE FROM {table} WHERE report_code = ? AND fight_id = ?",
                    [report_code, fight_id],
                )
            try:
                rows = _pull_rows(
                    side, source, report, report_code, fight_id, catalogue, named
                )
            except (NotInRawStore, IngestError) as error:
                incomplete.append((fight_id, str(error)))
                continue
            for table, table_rows in rows.items():
                _insert(con, table, table_rows)
            loaded.append(fight_id)
        con.execute("COMMIT")
    except BaseException:
        con.execute("ROLLBACK")
        raise
    return LoadSummary(tuple(loaded), tuple(incomplete))


def load_into(database: Path, store: RawStore, side: Side, report_code: str) -> LoadSummary:
    """Open the database only for the length of one load, as design section 7.5 needs."""
    try:
        con = connect(database)
    except duckdb.Error as error:
        raise StoreError(
            f"The lab database at {database} could not be opened: {error}"
        ) from error
    try:
        return load_report(con, store, side, report_code)
    except duckdb.Error as error:
        raise StoreError(
            f"Loading report {report_code} into {database} failed: {error}"
        ) from error
    finally:
        con.close()

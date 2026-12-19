# ABOUTME: The raid lab's DuckDB schema, and the loader that fills it from the raw store.
# ABOUTME: Rows keep what ingestion drops, positions and raw health among them, and judge nothing.

import json
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

import duckdb

from wowperf.adapters.wcl.ingest import IngestError, build_player_auras
from wowperf.adapters.wcl.repository import (
    assemble_encounter,
    read_ability_dictionary,
    read_report,
)
from wowperf.lab.raw_store import NotInRawStore, RawStore, ReplaySource, Side

Column = tuple[str, str]
Row = dict[str, Any]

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
    ),
    "players": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("name", "VARCHAR"),
        ("server", "VARCHAR"),
        ("class_name", "VARCHAR"),
        ("spec", "VARCHAR"),
        ("item_level", "INTEGER"),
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
}

PULL_TABLES = tuple(table for table in TABLES if table != "abilities")

# Where a player stood, in hundredths of a yard: a cast places its caster on rows
# whose resourceActor is 1, a hit places its victim on rows whose resourceActor
# is 2 (`.claude/skills/wcl-api/SKILL.md`, "Positions, and what the resource
# flag adds").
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


class StoreError(Exception):
    """The database refused to open or to load. Carries DuckDB's own message."""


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


# Which stored stream fills which table. Healing is fetched only for a pull with
# deaths, so a pull without its file is still whole.
EVENT_STREAMS: tuple[tuple[str, str, Callable[[Row], Row]], ...] = (
    ("casts", "Casts", _cast_row),
    ("enemy_casts", "EnemyCasts", _enemy_cast_row),
    ("deaths", "Deaths", _death_row),
    ("damage_taken", "DamageTakenPositions", _damage_row),
    ("interrupts", "Interrupts", _interrupt_row),
    ("resurrections", "Resurrects", _resurrection_row),
    ("healing", "Healing", _healing_row),
)
OPTIONAL_STREAMS = frozenset({"Healing"})


def connect(path: Path) -> duckdb.DuckDBPyConnection:
    """Open the lab database, creating its tables and views where they are missing."""
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    try:
        for table, columns in TABLES.items():
            declared = ", ".join(f"{name} {kind}" for name, kind in columns)
            con.execute(f"CREATE TABLE IF NOT EXISTS {table} ({declared})")
        con.execute(POSITIONS_VIEW)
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


def _stream_events(
    store: RawStore, side: Side, report_code: str, fight_id: int, operation: str
) -> list[Row]:
    entries = store.entries(side, report_code, fight_id, operation)
    if entries is None:
        if operation in OPTIONAL_STREAMS:
            return []
        raise NotInRawStore(f"Fight {fight_id} has no {operation} stream in the raw store")
    return [
        event
        for entry in entries
        for event in entry.payload["reportData"]["report"]["events"]["data"]
    ]


def _pull_rows(
    store: RawStore,
    side: Side,
    source: ReplaySource,
    report: dict[str, Any],
    report_code: str,
    fight_id: int,
) -> dict[str, list[Row]]:
    loaded = assemble_encounter(source, report_code, fight_id)
    encounter = loaded.encounter
    key: Row = {"report_code": report_code, "fight_id": fight_id}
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
            }
        ],
        "players": [
            {
                **key,
                "actor_id": player.actor_id,
                "name": player.name,
                "server": servers.get(player.actor_id),
                "class_name": player.class_name,
                "spec": player.spec,
                "item_level": player.item_level,
            }
            for player in encounter.players
        ],
    }

    for table, operation, row_of in EVENT_STREAMS:
        events = _stream_events(store, side, report_code, fight_id, operation)
        rows[table] = [
            {**key, "seq": seq, "ts": event.get("timestamp"), **row_of(event)}
            for seq, event in enumerate(events)
        ]

    tables = store.entries(side, report_code, fight_id, "AuraTable")
    if tables is None and encounter.players:
        raise NotInRawStore(f"Fight {fight_id} has no AuraTable stream in the raw store")
    rows["auras"] = [
        {
            **key,
            "actor_id": int(entry.variables["actorId"]),
            "ability_id": aura.ability_id,
            "name": aura.name,
            "start_ms": band.start_ms,
            "end_ms": band.end_ms,
        }
        for entry in tables or []
        for aura in build_player_auras(entry.payload, int(entry.variables["actorId"])).on_self
        for band in aura.bands
    ]
    return rows


def load_report(
    con: duckdb.DuckDBPyConnection, store: RawStore, side: Side, report_code: str
) -> LoadSummary:
    """Replace one report's rows with what its raw store holds, in one transaction.

    A pull whose streams are not all on disk is left out and named, rather than
    loaded in part: a missing stream would read as a quiet pull.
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

    loaded: list[int] = []
    incomplete: list[tuple[int, str]] = []
    con.execute("BEGIN TRANSACTION")
    try:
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
                rows = _pull_rows(store, side, source, report, report_code, fight_id)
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

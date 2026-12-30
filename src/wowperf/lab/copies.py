# ABOUTME: Two copies of one report, the local base's and the bucket's: what was read in each.
# ABOUTME: Says which has more, and reads the two copies of another guild's report as one.

from collections.abc import Collection, Iterable, Mapping
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.lab import bands, mechanics
from wowperf.lab.mirror import rows_in_files
from wowperf.lab.share import Shared
from wowperf.lab.store import declared_tables
from wowperf.storage.database import Column, Connection
from wowperf.storage.opening import StoreError

READ = {
    "fights": ("''", "1"),
    "mechanic_pulls": ("mechanic", "version"),
    "upkeep_pulls": ("''", "version"),
    "enemy_buff_pulls": ("''", "version"),
    "cheat_death_pulls": ("''", "1"),
    "detail_pulls": ("''", "1"),
    "enemy_cast_positions": ("''", "1"),
    "enemy_positions": ("''", "1"),
}
"""The tables whose rows say what was read of a pull, each with what tells its parts apart and
with the version that read them: a later version has more."""

SILENT = frozenset({
    "players", "abilities", "casts", "enemy_casts", "deaths", "damage_taken", "interrupts",
    "resurrections", "healing", "auras", "findings", "death_kinds", "death_defensives",
    "death_healers", "death_healer_cooldowns", "phase_windows", "pull_reach", "actors",
    "damage_done", "enemy_deaths", "add_lives", "reference_kills", "enemy_debuff_bands",
    "buff_bands", "enemy_buff_bands", "cheat_deaths", "player_talents", "player_stats",
})
"""The tables that say nothing of it: come with every pull, or told by a table of `READ`. A rule
that is corrected may well leave a pull fewer rows, so their number is never a sign."""

Parts = Mapping[int, Mapping[tuple[str, str], int]]
"""For each pull by its fight id, each part that was read of it, with the version that read it."""


class Copy(NamedTuple):
    """One copy of a report: for each table, a query that gives its rows, and the mechanics whose
    tables it can give."""

    rows: Mapping[str, str]
    mechanics: Collection[str]


def column_names(columns: Iterable[Column]) -> str:
    return ", ".join(name for name, _ in columns)


def held_copy(
    report_code: str, tables: Mapping[str, tuple[Column, ...]], sent: Collection[str],
    without: Collection[int] = (),
) -> Copy:
    """The local base's copy of a report, `without` the pulls named, over `tables`, those an
    export sends, `sent` being the mechanics among them."""
    # The report's code is a literal: a copy's queries are put inside other queries, and those
    # carry no parameters.
    code = "'" + report_code.replace("'", "''") + "'"
    left_out = ", ".join(str(fight_id) for fight_id in sorted(without))
    return Copy({
        table: f"SELECT {column_names(columns)} FROM {table} WHERE report_code = {code}" + (
            f" AND fight_id NOT IN ({left_out})" if left_out and table != "abilities" else ""
        )
        for table, columns in tables.items()
    }, sent)


def fetched_copy(root: Path, report: Shared, tables: Collection[str]) -> Copy:
    """The bucket's copy of a report, over those of its files that were fetched under `root`. A
    mechanic's tables another version of it wrote are left out: their columns may differ."""
    readable = {
        each.name for each in mechanics.MECHANICS
        if report.mechanics.get(each.name, each.version) == each.version
    }
    unread = {
        table for each in mechanics.MECHANICS if each.name not in readable
        for table in each.tables
    }
    declared = declared_tables()
    return Copy({
        table: rows_in_files(
            declared[table], [(root / report.folder / f"{table}.parquet").as_posix()]
        )
        for table in tables if table in report.tables and table in declared and table not in unread
    }, readable)


def read_parts(con: Connection, copy: Copy, *, every: bool = False) -> Parts:
    """What was read of each pull of a copy. What it says of a mechanic whose tables it cannot
    give is not counted, unless `every`: that is asked of a copy that is to be replaced whole, so
    that a part another version read still counts against the copy replacing it."""
    found: dict[int, dict[tuple[str, str], int]] = {}
    for table, (part, version) in READ.items():
        if table not in copy.rows:
            continue
        try:
            rows = con.execute(
                f"SELECT DISTINCT fight_id, {part}, {version} FROM ({copy.rows[table]})"
            ).fetchall()
        except (duckdb.Error, UnicodeDecodeError) as error:
            # Its own words name the file, and so the report.
            raise StoreError(
                "A copy of a report could not be read: the bucket holds a damaged file, or the "
                "base does"
            ) from error
        for fight_id, name, read_by in rows:
            if table != "mechanic_pulls" or every or name in copy.mechanics:
                found.setdefault(fight_id, {})[(table, name)] = read_by
    return found


def _pull_has_all(
    one: Mapping[tuple[str, str], int], other: Mapping[tuple[str, str], int]
) -> bool:
    return all(one.get(part, 0) >= version for part, version in other.items())


def has_all(one: Parts, other: Parts) -> bool:
    """Whether a copy has every part the other has, read by the same version or a later one."""
    return all(_pull_has_all(one.get(fight_id, {}), parts) for fight_id, parts in other.items())


def lacked(one: Parts, other: Parts) -> dict[int, frozenset[str]]:
    """The tables of `READ` that say of each pull what a copy lacks and the other has, or what an
    earlier version read in it, the pulls it lacks nothing of left out."""
    found = {}
    for fight_id, parts in other.items():
        held = one.get(fight_id, {})
        if tables := frozenset(
            table for (table, part), version in parts.items()
            if held.get((table, part), 0) < version
        ):
            found[fight_id] = tables
    return found


def _version_read_here(table: str, part: str) -> int:
    """The version this code reads a part at, 0 for a mechanic it does not know."""
    if table == "mechanic_pulls":
        return next((each.version for each in mechanics.MECHANICS if each.name == part), 0)
    of_bands = {
        "upkeep_pulls": bands.UPKEEP_VERSION, "enemy_buff_pulls": bands.ENEMY_BUFF_VERSION,
    }
    return of_bands.get(table, 1)


def read_later(parts: Parts) -> bool:
    """Whether a later wowperf read a part of a copy: at a later version than this code does, or
    a mechanic it does not know. Asked of parts counted with `every`."""
    return any(
        version > _version_read_here(table, part)
        for read in parts.values() for (table, part), version in read.items()
    )


def joined(here: Copy, there: Copy, parts_here: Parts, parts_there: Parts) -> Copy:
    """The two copies of another guild's report as one: every pull of either, whole from the copy
    that has more of it, from here where both have the same, and from the bucket where each has
    something the other lacks. A kill either side drew is a reference, by its earliest draw."""
    from_there = [
        fight_id for fight_id, parts in parts_there.items()
        if fight_id not in parts_here or not _pull_has_all(parts_here[fight_id], parts)
    ]
    chosen = ", ".join(str(fight_id) for fight_id in sorted(from_there)) or "NULL"
    rows = {}
    for table, columns in declared_tables().items():
        names = column_names(columns)
        ours, theirs = here.rows.get(table), there.rows.get(table)
        if table == "abilities" and ours and theirs:
            rows[table] = (
                f"{ours} UNION ALL SELECT {names} FROM ({theirs}) AS added WHERE NOT EXISTS "
                f"(SELECT 1 FROM ({ours}) AS held WHERE held.ability_id = added.ability_id)"
            )
        elif table == "reference_kills" and ours and theirs:
            rows[table] = (
                f"SELECT {names} FROM (SELECT *, 0 AS side FROM ({ours}) UNION ALL "
                f"SELECT *, 1 FROM ({theirs})) QUALIFY row_number() OVER "
                "(PARTITION BY fight_id ORDER BY first_drawn_at, side) = 1"
            )
        elif table in ("abilities", "reference_kills"):
            if only := ours or theirs:
                rows[table] = only
        else:
            kept = [f"SELECT {names} FROM ({ours}) WHERE fight_id NOT IN ({chosen})"] if (
                ours and from_there
            ) else [ours] if ours else []
            if theirs and from_there:
                kept.append(f"SELECT {names} FROM ({theirs}) WHERE fight_id IN ({chosen})")
            if kept:
                rows[table] = " UNION ALL ".join(kept)
    return Copy(rows, set(here.mechanics) | set(there.mechanics))

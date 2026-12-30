# ABOUTME: What a page of the lab is read from: the local base, the shared one, or the two as one.
# ABOUTME: Says how much of a page a base holds; which is opened is the command's to decide.

from collections.abc import Callable, Collection, Mapping
from enum import IntEnum
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.lab import mechanics
from wowperf.lab.database import Connection, holds
from wowperf.lab.level import kills_near, read_choice, starting_point
from wowperf.lab.mirror import rows_in_files, table_files, views_over
from wowperf.lab.night import bosses_in
from wowperf.lab.plan_rows import read_difficulties
from wowperf.lab.player_rows import choose_player
from wowperf.lab.share import Manifest
from wowperf.lab.store import (
    BOARD_TABLES,
    OFFLINE,
    TABLES,
    StoreError,
    attach_base,
    declared_tables,
    open_question,
)

LOCAL = "held"
"""The name the local base is attached under, beside the mirror's files."""


class Coverage(IntEnum):
    """How much of what a page is read from a base holds: nothing it can be drawn from, our side
    of it without enough kills to set beside, or all of it."""

    NOTHING = 0
    OURS_ALONE = 1
    ENOUGH = 2


Asks = Callable[[Connection], Coverage]
"""What one page asks of a base."""


def asks_night(report_code: str, boss: int | None, *, kills: bool = True) -> Asks:
    """A page of one of our nights at a boss. Without `kills`, one that sets nothing beside it."""

    def held(con: Connection) -> Coverage:
        fits = [
            each.encounter_id for each in bosses_in(con, report_code)
            if boss in (None, each.encounter_id)
        ]
        if not fits:
            return Coverage.NOTHING
        # Several bosses and none named: the page refuses it, and lists them from here.
        if not kills or len(fits) > 1:
            return Coverage.ENOUGH
        difficulty = read_difficulties(con, fits[0])[report_code]
        near = kills_near(con, report_code, fits[0], difficulty)
        return Coverage.ENOUGH if near else Coverage.OURS_ALONE

    return held


def asks_player(name: str, boss: int | None, report_code: str | None) -> Asks:
    """The page of one of our raiders, on the night named or on their latest."""

    def held(con: Connection) -> Coverage:
        try:
            choice = choose_player(con, name, boss, report_code)
        except ValueError:
            return Coverage.NOTHING
        near = kills_near(con, choice.report_code, choice.encounter_id, choice.difficulty)
        return Coverage.ENOUGH if near else Coverage.OURS_ALONE

    return held


def asks_boss(encounter_id: int, difficulty: int | None, item_level: float | None) -> Asks:
    """The page of a boss across our nights, or of the kills alone where we never pulled it."""

    def held(con: Connection) -> Coverage:
        pulled = con.execute(
            "SELECT count(*) FROM fights WHERE side = 'ours' AND encounter_id = ? "
            "AND difficulty = coalesce(?, difficulty)",
            [encounter_id, difficulty],
        ).fetchone()
        ours = Coverage.OURS_ALONE if pulled is not None and pulled[0] else Coverage.NOTHING
        # An item level is for a boss we have not pulled: the page refuses it, from here.
        if ours is Coverage.OURS_ALONE and item_level is not None:
            return Coverage.ENOUGH
        try:
            point = starting_point(con, encounter_id, difficulty, item_level)
        except ValueError:
            return ours
        return Coverage.ENOUGH if read_choice(con, point).drawn else ours

    return held


def look(database: Path, asks: Asks) -> Coverage:
    """What the local base holds of a page; nothing where there is no base."""
    if not database.is_file():
        return Coverage.NOTHING
    con = open_question(database)
    try:
        return asks(con)
    except duckdb.Error as error:
        raise StoreError(f"Reading {database} failed: {error}") from error
    finally:
        con.close()


class _Local(NamedTuple):
    """The local base as it is about to be read beside the mirror: the pulls of each of its
    reports, whether the report is ours, and the tables that hold the columns declared."""

    reports: Mapping[str, tuple[bool, int]]
    tables: frozenset[str]


def _read_local(con: Connection) -> _Local:
    """What the local base attached to `con` as `LOCAL` holds, read through `con`. It is the
    current database while it is read, and `con` is put back on its own database whatever
    happens; nothing is opened or closed here."""
    home = con.execute("SELECT current_database()").fetchall()[0][0]
    con.execute(f"USE {LOCAL}")
    try:
        reports = {
            str(code): (bool(ours), int(pulls)) for code, ours, pulls in con.execute(
                "SELECT report_code, bool_or(side = 'ours'), count(*) FROM fights "
                "GROUP BY report_code"
            ).fetchall()
        }
        tables = [table for table, columns in TABLES.items() if holds(con, {table: columns})]
        for mechanic in mechanics.MECHANICS:
            # Those another version of the mechanic made are left out, as the mirror's are.
            if holds(con, mechanic.tables):
                tables += mechanic.tables
        return _Local(reports, frozenset(tables))
    finally:
        con.execute(f"USE {home}")


def from_local(
    local: Mapping[str, tuple[bool, int]], manifest: Manifest
) -> frozenset[str]:
    """The reports read from the local base: those it alone holds, and of those held on both
    sides, each that is ours where the other's is not, or else that has as many pulls or more."""
    shared = {
        report.report_code: (report.side == "ours", report.pulls) for report in manifest.reports
    }
    return frozenset(
        code for code, held in local.items() if code not in shared or held >= shared[code]
    )


def _board_view(table: str, both: str) -> str:
    """A kill board's table over the rows of the two, `priority` 0 for the shared one's: each
    guild's oldest kill, and one name for each partition."""
    if table == "guild_first_kills":
        return (
            "SELECT encounter_id, difficulty, wcl_partition, size, guild_id, "
            f"min(kill_start_ms) AS kill_start_ms FROM ({both}) GROUP BY ALL"
        )
    return (
        "SELECT encounter_id, wcl_partition, arg_min(name, priority) AS name "
        f"FROM ({both}) GROUP BY ALL"
    )


def _table_over_both(
    table: str, root: Path, manifest: Manifest, codes: Collection[str], in_local: bool
) -> str:
    """The rows of a table, `manifest` naming the reports the mirror is read for and `codes` those
    the local base is."""
    columns = declared_tables()[table]
    shared = rows_in_files(columns, table_files(root, manifest, table))
    if not in_local:
        return shared
    names = ", ".join(name for name, _ in columns)
    if table in BOARD_TABLES:
        return _board_view(
            table,
            f"SELECT *, 0 AS priority FROM ({shared}) "
            f"UNION ALL SELECT {names}, 1 FROM {LOCAL}.main.{table}",
        )
    kept = ", ".join("'" + code.replace("'", "''") + "'" for code in sorted(codes))
    return (
        f"{shared} UNION ALL SELECT {names} FROM {LOCAL}.main.{table} "
        f"WHERE report_code IN ({kept})"
    ) if kept else shared


def open_both(root: Path, manifest: Manifest, database: Path) -> Connection:
    """The local base and the mirror at `root` read as one, in memory: every table of the lab, each
    report whole from one of the two, and this code's views over them. Neither is changed. The
    local base is attached before anything is read from it and held until the connection closes,
    so the decision and the views are made on the same base."""
    con = duckdb.connect(config=OFFLINE)
    try:
        attach_base(con, database, LOCAL)
        local = _read_local(con)
        codes = from_local(local.reports, manifest)
        rest = manifest.model_copy(update={
            "reports": tuple(each for each in manifest.reports if each.report_code not in codes)
        })
        views_over(con, root, {
            table: _table_over_both(table, root, rest, codes, table in local.tables)
            for table in declared_tables()
        })
    except BaseException:
        con.close()
        raise
    return con

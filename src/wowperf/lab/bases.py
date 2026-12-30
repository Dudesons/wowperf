# ABOUTME: What a page of the lab is read from: the local base, the shared one, or the two as one.
# ABOUTME: Says how much of a page a base holds; which is opened is the command's to decide.

from collections.abc import Callable, Collection, Mapping
from enum import IntEnum
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.lab import mechanics
from wowperf.lab.level import kills_near, read_choice, starting_point
from wowperf.lab.mirror import pulls_in_files, rows_in_files, table_files, views_over
from wowperf.lab.night import bosses_in
from wowperf.lab.plan_rows import read_difficulties
from wowperf.lab.player_rows import choose_player
from wowperf.lab.share import Manifest
from wowperf.lab.store import BOARD_TABLES, TABLES, attach_base, declared_tables, open_question
from wowperf.storage.database import Connection, holds
from wowperf.storage.opening import OFFLINE, StoreError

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


Pulls = frozenset[tuple[str, int]]
"""Pulls by report and fight id."""


class _Local(NamedTuple):
    """The local base as it is about to be read beside the mirror: whether each of its reports is
    ours and how many pulls it has, those pulls, the kills drawn as references, and the tables
    that hold the columns declared."""

    reports: Mapping[str, tuple[bool, int]]
    pulls: Pulls
    references: Pulls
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
        pulls, references = (
            frozenset(con.execute(f"SELECT report_code, fight_id FROM {table}").fetchall())
            for table in ("fights", "reference_kills")
        )
        tables = [table for table, columns in TABLES.items() if holds(con, {table: columns})]
        for mechanic in mechanics.MECHANICS:
            # Those another version of the mechanic made are left out, as the mirror's are.
            if holds(con, mechanic.tables):
                tables += mechanic.tables
        return _Local(reports, pulls, references, frozenset(tables))
    finally:
        con.execute(f"USE {home}")


def from_local(
    local: Mapping[str, tuple[bool, int]], manifest: Manifest
) -> frozenset[str]:
    """The reports whose every pull in the local base is read: those it alone holds, those that
    are another guild's on both sides, which the shared base may add to (`_read_added`), and of
    those that are ours on either, each that is ours where the other's is not, or else that has as
    many pulls or more. Any other report of the manifest is read whole from the shared base."""
    shared = {
        report.report_code: (report.side == "ours", report.pulls) for report in manifest.reports
    }
    return frozenset(
        code for code, held in local.items()
        if code not in shared or held >= shared[code] or not (held[0] or shared[code][0])
    )


class _Added(NamedTuple):
    """What the shared base adds to the other guilds' reports the local base holds too:
    `manifest` names those reports, `pulls` the pulls the local base lacks, and `references` the
    kills drawn as references there and not here, wherever their other rows are read."""

    manifest: Manifest
    pulls: Pulls
    references: Pulls


def _read_added(
    con: Connection, root: Path, manifest: Manifest, codes: Collection[str], local: _Local
) -> _Added:
    """What the mirror at `root` adds to the reports `codes` names, those `from_local` keeps: one of
    them that is not ours here is not ours there either. The files of those held on both sides are
    read once, here, so that no view has to open those of a report with nothing to add."""
    beside = manifest.model_copy(update={"board": None, "reports": tuple(
        each for each in manifest.reports
        if each.report_code in codes and not local.reports[each.report_code][0]
    )})
    return _Added(
        beside,
        pulls_in_files(con, root, beside, "fights") - local.pulls,
        pulls_in_files(con, root, beside, "reference_kills") - local.references,
    )


def board_view(table: str, both: str) -> str:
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


def _added_rows(table: str, root: Path, added: _Added) -> str | None:
    """The rows of a table that the shared base adds to reports held on both sides, None where it
    adds none: those of the pulls added, and of `abilities`, which names no pull, those the local
    base has no name for."""
    pulls = added.references if table == "reference_kills" else added.pulls
    adding = {code for code, _ in pulls}
    files = table_files(root, added.manifest.model_copy(update={
        "reports": tuple(each for each in added.manifest.reports if each.report_code in adding)
    }), table)
    if not files:
        return None
    rows = f"SELECT * FROM ({rows_in_files(declared_tables()[table], files)}) AS added"
    if table != "abilities":
        kept = ", ".join(f"({_quoted(code)}, {fight_id})" for code, fight_id in sorted(pulls))
        return f"{rows} WHERE (report_code, fight_id) IN ({kept})"
    return (
        f"{rows} WHERE NOT EXISTS (SELECT 1 FROM {LOCAL}.main.abilities AS here "
        "WHERE here.report_code = added.report_code AND here.ability_id = added.ability_id)"
    )


def _quoted(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def _table_over_both(
    table: str, root: Path, manifest: Manifest, codes: Collection[str], added: _Added,
    in_local: bool,
) -> str:
    """The rows of a table, `manifest` naming the reports read whole from the mirror, `codes`
    those the local base is read for, and `added` what the mirror adds to these."""
    columns = declared_tables()[table]
    shared = rows_in_files(columns, table_files(root, manifest, table))
    if more := _added_rows(table, root, added):
        shared = f"{shared} UNION ALL {more}"
    if not in_local:
        return shared
    names = ", ".join(name for name, _ in columns)
    if table in BOARD_TABLES:
        return board_view(
            table,
            f"SELECT *, 0 AS priority FROM ({shared}) "
            f"UNION ALL SELECT {names}, 1 FROM {LOCAL}.main.{table}",
        )
    kept = ", ".join(_quoted(code) for code in sorted(codes))
    return (
        f"{shared} UNION ALL SELECT {names} FROM {LOCAL}.main.{table} "
        f"WHERE report_code IN ({kept})"
    ) if kept else shared


def open_both(root: Path, manifest: Manifest, database: Path) -> Connection:
    """The local base and the mirror at `root` read as one, in memory: every table of the lab, and
    this code's views over them. A report that is ours on either side comes whole from one of the
    two; one that is another guild's on both has every pull of either, the local base's first.
    Neither is changed. The local base is attached before anything is read from it and held until
    the connection closes, so the decision and the views are made on the same base."""
    con = duckdb.connect(config=OFFLINE)
    try:
        attach_base(con, database, LOCAL)
        local = _read_local(con)
        codes = from_local(local.reports, manifest)
        added = _read_added(con, root, manifest, codes, local)
        rest = manifest.model_copy(update={
            "reports": tuple(each for each in manifest.reports if each.report_code not in codes)
        })
        views_over(con, root, {
            table: _table_over_both(table, root, rest, codes, added, table in local.tables)
            for table in declared_tables()
        })
    except BaseException:
        con.close()
        raise
    return con

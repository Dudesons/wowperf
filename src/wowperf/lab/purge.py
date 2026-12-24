# ABOUTME: Removes what the lab holds of other guilds: raw reports, board draws and their rows.
# ABOUTME: By boss or whole, never ours; it is counted first, and the database gives its space back.

from collections import Counter
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.adapters.wcl.queries import FIGHTS_QUERY, operation_name
from wowperf.lab.raw_store import DamagedRawFile, RawStore
from wowperf.lab.store import (
    BOARD_TABLES,
    SchemaOutdated,
    StoreError,
    connect,
    load_into,
    pull_tables,
)

Pull = tuple[str, int]
"""One pull, by its report's code and its fight id."""


class Boss(NamedTuple):
    encounter_id: int
    name: str


class Held(NamedTuple):
    """What the lab holds of other guilds at one boss: their kills, on disk or in the database,
    the draws of its kill boards, and the raw files a purge of this boss alone removes, in
    bytes. `boss` is None where only a draw is held, which names no boss."""

    encounter_id: int
    boss: str | None
    kills: int
    draws: int
    size: int


class Holdings(NamedTuple):
    """Everything the lab holds of other guilds. `unplaced` counts the kills no file says the
    boss of, a report left without a pull being one. `size` is every file under `others/`, in
    bytes, those that belong to no kill and no draw included."""

    bosses: tuple[Held, ...]
    unplaced: int
    size: int


def _listed(store: RawStore, report_code: str) -> dict[int, Boss]:
    """The boss of each fight of one of their reports, as its fight list gives it: empty where
    the list is missing or cannot be read."""
    try:
        entries = store.entries("others", report_code, None, str(operation_name(FIGHTS_QUERY)))
        return {
            int(fight["id"]): Boss(int(fight["encounterID"]), str(fight["name"]))
            for entry in entries or []
            for fight in entry.payload["reportData"]["report"]["fights"]
        }
    except (DamagedRawFile, KeyError, TypeError):
        return {}


def _their_pulls(store: RawStore, database: Path) -> dict[Pull, Boss | None]:
    """Each pull of theirs, on disk or in the database, with its boss, None where neither its
    report's fight list nor the database says it."""
    pulls: dict[Pull, Boss | None] = {}
    if database.exists():
        con = _opened(database)
        try:
            pulls.update({
                (code, fight_id): Boss(encounter_id, name)
                for code, fight_id, encounter_id, name in con.execute(
                    "SELECT report_code, fight_id, encounter_id, boss_name FROM fights "
                    "WHERE side = 'others'"
                ).fetchall()
            })
        finally:
            con.close()
    for code in store.reports("others"):
        listed = _listed(store, code)
        for fight_id in store.fight_ids("others", code):
            pulls[code, fight_id] = listed.get(fight_id) or pulls.get((code, fight_id))
    return pulls


def _opened(database: Path) -> duckdb.DuckDBPyConnection:
    try:
        return connect(database)
    except SchemaOutdated as error:
        raise StoreError(
            f"The lab database at {database} was made by another version of wowperf. Delete it, "
            "run this purge again, then `wowperf lab load --all`, which rebuilds it from what is "
            "left. It is not deleted for you, because it may hold tables of your own."
        ) from error
    except duckdb.Error as error:
        raise StoreError(
            f"The lab database at {database} could not be opened: {error}"
        ) from error


def _directories(
    store: RawStore, pulls: Mapping[Pull, Boss | None], encounter_id: int | None
) -> list[Path]:
    """What a purge of this boss removes from the raw store, or of everything where it is None.
    A report goes whole with the last of its pulls, and pull by pull while one of them stays."""
    if encounter_id is None:
        return list(store.everything_of_theirs())
    directories = [path for boss, path in store.draw_directories() if boss == encounter_id]
    for code in store.reports("others"):
        held = store.fight_ids("others", code)
        going = [
            fight_id for fight_id in held
            if (boss := pulls[code, fight_id]) is not None and boss.encounter_id == encounter_id
        ]
        if going and len(going) == len(held):
            directories.append(store.directory("others", code))
        else:
            directories.extend(store.directory("others", code, fight_id) for fight_id in going)
    return directories


def _size(directories: Iterable[Path]) -> int:
    return sum(
        path.stat().st_size
        for directory in directories for path in (directory, *directory.rglob("*"))
        if path.is_file()
    )


def read_holdings(store: RawStore, database: Path) -> Holdings:
    """What the lab holds of other guilds, boss by boss. It removes nothing."""
    pulls = _their_pulls(store, database)
    kills = Counter(boss.encounter_id for boss in pulls.values() if boss is not None)
    names = {boss.encounter_id: boss.name for boss in pulls.values() if boss is not None}
    draws = Counter(
        encounter_id for encounter_id, directory in store.draw_directories()
        for draw in directory.iterdir() if draw.is_dir()
    )
    empty = sum(not store.fight_ids("others", code) for code in store.reports("others"))
    return Holdings(
        bosses=tuple(
            Held(
                encounter_id=encounter_id, boss=names.get(encounter_id),
                kills=kills[encounter_id], draws=draws[encounter_id],
                size=_size(_directories(store, pulls, encounter_id)),
            )
            for encounter_id in sorted({*kills, *draws})
        ),
        unplaced=empty + sum(boss is None for boss in pulls.values()),
        size=_size([store.root / "others"]),
    )


def _drop_rows(database: Path, encounter_id: int | None, ours: Iterable[str]) -> None:
    """Delete every row made from their reports and from the board draws, of one boss or of
    all. A report's ability names go once none of its pulls is loaded, but never those of a
    report of `ours`."""
    boss, bound = ("", []) if encounter_id is None else (" AND encounter_id = ?", [encounter_id])
    con = connect(database)
    try:
        con.execute(
            "CREATE TEMP TABLE going AS SELECT report_code, fight_id FROM fights "
            f"WHERE side = 'others'{boss}", bound,
        )
        for table in pull_tables():
            con.execute(
                f"DELETE FROM {table} WHERE (report_code, fight_id) IN "
                "(SELECT report_code, fight_id FROM going)"
            )
        con.execute(
            "DELETE FROM abilities WHERE report_code NOT IN (SELECT report_code FROM fights) "
            "AND NOT list_contains(?, report_code)", [list(ours)],
        )
        for table in BOARD_TABLES:
            con.execute(f"DELETE FROM {table} WHERE true{boss}", bound)
    finally:
        con.close()


def _copy(database: Path, target: Path) -> None:
    """Write the database into a new file, every table and view of it, the owner's own
    included. The copy holds no trace of a row deleted before it."""
    con = duckdb.connect()
    try:
        for path, name, options in ((database, "held", " (READ_ONLY)"), (target, "copy", "")):
            quoted = path.as_posix().replace("'", "''")
            con.execute(f"ATTACH '{quoted}' AS {name}{options}")
        con.execute("COPY FROM DATABASE held TO copy")
    finally:
        con.close()


def _rewrite(database: Path, encounter_id: int | None, ours: Iterable[str]) -> None:
    """Put a database without their rows in the place of this one, in one move: until then it
    is not touched. The rows are deleted in a copy, and that copy is copied again, since
    deleting rows leaves a file its size."""
    working, fresh = (
        database.with_name(f"{database.name}.{suffix}") for suffix in ("purging", "fresh")
    )
    try:
        for path in (working, fresh):
            path.unlink(missing_ok=True)
        _copy(database, working)
        _drop_rows(working, encounter_id, ours)
        _copy(working, fresh)
        working.unlink()
        fresh.replace(database)
    except (duckdb.Error, OSError) as error:
        for path in (working, fresh):
            path.unlink(missing_ok=True)
        raise StoreError(
            f"Writing the lab database at {database} without the other guilds' rows failed, and "
            f"it was left as it was, as was every raw file: {error}"
        ) from error


def purge(store: RawStore, database: Path, encounter_id: int | None = None) -> int:
    """Remove what the lab holds of other guilds, at one boss or all of it, and say how many
    bytes that gave back.

    The database goes first, whole or not at all, and the raw files after it: a purge that is
    stopped, whether by a file open elsewhere or by being killed, is finished by the same
    purge. Nothing under `ours/` is ever listed here. A report of ours that was also fetched
    as theirs had its rows filed as theirs, so it is loaded again from ours.
    """
    pulls = _their_pulls(store, database)
    ours = store.reports("ours")
    directories = _directories(store, pulls, encounter_id)
    freed = _size(directories)
    if database.exists():
        before = database.stat().st_size
        _rewrite(database, encounter_id, ours)
        for code in sorted({code for code, _ in pulls} & set(ours)):
            load_into(database, store, "ours", code)
        freed += before - database.stat().st_size
    try:
        store.remove_of_theirs(directories)
    except OSError as error:
        # Its message would name another guild's report by its path.
        raise StoreError(
            f"Some raw files of other guilds could not be removed ({error.strerror}): another "
            "program may have one of them open. Close it, then run the same command again."
        ) from error
    return freed

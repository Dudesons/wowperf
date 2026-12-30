# ABOUTME: Removes what the lab holds of other guilds: raw reports, board draws and their rows.
# ABOUTME: By boss or whole, never ours; it is counted first, and the database gives its space back.

from collections import Counter
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.adapters.wcl.queries import FIGHTS_QUERY, operation_name
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import BOARD_TABLES, open_base, pull_tables
from wowperf.storage.files import DamagedRawFile
from wowperf.storage.opening import DatabaseUnavailable, SchemaOutdated, StoreError

Pull = tuple[str, int]
"""One pull, by its report's code and its fight id."""


class Boss(NamedTuple):
    """A boss, and its name where a file or a row gives one."""

    encounter_id: int
    name: str | None


class Held(NamedTuple):
    """What the lab holds of other guilds at one boss: their kills, on disk or in the database,
    the draws of its kill boards, and the raw files a purge of this boss alone removes, in
    bytes. `boss` is None where nothing held names it, as a draw does not. All three can be zero:
    the rows a draw made may be all that is left of it."""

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
            int(fight["id"]): Boss(int(fight["encounterID"]), fight["name"])
            for entry in entries or []
            for fight in entry.payload["reportData"]["report"]["fights"]
        }
    except (DamagedRawFile, KeyError, TypeError, ValueError):
        return {}
    except OSError as error:
        raise StoreError(
            _blocked("A raw file of another guild could not be read", error)
        ) from error


def _blocked(problem: str, error: OSError) -> str:
    """What stopped the purge, without the error's own words: they give the file's path, and so
    another guild's report."""
    return (
        f"{problem} ({error.strerror}): another program may have it open. Close it, then run the "
        "same command again."
    )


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
        return open_base(database)
    except SchemaOutdated as error:
        raise StoreError(
            f"The lab database at {database} was made by another version of wowperf. Delete it, "
            "run this purge again, then `wowperf lab load --all`, which rebuilds it from what is "
            "left. It is not deleted for you, because it may hold tables of your own."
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


def _on_board_rows(database: Path) -> set[int]:
    """The bosses a draw left rows of in the database."""
    if not database.exists():
        return set()
    con = _opened(database)
    try:
        return {
            encounter_id for table in BOARD_TABLES
            for (encounter_id,) in con.execute(f"SELECT encounter_id FROM {table}").fetchall()
        }
    finally:
        con.close()


def _unplaced(store: RawStore, pulls: Mapping[Pull, Boss | None]) -> int:
    empty = sum(not store.fight_ids("others", code) for code in store.reports("others"))
    return empty + sum(boss is None for boss in pulls.values())


def read_unplaced(store: RawStore, database: Path) -> int:
    """How many kills of other guilds no file says the boss of, as `Holdings` counts them."""
    return _unplaced(store, _their_pulls(store, database))


def read_aside(store: RawStore) -> int | None:
    """The bytes of what a purge that was stopped had moved aside, None where nothing is left of
    one."""
    aside = store.moved_aside()
    return None if aside is None else _size([aside])


def read_holdings(store: RawStore, database: Path) -> Holdings:
    """What the lab holds of other guilds, boss by boss. It removes nothing."""
    pulls = _their_pulls(store, database)
    kills = Counter(boss.encounter_id for boss in pulls.values() if boss is not None)
    names = {boss.encounter_id: boss.name for boss in pulls.values() if boss and boss.name}
    draws = Counter(
        encounter_id for encounter_id, directory in store.draw_directories()
        for draw in directory.iterdir() if draw.is_dir()
    )
    return Holdings(
        bosses=tuple(
            Held(
                encounter_id=encounter_id, boss=names.get(encounter_id),
                kills=kills[encounter_id], draws=draws[encounter_id],
                size=_size(_directories(store, pulls, encounter_id)),
            )
            for encounter_id in sorted({*kills, *draws, *_on_board_rows(database)})
        ),
        unplaced=_unplaced(store, pulls),
        size=_size([store.root / "others"]),
    )


def _drop_rows(database: Path, encounter_id: int | None, ours: Iterable[str]) -> None:
    """Delete every row made from their reports and from the board draws, of one boss or of
    all. A report's ability names go once none of its pulls is loaded, but never those of a
    report of `ours`."""
    boss, bound = ("", []) if encounter_id is None else (" AND encounter_id = ?", [encounter_id])
    con = open_base(database)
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


def _rewrite(
    database: Path, encounter_id: int | None, ours: Iterable[str], theirs: Iterable[str]
) -> None:
    """Put a database without their rows in the place of this one, in one move: until then it
    is not touched. The rows are deleted in a copy, and that copy is copied again, since
    deleting rows leaves a file its size. An error is told without the codes of `theirs`, which
    DuckDB quotes from a row it could not delete."""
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
    except (duckdb.Error, DatabaseUnavailable, OSError) as error:
        for path in (working, fresh):
            path.unlink(missing_ok=True)
        said = str(error)
        for code in theirs:
            said = said.replace(code, "(a report of another guild)")
        raise StoreError(
            f"Writing the lab database at {database} without the other guilds' rows failed, and "
            f"it was left as it was, as was every raw file: {said}"
        ) from error


def _unloaded(store: RawStore, database: Path, codes: Iterable[str]) -> tuple[str, ...]:
    """Which of these reports of ours have a pull on disk that the database does not hold."""
    con = _opened(database)
    try:
        loaded = set(con.execute("SELECT report_code, fight_id FROM fights").fetchall())
    finally:
        con.close()
    return tuple(
        code for code in sorted(codes)
        if any((code, fight_id) not in loaded for fight_id in store.fight_ids("ours", code))
    )


class Purged(NamedTuple):
    """What a purge gave back, in bytes, and the reports of ours to load again: each was fetched
    as another guild's too, and has a pull that is not loaded, or no longer is."""

    freed: int
    unloaded: tuple[str, ...]


def purge(store: RawStore, database: Path, encounter_id: int | None = None) -> Purged:
    """Remove what the lab holds of other guilds, at one boss or all of it.

    The database goes first, whole or not at all, and the raw files after it: a purge that is
    stopped, whether by a file open elsewhere or by being killed, is finished by the same
    purge. The one exception is a kill whose boss only the database said: once its rows are
    gone it belongs to no boss, and only a purge of everything takes its files.

    Nothing under `ours/` is ever listed here, and no row is written.
    """
    pulls = _their_pulls(store, database)
    ours = store.reports("ours")
    theirs = {code for code, _ in pulls}
    unloaded: tuple[str, ...] = ()
    directories = _directories(store, pulls, encounter_id)
    freed = _size(directories)
    if database.exists():
        before = database.stat().st_size
        _rewrite(database, encounter_id, ours, theirs)
        unloaded = _unloaded(store, database, theirs.intersection(ours))
        # Counted once nothing opens the database any more: opening it makes its views again,
        # which can add to the file.
        freed += before - database.stat().st_size
    try:
        store.remove_of_theirs(directories)
    except OSError as error:
        raise StoreError(
            _blocked("A raw file of another guild could not be removed", error)
        ) from error
    return Purged(freed, unloaded)

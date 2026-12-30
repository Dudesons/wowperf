# ABOUTME: An officer's copy of the shared base: the bucket's files on disk, read as the base is.
# ABOUTME: It fetches what it lacks, drops what the manifest no longer names, and adds no row.

import re
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.lab import mechanics
from wowperf.lab.bucket import Bucket, BucketError, BucketUnreachable
from wowperf.lab.share import (
    MANIFEST,
    Manifest,
    UnreadableManifest,
    distinct_kills,
    is_link,
    parse_manifest,
    read_manifest,
    remove,
    version_folder,
    versions,
)
from wowperf.lab.store import BOARD_TABLES, SCHEMA_VERSION, declared_tables, make_views
from wowperf.storage.database import FIGHT_KEY, Column, Connection, create_views
from wowperf.storage.opening import OFFLINE, StoreError


class Mirrored(NamedTuple):
    """The mirror as it now stands: what it holds, how many folders were fetched for it, and
    whether the bucket did not answer, so that it stands as it was last read."""

    manifest: Manifest
    fetched: int
    offline: bool


def _named(manifest: Manifest) -> dict[str, tuple[str, ...]]:
    """Each folder the manifest names, with the tables it holds."""
    named = {report.folder: report.tables for report in manifest.reports}
    if manifest.board is not None:
        named[manifest.board.folder] = manifest.board.tables
    return named


def _prune(
    folder: Path, named: set[Path], on_the_way: set[Path], refused: list[BaseException]
) -> None:
    """Remove from a folder all that is neither a named folder nor on the way to one."""
    try:
        entries = list(folder.iterdir())
    except OSError as error:
        refused.append(error)
        return
    for path in entries:
        real = path.is_dir() and not is_link(path)
        if real and path in on_the_way:
            _prune(path, named, on_the_way, refused)
        elif not (real and path in named):
            remove(path, refused)


def _drop_unnamed(root: Path, manifest: Manifest, refused: list[BaseException]) -> None:
    """Remove all the manifest does not name: a report taken back from the bucket goes from here
    too, with the folder that bears its code, and so does every other version's mirror. At the
    root, only what is named as a version's folder is the mirror's: the rest stays."""
    top = root / version_folder(manifest.schema_version)
    named = {top / folder for folder in _named(manifest)}
    on_the_way = {parent for folder in named for parent in folder.parents}
    for path in list(root.iterdir()) if root.is_dir() else ():
        if (
            path != top and re.fullmatch(r"v[0-9]+", path.name)
            and (path.is_dir() or is_link(path))
        ):
            remove(path, refused)
    if top.is_dir() and not is_link(top):
        _prune(top, named, on_the_way, refused)
    elif top.exists() or is_link(top):
        remove(top, refused)


def _lacking(top: Path, manifest: Manifest) -> dict[str, tuple[str, ...]]:
    """The named folders the mirror does not hold whole."""
    return {
        folder: tables for folder, tables in _named(manifest).items()
        if not all((top / folder / f"{table}.parquet").is_file() for table in tables)
    }


def _kept_manifest(kept: Path) -> Manifest:
    """The manifest the mirror was last brought up to, for when the bucket does not answer."""
    remedy = "Ask again with a connection: the mirror's manifest is then written again"
    try:
        return parse_manifest(kept.read_bytes(), str(kept), SCHEMA_VERSION)
    except UnreadableManifest as error:
        raise StoreError(f"{error}. {remedy}") from error
    except OSError as error:
        raise StoreError(f"{kept} could not be read ({error.strerror}). {remedy}") from error


def _unfinished(root: Path) -> Path:
    """The mark that the mirror was told of a change it has not finished: beside the version's
    folder, where no removal of the mirror's reaches it."""
    return root / f"{version_folder(SCHEMA_VERSION)}.unfinished"


def _mark_unfinished(root: Path, refused: list[BaseException]) -> None:
    """Mark the mirror before anything of it is touched, so that it is not read until it has been
    brought up to date. A mark that cannot be made is added to `refused`."""
    mark = _unfinished(root)
    if not mark.exists():
        try:
            mark.touch()
        except OSError as error:
            refused.append(error)


def _holds(kept: Path, content: bytes) -> bool:
    """Whether the kept manifest reads and says just this."""
    try:
        return kept.read_bytes() == content
    except OSError:
        return False


def _check_root(root: Path) -> None:
    """Refuse a mirror's folder that is not a folder of its own, before anything is removed."""
    if is_link(root):
        raise StoreError(
            f"The mirror's folder {root} is a link, and what lies behind it may not be the "
            "mirror's to remove: remove the link, or choose another --data-dir"
        )
    if root.exists() and not root.is_dir():
        raise StoreError(
            f"{root} is a file where the mirror's folder goes: move it, or choose another "
            "--data-dir"
        )


def _no_base(bucket: Bucket) -> BucketError:
    others = ", ".join(
        str(version) for version in versions(bucket) if version != SCHEMA_VERSION
    ) or "none"
    return BucketError(
        f"The bucket holds no base of schema version {SCHEMA_VERSION}, the one this "
        f"wowperf reads; it holds: {others}. Update wowperf, or ask whoever exports it to"
    )


def bring_up_to_date(
    bucket: Bucket, root: Path, say: Callable[[str], None] = lambda _: None
) -> Mirrored:
    """Make the mirror hold what the bucket's manifest names, no more and no less (`_follow`). A
    manifest that names nothing, as a purge leaves where nobody has sent anything at this schema
    version, is no base: the mirror is emptied after it, and it is refused as one that is not
    there."""
    mirrored = _follow(bucket, root, say)
    if mirrored.manifest.reports or mirrored.manifest.board is not None:
        return mirrored
    if mirrored.offline:
        raise BucketUnreachable(
            f"The bucket did not answer, and held no base of schema version {SCHEMA_VERSION} when "
            f"the mirror at {root} was last brought up to date: ask again with a connection"
        )
    raise _no_base(bucket)


def _follow(bucket: Bucket, root: Path, say: Callable[[str], None]) -> Mirrored:
    """Make the mirror hold what the manifest names, whatever it names.

    What the manifest no longer names goes before anything is read. A folder is fetched beside
    its place and moved into it whole, so one stopped partway is fetched again. A mirror that
    differs is marked before anything of it is touched, and the mark goes last, after its own
    manifest is written: where the bucket does not answer, a marked mirror is not read, whatever
    could not be removed from it. Where the mark cannot be made, the removals are done all the
    same, and nothing is fetched. `say` is told of each folder once it is there, by its number.
    """
    _check_root(root)
    top = root / version_folder(SCHEMA_VERSION)
    kept = top / MANIFEST
    mark = _unfinished(root)
    try:
        manifest = read_manifest(bucket, SCHEMA_VERSION)
    except BucketUnreachable as error:
        if mark.exists():
            raise BucketUnreachable(
                f"The bucket did not answer, and the mirror at {root} was not brought up to "
                "date: ask again with a connection"
            ) from error
        if not kept.is_file():
            raise
        manifest = _kept_manifest(kept)
        # One that could not be removed may still name what has since gone.
        if _lacking(top, manifest):
            raise StoreError(
                f"The mirror at {root} lacks a file its manifest names: ask again with a "
                "connection"
            ) from None
        return Mirrored(manifest, 0, offline=True)
    if manifest is None:
        raise _no_base(bucket)

    content = manifest.model_dump_json(indent=1).encode("utf-8")
    try:
        if not mark.exists() and _holds(kept, content) and not _lacking(top, manifest):
            return Mirrored(manifest, 0, offline=False)
        root.mkdir(parents=True, exist_ok=True)
        refused: list[BaseException] = []
        _mark_unfinished(root, refused)
        # A link there is removed first: the manifest behind it is not the mirror's.
        if is_link(top):
            remove(top, refused)
        # A file in its place holds no manifest, and goes with what is no longer named.
        elif top.is_dir():
            try:
                kept.unlink(missing_ok=True)
            except OSError as error:
                refused.append(error)
        _drop_unnamed(root, manifest, refused)
        if refused:
            raise refused[0]
        lacking = _lacking(top, manifest)
        for number, (folder, tables) in enumerate(lacking.items(), start=1):
            partial = top / f"{folder}.partial"
            partial.mkdir(parents=True)
            bucket.fetch({
                f"{top.name}/{folder}/{table}.parquet": partial / f"{table}.parquet"
                for table in tables
            })
            # One that lacks a file is still in the way.
            if (top / folder).is_dir():
                remove(top / folder, refused)
                if refused:
                    raise refused[0]
            partial.rename(top / folder)
            say(f"folder {number} of {len(lacking)} fetched")
        top.mkdir(parents=True, exist_ok=True)
        kept.write_bytes(content)
        try:
            mark.unlink()
        except OSError as error:
            raise StoreError(
                f"The mirror at {root} is up to date, but {mark}, which says that it is not, could "
                f"not be removed ({error.strerror}): remove that file, then ask again"
            ) from error
    except OSError as error:
        # The system's own words alone: a path here holds a report's code.
        raise StoreError(
            f"The mirror at {root} could not be brought up to date ({error.strerror}): another "
            "program may have one of its files open, or the disk may be full. See to it, then ask "
            "again."
        ) from error
    return Mirrored(manifest, len(lacking), offline=False)


class TheirsHere(NamedTuple):
    """What a mirror holds of other guilds: the folders to remove, a link among them for what it
    leads to is read too, and the kept manifest of each version where it can be read."""

    paths: tuple[Path, ...]
    manifests: tuple[Manifest, ...]

    def kills(self, encounter_id: int | None = None) -> int:
        """How many kills of other guilds the kept manifests name, at this boss or at any, where
        the mirror holds something of theirs."""
        return distinct_kills(self.manifests, encounter_id) if self.paths else 0


def theirs_in(root: Path) -> TheirsHere:
    """What the mirror holds of other guilds, at every schema version. It removes nothing. A
    mirror's folder that is a link is refused."""
    if is_link(root):
        _check_root(root)
    paths: list[Path] = []
    manifests: list[Manifest] = []
    try:
        for top in sorted(root.iterdir()) if root.is_dir() else ():
            if not re.fullmatch(r"v[0-9]+", top.name):
                continue
            if is_link(top):
                paths.append(top)
                continue
            theirs = [top / name for name in ("others", "board")]
            paths.extend(path for path in theirs if path.exists() or is_link(path))
            try:
                content = (top / MANIFEST).read_bytes()
                manifests.append(parse_manifest(content, MANIFEST, int(top.name[1:])))
            except (OSError, UnreadableManifest):
                continue
    except OSError as error:
        raise StoreError(f"The mirror at {root} could not be read ({error.strerror})") from error
    return TheirsHere(tuple(paths), tuple(manifests))


def drop_theirs(root: Path) -> None:
    """Remove all the mirror holds of other guilds, at every schema version, whatever the boss:
    it is a copy, and the next `lab query` or page of the lab that reads the shared base with a
    connection fetches what the bucket still holds. Until then it is marked, and not read. What
    cannot be removed keeps nothing else from going."""
    paths = theirs_in(root).paths
    if not paths:
        return
    refused: list[BaseException] = []
    _mark_unfinished(root, refused)
    for path in paths:
        remove(path, refused)
    if refused and theirs_in(root).paths:
        # The system's own words alone: a path here holds a report's code.
        why = refused[0].strerror if isinstance(refused[0], OSError) else "unknown"
        raise StoreError(
            f"The files of other guilds in the mirror at {root} could not all be removed ({why}): "
            "another program may have one of them open. Close it, then run the same command again"
        ) from refused[0]


def table_files(root: Path, manifest: Manifest, table: str) -> list[str]:
    """The files that hold a table's rows. A mechanic's files another version of it wrote are left
    out: their columns may differ."""
    top = root / version_folder(manifest.schema_version)
    if table in BOARD_TABLES:
        board = manifest.board
        return (
            [(top / board.folder / f"{table}.parquet").as_posix()]
            if board is not None and table in board.tables else []
        )
    owner = next((m for m in mechanics.MECHANICS if table in m.tables), None)
    return [
        (top / report.folder / f"{table}.parquet").as_posix()
        for report in manifest.reports
        if table in report.tables
        and (owner is None or report.mechanics.get(owner.name) == owner.version)
    ]


def rows_in_files(columns: tuple[Column, ...], files: list[str]) -> str:
    """A table's rows over its files, or no row of the same columns where there is no file."""
    if not files:
        empty = ", ".join(f"CAST(NULL AS {kind}) AS {name}" for name, kind in columns)
        return f"SELECT {empty} WHERE false"
    quoted = ", ".join("'" + file.replace("'", "''") + "'" for file in files)
    # A folder above the mirror named `side=ours` would otherwise be read as a column.
    return (
        f"SELECT {', '.join(name for name, _ in columns)} "
        f"FROM read_parquet([{quoted}], hive_partitioning = false)"
    )


def _damaged(root: Path) -> StoreError:
    """DuckDB's own words are left to the error's cause: a path there holds a report's code."""
    return StoreError(
        f"A file of the mirror at {root} is missing or damaged: remove the folder "
        f"{root / version_folder(SCHEMA_VERSION)} and ask again with a connection"
    )


def pulls_in_files(
    con: Connection, root: Path, manifest: Manifest, table: str
) -> frozenset[tuple[str, int]]:
    """The pulls a table has a row for in the mirror's files of these reports, by report and fight
    id. They are read here and now, before any view stands over them, so a file that cannot be
    read is said as `open_mirror` says it. So are columns of another type than those declared, and
    a value left out: the caller writes these ids into a view's text, and whoever may write to the
    bucket chose them."""
    files = rows_in_files(FIGHT_KEY, table_files(root, manifest, table))
    try:
        cursor = con.execute(files)
        kinds = tuple((column[0], str(column[1])) for column in cursor.description or ())
        pulls = frozenset(cursor.fetchall())
    except (duckdb.Error, UnicodeDecodeError) as error:
        raise _damaged(root) from error
    if kinds != FIGHT_KEY or any(None in pull for pull in pulls):
        raise _damaged(root)
    return pulls


def _reads_whole(con: Connection) -> bool:
    """Whether every value of every file of the mirror can be read."""
    try:
        for table in declared_tables():
            con.execute(f"SELECT sum(hash(it)) FROM {table} AS it").fetchall()
    except (duckdb.Error, UnicodeDecodeError):
        return False
    return True


def _is_damage(error: Exception, con: Connection, root: Path) -> bool:
    """Whether an error met while a question was asked comes of a file of the mirror.

    A file that is gone or cut short is named. One garbled inside may not be (DuckDB 2.0.1,
    2026-12-28): its error is of the bare class `duckdb.Error`, where those of a question have
    classes of their own, or a `UnicodeDecodeError` where DuckDB's words quote the garbled bytes.
    A question can do all of that on a sound mirror: name a place in it, read a file of the
    officer's own, or an address. So the mirror is then read whole, which takes seconds and only
    after such an error.
    """
    named = f"{root.as_posix()}/" in str(error).replace("\\", "/")
    met = error.__cause__ if isinstance(error, StoreError) else error
    unplaced = type(met) is duckdb.Error or isinstance(
        met, (duckdb.SerializationException, UnicodeDecodeError)
    )
    return (named or unplaced) and not _reads_whole(con)


@contextmanager
def reading_mirror(con: Connection, root: Path) -> Iterator[None]:
    """Say a file of the mirror found damaged while a question is asked of it as `open_mirror`
    does, `storage/question.py` having made DuckDB's error a `StoreError` or not. Any other error
    is left as it is."""
    try:
        yield
    except (duckdb.Error, StoreError, UnicodeDecodeError) as error:
        if _is_damage(error, con, root):
            raise _damaged(root) from error
        raise


@contextmanager
def drawing_from_mirror(con: Connection, root: Path) -> Iterator[None]:
    """`reading_mirror` for a page, whose reader wrote no query. An error that names a file of the
    mirror, and with it a report, is said without it, and any other error of DuckDB's own becomes
    a `StoreError` that quotes it. A `StoreError` that names no such file, as one the page's own
    code raised, is left as it is."""
    try:
        with reading_mirror(con, root):
            yield
    except (duckdb.Error, StoreError) as error:
        files = f"{(root / version_folder(SCHEMA_VERSION)).as_posix()}/"
        if files in str(error).replace("\\", "/"):
            raise StoreError(
                f"A file of the mirror at {root} could not be read: ask again, or keep to the "
                "local base with --source local"
            ) from error
        if isinstance(error, duckdb.Error):
            raise StoreError(f"Reading the shared base failed: {error}") from error
        raise


def views_over(con: Connection, root: Path, tables: Mapping[str, str]) -> None:
    """Give a database in memory every table of the lab, each a view whose text `tables` holds and
    reads the files of the mirror at `root`, and over them every view of the lab, made as `connect`
    makes them."""
    try:
        create_views(con, tables)
        make_views(con)
        # The views open the mirror's files at each question, so they have to answer still where
        # whoever asks it turns `enable_external_access` off. Nothing changes until then, and
        # DuckDB refuses to add a folder once it is off.
        con.execute("SET allowed_directories = $1", [[root.as_posix()]])
    except (duckdb.Error, UnicodeDecodeError) as error:
        raise _damaged(root) from error


def open_mirror(root: Path, manifest: Manifest) -> Connection:
    """The lab read from the mirror's files alone."""
    con = duckdb.connect(config=OFFLINE)
    try:
        views_over(con, root, {
            table: rows_in_files(columns, table_files(root, manifest, table))
            for table, columns in declared_tables().items()
        })
    except BaseException:
        con.close()
        raise
    return con

# ABOUTME: Shares the lab's base through the bucket: Parquet files per report, and a manifest.
# ABOUTME: Sends what changed, takes back the kills of other guilds, removes what nothing names.

import hashlib
import json
import re
import shutil
import tempfile
from collections.abc import Callable, Collection, Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any, NamedTuple

import duckdb
from pydantic import ConfigDict, StringConstraints, ValidationError

from wowperf.domain.base import Frozen
from wowperf.lab import mechanics
from wowperf.lab.bucket import Bucket, BucketError
from wowperf.lab.database import Column, Connection, holds
from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.raw_store import Side
from wowperf.lab.store import (
    BOARD_TABLES,
    SCHEMA_VERSION,
    StoreError,
    declared_tables,
)

MANIFEST = "manifest.json"
Folder = Annotated[str, StringConstraints(pattern=r"^(ours|others|board)(/[A-Za-z0-9]+)+$")]
"""A folder under a version's: it becomes a path on an officer's machine, so its shape is held."""
Table = Annotated[str, StringConstraints(pattern=r"^[a-z_]+$")]
"""A table's name, held to its shape for the same reason: it names a file."""


class UnreadableManifest(BucketError):
    """A manifest this code cannot go by, so that nothing of its schema version is touched."""

    def __init__(self, message: str, versions: tuple[int, ...]) -> None:
        super().__init__(message)
        self.versions = versions


class SendingStopped(StoreError):
    """An export of our reports alone that stopped before its end, once the kills of other guilds
    had been taken back: from every schema version, or from all but those `left` names. `what` says
    what it had not done, and the message why it stopped."""

    def __init__(self, message: str, what: str, left: UnreadableManifest | None) -> None:
        super().__init__(message)
        self.what = what
        self.left = left


class _Written(Frozen):
    """A part of the manifest. A field this code does not know is refused: dropped, it would
    be lost at the next write."""

    model_config = ConfigDict(extra="forbid")


class Shared(_Written):
    """One report as the bucket holds it. `digest` tells its rows from any other's, and names its
    folder: a report whose rows changed goes in a new one, and no file is ever changed.
    `mechanics` is the version of each mechanic with a table among those sent, which says what
    columns it has; the version that read each pull is a row of `mechanic_pulls`, as in the base.
    `tables` are the tables it has a file for, which are those it has a row in."""

    report_code: str
    side: Side
    digest: str
    folder: Folder
    pulls: int
    encounters: tuple[int, ...]
    mechanics: dict[str, int]
    tables: tuple[Table, ...]


class SharedBoard(_Written):
    """The kill boards' tables as the bucket holds them."""

    digest: str
    folder: Folder
    tables: tuple[Table, ...]


class Manifest(_Written):
    """What the bucket holds for one schema version. A file it does not name is not there."""

    schema_version: int
    written_at: str
    reports: tuple[Shared, ...] = ()
    board: SharedBoard | None = None

    def theirs(self, encounter_id: int | None = None) -> tuple[Shared, ...]:
        """The reports of other guilds that hold a kill of this boss, or of any."""
        return tuple(
            report for report in self.reports
            if report.side == "others"
            and (encounter_id is None or encounter_id in report.encounters)
        )


class Exported(NamedTuple):
    """What one export did. `ours` and `others` count the reports sent of each side, `size` the
    bytes of the files sent, `withdrawn` the kills of other guilds taken back, each a pull and
    counted once however many schema versions held it. The last two say whether the kill boards'
    tables were sent, and whether they were taken back."""

    ours: int
    others: int
    size: int
    withdrawn: int
    board_sent: bool = False
    board_withdrawn: bool = False


class Withdrawn(NamedTuple):
    """What a withdrawal took back: how many kills of other guilds, each a pull and counted once
    however many schema versions held it, and whether it took the kill boards' tables."""

    kills: int
    board: bool


class Theirs(NamedTuple):
    """What the bucket holds of other guilds, as far as it can be read: the manifest of each schema
    version, the files of theirs that lie there and none of them names, as an export or a
    withdrawal that was stopped leaves, and why the other versions could not be read, None where
    all of them could."""

    manifests: tuple[Manifest, ...]
    unnamed: tuple[str, ...]
    unreadable: UnreadableManifest | None

    def kills(self, encounter_id: int | None = None) -> int:
        """How many kills of other guilds the manifests name, at this boss or at any."""
        return distinct_kills(self.manifests, encounter_id)

    @property
    def board(self) -> bool:
        """Whether a manifest names the kill boards' tables."""
        return any(manifest.board is not None for manifest in self.manifests)

    def lacking(self, sent: Iterable[Manifest]) -> tuple[Manifest, ...]:
        """What these manifests name of other guilds and the bucket does not hold at the same
        schema version, by name or as a file. One that lacks nothing is left out, and so is one of
        a version that could not be read."""
        unread = () if self.unreadable is None else self.unreadable.versions
        named = {manifest.schema_version: manifest for manifest in self.manifests}
        found = []
        for manifest in sent:
            version = manifest.schema_version
            if version in unread:
                continue
            there = named.get(version) or _nothing(version)
            files = [
                name.split("/")[1:] for name in self.unnamed
                if name.startswith(f"{version_folder(version)}/")
            ]
            codes = {report.report_code for report in there.reports}
            codes.update(parts[1] for parts in files if parts[0] == "others")
            board_there = there.board is not None or any(parts[0] == "board" for parts in files)
            left = manifest.model_copy(update={
                "reports": tuple(r for r in manifest.theirs() if r.report_code not in codes),
                "board": None if board_there else manifest.board,
            })
            if left.reports or left.board is not None:
                found.append(left)
        return tuple(found)


def version_folder(version: int) -> str:
    return f"v{version}"


def _version_folders(bucket: Bucket) -> list[tuple[int, str]]:
    """Every folder at the top of the bucket that bears a version's number, oldest first."""
    found = (re.fullmatch(r"v(\d+)", folder) for folder in bucket.folders())
    return sorted((int(match[1]), match[0]) for match in found if match)


def versions(bucket: Bucket) -> tuple[int, ...]:
    """The schema versions the bucket holds files of, oldest first."""
    return tuple(
        version for version, folder in _version_folders(bucket)
        if folder == version_folder(version)
    )


def parse_manifest(content: bytes, called: str, version: int) -> Manifest:
    """The manifest these bytes hold, `called` naming them in a refusal. One that cannot be read,
    or that speaks of another version than its folder's, is refused."""
    refused = f"{called} cannot be read"
    try:
        manifest = Manifest.model_validate_json(content)
    except ValidationError as error:
        # Its own words are not repeated: they quote the content, and so a report's code.
        later = all(each["type"] == "extra_forbidden" for each in error.errors())
        why = (
            ": it holds a field this code does not know, so a later wowperf wrote it; update "
            "wowperf" if later else ""
        )
        raise UnreadableManifest(f"{refused}{why}", (version,)) from error
    if manifest.schema_version != version:
        raise UnreadableManifest(
            f"{refused}: it says version {manifest.schema_version}, not {version}", (version,)
        )
    return manifest


def read_manifest(bucket: Bucket, version: int) -> Manifest | None:
    """What the bucket says it holds for a schema version, None where it says nothing."""
    name = f"{version_folder(version)}/{MANIFEST}"
    content = bucket.read(name)
    if content is None:
        return None
    return parse_manifest(content, f"{name} in the bucket", version)


def _each_version(bucket: Bucket, act: Callable[[int], None]) -> None:
    """Do `act` for every schema version the bucket holds files of. One whose manifest cannot be
    read is left as it is, and so is a folder whose number is written otherwise, as `v010/`,
    where no file would be looked for: all of them are named once the others are done. A bucket
    that refuses or does not answer stops it at once."""
    left: list[UnreadableManifest] = []
    for version, folder in _version_folders(bucket):
        if folder != version_folder(version):
            left.append(UnreadableManifest(
                f"{folder}/ is not how wowperf names version {version}'s folder, "
                f"{version_folder(version)}/", ()
            ))
            continue
        try:
            act(version)
        except UnreadableManifest as error:
            left.append(error)
    if left:
        raise UnreadableManifest(
            f"{'; '.join(map(str, left))}. What those versions hold was left as it is: use the "
            "wowperf that wrote each, or remove its folder from the bucket by hand",
            tuple(version for each in left for version in each.versions),
        ) from left[0]


def distinct_kills(manifests: Iterable[Manifest], encounter_id: int | None = None) -> int:
    """How many kills of other guilds these manifests name together, in the reports with a kill of
    this boss or of any. A kill is a pull, counted once: a report named twice, at two schema
    versions or with other rows, counts at its larger number."""
    kills: dict[str, int] = {}
    for manifest in manifests:
        for report in manifest.theirs(encounter_id):
            kills[report.report_code] = max(report.pulls, kills.get(report.report_code, 0))
    return sum(kills.values())


def _nothing(version: int) -> Manifest:
    """What a version without a manifest holds: files an export stopped at its start had sent."""
    return Manifest(schema_version=version, written_at="")


def _dated(manifest: Manifest) -> Manifest:
    return manifest.model_copy(
        update={"written_at": datetime.now(UTC).isoformat(timespec="seconds")}
    )


def _write_manifest(bucket: Bucket, manifest: Manifest) -> Manifest:
    """Write the manifest, dated now. Once it is written, a reader sees what it names."""
    dated = _dated(manifest)
    bucket.write(
        f"{version_folder(dated.schema_version)}/{MANIFEST}",
        dated.model_dump_json(indent=1).encode("utf-8"),
    )
    return dated


def _unnamed(bucket: Bucket, manifest: Manifest) -> list[str]:
    """Every file of this version the manifest does not name: a report's former rows, what was
    taken back, and what an export stopped partway had sent."""
    top = version_folder(manifest.schema_version)
    named = {f"{top}/{report.folder}" for report in manifest.reports}
    if manifest.board is not None:
        named.add(f"{top}/{manifest.board.folder}")
    return [
        name for name in bucket.names(top)
        if name != f"{top}/{MANIFEST}" and name.rpartition("/")[0] not in named
    ]


def _sweep(bucket: Bucket, manifest: Manifest) -> None:
    """Remove every file of this version the manifest does not name, but the reports filed as ours
    it names nowhere: a manifest that was lost may have named them, and this base not hold them."""
    ours = f"{version_folder(manifest.schema_version)}/ours/"
    known = tuple(f"{ours}{report.report_code}/" for report in manifest.reports)
    bucket.remove([
        name for name in _unnamed(bucket, manifest)
        if not name.startswith(ours) or name.startswith(known)
    ])


def _unnamed_of_theirs(bucket: Bucket, manifest: Manifest) -> list[str]:
    """The files of other guilds, and of the kill boards, that this version's manifest does not
    name."""
    top = version_folder(manifest.schema_version)
    return [
        name for name in _unnamed(bucket, manifest)
        if name.startswith((f"{top}/others/", f"{top}/board/"))
    ]


def _digest(content: object) -> str:
    return hashlib.sha256(json.dumps(content, sort_keys=True).encode("utf-8")).hexdigest()[:20]


def _names(columns: Iterable[Column]) -> str:
    return ", ".join(name for name, _ in columns)


def _sent_mechanics(con: Connection) -> tuple[Mechanic[Any, Any], ...]:
    """The mechanics whose tables the base holds as this code declares them. Those another version
    made wait for a load, as `connect` leaves them, and are not sent."""
    return tuple(each for each in mechanics.MECHANICS if holds(con, each.tables))


def _report_tables(con: Connection) -> dict[str, tuple[Column, ...]]:
    """The tables an export sends one report at a time, with their columns."""
    sent = _sent_mechanics(con)
    left_out = {
        table for each in mechanics.MECHANICS if each not in sent for table in each.tables
    }
    return {
        table: columns for table, columns in declared_tables().items()
        if table not in BOARD_TABLES and table not in left_out
    }


def _report_digests(con: Connection) -> dict[str, dict[str, tuple[int, int]]]:
    """For each report, each table it has a row in: how many, and the sum of their hashes, which
    the order of the rows does not move."""
    found: dict[str, dict[str, tuple[int, int]]] = {}
    for table, columns in _report_tables(con).items():
        for code, rows, total in con.execute(
            f"SELECT report_code, count(*), sum(hash({_names(columns)})::HUGEINT) "
            f"FROM {table} GROUP BY report_code"
        ).fetchall():
            found.setdefault(code, {})[table] = (rows, int(total))
    return found


def _check_tables(con: Connection) -> None:
    """Refuse a base that lacks a table this code declares. A mechanic's tables are not asked for:
    a mechanic without them is left out, as one with another version's."""
    present = {
        name for (name,) in con.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
        ).fetchall()
    }
    of_mechanics = {table for each in mechanics.MECHANICS for table in each.tables}
    if lacking := sorted(set(declared_tables()) - of_mechanics - present):
        raise StoreError(
            f"The lab's database lacks {', '.join(lacking)}, which this version of wowperf "
            "declares: `wowperf lab load --all` adds what is missing and fills it, offline"
        )


def held_reports(con: Connection) -> tuple[Shared, ...]:
    """Every report the base holds a pull of, ours first, as an export would send it. A report
    with a pull of ours is ours whole: it is our own log."""
    sent = _sent_mechanics(con)
    digests = _report_digests(con)
    reports = []
    for code, ours, pulls, encounters in con.execute(
        "SELECT report_code, bool_or(side = 'ours'), count(*), "
        "list_sort(list_distinct(list(encounter_id))) FROM fights GROUP BY report_code "
        "ORDER BY 2 DESC, 1"
    ).fetchall():
        side: Side = "ours" if ours else "others"
        made_by = {
            each.name: each.version for each in sent if set(each.tables) & set(digests[code])
        }
        digest = _digest([digests[code], made_by])
        reports.append(
            Shared(
                report_code=code, side=side, digest=digest, folder=f"{side}/{code}/{digest}",
                pulls=pulls, encounters=tuple(encounters), mechanics=made_by,
                tables=tuple(sorted(digests[code])),
            )
        )
    return tuple(reports)


def held_board(con: Connection) -> SharedBoard | None:
    """The kill boards' tables as an export would send them, None where they are empty."""
    held = {}
    for table in BOARD_TABLES:
        rows, total = con.execute(
            f"SELECT count(*), sum(hash({_names(declared_tables()[table])})::HUGEINT) FROM {table}"
        ).fetchall()[0]
        if rows:
            held[table] = (rows, int(total))
    if not held:
        return None
    digest = _digest(held)
    return SharedBoard(digest=digest, folder=f"board/{digest}", tables=tuple(sorted(held)))


def is_link(path: Path) -> bool:
    return path.is_symlink() or path.is_junction()


def remove(path: Path, refused: list[BaseException]) -> None:
    """Remove a file or a folder of the lab's, going on past what cannot be removed, whose errors
    are added to `refused`. A link goes alone: what it leads to is not the lab's."""
    try:
        if path.is_junction():
            path.rmdir()
        elif path.is_dir() and not path.is_symlink():
            shutil.rmtree(path, onexc=lambda _function, _path, error: refused.append(error))
        else:
            path.unlink()
    except OSError as error:
        refused.append(error)


def left_unsent(sending: Path) -> bool:
    """Whether the folder an export writes its files in holds any, as one that was killed leaves.
    What a link there leads to is not the lab's."""
    return sending.is_dir() and not is_link(sending) and any(sending.iterdir())


def clear_sending(sending: Path) -> None:
    """Remove the folder an export writes its files in, with all that is left there."""
    refused: list[BaseException] = []
    if sending.exists() or is_link(sending):
        remove(sending, refused)
    if refused:
        why = refused[0].strerror if isinstance(refused[0], OSError) else "unknown"
        raise StoreError(
            f"What an export had left in {sending} could not all be removed ({why}): another "
            "program may have one of its files open. Close it, then run the same command again"
        ) from refused[0]


def _write_files(
    con: Connection, directory: Path, tables: Iterable[str], report_code: str | None
) -> dict[str, Path]:
    """One Parquet file per table, of one report's rows or of every row."""
    files = {}
    for table in tables:
        columns = declared_tables()[table]
        order = [name for name, _ in columns if name in ("fight_id", "seq")]
        path = directory / f"{table}.parquet"
        target = path.as_posix().replace("'", "''")
        # The report's code is a literal: COPY takes no parameter (DuckDB 2.0.1).
        kept = "" if report_code is None else (
            " WHERE report_code = '" + report_code.replace("'", "''") + "'"
        )
        con.execute(
            f"COPY (SELECT {_names(columns)} FROM {table}{kept}"
            f"{' ORDER BY ' + ', '.join(order) if order else ''}) "
            f"TO '{target}' (FORMAT parquet, COMPRESSION zstd)"
        )
        files[path.name] = path
    return files


def _send(
    con: Connection, bucket: Bucket, sending: Path, folder: str, tables: Iterable[str],
    report_code: str | None,
) -> int:
    """Send one folder's files, and say how many bytes they are."""
    sending.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=sending) as directory:
        files = _write_files(con, Path(directory), tables, report_code)
        size = sum(path.stat().st_size for path in files.values())
        bucket.send({f"{folder}/{name}": path for name, path in files.items()})
    return size


def export(
    con: Connection,
    bucket: Bucket,
    sending: Path,
    *,
    only: Collection[str] = (),
    ours_only: bool = False,
    say: Callable[[str], None] = lambda _: None,
    before_sending: Callable[[Manifest], None] = lambda _: None,
    taken_back: Callable[[Manifest], None] = lambda _: None,
) -> tuple[Exported, Manifest]:
    """Send what the base holds and the bucket does not, or holds with other rows.

    The files are written in `sending`, a folder of the export's own, before they go: it is emptied
    first, since an export that was killed leaves there what it was sending.

    `only` keeps to the reports it names. `ours_only` sends nothing of other guilds, and takes
    back what the bucket holds of them, at every schema version. The manifest is written after
    each report's files, so that a reader never sees a night half sent, and an export stopped
    partway goes on from there. A report the base does not hold is left in the bucket: another
    officer may have sent it.

    `before_sending` is given, before the files of a report or of the boards go, all that the
    bucket's manifest names with them: a report's former rows stay beside the ones about to go,
    since they are in the bucket until the sweep at the end. `taken_back` is `withdraw`'s.

    With `ours_only`, a schema version whose manifest cannot be read does not keep our reports
    from being sent, unless it is this one: it is raised once they have gone. Whatever stops the
    export once the kills are out is raised as `SendingStopped`.
    """
    clear_sending(sending)
    try:
        _check_tables(con)
        held = held_reports(con)
        board = None if ours_only or only else held_board(con)
    except duckdb.Error as error:
        raise StoreError(f"The lab's database could not be read: {error}") from error
    # Neither refusal repeats a code: it may be that of another guild's report.
    if unknown := len(set(only) - {report.report_code for report in held}):
        raise StoreError(
            f"{unknown} of the reports named {'is' if unknown == 1 else 'are'} not in the lab's "
            "database: nothing was sent"
        )
    if ours_only and any(r.side == "others" and r.report_code in only for r in held):
        raise StoreError(
            "--ours-only sends nothing of other guilds, and a report named is another guild's: "
            "nothing was sent"
        )
    withdrawn = Withdrawn(0, board=False)
    left: UnreadableManifest | None = None
    if ours_only:
        try:
            withdrawn = withdraw(bucket, taken_back=taken_back)
        except UnreadableManifest as error:
            if SCHEMA_VERSION in error.versions:
                raise
            left = error
    unended = "the export of our reports did not end"
    try:
        manifest = read_manifest(bucket, SCHEMA_VERSION) or _nothing(SCHEMA_VERSION)
    except StoreError as error:
        if ours_only:
            raise SendingStopped(str(error), unended, left) from error
        raise
    top = version_folder(SCHEMA_VERSION)
    there = {report.report_code: report.digest for report in manifest.reports}
    going = [
        report for report in held
        if (not only or report.report_code in only)
        and not (ours_only and report.side == "others")
        and there.get(report.report_code) != report.digest
    ]
    size = 0
    board_sent = False
    try:
        for number, report in enumerate(going, start=1):
            before_sending(
                _dated(manifest.model_copy(update={"reports": (*manifest.reports, report)}))
            )
            size += _send(
                con, bucket, sending, f"{top}/{report.folder}", report.tables, report.report_code
            )
            kept = [
                other for other in manifest.reports if other.report_code != report.report_code
            ]
            manifest = _write_manifest(
                bucket, manifest.model_copy(update={"reports": (*kept, report)})
            )
            say(f"report {number} of {len(going)} sent")
        if board is not None and board != manifest.board:
            naming_it = manifest.model_copy(update={"board": board})
            before_sending(_dated(naming_it))
            size += _send(con, bucket, sending, f"{top}/{board.folder}", board.tables, None)
            manifest = _write_manifest(bucket, naming_it)
            board_sent = True
    except (duckdb.Error, StoreError, OSError) as error:
        local = isinstance(error, duckdb.Error)
        why = f"Writing the export's files failed: {error}" if local else str(error)
        if ours_only:
            raise SendingStopped(why, "our reports were not all sent", left) from error
        if local:
            raise StoreError(why) from error
        raise
    try:
        _sweep(bucket, manifest)
    except StoreError as error:
        if ours_only:
            raise SendingStopped(str(error), unended, left) from error
        raise
    if left is not None:
        raise left
    ours = sum(report.side == "ours" for report in going)
    return Exported(
        ours, len(going) - ours, size, withdrawn.kills, board_sent, withdrawn.board
    ), manifest


def read_theirs(bucket: Bucket) -> Theirs:
    """What the bucket holds of other guilds, at every schema version. It changes nothing, and a
    version whose manifest cannot be read keeps none of the others from being told."""
    held: list[Manifest] = []
    unnamed: list[str] = []

    def read(version: int) -> None:
        manifest = read_manifest(bucket, version) or _nothing(version)
        held.append(manifest)
        unnamed.extend(_unnamed_of_theirs(bucket, manifest))

    unreadable: UnreadableManifest | None = None
    try:
        _each_version(bucket, read)
    except UnreadableManifest as error:
        unreadable = error
    return Theirs(tuple(held), tuple(unnamed), unreadable)


def finish_withdrawal(bucket: Bucket) -> None:
    """Remove what no manifest names of other guilds, at every schema version: the kills an earlier
    withdrawal had already taken out of the manifest when it was stopped, among them."""
    _each_version(
        bucket,
        lambda version: bucket.remove(
            _unnamed_of_theirs(bucket, read_manifest(bucket, version) or _nothing(version))
        ),
    )


def withdraw(
    bucket: Bucket,
    encounter_id: int | None = None,
    *,
    taken_back: Callable[[Manifest], None] = lambda _: None,
) -> Withdrawn:
    """Take the kills of other guilds out of the bucket, at one boss or at all of them, with the
    kill boards' tables, at every schema version it holds.

    A report goes whole, a kill of another boss in it included, and so do the boards: an export
    sends again what the base still holds. The manifest goes first, so that no reader is told of
    a file that has gone, and the same call finishes one that was stopped.

    No file of ours is removed, named or not: a version may have lost its manifest.

    `taken_back` is given what each version's manifest still names, once none of theirs taken back
    is left: not that of a version which could not be read, nor of one where the withdrawal was
    stopped.
    """
    former: list[Manifest] = []

    def take(version: int) -> None:
        manifest = read_manifest(bucket, version) or _nothing(version)
        former.append(manifest)
        going = manifest.theirs(encounter_id)
        if going or manifest.board is not None:
            manifest = _write_manifest(
                bucket,
                manifest.model_copy(
                    update={
                        "reports": tuple(r for r in manifest.reports if r not in going),
                        "board": None,
                    }
                ),
            )
        bucket.remove(_unnamed_of_theirs(bucket, manifest))
        taken_back(manifest)

    _each_version(bucket, take)
    return Withdrawn(
        distinct_kills(former, encounter_id), any(each.board is not None for each in former)
    )

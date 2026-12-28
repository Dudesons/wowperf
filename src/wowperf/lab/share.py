# ABOUTME: Shares the lab's base through the bucket: Parquet files per report, and a manifest.
# ABOUTME: Sends what changed, takes back the kills of other guilds, removes what nothing names.

import hashlib
import json
import re
import tempfile
from collections.abc import Callable, Collection, Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any, NamedTuple

import duckdb
from pydantic import StringConstraints, ValidationError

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


class Shared(Frozen):
    """One report as the bucket holds it. `digest` tells its rows from any other's, and names its
    folder: a report whose rows changed goes in a new one, and no file is ever changed.
    `mechanics` is the version of each mechanic whose tables were sent, which says what columns
    those have; the version that read each pull is a row of `mechanic_pulls`, as in the base.
    `tables` are the tables it has a file for, which are those it has a row in."""

    report_code: str
    side: Side
    digest: str
    folder: Folder
    pulls: int
    encounters: tuple[int, ...]
    mechanics: dict[str, int]
    tables: tuple[str, ...]


class SharedBoard(Frozen):
    """The kill boards' tables as the bucket holds them."""

    digest: str
    folder: Folder
    tables: tuple[str, ...]


class Manifest(Frozen):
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
    """What one export sent, by side, and how many kills of other guilds it took back."""

    ours: int
    others: int
    size: int
    withdrawn: int


def version_folder(version: int) -> str:
    return f"v{version}"


def versions(bucket: Bucket) -> tuple[int, ...]:
    """The schema versions the bucket holds files of, oldest first."""
    found = (re.fullmatch(r"v(\d+)", folder) for folder in bucket.folders())
    return tuple(sorted(int(match[1]) for match in found if match))


def read_manifest(bucket: Bucket, version: int) -> Manifest | None:
    """What the bucket says it holds for a schema version, None where it says nothing."""
    name = f"{version_folder(version)}/{MANIFEST}"
    content = bucket.read(name)
    if content is None:
        return None
    try:
        return Manifest.model_validate_json(content)
    except ValidationError as error:
        raise BucketError(
            f"{name} in the bucket cannot be read: another version of wowperf may have written it"
        ) from error


def _nothing(version: int) -> Manifest:
    """What a version without a manifest holds: files an export stopped at its start had sent."""
    return Manifest(schema_version=version, written_at="")


def _write_manifest(bucket: Bucket, manifest: Manifest) -> Manifest:
    """Write the manifest, dated now. Once it is written, a reader sees what it names."""
    dated = manifest.model_copy(
        update={"written_at": datetime.now(UTC).isoformat(timespec="seconds")}
    )
    bucket.write(
        f"{version_folder(dated.schema_version)}/{MANIFEST}",
        dated.model_dump_json(indent=1).encode("utf-8"),
    )
    return dated


def _sweep(bucket: Bucket, manifest: Manifest) -> None:
    """Remove every file of this version the manifest does not name: a report's former rows, what
    was taken back, and what an export stopped partway had sent."""
    top = version_folder(manifest.schema_version)
    named = {f"{top}/{report.folder}" for report in manifest.reports}
    if manifest.board is not None:
        named.add(f"{top}/{manifest.board.folder}")
    bucket.remove([
        name for name in bucket.names(top)
        if name != f"{top}/{MANIFEST}" and name.rpartition("/")[0] not in named
    ])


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


def held_reports(con: Connection) -> tuple[Shared, ...]:
    """Every report the base holds a pull of, ours first, as an export would send it. A report
    with a pull of ours is ours whole: it is our own log."""
    made_by = {mechanic.name: mechanic.version for mechanic in _sent_mechanics(con)}
    digests = _report_digests(con)
    reports = []
    for code, ours, pulls, encounters in con.execute(
        "SELECT report_code, bool_or(side = 'ours'), count(*), "
        "list_sort(list_distinct(list(encounter_id))) FROM fights GROUP BY report_code "
        "ORDER BY 2 DESC, 1"
    ).fetchall():
        side: Side = "ours" if ours else "others"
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
    con: Connection, bucket: Bucket, folder: str, tables: Iterable[str], report_code: str | None
) -> int:
    """Send one folder's files, and say how many bytes they are."""
    with tempfile.TemporaryDirectory() as directory:
        files = _write_files(con, Path(directory), tables, report_code)
        size = sum(path.stat().st_size for path in files.values())
        bucket.send({f"{folder}/{name}": path for name, path in files.items()})
    return size


def export(
    con: Connection,
    bucket: Bucket,
    *,
    only: Collection[str] = (),
    ours_only: bool = False,
    say: Callable[[str], None] = lambda _: None,
) -> tuple[Exported, Manifest]:
    """Send what the base holds and the bucket does not, or holds with other rows.

    `only` keeps to the reports it names. `ours_only` sends nothing of other guilds, and takes
    back what the bucket holds of them, at every schema version. The manifest is written after
    each report's files, so that a reader never sees a night half sent, and an export stopped
    partway goes on from there. A report the base does not hold is left in the bucket: another
    officer may have sent it.
    """
    try:
        held = held_reports(con)
        board = None if ours_only or only else held_board(con)
    except duckdb.Error as error:
        raise StoreError(f"The lab's database could not be read: {error}") from error
    if unknown := sorted(set(only) - {report.report_code for report in held}):
        raise StoreError(f"The lab's database holds no report {', '.join(unknown)}")
    withdrawn = withdraw(bucket) if ours_only else 0
    manifest = read_manifest(bucket, SCHEMA_VERSION) or _nothing(SCHEMA_VERSION)
    top = version_folder(SCHEMA_VERSION)
    there = {report.report_code: report.digest for report in manifest.reports}
    going = [
        report for report in held
        if (not only or report.report_code in only)
        and not (ours_only and report.side == "others")
        and there.get(report.report_code) != report.digest
    ]
    size = 0
    try:
        for number, report in enumerate(going, start=1):
            size += _send(
                con, bucket, f"{top}/{report.folder}", report.tables, report.report_code
            )
            kept = [
                other for other in manifest.reports if other.report_code != report.report_code
            ]
            manifest = _write_manifest(
                bucket, manifest.model_copy(update={"reports": (*kept, report)})
            )
            say(f"report {number} of {len(going)} sent")
        if board is not None and board != manifest.board:
            size += _send(con, bucket, f"{top}/{board.folder}", board.tables, None)
            manifest = _write_manifest(bucket, manifest.model_copy(update={"board": board}))
    except duckdb.Error as error:
        raise StoreError(f"Writing the export's files failed: {error}") from error
    _sweep(bucket, manifest)
    ours = sum(report.side == "ours" for report in going)
    return Exported(ours, len(going) - ours, size, withdrawn), manifest


def shared_kills(bucket: Bucket, encounter_id: int | None = None) -> int:
    """How many pulls of other guilds the bucket holds, in the reports with a kill of this boss or
    of any, at every schema version it has files of."""
    return sum(
        report.pulls
        for version in versions(bucket)
        if (manifest := read_manifest(bucket, version)) is not None
        for report in manifest.theirs(encounter_id)
    )


def finish_withdrawal(bucket: Bucket) -> None:
    """Remove what no manifest names, at every schema version: the kills an earlier withdrawal had
    already taken out of the manifest when it was stopped, among them."""
    for version in versions(bucket):
        _sweep(bucket, read_manifest(bucket, version) or _nothing(version))


def withdraw(bucket: Bucket, encounter_id: int | None = None) -> int:
    """Take the kills of other guilds out of the bucket, at one boss or at all of them, with the
    kill boards' tables, at every schema version it holds. How many pulls that was.

    A report goes whole, a kill of another boss in it included, and so do the boards: an export
    sends again what the base still holds. The manifest goes first, so that no reader is told of
    a file that has gone, and the same call finishes one that was stopped.
    """
    taken = 0
    for version in versions(bucket):
        manifest = read_manifest(bucket, version) or _nothing(version)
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
        _sweep(bucket, manifest)
        taken += sum(report.pulls for report in going)
    return taken

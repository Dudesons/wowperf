# ABOUTME: Sends the lab's base to the bucket, beside others who send theirs: what it lacks alone.
# ABOUTME: A report never loses what the bucket holds of it, and what was purged does not come back.

import hashlib
import json
import secrets
import tempfile
from collections.abc import Callable, Collection, Iterable, Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, NamedTuple

import duckdb

from wowperf.lab import mechanics
from wowperf.lab.bases import board_view
from wowperf.lab.bucket import Bucket
from wowperf.lab.copies import (
    READ,
    Copy,
    Parts,
    column_names,
    fetched_copy,
    has_all,
    held_copy,
    joined,
    lacked,
    read_later,
    read_parts,
)
from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.mirror import rows_in_files
from wowperf.lab.raw_store import RawStore, Side
from wowperf.lab.share import (
    MANIFEST,
    Manifest,
    Shared,
    SharedBoard,
    change_manifest,
    clear_sending,
    dated,
    read_manifest,
    unnamed,
    version_folder,
)
from wowperf.lab.store import BOARD_TABLES, SCHEMA_VERSION, declared_tables
from wowperf.storage.database import Column, Connection, holds
from wowperf.storage.opening import StoreError

STALE = timedelta(days=1)
"""How much older than the manifest a file it does not name must be before an export removes it:
a younger one may be somebody's, on its way."""

# Whoever sweeps judges by the bucket's dates, and a sender by this machine's clock, of which it
# reads a length of time alone: no matter what day it says. A sweep removes files only once a
# manifest a day younger than them is written, and a sender's own write is then refused, so it
# looks at its clock again before it names them. Half a day is left for a clock that runs slow, or
# is set back while the machine sleeps.
VOID = STALE / 2
"""How long after they began to be sent files that no manifest names yet are taken for gone."""


class HeldBack(NamedTuple):
    """The kills of one boss an export did not send, since they were fetched before a purge."""

    encounter_id: int
    kills: int
    purged_at: datetime


class Split(NamedTuple):
    """A night of ours left alone because each side has something the other lacks, and what brings
    here what the bucket has: `provision` says whether provisioning it does, and `enemies` names
    the pulls whose enemies have to be asked for apart, since that never fetches them."""

    report_code: str
    provision: bool
    enemies: tuple[int, ...]


class Exported(NamedTuple):
    """What one export did. `ours` and `others` count the reports sent of each side, `size` the
    bytes of the files sent, and `board_sent` says whether the kill boards' tables were.

    `fuller` counts the reports left alone because the bucket holds all this base has of them and
    more, `later` the reports and the kill boards left alone because a later wowperf wrote what
    the bucket holds of them, `held_as_ours` those filed here as another guild's that the bucket
    holds as ours, and `split` names those of ours left alone because each side has something the
    other lacks. `held_back` is what a purge keeps out, and `lying` the folders no manifest names
    that are still in the bucket: too young to be removed, or ours."""

    ours: int
    others: int
    size: int
    board_sent: bool = False
    fuller: int = 0
    split: tuple[Split, ...] = ()
    held_back: tuple[HeldBack, ...] = ()
    lying: tuple[str, ...] = ()
    later: int = 0
    held_as_ours: int = 0


def _digest(content: object) -> str:
    return hashlib.sha256(json.dumps(content, sort_keys=True).encode("utf-8")).hexdigest()[:20]


def _own_folder(under: str, digest: str) -> str:
    """A folder no other sending has, the same rows sent by somebody else included."""
    return f"{under}/{digest}{secrets.token_hex(4)}"


def _sent_mechanics(con: Connection) -> tuple[Mechanic[Any, Any], ...]:
    """The mechanics whose tables the base holds as this code declares them. Those another version
    made wait for a load, as `connect` leaves them, and are not sent."""
    return tuple(each for each in mechanics.MECHANICS if holds(con, each.tables))


def _report_tables(sent: Collection[Mechanic[Any, Any]]) -> dict[str, tuple[Column, ...]]:
    """The tables an export sends one report at a time, with their columns."""
    left_out = {
        table for each in mechanics.MECHANICS if each not in sent for table in each.tables
    }
    return {
        table: columns for table, columns in declared_tables().items()
        if table not in BOARD_TABLES and table not in left_out
    }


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


Weights = dict[str, tuple[int, int]]
"""Each table with a row: how many, and the sum of their hashes, which their order does not
move."""


def _weighed(con: Connection, rows: Mapping[str, str]) -> Weights:
    found = {}
    for table, query in rows.items():
        count, total = con.execute(
            f"SELECT count(*), sum(hash({column_names(declared_tables()[table])})::HUGEINT) "
            f"FROM ({query})"
        ).fetchall()[0]
        if count:
            found[table] = (count, int(total))
    return found


def _shared(
    report_code: str, side: Side, pulls: int, encounters: Iterable[int], weights: Weights,
    sent: Iterable[Mechanic[Any, Any]],
) -> Shared:
    """A report as the manifest would name it. Its folder is given as it is sent."""
    made_by = {each.name: each.version for each in sent if set(each.tables) & set(weights)}
    digest = _digest([weights, made_by])
    return Shared(
        report_code=report_code, side=side, digest=digest, folder=f"{side}/{report_code}/{digest}",
        pulls=pulls, encounters=tuple(encounters), mechanics=made_by,
        tables=tuple(sorted(weights)),
    )


def held_reports(con: Connection) -> tuple[Shared, ...]:
    """Every report the base holds a pull of, ours first, as an export would send it whole. A
    report with a pull of ours is ours whole: it is our own log."""
    sent = _sent_mechanics(con)
    weights: dict[str, Weights] = {}
    for table, columns in _report_tables(sent).items():
        for code, rows, total in con.execute(
            f"SELECT report_code, count(*), sum(hash({column_names(columns)})::HUGEINT) "
            f"FROM {table} GROUP BY report_code"
        ).fetchall():
            weights.setdefault(code, {})[table] = (rows, int(total))
    return tuple(
        _shared(code, "ours" if ours else "others", pulls, encounters, weights[code], sent)
        for code, ours, pulls, encounters in con.execute(
            "SELECT report_code, bool_or(side = 'ours'), count(*), "
            "list_sort(list_distinct(list(encounter_id))) FROM fights GROUP BY report_code "
            "ORDER BY 2 DESC, 1"
        ).fetchall()
    )


class _Offer(NamedTuple):
    """What is to be sent in a report's place, or in the boards', and the rows of each table."""

    named: Shared | SharedBoard
    rows: Mapping[str, str]


OF_THE_ENEMIES = frozenset({"enemy_positions", "enemy_buff_pulls"})
"""The tables that say what provisioning a pull already here does not fetch (`ON_DEMAND`,
`provision.py`), and `lab enemies` does."""


def _split(report_code: str, here: Parts, there: Parts) -> Split:
    """What brings here what the bucket's copy of a night has and this one lacks. A pull that is
    not here is provisioned first, which brings the places of its enemies and not their buffs."""
    lacking = lacked(here, there)
    return Split(
        report_code,
        any(tables - OF_THE_ENEMIES for tables in lacking.values()),
        tuple(sorted(
            fight_id for fight_id, tables in lacking.items()
            if "enemy_buff_pulls" in tables or (fight_id in here and "enemy_positions" in tables)
        )),
    )


class _Sending:
    """One export: what it reads, what it has sent, and what it found it should not send."""

    def __init__(
        self, con: Connection, bucket: Bucket, folder: Path, raw: RawStore,
        before_sending: Callable[[Manifest], None],
    ) -> None:
        self._con, self._bucket, self._folder, self._raw = con, bucket, folder, raw
        self._before_sending = before_sending
        self._mechanics = _sent_mechanics(con)
        self._tables = _report_tables(self._mechanics)
        self._top = version_folder(SCHEMA_VERSION)
        self.size = 0
        self.fuller: set[str] = set()
        self.split: dict[str, Split] = {}
        self.later: set[str] = set()
        self.held_as_ours: set[str] = set()
        self.later_board = False
        self.held_back: dict[tuple[str, int], tuple[int, datetime]] = {}
        # The folders this export sent or took the name of, which are its own to remove.
        self._own: set[str] = set()

    def report(self, report: Shared) -> bool:
        """Send one report where the bucket lacks something of it, and say whether it was."""

        def offer(manifest: Manifest) -> _Offer | None:
            self.fuller.discard(report.report_code)
            self.split.pop(report.report_code, None)
            self.later.discard(report.report_code)
            self.held_as_ours.discard(report.report_code)
            there = manifest.report(report.report_code)
            if there is not None and there.digest == report.digest:
                return None
            return self._offer(report, there, manifest)

        return self._settle(
            offer, lambda manifest: manifest.report(report.report_code),
            f"{report.side}/{report.report_code}",
        )

    def board(self, board: SharedBoard) -> bool:
        """Send the kill boards' tables where the bucket lacks something of them."""

        def offer(manifest: Manifest) -> _Offer | None:
            self.later_board = False
            if manifest.board is not None and manifest.board.digest == board.digest:
                return None
            return self._board_offer(manifest)

        return self._settle(offer, lambda manifest: manifest.board, "board")

    def _settle(
        self, offer: Callable[[Manifest], _Offer | None],
        held: Callable[[Manifest], Shared | SharedBoard | None], under: str,
    ) -> bool:
        """Decide, send and name, until the bucket takes the manifest. What was sent is named
        again only where what the bucket holds in its place has not changed, nor what was purged,
        nor `cleared`: files sent before that may be gone, so they are sent again under another
        name. So are those sent more than `VOID` before, as by a machine that slept since: an
        export of somebody else may have swept them."""
        sent: Shared | SharedBoard | None = None
        sent_at = datetime.now(UTC)
        decided: object = None

        def change(manifest: Manifest) -> Manifest | None:
            nonlocal sent, sent_at, decided
            there = held(manifest)
            now = (there, manifest.withdrawn, manifest.cleared)
            if sent is None or decided != now or datetime.now(UTC) - sent_at > VOID:
                sent, decided = None, now
                wanted = offer(manifest)
                if wanted is None:
                    return None
                sent = wanted.named.model_copy(
                    update={"folder": _own_folder(under, wanted.named.digest)}
                )
                sent_at = datetime.now(UTC)
                self._send(manifest, sent, wanted.rows)
            return _naming(manifest, sent)

        written = change_manifest(self._bucket, SCHEMA_VERSION, change)
        # Read from what `change` last set: mypy narrows it to its first value.
        last: Any = sent
        if last is None or last != held(written):
            return False
        former: Any = decided
        if former[0] is not None:
            self._own.add(former[0].folder)
        return True

    def _send(
        self, manifest: Manifest, named: Shared | SharedBoard, rows: Mapping[str, str]
    ) -> None:
        """Write the files and send them, once `before_sending` has been told."""
        beside = manifest.model_copy(
            update={"reports": (*manifest.reports, named)} if isinstance(named, Shared)
            else {"board": named}
        )
        self._before_sending(dated(beside))
        self._own.add(named.folder)
        self._folder.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self._folder) as directory:
            files = {}
            for table in named.tables:
                order = [
                    name for name, _ in declared_tables()[table] if name in ("fight_id", "seq")
                ]
                path = Path(directory) / f"{table}.parquet"
                target = path.as_posix().replace("'", "''")
                self._con.execute(
                    f"COPY (SELECT * FROM ({rows[table]})"
                    f"{' ORDER BY ' + ', '.join(order) if order else ''}) "
                    f"TO '{target}' (FORMAT parquet, COMPRESSION zstd)"
                )
                files[f"{self._top}/{named.folder}/{path.name}"] = path
            size = sum(path.stat().st_size for path in files.values())
            self._bucket.send(files)
        self.size += size

    def _fetch(self, root: Path, folder: str, tables: Iterable[str]) -> None:
        (root / folder).mkdir(parents=True, exist_ok=True)
        self._bucket.fetch({
            f"{self._top}/{folder}/{table}.parquet": root / folder / f"{table}.parquet"
            for table in tables
        })

    def _fetched(self, report: Shared, tables: Iterable[str]) -> Copy:
        """The bucket's copy of a report, over the tables named that it has a file for. Its files
        stay in the export's folder until it ends."""
        wanted = [table for table in tables if table in report.tables]
        root = self._folder / "there"
        self._fetch(root, report.folder, wanted)
        return fetched_copy(root, report, wanted)

    def _offer(
        self, report: Shared, there: Shared | None, manifest: Manifest
    ) -> _Offer | None:
        """What to send of a report whose rows are not the bucket's, None where nothing is."""
        code = report.report_code
        if there is not None and there.side == "ours" and report.side == "others":
            self.held_as_ours.add(code)
            return None
        out = self._purged(report, manifest)
        if len(out) == report.pulls:
            return None
        here = held_copy(code, self._tables, {each.name for each in self._mechanics}, out)
        if there is None:
            return _Offer(self._described(report, here) if out else report, here.rows)
        if self._written_later(there):
            self.later.add(code)
            return None
        copy = self._fetched(there, READ if report.side == "ours" else there.tables)
        parts_there = read_parts(self._con, copy, every=True)
        if read_later(parts_there):
            self.later.add(code)
            return None
        if there.side != report.side:
            return _Offer(report, here.rows)
        parts_here = read_parts(self._con, here)
        if report.side == "ours":
            # The bucket's copy would be replaced, so every part it reads counts.
            if has_all(parts_here, parts_there):
                return _Offer(report, here.rows)
            if has_all(parts_there, parts_here):
                self.fuller.add(code)
            else:
                self.split[code] = _split(code, parts_here, parts_there)
            return None
        both = joined(here, copy, parts_here, read_parts(self._con, copy))
        named = self._described(report, both)
        return None if named.digest == there.digest else _Offer(named, both.rows)

    @staticmethod
    def _written_later(there: Shared) -> bool:
        """Whether the manifest says that a later wowperf wrote the bucket's copy, with a later
        mechanic or a table this code does not declare: what it holds would be lost to a copy made
        here. A part of it a later version read, as the bands of the buffs, is told by its rows
        alone (`read_later`)."""
        known = {each.name: each.version for each in mechanics.MECHANICS}
        return any(
            version > known.get(name, 0) for name, version in there.mechanics.items()
        ) or bool(set(there.tables) - set(declared_tables()))

    def _described(self, report: Shared, copy: Copy) -> Shared:
        """A report as the manifest would name this copy of it, with the version of each mechanic
        the copy gives, those of the bucket's own rows included: a reader is told by it which
        tables to read, and leaves out one that has no version."""
        pulls, encounters = self._con.execute(
            "SELECT count(*), list_sort(list_distinct(list(encounter_id))) "
            f"FROM ({copy.rows['fights']})"
        ).fetchall()[0]
        return _shared(
            report.report_code, report.side, pulls, encounters,
            _weighed(self._con, copy.rows),
            [each for each in mechanics.MECHANICS if each.name in copy.mechanics],
        )

    def _purged(self, report: Shared, manifest: Manifest) -> set[int]:
        """The pulls of another guild's report that a purge keeps out: those of a boss that was
        purged, fetched before that or on no known day."""
        out: set[int] = set()
        if report.side == "ours":
            return out
        for boss in report.encounters:
            self.held_back.pop((report.report_code, boss), None)
            moment = manifest.purged_at(boss)
            if moment is None:
                continue
            kills = {
                fight_id for (fight_id,) in self._con.execute(
                    "SELECT fight_id FROM fights WHERE report_code = ? AND encounter_id = ?",
                    [report.report_code, boss],
                ).fetchall()
                if not self._raw.fetched_since(report.report_code, fight_id, moment)
            }
            if kills:
                self.held_back[(report.report_code, boss)] = (len(kills), moment)
            out |= kills
        return out

    def _board_offer(self, manifest: Manifest) -> _Offer | None:
        """The kill boards' tables, the bucket's and the local ones as one, without what a purge
        keeps out. Those a later wowperf wrote, with a table this code does not declare, are left
        alone."""
        there = manifest.board
        if there is not None and set(there.tables) - set(BOARD_TABLES):
            self.later_board = True
            return None
        out = [
            boss for (boss,) in self._con.execute(" UNION ".join(
                f"SELECT encounter_id FROM {table}" for table in BOARD_TABLES
            )).fetchall()
            if (moment := manifest.purged_at(boss)) is not None
            and not self._raw.drawn_since(boss, moment)
        ]
        root = self._folder / "there"
        if there is not None:
            self._fetch(root, there.folder, there.tables)
        rows = {}
        for table in BOARD_TABLES:
            columns = declared_tables()[table]
            kept = f" WHERE encounter_id NOT IN ({', '.join(map(str, out))})" if out else ""
            both = f"SELECT {column_names(columns)}, 1 AS priority FROM {table}{kept}"
            if there is not None and table in there.tables:
                file = (root / there.folder / f"{table}.parquet").as_posix()
                both += f" UNION ALL SELECT *, 0 FROM ({rows_in_files(columns, [file])})"
            rows[table] = f"SELECT {column_names(columns)} FROM ({board_view(table, both)})"
        named = _described_board(_weighed(self._con, rows))
        if named is None or (there is not None and named.digest == there.digest):
            return None
        return _Offer(named, rows)

    def sweep(self) -> tuple[Manifest, tuple[str, ...]]:
        """Remove the files no manifest names that are this export's own, sent and not named or
        named before it took their place, and those a day older than the manifest. The reports
        filed as ours it names nowhere stay: a manifest that was lost may have named them. Gives
        the manifest back, and the folders it does not name that stay."""
        dates = self._bucket.dates(self._top)
        manifest = read_manifest(self._bucket, SCHEMA_VERSION) or Manifest(
            schema_version=SCHEMA_VERSION, written_at=""
        )
        written = dates.get(f"{self._top}/{MANIFEST}")
        ours = f"{self._top}/ours/"
        known = tuple(f"{ours}{report.report_code}/" for report in manifest.reports)
        own = {f"{self._top}/{folder}" for folder in self._own}
        lying = unnamed(dates, manifest)
        going = [
            name for name in lying
            if name.rpartition("/")[0] in own or (
                written is not None and written - dates[name] > STALE
                and (not name.startswith(ours) or name.startswith(known))
            )
        ]
        self._bucket.remove(going)
        stay = {name.rpartition("/")[0] for name in set(lying) - set(going)}
        return manifest, tuple(sorted(folder.removeprefix(f"{self._top}/") for folder in stay))


def _naming(manifest: Manifest, named: Shared | SharedBoard) -> Manifest:
    """The manifest with this report in the place of its former self, or these boards."""
    if isinstance(named, SharedBoard):
        return manifest.model_copy(update={"board": named})
    kept = [each for each in manifest.reports if each.report_code != named.report_code]
    return manifest.model_copy(update={"reports": (*kept, named)})


def _described_board(weights: Weights) -> SharedBoard | None:
    if not weights:
        return None
    digest = _digest(weights)
    return SharedBoard(digest=digest, folder=f"board/{digest}", tables=tuple(sorted(weights)))


def held_board(con: Connection) -> SharedBoard | None:
    """The kill boards' tables as the base holds them, None where they are empty."""
    return _described_board(_weighed(con, {
        table: f"SELECT {column_names(declared_tables()[table])} FROM {table}"
        for table in BOARD_TABLES
    }))


def _held_back(found: Mapping[tuple[str, int], tuple[int, datetime]]) -> tuple[HeldBack, ...]:
    bosses: dict[int, HeldBack] = {}
    for (_, boss), (kills, moment) in sorted(found.items()):
        former = bosses.get(boss, HeldBack(boss, 0, moment))
        bosses[boss] = HeldBack(boss, former.kills + kills, max(former.purged_at, moment))
    return tuple(bosses.values())


def export(
    con: Connection,
    bucket: Bucket,
    sending: Path,
    raw: RawStore,
    *,
    only: Collection[str] = (),
    ours_only: bool = False,
    say: Callable[[str], None] = lambda _: None,
    before_sending: Callable[[Manifest], None] = lambda _: None,
) -> tuple[Exported, Manifest]:
    """Send what the base holds and the bucket does not, while others may be sending too.

    The files are written in `sending`, a folder of the export's own, before they go: it is emptied
    first, since an export that was killed leaves there what it was sending. `raw` is the raw
    store, which says when each kill and each draw was fetched.

    `only` keeps to the reports it names, and `ours_only` to our own. The manifest is written after
    each report's files, so that a reader never sees a night half sent, and an export stopped
    partway goes on from there. A report the base does not hold is left in the bucket: another
    officer may have sent it. A night of ours takes the bucket's place only where nothing of it is
    lost, and the two copies of another guild's report are sent as one.

    `before_sending` is given, before the files of a report or of the boards go, all that the
    bucket's manifest names with them: a report's former rows stay beside the ones about to go,
    since they are in the bucket until the sweep at the end.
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
    manifest = read_manifest(bucket, SCHEMA_VERSION)
    there = {} if manifest is None else {each.report_code: each.digest for each in manifest.reports}
    going = [
        report for report in held
        if (not only or report.report_code in only)
        and not (ours_only and report.side == "others")
        and there.get(report.report_code) != report.digest
    ]
    run = _Sending(con, bucket, sending, raw, before_sending)
    sent: dict[Side, int] = {"ours": 0, "others": 0}
    try:
        for number, report in enumerate(going, start=1):
            sent[report.side] += run.report(report)
            say(f"report {number} of {len(going)} done")
        board_sent = board is not None and run.board(board)
    except duckdb.Error as error:
        raise StoreError(f"Writing the export's files failed: {error}") from error
    finally:
        clear_sending(sending)
    left, lying = run.sweep()
    return Exported(
        sent["ours"], sent["others"], run.size, board_sent, len(run.fuller),
        tuple(run.split[code] for code in sorted(run.split)), _held_back(run.held_back), lying,
        len(run.later) + run.later_board, len(run.held_as_ours),
    ), left

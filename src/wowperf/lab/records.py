# ABOUTME: What this machine sent to the bucket, one manifest per version, and the purges it began.
# ABOUTME: A purge that the bucket stops, or that cannot reach it, has nothing else to go by.

import re
from collections.abc import Callable, Collection
from pathlib import Path
from typing import NamedTuple

from wowperf.adapters.cache.disk import write_atomically
from wowperf.lab.share import (
    Manifest,
    Shared,
    UnreadableManifest,
    distinct_kills,
    parse_manifest,
    version_folder,
)
from wowperf.storage.opening import StoreError

SHARED = "shared"
"""The folder of the records and of the notes of a purge, under `--data-dir`."""


class UnwritableRecord(StoreError):
    """A record the disk refused to change: it says what it said before. The message names it."""


class UnwritableNote(StoreError):
    """A note of a purge the disk refused to write or to remove. The message names it."""


class Recorded(NamedTuple):
    """Every record there is, oldest schema version first, and why each of the others could not
    be read: what those say was sent is not counted."""

    manifests: tuple[Manifest, ...]
    unreadable: tuple[UnreadableManifest, ...]

    def kills(self, encounter_id: int | None = None) -> int:
        """How many kills of other guilds the records name, at this boss or at any."""
        return distinct_kills(self.manifests, encounter_id)

    @property
    def board(self) -> bool:
        """Whether a record says that kill boards' tables were sent."""
        return any(manifest.board is not None for manifest in self.manifests)


class Records:
    """One file per schema version, `shared/v<N>.json`: a manifest that names at least every
    report this machine left in the bucket, with each set of rows it left of one. It never says
    too little: it is widened before a file goes, and says less only once the bucket has been
    swept. It may say too much, as after an export that was stopped.

    Of the kill boards it says whether any are there, and not each folder of them: until a sweep,
    those of an earlier sending may lie beside the ones it names.

    A record does not say which bucket it is of. Whoever exports to two of them, one after the
    other, has that of the last alone.
    """

    def __init__(self, data_dir: Path) -> None:
        self._folder = data_dir / SHARED

    def path(self, version: int) -> Path:
        """The file that holds a schema version's record, or would."""
        return self._folder / f"{version_folder(version)}.json"

    def read(self, version: int) -> Manifest | None:
        """What was sent at a schema version, None where nothing was, or an `UnreadableManifest`
        that names the file."""
        path = self.path(version)
        try:
            content = path.read_bytes()
        except FileNotFoundError:
            return None
        except OSError as error:
            raise UnreadableManifest(
                f"{path} cannot be read ({error.strerror})", (version,)
            ) from error
        return parse_manifest(content, str(path), version)

    def check(self, version: int) -> None:
        """Refuse a record nothing can be added to, with what to do about it, before an export."""
        try:
            self.read(version)
        except UnreadableManifest as error:
            raise UnreadableManifest(
                f"Nothing was sent: {error}. It says what this machine has left in the bucket. "
                "Unless a later wowperf wrote it, move it away, then run `wowperf lab export` to "
                "its end, which makes it again from what the bucket holds",
                error.versions,
            ) from error

    def read_all(self) -> Recorded:
        """Every schema version's record."""
        found = (re.fullmatch(r"v(\d+)\.json", path.name) for path in self._folder.glob("v*.json"))
        manifests, unreadable = [], []
        for version in sorted({int(match[1]) for match in found if match}):
            try:
                if (manifest := self.read(version)) is not None:
                    manifests.append(manifest)
            except UnreadableManifest as error:
                unreadable.append(error)
        return Recorded(tuple(manifests), tuple(unreadable))

    def widen(self, coming: Manifest) -> None:
        """Add to its version's record what is about to be sent. All the record said stays: a
        report's former rows are in the bucket until a sweep that is not done yet. The kill boards
        about to go take the place of the former ones, which may be there still: the record says
        whether boards are there, not each folder of them."""
        former = self.read(coming.schema_version)
        if former is not None:
            named = {report.folder for report in coming.reports}
            still = tuple(report for report in former.reports if report.folder not in named)
            coming = coming.model_copy(update={
                "reports": (*coming.reports, *still), "board": coming.board or former.board,
            })
        self._write(coming)

    def replace(self, left: Manifest, lying: Collection[str] = ()) -> None:
        """Make its version's record say what the bucket holds once an export has swept it: what
        the manifest names, and what the record named whose folder is in `lying`, those the sweep
        left though no manifest names them."""
        self._bring_down(left, lambda report: report.folder in lying, lying)

    def take_back(self, left: Manifest) -> None:
        """Make its version's record say what a withdrawal left in the bucket: what the manifest
        names, and every report of ours the record named, since a withdrawal removes no file of
        ours, named or not."""
        named = {report.folder for report in left.reports}
        self._bring_down(
            left, lambda report: report.side == "ours" and report.folder not in named
        )

    def _bring_down(
        self, left: Manifest, stays: Callable[[Shared], bool], lying: Collection[str] = ()
    ) -> None:
        """Write what the manifest names, and the reports the record named that `stays` says are
        there still, the kill boards too where their folder is in `lying`. A record that cannot be
        read is not written over."""
        former = self.read(left.schema_version)
        still: tuple[Shared, ...] = ()
        board = left.board
        if former is not None:
            still = tuple(report for report in former.reports if stays(report))
            if board is None and former.board is not None and former.board.folder in lying:
                board = former.board
        self._write(left.model_copy(update={"reports": (*left.reports, *still), "board": board}))

    def _write(self, manifest: Manifest) -> None:
        path = self.path(manifest.schema_version)
        try:
            self._folder.mkdir(parents=True, exist_ok=True)
            write_atomically(path, manifest.model_dump_json(indent=1))
        except OSError as error:
            raise UnwritableRecord(f"{path} could not be written ({error.strerror})") from error


class Noted(NamedTuple):
    """The purges of the bucket started on this machine and not known to have ended, each by its
    boss, None being one of every boss, and why they could not be read, None where they were."""

    bosses: frozenset[int | None]
    unreadable: str | None

    def covers(self, encounter_id: int) -> bool:
        """Whether one of them is at this boss, or at every one."""
        return bool(self.bosses & {encounter_id, None})


class PurgeNotes:
    """One file per purge under way, `shared/purge-<boss>.txt`, or `purge-all.txt` for every boss.

    A purge removes what tells its boss: this machine's kills, then those the manifests name. One
    the bucket stops would have the same command refuse the boss, and the versions it had not come
    to would never remember it. So it is noted before anything goes, until the bucket has been
    through whole. The name says it all: several purges can be under way, each with a file nobody
    else writes, and what the file holds is for whoever opens it. No report and no guild is there.

    As a record, a note does not say which bucket it is of.
    """

    def __init__(self, data_dir: Path) -> None:
        self._folder = data_dir / SHARED

    def _path(self, encounter_id: int | None) -> Path:
        return self._folder / f"purge-{'all' if encounter_id is None else encounter_id}.txt"

    def read(self) -> Noted:
        """The purges under way. Nothing is raised: a purge goes on without them."""
        try:
            names = [path.name for path in self._folder.iterdir()]
        except FileNotFoundError:
            names = []
        except OSError as error:
            return Noted(frozenset(), f"{self._folder} cannot be read ({error.strerror})")
        found = (re.fullmatch(r"purge-(\d+|all)\.txt", name) for name in names)
        return Noted(
            frozenset(None if match[1] == "all" else int(match[1]) for match in found if match),
            None,
        )

    def start(self, encounter_id: int | None) -> None:
        """Note a purge, whole or not at all. One already noted is left as it is."""
        path = self._path(encounter_id)
        at = "every boss" if encounter_id is None else f"boss {encounter_id}"
        try:
            if path.is_file():
                return
            self._folder.mkdir(parents=True, exist_ok=True)
            write_atomically(
                path, f"A purge of other guilds' kills at {at} was started here, and the bucket "
                "has not been through it whole. The same purge removes this file at its end.\n"
            )
        except OSError as error:
            raise UnwritableNote(f"{path} could not be written ({error.strerror})") from error

    def end(self, encounter_id: int | None) -> None:
        """Take away the note of a purge that went through every version of the bucket. One of
        every boss ends those at one boss too: each version now remembers them all as purged.
        Where they cannot be listed, its own goes all the same, and the others are said to stay."""
        noted = Noted(frozenset(), None) if encounter_id is not None else self.read()
        ended = {encounter_id, *noted.bosses}
        refused: list[OSError] = []
        stay = []
        for path in map(self._path, ended):
            try:
                path.unlink(missing_ok=True)
            except OSError as error:
                refused.append(error)
                stay.append(str(path))
        if refused:
            raise UnwritableNote(
                f"{' and '.join(sorted(stay))} could not be removed ({refused[0].strerror})"
            ) from refused[0]
        if noted.unreadable is not None:
            raise UnwritableNote(
                f"{noted.unreadable}, and the note of a purge at one boss may be there still"
            )

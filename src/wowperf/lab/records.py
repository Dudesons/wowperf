# ABOUTME: What this machine sent to the bucket, kept beside the base: one manifest per version.
# ABOUTME: A purge that cannot reach the bucket has nothing else to say what is left there.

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
from wowperf.lab.store import StoreError

SHARED = "shared"
"""The records' folder, under `--data-dir`."""


class UnwritableRecord(StoreError):
    """A record the disk refused to change: it says what it said before. The message names it."""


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

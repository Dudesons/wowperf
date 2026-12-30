# ABOUTME: What the bucket holds of the lab's base: a manifest per schema version, and its changes.
# ABOUTME: Changes it one writer after the other, and takes back the kills of other guilds.

import random
import re
import shutil
import time
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, NamedTuple

from pydantic import ConfigDict, StringConstraints, ValidationError

from wowperf.domain.base import Frozen
from wowperf.lab.bucket import Bucket, BucketError, FileGone
from wowperf.lab.raw_store import Side
from wowperf.lab.store import SCHEMA_VERSION
from wowperf.storage.opening import StoreError

MANIFEST = "manifest.json"
Folder = Annotated[str, StringConstraints(pattern=r"^(ours|others|board)(/[A-Za-z0-9]+)+$")]
"""A folder under a version's: it becomes a path on an officer's machine, so its shape is held."""
Table = Annotated[str, StringConstraints(pattern=r"^[a-z_]+$")]
"""A table's name, held to its shape for the same reason: it names a file."""

TRIES = 30
"""How many times a change of the manifest is decided again before it is given up."""
WAIT = 1.0
"""How long, in seconds, a sender whose write was refused waits at most before the next try."""


class UnreadableManifest(BucketError):
    """A manifest this code cannot go by, so that nothing of its schema version is touched."""

    def __init__(self, message: str, versions: tuple[int, ...]) -> None:
        super().__init__(message)
        self.versions = versions


class _Written(Frozen):
    """A part of the manifest. A field this code does not know is refused: dropped, it would
    be lost at the next write."""

    model_config = ConfigDict(extra="forbid")


class Shared(_Written):
    """One report as the bucket holds it. `digest` tells its rows from any other's. Each sending of
    it has a folder of its own, named by the digest and a random part: no file is ever changed, and
    nobody's files are another's to remove.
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


class Purged(_Written):
    """The last purge of the kills of other guilds at one boss, or at every one where
    `encounter_id` is None. What was fetched before it is not sent again."""

    encounter_id: int | None
    at: datetime


class Manifest(_Written):
    """What the bucket holds for one schema version. A file it does not name is not there.

    `cleared` is when somebody was last about to remove the files of other guilds it did not name,
    whatever their age: what was sent before that and is not named yet may be gone."""

    schema_version: int
    written_at: str
    reports: tuple[Shared, ...] = ()
    board: SharedBoard | None = None
    withdrawn: tuple[Purged, ...] = ()
    cleared: datetime | None = None

    def purged_at(self, encounter_id: int) -> datetime | None:
        """When the kills of other guilds at this boss were last purged, None where never."""
        return max(
            (each.at for each in self.withdrawn if each.encounter_id in (None, encounter_id)),
            default=None,
        )

    def report(self, report_code: str) -> Shared | None:
        return next((each for each in self.reports if each.report_code == report_code), None)

    def theirs(self, encounter_id: int | None = None) -> tuple[Shared, ...]:
        """The reports of other guilds that hold a kill of this boss, or of any."""
        return tuple(
            report for report in self.reports
            if report.side == "others"
            and (encounter_id is None or encounter_id in report.encounters)
        )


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


def _each_version(
    bucket: Bucket, act: Callable[[int], None], also: int | None = None
) -> None:
    """Do `act` for every schema version the bucket holds files of, and for `also`. One whose
    manifest cannot be read is left as it is, and so is a folder whose number is written otherwise,
    as `v010/`, where no file would be looked for: all of them are named once the others are done.
    A bucket that refuses or does not answer stops it at once."""
    left: list[UnreadableManifest] = []
    folders = _version_folders(bucket)
    if also is not None and (also, version_folder(also)) not in folders:
        folders = sorted([*folders, (also, version_folder(also))])
    for version, folder in folders:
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


def _first_manifest(bucket: Bucket, version: int) -> Manifest:
    """What the first manifest of a version starts from: nothing but the purges those of the other
    versions remember, where they can be read. The later ones too: a version removed by hand and
    sent again had them."""
    purges: dict[int | None, Purged] = {}
    for other in versions(bucket):
        try:
            manifest = read_manifest(bucket, other) or _nothing(other)
        except UnreadableManifest:
            continue
        for each in manifest.withdrawn:
            former = purges.get(each.encounter_id)
            purges[each.encounter_id] = each if former is None else max(
                each, former, key=lambda purge: purge.at
            )
    return _nothing(version).model_copy(update={"withdrawn": tuple(purges.values())})


def dated(manifest: Manifest) -> Manifest:
    return manifest.model_copy(
        update={"written_at": datetime.now(UTC).isoformat(timespec="seconds")}
    )


def change_manifest(
    bucket: Bucket, version: int, change: Callable[[Manifest], Manifest | None]
) -> Manifest:
    """Change a version's manifest, and give it back as it then stands.

    `change` is given the manifest just read, and gives back the one to write, or None to leave it.
    The bucket takes the write only where nobody has written since: otherwise `change` is asked
    again with what is there, so it decides afresh each time and may be asked several times. It is
    asked again too where a file it read has gone because somebody has replaced it since.
    """
    name = f"{version_folder(version)}/{MANIFEST}"
    for _ in range(TRIES):
        read = bucket.read_tagged(name)
        content, tag = (None, None) if read is None else read
        former = (
            _first_manifest(bucket, version) if content is None
            else parse_manifest(content, f"{name} in the bucket", version)
        )
        try:
            changed = change(former)
        except FileGone:
            if bucket.read_tagged(name) == read:
                raise
            continue
        if changed is None:
            return former
        written = dated(changed)
        going = written.model_dump_json(indent=1).encode("utf-8")
        # A write that landed and whose answer was lost was sent again, and refused by itself.
        if bucket.write_over(name, going, tag) or bucket.read(name) == going:
            return written
        time.sleep(random.uniform(0, WAIT))
    raise BucketError(
        f"The bucket's manifest was changed by others {TRIES} times while this was being written: "
        "somebody else is sending. Run the same command again"
    )


def unnamed(files: Iterable[str], manifest: Manifest) -> list[str]:
    """Those of these files of this version the manifest does not name: a report's former rows,
    what was taken back, what an export stopped partway had sent, and what one is sending."""
    top = version_folder(manifest.schema_version)
    named = {f"{top}/{report.folder}" for report in manifest.reports}
    if manifest.board is not None:
        named.add(f"{top}/{manifest.board.folder}")
    return [
        name for name in files
        if name != f"{top}/{MANIFEST}" and name.rpartition("/")[0] not in named
    ]


def _unnamed_of_theirs(files: Iterable[str], manifest: Manifest) -> list[str]:
    """Those of these files that are of other guilds, or of the kill boards, and that this
    version's manifest does not name."""
    top = version_folder(manifest.schema_version)
    return [
        name for name in unnamed(files, manifest)
        if name.startswith((f"{top}/others/", f"{top}/board/"))
    ]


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


def read_theirs(bucket: Bucket) -> Theirs:
    """What the bucket holds of other guilds, at every schema version. It changes nothing, and a
    version whose manifest cannot be read keeps none of the others from being told."""
    held: list[Manifest] = []
    lying: list[str] = []

    def read(version: int) -> None:
        manifest = read_manifest(bucket, version) or _nothing(version)
        held.append(manifest)
        lying.extend(_unnamed_of_theirs(bucket.names(version_folder(version)), manifest))

    unreadable: UnreadableManifest | None = None
    try:
        _each_version(bucket, read)
    except UnreadableManifest as error:
        unreadable = error
    return Theirs(tuple(held), tuple(lying), unreadable)


def _clear(
    bucket: Bucket, version: int, change: Callable[[Manifest, list[str]], Manifest | None]
) -> Manifest:
    """Change a version's manifest, `change` being given its files too, then remove the files of
    other guilds that were there before and that it does not name, whatever their age. Whoever is
    sending finds `cleared` changed, and sends again: what is sent after the files were listed is
    not touched."""
    there: list[str] = []

    def clear(manifest: Manifest) -> Manifest | None:
        there[:] = bucket.names(version_folder(version))
        changed = change(manifest, there)
        if changed is None:
            there.clear()
            return None
        return changed.model_copy(update={"cleared": datetime.now(UTC)})

    written = change_manifest(bucket, version, clear)
    bucket.remove(_unnamed_of_theirs(there, written))
    return written


def finish_withdrawal(bucket: Bucket) -> None:
    """Remove what no manifest names of other guilds, at every schema version: the kills an earlier
    withdrawal had already taken out of the manifest when it was stopped, among them."""

    def finish(version: int) -> None:
        def change(manifest: Manifest, there: list[str]) -> Manifest | None:
            return manifest if _unnamed_of_theirs(there, manifest) else None

        _clear(bucket, version, change)

    _each_version(bucket, finish)


def withdraw(
    bucket: Bucket,
    encounter_id: int | None = None,
    *,
    taken_back: Callable[[Manifest], None] = lambda _: None,
) -> Withdrawn:
    """Take the kills of other guilds out of the bucket, at one boss or at all of them, with the
    kill boards' tables, at every schema version it holds, and write in each version's manifest
    that they were purged, so that no export brings back what was fetched before. It is written
    even where there was nothing to take, and at this version even where the bucket holds none of
    it: another officer may hold such kills.

    A report goes whole, a kill of another boss in it included, and so do the boards: an export
    sends again what may still be sent. The manifest goes first, so that no reader is told of
    a file that has gone, and the same call finishes one that was stopped.

    No file of ours is removed, named or not: a version may have lost its manifest.

    `taken_back` is given what each version's manifest still names, once none of theirs taken back
    is left: not that of a version which could not be read, nor of one where the withdrawal was
    stopped.
    """
    taken: list[Manifest] = []

    def take(version: int) -> None:
        former = _nothing(version)

        def change(manifest: Manifest, _there: list[str]) -> Manifest:
            nonlocal former
            former = manifest
            going = manifest.theirs(encounter_id)
            others = () if encounter_id is None else tuple(
                each for each in manifest.withdrawn if each.encounter_id != encounter_id
            )
            purge = Purged(encounter_id=encounter_id, at=datetime.now(UTC))
            return manifest.model_copy(update={
                "reports": tuple(r for r in manifest.reports if r not in going),
                "board": None,
                "withdrawn": (*others, purge),
            })

        written = _clear(bucket, version, change)
        taken.append(former)
        taken_back(written)

    _each_version(bucket, take, also=SCHEMA_VERSION)
    return Withdrawn(
        distinct_kills(taken, encounter_id), any(each.board is not None for each in taken)
    )

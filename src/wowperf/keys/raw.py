# ABOUTME: Where the raw answers of the keys are, and which keys they are of.
# ABOUTME: A key is kept once, whoever it is kept for: nothing here says who.

import hashlib
import os
from pathlib import Path

from wowperf.keys.people import KeyId
from wowperf.storage.files import DamagedRawFile, RawFiles

RAW = "raw"
"""The directory of the raw answers, beside the base."""

COMPLETED_BY = (
    "`wowperf keys add` for its character, with `--level N` where the key is no longer among their "
    "highest, asks Warcraft Logs for what is missing; so does `wowperf keys references` for a key "
    "of a sample"
)
"""What completes a key the raw store holds in part, for every message that names one. Without
`--level`, `keys add` goes back to the highest keys alone (`choose_keys`)."""


def key_files(root: Path) -> RawFiles:
    """The raw answers of every key, each stream under gzip."""
    return RawFiles(root, compressed=lambda _: True, remedy=COMPLETED_BY)


def is_fetched(files: RawFiles, key: KeyId) -> bool:
    """Whether the raw store says over which window this key was asked for. One whose file
    cannot be read counts: it is on disk, and its fetch names it."""
    try:
        return files.window(*key) is not None
    except DamagedRawFile:
        return True


def stamp(files: RawFiles, key: KeyId) -> str:
    """What tells the answers stored for a key from those stored before or after: the name, the
    size and the time of each of its files, none of which is opened, so that every key can be
    looked at on each run. A copy of the folder that gives its files another time reads as other
    answers. The report's own lists have no part in it: they change with its other keys."""
    with os.scandir(files.directory(*key)) as found:
        seen = sorted((one.name, one.stat().st_size, one.stat().st_mtime_ns) for one in found)
    return hashlib.sha256(repr(seen).encode("utf-8")).hexdigest()


def keys_held(files: RawFiles) -> tuple[KeyId, ...]:
    """Every key with a directory in the raw store."""
    return tuple(
        KeyId(code, fight_id) for code in files.reports() for fight_id in files.fight_ids(code)
    )

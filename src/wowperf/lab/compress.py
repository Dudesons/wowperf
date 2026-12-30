# ABOUTME: Compresses the raw store's streams that are still there as plain JSON, file by file.
# ABOUTME: A plain file goes only once its compressed copy, on the disk, gives back its bytes.

import gzip
import json
import os
import zlib
from pathlib import Path
from typing import Any, NamedTuple, cast

from wowperf.adapters.cache.disk import write_atomically
from wowperf.lab.raw_store import COMPRESSED, SIDES, RawStore, file_name
from wowperf.storage.files import well_formed


class PlainFile(NamedTuple):
    """One stream the lab keeps compressed, still there as plain JSON, and its size in bytes."""

    path: Path
    operation: str
    size: int


class FilesDiffer(ValueError):
    """A stream has a plain file and a compressed one, which lacks an answer of the first."""


def plain_files(store: RawStore) -> tuple[PlainFile, ...]:
    """Every plain file to compress, ours first. It changes nothing."""
    return tuple(
        PlainFile(path, operation, path.stat().st_size)
        for side in SIDES
        for code in store.reports(side)
        for fight_id in store.fight_ids(side, code)
        for operation in sorted(COMPRESSED)
        if (path := store.directory(side, code, fight_id) / f"{operation}.json").is_file()
    )


def _unpacked(path: Path) -> bytes | None:
    """What a compressed file holds, or None where it is not a whole gzip file."""
    raw = path.read_bytes()
    try:
        return gzip.decompress(raw)
    except (gzip.BadGzipFile, EOFError, zlib.error):
        return None


def _document(raw: bytes) -> dict[str, Any] | None:
    """The query text and the responses a stream's file holds, or None where it holds neither."""
    try:
        document = json.loads(raw)
    except ValueError:
        return None
    return cast(dict[str, Any], document) if well_formed(document) else None


def _holds_all(packed: bytes, plain: bytes) -> bool:
    """Whether every answer of the plain file is in the compressed one, to the same query."""
    if packed == plain:
        return True
    more, less = _document(packed), _document(plain)
    return (
        more is not None and less is not None and more["query"] == less["query"]
        and all(response in more["responses"] for response in less["responses"])
    )


def compress(plain: Path) -> int:
    """Put one plain file under gzip, remove it, and say how many bytes that gave back.

    The file's own bytes are compressed, never what they parse to. Stopped at any point, it
    leaves the plain file, or a compressed one that holds all of it, and the same call then
    finishes. A compressed file already there that cannot be read is written again. One that
    lacks an answer of the plain file is left alone, and so is the plain one.
    """
    held = plain.read_bytes()
    packed = plain.with_name(file_name(plain.stem))
    before = packed.stat().st_size if packed.exists() else 0
    found = _unpacked(packed) if before else None
    if found is None:
        # As the store writes one: no timestamp, so the same content gives the same file.
        write_atomically(packed, gzip.compress(held, compresslevel=6, mtime=0))
    elif not _holds_all(found, held):
        raise FilesDiffer(
            f"{plain} holds an answer that {packed} does not hold the same, so both were left as "
            "they are; the lab reads the compressed one, and the other can be deleted if the pages "
            "are right without it"
        )
    with packed.open("r+b") as written:
        os.fsync(written.fileno())
    if found is None and _unpacked(packed) != held:
        packed.unlink()
        raise OSError(f"{packed} does not read back as it was written; {plain} was kept")
    freed = len(held) + before - packed.stat().st_size
    plain.unlink()
    return freed

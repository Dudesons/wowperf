# ABOUTME: Content-addressed JSON cache for Warcraft Logs responses, stored one file per key.
# ABOUTME: Entries are kept indefinitely, or expire after a maximum age when one is given.

import hashlib
import json
import os
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast


def cache_key(query: str, variables: dict[str, Any]) -> str:
    canonical = json.dumps(variables, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(f"{query}\n{canonical}".encode()).hexdigest()


def write_atomically(path: Path, content: str | bytes) -> None:
    """Write through a temporary neighbour and rename it into place.

    What is written may be read for a day or forever, as a cache entry or as
    a raid lab stream, so a file truncated by a process dying mid-write would
    poison every later read of it for that whole span. os.replace is atomic
    on POSIX and on Windows, and the temporary file shares the directory so
    the rename stays within one filesystem. Text is written as UTF-8, and
    bytes as they are.
    """
    handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        if isinstance(content, bytes):
            with os.fdopen(handle, "wb") as binary:
                binary.write(content)
        else:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                stream.write(content)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


class DiskCache:
    """One JSON file per key. Entries live forever unless a maximum age is given.

    Two policies, one class: report data for a finished fight never changes and
    is kept indefinitely, but for a report's own fight list, which its reader
    judges by the moment `stored` gives with it, while leaderboard rows and
    everything fetched for a reference run expire, so that no standing store of
    other players' logs accumulates. That is the core's rule: the raid lab keeps a raw store of its
    own, apart from this cache, under the scope `CLAUDE.md` gives it. The age of
    an entry is its file's modification time, stamped from `now` at write time
    so a test can drive the clock.
    """

    def __init__(
        self,
        directory: Path,
        max_age_seconds: float | None = None,
        now: Callable[[], float] = time.time,
    ) -> None:
        self._directory = directory
        self._max_age = max_age_seconds
        self._now = now
        self._directory.mkdir(parents=True, exist_ok=True)
        if self._max_age is not None:
            self.purge_expired()

    @property
    def expires(self) -> bool:
        """Whether an entry has a maximum age here."""
        return self._max_age is not None

    def _expired(self, path: Path) -> bool:
        return self._max_age is not None and self._now() - path.stat().st_mtime > self._max_age

    def purge_expired(self) -> None:
        """Delete every entry older than the maximum age. No-op without one."""
        if self._max_age is None:
            return
        for path in self._directory.glob("*.json"):
            try:
                if self._expired(path):
                    path.unlink(missing_ok=True)
            except OSError:
                # Another process sharing the directory may have removed it
                # first, which is the outcome wanted anyway.
                continue

    def get_or_fetch(
        self,
        key: str,
        fetch: Callable[[], dict[str, Any]],
        usable: Callable[[dict[str, Any]], bool] | None = None,
    ) -> tuple[dict[str, Any], bool]:
        """The payload for `key`, and whether it came from disk rather than a fresh fetch.

        A stored entry that `usable` refuses is a miss: it is fetched again and replaced.
        What `fetch` returns is stored as it is, so `fetch` raises on what must not be.
        """
        held = self.stored(key)
        if held is not None and (usable is None or usable(held[0])):
            return held[0], True

        value = fetch()
        self.store(key, value)
        return value, False

    def stored(self, key: str) -> tuple[dict[str, Any], float] | None:
        """The payload on disk for `key` and when it was written, or None without a live entry."""
        path = self._directory / f"{key}.json"
        try:
            if path.exists() and not self._expired(path):
                # The moment before the payload: an entry replaced between the two
                # then reads as older than it is, never as younger.
                written_at = path.stat().st_mtime
                payload = cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))
                return payload, written_at
        except OSError:
            # Another process sharing the directory may have removed the entry
            # between the check and the stat or read that follows it. A vanished
            # entry is a miss, which is what its caller already handles.
            pass
        return None

    def store(self, key: str, value: dict[str, Any]) -> None:
        self._write_atomically(self._directory / f"{key}.json", json.dumps(value))

    def forget(self, key: str) -> None:
        """Remove the entry for `key`, if there is one."""
        (self._directory / f"{key}.json").unlink(missing_ok=True)

    def _write_atomically(self, path: Path, text: str) -> None:
        """Write atomically, then stamp the modification time from `now`.

        The modification time is stamped from `now` rather than left to the
        filesystem, because the age of an entry is read from it and a test must
        be able to drive that clock.
        """
        write_atomically(path, text)
        stamp = self._now()
        os.utime(path, (stamp, stamp))

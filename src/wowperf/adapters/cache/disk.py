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
    is kept indefinitely, while leaderboard rows and everything fetched for a
    reference run expire, so that no standing store of other players' logs
    accumulates. That is the core's rule: the raid lab keeps a raw store of its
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
        path = self._directory / f"{key}.json"
        try:
            if path.exists() and not self._expired(path):
                stored = cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))
                if usable is None or usable(stored):
                    return stored, True
        except OSError:
            # Another process sharing the directory may have removed the entry
            # between the check and the stat or read that follows it. A vanished
            # entry is a miss, which is what the fetch below already handles.
            pass

        value = fetch()
        self._write_atomically(path, json.dumps(value))
        return value, False

    def _write_atomically(self, path: Path, text: str) -> None:
        """Write atomically, then stamp the modification time from `now`.

        The modification time is stamped from `now` rather than left to the
        filesystem, because the age of an entry is read from it and a test must
        be able to drive that clock.
        """
        write_atomically(path, text)
        stamp = self._now()
        os.utime(path, (stamp, stamp))

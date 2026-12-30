# ABOUTME: Lets one `wowperf keys` command at a time write to a data folder.
# ABOUTME: The lock is the operating system's, which frees it however the program ends.

import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from wowperf.storage.opening import StoreError

if sys.platform == "win32":
    import msvcrt

    def _lock(file: int) -> None:
        msvcrt.locking(file, msvcrt.LK_NBLCK, 1)

    def _unlock(file: int) -> None:
        msvcrt.locking(file, msvcrt.LK_UNLCK, 1)

else:
    import fcntl

    def _lock(file: int) -> None:
        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _unlock(file: int) -> None:
        fcntl.flock(file, fcntl.LOCK_UN)


LOCK_FILE = "keys.lock"


@contextmanager
def alone(data_dir: Path, *, make: bool = False) -> Iterator[None]:
    """Hold the data folder against every other `keys` command that writes, without waiting for
    it: a `StoreError` where one is running. A folder that is not there is made if `make` says
    so, and otherwise holds nothing to guard."""
    if make:
        data_dir.mkdir(parents=True, exist_ok=True)
    elif not data_dir.is_dir():
        yield
        return
    # The file stays empty and is never removed: only the lock on it says anything.
    with (data_dir / LOCK_FILE).open("ab") as held:
        try:
            _lock(held.fileno())
        except OSError as error:
            raise StoreError(
                f"another `wowperf keys` command is running over {data_dir}: run this one again "
                "once that one is done or stopped"
            ) from error
        try:
            yield
        finally:
            _unlock(held.fileno())

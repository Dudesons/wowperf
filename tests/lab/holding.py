# ABOUTME: The lab's database held by a second process, as another command of the lab holds it.
# ABOUTME: Within one process DuckDB shares the file instead, so only a real process will do.

import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

HOLD = (
    "import sys\n"
    "import time\n"
    "import duckdb\n"
    "con = duckdb.connect(sys.argv[1], read_only=sys.argv[2] == 'reading')\n"
    "print('held', flush=True)\n"
    "time.sleep(float(sys.argv[3]))\n"
)


@contextmanager
def held(database: Path, how: str, seconds: float) -> Iterator[None]:
    """The database held by another process for that long, `reading` or `writing`."""
    with subprocess.Popen(
        [sys.executable, "-c", HOLD, str(database), how, str(seconds)],
        stdout=subprocess.PIPE, text=True,
    ) as holder:
        assert holder.stdout is not None and holder.stdout.readline().strip() == "held"
        try:
            yield
        finally:
            holder.kill()

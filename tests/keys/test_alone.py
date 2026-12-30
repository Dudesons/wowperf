# ABOUTME: One `wowperf keys` command at a time over a data folder: the lock, and how it is freed.
# ABOUTME: Taken twice in one process, and by a second process that is then killed.

import subprocess
import sys
from pathlib import Path

import pytest

from wowperf.keys.alone import alone
from wowperf.storage.opening import StoreError

HOLD = """
import sys, time
from pathlib import Path
from wowperf.keys.alone import alone
with alone(Path(sys.argv[1])):
    print("held", flush=True)
    time.sleep(60)
"""


def test_a_folder_is_taken_by_one_at_a_time_and_given_back(tmp_path: Path) -> None:
    with (
        alone(tmp_path),
        pytest.raises(StoreError, match="another `wowperf keys` command"),
        alone(tmp_path),
    ):
        pass
    with alone(tmp_path):
        pass


def test_a_folder_that_is_not_there_is_not_made_unless_asked(tmp_path: Path) -> None:
    with alone(tmp_path / "absent"):
        assert not (tmp_path / "absent").exists()
    with alone(tmp_path / "made", make=True):
        assert (tmp_path / "made").is_dir()


def test_the_lock_goes_with_a_program_that_is_killed(tmp_path: Path) -> None:
    holder = subprocess.Popen(
        [sys.executable, "-c", HOLD, str(tmp_path)], stdout=subprocess.PIPE, text=True
    )
    try:
        assert holder.stdout is not None
        assert holder.stdout.readline() == "held\n"
        with pytest.raises(StoreError), alone(tmp_path):
            pass
    finally:
        holder.kill()
        holder.communicate()
    with alone(tmp_path):
        pass

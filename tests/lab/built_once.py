# ABOUTME: A lab several tests start from, built by the first that asks and copied for each of them.
# ABOUTME: Building one provisions and loads pulls, some thirty times as long as copying it.

import shutil
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

_BUILT: dict[tuple[Any, ...], Path] = {}
"""Where each lab built in this process stands, by its builder and what it was given."""


def copy_of(build: Callable[..., None], root: Path, *given: Any) -> None:
    """Put in `root`, a test's own `tmp_path`, what `build(root, *given)` would have made there.

    A test calls it before it changes anything the build reads, such as the boss files: the lab
    is the next tests' too. What is built stands beside the tests' own directories, which pytest
    clears away, and one whose build failed is never copied."""
    key = (build, *given)
    if key not in _BUILT:
        made = Path(tempfile.mkdtemp(prefix="built-", dir=root.parent))
        build(made, *given)
        _BUILT[key] = made
    for entry in _BUILT[key].iterdir():
        assert not (root / entry.name).exists(), f"{root} already holds {entry.name}"
    shutil.copytree(_BUILT[key], root, dirs_exist_ok=True)

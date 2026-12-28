# ABOUTME: A link to a folder, for the tests that what the lab removes never goes through one.
# ABOUTME: On Windows it is a junction, on the others a symbolic link.

import sys
from pathlib import Path


def linked(link: Path, target: Path) -> None:
    """A link to a folder: on Windows a junction, which takes no privilege."""
    if sys.platform == "win32":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)

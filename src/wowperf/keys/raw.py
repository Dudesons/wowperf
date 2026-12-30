# ABOUTME: Where the raw answers of the keys are, and which keys they are of.
# ABOUTME: A key is kept once, whoever it is kept for: nothing here says who.

from pathlib import Path

from wowperf.keys.people import KeyId
from wowperf.storage.files import RawFiles


def key_files(root: Path) -> RawFiles:
    """The raw answers of every key, each stream under gzip."""
    return RawFiles(
        root, compressed=lambda _: True,
        remedy="run `wowperf keys add` for its character again, which fetches it and spends quota",
    )


def keys_held(files: RawFiles) -> tuple[KeyId, ...]:
    """Every key with a directory in the raw store."""
    return tuple(
        KeyId(code, fight_id) for code in files.reports() for fight_id in files.fight_ids(code)
    )

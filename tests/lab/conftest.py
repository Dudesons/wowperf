# ABOUTME: Keeps every offline test of the lab away from the bucket a developer's .env names.
# ABOUTME: `lab purge --yes` runs in these tests, and would take the raid's shared kills with it.

from collections.abc import Iterator

import pytest

from wowperf.lab.bucket import SETTINGS


@pytest.fixture(autouse=True, scope="module")
def _no_bucket_of_ours() -> Iterator[None]:
    """Changes of its own, and not those of the test's `monkeypatch`, whose `undo` would lift them.
    For a whole module, so that its fixtures are kept from the bucket too."""
    with pytest.MonkeyPatch.context() as kept:
        kept.setattr("wowperf.cli.shared_bucket", lambda: None)
        # For a command run in a process of its own: `open_bucket` refuses a setting that holds a
        # space, and the environment wins over a `.env`, the one at the repository's root included.
        # Left empty, it would be no setting at all to a process started on Windows.
        for name in SETTINGS:
            kept.setenv(name, "kept from the tests")
        yield

# ABOUTME: Keeps every offline test of the lab away from the bucket a developer's .env names.
# ABOUTME: `lab purge --yes` runs in these tests, and would take the raid's shared kills with it.

import pytest

from wowperf.lab.bucket import SETTINGS


@pytest.fixture(autouse=True)
def _no_bucket_of_ours(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("wowperf.cli.shared_bucket", lambda: None)
    # For a command run in a process of its own: `open_bucket` refuses a setting that holds a
    # space, and the environment wins over a `.env`, the one at the repository's root included.
    # Left empty, it would be no setting at all to a process started on Windows.
    for name in SETTINGS:
        monkeypatch.setenv(name, "kept from the tests")

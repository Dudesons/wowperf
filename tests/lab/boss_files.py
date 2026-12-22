# ABOUTME: Boss files written for a test, in a directory of their own or in the shipped ones' place.
# ABOUTME: Shared by every test that needs a boss the shipped files do not hold, or a broken file.

from pathlib import Path

import pytest

BROKEN_EGGS = 'encounter_id = 3492\n\n[eggs]\nverified = "2026-12-22"\n'
"""A file whose [eggs] the lab cannot apply: it names none of the ids, windows, room or plan."""


def boss_files(directory: Path, **texts: str) -> Path:
    """`directory`, made to hold one boss file per name, with that TOML source."""
    directory.mkdir(parents=True, exist_ok=True)
    for name, text in texts.items():
        (directory / f"{name}.toml").write_text(text, encoding="utf-8")
    return directory


def use_boss_files(monkeypatch: pytest.MonkeyPatch, directory: Path, **texts: str) -> Path:
    """The lab reading these boss files alone, in place of those it ships."""
    boss_files(directory, **texts)
    monkeypatch.setattr("wowperf.lab.boss_data.BOSSES_DIR", directory)
    return directory

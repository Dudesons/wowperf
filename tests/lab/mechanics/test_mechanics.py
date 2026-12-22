# ABOUTME: What every mechanic the lab ships must provide: its files, its names and its version.
# ABOUTME: A missing template would otherwise fail only on the page of a boss that has the mechanic.

from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from wowperf.lab import mechanics
from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.store import TABLES
from wowperf.lab.views import VIEWS

PAGE_FILES = (
    "boss_level.html.j2",
    "boss_method.html.j2",
    "boss_section.html.j2",
    "night_method.html.j2",
    "night_section.html.j2",
    "night_tips.html.j2",
    "style.css",
)
"""The files the two pages include from each mechanic's folder."""

shipped = pytest.mark.parametrize("mechanic", mechanics.MECHANICS, ids=lambda m: m.name)


@shipped
def test_a_mechanic_s_folder_bears_its_name_and_holds_every_file_the_pages_include(
    mechanic: Mechanic[Any, Any],
) -> None:
    folder = Path(mechanics.__file__).parent / mechanic.name

    assert mechanic.pages == folder / "pages"
    assert [name for name in PAGE_FILES if not (mechanic.pages / name).is_file()] == []


@shipped
def test_a_mechanic_is_found_by_its_name_and_versioned_from_one(
    mechanic: Mechanic[Any, Any],
) -> None:
    assert mechanics.named(mechanic.name) is mechanic
    assert mechanic.version >= 1


def test_no_two_mechanics_and_no_base_table_share_a_name_or_an_anchor() -> None:
    """Two tables of one name would be one table, written by both."""
    stored = Counter([*TABLES, *VIEWS])
    for mechanic in mechanics.MECHANICS:
        stored.update([*mechanic.tables, *mechanic.views])

    assert [name for name, times in stored.items() if times > 1] == []
    for names in ("name", "anchor"):
        taken = [getattr(mechanic, names) for mechanic in mechanics.MECHANICS]
        assert len(set(taken)) == len(taken)

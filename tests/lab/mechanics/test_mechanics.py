# ABOUTME: What every mechanic the lab ships must provide: its files, its names and its version.
# ABOUTME: A missing template would otherwise fail only on the page of a boss that has the mechanic.

import re
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from tests.lab.mechanics.marks.mechanic import MARKS
from tests.lab.view_names import BASE_VIEWS
from wowperf.lab import mechanics
from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.questions import MACROS
from wowperf.lab.store import TABLES, connect
from wowperf.storage.database import holds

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

BASE_PAGES = Path(mechanics.__file__).parent.parent / "pages"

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


@shipped
def test_a_mechanic_s_tables_bear_its_name(mechanic: Mechanic[Any, Any]) -> None:
    """As `base.py` states the rule, the eggs' `debuffs` its one exception."""
    excepted = {"eggs": {"debuffs"}}.get(mechanic.name, set())

    assert [
        table
        for table in mechanic.tables
        if not table.startswith(mechanic.name) and table not in excepted
    ] == []


@shipped
def test_a_database_just_made_holds_a_mechanic_s_tables(
    mechanic: Mechanic[Any, Any], tmp_path: Path
) -> None:
    """A type spelled as DuckDB does not name it, `INT` for `INTEGER`, would never be held:
    each load of ours would drop the mechanic's rows for every other report."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        assert holds(con, mechanic.tables)
    finally:
        con.close()


def base_page_ids() -> set[str]:
    """Every id the base's templates write out; one a template computes is left out."""
    return {
        found
        for template in BASE_PAGES.glob("*.j2")
        for found in re.findall(r'\sid="([^"]*)"', template.read_text(encoding="utf-8"))
        if "{{" not in found
    }


def test_no_two_mechanics_and_no_base_table_or_id_share_a_name_or_an_anchor() -> None:
    """Two tables of one name would be one table, written by both, and an anchor the base
    already uses would be one id twice on a page. The tests' own mechanic stands beside the
    shipped ones, so that there are always two to compare."""
    compared = (*mechanics.MECHANICS, MARKS)
    stored = Counter([*TABLES, *BASE_VIEWS, *MACROS])
    for mechanic in compared:
        stored.update([*mechanic.tables, *mechanic.views])

    assert [name for name, times in stored.items() if times > 1] == []
    for names in ("name", "anchor"):
        taken = [getattr(mechanic, names) for mechanic in compared]
        assert len(set(taken)) == len(taken)
    ids = base_page_ids()
    assert "methode" in ids
    assert [mechanic.anchor for mechanic in compared if mechanic.anchor in ids] == []

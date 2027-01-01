# ABOUTME: Rows of the base as a page of keys reads them, made by hand for the page's tests.
# ABOUTME: Plausible by default: each test says only what it is about.

from datetime import datetime
from typing import Any

from wowperf.keys.page_rows import PageRows


def a_key(number: int, **fields: Any) -> dict[str, Any]:
    return {
        "report_code": "own", "fight_id": number, "encounter_id": 12660, "zone_id": 47,
        "dungeon": "Den of Nalorakk", "keystone_level": 18, "spec": "Blood",
        "class_name": "DeathKnight", "started_at": datetime(2026, 12, number, 21, 0),
        "chests": 1, "item_level": 320 + number, "talents": "OWN", **fields,
    }


def a_measure(number: int, **fields: Any) -> dict[str, Any]:
    """Five a minute, in a range of four to eight whose median is six, unless told otherwise."""
    return {
        "report_code": "own", "fight_id": number, "encounter_id": 12660, "kind": "level",
        "family": "boss", "ability_id": 100, "measure": "Blood Boil", "icon": "spell_a.jpg",
        "ours": 5.0, "their_median": 6.0, "their_low": 4.0, "their_high": 8.0, "players": 10,
        "verdict": "level", **fields,
    }


def an_item_level(number: int, **fields: Any) -> dict[str, Any]:
    return a_measure(number, **{
        "family": "key", "ability_id": None, "measure": "item level", "icon": None,
        "ours": 320.0, "their_median": 333.5, "their_low": 330.0, "their_high": 336.0,
        "verdict": None, **fields,
    })


def the_sample(**fields: Any) -> dict[str, Any]:
    return {
        "encounter_id": 12660, "kind": "level", "dungeon": "Den of Nalorakk",
        "keystone_level": 19, "wanted": 10, "loaded": 10, **fields,
    }


def rows(
    keys: list[dict[str, Any]], measures: list[dict[str, Any]],
    samples: list[dict[str, Any]] | None = None, builds: list[dict[str, Any]] | None = None,
) -> PageRows:
    return PageRows(
        "Emberkin", "eu", "argent-dawn", 47, "Blood", keys,
        [the_sample()] if samples is None else samples, measures, builds or [],
    )

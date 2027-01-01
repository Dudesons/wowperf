# ABOUTME: Rows of the base as a page of keys reads them, made by hand for the page's tests.
# ABOUTME: Plausible by default: each test says only what it is about.

import re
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


def a_death_count(number: int, **fields: Any) -> dict[str, Any]:
    """The row every key read beside a sample has, whose `players` are all those read there."""
    return an_item_level(number, **{
        "measure": "deaths", "ours": 1.0, "their_median": 1.0, "their_low": 0.0,
        "their_high": 2.0, **fields,
    })


def the_sample(**fields: Any) -> dict[str, Any]:
    """Every player whose key is loaded is found in it, unless told otherwise."""
    return {
        "encounter_id": 12660, "kind": "level", "dungeon": "Den of Nalorakk",
        "keystone_level": 19, "wanted": 10, "loaded": 10, "identified": fields.get("loaded", 10),
        **fields,
    }


def _with_deaths(
    measures: list[dict[str, Any]], samples: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """The measures, with the count of deaths of each key beside each sample it has none for:
    every player of the sample is read there."""
    def beside(row: dict[str, Any]) -> tuple[Any, ...]:
        return row["fight_id"], row["kind"], row["encounter_id"]

    counted = {beside(one) for one in measures if one["measure"] == "deaths"}
    found = {(one["encounter_id"], one["kind"]): one["identified"] for one in samples}
    return measures + [
        a_death_count(
            number, kind=kind, encounter_id=encounter_id, players=found[encounter_id, kind]
        )
        for number, kind, encounter_id in dict.fromkeys(map(beside, measures))
        if (number, kind, encounter_id) not in counted
    ]


def words_of(html: str) -> str:
    """What a page tells its reader, in sight or to a screen reader: its text, and the values of
    the attributes that hold words. Neither its styles, nor its script, nor a code of talents,
    whose letters, drawn at random, may hold a short name."""
    told = re.sub(
        r'<style>.*?</style>|<script>.*?</script>|<td class="code">.*?</td>', " ", html,
        flags=re.DOTALL,
    )
    labels = re.findall(r'\s(?:aria-label|title|alt)="([^"]*)"', told)
    return " ".join([re.sub(r"<[^>]+>", " ", told), *labels])


def rows(
    keys: list[dict[str, Any]], measures: list[dict[str, Any]],
    samples: list[dict[str, Any]] | None = None, builds: list[dict[str, Any]] | None = None,
    missing_streams: list[dict[str, Any]] | None = None,
) -> PageRows:
    held = [the_sample()] if samples is None else samples
    return PageRows(
        "Emberkin", "eu", "argent-dawn", 47, "Blood", keys, held, _with_deaths(measures, held),
        builds or [], missing_streams or [],
    )

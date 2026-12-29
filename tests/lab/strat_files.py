# ABOUTME: A strategy as raid-strats writes it, with the sanctioned names, for the lab's tests.
# ABOUTME: One soak on either side, a bubble around its caster, a blow to leave, and reminders.

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from tests.lab.rows import ENCOUNTER

SOAK, BUBBLE, BLOW, ECLIPSE = 501, 502, 503, 504
"""The enemies' spells: three that land in a circle, and one whose first cast is a zero."""

HYMN, DOME = 1, 2

EMBERKIN, STONEWAKE, BRIALA = ["Emberkin"], ["Stonewake", "Кириллица"], ["Bríala"]
"""Three players; the second has two characters."""

STRATEGY: dict[str, Any] = {
    "format": 1, "encounter": ENCOUNTER, "difficulty": 5, "written": "2026-12-20",
    "moments": [
        {
            "name": "Soak de la queue", "kind": "gather", "spell": SOAK, "at_s": 40.4,
            "from": "pull", "radius_yd": 9.4, "around_caster": False,
            "sides": [
                {
                    "name": "Queue à droite", "at_yd": [24.0, 1542.4], "outside": [],
                    "expected": [EMBERKIN, STONEWAKE],
                },
                {
                    "name": "Queue à gauche", "at_yd": [-24.0, 1563.4], "outside": [],
                    "expected": [EMBERKIN, BRIALA],
                },
            ],
        },
        {
            "name": "Bulle", "kind": "gather", "spell": BUBBLE, "at_s": 71.4, "from": "pull",
            "radius_yd": 12, "around_caster": True,
            "sides": [{
                "name": "Partout", "at_yd": None, "outside": [],
                "expected": [EMBERKIN, STONEWAKE, BRIALA],
            }],
        },
        {
            "name": "Frontal", "kind": "avoid", "spell": BLOW, "at_s": 5,
            "from": {"spell": ECLIPSE}, "radius_yd": 20,
            "sides": [{
                "name": "Devant", "at_yd": [0, 1552.9], "expected": [EMBERKIN],
                "outside": [STONEWAKE, BRIALA], "cone": [90, 60],
            }],
        },
        {
            "name": "Mur", "kind": "gather", "at_s": 90, "from": "pull", "radius_yd": 5,
            "sides": [{"name": "Nord", "at_yd": None, "expected": [BRIALA]}],
        },
    ],
    "reminders": [
        {"player": EMBERKIN, "spell": HYMN, "at_s": 50, "from": "pull", "text": "HYMN"},
        {
            "player": STONEWAKE, "spell": DOME, "at_s": 12, "from": {"spell": ECLIPSE},
            "text": "DOME",
        },
        {"player": BRIALA, "at_s": 66, "from": "pull", "text": "SORS"},
        {"player": [], "spell": HYMN, "at_s": 70, "from": "pull", "text": "SOIGNEURS"},
        {"player": BRIALA, "spell": 999, "at_s": 80, "from": "pull", "text": "GRIP"},
    ],
}


def strategy(**changes: Any) -> dict[str, Any]:
    return {**deepcopy(STRATEGY), **changes}


def text_of(document: Any) -> str:
    return json.dumps(document, ensure_ascii=False)


def write_strategy(directory: Path, written: str = "2026-12-20", **changes: Any) -> Path:
    """`STRATEGY` as written on a day, in its file."""
    directory.mkdir(exist_ok=True)
    document = strategy(written=written, **changes)
    path = directory / f"{document['encounter']}-{written}.json"
    path.write_text(text_of(document), encoding="utf-8")
    return path

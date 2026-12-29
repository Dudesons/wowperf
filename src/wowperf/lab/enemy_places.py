# ABOUTME: Where the enemies our side hits stand, thinned from the hits that place their target.
# ABOUTME: Pure. A copy keeps a reading every fifth of a second, and its last; one unhit has none.

from collections.abc import Iterable, Mapping
from typing import Any, NamedTuple

EVERY_MS = 200
"""How far apart, at least, two readings kept of one copy are, its last one excepted. A
boss is hit a hundred times a second, and nothing it walks in a fifth of one is worth a row:
37,784 placed hits of one kill leave some 2,500 readings (measured 2026-12-29)."""


class EnemyPlace(NamedTuple):
    """Where one copy of an enemy stood at one moment, as the log gives both: milliseconds of the
    report, and hundredths of a yard."""

    actor_id: int
    instance: int
    ts: int
    x: int
    y: int


def read_places(
    events: Iterable[Mapping[str, Any]], actors: Iterable[Mapping[str, Any]]
) -> tuple[EnemyPlace, ...]:
    """Each copy's readings, from the hits our side dealt asked for with the resource flag.

    A row places its target where `resourceActor` is 2 (wcl-api skill, "Positions, and what the
    resource flag adds"). The target is kept where the report calls it an NPC: a hit on a player
    or on a pet of theirs places no enemy. Nor does one at the origin of the map, which is how the
    log says that it does not know (same skill, measured on the last hits of two enemies). A missing
    instance is the first copy, 0, as everywhere in the lab. A copy's last hit is kept however
    near the reading before it: it is where the copy was last seen, and most often where it died.
    """
    enemies = {actor.get("id") for actor in actors if actor.get("type") == "NPC"}
    latest: dict[tuple[int, int], int] = {}
    kept: list[EnemyPlace] = []
    last: dict[tuple[int, int], EnemyPlace] = {}
    for event in sorted(events, key=lambda one: int(one["timestamp"])):
        target, x, y = event.get("targetID"), event.get("x"), event.get("y")
        if event.get("resourceActor") != 2 or target is None or x is None or y is None:
            continue
        if target not in enemies or x == y == 0:
            continue
        at_ms = int(event["timestamp"])
        copy = (int(target), int(event.get("targetInstance") or 0))
        last[copy] = EnemyPlace(*copy, at_ms, int(x), int(y))
        if copy in latest and at_ms - latest[copy] < EVERY_MS:
            continue
        latest[copy] = at_ms
        kept.append(last[copy])
    kept += [place for copy, place in last.items() if place.ts != latest[copy]]
    return tuple(sorted(kept, key=lambda place: place.ts))

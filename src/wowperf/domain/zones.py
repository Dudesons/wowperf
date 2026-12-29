# ABOUTME: Warcraft Logs' zones as it lists them, and how one is found by a name.
# ABOUTME: A raid is told from a dungeon by its difficulties: the API has no field that says which.

from collections.abc import Sequence

from wowperf.domain.base import Frozen


class Named(Frozen):
    """A thing Warcraft Logs numbers: an expansion, a difficulty, or a boss by its encounter id."""

    id: int
    name: str


class ZoneEntry(Frozen):
    id: int
    name: str
    expansion: Named
    difficulties: tuple[Named, ...] = ()
    encounters: tuple[Named, ...] = ()


def matching_zones(zones: Sequence[ZoneEntry], sought: str) -> tuple[ZoneEntry, ...]:
    """Every zone whose name, or one of whose bosses' names, holds the text, whatever the case."""
    text = sought.strip()
    if not text:
        raise ValueError("The zone asked for is empty: give an id, or part of a name")
    folded = text.casefold()
    found = tuple(
        zone for zone in zones
        if any(
            folded in name.casefold()
            for name in (zone.name, *(boss.name for boss in zone.encounters))
        )
    )
    if not found:
        raise ValueError(
            f"No zone Warcraft Logs lists, nor a boss of one, has {text!r} in its name; "
            "a zone it does not list yet is found by its id alone"
        )
    return found

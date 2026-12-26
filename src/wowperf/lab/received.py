# ABOUTME: Which buffs one player gives another change a comparison, from data/lab/received.toml.
# ABOUTME: And the haste a whole raid gets at once, which the player page states and never uses.

from pathlib import Path
from typing import Any

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import (
    BossDataError,
    check_verified,
    is_whole,
    milliseconds,
    read_document,
    require,
)

RECEIVED_PATH = DATA_DIR / "lab" / "received.toml"

FIELDS = ("verified", "gives", "raid_wide")


class Given(Frozen):
    """A buff a player gives another that raises the holder's damage. `lasts_ms` is the most one
    band of it counts for."""

    ability_id: int
    name: str
    lasts_ms: int


class RaidWide(Frozen):
    """The haste a whole raid gets at once, under any of `ability_ids`."""

    name: str
    ability_ids: frozenset[int]


class ReceivedRules(Frozen):
    gives: tuple[Given, ...]
    raid_wide: RaidWide


def _named(where: str, table: dict[str, Any]) -> str:
    name = table["name"]
    if not isinstance(name, str) or not name.strip():
        raise BossDataError(f"{where}: name must be a name, not {name!r}")
    return name


def _given(where: str, key: str, table: Any) -> Given:
    if not key.isdecimal() or str(int(key)) != key:
        raise BossDataError(f"{where} must be keyed by an ability id, a whole number")
    if not isinstance(table, dict):
        raise BossDataError(f"{where} must be a table, not {table!r}")
    require(where, table, ("name", "lasts_seconds"))
    return Given(
        ability_id=int(key),
        name=_named(where, table),
        lasts_ms=milliseconds(where, table, "lasts_seconds"),
    )


def _raid_wide(where: str, table: Any) -> RaidWide:
    if not isinstance(table, dict):
        raise BossDataError(f"{where} must be a table, not {table!r}")
    require(where, table, ("name", "ability_ids"))
    ids = table["ability_ids"]
    if not isinstance(ids, list) or not ids or not all(is_whole(one) for one in ids):
        raise BossDataError(f"{where}: ability_ids must be a list of ability ids, not {ids!r}")
    return RaidWide(name=_named(where, table), ability_ids=frozenset(ids))


def load_received_rules(path: Path | None = None) -> ReceivedRules:
    """The rules `path` holds, or `RECEIVED_PATH` as it stands at the call. The lab ships that
    file, so its absence is an installation at fault."""
    source = RECEIVED_PATH if path is None else path
    if not source.is_file():
        raise FileNotFoundError(f"No buffs received at {source}")
    document = read_document(source)
    require(str(source), document, FIELDS)
    check_verified(str(source), document)
    for name in document:
        if name not in FIELDS:
            raise BossDataError(
                f"{source}: {name} is read by nothing; the file holds {', '.join(FIELDS)}"
            )
    gives = document["gives"]
    if not isinstance(gives, dict):
        raise BossDataError(f"{source}: gives must be a table, not {gives!r}")
    return ReceivedRules(
        gives=tuple(
            _given(f"{source}, [gives.{key}]", key, table) for key, table in gives.items()
        ),
        raid_wide=_raid_wide(f"{source}, [raid_wide]", document["raid_wide"]),
    )

# ABOUTME: The cooldowns that answer for a whole raid, by specialisation, and which reduce damage.
# ABOUTME: The core's own list and data/lab/raid_cooldowns.toml's, which says what each one does.

from pathlib import Path
from typing import Any

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.analysis.spikes import answers_for
from wowperf.domain.base import Frozen
from wowperf.domain.model import Player
from wowperf.domain.season import CooldownAbility, Externals, Roles, ThroughputCooldowns
from wowperf.lab.boss_data import (
    BossDataError,
    check_verified,
    is_whole,
    milliseconds,
    read_document,
    require,
)

RAID_COOLDOWNS_PATH = DATA_DIR / "lab" / "raid_cooldowns.toml"

FIELDS = ("verified", "reduces", "heals", "more")

Held = tuple[tuple[str, tuple[CooldownAbility, ...]], ...]
"""The raid cooldowns of each "Class/Spec" that has some."""


class RaidCooldowns(Frozen):
    """Every raid cooldown, by specialisation. `reduces` are those that reduce damage; the others
    heal."""

    entries: Held = ()
    reduces: frozenset[int] = frozenset()

    def for_spec(self, class_name: str, spec: str) -> tuple[CooldownAbility, ...]:
        """The raid cooldowns a specialisation has, or `()` where it has none."""
        return dict(self.entries).get(f"{class_name}/{spec}", ())

    @property
    def names(self) -> frozenset[str]:
        """Every raid cooldown by its name, as the pages give it."""
        return frozenset(ability.name for _, abilities in self.entries for ability in abilities)


def _core_list(externals: Externals, throughput: ThroughputCooldowns, roles: Roles) -> Held:
    """The core's group cooldowns, held by the rule the heavy moments of a report read."""
    found = []
    for key in sorted({name for name, _ in (*externals.entries, *throughput.entries)}):
        class_name, spec = key.split("/")
        holder = Player(actor_id=0, name="", class_name=class_name, spec=spec, item_level=0)
        held = tuple(
            answer.ability for answer in answers_for([holder], throughput, externals, roles)
        )
        if held:
            found.append((key, held))
    return tuple(found)


def _ids(source: Path, document: dict[str, Any], field: str) -> frozenset[int]:
    ids = document[field]
    if not isinstance(ids, list) or not all(map(is_whole, ids)) or len(set(ids)) != len(ids):
        raise BossDataError(
            f"{source}: {field} must be a list of ability ids, each once, not {ids!r}"
        )
    return frozenset(ids)


def held_cooldown(where: str, key: str, table: Any) -> tuple[CooldownAbility, tuple[str, ...]]:
    """One cooldown of a data file of the lab's, keyed by its id, and the specialisations that
    hold it."""
    if not key.isdecimal() or str(int(key)) != key:
        raise BossDataError(f"{where} must be keyed by an ability id, a whole number")
    if not isinstance(table, dict):
        raise BossDataError(f"{where} must be a table, not {table!r}")
    require(where, table, ("name", "cooldown_seconds", "held_by"))
    name, held_by = table["name"], table["held_by"]
    if not isinstance(name, str) or not name.strip():
        raise BossDataError(f"{where}: name must be a name, not {name!r}")
    if (
        not isinstance(held_by, list)
        or not held_by
        or not all(isinstance(each, str) and len(each.split("/")) == 2 for each in held_by)
        or len(set(held_by)) != len(held_by)
    ):
        raise BossDataError(
            f'{where}: held_by must be a list of "Class/Spec", each once, not {held_by!r}'
        )
    ability = CooldownAbility(
        ability_id=int(key), name=name,
        cooldown_seconds=milliseconds(where, table, "cooldown_seconds") / 1000,
    )
    return ability, tuple(held_by)


def load_raid_cooldowns(
    externals: Externals, throughput: ThroughputCooldowns, roles: Roles, path: Path | None = None
) -> RaidCooldowns:
    """The core's group cooldowns and those of `path`, or of `RAID_COOLDOWNS_PATH` as it stands at
    the call. The lab ships that file, so its absence is an installation at fault.

    Every cooldown must be said to reduce damage or to heal, so that one the core comes to list
    is refused here until the file says which."""
    source = RAID_COOLDOWNS_PATH if path is None else path
    if not source.is_file():
        raise FileNotFoundError(f"No raid cooldowns at {source}")
    document = read_document(source)
    require(str(source), document, FIELDS)
    check_verified(str(source), document)
    for name in document:
        if name not in FIELDS:
            raise BossDataError(
                f"{source}: {name} is read by nothing; the file holds {', '.join(FIELDS)}"
            )
    more = document["more"]
    if not isinstance(more, dict):
        raise BossDataError(f"{source}: more must be a table, not {more!r}")
    held = dict(_core_list(externals, throughput, roles))
    core = {ability.ability_id: ability.name for each in held.values() for ability in each}
    for key, table in more.items():
        where = f"{source}, [more.{key}]"
        ability, holders = held_cooldown(where, key, table)
        if ability.ability_id in core:
            raise BossDataError(f"{where}: the core lists {core[ability.ability_id]} already")
        for holder in holders:
            held[holder] = (*held.get(holder, ()), ability.model_copy(update={"group": True}))
    named = {ability.ability_id: ability.name for each in held.values() for ability in each}
    reduces, heals = (_ids(source, document, field) for field in ("reduces", "heals"))
    for ability_id, name in named.items():
        if (ability_id in reduces) == (ability_id in heals):
            raise BossDataError(
                f"{source}: {name} ({ability_id}) must be in reduces or in heals, and in one alone"
            )
    unheld = sorted((reduces | heals) - set(named))
    if unheld:
        raise BossDataError(f"{source}: no specialisation holds {', '.join(map(str, unheld))}")
    return RaidCooldowns(entries=tuple(sorted(held.items())), reduces=reduces)

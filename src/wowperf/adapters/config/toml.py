# ABOUTME: Reads the committed TOML data files into domain value objects.
# ABOUTME: The only place that knows these constants live on disk rather than in code.

import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any

from wowperf.domain.aura_groups import AuraGroups
from wowperf.domain.season import (
    ConsumableBuffs,
    ConsumableCategory,
    Consumables,
    CooldownAbility,
    DefensiveAbility,
    Defensives,
    ExternalAbility,
    Externals,
    Roles,
    SeasonData,
    SelfResurrections,
    SlotNames,
    ThroughputCooldowns,
    with_own_externals,
)

DATA_DIR = Path(__file__).resolve().parents[3].parent / "data"
DEFAULT_SEASON_PATH = DATA_DIR / "season.toml"
DEFAULT_DEFENSIVES_PATH = DATA_DIR / "defensives.toml"
DEFAULT_CONSUMABLES_PATH = DATA_DIR / "consumables.toml"
DEFAULT_CONSUMABLE_BUFFS_PATH = DATA_DIR / "consumable_buffs.toml"
DEFAULT_AURA_GROUPS_PATH = DATA_DIR / "aura_groups.toml"
DEFAULT_THROUGHPUT_PATH = DATA_DIR / "throughput_cooldowns.toml"
DEFAULT_ROLES_PATH = DATA_DIR / "roles.toml"
DEFAULT_EXTERNALS_PATH = DATA_DIR / "externals.toml"
DEFAULT_RESURRECTIONS_PATH = DATA_DIR / "resurrections.toml"
DEFAULT_SLOT_NAMES_PATH = DATA_DIR / "slot_names.toml"


def _read(path: Path) -> dict[str, object]:
    if not path.is_file():
        raise FileNotFoundError(f"No data file at {path}")
    with path.open("rb") as handle:
        return tomllib.load(handle)


EXTERNAL_ALONE: dict[str, Callable[[Any], object]] = {
    "also_cast_as": lambda ids: tuple(int(one) for one in ids), "on_self": bool, "talent": int,
}
"""The fields an external alone can have, each with how it is read."""


def _load_cooldowns[AbilityT: CooldownAbility](
    path: Path, ability: type[AbilityT]
) -> tuple[tuple[str, tuple[AbilityT, ...]], ...]:
    """Read a file of cooldowns grouped by class and specialisation.

    The defensives, the externals and the throughput cooldowns hold the same
    four fields -- plus the optional `group` and `magic_only` markers -- under
    the same spec keys and differ only in the record they build, so all three
    are read here. An external alone can name the other ids it is cast under,
    since those who read the other two match one id, whether its holder can
    take it, and the talent that gives it. A top-level key that is not a
    table is the `verified` date, which the domain does not use.
    """
    def read(item: dict[str, Any]) -> AbilityT:
        fields: dict[str, object] = {
            "ability_id": int(item["ability_id"]),
            "name": str(item["name"]),
            "cooldown_seconds": float(item["cooldown_seconds"]),
            "charges": int(item.get("charges", 1)),
            "group": bool(item.get("group", False)),
            "magic_only": bool(item.get("magic_only", False)),
        }
        for field, read_as in EXTERNAL_ALONE.items():
            if field not in item:
                continue
            if field not in ability.model_fields:
                raise ValueError(f"{path}: {item['name']}: {field} is an external's alone")
            fields[field] = read_as(item[field])
        return ability.model_validate(fields)

    entries: list[tuple[str, tuple[AbilityT, ...]]] = []
    for key, value in _read(path).items():
        if not isinstance(value, dict):
            continue
        entries.append((key, tuple(read(item) for item in value.get("abilities") or ())))
    return tuple(entries)


def load_season_data(path: Path = DEFAULT_SEASON_PATH) -> SeasonData:
    """Read the season timer constants."""
    penalty = _read(path)["death_penalty"]
    assert isinstance(penalty, dict)
    return SeasonData(
        death_penalty_seconds=float(penalty["seconds"]),
        death_penalty_seconds_high_key=float(penalty["seconds_high_key"]),
        high_key_threshold=int(penalty["high_key_threshold"]),
    )


def load_raid_partition(path: Path = DEFAULT_SEASON_PATH) -> int:
    """The rankings partition a raid encounter's leaderboard is read at, used only
    where the report itself cannot supply one. `Report.rankings` carries
    `partition` on its row and `load_encounter` prefers it -- but that row is
    absent for an attempt that did not kill (measured 2026-09-14, design section
    14 item 7), and the mechanics comparison still runs on a wipe. This is the
    value used then.

    Kept beside the timer constants rather than returned on `SeasonData`: it is
    a query argument an adapter needs, not a figure any analyser reads, and
    putting it on the domain value object would hand every construction of that
    object a field nothing in the domain consults.
    """
    raid = _read(path)["raid"]
    assert isinstance(raid, dict)
    return int(raid["partition"])


def load_raid_cooldowns_given_back(path: Path = DEFAULT_SEASON_PATH) -> float:
    """The base cooldown, in seconds, from which the game gives a cooldown back between two
    pulls of a raid boss. A service that reads a raid boss hands it to the analysers as
    `given_back_seconds`; one that reads a key hands them nothing, since the length was
    measured on raid bosses alone.

    Returned alone, as the partition is, rather than on `SeasonData`: only the raid's services
    read it, and the key's would otherwise carry a figure it must never pass on.
    """
    raid = _read(path)["raid"]
    assert isinstance(raid, dict)
    return float(raid["cooldowns_given_back_seconds"])


def load_defensives(path: Path = DEFAULT_DEFENSIVES_PATH) -> Defensives:
    """Read the hand-maintained defensive cooldown list."""
    return Defensives(entries=_load_cooldowns(path, DefensiveAbility))


def load_externals(path: Path = DEFAULT_EXTERNALS_PATH) -> Externals:
    """Read the hand-maintained list of cooldowns cast on other players."""
    return Externals(entries=_load_cooldowns(path, ExternalAbility))


def load_saving_tools() -> tuple[Defensives, Externals]:
    """The two lists a death is read with: the defensives, which hold beside them the externals
    each specialisation can cast on itself, and the externals. One read, so that what a player
    has of their own and what they have for others never disagree."""
    externals = load_externals()
    return with_own_externals(load_defensives(), externals), externals


def load_consumables(path: Path = DEFAULT_CONSUMABLES_PATH) -> Consumables:
    """Healing consumables by cooldown category, from the committed TOML file.

    `verified` is a date the file carries for a reader, not a field the domain
    uses, so it is skipped like any other non-table key.
    """
    raw = _read(path)
    categories = []
    for name, block in raw.items():
        if not isinstance(block, dict):
            continue
        categories.append(
            ConsumableCategory(
                name=name,
                cooldown_seconds=float(block["cooldown_seconds"]),
                ability_ids=tuple(block.get("ability_ids", ())),
                survival=bool(block.get("survival", True)),
            )
        )
    return Consumables(categories=tuple(categories))


def load_consumable_buffs(
    path: Path = DEFAULT_CONSUMABLE_BUFFS_PATH,
) -> ConsumableBuffs:
    """Consumable buff ids by category, from the committed TOML file.

    `verified` is a date the file carries for a reader, not a field the domain
    uses, so it is skipped like any other non-table key.
    """
    raw = _read(path)
    entries = []
    labels = []
    for name, block in raw.items():
        if not isinstance(block, dict):
            continue
        entries.append((name, tuple(block.get("ability_ids", ()))))
        label = block.get("label")
        if isinstance(label, str) and label:
            labels.append((name, label))
    return ConsumableBuffs(entries=tuple(entries), labels=tuple(labels))


def load_aura_groups(path: Path = DEFAULT_AURA_GROUPS_PATH) -> AuraGroups:
    """Aura ids that are one cause, from the committed TOML file.

    Each table is one group and its first id is the main one. `verified` is a
    date the file carries for a reader, not a field the domain uses, so it is
    skipped like any other non-table key. An id in two groups, or a group of
    fewer than two ids, is refused by `AuraGroups` itself.
    """
    raw = _read(path)
    return AuraGroups(
        groups=tuple(
            tuple(int(ability_id) for ability_id in block.get("ability_ids", ()))
            for block in raw.values()
            if isinstance(block, dict)
        )
    )


def load_roles(path: Path = DEFAULT_ROLES_PATH) -> Roles:
    """Tank and healer specialisations, from the committed TOML file."""
    raw = _read(path)
    tank = raw.get("tank")
    healer = raw.get("healer")
    assert isinstance(tank, dict) and isinstance(healer, dict)
    return Roles(
        tanks=tuple(str(spec) for spec in tank.get("specs", ())),
        healers=tuple(str(spec) for spec in healer.get("specs", ())),
    )


def load_self_resurrections(path: Path = DEFAULT_RESURRECTIONS_PATH) -> SelfResurrections:
    """Read the short list of spells a dead player casts to bring themselves back."""
    raw = _read(path)
    ids = raw.get("ability_ids") or []
    assert isinstance(ids, list)
    return SelfResurrections(ability_ids=tuple(int(item) for item in ids))


def load_throughput_cooldowns(path: Path = DEFAULT_THROUGHPUT_PATH) -> ThroughputCooldowns:
    """Throughput cooldowns per class and specialisation, from the committed TOML file."""
    return ThroughputCooldowns(entries=_load_cooldowns(path, CooldownAbility))


def load_slot_names(path: Path = DEFAULT_SLOT_NAMES_PATH) -> SlotNames:
    """Equipment slot names by slot index, from the committed TOML file.

    `verified` is a date the file carries for a reader, not a field the domain
    uses, so it is skipped like any other non-table key.
    """
    raw = _read(path)
    slots = raw.get("slots")
    assert isinstance(slots, dict)
    return SlotNames(entries=tuple((int(slot), str(name)) for slot, name in slots.items()))

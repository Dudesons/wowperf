# ABOUTME: The cooldowns the project lists, as a view of the lab's base: whose, which and what for.
# ABOUTME: From the core's files and the lab's own; the view holds what they said when it was made.

from wowperf.adapters.config.toml import (
    load_defensives,
    load_externals,
    load_roles,
    load_throughput_cooldowns,
)
from wowperf.domain.season import Defensives, Externals
from wowperf.lab.raid_cooldowns import RaidCooldowns, load_raid_cooldowns

LISTED_NOTE = (
    "Each cooldown the project lists, by the specialisation that has it: `raid` answers for the "
    "whole raid, `external` keeps a teammate alive, `own` reduces its player's own damage taken. "
    "`reduces` says whether a raid cooldown reduces damage, where the others heal, and is NULL "
    "for the other two kinds. Written afresh each time a command opens the base to write."
)


def _text(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def listed_cooldowns_view(
    raid: RaidCooldowns, externals: Externals, defensives: Defensives
) -> str:
    """The view's body. One a specialisation has in two lists is of the first of them, in this
    order: a cooldown that answers for the raid is listed among the core's externals too."""
    rows: dict[tuple[str, int], str] = {}
    for kind, entries in (
        ("raid", raid.entries), ("external", externals.entries), ("own", defensives.entries)
    ):
        for key, abilities in entries:
            class_name, spec = key.split("/")
            for ability in abilities:
                reduces = str(ability.ability_id in raid.reduces) if kind == "raid" else "NULL"
                rows.setdefault(
                    (key, ability.ability_id),
                    f"({_text(class_name)}, {_text(spec)}, {ability.ability_id}, "
                    f"{_text(ability.name)}, '{kind}', {reduces})",
                )
    return (
        "SELECT class_name, spec, ability_id::BIGINT AS ability_id, ability_name, kind, "
        f"reduces::BOOLEAN AS reduces FROM (VALUES {', '.join(rows.values())}) "
        "AS listed(class_name, spec, ability_id, ability_name, kind, reduces)"
    )


def project_cooldowns_view() -> str:
    """`listed_cooldowns_view` of the files the project ships."""
    externals = load_externals()
    raid = load_raid_cooldowns(externals, load_throughput_cooldowns(), load_roles())
    return listed_cooldowns_view(raid, externals, load_defensives())

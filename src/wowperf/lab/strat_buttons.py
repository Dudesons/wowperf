# ABOUTME: Every button a strategy's reminder can be judged on: the project's lists, and the rest.
# ABOUTME: The rest is data/lab/strat_buttons.toml, and the health potion, which every player has.

from pathlib import Path

from wowperf.adapters.config.toml import (
    DATA_DIR,
    load_consumables,
    load_defensives,
    load_externals,
    load_roles,
    load_throughput_cooldowns,
)
from wowperf.domain.season import Consumables, CooldownAbility, ExternalAbility
from wowperf.lab.boss_data import BossDataError, check_verified, read_document, require
from wowperf.lab.raid_cooldowns import Held, held_cooldown, load_raid_cooldowns
from wowperf.lab.strat_reminders import Buttons, every_button

STRAT_BUTTONS_PATH = DATA_DIR / "lab" / "strat_buttons.toml"

FIELDS = ("verified", "buttons")

POTION_GROUP = "health potion"
"""The core's group of consumables the health potions are read from."""

POTION_NAME = "Potion de soins"
"""What the page calls a health potion, whichever is asked for: they share one cooldown."""


def load_strat_buttons(path: Path | None = None) -> Held:
    """The buttons of `path`, or of `STRAT_BUTTONS_PATH` as it stands at the call, by
    specialisation. The lab ships that file, so its absence is an installation at fault."""
    source = STRAT_BUTTONS_PATH if path is None else path
    if not source.is_file():
        raise FileNotFoundError(f"No strategy buttons at {source}")
    document = read_document(source)
    require(str(source), document, FIELDS)
    check_verified(str(source), document)
    for name in document:
        if name not in FIELDS:
            raise BossDataError(
                f"{source}: {name} is read by nothing; the file holds {', '.join(FIELDS)}"
            )
    if not isinstance(document["buttons"], dict):
        raise BossDataError(f"{source}: buttons must be a table, not {document['buttons']!r}")
    held: dict[str, tuple[CooldownAbility, ...]] = {}
    for key, table in document["buttons"].items():
        ability, holders = held_cooldown(f"{source}, [buttons.{key}]", key, table)
        for holder in holders:
            held[holder] = (*held.get(holder, ()), ability)
    return tuple(sorted(held.items()))


def health_potion(consumables: Consumables) -> ExternalAbility:
    """The health potions as one button, known by the first of the core's list and pressed under
    any of them."""
    for category in consumables.categories:
        if category.name == POTION_GROUP and category.ability_ids:
            first, *others = category.ability_ids
            return ExternalAbility(
                ability_id=first, name=POTION_NAME, cooldown_seconds=category.cooldown_seconds,
                also_cast_as=tuple(others),
            )
    raise ValueError(f"The consumables hold no {POTION_GROUP!r} to judge a reminder on")


def project_buttons() -> Buttons:
    """`every_button` of the files the project ships."""
    externals, throughput = load_externals(), load_throughput_cooldowns()
    return every_button(
        load_raid_cooldowns(externals, throughput, load_roles()), externals, load_defensives(),
        more=(*throughput.entries, *load_strat_buttons()),
        everyone=(health_potion(load_consumables()),),
    )

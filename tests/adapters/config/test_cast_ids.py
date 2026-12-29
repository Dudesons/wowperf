# ABOUTME: Pins the ability ids corrected to what real logs cast, so a revert to the old ids fails.
# ABOUTME: It guards the data, not the game: `wowperf audit-data` is what checks the game.

import pytest

from wowperf.adapters.config.toml import (
    load_defensives,
    load_externals,
    load_throughput_cooldowns,
)

CORRECTED = (
    ("defensives", "Mage", "Arcane", "Alter Time", 342245, 108978),
    ("defensives", "Mage", "Fire", "Alter Time", 342245, 108978),
    ("defensives", "Mage", "Frost", "Alter Time", 342245, 108978),
    ("defensives", "Monk", "Mistweaver", "Fortifying Brew", 115203, 243435),
    ("defensives", "Monk", "Windwalker", "Fortifying Brew", 115203, 243435),
    ("throughput", "Warrior", "Arms", "Bladestorm", 446035, 227847),
    ("throughput", "Warrior", "Fury", "Bladestorm", 446035, 227847),
    ("throughput", "DeathKnight", "Frost", "Breath of Sindragosa", 1249658, 152279),
    ("throughput", "Rogue", "Assassination", "Kingsbane", 385627, 192759),
    ("throughput", "DemonHunter", "Havoc", "Metamorphosis", 200166, 191427),
    ("throughput", "Warrior", "Fury", "Odyn's Fury", 385059, 205545),
    ("throughput", "DemonHunter", "Havoc", "The Hunt", 370965, 323639),
    ("defensives", "Paladin", "Retribution", "Divine Protection", 403876, 498),
    ("throughput", "Evoker", "Devastation", "Deep Breath", 433874, 357210),
)
"""The twelve entries of docs/plans/2026-09-30-cast-ids-from-the-log-design.md, and the two of
docs/plans/2026-12-29-lab-cheat-deaths-design.md, with the id the logs cast and the id the entry
held before, which no log read casts for that specialisation."""


@pytest.mark.parametrize(("file", "class_name", "spec", "name", "cast", "old"), CORRECTED)
def test_a_corrected_entry_holds_the_id_the_logs_cast(
    file: str, class_name: str, spec: str, name: str, cast: int, old: int
) -> None:
    data = load_defensives() if file == "defensives" else load_throughput_cooldowns()
    ids = [one.ability_id for one in data.for_spec(class_name, spec) if one.name == name]
    assert ids == [cast], f"{class_name}/{spec} {name}: {ids}, expected {cast} (was {old})"


@pytest.mark.parametrize("spec", ("Holy", "Protection"))
def test_the_other_paladins_keep_their_id(spec: str) -> None:
    held = load_defensives().for_spec("Paladin", spec)
    assert [one.ability_id for one in held if one.name == "Divine Protection"] == [498]


@pytest.mark.parametrize("spec", ("Holy", "Protection", "Retribution"))
def test_lay_on_hands_is_read_under_both_ids_the_logs_cast(spec: str) -> None:
    [hands] = [one for one in load_externals().for_spec("Paladin", spec)
               if one.name == "Lay on Hands"]
    assert hands.cast_ids == (633, 471195)


def test_an_external_that_answers_for_the_group_has_one_id() -> None:
    # What reads a group cooldown matches its one id (`cooldown_reading`, the lab's
    # `cooldown_rows`): a second id there would be missed in silence.
    assert [
        one.name for _, abilities in load_externals().entries for one in abilities
        if one.group and one.also_cast_as
    ] == []

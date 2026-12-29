# ABOUTME: Tests of the buttons a strategy may ask for that no other list of the project holds.
# ABOUTME: The shipped file is read whole, beside the lists it completes, and bad fields refused.

import tomllib
from pathlib import Path

import pytest

from wowperf.adapters.config.toml import (
    load_consumables,
    load_defensives,
    load_externals,
    load_roles,
    load_throughput_cooldowns,
)
from wowperf.domain.season import ConsumableCategory, Consumables, CooldownAbility
from wowperf.lab.boss_data import BossDataError
from wowperf.lab.raid_cooldowns import load_raid_cooldowns
from wowperf.lab.specs import SPECS_PATH
from wowperf.lab.strat_buttons import health_potion, load_strat_buttons, project_buttons

GRIP = """[buttons.7]
name = "Long Grip"
cooldown_seconds = 90
held_by = ["Priest/Holy", "Priest/Shadow"]
"""
GOOD = f'verified = "2026-12-29"\n{GRIP}'


def load(tmp_path: Path, text: str = GOOD) -> dict[str, tuple[CooldownAbility, ...]]:
    path = tmp_path / "buttons.toml"
    path.write_text(text, encoding="utf-8")
    return dict(load_strat_buttons(path))


def test_each_specialisation_named_has_the_button(tmp_path: Path) -> None:
    grip = CooldownAbility(ability_id=7, name="Long Grip", cooldown_seconds=90)

    assert load(tmp_path) == {"Priest/Holy": (grip,), "Priest/Shadow": (grip,)}


@pytest.mark.parametrize(
    ("old", "new", "said"),
    [
        ('verified = "2026-12-29"\n', "", "has no verified"),
        ('"2026-12-29"', '"yesterday"', "verified must be a date"),
        (GRIP, "", "has no buttons"),
        (GRIP, "buttons = 3\n", "buttons must be a table"),
        ("[buttons.7]", "[talents]\n[buttons.7]", "talents is read by nothing"),
        ("[buttons.7]", "[buttons.grip]", "keyed by an ability id"),
        ("cooldown_seconds = 90", "cooldown_seconds = 0", "positive number of seconds"),
        ('["Priest/Holy", "Priest/Shadow"]', "[]", "held_by must be a list"),
    ],
)
def test_a_field_the_lab_cannot_apply_is_refused_by_name(
    tmp_path: Path, old: str, new: str, said: str
) -> None:
    assert old in GOOD

    with pytest.raises(BossDataError, match=said):
        load(tmp_path, GOOD.replace(old, new))


def test_a_missing_file_is_an_installation_at_fault(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="No strategy buttons at"):
        load_strat_buttons(tmp_path / "none.toml")


def test_the_shipped_file_holds_only_what_no_other_list_does() -> None:
    externals, throughput = load_externals(), load_throughput_cooldowns()
    listed = {
        (key, ability.ability_id)
        for entries in (
            load_raid_cooldowns(externals, throughput, load_roles()).entries, externals.entries,
            load_defensives().entries, throughput.entries,
        )
        for key, abilities in entries for ability in abilities
    }
    shipped = {
        (key, ability.ability_id) for key, abilities in load_strat_buttons()
        for ability in abilities
    }

    assert shipped and not shipped & listed


def test_a_health_potion_is_one_button_whichever_is_drunk() -> None:
    potion = health_potion(Consumables(categories=(
        ConsumableCategory(name="healthstone", cooldown_seconds=60, ability_ids=(3,)),
        ConsumableCategory(name="health potion", cooldown_seconds=300, ability_ids=(4, 5, 6)),
    )))

    assert (potion.name, potion.cast_ids, potion.cooldown_seconds) == (
        "Potion de soins", (4, 5, 6), 300,
    )


@pytest.mark.parametrize("categories", [
    (), (ConsumableCategory(name="health potion", cooldown_seconds=300),),
])
def test_consumables_with_no_health_potion_are_refused(
    categories: tuple[ConsumableCategory, ...]
) -> None:
    with pytest.raises(ValueError, match="hold no 'health potion'"):
        health_potion(Consumables(categories=categories))


def test_the_project_s_buttons_are_every_list_s_and_every_player_has_the_potion() -> None:
    buttons = project_buttons()

    held = {key: {each.name for each in mine} for key, mine in buttons.held.entries}
    assert {"Dark Command", "Dancing Rune Weapon", "Vampiric Blood", "Anti-Magic Zone"} <= (
        held["DeathKnight/Blood"]
    )
    assert "Dancing Rune Weapon" not in held["DeathKnight/Frost"]
    assert "Spear Hand Strike" not in held["Monk/Mistweaver"]
    potions = next(
        each.ability_ids for each in load_consumables().categories if each.name == "health potion"
    )
    assert {buttons.own_id[each] for each in potions} == {potions[0]}
    document = tomllib.loads(SPECS_PATH.read_text("utf-8"))
    specs = {
        f"{name}/{spec}" for name, table in document.items() if isinstance(table, dict)
        for spec in table["specs"]
    }
    assert specs == {key for key, mine in held.items() if "Potion de soins" in mine}

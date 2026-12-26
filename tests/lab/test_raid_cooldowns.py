# ABOUTME: Tests of the raid cooldowns' data file, read beside the core's own lists.
# ABOUTME: The shipped file is read whole, and each field that cannot be applied is refused.

from pathlib import Path

import pytest

from wowperf.adapters.config.toml import load_externals, load_roles, load_throughput_cooldowns
from wowperf.domain.season import (
    CooldownAbility,
    ExternalAbility,
    Externals,
    Roles,
    ThroughputCooldowns,
)
from wowperf.lab.boss_data import BossDataError
from wowperf.lab.raid_cooldowns import RaidCooldowns, load_raid_cooldowns

HYMN = CooldownAbility(ability_id=2, name="Long Hymn", cooldown_seconds=180, group=True)
WINGS = CooldownAbility(ability_id=3, name="Wings", cooldown_seconds=120, group=True)
CRY = ExternalAbility(ability_id=4, name="War Cry", cooldown_seconds=180, group=True)
ALONE = ExternalAbility(ability_id=5, name="Pain Shield", cooldown_seconds=180)
THROUGHPUT = ThroughputCooldowns(entries=(
    ("Paladin/Holy", (WINGS,)), ("Paladin/Retribution", (WINGS,)), ("Priest/Holy", (HYMN,)),
))
EXTERNALS = Externals(entries=(("Priest/Holy", (ALONE,)), ("Warrior/Fury", (CRY,))))
ROLES = Roles(tanks=(), healers=("Paladin/Holy", "Priest/Holy"))

DOME = """[more.1]
name = "Grand Dome"
cooldown_seconds = 240
held_by = ["Mage/Fire", "Priest/Holy"]
"""
GOOD = f"""verified = "2026-12-26"
reduces = [1, 4]
heals = [2, 3]
{DOME}"""


def load(tmp_path: Path, text: str = GOOD) -> RaidCooldowns:
    path = tmp_path / "raid.toml"
    path.write_text(text, encoding="utf-8")
    return load_raid_cooldowns(EXTERNALS, THROUGHPUT, ROLES, path)


def shipped() -> RaidCooldowns:
    return load_raid_cooldowns(load_externals(), load_throughput_cooldowns(), load_roles())


def test_a_specialisation_has_the_core_s_group_cooldowns_and_the_lab_s(tmp_path: Path) -> None:
    found = load(tmp_path)

    dome = CooldownAbility(ability_id=1, name="Grand Dome", cooldown_seconds=240, group=True)
    assert found.for_spec("Priest", "Holy") == (HYMN, dome)
    assert found.for_spec("Mage", "Fire") == (dome,)
    assert found.for_spec("Warrior", "Fury") == (CRY,)
    # Wings answer for the group on a healer alone, and no one else has any.
    assert found.for_spec("Paladin", "Holy") == (WINGS,)
    assert found.for_spec("Paladin", "Retribution") == found.for_spec("Rogue", "Outlaw") == ()
    assert found.reduces == {1, 4}


def test_every_raid_cooldown_is_named_once(tmp_path: Path) -> None:
    """A plan asks for one by its name. One given to a single player is no raid cooldown."""
    assert load(tmp_path).names == {"Grand Dome", "Long Hymn", "Wings", "War Cry"}
    assert {"Rallying Cry", "Anti-Magic Zone", "Divine Hymn"} <= shipped().names


def test_the_cooldowns_of_those_who_do_not_heal_are_raid_cooldowns_too() -> None:
    """Aura Mastery beside them: a healer's, and on the list of what is given to others."""
    held = {
        (ability.ability_id, ability.name, ability.cooldown_seconds, spec)
        for spec, abilities in shipped().entries for ability in abilities
        if ability.ability_id in {51052, 196718, 31821, 15286}
    }

    assert held == {
        *((51052, "Anti-Magic Zone", 240, f"DeathKnight/{spec}")
          for spec in ("Blood", "Frost", "Unholy")),
        *((196718, "Darkness", 300, f"DemonHunter/{spec}")
          for spec in ("Devourer", "Havoc", "Vengeance")),
        (31821, "Aura Mastery", 180, "Paladin/Holy"),
        (15286, "Vampiric Embrace", 120, "Priest/Shadow"),
    }


def test_the_shipped_file_says_what_every_raid_cooldown_does() -> None:
    """The loader refuses one it does not: a group cooldown the core comes to list fails here."""
    found = shipped()

    names = {
        ability.ability_id: ability.name for _, abilities in found.entries for ability in abilities
    }
    assert {names[ability_id] for ability_id in found.reduces} == {
        "Anti-Magic Zone", "Aura Mastery", "Darkness", "Power Word: Barrier", "Rallying Cry",
        "Spirit Link Totem",
    }
    assert len(names) == 22


@pytest.mark.parametrize(
    ("old", "new", "said"),
    [
        ('verified = "2026-12-26"\n', "", "has no verified"),
        ('"2026-12-26"', '"yesterday"', "verified must be a date"),
        ("heals = [2, 3]\n", "", "has no heals"),
        ("heals = [2, 3]", 'heals = [2, "3"]', "heals must be a list of ability ids, each once"),
        ("heals = [2, 3]", "heals = [2, 3, 3]", "heals must be a list of ability ids, each once"),
        ("heals = [2, 3]", "heals = [2, 3, 4]", r"War Cry \(4\) must be in reduces or in heals"),
        ("heals = [2, 3]", "heals = [2]", r"Wings \(3\) must be in reduces or in heals"),
        ("heals = [2, 3]", "heals = [2, 3, 7]", "no specialisation holds 7"),
        ("[more.1]", "[talents]\n[more.1]", "talents is read by nothing"),
        ("[more.1]", "[more.dome]", "keyed by an ability id"),
        ("[more.1]", "[more.01]", "keyed by an ability id"),
        ("[more.1]", "[more.2]", "the core lists Long Hymn already"),
        (DOME, "more = 3\n", "more must be a table"),
        (DOME, "[more]\n1 = 3\n", "must be a table"),
        ('name = "Grand Dome"\n', "", "has no name"),
        ('"Grand Dome"', '" "', "name must be a name"),
        ("cooldown_seconds = 240", "cooldown_seconds = 0", "positive number of seconds"),
        ('["Mage/Fire", "Priest/Holy"]', "[]", "held_by must be a list"),
        ('["Mage/Fire", "Priest/Holy"]', '["Mage"]', "held_by must be a list"),
        ('["Mage/Fire", "Priest/Holy"]', '["Mage/Fire", "Mage/Fire"]', "each once"),
    ],
)
def test_a_field_the_lab_cannot_apply_is_refused_by_name(
    tmp_path: Path, old: str, new: str, said: str
) -> None:
    assert old in GOOD

    with pytest.raises(BossDataError, match=said) as refused:
        load(tmp_path, GOOD.replace(old, new, 1))
    assert str(tmp_path / "raid.toml") in str(refused.value)


def test_a_missing_file_is_an_installation_at_fault(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_raid_cooldowns(EXTERNALS, THROUGHPUT, ROLES, tmp_path / "none.toml")

# ABOUTME: Tests of the two data files the player page reads: buffs received, and French names.
# ABOUTME: The shipped files are read whole, and each field that cannot be applied is refused.

from pathlib import Path

import pytest

from wowperf.adapters.config.toml import load_roles
from wowperf.lab.boss_data import BossDataError
from wowperf.lab.received import Given, load_received_rules
from wowperf.lab.specs import NO_SPEC_NAMES, load_spec_names

GOOD = """verified = "2026-12-26"
[gives.10060]
name = "Infusion de puissance"
lasts_seconds = 15
[raid_wide]
name = "Bloodlust"
ability_ids = [2825]
"""


def written(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "data.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_the_shipped_file_holds_power_infusion_alone_and_six_names_of_bloodlust() -> None:
    rules = load_received_rules()

    assert rules.gives == (
        Given(ability_id=10060, name="Infusion de puissance", lasts_ms=15_000),
    )
    assert rules.raid_wide.ability_ids == {2825, 32182, 80353, 264667, 390386, 466904}


@pytest.mark.parametrize(
    ("old", "new", "said"),
    [
        ('verified = "2026-12-26"\n', "", "has no verified"),
        ('"2026-12-26"', '"yesterday"', "verified must be a date"),
        ("[gives.10060]", "[gives.infusion]", "keyed by an ability id"),
        ("[gives.10060]", "[gives.010060]", "keyed by an ability id"),
        ("lasts_seconds = 15\n", "", "has no lasts_seconds"),
        ("lasts_seconds = 15", "lasts_seconds = 0", "positive number of seconds"),
        ('name = "Infusion de puissance"', 'name = " "', "name must be a name"),
        ("[2825]", "[]", "must be a list of ability ids"),
        ("[2825]", '["2825"]', "must be a list of ability ids"),
        ("[raid_wide]", "[talents]\n[raid_wide]", "talents is read by nothing"),
        (
            '[gives.10060]\nname = "Infusion de puissance"\nlasts_seconds = 15\n',
            "gives = { 10060 = 3 }\n",
            "must be a table",
        ),
    ],
)
def test_a_field_the_lab_cannot_apply_is_refused_by_name(
    tmp_path: Path, old: str, new: str, said: str
) -> None:
    assert old in GOOD
    path = written(tmp_path, GOOD.replace(old, new, 1))

    with pytest.raises(BossDataError, match=said) as refused:
        load_received_rules(path)
    assert str(path) in str(refused.value)


def test_a_missing_file_is_an_installation_at_fault(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_received_rules(tmp_path / "none.toml")
    with pytest.raises(FileNotFoundError):
        load_spec_names(tmp_path / "none.toml")


def test_a_player_is_named_by_class_and_specialisation_alone_or_with_others() -> None:
    names = load_spec_names()

    assert names.label("Priest", "Holy") == "Prêtre Sacré"
    assert names.label("Mage", "Arcane", 14) == "Mages Arcanes"
    assert names.label("DemonHunter", "Devourer", 2) == "Chasseurs de démons Dévoration"


def test_a_name_the_file_lacks_keeps_the_log_s_own_words() -> None:
    assert load_spec_names().label("Mage", "Chrono") == "Mage Chrono"
    assert load_spec_names().label("Tinker", "Mech", 3) == "Tinker Mech"
    assert NO_SPEC_NAMES.label("Mage", "Arcane") == "Mage Arcane"
    # A giver the log names no specialisation for.
    assert load_spec_names().label("Priest", "") == "Prêtre"
    assert load_spec_names().label("Tinker", "") == "Tinker"


def test_every_specialisation_the_project_gives_a_role_has_a_french_name() -> None:
    names, roles = load_spec_names(), load_roles()

    for entry in (*roles.tanks, *roles.healers):
        class_name, spec = entry.split("/")
        assert spec in names.classes[class_name].specs, entry
    assert len(names.classes) == 13
    assert sum(len(known.specs) for known in names.classes.values()) == 40


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ('[Mage]\none = "Mage"\n', "has no many, specs"),
        ('[Mage]\none = "Mage"\nmany = "Mages"\nspecs = 3\n', "specs must be a table"),
        ('[Mage]\none = "Mage"\nmany = "Mages"\nspecs = { Fire = "" }\n', "Fire must be a name"),
        ("Mage = 3\n", "must be a table"),
    ],
)
def test_a_class_that_cannot_be_named_is_refused(tmp_path: Path, text: str, said: str) -> None:
    with pytest.raises(BossDataError, match=said):
        load_spec_names(written(tmp_path, f'verified = "2026-12-26"\n{text}'))

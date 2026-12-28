# ABOUTME: What the lab knows of each boss: the shipped files, and which table each part reads.
# ABOUTME: A table nothing reads is refused, so that a misspelt mechanic never goes quiet.

from pathlib import Path

import pytest

from tests.lab.boss_files import BROKEN_EGGS, boss_files, use_boss_files
from wowperf.lab.boss_data import BossDataError
from wowperf.lab.boss_rules import NO_BOSS_RULES, load_boss_rules
from wowperf.lab.glossary import NO_GLOSSARY
from wowperf.lab.judge import load_catalogue
from wowperf.lab.mechanics.doomscale.mechanic import DOOMSCALE
from wowperf.lab.mechanics.doomscale.rules import DoomscaleRule
from wowperf.lab.mechanics.eggs.mechanic import EGGS
from wowperf.lab.mechanics.eggs.rules import EggRule
from wowperf.lab.wipe_calls import Suicide, WipeCallRule

WIPE_CALL = '[wipe_call]\nsuicide = "fall"\nlead_seconds = 15\nverified = "2026-12-20"\n'


def test_the_shipped_files_read_falls_at_the_coiled_altar_and_both_eggs_at_ula_tek() -> None:
    rules = load_boss_rules()

    assert rules.wipe_call_for(3429) == WipeCallRule(suicide=Suicide.FALL, lead_ms=15_000)
    assert rules.wipe_call_for(3492) is None
    [eggs, doomscale] = rules.readings_for(3492, 5)
    assert (eggs.mechanic, doomscale.mechanic) == (EGGS, DOOMSCALE)
    assert isinstance(eggs.rule, EggRule)
    assert isinstance(doomscale.rule, DoomscaleRule)
    assert rules.readings_for(3429, 5) == ()


def test_a_mechanic_reads_no_difficulty_its_table_does_not_list() -> None:
    assert load_boss_rules().readings_for(3492, 4) == ()


def test_a_file_s_glossary_is_read_beside_its_other_tables(tmp_path: Path) -> None:
    text = 'encounter_id = 11\n\n[glossary]\nverified = "2026-12-23"\n\n[glossary.spells]\n'
    rules = load_boss_rules(
        boss_files(tmp_path / "bosses", one=text + '900 = "Un jet de venin."\n')
    )

    assert rules.glossary_for(11).spell(900) == "Un jet de venin."
    assert rules.wipe_call_for(11) is None


def test_a_boss_without_a_file_has_no_wipe_call_no_mechanic_and_no_sentence() -> None:
    rules = load_boss_rules()

    assert rules.wipe_call_for(3421) is None
    assert rules.readings_for(3421, 5) == ()
    assert rules.glossary_for(3421) == NO_GLOSSARY
    assert NO_BOSS_RULES.glossary_for(3492) == NO_GLOSSARY
    assert NO_BOSS_RULES.wipe_call_for(3429) is None
    assert NO_BOSS_RULES.readings_for(3492, 5) == ()


def test_a_file_may_hold_an_encounter_alone(tmp_path: Path) -> None:
    rules = load_boss_rules(boss_files(tmp_path / "bosses", quiet="encounter_id = 11\n"))

    assert rules.wipe_call_for(11) is None
    assert rules.readings_for(11, 5) == ()


def test_a_table_no_mechanic_reads_is_refused_naming_the_file_and_the_tables_there_are(
    tmp_path: Path,
) -> None:
    directory = boss_files(tmp_path / "bosses", misspelt="encounter_id = 3492\n\n[egs]\n")

    with pytest.raises(BossDataError) as refused:
        load_boss_rules(directory)

    assert f"{directory / 'misspelt.toml'}, [egs] is read by nothing" in str(refused.value)
    assert "[wipe_call], [glossary]" in str(refused.value)
    assert "eggs" in str(refused.value)


@pytest.mark.parametrize(
    ("text", "place", "said"),
    [
        (BROKEN_EGGS, "[eggs]", "has no shell"),
        (
            "encounter_id = 3429\n\n" + WIPE_CALL.replace('"fall"', '"jump"'),
            "[wipe_call]",
            "suicide 'jump' is not one of: fall",
        ),
        ("encounter_id = 3429\n\n[glossary]\n", "[glossary]", "has no verified"),
    ],
    ids=["eggs", "wipe call", "glossary"],
)
def test_a_table_its_reader_refuses_is_named_by_file_and_table(
    tmp_path: Path, text: str, place: str, said: str
) -> None:
    directory = boss_files(tmp_path / "bosses", broken=text)

    with pytest.raises(BossDataError) as refused:
        load_boss_rules(directory)

    assert f"{directory / 'broken.toml'}, {place}" in str(refused.value)
    assert said in str(refused.value)


def test_the_catalogue_carries_the_boss_files_as_they_stand_when_it_is_loaded(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    use_boss_files(monkeypatch, tmp_path / "bosses", one="encounter_id = 11\n\n" + WIPE_CALL)

    bosses = load_catalogue().bosses

    assert bosses.wipe_call_for(11) == WipeCallRule(suicide=Suicide.FALL, lead_ms=15_000)
    assert bosses.wipe_call_for(3429) is None


TIMELINE_SENTENCES = {
    1298369: "Ula'tek repousse sa cible",
    1298418: "Le poison que laisse chaque morsure",
    1299919: "Frappe le joueur le plus proche",
    1312262: "Le poison que laisse Toxic Incubation",
    1311612: "Les crocs d'un Doomscale Warden",
    1306858: "Autour d'un Doomscale Egg",
    1299206: "La queue frappe tout le raid",
    1313531: "Le poison que crache sur tout le raid",
    1301800: "Un crachat d'un Blightscale Viper",
    1304012: "Ula'tek rugit",
    1301213: "Le Doomscale Warden change de place",
    1302950: "Le Doomscale Warden fait grossir",
    1290779: "Canalisé par le Doomscale Warden",
}
"""The first words of each sentence on a spell the night's timeline draws, by the spell it is on:
a sentence moved to another id would be read as that spell's."""


def test_each_sentence_of_ula_tek_s_timeline_is_on_its_own_spell() -> None:
    ulatek = load_boss_rules().glossary_for(3492)

    for spell_id, words in TIMELINE_SENTENCES.items():
        assert (ulatek.spell(spell_id) or "").startswith(words), spell_id


def test_the_two_bosses_we_fight_say_what_their_killers_and_their_adds_do() -> None:
    """The first set (design `2026-12-23-lab-readability-design.md` section 6.3): what killed
    at least five times over our nights, and every type of add. Ula'tek's also says what its heart
    is, which a raider's note names, and what the spells of the night's timeline do."""
    rules = load_boss_rules()
    ulatek, altar = rules.glossary_for(3492), rules.glossary_for(3429)

    assert (len(ulatek.spells), len(ulatek.npcs)) == (25, 13)
    assert (len(altar.spells), len(altar.npcs)) == (4, 3)
    assert "vagues" in (ulatek.spell(1292403) or "").lower()
    assert "haches" in (altar.spell(1285017) or "")
    for found in (ulatek, altar):
        assert found.reviewed is not None
        for sentence in (*found.spells.values(), *found.npcs.values()):
            assert sentence.endswith(".") and len(sentence) <= 160, sentence

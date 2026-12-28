# ABOUTME: The sentences a boss file's [glossary] holds, by game id, and each refusal of them.
# ABOUTME: Each refusal says where the entry is, so that the owner finds what to fix.

import re
import tomllib
from pathlib import Path

import pytest

from wowperf.adapters.config.toml import load_defensives, load_externals
from wowperf.lab.boss_data import BossDataError
from wowperf.lab.glossary import (
    MELEE,
    NO_GLOSSARY,
    Covers,
    Glossary,
    glossary,
    load_defensive_sentences,
    load_spell_sentences,
)

WHERE = "boss.toml, [glossary]"
WAVES = "Vagues de poison qui traversent la salle."
RAWLING = "Arrive par paquets en P1 et court sur le raid."


def read(text: str) -> Glossary:
    return glossary(WHERE, tomllib.loads(text))


def test_a_table_gives_each_sentence_by_game_id_and_the_day_they_were_reviewed() -> None:
    found = read(
        f'verified = "2026-12-23"\n[spells]\n1292403 = "{WAVES}"\n[npcs]\n261874 = "{RAWLING}"\n'
    )

    assert found.reviewed == "23/12/2026"
    assert (found.spell(1292403), found.mob(261874)) == (WAVES, RAWLING)
    assert (found.spell(261874), found.mob(1292403)) == (None, None)


def test_a_word_of_the_raid_names_a_spell_or_a_monster() -> None:
    found = read(
        f'verified = "2026-12-23"\n[spells]\n900 = "{WAVES}"\n[npcs]\n7 = "{RAWLING}"\n'
        '[words]\n"les vagues" = 900\nRawling = 7\n'
    )

    assert found.words == {"les vagues": 900, "Rawling": 7}


def test_either_list_may_be_left_out() -> None:
    assert read('verified = "2026-12-23"\n').spell(1292403) is None
    assert read(f'verified = "2026-12-23"\n[npcs]\n7 = "{RAWLING}"\n').mob(7) == RAWLING


def test_melee_is_the_same_on_every_boss() -> None:
    assert NO_GLOSSARY.spell(MELEE) == "Les coups de base d'un monstre, au corps à corps."
    assert NO_GLOSSARY.spell(1292403) is None
    assert NO_GLOSSARY.reviewed is None


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ('[spells]\n1 = "Un coup."', "has no verified"),
        ('verified = "yesterday"', 'verified must be a date written "YYYY-MM-DD"'),
        ('verified = "2026-12-23"\nmobs = 3', "mobs is read by nothing"),
        # A player's defensive is the same on every boss: a boss's file says nothing of one.
        (
            'verified = "2026-12-23"\n[spells]\n1 = "Un."\n[reductions]\n1 = "all"',
            "reductions is read by nothing; the table holds verified, spells, npcs, words",
        ),
        ('verified = "2026-12-23"\nspells = "x"', "spells must be a table, not 'x'"),
        (
            'verified = "2026-12-23"\n[spells]\nwaves = "Des vagues."',
            "spells.waves must be keyed by a game id, a whole number",
        ),
        (
            'verified = "2026-12-23"\n[spells]\n-4 = "Des vagues."',
            "spells.-4 must be keyed by a game id, a whole number",
        ),
        (
            'verified = "2026-12-23"\n[npcs]\n0012 = "Un œuf."',
            "npcs.0012 must be keyed by a game id, a whole number",
        ),
        (
            'verified = "2026-12-23"\n[npcs]\n12 = "  "',
            "npcs.12 must be a sentence, not '  '",
        ),
        ('verified = "2026-12-23"\n[npcs]\n12 = 5', "npcs.12 must be a sentence, not 5"),
        (
            'verified = "2026-12-23"\n[spells]\n12 = "Tue en 3 secondes."',
            "spells.12 states a figure; a sentence holds no digit, except in P1, P2 and on",
        ),
        ('verified = "2026-12-23"\nwords = "x"', "words must be a table, not 'x'"),
        (
            'verified = "2026-12-23"\n[words]\n"œufs" = 12',
            "words.œufs must be the game id of a spell or a monster with a sentence, not 12",
        ),
        (
            'verified = "2026-12-23"\n[npcs]\n12 = "Un œuf."\n[words]\n"œufs" = "12"',
            "words.œufs must be the game id of a spell or a monster with a sentence, not '12'",
        ),
        (
            'verified = "2026-12-23"\n[npcs]\n12 = "Un œuf."\n[words]\n" " = 12',
            "words holds a blank word",
        ),
    ],
    ids=[
        "no verified", "verified not a date", "unknown entry", "a defensive", "list as text",
        "key as a name", "negative key", "key with leading zeros", "blank sentence",
        "sentence as a number", "a figure", "words as text", "a word for nothing",
        "a word's id as text", "a blank word",
    ],
)
def test_what_the_lab_cannot_apply_is_refused_naming_the_entry(text: str, said: str) -> None:
    with pytest.raises(BossDataError) as refused:
        read(text)

    assert str(refused.value).startswith(WHERE)
    assert said in str(refused.value)


def test_the_defensives_file_gives_each_sentence_and_the_day_they_were_reviewed(
    tmp_path: Path,
) -> None:
    path = tmp_path / "defensives.toml"
    path.write_text(
        'verified = "2026-12-23"\n\n[spells]\n1966 = "Moins de dégâts de zone, un instant."\n',
        encoding="utf-8",
    )
    found = load_defensive_sentences(path)

    assert found.reviewed == "23/12/2026"
    assert found.spell(1966) == "Moins de dégâts de zone, un instant."
    assert found.spell(5277) is None
    assert found.reductions == {}


def test_the_defensives_file_says_which_ones_reduce_damage_and_what_each_covers(
    tmp_path: Path,
) -> None:
    path = tmp_path / "defensives.toml"
    path.write_text(
        'verified = "2026-12-23"\n\n[spells]\n'
        '1966 = "Un."\n22812 = "Deux."\n23920 = "Trois."\n49039 = "Quatre."\n'
        '115203 = "Cinq."\n\n'
        '[reductions]\n1966 = "area"\n22812 = "all"\n23920 = "magic"\n115203 = "part"\n',
        encoding="utf-8",
    )

    assert load_defensive_sentences(path).reductions == {
        1966: Covers.AREA, 22812: Covers.ALL, 23920: Covers.MAGIC, 115203: Covers.PART
    }


def test_the_defensives_file_names_what_else_reduces_damage(tmp_path: Path) -> None:
    path = tmp_path / "defensives.toml"
    path.write_text(
        'verified = "2026-12-23"\n[spells]\n[others]\n386208 = "Defensive Stance"\n',
        encoding="utf-8",
    )

    assert load_defensive_sentences(path).others == {386208: "Defensive Stance"}


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("verified = ", "is not valid TOML"),
        ('[spells]\n1966 = "Un instant."', "has no verified"),
        (
            'verified = "2026-12-23"\n[npcs]\n7 = "Un œuf."',
            "npcs is read by nothing; the table holds verified, spells, reductions, "
            "others",
        ),
        ('verified = "2026-12-23"\n[spells]\n1966 = "Dure 6 s."', "spells.1966 states a figure"),
        (
            'verified = "2026-12-23"\n[spells]\n1966 = "Un."\n[reductions]\n1966 = "zone"',
            "reductions.1966 must be one of all, part, area, magic, not 'zone'",
        ),
        (
            'verified = "2026-12-23"\n[spells]\n1966 = "Un."\n[reductions]\n1966 = 0.4',
            "reductions.1966 must be one of all, part, area, magic, not 0.4",
        ),
        (
            'verified = "2026-12-23"\n[spells]\n1966 = "Un."\n[reductions]\n5277 = "all"',
            "reductions.5277 has no sentence in spells",
        ),
        (
            'verified = "2026-12-23"\n[spells]\n1966 = "Un."\n[reductions]\nFeint = "area"',
            "reductions.Feint must be keyed by a game id",
        ),
        (
            'verified = "2026-12-23"\nreductions = [1966]\n[spells]\n1966 = "Un."',
            "reductions must be a table",
        ),
        (
            'verified = "2026-12-23"\n[spells]\n[others]\n386208 = " "',
            "others.386208 must be the name of an effect, not ' '",
        ),
        (
            'verified = "2026-12-23"\n[spells]\n[others]\n386208 = 10',
            "others.386208 must be the name of an effect, not 10",
        ),
    ],
    ids=[
        "broken", "no verified", "monsters", "a figure", "covers what", "a figure for a cover",
        "no sentence", "a name", "no table", "a blank effect", "an effect with no name",
    ],
)
def test_a_defensives_file_the_lab_cannot_apply_is_refused_naming_it(
    tmp_path: Path, text: str, said: str
) -> None:
    path = tmp_path / "defensives.toml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(BossDataError) as refused:
        load_defensive_sentences(path)

    assert str(refused.value).startswith(str(path))
    assert said in str(refused.value)


def test_a_missing_defensives_file_is_an_installation_at_fault(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="absent.toml"):
        load_defensive_sentences(tmp_path / "absent.toml")


def test_the_shipped_sentences_are_on_the_project_s_own_defensives() -> None:
    """An id that no entry of the project's list holds would word a tooltip no page draws."""
    listed = {
        ability.ability_id for _, abilities in load_defensives().entries for ability in abilities
    }
    found = load_defensive_sentences()

    assert found.reviewed is not None
    assert found.spells and set(found.spells) <= listed
    assert all(sentence.endswith(".") for sentence in found.spells.values())


def test_the_shipped_reductions_agree_with_what_their_sentences_say() -> None:
    """The measure reads them alone: one that reduces nothing would show another's figure."""
    found = load_defensive_sentences()
    without = {
        ability_id for ability_id, sentence in found.spells.items()
        if "Ne réduit pas les dégâts" in sentence
    }

    assert found.reductions and without
    assert not without & set(found.reductions)
    assert set(found.reductions.values()) == set(Covers)
    assert all(
        "dégâts magiques" in found.spells[ability_id]
        for ability_id, covers in found.reductions.items() if covers is Covers.MAGIC
    )
    # What it does besides is what the page's method names: a parry, a dodge, or health.
    assert all(
        re.search("Pare|Esquive|Augmente la vie", found.spells[ability_id])
        for ability_id, covers in found.reductions.items() if covers is Covers.PART
    )
    assert not {
        ability_id for ability_id, covers in found.reductions.items()
        if covers is not Covers.PART
        and re.search("Pare|Esquive|Dévie|Augmente la vie", found.spells[ability_id])
    }


def test_ice_cold_has_its_sentence_and_its_reduction_is_measured() -> None:
    found = load_defensive_sentences()

    assert found.spell(414658) is not None
    assert found.reductions[414658] is Covers.ALL


def test_the_effects_the_measure_leaves_out_are_on_neither_list_of_the_project() -> None:
    """One the project lists is left out already."""
    listed = {
        ability.name
        for _, abilities in (*load_defensives().entries, *load_externals().entries)
        for ability in abilities
    }
    found = load_defensive_sentences().others

    assert found and not listed & set(found.values())


def test_the_spells_file_may_wait_for_its_review(tmp_path: Path) -> None:
    """Its `verified` is the day the owner reviewed it: there is none before that day."""
    path = tmp_path / "spells.toml"
    path.write_text('[spells]\n1943 = "Fait saigner."\n', encoding="utf-8")
    assert load_spell_sentences(path).reviewed is None
    assert load_spell_sentences(path).spell(1943) == "Fait saigner."

    path.write_text('verified = "2026-12-29"\n[spells]\n1943 = "Fait saigner."\n', "utf-8")
    assert load_spell_sentences(path).reviewed == "29/12/2026"


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ('verified = "soon"\n[spells]\n1943 = "Un."', "verified must be a date"),
        ('[spells]\n1943 = "Saigne 24 s."', "spells.1943 states a figure"),
        ('[spells]\n1943 = "Un."\n[npcs]\n7 = "Un."', "npcs is read by nothing"),
    ],
    ids=["not a date", "a figure", "monsters"],
)
def test_a_spells_file_the_lab_cannot_apply_is_refused_naming_it(
    tmp_path: Path, text: str, said: str
) -> None:
    path = tmp_path / "spells.toml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(BossDataError) as refused:
        load_spell_sentences(path)

    assert str(refused.value).startswith(str(path))
    assert said in str(refused.value)


def test_a_missing_spells_file_is_an_installation_at_fault(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="absent.toml"):
        load_spell_sentences(tmp_path / "absent.toml")


def test_the_raid_cooldowns_our_healers_and_warriors_press_have_a_sentence() -> None:
    """Those our own nights show, but Aura Mastery and Darkness: no page on the current game was
    found for the second, and the first was not looked up."""
    said = load_spell_sentences().spells

    assert {
        740, 6940, 31884, 33891, 51052, 64843, 97462, 98008, 114052, 200183, 391528
    } <= set(said)


def test_the_shipped_spells_are_sentences_and_leave_the_defensives_to_their_file() -> None:
    found = load_spell_sentences().spells

    assert found and all(sentence.endswith(".") for sentence in found.values())
    assert not set(found) & set(load_defensive_sentences().spells)

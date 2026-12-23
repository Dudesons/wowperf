# ABOUTME: The sentences a boss file's [glossary] holds, by game id, and each refusal of them.
# ABOUTME: Each refusal says where the entry is, so that the owner finds what to fix.

import tomllib

import pytest

from wowperf.lab.boss_data import BossDataError
from wowperf.lab.glossary import MELEE, NO_GLOSSARY, Glossary, glossary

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
    ],
    ids=[
        "no verified", "verified not a date", "unknown entry", "list as text", "key as a name",
        "negative key", "key with leading zeros", "blank sentence", "sentence as a number",
        "a figure",
    ],
)
def test_what_the_lab_cannot_apply_is_refused_naming_the_entry(text: str, said: str) -> None:
    with pytest.raises(BossDataError) as refused:
        read(text)

    assert str(refused.value).startswith(WHERE)
    assert said in str(refused.value)

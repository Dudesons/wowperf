# ABOUTME: Which names a note's points hold, what each opens, and the two pages as drawn with them.
# ABOUTME: A name comes from the logs or from a boss's file; one that nothing explains stays plain.

import html as markup
import re
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.openings import measures, night_html, note, reading
from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.lab.player_page import html_of
from tests.lab.rows import actor, put
from tests.lab.test_night_model import a_night
from tests.lab.test_opening_page import EARLIER
from tests.lab.test_player_opening_page import CLEAR
from wowperf.lab.glossary import NO_GLOSSARY, Glossary
from wowperf.lab.named import Term, cited, cut_at, read_lexicon
from wowperf.lab.notes import WorkPoint
from wowperf.lab.opening_model import build_opening
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

WAVES = Term(tip_id="tip-nom-sort-900", name="Caustic Waves", icon=None, said=("Des vagues.",))
RAGE = Term(tip_id="tip-nom-sort-901", name="Rage", icon=None, said=("Une rage.",))
SHACKLED = Term(tip_id="tip-nom-sort-902", name="Rage of the Shackled", icon=None,
                said=("Une rafale.",))
WRETCH = Term(tip_id="tip-nom-monstre-7", name="Blightscale Wretch", icon=None,
              said=("Tombe du plafond.",))
KNOWN = {
    "Caustic Waves": WAVES, "Rage": RAGE, "Rage of the Shackled": SHACKLED,
    "Blightscale Wretch": WRETCH, "Wretch": WRETCH,
}


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def spell(ability_id: int, name: str, icon: str | None = "art.jpg") -> dict[str, object]:
    return {"report_code": "n1", "ability_id": ability_id, "name": name, "icon": icon}


def test_a_text_is_cut_at_the_names_it_holds_and_loses_nothing() -> None:
    text = "Prendre moins de Caustic Waves, puis d'autres Caustic Waves."

    found = cut_at(text, KNOWN)

    assert [piece for piece, term in found if term is WAVES] == ["Caustic Waves"] * 2
    assert "".join(piece for piece, _ in found) == text
    assert cut_at("Le placement.", KNOWN) == (("Le placement.", None),)
    assert cut_at("Le placement.", {}) == (("Le placement.", None),)


def test_the_longest_name_wins_and_a_name_is_a_whole_word() -> None:
    [_, (name, term), _] = cut_at("Pendant Rage of the Shackled, cours.", KNOWN)

    assert (name, term) == ("Rage of the Shackled", SHACKLED)
    assert cut_at("Il DemiRage, des Wretches", KNOWN) == (("Il DemiRage, des Wretches", None),)
    assert cut_at("l'Rage", KNOWN)[1] == ("Rage", RAGE)


def test_only_the_names_the_texts_hold_are_cited_and_two_words_share_a_term() -> None:
    found = cited(["Un Wretch", "Le Blightscale Wretch", "Rage of the Shackled"], KNOWN)

    assert found == {
        "Wretch": WRETCH, "Blightscale Wretch": WRETCH, "Rage of the Shackled": SHACKLED,
    }


def test_the_lexicon_names_each_sentence_as_the_logs_do(con: Connection) -> None:
    put(con, "abilities", spell(900, "Caustic Waves"), spell(1000, "Hover", None),
        spell(2, "Sans phrase"))
    put(con, "actors", actor(1, 50, "Blightscale Wretch", "NPC", game_id=7))
    boss = Glossary(spells={900: "Des vagues.", 555: "Jamais vu."}, npcs={7: "Tombe du plafond."},
                    words={"Wretch": 7, "les vagues": 900})
    players = Glossary(spells={1000: "Un vol."})

    found = read_lexicon(con, boss, players)

    assert set(found) == {"Caustic Waves", "Hover", "Blightscale Wretch", "Wretch", "les vagues"}
    assert found["Wretch"] == found["Blightscale Wretch"]
    assert found["les vagues"] == found["Caustic Waves"]
    assert found["Wretch"].said == ("Tombe du plafond.",)
    assert found["Caustic Waves"].icon is not None and found["Hover"].icon is None
    assert read_lexicon(con, NO_GLOSSARY) == {}


def test_two_monsters_of_one_name_are_both_explained_and_a_word_names_one(
    con: Connection,
) -> None:
    put(con, "actors", actor(1, 50, "Blightscale Spawn", "NPC", game_id=7),
        actor(1, 51, "Blightscale Spawn", "NPC", game_id=8))
    boss = Glossary(npcs={7: "Un œuf de la P1.", 8: "Un œuf de la P2."},
                    words={"série d'œufs": 7})

    found = read_lexicon(con, boss)

    assert found["Blightscale Spawn"].said == ("Un œuf de la P1.", "Un œuf de la P2.")
    assert found["série d'œufs"].said == ("Un œuf de la P1.",)
    assert found["série d'œufs"].name == "Blightscale Spawn"
    assert found["série d'œufs"].tip_id != found["Blightscale Spawn"].tip_id


def test_a_word_for_what_no_log_names_goes_by_the_word(con: Connection) -> None:
    found = read_lexicon(con, Glossary(npcs={7: "Un œuf."}, words={"œufs": 7}))

    assert found["œufs"].name == "œufs"


TONIGHT = note(
    WorkPoint(title="Survivre aux Caustic Waves", measure="death.1.900",
              why="Un Blightscale Wretch, {death.1.900} fois, à l'heure."),
    WorkPoint(title="Parler", why="Rien d'autre."),
    summary="On garde Rage of the Shackled.",
)
BEFORE = note(
    WorkPoint(title="Tenir sous Rage of the Shackled", why="-", measure="death.1.900"),
    WorkPoint(title="Le Wretch", why="-"),
)


def section(html: str) -> str:
    [found] = re.findall(r'<section class="band" id="ouverture">.*?</section>', html, re.S)
    return str(found)


def hosts(html: str, term: Term) -> list[str]:
    """The words of the opening that open the term's panel."""
    return re.findall(
        rf'<span class="q" tabindex="0" data-tip="{term.tip_id}">(.*?)</span>', section(html)
    )


def panels(html: str) -> list[str]:
    return [
        markup.unescape(" ".join(re.sub(r"<[^>]+>", " ", body).split()))
        for body in re.findall(
            r'<div class="tipc" id="tip-nom-[^"]+" role="tooltip" hidden>(.*?)</div>', html, re.S
        )
    ]


def test_the_night_page_explains_the_names_of_what_to_work_on_and_of_what_was() -> None:
    night = measures(reading("death.1.900", "4,0", "1,0"))
    html = night_html(
        a_night(), build_opening(night, EARLIER[:1], TONIGHT, BEFORE, lexicon=KNOWN)
    )

    assert_self_contained(html)
    assert_every_tooltip_is_named(html)
    assert hosts(html, WAVES) == ["Caustic Waves"]
    assert hosts(html, WRETCH) == ["Blightscale Wretch", "Wretch"]
    assert hosts(html, SHACKLED) == ["Rage of the Shackled"]
    # One panel each, though two of them are cited twice, and none for a name nobody wrote.
    assert sorted(panels(html)) == [
        "Blightscale Wretch Tombe du plafond.", "Caustic Waves Des vagues.",
        "Rage of the Shackled Une rafale.",
    ]


def test_a_raider_s_page_explains_them_too() -> None:
    before = note(WorkPoint(title="Le Wretch", why="-", measure="player.deaths"))
    tonight = note(WorkPoint(title="Survivre aux Caustic Waves", why="Un Wretch arrive."))
    html = html_of(CLEAR, tonight, before, KNOWN)

    assert_self_contained(html)
    assert_every_tooltip_is_named(html)
    assert hosts(html, WAVES) == ["Caustic Waves"]
    assert hosts(html, WRETCH) == ["Wretch", "Wretch"]
    assert len(panels(html)) == 2


def test_without_a_sentence_the_points_read_as_they_were_written() -> None:
    html = html_of(CLEAR, note(WorkPoint(title="Survivre aux Caustic Waves", why="-")))

    assert "<h3>Survivre aux Caustic Waves<" in html
    assert panels(html) == []

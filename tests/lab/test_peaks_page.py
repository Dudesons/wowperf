# ABOUTME: The peaks' section of the night page as drawn: its sentence, its table and its players.
# ABOUTME: What it says with kills near us, without one, and on a night with no peak to say it of.

import re

import pytest

from tests.contrast import READS_AT, contrast, drawn
from tests.lab.contact_nights import rich_contacts
from tests.lab.openings import FIRST, night_html
from tests.lab.page_rules import assert_self_contained
from tests.lab.peak_nights import (
    LISTED,
    VEIN,
    lone_peaks,
    night_of,
    peaks_of_vein,
    rich_peaks,
)
from tests.lab.test_night_page import ENGLISH, rich_rows, tip_text, visible_text
from tests.lab.test_peaks_model import ATTEMPTS, WORDS, many
from wowperf.adapters.render.html import BASE_DIR
from wowperf.lab.contacts import HURT_PERCENT
from wowperf.lab.contacts_model import build_contacts
from wowperf.lab.pages.render import PAGES_DIR
from wowperf.lab.peak_rows import NightPeaks
from wowperf.lab.peaks import (
    AFTER_MS,
    APART_MS,
    BLOW_MS,
    COMMON_PERCENT,
    HEAVY_PERCENT,
    LEAST_PULLS,
    WIDE_PERCENT,
    Took,
)
from wowperf.lab.peaks_model import DRAWN_PEAKS, NO_PEAKS, build_peaks


def page(night: NightPeaks, attempts: dict[int, int] = ATTEMPTS) -> str:
    return night_html(
        rich_rows(), contacts=build_contacts(rich_contacts()),
        peaks=build_peaks(night, attempts, LISTED, WORDS),
    )


def said(html: str) -> str:
    return " ".join(visible_text(html).split())


def section(html: str) -> str:
    found = re.search(r'<section class="band alt" id="pics">(.*?)</section>', html, re.S)
    assert found is not None
    return found.group(1)


def tables(html: str) -> list[list[list[str]]]:
    """Each table of the section, row by row, with the text of each cell."""
    return [
        [
            [said(cell) for cell in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
            for row in table.split("<tbody>")[1].split("</tr>") if "<tr" in row
        ]
        for table in re.findall(r"<table.*?</table>", section(html), re.S)
    ]


def method(html: str) -> str:
    return said(html.split('id="methode"')[1])


def test_the_section_keeps_the_page_rules_and_speaks_french() -> None:
    for night in (rich_peaks(), lone_peaks(), many(DRAWN_PEAKS + 1)):
        html = page(night, {**ATTEMPTS, **{n: n for n in range(1, 12)}})
        assert_self_contained(html)
        assert ENGLISH.findall(visible_text(html)) == []
        targets = set(re.findall(r'data-tip="([^"]+)"', html))
        assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))


def test_the_section_follows_the_contacts() -> None:
    ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', page(rich_peaks()))

    assert ids[ids.index("contacts") + 1] == "pics"


def test_the_card_opens_on_its_ability_and_how_many_took_it() -> None:
    drawn = section(page(rich_peaks()))

    assert re.search(r'<h3>.*Blight Vein</span>, en P2, vers 3:38</h3>', drawn)
    assert (
        "Pris dans 2 pulls sur 3 encore en P2 à ce moment, et dans 47 kills proches sur 50."
        in said(drawn).replace(" ,", ",").replace(" .", ".")
    )
    assert "on ne sait pas" not in drawn


def test_with_no_kill_the_card_says_what_it_cannot_tell() -> None:
    none = said(section(page(lone_peaks())))
    gone = said(section(page(night_of(peaks_of_vein(
        took=Took(1, 1), kills_took=None, kills=None
    )))))

    assert "Aucun kill de référence : on ne sait pas si ce pic s'évite." in none
    assert "Pris dans 1 pull sur 1 encore en P2 à ce moment." in gone
    assert "Aucun kill proche n'était encore en P2 à ce moment : on ne sait pas" in gone


def test_the_table_sets_the_night_beside_the_one_before_and_the_kills() -> None:
    html = page(rich_peaks())

    assert tables(html)[0] == [
        ["Joueurs avec un défensif à eux actif", "76,5 %", "76,5 %", "91,0 %"],
        ["Joueurs déjà sous 70 % de vie", "15,9 %", "15,9 %", "—"],
        ["Part des coups prise par des boucliers", "5,9 %", "5,9 %", "19,1 %"],
        ["Morts au pic, avec un défensif actif", "0 sur 1", "0 sur 1", "0 sur 763"],
        # No kill's player was without one: none of none is no figure.
        ["Morts au pic, sans défensif actif", "2 sur 4", "2 sur 4", "—"],
    ]
    heads = re.findall(r'<th class="num">(.*?)</th>', section(html).split("</thead>")[0], re.S)
    assert [said(head) for head in heads] == [
        "16/12 dérivé", "15/12 dérivé", "Kills proches dérivé"
    ]


def test_each_player_has_one_row_with_a_word_for_each_peak() -> None:
    html = page(rich_peaks())

    assert tables(html)[1] == [
        ["Emberkin", "2 sur 2", "prêt mort", "pas touché", "2× Shield Wall 1× Cloak of Shadows"],
        ["Emberkin", "0 sur 2", "déjà utilisé mort", "?", ""],
        ["Bríala", "0 sur 1", "actif", "—", ""],
    ]
    heads = section(html).split("Qui, pull par pull")[1].split("</thead>")[0]
    assert [said(head) for head in re.findall(r"<th[^>]*>(.*?)</th>", heads, re.S)] == [
        "Joueur", "Défensif restant", "Pull 1 3:37 2 morts", "Pull 2 3:39 0 mort", "Lesquels"
    ]
    assert '<span class="badge badge-inferred">déduit</span>' in heads
    assert section(html).count('data-l="Défensif restant"') == 3


def test_the_players_note_names_the_red_ground_and_whose_deaths_are_said() -> None:
    text = said(section(page(rich_peaks())))

    assert (
        "Sur fond rouge, il lui restait un défensif : prêt, ou pas touché de tout le pull. Déjà "
        "utilisé : tous avaient servi. Un point d'interrogation : le journal ne permet pas de le "
        "dire. Un tiret : le premier coup du pic ne l'a pas frappé, il était déjà mort, ou il "
        "tankait. Les morts sont celles des joueurs que ce coup a frappés, sans les tanks."
    ) in text
    assert "En rouge" not in text
    assert "Un joueur compte une fois par pic." in text


def test_a_death_leads_to_its_card_where_it_has_one() -> None:
    html = page(rich_peaks())
    drawn = section(html)

    assert drawn.count('<a class="pd" href="#mort-1-2">mort</a>') == 1
    assert 'id="mort-1-2"' in html
    # The other came after the loss: the page draws no card for it.
    assert drawn.count('<span class="pd">mort</span>') == 1


def test_where_peaks_have_no_column_the_note_says_what_the_row_counts() -> None:
    few, more = section(page(rich_peaks())), section(
        page(many(DRAWN_PEAKS + 1), {n: n for n in range(1, DRAWN_PEAKS + 2)})
    )

    said_of_columns = (
        f"Les {DRAWN_PEAKS} derniers pics ont leur colonne ; le compte et la liste portent sur "
        f"les {DRAWN_PEAKS + 1}."
    )
    assert said_of_columns in said(more)
    assert "leur colonne" not in few


def test_a_defensive_left_opens_what_it_does_and_its_base_cooldown() -> None:
    html = page(rich_peaks())

    assert said(tip_text(html, "tip-left-1")) == (
        "Shield Wall Réduit tous les dégâts. Recharge de base : 2 min, sans les talents"
    )
    assert said(tip_text(html, "tip-left-2")) == (
        "Cloak of Shadows Recharge de base : 1 min, sans les talents"
    )


def test_the_method_states_the_rule_with_the_lines_the_code_applies() -> None:
    text = method(page(rich_peaks()))

    for line in (
        f"à {BLOW_MS // 1000} s au plus du premier",
        f"au moins {WIDE_PERCENT} % des joueurs du pull",
        f"au moins {HEAVY_PERCENT} % d'une vie",
        f"à {APART_MS // 1000} s au plus font le même pic",
        f"au moins {LEAST_PULLS} pulls de la soirée",
        f"{COMMON_PERCENT} % au moins des kills proches",
        "au moins des kills proches encore dans la même phase à ce moment (encore en jeu, sur "
        "un boss sans phase) le prennent aussi, ou de nos pulls quand aucun kill proche n'y "
        "était : sinon",
        "Un coup dont le journal ne donne pas les effets compte comme reçu sans défensif.",
        "en médiane sur les joueurs touchés dont le journal donne la vie",
        "est sur le joueur quand le premier coup du pic le frappe",
        "Un joueur dont le journal ne donne pas la vie, par exemple parce qu'il est immunisé ou "
        "qu'un bouclier a tout pris, manque à la ligne sur la vie.",
        "Une mort au pic est celle d'un joueur que le premier coup a frappé, sans les tanks, "
        f"entre ce coup et {AFTER_MS // 1000} s après le dernier, quel que soit le coup fatal ;",
        "Ces seuils ont été choisis sur un seul boss",
        "un seul pull ne dit pas si un défensif jamais pressé était un talent pas pris",
    ):
        assert line in text, line
    assert f"moins de {HURT_PERCENT} % de leur vie" in said(
        tip_text(page(rich_peaks()), "tip-h-peak-hurt")
    )
    assert "D'un kill" not in method(page(lone_peaks()))


def test_a_night_with_no_peak_has_no_section_and_the_method_says_why() -> None:
    html = night_html(
        rich_rows(), FIRST, contacts=build_contacts(rich_contacts()), peaks=NO_PEAKS
    )

    assert 'id="pics"' not in html
    assert "la page n'a pas de bloc « Prêts au pic ? »" in method(html)
    assert "Prêts au pic : qui l'était" not in method(html)
    assert_self_contained(html)


def all_the_peaks_say(html: str) -> str:
    """The section, its lines of the method and its tooltips, as a reader gets them."""
    lines = re.findall(r"<li><b>Prêts au pic.*?</li>", html, re.S)
    tips = re.findall(r'<div class="tipc" id="(tip-(?:h-peak|left)-[^"]+)"', html)
    assert lines and tips
    return said(" ".join([section(html), *lines, *(tip_text(html, each) for each in tips)]))


def test_the_page_never_says_a_defensive_would_have_saved_someone() -> None:
    for night in (rich_peaks(), lone_peaks()):
        html = page(night)
        text = all_the_peaks_say(html)

        assert "Prêt ne veut pas dire qu'il aurait sauvé." in text
        assert "un défensif actif ne garantit rien" in text
        # The one word of a rescue is the disclaimer's.
        assert re.findall(r"sauv\w+|aurait suffi|éviter", text, re.I) == ["sauvé"]


def test_an_ability_with_no_name_on_a_boss_with_no_phase_still_has_its_title() -> None:
    nameless = VEIN.model_copy(update={"name": None, "phase_id": None, "phase": None})
    html = page(night_of(peaks_of_vein(ability=nameless)))

    [title] = re.findall(r"<h3>(.*?)</h3>", section(html), re.S)[:1]
    assert said(title).replace(" ,", ",") == "Capacité non nommée, vers 3:38"
    assert_self_contained(html)
    # With no phase to name, a pull still there is one still going.
    assert "sur 3 encore en jeu à ce moment" in said(section(html))
    gone = page(night_of(peaks_of_vein(ability=nameless, kills_took=None, kills=None)))
    assert "Aucun kill proche n'était encore en jeu à ce moment" in said(section(gone))


@pytest.mark.parametrize("ground", ["--bg", "--panel", "--zebra"])
@pytest.mark.parametrize("theme_index", [0, 1])
def test_the_word_of_a_death_reads_on_the_ground_it_is_written_on(
    ground: str, theme_index: int
) -> None:
    """On the page, on a panel and on a shaded row, in the light theme and in the dark."""
    base = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    sheet = (PAGES_DIR / "peaks.css").read_text(encoding="utf-8")
    colour = re.search(r"\.pd{[^}]*color:([^;}]+)", sheet)
    assert colour is not None

    ink = drawn(colour.group(1), base, theme_index)

    assert contrast(ink, drawn(f"var({ground})", base, theme_index)) >= READS_AT

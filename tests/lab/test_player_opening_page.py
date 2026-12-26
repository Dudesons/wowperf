# ABOUTME: What a raider's page opens on, as drawn: the note, its points, and what moved.
# ABOUTME: Each state says so in words, and every figure named has the tooltip it points at.

import re

import pytest

from tests.lab.page_rules import assert_self_contained
from tests.lab.player_page import BOSS, buff, facts, hit, html_of, lived, ours, page_of
from tests.lab.test_player_moves import NIGHTS, NOW, THEN, a_full_page, two_nights
from tests.lab.test_player_page import read
from wowperf.lab.notes import Note, NoteStatus, WorkPoint
from wowperf.lab.player_moves import read_moves

DAMAGE, RATE = "player.damage.1", f"player.rate.1.{BOSS}"
TONIGHT_S = Note(
    status=NoteStatus.VALIDATED, headline="Ton ouverture tient",
    summary="Tu fais {player.damage.1}, contre {player.damage.1:before}.",
    work=(
        WorkPoint(title="La P1", why="Tu y fais {player.damage.1}.", measure=DAMAGE),
        WorkPoint(title="Le placement", why="Tu te décales tard."),
    ),
)
BEFORE_S = Note(
    status=NoteStatus.VALIDATED, headline="-", summary="-",
    work=(
        WorkPoint(title="Taper le boss", why="-", measure=RATE),
        WorkPoint(title="Tenir", why="-", measure="player.deaths"),
        WorkPoint(title="Un sort perdu", why="-", measure="player.casts.9"),
        WorkPoint(title="Parler", why="-"),
    ),
)
CLEAR = two_nights(1, 9, held=[buff(seat, 0, 15_000) for seat in (*THEN, *NOW)])


def drawn(html: str) -> str:
    """The page, whose every tooltip asked for must be there once."""
    assert_self_contained(html)
    asked = set(re.findall(r'data-tip="([^"]+)"', html))
    written = re.findall(r'class="tipc" id="([^"]+)"', html)
    assert asked <= set(written) and len(written) == len(set(written))
    return html


def opening(html: str) -> str:
    [section] = re.findall(r'<section class="band" id="ouverture">.*?</section>', html, re.S)
    return read(section)


def row(html: str, start: str) -> str:
    """The text of the opening's one row that starts so."""
    rows = [read(each) for each in re.findall(r"<tr.*?</tr>", html, re.S)]
    [found] = [each for each in rows if each.startswith(start)]
    return found


def test_the_page_opens_on_the_note_its_points_and_what_was_worked_on() -> None:
    html = drawn(html_of(CLEAR, TONIGHT_S, BEFORE_S))
    text = read(html)

    assert "<h1>Ton ouverture tient</h1>" in html
    assert "Tu fais 90,7 k, contre 10,7 k." in text
    assert "Proposition, à valider" not in text
    assert "Emberkin · Mage Givre" in text
    found = opening(html)
    order = ["À travailler, dans l'ordre", "La P1", "Tu y fais 90,7 k.", "Le placement",
             "Aucune mesure ne suit ce point", "Ce qu'on travaillait", "Ce qui bouge"]
    assert [found.index(each) for each in order] == sorted(found.index(each) for each in order)
    assert row(html, "Taper le boss").endswith("10,7 k 90,7 k plus")
    assert row(html, "Tenir").endswith("0,0 0,0 pas net")
    assert row(html, "Un sort perdu").endswith("Cette soirée ne donne pas cette mesure.")
    assert row(html, "Parler").endswith("Aucune mesure ne suivait ce point.")
    # The words are explained once, those of a figure with no good way to move included.
    assert found.count("un écart dans le bon sens") == 1
    assert "sur un chiffre qui n'a pas de bon sens" in found


def test_what_a_figure_stands_beside_is_named_for_what_it_is() -> None:
    """Every side of a figure, beside a point, in the table and in its tooltip."""
    full = a_full_page()
    points = (
        WorkPoint(title="Le silence", why="-", measure="player.silent"),
        WorkPoint(title="Les morts", why="-", measure="player.deaths"),
    )
    html = drawn(html_of(full, TONIGHT_S.model_copy(update={"summary": "-", "work": points})))
    figures = read_moves(full).figures
    silent, deaths = figures["player.silent"], figures["player.deaths"]
    # Told apart by what they say, never by chance.
    told = {"raid": "raid : 0,0 kills : 25,0", "point": ", 0,0 chez les autres de ton rôle, 25,0 "}
    assert (deaths.raid, deaths.kills) == ("0,0", "25,0")

    found = opening(html)
    assert f", {silent.peers} chez les pairs" in found
    assert told["point"] + "sur les kills proches" in found
    assert f"pairs : {silent.peers}" in row(html, "Temps en vie sans lancer de sort")
    assert told["raid"] in row(html, "Morts avant la perte")
    [tip] = re.findall(r'id="tip-m-player-deaths"[^>]*>(.*?)</div>', html, re.S)
    assert "dans le raid, médiane : 0,0 Kills proches, ensemble : 25,0" in read(tip)


def test_the_page_warns_that_a_bad_figure_gets_better_by_itself() -> None:
    """Only where points were followed: nothing was chosen for being bad otherwise."""
    warning = "un mauvais chiffre s'améliore souvent tout seul"

    assert warning in read(html_of(CLEAR, None, BEFORE_S))
    assert warning not in read(html_of(CLEAR))


def test_a_draft_says_that_it_is_one() -> None:
    html = drawn(html_of(CLEAR, TONIGHT_S.model_copy(update={"status": NoteStatus.DRAFT})))

    assert "Proposition, à valider" in read(html)


def test_with_no_note_the_page_opens_on_the_raider_and_what_moved() -> None:
    html = drawn(html_of(CLEAR))
    found = opening(html)

    assert "<h1>Emberkin</h1>" in html
    assert "À travailler" not in found and "Ce qu'on travaillait" not in found
    assert found.startswith("Ce qui bouge")
    assert "Le verdict te compare à toi, le 01/01, et jamais aux autres." in found
    assert row(html, "Dégâts par seconde en vie, P1").endswith("10,7 k 90,7 k — mieux")
    assert "plus ou moins" not in found
    assert "La règle suppose que les pulls d'une soirée se valent" in read(html)


def test_a_first_night_has_no_verdict_and_says_why() -> None:
    html = drawn(html_of(page_of(facts([lived(s) for s in NOW], dealt=[hit(ours(1), 100)]))))
    found = opening(html)

    assert found.startswith("Tes repères Le labo n'a pas de soirée juste avant où te lire")
    assert "Verdict" not in found and "pas net" not in read(html)
    assert "Tes soirées d'avant." not in read(html)


def test_the_page_says_which_help_was_there_on_one_night_alone() -> None:
    html = drawn(html_of(two_nights(1, 9, held=[buff(seat, 0, 15_000) for seat in NOW])))

    assert (
        "Pas de verdict sur tes dégâts par seconde. 01/01, tu jouais sans Infusion de puissance ; "
        "cette soirée, avec Infusion de puissance." in opening(html)
    )
    assert row(html, "Dégâts par seconde en vie, P1").endswith("—")


@pytest.mark.parametrize("read_on", [frozenset(NOW), frozenset(THEN)])
def test_the_page_says_that_what_was_received_is_not_known(read_on: frozenset[object]) -> None:
    html = drawn(html_of(two_nights(1, 9, read=read_on)))

    assert "Ce que tu as reçu des autres n'est pas connu sur une des deux soirées." in opening(html)


def test_a_healer_is_told_nothing_of_a_damage_that_is_not_read() -> None:
    html = drawn(html_of(two_nights(1, 9, role="healer", read=frozenset(NOW))))

    assert "dégâts par seconde" not in opening(html)
    assert "Tes gros temps de recharge et ce que tu maintiens" in read(html)
    assert "Tes dégâts par seconde" not in read(html)
    assert "Tes appuis par minute" in read(html)


def test_a_figure_s_tooltip_says_which_way_is_better_and_what_luck_does() -> None:
    html = html_of(CLEAR, None, BEFORE_S)

    def tip(key: str) -> str:
        found = f'id="tip-m-{key.replace(".", "-")}"'
        [text] = re.findall(rf"{found}[^>]*>(.*?)</div>", html, re.S)
        return read(text)

    assert "mieux quand ça monte" in tip(DAMAGE) and "des tirages au hasard" in tip(DAMAGE)
    assert "mieux quand" not in tip(RATE)
    assert "mieux quand ça baisse" in tip("player.deaths")


def test_nights_are_said_to_be_read_at_tonight_s_moments() -> None:
    assert NIGHTS and "lus aux moments de celle-ci" in read(html_of(CLEAR))

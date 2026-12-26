# ABOUTME: One raider's page as drawn: the rules of every lab page, and what each state says.
# ABOUTME: Read as text, tags aside, so that a sentence is held as the raider reads it.

import re

import pytest

from tests.lab.page_rules import assert_self_contained
from tests.lab.player_page import (
    BEFORE,
    PRIEST,
    TONIGHT,
    buff,
    facts,
    hit,
    lived,
    ours,
    page_of,
    peer,
)
from wowperf.lab.nights import NightFacts
from wowperf.lab.pages.render import render_player_page
from wowperf.lab.player_rows import OtherSpec, PlayerRows


def drawn(rows: PlayerRows) -> str:
    html = render_player_page(page_of(rows))
    assert_self_contained(html)
    return html


def read(html: str) -> str:
    body = re.sub(r"<(style|script)>.*?</\1>", " ", html, flags=re.S)
    text = " ".join(re.sub(r"<[^>]+>", " ", body).split()).replace("&#39;", "'")
    return re.sub(r" ([.,])", r"\1", text)


def beside(peers: int, given: int = 0, **changes: object) -> PlayerRows:
    """A pull of the raider without a Power Infusion, beside so many peers, `given` of whom had
    one."""
    return facts(
        [lived(ours(1))], [lived(peer(n)) for n in range(peers)],
        [hit(ours(1), 5_000_000), *(hit(peer(n), 4_000_000) for n in range(peers))],
        [buff(peer(n), 0, 15_000) for n in range(given)], **{"kills": 50, **changes},
    )


@pytest.mark.parametrize(
    ("rows", "said"),
    [
        (
            beside(5, given=1),
            "Comparé à 4 Mages Givre d'autres guildes, sans Infusion de puissance.",
        ),
        (
            beside(4, given=2),
            "seulement 2 des 4 pairs dont les améliorations sont lues ont joué comme toi, sans "
            "Infusion de puissance, et il en faut 3.",
        ),
        (
            beside(4, given=3),
            "seulement 1 des 4 pairs dont les améliorations sont lues a joué comme toi",
        ),
        (
            beside(3, given=3),
            "aucun des 3 pairs dont les améliorations sont lues a joué comme toi",
        ),
        (
            beside(4, read=frozenset(peer(n) for n in range(4))),
            "les améliorations de tes pulls n'ont pas été lues, donc la page ne sait pas quels "
            "pairs ont joué comme toi.",
        ),
        (
            beside(2),
            "Pas de comparaison : 2 joueurs de ta spécialisation dans les 50 kills les plus "
            "proches, et il en faut 3.",
        ),
        (beside(1), "Pas de comparaison : un seul joueur de ta spécialisation dans les 50 kills"),
        (beside(0), "Pas de comparaison : aucun joueur de ta spécialisation dans les 50 kills"),
        (
            beside(0, kills=0),
            "le labo n'a pas assez de kills d'autres guildes à mettre à côté de cette soirée.",
        ),
    ],
    ids=["even", "uneven", "uneven, one", "uneven, none", "unread", "few", "few, one",
         "few, none", "no kill"],
)
def test_the_page_says_beside_whom_the_damage_is_read_or_why_beside_no_one(
    rows: PlayerRows, said: str
) -> None:
    assert said in read(drawn(rows))


def test_the_page_says_what_the_raider_received_and_from_whom() -> None:
    rows = facts(
        [lived(ours(1)), lived(ours(1, BEFORE))], [lived(peer(n)) for n in range(4)],
        held=[buff(ours(1), 0, 15_000), buff(peer(1), 0, 15_000)],
    )

    text = read(drawn(rows))

    assert (
        "Cette soirée, tu as joué avec Infusion de puissance. C'est aussi le cas de 1 des 4 pairs"
        in text
    )
    assert "Le 01/01, tu jouais sans Infusion de puissance" in text
    assert "Infusion de puissance Prêtre Sacré 15,0 % 0,0 %" in text


def test_nights_played_alike_are_not_told_apart() -> None:
    rows = facts([lived(ours(1)), lived(ours(1, BEFORE))])

    assert "tu jouais" not in read(drawn(rows))


def test_an_unread_night_claims_nothing_of_what_was_received() -> None:
    text = read(drawn(beside(4, read=frozenset())))

    assert "la page ne sait pas ce que tu as reçu." in text
    assert "tu as joué" not in text and "Donné par" not in text


def test_a_night_read_in_part_says_on_how_many_pulls() -> None:
    rows = facts([lived(ours(1)), lived(ours(2))], read=frozenset({ours(1)}))

    assert "Lu sur 1 de tes 2 pulls." in read(drawn(rows))


@pytest.mark.parametrize(
    ("rows", "said"),
    [
        (beside(4), "Ta soirée à côté de 4 Mages Givre d'autres guildes"),
        (beside(2), "Emberkin Ta soirée. "),
        (facts([lived(ours(1)), lived(ours(1, BEFORE))]), "Ta soirée, et celle d'avant."),
    ],
    ids=["peers", "too few of them, one night", "two nights"],
)
def test_the_page_opens_on_what_it_sets_side_by_side(rows: PlayerRows, said: str) -> None:
    assert said in read(drawn(rows))


def test_a_healer_s_page_says_why_it_has_no_damage() -> None:
    html = drawn(beside(4, role="healer"))

    assert "Les dégâts d'un soigneur ne sont pas lus ici" in read(html)
    assert "Dégâts par seconde" not in html


def test_a_raider_alive_in_no_phase_long_enough_is_told_so() -> None:
    rows = facts([lived(ours(1), p1=9_000)])

    assert "Aucune phase où tu aies été en vie au moins 10 secondes" in read(drawn(rows))


def test_every_drawing_has_its_tooltip_with_the_range_and_the_nights() -> None:
    html = drawn(beside(5, given=1))

    asked = set(re.findall(r'data-tip="([^"]+)"', html))
    written = set(re.findall(r'class="tipc" id="([^"]+)"', html))
    assert asked and asked <= written
    [tip] = re.findall(r'id="tip-player\.damage\.1"[^>]*>(.*?)</div>', html, re.S)
    assert "02/01 : 50,0 k" in tip
    assert "Mages Givre dans ta situation : médiane 40,0 k" in tip
    assert "sur 4" in tip


def test_a_night_left_out_is_said_with_why() -> None:
    nights = tuple(
        NightFacts(report_code=code, report_start_ms=86_400_000 * at)
        for at, code in enumerate(("gone", BEFORE, TONIGHT))
    )
    rows = facts(
        [lived(ours(1))], nights=nights, absent=("gone",),
        other_specs=(OtherSpec(BEFORE, "Fire", 4),),
    )

    text = read(drawn(rows))

    assert "Soirée sans toi. 01/01." in text
    assert "Le 02/01, 4 pulls en Mage Feu, laissés de côté." in text


def test_what_a_monster_or_an_ability_is_named_cannot_break_the_page() -> None:
    rows = facts(
        [lived(ours(1))], held=[buff(ours(1), 0, 50_000, 6673, PRIEST)],
        abilities={6673: "<b>Shout</b>"},
    )

    assert "<b>Shout</b>" not in drawn(rows)

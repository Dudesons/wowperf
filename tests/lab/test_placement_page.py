# ABOUTME: The section on how a raider moves, as drawn: what each state says, and in which words.
# ABOUTME: Read as text, tags aside; the last test writes the page from a whole database.

import json
import re
from pathlib import Path

import pytest

from tests.lab.page_rules import assert_self_contained
from tests.lab.player_page import (
    BEFORE,
    facts,
    html_of,
    lived,
    ours,
    page_of,
    peer,
    placement,
    press,
)
from tests.lab.test_placement_model import (
    CROWD,
    MINE,
    block,
    casting,
    night,
    places,
    split,
)
from tests.lab.test_placement_rows import NIGHT, a_night, kills
from tests.lab.test_player_page import read
from wowperf.lab.placement_model import PlacementBlock
from wowperf.lab.player import write_player_page
from wowperf.lab.store import connect

WAY = [(0.0, 0.0), (10.0, 0.0), (20.0, 0.0), (20.0, 10.0), (20.0, 20.0)]


def section(block: PlacementBlock, peers: int, pulls: int = 1, kills: int = 50) -> str:
    """The section as text, on a page of so many pulls beside so many peers."""
    page = page_of(
        facts(
            [lived(ours(1, BEFORE)), *(lived(ours(1 + n)) for n in range(pulls))],
            [lived(peer(n)) for n in range(peers)], kills=kills,
        )
    )
    html = html_of(page.model_copy(update={"placement": block}))
    assert_self_contained(html)
    return read(html.split('id="deplacements"')[1].split("</section>")[0])


def test_the_two_halves_stand_beside_the_peers() -> None:
    text = section(split(30, ours(1), peers=[peer(n) for n in range(3)]), 3)

    assert "En courant 10,0 % 10,0 %" in text and "À l'arrêt, ou presque 10,0 % 10,0 %" in text
    assert "avec les moments sans position (33,3 % dérivé de ce temps cette soirée)" in text


def test_a_night_without_enough_places_says_so_and_draws_no_half() -> None:
    page_block = split(29, ours(1))
    text = section(page_block, 0)

    assert "Le journal ne donne pas ta position pendant 36,7 %" in text
    assert "En courant" not in text
    html = html_of(page_of(facts([lived(ours(1))])).model_copy(update={"placement": page_block}))
    assert 'id="tip-player.silent.running"' not in html


@pytest.mark.parametrize(
    ("drawn", "peers", "kills", "said"),
    [
        (night(), 12, 50, "Une consigne, ou une habitude ? Le journal ne le dit pas"),
        (night(yards=5), 12, 50, "Aucun moment où tu cours nettement plus que tes pairs."),
        (night(crowd=CROWD[:9]), 9, 50,
         "Il faut 10 pairs pour le dire, et les 50 kills les plus proches n'en ont que 9."),
        (split(30, ours(1)), 0, 50, "Pas de comparaison : aucun joueur"),
        (night(crowd=()), 0, 0, "la page ne peut pas dire où tu cours plus que les autres."),
        (night(mine=MINE[:5]), 12, 50,
         "Il faut 6 pulls de la soirée pour le dire, et tu en as 1."),
        (night(runs=[]), 12, 50,
         "La page ne peut pas le dire : il faut un moment du combat où le journal donne les "
         "déplacements dans 6 de tes pulls et chez 10 pairs."),
        (block(facts([lived(ours(1))], [lived(peer(n)) for n in range(3)]), placement(),
               [*casting(ours(1), 11), *(press(peer(n), 0) for n in range(3))]), 3, 50,
         "Le journal place trop peu de tes pairs quand ils ne lancent rien : il en faut 3 pour "
         "une comparaison."),
    ],
    ids=["a moment", "none", "few peers", "no peer", "no kill", "few pulls",
         "untold", "peers without a place"],
)
def test_each_state_says_what_it_can_and_why_not_the_rest(
    drawn: PlacementBlock, peers: int, kills: int, said: str
) -> None:
    text = section(drawn, peers, kills=kills)

    assert said in text
    assert ("Une consigne, ou une habitude" in text) == bool(drawn.moments)


def test_a_moment_has_its_line_and_its_map() -> None:
    found = night(steps=places(WAY, [(0.0, 30.0)]), others=[[], []])

    text = section(found, 12)
    html = html_of(
        page_of(facts([lived(ours(1, BEFORE)), lived(ours(1))])).model_copy(
            update={"placement": found}
        )
    )

    assert "0:05, P1 pendant 5 secondes 30 30 4 8 0,0 5,0 aucun" in text
    assert "10 yards" in text and "La salle n'est pas dessinée" in text
    assert '<polyline points="2.0,32.0 12.0,32.0 22.0,32.0 22.0,22.0 22.0,12.0"/>' in html
    assert html.count('class="rp"') == 1 and html.count('class="re"') == 1


def test_the_whole_page_is_written_from_the_database_and_names_no_teammate(
    tmp_path: Path,
) -> None:
    con = connect(tmp_path / "lab.duckdb")
    try:
        a_night(con)
        kills(con)
    finally:
        con.close()

    written = write_player_page(tmp_path / "lab.duckdb", "Emberkin", None, NIGHT, tmp_path)

    html = written.path.read_text(encoding="utf-8")
    assert_self_contained(html)
    found = re.search(r'id="deplacements">(.*?)</section>', html, re.S)
    assert found is not None
    text = read(found[1])
    # The raider runs 28 yards in the second window, and so does one teammate.
    assert text.count("pendant 5 secondes") == 1
    assert "0:05, P1 pendant 5 secondes 28 0 0 0,0 0,0 1 Une consigne" in text
    for secret in ("Stonewake", "Bríala", "Кириллица", "Hors-la-loi", "Voleur", "Guerrier"):
        assert secret not in text
    keys = {
        each["key"]: each for each in
        json.loads(written.measures.read_text(encoding="utf-8"))["measures"]
    }
    for key in ("player.silent.running", "player.silent.standing"):
        assert keys[key]["better"] is None and keys[key]["badge"] == "derived"

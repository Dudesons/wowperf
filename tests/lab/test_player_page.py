# ABOUTME: One raider's page as drawn: the rules of every lab page, and what each state says.
# ABOUTME: Read as text, tags aside, so that a sentence is held as the raider reads it.

import re

import pytest

from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.lab.player_page import (
    BEFORE,
    GARROTE,
    KINGSBANE,
    POISON,
    PRIEST,
    RAWLING,
    RUPTURE,
    TONIGHT,
    add,
    buff,
    cycle,
    facts,
    hit,
    hit_whole,
    html_of,
    kept,
    lived,
    on,
    ours,
    page_of,
    peer,
    press,
    presses_of,
    stage_one,
)
from wowperf.adapters.config.toml import load_raid_cooldowns_given_back
from wowperf.lab.cycle_rows import CycleRows
from wowperf.lab.nights import NightFacts
from wowperf.lab.player import file_name
from wowperf.lab.player_rows import OtherSpec, PlayerRows


def drawn(rows: PlayerRows, played: CycleRows | None = None) -> str:
    html = html_of(page_of(rows, played))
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
            "Comparé à 4 Mages Givre d'autres guildes, sans Infusion de puissance. Les parts par "
            "cible sont lues à côté des 5 pairs, quoi qu'ils aient reçu.",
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
            "aucun des 3 pairs dont les améliorations sont lues n'a joué comme toi",
        ),
        (
            beside(4, read=frozenset({ours(1)})),
            "les améliorations d'aucun des 4 pairs n'ont été lues, et il en faut 3.",
        ),
        (
            beside(4, read=frozenset({ours(1), peer(0)})),
            "les améliorations d'un seul des 4 pairs ont été lues, et il en faut 3.",
        ),
        (
            beside(4, read=frozenset({ours(1), peer(0), peer(1)})),
            "les améliorations de 2 seulement des 4 pairs ont été lues, et il en faut 3.",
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
            "le labo n'a pas assez de kills d'autres guildes qu'il puisse mettre à côté de cette "
            "soirée.",
        ),
    ],
    ids=["even", "uneven", "uneven, one", "uneven, none", "uneven, no peer read",
         "uneven, one peer read", "uneven, two peers read", "unread", "few", "few, one",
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
    assert "01/01 : tu jouais sans Infusion de puissance." in text
    # One peer alone played as the raider did: no figure is read beside anyone that night.
    assert "ne se lisent pas à côté des mêmes pairs" not in text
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
        (facts([lived(ours(1)), lived(ours(1, BEFORE))]), "Ta soirée, et ta précédente."),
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
    rows = facts([lived(ours(1), p1=9_000)], [lived(peer(n)) for n in range(4)])

    text = read(drawn(rows))

    assert "Aucune phase où tu aies été en vie au moins 10 secondes" in text
    # Nothing is drawn, so nothing is said to be read beside anyone.
    assert "Comparé à" not in text


def test_every_drawing_has_its_tooltip_with_the_range_and_the_nights() -> None:
    html = drawn(beside(5, given=1))

    assert_every_tooltip_is_named(html)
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
    assert "02/01 : 4 pulls en Mage Feu, laissés de côté." in text


def test_what_a_monster_or_an_ability_is_named_cannot_break_the_page() -> None:
    rows = facts(
        [lived(ours(1))], held=[buff(ours(1), 0, 50_000, 6673, PRIEST)],
        abilities={6673: "<b>Shout</b>"},
    )

    assert "<b>Shout</b>" not in drawn(rows)


def test_an_earlier_night_played_otherwise_is_not_read_beside_the_same_peers() -> None:
    mine = [lived(ours(1)), lived(ours(1, BEFORE))]
    peers = [lived(peer(n)) for n in range(4)]
    given = [buff(ours(1, BEFORE), 0, 15_000)]
    told = "les dégâts de cette soirée-là ne se lisent pas à côté des mêmes pairs."

    assert (
        "01/01 : tu jouais avec Infusion de puissance, et " + told
        in read(drawn(facts(mine, peers, held=given)))
    )
    healer = read(drawn(facts(mine, peers, held=given, role="healer")))
    alone = read(drawn(facts(mine, held=given)))
    for text in (healer, alone):
        assert "01/01 : tu jouais avec Infusion de puissance." in text and told not in text


def test_an_earlier_night_whose_buffs_were_not_read_says_so_beside_the_peers() -> None:
    mine = [lived(ours(1)), lived(ours(1, BEFORE))]
    peers = [lived(peer(n)) for n in range(4)]
    read_seats = frozenset({ours(1), *(peer(n) for n in range(4))})

    text = read(drawn(facts(mine, peers, read=read_seats)))

    assert (
        "01/01 : tes améliorations n'ont pas été lues, donc la page ne sait pas si les dégâts de "
        "cette soirée-là se lisent à côté des mêmes pairs." in text
    )


@pytest.mark.parametrize(
    ("given", "said"),
    [(0, "Le seul pair dont les améliorations sont lues est dans le même cas."),
     (1, "Le seul pair dont les améliorations sont lues n'est pas dans le même cas.")],
)
def test_a_single_peer_read_is_told_in_the_singular(given: int, said: str) -> None:
    rows = beside(4, given=given, read=frozenset({ours(1), peer(0)}))

    assert said in read(drawn(rows))


def test_peers_none_of_whom_received_the_same_are_told_in_the_negative() -> None:
    text = read(drawn(beside(3, given=3)))

    assert "Ce n'est le cas d'aucun des 3 pairs dont les améliorations sont lues." in text
    assert "aussi le cas" not in text


def test_nights_stay_side_by_side_only_where_there_are_several() -> None:
    told = "Tes soirées restent côte à côte."

    assert told not in read(drawn(facts([lived(ours(1))])))
    assert told in read(drawn(facts([lived(ours(1)), lived(ours(1, BEFORE))])))


def test_a_share_is_read_beside_every_peer_and_a_rate_beside_those_who_received_the_same() -> None:
    html = drawn(beside(5, given=1))

    def tip(key: str) -> str:
        [found] = re.findall(rf'id="tip-player\.{key}"[^>]*>(.*?)</div>', html, re.S)
        return str(found)

    assert "Mages Givre des kills proches : médiane" in tip(r"share\.1\.702")
    assert "sur 5" in tip(r"share\.1\.702")
    assert "Mages Givre dans ta situation : médiane" in tip(r"rate\.1\.702")
    assert "sur 4" in tip(r"rate\.1\.702")


def test_what_follows_a_first_death_is_not_called_time_dead() -> None:
    """A player brought back is alive again, and the page reads them no further."""
    text = read(drawn(facts([lived(ours(1), p1=20_000, reach_ms=200_000)])))

    assert "90,0 % de tes pulls après ta première mort" in text
    assert "passé mort" not in text


def test_a_healer_s_method_says_nothing_of_the_damage_it_does_not_read() -> None:
    text = read(drawn(beside(4, role="healer")))

    assert "Tes dégâts par seconde ne sont mis à côté" not in text
    assert "Ceux de tes familiers sont les tiens" not in text
    assert "phase par phase" not in text and "Une phase compte" not in text


def test_the_method_says_on_what_ground_a_defensive_is_judged_ready() -> None:
    """The log does not show a long cooldown ready before its first press: a measured rule says
    so, and the page says where it can be wrong."""
    given_back = f"{load_raid_cooldowns_given_back():g}"
    text = read(drawn(beside(4)))

    assert (
        "Ce qu'il te restait. Tes défensifs et tes consommables jugés prêts, avec leur recharge "
        "de base, sans talents. Un défensif dont la recharge de base est d'au moins "
        f"{given_back} s est jugé dès la première seconde du pull : le jeu rend ceux-là entre "
        "deux pulls, ce qui est mesuré sur nos journaux de pulls répétés et que le jeu n'écrit "
        "nulle part. Au premier pull sur un boss, ou après un pull de quelques secondes, rien "
        "ne le montre : prêt peut y être faux. « Pas touché du pull »"
    ) in text
    assert "que le journal montre prêts" not in text


def test_pulls_left_out_are_said_whatever_left_them_out() -> None:
    nights = tuple(
        NightFacts(report_code=code, report_start_ms=86_400_000 * at)
        for at, code in enumerate(("gone", "gone too", TONIGHT))
    )
    rows = facts(
        [lived(ours(1))], nights=nights, absent=("gone", "gone too"),
        other_specs=(OtherSpec(TONIGHT, None, 1),),
    )
    rows = rows._replace(choice=rows.choice._replace(left_out=(3, 4)))

    text = read(drawn(rows))

    assert "Soirées sans toi. 01/01, 02/01." in text
    assert (
        "03/01 : 1 pull dans une spécialisation que le journal ne donne pas, laissé de côté."
        in text
    )
    assert "Autre difficulté. 2 pulls de cette soirée, laissés de côté." in text


def test_two_raiders_never_share_a_file() -> None:
    """The slug drops accents and other alphabets: `Bríala` and `Briala` have one."""
    names = ["Bríala", "Briala", "Кириллица", "Emberkin", "Emberkin-Kirin Tor", "Emberkin-Hyjal"]

    files = [file_name(name) for name in names]

    assert files == [
        "bríala", "briala", "кириллица", "emberkin", "emberkin-kirin-tor", "emberkin-hyjal"
    ]
    # The same name, its accent written as a mark of its own.
    assert file_name("Bri\u0301ala") == "bríala"
    assert file_name("../a:b") == "a-b"


def cycle_of(html: str) -> str:
    """The cycle's own section, as the raider reads it."""
    [section] = re.findall(r'<section class="band[^"]*" id="cycle">.*?</section>', html, re.S)
    return read(section)


def a_whole_cycle() -> CycleRows:
    """Something in each of the block's tables, the raider beside four peers."""
    seats = [ours(1), *(peer(n) for n in range(4))]
    return cycle(
        casts=[
            *presses_of(ours(1), 5), press(ours(1), 20_000, KINGSBANE),
            *(row for seat in seats[1:] for row in presses_of(seat, 4, GARROTE)),
        ],
        visits=stage_one(seats), hit=hit_whole(seats),
        on_enemies=[
            on(ours(1), 0, 50_000), on(ours(1), 0, 90_000, POISON),
            on(ours(1), 0, 9_000, target=RAWLING, instance=1),
        ],
        kept=[kept(ours(1), 0, 40_000), kept(ours(1), 0, 90_000, POISON)],
        lives=[add(ours(1), 1, 0, None)],
    )


def test_the_cycle_s_tables_state_the_raider_beside_every_peer() -> None:
    html = drawn(beside(4, given=1), a_whole_cycle())
    text = cycle_of(html)

    assert "Comparé aux 4 pairs, quoi qu'ils aient reçu." in text
    assert "Garrote jamais lancé dans ce qui est lu 0,0 2,4" in text
    assert "Rupture 3,0 0,0" in text
    assert "Kingsbane recharge 1 min 50,0 % — 0:20 —" in text
    assert "Rupture Ula'tek, P1 50,0 % 0,0 %" in text
    assert "Les autres affaiblissements que tu poses, toi ou les pairs : 1" in text
    assert "Deadly Poison Ula'tek, P1 90,0 % 0,0 %" in text
    assert "Les autres améliorations que tu te donnes, toi ou les pairs : 1" in text
    assert "Pas lu sur Blightscale Rawling" in text
    assert "Une amélioration posée avant le pull et jamais touchée pendant" in text
    for figure in ("casts.703", "cooldown.385627", "first.385627", "silent", "own.1943"):
        assert f'data-tip="tip-player.{figure}"' in html
    assert_every_tooltip_is_named(html)


def test_a_spell_s_art_stands_beside_its_name() -> None:
    html = drawn(beside(4), a_whole_cycle())

    assert "https://wow.zamimg.com/images/wow/icons/medium/art.jpg" in html


@pytest.mark.parametrize(
    ("rows", "said"),
    [
        (beside(2), "Pas de comparaison : 2 joueurs de ta spécialisation dans les 50 kills"),
        (beside(2, role="healer"), "Pas de comparaison : 2 joueurs de ta spécialisation"),
        (beside(0, kills=0), "Pas de comparaison : le labo n'a pas assez de kills"),
        (
            beside(4, read=frozenset(peer(n) for n in range(4))),
            "Les améliorations et les affaiblissements de tes pulls de cette soirée n'ont pas été "
            "lus : la page ne sait pas ce que tu maintiens.",
        ),
        (
            beside(4, read=frozenset({ours(1), peer(0), peer(1), peer(2)})),
            "Ce que tu maintiens Comparé aux 3 pairs sur 4 chez qui cela a été lu.",
        ),
        (
            beside(4, read=frozenset({ours(1), peer(0), peer(1)})),
            "Pas de comparaison de ce que tu maintiens : cela n'a été lu que chez 2 des 4 pairs, "
            "et il en faut 3.",
        ),
        (
            beside(4, read=frozenset({ours(1)})),
            "Pas de comparaison de ce que tu maintiens : cela n'a été lu chez aucun des 4 pairs, "
            "et il en faut 3.",
        ),
        (
            facts([lived(ours(1)), lived(ours(2))], read=frozenset({ours(1)})),
            "Lu sur 1 de tes 2 pulls.",
        ),
    ],
    ids=["few", "few, a healer", "no kill", "ours unread", "three peers read",
         "two peers read", "no peer read", "read in part"],
)
def test_the_cycle_says_beside_whom_it_is_read_or_why_beside_no_one(
    rows: PlayerRows, said: str
) -> None:
    assert said in cycle_of(drawn(rows, a_whole_cycle()))


def test_a_cycle_with_nothing_in_a_table_says_so_in_its_place() -> None:
    text = cycle_of(drawn(beside(4)))

    assert "Aucun sort lancé" in text
    assert "Aucun des gros temps de recharge" in text
    assert "Aucun affaiblissement à lire" in text
    assert "Aucune amélioration à lire" in text
    assert "Pas lu sur" not in text and "Les autres" not in text
    assert "chez qui cela a été lu" not in text


def test_a_spell_whose_name_is_markup_cannot_break_the_page() -> None:
    rows = a_whole_cycle()
    bold = "<b>Rupture</b>"
    renamed = rows._replace(
        casts=[row._replace(name=bold) if row.name == RUPTURE else row for row in rows.casts],
        spells={**rows.spells, bold: rows.spells[RUPTURE]},
    )

    assert bold not in drawn(beside(4), renamed)

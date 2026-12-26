# ABOUTME: The section on how a raider moves, as drawn: what each state says, and in which words.
# ABOUTME: Read as text, tags aside; the last test writes the page from a whole database.

import json
import os
import re
from importlib.resources import files
from pathlib import Path

import pytest

from tests.lab.page_rules import assert_self_contained
from tests.lab.player_page import (
    BEFORE,
    BOSS,
    RAWLING,
    VENOM,
    facts,
    html_of,
    lived,
    ours,
    page_of,
    peer,
    placement,
    press,
)
from tests.lab.rows import ability, actor, enemy_cast, put, taken
from tests.lab.test_placement_model import (
    CROWD,
    ENEMIES,
    MINE,
    block,
    casting,
    night,
    places,
    pulls_at,
    split,
    strikes,
    thrown,
)
from tests.lab.test_placement_rows import MATE, ME, NIGHT, a_night, kills
from tests.lab.test_player_page import read
from wowperf.lab.placement import Moves
from wowperf.lab.placement_model import Around, PlacementBlock
from wowperf.lab.placement_rows import Seen
from wowperf.lab.player import write_player_page
from wowperf.lab.readings import TargetKind
from wowperf.lab.spell_facts import Spell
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
        (night(yards=5), 12, 50,
         "Aucun moment où tu cours nettement plus que tes pairs, ni où tu es projeté ou bondis "
         "bien plus souvent qu'eux."),
        (thrown(), 12, 50, "Une consigne, ou une habitude ? Le journal ne le dit pas"),
        (night(crowd=CROWD[:9]), 9, 50,
         "Il faut 10 pairs pour le dire, et les 50 kills les plus proches n'en ont que 9."),
        (split(30, ours(1)), 0, 50, "Pas de comparaison : aucun joueur"),
        (night(crowd=()), 0, 0, "la page ne peut pas dire où tu bouges plus que les autres."),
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
    ids=["a run", "none", "a leap", "few peers", "no peer", "no kill", "few pulls",
         "untold", "peers without a place"],
)
def test_each_state_says_what_it_can_and_why_not_the_rest(
    drawn: PlacementBlock, peers: int, kills: int, said: str
) -> None:
    text = section(drawn, peers, kills=kills)

    assert said in text
    assert ("Une consigne, ou une habitude" in text) == bool(drawn.moments or drawn.leaps)


def test_a_moment_has_its_line_and_its_map() -> None:
    found = night(steps=places(WAY, [(0.0, 30.0)]), others=[Moves([], []), Moves([], [])])

    text = section(found, 12)
    html = html_of(
        page_of(facts([lived(ours(1, BEFORE)), lived(ours(1))])).model_copy(
            update={"placement": found}
        )
    )

    assert "0:05, P1, pendant 5 secondes 30 30 4 8 0,0 5,0 aucun" in text
    assert "Tu cours plus loin" in text and "Tu es projeté, ou tu bondis" not in text
    assert "10 yards" in text and "La salle n'est pas dessinée" in text
    assert re.findall(r'<line stroke-width="[^"]+" (x1[^/]+)/>', html) == [
        'x1="2.0" y1="32.0" x2="2.0" y2="32.0"', 'x1="2.0" y1="32.0" x2="12.0" y2="32.0"',
        'x1="12.0" y1="32.0" x2="22.0" y2="32.0"',
        'x1="22.0" y1="32.0" x2="22.0" y2="22.0"', 'x1="22.0" y1="22.0" x2="22.0" y2="12.0"',
    ]
    assert [html.count(f'class="{each}"') for each in ("rp", "rs", "re", "leapt")] == [1, 1, 1, 0]
    # Neither a leap, nor a boss, nor a pull left out: the page speaks of none.
    for absent in ("projeté, ou un bond", "un boss frappe au corps", "Sur les", "hors de la carte"):
        assert absent not in text


THROW = [(0.0, 0.0), (13.0, 0.0), (41.0, 0.0), (42.0, 0.0), (43.0, 0.0)]


def spell(ability_id: int, name: str) -> Spell:
    return Spell(
        tip_id=f"tip-spell-{ability_id}", name=name, read=False, icon=None, sentence=None,
        caster=None, many_casters=False, share=None, high_share=None, over_time=False, deaths=0,
        classes=(),
    )


def drawn_page(found: PlacementBlock, spells: dict[int, Spell] | None = None) -> str:
    return html_of(
        page_of(facts([lived(ours(1, BEFORE)), lived(ours(1))])).model_copy(
            update={"placement": found, "spells": spells or {}}
        )
    )


def test_a_leap_says_how_often_what_touches_them_and_what_it_is_tied_to() -> None:
    found = thrown(
        steps=places(THROW, []), enemies=ENEMIES,
        casts={"Mephitic Thrash": Seen(801, pulls_at(5_000))},
        hits={"Fester Burst": Seen(802, pulls_at(7_000))},
        strikes=strikes(MINE[:5], (BOSS, 6_000, 40, 0)) | strikes(MINE[5:], (BOSS, 6_000, 90, 0)),
    ).model_copy(update={"is_tank": True})
    around = found.leaps[0].around.model_copy(
        update={"before": TargetKind(name="Ula'tek", game_id=BOSS),
                "after": TargetKind(name="Blightscale Rawling", game_id=RAWLING)}
    )
    found = found.model_copy(
        update={"leaps": (found.leaps[0].model_copy(update={"around": around}),)}
    )

    html = drawn_page(found, {802: spell(802, "Fester Burst")})
    text = read(html.split('id="deplacements"')[1].split("</section>")[0])

    assert (
        "0:07, P1 Au même instant, tu es touché par Fester Burst Lancé alors : Mephitic Thrash "
        "Tu tiens Ula'tek avant, Blightscale Rawling après 6 sur 6 5 sur 5 2 sur 10 28 aucun"
    ) in text
    assert "Chaque moment te compare aux seuls tanks que le même ennemi frappe" in text
    assert "À 14 yards ou plus en une seconde, personne ne court" in text
    assert "Tu cours plus loin" not in text
    assert "projeté, ou un bond" in text and "là où un boss frappe au corps à corps" in text
    assert "Sur les 5 pulls, de 6, où les boss sont à cette place." in text
    assert html.count('class="leapt"') == 1
    assert re.findall(r'class="(rb[^"]*)" style="left:([^%]+)%[^>]*>([^<]+)<', html) == [
        ("rb rb-l", "89.4", "Ula&#39;tek")
    ]
    assert 'data-tip="tip-spell-802"' in html and 'id="tip-spell-802"' in html


@pytest.mark.parametrize(
    ("before", "after", "said"),
    [
        (BOSS, BOSS, "Tu frappes surtout Ula'tek avant et après"),
        (BOSS, None, "Tu frappes surtout Ula'tek avant 6 sur 6"),
        (None, BOSS, "Tu frappes surtout Ula'tek après 6 sur 6"),
        (None, None, "0:07, P1 6 sur 6"),
    ],
)
def test_whom_they_fight_is_said_as_far_as_it_is_known(
    before: int | None, after: int | None, said: str
) -> None:
    found = thrown()
    kinds = [
        None if each is None else TargetKind(name="Ula'tek", game_id=each)
        for each in (before, after)
    ]
    leap = found.leaps[0].model_copy(
        update={"around": Around(cast=(), before=kinds[0], after=kinds[1])}
    )

    assert said in read(drawn_page(found.model_copy(update={"leaps": (leap,)})))


def test_a_peer_too_far_to_be_drawn_is_counted_under_the_map() -> None:
    one = night(steps=places(WAY, [(0.0, 90.0)]))
    two = night(steps=places(WAY, [(0.0, 90.0), (0.0, 80.0)]))

    assert "1 pair hors de la carte, plus loin." in read(drawn_page(one))
    assert "2 pairs hors de la carte, plus loin." in read(drawn_page(two))


def test_no_other_sheet_of_the_page_draws_what_the_map_holds() -> None:
    """The theme's `.rl` once moved every dashed segment off its way."""
    html = drawn_page(
        thrown(steps=places(THROW, []), enemies=ENEMIES,
               strikes=strikes(MINE, (BOSS, 6_000, 40, 0)))
    )
    held = html.split('class="rmap"')[1].split("</figure>")[0].split('class="yd"')[0]
    names = {name for each in re.findall(r'class="([^"]+)"', held) for name in each.split()}
    assert {"leapt", "rs", "re", "rb"} <= names
    folder = files("wowperf.lab") / "pages"
    sheets = [folder / name for name in os.listdir(str(folder)) if name.endswith(".css")]
    others = "".join(
        sheet.read_text(encoding="utf-8") for sheet in sheets if sheet.name != "placement.css"
    )

    assert [name for name in names if re.search(rf"\.{name}(?![\w-])", others)] == []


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
    assert "0:05, P1, pendant 5 secondes 28 0 0 0,0 0,0 1 Une consigne" in text
    for secret in ("Stonewake", "Bríala", "Кириллица", "Hors-la-loi", "Voleur", "Guerrier"):
        assert secret not in text
    keys = {
        each["key"]: each for each in
        json.loads(written.measures.read_text(encoding="utf-8"))["measures"]
    }
    for key in ("player.silent.running", "player.silent.standing"):
        assert keys[key]["better"] is None and keys[key]["badge"] == "derived"


def test_the_page_explains_the_spells_and_the_monsters_of_a_moment_and_no_other(
    tmp_path: Path,
) -> None:
    """The raider tanks, and is struck after their run alone, as no peer is before theirs. The
    boss's file has a sentence on the monster, which is what its tooltip holds here."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        a_night(con)
        kills(con)
        con.execute("UPDATE players SET role = 'tank' WHERE class_name NOT IN ('Rogue', 'Warrior')")
        put(con, "abilities", *(
            {**ability(at, name), "report_code": NIGHT}
            for at, name in ((801, "Mephitic Thrash"), (802, "Fester Burst"))
        ))
        for n in range(1, 7):
            put(con, "actors", actor(n, 701, "The one it names", report_code=NIGHT, game_id=265_644,
                                     sub_type="Boss"))
            put(con, "damage_taken", taken(n, 0, 12_000, ME, 10, report_code=NIGHT, source_id=701,
                                           ability_id=1, resource_actor=2, x=0, y=0))
            # Both spells hurt a teammate, or neither would have anything to explain.
            put(con, "damage_taken", *(
                taken(n, at, 13_000, MATE, 10, report_code=NIGHT, source_id=701, ability_id=at)
                for at in (801, 802)
            ))
        # On four pulls of six, and in four windows of twenty-four: a spell of the run, and one
        # of a moment the page says nothing of.
        put(con, "enemy_casts", *(
            enemy_cast(n, seq, at_ms, ability_id, report_code=NIGHT)
            for n in range(1, 5)
            for seq, (at_ms, ability_id) in enumerate(((6_000, 801), (16_000, 802)))
        ))
    finally:
        con.close()

    written = write_player_page(tmp_path / "lab.duckdb", "Emberkin", None, NIGHT, tmp_path)

    html = written.path.read_text(encoding="utf-8")
    text = read(html.split('id="deplacements"')[1].split("</section>")[0])
    assert "Lancé alors : Mephitic Thrash Tu tiens The one it names après" in text
    for tip in ("tip-spell-801", "tip-mob-265644"):
        assert f'data-tip="{tip}"' in html and f'id="{tip}"' in html
    assert "tip-spell-802" not in html


def test_a_cast_the_block_does_not_name_keeps_the_tooltip_the_rest_of_the_page_asks_for() -> None:
    """The survival names Venom Bolt; nothing names the third spell, which no enemy casts."""
    page = page_of(
        facts([lived(ours(1))]),
        placed=placement(casts={"Venom Bolt": Seen(VENOM, []), "Other": Seen(805, [])}),
        spells={at: spell(at, "") for at in (VENOM, 805, 806)},
    )

    assert set(page.spells) == {VENOM, 806}

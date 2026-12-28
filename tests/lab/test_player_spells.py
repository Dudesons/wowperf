# ABOUTME: Which of the spells a raider's page names it explains, and with which sentence.
# ABOUTME: By id or by name, on a page as drawn: a panel for each spell explained, and no other.

import html as markup
import re

from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.lab.player_page import (
    BLOCK,
    INFUSION,
    KINGSBANE,
    PEERS_HELD,
    POISON,
    RUPTURE,
    SPELLS,
    buff,
    cycle,
    facts,
    html_of,
    kept,
    lived,
    ours,
    page_of,
    peer,
    press,
    presses_of,
)
from wowperf.lab.glossary import Glossary
from wowperf.lab.player_spells import NO_SENTENCES, PlayerSentences, explain

BLEEDS = "Fait saigner la cible."
VENOM = "Un poison sur les armes."
PRISON = "Une prison de glace."
HASTE = "De la hâte, un instant."
SHOUTS = "Plus de puissance d'attaque pour le raid."


def said(spells: dict[int, str], guards: dict[int, str] | None = None) -> PlayerSentences:
    return PlayerSentences(
        spells=Glossary(spells=spells),
        defensives=Glossary(reviewed="24/12/2026", spells=guards or {}),
    )


def panels(html: str) -> list[str]:
    """What each panel on a player's spell says, tags aside."""
    return [
        markup.unescape(" ".join(re.sub(r"<[^>]+>", " ", body).split()))
        for body in re.findall(
            r'<div class="tipc" id="tip-sort-\d+" role="tooltip" hidden>(.*?)</div>', html, re.S
        )
    ]


def test_a_spell_is_explained_by_the_sentence_of_any_id_of_its_name() -> None:
    """The cast and the effect it leaves have two ids and one name."""
    rows = cycle(names={1943: RUPTURE, 999: RUPTURE, 703: "Garrote"})

    found = explain([(RUPTURE, None), ("Garrote", None)], rows, said({999: BLEEDS}))

    assert {name: each.sentence for name, each in found.items()} == {RUPTURE: BLEEDS}


def test_what_the_page_writes_in_french_is_explained_by_its_id() -> None:
    found = explain(
        [("Infusion de puissance", INFUSION)], cycle(), said({INFUSION: HASTE})
    )

    assert found["Infusion de puissance"].sentence == HASTE


def test_its_own_id_s_sentence_comes_before_another_of_the_same_name() -> None:
    rows = cycle(names={5: "Echo", 6: "Echo"})

    found = explain([("Echo", 6)], rows, said({5: BLEEDS, 6: HASTE}))

    assert found["Echo"].sentence == HASTE


def test_a_defensive_is_explained_by_the_sentence_of_the_defensives_file() -> None:
    found = explain([(BLOCK, None)], cycle(), said({}, {SPELLS[BLOCK]: PRISON}))

    assert found[BLOCK].sentence == PRISON


def test_every_table_that_names_a_player_s_spell_explains_it() -> None:
    page = page_of(
        facts(
            [lived(ours(1))], [lived(peer(n)) for n in range(4)],
            held=[buff(ours(1), 0, 15_000), *PEERS_HELD],
        ),
        cycle(
            casts=[*presses_of(ours(1), 3), press(ours(1), 0, KINGSBANE), press(ours(1), 0, BLOCK)],
            kept=[kept(ours(1), 0, 90_000), kept(ours(1), 0, 90_000, POISON)],
        ),
        sentences=said(
            {
                SPELLS[RUPTURE]: BLEEDS, SPELLS[KINGSBANE]: "Un gros poison.",
                SPELLS[POISON]: VENOM, INFUSION: HASTE, 6673: SHOUTS,
                # On no row of the page: it has no panel.
                SPELLS["Garrote"]: "Un autre saignement.",
            },
            {SPELLS[BLOCK]: PRISON},
        ),
    )

    html = html_of(page)

    assert_self_contained(html)
    assert_every_tooltip_is_named(html)
    assert sorted(panels(html)) == sorted([
        f"Rupture {BLEEDS}", "Kingsbane Un gros poison.", f"Deadly Poison {VENOM}",
        f"Infusion de puissance {HASTE}", f"Battle Shout {SHOUTS}", f"Ice Block {PRISON}",
    ])


def test_a_table_the_page_does_not_draw_explains_nothing() -> None:
    """Our buffs were not read: neither what is kept up nor what is received has a table."""
    page = page_of(
        facts(
            [lived(ours(1))], [lived(peer(n)) for n in range(4)],
            held=PEERS_HELD, read=frozenset(peer(n) for n in range(4)),
        ),
        cycle(
            casts=presses_of(ours(1), 3), kept=[kept(peer(n), 0, 90_000, POISON) for n in range(4)]
        ),
        sentences=said({SPELLS[RUPTURE]: BLEEDS, SPELLS[POISON]: VENOM, 6673: SHOUTS}),
    )

    html = html_of(page)

    assert panels(html) == [f"Rupture {BLEEDS}"]
    assert_every_tooltip_is_named(html)


def test_a_spell_with_no_sentence_is_not_underlined() -> None:
    page = page_of(facts([lived(ours(1))]), cycle(casts=presses_of(ours(1), 3)))

    html = html_of(page)

    assert panels(html) == []
    assert re.search(r"<td>(<i class=\"ic [^>]*></i>)?Rupture</td>", html)


def method(sentences: PlayerSentences) -> str:
    html = html_of(
        page_of(
            facts([lived(ours(1))]), cycle(casts=presses_of(ours(1), 3)), sentences=sentences
        )
    )
    [item] = re.findall(r"<li><b>Ce que fait un sort\.</b>(.*?)</li>", html, re.S)
    return " ".join(item.split())


def test_the_page_says_when_the_sentences_were_reviewed_or_that_they_were_not() -> None:
    unread = method(said({SPELLS[RUPTURE]: BLEEDS}, {SPELLS[BLOCK]: PRISON}))
    assert "Celles des défensifs ont été relues le 24/12/2026." in unread
    assert "Les autres n'ont pas encore toutes été relues par le raid leader." in unread

    read = method(
        PlayerSentences(
            spells=Glossary(reviewed="29/12/2026", spells={SPELLS[RUPTURE]: BLEEDS}),
            defensives=Glossary(reviewed="24/12/2026"),
        )
    )
    assert "Les autres ont été relues le 29/12/2026." in read
    assert "pas encore" not in read


def test_a_page_with_no_sentence_to_read_says_nothing_of_them() -> None:
    page = page_of(
        facts([lived(ours(1))]), cycle(casts=presses_of(ours(1), 3)), sentences=NO_SENTENCES
    )

    assert "Ce que fait un sort" not in html_of(page)

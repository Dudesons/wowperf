# ABOUTME: The night's second view as drawn: the bar, the list, one card a death, the links to it.
# ABOUTME: Each link of the night names as many deaths as it opens, and a card says what it knows.

import re
from html import unescape
from pathlib import Path

import pytest

from tests.lab.card_nights import cheat, external, heal, hit
from tests.lab.contact_nights import contacts, night
from tests.lab.openings import night_html
from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.lab.test_night_model import a_night, death_facts, night_rows, pull_facts, tool
from tests.lab.test_night_page import (
    BADGES,
    DERIVED,
    falls_rows,
    rich_rows,
    tip_text,
    visible_text,
)
from wowperf.adapters.config.toml import load_raid_cooldowns_given_back
from wowperf.domain.analysis.what_hit import LISTED_PERCENT, MARKED_PERCENT
from wowperf.lab.card_rows import CardRows, ExternalFacts, HealFacts, HitFacts
from wowperf.lab.contacts_model import build_contacts
from wowperf.lab.glossary import Glossary
from wowperf.lab.night_model import NightRows, ToolFacts
from wowperf.lab.pages import render

FIELDS = ("type", "joueur", "sort", "phase")
SCRIPT = Path(render.__file__).with_name("deaths.js").read_text(encoding="utf-8")
STYLE = Path(render.__file__).with_name("deaths.css").read_text(encoding="utf-8")


def said(html: str) -> str:
    """The text of a part of the page, its tags dropped where they part no word."""
    return " ".join(re.sub(r"<[^>]+>", "", html.replace("><", "> <")).split())


def deaths_of(html: str) -> str:
    """The second view, from its first tag to the tooltips after it."""
    return html[html.index('<div id="les-morts">'):].split('<div class="tipc"')[0]


def night_of(html: str) -> str:
    return html[html.index('<div id="la-soiree">'):html.index('<div id="les-morts">')]


def listed(html: str) -> list[dict[str, str]]:
    """The deaths of the list, each with what the filters read of it."""
    return [
        dict(re.findall(r'data-(\w+)="([^"]*)"', row))
        for row in re.findall(r"<li (data-mort=[^>]*)>", html)
    ]


def opened(html: str, link: str) -> int:
    """How many deaths of the list a link of the night opens, by the four choices it makes."""
    chosen = dict(re.findall(r'data-only-(\w+)="([^"]*)"', link))
    assert set(chosen) == set(FIELDS)
    return sum(
        all(chosen[field] in ("", row[field]) for field in FIELDS) for row in listed(html)
    )


def card(html: str, key: str) -> str:
    return html[html.index(f'id="mort-{key}"'):].split("</article>")[0]


def lines(html: str) -> list[str]:
    """The lines of a card's two lists of defensives."""
    return [said(line) for line in re.findall(r'<div class="st">(.*?)</div>', html, re.S)]


def one_death(
    *hits: HitFacts,
    externals: tuple[ExternalFacts, ...] = (),
    heals: tuple[HealFacts, ...] = (),
) -> str:
    """The card of a night of one death."""
    rows = night_rows(deaths=[death_facts(1, 1, 30)])
    cards = CardRows(hits=hits, externals=externals, heals=heals)
    return card(night_html(rows.model_copy(update={"cards": cards})), "1-1")


def one_death_with(*tools: ToolFacts) -> str:
    """The card of a night of one death, with what the player had at it."""
    rows = night_rows(deaths=[death_facts(1, 1, 30)], tools=list(tools))
    return card(night_html(rows), "1-1")


PAGE = night_html(rich_rows())
FALLS = night_html(falls_rows())


def test_every_death_is_listed_under_its_pull_and_has_its_card() -> None:
    keys = ["1-1", "1-2", "1-3", "1-4", "3-1", "4-1", "5-1"]

    assert [row["mort"] for row in listed(FALLS)] == keys
    assert re.findall(r'<article class="mort card" id="mort-([^"]+)"', FALLS) == keys
    assert re.findall(r'<a href="#mort-([^"]+)"><i', deaths_of(FALLS)) == keys
    assert [said(head) for head in re.findall(r'<li class="pl"[^>]*>(.*?)</li>', FALLS)] == [
        "Pull 1 4:00, wipe à 12,3 %", "Pull 3 5:00, kill", "Pull 4 2:00, wipe",
        "Pull 5 3:20, wipe à 30,0 %",
    ]


def test_with_no_script_both_views_and_every_card_show() -> None:
    """The script hides them, so a page whose script does not run loses nothing."""
    hidden = re.findall(r"<(\w+)[^>]*\shidden[ >]", night_of(FALLS) + deaths_of(FALLS))

    assert hidden == ["button"]
    assert '<button type="button" class="tb" id="f-tout" hidden>' in FALLS


def test_the_bar_leads_to_both_views_and_counts_the_deaths() -> None:
    bar = FALLS[FALLS.index('<nav class="nav"'):FALLS.index("</nav>")]

    assert re.findall(r'href="#([^"]+)"', bar) == ["la-soiree", "les-morts"]
    assert said(bar).endswith("Les morts 7")


def test_each_mark_of_the_timeline_opens_the_card_of_its_death() -> None:
    marks = re.findall(
        r'<a href="#mort-([^"]+)" class="dt [^>]*aria-label="([^"]+)"', night_of(FALLS)
    )

    assert [key for key, _ in marks] == [row["mort"] for row in listed(FALLS)]
    for key, label in marks:
        player, *_, clock = label.split(", ")
        assert f" · {clock} · " in said(card(FALLS, key)) and f"<h3>{player} " in card(FALLS, key)


def test_a_mark_leads_by_the_page_s_number_of_the_pull_not_the_log_s() -> None:
    html = night_html(night_rows(
        pulls=[
            pull_facts(9, start_s=1_000, length_s=240), pull_facts(7, start_s=2_000, length_s=60),
        ],
        deaths=[death_facts(7, 1, 30), death_facts(9, 1, 40)],
    ))

    assert re.findall(r'<a href="#mort-([^"]+)" class="dt ', html) == ["1-1", "2-1"]


def test_each_bar_of_what_kills_opens_as_many_deaths_as_it_counts() -> None:
    killers = FALLS[FALLS.index('id="tueurs"'):FALLS.index('id="pulls"')]
    links = re.findall(r"<a (href=\"#les-morts\"[^>]*)>(\d+)</a>", killers)

    assert [int(count) for _, count in links] == [opened(FALLS, link) for link, _ in links]
    assert [int(count) for _, count in links] == [1, 1, 2, 1, 5, 1, 1, 1, 1]
    assert re.findall(r'<b><a [^>]*aria-label="([^"]+)">(\d+)</a></b>', killers) == [
        ("Voir ces 5 morts", "5"), ("Voir cette mort", "1"), ("Voir cette mort", "1")
    ]


def test_each_player_of_the_three_tables_opens_their_own_deaths() -> None:
    tables = PAGE[PAGE.index('id="defensifs"'):].split("</section>")[0]
    links = re.findall(r'<td data-l="Joueur"><a (href="#les-morts"[^>]*)>([^<]+)</a>', tables)

    assert [(name, opened(PAGE, link)) for link, name in links] == [
        ("Emberkin", 5), ("Stonewake", 1), ("Emberkin", 5), ("Emberkin", 5)
    ]


@pytest.mark.parametrize(
    ("ability_id", "phase_id", "words", "deaths"),
    [
        (900, 1, ["Voir ces 5 morts une par une"], [5]), (900, 2, ["Voir cette mort"], [1]),
        (901, 1, ["Voir cette mort"], [1]), (901, 2, [], []),
    ],
)
def test_a_contact_block_opens_the_deaths_of_its_ability_in_its_phase(
    ability_id: int, phase_id: int, words: list[str], deaths: list[int]
) -> None:
    """The ability also killed in another phase, and another ability in this one: a link that
    named one of the two alone would open too many."""
    rows = rich_rows()
    second, other = death_facts(2, 1, 20), death_facts(2, 2, 25, ability_id=901)
    rows = rows.model_copy(update={"deaths": (
        *rows.deaths, second.model_copy(update={"phase_id": 2}),
        other.model_copy(update={"phase_id": 1}),
    )})
    html = night_html(rows, contacts=build_contacts(night(contacts(ability_id, phase_id))))
    found = re.findall(r'<p class="see"><a ([^>]*)>([^<]+)</a></p>', html)

    assert [text for _, text in found] == words
    assert [opened(html, link) for link, _ in found] == deaths


def test_a_contact_block_of_one_death_says_it_in_the_singular() -> None:
    rows = night_rows(deaths=[death_facts(1, 1, 30)])
    html = night_html(rows, contacts=build_contacts(night(contacts(900, None))))

    assert "Voir cette mort</a>" in html


def test_a_card_opens_on_its_pull_its_moment_its_phase_and_how_it_came() -> None:
    assert said(card(PAGE, "1-1")).split(" La vie")[0].endswith(
        "Pull 1 · 1re mort · 0:30 · P1 · En moins d'1 s, 4 coups en 0,3 s "
        "Emberkin Frost, mort sur Venom Bolt"
    )
    assert "2e mort · 0:41" in said(card(PAGE, "1-2"))


def test_a_card_with_no_phase_no_named_ability_or_a_fall_says_so() -> None:
    assert "1re mort · 0:20 · Indéterminé" in said(card(PAGE, "4-1"))
    assert "Frost, mort sur capacité non nommée" in said(card(PAGE, "4-1"))
    assert "Stonewake Frost, chute, aucun coup fatal nommé" in said(card(FALLS, "5-1"))


def test_a_phase_the_night_has_no_name_for_is_said_so_on_the_card_and_in_the_list() -> None:
    html = night_html(night_rows(
        deaths=[death_facts(1, 1, 30).model_copy(update={"phase_id": 4})]
    ))

    assert "0:30 · phase inconnue · En moins" in said(card(html, "1-1"))
    assert '<option value="4">phase inconnue</option>' in deaths_of(html)


def test_the_sentence_balances_the_last_seconds() -> None:
    assert (
        "La vie était à 100 % à 9,4 s de la mort. Le coup fatal a pris ce qui restait : 30 %. "
        "En 10 secondes : 86 % d'une vie prise, boucliers compris. Soins reçus : 5 %, boucliers "
        "reçus : 31 %."
    ) in said(card(PAGE, "1-1"))


@pytest.mark.parametrize(
    ("took", "healed", "shielded", "words"),
    [
        (
            2_000, 0, 10_000,
            "Le coup fatal a pris ce qui restait : moins de 1 %. En 10 secondes : moins de 1 % "
            "d'une vie prise, boucliers compris. Soins reçus : 0 %, boucliers reçus : 1 %.",
        ),
        (
            10_000, 10_000, 2_000,
            "Le coup fatal a pris ce qui restait : 1 %. En 10 secondes : 1 % d'une vie prise, "
            "boucliers compris. Soins reçus : 1 %, boucliers reçus : moins de 1 %.",
        ),
    ],
    ids=["less than one", "one"],
)
def test_the_sentence_reads_the_same_with_none_one_or_less_than_one(
    took: int, healed: int, shielded: int, words: str
) -> None:
    drawn = one_death(
        hit(0, 0, 0).model_copy(update={"took": took, "lost": took}),
        heals=(heal(900, healed), heal(800, shielded, soak=True)),
    )

    assert words in said(drawn)


def test_the_sentence_leaves_out_what_the_log_does_not_say() -> None:
    assert "La vie était" not in card(PAGE, "3-1") and "coup fatal a pris" not in card(PAGE, "3-1")
    assert "En 10 secondes : 100 % d'une vie prise" in said(card(PAGE, "3-1"))
    # One death has no life to set its hit against, the other has a life and no hit.
    for key in ("4-1", "1-3"):
        assert "En 10 secondes" not in card(PAGE, key) and "<p>" not in card(PAGE, key)


def test_the_curve_is_drawn_with_its_marks_and_its_end_shaded() -> None:
    drawn = card(PAGE, "1-1")

    assert re.findall(r'<rect class="fz" x="([^"]+)"', drawn) == ["629.8"]
    # The unnamed ability took a fifth of a life too, but the page has no art of it.
    icons = re.findall(r'<foreignObject [^>]*><i class="ic ([^"]+)"></i></foreignObject>', drawn)
    assert icons == ["i-spell_x"] * 3
    assert re.findall(r"<text [^>]*>([^<]+)</text>", drawn) == [
        "100 %", "0 %", "−10 s", "−8 s", "−6 s", "−4 s", "−2 s", "mort"
    ]


def test_an_icon_of_the_curve_fills_its_place_and_takes_no_pointer() -> None:
    """The class sizes an icon for a line of text; on the curve its box does."""
    assert ".lf foreignObject{pointer-events:none}" in STYLE
    assert ".lf .ic{display:block;width:100%;height:100%;margin:0}" in STYLE


def test_the_curve_tells_the_life_the_log_writes_from_what_is_computed() -> None:
    drawn = card(PAGE, "1-1")

    # One dot for each hit that states a life: not the shielded one, nor any heal.
    assert len(re.findall(r"<circle ", drawn)) == 5
    assert (
        "Un point : la vie que le journal écrit mesuré Entre deux points, c'est du calcul : "
        "chaque coup retiré, chaque soin ajouté dérivé"
    ) in said(drawn)


def test_the_line_is_solid_and_the_dots_are_ringed() -> None:
    assert "dasharray" not in STYLE and "dasharray" not in card(PAGE, "1-1")
    [ring] = re.findall(r"\.lf circle{([^}]+)}", STYLE)
    assert "stroke:var(--bg)" in ring and "fill:" in ring


def test_a_death_in_one_blow_has_a_curve_and_no_shaded_end() -> None:
    drawn = card(PAGE, "1-4")

    assert "<polyline" in drawn
    assert 'class="fz"' not in drawn and "La fin :" not in drawn


@pytest.mark.parametrize("key", ["1-2", "1-3", "3-1", "4-1"])
def test_a_life_first_read_at_the_death_or_never_is_not_drawn(key: str) -> None:
    drawn = card(PAGE, key)

    assert "<polyline" not in drawn
    assert "Le journal ne donne pas assez souvent sa vie pour la tracer." in drawn
    assert "Un point :" not in drawn


def test_what_hit_is_a_row_an_ability_with_its_part_of_the_end() -> None:
    table = card(PAGE, "1-1").split("<table")[1].split("</table>")[0]
    rows = [
        [said(cell) for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        for row in table.split("<tbody>")[1].split("</tr>") if row.strip()
    ]

    # The keyboard opens the tooltips of the two headers, as it does every other.
    assert re.findall(r' tabindex="0" data-tip="tip-m-(\w+)"', table) == ["taken", "last"]
    assert [row for row in rows if row] == [
        ["Bolt 900", "4", "30 %", "65 %", "65 %"], ["Capacité non nommée", "1", "20 %", "20 %", "—"]
    ]
    assert f"Et 1 autre sort à moins de {LISTED_PERCENT} % d'une vie." in said(card(PAGE, "1-1"))


def test_an_ability_that_hit_and_killed_no_one_has_its_tooltip_too() -> None:
    rows = rich_rows()
    known = rows.spells[0].model_copy(update={"ability_id": 901})
    html = night_html(rows.model_copy(update={"spells": (*rows.spells, known)}))

    assert 'data-tip="tip-spell-901"' in card(html, "1-4").split("<table")[1]
    assert "Bolt 901" in tip_text(html, "tip-spell-901")


def test_several_small_abilities_are_counted_in_the_plural() -> None:
    small = [
        hit(900 - each, 0, None, 910 + each).model_copy(update={"took": 5_000}) for each in (1, 2)
    ]

    assert "Et 2 autres sorts à moins de" in said(one_death(*small, hit(0, 50, 0)))


def test_an_end_that_is_not_known_has_no_column() -> None:
    fall = card(FALLS, "5-1")

    assert "tip-m-taken" in fall and "tip-m-last" not in fall and "Dont à la fin" not in fall


@pytest.mark.parametrize("key", ["1-3", "4-1"])
def test_a_death_with_no_hit_or_no_life_says_the_log_does_not_say(key: str) -> None:
    drawn = card(PAGE, key)

    assert "<table" not in drawn.split("Ce qui a touché")[1].split("<h4>")[0]
    assert (
        "Le journal n'en dit pas assez : aucun coup sur ces 10 secondes, ou pas la vie du joueur."
    ) in drawn


def test_the_defensives_are_named_by_state_with_their_tooltip_and_their_time() -> None:
    rows = night_rows(
        deaths=[death_facts(1, 1, 30)],
        tools=[
            tool(1, 1, name, state, group=group).model_copy(update={"seconds": seconds})
            for name, state, group, seconds in (
                ("Alter Time", "ready", "own", 4.2), ("healthstone", "ready", "consumable", None),
                ("Ice Block", "held", "own", 1.0), ("Mirror Image", "faded", "own", 6.0),
                ("health potion", "pressed", "consumable", 3.0),
                ("Greater Invisibility", "cooldown", "own", 61.0),
                ("Ice Barrier", "unjudged", "own", None),
            )
        ],
    )
    html = night_html(rows)

    assert lines(card(html, "1-1")) == [
        "Prêt, pas pressé Alter Time · depuis 4,2 s pierre de soins",
        "Encore actif Ice Block · il y a 1,0 s",
        "Terminé avant le coup Mirror Image · il y a 6,0 s",
        "Pressé juste avant potion de soins · il y a 3,0 s",
        "En recharge Greater Invisibility · encore 1 min 01",
        "On ne sait pas Ice Barrier",
    ]
    for tip_id in re.findall(r'data-tip="(tip-own-[^"]+)"', card(html, "1-1")):
        assert tip_text(html, tip_id)


def test_the_cheat_deaths_are_said_by_what_the_log_shows_and_never_ready() -> None:
    block = card(PAGE, "1-1").split("<h4>Ses cheat death ")[1].split("<h4>")[0]

    assert "badge-measured" in block
    assert lines(block) == [
        "Déclenché Purgatory · il y a 2,9 s", "Pas déclenché avant cette mort Blood Draw",
        "Talent pas pris Last Resort",
    ]
    assert "rêt" not in said(block)
    assert "Ses cheat death" not in card(PAGE, "1-2")


def test_a_cheat_death_s_tooltip_is_written_once_with_its_base_recharge() -> None:
    assert said(tip_text(PAGE, "tip-cheat-114556").replace("<br>", " ")) == (
        "Purgatory Se déclenche tout seul. Recharge de base : 4 min, sans les talents."
    )
    assert PAGE.count('id="tip-cheat-114556"') == 1


def method(html: str) -> str:
    """What the method says of the cheat deaths, or nothing."""
    parts = html.split("<b>Les cheat death.</b>")
    return said(parts[1].split("</li>")[0]) if len(parts) > 1 else ""


def test_the_method_says_what_a_quiet_cheat_death_does_not_and_counts_the_pulls_not_read() -> None:
    rows = night_rows(deaths=[death_facts(1, 1, 30)])
    read = night_html(rows.model_copy(update={"cards": CardRows(cheats=(cheat("quiet"),))}))
    never = night_html(rows.model_copy(update={"cards": CardRows(unread=1)}))

    assert "ni qu'il était prêt" in method(PAGE)
    assert "Dans 2 pulls, rien n'en est dit" in method(PAGE)
    assert "rien n'en est dit" not in method(read) and method(read)
    assert "Dans 1 pull, rien n'en est dit" in method(never)
    assert method(night_html(rows)) == ""


def test_the_method_says_when_the_sentences_on_the_cheat_deaths_were_read_or_that_they_were_not(
) -> None:
    rows = night_rows(deaths=[death_facts(1, 1, 30)]).model_copy(
        update={"cards": CardRows(cheats=(cheat("quiet"),))}
    )
    unread = method(night_html(rows))
    read = method(night_html(rows, buttons=Glossary(reviewed="29/12/2026")))

    assert "ses phrases n'ont pas encore toutes été relues par le raid leader" in unread
    assert "ses phrases ont été relues le 29/12/2026" in read
    assert "pas encore" not in read


def test_a_defensive_not_touched_all_pull_is_said_so() -> None:
    assert lines(card(PAGE, "1-2"))[:2] == [
        "Prêt, pas pressé pierre de soins", "Pas touché du pull Ice Block"
    ]


def test_a_defensive_not_touched_in_the_only_pull_died_in_is_not_said_unused_all_night() -> None:
    drawn = one_death_with(tool(1, 1, "Ice Block", "unseen"))
    own = said(drawn).split("Ses défensifs")[1].split("Ce que les autres")[0]

    assert (
        "Le journal ne montre aucun défensif utilisé dans les pulls de ses morts comptées." in own
    )
    assert "cette soirée" not in own


@pytest.mark.parametrize("html", [PAGE, FALLS], ids=["rich", "falls"])
def test_no_card_gives_a_player_a_gender(html: str) -> None:
    """« il y a 2,0 s » is about time, and three words of the healers' note about a spell or a
    cooldown: they are put aside."""
    aside = r"\bil y a\b|là où il était visé|là où il a soigné|s'il était pris en talent"
    for row in listed(html):
        text = re.sub(aside, "", said(card(html, row["mort"])), flags=re.I)
        assert not re.findall(r"\b(?:il|elle)\b", text, flags=re.I), row["mort"]


def test_what_the_others_could_give_names_each_owner_and_counts_the_rest() -> None:
    assert lines(card(PAGE, "1-1"))[5:] == [
        "Prêt, pas pressé Ironbark · Stonewake Ironbark · Bríala",
        "Pas touché du pull Life Cocoon · Stonewake",
        "Donné juste avant Ironbark · Emberkin · il y a 2,0 s",
        "Le reste 1 en recharge, 1 dont le porteur était mort, 1 dont on ne sait rien",
    ]
    assert lines(card(PAGE, "1-2"))[2:] == ["Le reste 1 en recharge"]
    assert lines(card(PAGE, "1-4")) == ["Le reste 1 dont le porteur était mort"]
    assert lines(card(PAGE, "3-1")) == ["Le reste 1 dont on ne sait rien"]


def test_a_death_with_nothing_to_press_and_nothing_to_give_says_so() -> None:
    drawn = said(card(PAGE, "4-1"))

    assert (
        "Le journal ne montre aucun défensif utilisé dans les pulls de ses morts comptées."
    ) in drawn
    assert "Ce que les autres pouvaient donner déduit Le journal n'en montre aucun." in drawn


def test_what_one_gave_is_enough_to_say_nothing_more() -> None:
    drawn = one_death(externals=(external("pressed"),))

    assert "Le reste" not in drawn and "n'en montre aucun.</p>" not in drawn


def test_the_events_are_folded_in_the_order_they_came() -> None:
    folded = card(PAGE, "1-1").split("<details>")[1]
    heads = [said(head) for head in re.findall(r"<th\b[^>]*>(.*?)</th>", folded)]
    rows = [
        [said(cell).replace("\u202f", " ") for cell in re.findall(r"<td[^>]*>(.*?)</td>", row)]
        for row in re.findall(r"<tr id=[^>]*>(.*?)</tr>", folded)
    ]

    assert heads == ["Avant la mort", "Événement", "Viedérivé", "Détail", "Vie aprèsdérivé"]
    assert rows[:4] == [
        ["9,4 s", "Capacité non nommée", "−20,0 %", "200 000 sur la vie", "80 %"],
        ["5,0 s", "Bolt 902", "−0,5 %", "5 000 absorbés", "80 %"],
        ["4,5 à 3,0 s", "Soins reçus", "+5,0 %",
         "2 soins de 1 joueur : Renew +5,0 % · boucliers : 310 000 absorbés", "85 %"],
        ["2,0 s", "Ice Barrier", "—", "actif 1,5 s", "85 %"],
    ]
    assert rows[-1] == ["0,0 s", "Venom Bolt", "−30,0 %", "300 000 sur la vie", "0 %"]


@pytest.mark.parametrize(
    ("key", "words"),
    [
        ("1-1", "Événement par événement : 6 coups, 3 soins et boucliers, 1 défensif"),
        ("1-4", "Événement par événement : 2 coups, 1 défensif"),
        ("3-1", "Événement par événement : 1 coup"),
    ],
)
def test_the_folded_list_says_what_it_holds(key: str, words: str) -> None:
    [summary] = re.findall(r"<summary>(.*?)</summary>", card(PAGE, key))

    assert said(summary) == words


def test_one_heal_or_one_shield_alone_is_counted_as_either() -> None:
    drawn = one_death(hit(0, 50, 0), heals=(heal(900, 0), heal(800, 5_000)))

    assert "Événement par événement : 1 coup, 1 soin ou bouclier" in said(drawn)
    assert "Un soin ou un bouclier qui n'a rien donné n'est pas listé." in said(drawn)


def test_the_heals_and_the_shields_of_nothing_are_counted_under_the_list() -> None:
    drawn = one_death(hit(0, 50, 0), heals=(heal(900, 0), heal(800, 0, soak=True)))

    assert said(drawn).endswith("2 soins ou boucliers qui n'ont rien donné ne sont pas listés.")
    assert "pas listé" not in card(PAGE, "3-1")


def test_a_death_with_no_event_has_no_list() -> None:
    assert "Événements" not in card(PAGE, "1-3") and "<details>" not in card(PAGE, "1-3")


def hosts(html: str) -> list[tuple[str, str]]:
    """Each row of a card's events: its id, and the panels it opens."""
    return re.findall(r'<tr id="(e[^"]+)" tabindex="0" data-tip="([^"]+)"', html)


def test_each_row_opens_its_own_panel_then_its_spell_s_which_is_written_once() -> None:
    rows = hosts(card(PAGE, "1-1"))

    assert [row for row, _ in rows] == [f"e1-1-{at}" for at in range(8)]
    assert [tips for _, tips in rows] == [
        *(f"t1-1-{at}" for at in range(4)),
        *(f"t1-1-{at} tip-spell-900" for at in range(4, 8)),
    ]
    assert PAGE.count('id="tip-spell-900"') == 1
    # The row is the host: nothing in it asks for a panel of its own.
    assert "data-tip" not in card(PAGE, "1-1").split("<tbody>")[-1].replace(
        'tabindex="0" data-tip', ""
    )


def test_a_row_s_panel_is_its_name_and_its_lines() -> None:
    assert tip_text(PAGE, "t1-1-7").replace("\u202f", " ") == (
        "<b>Venom Bolt</b><br>Coup brut : 300 000<br>Pris sur la vie : 300 000"
        "<br>0,0 s avant la mort<br>Vie après : 0 %"
    )
    assert tip_text(PAGE, "t1-1-3").startswith("<b>Ice Barrier</b><br>Actif 1,5 s<br>Terminé 0,5 s")


def points(html: str) -> list[dict[str, str]]:
    """The points of a card's curve, each with its attributes."""
    return [
        dict(re.findall(r'([a-z-]+)="([^"]*)"', each))
        for each in re.findall(r'<a class="at" ([^>]*)>', html)
    ]


def test_each_row_has_a_point_that_leads_to_it_and_shows_its_panels() -> None:
    drawn = card(PAGE, "1-1")
    rows = dict(hosts(drawn))
    lights = dict(re.findall(r'<tr id="([^"]+)"[^>]* data-moment="([^"]+)"', drawn))
    found = points(drawn)

    assert [point["aria-label"] for point in found] == [
        f"{at} s avant la mort" for at in ("9,4", "5,0", "3,0", "2,0", "0,3", "0,2", "0,1", "0,0")
    ]
    assert [(point["href"][1:], point["data-tip"]) for point in found] == list(rows.items())
    assert lights == {point["href"][1:]: point["id"] for point in found}


def test_a_press_lights_its_window_drawn_under_the_curve() -> None:
    drawn = card(PAGE, "1-1")
    [(bar, name)] = re.findall(
        r'<rect class="wd" id="([^"]+)"[^>]*><title>([^<]+)</title></rect>', drawn
    )

    assert name == "Ice Barrier"
    assert re.findall(r'<tr id="([^"]+)"[^>]* data-window="([^"]+)"', drawn) == [("e1-1-3", bar)]


LEGENDS = (
    "La fin :",
    f"Une icône : un coup qui a pris au moins {MARKED_PERCENT} % d'une vie, boucliers à part",
    "Une barre sous la courbe : un de ses défensifs était actif",
    "Survole la courbe pour un moment, clique pour aller à ses événements",
)


@pytest.mark.parametrize(
    ("drawn", "legends"),
    [
        (card(PAGE, "1-1"), LEGENDS),
        # One blow, by an ability the page has art of; and a press with no window.
        (card(PAGE, "1-4"), (LEGENDS[1], LEGENDS[3])),
        # Heavy hits of an ability the page has no art of.
        (card(FALLS, "5-1"), (LEGENDS[3],)),
        (card(PAGE, "3-1"), ()),
    ],
    ids=["all", "one blow", "no art", "no curve"],
)
def test_the_legend_says_only_what_the_curve_draws(drawn: str, legends: tuple[str, ...]) -> None:
    assert tuple(each for each in LEGENDS if each in said(drawn)) == legends
    assert ("La fin : 4 coups en 0,3 s" in said(drawn)) == (LEGENDS[0] in legends)


def test_an_end_too_short_for_a_tenth_has_no_band_and_no_legend_of_one() -> None:
    rows = night_rows(deaths=[death_facts(1, 1, 30, speed=(40, 2))])
    cards = CardRows(hits=(hit(4_000, 20, 80), hit(40, 40, 40), hit(0, 40, 0)))
    drawn = card(night_html(rows.model_copy(update={"cards": cards})), "1-1")

    assert "<polyline" in drawn
    assert 'class="fz"' not in drawn and "La fin :" not in said(drawn)


def test_a_card_reads_from_the_life_to_the_events_with_the_curve_pinned_across_it() -> None:
    drawn = card(PAGE, "1-1")
    titles = [said(title) for title in re.findall(r"<h4>(.*?)<span", drawn)]

    assert titles == [
        "Sa vie", "Ce qui a touché", "Ses défensifs", "Ses cheat death",
        "Ce que les autres pouvaient donner", "Les autres soigneurs", "Événements",
    ]
    # The life is above the two columns, and the events are under them.
    assert drawn.index('<div class="vie">') < drawn.index('<div class="two">')
    assert drawn.count('<div class="two">') == 1
    left, right = drawn.split('<div class="two">')[1].split("Ses défensifs")
    assert "Ce qui a touché" in left and "Ce que les autres" in right


def test_the_curve_stays_under_the_page_s_bar_and_a_linked_row_stops_below_it() -> None:
    [pinned] = re.findall(r"^\.vie{([^}]+)}", STYLE, re.M)
    [row] = re.findall(r"^\.mort tr\[id\]{([^}]+)}", STYLE, re.M)

    assert "position:sticky" in pinned and "background:var(--bg)" in pinned
    assert "scroll-margin-top:calc(" in row


def healers_of(html: str) -> str:
    """The block of the other healers, from its title to the next one."""
    return html.split("Les autres soigneurs")[1].split("<h4>")[0]


def test_the_other_healers_are_a_table_with_one_row_each() -> None:
    block = healers_of(card(PAGE, "1-1"))
    heads = [said(head) for head in re.findall(r"<th\b[^>]*>(.*?)</th>", block)]
    rows = [
        [unescape(said(cell)) for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        for row in block.split("<tbody>")[1].split("</tr>") if "<td" in row
    ]

    assert heads == [
        "Soigneur", "À sa mort", "Sorts en 10 s", "Sur ce joueur", "Ailleurs",
        "Ses cooldowns de soin de groupedérivé",
    ]
    assert rows == [
        [
            "Stonewake Restoration Druid", "En vie", "8", "2, le dernier 1,2 s avant sa mort",
            "1 sur soi, 3 sur d'autres joueurs, 1 sur un ennemi ou un familier, 1 sans cible",
            "Tranquility · prêt Divine Hymn · pressé 3,0 s avant la mort "
            "Le reste : 1 dans sa recharge de base, 1 dont on ne sait rien",
        ],
        [
            "Bríala Holy Priest", "Mort 8,0 s avant, pas vu agir depuis", "aucun", "—", "—",
            "Le reste : 1 dont le porteur était mort",
        ],
        [
            "Кириллица", "En vie", "1", "aucun", "1 sur d'autres joueurs",
            "aucun pressé dans ce pull",
        ],
        [
            "Emberkin Restoration Druid", "En vie", "aucun", "—", "—",
            "aucun listé pour cette spécialisation",
        ],
    ]
    assert "<b>2</b>" in block
    assert '<i class="ic i-spell_nature_tranquility"></i>' in block


def test_the_healers_table_says_what_it_cannot_tell() -> None:
    assert said(healers_of(card(PAGE, "1-1"))).endswith(
        "Un sort est compté là où il était visé, pas là où il a soigné : un soin sur la durée ou "
        "un soin qui choisit seul sa cible peut atteindre ce joueur sans le viser. Les soins qui "
        "l'ont atteint sont dans les événements. « Prêt » ne dit pas que le soigneur était à "
        "portée, ni que le sort l'aurait sauvé. Les cooldowns sont lus au début de ces "
        "10 secondes, avant que les dégâts ne commencent. Un cooldown jamais pressé du pull n'est "
        "pas listé : on ne sait pas s'il était pris en talent."
    )


def test_a_death_with_no_other_healer_says_so_in_place_of_the_table() -> None:
    block = healers_of(card(PAGE, "1-2"))

    assert "<table" not in block
    assert said(block).endswith("Le journal ne montre aucun autre soigneur dans le groupe.")


def test_every_figure_of_a_card_stands_under_a_badge() -> None:
    """Under its title's, or, for the sentence, under its own."""
    for key, own in (("1-1", [["déduit"], ["mesuré"]]), ("4-1", [["déduit"]])):
        titles = re.findall(r"<h4>(.*?)</h4>", card(PAGE, key))
        badges = [re.findall(r'class="badge badge-[a-z]+">([^<]+)<', title) for title in titles]
        assert badges == [
            ["dérivé"], ["dérivé"], *own, ["déduit"], ["mesuré"], ["dérivé"]
        ]
        assert {badge for each in badges for badge in each} <= BADGES
    for key in ("1-1", "3-1"):
        [sentence] = re.findall(r"<p>(.*?)</p>", card(PAGE, key), re.S)
        assert sentence.endswith(DERIVED)


def test_the_choices_are_what_the_night_s_deaths_hold() -> None:
    html = deaths_of(FALLS)
    buttons = re.findall(
        r'data-type="(\w+)" aria-pressed="false"[^>]*>.*?<span class="cnt">(\d+)</span></button>',
        html,
    )
    offered = {
        field: re.findall(r'<option value="([^"]*)">([^<]+)</option>', options)
        for field, options in re.findall(r'<select id="f-(\w+)"[^>]*>(.*?)</select>', html, re.S)
    }

    assert buttons == [
        ("scripted", "1"), ("one_shot", "1"), ("under_one", "2"), ("over_three", "1"),
        ("fall", "1"), ("unjudged", "1"),
    ]
    assert offered == {
        "joueur": [("", "Tous"), ("1", "Emberkin"), ("2", "Stonewake")],
        "sort": [
            ("", "Tout"), ("900", "Venom Bolt"), ("chute", "Chute"),
            ("sans-nom", "Capacité non nommée"),
        ],
        "phase": [("", "Toutes"), ("1", "P1")],
    }
    for row in listed(FALLS):
        for field in ("joueur", "sort", "phase"):
            assert row[field] in {key for key, _ in offered[field]}


def test_a_boss_that_names_no_phase_has_no_list_of_them() -> None:
    html = night_html(a_night())

    assert 'id="f-phase"' not in html
    assert "f-joueur" in html


def test_the_script_looks_for_nothing_the_page_does_not_hold() -> None:
    """A name changed on one side alone would leave the page dead with no test to say so."""
    ids = set(re.findall(r'byId\("([a-z-]+)"\)', SCRIPT))
    # Those of the timeline are asked for only where it is there: `test_timeline_page.py`.
    ids -= {"la-frise", "f-frise"}
    script = SCRIPT.replace('getAttribute("data-vue")', "")
    # The page holds the script and the style, which name the same things: only its markup counts.
    markup = re.sub(r"<(script|style)\b.*?</\1>", "", PAGE, flags=re.S)

    assert {
        "la-soiree", "les-morts", "f-tout", "f-avant", "f-apres", "v-morts", "f-soiree"
    } <= ids
    assert {each for each in ids if f'id="{each}"' not in markup} == set()
    for field in ("joueur", "sort", "phase"):
        assert f'id="f-{field}"' in markup
    classes = {name for value in re.findall(r' class="([^"]*)"', markup) for name in value.split()}
    attributes = set(re.findall(r" (data-[a-z-]+)=", markup))
    selectors = re.findall(r'all\("([^"]+)"\)', SCRIPT)

    assert selectors
    for selector in selectors:
        assert set(re.findall(r"\.([a-z-]+)", selector)) <= classes
        assert set(re.findall(r"\[(data-[a-z-]+)\]", selector)) <= attributes
    read = set(re.findall(r'getAttribute\("(data-[a-z]+)"', script))
    read |= {f"data-{field}" for field in FIELDS} | {f"data-only-{field}" for field in FIELDS}
    assert read <= attributes
    assert {"data-moment", "data-window"} <= read


def function(name: str) -> str:
    """The body of one of the script's own functions."""
    [body] = re.findall(rf"\n  function {name}\(\w*\) \{{\n(.*?)\n  \}}\n", SCRIPT, re.S)
    return str(body)


def point_click() -> str:
    """What a click on a point of a curve does, told from the other clicks on the cards."""
    clicks = re.findall(r'deaths\.addEventListener\("click", (.*?)\n  \}\);', SCRIPT, re.S)
    [found] = [click for click in clicks if "a.at" in click]
    return str(found)


def test_a_click_on_a_point_goes_to_its_row_and_leaves_the_address_to_the_card() -> None:
    """A tab opened on a row still names that row, so the click writes the card's address."""
    click = point_click()

    assert 'closest("a.at")' in click and 'class="at"' in PAGE
    assert "preventDefault()" in click and "mark(byId(" in click
    for step in (".open = true", "scrollIntoView()", 'classList.add("ici")'):
        assert step in function("mark")
    assert "address(open)" in click and "location" not in click
    assert ".mort tr.ici td" in STYLE


def test_the_address_of_a_row_opens_its_card_and_marks_it_as_a_click_does() -> None:
    """A point opened in another tab leaves its row's address there, and nothing else says which
    card holds the row."""
    go = function("go")

    assert "card(each).contains(named)" in go
    assert "mark(named)" in go
    for drawn in re.findall(r'<article class="mort card".*?</article>', PAGE, re.S):
        folded = "".join(re.findall(r"<details>.*?</details>", drawn, re.S))
        for point in points(drawn):
            assert f'<tr id="{point["href"][1:]}"' in folded


def test_a_row_the_address_names_does_not_keep_the_focus() -> None:
    """The browser gives it the focus, and the engine would then set its panels over the rows. It
    does so before the script hears of a new address, and after the script while a page loads."""
    [load] = re.findall(r'addEventListener\("load", (.*?)\n  \}\);', SCRIPT, re.S)

    assert "marked.blur();" in function("mark")
    assert "marked.blur();" in load


def test_only_the_row_marked_last_is_lit() -> None:
    """The browser keeps the row an address named as its target, whatever the script writes in the
    address after it: the style lights that one only where the script marked none."""
    assert "#les-morts:not(:has(.ici)) tr:target td" in STYLE
    assert STYLE.count(":target") == 1


def test_a_click_on_a_point_shuts_the_panels_that_would_cover_its_row() -> None:
    """A click gives the point the focus, and the engine then sets its panels at the foot of the
    window, over the rows. It hides them when the focus leaves."""
    click = point_click()

    assert "point.blur();" in click
    assert 'document.addEventListener("focusout", hide);' in PAGE


def test_a_click_that_opens_another_tab_is_left_to_the_browser() -> None:
    """On every link the script answers, and before it changes anything."""
    links = [function("leave")] + [
        body
        for body in re.findall(r'addEventListener\("click", (.*?)\n  \}\);', SCRIPT, re.S)
        if 'closest("a' in body or "forget(" in body
    ]

    assert len(links) == 4
    assert 'night.addEventListener("click", leave);' in SCRIPT
    for body in links:
        [guard] = re.findall(r"if \([^\n]*elsewhere\(event\)\) { return; }", body)
        assert "preventDefault" not in body.split(guard)[0]
        assert "forget(" not in body.split(guard)[0]


def test_a_row_under_the_pointer_or_the_focus_lights_what_it_names() -> None:
    assert 'closest("tr[data-moment]")' in SCRIPT
    for event in ("pointerover", "focusin", "pointerleave", "focusout"):
        assert f'"{event}"' in SCRIPT
    assert 'classList.add("lu")' in SCRIPT
    assert ".at.lu" in STYLE and ".wd.lu" in STYLE


def test_the_browser_fills_back_no_list() -> None:
    """A list it restored on the way back would name a choice that nothing applies."""
    lists = re.findall(r"<select ([^>]*)>", deaths_of(PAGE))

    assert len(lists) == 3
    assert all('autocomplete="off"' in each for each in lists)


def test_the_script_and_the_style_turn_narrow_at_the_same_width() -> None:
    [width] = re.findall(r"max-width:(\d+)px", SCRIPT)

    assert f"@media(max-width:{width}px){{.md{{" in STYLE


def test_what_hit_is_never_wider_than_its_column() -> None:
    """Its figures do not break, so a column free to shrink under them lets the table run over the
    defensives beside it."""
    [columns] = re.findall(r"^\.two\{display:grid;grid-template-columns:([^;]*);", STYLE, re.M)

    assert columns.startswith("minmax(min-content,")
    assert PAGE.index('<div class="two">') < PAGE.index("Ce qui a touché") < PAGE.index(
        "Ses défensifs"
    )


def test_a_night_nobody_died_on_has_no_second_view() -> None:
    html = night_html(night_rows(pulls=[pull_facts(1, start_s=1_000, length_s=300)]))

    assert_self_contained(html)
    for left_out in ('id="les-morts"', '"#les-morts"', 'class="nav"', "Les fiches des morts",
                     "hashchange"):
        assert left_out not in html


@pytest.mark.parametrize("rows", [rich_rows(), falls_rows(), a_night()])
def test_the_page_keeps_its_rules_and_every_address_leads_somewhere(rows: NightRows) -> None:
    html = night_html(rows, contacts=build_contacts(night(contacts(900, 1), contacts(901, 1))))
    ids = set(re.findall(r'\bid="([^"]+)"', html))

    assert_self_contained(html)
    assert set(re.findall(r'href="#([^"]+)"', html)) <= ids
    assert_every_tooltip_is_named(html)


RICH_NIGHT_BUDGET_BYTES = 104_000
"""What `PAGE` may weigh, under two percent above the 102,809 bytes measured on 2026-12-29.

A card costs about 50 KB on a real night, and a night has over a hundred. No test can read a real
night, so the fixture that reaches every branch of a card stands for it. The budget is close to the
real figure because one with room to spare fails once the harm is done."""


def test_the_night_that_reaches_every_branch_of_a_card_stays_inside_its_byte_budget() -> None:
    weight = len(PAGE.encode("utf-8"))

    assert weight <= RICH_NIGHT_BUDGET_BYTES, (
        f"The page weighs {weight} bytes, past its budget of {RICH_NIGHT_BUDGET_BYTES}. Look at "
        "what grew: a card repeats it at each death of a night. Raise the number only on purpose."
    )


def test_the_method_says_how_a_card_is_read_and_what_ready_does_not_mean() -> None:
    method = " ".join(visible_text(PAGE).split()).split("Les fiches des morts.")[1]
    given_back = f"{load_raid_cooldowns_given_back():g}"

    for words in (
        "Une fiche lit les 10 secondes d'avant la mort",
        "les coups qui ont pris les derniers 70 % de la vie",
        "celle que le journal écrit sur les coups reçus",
        "Entre deux points, la courbe est calculée : chaque coup retire ce qu'il a pris à la vie, "
        "chaque soin ajoute ce qu'il a rendu, jamais sous zéro, et, jusqu'au coup fatal, la vie "
        "écrite l'emporte partout où il y en a une",
        "À partir de ce coup, la courbe est à zéro, même si le journal écrit encore une vie sur un "
        "coup suivant ; quand le coup fatal a dépassé ce qu'il fallait pour tuer, elle est mise, à "
        "cet instant, à la vie qu'il a prise",
        "Sans coup fatal connu, elle tombe à zéro à la mort",
        "Un coup qu'un défensif étale dans le temps, comme Stagger ou Time Dilation, compte quand "
        "il tombe, puis encore à mesure qu'il se paie",
        "le journal ne donne pas la distance",
        "« Pas touché du pull » n'est écrit que si le journal montre ce défensif utilisé par son "
        "porteur dans un autre pull de la soirée où une mort est comptée",
        "Un porteur compte comme mort quand le journal montre sa mort plus tôt dans le pull, et "
        "aucun sort lancé depuis",
        "jamais ce qui aurait sauvé",
        "Les soins et les boucliers qui tombent entre deux coups ou deux défensifs pressés font "
        "une seule ligne",
        "« Réduit » est un seul chiffre du journal, qui n'en dit pas la cause",
        "Un soin est ce qu'il a rendu : le journal n'écrit pas ici ce qui était en trop",
        "« Coups bruts pendant » ajoute, avant toute réduction, les coups qui ont pris de la vie "
        "ou un bouclier tant qu'un défensif était actif : un coup esquivé, paré ou annulé n'y est "
        "pas, et le chiffre ne dit pas ce que le défensif a évité",
        "« dans sa recharge de base » ne dit donc pas qu'il manquait",
        f"Ceux dont la recharge de base est d'au moins {given_back} s sont lus dès la "
        "première seconde du pull : le jeu rend ceux-là entre deux pulls, ce qui est mesuré sur "
        "nos journaux de pulls répétés et que le jeu n'écrit nulle part. Au premier pull sur "
        "un boss, ou après un pull de quelques secondes, rien ne le montre : prêt peut y être "
        "faux",
        f"On ne sait rien d'un plus court, de moins de {given_back} s, qu'on ne voit "
        "pas pressé quand sa recharge remonte avant le début du pull",
        "Les défensifs du joueur et ceux des autres sont lus de même",
    ):
        assert words in method
    assert "supposé" not in method
    assert "rien n'est calculé" not in method

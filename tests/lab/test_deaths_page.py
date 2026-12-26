# ABOUTME: The night's second view as drawn: the bar, the list, one card a death, the links to it.
# ABOUTME: Each link of the night names as many deaths as it opens, and a card says what it knows.

import re
from pathlib import Path

import pytest

from tests.lab.card_nights import external, heal, hit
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
from wowperf.domain.analysis.what_hit import LISTED_PERCENT
from wowperf.lab.card_rows import CardRows, ExternalFacts, HealFacts, HitFacts
from wowperf.lab.contacts_model import build_contacts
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
    assert "La fin : 4 coups en 0,3 s" in said(drawn)
    # The unnamed ability took a fifth of a life too, but the page has no art of it.
    icons = re.findall(r'<image href="([^"]+)"[^>]* data-tip="([^"]+)"/>', drawn)
    assert icons == [
        ("https://wow.zamimg.com/images/wow/icons/medium/spell_x.jpg", "tip-spell-900")
    ] * 3
    assert re.findall(r"<text [^>]*>([^<]+)</text>", drawn) == [
        "100 %", "0 %", "−10 s", "−8 s", "−6 s", "−4 s", "−2 s", "mort"
    ]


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

    assert "<table" not in drawn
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
    """« il y a 2,0 s » is about time, and is put aside."""
    for row in listed(html):
        text = re.sub(r"\bil y a\b", "", said(card(html, row["mort"])), flags=re.I)
        assert not re.findall(r"\b(?:il|elle)\b", text, flags=re.I), row["mort"]


def test_what_the_others_could_give_names_each_owner_and_counts_the_rest() -> None:
    assert lines(card(PAGE, "1-1"))[2:] == [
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
    assert drawn.endswith("Ce que les autres pouvaient donner déduit Le journal n'en montre aucun.")


def test_what_one_gave_is_enough_to_say_nothing_more() -> None:
    drawn = one_death(externals=(external("pressed"),))

    assert "Le reste" not in drawn and "n'en montre aucun.</p>" not in drawn


def test_each_hit_is_folded_with_the_life_it_left() -> None:
    folded = card(PAGE, "1-1").split("<details>")[1]
    rows = [
        [said(cell) for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        for row in re.findall(r"<tr>(.*?)</tr>", folded, re.S)[1:]
    ]

    assert said(folded).startswith("Coup par coup, 6 coups")
    assert rows[:2] == [
        ["9,4 s", "Capacité non nommée", "20,0 %", "80 %"], ["5,0 s", "Bolt 902", "0,5 %", "—"]
    ]
    assert rows[-1] == ["0,0 s", "Venom Bolt", "30,0 %", "0 %"]
    assert "Coup par coup, 1 coup dérivé" in said(card(PAGE, "3-1"))
    assert "<details>" not in card(PAGE, "4-1")


def test_every_figure_of_a_card_stands_under_a_badge() -> None:
    """Under its title's, or, for the sentence and the hits one by one, under its own."""
    for key in ("1-1", "4-1"):
        titles = re.findall(r"<h4>(.*?)</h4>", card(PAGE, key))
        badges = [re.findall(r'class="badge badge-[a-z]+">([^<]+)<', title) for title in titles]
        assert badges == [["dérivé"], ["dérivé"], ["déduit"], ["déduit"]]
        assert {badge for each in badges for badge in each} <= BADGES
    for key in ("1-1", "3-1"):
        [sentence] = re.findall(r"<p>(.*?)</p>", card(PAGE, key), re.S)
        [fold] = re.findall(r"<summary>(.*?)</summary>", card(PAGE, key))
        assert sentence.endswith(DERIVED) and fold.endswith(DERIVED)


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
    # The two tabs are asked for through a condition, which the pattern above does not read.
    tabs = {"v-soiree", "v-morts"}
    # The page holds the script and the style, which name the same things: only its markup counts.
    markup = re.sub(r"<(script|style)\b.*?</\1>", "", PAGE, flags=re.S)

    assert {"la-soiree", "les-morts", "f-tout", "f-avant", "f-apres"} <= ids
    assert all(f'"{each}"' in SCRIPT for each in tabs)
    assert {each for each in ids | tabs if f'id="{each}"' not in markup} == set()
    for field in ("joueur", "sort", "phase"):
        assert f'id="f-{field}"' in markup
    classes = {name for value in re.findall(r' class="([^"]*)"', markup) for name in value.split()}
    attributes = set(re.findall(r" (data-[a-z-]+)=", markup))
    selectors = re.findall(r'all\("([^"]+)"\)', SCRIPT)

    assert selectors
    for selector in selectors:
        assert set(re.findall(r"\.([a-z-]+)", selector)) <= classes
        assert set(re.findall(r"\[(data-[a-z-]+)\]", selector)) <= attributes
    read = set(re.findall(r'getAttribute\("(data-[a-z]+)"', SCRIPT))
    read |= {f"data-{field}" for field in FIELDS} | {f"data-only-{field}" for field in FIELDS}
    assert read <= attributes


def test_the_browser_fills_back_no_list() -> None:
    """A list it restored on the way back would name a choice that nothing applies."""
    lists = re.findall(r"<select ([^>]*)>", deaths_of(PAGE))

    assert len(lists) == 3
    assert all('autocomplete="off"' in each for each in lists)


def test_the_script_and_the_style_turn_narrow_at_the_same_width() -> None:
    [width] = re.findall(r"max-width:(\d+)px", SCRIPT)

    assert f"@media(max-width:{width}px){{.md{{" in STYLE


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


def test_the_method_says_how_a_card_is_read_and_what_ready_does_not_mean() -> None:
    method = " ".join(visible_text(PAGE).split()).split("Les fiches des morts.")[1]

    for words in (
        "Une fiche lit les 10 secondes d'avant la mort",
        "les coups qui ont pris les derniers 70 % de la vie",
        "celle que le journal écrit sur les coups reçus",
        "Entre deux points, la courbe est calculée : chaque coup retire ce qu'il a pris, chaque "
        "soin ajoute ce qu'il a rendu, jamais sous zéro, et la vie écrite l'emporte partout où il "
        "y en a une",
        "À partir du coup fatal, elle est à zéro ; quand ce coup a dépassé ce qu'il fallait pour "
        "tuer, elle est mise, à cet instant, à la vie qu'il a prise",
        "Un coup qu'un défensif étale dans le temps, comme Stagger ou Time Dilation, compte quand "
        "il tombe, puis encore à mesure qu'il se paie",
        "le journal ne donne pas la distance",
        "« Pas touché du pull » n'est écrit que si le journal montre ce défensif utilisé par son "
        "porteur dans un autre pull de la soirée où une mort est comptée",
        "Un porteur compte comme mort quand le journal montre sa mort plus tôt dans le pull, et "
        "aucun sort lancé depuis",
        "jamais ce qui aurait sauvé",
    ):
        assert words in method
    assert "rien n'est calculé" not in method

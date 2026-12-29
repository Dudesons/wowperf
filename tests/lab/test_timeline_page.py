# ABOUTME: The night page's timeline: its tab, its panes, what starts hidden, its links and words.
# ABOUTME: Rendered from a night made by hand; the page's own rules hold with it and without it.

import re
from pathlib import Path

import pytest

from tests.lab.openings import LIVE, night_html
from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.lab.test_night_page import ENGLISH, visible_text
from tests.lab.timeline_nights import (
    LISTED,
    MAGE,
    ROLES,
    TANK,
    button,
    only,
    timeline_of,
    timeline_rows,
)
from wowperf.lab.glossary import Glossary
from wowperf.lab.night_model import build_night_page
from wowperf.lab.pages import render
from wowperf.lab.timeline import Sat
from wowperf.lab.timeline_model import build_timeline

PAGES = Path(render.__file__).parent
SCRIPT = PAGES.joinpath("timeline.js").read_text(encoding="utf-8")
DEATHS = PAGES.joinpath("deaths.js").read_text(encoding="utf-8")
VIEWS = PAGES.joinpath("views.js").read_text(encoding="utf-8")
STYLE = PAGES.joinpath("timeline.css").read_text(encoding="utf-8")

QUIET = LISTED.model_copy(update={"deaths": ()})
PAGE = night_html(LISTED, timeline=timeline_of())
LONE = night_html(LISTED, timeline=timeline_of(timeline_rows(kills=0)))
CALM = night_html(QUIET, timeline=timeline_of(listed=QUIET))
"""A night where nobody died."""
THIN = LISTED.model_copy(update={
    "pulls": tuple(each for each in LISTED.pulls if each.fight_id != 4),
})
"""A night with two pulls of its whole length: its last seconds have too few for a mean."""


def markup(html: str) -> str:
    """The page without its script and its style, which name the same things."""
    return re.sub(r"<(script|style)\b.*?</\1>", "", html, flags=re.S)


def timeline_part(html: str) -> str:
    return html[html.index('<div id="la-frise">'):html.index('<div class="tips">')]


def bar(html: str) -> list[str]:
    [found] = re.findall(r'<nav class="nav".*?</nav>', html, re.S)
    return re.findall(r'href="#([^"]+)"', found)


def pane(html: str, key: str) -> str:
    part = timeline_part(html)
    start = part.index(f'data-pane="{key}"')
    end = part.find("data-pane=", start + 1)
    return part[start:end if end > 0 else len(part)]


@pytest.mark.parametrize("html", [PAGE, LONE, CALM], ids=["kills", "no kill", "no death"])
def test_the_page_keeps_its_rules_and_every_address_leads_somewhere(html: str) -> None:
    ids = set(re.findall(r'\bid="([^"]+)"', html))

    assert_self_contained(html)
    assert_every_tooltip_is_named(html)
    assert set(re.findall(r'href="#([^"]+)"', html)) <= ids
    assert ENGLISH.findall(visible_text(html)) == []


def test_the_timeline_is_the_last_tab_and_a_page_without_it_has_none() -> None:
    assert bar(PAGE) == ["la-soiree", "les-morts", "la-frise"]
    assert bar(night_html(LISTED)) == ["la-soiree", "les-morts"]
    assert "la-frise" not in markup(night_html(LISTED))


def test_a_night_nobody_died_on_has_its_two_other_views() -> None:
    assert bar(CALM) == ["la-soiree", "la-frise"]
    assert 'id="les-morts"' not in CALM


def test_a_night_being_followed_has_no_timeline() -> None:
    html = night_html(LISTED, LIVE)

    assert_self_contained(html, followed=True)
    assert "la-frise" not in markup(html)


def test_with_no_script_the_night_s_timeline_shows_and_it_alone() -> None:
    part = timeline_part(PAGE)

    assert not re.search(r'<div id="la-frise"[^>]*hidden', PAGE)
    assert re.findall(r'<div class="fr-pane" data-pane="([^"]+)"( hidden)?>', part) == [
        ("nuit", ""), ("f1", " hidden"), ("f3", " hidden"), ("f4", " hidden"), ("f5", " hidden"),
    ]
    shown = re.findall(r'<div class="fr-chart" data-scope="([^"]+)">', part)
    assert shown == ["st"] * 5
    assert '<option value="st" selected data-group>Raid sans les tanks</option>' in part


def test_the_lone_sources_and_the_players_defensives_start_hidden() -> None:
    part = timeline_part(PAGE)
    alone = re.findall(r"<(?:path|use) data-alone=[^>]*>", part)
    own = re.findall(r'<div data-scope="p\d+"[^>]*>', part)

    assert alone and all(" hidden" in each for each in alone)
    assert own and all(each.endswith(" hidden>") for each in own)


def test_the_page_hides_whatever_is_said_to_be_hidden() -> None:
    """A chart is laid out as a grid and a path is no HTML element: neither would hide by the
    attribute alone."""
    assert "[hidden]{display:none!important}" in PAGE


def test_the_scripts_look_for_nothing_the_page_does_not_hold() -> None:
    """A name changed on one side alone would leave the page dead with no test to say so."""
    part = markup(PAGE)
    ids = set(re.findall(r'byId\("([a-z-]+)"\)', SCRIPT))
    attributes = set(re.findall(r" (data-[a-z-]+)[=> ]", part))
    classes = {name for value in re.findall(r' class="([^"]*)"', part) for name in value.split()}

    assert {"la-frise", "fr-plot", "fr-vue", "fr-qui", "fr-source", "fr-tout"} <= ids
    assert {each for each in ids if f'id="{each}"' not in part} == set()
    asked = set(re.findall(r'(?:get|has)Attribute\("(data-[a-z]+)"', SCRIPT))
    asked |= set(re.findall(r"\[(data-[a-z]+)\]", SCRIPT))
    looked_for = {"data-second", "data-pane", "data-scope", "data-alone", "data-group", "data-tank"}
    assert looked_for <= asked <= attributes
    assert set(re.findall(r'"\.(fr-[a-z]+)"', SCRIPT)) <= classes
    # What the script turns on is what the style draws.
    for turned in set(re.findall(r'(?:toggle|add)\("([a-z-]+)"', SCRIPT)):
        assert f".{turned}" in STYLE


def test_what_only_some_nights_have_is_asked_for_with_care() -> None:
    """Without a kill there is no line to ask for, and without a death no view of them."""
    for left_out in ('id="fr-kills"', 'id="fr-kills-key"', "Trait des kills", "<use"):
        assert left_out in PAGE and left_out not in LONE

    assert "Aucun kill de référence" in timeline_part(LONE)
    assert "Aucun kill de référence" not in timeline_part(PAGE)
    assert "if (!deaths)" in SCRIPT and "if (deaths)" in SCRIPT


def test_a_tab_shows_its_view_and_hides_the_others() -> None:
    assert 'document.querySelectorAll(".nav a")' in VIEWS
    assert ".hidden = name !== id" in VIEWS
    assert 'setAttribute("aria-current", "page")' in VIEWS


def test_a_view_the_address_names_is_shown_from_its_top() -> None:
    assert "window.scrollTo(0, 0)" in SCRIPT


def test_a_death_of_the_timeline_opens_its_card() -> None:
    cards = re.findall(r'<article class="mort card" id="(mort-[^"]+)"', PAGE)
    dots = re.findall(r'<a href="#(mort-[^"]+)" draggable="false" class="fr-dot', PAGE)
    names = re.findall(r'<a href="#(mort-[^"]+)" draggable="false" class="fr-name', PAGE)

    assert dots == names == cards == ["mort-1-1", "mort-1-2", "mort-1-3", "mort-2-1"]


def test_a_card_goes_back_to_the_view_it_was_opened_from() -> None:
    """Both links are written, and the script shows the one."""
    assert '<a href="#la-soiree" id="f-soiree">Revenir à la soirée</a>' in PAGE
    assert '<a href="#la-frise" id="f-frise" hidden>Revenir à la frise</a>' in PAGE
    assert "f-frise" not in markup(night_html(LISTED))
    assert 'byId("f-frise").hidden = !timeline.contains(from);' in DEATHS
    assert 'byId("f-soiree").hidden = timeline.contains(from);' in DEATHS
    assert 'timeline.addEventListener("click", leave);' in DEATHS
    assert "timeline.contains(named) ? timeline : night" in DEATHS


def test_coming_back_to_what_is_no_longer_shown_goes_to_the_top() -> None:
    returned = DEATHS.split("} else if (home.hidden) {")[1].split("function step")[0]

    assert 'from.closest("[hidden]")' in returned
    assert "window.scrollTo(0, 0);" in returned


def test_the_browser_fills_back_no_choice() -> None:
    fields = re.findall(r"<(?:select|input) ([^>]*)>", timeline_part(PAGE))

    assert len(fields) == 5
    assert all('autocomplete="off"' in each for each in fields)


def test_the_kills_line_and_the_boss_s_spells_are_off_at_first() -> None:
    assert 'id="fr-plot" class="fr-no-kills fr-no-casts"' in PAGE
    assert "checked" not in timeline_part(PAGE)
    assert ".fr-no-kills .fr-kill,.fr-no-casts .fr-casts{display:none}" in STYLE


def test_every_pane_has_a_strip_a_second_under_its_curves_for_the_drag() -> None:
    """A player's curve has no panel a second in a pull, nor the night's a second too few pulls
    reached, and both are dragged on all the same."""
    html = night_html(THIN, timeline=timeline_of(only(timeline_rows(), 1, 3, 5), THIN))
    every = [str(n) for n in range(40)]
    for key in ("nuit", "f1", "f3"):
        under = pane(html, key)
        under = under[under.index('class="fr-plots"'):under.index('class="fr-chart"')]

        assert re.findall(r'data-second="(\d+)"', under) == every
        assert "data-tip" not in under
    night = pane(html, "nuit")
    drawn = night[night.index('class="fr-chart"'):night.index('class="fr-row fr-axis"')]
    assert 'data-second="39"' not in drawn
    assert "document.elementsFromPoint(" in SCRIPT


def test_the_zoom_stays_inside_the_fight_and_a_lost_release_ends_a_drag() -> None:
    assert "Math.max(0, low)" in SCRIPT
    assert "event.buttons === 0" in SCRIPT


def test_a_drag_starts_on_the_curve_alone_and_no_link_is_dragged() -> None:
    assert 'event.target.closest(".fr-curve")' in SCRIPT
    links = re.findall(r"<a [^>]*>", timeline_part(PAGE))
    assert links and all('draggable="false"' in each for each in links)


def test_a_line_of_the_kills_is_styled_by_its_own_name() -> None:
    """A path a <use> draws is matched where it is drawn: a rule through what holds it in the page
    reaches it nowhere, and its stroke is then as wide as the drawing is stretched."""
    drawn = re.findall(r'<path id="(fr-k-[^"]+)"', PAGE)

    assert drawn and set(re.findall(r'<use[^>]* href="#([^"]+)"', PAGE)) <= set(drawn)
    [rule] = re.findall(r"^\[id\^=fr-k-\]\{(.*)\}$", STYLE, re.M)
    assert "vector-effect:non-scaling-stroke" in rule and "fill:none" in rule


def test_a_row_says_a_button_was_not_pressed_in_the_pull_shown() -> None:
    # The healer's hymn and the mage's veil; the mage pressed the dome.
    assert pane(PAGE, "f3").count('<span class="fr-none">Pas posé sur ce pull</span>') == 2
    # The mage did not play pull 3: neither of the two buttons is one they left unpressed.
    assert pane(PAGE, "f4").count('<span class="fr-none">Pas dans ce pull</span>') == 2
    assert "fr-none" not in pane(PAGE, "nuit")


def tank_charts(html: str, key: str) -> list[str]:
    return re.findall(r'<div class="fr-chart" data-scope="([^"]+)" data-tank[ >]', pane(html, key))


def test_a_chart_of_a_tank_says_so_in_the_pull_where_they_tank() -> None:
    """The legend takes its colours from the chart shown: a player may tank one pull alone."""
    rows = timeline_rows()
    swapped = {**rows.ours, ("n1", 3): Sat(40_000, {**ROLES, MAGE: "tank"})}
    html = night_html(LISTED, timeline=timeline_of(rows.model_copy(update={"ours": swapped})))

    assert tank_charts(html, "f3") == ["tank", f"p{TANK}", f"p{MAGE}"]
    for key in ("nuit", "f1"):
        assert tank_charts(html, key) == ["tank", f"p{TANK}"]
    assert not re.search(r"<option [^>]*data-tank", html)


def test_a_night_nobody_died_on_says_nothing_of_deaths_to_open() -> None:
    for said in ("Un clic sur une mort ouvre sa fiche", "Un point rouge est une mort"):
        assert said in timeline_part(PAGE)
        assert said not in timeline_part(CALM)


def test_the_axis_past_the_loss_is_hatched_in_a_pull_alone() -> None:
    assert '<i class="fr-end" style="left:3.750%"></i>' in pane(PAGE, "f5")
    assert "fr-end" not in pane(PAGE, "nuit")


def test_a_night_of_one_pull_says_so_in_the_singular() -> None:
    lone = LISTED.model_copy(update={
        "pulls": LISTED.pulls[:1],
        "deaths": tuple(each for each in LISTED.deaths if each.fight_id == 1),
    })
    html = night_html(lone, timeline=timeline_of(only(timeline_rows(), 1), lone))

    assert "Toute la soirée (1 pull)" in html and "<b>Morts du pull</b>" in html
    assert "Pas de moyenne sur moins de 3 pulls" in pane(html, "nuit")
    assert_self_contained(html)
    assert_every_tooltip_is_named(html)


def test_a_player_with_no_defensive_pressed_all_night_says_so() -> None:
    assert timeline_part(PAGE).count("Aucun défensif personnel posé cette soirée.") == 15


def test_the_method_states_the_rules_from_the_code_that_applies_them() -> None:
    [damage, blow, cooldowns, casts, limits] = re.findall(
        r"<li><b>(?:La frise|Ce que la frise)[^<]*</b>.*?</li>", PAGE
    )

    assert "au moins 3" in damage and "sur les 3 kills proches" in damage
    assert "2,5 fois" in blow and "à 4 s au plus" in blow and "Ce n'est pas un pic" in blow
    assert "à 6 s au plus" in casts
    assert "trop tôt ou trop tard" in limits
    assert "n'ont pas encore toutes été relues par le raid leader" in cooldowns
    assert "dit s'il ne s'est pas déclenché ou si le talent n'est pas pris" in cooldowns


def test_a_cheat_death_not_taken_is_drawn_with_the_reason_over_the_night_and_in_a_pull() -> None:
    untaken = button(MAGE, 86949, "Cauterize", {}, held=(), is_raid=False).model_copy(
        update={"is_cheat": True}
    )
    part = timeline_part(
        night_html(LISTED, timeline=timeline_of(timeline_rows(own=(untaken,))))
    )

    assert part.count('<span class="fr-none">Talent pas pris de la soirée</span>') == 1
    assert part.count('<span class="fr-none">Talent pas pris sur ce pull</span>') == 3


def test_the_method_gives_the_day_the_sentences_were_read() -> None:
    read = build_timeline(
        timeline_rows(), build_night_page(LISTED), LISTED.deaths, frozenset(), {},
        buttons=Glossary(reviewed="28/12/2026"),
    )

    assert "est écrit à la main, et relu le 28/12/2026" in night_html(LISTED, timeline=read)


@pytest.mark.parametrize("scheme", [0, 1], ids=["light", "dark"])
def test_each_source_has_a_colour_of_its_own_in_both_themes(scheme: int) -> None:
    pairs = re.findall(r"--fr-[0-6x]:light-dark\((#\w{6}),(#\w{6})\)", STYLE)

    assert len(pairs) == 8
    assert len({pair[scheme] for pair in pairs}) == 8


TIMELINE_BUDGET_BYTES = 279_000
"""What the timeline of `PAGE` may weigh, under one percent above the 277,548 bytes measured on
2026-12-29.

It is most of a night page: 15 MB of the 21 of the heaviest real night, which the owner accepted.
No test can read a real night, so this fixture stands for it."""


def test_the_timeline_stays_inside_its_byte_budget() -> None:
    weight = len(PAGE.encode("utf-8")) - len(night_html(LISTED).encode("utf-8"))

    assert weight <= TIMELINE_BUDGET_BYTES, (
        f"The timeline weighs {weight} bytes, past its budget of {TIMELINE_BUDGET_BYTES}. Look at "
        "what grew: each pull repeats it for every player. Raise the number only on purpose."
    )


def test_a_card_leads_to_its_death_on_the_timeline() -> None:
    """Each link says the pull, the player and the seconds; the script sets those and no other."""
    links = re.findall(
        r'<article class="mort card" id="mort-([^"]+)">.*?<a href="#la-frise" data-vue="([^"]+)" '
        r'data-qui="([^"]+)" data-debut="(\d+)" data-fin="(\d+)">Voir sur la frise</a>',
        PAGE, re.S,
    )

    assert links == [
        ("1-1", "f1", f"p{MAGE}", "0", "30"), ("1-2", "f1", f"p{TANK}", "0", "30"),
        ("1-3", "f1", "p12", "9", "40"), ("2-1", "f3", f"p{MAGE}", "0", "31"),
    ]
    part = timeline_part(PAGE)
    for key, view, scope, _, _ in links:
        assert f'<option value="{view}">' in part
        assert f'<option value="{scope}">' in part
        # The death's own name, in the pane shown, is what the page scrolls to and lights.
        assert pane(PAGE, view).count(f'href="#mort-{key}" draggable="false" class="fr-name') == 1
    for said in ('source.value = "";', 'getAttribute("data-debut")', 'getAttribute("data-fin")'):
        assert said in SCRIPT.split("a[data-vue]")[1]


def test_the_way_back_to_the_card_shows_once_a_card_led_here() -> None:
    link = '<a href="#les-morts" id="fr-fiche" draggable="false" hidden>Revenir à la fiche</a>'

    assert PAGE.count(link) == 1
    assert 'byId("fr-fiche").hidden = false;' in SCRIPT
    # It opens the card left, where any other link to the deaths opens the first of them.
    assert "a[href='#les-morts']:not(#fr-fiche)" in DEATHS


def test_a_card_leads_nowhere_with_no_timeline_and_a_calm_night_has_no_way_back() -> None:
    assert "Voir sur la frise" not in markup(night_html(LISTED))
    assert "fr-fiche" not in markup(CALM)

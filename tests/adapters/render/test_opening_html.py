# ABOUTME: The run page's opening as markup: the tiles, the note's prose and its points.
# ABOUTME: The template writes what the builder decided, and a figure in prose hosts its panel.

import re
from pathlib import Path

import pytest

from tests.adapters.render.test_compared_html import rules_of, the_tables_sheet
from tests.adapters.render.test_html import a_report
from tests.adapters.render.tooltips import panel_of
from tests.domain.report.test_build_observations import SUBJECT, a_finding, a_loaded
from tests.domain.report.test_opening import FIGURES, NOTE, SHIELD
from wowperf.adapters.render import html
from wowperf.adapters.render.html import _environment, render
from wowperf.domain.comparison.measures import Verdict
from wowperf.domain.report.build import build_report
from wowperf.domain.report.model import Opening
from wowperf.domain.report.opening import build_opening, parse_run_note
from wowperf.domain.season import Consumables, Defensives

GOLDEN = Path(__file__).parent / "golden"
TEMPLATES = Path(html.__file__).parent
SUMMARY = '<section class="panel" data-tab-panel="main" id="tab-summary">'


def page(text: str | None = NOTE) -> str:
    note = None if text is None else parse_run_note("run.toml", text)
    return render(a_report(opening=build_opening(FIGURES, note)))


MARKUP = re.compile(r"<[^>]+>")


def lede_of(html: str) -> str:
    """The paragraph that holds the note's summary."""
    start = html.index('<p class="lede">')
    return html[start:html.index("</p>", start)]


def opening_of(html: str) -> str:
    """The opening's markup: from its first element to the Summary tab's first section."""
    return html[html.index('<div class="opening'):html.index('<h2 id="ledger">')]


def test_a_page_with_no_figure_and_no_note_draws_no_opening() -> None:
    html = render(a_report())

    assert 'id="opening"' not in html
    assert '<div class="fig1">' not in html
    assert 'id="work"' not in html


def test_the_opening_sits_inside_the_summary_panel_above_its_first_section() -> None:
    # The panel-hiding rule only touches `.panel` elements, so anything drawn
    # outside one would show on every tab.
    html = page()

    assert html.index(SUMMARY) < html.index('id="opening"') < html.index('id="work"')
    assert html.index('id="work"') < html.index('<h2 id="ledger">')


def test_a_tile_writes_its_figure_its_badge_and_what_stands_beside_it() -> None:
    assert (
        '<div class="fig1"><b>25:24</b><span>Key time '
        '<a class="badge badge-derived" href="#provenance">derived</a></span>'
        "<small>median of 5 fast runs: 21:25</small><small>range 20:54 to 21:32</small></div>"
    ) in page(None)


def test_a_tile_with_nothing_beside_it_writes_its_figure_alone() -> None:
    figures = tuple(
        figure.model_copy(update={"median": None, "low": None, "high": None, "sample": 0})
        for figure in FIGURES
    )
    html = render(a_report(opening=build_opening(figures, None)))

    assert html.count('<div class="fig1">') == 4
    assert "<small>" not in opening_of(html)


def test_without_a_note_the_tiles_are_the_whole_opening() -> None:
    html = page(None)

    assert '<div class="opening bare" id="opening">' in html
    assert 'id="headline"' not in html and 'class="draft"' not in html
    assert 'id="work"' not in html


def test_a_note_s_headline_and_summary_are_written_beside_the_tiles() -> None:
    found = opening_of(page())

    assert found.startswith('<div class="opening" id="opening">')
    assert '<h2 id="headline">The time was lost inside the pulls</h2>' in found
    assert found.index('id="headline"') < found.index('<div class="figs">')
    assert MARKUP.sub("", lede_of(found)) == (
        "The key took 25:24, against 21:25 for the fast runs."
    )


def test_a_draft_is_marked_above_its_headline_and_a_validated_note_is_not() -> None:
    draft = page()

    assert draft.index('<p class="draft">Draft, to validate</p>') < draft.index('id="headline"')
    assert 'class="draft"' not in page(NOTE.replace('"draft"', '"validated"'))


def test_a_figure_in_the_prose_is_a_host_a_keyboard_reaches_and_names_its_panel() -> None:
    html = page()
    [ours, median] = re.findall(
        r'<span class="fg" tabindex="0" data-tip="[^"]+">[^<]+</span>', lede_of(html)
    )

    panel = panel_of(html, ours)

    assert ">25:24<" in ours and ">21:25<" in median
    assert '<span class="tip-head">Key time</span>' in panel
    assert "This run" in panel and "Median of 5 fast runs" in panel and "20:54 to 21:32" in panel
    # Ours and the median are one figure, and the page writes its panel once.
    assert panel_of(html, median) == panel


def test_the_points_are_a_numbered_list_in_the_note_s_order() -> None:
    html = page()
    work = html[html.index('<ol class="work">'):html.index("</ol>")]

    assert re.findall(r'<li class="card"><h3>([^<]+)</h3>', work) == [
        "Cast Shield Slam more often on bosses",
        "Two deaths early in the key",
        "Call the route before the key starts",
    ]


def points(html: str) -> list[str]:
    work = html[html.index('<ol class="work">'):html.index("</ol>")]
    return work.split('<li class="card">')[1:]


def test_a_point_writes_the_figure_that_follows_it_and_links_to_its_finding() -> None:
    first = points(page())[0]
    follows = first[first.index('<p class="follows">'):]

    assert MARKUP.sub("", follows).split("\n")[0] == (
        "Shield Slam, casts a minute on bosses derived 1.4 · median of 5 top parses 2.6 "
        "· range 1.9 to 3.7 · below · its finding"
    )
    assert '<a href="#finding-compare.spells.2001.emberkin-0">its finding</a>' in follows
    assert '<a class="badge badge-derived" href="#provenance">derived</a> <b>1.4</b>' in follows


def test_a_point_s_line_draws_its_figure_on_the_strip_right_after_the_range() -> None:
    """At the coordinates the figure carries: the template prints them and places nothing."""
    first = points(page())[0]
    follows = first[first.index('<p class="follows">'):]

    assert (
        ' · range 1.9 to 3.7<span class="strip" aria-hidden="true">'
        '<i class="strip-band" style="left:51.4%;width:48.6%"></i>'
        '<i class="strip-median" style="left:70.3%"></i>'
        '<i class="strip-ours" style="left:37.8%"></i></span> · '
    ) in follows


@pytest.mark.parametrize("verdict", [Verdict.BELOW, Verdict.ABOVE])
def test_a_point_s_verdict_that_says_a_direction_is_marked_with_its_word(
    verdict: Verdict,
) -> None:
    judged = SHIELD.model_copy(update={"verdict": verdict})
    note = parse_run_note("run.toml", NOTE)
    html = render(a_report(opening=build_opening((judged, *FIGURES[1:]), note)))
    first = points(html)[0]

    word = verdict.value
    assert f' · <span class="vd v-{word}">{word}</span> · <a href=' in first


@pytest.mark.parametrize(
    ("verdict", "word"),
    [(Verdict.LEVEL, "level"), (Verdict.UNJUDGED, "not judged"),
     (Verdict.BOSSES_ONLY, "not judged")],
)
def test_a_point_s_verdict_that_says_no_direction_is_its_word_alone(
    verdict: Verdict, word: str
) -> None:
    judged = SHIELD.model_copy(update={"verdict": verdict})
    note = parse_run_note("run.toml", NOTE)
    html = render(a_report(opening=build_opening((judged, *FIGURES[1:]), note)))
    first = points(html)[0]

    assert f"</span> · {word} · <a href=" in first
    assert 'class="vd' not in first


def test_a_point_followed_by_a_cost_says_that_nothing_stands_beside_it() -> None:
    second = points(page())[1]
    follows = second[second.index('<p class="follows">'):]

    assert MARKUP.sub("", follows).split("\n")[0] == (
        "Time the group played without a dead player measured 0:22 · no reference beside it "
        "· its finding"
    )
    # Nothing was drawn to set it beside, so there is no range to draw it on.
    assert 'class="strip"' not in follows
    assert 'class="vd' not in follows


def test_the_mark_of_a_point_s_verdict_is_the_one_a_table_s_verdict_has() -> None:
    """One mark for one meaning: down in the references' hue, up in ours, and the word
    held on its mark's line."""
    rules = rules_of(the_tables_sheet())

    assert "border-top-color: var(--theirs-text);" in rules[".vd.v-below::before"]
    assert "border-bottom-color: var(--ours-text);" in rules[".vd.v-above::before"]
    assert rules[".vd.v-below::before"] == rules[".compared-rows tr.v-below .vd::before"]
    assert rules[".vd.v-above::before"] == rules[".compared-rows tr.v-above .vd::before"]
    assert rules[".follows .vd"] == "white-space: nowrap;"


def test_a_point_that_names_no_figure_writes_no_line_under_it() -> None:
    third = points(page())[2]

    assert "Nothing in the log measures it." in third
    assert 'class="follows"' not in third


def test_a_figure_no_finding_states_writes_no_link() -> None:
    html = page(NOTE.replace('measure = "cast.boss.2001"', 'measure = "key.deaths"'))

    assert "its finding" not in points(html)[0]


def test_a_note_cannot_smuggle_markup_into_the_page() -> None:
    text = (
        NOTE.replace("The time was lost inside the pulls", "<b>lost</b>")
        .replace("The key took", "<i>took</i>")
        .replace("Two deaths early in the key", "<u>deaths</u>")
        .replace("They cost", "<s>cost</s>")
    )

    html = page(text)

    for tag in ("<b>lost</b>", "<i>took</i>", "<u>deaths</u>", "<s>cost</s>"):
        assert tag not in html
    for written in ("&lt;b&gt;lost", "&lt;i&gt;took", "&lt;u&gt;deaths", "&lt;s&gt;cost"):
        assert written in html


def test_every_link_of_the_opening_lands_on_a_finding_the_page_draws() -> None:
    # Built from findings, as the command builds it: a figure's finding is one the
    # page places somewhere, and the link names that place.
    findings = (
        a_finding("compare.duration", title="We finished behind the fast runs"),
        a_finding("compare.spells.2001.emberkin-0", title="Shield Slam is cast less"),
        a_finding("deaths.total", seconds=22.0, title="Deaths cost time"),
    )
    report = build_report(
        a_loaded(), findings, None, None, SUBJECT, parse_run_note("run.toml", NOTE),
        "2026-09-05 14:02", Defensives(entries=()), Consumables(), figures=FIGURES,
    )

    html = render(report)
    links = re.findall(r'<a href="#(finding-[^"]+)">its finding</a>', html)

    assert links == ["finding-compare.spells.2001.emberkin-0", "finding-deaths.total"]
    for target in links:
        assert html.count(f'id="{target}"') == 1, target


def test_an_opening_with_points_and_no_tile_is_still_written() -> None:
    # A caller that gave a note and no key figure: the prose is not dropped.
    lone = Opening(headline="A headline")

    html = render(a_report(opening=lone))

    assert '<h2 id="headline">A headline</h2>' in html
    assert '<div class="figs">' not in html


def the_opening_s_sheet() -> str:
    return _environment().get_template("opening.css.j2").render()


def test_the_run_page_carries_the_opening_s_rules_once() -> None:
    html = render(a_report())

    assert html.count(the_opening_s_sheet()) == 1
    assert ".opening {" in the_opening_s_sheet()


def test_only_the_two_pages_that_open_on_a_note_include_the_opening_s_rules() -> None:
    # The night page is held to a byte budget: what only a run's page and a character's
    # draw stays off it.
    including = sorted(
        template.name
        for template in TEMPLATES.rglob("*.j2")
        if '"opening.css.j2"' in template.read_text(encoding="utf-8")
    )

    assert including == ["character.html.j2", "report.html.j2"]


@pytest.mark.parametrize("name", ["raid.html", "night.html", "progression.html"])
def test_a_page_that_opens_on_no_note_carries_none_of_the_opening_s_rules(name: str) -> None:
    # Whichever sheet the rules were put in: the pinned pages are what a reader is served.
    assert ".opening" not in (GOLDEN / name).read_text(encoding="utf-8")


def test_the_opening_s_rules_type_no_colour_and_write_words_in_the_page_s_ink() -> None:
    sheet = re.sub(r"/\*.*?\*/", "", the_opening_s_sheet(), flags=re.S)

    assert re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", sheet) == []
    assert set(re.findall(r"(?<![-\w])color: var\((--[\w-]+)\)", sheet)) == {"--ink", "--ink-dim"}


def test_the_opening_draws_its_tiles_with_the_base_s_and_restates_none_of_its_rules() -> None:
    sheet = re.sub(r"/\*.*?\*/", "", the_opening_s_sheet(), flags=re.S)
    selectors = {" ".join(one.split()) for one in re.findall(r"([^{},]+)[{,]", sheet)}

    assert not selectors & {
        ".figs", ".fig1", ".fig1 b", ".fig1>span", ".fig1 small", ".card", ".badge",
    }

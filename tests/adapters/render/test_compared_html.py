# ABOUTME: The Players tab's comparison tables as markup: open blocks whose rows carry findings.
# ABOUTME: The template writes the anchor, the panel, the strip and the method the builder gave.

import re
from pathlib import Path

import pytest
from markupsafe import escape

from tests.adapters.render.test_html import a_report, a_row
from tests.adapters.render.test_html_invariants import (
    ABOVE_ROW,
    BELOW_ROW,
    DERIVED,
    compared_findings,
    compared_html,
    compared_report,
    minimal_html,
    player_cards,
    rich_comparison_measures,
    rich_loaded,
)
from tests.adapters.render.test_html_sections import a_player_card
from tests.adapters.render.tooltips import panel_of
from wowperf.adapters.render import html as render_module
from wowperf.adapters.render.html import _environment, render
from wowperf.domain.report.figures import run_figures
from wowperf.domain.report.model import ComparisonRow, ComparisonTable, Method, Strip
from wowperf.domain.report.opening import parse_run_note

GOLDEN = Path(__file__).parent / "golden"
TEMPLATES = Path(render_module.__file__).parent

ROW = re.compile(r"<tr class=\"v-[^\"]*\"[^>]*>.*?</tr>", re.DOTALL)
STRIP_KEY = '<p class="sub strip-key">'


def row_of(html: str, name: str) -> str:
    """The one comparison row that names `name`, tag included."""
    rows: list[str] = ROW.findall(html)
    [row] = [row for row in rows if f">{escape(name)}</span>" in row]
    return row


def a_table(**fields: object) -> ComparisonTable:
    table = ComparisonTable(
        heading="Casts on boss pulls",
        caption="A caption.",
        badge=DERIVED,
        rows=(
            ComparisonRow(
                ability_id=2001, name="Shield Slam", ours="1.4", theirs="2.6",
                spread="1.9 to 3.7", sample="3 top parses", verdict="below",
                verdict_label="Below",
                strip=Strip(low="51.4", width="48.6", median="70.3", ours="37.8"),
            ),
        ),
    )
    return table.model_copy(update=fields)


def test_a_table_is_a_block_under_its_heading_and_its_badge() -> None:
    html = compared_html()

    assert html.count('<div class="compared">') == 1
    assert (
        '<h4>Casts on boss pulls <a class="badge badge-derived" href="#provenance">derived</a>'
        "</h4>"
    ) in html


def test_a_card_s_tables_follow_its_timeline_and_precede_its_cards() -> None:
    """The measured figures are read first; the cards under them are what no row holds."""
    card = a_player_card(
        damage_rows=(a_row("players.damage.0"),),
        spell_and_talent_rows=(a_row("compare.talents.briala-0"),),
        comparison_tables=(a_table(),),
    )

    html = render(a_report(players=(card,)))
    [drawn] = player_cards(html).values()

    stats, table = drawn.index('<p class="stats">'), drawn.index('<div class="compared">')
    damage = drawn.index('id="finding-players.damage.0"')
    talents = drawn.index('id="finding-compare.talents.briala-0"')
    assert stats < table < damage < talents


def test_a_row_a_finding_is_about_is_that_finding_s_place_on_the_page() -> None:
    html = compared_html()

    below, above = row_of(html, "Guardian's Ward"), row_of(html, "Arcane Blast")

    assert below.startswith(f'<tr class="v-below" id="finding-{BELOW_ROW}">')
    assert above.startswith(f'<tr class="v-above" id="finding-{ABOVE_ROW}">')
    for finding_id in (BELOW_ROW, ABOVE_ROW):
        assert html.count(f'id="finding-{finding_id}"') == 1


def test_the_sentence_of_a_finding_its_row_carries_is_not_drawn() -> None:
    html = compared_html()
    carried = [f for f in compared_findings() if f.id in (BELOW_ROW, ABOVE_ROW)]

    assert len(carried) == 2
    for finding in carried:
        assert str(escape(finding.title)) not in html, finding.id


def test_a_row_no_finding_is_about_has_no_anchor() -> None:
    html = render(a_report(players=(a_player_card(comparison_tables=(a_table(),)),)))

    assert row_of(html, "Shield Slam").startswith('<tr class="v-below">\n')


def test_a_row_s_ability_hosts_its_finding_s_panel_with_the_evidence_as_its_note() -> None:
    html = compared_html()

    panel = panel_of(html, row_of(html, "Guardian's Ward"))

    assert '<span class="tip-label">This run</span><span class="tip-value">0.5 a minute' in panel
    assert '<span class="tip-note">ability 2 · ours over 90s of boss pulls</span>' in panel
    # A finding that earned no panel gives its row an anchor and nothing to hover.
    assert "data-tip" not in row_of(html, "Arcane Blast")


def test_a_strip_is_drawn_at_the_builder_s_coordinates() -> None:
    report = compared_report()
    html = render(report)
    rows = [row for card in report.players for table in card.comparison_tables
            for row in table.rows]

    assert [row.strip for row in rows] == [
        Strip(low="66.7", width="16.7", median="75.0", ours="100.0"),
        Strip(low="100.0", width="0.0", median="100.0", ours="50.0"),
    ]
    for row in rows:
        assert row.strip is not None
        assert (
            '<td><span class="strip" aria-hidden="true">'
            f'<i class="strip-band" style="left:{row.strip.low}%;width:{row.strip.width}%"></i>'
            f'<i class="strip-median" style="left:{row.strip.median}%"></i>'
            f'<i class="strip-ours" style="left:{row.strip.ours}%"></i></span></td>'
        ) in row_of(html, row.name)


def test_the_strip_s_column_follows_the_verdict_and_precedes_the_extra_cells() -> None:
    table = a_table(
        figures=False, cell_headings=("Overall",),
        rows=(a_table().rows[0].model_copy(update={"cells": ("62% against 98%",)}),),
    )

    html = render(a_report(players=(a_player_card(comparison_tables=(table,)),)))

    assert (
        '<th scope="col">Verdict</th><th scope="col">Against the range</th>'
        '<th scope="col" class="num">Overall</th>'
    ) in html
    assert re.search(
        r'<td class="vd">Below</td><td><span class="strip".*?</span></td>'
        r'<td class="num">62% against 98%</td>',
        row_of(html, "Shield Slam"),
    )


def test_a_row_with_no_figure_to_place_leaves_the_strip_s_cell_empty() -> None:
    table = a_table(rows=(a_table().rows[0].model_copy(update={"strip": None}),))

    html = render(a_report(players=(a_player_card(comparison_tables=(table,)),)))

    assert '<td class="vd">Below</td><td></td>' in row_of(html, "Shield Slam")
    assert 'class="strip"' not in row_of(html, "Shield Slam")


def test_the_strip_is_explained_once_on_a_card_with_tables_and_never_without() -> None:
    cards = player_cards(compared_html())

    with_tables = [card for card in cards.values() if '<div class="compared">' in card]
    without = [card for card in cards.values() if '<div class="compared">' not in card]
    assert len(with_tables) == 1 and without
    [card] = with_tables
    assert card.count(STRIP_KEY) == 1
    assert card.index(STRIP_KEY) < card.index('<div class="compared">')
    assert all(STRIP_KEY not in card for card in without)
    assert STRIP_KEY not in minimal_html()


def test_two_tables_on_one_card_share_one_explanation_of_the_strip() -> None:
    card = a_player_card(
        comparison_tables=(a_table(), a_table(heading="Casts on shared trash packs"))
    )

    html = render(a_report(players=(card,)))

    assert html.count('<div class="compared">') == 2
    assert html.count(STRIP_KEY) == 1


def test_the_explanation_of_the_strip_shows_a_key_for_each_of_its_three_marks() -> None:
    """Its last sentence is there for the row whose dot stands outside the band and whose
    word is Level, and for the one inside it whose word is Above: a rate and an uptime are
    judged by their distance from the median."""
    html = compared_html()
    start = html.index(STRIP_KEY)
    key = html[start:html.index("</p>", start)]

    assert re.sub(r"<[^>]+>", "", key) == (
        "Each strip runs from zero to the larger of our figure and the sample's highest: "
        " the sample's range,  its median,  ours. "
        "A verdict is the comparison's own and is not read off the strip: "
        "a dot outside the band can read Level, and one inside it Below or Above."
    )
    assert re.findall(r'<i class="([^"]+)"></i>', key) == [
        "strip-band", "strip-median", "strip-ours"
    ]


def test_a_table_states_its_rows_method_once_between_its_caption_and_its_rows() -> None:
    table = a_table(
        methods=(
            Method(label="Below", text="Both rates are casts a minute of boss pulls."),
            Method(label="Above", text="A difference, and no verdict on it."),
        )
    )

    html = render(a_report(players=(a_player_card(comparison_tables=(table,)),)))

    assert (
        '  <p class="sub">A caption.</p>\n'
        '  <p class="sub"><b>Below.</b> Both rates are casts a minute of boss pulls.</p>\n'
        '  <p class="sub"><b>Above.</b> A difference, and no verdict on it.</p>\n'
        '  <table class="compared-rows">'
    ) in html


def test_the_compared_page_states_each_direction_s_method_once() -> None:
    html = compared_html()

    for finding_id, label in ((BELOW_ROW, "Below"), (ABOVE_ROW, "Above")):
        [finding] = [f for f in compared_findings() if f.id == finding_id]
        assert html.count(f'<p class="sub"><b>{label}.</b> {escape(finding.detail)}</p>') == 1


def test_a_link_from_the_opening_to_a_finding_its_row_carries_lands_on_that_row() -> None:
    """A point's figure names its finding. Where a row carries that finding the link
    must still land on one element, and that element is the row."""
    measures = rich_comparison_measures()["emberkin-0"]
    figures = run_figures(rich_loaded(), None, compared_findings(), measures, "emberkin-0")
    note = parse_run_note(
        "run.toml",
        'status = "draft"\nheadline = "One cast is behind"\nsummary = "A sentence."\n'
        '[[work]]\ntitle = "Cast it more often on bosses"\n'
        'why = "{cast.boss.2} a minute against {cast.boss.2:median}."\n'
        'measure = "cast.boss.2"\n',
    )

    html = render(compared_report(note, figures))

    assert re.findall(r'<a href="#(finding-[^"]+)">its finding</a>', html) == [
        f"finding-{BELOW_ROW}"
    ]
    assert html.count(f'id="finding-{BELOW_ROW}"') == 1
    assert f'<tr class="v-below" id="finding-{BELOW_ROW}">' in html


def the_tables_sheet() -> str:
    return _environment().get_template("compared.css.j2").render()


def rules_of(sheet: str) -> dict[str, str]:
    """Selector to declarations, comments left out, each selector of a list on its own."""
    rules: dict[str, str] = {}
    for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", sheet,
                                                                      flags=re.S)):
        for selector in selectors.split(","):
            name = " ".join(selector.split())
            rules[name] = (rules.get(name, "") + " " + " ".join(body.split())).strip()
    return rules


def test_the_run_page_carries_the_tables_rules_once() -> None:
    html = render(a_report())

    assert html.count(the_tables_sheet()) == 1
    assert ".strip {" in the_tables_sheet()


def test_only_the_two_pages_that_draw_open_tables_include_their_rules() -> None:
    # The night page is held to a byte budget: what only a run's page and a character's
    # draw stays off it.
    including = sorted(
        template.name
        for template in TEMPLATES.rglob("*.j2")
        if '"compared.css.j2"' in template.read_text(encoding="utf-8")
    )

    assert including == ["character.html.j2", "report.html.j2"]


@pytest.mark.parametrize("name", ["raid.html", "night.html", "progression.html"])
def test_a_page_with_no_comparison_table_carries_none_of_their_rules(name: str) -> None:
    # Whichever sheet the rules were put in: the pinned pages are what a reader is served.
    pinned = (GOLDEN / name).read_text(encoding="utf-8")

    assert ".strip" not in pinned
    assert ".compared h4" not in pinned


def test_a_verdict_of_below_or_above_is_marked_before_its_word_and_no_other_is() -> None:
    """The mark is the sheet's alone, so the word stays the whole of the cell's text:
    down in the references' hue where we sit under them, up in ours where we sit over."""
    rules = rules_of(the_tables_sheet())
    marked = {selector: body for selector, body in rules.items() if "::before" in selector
              and ".vd" in selector}

    assert set(marked) >= {
        ".compared-rows tr.v-below .vd::before", ".compared-rows tr.v-above .vd::before",
    }
    assert "border-top-color: var(--theirs-text);" in marked[
        ".compared-rows tr.v-below .vd::before"
    ]
    assert "border-bottom-color: var(--ours-text);" in marked[
        ".compared-rows tr.v-above .vd::before"
    ]
    assert not [
        selector for selector in marked
        if re.search(r"v-(level|unjudged|bosses_only|described)", selector)
    ]
    # In a narrow column the word would otherwise wrap under its mark. Only the
    # marked rows hold their line: an unjudged row's cell can be a whole phrase.
    for direction in ("below", "above"):
        assert rules[f".compared-rows tr.v-{direction} .vd"] == "white-space: nowrap;"
    assert ".compared-rows .vd" not in rules


def test_a_table_s_cells_wrap_and_its_first_column_is_given_its_width() -> None:
    rules = rules_of(the_tables_sheet())

    assert rules[".compared-rows td.num"] == "white-space: normal;"
    assert rules[".compared-rows .ability"] == "white-space: normal;"
    assert rules[".compared-rows th:first-child"] == "width: 230px;"


def test_an_ability_s_icon_keeps_its_width_beside_a_name_that_wraps() -> None:
    """The pair is a flex row, and a name on two lines takes all the width its cell has: an
    icon that could shrink would be squashed to make room for it."""
    assert rules_of(the_tables_sheet())[".compared-rows .icon"] == "flex: none;"


def test_the_tables_rules_type_no_colour() -> None:
    sheet = re.sub(r"/\*.*?\*/", "", the_tables_sheet(), flags=re.S)

    assert re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", sheet) == []
    assert set(re.findall(r"var\((--[\w-]+)\)", sheet)) <= {
        "--ink", "--ink-dim", "--line", "--page", "--ours", "--theirs", "--ours-text",
        "--theirs-text",
    }


def test_the_core_s_sheet_no_longer_styles_a_summary_the_tables_do_not_have() -> None:
    sheet = _environment().get_template("report.css.j2").render(icons_by_id={})

    assert ".compared > summary" not in sheet
    assert "Collapsed by default" not in sheet

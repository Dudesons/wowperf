# ABOUTME: The character page's tables as markup: a row its findings' place, a run a column.
# ABOUTME: The template writes what the builder decided; a carried finding is anchored once.

import re

import pytest
from markupsafe import escape

from tests.adapters.render.test_character_html_invariants import RUN_FILE, panel
from tests.adapters.render.test_compared_html import rules_of, the_tables_sheet
from tests.adapters.render.test_html_invariants import ICON_HOST
from tests.adapters.render.test_opening_html import TEMPLATES, the_opening_s_sheet
from tests.contrast import READS_AT, contrast, drawn
from tests.domain.character.builders import a_finding, a_rate, a_run, a_stat, measures_of
from tests.domain.report.test_character_build import a_report
from tests.domain.report.test_character_tables import (
    BOIL,
    STRIKE,
    a_page_of,
    boss_gap,
    six_runs,
)
from wowperf.adapters.render.html import _environment, render_character
from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.character.patterns import (
    DIRECTION_DETAIL,
    REPEAT_DETAIL,
    consistent_directions,
    repeated_judgements,
)
from wowperf.domain.comparison.measures import Verdict

DIRECTION = f"character.direction.boss.{STRIKE}"
REPEAT = f"character.repeat.compare.spells.rate.{STRIKE}"
TRASH = f"character.direction.trash.{STRIKE}"
STAT = "character.direction.stat.haste"
NONE_SAT = "No measure sat on the same side of the top parses in every run."
NONE_REPEATED = "No judgement repeated in enough runs to count."


def a_page(icons: CdnIcons | None = None) -> str:
    return render_character(a_page_of(six_runs()), icons)


def summary(html: str) -> str:
    return panel(html, "tab-summary")


def table_of(html: str, heading: str) -> str:
    """One table's block: from its heading to the end of its table."""
    start = html.index(f"<h4>{heading}")
    return html[start:html.index("</table>", start)]


def row_of(html: str, finding_id: str) -> str:
    start = html.index(f'<tr id="finding-{finding_id}">')
    return html[start:html.index("</tr>", start)]


def cells_of(row: str) -> list[str]:
    return re.findall(r"<td[^>]*>.*?</td>", row, re.S)


def test_the_tables_stand_in_the_summary_before_the_cards_that_are_left() -> None:
    html = summary(a_page())

    tables = html.index('<h2 id="run-by-run">')
    assert tables < html.index("<h4>Casts on boss pulls, run by run")
    assert html.index("<h4>Casts on boss pulls, run by run") < html.index(
        "<h4>Casts on shared trash packs, run by run")
    assert html.index("</table>") < html.index('<h2 id="directions">')
    assert html.count('<table class="run-rows">') == 2


def test_a_page_with_no_row_draws_no_table_and_no_heading_for_them() -> None:
    html = render_character(a_report())

    assert 'id="run-by-run"' not in html
    assert '<table class="run-rows">' not in html


def test_a_table_is_headed_by_its_badge_and_says_what_a_cell_holds() -> None:
    block = table_of(a_page(), "Casts on boss pulls, run by run")

    assert '<a class="badge badge-derived" href="#provenance">derived</a></h4>' in block
    assert "Casts a minute on boss pulls" in block


def test_a_run_is_a_column_headed_by_its_dungeon_and_level_and_linking_its_own_page() -> None:
    block = table_of(a_page(), "Casts on boss pulls, run by run")
    head = block[block.index("<thead>"):block.index("</thead>")]

    columns = re.findall(r"<th\s[^>]*>(.*?)</th>", head, re.S)

    assert columns[0] == "Ability"
    assert columns[1] == '<a href="code000x-1.html">Altar of Fangs +18</a>'
    assert columns[6] == '<a href="code005x-6.html">Temple of Sethraliss +18</a>'
    assert columns[7:] == ["Same side", "Marked", "Median gap"]
    assert all(RUN_FILE.match(href) for href in re.findall(r'href="([^"]*)"', head))


def test_a_row_writes_a_cell_for_each_run_then_its_three_counts() -> None:
    cells = cells_of(row_of(a_page(), DIRECTION))

    assert len(cells) == 1 + 6 + 3
    assert [re.sub(r"<[^>]+>", "", cell) for cell in cells[1:]] == [
        "7.0 / 9.0", "7.0 / 9.0", "7.0 / 9.0", "7.0 / 9.0", "7.0 / 9.0", "7.0 / 9.0",
        "Below in 6 of 6", "4", "22%",
    ]


def test_a_cell_the_run_judged_is_marked_by_its_direction_and_a_level_one_is_not() -> None:
    cells = cells_of(row_of(a_page(), DIRECTION))

    assert cells[1] == '<td class="num"><span class="vd v-below">7.0 / 9.0</span></td>'
    # The fifth run sat under its median too, and its own comparison called it level.
    assert cells[5] == '<td class="num">7.0 / 9.0</td>'


def test_a_cell_judged_above_is_marked_above() -> None:
    runs = six_runs()
    runs[4] = a_run(4, measures=measures_of(
        boss=(a_rate(STRIKE, 20.0, 9.0, verdict=Verdict.ABOVE),)))

    cells = cells_of(row_of(render_character(a_page_of(runs)), REPEAT))

    assert cells[5] == '<td class="num"><span class="vd v-above">20.0 / 9.0</span></td>'


def test_a_run_that_did_not_count_is_dimmed_and_one_with_no_reading_is_a_dash() -> None:
    runs = six_runs()
    runs[4] = a_run(4, measures=measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0, verdict=Verdict.UNJUDGED),)))
    runs[5] = a_run(5)

    cells = cells_of(row_of(render_character(a_page_of(runs)), REPEAT))

    assert cells[5] == '<td class="num out">7.0 / 9.0</td>'
    assert cells[6] == '<td class="num">–</td>'


def test_every_finding_has_exactly_one_anchor_on_the_page() -> None:
    runs = six_runs()
    html = render_character(a_page_of(runs))
    found = [finding.id for finding in consistent_directions(runs) + repeated_judgements(runs)]

    assert sorted(found) == sorted([DIRECTION, REPEAT, TRASH, STAT])
    for finding_id in found:
        assert len(re.findall(rf'\sid="finding-{re.escape(finding_id)}"', html)) == 1, finding_id


def test_a_row_is_its_first_finding_s_anchor_and_holds_an_empty_one_for_each_other() -> None:
    row = row_of(a_page(), DIRECTION)
    first = cells_of(row)[0]

    assert first.startswith(f'<td><span id="finding-{REPEAT}"></span>')
    assert f'id="finding-{TRASH}"' not in row


def test_a_finding_a_row_carries_is_not_drawn_as_a_card_as_well() -> None:
    html = a_page()
    cards = re.findall(r'<div class="card" id="finding-([^"]+)">', html)

    assert cards == [STAT]


def test_the_two_methods_are_stated_once_above_the_tables_each_under_its_label() -> None:
    html = summary(a_page())
    above = html[html.index('<h2 id="run-by-run">'):html.index('<div class="compared">')]

    direction, repeat = str(escape(DIRECTION_DETAIL)), str(escape(REPEAT_DETAIL))
    assert f'<p class="sub"><b>Every run, the same side.</b> {direction}</p>' in above
    assert f'<p class="sub"><b>Judged again and again.</b> {repeat}</p>' in above
    assert html.count(direction) == 2  # once for the tables, once on the stat's card
    assert html.count(repeat) == 1


def test_a_method_no_row_carries_is_not_stated_above_the_tables() -> None:
    runs = [a_run(i, findings=(boss_gap(),), measures=measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0, verdict=Verdict.BELOW),))) for i in range(3)]

    html = render_character(a_page_of(runs))

    assert "<b>Judged again and again.</b>" in html
    assert "<b>Every run, the same side.</b>" not in html


def test_a_heading_over_cards_is_drawn_only_where_it_has_cards() -> None:
    # Every repeat is a row: no card is left under that heading, and it is not an empty state.
    html = a_page()

    assert '<h2 id="directions">' in html
    assert '<h2 id="repeats">' not in html
    assert NONE_REPEATED not in html
    assert NONE_SAT not in html


def test_a_kind_with_neither_a_row_nor_a_card_says_so_under_its_heading() -> None:
    runs = [a_run(i, findings=(boss_gap(),), measures=measures_of(
        boss=(a_rate(STRIKE, 7.0 if i else 9.5, 9.0,
                     verdict=Verdict.BELOW if i else Verdict.LEVEL),)))
            for i in range(6)]

    html = render_character(a_page_of(runs))

    # One run over its median: no direction held, and the repeat is a row.
    assert f'<tr id="finding-{REPEAT}">' in html
    assert '<h2 id="directions">' in html and NONE_SAT in html
    assert '<h2 id="repeats">' not in html and NONE_REPEATED not in html


def test_a_kind_whose_findings_are_all_rows_draws_no_heading_and_no_empty_state() -> None:
    runs = [a_run(i, measures=measures_of(boss=(a_rate(STRIKE, 7.0, 9.0),))) for i in range(6)]

    html = render_character(a_page_of(runs))

    assert f'<tr id="finding-{DIRECTION}">' in html
    assert '<h2 id="directions">' not in html and NONE_SAT not in html
    # No judgement repeated at all, in a row or in a card: that is still said.
    assert '<h2 id="repeats">' in html and NONE_REPEATED in html


def test_two_rows_that_share_a_name_state_their_id_beside_it_and_others_do_not() -> None:
    runs = [
        a_run(i, measures=measures_of(boss=(
            a_rate(STRIKE, 7.0, 9.0, name="Blood Boil"),
            a_rate(BOIL, 5.0, 9.0, name="Blood Boil"),
            a_rate(55078, 6.0, 9.0, name="Heart Strike"),
        )))
        for i in range(6)
    ]

    html = render_character(a_page_of(runs))

    assert re.findall(r'<span class="aid">([^<]*)</span>', html) == [f"id {BOIL}", f"id {STRIKE}"]
    assert '<span class="aid">' not in row_of(html, "character.direction.boss.55078")
    assert '<span class="aid">' not in a_page()


def test_a_row_s_ability_draws_its_icon_though_no_card_names_it() -> None:
    icons = CdnIcons({STRIKE: "spell_deathknight_vampiricstrike.jpg"})

    html = a_page(icons)

    assert f'<span class="icon i-{STRIKE}"' in row_of(html, DIRECTION)
    assert f".i-{STRIKE} {{ background-image: url({ICON_HOST}" in html


def test_without_an_icon_source_a_row_names_its_ability_and_draws_no_art() -> None:
    row = row_of(a_page(), DIRECTION)

    assert '<span class="ability-name">Vampiric Strike</span>' in row
    assert 'class="icon' not in row


def test_a_name_from_a_log_cannot_smuggle_markup_into_a_row() -> None:
    runs = [a_run(i, measures=measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0, name="<b>Strike</b>"),))) for i in range(6)]

    html = render_character(a_page_of(runs))

    assert "<b>Strike</b>" not in html
    assert "&lt;b&gt;Strike&lt;/b&gt;" in html


def test_no_element_id_appears_twice_on_a_page_with_tables() -> None:
    html = a_page(CdnIcons({STRIKE: "spell_deathknight_vampiricstrike.jpg"}))
    element_ids = re.findall(r'\sid="([^"]+)"', html)

    assert {value for value in element_ids if element_ids.count(value) > 1} == set()


def test_every_link_of_a_page_with_tables_is_a_fragment_it_holds_or_a_run_s_page() -> None:
    html = a_page()
    element_ids = set(re.findall(r'\sid="([^"]+)"', html))

    for href in re.findall(r'href="([^"]*)"', html):
        if href.startswith("#"):
            assert href[1:] in element_ids, href
        else:
            assert RUN_FILE.match(href), href


def test_a_page_with_tables_hides_nothing_before_the_script_runs() -> None:
    html = a_page()

    assert not re.search(r"<[^>]*\shidden[\s>=]", html)
    assert not re.search(r'style="[^"]*display', html)


def the_page_s_own_sheet() -> str:
    return _environment().get_template("character.css.j2").render()


def test_the_page_carries_the_three_sheets_its_summary_draws_with_once_each() -> None:
    html = render_character(a_report())

    for sheet in (the_opening_s_sheet(), the_tables_sheet(), the_page_s_own_sheet()):
        assert html.count(sheet) == 1
    assert ".run-rows" in the_page_s_own_sheet()


def test_only_the_character_page_includes_its_own_sheet() -> None:
    including = sorted(
        template.name
        for template in TEMPLATES.rglob("*.j2")
        if '"character.css.j2"' in template.read_text(encoding="utf-8")
    )

    assert including == ["character.html.j2"]


def test_a_cell_s_mark_is_the_one_a_point_of_the_opening_has() -> None:
    """Drawn by the tables' sheet on any marked word, so the page's own sheet draws none."""
    rules = rules_of(the_tables_sheet())

    assert ".vd.v-below::before" in rules and ".vd.v-above::before" in rules
    assert not [selector for selector in rules_of(the_page_s_own_sheet())
                if "::before" in selector]


def test_a_run_that_did_not_count_is_dimmed_by_the_page_s_own_sheet() -> None:
    rules = rules_of(the_page_s_own_sheet())

    assert rules[".run-rows td.out"] == "color: var(--ink-faint);"
    # A long name wraps in its column, as it does in a run's own table.
    assert rules[".run-rows .ability"] == "white-space: normal;"


def test_an_ability_s_icon_keeps_its_width_beside_a_name_that_wraps() -> None:
    """The icon and the name are a flex row: a name on two lines takes all the width its
    cell has, and an icon that could shrink would be squashed to make room for it."""
    assert rules_of(the_page_s_own_sheet())[".run-rows .icon"] == "flex: none;"


def test_the_three_tiles_fill_their_row_with_and_without_a_note() -> None:
    """The opening's sheet sets a run's four tiles two abreast beside a note and four
    without one, either of which would leave this page's three beside an empty cell."""
    rules = rules_of(the_page_s_own_sheet())
    three_abreast = "grid-template-columns: repeat(3, minmax(0, 1fr));"

    assert rules[".opening .figs"] == three_abreast
    assert rules[".opening.bare .figs"] == three_abreast


def test_the_page_s_own_sheet_types_no_colour() -> None:
    sheet = re.sub(r"/\*.*?\*/", "", the_page_s_own_sheet(), flags=re.S)

    assert re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", sheet) == []
    assert set(re.findall(r"var\((--[\w-]+)\)", sheet)) <= {
        "--ink-dim", "--ink-faint", "--ours-text", "--theirs-text",
    }


@pytest.mark.parametrize("theme_index", [0, 1])
@pytest.mark.parametrize("selector", [".run-rows .vd.v-below", ".run-rows .vd.v-above"])
def test_a_marked_cell_s_hue_reads_on_a_shaded_row(selector: str, theme_index: int) -> None:
    whole = _environment().get_template("report.css.j2").render(icons_by_id={})
    written = re.search(r"(?<![-\w])color: ([^;]+);", rules_of(the_page_s_own_sheet())[selector])
    assert written is not None

    ink = drawn(written.group(1), whole, theme_index)
    ground = drawn("var(--zebra)", whole, theme_index)

    assert contrast(ink, ground) >= READS_AT


def test_a_stat_s_direction_stays_a_card_under_its_heading() -> None:
    runs = [a_run(i, measures=measures_of(stats=(a_stat("haste", 0.38, 0.30),)))
            for i in range(6)]

    html = render_character(a_page_of(runs))

    assert f'<div class="card" id="finding-{STAT}">' in html
    assert '<table class="run-rows">' not in html


def test_a_finding_about_an_ability_no_run_measured_stays_a_card() -> None:
    finding = a_finding(REPEAT, slug="", ability_id=STRIKE, ability_name="Vampiric Strike",
                        title="Top parses cast Vampiric Strike more often than you on bosses")

    html = render_character(a_report(findings=(finding,)))

    assert f'<div class="card" id="finding-{REPEAT}">' in html
    assert '<table class="run-rows">' not in html

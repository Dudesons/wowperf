# ABOUTME: The character page's opening as markup: three tiles, the note's prose and its points.
# ABOUTME: The run page's own partial draws it, and a point's link lands on the row it follows.

import re

from tests.adapters.render.test_opening_html import MARKUP, lede_of, points
from tests.adapters.render.tooltips import panel_of
from tests.domain.character.builders import a_rate, a_run, measures_of
from tests.domain.report.test_character_build import a_report
from wowperf.adapters.render.html import render_character
from wowperf.domain.character.model import CharacterRun
from wowperf.domain.character.patterns import consistent_directions
from wowperf.domain.comparison.measures import Verdict
from wowperf.domain.report.character_opening import parse_character_note

STRIKE = 433895
SUMMARY = '<section class="panel" data-tab-panel="main" id="tab-summary">'

NOTE = f"""\
status = "draft"
headline = "The same button is short in every key"
summary = "Of {{runs.read}} runs read, {{runs.timed}} were timed."

[[work]]
title = "Cast Vampiric Strike more often on bosses"
why = "Under the top parses in {{cast.boss.{STRIKE}}}, by {{cast.boss.{STRIKE}:gap}}."
measure = "cast.boss.{STRIKE}"

[[work]]
title = "Play the dungeon that was left out"
why = "{{dungeons.left_out}} has no run to read."
measure = "dungeons.left_out"

[[work]]
title = "Ask the group about the route"
why = "Nothing in these runs measures it."
"""


def six_runs() -> list[CharacterRun]:
    """Six runs under their median on one boss ability, which four of them judged below."""
    return [
        a_run(i, measures=measures_of(boss=(a_rate(
            STRIKE, 7.0, 9.0, verdict=Verdict.BELOW if i < 4 else Verdict.LEVEL),)))
        for i in range(6)
    ]


def page(text: str | None = NOTE) -> str:
    runs = six_runs()
    note = None if text is None else parse_character_note("character.note.toml", text)
    return render_character(a_report(runs=runs, findings=consistent_directions(runs), note=note))


def test_without_a_note_the_page_opens_on_its_three_tiles_in_order() -> None:
    html = page(None)

    assert '<div class="opening bare" id="opening">' in html
    assert re.findall(r'<div class="fig1"><b>([^<]+)</b><span>([^<]+) <a', html) == [
        ("6", "Runs read"), ("6", "Runs timed"), ("1", "Dungeons left out"),
    ]
    assert 'id="headline"' not in html and 'id="work"' not in html


def test_a_tile_is_badged_and_sets_nothing_beside_its_count() -> None:
    assert (
        '<div class="fig1"><b>6</b><span>Runs read '
        '<a class="badge badge-measured" href="#provenance">measured</a></span></div>'
    ) in page(None)


def test_the_opening_sits_in_the_summary_panel_above_the_tables() -> None:
    html = page()

    assert html.index(SUMMARY) < html.index('id="opening"') < html.index('id="work"')
    assert html.index('id="work"') < html.index('<h2 id="run-by-run">')


def test_a_note_s_headline_draft_mark_and_summary_are_written_as_a_run_s_are() -> None:
    html = page()

    assert '<div class="opening" id="opening">' in html
    assert html.index('<p class="draft">Draft, to validate</p>') < html.index('id="headline"')
    assert '<h2 id="headline">The same button is short in every key</h2>' in html
    assert MARKUP.sub("", lede_of(html)) == "Of 6 runs read, 6 were timed."
    assert 'class="draft"' not in page(NOTE.replace('"draft"', '"validated"'))


def test_a_row_s_figure_in_the_prose_hosts_a_panel_saying_side_gap_and_marks() -> None:
    first = points(page())[0]
    [count, gap] = re.findall(
        r'<span class="fg" tabindex="0" data-tip="[^"]+">[^<]+</span>', first
    )

    html = page()
    panel = panel_of(html, count)

    assert ">6 of 6 runs<" in count and ">22%<" in gap
    assert ('<span class="tip-head">Vampiric Strike, casts a minute on bosses: '
            "runs below top parses</span>") in panel
    words = MARKUP.sub(" ", panel)
    assert re.search(r"Runs below top parses\s+derived\s+6 of 6 runs", words)
    assert re.search(r"Median gap\s+22%", words)
    assert re.search(r"Judged below by the run&#39;s own comparison\s+4 of 6 runs", words)
    # The count and its gap are one figure, and the page writes its panel once.
    assert panel_of(html, gap) == panel


def test_a_point_following_a_row_reads_count_gap_side_and_links_to_its_finding() -> None:
    first = points(page())[0]
    follows = first[first.index('<p class="follows">'):]

    assert MARKUP.sub("", follows).split("\n")[0] == (
        "Vampiric Strike, casts a minute on bosses: runs below top parses derived "
        "6 of 6 runs · median gap 22% · below · its finding"
    )
    assert ' · <span class="vd v-below">below</span> · <a href=' in follows
    assert f'<a href="#finding-character.direction.boss.{STRIKE}">its finding</a>' in follows


def test_a_point_s_link_lands_on_the_row_of_the_tables_and_nowhere_else() -> None:
    html = page()

    assert re.findall(r'<a href="#(finding-[^"]+)">its finding</a>', html) == [
        f"finding-character.direction.boss.{STRIKE}"
    ]
    assert html.count(f'id="finding-character.direction.boss.{STRIKE}"') == 1
    assert f'<tr id="finding-character.direction.boss.{STRIKE}">' in html


def test_a_point_following_a_count_of_the_runs_says_it_has_no_gap_and_links_nowhere() -> None:
    second = points(page())[1]
    follows = second[second.index('<p class="follows">'):]

    assert MARKUP.sub("", follows).split("\n")[0] == (
        "Dungeons left out measured 1 · no median gap"
    )
    assert 'class="vd' not in follows and "its finding" not in follows


def test_a_point_that_names_no_figure_writes_no_line_under_it() -> None:
    third = points(page())[2]

    assert "Nothing in these runs measures it." in third
    assert 'class="follows"' not in third


def test_a_note_cannot_smuggle_markup_into_the_character_page() -> None:
    html = page(NOTE.replace("The same button is short in every key", "<b>short</b>")
                .replace("Nothing in these runs", "<i>Nothing</i> in these runs"))

    assert "<b>short</b>" not in html and "<i>Nothing</i>" not in html
    assert "&lt;b&gt;short&lt;/b&gt;" in html and "&lt;i&gt;Nothing&lt;/i&gt;" in html


def test_the_page_has_no_narrative_section() -> None:
    assert 'id="narrative"' not in page() and 'class="narrative"' not in page()

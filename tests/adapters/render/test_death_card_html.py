# ABOUTME: The full death card as each page draws it: its heading, its curve, what hit, the events
# ABOUTME: and the chips. And which pages carry the rules and the script that draw one.

import re
from collections.abc import Callable
from pathlib import Path

import pytest
from markupsafe import escape

from tests.adapters.render.test_deaths_healers_html import mplus_html
from tests.adapters.render.test_night_html_invariants import (
    a_night_page_with_no_cards,
    a_night_report,
    golden_night_html,
)
from tests.adapters.render.test_raid_html_invariants import (
    _panel,
    a_golden_raid_report,
    golden_raid_html,
)
from tests.adapters.render.tooltips import panels_named_by
from wowperf.adapters.render import html as renderer
from wowperf.adapters.render.html import _environment, render_night, render_raid
from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.analysis.death_kinds import DeathClass
from wowperf.domain.report.model import DeathCard, HealthCurve

TEMPLATES = Path(renderer.__file__).parent


def the_card() -> DeathCard:
    """The one death of the pinned raid page: a whole run-up, built by the real builder."""
    (card,) = a_golden_raid_report().deaths
    return card


def the_curve() -> HealthCurve:
    curve = the_card().health_curve
    assert curve is not None
    return curve


PAGES: dict[str, Callable[[], str]] = {
    "run": lambda: mplus_html(the_card()),
    "raid": golden_raid_html,
}


def card_on(html: str) -> str:
    """The full card's own markup, up to what the Deaths tab draws after its cards."""
    panel = _panel(html, "tab-deaths")
    start = panel.index('<div class="card death-card"')
    ends = [at for mark in ('<p class="sub">Not additive', "</section>")
            if (at := panel.find(mark, start)) > 0]
    return panel[start:min(ends)]


def text_of(markup: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", markup)).strip()


def test_the_fixture_s_card_holds_every_part_a_card_can_draw() -> None:
    """The precondition of the pinned page: a part the fixture lacks is a part it cannot guard."""
    card, curve = the_card(), the_curve()

    assert not card.is_trimmed
    assert card.speed and card.sentence and card.what_hit and card.timeline_unlisted
    assert len(card.what_hit.rows) > 1
    assert {row.kind for row in card.timeline} == {"hit", "heals", "absorb", "cast"}
    assert curve.zone and curve.covers and curve.readings and curve.moments
    assert 0 < len(curve.marks) < sum(row.kind == "hit" for row in card.timeline)
    assert {line.state for group in card.availability for line in group.lines} >= {
        "faded", "unseen"
    }


@pytest.mark.parametrize("page", sorted(PAGES))
def test_the_parts_of_a_full_card_come_in_their_order(page: str) -> None:
    html = card_on(PAGES[page]())

    parts = [
        '<p class="death-crumb">', "<h3>", '<p class="detail">', "<h4>Health</h4>",
        '<div class="hp-pinned">', '<svg class="hp-curve"', '<p class="hp-keys">',
        "A dot is", '<div class="death-grid">', "<h4>What hit", "<h4>Events</h4>",
        '<details class="events">', "not listed", "<h4>Their defensives",
        "<h5>Consumables", "<h4>What the others could give", 'class="avail healers"',
    ]
    places = [html.find(part) for part in parts]
    assert -1 not in places, parts[places.index(-1)]
    assert places == sorted(places)


@pytest.mark.parametrize("page", sorted(PAGES))
def test_the_crumb_and_the_heading_say_when_how_who_and_what(page: str) -> None:
    card, html = the_card(), card_on(PAGES[page]())

    crumb = html[html.index('<p class="death-crumb">'):html.index("</p>")]
    said = " &middot; ".join((card.when, card.class_label, card.speed))
    assert text_of(crumb) == f"{said} derived"
    assert f'<span class="swatch k-{card.death_class}"></span>' in crumb
    heading = html[html.index("<h3>"):html.index("</h3>")]
    assert text_of(heading) == f"{card.player} {card.class_name} died to {card.killing_blow}"
    assert f"<small>{card.class_name}</small>" in heading
    assert str(escape(card.sentence)) in html


def test_a_card_with_no_speed_and_no_sentence_draws_neither() -> None:
    card = the_card().model_copy(
        update={"speed": "", "sentence": "", "sentence_badge": None, "class_badge": None}
    )
    html = card_on(mplus_html(card))

    crumb = html[html.index('<p class="death-crumb">'):html.index("</p>")]
    assert text_of(crumb) == f"{card.when} &middot; {card.class_label}"
    assert '<p class="detail">' not in html[:html.index("<h4>")]


@pytest.mark.parametrize("page", sorted(PAGES))
def test_the_card_carries_its_own_id(page: str) -> None:
    html = PAGES[page]()

    assert html.count(f'<div class="card death-card" id="{the_card().slug}">') == 1


# The curve.


def test_the_zone_and_the_bars_are_drawn_where_the_builder_put_them() -> None:
    curve, html = the_curve(), card_on(golden_raid_html())

    assert curve.zone is not None
    assert (f'<rect class="hp-zone" x="{curve.zone.x}" y="{curve.plot_y0}" '
            f'width="{curve.zone.width}" height="{curve.plot_height}"></rect>') in html
    (bar,) = curve.covers
    assert (f'<rect class="hp-bar-under" x="{bar.x}" y="{curve.cover_y}" width="{bar.width}" '
            f'height="{curve.cover_height}"><title>{bar.hover}</title></rect>') in html


def test_a_curve_with_no_zone_no_bar_and_no_point_draws_and_names_none() -> None:
    bare = the_curve().model_copy(update={
        "zone": None, "covers": (), "cover_legend": "", "marks": (), "mark_legend": "",
        "moments": (), "moment_legend": "",
    })
    html = card_on(mplus_html(the_card().model_copy(update={"health_curve": bare})))

    for part in ("hp-zone", "hp-bar-under", "hp-at", "hp-icon", "hp-keys"):
        assert part not in html, part


def test_the_keys_name_what_the_curve_draws() -> None:
    curve, html = the_curve(), card_on(golden_raid_html())

    keys = text_of(html[html.index('<p class="hp-keys">'):].split("</p>")[0])
    assert curve.zone is not None
    # No icon resolves on this page, so none is drawn and the keys do not speak of one.
    assert keys == " ".join((curve.zone.legend, curve.cover_legend, curve.moment_legend))


def test_a_marked_hit_draws_its_icon_from_the_page_s_own_symbol() -> None:
    curve = the_curve()
    mark = curve.marks[0]
    html = render_raid(
        a_golden_raid_report(), CdnIcons({mark.ability_id: "spell_holy_divineshield.jpg"})
    )

    size = f'width="{curve.mark_size}" height="{curve.mark_size}"'
    drawn = (f'<use class="hp-icon" href="#icon-{mark.ability_id}" '
             f'x="{mark.x}" y="{mark.y}" {size}></use>')
    assert drawn in card_on(html)
    assert html.count(f'<symbol id="icon-{mark.ability_id}"') == 1
    assert curve.mark_legend in card_on(html)


def points_on(html: str) -> list[tuple[str, str, str]]:
    return re.findall(
        r'<a class="hp-at" href="#([^"]+)" data-tip="([^"]+)"\s+aria-label="([^"]+)">', html
    )


@pytest.mark.parametrize("page", sorted(PAGES))
def test_a_point_names_the_panels_of_its_rows_and_links_to_the_first(page: str) -> None:
    html = PAGES[page]()
    moments = the_curve().moments

    points = points_on(html)
    assert len(points) == len(moments) > 1
    for (href, _tips, label), moment in zip(points, moments, strict=True):
        assert (href, label) == (moment.rows[0].marker_id, moment.label)
        assert f'<tr class="{moment.rows[0].kind}" id="{href}" tabindex="0">' in html
    for (_href, tips, _label), moment in zip(points, moments, strict=True):
        assert [name for row in moment.rows for name in [tip_of(html, row.marker_id)]] == (
            tips.split(" ")
        )
        assert len(panels_named_by(html, tips)) == len(moment.rows)


def tip_of(html: str, row_id: str) -> str:
    row = html[html.index(f'id="{row_id}" tabindex="0"'):]
    found = re.search(r'data-tip="([^"]+)"', row[:row.index("</tr>")])
    assert found is not None
    return found.group(1)


def test_a_point_that_several_rows_share_names_each_panel_once_in_their_order() -> None:
    curve = the_curve()
    first, second = curve.moments[0], curve.moments[1]
    shared = first.model_copy(update={"rows": (*first.rows, *second.rows, *first.rows)})
    html = mplus_html(the_card().model_copy(update={
        "health_curve": curve.model_copy(update={"moments": (shared,)})
    }))

    ((href, tips, _label),) = points_on(html)
    assert href == first.rows[0].marker_id
    assert tips.split(" ") == [tip_of(html, row.marker_id) for row in (*first.rows, *second.rows)]


def test_a_point_whose_rows_have_no_panel_names_none_and_still_links() -> None:
    curve = the_curve()
    mute = curve.moments[0].model_copy(update={
        "rows": tuple(row.model_copy(update={"tooltip": None}) for row in curve.moments[0].rows)
    })
    html = card_on(mplus_html(the_card().model_copy(update={
        "health_curve": curve.model_copy(update={"moments": (mute,)})
    })))

    opening = html[html.index('<a class="hp-at"'):].split(">")[0]
    assert f'href="#{mute.rows[0].marker_id}"' in opening
    assert "data-tip" not in opening


def test_a_point_s_strip_covers_the_plot_and_is_drawn_over_everything_else() -> None:
    curve, html = the_curve(), card_on(golden_raid_html())

    drawing = html[html.index('<svg class="hp-curve"'):html.index("</svg>")]
    first = curve.moments[0]
    assert (f'<rect x="{first.x}" y="{curve.plot_y0}" width="{curve.moment_width}" '
            f'height="{curve.plot_height}"></rect>') in drawing
    after = drawing[drawing.index('<a class="hp-at"'):]
    assert set(re.findall(r'class="([^"]+)"', after)) == {"hp-at"}


LINKED: dict[str, Callable[[], str]] = {
    "run": lambda: mplus_html(the_card()),
    "raid": golden_raid_html,
    "raid, with icons": lambda: render_raid(
        a_golden_raid_report(),
        CdnIcons({mark.ability_id: "spell_holy_divineshield.jpg" for mark in the_curve().marks}),
    ),
    "night, every pull deep": lambda: golden_night_html(deep_every_pull=True),
}


@pytest.mark.parametrize("page", sorted(LINKED))
def test_every_link_inside_the_page_names_an_id_of_the_page_and_no_id_is_twice(page: str) -> None:
    html = LINKED[page]()

    ids = re.findall(r'\sid="([^"]+)"', html)
    assert len(ids) == len(set(ids))
    links = re.findall(r'\shref="#([^"]+)"', html)
    assert links
    assert set(links) <= set(ids)


# What hit, and the events.


@pytest.mark.parametrize("page", sorted(PAGES))
def test_what_hit_is_a_table_with_a_bar_on_the_life_each_ability_took(page: str) -> None:
    table, html = the_card().what_hit, card_on(PAGES[page]())
    assert table is not None

    drawn = html[html.index("<h4>What hit"):html.index("<h4>Events</h4>")]
    assert re.findall(r"<th(?: [^>]*)?>(.*?)</th>", drawn) == [
        "Ability", "Hits", "Largest", table.taken_heading, "Of which at the end",
    ]
    assert re.findall(r'<span class="taken-bar"><span style="width: ([\d.]+)%">', drawn) == [
        str(row.width) for row in table.rows
    ]
    for row in table.rows:
        cells = (row.ability, str(row.hits), row.largest, row.taken, row.last)
        assert " ".join(cell for cell in cells if cell) in text_of(drawn)
    assert table.badge is not None
    assert f'<a class="badge {table.badge.tint}"' in drawn


def test_the_column_of_the_end_goes_where_the_end_is_not_known() -> None:
    table = the_card().what_hit
    assert table is not None
    unknown = table.model_copy(update={"has_last": False, "small_note": "2 more took little."})
    html = card_on(mplus_html(the_card().model_copy(update={"what_hit": unknown})))

    drawn = html[html.index("<h4>What hit"):html.index("<h4>Events</h4>")]
    assert "Of which at the end" not in drawn
    assert drawn.count("<td") == 4 * len(table.rows)
    assert '<p class="nests">2 more took little.</p>' in drawn


@pytest.mark.parametrize("page", sorted(PAGES))
def test_the_two_computed_columns_of_the_events_carry_their_badge(page: str) -> None:
    html = card_on(PAGES[page]())
    heads = re.findall(r"<th>(.*?)</th>", html[html.index('<table class="timeline">'):])

    assert [text_of(head) for head in heads] == [
        "Before", "Event", "Life derived", "Detail", "Health after derived",
    ]
    bare = the_card().model_copy(update={"share_badge": None})
    assert "<th>Life</th>" in card_on(mplus_html(bare))


def test_a_card_with_nothing_to_say_of_what_hit_draws_no_table_of_it() -> None:
    html = card_on(mplus_html(the_card().model_copy(update={"what_hit": None})))

    assert "What hit" not in html
    assert "<h4>Events</h4>" in html


def test_an_ability_only_the_table_of_hits_names_still_draws_its_icon() -> None:
    table = the_card().what_hit
    assert table is not None
    only = 987_654
    row = table.rows[0].model_copy(update={"ability_id": only})
    report = a_golden_raid_report()
    card = the_card().model_copy(update={"what_hit": table.model_copy(update={"rows": (row,)})})
    html = render_raid(
        report.model_copy(update={"deaths": (card,)}),
        CdnIcons({only: "spell_holy_divineshield.jpg"}),
    )

    assert f'<span class="icon i-{only}" aria-hidden="true"></span>' in card_on(html)


# The chips.


@pytest.mark.parametrize("page", sorted(PAGES))
def test_every_state_of_every_group_is_a_line_of_chips(page: str) -> None:
    card, html = the_card(), card_on(PAGES[page]())

    lines = re.findall(r'<div class="death-state (\w+)">(.*?)</div>', html, re.S)
    wanted = [line for group in card.availability for line in group.lines]
    assert [state for state, _ in lines] == [line.state for line in wanted]
    for (_state, markup), line in zip(lines, wanted, strict=True):
        assert f'<span class="state-word">{line.label}</span>' in markup
        chips = [text_of(chip) for chip in markup.split('<span class="ch">')[1:]]
        assert chips == [
            " ".join(part for part in (row.ability, row.owner, row.detail) if part)
            for row in line.rows
        ]


def test_a_group_with_no_chip_says_why_under_its_heading() -> None:
    card = the_card()
    empty = card.availability[2]
    assert not empty.lines and empty.note

    html = card_on(mplus_html(card))
    assert str(escape(empty.note)) in html[html.index("<h4>What the others could give"):]


# Which pages carry the rules and the script of a full card.


def sheet() -> str:
    return _environment().get_template("deaths.css.j2").render()


def script() -> str:
    return _environment().get_template("deaths.js.j2").render()


@pytest.mark.parametrize("page", sorted(LINKED))
def test_a_page_with_a_full_card_carries_its_rules_and_its_script_once(page: str) -> None:
    html = LINKED[page]()

    style = html[html.index("<style>"):html.index("</style>")]
    (code,) = re.findall(r"<script>(.*?)</script>", html, re.S)
    assert style.count(sheet()) == 1
    assert code.count(script()) == 1


def test_a_night_with_one_deep_pull_carries_them_and_one_without_does_not() -> None:
    assert a_night_report(deep_every_pull=True).draws_full_cards
    for html in (golden_night_html(), a_night_page_with_no_cards()):
        assert "death-card" not in html
        assert script() not in html
    assert "death-card" in render_night(a_night_report(deep_every_pull=True))


def test_the_list_opens_before_the_page_scrolls_to_the_row_in_it() -> None:
    html = golden_raid_html()

    assert html.index(script()) < html.index("target.scrollIntoView()")


def test_only_the_pages_that_draw_a_full_card_include_its_two_files() -> None:
    for name in ("deaths.css.j2", "deaths.js.j2"):
        including = sorted(
            template.name
            for template in TEMPLATES.rglob("*.j2")
            if f'"{name}"' in template.read_text(encoding="utf-8")
        )
        assert including == ["night.html.j2", "raid.html.j2", "report.html.j2"], name


def test_every_class_of_death_has_its_colour() -> None:
    assert set(re.findall(r"\.k-(\w+) \{ --kind: var\(--\w+\); \}", sheet())) == {
        str(one) for one in DeathClass
    }

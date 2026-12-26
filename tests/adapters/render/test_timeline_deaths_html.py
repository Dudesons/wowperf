# ABOUTME: The deaths on a key's aligned timeline, as the Summary tab draws them.
# ABOUTME: Each is a link to its card on the Deaths tab, in the colour of its class of death.

import re

from tests.adapters.render.test_html_invariants import (
    rich_findings,
    rich_loaded,
    rich_speed_sample,
)
from tests.adapters.render.test_raid_html_invariants import _panel
from tests.domain.report.test_build_frame import FETCHED, NO_CONSUMABLES, NO_DEFENSIVES
from tests.domain.report.test_build_observations import SUBJECT
from wowperf.adapters.render.html import _environment, render
from wowperf.domain.comparison.sample import SpeedSample
from wowperf.domain.events import Death
from wowperf.domain.report.build import build_report
from wowperf.domain.report.model import Report
from wowperf.domain.report.timeline import DEATHS_LEGEND


def a_report_with_deaths(speed: SpeedSample | None) -> Report:
    """Two deaths of one instant and one later, through the builder a run goes through."""
    deaths = tuple(
        Death(player_name=name, actor_id=actor, timestamp_ms=at_ms, killing_blow="Roar")
        for name, actor, at_ms in (
            ("Emberkin", 1, 30_000), ("Stonewake", 2, 30_000), ("Emberkin", 1, 150_000),
        )
    )
    return build_report(
        rich_loaded().model_copy(update={"deaths": deaths}), rich_findings(), speed, None,
        SUBJECT, None, FETCHED, NO_DEFENSIVES, NO_CONSUMABLES,
    )


def test_each_death_is_drawn_where_the_builder_put_it() -> None:
    report = a_report_with_deaths(rich_speed_sample())
    summary = _panel(render(report), "tab-summary")

    timeline = report.timeline
    assert len(timeline.deaths) == 3
    for mark in timeline.deaths:
        assert (
            f'<a class="death-mark {mark.css_class}" href="#{mark.href}">'
            f"<title>{mark.hover}</title>"
            f'<circle cx="{mark.x}" cy="{mark.y}" r="{timeline.death_radius}"></circle></a>'
        ) in summary
    assert summary.count('class="death-mark ') == 3
    assert DEATHS_LEGEND in summary


def test_a_mark_links_to_the_card_of_its_death_on_the_deaths_tab() -> None:
    html = render(a_report_with_deaths(rich_speed_sample()))

    links = re.findall(r'class="death-mark [^"]*" href="#([^"]+)"', html)
    cards = re.findall(r'<div class="card death-card" id="([^"]+)">', _panel(html, "tab-deaths"))
    assert links == cards == ["death-0", "death-1", "death-2"]


def test_the_marks_are_drawn_over_the_blocks_and_on_our_track_alone() -> None:
    summary = _panel(render(a_report_with_deaths(rich_speed_sample())), "tab-summary")

    drawing = summary[summary.index("<title>Both runs on one"):]
    drawing = drawing[:drawing.index("</svg>")]
    assert "<rect" not in drawing[drawing.index('class="death-mark '):]


def test_our_caption_is_drawn_where_the_builder_put_it() -> None:
    report = a_report_with_deaths(rich_speed_sample())
    ours = report.timeline.ours
    assert ours is not None and ours.caption_y != ours.baseline_y

    assert f'<text class="track-label" x="46.0" y="{ours.caption_y}"' in render(report)


def test_a_withheld_timeline_draws_no_mark_and_the_cards_stay() -> None:
    html = render(a_report_with_deaths(None))

    assert 'class="death-mark ' not in html
    assert html.count('<div class="card death-card"') == 3


def test_a_mark_takes_the_colour_its_class_names() -> None:
    sheet = _environment().get_template("deaths.css.j2").render()

    assert ".death-mark circle { fill: var(--kind); }" in sheet

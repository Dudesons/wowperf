# ABOUTME: A tooltip on the core's pages: a host names a panel, the foot of the page writes it once.
# ABOUTME: Held on the registry by itself, and on every page of the core that draws a tooltip.

import re
from collections.abc import Callable

import pytest

from tests.adapters.render.test_character_html_invariants import a_page as a_character_page
from tests.adapters.render.test_html_invariants import minimal_html, rich_html
from tests.adapters.render.test_night_html_invariants import golden_night_html
from tests.adapters.render.test_progression_html_invariants import a_progression_page
from tests.adapters.render.test_raid_html_invariants import golden_raid_html
from wowperf.adapters.render import html as renderer
from wowperf.adapters.render.html import Panels, _environment
from wowperf.domain.report.model import Tooltip, TooltipLine

PRESSES = Tooltip(lines=(TooltipLine(label="Presses", value="2"),))
COVER = Tooltip(lines=(TooltipLine(label="Cover", value="8.0 s"),), note="clipped to the axis")


def test_two_hosts_that_state_the_same_thing_share_one_panel() -> None:
    panels = Panels()

    first = panels.id_of(PRESSES)
    second = panels.id_of(Tooltip(lines=(TooltipLine(label="Presses", value="2"),)))

    assert first == second == "tip-1"
    assert list(panels) == [("tip-1", PRESSES, "", None)]


def test_panels_are_numbered_in_the_order_the_page_first_names_them() -> None:
    panels = Panels()

    named = [panels.id_of(COVER), panels.id_of(PRESSES), panels.id_of(COVER)]

    assert named == ["tip-1", "tip-2", "tip-1"]
    assert [panel[:2] for panel in panels] == [("tip-1", COVER), ("tip-2", PRESSES)]


def test_the_same_figures_under_another_heading_are_another_panel() -> None:
    """Two rows of a timeline can hold the same counts, and each panel names its own row."""
    panels = Panels()

    named = [
        panels.id_of(PRESSES, "Ice Block", 45438),
        panels.id_of(PRESSES, "Icebound Fortitude", 48792),
        panels.id_of(PRESSES),
        panels.id_of(PRESSES, "Ice Block", 45438),
    ]

    assert named == ["tip-1", "tip-2", "tip-3", "tip-1"]
    assert list(panels) == [
        ("tip-1", PRESSES, "Ice Block", 45438),
        ("tip-2", PRESSES, "Icebound Fortitude", 48792),
        ("tip-3", PRESSES, "", None),
    ]


def test_a_page_that_names_no_panel_holds_none() -> None:
    assert list(Panels()) == []


def hosts_of(html: str) -> list[str]:
    return re.findall(r'\sdata-tip="([^"]*)"', html.split("</style>")[1])


def names_of(html: str) -> set[str]:
    """Every panel a host names: a host names one, or several separated by a space."""
    return {name for host in hosts_of(html) for name in host.split(" ")}


def panels_of(html: str) -> list[str]:
    return re.findall(r'<div class="tipc" id="([^"]*)" role="tooltip" hidden>', html)


PANELLED: dict[str, Callable[[], str]] = {
    "run": minimal_html,
    "raid": golden_raid_html,
    "night": golden_night_html,
    "night, every pull deep": lambda: golden_night_html(deep_every_pull=True),
}


@pytest.mark.parametrize("page", sorted(PANELLED))
def test_every_host_names_a_panel_and_every_panel_is_named(page: str) -> None:
    html = PANELLED[page]()

    names, panels = names_of(html), panels_of(html)

    assert names, "a page with no tooltip would pass every line below"
    assert len(panels) == len(set(panels))
    assert names == set(panels)
    assert html.count('class="tipc"') == len(panels)
    assert panels == [f"tip-{number}" for number in range(1, len(panels) + 1)]


@pytest.mark.parametrize("page", sorted(PANELLED))
def test_the_panels_sit_between_the_page_s_content_and_its_script(page: str) -> None:
    """A panel inside a tab would be hidden with it, and one inside a drawing or a
    table would not be where the base's rule for it expects a block."""
    html = PANELLED[page]()

    foot = html[html.index("</main>"):html.index("<script>")]

    assert foot.count('class="tipc"') == html.count('class="tipc"')
    assert re.sub(r'<div class="tipc" id="tip-\d+" role="tooltip" hidden>.*?</div>\n', "",
                  foot, flags=re.S) == '</main>\n<div class="tips">\n</div>\n'


def test_a_host_that_names_two_panels_has_both_on_the_page_in_the_one_box() -> None:
    page = _environment().from_string(
        '<style></style><i data-tip="{{ panels.id_of(first) }} {{ panels.id_of(second) }}"></i>\n'
        '{% include "_tips.html.j2" %}'
    ).render(panels=Panels(), first=PRESSES, second=COVER)

    assert hosts_of(page) == ["tip-1 tip-2"]
    assert panels_of(page) == ["tip-1", "tip-2"]
    box = page[page.index('<div class="tips">'):]
    assert box.count('class="tipc"') == page.count('class="tipc"') == 2


def test_a_night_s_pulls_share_the_panel_of_what_they_state_alike() -> None:
    html = golden_night_html()

    hosts = hosts_of(html)

    assert len(hosts) > len(set(hosts))


@pytest.mark.parametrize("page", [rich_html, a_progression_page, a_character_page])
def test_a_page_that_draws_no_tooltip_writes_no_panel_and_no_box(page: Callable[[], str]) -> None:
    html = page()

    assert hosts_of(html) == []
    assert 'class="tipc"' not in html
    assert 'class="tips"' not in html
    assert html.split("</main>")[1].startswith("\n<script>")


ALL_PAGES = [minimal_html, golden_raid_html, golden_night_html, a_progression_page,
             a_character_page]


class NamedBeforeThePage(Panels):
    """A registry in which a host has named one panel before the page writes a line."""

    def __init__(self) -> None:
        super().__init__()
        self.id_of(PRESSES, "Named before the page")


@pytest.mark.parametrize("page", ALL_PAGES)
def test_every_page_of_the_core_writes_at_its_foot_what_was_named(
    page: Callable[[], str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two of the five draw no tooltip today. The day one does, its panel has a place."""
    monkeypatch.setattr(renderer, "Panels", NamedBeforeThePage)

    html = page()

    foot = html[html.index("</main>"):html.index("<script>")]
    assert foot.count('<div class="tipc" id="tip-1" role="tooltip" hidden>') == 1
    assert "Named before the page" in foot
    assert foot.count('<div class="tips">') == html.count('class="tips"') == 1


@pytest.mark.parametrize("page", ALL_PAGES)
def test_the_page_s_one_script_holds_the_base_s_tooltip_script(page: Callable[[], str]) -> None:
    html = page()
    engine = _environment().get_template("base/tips.js").render()

    scripts = re.findall(r"<script\b[^>]*>(.*?)</script>", html, flags=re.S)

    assert len(scripts) == 1
    assert scripts[0].count(engine) == 1
    assert 'closest("[data-tip]")' in engine


@pytest.mark.parametrize("page", ALL_PAGES)
def test_no_page_writes_the_panel_inside_its_host_any_more(page: Callable[[], str]) -> None:
    html = page()

    assert 'class="tip"' not in html
    assert 'role="note"' not in html
    assert not re.search(r"\.tip(?![\w-])[^{}]*\{", html[: html.index("</style>")])

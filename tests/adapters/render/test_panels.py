# ABOUTME: A tooltip on the core's pages: a host names a panel, the foot of the page writes it once.
# ABOUTME: Held on the registry by itself, and on every page of the core that draws a tooltip.

from wowperf.adapters.render.html import Panels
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

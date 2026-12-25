# ABOUTME: The core's stylesheet on the common base: what it leaves to the base and what it keeps.
# ABOUTME: Read from the sheet as a page gets it, so a rule moved or a colour typed in is seen.

import re

import pytest

from wowperf.adapters.render.html import _environment


def the_sheet() -> str:
    return _environment().get_template("report.css.j2").render(icons_by_id={1: "icon"})


def the_base() -> str:
    return _environment().get_template("base/base.css").render()


def own_rules() -> dict[str, str]:
    """The core's own rules outside any `@media`, selector to declarations, comments left out.
    A selector written twice keeps both bodies, so a test reads everything said about it."""
    own = re.sub(r"/\*.*?\*/", "", the_sheet()[len(the_base()):], flags=re.S)
    own = re.sub(r"@media[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", own)
    rules: dict[str, str] = {}
    for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", own):
        for selector in selectors.split(","):
            name = " ".join(selector.split())
            rules[name] = (rules.get(name, "") + " " + " ".join(body.split())).strip()
    return rules


def test_the_core_s_sheet_opens_on_the_base_whole() -> None:
    assert the_sheet().startswith(the_base())
    assert the_base().startswith(":root{color-scheme:light dark;")


def test_the_core_declares_no_colour_of_the_palette() -> None:
    palette = set(re.findall(r"(--[a-z0-9-]+):", the_base()))
    assert {"--bg", "--ink", "--line", "--n1", "--kr"} <= palette

    declared = set(re.findall(r"(--[a-z0-9-]+):", own_rules()[":root"]))

    assert declared & palette == set()


ROLES = {
    "--page": "var(--bg)",
    "--card": "var(--bg)",
    "--ink-dim": "var(--ink2)",
    "--ink-faint": "var(--ink2)",
    "--ours": "var(--n1)",
    "--theirs": "var(--kr)",
    "--extra": "var(--k4)",
    "--hit": "var(--bad)",
    "--done": "var(--k7)",
    "--badge-measured": "var(--good)",
    "--badge-derived": "var(--k1)",
    "--badge-inferred": "var(--k4)",
}


@pytest.mark.parametrize("role", sorted(ROLES))
def test_a_role_is_a_colour_of_the_palette(role: str) -> None:
    """Ours is the hue the lab gives our latest night and theirs the one it gives the kills,
    so that a colour means one thing on every page of the repository."""
    declared = dict(re.findall(r"(--[a-z0-9-]+):\s*([^;]+);", own_rules()[":root"]))

    assert declared[role] == ROLES[role]


def test_a_colour_typed_in_is_a_class_s_or_the_cooldown_s_grey() -> None:
    """A colour typed into a rule does not follow the theme. The game's class colours do not
    have to, and the cooldown's grey is given for both themes."""
    rules = own_rules()
    roles = re.sub(r"--class-[a-z]+:\s*#[0-9a-f]{6};", "", rules.pop(":root"))
    assert re.findall(r"#[0-9a-fA-F]{3,8}\b", roles) == ["#9aa1ac", "#5b6370"]
    assert "--cooldown: light-dark(#9aa1ac, #5b6370);" in roles

    typed = {
        selector: found
        for selector, body in rules.items()
        if (found := re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)", body))
    }

    assert typed == {}


@pytest.mark.parametrize(
    "selector", ["*", "a", "h1", "h3", "p", ".card", "table", "th", "td", "thead", ".q", ".tipc"]
)
def test_what_the_base_draws_the_core_does_not_draw_again(selector: str) -> None:
    assert selector in {" ".join(one.split()) for one in re.findall(r"([^{},]+)[{,]", the_base())}
    assert selector not in own_rules()


def test_a_badge_keeps_the_base_s_pill_and_its_level_s_colour() -> None:
    rules = own_rules()

    assert rules[".badge"] == "margin-left: 0; text-decoration: none;"
    assert not [selector for selector in rules if selector.startswith(".badge-")]


def test_a_death_s_events_are_the_one_table_no_row_of_which_is_shaded() -> None:
    unshaded = [
        selector for selector, body in own_rules().items()
        if "nth-child(even)" in selector and "background: none" in body
    ]

    assert unshaded == [".timeline tbody tr:nth-child(even)"]


def test_a_class_s_swatch_is_ringed_so_that_a_white_one_shows_on_a_white_page() -> None:
    assert "box-shadow: 0 0 0 1px var(--rule);" in own_rules()[".swatch"]


def test_the_tab_bar_sticks_and_the_pinned_curve_sits_under_it() -> None:
    rules = own_rules()

    assert "position: sticky; top: 0;" in rules[".js .tabs"]
    assert "background: var(--page);" in rules[".js .tabs"]
    assert "position: static;" in rules[".js .tabs.subtabs"]
    assert "position: sticky; top: 50px;" in rules[".hp-pinned"]


def test_on_a_narrow_screen_the_tab_bar_scrolls_away_and_the_curve_pins_to_the_top() -> None:
    sheet = re.sub(r"/\*.*?\*/", "", the_sheet(), flags=re.S)
    narrow = re.search(r"@media \(max-width: 760px\) \{(.*?)\n\}", sheet, flags=re.S)

    assert narrow is not None
    assert " ".join(narrow.group(1).split()) == (
        ".js .tabs { position: static; } .hp-pinned { top: 0; }"
    )


def test_a_legend_is_laid_out_as_its_element_is_not_as_the_base_s_row_of_swatches() -> None:
    assert ".legend{display:flex" in the_base()
    assert own_rules()[".legend"].endswith("display: revert;")


def test_a_page_scrolls_sideways_to_what_is_wider_than_the_screen() -> None:
    """The base clips the body, and a browser then lets no reader scroll the page sideways.
    The core gives no table a scrolling box of its own, so its last columns would be lost."""
    assert "overflow-x:clip" in the_base()
    assert "overflow-x: visible;" in own_rules()["body"]


def test_a_name_keeps_its_width_beside_a_long_state() -> None:
    """The base lets every element shrink past what it holds. In a row that sets a name
    beside its state, the name would then run under a state long enough to wrap."""
    assert "*{box-sizing:border-box;min-width:0}" in the_base()
    assert "display: flex;" in own_rules()[".avail li"]
    assert own_rules()[".avail li > *"] == "min-width: auto;"


def test_a_host_says_it_has_a_tooltip_by_its_cursor() -> None:
    """The base draws a tooltip's panel and gives its host nothing: without the cursor,
    nothing on the page says which spell has more to say."""
    assert own_rules()["[data-tip]"] == "cursor: help;"

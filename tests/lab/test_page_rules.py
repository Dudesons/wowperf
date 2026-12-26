# ABOUTME: The page rules helper accepts a page that keeps every rule and refuses each breach.
# ABOUTME: One breach per case, each matched on the message of the rule that refuses it.

import pytest

from tests.adapters.render.test_html_invariants import ICON_HOST
from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained

X_RULE = f".i-x{{background-image:url({ICON_HOST}x.jpg)}}"

VALID = (
    '<!DOCTYPE html><html lang="fr"><head><style>.a{color:red}</style></head><body>'
    '<div id="a"><a href="#a">x</a>'
    '<a href="https://www.warcraftlogs.com/reports/abc123#fight=1">y</a></div>'
    '<script>document.getElementById("a").hidden = false;</script></body></html>'
)


def test_a_page_keeping_every_rule_passes() -> None:
    assert_self_contained(VALID)


def test_a_page_that_draws_an_icon_twice_from_one_rule_passes() -> None:
    icons = '<i class="ic i-x"></i><i class="ic i-x"></i>'

    assert_self_contained(
        VALID.replace(".a{color:red}", X_RULE).replace('<div id="a">', f'<div id="a">{icons}')
    )


@pytest.mark.parametrize(
    ("old", "new", "match"),
    [
        ("</body>", "<script>var b = 1;</script></body>", "2 scripts, not one"),
        ("<script>", '<script src="a.js">', "the script carries a src attribute"),
        ('.hidden = false', '.innerHTML = "x"', "forbidden in script: innerHTML"),
        ('.hidden = false', '.textContent = "x"', "forbidden in script: textContent"),
        (
            'document.getElementById("a")',
            'fetch("https://example.com")',
            "forbidden in script: fetch",
        ),
        (
            '.hidden = false',
            '.style.left = this.getBoundingClientRect().left + "px"',
            "forbidden in script: getBoundingClientRect",
        ),
        (
            'getElementById("a")',
            'querySelector("#a")',
            "does not find its elements by getElementById",
        ),
        (".a{color:red}", "@import 'x.css';", "an @import"),
        ("<style>", '<link rel="stylesheet" href="#x"><style>', "a <link> element"),
        (
            '<div id="a">',
            '<div id="a"><img src="https://example.com/x.png">',
            "remote src: https://example.com/x.png",
        ),
        (".a{color:red}", ".a{background:url(https://example.com/x.png)}", "url off the icon host"),
        (
            '<div id="a">',
            '<div id="a"><img src="data:image/png;base64,AAAA">',
            "embedded image bytes",
        ),
        ('href="#a"', 'href="https://example.com/"', "href off the page"),
        ('<div id="a">', '<div id="a"><span id="a"></span>', "duplicate id"),
        (".a{color:red}", X_RULE + X_RULE, "icon address written twice"),
        ('<div id="a">', '<div id="a"><i class="ic i-x"></i>', r"icon with no rule: \['i-x'\]"),
        (".a{color:red}", X_RULE, r"rule of no icon: \['i-x'\]"),
    ],
    ids=[
        "a second script", "a script with a source", "innerHTML", "textContent", "fetch",
        "a measurement", "no getElementById", "an import", "a stylesheet link", "a remote image",
        "a url off the icon host", "embedded image bytes", "a foreign link", "a duplicate id",
        "an icon's address twice", "an icon with no rule", "a rule of no icon",
    ],
)
def test_each_breach_is_refused(old: str, new: str, match: str) -> None:
    assert old in VALID
    with pytest.raises(AssertionError, match=match):
        assert_self_contained(VALID.replace(old, new, 1))


PANELLED = (
    '<p><span data-tip="tip-a tip-b">x</span><span data-tip="tip-a">y</span></p>'
    '<div class="tips">\n'
    '<div class="tipc" id="tip-a" role="tooltip" hidden>a</div>\n'
    '<div class="tipc" id="tip-b" role="tooltip" hidden>b</div>\n'
    "</div>\n<script></script>"
)


def test_a_host_may_name_two_panels_when_both_are_on_the_page() -> None:
    assert_every_tooltip_is_named(PANELLED)


@pytest.mark.parametrize(
    ("old", "new", "match"),
    [
        ('id="tip-b"', 'id="tip-c"', r"named and not written: \['tip-b'\]"),
        ('"tip-a tip-b"', '"tip-a"', r"written and not named: \['tip-b'\]"),
        ('id="tip-b" role="tooltip" hidden', 'id="tip-a" role="tooltip" hidden',
         "named and not written"),
        ('<div class="tips">\n', '<div class="tips">\n'
         '<div class="tipc" id="tip-a" role="tooltip" hidden>a</div>\n', "a panel written twice"),
        ('<div class="tips">\n', '<div class="tips">\n<div class="tipc" id="tip-c">c</div>\n',
         "a panel that does not start hidden"),
        ('<div class="tips">', "<div>", "not one box of panels"),
        ('<div class="tips">\n<div class="tipc" id="tip-a" role="tooltip" hidden>a</div>\n',
         '<div class="tipc" id="tip-a" role="tooltip" hidden>a</div>\n<div class="tips">\n',
         "a panel outside the box"),
    ],
    ids=["a second name with no panel", "a panel no host names", "a panel under another's id",
         "a panel twice", "a panel shown from the start", "no box", "a panel before the box"],
)
def test_each_breach_of_the_tooltips_is_refused(old: str, new: str, match: str) -> None:
    assert old in PANELLED
    with pytest.raises(AssertionError, match=match):
        assert_every_tooltip_is_named(PANELLED.replace(old, new, 1))

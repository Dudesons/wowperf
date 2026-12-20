# ABOUTME: The page rules helper accepts a page that keeps every rule and refuses each breach.
# ABOUTME: One breach per case, each matched on the message of the rule that refuses it.

import pytest

from tests.lab.page_rules import assert_self_contained

VALID = (
    '<!DOCTYPE html><html lang="fr"><head><style>.a{color:red}</style></head><body>'
    '<div id="a"><a href="#a">x</a>'
    '<a href="https://www.warcraftlogs.com/reports/abc123#fight=1">y</a></div>'
    '<script>document.getElementById("a").hidden = false;</script></body></html>'
)


def test_a_page_keeping_every_rule_passes() -> None:
    assert_self_contained(VALID)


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
    ],
    ids=[
        "a second script", "a script with a source", "innerHTML", "textContent", "fetch",
        "a measurement", "no getElementById", "an import", "a stylesheet link", "a remote image",
        "a url off the icon host", "embedded image bytes", "a foreign link", "a duplicate id",
    ],
)
def test_each_breach_is_refused(old: str, new: str, match: str) -> None:
    assert old in VALID
    with pytest.raises(AssertionError, match=match):
        assert_self_contained(VALID.replace(old, new, 1))

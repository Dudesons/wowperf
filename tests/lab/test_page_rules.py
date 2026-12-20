# ABOUTME: The page rules helper accepts a page that keeps every rule and refuses each breach.
# ABOUTME: One breach per case, so that each rule is shown to be enforced on its own.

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
    ("old", "new"),
    [
        ("</body>", "<script>var b = 1;</script></body>"),
        ("<script>", '<script src="https://example.com/a.js">'),
        ('.hidden = false', '.innerHTML = "x"'),
        ('.hidden = false', '.textContent = "x"'),
        ('document.getElementById("a")', 'fetch("https://example.com")'),
        ('.hidden = false', '.style.left = this.getBoundingClientRect().left + "px"'),
        ('getElementById("a")', 'querySelector("#a")'),
        (".a{color:red}", "@import 'x.css';"),
        ("<style>", '<link rel="stylesheet" href="https://fonts.example.com/x.css"><style>'),
        ('<div id="a">', '<div id="a"><img src="https://example.com/x.png">'),
        (".a{color:red}", ".a{background:url(https://example.com/x.png)}"),
        ('<div id="a">', '<div id="a"><img src="data:image/png;base64,AAAA">'),
        ('href="#a"', 'href="https://example.com/"'),
        ('<div id="a">', '<div id="a"><span id="a"></span>'),
    ],
    ids=[
        "a second script", "a script with a source", "innerHTML", "textContent", "fetch",
        "a measurement", "no getElementById", "an import", "a stylesheet link", "a remote image",
        "a url off the icon host", "embedded image bytes", "a foreign link", "a duplicate id",
    ],
)
def test_each_breach_is_refused(old: str, new: str) -> None:
    assert old in VALID
    with pytest.raises(AssertionError):
        assert_self_contained(VALID.replace(old, new, 1))

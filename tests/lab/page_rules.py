# ABOUTME: The rules every lab page keeps with the core's reports, as one assertion helper.
# ABOUTME: One inline script that cannot fetch or write, nothing loaded but icons, unique ids.

import re

from tests.adapters.render.test_html_invariants import FORBIDDEN_IN_SCRIPT, ICON_HOST

REPORT_HOST = "https://www.warcraftlogs.com/reports/"

MEASURING = ("getBoundingClientRect", "offsetLeft", "getComputedStyle")
"""The calls a script would need to compute a position by measuring the page.

The core bans them in its own script's test
(`test_the_script_resolves_a_marker_by_id_suffix_and_computes_no_position`):
every coordinate is computed in Python, and a script that measured the page
would be doing arithmetic outside the tested layer."""


def assert_self_contained(html: str) -> None:
    """Every rule `tests/adapters/render/test_html_invariants.py` holds the core's pages to.

    The script may show, hide and place what is already on the page, without
    measuring it. The only addresses a page may draw are the icon host's, and
    the only links it may carry point into itself, at a Warcraft Logs report,
    or at the icon host.
    """
    scripts = re.findall(r"<script\b([^>]*)>(.*?)</script>", html, flags=re.S | re.I)
    assert len(scripts) == 1, f"{len(scripts)} scripts, not one"
    attributes, body = scripts[0]
    assert "src=" not in attributes.lower(), "the script carries a src attribute"
    for forbidden in (*FORBIDDEN_IN_SCRIPT, *MEASURING):
        assert forbidden not in body, f"forbidden in script: {forbidden}"
    # Finding ids carry dots, which querySelector would read as classes.
    assert "getElementById" in body, "the script does not find its elements by getElementById"
    lowered = html.lower()
    assert "@import" not in lowered, "an @import"
    assert "<link" not in lowered, "a <link> element"
    for src in re.findall(r'src="([^"]*)"', html, flags=re.I):
        assert not src.startswith(("http://", "https://", "//")), f"remote src: {src}"
    for address in re.findall(r"url\(([^)]*)\)", html):
        assert address.startswith(ICON_HOST), f"url off the icon host: {address}"
    assert "data:image" not in html, "embedded image bytes"
    for href in re.findall(r'href="([^"]*)"', html):
        assert href.startswith(("#", REPORT_HOST, ICON_HOST)), f"href off the page: {href}"
    ids = re.findall(r'\sid="([^"]+)"', html)
    assert ids, "a page with no element ids would pass the uniqueness rule vacuously"
    duplicates = sorted({value for value in ids if ids.count(value) > 1})
    assert duplicates == [], f"duplicate id: {duplicates}"

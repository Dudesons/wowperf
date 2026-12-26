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


RELOAD = "location.reload"
"""What the script of a followed night's page may do and no other's: ask the browser for the
same file again. It fetches nothing itself."""


def assert_self_contained(html: str, *, followed: bool = False) -> None:
    """The rules of `tests/adapters/render/test_html_invariants.py` this helper holds a page to.

    Exactly one inline script, with none of `FORBIDDEN_IN_SCRIPT` and none of
    `MEASURING`, that finds its elements by id; no `@import`; no `<link>`; no
    remote `src`; every `url(` on the icon host; every `href` into the page, at
    a Warcraft Logs report, or at the icon host; no `data:image`; unique ids; the
    rules of `assert_every_icon_is_written_once`.
    The page of a `followed` night reads itself again, in one place, and no other does.

    The core's `test_the_page_hides_nothing_before_the_script_runs` is not held
    here: it reads the core's own pages. A tooltip's panel starts `hidden` on a
    lab page as on the core's.
    """
    scripts = re.findall(r"<script\b([^>]*)>(.*?)</script>", html, flags=re.S | re.I)
    assert len(scripts) == 1, f"{len(scripts)} scripts, not one"
    attributes, body = scripts[0]
    assert "src=" not in attributes.lower(), "the script carries a src attribute"
    for forbidden in (*FORBIDDEN_IN_SCRIPT, *MEASURING):
        assert forbidden not in body, f"forbidden in script: {forbidden}"
    assert body.count(RELOAD) == (1 if followed else 0), "the script reads the page again"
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
    assert_every_icon_is_written_once(html)


def assert_every_icon_is_written_once(html: str) -> None:
    """A page draws one icon hundreds of times and holds its address once.

    An icon is drawn by a class, `i-` and its name, and one rule of the page's style gives
    that class its address. Every such class has its rule, and every rule has an icon.
    """
    addresses = re.findall(re.escape(ICON_HOST) + r"[^)\"'\s]+", html)
    twice = sorted({address for address in addresses if addresses.count(address) > 1})
    assert twice == [], f"icon address written twice: {twice}"
    drawn = {
        name
        for classes in re.findall(r'\sclass="([^"]*)"', html)
        for name in classes.split()
        if name.startswith("i-")
    }
    ruled = set(re.findall(r"\.(i-[\w-]+)\{background-image:url\(", html))
    assert drawn <= ruled, f"icon with no rule: {sorted(drawn - ruled)}"
    assert ruled <= drawn, f"rule of no icon: {sorted(ruled - drawn)}"


def assert_every_tooltip_is_named(html: str) -> None:
    """Every name a host gives is a panel's id, and every panel is named by a host.

    A host names one panel or several, separated by a space. Every panel starts hidden,
    in the one box the script places, which the page writes just before its script.
    """
    names = {name for host in re.findall(r'data-tip="([^"]*)"', html) for name in host.split(" ")}
    panels = re.findall(r'<div class="tipc" id="([^"]+)" role="tooltip" hidden>', html)
    assert names, "a page with no tooltip would pass the rules below vacuously"
    assert names <= set(panels), f"named and not written: {sorted(names - set(panels))}"
    assert set(panels) <= names, f"written and not named: {sorted(set(panels) - names)}"
    assert len(panels) == len(set(panels)), "a panel written twice"
    assert html.count('class="tipc"') == len(panels), "a panel that does not start hidden"
    assert html.count('<div class="tips">') == 1, "not one box of panels"
    box = html[html.index('<div class="tips">'):html.index("<script>")]
    assert box.count('class="tipc"') == len(panels), "a panel outside the box"

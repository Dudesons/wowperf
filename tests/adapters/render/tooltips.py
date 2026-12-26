# ABOUTME: Finds the panel a tooltip's host names, for the tests that read a tooltip's words.
# ABOUTME: A panel sits at the foot of the page, so a test scoped to one row follows the id.

import re


def panels_named_by(html: str, names: str) -> list[str]:
    """Each panel of a host's `data-tip`, in its order, as the foot of `html` writes it."""
    panels = []
    for name in names.split(" "):
        opening = f'<div class="tipc" id="{name}" role="tooltip" hidden>'
        assert html.count(opening) == 1, opening
        start = html.index(opening)
        panels.append(html[start:html.index("</div>", start)])
    return panels


def panel_of(html: str, host: str) -> str:
    """The panel that the one host inside `host` names, as the foot of `html` writes it."""
    hosts = re.findall(r'data-tip="([^"]+)"', host)
    assert len(hosts) == 1, hosts
    (panel,) = panels_named_by(html, hosts[0])
    return panel

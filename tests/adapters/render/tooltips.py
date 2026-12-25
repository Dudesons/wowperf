# ABOUTME: Finds the panel a tooltip's host names, for the tests that read a tooltip's words.
# ABOUTME: A panel sits at the foot of the page, so a test scoped to one row follows the id.

import re


def panel_of(html: str, host: str) -> str:
    """The panel that the one host inside `host` names, as the foot of `html` writes it."""
    names = re.findall(r'data-tip="([^"]+)"', host)
    assert len(names) == 1, names
    opening = f'<div class="tipc" id="{names[0]}" role="tooltip" hidden>'
    assert html.count(opening) == 1, opening
    start = html.index(opening)
    return html[start:html.index("</div>", start)]

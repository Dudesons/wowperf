# ABOUTME: Finds where a finding stands on a page: as its own card, or as its comparison row.
# ABOUTME: Shared by the offline invariants and the end-to-end test, so both count one way.

import html as markup
import re

from wowperf.domain.findings import Finding


def places_of(html: str, finding: Finding) -> tuple[int, int]:
    """How often a finding is on the page as a card, and as a comparison row's anchor.

    A card counts only where its heading states the finding's title. The heading is read
    as a reader reads it, without its markup: a title that names an ability holds that
    ability's icon and name as elements. Both places are found by the finding's own id,
    since a real run can give two findings one title.
    """
    anchor = f'id="finding-{re.escape(finding.id)}">'
    cards = re.findall(rf'<div class="card" {anchor}.*?<h3>(.*?)</h3>', html, re.DOTALL)
    as_card = sum(
        markup.unescape(re.sub(r"<[^>]+>", "", heading)) == finding.title for heading in cards
    )
    return as_card, len(re.findall(rf'<tr class="v-[^"]*" {anchor}', html))

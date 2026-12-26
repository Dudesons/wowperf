# ABOUTME: The Doomscale eggs' section of the boss page, as drawn: one column per night of ours.
# ABOUTME: Beside the kills or without them, and what the kills' own section says of it.

import re
from html import unescape

from tests.lab.mechanics.doomscale.nights import (
    CORNERS_UNKNOWN,
    LOST_EARLIER,
    LOST_WITH_AN_EGG,
    every_pull_read,
)
from tests.lab.mechanics.doomscale.pulls import KILLS, rows_of
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_boss_page import level_rows
from tests.lab.test_night_page import ENGLISH, visible_text
from wowperf.lab.boss_model import BossPage, build_boss_page
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull
from wowperf.lab.pages.render import render_boss_page

ONE, OTHER = "a16", "b17"
"""The two nights of the boss page's own fixture."""


def filed(pull: DoomscalePull, code: str) -> DoomscalePull:
    return pull.model_copy(update={"report_code": code})


OURS = (
    filed(LOST_EARLIER, ONE), filed(LOST_WITH_AN_EGG, OTHER), filed(CORNERS_UNKNOWN, OTHER)
)


def built(*pulls: DoomscalePull) -> BossPage:
    return build_boss_page(
        level_rows().model_copy(update={"mechanics": every_pull_read(rows_of(*pulls))})
    )


def page(*pulls: DoomscalePull) -> str:
    return render_boss_page(built(*pulls))


def said(html: str) -> str:
    return " ".join(unescape(visible_text(html)).split())


def section(html: str) -> str:
    found = re.search(r'<section class="band alt" id="doomscale">(.*?)</section>', html, re.S)
    assert found is not None
    return found.group(1)


def lines(html: str) -> dict[str, list[str]]:
    """Each row of the section's table, by its label: the text of its cells."""
    return {
        said(label): [said(cell) for cell in re.findall(r"<td[^>]*>(.*?)</td>", cells, re.S)]
        for label, cells in re.findall(
            r'<tr><th scope="row">(.*?)</th>(.*?)</tr>', section(html), re.S
        )
    }


def test_the_section_keeps_the_page_s_rules_and_speaks_french() -> None:
    html = page(*OURS, *KILLS)

    assert_self_contained(html)
    assert ENGLISH.findall(visible_text(section(html))) == []
    assert "<h2>Les œufs Doomscale</h2>" in section(html)
    assert set(re.findall(r'data-tip="(tip-dm-[^"]+)"', html)) == set()


def test_each_night_says_how_many_of_its_eggs_were_taken_and_delivered() -> None:
    """The first night's pull was lost before the hatch, so none of its eggs is counted."""
    assert lines(page(*OURS, *KILLS)) == {
        "Pulls encore en jeu à l'éclosion, sur ceux qui ont vu les œufs dérivé": [
            "0 sur 1", "2 sur 2", "3 sur 3"
        ],
        "Œufs ramassés dérivé": ["—", "3 sur 8", "12 sur 12"],
        "Œufs livrés avant la perte dérivé": ["—", "1 sur 8", "12 sur 12"],
    }


def test_each_column_is_headed_and_labelled_by_its_own_night() -> None:
    whole = built(*OURS, *KILLS)
    drawn = section(render_boss_page(whole))
    expected = [*(night.label for night in whole.nights), "Kills proches"]

    headers = re.findall(r'<th class="num">.*?<i class="sw"></i>(.*?)</span></th>', drawn)
    rows = re.findall(r'<tr><th scope="row">.*?</tr>', drawn, re.S)

    assert headers == expected
    assert len(rows) == 3
    for row in rows:
        assert re.findall(r'<td class="num" data-l="([^"]*)"', row) == expected


def test_a_night_with_no_pull_that_saw_the_eggs_counts_none() -> None:
    cells = lines(page(OURS[1], *KILLS))

    assert [values[0] for values in cells.values()] == ["—", "—", "—"]


def test_without_a_kill_beside_there_is_no_column_for_them_and_the_section_says_why() -> None:
    html = page(*OURS)

    assert all(len(cells) == 2 for cells in lines(html).values())
    assert "Aucun kill de référence à côté : il en faut au moins 3" in said(section(html))
    assert "Aucun kill de référence" not in said(section(page(*OURS, *KILLS)))


def test_without_a_kill_beside_the_kills_section_announces_no_comparison() -> None:
    level = page(*OURS).split('id="niveau"')[1].split("</section>")[0]

    assert '<a href="#doomscale">' not in level
    assert "comparés aux kills" not in said(level)


def test_the_kills_section_sends_to_this_one_and_the_method_says_what_is_counted() -> None:
    html = page(*OURS, *KILLS)
    level = html.split('id="niveau"')[1].split("</section>")[0]

    assert '<a href="#doomscale">' in level
    assert "sont comparés aux kills dans leur propre section" in said(level)
    assert "Ramassé : l'œuf n'a pas éclos au sol." in said(html.split('id="methode"')[1])

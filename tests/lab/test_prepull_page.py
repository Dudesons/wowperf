# ABOUTME: The potion before the pull as the night page draws it, and what its method says.
# ABOUTME: On a rich night, with no kill, on a night never read, and on one with nothing to say.

import re

from tests.lab.openings import night_html
from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.lab.prepull_nights import B, N, prepull_of, rich_prepull, starting
from tests.lab.test_night_page import ENGLISH, rich_rows, visible_text
from wowperf.lab.prepull_model import build_prepull
from wowperf.lab.prepull_rows import NightPrepull


def page(prepull: NightPrepull) -> str:
    return night_html(rich_rows(), prepull=build_prepull(prepull))


def said(html: str) -> str:
    return " ".join(visible_text(html).split())


def section(html: str) -> str:
    found = re.search(r'<section class="band alt" id="prepull">(.*?)</section>', html, re.S)
    assert found is not None
    return found.group(1)


def tables(html: str) -> list[list[list[str]]]:
    return [
        [
            [said(cell) for cell in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
            for row in table.split("<tbody>")[1].split("</tr>") if "<tr" in row
        ]
        for table in re.findall(r"<table.*?</table>", section(html), re.S)
    ]


def method(html: str) -> str:
    return said(html.split('id="methode"')[1])


def test_the_block_sets_each_role_beside_the_kills_then_names_the_players() -> None:
    roles, players = tables(page(rich_prepull()))
    assert roles == [
        ["DPS", "50,0 % sur 2", "50,0 % sur 4", "100,0 % sur 2"],
        ["Tanks", "—", "0,0 % sur 4", "0,0 % sur 1"],
        ["Soigneurs", "—", "25,0 % sur 4", "—"],
    ]
    assert players == [
        ["Emberkin", "DPS", "2", "1", "1", "4"], ["Stonewake", "Tank", "0", "0", "4", "4"],
    ]


def test_the_block_names_nobody_of_the_kills_and_keeps_the_pages_rules() -> None:
    html = page(rich_prepull())
    assert "Кириллица" not in section(html)
    assert_self_contained(html)
    assert_every_tooltip_is_named(html)
    assert not ENGLISH.search(said(section(html)))


def test_the_method_counts_the_pulls_left_out_and_the_kills_read() -> None:
    told = method(page(rich_prepull()))
    assert "Un pull de moins de 30 secondes n'est pas lu" in told
    assert "aucune trace : 1 cette soirée." in told
    assert "2 pulls de cette soirée n'ont pas ses améliorations" not in told
    assert "Les améliorations de 2 pulls de cette soirée ne sont pas dans la base" in told
    assert "Les kills proches sont les 2 dont les améliorations ont été lues." in told


def test_with_nothing_left_out_and_no_kill_the_method_counts_neither() -> None:
    html = page(prepull_of(starting("Emberkin", [B, N])))
    assert "Kills proches" not in said(section(html))
    told = method(html)
    assert "ne laisser aucune trace." in told
    assert "ne sont pas dans la base" not in told
    assert "Les kills proches sont les" not in told


def test_a_night_never_read_says_so_and_has_no_table() -> None:
    html = page(prepull_of(unread=3))
    assert not tables(html)
    assert "la page ne sait pas qui est parti avec une potion" in said(section(html))


def test_a_night_with_nothing_to_say_has_neither_block_nor_method() -> None:
    html = page(prepull_of())
    assert 'id="prepull"' not in html
    assert "Avant le pull." not in method(html)

# ABOUTME: Behaviour tests for the block a followed night's page opens on: the pull that just ended.
# ABOUTME: It says of the pull what the page says of it further down, and only while followed.

import re

from tests.lab.openings import FIRST, LIVE, night_html
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_deaths_page import said
from tests.lab.test_night_model import a_night, death_facts, night_rows, pull_facts, tool
from tests.lab.test_night_page import BADGES, ENGLISH, falls_rows, rich_rows, visible_text
from wowperf.lab.cards import build_deaths
from wowperf.lab.falls import LabKind
from wowperf.lab.last_pull import LastPull, last_pull
from wowperf.lab.night_model import NightRows, build_night_page
from wowperf.lab.pages.render import PAGES_DIR

LOST = night_rows(
    pulls=[pull_facts(7, start_s=2_000, length_s=200, boss=62.0, counted=2, lost_s=63)],
    deaths=[
        death_facts(7, 1, 41, LabKind.ATTRITION),
        death_facts(7, 2, 63, LabKind.ONE_SHOT, player="Stonewake", ability=None, is_loss=True),
    ],
    tools=[
        tool(7, 1, "Ice Block", "ready"), tool(7, 1, "healthstone", "ready", group="consumable"),
        tool(7, 1, "Greater Invisibility", "unseen"),
        tool(7, 2, "health potion", "cooldown", group="consumable"),
    ],
).model_copy(update={"phases": {1: "P1"}})
LOST = LOST.model_copy(update={
    "deaths": (LOST.deaths[0].model_copy(update={"phase_id": 1}), LOST.deaths[1])
})


SEEN = LOST.model_copy(update={
    "pulls": (pull_facts(3, start_s=1_000, length_s=100, counted=1), *LOST.pulls),
    "deaths": (death_facts(3, 1, 30, LabKind.ATTRITION), *LOST.deaths),
    "tools": (tool(3, 1, "Greater Invisibility", "cooldown"), *LOST.tools),
})
"""The same, after a pull where Emberkin had used what they left alone on the last one: a
defensive never seen at any death is left off the cards."""


def built(rows: NightRows) -> LastPull:
    page = build_night_page(rows)
    return last_pull(page, build_deaths(rows, page))


def block(rows: NightRows) -> str:
    html = night_html(rows, LIVE)
    return html[html.index('<section class="band alt" id="dernier-pull">'):].split("</section>")[0]


def cells(rows: NightRows) -> list[list[str]]:
    """The text of each row of the block's table, cell by cell, its header first."""
    return [
        [said(cell) for cell in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)]
        for row in re.findall(r"<tr.*?</tr>", block(rows), re.S)
    ]


def lede(rows: NightRows) -> str:
    [found] = re.findall(r'<p class="lede">(.*?)</p>', block(rows), re.S)
    return said(found)


def test_the_last_pull_is_the_last_one_fought_with_its_counted_deaths_in_order() -> None:
    last = built(falls_rows())

    assert last.pull.attempt == 5
    assert [card.key for card in last.cards] == ["5-1"]
    assert [card.key for card in built(LOST).cards] == ["1-1", "1-2"]


def test_a_last_pull_nobody_died_on_has_no_card_even_where_others_did() -> None:
    rows = a_night()
    quiet = rows.model_copy(update={
        "pulls": (*rows.pulls, pull_facts(9, start_s=9_000, length_s=30))
    })

    assert (built(quiet).pull.fight_id, built(quiet).cards) == (9, ())
    assert built(night_rows(pulls=[pull_facts(1, start_s=1, length_s=30)])).cards == ()


def test_the_line_says_how_the_pull_ended_and_when_it_was_lost() -> None:
    assert lede(LOST) == (
        "Pull 1 · wipe, boss à 62,0 % · 3:20 mesuré · perdu à 1:03, à la 4e mort dérivé"
    )
    assert lede(falls_rows()) == (
        "Pull 5 · wipe, boss à 30,0 % · 3:20 mesuré · perdu à 3:10, à l'appel du wipe dérivé"
    )


def test_the_line_of_a_kill_and_of_a_wipe_that_was_never_lost_gives_no_loss() -> None:
    assert lede(a_night()) == "Pull 3 · kill · 5:00 mesuré"
    assert lede(rich_rows()) == "Pull 4 · wipe · 2:00 mesuré"


def test_each_counted_death_is_a_row_with_what_the_player_still_had() -> None:
    header, first, second = cells(SEEN)

    assert header == [
        "Quand mesuré", "Qui mesuré", "Sur quoi mesuré", "Comment dérivé",
        "Prêt, pas pressé déduit", "Pas touché du pull déduit",
    ]
    assert first == [
        "0:41 · P1", "Emberkin", "Venom Bolt", "En plus de 3 s, 6 coups en 4,2 s",
        "Ice Block pierre de soins", "Greater Invisibility",
    ]
    assert second == ["1:03", "Stonewake", "capacité non nommée", "One-shot", "—", "—"]


def test_the_moment_of_a_death_opens_its_card() -> None:
    html = night_html(LOST, LIVE)
    links = re.findall(r'href="#(mort-[^"]+)"', block(LOST))

    assert links == ["mort-1-1", "mort-1-2"]
    assert all(f'<article class="mort card" id="{link}"' in html for link in links)


def test_the_block_says_when_the_page_reloads() -> None:
    assert (
        "Soirée en cours. La page se recharge seule quand on n'y touche pas pendant 15 secondes."
    ) in said(block(LOST))


def test_a_fall_is_said_as_the_page_says_it() -> None:
    assert cells(falls_rows())[1][:4] == ["2:30", "Stonewake", "aucun coup fatal nommé", "Chute"]


def test_a_pull_with_no_counted_death_says_so() -> None:
    rows = night_rows(pulls=[pull_facts(1, start_s=1, length_s=30, boss=99.0)])

    assert cells(rows)[1:] == [["Aucune mort comptée."]]


def test_the_block_comes_first_and_only_while_the_night_is_followed() -> None:
    html = night_html(LOST, LIVE)

    assert re.search(r'</header>\s*<section class="band alt" id="dernier-pull">', html)
    assert 'id="dernier-pull"' not in night_html(LOST)


def test_the_page_says_which_command_wrote_it() -> None:
    followed, over = (
        said(night_html(LOST, opening).split("<footer")[1].split("</footer>")[0])
        for opening in (LIVE, FIRST)
    )

    assert "wowperf lab follow" in followed and "wowperf lab night" not in followed
    assert "wowperf lab night" in over and "wowperf lab follow" not in over


def test_every_gesture_of_a_reader_puts_the_reload_off() -> None:
    script = (PAGES_DIR / "follow.js").read_text(encoding="utf-8")

    assert {"mousemove", "wheel", "scroll", "touchstart", "keydown"} <= set(
        re.findall(r'"(\w+)"', script)
    )
    assert "var QUIET = 15000;" in script
    # Without a last call, a page nobody touches would never be read again.
    assert re.search(r"\n  wait\(\);\n\}\)\(\);\s*$", script)


def test_a_followed_page_keeps_every_rule_of_the_lab_s_pages() -> None:
    for rows in (LOST, falls_rows(), rich_rows(), a_night()):
        html = night_html(rows, LIVE)
        assert_self_contained(html, followed=True)
        assert ENGLISH.findall(visible_text(html)) == []
        targets = set(re.findall(r'data-tip="([^"]+)"', html))
        tips = re.findall(r'<div class="tipc" id="([^"]+)" role="tooltip" hidden>', html)
        assert targets == set(tips) and len(tips) == len(set(tips))
        badges = set(re.findall(r'<span class="badge badge-[a-z]+">(.*?)</span>', html))
        assert badges
        assert badges <= BADGES

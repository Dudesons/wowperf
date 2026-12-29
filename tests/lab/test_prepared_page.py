# ABOUTME: Tests of the page of a boss we never pulled, as written: its rules, words and tables.
# ABOUTME: It keeps every rule of the lab's pages, and says nothing of a night we do not have.

import re

from tests.lab.page_rules import (
    assert_every_icon_is_written_once,
    assert_every_tooltip_is_named,
    assert_self_contained,
)
from tests.lab.test_level_model import KILLS, kill_deaths, kill_pulls
from tests.lab.test_night_page import BADGES, ENGLISH, visible_text
from tests.lab.test_prepared_model import PRESSED, cooldowns, prepared_rows
from wowperf.lab.comparable import Origin
from wowperf.lab.pages.render import render_prepared_page
from wowperf.lab.prepared_model import PreparedRows, build_prepared_page


def page_html(rows: PreparedRows | None = None) -> str:
    return render_prepared_page(build_prepared_page(prepared_rows() if rows is None else rows))


def quiet_html() -> str:
    """Kills with no press, no add, no damage and no death read of them."""
    bare = prepared_rows().level.model_copy(update={
        "pulls": tuple(
            each.model_copy(update={"deaths_before_loss": 0}) for each in kill_pulls()
        ),
        "openings": (), "deaths": (), "adds": (), "phase_time": (), "targets": (),
    })
    return page_html(
        prepared_rows(level=bare, cooldowns=cooldowns(dict.fromkeys(PRESSED, ())))
    )


def every_page() -> list[str]:
    return [page_html(), page_html(prepared_rows(origin=Origin.GIVEN)), quiet_html()]


def flat(html: str) -> str:
    return re.sub(r"\s+", " ", visible_text(html))


def test_the_page_keeps_every_rule_of_the_lab_s_pages() -> None:
    for html in every_page():
        assert_self_contained(html)
        assert_every_tooltip_is_named(html)
        assert_every_icon_is_written_once(html)
        assert '<html lang="fr">' in html
        assert ENGLISH.findall(visible_text(html)) == []
        badges = re.findall(r'<span class="badge badge-[a-z]+">(.*?)</span>', html, flags=re.S)
        assert badges and set(badges) <= BADGES


def test_the_page_names_no_kill_s_report() -> None:
    for html in every_page():
        assert "warcraftlogs.com" not in html
        assert not [kill.report_code for kill in KILLS if kill.report_code in html]


def test_the_head_says_where_the_kills_were_looked_for() -> None:
    elsewhere, given, _ = (flat(html) for html in every_page())

    assert "Comment les autres le tuent" in elsewhere
    assert "aucun pull à nous" in elsewhere
    assert "les plus proches de 335,45, à 20 joueurs" in elsewhere
    assert "notre dernière soirée à cette difficulté, sur un autre boss" in elsewhere
    assert "le niveau d'objet demandé" not in elsewhere
    assert "le niveau d'objet demandé, et la taille de notre dernière soirée" in given
    assert "sur un autre boss" not in given


def test_no_table_speaks_of_our_night() -> None:
    for html in every_page():
        text = flat(html)
        for words in ("en magenta", "avant la perte", "Pour nous", "Pulls qui l'atteignent",
                      "de nos pulls", "Face aux kills"):
            assert words not in text, words


def test_the_tempo_has_two_columns_a_phase_and_a_kill_s_length_under_them() -> None:
    html = page_html()
    tempo = html[html.index('id="tempo"'):html.index("vague par vague")]

    assert re.findall(r'<th colspan="(\d)">', tempo) == ["2", "2"]
    assert re.findall(r'<td class="num[^"]*" colspan="(\d)"', tempo) == ["2", "2"]
    # A phase's cells: its name, then the opening and the time spent for each column.
    row = re.search(r"<tr><td>Second Stage.*?</tr>", tempo, flags=re.S)
    assert row is not None and row.group(0).count("<td") == 5


def test_what_kills_says_when() -> None:
    text = flat(page_html())

    assert "l'instant médian de ces morts" in text
    assert "vers 0:45" in text


def test_a_raid_cooldown_s_moment_reads_the_share_and_what_is_pressed() -> None:
    html = page_html()
    text = flat(html[html.index('id="raid-moments"'):html.index('id="methode"')])

    assert "Stage One, 0:45 à 0:55" in text
    assert "80 % sur 5" in text and "50 % sur 2" in text
    assert "60 % Long Hymn" in text and "40 % Grand Dome" in text


def test_kills_that_press_nothing_say_so_in_place_of_the_table() -> None:
    html = quiet_html()
    moments = html[html.index('id="raid-moments"'):html.index('id="methode"')]

    assert "Aucun moment où la plupart des kills en posent un." in flat(moments)
    assert "<table>" not in moments


def test_the_row_of_the_rest_says_no_instant() -> None:
    """« autres » gathers abilities that have nothing in common: no instant is theirs."""
    bolt = kill_deaths()[0].model_copy(
        update={"killing_ability_id": 900, "ability_name": "Venom Bolt", "at_ms": 45_000}
    )
    lash = bolt.model_copy(
        update={"killing_ability_id": 901, "ability_name": "Tail Lash", "at_ms": 100_000}
    )
    deaths = tuple(
        death.model_copy(update={"death_order": order})
        for order, death in enumerate((*[bolt] * 30, lash), start=1)
    )
    level = prepared_rows().level.model_copy(update={"deaths": deaths})

    html = page_html(prepared_rows(level=level))
    table = html[html.index("<h3>Ce qui tue</h3>"):]
    named, rest = re.findall(r"<tr><td>.*?</tr>", table[:table.index("</table>")], flags=re.S)

    assert "vers 0:45" in named
    assert "<td>autres</td>" in rest
    assert "vers" not in rest
    assert "l'instant médian de ces morts, sauf pour « autres »." in flat(html)
    # Each row's tooltips, of the one column that holds these deaths.
    tips = dict(re.findall(r'<div class="tipc" id="(tip-vk[^"]+)"[^>]*>(.*?)</div>', html, re.S))
    [named_tip], [rest_tip] = (
        [tips[each] for each in re.findall(r'data-tip="(tip-vk[^"]+)"', row)]
        for row in (named, rest)
    )
    assert "Quand : 0:45" in named_tip
    assert "Quand" not in rest_tip

# ABOUTME: The boss page as drawn: the core's page rules, and the owner's as tests.
# ABOUTME: French, a badge on every figure, medians never means, every tooltip reachable.

import re
import tempfile
from pathlib import Path

from tests.lab.page_rules import assert_self_contained
from tests.lab.rows import death, fight, player, put, reach
from tests.lab.test_boss_model import (
    boss_rows,
    died,
    night,
    opening,
    players_rows,
    pull,
)
from tests.lab.test_night_page import BADGES, ENGLISH, visible_text
from wowperf.lab.boss import BossChoice, read_boss
from wowperf.lab.boss_model import BossRows, build_boss_page
from wowperf.lab.falls import LabKind
from wowperf.lab.pages.render import render_boss_page
from wowperf.lab.reach import Outcome
from wowperf.lab.store import connect


def rich_rows() -> BossRows:
    """Two nights reaching every branch the page words: a phase rule, a reset, a kill, a
    pull with no phase and one in a phase the boss's list ignores, an unnamed death, a
    killer under the line, a shared name and a player with no role."""
    base = players_rows()
    return base.model_copy(update={
        "pulls": (
            *base.pulls,
            pull("a16", 6, reach_ms=40_000, phase_id=None),
            pull("b17", 7, reach_ms=280_000, phase_id=9),
        ),
        "openings": (
            opening("a16", 3, 1, 0), opening("b17", 4, 2, 174_000),
            opening("b17", 5, 2, 180_000), opening("b17", 7, 9, 260_000),
        ),
        "deaths": (
            *base.deaths,
            *(
                died("b17", 4, "Bríala", order, 10_000 * order, killing_ability_id=901,
                     ability_name="Tail Lash")
                for order in (2, 3)
            ),
            *(
                died("b17", 7, "Bríala", order, 10_000 * order) for order in range(1, 18)
            ),
            # One death in twenty-one: under the line on the only night it killed.
            died("b17", 7, "Bríala", 18, 180_000, killing_ability_id=904, ability_name="Acid"),
        ),
    })


def page_html() -> str:
    return render_boss_page(build_boss_page(rich_rows()))


def empty_html() -> str:
    """A boss of one night whose single pull was a reset: nothing lost, nothing killed."""
    return render_boss_page(
        build_boss_page(
            boss_rows(
                nights=(night("a16"),),
                pulls=(pull("a16", 1, Outcome.RESET, reach_ms=100_000),),
            )
        )
    )


def single_guild_html() -> str:
    """The page of a boss read from a database that also holds another guild's pull."""
    with tempfile.TemporaryDirectory() as directory:
        con = connect(Path(directory) / "lab.duckdb")
        try:
            put(con, "fights", fight(1), fight(2, side="others"))
            put(con, "pull_reach", reach(1, "lost", 30_000), reach(2, "lost", 20_000))
            put(con, "players", player(1, 11, "Emberkin"), player(2, 11, "Кириллица"))
            put(con, "death_kinds", death(1, 11, 1, 30_000), death(2, 11, 1, 20_000))
            rows = read_boss(con, BossChoice(3492, "Ula'tek", 5))
        finally:
            con.close()
    return render_boss_page(build_boss_page(rows))


def every_page() -> list[str]:
    return [page_html(), empty_html(), single_guild_html()]


def test_the_page_keeps_every_rule_the_core_s_reports_keep() -> None:
    for html in every_page():
        assert_self_contained(html)


def test_the_page_is_in_french() -> None:
    for html in every_page():
        assert '<html lang="fr">' in html
        assert ENGLISH.findall(visible_text(html)) == []
        assert "Le mur" in html and "Ce qui tue avant la perte" in html


def test_the_richer_boss_reaches_every_branch_the_french_check_reads() -> None:
    text = visible_text(page_html())
    for label in (
        "sans phase", "phase inconnue", "capacité non nommée", "autres", "Tanks", "Soigneurs",
        "DPS", "Rôle inconnu", "(Dalaran)", "perdu", "reset", "kill", "usure", "burst",
        "après son ouverture",
    ):
        assert label in text, label


def test_every_figure_carries_a_badge() -> None:
    html = page_html()
    figures = re.findall(r'<div class="fig1">(.*?)</div>', html, flags=re.S)
    headers = re.findall(r'<th class="num">(.*?)</th>', html, flags=re.S)
    charts = re.findall(r'<div class="card chart"[^>]*>\s*<h3>(.*?)</h3>', html, flags=re.S)

    assert len(figures) == 3
    for page in every_page():
        badges = re.findall(r'<span class="badge">(.*?)</span>', page, flags=re.S)
        assert badges
        assert set(badges) <= BADGES
    assert all('class="badge"' in figure for figure in figures)
    assert headers and all('class="badge"' in header for header in headers)
    assert len(charts) == 4
    assert all('class="badge"' in chart for chart in charts)


def test_figures_are_medians_and_ranges_never_means() -> None:
    text = visible_text(page_html()).lower()
    assert "moyenne" not in text
    assert "médiane 2:00, de 0:40 à 2:30" in text


def test_every_hover_target_has_its_tooltip_and_every_tooltip_starts_hidden() -> None:
    for html in every_page():
        targets = set(re.findall(r'data-tip="([^"]+)"', html))
        tips = re.findall(r'<div class="tipc" id="([^"]+)" role="tooltip" hidden>', html)

        assert targets == set(tips)
        assert len(tips) == len(set(tips))
        assert html.count('class="tipc"') == len(tips)


def test_every_mark_can_be_reached_from_the_keyboard() -> None:
    html = page_html()
    marks = re.findall(r'<span class="(?:nd|mp|kp) [^"]*"[^>]*>', html)

    # Five lost pulls drawn twice, as a dot and in their night's panel; a reset and a kill in
    # the panels alone; a part for each kind a night's bar holds, two on the 16th and one on
    # the 17th.
    assert len(marks) == 5 * 2 + 2 + 3
    for mark in marks:
        assert 'tabindex="0"' in mark and 'role="img"' in mark and 'aria-label="' in mark
    assert all(
        'tabindex="0"' in label for label in re.findall(r'<span class="rl"[^>]*>', html)
    )


def test_a_pull_s_tooltip_names_its_night_its_rank_its_phase_and_its_loss() -> None:
    html = page_html()
    tip = re.search(r'<div class="tipc" id="tip-n1-p4"[^>]*>(.*?)</div>', html, flags=re.S)

    assert tip is not None
    text = visible_text(tip.group(1))
    assert "17/12 · pull 1" in text and "combat 4" in text
    assert "Perdu à 3:30, Stage Two, 0:36 après son ouverture" in text
    assert "Venom Bolt (burst)" in text and "Boss à 40,0 %" in text


def test_a_boss_with_nothing_lost_or_killed_still_renders() -> None:
    html = empty_html()

    assert "Aucun pull perdu ni gagné : rien à tracer." in html
    assert "Aucun pull perdu." in html
    assert "Aucune mort comptée." in html


def test_a_name_from_another_guild_never_reaches_the_page() -> None:
    html = single_guild_html()

    assert "Emberkin" in html
    assert "Кириллица" not in html


def test_a_fall_has_its_own_row_and_the_note_says_what_it_is() -> None:
    rows = rich_rows().model_copy(update={
        "reads_falls": True,
        "deaths": (
            died("b17", 4, "Bríala", 1, 5_000, LabKind.FALL, killing_ability_id=None,
                 ability_name=None),
        ),
    })
    text = visible_text(render_boss_page(build_boss_page(rows)))

    assert "chute, aucun coup fatal nommé" in text
    assert "Une chute est une mort sans coup fatal nommé" in text


def test_the_method_states_the_lines_the_code_applies() -> None:
    text = visible_text(page_html())

    assert "à la 4e mort d'un joueur" in text
    assert "au moins 5 % des morts comptées" in text
    assert "perdu à 3,5 secondes est encore debout à 3 et tombé à 4" in text
    assert "wowperf lab boss" in text
    assert "Meilleur pull perdu." in text
    assert "dont la perte vient le plus tard" in text


def test_the_figures_line_names_the_total_per_pull_rate_beside_the_median() -> None:
    text = visible_text(page_html())

    assert "jamais une autre mesure du centre" not in text
    assert "le total divisé par les pulls joués" in text
    assert "moyenne" not in text.lower()


def test_a_player_s_tooltip_line_names_the_fight_of_the_death() -> None:
    html = page_html()
    tips = re.findall(r'<div class="tipc" id="(tip-j[^"]*)"[^>]*>(.*?)</div>', html, flags=re.S)
    text = " ".join(visible_text(body) for _, body in tips)

    # Bríala's deaths on the 17th are in fights 4 and 7.
    assert "Pull 1 · combat 4," in text
    assert "Pull 3 · combat 7," in text


def test_a_right_hand_cell_is_empty_or_holds_text_so_a_narrow_screen_can_tell_them_apart() -> None:
    for html in every_page():
        cells = re.findall(r'<span class="r">(.*?)</span>', html, flags=re.S)
        assert cells
        for cell in cells:
            assert cell == "" or visible_text(cell).strip() != ""
            assert cell == cell.strip()


def test_a_boss_with_no_fall_entry_shows_no_fall_on_its_page() -> None:
    assert "chute" not in visible_text(page_html())


def test_each_night_links_to_its_report_and_each_best_pull_to_its_fight() -> None:
    html = page_html()

    assert '<a href="https://www.warcraftlogs.com/reports/a16">' in html
    # The 17th's deepest loss is its third pull, fight 7.
    assert '<a href="https://www.warcraftlogs.com/reports/b17#fight=7">pull 3</a>' in html


def test_no_wall_row_ends_in_an_unclassed_empty_cell() -> None:
    # Below 600 px the grid has two columns and hides `.r`; an empty cell with no class
    # would wrap onto a row of its own.
    for html in every_page():
        assert "<span></span></div>" not in html

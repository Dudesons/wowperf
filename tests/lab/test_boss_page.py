# ABOUTME: The boss page as drawn: the core's page rules, and the owner's as tests.
# ABOUTME: French, a badge on every figure, medians never means, every tooltip reachable.

import re
import tempfile
from html import unescape
from pathlib import Path

from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.lab.rows import actor, dealt, death, fight, life, player, put, reach
from tests.lab.test_boss_model import (
    ALIVE,
    DEALT,
    KILLED,
    LIVES,
    RAWLINGS,
    SPENT,
    TARGETS,
    WRETCHES,
    boss_rows,
    died,
    five_nights,
    lived,
    night,
    opening,
    played,
    players_rows,
    pull,
    spent,
)
from tests.lab.test_level_model import (
    KILLS,
    drawn,
    kill_damage,
    kill_deaths,
    kill_lives,
    kill_openings,
    kill_pulls,
    kill_time,
)
from tests.lab.test_night_page import BADGES, ENGLISH, visible_text
from tests.lab.test_night_page import page_html as night_page_html
from wowperf.adapters.config.toml import load_raid_cooldowns_given_back
from wowperf.lab.boss import BossChoice, read_boss
from wowperf.lab.boss_model import BossRows, LevelRows, LevelState, build_boss_page
from wowperf.lab.falls import LabKind
from wowperf.lab.glossary import Glossary
from wowperf.lab.pages.render import render_boss_page
from wowperf.lab.reach import Outcome
from wowperf.lab.spell_facts import MobFacts, SpellFacts
from wowperf.lab.store import connect


def rich_rows() -> BossRows:
    """Two nights reaching every branch the page words: a phase rule, a reset, a kill, a
    pull with no phase and one in a phase the boss's list ignores, an unnamed death, a
    killer under the line, a shared name, a player with no role, two add types, a wave a
    night never saw before its losses, an add after a loss, and damage in two phases."""
    base = players_rows()
    return base.model_copy(update={
        "adds": LIVES,
        "phase_time": SPENT,
        "targets": TARGETS,
        "player_damage": DEALT,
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
        "spells": (
            SpellFacts(
                ability_id=900, icon="spell_x.jpg", casters=("Ula'tek", "Venom Heart"),
                over_time=False, share=39.6, high_share=56.2,
            ),
        ),
        "mobs": (
            MobFacts(
                game_id=RAWLINGS, arrived=7, pulls=3, first_ms=40_000, killed=6,
                ability="Venom Bolt", ability_deaths=2,
            ),
        ),
        "glossary": Glossary(
            reviewed="23/12/2026", spells={900: "Un trait de venin."},
            npcs={RAWLINGS: "Rampe vers le raid."},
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
            # Each side's add and its player's hit on it; the other guild's add is a Wretch.
            for fight_id, add, name, kind in (
                (1, 701, "Emberkin", "Blightscale Rawling"),
                (2, 702, "Кириллица", "Blightscale Wretch"),
            ):
                put(
                    con, "actors",
                    actor(fight_id, add, kind), actor(fight_id, 11, name, "Player"),
                )
                put(con, "add_lives", life(fight_id, add, 0, 10_000, None))
                put(con, "damage_done", dealt(fight_id, 0, 15_000, 11, add, 1_000))
            rows = read_boss(con, BossChoice(3492, "Ula'tek", 5))
        finally:
            con.close()
    return render_boss_page(build_boss_page(rows))


def level_rows() -> BossRows:
    """`rich_rows`, its 17th read against five kills of other guilds, every table filled."""
    return rich_rows().model_copy(update={
        # The 17th's kill spent five seconds in the intermission, under the damage floor.
        "phase_time": (*SPENT, spent("b17", 5, 3, 5_000)),
        "level": drawn(
            pulls=kill_pulls(), openings=kill_openings(), deaths=kill_deaths(),
            adds=kill_lives(), phase_time=kill_time(), targets=kill_damage(),
        ),
    })


def level_html() -> str:
    return render_boss_page(build_boss_page(level_rows()))


def every_page() -> list[str]:
    return [page_html(), empty_html(), single_guild_html(), level_html()]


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
        "DPS", "Rôle inconnu", "(Dalaran)", "perdu", "reset", "kill", "après son ouverture",
        "En plus de 3 s", "En moins d'1 s",
    ):
        assert label in text, label


def test_every_figure_carries_a_badge() -> None:
    html = page_html()
    figures = re.findall(r'<div class="fig1">(.*?)</div>', html, flags=re.S)
    headers = re.findall(r'<th class="num">(.*?)</th>', html, flags=re.S)
    charts = re.findall(r'<div class="card chart"[^>]*>\s*<h3>(.*?)</h3>', html, flags=re.S)

    assert len(figures) == 3
    for page in every_page():
        badges = re.findall(r'<span class="badge badge-[a-z]+">(.*?)</span>', page, flags=re.S)
        assert badges
        assert set(badges) <= BADGES
    assert all('class="badge ' in figure for figure in figures)
    assert headers and all('class="badge ' in header for header in headers)
    assert len(charts) == 4
    assert all('class="badge ' in chart for chart in charts)


def test_figures_are_medians_and_ranges_never_means() -> None:
    text = visible_text(page_html()).lower()
    assert "moyenne" not in text
    assert "médiane 2:00, de 0:40 à 2:30" in text


def test_every_hover_target_has_its_tooltip_and_every_tooltip_starts_hidden() -> None:
    for html in every_page():
        assert_every_tooltip_is_named(html)


def test_a_fifth_night_leaves_the_two_widest_tables_and_no_other() -> None:
    html = render_boss_page(build_boss_page(five_nights(
        players=tuple(played(f"n{day}", "Emberkin", 1) for day in range(1, 6)),
        deaths=tuple(died(f"n{day}", day, "Emberkin", 1, 30_000) for day in range(1, 6)),
        adds=(
            lived("n1", 1, 0, 40_000, 52_000, 1, KILLED),
            lived("n5", 5, 0, 41_000, 60_000, 1, KILLED),
            lived("n1", 1, 0, 70_000, None, 1, ALIVE, actor_id=702, game_id=WRETCHES,
                  name="Blightscale Wretch"),
        ),
    )))
    head = {
        name: re.findall(r"<thead>(.*?)</thead>", html[html.index(f'id="{name}"'):], re.S)[0]
        for name in ("joueurs", "add-0", "soirees", "capacites")
    }
    said = "les 4 dernières soirées ; 1 plus ancienne n'y est pas"

    assert "14/12" not in head["joueurs"] and "14/12" not in head["add-0"]
    assert "15/12" in head["joueurs"] and "15/12" in head["add-0"]
    assert "14/12" in html[html.index('id="soirees"'):html.index('id="mur"')]
    assert "14/12" in head["capacites"]
    for name in ("joueurs", "adds"):
        assert said in flat(html[html.index(f'id="{name}"'):].split("</section>")[0])
    assert said not in flat(page_html())
    # Each cell names the night of its own column.
    assert tip_text(html, "tip-j0-n3").startswith("Emberkin · 18/12 ")
    assert "vague 1 · 18/12 " in tip_text(html, "tip-w0-1-n3")
    # The Wretch came on the oldest night alone.
    wretch = html[html.index('id="add-1"'):].split("</section>")[0]
    assert "Aucune vague sur ces soirées." in flat(wretch)
    assert "<thead>" not in wretch


def how_a_death_comes(html: str) -> list[str]:
    """The method's items on the death classes a page words from its hits."""
    return re.findall(
        r"<li><b>(?:Comment une mort arrive|Indéterminé)\.</b>.*?</li>", html, flags=re.S
    )


def test_both_pages_say_how_a_death_comes_in_the_same_words() -> None:
    night_said = how_a_death_comes(night_page_html())

    assert len(night_said) == 2
    assert "absorbé compris, excès non compris" in night_said[0]
    assert how_a_death_comes(page_html()) == night_said


def test_the_method_states_the_fall_on_a_boss_that_reads_falls_and_on_no_other() -> None:
    falls = render_boss_page(build_boss_page(rich_rows().model_copy(update={"reads_falls": True})))

    assert (
        "<li><b>Chute.</b> Une mort qui ne nomme aucun coup fatal est une chute, et non une mort "
        "indéterminée, quand la dernière position du joueur, dans les secondes qui la précèdent, "
        "est au bord du terrain. Le journal ne nomme pas la chute : c'est une règle écrite, qui "
        "peut se tromper.</li>"
    ) in falls
    assert "<b>Chute.</b>" not in page_html()


def test_every_mark_can_be_reached_from_the_keyboard() -> None:
    html = page_html()
    marks = re.findall(r'<span class="(?:nd|mp|sg) [^"]*"[^>]*>', html)

    # Five lost pulls drawn twice, as a dot and in their night's panel; a reset and a kill in
    # the panels alone; a part for each class a night's bar holds, two on the 16th and one on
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
    assert "Venom Bolt (en moins d'1 s)" in text and "Boss à 40,0 %" in text


def test_a_boss_with_nothing_lost_or_killed_still_renders() -> None:
    html = empty_html()

    assert "Aucun pull perdu ni gagné : rien à tracer." in html
    assert "Aucun pull perdu." in html
    assert "Aucune mort comptée." in html
    assert "Aucun add arrivé avant la perte." in html
    assert "Aucune phase où un pull a passé 10 secondes." in html
    assert "Aucun dégât sur un add." in html


def test_a_name_from_another_guild_never_reaches_the_page() -> None:
    html = single_guild_html()

    assert "Emberkin" in html
    assert "Кириллица" not in html
    assert "Blightscale Rawling" in html
    assert "Blightscale Wretch" not in html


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
    assert "une arrivée plus de 14 secondes après la précédente ouvre la vague suivante" in text
    assert "en médiane sur les pulls qui y ont passé au moins 10 secondes" in text
    assert "comme Warcraft Logs les attribue" in text
    assert "un add que le journal ne montre qu'à sa mort n'est pas compté" in text
    assert "Un PNJ qui porte le nom d'un boss de la soirée n'est pas un add non plus." in text
    assert "le surplus du coup fatal compris" in text
    assert "Où chacun se tenait." in text
    assert "Les autres guildes, et" not in text
    assert "partie suivante" not in text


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


def test_the_sections_run_in_the_design_s_order() -> None:
    for html in (page_html(), level_html()):
        sections = re.findall(r'<section class="band[^"]*" id="([^"]+)"', html)

        assert sections == [
            "soirees", "mur", "tueurs", "joueurs", "adds", "degats", "niveau", "methode",
        ]


def flat(html: str) -> str:
    """The visible text with its entities read and its spaces collapsed, as a reader sees it
    across the tags."""
    return " ".join(unescape(visible_text(html)).split())


def tip_text(html: str, tip_id: str) -> str:
    tip = re.search(rf'<div class="tipc" id="{tip_id}"[^>]*>(.*?)</div>', html, flags=re.S)
    assert tip is not None, tip_id
    return flat(tip.group(1))


def column_names(html: str, section_id: str) -> list[str]:
    """The name of each column of figures of a section, in order, its badge left out."""
    part = html[html.index(f'id="{section_id}"'):].split("</section>")[0]
    headers = re.findall(r'<th class="num">(.*?)</th>', part, flags=re.S)
    return [
        flat(re.sub(r'<span class="badge badge-[a-z]+">.*?</span>', "", header))
        for header in headers
    ]


def test_a_player_s_columns_say_what_they_count_without_the_method() -> None:
    html = page_html()

    assert column_names(html, "joueurs")[:4] == [
        "Pulls", "Morts par pull", "Fois mort en premier", "Défensif prêt, pas utilisé",
    ]
    assert "la première mort du pull" in tip_text(html, "tip-h-first")
    assert "Suppose les temps de recharge" in tip_text(html, "tip-h-ready")


def test_the_method_says_on_what_ground_a_defensive_is_judged_ready() -> None:
    """The column counts deaths by a state that the season's length decides: the page prints
    that length, says that it was measured, and says where ready can be wrong."""
    given_back = f"{load_raid_cooldowns_given_back():g}"

    assert (
        "Défensif prêt, pas utilisé : un défensif du joueur prêt et non pressé à sa mort, en "
        "supposant les temps de recharge de la liste du projet. Un défensif dont la recharge de "
        f"base est d'au moins {given_back} s est jugé dès la première seconde du pull : le jeu "
        "rend ceux-là entre deux pulls, ce qui est mesuré sur nos journaux de pulls répétés et "
        "que le jeu n'écrit nulle part. Au premier pull sur un boss, ou après un pull de "
        "quelques secondes, rien ne le montre : prêt peut y être faux."
    ) in flat(page_html())


def test_a_night_s_columns_that_need_a_rule_carry_it_in_a_tooltip() -> None:
    html = page_html()

    assert "la 4e mort d'un joueur" in tip_text(html, "tip-h-lost")
    assert "abandonné avant sa perte" in tip_text(html, "tip-h-reset")
    assert "dont la perte vient le plus tard" in tip_text(html, "tip-h-best")


def test_each_add_type_states_its_waves_night_beside_night() -> None:
    html = page_html()
    text = flat(html)

    # The heading's counts span every night, and says so.
    assert (
        "Blightscale Rawling · 7 arrivés avant la perte sur toutes les soirées dérivé "
        "et 1 après elle"
    ) in text
    assert "Blightscale Wretch · 1 arrivé avant la perte sur toutes les soirées dérivé" in text
    # The time is that of the killed alone, and the header's tooltip says so.
    assert column_names(html, "adds")[-4:] == [
        "Arrivés par pull", "Tués avant la perte", "Moment d'arrivée", "Temps pour les tuer",
    ]
    assert "Sur les adds tués avant la perte" in tip_text(html, "tip-h-life")
    # The 16th's first wave: per pull, killed before the loss, arrival, life.
    assert (
        '<td class="num" tabindex="0" data-tip="tip-w0-1-n0">2,5</td>'
        '<td class="num" data-tip="tip-w0-1-n0">80 %</td>'
        '<td class="num" data-tip="tip-w0-1-n0">0:41</td>'
        '<td class="num" data-tip="tip-w0-1-n0">0:15</td>'
    ) in html
    # The 16th holds four pulls here: pull 6 saw no add.
    assert tip_text(html, "tip-w0-1-n0") == (
        "Blightscale Rawling · vague 1 · 16/12 Arrivée sur 2 pulls sur 4 ; par pull : "
        "médiane 2,5, de 2 à 3 5 arrivés avant la perte, dont 80 % tués avant elle "
        "Arrivée : médiane 0:41, de 0:40 à 0:43 Temps pour les tuer : médiane 0:15, de 0:07 à 0:27"
    )


def test_the_second_night_s_wave_tooltip_names_that_night_and_that_wave() -> None:
    assert tip_text(page_html(), "tip-w0-2-n1") == (
        "Blightscale Rawling · vague 2 · 17/12 Arrivée sur 1 pull sur 3 ; par pull : 1 "
        "1 arrivé avant la perte, dont 100 % tué avant elle "
        "Arrivée : 2:14 Temps pour les tuer : 0:16"
    )


def test_the_lane_chart_is_closed_until_opened_and_draws_every_add() -> None:
    html = page_html()
    summaries = re.findall(r"<summary>(.*?)</summary>", html, flags=re.S)

    assert "<details open" not in html
    assert html.count('<span class="ab ') == 9
    # Two lane charts, and one table of players' shares.
    assert len(summaries) == 3
    assert all('class="badge ' in summary for summary in summaries)
    # A bar's own figures reach the pointer alone, and the note says so.
    assert "Le détail d'une barre se lit au pointeur." in flat(html)


def test_a_bar_s_tooltip_says_when_its_add_arrived_and_died_or_that_none_was_logged() -> None:
    html = page_html()

    assert tip_text(html, "tip-a0-n0-p1-0") == (
        "Blightscale Rawling · vague 1 16/12 · pull 1 · combat 1 "
        "Arrivée à 0:40, mort à 0:52 ; vie 0:12"
    )
    assert tip_text(html, "tip-a0-n0-p1-2") == (
        "Blightscale Rawling · vague 2 16/12 · pull 1 · combat 1 "
        "Arrivée à 2:14, aucune mort au journal jusqu'à la fin du pull, 5:00 ; vue 2:46 "
        "jusqu'à la fin Arrivé après la perte"
    )
    assert tip_text(html, "tip-a0-n1-p4-1") == (
        "Blightscale Rawling · vague 2 17/12 · pull 1 · combat 4 "
        "Arrivée à 2:14, mort à 2:30 ; vie 0:16"
    )


def test_the_raid_s_damage_is_a_rate_per_phase_with_the_bosses_first() -> None:
    html = page_html()
    text = flat(html)
    stage_one = text[text.index("Le raid en Stage One"):text.index("Le raid en Stage Two")]

    assert "dégâts par seconde passée dans la phase" in stage_one
    assert stage_one.index("Ula'tek (boss)") < stage_one.index("Blightscale Rawling")
    assert '<td class="num" tabindex="0" data-tip="tip-d0-0-n0">100,0 k</td>' in html
    assert tip_text(html, "tip-d0-1-n0") == (
        "Blightscale Rawling · Stage One · 16/12 médiane 10,0 k, de 0 à 20,0 k par seconde, "
        "sur 3 pulls d'au moins 10 secondes dans la phase"
    )
    assert tip_text(html, "tip-d1-1-n1") == (
        "Blightscale Rawling · Stage Two · 17/12 médiane 5,0 k, de 0 à 10,0 k par seconde, "
        "sur 2 pulls d'au moins 10 secondes dans la phase"
    )


def test_a_rate_of_zero_on_a_target_is_dimmed_and_still_written() -> None:
    """A night whose pulls mostly did not touch a target reads a median of zero."""
    html = page_html()

    assert (
        '<td class="num" tabindex="0" data-tip="tip-d1-1-n0"><span class="z">0</span></td>'
        '<td class="num" tabindex="0" data-tip="tip-d1-1-n1">5,0 k</td>'
    ) in html


def test_each_player_s_share_of_an_add_type_reads_phase_by_phase_and_night_by_night() -> None:
    html = page_html()
    card = re.search(r'<div class="card scroll" id="parts">(.*?)</section>', html, flags=re.S)

    assert card is not None
    cells = re.findall(r'<td class="num">(.*?)</td>', card.group(1))
    # The tank, the healer, the two damage dealers named Emberkin, the player with no role;
    # Stage One on the 16th and on the 17th, then Stage Two on each.
    assert [cells[index:index + 4] for index in range(0, len(cells), 4)] == [
        ["75 %", "—", "—", "—"],
        ["—", "—", "—", "—"],
        ["—", "—", "—", "—"],
        ["40 %", "10 %", '<span class="z">0 %</span>', "—"],
        ["—", "—", "—", "—"],
    ]


def test_a_phase_timed_with_no_hit_on_an_enemy_says_so_rather_than_draw_an_empty_table() -> None:
    rows = rich_rows().model_copy(
        update={"targets": tuple(target for target in TARGETS if target.phase_id == 1)}
    )
    html = render_boss_page(build_boss_page(rows))

    assert "Aucun coup porté à un PNJ dans cette phase." in html
    assert "<tbody>\n</tbody>" not in html


def test_a_damage_cell_with_no_rate_is_a_dash_and_carries_no_tooltip() -> None:
    # The 17th spent no time in Stage Two, so its column there has no rate to show.
    rows = rich_rows().model_copy(update={
        "phase_time": tuple(
            spent for spent in SPENT if not (spent.phase_id == 2 and spent.report_code == "b17")
        )
    })
    html = render_boss_page(build_boss_page(rows))

    assert (
        '<td class="num" tabindex="0" data-tip="tip-d1-0-n0">200,0 k</td>'
        '<td class="num">—</td></tr>'
    ) in html
    assert "tip-d1-0-n1" not in html
    assert "tip-d1-1-n1" not in html


def section(html: str) -> str:
    """The section « Face aux kills de notre niveau », as drawn."""
    found = re.search(r'<section class="band alt" id="niveau">(.*?)</section>', html, flags=re.S)
    assert found is not None
    return found.group(1)


def test_with_no_kill_loaded_the_section_names_the_command_that_draws_them() -> None:
    text = flat(section(page_html()))

    assert "Face aux kills de notre niveau" in text
    assert "Aucun kill d'une autre guilde n'est chargé pour ce boss à cette difficulté" in text
    assert "wowperf lab references 3492 --difficulty 5" in text
    assert "<table>" not in section(page_html())


def test_without_our_item_level_or_below_three_kills_the_section_says_why() -> None:
    def text(level: LevelRows) -> str:
        rows = rich_rows().model_copy(update={"level": level})
        return flat(section(render_boss_page(build_boss_page(rows))))

    assert "Notre dernière soirée ne porte aucun niveau d'objet" in text(
        LevelRows(state=LevelState.NO_ITEM_LEVEL)
    )
    few = text(LevelRows(state=LevelState.TOO_FEW, kills=KILLS[:2]))
    assert "2 kills d'autres guildes comparables à notre dernière soirée" in few
    assert "en dessous de 3 kills, aucune comparaison n'est tirée" in few
    one = text(LevelRows(state=LevelState.TOO_FEW, kills=KILLS[:1]))
    assert "1 kill d'autres guildes comparable à notre dernière soirée" in one


def test_the_too_few_section_reads_its_minimum_from_the_model_not_from_the_template() -> None:
    page = build_boss_page(
        rich_rows().model_copy(update={
            "level": LevelRows(state=LevelState.TOO_FEW, kills=KILLS[:2]),
        })
    )
    raised = page.model_copy(update={"level": page.level.model_copy(update={"min_kills": 5})})

    text = flat(section(render_boss_page(raised)))

    assert "en dessous de 5 kills, aucune comparaison n'est tirée" in text
    assert "en dessous de 3 kills" not in text


def test_the_head_states_the_kills_their_levels_against_ours_their_days_and_partition() -> None:
    text = flat(section(level_html()))

    assert "5 kills d'autres guildes mesuré , les plus proches de notre niveau d'objet" in text
    assert "de 335,35 à 335,55, pour nos 335,45 dérivé" in text
    assert "Tués du 01/12/2026 au 15/12/2026 mesuré" in text
    assert "dans la partition 12.1.5 du classement de Warcraft Logs mesuré" in text
    assert "le quart le plus rapide de ces kills, 2 dérivé" in text
    assert "Aucune guilde, aucun serveur, aucun joueur n'est nommé." in text


def test_the_section_s_columns_are_named_with_their_colours() -> None:
    html = section(level_html())

    for tone, name in (
        ("latest", "Nous, 17/12"), ("kills", "Kills proches"), ("fastest", "Les plus rapides"),
    ):
        assert f'<span class="nl nt-{tone}"><i class="sw"></i>{name}</span>' in html
    # The note ties each colour to its column, true in the light and the dark theme alike.
    assert (
        "Notre dernière soirée en magenta, chacun de ses pulls compté ; les kills proches en "
        "bleu, en médiane et sa plage ; les plus rapides en bleu atténué."
    ) in flat(html)


def test_no_kill_s_report_is_named_or_linked() -> None:
    html = level_html()

    for kill in KILLS:
        assert kill.report_code not in html


def test_the_tempo_reads_each_phase_for_us_and_for_the_kills() -> None:
    html = level_html()

    # Stage Two: two of the 17th's three pulls opened it by their loss, pull 4 lost in it.
    assert (
        "<tr><td>Stage Two</td>"
        '<td class="num" tabindex="0" data-tip="tip-vt1-n0">2:57</td>'
        '<td class="num" data-tip="tip-vt1-n0">2 (67 %)</td>'
        '<td class="num" data-tip="tip-vt1-n0">3:30</td>'
        '<td class="num" tabindex="0" data-tip="tip-vt1-n1">2:54</td>'
        '<td class="num" data-tip="tip-vt1-n1">2:25</td>'
        '<td class="num fa" tabindex="0" data-tip="tip-vt1-n2">2:53</td>'
        '<td class="num fa" data-tip="tip-vt1-n2">2:25</td></tr>'
    ) in html
    assert tip_text(html, "tip-vt1-n0") == (
        "Stage Two · Nous, 17/12 Atteinte par 2 pulls sur 3 (67 %) "
        "Ouverture : médiane 2:57, de 2:54 à 3:00, sur 2 pulls "
        "Perdus dans la phase : 1, à 3:30"
    )
    assert tip_text(html, "tip-vt1-n1") == (
        "Stage Two · Kills proches Ouverture : médiane 2:54, de 2:52 à 2:55, sur 5 kills "
        "Temps passé : médiane 2:25, de 2:24 à 2:26, sur 5 kills"
    )


def test_a_phase_only_we_reached_is_empty_for_the_kills_and_kill_length_ends_the_table() -> None:
    html = level_html()

    # Pull 7 was lost in a phase the boss's list ignores, opened 20 seconds before.
    assert (
        "<tr><td>phase inconnue</td>"
        '<td class="num" tabindex="0" data-tip="tip-vt3-n0">4:20</td>'
        '<td class="num" data-tip="tip-vt3-n0">1 (33 %)</td>'
        '<td class="num" data-tip="tip-vt3-n0">4:40</td>'
        '<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>'
        "</tr>"
    ) in html
    assert (
        "<tr><td>Durée d'un kill</td>"
        '<td class="num" colspan="3" tabindex="0" data-tip="tip-vu-n0">5:00</td>'
        '<td class="num" colspan="2" tabindex="0" data-tip="tip-vu-n1">9:50</td>'
        '<td class="num fa" colspan="2" tabindex="0" data-tip="tip-vu-n2">9:00</td></tr>'
    ) in html
    assert tip_text(html, "tip-vu-n0") == "Durée d'un kill · Nous, 17/12 5:00, sur 1 kill"
    assert tip_text(html, "tip-vu-n2") == (
        "Durée d'un kill · Les plus rapides médiane 9:00, de 8:40 à 9:20, sur 2 kills"
    )


def test_each_add_type_s_waves_read_us_beside_the_kills() -> None:
    html = level_html()
    text = flat(section(html))

    assert ">Blightscale Rawling</span>, vague par vague</h3>" in html
    assert "Blightscale Wretch, vague par vague" in text
    assert (
        '<td class="num" tabindex="0" data-tip="tip-vw0-1-n1">2</td>'
        '<td class="num" data-tip="tip-vw0-1-n1">100 %</td>'
        '<td class="num" data-tip="tip-vw0-1-n1">0:41</td>'
        '<td class="num" data-tip="tip-vw0-1-n1">0:14</td>'
    ) in html
    assert tip_text(html, "tip-vw0-1-n1") == (
        "Blightscale Rawling · vague 1 · Kills proches Arrivée sur 5 kills sur 5 ; par kill : "
        "médiane 2, de 2 à 3 11 arrivés avant la fin, dont 100 % tués avant elle "
        "Arrivée : médiane 0:41, de 0:40 à 0:42 Temps pour les tuer : médiane 0:14, de 0:10 à 0:18"
    )
    assert tip_text(html, "tip-vw0-1-n0") == (
        "Blightscale Rawling · vague 1 · Nous, 17/12 Arrivée sur 1 pull sur 3 ; par pull : 1 "
        "1 arrivé avant la perte, dont 100 % tué avant elle Arrivée : 0:39 "
        "Temps pour les tuer : 0:11"
    )


def test_a_wave_our_pulls_never_reached_reads_a_dash_in_our_column() -> None:
    html = level_html()

    assert (
        "<tr><td>3</td>"
        '<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>'
        '<td class="num" tabindex="0" data-tip="tip-vw0-3-n1">1</td>'
        '<td class="num" data-tip="tip-vw0-3-n1"><span class="z">0 %</span></td>'
        '<td class="num" data-tip="tip-vw0-3-n1">5:00</td>'
        '<td class="num" data-tip="tip-vw0-3-n1">—</td>'
    ) in html
    assert "Seuls les kills rencontrent aussi : Venom Egg." in flat(section(html))


def test_a_rate_of_zero_beside_the_kills_is_dimmed_and_still_written() -> None:
    assert (
        '<td class="num" tabindex="0" data-tip="tip-vd1-2-n0">5,0 k</td>'
        '<td class="num" tabindex="0" data-tip="tip-vd1-2-n1"><span class="z">0</span></td>'
        '<td class="num fa" tabindex="0" data-tip="tip-vd1-2-n2"><span class="z">0</span></td>'
    ) in level_html()


def test_the_damage_reads_each_target_phase_by_phase_for_us_and_for_the_kills() -> None:
    html = level_html()
    text = flat(section(html))
    stage_one = text[text.index("Le raid en Stage One"):text.index("Le raid en Stage Two")]

    assert stage_one.index("Ula'tek (boss)") < stage_one.index("Blightscale Rawling")
    assert (
        '<td class="num" tabindex="0" data-tip="tip-vd0-0-n0">200,0 k</td>'
        '<td class="num" tabindex="0" data-tip="tip-vd0-0-n1">250,0 k</td>'
        '<td class="num fa" tabindex="0" data-tip="tip-vd0-0-n2">300,0 k</td>'
    ) in html
    assert tip_text(html, "tip-vd0-0-n1") == (
        "Ula'tek · Stage One · Kills proches médiane 250,0 k, de 250,0 k à 300,0 k par seconde, "
        "sur 5 kills d'au moins 10 secondes dans la phase"
    )
    # Our one pull in the intermission spent five seconds there, under the floor of ten.
    assert (
        "<tr><td>Venom Heart <small class=\"note\">(boss)</small></td>"
        '<td class="num">—</td>'
        '<td class="num" tabindex="0" data-tip="tip-vd2-0-n1">100,0 k</td>'
    ) in html


def test_the_deaths_read_per_pull_by_class_and_by_killing_ability() -> None:
    html = level_html()

    assert (
        "<tr><td>Morts par pull</td>"
        '<td class="num" tabindex="0" data-tip="tip-vm-n0">4</td>'
        '<td class="num" tabindex="0" data-tip="tip-vm-n1">3</td>'
        '<td class="num fa" tabindex="0" data-tip="tip-vm-n2">4,5</td></tr>'
    ) in html
    assert tip_text(html, "tip-vm-n1") == (
        "Morts par pull · Kills proches médiane 3, de 1 à 6, sur 5 kills"
    )
    assert tip_text(html, "tip-vb1-one_to_three") == (
        "Kills proches En 1 à 3 s : 11 morts, 65 % des morts de la colonne"
    )
    # The 17th's deaths to Venom Bolt: 18 of its 21, over 3 pulls; the kills' 11 of 17.
    assert tip_text(html, "tip-vk0-n0") == (
        "Venom Bolt · Nous, 17/12 18 morts, 86 % de la colonne, 6,00 par pull "
        "En moins d'1 s : 18 Premières morts : 2 Combats : 4, 7"
    )
    assert tip_text(html, "tip-vk0-n1") == (
        "Venom Bolt · Kills proches 11 morts, 65 % de la colonne, 2,20 par kill "
        "En 1 à 3 s : 11 Premières morts : 5"
    )
    # The counts the card prints: the legend's total of each class across the columns, each
    # column's bar note, and the count written in each part, named to who cannot see its colour.
    card = html[html.index('id="niveau-morts"'):]
    legend = re.search(r'<p class="legend">(.*?)</p>', card, flags=re.S)
    assert legend is not None
    assert flat(legend.group(1)) == (
        "Mécanique mortelle 0 One-shot 4 En moins d'1 s 21 En 1 à 3 s 11 En plus de 3 s 2 dérivé"
    )
    bars = card.split("<h3>Ce qui tue")[0]
    assert re.findall(r'<small class="note">(\d+ morts?)</small>', bars) == [
        "21 morts", "17 morts", "9 morts",
    ]
    assert re.findall(r'aria-label="([^"]+)" data-tip="[^"]+">(\d+)<', card) == [
        ("En moins d'1 s, 21", "21"),
        ("One-shot, 4", "4"), ("En 1 à 3 s, 11", "11"), ("En plus de 3 s, 2", "2"),
        ("One-shot, 2", "2"), ("En 1 à 3 s, 5", "5"), ("En plus de 3 s, 2", "2"),
    ]
    # The cells the reader sees: the rate's unit is pull for us, kill for each column of kills.
    cells = re.findall(
        r'data-tip="(tip-vk0-n\d)">(\d+) %<span class="mb"><span style="width:[\d.]+%"></span>'
        r'</span><small class="note">([^<]+)</small>',
        section(html),
    )
    assert cells == [
        ("tip-vk0-n0", "86", "6,00 par pull"),
        ("tip-vk0-n1", "65", "2,20 par kill"),
        ("tip-vk0-n2", "56", "2,50 par kill"),
    ]


def test_an_ability_under_the_line_in_every_column_folds_into_the_rest() -> None:
    html = section(level_html())
    table = html[html.index("<h3>Ce qui tue</h3>"):]

    # Acid, one of the 17th's twenty-one deaths and none of the kills', folds into « autres ».
    names = re.findall(r'<tr><td>(.*?)</td><td class="num', table)
    assert [flat(name) for name in names] == ["Venom Bolt", "Tail Lash", "Blight", "autres"]


def test_a_section_with_no_add_and_a_fastest_quarter_with_no_death_says_so_in_each_place() -> None:
    page = build_boss_page(level_rows())
    level, deaths = page.level, page.level.deaths
    assert deaths is not None
    bars = (*deaths.bars[:-1], deaths.bars[-1].model_copy(update={"parts": (), "deaths": 0}))
    first, *others = deaths.killers
    # A killer whose ability the log never named, and no death of the fastest to it.
    deathless = first.cells[-1].model_copy(update={
        "count": 0, "percent": None, "width": 0.0, "tip_id": None, "classes": (), "first": 0,
        "fights": (),
    })
    unnamed = first.model_copy(update={
        "ability": None, "ability_id": None, "cells": (*first.cells[:-1], deathless),
    })
    drawn_level = level.model_copy(update={
        "adds": (), "kill_only": (),
        "deaths": deaths.model_copy(update={"bars": bars, "killers": (unnamed, *others)}),
    })
    silent_level = level.model_copy(update={
        "adds": (), "kill_only": (),
        "deaths": deaths.model_copy(update={"bars": bars, "killers": ()}),
    })
    html = section(render_boss_page(page.model_copy(update={"level": drawn_level})))

    assert "Aucun add arrivé avant la perte d'un de nos pulls ni avant la fin d'un kill." in (
        flat(html)
    )
    assert "Seuls les kills rencontrent aussi" not in flat(html)
    # The fastest's bar is a dash, and its cell in the unnamed ability's row is another.
    assert re.search(r'<tr><td>Par type</td>.*<td class="kc">—</td></tr>', html)
    assert "<tr><td>capacité non nommée</td>" in html
    assert re.search(
        r'<tr><td>capacité non nommée</td><td class="num"[^>]*>.*?'
        r'<td class="num fa">—</td></tr>',
        html,
    )
    # A level with no counted death at all has no ability to name.
    text = flat(section(render_boss_page(page.model_copy(update={"level": silent_level}))))
    assert "Aucune mort." in text


def header_rows(html: str) -> list[list[str]]:
    """Each table's header rows, in the order the section draws its tables."""
    return [
        re.findall(r"<tr>(.*?)</tr>", head, flags=re.S)
        for head in re.findall(r"<thead>(.*?)</thead>", html, flags=re.S)
    ]


def test_a_table_of_column_groups_carries_one_badge_per_group_and_none_below() -> None:
    """Design `2026-12-21-lab-references-later-kills-design.md` section 7. Every column of a
    group is `dérivé`, so its group's header says so once: the tempo table and each add type's
    waves, three groups each."""
    grouped = [rows for rows in header_rows(section(level_html())) if len(rows) == 2]

    assert len(grouped) == 3
    for groups_row, columns_row in grouped:
        groups = re.findall(r'<th colspan="\d">(.*?)</th>', groups_row, flags=re.S)
        assert len(groups) == 3
        assert [group.count('class="badge ') for group in groups] == [1, 1, 1]
        assert 'class="badge ' not in columns_row


def test_every_figure_of_the_section_carries_a_badge_and_every_mark_a_keyboard_stop() -> None:
    html = section(level_html())
    # A table of column groups carries its badges in its groups' row, read above.
    headers = [
        header
        for rows in header_rows(html) if len(rows) == 1
        for header in re.findall(r'<th class="num">(.*?)</th>', rows[0], flags=re.S)
    ]
    marks = re.findall(r'<span class="sg [^"]*"[^>]*>', html)

    assert headers and all('class="badge ' in header for header in headers)
    # A part for each class a column's bar holds: one for us, three for each group of kills.
    assert len(marks) == 1 + 3 + 3
    for mark in marks:
        assert 'tabindex="0"' in mark and 'role="img"' in mark and 'aria-label="' in mark


def test_the_section_reads_its_damage_floor_at_all_three_sites_from_the_model() -> None:
    page = build_boss_page(level_rows())
    floored = page.model_copy(update={"damage": page.damage.model_copy(update={"floor": "7"})})
    html = render_boss_page(floored)

    # The damage note and the damage tooltip name the floor the model holds.
    assert "au moins 7 secondes" in flat(section(html))
    assert tip_text(html, "tip-vd0-0-n1") == (
        "Ula'tek · Stage One · Kills proches médiane 250,0 k, de 250,0 k à 300,0 k par seconde, "
        "sur 5 kills d'au moins 7 secondes dans la phase"
    )
    # The empty-phase note is the branch a level with no damage table draws.
    empty = floored.model_copy(update={"level": floored.level.model_copy(update={"damage": ()})})
    assert "Aucune phase où un pull ou un kill a passé 7 secondes." in flat(
        section(render_boss_page(empty))
    )


def test_the_section_reads_its_killer_threshold_from_the_model_not_the_template() -> None:
    page = build_boss_page(level_rows())
    assert page.level.deaths is not None
    raised = page.model_copy(update={
        "level": page.level.model_copy(update={
            "deaths": page.level.deaths.model_copy(update={"killer_percent": 8}),
        }),
    })

    text = flat(section(render_boss_page(raised)))

    assert "au moins 8 % des morts d'une colonne" in text
    assert "au moins 5 % des morts d'une colonne" not in text


def test_the_method_states_how_the_kills_are_drawn_chosen_and_read() -> None:
    for html in (page_html(), level_html()):
        text = flat(html)

        assert "la médiane, sur ses pulls, du niveau d'objet moyen de leurs joueurs" in text
        assert "puis dans les tranches voisines" in text
        assert (
            "et en tire des kills d'autres guildes. Un tirage fait avant notre premier pull part "
            "de notre dernière soirée à cette difficulté sur d'autres boss, ou d'un niveau donné "
            "à la main."
        ) in text
        assert (
            "de chaque guilde, son kill le plus ancien ; puis les 50 plus proches de notre "
            "niveau d'objet"
        ) in text
        assert "En dessous de 3 kills, aucune comparaison n'est tirée." in text
        assert "Le quart le plus rapide des kills retenus, arrondi au-dessus" in text
        assert "Un kill n'a pas de perte" in text
        assert "resets et kills compris" in text
        assert "l'alignement par numéro tient pour des arrivées réglées sur le temps" in text
        assert "ne montre que les 1000 guildes les plus rapides" in text
        assert (
            "wowperf lab references lit donc aussi la tranche juste sous la plus basse qui "
            "contient un kill retenu"
        ) in text
        assert (
            "car un kill plus ancien de la même guilde peut s'y trouver. Il garde aussi ce que "
            "ses tirages précédents ont lu : un kill que le classement ne montre plus, parce que "
            "sa guilde est sortie des 1000 ou montre désormais un kill plus tardif, reste "
            "candidat."
        ) in text
        assert (
            "La page écarte tout kill dont la guilde a un kill plus ancien sur l'un des "
            "classements lus."
        ) in text
        assert "sur le classement lu" not in text
        assert (
            "Un kill retenu peut encore être un kill plus tardif de sa guilde quand le plus "
            "ancien tombe dans la même tranche, deux tranches ou plus en dessous, ou dans une "
            "tranche au-dessus."
        ) in text
        assert "un kill plus tardif et plus rapide de sa guilde" not in text
        assert "Les défensifs, les soins et les auras des autres guildes" in text
        assert "aucun de leurs rapports n'est lié" in text
        assert (
            "l'en-tête nomme celle du dernier tirage, ou donne son numéro quand aucun tirage "
            "n'en a gardé le nom"
        ) in text
        assert "Nos wipes n'en portent aucune" in text
        assert (
            "les kills restent ceux de la précédente jusqu'au prochain wowperf lab references"
        ) in text
        assert "la base n'en garde pas le nom" not in text
        assert "cela n'a pas été mesuré" not in text
        assert (
            "Pour nous, une phase est atteinte quand elle s'ouvre au plus tard à la perte, ou à "
            "la fin d'un reset ou d'un kill ; sa part est prise sur tous les pulls de la soirée."
        ) in text
        assert (
            "Pour un kill, le temps passé dans une phase additionne ses fenêtres, chacune de son "
            "ouverture à la phase suivante, ou à la fin du kill."
        ) in text


def test_the_method_reads_its_draw_numbers_from_the_model_not_the_template() -> None:
    page = build_boss_page(level_rows())
    raised = page.model_copy(
        update={"level": page.level.model_copy(update={"max_kills": 40, "min_kills": 4})}
    )

    text = flat(render_boss_page(raised))

    assert "puis les 40 plus proches de notre niveau d'objet" in text
    assert "En dessous de 4 kills, aucune comparaison n'est tirée." in text
    assert "puis les 50 plus proches" not in text
    assert "En dessous de 3 kills" not in text


def test_a_spell_and_a_monster_open_what_they_do_in_every_table_that_names_them() -> None:
    html = level_html()
    ours, kills = html.split('id="niveau"')

    assert ours[ours.index('id="capacites"'):].count('data-tip="tip-spell-900"') == 1
    assert kills.count('data-tip="tip-spell-900"') == 1
    rawling = f'data-tip="tip-mob-{RAWLINGS}">Blightscale Rawling</span>'
    # Its own heading and a row of damage in each phase, for us and facing the kills.
    assert (ours.count(rawling), kills.count(rawling)) == (3, 3)
    assert tip_text(html, "tip-spell-900").startswith(
        "Venom Bolt · dérivé, sur nos soirées Un trait de venin. "
        "Lancé par plusieurs monstres Un coup direct prend 40 %"
    )
    assert tip_text(html, f"tip-mob-{RAWLINGS}") == (
        "Blightscale Rawling · dérivé, sur nos soirées Rampe vers le raid. "
        "7 arrivés avant la perte, sur 3 pulls "
        "Première vague à 0:40, en médiane 6 tués avant la perte "
        "Tue surtout avec Venom Bolt : 2 morts"
    )


def test_a_name_opened_facing_the_kills_still_says_it_counts_our_nights() -> None:
    html = level_html()
    kills = html[html.index('id="niveau"'):]

    for tip_id, name in (("tip-spell-900", "Venom Bolt"),
                         (f"tip-mob-{RAWLINGS}", "Blightscale Rawling")):
        assert f'data-tip="{tip_id}"' in kills
        assert tip_text(html, tip_id).startswith(f"{name} · dérivé, sur nos soirées ")


def test_the_boss_s_method_says_where_its_sentences_come_from() -> None:
    assert "relues le 23/12/2026" in flat(page_html())
    assert "Personne n'a encore écrit de phrase pour ce boss." in flat(empty_html())
    assert "Le reste est lu sur nos pulls, jusqu'à la perte de chacun." in flat(page_html())
    words = "sur les coups qui prennent quelque chose et dont le journal porte la vie"
    assert words in flat(page_html())


def test_the_method_says_that_a_monster_opens_too_and_when_one_is_said_to_kill() -> None:
    said = flat(page_html())

    assert "Un sort ou un monstre souligné en pointillés s'explique" in said
    assert "Un monstre tue quand le journal le nomme comme l'auteur du coup fatal." in said

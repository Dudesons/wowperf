# ABOUTME: The night page as drawn: the core's page rules, and the owner's as tests.
# ABOUTME: French, a badge on every figure, medians never means, no other guild's name.

import re
import tempfile
from pathlib import Path

from tests.lab.page_rules import assert_self_contained
from tests.lab.rows import CODE, ability, death, fight, player, put, state
from tests.lab.test_night_model import a_night, death_facts, night_rows, pooled, pull_facts
from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
from wowperf.lab.falls import LabKind
from wowperf.lab.night import bosses_in, read_night
from wowperf.lab.night_model import KillerFacts, NightRows, build_night_page
from wowperf.lab.pages.render import render_night_page
from wowperf.lab.store import connect

ENGLISH = re.compile(
    r"\b(the|and|with|died|deaths|ready|cooldown|pressed|held|faded|unseen|unjudged"
    r"|attrition|scripted|one_shot|median|mean|average)\b",
    re.IGNORECASE,
)


BADGES = {"mesuré", "dérivé", "déduit", "exploratoire"}


def rich_rows() -> NightRows:
    """A night reaching every branch the page words: both bars of the killers card, a wipe
    with no boss health, a death read without a life (so no share in its tooltip), and both
    consumables the kit names."""
    base = a_night()
    return base.model_copy(update={
        "pulls": (*base.pulls, pull_facts(4, start_s=3_000, length_s=120, boss=None, counted=1)),
        "deaths": (
            *base.deaths,
            death_facts(4, 1, 20, LabKind.UNJUDGED, ability=None, life=None),
        ),
        "killers": (
            KillerFacts(
                ability="Venom Bolt", scripted=1, one_shot=1, burst=2, attrition=1, fall=0,
                unjudged=0
            ),
            KillerFacts(
                ability=None, scripted=0, one_shot=0, burst=0, attrition=0, fall=0, unjudged=1
            ),
        ),
        "pooled": (
            pooled("Emberkin", "Ice Block", deaths=3, ready=1, cooldown=2),
            pooled("Emberkin", "healthstone", group="consumable", deaths=2, pressed=1, ready=1),
            pooled("Emberkin", "health potion", group="consumable", deaths=1, cooldown=1),
        ),
    })


def page_html() -> str:
    return render_night_page(build_night_page(rich_rows()))


def empty_html() -> str:
    return render_night_page(build_night_page(night_rows()))


def single_guild_html() -> str:
    """The page of a night read from a database that also holds another guild's pull."""
    with tempfile.TemporaryDirectory() as directory:
        con = connect(Path(directory) / "lab.duckdb")
        try:
            put(con, "fights", fight(1), fight(2, side="others"))
            put(con, "players", player(1, 11, "Emberkin"), player(2, 11, "Кириллица"))
            put(con, "abilities", ability(900, "Venom Bolt"))
            put(con, "death_kinds", death(1, 11, 1, 30_000), death(2, 11, 1, 20_000))
            put(
                con, "death_defensives",
                state(1, 11, 30_000, "Ice Block", "ready"),
                state(2, 11, 20_000, "Ice Block", "ready"),
            )
            (boss,) = bosses_in(con, CODE)
            return render_night_page(build_night_page(read_night(con, CODE, boss)))
        finally:
            con.close()


def every_page() -> list[str]:
    return [page_html(), empty_html(), single_guild_html()]


def visible_text(html: str) -> str:
    without = re.sub(r"<(style|script)\b.*?</\1>", " ", html, flags=re.S | re.I)
    return re.sub(r"<[^>]+>", " ", without)


def test_the_page_keeps_every_rule_the_core_s_reports_keep() -> None:
    assert_self_contained(page_html())


def test_the_page_is_in_french() -> None:
    for html in every_page():
        assert '<html lang="fr">' in html
        assert ENGLISH.findall(visible_text(html)) == []
        assert "Pourquoi on wipe" in html


def test_the_richer_night_reaches_every_branch_the_french_check_reads() -> None:
    html = page_html()
    text = visible_text(html)
    assert "capacité non nommée" in text
    for label in ("scripté", "one-shot", "burst", "usure", "non jugé"):
        assert label in text
    assert "potion de soins" in text and "pierre de soins" in text
    assert "wipe</b>" in html and "boss à" in text
    unjudged = re.search(r'<div class="tipc" id="tip-d4-1"[^>]*>(.*?)</div>', html, flags=re.S)
    assert unjudged is not None
    assert "Coup fatal" not in unjudged.group(1)
    assert "d'une vie" not in unjudged.group(1)


def test_every_figure_carries_a_badge() -> None:
    html = page_html()
    figures = re.findall(r'<div class="fig1">(.*?)</div>', html, flags=re.S)
    headers = re.findall(r'<th class="num">(.*?)</th>', html, flags=re.S)
    charts = re.findall(r'<div class="card chart"[^>]*>\s*<h3>(.*?)</h3>', html, flags=re.S)

    assert len(figures) == 6
    for page in every_page():
        badges = re.findall(r'<span class="badge">(.*?)</span>', page, flags=re.S)
        assert badges
        assert set(badges) <= BADGES
    assert all('class="badge"' in figure for figure in figures)
    assert headers and all('class="badge"' in header for header in headers)
    assert len(charts) == 2
    assert all('class="badge"' in chart for chart in charts)


def test_figures_are_medians_and_ranges_never_means() -> None:
    text = visible_text(page_html()).lower()
    assert "moyenne" not in text
    assert "médiane" in text
    assert "de 1:00 à 5:00, sur 4 pulls" in text


def test_every_hover_target_has_its_tooltip_and_every_tooltip_starts_hidden() -> None:
    html = page_html()
    targets = set(re.findall(r'data-tip="([^"]+)"', html))
    tips = re.findall(r'<div class="tipc" id="([^"]+)" role="tooltip" hidden>', html)

    assert targets
    assert targets == set(tips)
    assert html.count('class="tipc"') == len(tips)


def test_each_death_mark_can_be_reached_from_the_keyboard() -> None:
    marks = re.findall(r'<span class="dt [^"]*"[^>]*>', page_html())
    assert len(marks) == 6
    for mark in marks:
        assert 'tabindex="0"' in mark and 'role="img"' in mark and 'aria-label="' in mark


def test_a_pull_s_tooltip_lists_its_counted_deaths_and_its_loss() -> None:
    html = page_html()
    tip = re.search(r'<div class="tipc" id="tip-p1"[^>]*>(.*?)</div>', html, flags=re.S)
    assert tip is not None
    assert "Perdu à 1:03" in tip.group(1)
    assert "1:03 Emberkin : Venom Bolt (one-shot)" in tip.group(1)


def test_the_method_states_the_lines_the_code_applies() -> None:
    text = visible_text(page_html())
    assert "80 % d'une vie" in text
    assert "70 % d'une vie encaissés dans les 3 dernières secondes" in text
    assert "4e mort" in text


def test_the_method_judges_a_defensive_at_the_death_and_a_press_over_the_run_up() -> None:
    text = visible_text(page_html())
    assert "Chaque défensif est jugé à la mort." in text
    assert (
        f"Utilisé dans les {round(RUN_UP_SECONDS)} secondes qui la précèdent, "
        "il est pressé, tenu ou estompé" in text
    )
    assert "secondes avant la mort" not in text
    assert build_night_page(a_night()).run_up_seconds == round(RUN_UP_SECONDS)


def test_the_method_says_the_killing_blow_alone_makes_a_one_shot() -> None:
    text = visible_text(page_html())
    assert "One-shot : le coup fatal à lui seul" in text
    assert "un seul coup" not in text


def test_the_method_names_each_reason_a_death_is_unjudged() -> None:
    text = visible_text(page_html())
    assert (
        "La mort ne nomme aucun coup fatal, ou le journal ne porte pas celui "
        "qu'elle nomme, ou il n'a jamais lu la vie du joueur" in text
    )


def test_the_method_dates_the_burst_observation_to_the_night_it_was_measured_on() -> None:
    text = visible_text(page_html())
    assert "Sur la soirée du 17 décembre, le burst était le cas courant" in text


def test_a_night_with_nothing_to_count_still_renders() -> None:
    html = empty_html()
    assert_self_contained(html)
    assert "Aucune mort comptée." in html
    assert "Aucun défensif vu à une mort comptée." in html


def test_a_name_from_another_guild_never_reaches_the_page() -> None:
    html = single_guild_html()

    assert "Emberkin" in html
    assert "Кириллица" not in html

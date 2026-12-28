# ABOUTME: The night page as drawn: the core's page rules, and the owner's as tests.
# ABOUTME: French, a badge on every figure, medians never means, no other guild's name.

import re
import tempfile
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.lab.card_nights import RICH_CARDS
from tests.lab.contact_nights import lone_contacts, rich_contacts
from tests.lab.openings import night_html
from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.lab.rows import CODE, ability, death, fight, player, put, state
from tests.lab.test_night_model import (
    a_night,
    death_facts,
    night_rows,
    pooled,
    pull_facts,
    tool,
)
from wowperf.adapters.config.toml import load_raid_cooldowns_given_back
from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
from wowperf.domain.season import DefensiveAbility, Defensives
from wowperf.lab.contacts_model import build_contacts
from wowperf.lab.falls import LabKind, LossReason
from wowperf.lab.glossary import Covers, Glossary
from wowperf.lab.night import bosses_in, read_night
from wowperf.lab.night_model import NightRows, build_night_page
from wowperf.lab.reductions import (
    BARE_HITS,
    COVERED_HITS,
    MIDDLE_HALF,
    NEAR_DAYS,
    PAIRS,
    FatalBlow,
    Removed,
)
from wowperf.lab.spell_facts import SpellFacts
from wowperf.lab.store import connect
from wowperf.lab.wipe_calls import Suicide

ENGLISH = re.compile(
    r"\b(the|and|with|died|deaths|ready|cooldown(?! de raid| jamais pressé)|pressed|held|faded"
    r"|unseen|unjudged|attrition|scripted|one_shot|median|mean|average)\b",
    re.IGNORECASE,
)
"""English left on a page. The raid says « un cooldown de raid », « un cooldown jamais pressé » and
« des cooldowns », so of that word any other singular is caught."""


BADGES = {"mesuré", "dérivé", "déduit", "exploratoire"}
DERIVED = '<span class="badge badge-derived">dérivé</span>'


def rich_rows() -> NightRows:
    """A night reaching every branch the page words: both bars of the killers card, a wipe
    with no boss health, a death read without a life (so no share in its tooltip), both
    consumables the kit names, and every line of a death card."""
    base = a_night()
    return base.model_copy(update={
        "pulls": (*base.pulls, pull_facts(4, start_s=3_000, length_s=120, boss=None, counted=1)),
        "deaths": (
            *(death.model_copy(update={"phase_id": 1}) for death in base.deaths),
            death_facts(4, 1, 20, LabKind.UNJUDGED, ability=None, life=None),
        ),
        "cards": RICH_CARDS,
        "phases": {1: "P1", 2: "P2"},
        "tools": (
            tool(1, 1, "Ice Block", "ready"),
            tool(1, 2, "Ice Block", "unseen"),
            tool(1, 3, "Ice Block", "cooldown"),
            tool(1, 1, "healthstone", "pressed", group="consumable"),
            tool(1, 2, "healthstone", "ready", group="consumable"),
            tool(1, 3, "health potion", "ready", group="consumable"),
        ),
        "pooled": (
            pooled("Emberkin", "Ice Block", deaths=3, ready=1, cooldown=1, unseen=1),
        ),
        "spells": (
            SpellFacts(
                ability_id=900, icon="spell_x.jpg", casters=("Ula'tek",),
                over_time=True, share=39.6, high_share=56.2,
            ),
        ),
        "glossary": Glossary(reviewed="23/12/2026", spells={900: "Un trait de venin."}),
        "base_defensives": Defensives(entries=(("Mage/Frost", (
            DefensiveAbility(
                ability_id=len("Ice Block"), name="Ice Block", cooldown_seconds=240
            ),
        )),)),
        "defensive_sentences": Glossary(
            reviewed="24/12/2026", spells={len("Ice Block"): "Une prison de glace."}
        ),
    })


def falls_rows() -> NightRows:
    """The richer night on a boss whose entry reads falls: a fifth pull lost at the call
    after a fall counted as a cause, and two deaths that name no ability, that fall and one
    the log cannot judge."""
    base = rich_rows()
    return base.model_copy(update={
        "suicide": Suicide.FALL,
        "lead_ms": 15_000,
        "pulls": (
            *base.pulls,
            pull_facts(
                5, start_s=4_000, length_s=200, counted=1, lost_s=190,
                reason=LossReason.WIPE_CALL,
            ),
        ),
        "deaths": (
            *base.deaths,
            death_facts(5, 1, 150, LabKind.FALL, player="Stonewake", ability=None),
        ),
    })


def falls_html() -> str:
    return night_html(falls_rows())


def tip_text(html: str, tip_id: str) -> str:
    tip = re.search(rf'<div class="tipc" id="{tip_id}"[^>]*>(.*?)</div>', html, flags=re.S)
    assert tip is not None
    return tip.group(1)


def page_html() -> str:
    return night_html(rich_rows())


def empty_html() -> str:
    return night_html(night_rows())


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
            return night_html(read_night(con, CODE, boss))
        finally:
            con.close()


def every_page() -> list[str]:
    touched = [
        night_html(rich_rows(), contacts=build_contacts(contacts))
        for contacts in (rich_contacts(), lone_contacts())
    ]
    return [page_html(), empty_html(), single_guild_html(), falls_html(), *touched]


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
    assert "capacité non nommée" in text and "Capacité non nommée" in text
    for label in (
        "Mécanique mortelle", "One-shot", "En moins d'1 s", "En 1 à 3 s", "En plus de 3 s",
        "Indéterminé",
    ):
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
    # The opening's tables badge each row, not a column, and a card's its own title:
    # `test_opening_page.py` and `test_deaths_page.py` hold them.
    under = html[html.index('id="wipes"'):html.index('id="les-morts"')]
    headers = re.findall(r'<th class="num">(.*?)</th>', under, flags=re.S)
    charts = re.findall(r'<div class="card chart"[^>]*>\s*<h3>(.*?)</h3>', html, flags=re.S)

    assert len(figures) == 6
    for page in every_page():
        badges = re.findall(r'<span class="badge badge-[a-z]+">(.*?)</span>', page, flags=re.S)
        assert badges
        assert set(badges) <= BADGES
    assert all('class="badge ' in figure for figure in figures)
    assert headers and all('class="badge ' in header for header in headers)
    assert len(charts) == 2
    assert all('class="badge ' in chart for chart in charts)


def test_figures_are_medians_and_ranges_never_means() -> None:
    text = visible_text(page_html()).lower()
    assert "moyenne" not in text
    assert "médiane" in text
    assert "de 1:00 à 5:00, sur 4 pulls" in text


def test_every_hover_target_has_its_tooltip_and_every_tooltip_starts_hidden() -> None:
    assert_every_tooltip_is_named(page_html())


def test_each_death_mark_can_be_reached_from_the_keyboard() -> None:
    marks = re.findall(r'<a href="#mort-[^"]+" class="dt [^>]*>', page_html())
    assert len(marks) == 6
    assert all('aria-label="' in mark for mark in marks)


def test_a_pull_s_tooltip_lists_its_counted_deaths_and_its_loss() -> None:
    html = page_html()
    tip = re.search(r'<div class="tipc" id="tip-p1"[^>]*>(.*?)</div>', html, flags=re.S)
    assert tip is not None
    assert "Perdu à 1:03" in tip.group(1)
    assert "1:03 Emberkin : Venom Bolt (one-shot)" in tip.group(1)
    assert "0:30 Emberkin : Venom Bolt (en moins d'1 s)" in tip.group(1)


def test_a_mark_s_tooltip_says_how_the_death_came() -> None:
    html = page_html()

    assert "Venom Bolt · en moins d'1 s<br>4 coups en 0,3 s<br>Coup fatal : 40 % d'une vie" in (
        tip_text(html, "tip-d1-1")
    )
    # A one-shot is told by its blow alone: no count of hits, no time.
    assert "Venom Bolt · one-shot<br>Coup fatal : 40 % d'une vie" in tip_text(html, "tip-d1-4")


def first_deaths(html: str) -> list[str]:
    """What « Les pulls » writes under « Comment », row by row."""
    cells = re.findall(r'<td data-l="Comment">(.*?)</td>', html, flags=re.S)
    return [re.sub(r"<[^>]+>", "", cell) for cell in cells]


def test_the_pulls_say_how_their_first_death_came() -> None:
    """The first pull's took time, the second has none, the third is a deadly mechanic, the
    fourth cannot be judged."""
    assert first_deaths(page_html()) == [
        "4 coups en 0,3 s", "—", "Mécanique mortelle, 40 % d'une vie", "Indéterminé"
    ]
    assert first_deaths(falls_html())[-1] == "Chute"


def test_a_first_death_of_several_hits_at_once_or_of_one_has_no_time_to_state() -> None:
    pulls = [pull_facts(number, start_s=number * 500, length_s=100) for number in (1, 2)]
    deaths = [
        death_facts(1, 1, 10, speed=(0, 3)), death_facts(2, 1, 10, speed=(120, 1)),
    ]

    assert first_deaths(night_html(night_rows(pulls=pulls, deaths=deaths))) == [
        "3 coups au même instant", "1 coup"
    ]


def test_each_killing_ability_is_one_bar_cut_by_class_with_its_counts_written() -> None:
    html = page_html()
    killers = html[html.index('id="tueurs"'):html.index('id="pulls"')]
    bars = re.findall(
        r'<div class="kr"><span>(.*?)</span><span>(<span class="sb" style="width:([\d.]+)%".*?)'
        r"<b><a [^>]*>(\d+)</a></b></div>", killers, flags=re.S,
    )
    drawn = [
        (
            visible_text(name).strip(),
            re.findall(r'class="sg k-(\w+)" style="flex:(\d+)"[^>]*>(\d+)</a>', bar),
            width, deaths,
        )
        for name, bar, width, deaths in bars
    ]

    assert drawn == [
        ("Venom Bolt", [("scripted", "1", "1"), ("one_shot", "1", "1"), ("under_one", "2", "2"),
                        ("over_three", "1", "1")], "100.0", "5"),
        ("Capacité non nommée", [("unjudged", "1", "1")], "20.0", "1"),
    ]
    assert 'aria-label="En moins d\'1 s, 2"' in killers


def test_each_class_of_the_legend_states_its_rule() -> None:
    html = page_html()

    assert "Un seul coup d'au moins 80 % d'une vie." in tip_text(html, "tip-c-one_shot")
    assert "70 % d'une vie partis en 1 à 3 s." in tip_text(html, "tip-c-one_to_three")
    # A longer death is not said to have been survivable (design section 9).
    assert "Le temps seul ne dit pas" in tip_text(html, "tip-c-one_to_three")


def test_the_method_states_the_lines_the_code_applies() -> None:
    text = visible_text(page_html())
    assert "80 % d'une vie" in text
    assert "les derniers 70 % d'une vie, absorbé compris, excès non compris" in text
    assert "4e mort" in text


def rows_of(table: str) -> list[list[str]]:
    """A table's body and foot, each row its cells' text."""
    rows = re.findall(r"<tr>(.*?)</tr>", table[table.index("<tbody>"):], flags=re.S)
    return [
        [" ".join(re.sub(r"<[^>]+>", " ", cell).split())
         for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, flags=re.S)]
        for row in rows
    ]


def defensives(html: str) -> list[str]:
    """The tables of « Défensifs à chaque mort »: the players', the detail, the consumables'."""
    return html[html.index('id="defensifs"'):].split("</section>")[0].split("<table")[1:]


ICE_BLOCK = '<span class="q" tabindex="0" data-tip="tip-own-1-1">Ice Block</span>'
"""The first player's only defensive, as the page names it."""


def test_the_defensives_have_one_row_per_player_and_the_raid_s_total() -> None:
    """Six counted deaths: the wipe's four, the short wipe's one and the kill's one. Emberkin's
    fourth and the fourth pull's show no defensive at all."""
    players, *_ = defensives(page_html())

    assert re.findall(r'data-tip="tip-h-(\w+)"', players.split("</thead>")[0]) == [
        "ready", "untouched", "which", "active", "used", "unknown"
    ]
    assert rows_of(players) == [
        ["Emberkin", "5", "1", "1", "2× Ice Block", "0", "1", "2"],
        ["Stonewake", "1", "0", "0", "", "0", "0", "1"],
        ["Tout le raid", "6", "1", "1", "", "0", "1", "3"],
    ]
    assert f'<span class="ch"><b>2×</b> {ICE_BLOCK}</span>' in players


def test_the_detail_by_defensive_is_folded_under_the_players_with_the_page_s_names() -> None:
    html = page_html()
    _, detail, _ = defensives(html)
    folded = html[html.index("<details"):html.index("</details>")]

    assert detail.split("</table>")[0] in folded
    names = [
        re.sub(r"<[^>]+>", "", name).strip()
        for name in re.findall(r'<th class="num">(.*?)<span class="badge ', detail, flags=re.S)
    ]
    assert names == [
        "Morts", "Prêt, pas utilisé", "Encore actif", "Terminé avant le coup", "En recharge",
        "On ne sait pas", "Pas touché du pull",
    ]
    assert rows_of(detail) == [
        ["Emberkin", "Ice Block", "3", "1", "0", "0", "1", "0", "1"]
    ]


def test_a_defensive_s_name_opens_what_it_does_and_the_deaths_it_was_left_at() -> None:
    html = page_html()
    _, detail, drinks = defensives(html)

    assert f'<td data-l="Défensif">{ICE_BLOCK}</td>' in detail
    assert "data-tip" not in drinks.split("<tbody>")[1]
    assert flat(tip_text(html, "tip-own-1-1")) == (
        "Ice Block · déduit, sur cette soirée Une prison de glace. "
        "Recharge de base : 4 min, sans les talents "
        "Prêt à 1 mort : pull 1 à 0:30, Venom Bolt "
        "Pas touché du pull à 1 mort : pull 1 à 0:41, Venom Bolt"
    )


def test_a_defensive_s_tooltip_names_what_killed_as_the_rest_of_the_page_does() -> None:
    """Ready at three deaths: to an ability, to a fall, and to a blow the log does not name. The
    other was used, and left at none of them: its tooltip lists no death."""
    html = night_html(night_rows(
        deaths=[
            death_facts(1, 1, 30), death_facts(2, 1, 40, LabKind.FALL, ability=None),
            death_facts(3, 1, 50, LabKind.UNJUDGED, ability=None),
        ],
        tools=[
            tool(1, 1, "Blur", "ready"), tool(2, 1, "Blur", "ready"), tool(3, 1, "Blur", "ready"),
            tool(1, 1, "Feint", "faded"), tool(2, 1, "Feint", "cooldown"),
        ],
        pooled_rows=[
            pooled("Emberkin", "Blur", deaths=3, ready=3),
            pooled("Emberkin", "Feint", deaths=2, faded=1, cooldown=1),
        ],
    ))

    assert flat(tip_text(html, "tip-own-1-1")) == (
        "Blur · déduit, sur cette soirée Prêt à 3 morts : pull 1 à 0:30, Venom Bolt "
        "pull 2 à 0:40, aucun coup fatal nommé pull 3 à 0:50, capacité non nommée"
    )
    assert flat(tip_text(html, "tip-own-1-2")) == "Feint · déduit"


def reducing(share: float, pairs: int = PAIRS) -> str:
    """A night of three deaths with Blur ready, taking `share` off each hit: a blow it would
    have covered, one it would not, and one the log gives no overkill."""
    return night_html(night_rows(
        deaths=[death_facts(1, 1, 30), death_facts(2, 1, 40), death_facts(3, 1, 50)],
        tools=[
            tool(1, 1, "Blur", "ready"), tool(2, 1, "Blur", "unseen"), tool(3, 1, "Blur", "ready")
        ],
    ).model_copy(update={
        "defensive_sentences": Glossary(reductions={len("Blur"): Covers.ALL}),
        "removed": (Removed(
            player="Emberkin", server="Hyjal", spec="Frost", defensive="Blur", area=False,
            share=share,
        ),) * pairs,
        "blows": tuple(
            FatalBlow(fight_id=fight_id, order=1, size=1_000, overkill=overkill, area=False)
            for fight_id, overkill in ((1, 100), (2, 900))
        ),
    }))


def test_a_defensive_s_tooltip_says_what_it_takes_off_and_where_that_was_enough() -> None:
    assert flat(tip_text(reducing(0.25), "tip-own-1-1")) == (
        "Blur · déduit, sur cette soirée "
        "Réduction, d'après ses coups reçus ces semaines-là : 25 %, talents compris "
        "Prêt à 2 morts : pull 1 à 0:30, Venom Bolt : aurait suffi "
        "pull 3 à 0:50, Venom Bolt "
        "Pas touché du pull à 1 mort : pull 2 à 0:40, Venom Bolt : trop peu "
        "« Aurait suffi » et « trop peu » : contre le coup fatal seul, pas contre le suivant."
    )


def test_a_defensive_that_reduces_and_was_not_measured_says_so() -> None:
    assert flat(tip_text(reducing(0.25, pairs=PAIRS - 1), "tip-own-1-1")) == (
        "Blur · déduit, sur cette soirée "
        "Réduction : pas assez de coups comparables pour la calculer "
        "Prêt à 2 morts : pull 1 à 0:30, Venom Bolt pull 3 à 0:50, Venom Bolt "
        "Pas touché du pull à 1 mort : pull 2 à 0:40, Venom Bolt"
    )


def test_a_defensive_that_two_specialisations_change_gives_both_figures() -> None:
    fire = {"spec": "Fire"}
    blur = Removed(
        player="Emberkin", server="Hyjal", spec="Frost", defensive="Blur", area=False, share=0.2
    )
    html = night_html(night_rows(
        deaths=[death_facts(1, 1, 30), death_facts(2, 1, 40).model_copy(update=fire)],
        tools=[tool(1, 1, "Blur", "ready"), tool(2, 1, "Blur", "ready")],
    ).model_copy(update={
        "defensive_sentences": Glossary(reductions={len("Blur"): Covers.ALL}),
        "removed": (blur,) * PAIRS + (blur.model_copy(update={**fire, "share": 0.35}),) * PAIRS,
    }))

    assert "ces semaines-là : 20 % ou 35 %, talents compris" in flat(tip_text(html, "tip-own-1-1"))


def test_the_method_says_how_a_reduction_is_read_and_what_enough_does_not_mean() -> None:
    text = flat(page_html())

    assert (
        f"dans nos pulls, à tous les boss, jusqu'à {NEAR_DAYS} jours avant ou après cette soirée"
    ) in text
    assert "Par capacité, par soirée et par spécialisation, coups de zone à part" in text
    assert f"il faut {COVERED_HITS} coups avec et {BARE_HITS} sans" in text
    assert (
        "sans chiffre, sans overkill dans le journal, ou pour un défensif contre la seule magie, "
        "car la base ne garde pas l'école d'un coup"
    ) in text
    assert f"la médiane d'au moins {PAIRS} de ces écarts" in text
    assert f"s'étale sur plus de {round(100 * MIDDLE_HALF)} points" in text
    assert "C'est ce coup-là seulement : le suivant pouvait tuer" in text
    assert (
        "Le chiffre ne compte ni les coups esquivés, parés ou déviés, ni la vie qu'un défensif "
        "ajoute : la page ne dit donc pas « trop peu » d'un défensif qui fait aussi cela."
    ) in text


def test_a_defensive_never_ready_lists_the_deaths_of_the_pulls_it_was_not_touched_in() -> None:
    html = night_html(night_rows(
        deaths=[death_facts(1, 1, 30), death_facts(2, 1, 40), death_facts(3, 1, 50)],
        tools=[
            tool(1, 1, "Blur", "ready"), tool(1, 1, "Vanish", "unseen"),
            tool(2, 1, "Blur", "cooldown"), tool(2, 1, "Vanish", "unseen"),
            tool(3, 1, "Blur", "cooldown"), tool(3, 1, "Vanish", "cooldown"),
        ],
    ).model_copy(update={
        "base_defensives": Defensives(entries=(("Mage/Frost", tuple(
            DefensiveAbility(ability_id=len("Vanish"), name="Vanish", cooldown_seconds=seconds)
            for seconds in (90, 45)
        )),)),
    }))
    players, *_ = defensives(html)

    assert flat(tip_text(html, "tip-own-1-2")) == (
        "Vanish · déduit, sur cette soirée Recharge de base : 45 s ou 1 min 30, sans les talents "
        "Pas touché du pull à 2 morts : "
        "pull 1 à 0:30, Venom Bolt pull 2 à 0:40, Venom Bolt"
    )
    assert '<b>2×</b> <span class="q" tabindex="0" data-tip="tip-own-1-2">Vanish' in players


def test_the_table_says_that_a_defensive_is_named_once_and_where_its_deaths_are_listed() -> None:
    assert (
        "« Lesquels » nomme chaque défensif une seule fois, avec le nombre de ces morts où il "
        "était prêt, ou pas touché du pull : son infobulle dit lesquelles."
    ) in flat(page_html())


def test_the_method_says_what_a_ready_defensive_does_not_say() -> None:
    said, unsaid = flat(page_html()), flat(empty_html())

    for text in (said, unsaid):
        assert (
            "L'infobulle d'un défensif liste les morts où il était prêt, ou pas touché du pull, "
            "avec ce qui a tué : prêt ne veut pas dire qu'il aurait sauvé. Sa recharge est celle "
            "de la liste du projet le jour où la page est écrite."
        ) in text
    assert "Les phrases sur les défensifs sont écrites à la main, et relues le 24/12/2026." in said
    assert "Les phrases sur les défensifs" not in unsaid


def test_the_consumables_have_one_row_per_player_over_the_deaths_the_log_speaks_of() -> None:
    html = page_html()
    *_, consumables = defensives(html)

    assert rows_of(consumables) == [
        ["Emberkin", "3", "2", "1", "0", "1× potion de soins 1× pierre de soins"]
    ]
    assert f"Sur 3 des 6 morts comptées {DERIVED}, le journal ne dit rien" in html
    assert "Trop tôt dans un pull, le journal ne dit pas non plus si elle était revenue." in html


def test_a_night_where_the_log_shows_no_consumable_says_so_and_draws_no_table() -> None:
    html = night_html(a_night())

    assert len(defensives(html)) == 2
    assert f"Sur les 5 morts comptées {DERIVED}, le journal ne dit rien" in html


def test_a_single_death_the_log_says_nothing_of_is_worded_as_one() -> None:
    base = a_night()
    html = night_html(base.model_copy(update={"deaths": base.deaths[:1]}))

    assert f"Sur la seule mort comptée {DERIVED}, le journal ne dit rien" in html


def test_one_death_in_several_the_log_says_nothing_of_keeps_the_plural() -> None:
    base = a_night()
    first, second = base.deaths[:2]
    drunk = tool(first.fight_id, first.order, "healthstone", "pressed", group="consumable")
    html = night_html(base.model_copy(update={"deaths": (first, second), "tools": (drunk,)}))

    assert f"Sur 1 des 2 morts comptées {DERIVED}, le journal ne dit rien" in html


@pytest.mark.parametrize(
    ("tip_id", "said"),
    [
        (
            "tip-h-used",
            "Tous les défensifs qu'il utilise dans les pulls où il meurt avaient déjà servi",
        ),
        ("tip-h-judged", "assez loin du début du pull pour savoir si elle était revenue"),
        ("tip-h-untouched", "au moins un de ses défensifs n'a pas été pressé de tout le pull"),
        ("tip-h-which", "Une mort compte pour chaque défensif qui restait"),
    ],
)
def test_a_column_s_tooltip_says_what_its_rule_does(tip_id: str, said: str) -> None:
    assert said in tip_text(page_html(), tip_id)


@pytest.mark.parametrize(
    ("html", "counted"),
    [
        (falls_html, "la 4e comprise, mais pas la chute qui date un appel."),
        (page_html, "la 4e comprise."),
    ],
)
def test_the_counted_column_says_which_deaths_count_at_the_loss(
    html: Callable[[], str], counted: str
) -> None:
    assert tip_text(html(), "tip-h-counted") == (
        f"Les morts jusqu'à la perte du pull, {counted} "
        "Celles d'après, quand le raid saute, ne comptent pas."
    )


def test_a_death_in_under_a_second_is_not_said_to_leave_no_time_to_react() -> None:
    rule = tip_text(page_html(), "tip-c-under_one")

    assert rule.endswith("70 % d'une vie partis en moins d'1 s.")
    assert "réagir" not in rule


def test_a_defensive_is_left_out_or_untouched_by_the_pulls_where_its_player_dies() -> None:
    text = flat(page_html())

    assert "Un défensif que le joueur n'utilise dans aucun des pulls où il meurt est omis" in text
    assert "le joueur s'en sert dans un autre pull où il meurt" in text


def flat(html: str) -> str:
    return " ".join(visible_text(html).split())


def test_the_method_judges_a_defensive_at_the_death_and_a_press_over_the_run_up() -> None:
    text = visible_text(page_html())
    assert "Chaque défensif est jugé à la mort." in text
    assert (
        f"Utilisé dans les {round(RUN_UP_SECONDS)} secondes qui la précèdent, "
        "il est encore actif au coup fatal, ou terminé avant" in text
    )
    assert "secondes avant la mort" not in text
    assert build_night_page(a_night()).run_up_seconds == round(RUN_UP_SECONDS)


def test_the_method_says_which_cooldowns_are_judged_from_the_pull_s_first_second() -> None:
    """The length is the season's, printed and not typed, and the page says it was measured."""
    given_back = f"{load_raid_cooldowns_given_back():g}"
    html = page_html()

    assert (
        f"ou une recharge de base de moins de {given_back} s qui remonte avant le début du pull, "
        "où un usage aurait pu la vider. Un défensif dont la recharge de base est d'au moins "
        f"{given_back} s est jugé dès la première seconde du pull : le jeu rend ceux-là entre "
        "deux pulls, ce qui est mesuré sur nos journaux de pulls répétés et que le jeu n'écrit "
        "nulle part. Au premier pull sur un boss, ou après un pull de quelques secondes, rien "
        "ne le montre : prêt peut y être faux. Un consommable"
    ) in flat(html)
    assert tip_text(html, "tip-h-unsure") == (
        "Pressé sans que le journal dise s'il tenait encore au coup fatal, ou une recharge de "
        f"base de moins de {given_back} s qui remonte avant le début du pull."
    )


def test_the_method_says_the_killing_blow_alone_makes_a_one_shot() -> None:
    text = visible_text(page_html())
    assert "One-shot : le coup fatal à lui seul" in text
    assert "un seul coup" not in text


def test_the_method_does_not_say_a_slower_death_could_be_avoided() -> None:
    text = visible_text(page_html())
    assert (
        "Ce temps dit à quelle vitesse la mort est venue, pas si elle pouvait être évitée." in text
    )


def test_the_method_names_each_reason_a_death_is_unknown() -> None:
    text = visible_text(page_html())
    assert (
        "La mort ne nomme aucun coup fatal, ou le journal ne porte pas celui "
        "qu'elle nomme, ou il n'a jamais lu la vie du joueur" in text
    )


def test_a_night_with_nothing_to_count_still_renders() -> None:
    html = empty_html()
    assert_self_contained(html)
    assert html.count("Aucune mort comptée.") == 3
    assert "Aucun défensif vu à une mort comptée." in html


def test_a_name_from_another_guild_never_reaches_the_page() -> None:
    html = single_guild_html()

    assert "Emberkin" in html
    assert "Кириллица" not in html


def test_a_pull_lost_at_the_fourth_death_says_so_in_its_row() -> None:
    assert "1:03 (4e mort)" in visible_text(page_html())
    assert "Perdu à 1:03" in tip_text(page_html(), "tip-p1")


def test_a_pull_lost_at_the_call_says_so_in_its_row_and_its_tooltip() -> None:
    html = falls_html()

    assert "3:10 (appel)" in visible_text(html)
    assert "Wipe appelé à 3:10" in tip_text(html, "tip-p5")
    assert "Perdu à" not in tip_text(html, "tip-p5")


def test_the_legend_names_the_fall_on_a_boss_whose_entry_reads_falls() -> None:
    legend = re.search(r'<p class="legend">(.*?)</p>', falls_html(), flags=re.S)

    assert legend is not None
    assert '<i class="sw k-fall"></i>' in legend.group(1)
    assert 'data-tip="tip-c-fall">Chute</span> <b>1</b>' in legend.group(1)


def test_falls_have_a_bar_of_their_own_naming_no_killing_blow() -> None:
    html = falls_html()
    killers = html[html.index('id="tueurs"'):html.index('id="pulls"')]

    assert "Chute, aucun coup fatal nommé" in killers
    assert "Capacité non nommée" in killers


def test_a_fall_names_no_killing_blow_wherever_its_death_is_listed() -> None:
    html = falls_html()

    assert "aucun coup fatal nommé · chute" in tip_text(html, "tip-d5-1")
    assert "2:30 Stonewake : aucun coup fatal nommé (chute)" in tip_text(html, "tip-p5")
    row = html[html.index('<tr data-tip="tip-p5">'):]
    assert '<td data-l="Première mort">2:30 Stonewake</td>' in row
    assert '<td data-l="Tué par">aucun coup fatal nommé</td>' in row


def test_the_note_states_the_call_on_a_boss_whose_entry_reads_falls() -> None:
    called = "à l'appel du wipe ou à la 4e mort d'un joueur, la première des deux"

    assert called in visible_text(falls_html())
    assert called not in visible_text(page_html())


def test_the_method_states_the_fall_and_the_call_with_the_lines_the_code_applies() -> None:
    text = visible_text(falls_html())

    assert "Chute." in text
    assert "dans les 5 secondes qui la précèdent" in text
    assert "au 95e centile des distances du pull à son centre ou au-delà" in text
    assert "Appel du wipe." in text
    assert "au moins 25 % du roster du pull, arrondi au-dessus" in text
    assert "dans les 7,5 secondes avant ou après elle" in text
    assert "de 15 secondes au plus" in text
    assert "un pull est perdu à l'appel quand il vient au plus tard à la 4e mort" in text


def test_the_method_reads_the_lead_from_the_boss_s_entry() -> None:
    rows = falls_rows().model_copy(update={"lead_ms": 12_500})
    text = visible_text(night_html(rows))

    assert "de 12,5 secondes au plus" in text
    assert "de 15 secondes au plus" not in text


def test_the_unknown_item_keeps_its_wording_on_a_boss_whose_entry_reads_falls() -> None:
    assert (
        "La mort ne nomme aucun coup fatal, ou le journal ne porte pas celui "
        "qu'elle nomme, ou il n'a jamais lu la vie du joueur" in visible_text(falls_html())
    )


def test_a_boss_without_an_entry_has_no_fall_and_no_call_on_its_page() -> None:
    text = visible_text(page_html())

    assert "chute" not in text.lower()
    assert "Appel du wipe" not in text
    assert "appel" not in text


def test_the_closing_note_sends_the_reader_to_the_boss_page_for_earlier_nights() -> None:
    text = visible_text(page_html())

    assert "Toutes nos soirées côte à côte" in text and "sont sur la page du boss" in text
    assert "wowperf lab boss" in text


def test_a_spell_s_name_opens_what_it_does_wherever_the_page_draws_it() -> None:
    html = page_html()
    name = (
        '<span class="q" tabindex="0" data-tip="tip-spell-900"><i class="ic i-spell_x"></i>'
        "Venom Bolt</span>"
    )

    killers = html[html.index('id="tueurs"'):html.index('id="pulls"')]
    pulls = html[html.index('id="pulls"'):html.index('id="defensifs"')]
    assert killers.count(name) == 1
    assert pulls.count(name) == 2
    assert " ".join(visible_text(tip_text(html, "tip-spell-900")).split()) == (
        "Venom Bolt · dérivé, sur cette soirée Un trait de venin. Lancé par Ula&#39;tek "
        "Un coup direct prend 40 % d'une vie en médiane, et au moins 56 % une fois sur dix "
        "Blesse aussi sur la durée 5 morts comptées Mécanique mortelle : 1 One-shot : 1 "
        "En moins d'1 s : 2 En plus de 3 s : 1"
    )


def test_a_night_with_no_sentence_and_no_facts_still_opens_what_its_deaths_say() -> None:
    html = night_html(a_night())
    text = " ".join(visible_text(tip_text(html, "tip-spell-900")).split())

    assert text.startswith(
        "Venom Bolt · dérivé, sur cette soirée 5 morts comptées Mécanique mortelle : 1"
    )
    assert "Personne n'a encore écrit de phrase pour ce boss." in flat(html)
    assert "Le reste est lu sur nos pulls, jusqu'à la perte de chacun." in flat(html)
    assert "sur les coups qui prennent quelque chose et dont le journal porte la vie" in flat(html)
    assert "relues le 23/12/2026" in flat(page_html())

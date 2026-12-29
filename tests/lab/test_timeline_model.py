# ABOUTME: The damage timeline's view: its panes, charts, rows, choices, zooms and panels.
# ABOUTME: A night made by hand in, a frozen view out; every figure is worked out in the test.

from typing import Any

import pytest

from tests.lab.test_night_model import death_facts, night_rows, pull_facts
from tests.lab.timeline_nights import (
    DOME,
    HEALER,
    HYMN,
    LISTED,
    MAGE,
    NAMESAKE,
    ROLES,
    TANK,
    button,
    chart,
    only,
    pane,
    panel,
    timeline_of,
    timeline_rows,
)
from wowperf.lab.cooldown_moments import Stage
from wowperf.lab.falls import LabKind
from wowperf.lab.night_model import build_night_page
from wowperf.lab.timeline import Sat, Shown, Struck
from wowperf.lab.timeline_model import build_timeline
from wowperf.lab.timeline_rows import TimelineRows
from wowperf.lab.timeline_view import ButtonRow, Level, TimelineView, Zoom

VIEW = timeline_of()
ALONE = timeline_of(timeline_rows(kills=0))


def rows_of(key: str) -> list[ButtonRow]:
    return [*pane(VIEW, key).reducing, *pane(VIEW, key).healing]


def test_the_views_are_the_night_then_its_pulls_the_longest_first() -> None:
    assert [(each.key, each.label) for each in VIEW.choices] == [
        ("nuit", "Toute la soirée (4 pulls)"), ("f1", "Pull 1, perdu à 0:40"),
        ("f3", "Pull 2, kill à 0:40"), ("f4", "Pull 3, fini à 0:40"),
        ("f5", "Pull 4, fini à 0:02"),
    ]
    assert [each.key for each in VIEW.panes] == ["nuit", "f1", "f3", "f4", "f5"]
    assert [each.end for each in VIEW.panes] == [None, "100.000", "100.000", "100.000", "3.750"]


def test_the_players_are_listed_by_role_and_two_of_one_name_by_their_server() -> None:
    assert [
        (group.label, [(each.key, each.label) for each in group.options]) for group in VIEW.who[1:]
    ] == [
        ("Tanks", [("p11", "Stonewake")]), ("Soigneurs", [("p12", "Bríala")]),
        ("Joueurs de dégâts", [("p13", "Emberkin (Hyjal)")]),
        ("Rôle inconnu", [("p14", "Emberkin (Ysondre)")]),
    ]
    assert [each.key for each in VIEW.who[0].options] == ["raid", "st", "tank", "heal", "dps"]
    assert {each.is_group for each in VIEW.who[0].options} == {True}


def test_a_chart_is_a_tank_s_by_the_role_its_player_had_in_the_pull() -> None:
    rows = timeline_rows()
    swapped = {**rows.ours, ("n1", 3): Sat(40_000, {**ROLES, MAGE: "tank"})}
    view = timeline_of(rows.model_copy(update={"ours": swapped}))

    assert [chart(view, key, f"p{MAGE}").is_tank for key in ("f3", "f1", "nuit")] == [
        True, False, False
    ]
    assert [each.scope for each in pane(view, "nuit").charts if each.is_tank] == [
        "tank", f"p{TANK}"
    ]


def test_a_chart_with_only_words_still_says_it_is_a_tank_s() -> None:
    found = chart(timeline_of(only(timeline_rows(), 1)), "nuit", f"p{TANK}")

    assert found.said is not None and found.is_tank


def test_the_sources_are_two_families_then_each_under_its_own() -> None:
    assert [
        (group.label, [each.label for each in group.options]) for group in VIEW.sources
    ] == [
        ("Familles", ["Tous les coups de zone", "Tous les coups ciblés"]),
        ("Coups de zone", ["Vapors", "Blast"]), ("Coups ciblés", ["Melee"]),
    ]


def test_the_legend_mutes_what_is_there_all_the_time_and_has_the_tanks_apart() -> None:
    assert [(each.name, each.tone, each.is_tank) for each in VIEW.chips] == [
        ("Vapors", 0, False), ("Blast", 1, False),
        ("Vapors", 0, True), ("Blast", 1, True), ("Melee", 2, True),
    ]


def test_a_source_s_panel_says_its_kind_its_share_and_its_sentence() -> None:
    [blast] = [each for each in VIEW.chips if each.name == "Blast" and not each.is_tank]
    found = panel(VIEW, blast.tip_id)

    # 22 blasts of 200 000 in all; 444 seconds of a player at 10 000; 61 strikes of 90 000.
    assert found.title == "Blast"
    assert found.lines == (
        "Coup de zone, 30,7 % des dégâts subis par le raid cette soirée", "Frappe tout le raid.",
    )
    assert found.icon is not None and found.icon.endswith("spell_x.jpg")


def test_a_plain_strike_has_the_sentence_every_boss_shares() -> None:
    [melee] = [each for each in VIEW.chips if each.name == "Melee"]

    assert panel(VIEW, melee.tip_id).lines[1:] == (
        "Les coups de base d'un monstre, au corps à corps.",
    )


def test_what_a_player_does_to_themselves_has_the_sentence_of_their_spell() -> None:
    rows = timeline_rows()
    view = timeline_of(rows.model_copy(update={"spell_ids": {**rows.spell_ids, "Vapors": (HYMN,)}}))
    [vapors] = [each for each in view.chips if each.name == "Vapors" and not each.is_tank]

    assert panel(view, vapors.tip_id).lines[1:] == ("Tu soignes tout le raid.",)


def test_a_blow_is_named_at_its_first_second_and_each_of_its_seconds_marked() -> None:
    assert [(each.text, each.side) for each in VIEW.blows.names] == [("Blast", "50.000")]
    assert VIEW.blow_marks == ("50.000", "57.500")
    assert panel(VIEW, VIEW.blows.names[0].tip_id).lines == (
        "Frappe à 0:20", "Frappe tout le raid.",
    )


def test_with_no_kill_the_blows_are_read_on_our_own_pulls() -> None:
    assert ALONE.kills == 0
    assert ALONE.blow_marks == VIEW.blow_marks
    assert ALONE.kill_lines == ()
    assert {each.kills for one in ALONE.panes for each in one.charts} == {None}
    assert [each.is_ours for each in pane(ALONE, "nuit").spent] == [True]
    assert not [each for each in ALONE.panels if any("kills" in line for line in each.lines)]


def test_the_zoom_has_the_fight_each_group_of_blows_and_each_phase_after_the_first() -> None:
    assert VIEW.zooms == (
        Zoom(from_second=0, to_second=40, label="Tout le combat"),
        Zoom(from_second=2, to_second=37, label="0:20 Blast"),
        Zoom(from_second=29, to_second=40, label="P2 en entier"),
    )


def test_a_phase_fewer_than_three_pulls_reached_has_no_button() -> None:
    view = timeline_of(timeline_rows(phases={1: ((Stage(2), 30_000),), 3: ((Stage(2), 31_000),)}))

    assert [each.label for each in view.zooms] == ["Tout le combat", "0:20 Blast"]
    assert pane(view, "nuit").openings == ()
    assert pane(view, "f1").openings == ("75.000",)


def test_two_groups_of_blows_close_together_share_a_button() -> None:
    rows = timeline_rows(kills=0)
    more = tuple(
        Struck(key, HEALER, "Coil", 30, 900_000, 0) for key in rows.ours if key != ("n1", 5)
    )
    view = timeline_of(rows.model_copy(update={"struck": (*rows.struck, *more)}))

    assert [each.text for each in view.blows.names] == ["Blast", "Coil"]
    assert view.zooms[1] == Zoom(from_second=2, to_second=40, label="0:20 Blast et suite")


def test_the_zoom_on_a_blow_near_the_pull_starts_with_it() -> None:
    rows = timeline_rows(kills=0)
    early = tuple(
        Struck(key, HEALER, "Coil", 5, 900_000, 0) for key in rows.ours if key != ("n1", 5)
    )
    view = timeline_of(rows.model_copy(update={"struck": (*rows.struck, *early)}))

    assert view.zooms[1] == Zoom(from_second=0, to_second=19, label="0:05 Coil")


def test_a_second_s_panel_says_our_mean_the_kills_and_what_makes_it() -> None:
    [strip] = [each for each in chart(VIEW, "nuit", "st").strips if each.second == 20]
    found = panel(VIEW, strip.tip_id)

    # A healer and the player with no role in three pulls, the mage in two: 8 blasts and as many
    # vapours over 3. In a kill, three players take 100 000 and 10 000 each.
    assert found.title == "0:20, Raid sans les tanks"
    assert found.lines == (
        "Nous, en moyenne : 560,0 k/s", "Kills proches : 330,0 k/s", "Blast : 533,3 k/s",
        "Vapors : 26,7 k/s", "3 pulls encore en jeu",
    )


def test_a_player_stands_beside_one_player_of_their_role_in_the_kills() -> None:
    """The kills' two damage dealers take 220 000 between them at 20 s."""
    healer = chart(VIEW, "nuit", f"p{HEALER}")
    mage = chart(VIEW, "f1", f"p{MAGE}")

    assert healer.kills is not None and mage.kills is not None
    assert (healer.kills.scope, healer.kills.scale) == ("heal", "1.00000")
    assert (mage.kills.scope, mage.kills.scale) == ("dps", "0.50000")
    [strip] = [each for each in healer.strips if each.second == 20]
    assert panel(VIEW, strip.tip_id).lines[1] == (
        "Un joueur de ce rôle, chez les kills proches : 110,0 k/s"
    )
    # Vapours alone at the first second: 20 000 for the two of them.
    first = chart(VIEW, "nuit", f"p{MAGE}").strips[0]
    assert panel(VIEW, first.tip_id).lines[1] == (
        "Un joueur de ce rôle, chez les kills proches : 10,0 k/s"
    )


def test_a_player_whose_role_is_unknown_has_no_line_of_the_kills() -> None:
    assert chart(VIEW, "f1", f"p{NAMESAKE}").kills is None


def test_a_night_s_mean_over_too_few_pulls_says_so() -> None:
    view = timeline_of(only(timeline_rows(), 1, 3, 4))

    assert chart(view, "nuit", f"p{HEALER}").said is None
    assert chart(view, "nuit", f"p{MAGE}").said == (
        "Pas de moyenne sur moins de 3 pulls : choisis un pull dans « Vue »."
    )


def test_a_player_who_was_not_in_the_pull_or_was_never_hit_says_so() -> None:
    rows = timeline_rows()
    spared = rows.model_copy(update={
        "struck": tuple(hit for hit in rows.struck if hit.player != HEALER),
    })

    assert chart(VIEW, "f4", f"p{MAGE}").said == "Pas dans ce pull."
    assert chart(VIEW, "f4", "dps").said == "Pas dans ce pull."
    assert chart(timeline_of(spared), "f1", f"p{HEALER}").said == "Aucun dégât subi."


def test_a_pull_shorter_than_a_blow_is_drawn_with_the_second_its_loss_cuts() -> None:
    short = chart(VIEW, "f5", "raid")

    assert [each.second for each in short.strips] == [0, 1]
    assert short.areas
    assert pane(VIEW, "f5").deaths is None


def test_every_pull_shares_the_height_of_a_group_and_a_player_has_their_own() -> None:
    heights = {chart(VIEW, key, "st").height for key in ("f1", "f3", "f4", "f5")}

    # The first pull at 20 s: three players at 210 000, and four percent above.
    assert heights == {655}
    assert chart(VIEW, "f1", f"p{HEALER}").height == 218


def test_a_scope_s_areas_are_its_sources_in_their_colours_then_the_others() -> None:
    rows = timeline_rows()
    small = tuple(Struck(("n1", 1), MAGE, f"Small {n}", 5, 5_000 - n, 0) for n in range(7))
    view = timeline_of(rows.model_copy(update={"struck": (*rows.struck, *small)}))

    raid = chart(view, "f1", "st")
    assert [each.tone for each in raid.areas] == [0, 1, 2, 3, 4, 5, 6, None]
    assert panel(view, raid.areas[-1].tip_id).title == "Autres sources"
    assert [each.tone for each in chart(VIEW, "f1", "st").areas] == [0, 1]
    assert [each.tone for each in chart(VIEW, "f1", f"p{TANK}").areas] == [0, 1, 2]


def test_each_source_and_each_family_is_drawn_alone_too() -> None:
    keys = {each.label: each.key for group in VIEW.sources for each in group.options}

    assert [each.key for each in chart(VIEW, "f1", "raid").alone] == [
        keys["Melee"], keys["Vapors"], keys["Blast"], "zone", "cible",
    ]
    assert {each.key for each in VIEW.kill_lines if each.key.startswith("st-")} == {
        f"st-{keys['Blast']}", f"st-{keys['Vapors']}", "st-zone",
    }


def test_the_panels_of_the_seconds_are_the_raid_s_in_a_pull_and_everyone_s_over_the_night() -> None:
    """Those of each player in each pull would double the page."""
    assert [each.scope for each in pane(VIEW, "f1").charts if each.strips] == ["raid", "st"]
    assert [each.scope for each in pane(VIEW, "nuit").charts if each.strips] == [
        "raid", "st", "tank", "heal", "dps", "p11", "p12", "p13", "p14",
    ]


def test_two_deaths_at_one_instant_lead_each_to_its_own_card() -> None:
    names = pane(VIEW, "f1").deaths
    assert names is not None

    assert [(each.text, each.href, each.scope) for each in names.names] == [
        ("Emberkin (Hyjal)", "#mort-1-1", "p13"), ("Stonewake", "#mort-1-2", "p11"),
        ("Bríala (perte)", "#mort-1-3", "p12"),
    ]
    assert panel(VIEW, names.names[0].tip_id).lines == (
        "Mort à 0:20", "Blast", "Un clic ouvre sa fiche",
    )
    assert panel(VIEW, names.names[1].tip_id).lines[1] == "Capacité non nommée"
    assert panel(VIEW, names.names[2].tip_id).lines[1:3] == ("Chute", "Le pull est perdu ici")


def test_a_death_leads_by_the_page_s_number_of_the_pull_not_the_log_s() -> None:
    names = pane(VIEW, "f3").deaths

    assert names is not None and [each.href for each in names.names] == ["#mort-2-1"]


def test_the_night_s_deaths_are_dots_piled_by_two_seconds() -> None:
    piles = pane(VIEW, "nuit").piles
    assert piles is not None

    assert [(each.left, each.bottom, each.is_loss) for each in piles.dots] == [
        ("52.500", 3, False), ("52.500", 11, False), ("97.500", 3, True), ("52.500", 19, False),
    ]
    assert piles.dots[3].label == "Emberkin (Hyjal), mort à 0:21, pull 2"
    assert piles.height == 32


def test_a_death_draws_a_line_in_its_pull_and_a_mark_on_its_player_s_curve() -> None:
    assert pane(VIEW, "f1").lines == (("p13", "50.000"), ("p11", "50.000"), ("p12", "97.500"))
    assert pane(VIEW, "nuit").lines == ()
    assert [each.left for each in chart(VIEW, "f1", f"p{MAGE}").falls] == ["50.000"]
    assert chart(VIEW, "f3", f"p{TANK}").falls == ()


def test_a_death_of_a_player_the_pulls_do_not_know_keeps_its_link() -> None:
    listed = night_rows(
        pulls=[pull_facts(1, start_s=1_000, length_s=45)],
        deaths=[death_facts(1, 1, 20, player="Кириллица")],
    )
    view = timeline_of(only(timeline_rows(), 1), listed)

    names = pane(view, "f1").deaths
    assert names is not None
    assert [(each.href, each.scope) for each in names.names] == [("#mort-1-1", None)]


def test_a_night_with_no_death_has_no_pile() -> None:
    listed = LISTED.model_copy(update={"deaths": ()})

    view = timeline_of(listed=listed)

    assert pane(view, "nuit").piles is None
    assert pane(view, "f1").deaths is None


def test_a_boss_s_spell_is_drawn_where_three_pulls_saw_it() -> None:
    assert [(each.text, each.side) for each in pane(VIEW, "nuit").casts.names] == [
        ("Blast", "45.000"),
    ]
    assert [(each.text, each.side) for each in pane(VIEW, "f3").casts.names] == [
        ("Blast", "47.500"),
    ]
    assert [each.text for each in pane(VIEW, "f1").casts.names] == ["Blast"]


def test_what_reduces_comes_before_what_heals_and_a_press_has_its_effect_and_its_recharge() -> None:
    [dome, hymn] = rows_of("f1")

    assert (dome.name, dome.player) == ("Grand Dome", "Emberkin (Hyjal)")
    [press] = dome.presses
    assert (press.left, press.effect, press.recharge) == ("12.500", "20.000", "87.500")
    assert panel(VIEW, press.tip_id).lines == (
        "Posé à 0:05", "Effet vu pendant 8,0 s", "Recharge de base : 1 min 30, sans les talents",
    )
    # The first press gives no effect and recharges until the second; the second is cut by the
    # loss.
    assert [(each.effect, each.recharge) for each in hymn.presses] == [
        ("3.000", "70.000"), ("5.000", "5.000"),
    ]
    assert panel(VIEW, hymn.presses[0].tip_id).lines[1] == "Durée de l'effet absente du journal"


def test_a_button_not_pressed_in_the_pull_says_so() -> None:
    [dome, hymn] = rows_of("f3")

    assert (dome.said, hymn.said) == (None, "Pas posé sur ce pull")
    assert hymn.presses == ()
    assert panel(VIEW, hymn.tip_id).lines == (
        "Tu soignes tout le raid.", "Sert à soigner le raid.",
        "Effet vu dans le journal : 8,0 s, en médiane",
        "Recharge de base : 1 min 30, sans les talents",
        "Posé dans 1 pull sur les 4 où sa spécialisation l'a", "Pas posé sur ce pull",
    )


def test_a_row_is_empty_for_a_player_who_was_not_in_the_pull() -> None:
    [dome, _] = rows_of("f4")

    assert dome.said == "Pas dans ce pull"
    assert panel(VIEW, dome.tip_id).lines[-2:] == (
        "Posé dans 2 pulls sur les 3 où sa spécialisation l'a", "Pas dans ce pull",
    )


def test_a_row_is_empty_where_the_player_s_specialisation_lacks_the_button() -> None:
    rows = timeline_rows()
    once = button(HEALER, HYMN, "Long Hymn", {1: [Shown(10_000, None)]}, held=(1,))
    view = timeline_of(rows.model_copy(update={"raid": (once,)}))

    [hymn] = pane(view, "f3").healing

    assert hymn.said == "Pas sa spécialisation sur ce pull"
    assert panel(view, hymn.tip_id).lines[-2:] == (
        "Posé dans 1 pull, le seul où sa spécialisation l'a", "Pas sa spécialisation sur ce pull",
    )


def test_over_the_night_a_button_has_a_mark_for_each_press_and_its_pull() -> None:
    [dome, _] = rows_of("nuit")

    assert dome.said is None
    assert [each.left for each in dome.marks] == ["12.500", "15.000"]
    assert panel(VIEW, dome.marks[1].tip_id).lines == ("Pull 2", "Posé à 0:06")
    assert "Sert à réduire les dégâts du raid." in panel(VIEW, dome.tip_id).lines


def test_each_player_has_the_defensives_of_their_own() -> None:
    own = {each.scope: each for each in pane(VIEW, "f1").own}

    assert set(own) == {"p11", "p12", "p13", "p14"}
    [veil] = own["p13"].rows
    assert panel(VIEW, veil.presses[0].tip_id).lines[:2] == (
        "Posé avant le pull", "Effet vu jusqu'à 0:06",
    )
    # Its length counts from the pull's start, so it is no length of the effect.
    assert panel(VIEW, veil.tip_id).lines == (
        "Recharge de base : 1 min 30, sans les talents",
        "Posé dans 1 pull sur les 3 où sa spécialisation l'a",
    )
    assert own["p12"].rows == ()


def test_the_raid_cooldowns_a_pull_are_on_one_scale_with_the_kills() -> None:
    [ours, theirs] = pane(VIEW, "nuit").spent

    # One press in the step from 21 s in each kill is the most; our three pulls that saw them
    # each press one of three.
    assert [(each.left, each.height) for each in theirs.bars] == [("52.500", "100.0")]
    assert [(each.left, each.height) for each in ours.bars] == [
        ("7.500", "33.3"), ("15.000", "33.3"), ("22.500", "33.3"),
        ("90.000", "33.3"),
    ]
    assert panel(VIEW, theirs.bars[0].tip_id).title == "Kills proches, 0:21 à 0:24"
    assert panel(VIEW, ours.bars[0].tip_id).lines == (
        "0,33 cooldown de raid par pull, sur 3 pulls",
    )
    assert pane(VIEW, "f1").spent == ()


def test_the_axis_has_a_mark_every_five_seconds_of_three_ranks() -> None:
    assert [(each.clock, each.rank) for each in VIEW.ticks] == [
        ("0:00", 0), ("0:05", 2), ("0:10", 1), ("0:15", 2), ("0:20", 1), ("0:25", 2),
        ("0:30", 0), ("0:35", 2),
    ]


def test_a_panel_is_written_once_whatever_names_it() -> None:
    texts = [(each.title, each.icon, each.lines) for each in VIEW.panels]

    assert len(texts) == len(set(texts))


@pytest.mark.parametrize("rows", [timeline_rows(raid=(), own=(), our_presses={}), timeline_rows(
    kills=0, struck=(), casts={}, phases={}, spell_ids={}, icons={},
)], ids=["nothing pressed", "nothing hit"])
def test_a_night_with_nothing_to_draw_of_a_kind_is_built(rows: object) -> None:
    view = timeline_of(rows)  # type: ignore[arg-type]

    assert len(view.panes) == 5


def test_a_night_with_no_rows_has_no_timeline() -> None:
    assert build_timeline(
        None, build_night_page(LISTED), LISTED.deaths, frozenset(), {}
    ) is None


def test_a_press_after_the_axis_s_end_is_never_wider_than_the_pull() -> None:
    rows = timeline_rows()
    late = rows.raid[0].model_copy(update={"shown": {5: (Shown(1_400, 30_000),)}})
    view = timeline_of(rows.model_copy(update={"raid": (late,)}))

    [press] = pane(view, "f5").healing[0].presses
    assert (press.left, press.effect, press.recharge) == ("3.500", "0.250", "0.250")


def more_hits(rows: TimelineRows, *hits: Struck) -> TimelineRows:
    return rows.model_copy(update={"struck": (*rows.struck, *hits)})


def heavier_kills() -> TimelineRows:
    rows = timeline_rows()
    return rows.model_copy(update={"kills_struck": tuple(
        hit._replace(amount=10 * hit.amount) for hit in rows.kills_struck
    )})


def test_a_player_s_seconds_count_the_pulls_with_them() -> None:
    [strip] = [each for each in chart(VIEW, "nuit", f"p{HEALER}").strips if each.second == 20]

    assert panel(VIEW, strip.tip_id).lines[-1] == "3 pulls encore en jeu avec ce joueur"


def test_a_spell_of_the_night_is_a_median_and_one_of_a_pull_is_not() -> None:
    [night], [first] = pane(VIEW, "nuit").casts.names, pane(VIEW, "f3").casts.names

    assert panel(VIEW, night.tip_id).lines[0] == "Lancé à 0:18, en médiane"
    assert panel(VIEW, first.tip_id).lines[0] == "Lancé à 0:19"


@pytest.mark.parametrize(("healing", "written"), [
    ((1, 1, 1), "1 cooldown"), ((3, 1, 1), "1,67 cooldown"), ((2, 2, 2), "2 cooldowns"),
])
def test_cooldowns_take_their_plural_from_two_on(
    healing: tuple[int, ...], written: str
) -> None:
    presses = {("n1", fight): (10_000,) * n for fight, n in zip((1, 3, 4), healing, strict=True)}
    view = timeline_of(timeline_rows(our_presses=presses))

    [ours, _] = pane(view, "nuit").spent
    [bar] = ours.bars

    assert panel(view, bar.tip_id).lines == (f"{written} de raid par pull, sur 3 pulls",)


def test_a_phase_the_fight_comes_back_to_has_its_own_opening_and_button() -> None:
    opened = ((Stage(2), 10_000), (Stage(1, 2), 20_000), (Stage(2, 2), 30_000))
    view = timeline_of(timeline_rows(phases={1: opened, 3: opened, 4: opened}))

    assert view.zooms[-3:] == (
        Zoom(from_second=8, to_second=20, label="P2 en entier"),
        Zoom(from_second=18, to_second=30, label="P1, 2e passage en entier"),
        Zoom(from_second=28, to_second=40, label="P2, 2e passage en entier"),
    )


def test_the_night_has_the_median_opening_of_each_phase() -> None:
    assert pane(VIEW, "nuit").openings == ("77.500",)


def test_in_a_pull_a_player_has_the_role_they_had_in_it() -> None:
    rows = timeline_rows()
    swapped = {
        **rows.ours, ("n1", 1): Sat(40_000, {**rows.ours["n1", 1].roles, MAGE: "tank",
                                             NAMESAKE: "healer"}),
    }
    view = timeline_of(more_hits(
        rows.model_copy(update={"ours": swapped}), Struck(("n1", 1), MAGE, "Melee", 1, 50_000, 0),
    ))

    tanking, healing = chart(view, "f1", f"p{MAGE}"), chart(view, "f1", f"p{NAMESAKE}")

    assert tanking.kills is not None and tanking.kills.scope == "tank"
    assert [each.tone for each in tanking.areas] == [0, 1, 2]
    assert healing.kills is not None and healing.kills.scope == "heal"
    night = chart(view, "nuit", f"p{MAGE}").kills
    assert night is not None and night.scope == "dps"


def test_the_mark_of_a_press_with_no_effect_is_cut_at_the_loss() -> None:
    late = button(HEALER, HYMN, "Long Hymn", {1: [Shown(39_500, None)]})
    view = timeline_of(timeline_rows(raid=(late,)))

    [press] = pane(view, "f1").healing[0].presses

    assert press.effect == "1.250"


def test_rows_of_one_kind_are_in_the_order_of_their_first_press() -> None:
    raid = (
        button(HEALER, HYMN, "Long Hymn", {1: [Shown(20_000, None)]}),
        button(HEALER, 6, "Zeal", {1: [Shown(5_000, None)]}),
    )
    view = timeline_of(timeline_rows(raid=raid))

    assert [each.name for each in pane(view, "nuit").healing] == ["Zeal", "Long Hymn"]


def test_blows_are_where_the_kills_are_struck_hard_whatever_strikes_us() -> None:
    rows = timeline_rows()
    ours = [Struck(key, HEALER, "Coil", 30, 900_000, 0) for key in rows.ours]
    theirs = tuple(Struck(key, 22, "Coil", 30, 900_000, 0) for key in rows.kills)

    alone = timeline_of(more_hits(rows, *ours))
    both = timeline_of(rows.model_copy(update={"kills_struck": (*rows.kills_struck, *theirs)}))

    assert alone.blow_marks == ("50.000", "57.500")
    assert both.blow_marks == ("50.000", "57.500", "75.000")


def test_the_other_sources_stand_on_those_drawn_under_them() -> None:
    small = tuple(Struck(("n1", 1), MAGE, f"Small {n}", 5, 5_000 - n, 0) for n in range(7))
    view = timeline_of(more_hits(timeline_rows(), *small))

    # 30 000 of vapours and five small sources under them, then 9 989 of the two left.
    assert chart(view, "f1", "st").areas[-1].path == "M5 55V65H6V55H5z"


def test_a_source_alone_and_a_family_have_their_own_shapes() -> None:
    keys = {each.label: each.key for group in VIEW.sources for each in group.options}
    alone = {each.key: each.path for each in chart(VIEW, "f1", "st").alone}

    assert alone[keys["Blast"]] == "M20 0V600H21V0zM23 0V600H24V0z"
    assert alone["zone"].startswith("M0 0V30H1V30H2")
    assert "V630H21V30H22" in alone["zone"]


def test_the_lines_of_the_kills_are_their_total_and_each_source_s() -> None:
    keys = {each.label: each.key for group in VIEW.sources for each in group.options}
    lines = {each.key: each.path for each in VIEW.kill_lines}

    assert lines["st"].startswith("M0 30H1L1 30H2")
    assert lines[f"st-{keys['Blast']}"].startswith("M0 0H1L1 0H2")
    assert "L20 300H21" in lines[f"st-{keys['Blast']}"]


def test_a_line_of_the_scale_stands_at_its_height() -> None:
    assert chart(VIEW, "f1", "st").levels[1] == Level(bottom="30.53", text="200,0 k/s")


def test_the_night_marks_where_each_pull_was_lost() -> None:
    losses = pane(VIEW, "nuit").losses

    assert [each.left for each in losses] == ["100.000", "100.000", "100.000", "3.750"]
    assert panel(VIEW, losses[1].tip_id).title == "Pull 2"
    assert panel(VIEW, losses[1].tip_id).lines == ("Lu jusqu'à 0:40",)
    assert pane(VIEW, "f1").losses == ()


def test_a_name_with_no_room_on_the_right_is_written_on_the_left() -> None:
    names = pane(VIEW, "f1").deaths
    assert names is not None

    assert (names.names[2].is_flipped, names.names[2].side) == (True, "2.500")
    assert not names.names[0].is_flipped


def test_a_chart_is_as_high_as_the_line_of_the_kills_beside_it() -> None:
    """Each kill's three players take 1,1 M at 20 s: a healer is one of them, and two damage
    dealers share two."""
    view = timeline_of(heavier_kills())

    assert chart(view, "f1", "st").height == 3432
    assert chart(view, "f1", f"p{HEALER}").height == 1144
    assert chart(view, "f1", f"p{MAGE}").height == 1144


def test_a_second_the_kills_do_not_reach_has_no_figure_of_theirs() -> None:
    rows = timeline_rows()
    short = {key: Sat(10_000, sat.roles) for key, sat in rows.kills.items()}
    view = timeline_of(rows.model_copy(update={"kills": short}))

    [strip] = [each for each in chart(view, "nuit", "st").strips if each.second == 20]

    assert not [line for line in panel(view, strip.tip_id).lines if line.startswith("Kills")]


def test_a_second_of_a_pull_says_what_was_taken_in_it() -> None:
    [strip] = [each for each in chart(VIEW, "f1", "st").strips if each.second == 20]

    assert panel(VIEW, strip.tip_id).lines == (
        "Dégâts subis : 630,0 k/s", "Kills proches : 330,0 k/s", "Blast : 600,0 k/s",
        "Vapors : 30,0 k/s",
    )


def test_a_source_that_took_nothing_in_a_second_is_not_named_in_it() -> None:
    [strip] = [each for each in chart(VIEW, "nuit", "tank").strips if each.second == 1]

    assert panel(VIEW, strip.tip_id).lines == (
        "Nous, en moyenne : 10,0 k/s", "Kills proches : 10,0 k/s", "Vapors : 10,0 k/s",
        "3 pulls encore en jeu",
    )


def test_a_second_names_four_sources_at_most() -> None:
    rows = timeline_rows()
    small = [
        Struck(key, HEALER, f"Small {n}", 5, 5_000 - n, 0)
        for key in rows.ours if key != ("n1", 5) for n in range(5)
    ]
    view = timeline_of(more_hits(rows, *small))

    [strip] = [each for each in chart(view, "nuit", "st").strips if each.second == 5]

    assert [line.split(" : ")[0] for line in panel(view, strip.tip_id).lines] == [
        "Nous, en moyenne", "Kills proches", "Vapors", "Small 0", "Small 1", "Small 2",
        "3 pulls encore en jeu",
    ]


def test_a_dot_has_its_player_and_its_panel_says_the_pull() -> None:
    piles = pane(VIEW, "nuit").piles
    assert piles is not None

    assert [each.scope for each in piles.dots] == ["p13", "p11", "p12", "p13"]
    found = panel(VIEW, piles.dots[0].tip_id)
    assert (found.title, found.lines) == (
        "Emberkin (Hyjal)", ("Mort à 0:20, pull 1", "Blast", "Un clic ouvre sa fiche"),
    )


def test_a_curve_has_a_mark_for_a_fall_in_a_pull_and_none_over_the_night() -> None:
    [fall] = chart(VIEW, "f1", f"p{MAGE}").falls

    assert (panel(VIEW, fall.tip_id).title, panel(VIEW, fall.tip_id).lines) == (
        "0:20", ("Mort de ce joueur",),
    )
    assert chart(VIEW, "nuit", f"p{MAGE}").falls == ()


def test_a_dot_at_the_loss_stays_on_the_axis() -> None:
    listed = night_rows(
        pulls=[pull_facts(1, start_s=1_000, length_s=45)], deaths=[death_facts(1, 1, 40)],
    )
    piles = pane(timeline_of(only(timeline_rows(), 1), listed), "nuit").piles

    assert piles is not None and [each.left for each in piles.dots] == ["100.000"]
    assert VIEW.blow_width == "2.500"


def test_a_button_two_players_held_in_different_pulls_has_a_row_for_each() -> None:
    """One dome, from the first player in pull 1 and from the other in pull 2 of the night."""
    rows = timeline_rows()
    view = timeline_of(rows.model_copy(update={"raid": (
        button(MAGE, DOME, "Grand Dome", {1: [Shown(5_000, 8_000)]}, held=(1,)),
        button(NAMESAKE, DOME, "Grand Dome", {3: [Shown(6_000, 8_000)]}, held=(3,)),
    )}))

    def said(key: str) -> dict[str, str | None]:
        return {each.player: each.said for each in pane(view, key).reducing}

    first, other = "Emberkin (Hyjal)", "Emberkin (Ysondre)"
    assert said("f1") == {first: None, other: "Pas sa spécialisation sur ce pull"}
    assert said("f3") == {first: "Pas sa spécialisation sur ce pull", other: None}
    assert [(each.player, len(each.marks)) for each in pane(view, "nuit").reducing] == [
        (first, 1), (other, 1)
    ]
    for row in pane(view, "nuit").reducing:
        assert panel(view, row.tip_id).lines[-1] == (
            "Posé dans 1 pull, le seul où sa spécialisation l'a"
        )


def test_a_player_whose_role_one_pull_lacks_stands_beside_no_kill_in_that_pull_alone() -> None:
    rows = timeline_rows()
    unsaid = {**rows.ours, ("n1", 3): Sat(40_000, {**ROLES, MAGE: None})}
    view = timeline_of(rows.model_copy(update={"ours": unsaid}))

    assert [chart(view, key, f"p{MAGE}").kills is None for key in ("f3", "f1", "nuit")] == [
        True, False, False
    ]
    # They count for no role there, and are still in the raid without its tanks.
    assert chart(view, "f3", "dps").said == "Pas dans ce pull."
    assert chart(view, "f1", "dps").said is None
    assert chart(view, "f3", "st").said is None


def test_a_card_leads_to_its_pull_its_player_and_the_seconds_around_its_death() -> None:
    late = only(timeline_rows(), 1, 3).model_copy(
        update={"ours": {("n1", 1): Sat(100_000, ROLES), ("n1", 3): Sat(40_000, ROLES)}}
    )
    deaths = [
        death_facts(1, 1, 60, player="Emberkin"), death_facts(1, 2, 95, player="Кириллица"),
        death_facts(3, 1, 5, player="Stonewake"), death_facts(4, 1, 5, player="Bríala"),
    ]
    listed = LISTED.model_copy(update={"deaths": tuple(deaths)})

    found = timeline_of(late, listed).spots

    assert {
        key: (each.pane, each.scope, each.from_second, each.to_second)
        for key, each in found.items()
    } == {
        "1-1": ("f1", f"p{MAGE}", 30, 70),
        # Nobody the timeline lists: the scope the page opens on. The fight ends at 1:40.
        "1-2": ("f1", "st", 65, 100),
        "2-1": ("f3", f"p{TANK}", 0, 15),
    }


def test_what_kills_most_has_a_colour_though_seven_sources_weigh_more() -> None:
    rows = timeline_rows()
    heavy = tuple(
        Struck(("n1", 1), MAGE, name, 3, 5_000_000 - at, 0)
        for at, name in enumerate(("Coil", "Rage", "Slam", "Vein", "Wave", "Bite", "Claw"))
    )
    struck = (*rows.struck, *heavy, Struck(("n1", 1), MAGE, "Speck", 3, 1, 0))
    deaths = [death_facts(1, order, 20, player="Emberkin", ability="Speck") for order in (1, 2)]
    # A fall names no source, whatever the row says.
    deaths += [
        death_facts(1, order, 20, LabKind.FALL, player="Emberkin", ability="Claw")
        for order in (3, 4, 5)
    ]
    listed = LISTED.model_copy(update={"deaths": tuple(deaths)})

    view = timeline_of(rows.model_copy(update={"struck": struck}), listed)

    assert [each.name for each in view.chips if not each.is_tank] == [
        "Coil", "Rage", "Slam", "Vein", "Wave", "Speck"
    ]


CHEAT = 86949


def cheating(**changes: Any) -> TimelineView:
    """A night where a talent kept the mage alive once in pull 1 and is not taken in pull 5."""
    shield = button(
        MAGE, CHEAT, "Cauterize", {1: [Shown(12_000, 6_000)]}, held=(1, 3), is_raid=False
    ).model_copy(update={"is_cheat": True, **changes})
    return timeline_of(timeline_rows(own=(shield,)))


def his_row(view: TimelineView, key: str) -> ButtonRow:
    [rows] = [each.rows for each in pane(view, key).own if each.scope == "p13"]
    [row] = rows
    return row


def test_a_cheat_death_is_a_row_of_its_player_s_that_triggered_and_was_not_pressed() -> None:
    view = cheating()
    row = his_row(view, "f1")

    assert panel(view, row.presses[0].tip_id).lines == (
        "Déclenché à 0:12", "Effet vu pendant 6,0 s",
        "Recharge de base : 1 min 30, sans les talents",
    )
    assert panel(view, row.tip_id).lines[-1] == (
        "Déclenché avant la perte dans 1 pull sur les 2 où le talent est pris"
    )
    [mark] = his_row(view, "nuit").marks
    assert panel(view, mark.tip_id).lines == ("Pull 1", "Déclenché à 0:12")
    assert not [
        line for each in view.panels if each.title.startswith("Cauterize") for line in each.lines
        if "Posé" in line
    ]


def test_an_empty_row_of_a_cheat_death_says_why() -> None:
    view = cheating()
    unread = cheating(unread=frozenset({3, 5}))
    untold = cheating(untold=frozenset({3, 5}))
    later = cheating(shown={3: (Shown(12_000, 6_000),)})

    # Pull 3 is a kill and pull 1 is lost, past which nothing is drawn.
    assert his_row(view, "f3").said == "Pas déclenché sur ce pull"
    assert his_row(later, "f1").said == "Pas déclenché avant la perte"
    assert his_row(view, "f5").said == "Talent pas pris sur ce pull"
    assert his_row(view, "f4").said == "Pas dans ce pull"
    assert his_row(unread, "f3").said == "Cheat death pas lus sur ce pull"
    assert his_row(untold, "f5").said == "Talents absents du journal sur ce pull"


def test_a_cheat_death_that_never_triggered_that_night_says_so_and_whether_it_was_taken() -> None:
    quiet = cheating(shown={})
    untaken = cheating(shown={}, held=frozenset())
    partly = cheating(shown={}, held=frozenset(), unread=frozenset({3}))
    unknown = cheating(
        shown={}, held=frozenset(), unread=frozenset({1, 3}), untold=frozenset({5})
    )

    assert his_row(quiet, "nuit").said == "Jamais déclenché avant la perte"
    assert his_row(untaken, "nuit").said == "Talent pas pris de la soirée"
    assert his_row(partly, "nuit").said == "Talent pas pris, sur les pulls où on le sait"
    assert his_row(unknown, "nuit").said == "On ne sait pas si le talent est pris"
    assert his_row(cheating(), "nuit").said is None
    assert his_row(untaken, "f1").said == "Talent pas pris sur ce pull"
    assert panel(quiet, his_row(quiet, "nuit").tip_id).lines[-1] == (
        "Jamais déclenché avant la perte, sur les 2 pulls où le talent est pris"
    )
    assert panel(untaken, his_row(untaken, "nuit").tip_id).lines[-1] == (
        "Talent pas pris de la soirée"
    )


def test_a_cheat_death_of_a_pull_played_in_another_specialisation_is_not_said_untaken() -> None:
    view = cheating(shown={}, held=frozenset({1, 3}), off_spec=frozenset({5}))

    assert his_row(view, "f5").said == "Pas sa spécialisation sur ce pull"
    assert his_row(view, "nuit").said == "Jamais déclenché avant la perte"
    untaken = cheating(shown={}, held=frozenset(), off_spec=frozenset({5}))
    assert his_row(untaken, "nuit").said == "Talent pas pris de la soirée"


def test_a_row_that_never_triggered_comes_after_those_that_were_pressed() -> None:
    quiet = button(MAGE, CHEAT, "Cauterize", {}, held=(1, 3), is_raid=False).model_copy(
        update={"is_cheat": True}
    )
    view = timeline_of(timeline_rows(own=(quiet, *timeline_rows().own)))

    [rows] = [each.rows for each in pane(view, "nuit").own if each.scope == "p13"]
    assert [each.name for each in rows] == ["Pale Veil", "Cauterize"]

# ABOUTME: Writing a night page with its opening: the measures file, tonight's note, last night's.
# ABOUTME: From a lab database and a notes directory, as the command finds them.

import json
import re
from html import unescape
from pathlib import Path
from typing import Any

import pytest

from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.lab.rows import (
    ENCOUNTER,
    PULL_MS,
    buff_band,
    death,
    fight,
    player,
    put,
    reach,
    taken,
    upkeep,
    window,
)
from tests.lab.test_cooldowns_page import rows
from tests.lab.test_night_measures import DAY, NIGHTS, our_nights, their_kills
from tests.lab.test_night_page import tip_text, visible_text
from tests.lab.test_opening_page import headings, rows_of
from wowperf.adapters.config.toml import load_consumables
from wowperf.lab.cooldown_plan import PlanError
from wowperf.lab.night import NightPageFile, read_key_figures, write_night_page
from wowperf.lab.notes import NoteError, NoteStatus
from wowperf.lab.prepull import combat_potions
from wowperf.lab.store import connect

RALLY = 97462
"""Rallying Cry, which the core lists for a warrior, and which reduces in the lab's eyes."""
LOSS = '''
[[work]]
title = "Tenir plus longtemps"
why = "On perd à {pull.loss}."
measure = "pull.loss"
'''
BOLT = '''
[[work]]
title = "Le venin en P2"
why = "Il tue."
measure = "death.2.900"
'''
WALL = '''
[[work]]
title = "Un défensif au pic"
why = "On n'en a pas."
measure = "ready.2.900"
'''


@pytest.fixture
def lab(tmp_path: Path) -> Path:
    """A data directory whose database holds our four nights and three kills near them."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        our_nights(con)
        their_kills(con)
    finally:
        con.close()
    return tmp_path


def test_the_potion_before_the_pull_is_on_the_page_and_a_note_can_follow_it(lab: Path) -> None:
    """One of the night's two pulls starts with a potion on, and neither of the night before's:
    the block, the measures' file and the note read one figure."""
    potion = min(combat_potions(load_consumables()))
    con = connect(lab / "lab.duckdb")
    put(con, "upkeep_pulls", *(
        upkeep(n, report_code=code) for code in ("n3", "n4") for n in (1, 2)
    ))
    put(con, "buff_bands", buff_band(1, 11, 11, potion, 0, 25_000, report_code="n4"))
    con.close()
    work = '[[work]]\ntitle = "Les potions"\nwhy = "{prepull.damage} au départ."\n'
    write_note(lab, "n3", work=work + 'measure = "prepull.damage"\n')
    write_note(lab, "n4", work=work)

    written = write(lab)

    html = html_of(written)
    assert measures_of(written)["prepull.damage"]["nights"] == [None, "0,0 %", "50,0 %"]
    assert "50,0 % au départ." in " ".join(visible_text(html).split())
    assert 'id="prepull"' in html
    assert_every_tooltip_is_named(html)


def write_note(lab: Path, night: str, status: str = "validated", work: str = LOSS) -> Path:
    path = lab / "notes" / f"{night}-{ENCOUNTER}.toml"
    path.parent.mkdir(exist_ok=True)
    path.write_text(
        f'status = "{status}"\nheadline = "La soirée {night[0]}"\nsummary = "On tient."\n{work}',
        encoding="utf-8",
    )
    return path


def write(lab: Path, night: str = "n4") -> NightPageFile:
    return write_night_page(lab / "lab.duckdb", night, None, lab / "out")


def html_of(written: NightPageFile) -> str:
    return written.path.read_text(encoding="utf-8")


def test_a_boss_s_spell_and_a_defensive_named_in_a_point_open_their_sentence(lab: Path) -> None:
    con = connect(lab / "lab.duckdb")
    put(con, "abilities", *(
        {"report_code": "n4", "ability_id": ability_id, "name": name, "icon": None}
        for ability_id, name in ((1292403, "Caustic Waves"), (22812, "Barkskin"))
    ))
    con.close()
    write_note(lab, "n3", work='[[work]]\ntitle = "Les Caustic Waves"\nwhy = "-"\n')
    write_note(lab, "n4", work='[[work]]\ntitle = "Se couvrir"\nwhy = "Barkskin, un Viper."\n')

    html = html_of(write(lab))

    assert_self_contained(html)
    assert_every_tooltip_is_named(html)
    assert 'data-tip="tip-nom-sort-1292403">Caustic Waves</span>' in html
    assert 'data-tip="tip-nom-sort-22812">Barkskin</span>' in html
    assert 'data-tip="tip-nom-monstre-261915">Viper</span>' in html
    assert "Vagues de poison" in tip_text(html, "tip-nom-sort-1292403")


def test_the_measures_are_written_beside_the_page_and_name_no_one(lab: Path) -> None:
    written = write(lab)

    assert written.measures == lab / "out" / f"n4-{ENCOUNTER}.measures.json"
    text = written.measures.read_text(encoding="utf-8")
    found = json.loads(text)
    assert [night["report"] for night in found["nights"]] == ["n2", "n3", "n4"]
    assert found["kills"] == 3
    assert "Emberkin" not in text and "Кириллица" not in text and "k1" not in text


def test_the_abilities_the_page_measures_are_read_for_their_contacts(lab: Path) -> None:
    """Asked by last night's note, one ability is measured: we were hit twice by it in Stage
    Two, over two pulls of 80 s, for one death, and the kills never were there."""
    write_note(lab, "n3", work=BOLT)
    con = connect(lab / "lab.duckdb")
    try:
        put(
            con, "damage_taken",
            taken(1, 1, 119_000, 11, 5_000, report_code="n4"),
            taken(2, 1, 130_000, 11, 5_000, report_code="n4"),
        )
    finally:
        con.close()

    written = write(lab)

    [line] = json.loads(written.measures.read_text(encoding="utf-8"))["contacts"]
    assert (line["measure"], line["ability"], line["phase"], line["pulls"]) == (
        "death.2.900", "Venom Bolt", "P2", 2
    )
    assert (line["contacts"], line["deaths"]) == ("7,5", "50,0")
    assert (line["kills_contacts"], line["kills_deaths"], line["marked"]) == (None, None, False)
    html = html_of(written)
    assert_self_contained(html)
    # The glossary's tooltip follows the ability onto its line, and onto its block's title.
    table, block = html.split('id="contacts"')[1].split("</section>")[0].split("<details", 1)
    assert 'data-tip="tip-spell-900"' in table
    assert re.search(r'data-tip="tip-spell-900">.*Venom Bolt</span>, P2</summary>', block)
    assert "Кириллица" not in html


def a_blow(report_code: str, pull: int) -> dict[str, object]:
    """One blow of the measured ability on the pull's one player, heavy enough to be a peak."""
    return taken(
        pull, 50, 119_000, 11, 5_000, report_code=report_code, unmitigated_amount=9_000,
        resource_actor=2, hit_points=5_000, max_hit_points=10_000,
    )


def peaks_at_the_wall(lab: Path, reports: tuple[str, ...] = ("n3", "n4")) -> None:
    """Each pull of the reports takes one blow of the measured ability, on its one player."""
    con = connect(lab / "lab.duckdb")
    try:
        put(con, "damage_taken", *(a_blow(code, n) for code in reports for n in (1, 2)))
    finally:
        con.close()


def test_a_peak_a_note_follows_is_on_the_page_in_the_file_and_among_what_was_worked_on(
    lab: Path,
) -> None:
    peaks_at_the_wall(lab)
    write_note(lab, "n3", work=WALL)

    written = write(lab)

    found = json.loads(written.measures.read_text(encoding="utf-8"))
    [line] = [each for each in found["measures"] if each["key"] == "ready.2.900"]
    assert (line["label"], line["nights"], line["better"], line["badge"]) == (
        "Défensif actif au pic de Venom Bolt, en P2", [None, "0,0 %", "0,0 %"], "higher", "derived"
    )
    html = html_of(written)
    assert_self_contained(html)
    section = html.split('id="pics"')[1].split("</section>")[0]
    assert "Emberkin" in section and "Кириллица" not in html
    # Two pulls would not make a block by themselves: the note asks for it. The first of them
    # lost its player a second after the blow, and the cell leads to that death's card.
    assert re.search(r'<a class="pd" href="#mort-1-1">mort</a>', section)
    assert 'id="mort-1-1"' in html
    assert rows_of(html, "suivi")[1].startswith(
        "Un défensif au pic Défensif actif au pic de Venom Bolt, en P2"
    )


def test_a_peak_nothing_keeps_has_no_section_and_no_measure(lab: Path) -> None:
    """Two pulls took the blow, and an ability needs three. Its deaths are measured, since last
    night's note follows them: the method can say why there is no peak."""
    peaks_at_the_wall(lab)
    write_note(lab, "n3", work=BOLT)

    written = write(lab)

    assert "ready." not in written.measures.read_text(encoding="utf-8")
    html = html_of(written)
    assert 'id="pics"' not in html
    assert "la page n'a pas de bloc « Prêts au pic ? »" in " ".join(visible_text(html).split())


def test_a_night_that_is_over_has_its_timeline_and_one_being_followed_has_not(lab: Path) -> None:
    over = html_of(write(lab))
    followed = html_of(
        write_night_page(lab / "lab.duckdb", "n4", None, lab / "out", is_over=False)
    )

    assert '<div id="la-frise">' in over and 'href="#la-frise"' in over
    assert 'data-pane="nuit"' in over and "Trait des kills" in over
    assert_self_contained(over)
    assert_every_tooltip_is_named(over)
    assert '<div id="la-frise">' not in followed
    assert_self_contained(followed, followed=True)


def test_a_defensive_on_the_timeline_opens_its_sentence(lab: Path) -> None:
    con = connect(lab / "lab.duckdb")
    put(con, "casts", {
        "report_code": "n4", "fight_id": 1, "seq": 1, "ts": PULL_MS + 5_000,
        "event_type": "cast", "source_id": 11, "ability_id": 11426,
    })
    con.close()

    html = html_of(write(lab))

    named = set(re.findall(r'class="fr-label"[^>]*data-tip="([^"]+)">.*? Ice Barrier<', html))
    assert named and all("Un bouclier qui absorbe" in tip_text(html, each) for each in named)


def test_the_timeline_is_fed_the_sentences_the_reductions_and_the_phases_of_the_page(
    lab: Path,
) -> None:
    """A third pull of the night reaches Stage Two, so that the phase has its zoom."""
    con = connect(lab / "lab.duckdb")
    try:
        put(con, "fights", fight(3, report_code="n4", report_start_ms=DAY * 4))
        put(con, "pull_reach", reach(3, "lost", 180_000, 2, report_code="n4"))
        put(
            con, "phase_windows",
            window(3, 0, 1, 0, 100_000, report_code="n4"),
            window(3, 1, 2, 100_000, 240_000, report_code="n4"),
        )
        put(con, "players", player(3, 11, "Emberkin", report_code="n4"))
        con.execute("UPDATE players SET class_name = 'Warrior', spec = 'Fury'")
        put(con, "casts", {
            "report_code": "n4", "fight_id": 1, "seq": 900, "ts": PULL_MS + 5_000,
            "event_type": "cast", "source_id": 11, "ability_id": RALLY,
        })
        put(con, "abilities", {
            "report_code": "n4", "ability_id": 1292403, "name": "Caustic Waves", "icon": None,
        })
        put(
            con, "damage_taken",
            taken(1, 60, 5_000, 11, 5_000, report_code="n4", ability_id=1292403),
        )
    finally:
        con.close()

    html = html_of(write(lab))

    timeline = html.split('<div id="la-frise">')[1]
    assert ">P2 en entier</button>" in timeline
    panels = dict(re.findall(r'<div class="tipc" id="(fr-t\d+)"[^>]*>(.*?)</div>', html, re.S))
    rally = set(re.findall(
        r'class="fr-label"[^>]*data-tip="([^"]+)">(?:(?!fr-label).)*? Rallying Cry<', html
    ))
    # What the button does, from the file of the players' spells, then what it is for.
    assert rally and all("Donne un moment de la vie en plus au raid" in panels[t] for t in rally)
    assert all("Sert à réduire les dégâts du raid." in panels[t] for t in rally)
    # What the boss's spell does, from the boss's file.
    assert any("Vagues de poison" in said for said in panels.values())


def test_while_a_night_is_followed_the_peaks_are_drawn_and_their_measure_not_judged(
    lab: Path,
) -> None:
    peaks_at_the_wall(lab)
    write_note(lab, "n3", work=WALL)

    html = html_of(
        write_night_page(lab / "lab.duckdb", "n4", None, lab / "out", is_over=False)
    )

    assert 'id="pics"' in html
    tip = visible_text(tip_text(html, "tip-m-ready-2-900"))
    assert "0 %" in tip and "tirage" not in tip
    assert_self_contained(html, followed=True)


@pytest.mark.parametrize("is_over", [True, False], ids=["over", "followed"])
def test_a_peak_no_pull_of_tonight_reached_is_missing_tonight_alone(
    lab: Path, is_over: bool
) -> None:
    peaks_at_the_wall(lab, reports=("n3",))
    write_note(lab, "n3", work=WALL)

    html = html_of(
        write_night_page(lab / "lab.duckdb", "n4", None, lab / "out", is_over=is_over)
    )

    assert rows_of(html, "suivi")[1] == "Un défensif au pic Cette soirée ne donne pas cette mesure."
    assert "Ces deux soirées ne donnent pas" not in visible_text(html)


def test_tonight_s_own_note_may_name_a_peak_that_enough_pulls_took(lab: Path) -> None:
    """A third pull gives the night the three peaks a block needs, and the deaths of the two
    nights the five that get the ability measured: nothing asks for either."""
    con = connect(lab / "lab.duckdb")
    try:
        put(
            con, "fights",
            fight(3, report_code="n4", report_start_ms=86_400_000 * 4, boss_percentage=47.0),
        )
        put(con, "pull_reach", reach(3, "lost", 180_000, 2, report_code="n4"))
        put(
            con, "phase_windows",
            window(3, 0, 1, 0, 100_000, report_code="n4"),
            window(3, 1, 2, 100_000, 240_000, report_code="n4"),
        )
        put(con, "players", player(3, 11, "Emberkin", report_code="n4"))
        put(
            con, "death_kinds",
            death(2, 11, 1, 150_000, report_code="n3"),
            death(2, 11, 1, 150_000, report_code="n4"),
            death(3, 11, 1, 150_000, report_code="n4"),
        )
        put(con, "damage_taken", *(a_blow("n4", n) for n in (1, 2, 3)))
    finally:
        con.close()
    write_note(lab, "n4", work=WALL)

    written = write(lab)

    assert '"ready.2.900"' in written.measures.read_text(encoding="utf-8")
    html = html_of(written)
    assert_self_contained(html)
    assert "<h1>La soirée n</h1>" in html and 'id="pics"' in html
    [work] = re.findall(r'<ol class="work">(.*?)</ol>', html, re.S)
    assert "Défensif actif au pic de Venom Bolt, en P2" in visible_text(work)


HYMN = 64843
"""Divine Hymn, which the core lists for a Holy Priest."""


def a_healer_and_their_hymn(lab: Path, reports: tuple[str, ...]) -> None:
    """The kills all press a hymn 50 s in. Ours is pressed in the first pull of each report
    named, and the second leaves it."""
    con = connect(lab / "lab.duckdb")
    try:
        con.execute("UPDATE players SET class_name = 'Priest', spec = 'Holy', role = 'healer'")
        put(con, "casts", *(
            {
                "report_code": code, "fight_id": 1, "seq": 900, "ts": 1_050_000,
                "event_type": "cast", "source_id": who, "ability_id": HYMN,
            }
            for code, who in (*((code, 11) for code in reports), ("k1", 21), ("k2", 21), ("k3", 21))
        ))
    finally:
        con.close()


HOLD = '''
[[work]]
title = "Couvrir la P1"
why = "On y arrive à {covered.1}, les kills à {covered.1:kills}."
measure = "covered.1"
'''


def test_the_raid_s_cooldowns_are_on_the_page_in_the_file_and_in_the_note(lab: Path) -> None:
    a_healer_and_their_hymn(lab, ("n3", "n4"))
    write_note(lab, "n4", work=HOLD)

    written = write(lab)

    found = json.loads(written.measures.read_text(encoding="utf-8"))
    line = found["measures"][-1]
    assert (line["key"], line["label"], line["nights"], line["kills"]) == (
        "covered.1", "Moments couverts en P1", ["0,0 %", "50,0 %", "50,0 %"], "100,0 %"
    )
    assert (line["better"], line["badge"]) == ("higher", "derived")
    html = html_of(written)
    assert_self_contained(html)
    section = html.split('id="cooldowns-raid"')[1].split("</section>")[0]
    assert "Divine Hymn" in section and "Emberkin" in section
    assert "posé 1×" in section and "prêt 1×" in section
    assert "Кириллица" not in html
    [work] = re.findall(r'<ol class="work">(.*?)</ol>', html, re.S)
    assert re.search(r"On y arrive à\s+50,0 %\s*, les kills à\s+100,0 %", visible_text(work))
    tip = visible_text(tip_text(html, "tip-m-covered-1"))
    assert "Un moment est un passage que la plupart des kills proches couvrent" in tip
    said = " ".join(unescape(tip).split())
    assert "Les soirées d'avant sont lues aux moments de celle-ci." in said


def test_a_card_opens_the_raid_cooldown_s_own_tooltip_on_another_healer_s(lab: Path) -> None:
    a_healer_and_their_hymn(lab, ("n4",))
    con = connect(lab / "lab.duckdb")
    try:
        dead = con.execute(
            "SELECT fight_id, actor_id, ts FROM death_kinds "
            "WHERE report_code = 'n4' AND before_loss ORDER BY fight_id LIMIT 1"
        ).fetchone()
        assert dead is not None
        at_death = {
            "report_code": "n4", "fight_id": dead[0], "actor_id": dead[1], "ts": dead[2],
            "healer_id": 11,
        }
        put(con, "death_healers", {
            **at_death, "died_ts": None, "at_player": 0, "at_self": 0, "at_other_players": 0,
            "at_non_players": 0, "untargeted": 0, "last_at_player_ts": None, "listed": 1,
        })
        put(con, "death_healer_cooldowns", {
            **at_death, "ability_id": HYMN, "name": "Divine Hymn", "cooldown_seconds": 180.0,
            "state": "ready", "press_ts": None,
        })
    finally:
        con.close()

    html = html_of(write(lab))

    assert_self_contained(html)
    block = html.split("Les autres soigneurs")[1].split("</table>")[0]
    assert f'data-tip="tip-raid-{HYMN}"' in block


def test_while_a_night_is_followed_its_cooldowns_are_drawn_and_not_judged(lab: Path) -> None:
    a_healer_and_their_hymn(lab, ("n4",))

    html = html_of(
        write_night_page(lab / "lab.duckdb", "n4", None, lab / "out", is_over=False)
    )

    assert_self_contained(html, followed=True)
    section = html.split('id="cooldowns-raid"')[1].split("</section>")[0]
    assert "Pas de marque avant la fin de la soirée" in section
    assert "tirage" not in visible_text(tip_text(html, "tip-m-covered-1"))


def test_a_night_with_no_raid_cooldown_pressed_has_no_section(lab: Path) -> None:
    html = html_of(write(lab))

    assert 'id="cooldowns-raid"' not in html
    assert "la page n'a pas de bloc « Cooldowns de raid »" in " ".join(visible_text(html).split())


PLAN = '''
[[line]]
phase = 1
at = "0:50"
player = "Emberkin"
cooldown = "Divine Hymn"
measure = "hymn"
'''
PRESS = '''
[[work]]
title = "Le premier hymne"
why = "Il part à l'heure dans {plan.hymn} des pulls."
measure = "plan.hymn"
'''


def write_plan(lab: Path, night: str, status: str = "validated", lines: str = PLAN) -> Path:
    path = lab / "plans" / f"{night}-{ENCOUNTER}.toml"
    path.parent.mkdir(exist_ok=True)
    path.write_text(f'status = "{status}"\n{lines}', encoding="utf-8")
    return path


def raid_card(html: str, name: str) -> str:
    [card] = re.findall(rf'<div class="card[^"]*" id="{name}">(.*?)</div>', html, re.S)
    return re.sub(r" ([,.])", r"\1", " ".join(unescape(visible_text(card)).split()))


def measures_of(written: NightPageFile) -> dict[str, dict[str, Any]]:
    """The measures file's, by key."""
    found = json.loads(written.measures.read_text(encoding="utf-8"))["measures"]
    return {each["key"]: each for each in found}


def test_a_plan_is_proposed_on_its_own_night_and_asks_from_the_next(lab: Path) -> None:
    """The note and the plan are drafted the same evening, and one follows the other. The hymn
    is pressed in one pull of two on each night."""
    a_healer_and_their_hymn(lab, ("n3", "n4"))
    write_note(lab, "n3", work=PRESS)
    path = write_plan(lab, "n3", status="draft")

    proposed = write(lab, "n3")

    html = html_of(proposed)
    assert_self_contained(html)
    assert proposed.plans == (f"the next plan, a draft, is at {path}",)
    assert 'id="raid-plan"' not in html
    assert raid_card(html, "raid-plan-suivant").startswith(
        "Plan de la prochaine soirée dérivé Proposition, à valider"
    )
    [work] = re.findall(r'<ol class="work">(.*?)</ol>', html, re.S)
    assert re.search(r"à l'heure dans\s+50,0 %\s*des pulls", unescape(visible_text(work)))
    # It was asked of nobody yet: this night is where it starts from, and nothing judges it.
    line = measures_of(proposed)["plan.hymn"]
    assert (line["nights"], line["verdict"]) == ([None, None, "50,0 %"], None)

    write_plan(lab, "n3")
    held = write(lab)

    html = html_of(held)
    assert_self_contained(html)
    assert held.plans == (f"the night was held to the plan at {path}",)
    assert 'id="raid-plan-suivant"' not in html
    assert "1 cooldown de raid sur 2 à l'heure, soit 50,0 %." in raid_card(html, "raid-plan")
    # Beside the night before, n3, where the hymn was pressed once, and not n2, where it never was.
    [row] = rows(html, "raid-plan")
    assert (row[3], row[-1]) == ("1 sur 2", "1 sur 2")
    assert rows_of(html, "suivi")[1].startswith(
        "Le premier hymne Divine Hymn à 0:50 en P1 dérivé 50,0 % 50,0 %"
    )
    found = measures_of(held)
    # Nobody pressed it on n2, which is read with the plan as well. The phase's is not: the
    # night before had no plan.
    assert found["plan.hymn"]["nights"] == ["0,0 %", "50,0 %", "50,0 %"]
    assert found["plan.1"]["nights"] == [None, None, "50,0 %"]
    assert "Emberkin" not in held.measures.read_text(encoding="utf-8")


def test_a_draft_asks_nothing_of_the_night_after_it(lab: Path) -> None:
    a_healer_and_their_hymn(lab, ("n4",))
    write_plan(lab, "n3", status="draft")

    written = write(lab)

    assert written.plans == ()
    assert "plan." not in written.measures.read_text(encoding="utf-8")
    assert 'id="raid-plan' not in html_of(written)


def test_a_followed_night_s_last_pull_is_set_against_the_plan(lab: Path) -> None:
    a_healer_and_their_hymn(lab, ("n4",))
    write_plan(lab, "n3")

    html = html_of(
        write_night_page(lab / "lab.duckdb", "n4", None, lab / "out", is_over=False)
    )

    assert_self_contained(html, followed=True)
    # The second pull is the last, and leaves the hymn.
    assert raid_card(html, "dernier-plan") == (
        "Au plan dérivé 0 cooldown de raid sur 1 à l'heure. Pas à l'heure déduit : Divine Hymn, "
        "Emberkin, prévu à 0:50 : prêt, pas posé"
    )


@pytest.mark.parametrize("night", ["n3", "n4"], ids=["in force", "next"])
def test_a_refused_plan_stops_the_page_before_anything_is_written(lab: Path, night: str) -> None:
    path = write_plan(lab, night, lines=PLAN.replace("Divine Hymn", "Hymne divin"))

    with pytest.raises(PlanError, match="Hymne divin") as refused:
        write(lab)

    assert str(path) in str(refused.value)
    assert not (lab / "out").exists()


def test_a_night_s_page_is_the_same_once_over_whether_it_was_followed_or_not(lab: Path) -> None:
    never_followed = html_of(write(lab))

    followed = write_night_page(lab / "lab.duckdb", "n4", None, lab / "out", is_over=False)
    html = html_of(followed)

    assert followed.path == lab / "out" / f"n4-{ENCOUNTER}.html"
    assert 'id="dernier-pull"' in html
    assert "Pas de verdict avant la fin de la soirée" in visible_text(html)
    assert_self_contained(html, followed=True)
    assert html_of(write(lab)) == never_followed
    assert 'id="dernier-pull"' not in never_followed


def test_a_page_written_again_is_moved_into_place_and_never_written_over(lab: Path) -> None:
    """A second name of the first page stands for a browser that is reading it."""
    first = write(lab).path
    before = first.read_text(encoding="utf-8")
    read = lab / "read.html"
    read.hardlink_to(first)
    write_note(lab, "n4")

    assert html_of(write(lab)) != before
    assert read.read_text(encoding="utf-8") == before


def test_a_night_with_no_note_opens_without_one_and_says_where_it_looked(lab: Path) -> None:
    written = write(lab)

    assert (written.note, written.note_status) == (
        lab / "notes" / f"n4-{ENCOUNTER}.toml", None
    )
    assert "<h1>Ula&#39;tek</h1>" in html_of(written)
    assert not (lab / "notes").exists()


def test_the_page_opens_on_the_night_s_own_note(lab: Path) -> None:
    write_note(lab, "n4", "draft")

    written = write(lab)

    html = html_of(written)
    assert_self_contained(html)
    assert written.note_status is NoteStatus.DRAFT
    assert "<h1>La soirée n</h1>" in html and "Proposition, à valider" in html
    assert "On perd à  3:00 ." in visible_text(html)
    # No other guild's report nor player, only how many kills there were.
    assert "Kills proches (3)" in html
    assert "Кириллица" not in html and '"k1' not in html and "/k1" not in html


def test_the_nights_before_are_under_the_header_s_figures(lab: Path) -> None:
    header = visible_text(html_of(write(lab)).split("</header>")[0])

    # n3 then n2, the boss at 48 and 49 %.
    assert "nouveau record" in header
    assert header.index("47,0 %") < header.index("48,0 %") < header.index("49,0 %")


def test_a_night_s_header_is_what_the_next_night_s_page_says_of_it(lab: Path) -> None:
    con = connect(lab / "lab.duckdb")
    try:
        con.execute("UPDATE death_kinds SET is_loss = TRUE WHERE report_code = 'n3'")
        figures = read_key_figures(con, "n3", ENCOUNTER, 5)
    finally:
        con.close()

    assert (figures.pulls, figures.kills, figures.best_wipe) == (2, 0, "48,0")
    assert figures.lost_at is not None and figures.first_death is not None
    assert (figures.lost_at.median, figures.first_death.median) == ("2:00", "2:00")
    page = html_of(write(lab, "n3")).split("</header>")[0]
    assert page.count("<b>2:00</b>") == 2 and "<b>48,0 %</b>" in page


def test_the_points_validated_last_night_are_followed(lab: Path) -> None:
    write_note(lab, "n3")

    html = html_of(write(lab))

    assert "Ce qu'on travaillait" in headings(html)
    assert rows_of(html, "suivi")[1] == (
        "Tenir plus longtemps Moment de la perte dérivé 2:50 3:00 pas net"
    )


def test_a_followed_measure_is_read_even_where_there_is_too_little_of_it(lab: Path) -> None:
    """Two deaths over the two nights: too few to be measured, unless a point follows them."""
    alone = html_of(write(lab))
    write_note(lab, "n3", work=BOLT)

    html = html_of(write(lab))

    assert "Morts par Venom Bolt" not in alone
    assert rows_of(html, "suivi")[1].startswith(
        "Le venin en P2 Morts par Venom Bolt, pour 10 min de P2 dérivé"
    )


@pytest.mark.parametrize(
    ("night", "status"),
    [("n3", "draft"), ("n2", "validated"), ("n4", "validated")],
    ids=["a draft", "an older night", "tonight's own"],
)
def test_only_last_night_s_validated_note_is_followed(
    lab: Path, night: str, status: str
) -> None:
    write_note(lab, night, status)

    assert "Ce qu'on travaillait" not in headings(html_of(write(lab)))


def test_a_refused_note_leaves_the_measures_to_mend_it_from_and_the_last_page(lab: Path) -> None:
    page = html_of(write(lab))
    (lab / "out" / f"n4-{ENCOUNTER}.measures.json").write_text("", encoding="utf-8")
    source = write_note(lab, "n4", work=LOSS.replace("{pull.loss}", "{pull.lost}"))

    with pytest.raises(NoteError) as refusal:
        write(lab)

    assert str(refusal.value) == f"{source}: {{pull.lost}} names no measure of this night"
    assert '"pull.loss"' in (lab / "out" / f"n4-{ENCOUNTER}.measures.json").read_text("utf-8")
    assert (lab / "out" / f"n4-{ENCOUNTER}.html").read_text("utf-8") == page


def test_a_broken_note_of_last_night_is_refused_by_its_own_name(lab: Path) -> None:
    source = write_note(lab, "n3", "agreed")

    with pytest.raises(NoteError, match="status must be") as refusal:
        write(lab)

    assert str(source) in str(refusal.value)


def test_a_first_night_has_no_night_to_follow(lab: Path) -> None:
    write_note(lab, NIGHTS[0])

    html = html_of(write(lab, NIGHTS[0]))

    assert headings(html) == ["À travailler, dans l'ordre", "Les mesures de la soirée"]


def test_on_a_boss_we_fight_what_killed_is_explained_wherever_it_is_named(lab: Path) -> None:
    con = connect(lab / "lab.duckdb")
    try:
        con.execute("UPDATE abilities SET ability_id = 1292403")
        con.execute("UPDATE death_kinds SET killing_ability_id = 1292403")
    finally:
        con.close()
    write_note(lab, "n3", work=BOLT.replace("900", "1292403"))

    html = html_of(write(lab))

    for tip_id in ("tip-spell-1292403", "tip-m-death-2-1292403"):
        assert "Vagues de poison" in tip_text(html, tip_id)


def test_a_followed_night_s_contacts_are_marked_only_once_it_is_over(tmp_path: Path) -> None:
    """Five hits a pull for us in Stage Two, one for each of six kills."""
    kills = ("k1", "k2", "k3", "k4", "k5", "k6")
    con = connect(tmp_path / "lab.duckdb")
    try:
        our_nights(con)
        their_kills(con, kills)
        con.execute("UPDATE phase_windows SET end_ms = 100000 WHERE report_code LIKE 'k%'")
        for code in kills:
            put(con, "phase_windows", window(1, 1, 2, 100_000, 240_000, report_code=code))
            put(con, "damage_taken", taken(1, 1, 101_000, 21, 5_000, report_code=code))
        put(
            con, "damage_taken",
            *(
                taken(pull, hit, 101_000 + 4_000 * hit, 11, 5_000, report_code="n4")
                for pull in (1, 2)
                for hit in range(5)
            ),
        )
    finally:
        con.close()
    write_note(tmp_path, "n3", work=BOLT)

    over = html_of(write(tmp_path))
    followed = html_of(
        write_night_page(tmp_path / "lab.duckdb", "n4", None, tmp_path / "out", is_over=False)
    )

    assert 'data-tip="tip-hot-death.2.900"' in over
    assert "tip-hot-" not in followed and 'id="contact-death.2.900"' in followed

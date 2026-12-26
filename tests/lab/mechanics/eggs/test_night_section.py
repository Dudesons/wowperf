# ABOUTME: The night page's eggs section: its place, its table, its maps and tooltips, the plan,
# ABOUTME: the carriers and the cross-check, drawn under the page rules from the stored eggs.

import re
from html import unescape
from pathlib import Path

from tests.lab.fixture import CODE
from tests.lab.mechanics.eggs.shipped import every_pull_read
from tests.lab.mechanics.eggs.test_model import NIGHT, ONE_OF_EACH, RULE, egg
from tests.lab.mechanics.eggs.test_stored import file_ulatek_as_heroic, load_mythic_eggs
from tests.lab.openings import night_html
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_night_model import pull_facts
from tests.lab.test_night_page import BADGES, ENGLISH, rich_rows, visible_text
from wowperf.lab.mechanics.eggs.mechanic import EGGS as EGG_MECHANIC
from wowperf.lab.mechanics.eggs.model import EggFacts, EggRows, ViperFacts
from wowperf.lab.night import write_night_page
from wowperf.lab.night_model import NightRows
from wowperf.lab.pages.render import PAGES_DIR

PULLS = {22: 1, 30: 2}
"""The model test's night, its pulls renumbered onto the rich night's first two."""


EGGS = tuple(egg.model_copy(update={"fight_id": PULLS[egg.fight_id]}) for egg in NIGHT)


def eggs_rows(difficulty: int = 5, eggs: tuple[EggFacts, ...] = EGGS) -> NightRows:
    return rich_rows().model_copy(
        update={
            "difficulty": difficulty,
            "mechanics": every_pull_read(
                EggRows(
                    rule=RULE, eggs=eggs,
                    vipers=(ViperFacts(report_code="abc123", fight_id=2, arrived=2),),
                )
            ),
        }
    )


def eggs_html(difficulty: int = 5) -> str:
    return night_html(eggs_rows(difficulty))


def section(html: str) -> str:
    found = re.search(r'<section class="band alt" id="oeufs">(.*?)</section>', html, re.S)
    assert found is not None
    return found.group(1)


def test_the_page_with_eggs_keeps_the_page_rules_and_speaks_french() -> None:
    for html in (eggs_html(5), eggs_html(4)):
        assert_self_contained(html)
        assert ENGLISH.findall(visible_text(html)) == []


def test_the_section_sits_after_the_defensives_and_before_the_method() -> None:
    ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', eggs_html())

    assert ids == ["ouverture", "wipes", "vie", "contacts", "defensifs", "oeufs", "methode"]


def test_a_night_without_an_entry_has_no_eggs_section_and_no_eggs_method() -> None:
    html = night_html(rich_rows())

    assert 'id="oeufs"' not in html
    assert "<b>Œufs de la P1.</b>" not in html


def test_a_night_whose_pulls_hold_no_egg_says_so() -> None:
    rows = rich_rows().model_copy(update={"mechanics": every_pull_read(EggRows(rule=RULE))})
    html = section(night_html(rows))

    assert (
        "Aucun œuf sur les pulls lus : aucune coquille posée dans leur première phase 1 avant "
        "la perte."
    ) in html
    assert "<table" not in html


def test_the_table_has_eleven_columns_and_links_each_pull_to_its_map() -> None:
    html = section(eggs_html())
    table = html.split("</table>")[0]
    rows = re.findall(r"<tr><td.*?</tr>", table, flags=re.S)

    assert len(rows) == 3
    assert all(row.count("<td") == 11 for row in rows)
    assert re.findall(r'<a href="#(oeufs-p\d+)">', table) == ["oeufs-p1", "oeufs-p2", "oeufs-p2"]
    assert re.findall(r'<figure class="smp" id="(oeufs-p\d+)">', html) == ["oeufs-p1", "oeufs-p2"]


def test_every_figure_of_the_section_carries_a_badge() -> None:
    html = section(eggs_html())
    headers = re.findall(r'<th[^>]*class="num"[^>]*>(.*?)</th>', html, flags=re.S)

    # The table's four counts and five causes, the plan's pickups, and the carriers' two
    # series, share in the habit and five causes.
    assert len(headers) == 4 + 5 + 1 + 2 + 1 + 5
    assert all('class="badge ' in header for header in headers)
    badges = set(re.findall(r'<span class="badge badge-[a-z]+">(.*?)</span>', html))
    assert badges
    assert badges <= BADGES
    assert "vipères arrivées" in html


def test_each_badge_says_whether_its_figure_is_measured_or_derived() -> None:
    """Design section 6.9: the carries, the pickups and the vipers' line are measured; the
    deliveries, the losses, the ground, the quarters and the habit are derived."""
    html = section(eggs_html())
    headers = re.findall(
        r'<th[^>]*>(?:<span class="q"[^>]*>)?([^<]*?)(?:</span>)? '
        r'<span class="badge badge-[a-z]+">([^<]*)</span></th>',
        html,
    )
    derived = "dérivé"
    causes = ["contact", "vague", "venin", "mort du porteur", "inconnue"]

    assert headers == [
        ("Portés", "mesuré"), ("Livrés", derived), ("Au sol", derived),
        ("Pris hors du quart habituel", derived),
        *((cause, derived) for cause in causes),
        ("Prises par pull", derived),
        ("Prises, série 1", "mesuré"), ("Prises, série 2", "mesuré"),
        ("Quart habituel", derived), ("Dans ce quart", derived),
        *((f"Perdus, {cause}", derived) for cause in causes),
    ]
    assert re.search(
        r'<p class="legend">.*<span class="badge badge-derived">dérivé</span></p>', html
    )
    [check] = re.findall(r'<p class="note">Contrôle : (.*?)</p>', html)
    assert re.fullmatch(
        r'\d+ éclosions lues <span class="badge badge-derived">dérivé</span>, en coquille ou au '
        r'sol, pour \d+ vipères arrivées <span class="badge badge-measured">mesuré</span> dans '
        r"la même phase avant la perte\.",
        check,
    ), check


def test_a_column_s_tooltip_says_what_its_name_cannot() -> None:
    html = eggs_html()

    for column, said in (
        ("carried", "encore en main à la perte"), ("delivered", "sans éclosion"),
        ("ground", "qu'aucune coquille n'explique"), ("habit", "la plupart de ses prises"),
        ("out", "hors du quart habituel de son porteur"),
    ):
        tip = re.search(rf'<div class="tipc" id="tip-oh-{column}"[^>]*>(.*?)</div>', html, re.S)
        assert tip is not None, column
        assert said in unescape(tip.group(1)), column


def test_every_egg_mark_has_its_tooltip_and_a_keyboard_stop() -> None:
    html = eggs_html()
    marks = re.findall(r'<span class="em [^"]*"[^>]*>', html)
    tips = set(re.findall(r'<div class="tipc" id="(tip-o[^"]+)" role="tooltip" hidden>', html))

    assert len(marks) == 8
    assert set(re.findall(r'data-tip="(tip-o[^"]+)"', html)) == tips
    for mark in marks:
        assert 'tabindex="0"' in mark and 'role="img"' in mark and 'aria-label="' in mark


def test_a_mark_s_shape_colour_and_ring_say_its_series_its_fate_and_its_habit() -> None:
    marks = re.findall(r'<span class="em ([^"]*)"', section(eggs_html()))

    assert marks == [
        "e1 t-delivered", "e1 t-lost", "e1 t-delivered ring", "e1 t-delivered",
        "e1 t-delivered", "e1 t-lost", "e2 t-lost hollow", "e2 t-after_loss",
    ]


def test_a_lost_mark_names_its_cause_in_its_label_since_its_colour_does_not() -> None:
    labels = re.findall(r'<span class="em [^"]*t-lost[^"]*"[^>]*aria-label="([^"]*)"', eggs_html())

    assert [label.split(", ")[-2:] for label in labels] == [
        ["éclos", "contact"], ["éclos", "vague"], ["porteur mort", "mort du porteur"],
    ]


def test_the_marks_are_coloured_by_fate_as_the_palette_validator_passed_them() -> None:
    """Orange for an egg lost, whatever its cause, and blue for one still in hand at the loss,
    validated light and dark on every pair on 2026-12-22; one delivered takes the secondary
    ink. No other egg colour is left in the theme."""
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")
    style = (EGG_MECHANIC.pages / "style.css").read_text(encoding="utf-8")

    assert re.findall(r"--eg\d:light-dark\([^)]*\)", theme) == [
        "--eg0:light-dark(#5b6370,#a0a7b2)",
        "--eg1:light-dark(#f47230,#e76624)",
        "--eg2:light-dark(#257de0,#338ced)",
    ]
    assert re.findall(r"\.t-[a-z_]+\{[^}]*\}", style) == [
        ".t-delivered{--tone:var(--eg0)}",
        ".t-lost{--tone:var(--eg1)}",
        ".t-after_loss{--tone:var(--eg2)}",
    ]


def test_the_legend_names_the_three_fates_the_lost_carrier_the_series_and_the_ring() -> None:
    legend = re.search(r'<p class="legend">(.*?)</p>', section(eggs_html()), flags=re.S)

    assert legend is not None
    assert re.findall(r'<i class="em ([^"]*)"></i>([^<]*)</span>', legend.group(1)) == [
        ("e1 t-delivered", "livré"),
        ("e1 t-lost", "perdu"),
        ("e1 t-after_loss", "en main à la perte"),
        ("e1 t-lost hollow", "porteur mort"),
        ("e2 t-delivered", "série 2"),
        ("e1 t-delivered ring", "hors du quart habituel"),
    ]


def test_a_tooltip_names_the_carrier_the_line_the_fate_and_the_habit() -> None:
    html = eggs_html()
    tips = dict(re.findall(r'<div class="tipc" id="(tip-o[^"]+)"[^>]*>(.*?)</div>', html, re.S))

    assert "<b>Emberkin</b> · série 1, pris à 0:10" in tips["tip-o1-3"]
    assert "Hors de son quart habituel, haut" in tips["tip-o1-3"]
    assert "Quart droite, sur la ligne avec haut" in tips["tip-o1-4"]
    assert "éclos, contact" in tips["tip-o1-2"]
    # Pull 2's third carry has no position, so its marks are numbered 1, 2, 4 and 5.
    assert "porteur mort, mort du porteur" in tips["tip-o2-4"]
    assert "en main à la perte" in tips["tip-o2-5"]


def test_the_line_under_a_map_counts_the_ground_the_unplaced_and_the_eggs_past_the_loss() -> None:
    notes = re.findall(r'</div><p class="note">(.*?)</p></figure>', section(eggs_html()))

    assert notes == [
        "0 au sol · 0 sans position",
        "1 au sol · 1 sans position · 1 en main à la perte",
    ]


def test_the_plan_is_compared_at_its_difficulty_and_said_not_to_be_elsewhere() -> None:
    mythic = section(eggs_html(5))
    heroic = section(eggs_html(4))

    assert "Porteurs du plan" in mythic
    assert "Porteurs du plan" not in heroic
    assert "écrit pour le mode Mythique ; cette soirée est en Héroïque" in heroic


def test_a_quarter_no_pull_picked_up_in_is_dimmed_and_a_spread_from_zero_is_not() -> None:
    """Series 2's one pull picked nothing up in haut; one of series 1's two pulls picked
    nothing up in bas."""
    cells = re.findall(r'data-l="Prises par pull">(.*?)</td>', section(eggs_html()))

    assert '<span class="z">0</span>' in cells
    assert "médiane 0,5, de 0 à 1" in cells
    assert "0" not in cells


def test_the_carriers_table_names_the_habit_a_tie_or_too_few_pickups() -> None:
    tied = tuple(egg(1, 1, "Bríala", quarter) for quarter in ("haut", "haut", "bas", "bas"))
    html = section(night_html(eggs_rows(eggs=(*EGGS, *tied))))

    assert '<td data-l="Quart habituel">haut</td>' in html
    assert '<td data-l="Quart habituel">égalité</td>' in html
    assert '<td data-l="Quart habituel">moins de 4 prises situées</td>' in html


def test_the_method_states_the_egg_thresholds_the_code_applies() -> None:
    text = visible_text(eggs_html())

    assert "plus de 35 secondes après la précédente." in text
    assert "dans les 1,5 secondes qui suivent" in text
    assert "à moins de 3 yards d'un bras du X" in text
    assert "à 0,12 seconde au plus" in text
    assert "jusqu'à 1,6 seconde après elle quand son porteur meurt avec elle" in text
    assert "même après la fin de la phase 1 pour une coquille posée pendant" in text
    assert (
        "sinon inconnue. Une éclosion qu'aucune coquille ne prend n'est un œuf au sol que "
        "dans la phase 1."
    ) in text
    assert "à partir de 4 ;" in text


def test_an_egg_still_in_hand_at_the_loss_is_carried_but_in_no_outcome_column() -> None:
    """Design section 6.1: a carry ending after the loss is a carry and a pickup. It is on its
    map in a tone of its own, in « portés » and among its carrier's pickups; only « livrés »
    and « perdus » leave it out."""
    html = section(eggs_html())
    table = html.split("</table>")[0]
    second = re.findall(r"<tr><td.*?</tr>", table, flags=re.S)[2]
    cells = re.findall(r'<td class="num" data-l="([^"]*)">(?:<span class="z">)?(\d+)', second)

    # Bríala's one egg is pull 2's series 2's third carry, beside one delivered and one lost
    # with its carrier.
    assert cells[:3] == [("Portés", "3"), ("Livrés", "1"), ("Perdus, contact", "0")]
    assert sum(int(count) for label, count in cells if label.startswith("Perdus")) == 1
    assert '<td data-l="Porteur">Bríala</td>' in html
    assert "e2 t-after_loss" in html


def test_each_cause_cell_renders_under_its_own_header_in_both_tables() -> None:
    eggs = tuple(egg.model_copy(update={"fight_id": 1}) for egg in ONE_OF_EACH)
    html = section(night_html(eggs_rows(eggs=eggs)))
    by_pull, _, carriers = html.split("</table>")[:3]
    cell = r'<td class="num" data-l="Perdus, ([^"]*)">(\d+)</td>'
    expected = [("contact", "1"), ("vague", "2"), ("venin", "3"), ("mort du porteur", "4"),
                ("inconnue", "5")]

    assert re.findall(cell, by_pull) == expected
    assert re.findall(cell, carriers) == expected


def test_a_mark_is_drawn_from_the_left_and_the_bottom_where_the_model_puts_it() -> None:
    styles = re.findall(r'<span class="em [^"]*" style="([^"]*)"', section(eggs_html()))

    assert styles[:2] == ["left:50.0%;bottom:71.74%", "left:71.74%;bottom:50.0%"]


def test_a_mark_s_label_names_its_carrier_series_time_quarter_and_fate() -> None:
    """The third mark is out of its carrier's habit: its label names the quarter it was
    picked up in, not the habitual one."""
    labels = re.findall(r'<span class="em [^"]*"[^>]*aria-label="([^"]*)"', section(eggs_html()))

    assert labels[2] == "Emberkin, série 1, pris à 0:10, quart gauche, livré"


def test_the_section_numbers_each_pull_as_the_pull_table_does_not_by_its_fight_id() -> None:
    """A pull ahead of the night's two, with no egg, shifts their attempts off their fight
    ids."""
    rows = eggs_rows()
    rows = rows.model_copy(
        update={"pulls": (pull_facts(9, start_s=500, length_s=60), *rows.pulls)}
    )
    html = section(night_html(rows))
    table = html.split("</table>")[0]

    assert re.findall(r'<a href="#oeufs-p(\d+)">(\d+)</a>', table) == [
        ("1", "2"), ("2", "3"), ("2", "3")
    ]
    assert re.findall(r'id="oeufs-p(\d+)"><figcaption>Pull (\d+)</figcaption>', html) == [
        ("1", "2"), ("2", "3")
    ]


def test_a_night_with_no_viper_arrival_reads_zero_on_the_cross_check() -> None:
    rows = eggs_rows().model_copy(
        update={"mechanics": every_pull_read(EggRows(rule=RULE, eggs=EGGS))}
    )
    html = section(night_html(rows))

    assert "pour 0 vipères arrivées" in html


def test_a_carrier_s_pickups_render_each_under_its_series() -> None:
    carriers = section(eggs_html()).split("</table>")[2]

    # Bríala, Emberkin then Stonewake, each with series 1 then series 2.
    assert re.findall(r'data-l="Prises, série (\d)">(?:<span class="z">)?(\d+)', carriers) == [
        ("1", "0"), ("2", "1"), ("1", "4"), ("2", "1"), ("1", "2"), ("2", "1")
    ]


def test_the_plan_table_states_each_quarter_s_carriers_as_the_entry_has_them() -> None:
    plan = section(eggs_html()).split("</table>")[1]
    row = r'<td data-l="Quart">(\w+)</td><td data-l="Porteurs du plan">(\d+)</td>'

    assert re.findall(row, plan)[:4] == [
        ("haut", "2"), ("droite", "1"), ("bas", "4"), ("gauche", "1")
    ]


def test_the_page_writes_from_the_loaded_eggs(tmp_path: Path) -> None:
    load_mythic_eggs(tmp_path)

    ulatek = write_night_page(tmp_path / "lab.duckdb", CODE, 3492, tmp_path / "out").path
    fangs = write_night_page(tmp_path / "lab.duckdb", CODE, 3421, tmp_path / "out").path

    html = ulatek.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert len(re.findall(r'<span class="em [^"]*"[^>]*>', html)) == 1
    assert 'id="oeufs"' in html
    assert "écrit pour le mode Mythique" not in html
    assert 'id="oeufs"' not in fangs.read_text(encoding="utf-8")


def test_a_night_at_a_difficulty_the_entry_does_not_list_draws_no_eggs(tmp_path: Path) -> None:
    """The same stored eggs, their pull filed as Heroic."""
    load_mythic_eggs(tmp_path)
    file_ulatek_as_heroic(tmp_path / "lab.duckdb")

    path = write_night_page(tmp_path / "lab.duckdb", CODE, 3492, tmp_path / "out").path

    html = path.read_text(encoding="utf-8")
    assert 'id="oeufs"' not in html
    assert "Les œufs" not in html

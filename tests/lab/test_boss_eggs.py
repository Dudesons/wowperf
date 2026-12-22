# ABOUTME: The boss page's eggs section: one column per night of ours, each series' carries,
# ABOUTME: deliveries, losses by cause and habit, and the sentence on why no guild is compared.

import re
from pathlib import Path

from tests.lab.fixture import CODE, LabApi, provisioned
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_boss_page import level_rows
from tests.lab.test_egg_model import NIGHT, RULE
from tests.lab.test_eggs_stored import EGG_CASTS, EGG_DEBUFFS
from tests.lab.test_night_page import BADGES, ENGLISH, visible_text
from wowperf.lab.boss import write_boss_page
from wowperf.lab.boss_model import BossRows, build_boss_page
from wowperf.lab.egg_model import EggRows
from wowperf.lab.pages.render import render_boss_page
from wowperf.lab.store import load_into

NIGHTS = {22: "a16", 30: "b17"}
"""The model test's two pulls, filed under the boss page fixture's two nights."""


def eggs_rows(eggs: EggRows | None = None) -> BossRows:
    filed = tuple(egg.model_copy(update={"report_code": NIGHTS[egg.fight_id]}) for egg in NIGHT)
    return level_rows().model_copy(
        update={"eggs": EggRows(rule=RULE, eggs=filed) if eggs is None else eggs}
    )


def eggs_html(eggs: EggRows | None = None) -> str:
    return render_boss_page(build_boss_page(eggs_rows(eggs)))


def section(html: str) -> str:
    found = re.search(r'<section class="band alt" id="oeufs">(.*?)</section>', html, re.S)
    assert found is not None
    return found.group(1)


def table(html: str) -> dict[tuple[str, int], tuple[str, list[str]]]:
    """Each row of the section's table, by its label and its place: its badge and its cells."""
    rows = re.findall(
        r'<tr><td[^>]*>([^<]*?) <span class="badge">([^<]*)</span></td>(.*?)</tr>',
        section(html), flags=re.S,
    )
    return {
        (label, index): (badge, re.findall(r'<td class="num"[^>]*>(.*?)</td>', values))
        for index, (label, badge, values) in enumerate(rows)
    }


def test_the_page_with_eggs_keeps_the_page_rules_and_speaks_french() -> None:
    html = eggs_html()

    assert_self_contained(html)
    assert ENGLISH.findall(visible_text(html)) == []
    assert set(re.findall(r'<span class="badge">(.*?)</span>', html)) <= BADGES


def test_the_section_sits_between_our_damage_and_the_kills_of_our_level() -> None:
    ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', eggs_html())

    assert ids == [
        "soirees", "mur", "tueurs", "joueurs", "adds", "degats", "oeufs", "niveau", "methode"
    ]


def test_each_night_has_a_column_and_each_row_the_badge_of_its_kind() -> None:
    """Design section 6.9: the carries a pull are measured, the rest derived. The badge sits
    on each row's label, since a night's column holds both kinds."""
    html = eggs_html()
    headers = re.findall(r'<th class="num">(.*?)</th>', section(html), flags=re.S)
    rows = table(html)

    assert len(headers) == 2
    assert not any('class="badge"' in header for header in headers)
    assert [(label, badge) for (label, _), (badge, _) in rows.items()][:8] == [
        ("Portés par pull", "mesuré"), ("Livrés", "dérivé"),
        ("Perdus par pull, contact", "dérivé"), ("Perdus par pull, vague", "dérivé"),
        ("Perdus par pull, venin", "dérivé"), ("Perdus par pull, mort du porteur", "dérivé"),
        ("Perdus par pull, inconnue", "dérivé"), ("Dans le quart habituel", "dérivé"),
    ]


def test_each_series_reads_its_carries_deliveries_losses_and_habit_night_by_night() -> None:
    rows = table(eggs_html())
    cells = {key: values for key, (_, values) in rows.items()}

    assert [label for label, _ in rows] == [
        "Portés par pull", "Livrés", "Perdus par pull, contact", "Perdus par pull, vague",
        "Perdus par pull, venin", "Perdus par pull, mort du porteur",
        "Perdus par pull, inconnue", "Dans le quart habituel",
    ] * 2
    assert cells[("Portés par pull", 0)] == ["4", "2"]
    assert cells[("Livrés", 1)] == ["75 %", "50 %"]
    assert cells[("Perdus par pull, contact", 2)] == ["1,00", "0,00"]
    assert cells[("Dans le quart habituel", 7)] == ["—", "—"]
    # The second night's series 2: three carries, one still in hand at the loss, so one
    # delivered of the two whose outcome was read.
    assert cells[("Portés par pull", 8)] == ["—", "3"]
    assert cells[("Livrés", 9)] == ["—", "50 %"]
    assert cells[("Perdus par pull, mort du porteur", 13)] == ["—", "1,00"]


def test_the_kills_of_our_level_say_why_they_hold_no_eggs() -> None:
    html = eggs_html()
    level = re.search(r'id="niveau">(.*?)</section>', html, flags=re.S)

    assert level is not None
    assert "le flux des débuffs des autres guildes n'est pas téléchargé" in level.group(1)
    assert "<b>Œufs.</b>" in html


def test_a_boss_without_an_entry_has_no_eggs_section_and_no_sentence() -> None:
    html = render_boss_page(build_boss_page(level_rows()))

    assert 'id="oeufs"' not in html
    assert "débuffs des autres guildes" not in html
    assert "<b>Œufs.</b>" not in html


def test_a_boss_whose_pulls_hold_no_egg_says_so() -> None:
    html = section(eggs_html(EggRows(rule=RULE)))

    assert "Aucun œuf lu sur nos pulls de ce boss à cette difficulté." in html
    assert "<table" not in html


def test_the_page_writes_from_the_loaded_eggs(tmp_path: Path) -> None:
    store = provisioned(
        tmp_path / "raw", fight_ids=(22, 30), api=LabApi(debuffs=EGG_DEBUFFS, casts=EGG_CASTS)
    )
    load_into(tmp_path / "lab.duckdb", store, "ours", CODE)

    html = write_boss_page(tmp_path / "lab.duckdb", 3492, None, tmp_path / "out").path.read_text(
        encoding="utf-8"
    )

    assert_self_contained(html)
    cells = {key: values for key, (_, values) in table(html).items()}
    # The loaded pull's series 1: two carries, one delivered, one hatched by contact; its
    # series 2: one carry, delivered. One located pickup reads no habit.
    assert cells[("Portés par pull", 0)] == ["2"]
    assert cells[("Livrés", 1)] == ["50 %"]
    assert cells[("Perdus par pull, contact", 2)] == ["1,00"]
    assert cells[("Dans le quart habituel", 7)] == ["—"]
    assert cells[("Portés par pull", 8)] == ["1"]
    assert cells[("Livrés", 9)] == ["100 %"]

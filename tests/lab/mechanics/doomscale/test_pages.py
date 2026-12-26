# ABOUTME: The Doomscale eggs from a lab database to both pages and the measures file, as shipped.
# ABOUTME: Ula'tek's own boss file reads them; no player of a kill reaches a page.

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.mechanics.doomscale.pulls import (
    CODE,
    EMBERKIN,
    NAMES,
    adds,
    carries,
    delivers,
    put_kills,
    put_pull,
)
from tests.lab.mechanics.doomscale.table import HATCH, RAVENOUS
from tests.lab.mechanics.doomscale.test_night_section import lines, said, section
from tests.lab.page_rules import assert_self_contained
from tests.lab.rows import ENCOUNTER
from wowperf.lab.boss import write_boss_page
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.mechanics.doomscale.mechanic import DOOMSCALE
from wowperf.lab.mechanics.doomscale.rules import DoomscaleRule
from wowperf.lab.night import write_night_page
from wowperf.lab.store import connect

BEFORE = "n0"
"""Our night of the day before."""
STRANGER = "Fremdling"
"""Who plays in the kills: a name no page may hold."""
THEIR_REPORT = "Qz7vXw3"
"""The report of one of the kills: a code no page may hold."""


def shipped_rule() -> DoomscaleRule:
    [rule] = [
        reading.rule for reading in load_boss_rules().readings_for(ENCOUNTER, 5)
        if reading.mechanic is DOOMSCALE
    ]
    assert isinstance(rule, DoomscaleRule)
    return rule


def test_the_shipped_table_holds_what_was_measured_on_our_nights() -> None:
    """Design section 4.1: the ids, the room's corners in yards, the lower ones nearer."""
    rule = shipped_rule()

    assert rule.difficulties == (5,)
    assert (rule.egg, rule.weakened, rule.ravenous, rule.shell) == (
        268164, 269200, 263900, 1300314
    )
    assert [(corner.name, corner.x, corner.y) for corner in rule.corners] == [
        ("haut gauche", -66, 1631), ("haut droite", 67, 1630),
        ("bas gauche", -65, 1474), ("bas droite", 67, 1477),
    ]


@pytest.fixture
def database(tmp_path: Path) -> Iterator[Path]:
    """Two nights of ours: one pull that takes one egg of four, then one that takes three and
    delivers two before its loss; and three kills of other guilds, every egg delivered."""
    path = tmp_path / "lab.duckdb"
    con = connect(path)
    try:
        put_pull(con, 1, code=BEFORE)
        delivers(con, 1, EMBERKIN, 0, 258_000, code=BEFORE)
        adds(con, 1, RAVENOUS, HATCH, HATCH, HATCH, code=BEFORE)
        put_pull(con, 1, day=2)
        for corner, actor_id in list(enumerate(NAMES))[:2]:
            delivers(con, 1, actor_id, corner, 258_000 + 1_000 * corner)
        carries(con, 1, 13, 2, 262_000, strikes=10)
        adds(con, 1, RAVENOUS, HATCH)
        put_kills(con, THEIR_REPORT, "k2", "k3", day=2)
        con.execute(
            "UPDATE players SET name = ? WHERE report_code NOT IN (?, ?)",
            [STRANGER, CODE, BEFORE],
        )
    finally:
        con.close()
    yield path


def test_the_night_page_draws_the_eggs_beside_the_kills_and_measures_them(
    database: Path, tmp_path: Path
) -> None:
    written = write_night_page(database, CODE, None, tmp_path / "out")
    html = written.path.read_text(encoding="utf-8")
    held = json.loads(written.measures.read_text(encoding="utf-8"))["measures"]
    by_key = {measure["key"]: measure for measure in held}

    assert_self_contained(html)
    assert STRANGER not in html
    assert THEIR_REPORT not in html
    assert lines(html)[0] == ["Les 3 kills proches, en médiane"]
    assert lines(html)[5] == ["Pull 1, perdu à 4:35"]
    assert "les porteurs sont le plus souvent 2 soigneurs et 2 DPS (3 kills sur 3)" in said(
        section(html)
    )
    assert (by_key["doomscale.taken"]["nights"], by_key["doomscale.taken"]["kills"]) == (
        ["25,0 %", "75,0 %"], "100,0 %"
    )
    assert by_key["doomscale.delivered"]["nights"] == ["25,0 %", "50,0 %"]
    assert "Œufs Doomscale ramassés" in html.split('id="doomscale"')[0]


def test_the_boss_page_sets_our_nights_beside_the_kills(database: Path, tmp_path: Path) -> None:
    written = write_boss_page(database, ENCOUNTER, None, tmp_path / "out")
    html = written.path.read_text(encoding="utf-8")
    drawn = said(section(html))

    assert_self_contained(html)
    assert STRANGER not in html
    assert THEIR_REPORT not in html
    assert "1 sur 1 1 sur 1 3 sur 3" in drawn
    assert "1 sur 4 3 sur 4 12 sur 12" in drawn
    assert "1 sur 4 2 sur 4 12 sur 12" in drawn


def test_a_heroic_night_has_no_section_for_them(database: Path, tmp_path: Path) -> None:
    con = connect(database)
    try:
        con.execute("UPDATE fights SET difficulty = 4")
    finally:
        con.close()

    written = write_night_page(database, CODE, None, tmp_path / "out")

    assert 'id="doomscale"' not in written.path.read_text(encoding="utf-8")
    assert "doomscale." not in written.measures.read_text(encoding="utf-8")

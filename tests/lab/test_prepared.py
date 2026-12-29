# ABOUTME: Reading a boss we never pulled from a lab database, and writing its page.
# ABOUTME: Rows are written straight in; what names another guild's player must never come back.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import ENCOUNTER, fight, player, put, taken
from tests.lab.test_level import LATER, their_kills
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.comparable import Origin
from wowperf.lab.database import Connection
from wowperf.lab.level import starting_point
from wowperf.lab.prepared import read_prepared
from wowperf.lab.store import connect

ELSEWHERE = 3421


def our_night_elsewhere(con: Connection, difficulty: int = 5) -> None:
    put(con, "fights", fight(1, report_code=LATER, encounter_id=ELSEWHERE,
                             boss_name="The Twin Fangs", difficulty=difficulty))
    put(con, "players", player(1, 11, "Emberkin", report_code=LATER, item_level=701))


@pytest.fixture
def database(tmp_path: Path) -> Path:
    """Our night on another boss, at 701, and the kills of `test_level.py` at Ula'tek."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        our_night_elsewhere(con)
        their_kills(con)
    finally:
        con.close()
    return tmp_path / "lab.duckdb"


@pytest.fixture
def con(database: Path) -> Iterator[Connection]:
    con = connect(database)
    try:
        yield con
    finally:
        con.close()


def test_a_boss_we_never_pulled_is_read_from_the_kills_around_our_night_elsewhere(
    con: Connection,
) -> None:
    rows = read_prepared(con, starting_point(con, ENCOUNTER, 5), load_boss_rules())

    assert (rows.boss, rows.difficulty, rows.size, rows.origin) == (
        "Ula'tek", 5, 20, Origin.ELSEWHERE,
    )
    chosen = ["refA", "refB", "refC"]
    assert sorted(kill.report_code for kill in rows.level.kills) == chosen
    assert sorted(each.key[0] for each in rows.cooldowns.pulls) == chosen
    assert not rows.reads_falls


def test_a_level_given_chooses_other_kills(con: Connection) -> None:
    # At 704, the kills nearest are the same three, the highest first.
    rows = read_prepared(con, starting_point(con, ENCOUNTER, 5, 704.0), load_boss_rules())

    assert rows.origin is Origin.GIVEN
    assert [kill.report_code for kill in rows.level.kills] == ["refC", "refB", "refA"]


def test_a_kill_left_out_of_the_choice_tells_nothing_of_the_spells(con: Connection) -> None:
    """refB2, its guild's later kill, is loaded and not chosen: what hits there is no spell here."""
    put(
        con, "damage_taken",
        taken(1, 7, 60_000, 11, 900_000, report_code="refA", ability_id=901),
        taken(1, 7, 60_000, 11, 900_000, report_code="refB2", ability_id=902),
    )

    rows = read_prepared(con, starting_point(con, ENCOUNTER, 5), load_boss_rules())

    assert [each.ability_id for each in rows.spells] == [900, 901]


def test_a_kill_read_under_the_rule_of_falls_makes_the_page_read_them(con: Connection) -> None:
    con.execute("UPDATE fights SET wipe_call_suicide = 'fall' WHERE report_code = 'refA'")

    assert read_prepared(con, starting_point(con, ENCOUNTER, 5), load_boss_rules()).reads_falls


def test_below_three_kills_the_page_is_refused_and_names_the_command(con: Connection) -> None:
    con.execute("DELETE FROM reference_kills WHERE report_code IN ('refA', 'refC')")

    with pytest.raises(ValueError, match="holds 1 comparable kill of it.*needs 3.*"
                                         "wowperf lab references 3492 --difficulty 5"):
        read_prepared(con, starting_point(con, ENCOUNTER, 5), load_boss_rules())

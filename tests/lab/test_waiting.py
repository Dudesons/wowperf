# ABOUTME: Every command that opens the lab's database waits for another process to let go of it.
# ABOUTME: A question holds the file too, so a page, a draw and a purge would fail beside one.

from collections.abc import Callable
from pathlib import Path

import pytest

from tests.lab.holding import held
from tests.lab.rows import fight, player, put
from wowperf.lab.boss import write_boss_page
from wowperf.lab.night import write_night_page
from wowperf.lab.plan import write_plan_draft
from wowperf.lab.player import write_player_page
from wowperf.lab.purge import read_holdings
from wowperf.lab.raw_store import RawStore
from wowperf.lab.references import our_point_in
from wowperf.lab.store import connect
from wowperf.storage.opening import HELD_ELSEWHERE, DatabaseUnavailable

BOSS = 3421


def our_night(tmp_path: Path) -> Path:
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    try:
        put(con, "fights", fight(1, encounter_id=BOSS))
        put(con, "players", player(1, 11, "Emberkin", item_level=700))
    finally:
        con.close()
    return database


READERS: dict[str, Callable[[Path], object]] = {
    "boss": lambda database: write_boss_page(database, BOSS, 1, database.parent / "out"),
    "night": lambda database: write_night_page(database, "absent", None, database.parent / "out"),
    "plan": lambda database: write_plan_draft(database, "absent", None),
    "player": lambda database: write_player_page(
        database, "Stonewake", None, None, database.parent / "out"
    ),
}
"""Each asks for what the database does not hold, which only a database that opened can say."""


@pytest.mark.parametrize("command", READERS)
def test_a_page_and_a_plan_wait_for_a_reader_to_let_go(tmp_path: Path, command: str) -> None:
    database = our_night(tmp_path)

    with held(database, "reading", 1), pytest.raises(ValueError):
        READERS[command](database)


def test_a_draw_waits_for_a_reader_to_let_go(tmp_path: Path) -> None:
    database = our_night(tmp_path)

    with held(database, "reading", 1):
        point, ours = our_point_in(database, BOSS, None)

    assert (point.item_level, len(ours)) == (700, 1)


def test_a_purge_waits_for_a_reader_to_let_go(tmp_path: Path) -> None:
    database = our_night(tmp_path)

    with held(database, "reading", 1):
        holdings = read_holdings(RawStore(tmp_path / "raw"), database)

    assert holdings.bosses == ()


@pytest.mark.parametrize("command", [*READERS, "references", "purge"])
def test_a_wait_that_runs_out_is_said_by_every_command(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    database = our_night(tmp_path)
    monkeypatch.setattr("wowperf.storage.opening.WAIT_SECONDS", 0.3)
    commands: dict[str, Callable[[Path], object]] = {
        **READERS,
        "references": lambda database: our_point_in(database, BOSS, None),
        "purge": lambda database: read_holdings(RawStore(tmp_path / "raw"), database),
    }

    with held(database, "reading", 60), pytest.raises(DatabaseUnavailable) as refused:
        commands[command](database)

    said = str(refused.value)
    assert said.startswith(f"The lab database at {database} could not be opened: ")
    assert any(words in said for words in HELD_ELSEWHERE)

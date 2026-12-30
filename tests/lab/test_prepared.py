# ABOUTME: Reading a boss we never pulled from a lab database, and writing its page.
# ABOUTME: Rows are written straight in; what names another guild's player must never come back.

import re
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import ENCOUNTER, actor, fight, life, player, put, reach, taken
from tests.lab.test_level import DAY, KILL_CODES, LATER, our_nights, their_kills
from wowperf.lab.boss import write_boss_page
from wowperf.lab.boss_data import BossDataError
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.comparable import Origin
from wowperf.lab.level import starting_point
from wowperf.lab.prepared import read_prepared
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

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


def test_the_page_is_written_where_the_boss_page_will_be_and_names_no_one(
    database: Path, tmp_path: Path
) -> None:
    written = write_boss_page(database, ENCOUNTER, None, tmp_path / "out")

    assert written.path == tmp_path / "out" / "boss-3492-5.html"
    assert (written.difficulty, written.kills_alone, written.left_out) == (5, 3, ())
    html = written.path.read_text(encoding="utf-8")
    assert "Comment les autres le tuent" in html
    for name in ("Кириллица", "Kirin Tor", *KILL_CODES):
        assert name not in html


def test_a_level_given_reaches_the_page(database: Path, tmp_path: Path) -> None:
    written = write_boss_page(database, ENCOUNTER, None, tmp_path / "out", 704.0)

    html = written.path.read_text(encoding="utf-8")
    assert "les plus proches de 704,00, à 20 joueurs" in html


def test_our_first_pull_brings_the_usual_page_back(database: Path, tmp_path: Path) -> None:
    con = connect(database)
    try:
        our_nights(con)
        put(con, "pull_reach", reach(1, "lost", 30_000), reach(2, "lost", 30_000,
                                                              report_code=LATER))
    finally:
        con.close()

    written = write_boss_page(database, ENCOUNTER, None, tmp_path / "out")

    assert written.kills_alone is None
    html = written.path.read_text(encoding="utf-8")
    assert "Comment les autres le tuent" not in html and "Face aux kills" in html


def test_a_boss_pulled_at_another_difficulty_alone_is_prepared_at_this_one(
    database: Path, tmp_path: Path
) -> None:
    con = connect(database)
    try:
        put(con, "fights", fight(1, report_code="heroic", difficulty=4, report_start_ms=2 * DAY))
    finally:
        con.close()

    written = write_boss_page(database, ENCOUNTER, 5, tmp_path / "out")

    assert (written.difficulty, written.kills_alone) == (5, 3)
    assert [each.report_code for each in written.left_out] == ["heroic"]


@pytest.mark.parametrize(("level", "written"), [(705.0, "705"), (334.92, "334.92")])
def test_below_three_kills_at_a_level_given_the_command_named_draws_around_it(
    con: Connection, level: float, written: str
) -> None:
    con.execute("DELETE FROM reference_kills WHERE report_code IN ('refA', 'refC')")

    with pytest.raises(ValueError, match=re.escape(
        f"`wowperf lab references 3492 --difficulty 5 --item-level {written}` draws them"
    )):
        read_prepared(con, starting_point(con, ENCOUNTER, 5, level), load_boss_rules())


def test_the_command_named_is_accepted_where_our_night_carries_no_item_level(
    con: Connection,
) -> None:
    con.execute("UPDATE players SET item_level = NULL WHERE report_code = ?", [LATER])
    con.execute("DELETE FROM reference_kills WHERE report_code IN ('refA', 'refC')")

    with pytest.raises(ValueError) as refused:
        read_prepared(con, starting_point(con, ENCOUNTER, 5, 705.0), load_boss_rules())

    named = re.search(
        r"lab references (\d+) --difficulty (\d+)(?: --item-level ([\d.]+))?`",
        str(refused.value),
    )
    assert named is not None
    boss, difficulty, level = named.groups()
    point = starting_point(
        con, int(boss), int(difficulty), None if level is None else float(level)
    )
    assert point.item_level == 705.0


def test_a_data_file_that_cannot_be_applied_is_not_reported_as_a_boss_never_pulled(
    database: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    broken = tmp_path / "raid_cooldowns.toml"
    broken.write_text("verified =", encoding="utf-8")
    monkeypatch.setattr("wowperf.lab.raid_cooldowns.RAID_COOLDOWNS_PATH", broken)

    with pytest.raises(BossDataError) as refused:
        write_boss_page(database, ENCOUNTER, None, tmp_path / "out")

    assert str(refused.value).startswith(f"{broken} is not valid TOML")


@pytest.mark.parametrize(("level", "option"), [(None, ""), (704.0, " --item-level 704")])
def test_the_page_names_the_command_that_draws_around_its_own_point(
    database: Path, tmp_path: Path, level: float | None, option: str
) -> None:
    written = write_boss_page(database, ENCOUNTER, None, tmp_path / "out", level)

    html = written.path.read_text(encoding="utf-8")
    assert (
        f"<code>wowperf lab references 3492 --difficulty 5{option}</code> tire les kills les plus "
        "proches de ce point ; <code>--count</code> en demande plus ou moins."
    ) in html
    assert "en tire d'autres" not in html


def test_the_sentences_of_the_boss_s_file_come_with_the_kills(con: Connection) -> None:
    rows = read_prepared(con, starting_point(con, ENCOUNTER, 5), load_boss_rules())

    # Caustic Waves, which the file of Ula'tek explains.
    assert rows.glossary.spell(1292403) is not None


def test_a_kill_left_out_of_the_choice_tells_nothing_of_the_monsters(con: Connection) -> None:
    put(con, "actors", actor(1, 702, "Venom Egg", report_code="refB2"))
    put(con, "add_lives", life(1, 702, 0, 40_000, 60_000, state_at_loss="killed",
                               report_code="refB2"))

    rows = read_prepared(con, starting_point(con, ENCOUNTER, 5), load_boss_rules())

    assert [each.game_id for each in rows.mobs] == [900_701]


def test_a_kill_left_out_of_the_choice_makes_the_page_read_no_fall(con: Connection) -> None:
    con.execute("UPDATE fights SET wipe_call_suicide = 'fall' WHERE report_code = 'refB2'")

    assert not read_prepared(con, starting_point(con, ENCOUNTER, 5), load_boss_rules()).reads_falls

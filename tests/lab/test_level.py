# ABOUTME: Reading our latest night's point and the kills chosen near it, from a lab database.
# ABOUTME: Rows are written straight in; another guild's player is never read back.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import (
    CODE,
    PULL_MS,
    actor,
    dealt,
    death,
    fight,
    first_kill,
    life,
    partition,
    player,
    put,
    reach,
    reference,
    taken,
    window,
)
from wowperf.lab.adds import AddState
from wowperf.lab.boss import BossChoice, read_boss
from wowperf.lab.boss_model import LevelRows, LevelState
from wowperf.lab.comparable import OurPull
from wowperf.lab.database import Connection
from wowperf.lab.level import our_pulls_at, our_reports, read_level
from wowperf.lab.reach import Outcome
from wowperf.lab.store import connect

LATER = "def456"
"""A second report of ours, a day after `CODE`."""
DAY = 86_400_000


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def test_our_latest_night_is_the_report_started_last_with_each_pull_s_size_and_level(
    con: Connection,
) -> None:
    put(
        con, "fights",
        fight(1), fight(2, size=25),
        fight(3, report_code=LATER, report_start_ms=DAY),
        fight(4, report_code=LATER, report_start_ms=DAY),
        fight(5, report_code=LATER, report_start_ms=DAY, difficulty=4),
    )
    put(
        con, "players",
        player(3, 11, "Emberkin", report_code=LATER, item_level=700),
        player(3, 12, "Stonewake", report_code=LATER, item_level=702),
    )

    assert our_pulls_at(con, 3492, 5) == (LATER, [OurPull(20, 701.0), OurPull(20, None)])
    assert our_pulls_at(con, 3492, 4) == (LATER, [OurPull(20, None)])


def test_two_nights_started_at_once_are_told_apart_by_their_code(con: Connection) -> None:
    put(con, "fights", fight(1), fight(2, report_code="zz9"))

    assert our_pulls_at(con, 3492, 5)[0] == "zz9"


def test_our_reports_are_every_report_of_ours_whatever_the_boss(con: Connection) -> None:
    put(
        con, "fights",
        fight(1),
        fight(2, report_code=LATER, encounter_id=3429),
        fight(3, report_code="refkill", side="others"),
    )

    assert our_reports(con) == frozenset({CODE, LATER})


KILL_CODES = ("refA", "refB", "refB2", "refC", "ref25")
"""Other guilds' kills, each fight 1 of its report: refB2 is the second guild's later kill,
ref25 a kill at size 25, refC the fastest."""
GUILDS = {"refA": 1, "refB": 2, "refB2": 2, "refC": 3, "ref25": 4}


def our_nights(con: Connection) -> None:
    """A night at item level 650, then our latest, a day later, at 701."""
    put(con, "fights", fight(1), fight(2, report_code=LATER, report_start_ms=DAY))
    put(
        con, "players",
        player(1, 11, "Emberkin", item_level=650),
        player(2, 11, "Emberkin", report_code=LATER, item_level=701),
    )


def their_kills(con: Connection, codes: tuple[str, ...] = KILL_CODES) -> None:
    """Each kill at item level 700 and up, its phases, a death, a Rawling killed and our
    damage to it; its player bears a sanctioned name and a server of their own."""
    for index, code in enumerate(codes):
        length = 200_000 if code == "refC" else 240_000
        put(
            con, "fights",
            fight(
                1, report_code=code, side="others", kill=True, report_start_ms=DAY * (index + 2),
                end_ms=PULL_MS + length, size=25 if code == "ref25" else 20,
            ),
        )
        put(con, "reference_kills", reference(1, report_code=code, guild_id=GUILDS[code]))
        put(
            con, "players",
            player(1, 11, "Кириллица", report_code=code, server="Kirin Tor",
                   item_level=700 + index),
        )
        put(con, "pull_reach", reach(1, "kill", length, 2, report_code=code))
        put(
            con, "phase_windows",
            window(1, 0, 1, 0, 100_000, report_code=code),
            window(1, 1, 2, 100_000, length, report_code=code),
        )
        put(
            con, "death_kinds",
            death(1, 11, 1, 50_000, report_code=code, took_ms=500, hits=1),
        )
        put(con, "damage_taken", taken(1, 0, 49_500, 11, 800_000, report_code=code))
        put(
            con, "actors",
            actor(1, 701, "Blightscale Rawling", report_code=code),
            actor(1, 11, "Кириллица", "Player", report_code=code),
        )
        put(con, "add_lives", life(1, 701, 0, 40_000, 60_000, state_at_loss="killed",
                                   report_code=code))
        put(con, "damage_done", dealt(1, 0, 45_000, 11, 701, 1_000, report_code=code))


def test_with_no_kill_loaded_the_section_is_told_so(con: Connection) -> None:
    our_nights(con)

    assert read_level(con, 3492, 5) == LevelRows(state=LevelState.NO_KILLS)


def test_a_night_with_no_item_level_reads_no_kill_even_where_kills_are_loaded(
    con: Connection,
) -> None:
    put(con, "fights", fight(2, report_code=LATER, report_start_ms=DAY))
    their_kills(con)

    assert read_level(con, 3492, 5) == LevelRows(state=LevelState.NO_ITEM_LEVEL)


def test_below_three_comparable_kills_none_is_read_but_the_count(con: Connection) -> None:
    our_nights(con)
    # refB2 is guild 2's second kill, ref25 at another size: one guild's kill is left.
    their_kills(con, ("refB", "refB2", "ref25"))
    put(con, "partitions", partition(2, "12.1.5"))

    level = read_level(con, 3492, 5)

    assert (level.state, level.report_code, level.item_level, level.partition) == (
        LevelState.TOO_FEW, LATER, 701.0, 2,
    )
    assert level.partition_name == "12.1.5"
    assert [kill.report_code for kill in level.kills] == ["refB"]
    assert (level.pulls, level.deaths, level.adds) == ((), (), ())


def test_the_partition_is_named_as_the_draws_named_it_at_that_boss(con: Connection) -> None:
    """Another boss's partition 2 and this boss's partition 1 are stored first, so that a
    query missing either condition reads one of them."""
    our_nights(con)
    their_kills(con)
    put(
        con, "partitions",
        partition(2, "12.2", encounter_id=3491), partition(1, "12.1"), partition(2, "12.1.5"),
    )

    level = read_level(con, 3492, 5)

    assert (level.state, level.partition, level.partition_name) == (
        LevelState.DRAWN, 2, "12.1.5",
    )


def test_a_kill_whose_guild_has_an_older_kill_on_the_board_is_left_out(con: Connection) -> None:
    """The board shows guild 1 an older kill than refA, which is set aside though loaded.
    Guild 2's oldest board kill is refB itself, at the start the board gave it, and stays."""
    our_nights(con)
    their_kills(con)
    put(con, "guild_first_kills", first_kill(1, PULL_MS - 1), first_kill(2, PULL_MS))

    level = read_level(con, 3492, 5)

    assert level.state is LevelState.TOO_FEW
    assert [kill.report_code for kill in level.kills] == ["refB", "refC"]


def test_the_chosen_kills_are_read_with_their_rows_and_no_player_s_name(con: Connection) -> None:
    our_nights(con)
    their_kills(con)

    level = read_level(con, 3492, 5)

    assert (level.state, level.report_code, level.item_level) == (
        LevelState.DRAWN, LATER, 701.0,
    )
    # The nearest our 701 first; refC, the fastest, is the quarter rounded up.
    assert [(k.report_code, k.item_level, k.duration_ms, k.fastest) for k in level.kills] == [
        ("refB", 701.0, 240_000, False), ("refA", 700.0, 240_000, False),
        ("refC", 703.0, 200_000, True),
    ]
    chosen = ["refA", "refB", "refC"]
    assert sorted(p.report_code for p in level.pulls) == chosen
    assert {p.outcome for p in level.pulls} == {Outcome.KILL}
    assert sorted((o.report_code, o.phase_id, o.opened_at_ms) for o in level.openings) == [
        (code, phase, at) for code in chosen for phase, at in ((1, 0), (2, 100_000))
    ]
    assert sorted(d.report_code for d in level.deaths) == chosen
    assert {(d.name, d.server) for d in level.deaths} == {(None, None)}
    assert {(d.kind, d.took_ms) for d in level.deaths} == {("burst", 500)}
    assert sorted((a.report_code, a.state_at_loss) for a in level.adds) == [
        (code, AddState.KILLED) for code in chosen
    ]
    assert sorted(t.report_code for t in level.targets) == chosen
    assert sorted({t.report_code for t in level.phase_time}) == chosen


def test_the_boss_page_s_reader_reads_the_kills_at_our_level(con: Connection) -> None:
    our_nights(con)
    their_kills(con)

    rows = read_boss(con, BossChoice(3492, "Ula'tek", 5))

    assert rows.level.state is LevelState.DRAWN
    assert rows.level.kills == read_level(con, 3492, 5).kills
    assert sorted(death.report_code for death in rows.level.deaths) == ["refA", "refB", "refC"]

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
from wowperf.lab.comparable import Origin, OurPoint, OurPull
from wowperf.lab.level import our_pulls_at, our_reports, read_level, starting_point
from wowperf.lab.reach import Outcome
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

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


ELSEWHERE = 3421
"""A boss we have pulled, beside `ENCOUNTER`; `UNSEEN` is one we never have."""
UNSEEN = 3500


def nights_on_two_bosses(con: Connection) -> None:
    """At difficulty 5, a night at Ula'tek at 690, then one a day later on two other bosses, at
    700 and 704, most of its pulls at size 20; then a later night at difficulty 4, at 650."""
    put(
        con, "fights",
        fight(1),
        fight(2, report_code=LATER, report_start_ms=DAY, encounter_id=ELSEWHERE),
        fight(3, report_code=LATER, report_start_ms=DAY, encounter_id=ELSEWHERE),
        fight(4, report_code=LATER, report_start_ms=DAY, encounter_id=3429, size=19),
        fight(5, report_code="heroic", report_start_ms=2 * DAY, encounter_id=ELSEWHERE,
              difficulty=4, size=25),
        fight(6, report_code="theirs", report_start_ms=3 * DAY, side="others", difficulty=3,
              encounter_id=UNSEEN),
    )
    put(
        con, "players",
        player(1, 11, "Emberkin", item_level=690),
        player(2, 11, "Emberkin", report_code=LATER, item_level=700),
        player(3, 11, "Emberkin", report_code=LATER, item_level=702),
        player(4, 11, "Emberkin", report_code=LATER, item_level=704),
        player(5, 11, "Emberkin", report_code="heroic", item_level=650),
        player(6, 11, "Кириллица", report_code="theirs", item_level=800),
    )


def test_a_boss_we_pulled_starts_from_our_night_there_though_a_later_one_is_elsewhere(
    con: Connection,
) -> None:
    nights_on_two_bosses(con)

    assert starting_point(con, 3492, None) == OurPoint(
        3492, 5, CODE, 690.0, 20, Origin.AT_THE_BOSS
    )


def test_a_boss_we_never_pulled_starts_from_our_latest_night_at_the_difficulty_over_its_bosses(
    con: Connection,
) -> None:
    nights_on_two_bosses(con)

    # The median of the night's three pulls, on two bosses: 702, where one boss gives 701 or 704.
    assert starting_point(con, UNSEEN, 5) == OurPoint(
        UNSEEN, 5, LATER, 702.0, 20, Origin.ELSEWHERE
    )
    # No difficulty named: that of our latest pull of any boss, never of another guild's.
    assert starting_point(con, UNSEEN, None) == OurPoint(
        UNSEEN, 4, "heroic", 650.0, 25, Origin.ELSEWHERE
    )


def test_a_boss_pulled_at_another_difficulty_alone_starts_from_elsewhere(con: Connection) -> None:
    nights_on_two_bosses(con)

    assert starting_point(con, 3492, 4) == OurPoint(
        3492, 4, "heroic", 650.0, 25, Origin.ELSEWHERE
    )


def test_a_level_given_replaces_the_level_and_not_the_size(con: Connection) -> None:
    nights_on_two_bosses(con)

    assert starting_point(con, UNSEEN, 5, 710.5) == OurPoint(
        UNSEEN, 5, LATER, 710.5, 20, Origin.GIVEN
    )
    # Pulled at another difficulty alone: nothing of ours is there to choose the kills around.
    assert starting_point(con, 3492, 4, 710.5) == OurPoint(
        3492, 4, "heroic", 710.5, 25, Origin.GIVEN
    )


def test_a_level_given_at_a_boss_we_pulled_is_refused(con: Connection) -> None:
    nights_on_two_bosses(con)

    with pytest.raises(ValueError, match="--item-level is for a boss we have not pulled"):
        starting_point(con, 3492, 5, 710.5)


def test_a_difficulty_we_never_pulled_is_refused_and_names_those_we_did(con: Connection) -> None:
    nights_on_two_bosses(con)

    with pytest.raises(ValueError, match="holds difficulties 4, 5, and --difficulty names one"):
        starting_point(con, UNSEEN, 3)


def test_a_base_with_no_pull_of_ours_is_refused_and_names_provision(con: Connection) -> None:
    put(con, "fights", fight(1, side="others"))

    with pytest.raises(ValueError, match="none of our pulls; fetch a report with `wowperf lab"):
        starting_point(con, UNSEEN, 5)


def test_a_night_elsewhere_with_no_level_is_refused_unless_one_is_given(con: Connection) -> None:
    put(con, "fights", fight(1))

    with pytest.raises(ValueError, match="carries no item level.*--item-level gives one"):
        starting_point(con, UNSEEN, 5)
    assert starting_point(con, UNSEEN, 5, 700.0).item_level == 700.0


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

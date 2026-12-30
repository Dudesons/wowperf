# ABOUTME: The questions a raid's strategies ask the lab's base, each on rows built in the test.
# ABOUTME: When enemies cast, where players stand, whom a spell hits, how low the raid goes.

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.lab.rows import (
    PULL_MS,
    ability,
    actor,
    death,
    enemy_cast,
    fight,
    player,
    put,
    reference,
    taken,
    window,
)
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

SPELL, OTHER = 5001, 5002


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def begins(fight_id: int, seq: int, at_ms: int, **changes: Any) -> dict[str, Any]:
    return enemy_cast(fight_id, seq, at_ms, SPELL, event_type="begincast", **changes)


def ends(fight_id: int, seq: int, at_ms: int, **changes: Any) -> dict[str, Any]:
    return enemy_cast(fight_id, seq, at_ms, SPELL, **changes)


def a_kill(con: Connection, fight_id: int, *casts: dict[str, Any], **changes: Any) -> None:
    """Another guild's kill with one enemy, actor 701, and what it casts."""
    put(con, "fights", fight(fight_id, **{"side": "others", "kill": True, **changes}))
    put(con, "actors", actor(fight_id, 701, "Priestess"))
    put(con, "enemy_casts", *casts)


def spells(con: Connection, columns: str) -> list[tuple[Any, ...]]:
    return con.execute(
        f"SELECT {columns} FROM enemy_spells ORDER BY fight_id, start_ms, end_ms, source_instance"
    ).fetchall()


def test_a_cast_has_its_start_and_its_end_since_the_pull(con: Connection) -> None:
    a_kill(con, 1, begins(1, 0, 19_000), ends(1, 1, 23_004))
    put(con, "abilities", ability(SPELL, "Dark Devastation"))

    assert spells(
        con, "ability_id, ability_name, source_id, caster, game_id, occurrence, "
        "start_ms, end_ms, start_s, end_s"
    ) == [(SPELL, "Dark Devastation", 701, "Priestess", 900_701, 1, 19_000, 23_004, 19.0, 23.004)]


def test_a_start_cut_short_has_no_end_and_the_next_cast_keeps_its_own(con: Connection) -> None:
    a_kill(con, 1, begins(1, 0, 19_000), begins(1, 1, 30_000), ends(1, 2, 34_000))

    assert spells(con, "occurrence, start_ms, end_ms") == [
        (1, 19_000, None), (2, 30_000, 34_000)
    ]


def test_an_instant_spell_has_an_end_alone(con: Connection) -> None:
    a_kill(con, 1, ends(1, 0, 19_000), ends(1, 1, 30_000))

    assert spells(con, "occurrence, start_ms, end_ms") == [(1, None, 19_000), (2, None, 30_000)]


def test_a_start_is_not_paired_with_the_end_of_another_copy(con: Connection) -> None:
    a_kill(
        con, 1,
        begins(1, 0, 10_000, source_instance=1), begins(1, 1, 10_400, source_instance=2),
        ends(1, 2, 12_000, source_instance=1), ends(1, 3, 12_400, source_instance=2),
    )

    # Two adds that cast together are one occurrence, with a row each.
    assert spells(con, "source_instance, occurrence, start_ms, end_ms") == [
        (1, 1, 10_000, 12_000), (2, 1, 10_400, 12_400)
    ]


def test_a_start_is_not_paired_with_the_end_of_another_spell(con: Connection) -> None:
    a_kill(con, 1, begins(1, 0, 10_000), enemy_cast(1, 1, 11_000, OTHER), ends(1, 2, 12_000))

    assert spells(con, "ability_id, start_ms, end_ms") == [
        (SPELL, 10_000, 12_000), (OTHER, None, 11_000)
    ]


def test_a_start_is_not_paired_with_the_end_of_another_enemy(con: Connection) -> None:
    a_kill(
        con, 1, begins(1, 0, 10_000), begins(1, 1, 10_400, source_id=702), ends(1, 2, 12_000),
        ends(1, 3, 12_400, source_id=702),
    )
    put(con, "actors", actor(1, 702, "Warden"))

    assert spells(con, "caster, start_ms, end_ms") == [
        ("Priestess", 10_000, 12_000), ("Warden", 10_400, 12_400)
    ]


def test_each_spell_has_a_count_of_its_own(con: Connection) -> None:
    a_kill(
        con, 1, ends(1, 0, 10_000), enemy_cast(1, 1, 10_500, OTHER), ends(1, 2, 11_200),
        enemy_cast(1, 3, 30_000, OTHER),
    )
    put(con, "phase_windows", window(1, 0, 1, 0, 240_000))

    assert con.execute(
        "SELECT ability_id, end_ms, occurrence, phase_occurrence FROM enemy_spells ORDER BY end_ms"
    ).fetchall() == [
        (SPELL, 10_000, 1, 1), (OTHER, 10_500, 1, 1), (SPELL, 11_200, 2, 2), (OTHER, 30_000, 2, 2)
    ]


@pytest.mark.parametrize(("later_ms", "occurrence"), [(1_000, 1), (1_001, 2)])
def test_casts_a_second_apart_at_most_are_one_occurrence(
    con: Connection, later_ms: int, occurrence: int
) -> None:
    a_kill(
        con, 1, begins(1, 0, 10_000, source_instance=1),
        begins(1, 1, 10_000 + later_ms, source_instance=2),
    )

    assert spells(con, "occurrence") == [(1,), (occurrence,)]


def test_what_the_log_files_under_the_environment_is_no_enemy_s(con: Connection) -> None:
    a_kill(con, 1, ends(1, 0, 10_000, source_id=-1), ends(1, 1, 20_000, source_id=11))
    put(con, "actors", actor(1, -1, "Environment", game_id=0), actor(1, 11, "Emberkin", "Player"))

    assert spells(con, "occurrence") == []


def test_a_cast_is_counted_afresh_each_time_a_phase_opens(con: Connection) -> None:
    a_kill(
        con, 1, begins(1, 0, 5_000), ends(1, 1, 9_000), begins(1, 2, 25_000), ends(1, 3, 29_000),
        begins(1, 4, 70_000), begins(1, 5, 130_000), ends(1, 6, 134_000),
    )
    put(
        con, "phase_windows",
        window(1, 0, 1, 0, 60_000), window(1, 1, 2, 60_000, 120_000),
        window(1, 2, 1, 120_000, 240_000),
    )

    assert spells(
        con, "occurrence, phase_id, phase_name, visit, phase_occurrence, "
        "phase_start_s, phase_end_s"
    ) == [
        (1, 1, "Stage One", 1, 1, 5.0, 9.0), (2, 1, "Stage One", 1, 2, 25.0, 29.0),
        (3, 2, "Stage Two", 1, 1, 10.0, None), (4, 1, "Stage One", 2, 1, 10.0, 14.0),
    ]


def test_casts_of_one_occurrence_stay_in_the_phase_it_opened_in(con: Connection) -> None:
    a_kill(
        con, 1, begins(1, 0, 59_700, source_instance=1), begins(1, 1, 60_200, source_instance=2)
    )
    put(con, "phase_windows", window(1, 0, 1, 0, 60_000), window(1, 1, 2, 60_000, 240_000))

    assert spells(con, "occurrence, phase_id, phase_occurrence, phase_start_s") == [
        (1, 1, 1, 59.7), (1, 1, 1, 60.2)
    ]


def test_a_boss_that_names_no_phase_has_its_casts_all_the_same(con: Connection) -> None:
    a_kill(con, 1, begins(1, 0, 5_000))

    assert spells(con, "occurrence, start_ms, phase_id, visit, phase_occurrence") == [
        (1, 5_000, None, None, None)
    ]


def test_a_row_says_which_pull_it_is_of_and_whether_a_draw_named_it(con: Connection) -> None:
    a_kill(con, 1, ends(1, 0, 5_000))
    a_kill(con, 2, ends(2, 0, 5_000))
    a_kill(con, 3, ends(3, 0, 5_000), side="ours", kill=False)
    put(con, "reference_kills", reference(2))

    assert spells(con, "fight_id, side, encounter_id, boss_name, difficulty, kill, drawn") == [
        (1, "others", 3492, "Ula'tek", 5, True, False),
        (2, "others", 3492, "Ula'tek", 5, True, True),
        (3, "ours", 3492, "Ula'tek", 5, False, False),
    ]


def test_the_schedule_gathers_an_occurrence_over_the_kills(con: Connection) -> None:
    for fight_id, late in ((1, 0), (2, 200), (3, 1_000)):
        a_kill(
            con, fight_id,
            begins(fight_id, 0, 19_000 + late), ends(fight_id, 1, 23_000 + late),
        )
    put(con, "abilities", ability(SPELL, "Dark Devastation"))

    assert con.execute(
        "SELECT ability_name, occurrence, kills, kills_in_all, casters, "
        "median_start_s, min_start_s, max_start_s, median_end_s, min_end_s, max_end_s "
        "FROM spell_schedule"
    ).fetchall() == [
        ("Dark Devastation", 1, 3, 3, 1.0, 19.2, 19.0, 20.0, 23.2, 23.0, 24.0)
    ]


def test_an_occurrence_goes_from_its_first_start_to_its_last_end(con: Connection) -> None:
    a_kill(
        con, 1,
        begins(1, 0, 10_000, source_instance=1), begins(1, 1, 10_400, source_instance=2),
        ends(1, 2, 12_000, source_instance=1), ends(1, 3, 12_400, source_instance=2),
    )

    assert con.execute(
        "SELECT kills, casters, median_start_s, median_end_s FROM spell_schedule"
    ).fetchall() == [(1, 2.0, 10.0, 12.4)]


def test_a_caster_that_casts_twice_in_an_occurrence_counts_once(con: Connection) -> None:
    a_kill(con, 1, ends(1, 0, 10_000), ends(1, 1, 10_600), ends(1, 2, 10_900, source_instance=2))

    assert con.execute("SELECT occurrence, casters FROM spell_schedule").fetchall() == [(1, 2.0)]


def test_the_schedule_says_how_many_kills_lack_an_occurrence(con: Connection) -> None:
    a_kill(con, 1, ends(1, 0, 5_000), ends(1, 1, 50_000))
    a_kill(con, 2, ends(2, 0, 7_000))
    a_kill(con, 3)

    assert con.execute(
        "SELECT occurrence, kills, kills_in_all FROM spell_schedule ORDER BY occurrence"
    ).fetchall() == [(1, 2, 3), (2, 1, 3)]


def test_the_schedule_reads_kills_alone_ours_and_the_undrawn_apart(con: Connection) -> None:
    a_kill(con, 1, ends(1, 0, 1_000), kill=False, side="ours")
    a_kill(con, 2, ends(2, 0, 2_000), side="ours")
    a_kill(con, 3, ends(3, 0, 3_000))
    a_kill(con, 4, ends(4, 0, 4_000))
    a_kill(con, 5, ends(5, 0, 5_000), difficulty=4)
    a_kill(con, 6, ends(6, 0, 6_000), encounter_id=3513, boss_name="Kith'ix")
    put(con, "reference_kills", reference(4))

    assert con.execute(
        "SELECT encounter_id, boss_name, difficulty, side, drawn, kills, kills_in_all, "
        "median_end_s FROM spell_schedule ORDER BY median_end_s"
    ).fetchall() == [
        (3492, "Ula'tek", 5, "ours", False, 1, 1, 2.0),
        (3492, "Ula'tek", 5, "others", False, 1, 1, 3.0),
        (3492, "Ula'tek", 5, "others", True, 1, 1, 4.0),
        (3492, "Ula'tek", 4, "others", False, 1, 1, 5.0),
        (3513, "Kith'ix", 5, "others", False, 1, 1, 6.0),
    ]


def test_the_schedule_by_phase_counts_from_each_opening(con: Connection) -> None:
    for fight_id, opens in ((1, 60_000), (2, 80_000)):
        a_kill(
            con, fight_id, begins(fight_id, 0, 5_000), ends(fight_id, 1, 9_000),
            begins(fight_id, 2, opens + 10_000), ends(fight_id, 3, opens + 14_000),
        )
        put(
            con, "phase_windows",
            window(fight_id, 0, 1, 0, opens), window(fight_id, 1, 2, opens, 240_000),
        )
    a_kill(con, 3, begins(3, 0, 5_000))

    assert con.execute(
        "SELECT phase_id, phase_name, visit, occurrence, kills, kills_in_all, "
        "median_start_s, min_start_s, max_start_s, median_end_s "
        "FROM spell_schedule_by_phase ORDER BY phase_id"
    ).fetchall() == [
        (1, "Stage One", 1, 1, 2, 3, 5.0, 5.0, 5.0, 9.0),
        (2, "Stage Two", 1, 1, 2, 3, 10.0, 10.0, 10.0, 14.0),
    ]


def test_a_phase_two_logs_name_apart_is_one_phase_of_the_schedule(con: Connection) -> None:
    for fight_id, name in ((1, "Stage One"), (2, None)):
        a_kill(con, fight_id, begins(fight_id, 0, 5_000))
        put(con, "phase_windows", window(fight_id, 0, 1, 0, 240_000, name=name))

    assert con.execute(
        "SELECT phase_id, phase_name, kills FROM spell_schedule_by_phase"
    ).fetchall() == [(1, "Stage One", 2)]


def test_a_pull_s_own_start_is_not_the_report_s(con: Connection) -> None:
    a_kill(con, 7, begins(7, 0, 19_000))

    assert con.execute("SELECT ts FROM enemy_casts").fetchall() == [(7 * PULL_MS + 19_000,)]
    assert spells(con, "start_ms, start_s") == [(19_000, 19.0)]


def stood(fight_id: int, seq: int, at_ms: int, actor_id: int, x: int, y: int) -> dict[str, Any]:
    """A cast that places its caster, in the log's hundredths of a yard."""
    return {
        "report_code": "abc123", "fight_id": fight_id, "seq": seq,
        "ts": fight_id * PULL_MS + at_ms, "event_type": "cast", "source_id": actor_id,
        "ability_id": 77, "resource_actor": 1, "x": x, "y": y,
    }


def a_pull(con: Connection, *players: dict[str, Any], **changes: Any) -> None:
    """Our pull 1, of four minutes, with these players."""
    put(con, "fights", fight(1, **changes))
    put(con, "players", *players)


def test_a_player_is_placed_between_the_two_readings_around_the_moment(con: Connection) -> None:
    a_pull(con, player(1, 11, "Emberkin"))
    put(con, "casts", stood(1, 0, 10_000, 11, 1_000, -400), stood(1, 1, 12_000, 11, 2_000, 0))

    assert con.execute(
        "SELECT actor_id, class_name, spec, role, x, y, gap_ms FROM player_places_at(10_500)"
    ).fetchall() == [(11, "Mage", "Frost", "damage", 12.5, -3.0, 2_000)]


def test_a_reading_at_the_moment_itself_is_the_place(con: Connection) -> None:
    a_pull(con, player(1, 11, "Emberkin"))
    put(con, "casts", stood(1, 0, 10_000, 11, 1_000, 0), stood(1, 1, 19_000, 11, 9_000, 0))

    places = "SELECT x, y, gap_ms FROM player_places_at"
    assert con.execute(f"{places}(10_000)").fetchall() == [(10.0, 0.0, 0)]
    assert con.execute(f"{places}(19_000)").fetchall() == [(90.0, 0.0, 0)]


def test_a_hit_places_its_victim_too(con: Connection) -> None:
    a_pull(con, player(1, 11, "Emberkin"))
    put(con, "casts", stood(1, 0, 10_000, 11, 1_000, 0))
    put(con, "damage_taken", taken(1, 0, 11_000, 11, 5, resource_actor=2, x=2_000, y=0))

    assert con.execute("SELECT x FROM player_places_at(10_500)").fetchall() == [(15.0,)]


def test_a_player_unseen_for_longer_than_the_gap_has_no_place(con: Connection) -> None:
    a_pull(con, player(1, 11, "Emberkin"), player(1, 12, "Stonewake"))
    put(
        con, "casts",
        stood(1, 0, 10_000, 11, 0, 0), stood(1, 1, 12_500, 11, 1_000, 0),
        stood(1, 2, 10_000, 12, 0, 0), stood(1, 3, 12_501, 12, 1_000, 0),
    )

    asked = "SELECT actor_id, x IS NULL, y IS NULL, gap_ms FROM player_places_at({}) ORDER BY 1"
    assert con.execute(asked.format("11_000")).fetchall() == [
        (11, False, False, 2_500), (12, True, True, 2_501)
    ]
    assert con.execute(asked.format("11_000, longest_gap_ms := 3_000")).fetchall() == [
        (11, False, False, 2_500), (12, False, False, 2_501)
    ]


@pytest.mark.parametrize("at_ms", [9_999, 12_001])
def test_a_place_is_never_guessed_before_or_after_the_readings(
    con: Connection, at_ms: int
) -> None:
    a_pull(con, player(1, 11, "Emberkin"), player(1, 12, "Stonewake"))
    put(con, "casts", stood(1, 0, 10_000, 11, 0, 0), stood(1, 1, 12_000, 11, 1_000, 0))

    # The second player was never seen at all.
    assert con.execute(
        f"SELECT actor_id, x, y, gap_ms FROM player_places_at({at_ms}) ORDER BY 1"
    ).fetchall() == [(11, None, None, None), (12, None, None, None)]


def test_places_are_asked_of_the_pulls_still_going(con: Connection) -> None:
    a_pull(con, player(1, 11, "Emberkin"))
    put(con, "fights", fight(2, end_ms=2 * PULL_MS + 10_000))
    put(con, "players", player(2, 11, "Emberkin"))

    asked = "SELECT fight_id, side, encounter_id, difficulty, kill, drawn FROM player_places_at"
    ours = ("ours", 3492, 5, False, False)
    assert con.execute(f"{asked}(10_000) ORDER BY 1").fetchall() == [(1, *ours), (2, *ours)]
    assert con.execute(f"{asked}(10_001)").fetchall() == [(1, *ours)]


def test_places_are_asked_at_the_moments_another_view_gives(con: Connection) -> None:
    for fight_id, at_ms in ((1, 10_000), (2, 20_000)):
        a_kill(con, fight_id, ends(fight_id, 0, at_ms))
        put(con, "players", player(fight_id, 11, "Emberkin"))
        put(con, "casts", stood(fight_id, 0, at_ms, 11, at_ms, 0))

    assert con.execute(
        "SELECT s.fight_id, p.x FROM enemy_spells s, LATERAL (FROM player_places_at(s.end_ms)) p "
        "WHERE p.report_code = s.report_code AND p.fight_id = s.fight_id ORDER BY 1"
    ).fetchall() == [(1, 100.0), (2, 200.0)]


@pytest.mark.parametrize("asker", ["f", "l", "p"])
def test_a_moment_is_the_asker_s_whatever_they_call_it(con: Connection, asker: str) -> None:
    """The names of the asker's table and column are also those of the function's own."""
    a_pull(con, player(1, 11, "Emberkin"))
    put(con, "casts", stood(1, 0, 10_000, 11, 1_000, 0))
    put(con, "damage_taken", healthy(0, 10_000, 11, 400))
    asked = f"(SELECT 10_000 AS start_ms, 10_000 AS end_ms, 0 AS gap_ms) {asker}"

    for start, end, gap in (
        ("start_ms", "end_ms", "gap_ms"),
        (f"{asker}.start_ms", f"{asker}.end_ms", f"{asker}.gap_ms"),
    ):
        assert con.execute(
            f"SELECT q.x FROM {asked}, "
            f"LATERAL (FROM player_places_at({start}, longest_gap_ms := {gap})) q"
        ).fetchall() == [(10.0,)]
        assert con.execute(
            f"SELECT q.life FROM {asked}, LATERAL (FROM lowest_life({start}, {end})) q"
        ).fetchall() == [(0.4,)]


def test_a_spell_hits_players_each_with_their_role_and_place(con: Connection) -> None:
    a_pull(
        con, player(1, 11, "Emberkin"),
        player(1, 12, "Stonewake", class_name="Warrior", spec="Protection", role="tank"),
    )
    put(con, "abilities", ability(900, "Extinguish"))
    put(
        con, "damage_taken",
        taken(1, 0, 10_000, 11, 5, resource_actor=2, x=1_050, y=-200),
        # The flag says these coordinates are the source's.
        taken(1, 1, 10_000, 12, 5, resource_actor=1, x=7_000, y=7_000),
        taken(1, 2, 10_020, 12, 5, resource_actor=2, tick=True),
    )

    assert con.execute(
        "SELECT ability_id, ability_name, occurrence, at_ms, at_s, actor_id, class_name, spec, "
        "role, x, y, tick FROM spell_hits ORDER BY at_ms, actor_id"
    ).fetchall() == [
        (900, "Extinguish", 1, 10_000, 10.0, 11, "Mage", "Frost", "damage", 10.5, -2.0, False),
        (900, "Extinguish", 1, 10_000, 10.0, 12, "Warrior", "Protection", "tank", None, None,
         False),
        (900, "Extinguish", 1, 10_020, 10.02, 12, "Warrior", "Protection", "tank", None, None,
         True),
    ]


def test_hits_half_a_second_apart_at_most_are_one_occurrence(con: Connection) -> None:
    a_pull(con, player(1, 11, "Emberkin"), player(1, 12, "Stonewake"))
    put(
        con, "damage_taken",
        taken(1, 0, 10_000, 11, 5), taken(1, 1, 10_500, 12, 5), taken(1, 2, 11_001, 11, 5),
        taken(1, 3, 11_100, 11, 5, ability_id=901),
    )

    assert con.execute(
        "SELECT ability_id, at_ms, occurrence FROM spell_hits ORDER BY at_ms"
    ).fetchall() == [(900, 10_000, 1), (900, 10_500, 1), (900, 11_001, 2), (901, 11_100, 1)]


def test_a_spell_that_strikes_every_second_has_an_occurrence_a_strike(con: Connection) -> None:
    a_pull(con, player(1, 11, "Emberkin"), player(1, 12, "Stonewake"))
    put(
        con, "damage_taken",
        *(taken(1, 2 * n, 10_000 + 989 * n, 11, 5, tick=True) for n in range(3)),
        *(taken(1, 2 * n + 1, 10_003 + 989 * n, 12, 5, tick=True) for n in range(3)),
    )

    assert con.execute(
        "SELECT occurrence, players FROM spell_hit_counts ORDER BY occurrence"
    ).fetchall() == [(1, 2), (2, 2), (3, 2)]


def test_a_player_of_no_known_role_is_counted_among_the_players_alone(con: Connection) -> None:
    a_pull(con, player(1, 11, "Emberkin", role=None), player(1, 12, "Stonewake"))
    put(con, "damage_taken", taken(1, 0, 10_000, 11, 5), taken(1, 1, 10_000, 12, 5))

    assert con.execute(
        "SELECT players, tanks, healers, damage FROM spell_hit_counts"
    ).fetchall() == [(2, 0, 0, 1)]


def test_a_hit_that_took_nothing_is_said_to(con: Connection) -> None:
    a_pull(con, player(1, 11, "Emberkin"))
    put(
        con, "damage_taken",
        taken(1, 0, 10_000, 11, 5), taken(1, 1, 20_000, 11, 0, absorbed=5),
        taken(1, 2, 30_000, 11, 0, hit_type=7),
    )

    assert con.execute("SELECT took FROM spell_hits ORDER BY at_ms").fetchall() == [
        (True,), (True,), (False,)
    ]


def test_a_hit_players_deal_themselves_is_no_spell_s(con: Connection) -> None:
    a_pull(con, player(1, 11, "Emberkin"))
    put(
        con, "damage_taken",
        taken(1, 0, 10_000, 11, 5, source_id=11), taken(1, 1, 20_000, 11, 5, source_id=None),
        # A pet is hit too, and is no player.
        taken(1, 2, 20_000, 44, 5),
    )

    assert con.execute("SELECT at_ms, actor_id FROM spell_hits").fetchall() == [(20_000, 11)]


def test_an_occurrence_counts_each_player_it_hits_once(con: Connection) -> None:
    a_pull(
        con, player(1, 11, "Emberkin"), player(1, 12, "Stonewake", role="tank"),
        player(1, 13, "Bríala", role="healer"), player(1, 14, "Кириллица"),
    )
    put(con, "abilities", ability(900, "Extinguish"))
    put(
        con, "damage_taken",
        taken(1, 0, 10_000, 11, 5), taken(1, 1, 10_010, 11, 5), taken(1, 2, 10_020, 12, 5),
        taken(1, 3, 10_300, 13, 5), taken(1, 4, 10_300, 14, 0), taken(1, 5, 30_000, 14, 5),
    )

    assert con.execute(
        "SELECT ability_name, occurrence, first_ms, last_ms, first_s, players, tanks, healers, "
        "damage, took FROM spell_hit_counts ORDER BY occurrence"
    ).fetchall() == [
        ("Extinguish", 1, 10_000, 10_300, 10.0, 4, 1, 1, 2, 3),
        ("Extinguish", 2, 30_000, 30_000, 30.0, 1, 0, 0, 1, 1),
    ]


def healthy(seq: int, at_ms: int, actor_id: int, left: int, **changes: Any) -> dict[str, Any]:
    """A hit that states what is left of its victim's thousand hit points."""
    return taken(
        1, seq, at_ms, actor_id, 5,
        **{"resource_actor": 2, "hit_points": left, "max_hit_points": 1_000, **changes},
    )


LOWEST = "SELECT life, actor_id, role, at_ms, at_s, deaths FROM lowest_life({}, {})"


def test_the_lowest_life_is_the_lowest_share_stated_in_the_window(con: Connection) -> None:
    a_pull(con, player(1, 11, "Emberkin"), player(1, 12, "Stonewake", role="tank"))
    put(
        con, "damage_taken",
        healthy(0, 9_999, 11, 50), healthy(1, 10_000, 11, 400),
        # Fewer hit points, but a greater share of a smaller life.
        healthy(2, 11_000, 12, 300, max_hit_points=500), healthy(3, 20_001, 11, 100),
    )

    assert con.execute(LOWEST.format("10_000", "20_000")).fetchall() == [
        (0.4, 11, "damage", 10_000, 10.0, 0)
    ]
    assert con.execute(LOWEST.format("9_999", "20_000")).fetchall()[0][0] == 0.05
    assert con.execute(LOWEST.format("10_000", "20_001")).fetchall()[0][0] == 0.1


def test_a_player_s_own_cast_states_their_life_too(con: Connection) -> None:
    a_pull(con, player(1, 11, "Emberkin"))
    put(con, "damage_taken", healthy(0, 10_000, 11, 400))
    lives = {"hit_points": 250, "max_hit_points": 1_000}
    put(
        con, "casts", {**stood(1, 0, 12_000, 11, 0, 0), **lives},
        # The life of the cast's target, or of a pet, is not a player's who cast it.
        {**stood(1, 1, 13_000, 11, 0, 0), **lives, "hit_points": 10, "resource_actor": 2},
        {**stood(1, 2, 13_000, 44, 0, 0), **lives, "hit_points": 10},
    )

    assert con.execute(LOWEST.format("10_000", "20_000")).fetchall() == [
        (0.25, 11, "damage", 12_000, 12.0, 0)
    ]


def test_the_life_a_hit_states_of_its_source_is_not_its_victim_s(con: Connection) -> None:
    a_pull(con, player(1, 11, "Emberkin"))
    put(
        con, "damage_taken",
        healthy(0, 10_000, 11, 400), healthy(1, 11_000, 11, 10, resource_actor=1),
    )

    assert con.execute(LOWEST.format("10_000", "20_000")).fetchall()[0][:1] == (0.4,)


def test_the_dead_are_counted_beside_the_lowest_of_the_living(con: Connection) -> None:
    a_pull(con, player(1, 11, "Emberkin"), player(1, 12, "Stonewake"))
    put(
        con, "damage_taken",
        healthy(0, 10_000, 11, 400), healthy(1, 11_000, 12, 0, overkill=300),
    )
    put(con, "death_kinds", death(1, 12, 1, 11_000), death(1, 11, 2, 20_001))

    assert con.execute(LOWEST.format("10_000", "20_000")).fetchall() == [
        (0.4, 11, "damage", 10_000, 10.0, 1)
    ]


def test_a_window_has_a_row_for_each_pull_still_going_when_it_opens(con: Connection) -> None:
    a_pull(con, player(1, 11, "Emberkin"))
    put(con, "fights", fight(2, end_ms=2 * PULL_MS + 9_999), fight(3))
    put(con, "damage_taken", healthy(0, 10_000, 11, 400))

    assert con.execute(
        "SELECT fight_id, side, encounter_id, difficulty, kill, drawn, life, deaths "
        "FROM lowest_life(10_000, 20_000) ORDER BY 1"
    ).fetchall() == [
        (1, "ours", 3492, 5, False, False, 0.4, 0), (3, "ours", 3492, 5, False, False, None, 0)
    ]

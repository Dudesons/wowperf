# ABOUTME: The lab's views, each on a small database built inside the test.
# ABOUTME: Each view's rows, what it counts up to the loss and what it leaves out past it.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import (
    CODE,
    PULL_MS,
    ability,
    actor,
    dealt,
    death,
    fight,
    first_kill,
    life,
    player,
    put,
    reach,
    reference,
    state,
    taken,
    window,
)
from tests.lab.speeds import core_speeds, view_speeds
from wowperf.lab import mechanics
from wowperf.lab.database import Connection
from wowperf.lab.store import connect
from wowperf.lab.views import VIEWS


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def test_connecting_creates_every_view(con: Connection) -> None:
    views = con.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_type = 'VIEW'"
    ).fetchall()

    assert {name for (name,) in views} == {
        "positions", *VIEWS, *(view for mechanic in mechanics.MECHANICS for view in mechanic.views)
    }


def test_a_lost_wipe_counts_its_deaths_up_to_the_loss_and_says_when_it_was_lost(
    con: Connection,
) -> None:
    put(con, "fights", fight(1))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000), death(1, 12, 2, 41_000), death(1, 13, 3, 52_000),
        death(1, 14, 4, 63_000, is_loss=True), death(1, 11, 5, 70_000, before_loss=False),
    )

    rows = con.execute(
        "SELECT fight_id, duration_ms, roster_deaths, deaths_before_loss, lost_at_ms "
        "FROM wipe_summary"
    ).fetchall()

    assert rows == [(1, 240_000, 5, 4, 63_000)]


def test_a_pull_without_a_death_is_summarised_with_no_loss(con: Connection) -> None:
    put(con, "fights", fight(2, kill=True))

    rows = con.execute(
        "SELECT fight_id, kill, roster_deaths, deaths_before_loss, lost_at_ms FROM wipe_summary"
    ).fetchall()

    assert rows == [(2, True, 0, 0, None)]


def test_a_pull_says_why_it_was_lost_and_at_the_call_counts_only_what_came_before(
    con: Connection,
) -> None:
    """At the call, the fall it is dated at is the loss and is not counted."""
    put(con, "fights", fight(1), fight(2), fight(3, kill=True))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000),
        death(1, 12, 2, 41_000, "fall", killing_ability_id=None),
        death(1, 13, 3, 52_000, "fall", killing_ability_id=None, before_loss=False,
              is_loss=True, loss_reason="wipe_call"),
        death(1, 14, 4, 53_000, "fall", killing_ability_id=None, before_loss=False),
        death(2, 11, 1, 30_000), death(2, 12, 2, 40_000), death(2, 13, 3, 50_000),
        death(2, 14, 4, 60_000, is_loss=True, loss_reason="fourth_death"),
        death(2, 11, 5, 70_000, before_loss=False),
    )

    rows = con.execute(
        "SELECT fight_id, roster_deaths, deaths_before_loss, lost_at_ms, loss_reason "
        "FROM wipe_summary ORDER BY fight_id"
    ).fetchall()

    assert rows == [
        (1, 4, 2, 52_000, "wipe_call"),
        (2, 5, 4, 60_000, "fourth_death"),
        (3, 0, 0, None, None),
    ]


def test_a_death_reads_with_its_player_its_ability_and_its_moment_into_the_pull(
    con: Connection,
) -> None:
    put(con, "fights", fight(1))
    put(con, "players", player(1, 11, "Emberkin"))
    put(con, "abilities", ability(900, "Venom Bolt"))
    put(con, "death_kinds", death(1, 11, 1, 30_000, "one_shot"))

    rows = con.execute(
        "SELECT name, server, class_name, spec, at_ms, kind, ability_name, encounter_id, side "
        "FROM death_detail"
    ).fetchall()

    assert rows == [
        ("Emberkin", "Hyjal", "Mage", "Frost", 30_000, "one_shot", "Venom Bolt", 3492, "ours")
    ]


def test_a_killing_ability_the_report_does_not_name_reads_as_null(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(con, "players", player(1, 11, "Emberkin"))
    put(con, "death_kinds", death(1, 11, 1, 30_000, killing_ability_id=None))

    assert con.execute("SELECT ability_name FROM death_detail").fetchall() == [(None,)]


def test_killing_abilities_count_deaths_before_the_loss_by_kind_on_each_side(
    con: Connection,
) -> None:
    put(con, "fights", fight(1), fight(2), fight(3, side="others"))
    put(con, "abilities", ability(900, "Venom Bolt"), ability(901, "Acidic Expulsion"))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000, "burst"),
        death(1, 12, 2, 40_000, "burst"),
        death(1, 13, 3, 50_000, "one_shot", killing_ability_id=901),
        death(1, 14, 4, 60_000, "attrition", is_loss=True),
        death(1, 11, 5, 70_000, "scripted", before_loss=False),
        death(2, 12, 1, 20_000, "burst"),
        death(3, 31, 1, 20_000, "burst"),
    )

    rows = con.execute(
        "SELECT ability_name, deaths, scripted, one_shot, burst, attrition, unjudged "
        "FROM killing_abilities WHERE side = 'ours' ORDER BY deaths DESC"
    ).fetchall()
    others = con.execute(
        "SELECT ability_name, deaths FROM killing_abilities WHERE side = 'others'"
    ).fetchall()

    assert rows == [
        ("Venom Bolt", 4, 0, 0, 3, 1, 0),
        ("Acidic Expulsion", 1, 0, 1, 0, 0, 0),
    ]
    assert others == [("Venom Bolt", 1)]


def test_falls_before_the_loss_are_counted_apart_in_the_row_that_names_no_ability(
    con: Connection,
) -> None:
    put(con, "fights", fight(1))
    put(con, "abilities", ability(900, "Venom Bolt"))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000, "fall", killing_ability_id=None),
        death(1, 12, 2, 40_000, "unjudged", killing_ability_id=None),
        death(1, 13, 3, 50_000, "burst"),
        death(1, 14, 4, 60_000, "fall", killing_ability_id=None, before_loss=False,
              is_loss=True, loss_reason="wipe_call"),
    )

    rows = con.execute(
        "SELECT ability_name, deaths, fall, unjudged, burst FROM killing_abilities "
        "ORDER BY deaths DESC"
    ).fetchall()

    assert rows == [(None, 2, 1, 1, 0), ("Venom Bolt", 1, 0, 0, 1)]


def speeds(con: Connection) -> list[tuple[int, int, int]]:
    """The view's rows, a player, a time and its hits. The core's rule reads the same base
    and must give the same."""
    rows = view_speeds(con)
    assert rows == core_speeds(con)
    return [(actor, took_ms, hits) for _, _, actor, took_ms, hits in rows]


def test_a_death_took_as_long_as_the_last_seventy_percent_of_its_life_did(
    con: Connection,
) -> None:
    """Design `2026-12-23-lab-readability-design.md` section 4.1, on a life of a million: read
    back from the death, the hits are those it takes to reach 700 000, the first left out."""
    put(con, "fights", fight(1))
    put(con, "death_kinds", death(1, 11, 1, 30_000))
    put(
        con, "damage_taken",
        taken(1, 1, 20_000, 11, 900_000),
        taken(1, 2, 28_800, 11, 300_000),
        taken(1, 3, 29_500, 11, 200_000),
        taken(1, 4, 30_000, 11, 200_000),
        # After the death, on another player, and in another pull: none of them counts.
        taken(1, 5, 30_001, 11, 900_000),
        taken(1, 6, 29_900, 12, 900_000),
        taken(2, 1, 29_900 - PULL_MS, 11, 900_000),
    )

    assert speeds(con) == [(11, 1_200, 3)]


def test_an_absorb_counts_in_the_life_taken_and_overkill_does_not(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(con, "death_kinds", death(1, 11, 1, 30_000), death(1, 12, 2, 40_000))
    put(
        con, "damage_taken",
        taken(1, 1, 29_000, 11, 0, absorbed=500_000), taken(1, 2, 30_000, 11, 200_000),
        taken(1, 3, 37_000, 12, 600_000),
        taken(1, 4, 40_000, 12, 100_000, overkill=900_000),
    )

    assert speeds(con) == [(11, 1_000, 2), (12, 3_000, 2)]


def test_of_two_hits_at_one_instant_the_later_of_the_stream_is_the_nearer_the_death(
    con: Connection,
) -> None:
    put(con, "fights", fight(1))
    put(con, "death_kinds", death(1, 11, 1, 30_000))
    put(con, "damage_taken", taken(1, 1, 30_000, 11, 100_000), taken(1, 2, 30_000, 11, 800_000))

    assert speeds(con) == [(11, 0, 1)]


def test_a_death_has_no_time_when_too_little_was_taken_in_the_minute_before_it(
    con: Connection,
) -> None:
    put(con, "fights", fight(1))
    put(
        con, "death_kinds",
        death(1, 11, 1, 90_000, "attrition"), death(1, 12, 2, 91_000, "attrition"),
    )
    put(
        con, "damage_taken",
        taken(1, 1, 29_999, 11, 600_000), taken(1, 2, 90_000, 11, 100_000),
        taken(1, 3, 31_000, 12, 600_000), taken(1, 4, 91_000, 12, 100_000),
    )

    assert speeds(con) == [(12, 60_000, 2)]


def test_only_a_death_counted_before_the_loss_and_judged_by_its_window_has_a_time(
    con: Connection,
) -> None:
    """A single blow says how it killed by itself, and a fall or an unjudged death has no
    blow to read."""
    kinds = ("scripted", "one_shot", "fall", "unjudged", "burst")
    put(con, "fights", fight(1))
    put(
        con, "death_kinds",
        *(death(1, 11 + place, place + 1, 30_000, kind) for place, kind in enumerate(kinds)),
        death(1, 16, 6, 30_000, before_loss=False),
    )
    put(
        con, "damage_taken",
        *(taken(1, place, 30_000, 11 + place, 900_000) for place in range(6)),
    )

    assert speeds(con) == [(15, 0, 1)]


@pytest.mark.parametrize("first", ["burst", "one_shot"])
def test_a_second_death_has_no_time_when_its_own_life_does_not_make_the_share(
    con: Connection, first: str
) -> None:
    """The first death ends the life before it, whether or not the view times its kind."""
    put(con, "fights", fight(1))
    put(con, "death_kinds", death(1, 11, 1, 10_000, first), death(1, 11, 2, 40_000))
    put(con, "damage_taken", taken(1, 1, 10_000, 11, 900_000), taken(1, 2, 40_000, 11, 500_000))

    assert con.execute(
        "SELECT ts FROM death_speed WHERE ts = ?", [PULL_MS + 40_000]
    ).fetchall() == []
    assert speeds(con) == ([(11, 0, 1)] if first == "burst" else [])


def test_a_second_death_reads_only_the_hits_of_its_own_life(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(con, "death_kinds", death(1, 11, 1, 10_000, "one_shot"), death(1, 11, 2, 40_000))
    put(
        con, "damage_taken",
        taken(1, 1, 10_000, 11, 900_000),
        taken(1, 2, 39_000, 11, 400_000),
        taken(1, 3, 40_000, 11, 400_000),
    )

    assert speeds(con) == [(11, 1_000, 2)]


def test_a_hit_that_took_nothing_is_not_one_of_those_that_took_the_life(
    con: Connection,
) -> None:
    """A hit wholly absorbed took life from the shield, and is one."""
    put(con, "fights", fight(1))
    put(con, "death_kinds", death(1, 11, 1, 30_000), death(1, 12, 2, 40_000))
    put(
        con, "damage_taken",
        taken(1, 1, 29_000, 11, 400_000),
        taken(1, 2, 29_500, 11, 0),
        taken(1, 3, 30_000, 11, 400_000),
        taken(1, 4, 39_000, 12, 400_000),
        taken(1, 5, 39_500, 12, 0, absorbed=100_000),
        taken(1, 6, 40_000, 12, 400_000),
    )

    assert speeds(con) == [(11, 1_000, 2), (12, 1_000, 3)]


def test_a_death_s_detail_and_a_pull_s_loss_carry_the_time_it_took(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(con, "death_kinds", death(1, 11, 1, 30_000), death(1, 12, 2, 40_000, is_loss=True))
    put(con, "pull_reach", reach(1, "lost", 40_000))
    put(con, "damage_taken", taken(1, 1, 39_600, 12, 800_000), taken(1, 2, 40_000, 12, 1))

    for view in ("death_detail", "counted_deaths"):
        assert con.execute(
            f"SELECT death_order, took_ms, hits FROM {view} ORDER BY death_order"
        ).fetchall() == [(1, None, None), (2, 400, 2)]
    assert con.execute("SELECT loss_took_ms FROM boss_pulls").fetchall() == [(400,)]


def test_defensive_states_are_pooled_per_player_and_ability_up_to_each_loss(
    con: Connection,
) -> None:
    """Pooled by the dying player's name and server, not by actor id: the same player
    can carry another id in another pull, as across reports."""
    put(con, "fights", fight(1), fight(2))
    put(con, "players", player(1, 11, "Emberkin"), player(2, 21, "Emberkin"))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000), death(1, 11, 5, 70_000, before_loss=False),
        death(2, 21, 1, 20_000),
    )
    put(
        con, "death_defensives",
        state(1, 11, 30_000, "Ice Block", "ready", ability_id=45438),
        state(1, 11, 70_000, "Ice Block", "ready", ability_id=45438),
        state(2, 21, 20_000, "Ice Block", "cooldown", ability_id=45438, seconds=40.0),
        state(1, 11, 30_000, "healthstone", "pressed", grp="consumable", seconds=2.0),
    )

    rows = con.execute(
        "SELECT name, server, grp, ability_name, deaths, ready, held, faded, pressed, "
        "cooldown, unjudged, unseen FROM pooled_defensives ORDER BY grp, ability_name"
    ).fetchall()

    assert rows == [
        ("Emberkin", "Hyjal", "consumable", "healthstone", 1, 0, 0, 0, 1, 0, 0, 0),
        ("Emberkin", "Hyjal", "own", "Ice Block", 2, 1, 0, 0, 0, 1, 0, 0),
    ]


def test_an_external_is_pooled_per_owner_not_folded_across_teammates(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(con, "players", player(1, 11, "Emberkin"))
    put(con, "death_kinds", death(1, 11, 1, 30_000))
    put(
        con, "death_defensives",
        state(1, 11, 30_000, "Pain Suppression", "ready", grp="external", owner_id=12,
              ability_id=33206),
        state(1, 11, 30_000, "Pain Suppression", "cooldown", grp="external", owner_id=13,
              ability_id=33206),
    )

    rows = con.execute(
        "SELECT owner_id, deaths, ready, cooldown FROM pooled_defensives "
        "WHERE grp = 'external' ORDER BY owner_id"
    ).fetchall()

    assert rows == [(12, 1, 1, 0), (13, 1, 0, 1)]


def test_a_lost_pull_carries_its_reach_its_phase_and_the_death_it_was_lost_at(
    con: Connection,
) -> None:
    put(con, "fights", fight(1, last_phase=2, report_start_ms=86_400_000))
    put(con, "abilities", ability(900, "Venom Bolt"))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000), death(1, 12, 2, 41_000), death(1, 13, 3, 52_000),
        death(1, 14, 4, 63_000, is_loss=True, kind="one_shot", loss_reason="fourth_death"),
    )
    put(con, "pull_reach", reach(1, "lost", 63_000, 1, since_phase_ms=63_000))

    rows = con.execute(
        "SELECT fight_id, side, encounter_id, difficulty, boss_name, kill, deaths_before_loss, "
        "loss_reason, report_start_ms, last_phase, outcome, reach_ms, phase_id, phase_name, "
        "since_phase_ms, loss_kind, loss_ability FROM boss_pulls"
    ).fetchall()

    assert rows == [
        (
            1, "ours", 3492, 5, "Ula'tek", False, 4, "fourth_death", 86_400_000, 2, "lost",
            63_000, 1, "Stage One", 63_000, "one_shot", "Venom Bolt",
        )
    ]


def test_a_reset_pull_names_no_death_it_was_lost_at(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(con, "death_kinds", death(1, 11, 1, 30_000))
    put(con, "pull_reach", reach(1, "reset", 240_000, None))

    rows = con.execute(
        "SELECT outcome, reach_ms, phase_id, loss_kind, loss_ability FROM boss_pulls"
    ).fetchall()

    assert rows == [("reset", 240_000, None, None, None)]


def test_a_phase_opens_where_it_first_opened_in_the_pull(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(
        con, "phase_windows",
        window(1, 0, 1, 0, 100_000), window(1, 1, 2, 100_000, 150_000),
        window(1, 2, 1, 150_000, 200_000), window(1, 3, 2, 200_000, 240_000),
    )

    rows = con.execute(
        "SELECT fight_id, side, encounter_id, difficulty, phase_id, name, opened_at_ms "
        "FROM phase_openings ORDER BY phase_id"
    ).fetchall()

    assert rows == [
        (1, "ours", 3492, 5, 1, "Stage One", 0),
        (1, "ours", 3492, 5, 2, "Stage Two", 100_000),
    ]


def test_counted_deaths_stop_at_the_loss_and_say_whether_an_own_defensive_was_ready(
    con: Connection,
) -> None:
    put(con, "fights", fight(1))
    put(
        con, "players",
        player(1, 11, "Emberkin"), player(1, 12, "Stonewake", role="tank"),
        player(1, 13, "Bríala", role="healer"),
    )
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000), death(1, 12, 2, 41_000), death(1, 13, 3, 52_000),
        death(1, 11, 4, 70_000, before_loss=False),
    )
    put(
        con, "death_defensives",
        # Ready and own: counted. Pressed, or ready but a teammate's external: not.
        state(1, 11, 30_000, "Ice Block", "ready"),
        state(1, 12, 41_000, "Shield Wall", "pressed"),
        state(1, 13, 52_000, "Pain Suppression", "ready", grp="external", owner_id=12),
    )

    rows = con.execute(
        "SELECT fight_id, actor_id, name, server, role, death_order, at_ms, kind, "
        "killing_ability_id, own_ready FROM counted_deaths ORDER BY death_order"
    ).fetchall()

    assert rows == [
        (1, 11, "Emberkin", "Hyjal", "damage", 1, 30_000, "burst", 900, True),
        (1, 12, "Stonewake", "Hyjal", "tank", 2, 41_000, "burst", 900, False),
        (1, 13, "Bríala", "Hyjal", "healer", 3, 52_000, "burst", 900, False),
    ]


def test_a_player_s_pulls_are_counted_by_name_and_server_with_their_latest_known_role(
    con: Connection,
) -> None:
    put(con, "fights", fight(1), fight(2), fight(3))
    put(
        con, "players",
        player(1, 11, "Emberkin", role="healer"),
        player(2, 11, "Emberkin", role="damage"),
        # The log gave no spec on the latest pull: the latest role known stands.
        player(3, 11, "Emberkin", role=None, spec=None),
        player(1, 12, "Emberkin", server="Dalaran"),
    )

    rows = con.execute(
        "SELECT side, encounter_id, difficulty, name, server, pulls, role FROM player_pulls "
        "ORDER BY server"
    ).fetchall()

    assert rows == [
        ("ours", 3492, 5, "Emberkin", "Dalaran", 1, "damage"),
        ("ours", 3492, 5, "Emberkin", "Hyjal", 3, "damage"),
    ]


def test_an_add_s_life_reads_with_its_pull_and_its_type_s_name(con: Connection) -> None:
    put(con, "fights", fight(1), fight(2, difficulty=4))
    # The store copies the report's actors onto each pull: a join that ignores the pull
    # would read each life once per copy.
    put(
        con, "actors",
        actor(1, 701, "Blightscale Rawling"), actor(2, 701, "Blightscale Rawling"),
    )
    put(
        con, "add_lives",
        life(1, 701, 0, 40_000, 52_000, state_at_loss="killed"),
        life(1, 701, 1, 41_000, None),
        life(2, 701, 0, 30_000, None, wave=2),
    )

    rows = con.execute(
        "SELECT fight_id, side, encounter_id, difficulty, actor_id, game_id, name, instance, "
        "arrival_ms, death_ms, wave, state_at_loss FROM boss_adds ORDER BY fight_id, instance"
    ).fetchall()

    assert rows == [
        (1, "ours", 3492, 5, 701, 900_701, "Blightscale Rawling", 0, 40_000, 52_000, 1,
         "killed"),
        (1, "ours", 3492, 5, 701, 900_701, "Blightscale Rawling", 1, 41_000, None, 1, "alive"),
        (2, "ours", 3492, 4, 701, 900_701, "Blightscale Rawling", 0, 30_000, None, 2, "alive"),
    ]


def test_the_time_spent_in_each_phase_stops_at_the_loss(con: Connection) -> None:
    put(con, "fights", fight(1), fight(2), fight(3), fight(4))
    put(
        con, "pull_reach",
        reach(1, "lost", 200_000), reach(2, "lost", 30_000, None), reach(3, "kill", 240_000),
        reach(4, "lost", 60_000),
    )
    put(
        con, "phase_windows",
        window(1, 0, 1, 0, 100_000), window(1, 1, 2, 100_000, 150_000),
        window(1, 2, 1, 150_000, 240_000), window(3, 0, 1, 20_000, 240_000),
        window(4, 0, 1, 0, 100_000), window(4, 1, 2, 100_000, 240_000),
    )

    rows = con.execute(
        "SELECT fight_id, phase_id, phase_name, spent_ms FROM phase_time "
        "ORDER BY fight_id, phase_id NULLS LAST"
    ).fetchall()

    # Pull 1 went back to Stage One and was lost 50 s into it; pull 2 names no phase; pull
    # 3's only window opens 20 s in; pull 4 was lost before its Stage Two opened.
    assert rows == [
        (1, 1, "Stage One", 150_000),
        (1, 2, "Stage Two", 50_000),
        (2, None, None, 30_000),
        (3, 1, "Stage One", 220_000),
        (3, None, None, 20_000),
        (4, 1, "Stage One", 60_000),
    ]


def test_the_time_spent_says_which_phase_is_an_intermission(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(con, "pull_reach", reach(1, "lost", 200_000))
    put(
        con, "phase_windows",
        window(1, 0, 1, 20_000, 100_000),
        window(1, 1, 3, 100_000, 240_000, is_intermission=True),
    )

    rows = con.execute(
        "SELECT phase_id, is_intermission FROM phase_time ORDER BY phase_id NULLS LAST"
    ).fetchall()

    assert rows == [(1, False), (3, True), (None, None)]


def test_a_phase_come_back_to_is_lived_on_from_where_it_was_left(con: Connection) -> None:
    put(
        con, "phase_windows",
        window(1, 0, 1, 10_000, 100_000), window(1, 1, 2, 100_000, 150_000),
        window(1, 2, 1, 150_000, 170_000), window(1, 3, 1, 180_000, 240_000),
        window(2, 0, 1, 0, 50_000),
    )

    rows = con.execute(
        "SELECT fight_id, seq, phase_id, lived_ms FROM phase_visits ORDER BY fight_id, seq"
    ).fetchall()

    assert rows == [
        (1, 0, 1, 0), (1, 1, 2, 0), (1, 2, 1, 90_000), (1, 3, 1, 110_000), (2, 0, 1, 0)
    ]


def test_a_counted_death_is_read_in_the_phase_it_came_in_with_no_player(con: Connection) -> None:
    put(con, "fights", fight(1), fight(2))
    put(
        con, "phase_windows",
        window(1, 0, 1, 10_000, 100_000), window(1, 1, 2, 100_000, 150_000),
        window(1, 2, 1, 150_000, 240_000),
    )
    put(con, "abilities", ability(900, "Venom Bolt"))
    put(con, "players", player(1, 11, "Emberkin"))
    put(con, "death_defensives", state(1, 11, 100_000, "Barrier", "ready"))
    put(
        con, "death_kinds",
        death(1, 12, 1, 5_000), death(1, 11, 2, 100_000),
        death(1, 13, 3, 160_000, killing_ability_id=None, is_loss=True),
        death(1, 14, 4, 170_000, before_loss=False), death(2, 11, 1, 30_000),
    )

    rows = con.execute("SELECT * FROM phase_deaths ORDER BY fight_id, death_order")

    # Pull 1's first death came before its log opened a phase, its second at the moment Stage
    # Two opened, its third back in Stage One; its fourth came after the loss. Pull 2 names no
    # phase.
    assert [column[0] for column in rows.description or ()] == [
        "report_code", "fight_id", "side", "encounter_id", "difficulty", "death_order", "at_ms",
        "phase_id", "in_phase_ms", "ability_id", "ability", "own_ready",
    ]
    # Pull 1 had lived 90 s of Stage One when it came back to it.
    assert [row[1:2] + row[5:] for row in rows.fetchall()] == [
        (1, 1, 5_000, None, 5_000, 900, "Venom Bolt", False),
        (1, 2, 100_000, 2, 0, 900, "Venom Bolt", True),
        (1, 3, 160_000, 1, 100_000, None, None, False),
        (2, 1, 30_000, None, 30_000, 900, "Venom Bolt", False),
    ]


def test_a_target_s_damage_counts_shields_once_by_phase_up_to_the_loss(
    con: Connection,
) -> None:
    put(con, "fights", fight(1), fight(2))
    put(con, "pull_reach", reach(1, "lost", 200_000, 2), reach(2, "lost", 30_000, None))
    put(con, "phase_windows", window(1, 0, 1, 0, 100_000), window(1, 1, 2, 100_000, 240_000))
    put(
        con, "actors",
        actor(1, 701, "Blightscale Rawling"),
        # A second actor of the same type: one game id, one target.
        actor(1, 704, "Blightscale Rawling", game_id=900_701),
        actor(1, 702, "Ula'tek", sub_type="Boss"),
        actor(1, 11, "Emberkin", "Player"),
        actor(1, 12, "Stonewake", "Player"),
        actor(1, 13, "Imp", "Pet", pet_owner=11),
        actor(2, 701, "Blightscale Rawling"),
    )
    put(
        con, "damage_done",
        # Overkill lies inside the amount, and is never added to it.
        dealt(1, 0, 10_000, 11, 701, 1_000, absorbed=500, overkill=150),
        dealt(1, 1, 20_000, 13, 704, 300),
        dealt(1, 2, 30_000, 12, 702, 4_000),
        # A second attribution of damage another row counts: left out of the target's.
        dealt(1, 3, 40_000, 12, 701, 200, support_id=11, subtracts=True),
        # A hit on a friendly player: no target of ours.
        dealt(1, 4, 50_000, 11, 12, 50),
        dealt(1, 5, 60_000, 11, 701, 100, subtracts=False),
        # The moment Stage Two opens is Stage Two's.
        dealt(1, 6, 100_000, 11, 702, 2_000),
        # At the loss, then a millisecond after it.
        dealt(1, 7, 200_000, 11, 702, 700),
        dealt(1, 8, 200_001, 11, 702, 9_999),
        dealt(2, 0, 5_000, 11, 701, 800),
    )

    rows = con.execute(
        "SELECT fight_id, phase_id, game_id, name, is_boss, damage FROM target_damage "
        "ORDER BY fight_id, phase_id NULLS LAST, game_id"
    ).fetchall()

    assert rows == [
        (1, 1, 900_701, "Blightscale Rawling", False, 1_900),
        (1, 1, 900_702, "Ula'tek", True, 4_000),
        (1, 2, 900_702, "Ula'tek", True, 2_700),
        (2, None, 900_701, "Blightscale Rawling", False, 800),
    ]


def test_a_player_s_damage_takes_their_pets_and_the_support_they_give_not_what_they_get(
    con: Connection,
) -> None:
    put(con, "fights", fight(1), fight(2), fight(3))
    put(
        con, "pull_reach",
        reach(1, "lost", 200_000, 2), reach(2, "lost", 30_000, None), reach(3, "kill", 240_000),
    )
    put(
        con, "phase_windows",
        window(1, 0, 1, 0, 100_000), window(1, 1, 2, 100_000, 240_000),
        window(3, 0, 1, 0, 240_000),
    )
    for fight_id in (1, 2, 3):
        put(
            con, "actors",
            actor(fight_id, 701, "Blightscale Rawling"),
            actor(fight_id, 702, "Ula'tek", sub_type="Boss"),
            actor(fight_id, 11, "Emberkin", "Player"),
            actor(fight_id, 12, "Stonewake", "Player"),
            actor(fight_id, 13, "Imp", "Pet", pet_owner=11),
        )
        put(
            con, "players",
            player(fight_id, 11, "Emberkin"),
            player(fight_id, 12, "Stonewake", class_name="Evoker", spec="Augmentation"),
        )
    put(
        con, "damage_done",
        # Overkill lies inside the amount, and is never added to it.
        dealt(1, 0, 10_000, 11, 701, 1_000, overkill=90),
        # The pet's hits are its owner's.
        dealt(1, 1, 20_000, 13, 701, 400),
        dealt(1, 2, 25_000, 13, 702, 1_000),
        # Support: added to its source, taken from the player supported or the pet's owner.
        dealt(1, 3, 30_000, 12, 701, 300, support_id=11, subtracts=True, absorbed=20),
        dealt(1, 4, 35_000, 12, 702, 200, support_id=13, subtracts=True),
        # Support on a hit on a friendly player counts for no one.
        dealt(1, 5, 40_000, 12, 11, 70, support_id=11, subtracts=True),
        dealt(1, 6, 150_000, 11, 702, 5_000),
        # After the loss.
        dealt(1, 7, 210_000, 11, 702, 9_000),
        # The moment Stage Two opens, and the loss itself.
        dealt(1, 8, 100_000, 11, 702, 40),
        dealt(1, 9, 200_000, 11, 702, 7),
        dealt(2, 0, 10_000, 11, 701, 600),
        dealt(3, 0, 5_000, 11, 701, 250),
    )

    rows = con.execute(
        "SELECT report_code, name, server, phase_id, game_id, is_boss, damage "
        "FROM player_damage ORDER BY name, phase_id NULLS LAST, game_id"
    ).fetchall()

    # Summed over the report's pulls: pull 3's 250 joins pull 1's Stage One.
    assert rows == [
        (CODE, "Emberkin", "Hyjal", 1, 900_701, False, 1_330),
        (CODE, "Emberkin", "Hyjal", 1, 900_702, True, 800),
        (CODE, "Emberkin", "Hyjal", 2, 900_702, True, 5_047),
        (CODE, "Emberkin", "Hyjal", None, 900_701, False, 600),
        (CODE, "Stonewake", "Hyjal", 1, 900_701, False, 320),
        (CODE, "Stonewake", "Hyjal", 1, 900_702, True, 200),
    ]


def test_a_hit_is_credited_to_its_player_and_support_moved_whatever_the_moment(
    con: Connection,
) -> None:
    put(con, "fights", fight(1))
    put(
        con, "actors",
        actor(1, 11, "Emberkin", "Player"), actor(1, 12, "Stonewake", "Player"),
        actor(1, 13, "Imp", "Pet", pet_owner=11),
    )
    put(
        con, "damage_done",
        dealt(1, 0, 10_000, 11, 701, 1_000, absorbed=50, overkill=90),
        dealt(1, 1, 20_000, 13, 701, 400),
        # The Evoker's support on the pet's hit: theirs, and taken from the pet's owner.
        dealt(1, 2, 30_000, 12, 701, 300, support_id=13, subtracts=True, absorbed=20),
        # Nothing is cut here: this hit comes after the pull's end.
        dealt(1, 3, 900_000, 11, 701, 7),
    )

    rows = con.execute(
        "SELECT ts, target_id, actor_id, damage FROM player_hits ORDER BY ts, damage"
    ).fetchall()

    assert rows == [
        (PULL_MS + 10_000, 701, 11, 1_050),
        (PULL_MS + 20_000, 701, 11, 400),
        (PULL_MS + 30_000, 701, 11, -320),
        (PULL_MS + 30_000, 701, 12, 320),
        (PULL_MS + 900_000, 701, 11, 7),
    ]


def test_a_pull_s_item_level_is_its_players_mean_with_unknown_levels_left_out(
    con: Connection,
) -> None:
    """The mean, not the median: 700, 702 and 707 have a median of 702."""
    put(
        con, "players",
        player(1, 11, "Emberkin", item_level=700), player(1, 12, "Stonewake", item_level=702),
        player(1, 13, "Кириллица", item_level=707), player(1, 14, "Bríala", item_level=None),
        player(2, 11, "Emberkin", item_level=None),
    )

    rows = con.execute(
        "SELECT fight_id, item_level FROM pull_item_levels ORDER BY fight_id"
    ).fetchall()

    assert rows == [(1, 703.0), (2, None)]


def test_reference_pulls_lists_each_drawn_kill_of_another_guild_with_its_players_mean(
    con: Connection,
) -> None:
    """Pull 1 is listed. Pull 2 was named by no draw, pull 3 is ours, pull 4 carries no item
    level and pull 5 is no kill, so none of them is."""
    put(
        con, "fights",
        fight(1, side="others", kill=True, report_start_ms=5, end_ms=PULL_MS + 580_000),
        fight(2, side="others", kill=True),
        fight(3, kill=True),
        fight(4, side="others", kill=True),
        fight(5, side="others"),
    )
    put(
        con, "players",
        player(1, 11, "Bríala", item_level=335), player(1, 12, "Stonewake", item_level=336),
        player(2, 11, "Bríala"), player(3, 11, "Emberkin"),
        player(4, 11, "Bríala", item_level=None), player(5, 11, "Bríala"),
    )
    put(
        con, "reference_kills",
        reference(1, guild_id=7, board_item_level=335.5, duration_ms=600_000), reference(3),
        reference(4), reference(5),
    )

    rows = con.execute("SELECT * FROM reference_pulls").fetchall()

    # The partition is the board's, the start and duration the pull's own, as ours are read.
    # The board's own start follows, and no stored page names the guild's oldest kill.
    assert rows == [
        (CODE, 1, 3492, 5, 20, 2, 7, PULL_MS + 5, 580_000, 335.5, 335.5,
         "2026-12-21T10:00:00+00:00", PULL_MS, None),
    ]


def test_reference_pulls_gives_each_kill_its_guild_s_oldest_board_kill_at_its_level(
    con: Connection,
) -> None:
    """Guild 7's oldest kill at the kill's boss, difficulty, partition and size is the one at
    500; its kills at another partition, size, difficulty or boss are older and do not count.
    Guild 8 is named only at another partition, and guild 9 nowhere: both read NULL."""
    put(con, "fights", *(fight(index, side="others", kill=True) for index in (1, 2, 3)))
    put(con, "players", *(player(index, 11, "Bríala", item_level=335) for index in (1, 2, 3)))
    put(
        con, "reference_kills",
        reference(1, guild_id=7), reference(2, guild_id=8), reference(3, guild_id=9),
    )
    put(
        con, "guild_first_kills",
        first_kill(7, 500),
        first_kill(7, 100, wcl_partition=1),
        first_kill(7, 200, size=25),
        first_kill(7, 300, difficulty=4),
        first_kill(7, 400, encounter_id=3491),
        first_kill(8, 50, wcl_partition=1),
        first_kill(10, 10),
    )

    rows = con.execute(
        "SELECT fight_id, guild_first_start_ms FROM reference_pulls ORDER BY fight_id"
    ).fetchall()

    assert rows == [(1, 500), (2, None), (3, None)]

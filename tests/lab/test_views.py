# ABOUTME: The lab's views, each on a small database built inside the test.
# ABOUTME: Wipe summary, death detail, killing abilities and pooled defensives, cut at the loss.
# ABOUTME: Covers wipe_summary, death_detail, killing_abilities, pooled_defensives, boss_pulls,
# ABOUTME: phase_openings, counted_deaths and player_pulls.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import ability, death, fight, player, put, reach, state, window
from wowperf.lab.store import Connection, connect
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

    assert {name for (name,) in views} == {"positions", *VIEWS}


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
        "SELECT name, server, at_ms, kind, ability_name, encounter_id, side FROM death_detail"
    ).fetchall()

    assert rows == [("Emberkin", "Hyjal", 30_000, "one_shot", "Venom Bolt", 3492, "ours")]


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

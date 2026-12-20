# ABOUTME: The judgements a load stores beside each pull: the core's findings, kinds and defensives.
# ABOUTME: Run on the lab fixture's pull: one death, the Arcane mage's, and nothing pressed.

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tests.lab.fixture import CODE, provisioned
from tests.lab.test_store import loaded_rows, rewrite
from wowperf.lab.store import connect, load_report

Change = Callable[[dict[str, Any]], None]


def events_of(document: dict[str, Any]) -> list[dict[str, Any]]:
    """The event rows of a stored stream's single page."""
    report = document["responses"][0]["payload"]["reportData"]["report"]
    rows: list[dict[str, Any]] = report["events"]["data"]
    return rows


def loaded_after(tmp_path: Path, stream: str, change: Change, sql: str) -> list[tuple[object, ...]]:
    """Load the fixture's pull 22 after editing one of its stored streams."""
    store = provisioned(tmp_path / "raw")
    rewrite(tmp_path / "raw" / "ours" / CODE / "22" / f"{stream}.json", change)
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        return con.execute(sql).fetchall()
    finally:
        con.close()


def test_a_pull_s_findings_are_stored_in_the_order_the_core_returns_them(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path, "SELECT fight_id, seq, finding_id, confidence FROM findings ORDER BY seq"
    )

    assert rows == [
        (22, 0, "deaths.total", "measured"),
        (22, 1, "deaths.single.0", "measured"),
        (22, 2, "consumables.never.Emberkin", "inferred"),
        (22, 3, "healing.spikes", "derived"),
    ]


def test_a_finding_keeps_its_text_and_its_lists_as_json(tmp_path: Path) -> None:
    ((title, evidence, facts, slug),) = loaded_rows(
        tmp_path,
        "SELECT title, evidence, facts, player_slug FROM findings "
        "WHERE finding_id = 'deaths.single.0'",
    )

    assert title == "Emberkin died to Venom Bolt"
    assert isinstance(json.loads(str(evidence)), list)
    assert isinstance(json.loads(str(facts)), list)
    # The core's "" for a finding about nobody in particular is absent, not a value.
    assert slug is None


def test_each_roster_death_is_stored_with_its_kind_and_what_it_was_judged_from(
    tmp_path: Path,
) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT fight_id, actor_id, ts, death_order, before_loss, is_loss, kind, "
        "max_hit_points, killing_hit, window_damage, killing_ability_id FROM death_kinds",
    )

    assert rows == [(22, 11, 5_000, 1, True, False, "attrition", 1_000_000, 500, 500, 900)]


def test_a_killing_blow_of_most_of_a_life_is_stored_as_a_one_shot(tmp_path: Path) -> None:
    def hit_harder(document: dict[str, Any]) -> None:
        events_of(document)[0]["amount"] = 900_000

    rows = loaded_after(
        tmp_path, "DamageTaken", hit_harder, "SELECT kind, killing_hit FROM death_kinds"
    )

    assert rows == [("one_shot", 900_000)]


def test_at_each_death_every_own_defensive_and_every_teammate_s_external_is_stored(
    tmp_path: Path,
) -> None:
    """No consumable row: each category's window reaches before the pull's start, and
    the death card leaves such a category off rather than judging it."""
    rows = loaded_rows(
        tmp_path,
        "SELECT actor_id, ts, grp, owner_id, ability_id, name, state, seconds "
        "FROM death_defensives ORDER BY grp, ability_id",
    )

    assert rows == [
        (11, 5_000, "external", 12, 97462, "Rallying Cry", "unseen", None),
        (11, 5_000, "own", None, 45438, "Ice Block", "unseen", None),
        (11, 5_000, "own", None, 55342, "Mirror Image", "unseen", None),
        (11, 5_000, "own", None, 110959, "Greater Invisibility", "unseen", None),
        (11, 5_000, "own", None, 235450, "Prismatic Barrier", "unseen", None),
        (11, 5_000, "own", None, 342245, "Alter Time", "unseen", None),
    ]


def test_a_teammate_s_external_pressed_in_the_run_up_is_stored_with_how_long_before(
    tmp_path: Path,
) -> None:
    def rally(document: dict[str, Any]) -> None:
        events_of(document).append(
            {"type": "cast", "sourceID": 12, "targetID": -1, "abilityGameID": 97462,
             "timestamp": 4_000}
        )

    rows = loaded_after(
        tmp_path, "Casts", rally,
        "SELECT state, seconds FROM death_defensives WHERE grp = 'external'",
    )

    assert rows == [("pressed", 1.0)]


def test_players_carry_the_role_their_spec_plays(tmp_path: Path) -> None:
    rows = loaded_rows(tmp_path, "SELECT actor_id, role FROM players ORDER BY actor_id")

    assert rows == [(11, "damage"), (12, "tank")]


def test_loading_a_report_again_replaces_its_judgements(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw")
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        load_report(con, store, "ours", CODE)
        counts = [
            con.execute(f"SELECT count(*) FROM {table}").fetchall()
            for table in ("findings", "death_kinds", "death_defensives")
        ]
    finally:
        con.close()

    assert counts == [[(4,)], [(1,)], [(6,)]]

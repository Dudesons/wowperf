# ABOUTME: The judgements a load stores beside each pull: the core's findings, kinds and defensives.
# ABOUTME: Run on the lab fixture's pull: one death, the Arcane mage's, and nothing pressed.

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.lab.boss_files import use_boss_files
from tests.lab.fixture import CODE, LabApi, provisioned
from tests.lab.speeds import core_speeds, view_speeds
from tests.lab.test_store import loaded_reference, loaded_rows, rewrite
from wowperf.domain.analysis.death_kinds import DeathKind, DeathReading
from wowperf.domain.events import Death
from wowperf.lab.falls import LabKind, LabReading, LossReason
from wowperf.lab.judge import death_kind_rows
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


FALLS = """
encounter_id = {encounter}

[wipe_call]
suicide = "fall"
lead_seconds = 15
verified = "2026-12-20"
"""


def falls_on(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, encounter: int) -> None:
    """Leave the lab one boss file, reading falls on `encounter`."""
    use_boss_files(monkeypatch, tmp_path / "bosses", falls=FALLS.format(encounter=encounter))


def names_no_killing_ability(document: dict[str, Any]) -> None:
    for response in document["responses"]:
        for event in response["payload"]["reportData"]["report"]["events"]["data"]:
            event.pop("killingAbilityGameID", None)


def unnamed_death_of(tmp_path: Path, fight_id: int, sql: str) -> list[tuple[object, ...]]:
    """Load the fixture's pull `fight_id`, its one death naming no killing ability.

    The fixture places the Arcane mage twice before that death, by a cast and by a
    hit about a yard apart. The centre sits between them, both lie at the same distance
    from it, and that distance is the edge: the hit, the later, is at the edge.
    """
    store = provisioned(tmp_path / "raw", fight_ids=(fight_id,))
    rewrite(
        tmp_path / "raw" / "ours" / CODE / str(fight_id) / "Deaths.json",
        names_no_killing_ability,
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        return con.execute(sql).fetchall()
    finally:
        con.close()


DEATH = "SELECT kind, before_loss, is_loss, loss_reason, killing_ability_id FROM death_kinds"
RULE = "SELECT fight_id, wipe_call_suicide, wipe_call_lead_ms FROM fights"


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


@pytest.mark.parametrize(
    ("hit_at_ms", "expected"), [(2_000, ("burst", 3_000)), (1_999, ("attrition", 3_001))]
)
def test_the_time_a_death_took_agrees_with_its_stored_kind_at_the_window_s_edge(
    tmp_path: Path, hit_at_ms: int, expected: tuple[str, int]
) -> None:
    """The load judges a burst over its own window and the view times the same damage after
    it: a burst timed past that window, or an attrition within it, would be two rules."""

    def most_of_a_life(document: dict[str, Any]) -> None:
        rows = events_of(document)
        rows.insert(0, {**rows[0], "timestamp": hit_at_ms, "amount": 700_000, "absorbed": 0})

    store = provisioned(tmp_path / "raw")
    # The judgement reads one copy of the stream, and the table is filled from the other.
    for stream in ("DamageTaken", "DamageTakenPositions"):
        rewrite(tmp_path / "raw" / "ours" / CODE / "22" / f"{stream}.json", most_of_a_life)
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        rows = con.execute("SELECT kind, took_ms FROM death_detail").fetchall()
        view, core = view_speeds(con), core_speeds(con)
    finally:
        con.close()

    assert rows == [expected]
    # The core's rule times the loaded pull as the view does, hit for hit.
    assert view == core
    assert [(fight, actor, took_ms) for _, fight, actor, took_ms, _ in view] == [
        (22, 11, expected[1])
    ]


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
        (11, 5_000, "own", None, 235450, "Prismatic Barrier", "unseen", None),
        (11, 5_000, "own", None, 342245, "Alter Time", "unseen", None),
        (11, 5_000, "own", None, 414658, "Ice Cold", "unseen", None),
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

    assert counts == [[(4,)], [(1,)], [(5,)]]


def test_on_a_wipe_of_a_falls_boss_an_unnamed_death_at_the_edge_is_the_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Fight 30 is a wipe of two players: one death is a cascade, so the fall is the call,
    the pull's loss, and not counted."""
    falls_on(monkeypatch, tmp_path, 3492)

    assert unnamed_death_of(tmp_path, 30, DEATH) == [("fall", False, True, "wipe_call", None)]


def test_on_a_kill_a_fall_is_counted_and_nothing_is_lost(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    falls_on(monkeypatch, tmp_path, 3421)

    assert unnamed_death_of(tmp_path, 22, DEATH) == [("fall", True, False, None, None)]


def test_on_a_boss_without_an_entry_an_unnamed_death_stays_unjudged(tmp_path: Path) -> None:
    """The shipped data file names The Coiled Altar only, so Ula'tek keeps the core's rule."""
    assert unnamed_death_of(tmp_path, 30, DEATH) == [("unjudged", True, False, None, None)]


def test_a_pull_records_the_rule_its_deaths_were_read_under(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    falls_on(monkeypatch, tmp_path, 3421)

    assert loaded_rows(tmp_path, RULE) == [(22, "fall", 15_000)]


def test_a_pull_of_a_boss_without_an_entry_records_no_rule(tmp_path: Path) -> None:
    assert loaded_rows(tmp_path, RULE) == [(22, None, None)]


def test_the_loss_reason_is_written_on_the_loss_s_death_alone() -> None:
    def lab(order: int, reason: LossReason | None = None) -> LabReading:
        death = Death(
            player_name="Emberkin", actor_id=11, timestamp_ms=order * 1_000, killing_blow=""
        )
        reading = DeathReading(
            death=death, order=order, before_loss=True, is_loss=False, kind=DeathKind.UNJUDGED
        )
        return LabReading(
            reading=reading, kind=LabKind.FALL, before_loss=reason is None,
            is_loss=reason is not None, loss_reason=reason,
        )

    rows = death_kind_rows(
        (lab(1), lab(2, LossReason.WIPE_CALL)), {"report_code": CODE, "fight_id": 30}
    )

    assert [
        (row["death_order"], row["kind"], row["before_loss"], row["is_loss"],
         row["loss_reason"], row["killing_ability_id"])
        for row in rows
    ] == [(1, "fall", True, False, None, None), (2, "fall", False, True, "wipe_call", None)]


def loaded_pulls(tmp_path: Path, api: LabApi, sql: str) -> list[tuple[object, ...]]:
    """Load the fixture's pulls 22 and 30, provisioned from `api`."""
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30), api=api)
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        return con.execute(sql).fetchall()
    finally:
        con.close()


# Four roster deaths in fight 30: the two players die, and each dies again. The fourth, at
# 610 000, is the loss, 210 s into the pull and 36 s into its Stage Two.
FOUR_DEATHS: list[dict[str, Any]] = [
    {
        "type": "death", "sourceID": -1, "targetID": target, "timestamp": at,
        "killerID": 701, "killerInstance": 2, "killingAbilityGameID": 900,
    }
    for target, at in ((11, 560_000), (12, 590_000), (11, 600_000), (12, 610_000))
]


def test_a_pull_keeps_its_phase_windows_in_time_order(tmp_path: Path) -> None:
    rows = loaded_pulls(
        tmp_path, LabApi(),
        "SELECT fight_id, seq, phase_id, name, is_intermission, start_ms, end_ms "
        "FROM phase_windows ORDER BY fight_id, seq",
    )

    # The Twin Fangs names no phase; Ula'tek's wipe went back to Stage One.
    assert rows == [
        (30, 0, 1, "Stage One", False, 400_000, 574_000),
        (30, 1, 2, "Stage Two", False, 574_000, 650_000),
        (30, 2, 1, "Stage One", False, 650_000, 700_000),
    ]


def test_a_kill_and_a_wipe_with_no_loss_reach_their_end(tmp_path: Path) -> None:
    rows = loaded_pulls(
        tmp_path, LabApi(),
        "SELECT fight_id, outcome, reach_ms, phase_id, phase_name, since_phase_ms "
        "FROM pull_reach ORDER BY fight_id",
    )

    # Fight 30 has one roster death, so no loss: it was reset, in the Stage One it went
    # back to 50 s before its end.
    assert rows == [
        (22, "kill", 374_000, None, None, None),
        (30, "reset", 300_000, 1, "Stage One", 50_000),
    ]


def test_a_pull_lost_at_its_fourth_death_reaches_that_death_in_its_phase(
    tmp_path: Path,
) -> None:
    rows = loaded_pulls(
        tmp_path, LabApi(deaths=FOUR_DEATHS),
        "SELECT r.outcome, r.reach_ms, r.phase_id, r.phase_name, r.since_phase_ms, "
        "w.lost_at_ms FROM pull_reach r JOIN wipe_summary w USING (report_code, fight_id) "
        "WHERE r.fight_id = 30",
    )

    # The reach is the loss the night page states, read from the same death.
    assert rows == [("lost", 210_000, 2, "Stage Two", 36_000, 210_000)]


def test_each_add_s_life_is_stored_with_its_wave_and_where_it_stood_at_the_pull_s_end(
    tmp_path: Path,
) -> None:
    rows = loaded_pulls(
        tmp_path, LabApi(),
        "SELECT fight_id, actor_id, game_id, instance, arrival_ms, death_ms, wave, "
        "state_at_loss FROM add_lives ORDER BY fight_id, instance",
    )

    # In fight 22 the first copy casts 1.5 s in, before the pet's hit; in fight 30 that
    # cast lies outside the window, so the pet's hit is the first sight of it. In fight 22
    # the third copy's hit on us, 2 s in, comes before our hit on it, 2.5 s in; in fight 30
    # that hit on us lies outside the window. The third copy dies 2.8 s in. A fourth
    # arrives 250 s in, after a hollow: the second wave. Neither pull is lost, so each
    # state is read at the pull's end.
    assert rows == [
        (22, 701, 900_001, 0, 1_500, None, 1, "alive"),
        (22, 701, 900_001, 2, 2_000, 2_800, 1, "killed"),
        (22, 701, 900_001, 3, 250_000, None, 2, "alive"),
        (30, 701, 900_001, 0, 1_800, None, 1, "alive"),
        (30, 701, 900_001, 2, 2_500, 2_800, 1, "killed"),
        (30, 701, 900_001, 3, 250_000, None, 2, "alive"),
    ]


def test_an_add_that_arrived_after_the_loss_is_stored_as_such(tmp_path: Path) -> None:
    rows = loaded_pulls(
        tmp_path, LabApi(deaths=FOUR_DEATHS),
        "SELECT instance, state_at_loss FROM add_lives WHERE fight_id = 30 ORDER BY instance",
    )

    # Lost 210 s in: the fourth copy, 250 s in, came after the loss.
    assert rows == [(0, "alive"), (2, "killed"), (3, "after_loss")]


# Four roster deaths in fight 22, the fixture's kill: the two players die, and each dies again.
KILL_DEATHS: list[dict[str, Any]] = [
    {
        "type": "death", "sourceID": -1, "targetID": target, "timestamp": at,
        "killerID": 701, "killerInstance": 2, "killingAbilityGameID": 900,
    }
    for target, at in ((11, 5_000), (12, 6_000), (11, 7_000), (12, 8_000))
]


def test_a_reference_kill_has_no_loss_and_counts_every_roster_death(tmp_path: Path) -> None:
    """A kill has no loss: a fourth death on a wipe would be its loss, and here it is counted
    like the three before it (design `2026-12-21-lab-references-design.md` section 5.4)."""
    rows = loaded_reference(
        tmp_path,
        "SELECT death_order, before_loss, is_loss, loss_reason FROM death_kinds "
        "ORDER BY death_order",
        LabApi(deaths=KILL_DEATHS),
    )

    assert rows == [
        (1, True, False, None),
        (2, True, False, None),
        (3, True, False, None),
        (4, True, False, None),
    ]


def test_a_reference_kill_is_reached_at_its_end_and_reads_its_adds_there(
    tmp_path: Path,
) -> None:
    """The fourth copy, 250 s in, is still alive at the kill's end, and nothing comes after
    that end, so no add can be read as arriving after a loss."""
    rows = loaded_reference(
        tmp_path,
        "SELECT r.outcome, r.reach_ms, l.instance, l.state_at_loss FROM pull_reach r "
        "JOIN add_lives l USING (report_code, fight_id) ORDER BY l.instance",
        LabApi(deaths=KILL_DEATHS),
    )

    assert rows == [
        ("kill", 374_000, 0, "alive"),
        ("kill", 374_000, 2, "killed"),
        ("kill", 374_000, 3, "alive"),
    ]


def test_a_reference_kill_stores_no_finding_and_no_defensive_state(tmp_path: Path) -> None:
    """Both read the healing and the auras a reference does not fetch, and no page reads them
    for another guild. The same pull loaded as ours stores both (the tests above)."""
    rows = loaded_reference(
        tmp_path,
        "SELECT (SELECT count(*) FROM findings), (SELECT count(*) FROM death_defensives), "
        "(SELECT count(*) FROM death_kinds)",
        LabApi(deaths=KILL_DEATHS),
    )

    assert rows == [(0, 0, 4)]

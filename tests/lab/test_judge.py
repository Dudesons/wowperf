# ABOUTME: The judgements a load stores beside each pull: the core's findings, kinds and defensives.
# ABOUTME: Run on the lab fixture's pull: one death, the Arcane mage's, and nothing pressed.

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.adapters.wcl.test_repository import raid_events
from tests.lab.boss_files import use_boss_files
from tests.lab.fixture import CODE, LabApi, provisioned
from tests.lab.speeds import Speed, core_speeds, stored_speeds
from tests.lab.test_store import loaded_reference, loaded_rows, rewrite
from wowperf.adapters.config.toml import load_raid_cooldowns_given_back
from wowperf.domain.analysis.death_kinds import DeathKind, DeathReading
from wowperf.domain.events import DamageTakenEvent, Death
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.falls import LabKind, LabReading, LossReason
from wowperf.lab.judge import death_kind_rows, judge_pull, load_catalogue
from wowperf.lab.provision import fetch_pull, provision_report
from wowperf.lab.raw_store import RawStore, Side, file_name
from wowperf.lab.store import SCHEMA_VERSION, connect, load_report

LAY_ON_HANDS = 102583
"""The talent that gives it, as `data/externals.toml` names it."""

Change = Callable[[dict[str, Any]], None]


def events_of(document: dict[str, Any]) -> list[dict[str, Any]]:
    """The event rows of a stored stream's single page."""
    report = document["responses"][0]["payload"]["reportData"]["report"]
    rows: list[dict[str, Any]] = report["events"]["data"]
    return rows


def loaded_after(tmp_path: Path, stream: str, change: Change, sql: str) -> list[tuple[object, ...]]:
    """Load the fixture's pull 22 after editing one of its stored streams."""
    store = provisioned(tmp_path / "raw")
    rewrite(tmp_path / "raw" / "ours" / CODE / "22" / file_name(stream), change)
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


def blow(at_ms: int, amount: int, **changes: Any) -> dict[str, Any]:
    """A hit of the fixture's killing ability on its dying player, as the log gives it."""
    return {
        "type": "damage", "sourceID": 701, "targetID": 11, "abilityGameID": 900,
        "amount": amount, "timestamp": at_ms, **changes,
    }


def timed(
    tmp_path: Path, hits: list[dict[str, Any]], side: Side = "ours"
) -> tuple[list[tuple[object, ...]], list[Speed], list[Speed]]:
    """Load the fixture's pull 22 with `hits` for its hits taken: each death's kind and time,
    what the load stored, and what the core's rule gives on the rows of `damage_taken`.

    The judgement reads one copy of the stream and the table is filled from the other, so
    both are given the same rows.
    """
    store = RawStore(tmp_path / "raw")
    provision_report(
        LabApi().client(), store, CODE, fight_ids=(22,), side=side, sleep=lambda _: None
    )

    def replaced(document: dict[str, Any]) -> None:
        events_of(document)[:] = hits

    for stream in ("DamageTaken", "DamageTakenPositions"):
        rewrite(tmp_path / "raw" / side / CODE / "22" / file_name(stream), replaced)
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, side, CODE)
        rows = con.execute("SELECT kind, took_ms FROM death_detail").fetchall()
        return rows, stored_speeds(con), core_speeds(con)
    finally:
        con.close()


@pytest.mark.parametrize(
    ("hit_at_ms", "expected"), [(2_000, ("burst", 3_000)), (1_999, ("attrition", 3_001))]
)
def test_the_time_a_death_took_agrees_with_its_stored_kind_at_the_window_s_edge(
    tmp_path: Path, hit_at_ms: int, expected: tuple[str, int]
) -> None:
    """A burst timed past the window it is judged over, or an attrition within it, would be
    two rules."""
    rows, stored, core = timed(tmp_path, [blow(hit_at_ms, 700_000), blow(5_000, 500)])

    assert rows == [expected]
    assert stored == core == [(CODE, 22, 11, expected[1], 2)]


@pytest.mark.parametrize("side", ["ours", "others"])
def test_a_load_stores_the_speed_the_core_gives_on_our_pulls_and_on_the_kills(
    tmp_path: Path, side: Side
) -> None:
    """On a life of a million, read back from the death: the killing blow without its overkill,
    not the hit that took nothing, the one a shield took whole, and of the two at one instant
    the later of the stream, which makes the seventy percent."""
    rows, stored, core = timed(
        tmp_path,
        [
            blow(2_500, 100_000),
            blow(2_500, 200_000),
            blow(3_000, 0, absorbed=300_000),
            blow(3_500, 0),
            blow(3_600, 900_000, targetID=12),
            blow(5_000, 200_000, overkill=500_000),
        ],
        side,
    )

    assert rows == [("burst", 2_500)]
    assert stored == core == [(CODE, 22, 11, 2_500, 3)]


def read_as(
    order: int, at_ms: int, kind: DeathKind = DeathKind.BURST, *, actor_id: int = 11,
    before_loss: bool = True, lab_kind: LabKind | None = None,
) -> LabReading:
    """One roster death on a life of a million, read as `kind`."""
    return LabReading(
        reading=DeathReading(
            death=Death(
                player_name="Emberkin", actor_id=actor_id, timestamp_ms=at_ms, killing_blow=""
            ),
            order=order, before_loss=before_loss, is_loss=False, kind=kind,
            max_hit_points=1_000_000,
        ),
        kind=lab_kind or LabKind(kind.value), before_loss=before_loss, is_loss=False,
    )


def struck(at_ms: int, health: int, actor_id: int = 11) -> DamageTakenEvent:
    return DamageTakenEvent(
        actor_id=actor_id, ability_id=900, ability_name="Venom Bolt", amount=health,
        timestamp_ms=at_ms, health_damage=health,
    )


def speeds_of(
    readings: tuple[LabReading, ...], *hits: DamageTakenEvent
) -> list[tuple[int | None, int | None]]:
    rows = death_kind_rows(readings, hits, {"report_code": CODE, "fight_id": 30})
    return [(row["took_ms"], row["hits"]) for row in rows]


def test_a_death_after_the_loss_has_no_speed() -> None:
    """The cut is the lab's, which a wipe call moves before the core's: the core still counts
    the second death here."""
    first, second = read_as(1, 30_000), read_as(2, 40_000, actor_id=12)
    past_the_call = second.model_copy(update={"before_loss": False})
    hits = (struck(30_000, 750_000), struck(40_000, 750_000, 12))

    assert speeds_of((first, second), *hits) == [(0, 1), (0, 1)]
    assert speeds_of((first, past_the_call), *hits) == [(0, 1), (None, None)]


def test_only_a_death_judged_on_its_window_is_stored_with_a_speed() -> None:
    """A single blow says how it killed by itself, and a fall is unjudged to the core."""
    readings = (
        *(read_as(order, 30_000, kind, actor_id=10 + order)
          for order, kind in enumerate(DeathKind, start=1)),
        read_as(6, 30_000, DeathKind.UNJUDGED, actor_id=16, lab_kind=LabKind.FALL),
    )
    hits = [struck(30_000, 750_000, 10 + order) for order in range(1, 7)]

    timed_kinds = [
        reading.kind
        for reading, speed in zip(readings, speeds_of(readings, *hits), strict=True)
        if speed != (None, None)
    ]
    assert timed_kinds == [LabKind.BURST, LabKind.ATTRITION]


@pytest.mark.parametrize("first", [DeathKind.BURST, DeathKind.ONE_SHOT])
def test_a_second_death_s_speed_is_read_over_the_hits_of_its_own_life(first: DeathKind) -> None:
    """The first death ends the life before it, whether or not it has a speed itself, and
    another player's death ends nothing."""
    readings = (
        read_as(1, 10_000, first),
        read_as(2, 39_500, DeathKind.ONE_SHOT, actor_id=12),
        read_as(3, 40_000),
    )
    of_the_first_life = struck(10_000, 900_000)

    assert speeds_of(readings, of_the_first_life, struck(40_000, 500_000))[2] == (None, None)
    assert speeds_of(
        readings, of_the_first_life, struck(39_000, 400_000), struck(40_000, 400_000)
    )[2] == (1_000, 2)


def test_a_third_death_s_speed_leaves_out_the_hits_of_the_second_life() -> None:
    readings = (read_as(1, 10_000), read_as(2, 25_000), read_as(3, 30_000))
    of_the_second_life = struck(25_000, 900_000)

    assert speeds_of(readings, of_the_second_life, struck(30_000, 500_000))[2] == (None, None)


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


class PaladinsApi(LabApi):
    """The fixture's report, its two players as Retribution paladins."""

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        payload = super()._answer(name, variables)
        if name == "Fights":
            report = payload["reportData"]["report"]
            for actor in report["masterData"]["actors"][:2]:
                actor["subType"] = "Paladin"
            for fight in report["fights"]:
                if fight["encounterID"]:
                    fight["friendlySpecs"] = ["Retribution", "Retribution"]
        return payload


def paladins_hands(tmp_path: Path, api: LabApi, *lost: str) -> list[tuple[object, ...]]:
    """What the first paladin's death stores of either's Lay on Hands, the streams `lost` taken
    out of the raw store before the load."""
    store = provisioned(tmp_path / "raw", api=api)
    for stream in lost:
        (tmp_path / "raw" / "ours" / CODE / "22" / file_name(stream)).unlink()
    con = connect(tmp_path / "lab.duckdb")
    try:
        assert load_report(con, store, "ours", CODE).loaded == (22,)
        return con.execute(
            "SELECT grp, owner_id, state, seconds FROM death_defensives "
            "WHERE ability_id = 633 ORDER BY grp"
        ).fetchall()
    finally:
        con.close()


def test_an_external_never_pressed_is_stored_ready_for_who_took_its_talent(
    tmp_path: Path,
) -> None:
    """At the same death, the one that died with the talent had it, and the other did not."""
    api = PaladinsApi(talents={11: (LAY_ON_HANDS,), 12: ()})
    assert paladins_hands(tmp_path, api) == [
        ("external", 12, "unseen", None), ("own", None, "ready", None),
    ]


def test_a_teammate_s_external_is_stored_ready_where_they_took_its_talent(
    tmp_path: Path,
) -> None:
    api = PaladinsApi(talents={11: (), 12: (LAY_ON_HANDS,)})
    assert paladins_hands(tmp_path, api) == [
        ("external", 12, "ready", None), ("own", None, "unseen", None),
    ]


def test_with_no_player_s_details_an_external_never_pressed_is_stored_unseen(
    tmp_path: Path,
) -> None:
    api = PaladinsApi(talents={11: (LAY_ON_HANDS,), 12: (LAY_ON_HANDS,)})
    assert paladins_hands(tmp_path, api, "PlayerDetails") == [
        ("external", 12, "unseen", None), ("own", None, "unseen", None),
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
        (lab(1), lab(2, LossReason.WIPE_CALL)), (), {"report_code": CODE, "fight_id": 30}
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


class HealedApi(LabApi):
    """The fixture's report with two healers in its raid: the second player as a Restoration
    Druid, and a Holy Priest beside them."""

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        payload = super()._answer(name, variables)
        if name == "Fights":
            report = payload["reportData"]["report"]
            actors = report["masterData"]["actors"]
            actors[1]["subType"] = "Druid"
            actors.append({"id": 14, "name": "Bríala", "subType": "Priest", "server": "Hyjal"})
            for fight in report["fights"]:
                if fight["encounterID"]:
                    fight["friendlyPlayers"] = [11, 12, 14]
                    fight["friendlySpecs"] = ["Arcane", "Restoration", "Holy"]
                    fight["friendlyItemLevels"] = [700, 702, 701]
        return payload


REJUVENATION, INCARNATION, CONVOKE, TRANQUILITY, HYMN = 774, 33891, 391528, 740, 64843


class BroughtBackApi(HealedApi):
    """The same report, where the log also holds a resurrection of the Priest ten seconds
    after their death. They cast nothing after it."""

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        if name == "Resurrects":
            return raid_events([
                {"type": "resurrect", "abilityGameID": 20484, "sourceID": 12, "targetID": 14,
                 "timestamp": 260_000},
            ])
        return super()._answer(name, variables)


def healed_api(api: type[HealedApi] = HealedApi) -> LabApi:
    """In fight 22 the Priest dies at 250 000 and the Mage at 300 000, whose run-up opens at
    290 000."""

    def cast(source: int, at_ms: int, ability_id: int, target: int = -1) -> dict[str, Any]:
        return {"type": "cast", "sourceID": source, "targetID": target,
                "abilityGameID": ability_id, "timestamp": at_ms}

    def died(target: int, at_ms: int) -> dict[str, Any]:
        return {"type": "death", "sourceID": -1, "targetID": target, "timestamp": at_ms,
                "killerID": 701, "killingAbilityGameID": 900}

    return api(
        casts=[
            cast(12, 20_000, TRANQUILITY),
            cast(14, 30_000, HYMN),
            cast(12, 200_000, INCARNATION),
            cast(12, 289_000, REJUVENATION, 11),
            cast(12, 292_000, REJUVENATION, 11),
            cast(12, 293_000, REJUVENATION, 12),
            cast(12, 294_000, REJUVENATION, 14),
            cast(12, 294_500, REJUVENATION, 702),
            cast(12, 295_000, CONVOKE),
            cast(12, 297_000, REJUVENATION, 11),
        ],
        deaths=[died(14, 250_000), died(11, 300_000)],
    )


def healed_rows(
    tmp_path: Path, sql: str, loads: int = 1, api: type[HealedApi] = HealedApi
) -> list[tuple[object, ...]]:
    """Load `healed_api`'s pull 22 as ours, `loads` times over."""
    store = provisioned(tmp_path / "raw", api=healed_api(api))
    con = connect(tmp_path / "lab.duckdb")
    try:
        for _ in range(loads):
            assert load_report(con, store, "ours", CODE).loaded == (22,)
        return con.execute(sql).fetchall()
    finally:
        con.close()


def test_a_healer_a_resurrection_row_names_is_stored_dead_until_they_cast(
    tmp_path: Path,
) -> None:
    """The row dates the spell, not the Priest standing up: a load stores them dead at the
    Mage's death, and their group cooldown with them, as it does with no such row."""
    stored = (
        "SELECT h.healer_id, h.died_ts, c.ability_id, c.state FROM death_healers h "
        "JOIN death_healer_cooldowns c USING (report_code, fight_id, actor_id, ts, healer_id) "
        "WHERE h.actor_id = 11 AND h.healer_id = 14"
    )

    assert healed_rows(tmp_path / "back", stored, api=BroughtBackApi) == [
        (14, 250_000, HYMN, "dead")
    ]
    assert healed_rows(tmp_path / "left", stored) == [(14, 250_000, HYMN, "dead")]


def test_at_each_death_every_other_healer_is_stored_with_where_their_casts_were_aimed(
    tmp_path: Path,
) -> None:
    """The Druid's cast before the run-up is not counted. The Priest is dead at the Mage's
    death, and no other healer at their own."""
    rows = healed_rows(
        tmp_path,
        "SELECT fight_id, actor_id, ts, healer_id, died_ts, at_player, at_self, "
        "at_other_players, at_non_players, untargeted, last_at_player_ts, listed "
        "FROM death_healers ORDER BY ts, healer_id",
    )

    assert rows == [
        (22, 14, 250_000, 12, None, 0, 0, 0, 0, 0, None, 3),
        (22, 11, 300_000, 12, None, 2, 1, 1, 1, 1, 297_000, 3),
        (22, 11, 300_000, 14, 250_000, 0, 0, 0, 0, 0, None, 2),
    ]


def test_at_each_death_every_other_healer_s_group_cooldowns_are_stored_as_the_core_reads_them(
    tmp_path: Path,
) -> None:
    """The Priest never presses their other group cooldown: it has no row, and `listed` counts
    it."""
    rows = healed_rows(
        tmp_path,
        "SELECT healer_id, ability_id, name, cooldown_seconds, state, press_ts "
        "FROM death_healer_cooldowns WHERE actor_id = 11 AND ts = 300000 "
        "ORDER BY healer_id, ability_id",
    )

    assert rows == [
        (12, TRANQUILITY, "Tranquility", 180.0, "ready", None),
        (12, INCARNATION, "Incarnation: Tree of Life", 180.0, "within", 200_000),
        (12, CONVOKE, "Convoke the Spirits", 120.0, "pressed", 295_000),
        (14, HYMN, "Divine Hymn", 180.0, "dead", None),
    ]


ICE_BLOCK = 45438


def early_death_api() -> HealedApi:
    """Fight 30 starts 400 s into the report, and the Mage dies 30 s in. The Druid's group
    cooldown and the Mage's own defensive are each pressed for the first time after that
    death, so a press of either before the pull would not show."""
    return HealedApi(
        casts=[
            {"type": "cast", "sourceID": 12, "targetID": -1, "abilityGameID": TRANQUILITY,
             "timestamp": 500_000},
            {"type": "cast", "sourceID": 11, "targetID": -1, "abilityGameID": ICE_BLOCK,
             "timestamp": 520_000},
        ],
        deaths=[{"type": "death", "sourceID": -1, "targetID": 11, "timestamp": 430_000,
                 "killerID": 701, "killingAbilityGameID": 900}],
    )


def test_a_load_reads_ready_a_long_cooldown_first_pressed_after_an_early_death(
    tmp_path: Path,
) -> None:
    """Both are of the season's length and more, which a raid boss gives back between two
    pulls: a load stores them ready from the pull's first second."""
    assert load_raid_cooldowns_given_back() <= 180
    healers, own = (
        loaded_pulls(tmp_path / name, early_death_api(), sql)
        for name, sql in (
            ("healers", "SELECT healer_id, ability_id, state, press_ts "
                        "FROM death_healer_cooldowns WHERE fight_id = 30"),
            ("own", "SELECT ability_id, state FROM death_defensives "
                    f"WHERE fight_id = 30 AND ability_id = {ICE_BLOCK}"),
        )
    )

    assert healers == [(12, TRANQUILITY, "ready", None)]
    assert own == [(ICE_BLOCK, "ready")]


def early_death_states(given_back_seconds: float) -> tuple[list[str], list[str], list[str]]:
    """The same pull judged under a catalogue holding that length: the Druid's cooldown at
    the Mage's death, the Mage's own defensive there, and the evidence of the finding that
    names a defensive left unpressed."""
    pull = fetch_pull(early_death_api().source([]), CODE, 30, rules=load_boss_rules())
    catalogue = load_catalogue()._replace(given_back_seconds=given_back_seconds)
    rows = judge_pull(pull, catalogue, {"report_code": CODE, "fight_id": 30})
    return (
        [row["state"] for row in rows["death_healer_cooldowns"]],
        [row["state"] for row in rows["death_defensives"] if row["ability_id"] == ICE_BLOCK],
        [
            line
            for row in rows["findings"]
            if row["finding_id"].startswith("defensives.unused.")
            for line in json.loads(row["evidence"])
        ],
    )


def test_a_pull_s_rows_follow_the_length_the_catalogue_holds() -> None:
    """Tranquility's base cooldown is 180 s and Ice Block's 240 s. Under a length neither
    reaches, both are what a key reads, not judged, and the finding counts no death."""
    healers, own, evidence = early_death_states(180.0)
    assert (healers, own) == (["ready"], ["ready"])
    assert any("Ice Block off cooldown" in line for line in evidence)

    assert early_death_states(181.0)[:2] == (["unjudged"], ["ready"])
    assert early_death_states(241.0) == (["unjudged"], ["unjudged"], [])


def test_the_length_a_load_judges_under_moves_with_the_schema_s_version() -> None:
    """The rows a load stores are judged under the season's length and keep no trace of it. A
    length edited alone would leave them judged under the old one, beside peaks and method
    lines read under the new. Whoever edits it raises `SCHEMA_VERSION`, which refuses the
    database until `lab load --all` rebuilds it, and writes both figures here."""
    assert (load_raid_cooldowns_given_back(), SCHEMA_VERSION) == (120.0, 12)


HEALER_COUNTS = (
    "SELECT (SELECT count(*) FROM death_kinds), (SELECT count(*) FROM death_healers), "
    "(SELECT count(*) FROM death_healer_cooldowns)"
)


def test_loading_again_replaces_the_healers_and_their_cooldowns(tmp_path: Path) -> None:
    """Three cooldowns of the Druid at each death, and one of the Priest at the Mage's."""
    assert healed_rows(tmp_path, HEALER_COUNTS, loads=2) == [(2, 3, 7)]


def test_a_death_in_a_group_with_no_other_healer_stores_none(tmp_path: Path) -> None:
    assert loaded_rows(tmp_path, HEALER_COUNTS) == [(1, 0, 0)]


def test_a_reference_kill_stores_none_of_its_healers(tmp_path: Path) -> None:
    """No page draws a card of another guild's death. The same pull loaded as ours stores
    them (the tests above)."""
    assert loaded_reference(tmp_path, HEALER_COUNTS, healed_api()) == [(2, 0, 0)]

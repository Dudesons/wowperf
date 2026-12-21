# ABOUTME: The encounter assembly runs over any payload source, not only the API behind the cache.
# ABOUTME: The raid lab replays stored responses through it, so it must match load_encounter.

import json
from collections.abc import Callable
from typing import Any

import pytest

from tests.adapters.wcl.test_repository import (
    RAID_REPORT_CODE,
    raid_events,
    raid_payload,
    recording_raid_repository,
)
from wowperf.adapters.wcl.queries import operation_name
from wowperf.adapters.wcl.repository import AssemblyPart, assemble_encounter


def fixture_source(asked: list[str]) -> Callable[[str, dict[str, Any]], dict[str, Any]]:
    """The raid fixture as a plain function: no client, no cache, no repository."""

    def source(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        name = operation_name(query)
        assert name is not None
        asked.append(name)
        return raid_payload(name, variables)

    return source


def test_the_fixture_answers_a_fresh_payload_every_time() -> None:
    """A caller that edits one answer must not change the answer the next caller gets."""
    first = raid_payload("Fights", {})
    first["reportData"]["report"]["fights"].clear()

    assert raid_payload("Fights", {})["reportData"]["report"]["fights"]


def test_a_plain_source_builds_the_encounter_load_encounter_builds() -> None:
    expected = recording_raid_repository([]).load_encounter(RAID_REPORT_CODE, 22)

    assembled = assemble_encounter(fixture_source([]), RAID_REPORT_CODE, 22)

    assert assembled == expected


def test_a_wipe_assembles_as_load_encounter_loads_it() -> None:
    expected = recording_raid_repository([]).load_encounter(RAID_REPORT_CODE, 30)

    assembled = assemble_encounter(fixture_source([]), RAID_REPORT_CODE, 30)

    assert assembled == expected


def test_a_kill_assembles_each_stream_into_its_own_field() -> None:
    """Each field is pinned to the fixture's own row for it, so a stream dropped,
    truncated or wired into the wrong field fails here. The equality tests cannot
    catch that, since `load_encounter` runs this same assembly."""
    loaded = assemble_encounter(fixture_source([]), RAID_REPORT_CODE, 22)

    assert [(p.actor_id, p.talent_import_string) for p in loaded.encounter.players] == [
        (11, "C4DAAAAA"),
        (12, "C4DBBBBB"),
    ]
    assert [(c.actor_id, c.ability_id, c.timestamp_ms) for c in loaded.casts] == [
        (11, 900, 2_000)
    ]
    assert [(d.actor_id, d.timestamp_ms) for d in loaded.deaths] == [(11, 5_000)]
    assert [(r.source_id, r.ability_id, r.timestamp_ms) for r in loaded.enemy_cast_rows] == [
        (701, 950, 2_500)
    ]
    assert [(i.actor_id, i.interrupted_ability_id, i.target_id) for i in loaded.interrupts] == [
        (11, 950, 701)
    ]
    assert [(t.actor_id, t.ability_id, t.amount) for t in loaded.damage_taken] == [
        (11, 900, 500)
    ]
    assert [(s.actor_id, s.amounts) for s in loaded.damage_done] == [(11, (600,))]
    assert [
        (h.source_id, h.actor_id, h.ability_id, h.amount, h.timestamp_ms) for h in loaded.healing
    ] == [(12, 11, 774, 4_200, 4_500)]
    assert loaded.ability_icons == ((900, "spell_x.jpg"),)
    assert loaded.resurrections == ()
    assert loaded.health_samples == ()


def test_resurrections_and_health_readings_reach_their_fields() -> None:
    """The shared fixture answers no resurrection and no hit points, so pinning
    those two fields to it could not tell them from dropped ones. This source
    answers one row of each and leaves every other answer to the fixture."""
    fixture = fixture_source([])

    def source(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        name = operation_name(query)
        if name == "Resurrects":
            return raid_events(
                [{"type": "resurrect", "abilityGameID": 61999, "sourceID": 12,
                  "targetID": 11, "timestamp": 9_000}]
            )
        if name == "Casts":
            return raid_events(
                [{"type": "cast", "sourceID": 11, "abilityGameID": 900, "timestamp": 2_000,
                  "hitPoints": 61_200, "maxHitPoints": 99_000}]
            )
        return fixture(query, variables)

    loaded = assemble_encounter(source, RAID_REPORT_CODE, 22)

    assert [(r.caster_id, r.actor_id, r.ability_id) for r in loaded.resurrections] == [
        (12, 11, 61999)
    ]
    assert [(s.actor_id, s.hit_points, s.max_hit_points) for s in loaded.health_samples] == [
        (11, 61_200, 99_000)
    ]


def test_a_death_s_healing_is_asked_for_over_its_run_up_scoped_to_the_dying_player() -> None:
    """The raid lab replays these exact requests from its raw store, so their
    spelling is pinned, the bounds' float type included: the fixture's one death
    is player 11's, at 5 s."""
    fixture = fixture_source([])
    healing: list[str] = []

    def source(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        if operation_name(query) == "Healing":
            healing.append(json.dumps(variables, sort_keys=True))
        return fixture(query, variables)

    assemble_encounter(source, RAID_REPORT_CODE, 22)

    assert healing == [
        json.dumps(
            {"code": RAID_REPORT_CODE, "fightId": 22, "actorId": 11,
             "startTime": -5_000.0, "endTime": 5_000.0},
            sort_keys=True,
        )
    ]


def test_the_source_is_asked_for_every_stream_load_encounter_fetches() -> None:
    calls: list[str] = []
    recording_raid_repository(calls).load_encounter(RAID_REPORT_CODE, 22)
    asked: list[str] = []

    assemble_encounter(fixture_source(asked), RAID_REPORT_CODE, 22)

    assert asked == calls


EVERY_PART: frozenset[AssemblyPart] = frozenset(
    {"report_rankings", "talents", "damage_graph", "healing"}
)


def test_the_parts_skipped_are_never_asked_for() -> None:
    """The raid lab's reference kills skip all four (design
    `2026-12-21-lab-references-design.md` section 5.2); every other stream is still asked
    for, in the order the whole assembly asks."""
    asked: list[str] = []

    assemble_encounter(fixture_source(asked), RAID_REPORT_CODE, 22, skip=EVERY_PART)

    assert asked == [
        "Fights", "Abilities", "Casts", "Deaths", "EnemyCasts", "Interrupts", "DamageTaken",
        "Resurrects",
    ]


@pytest.mark.parametrize(
    ("part", "operations"),
    [
        ("talents", ["Talents"]),
        ("report_rankings", ["ReportRankings", "ReportRankings"]),
        ("damage_graph", ["DamageDoneGraph"]),
        ("healing", ["Healing"]),
    ],
)
def test_each_part_skipped_alone_leaves_out_its_own_requests_and_no_other(
    part: AssemblyPart, operations: list[str]
) -> None:
    whole: list[str] = []
    assemble_encounter(fixture_source(whole), RAID_REPORT_CODE, 22)
    asked: list[str] = []

    assemble_encounter(fixture_source(asked), RAID_REPORT_CODE, 22, skip=frozenset({part}))

    expected = list(whole)
    for operation in operations:
        expected.remove(operation)
    assert asked == expected


def test_a_skipped_part_reads_as_absent_and_the_partition_falls_back_as_on_a_wipe() -> None:
    loaded = assemble_encounter(fixture_source([]), RAID_REPORT_CODE, 22, skip=EVERY_PART)

    assert [(p.actor_id, p.talent_import_string) for p in loaded.encounter.players] == [
        (11, None),
        (12, None),
    ]
    assert loaded.standing is None and loaded.boss_standing is None
    assert loaded.partition_source == "data/season.toml"
    assert loaded.damage_done == ()
    assert loaded.healing == ()
    # The streams every pull needs are still read.
    assert [(d.actor_id, d.timestamp_ms) for d in loaded.deaths] == [(11, 5_000)]
    assert [(t.actor_id, t.ability_id, t.amount) for t in loaded.damage_taken] == [
        (11, 900, 500)
    ]

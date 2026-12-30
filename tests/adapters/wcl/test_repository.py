# ABOUTME: Integration test wiring client, cache and ingest into a RunRepository.
# ABOUTME: Confirms a second get is served from the cache rather than the network.

import copy
import itertools
import json
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest

from wowperf.adapters.cache.disk import DiskCache, cache_key
from wowperf.adapters.wcl import repository as repository_module
from wowperf.adapters.wcl.auth import TokenProvider
from wowperf.adapters.wcl.client import WclClient
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.ingest import IngestError
from wowperf.adapters.wcl.queries import (
    ABILITIES_QUERY,
    ACTORS_QUERY,
    DEATHS_QUERY,
    ENEMY_DEBUFFS_QUERY,
    FIGHTS_QUERY,
    PLAYER_DETAILS_QUERY,
)
from wowperf.adapters.wcl.repository import WclRunRepository
from wowperf.domain.ports import RunRepository

# The same "Den of Nalorakk" run test_ingest_streams.py builds by hand, so the
# whole slice tells one consistent fixture story: report abc123, fight 36.
FIGHTS_PAYLOAD: dict[str, Any] = {
    "reportData": {
        "report": {
            "code": "abc123",
            "title": "Keys",
            "startTime": 0,
            "endTime": 1920000,
            "fights": [
                {
                    "id": 36,
                    "name": "Den of Nalorakk",
                    "encounterID": 12660,
                    "startTime": 0,
                    "endTime": 1920000,
                    "kill": True,
                    "keystoneLevel": 16,
                    "keystoneAffixes": [9, 10, 147],
                    "keystoneTime": 1909000,
                    "keystoneBonus": 1,
                    "countReached": 744,
                    "countRequired": 729,
                    "npcCountMap": {"241874": 5, "244889": 35},
                    "friendlyPlayers": [693],
                    "friendlySpecs": ["Arcane"],
                    "friendlyItemLevels": [318],
                    "dungeonPulls": [
                        {
                            "id": 1,
                            "name": "Trash",
                            "encounterID": 0,
                            "startTime": 1000,
                            "endTime": 5000,
                            "kill": True,
                            "x": 10,
                            "y": 20,
                            "enemyNPCs": [{"id": 699, "gameID": 241874}],
                        },
                        {
                            "id": 2,
                            "name": "Boss",
                            "encounterID": 99001,
                            "startTime": 9000,
                            "endTime": 20000,
                            "kill": True,
                            "x": 30,
                            "y": 40,
                            "enemyNPCs": [{"id": 702, "gameID": 244889}],
                        },
                    ],
                }
            ],
            "masterData": {
                "actors": [
                    {"id": 693, "name": "Emberkin", "subType": "Mage", "server": "Hyjal"},
                ]
            },
        }
    }
}


def a_repository(
    handler: Callable[[httpx.Request], httpx.Response],
    tmp_path: Path,
    now: Callable[[], float] = time.time,
) -> WclRunRepository:
    """Wire a mock transport into one repository, cached under `tmp_path`."""
    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = WclClient(TokenProvider("id", "secret", http), http)
    return WclRunRepository(client, DiskCache(tmp_path, now=now))


def operation_name(body: dict[str, Any]) -> str:
    """Pull the GraphQL operation name (e.g. "Fights") out of a request body.

    An operation takes variables or it does not, so the name ends at whichever
    of `(` or `{` follows it.
    """
    query: str = body["query"]
    return query.split("query ")[1].split("(")[0].split("{")[0].strip()


def malformed_once(
    answer: Callable[[httpx.Request], httpx.Response], operation: str, report: dict[str, Any]
) -> Callable[[httpx.Request], httpx.Response]:
    """The same API, but the first answer to one operation carries `report` instead of its own.

    The query failed on the API's side: HTTP 200, no error, and a null where a list belongs.
    """
    pending = [report]

    def handler(request: httpx.Request) -> httpx.Response:
        healthy = answer(request)
        if request.url.path == "/oauth/token" or not pending:
            return healthy
        if operation_name(json.loads(request.content)) != operation:
            return healthy
        return httpx.Response(200, json={"data": {"reportData": {"report": pending.pop()}}})

    return handler


def recording_repository(
    calls: list[str],
    tmp_path: Path | None = None,
    deaths: list[dict[str, Any]] | None = None,
    affixes_payloads: list[dict[str, Any]] | None = None,
    abilities_rows: list[dict[str, Any]] | None = None,
    malformed: tuple[str, dict[str, Any]] | None = None,
    fights_payload: dict[str, Any] = FIGHTS_PAYLOAD,
    now: Callable[[], float] = time.time,
) -> WclRunRepository:
    """Build one repository whose mock transport records every GraphQL operation name.

    The repository is backed by one cache directory that persists for its whole
    lifetime, as a real caller's would — so a `get` issued after a `load` on the
    same repository sees whatever `load` already cached, rather than starting cold.
    `tmp_path` is optional: the whole-load tests do not need a fresh directory
    injected by pytest, so one is created on demand. `deaths` replaces the single
    death row, for the tests that need two of them. `affixes_payloads` replaces
    the one well-formed affix table with a cycle of answers, for a test that
    needs the affix fetch itself to keep failing. `abilities_rows` replaces the
    empty ability dictionary, for the tests that need a real row with a `gameID`,
    `name` and `icon`. `malformed` names an operation and the report block its first
    answer carries, as `malformed_once` serves it. `fights_payload` replaces the
    report's one-fight list and is read at each request, so a test can add a fight to
    it between two runs. `now` is the clock the cache stamps its entries with.

    Each of the six event streams gets its own small, distinguishable payload —
    a real field swap in `repository.py` (e.g. assigning `interrupts` the
    `enemy_cast_rows` builder's result, or `damage_taken` the `deaths` builder's)
    must make a test built on this fixture fail.
    """
    abilities: dict[str, Any] = {
        "reportData": {"report": {"masterData": {"abilities": abilities_rows or []}}}
    }
    # Deliberately short of the fixture's third affix, 147, so the fallback to
    # the bare id is exercised by every test built on this fixture.
    affixes: dict[str, Any] = {
        "gameData": {
            "affixes": [{"id": 9, "name": "Tyrannical"}, {"id": 10, "name": "Fortified"}]
        }
    }
    affixes_answers = (
        itertools.cycle(affixes_payloads) if affixes_payloads is not None else None
    )
    all_actors: dict[str, Any] = {
        "reportData": {
            "report": {
                "masterData": {
                    "actors": [
                        {"id": 699, "gameID": 241874, "type": "NPC", "subType": "NPC",
                         "name": "Fixture Add"},
                        {"id": 702, "gameID": 244889, "type": "NPC", "subType": "Boss",
                         "name": "Boss"},
                    ]
                }
            }
        }
    }
    player_details: dict[str, Any] = {
        "reportData": {
            "report": {
                "playerDetails": {
                    "data": {
                        "playerDetails": {
                            "dps": [
                                {
                                    "id": 693,
                                    "combatantInfo": {
                                        "gear": [
                                            {
                                                "id": 212454,
                                                "slot": 2,
                                                "name": "Fixture Mantle",
                                                "itemLevel": 636,
                                            }
                                        ],
                                        "stats": {"Crit": {"min": 904, "max": 904}},
                                    },
                                }
                            ]
                        }
                    }
                }
            }
        }
    }

    def events_payload(rows: list[dict[str, Any]]) -> dict[str, Any]:
        return {"reportData": {"report": {"events": {"data": rows, "nextPageTimestamp": None}}}}

    # Pre-aggregated rather than paginated, so it is not an events payload. Its
    # one point is a rate: 100 a second over a six-second bucket, which the
    # ingest turns into the 600 a test below reads.
    damage_done_graph: dict[str, Any] = {
        "reportData": {
            "report": {
                "graph": {
                    "data": {
                        "series": [
                            {
                                "id": 1,
                                "guid": 1001,
                                "type": "Mage",
                                "pointStart": 0,
                                "pointInterval": 6000.0,
                                "total": 600,
                                "data": [100.0],
                            }
                        ],
                        "startTime": 0,
                        "endTime": 1920000,
                    }
                }
            }
        }
    }

    event_payloads: dict[str, dict[str, Any]] = {
        "Casts": events_payload(
            [{"type": "cast", "sourceID": 693, "abilityGameID": 100, "timestamp": 2000,
              "hitPoints": 61200, "maxHitPoints": 99000}]
        ),
        "Deaths": events_payload(
            deaths or [{"type": "death", "sourceID": -1, "targetID": 693, "timestamp": 5000}]
        ),
        "EnemyCasts": events_payload(
            [{"type": "cast", "sourceID": 699, "abilityGameID": 200, "timestamp": 3000}]
        ),
        "Interrupts": events_payload(
            [
                {
                    "type": "interrupt", "abilityGameID": 300, "extraAbilityGameID": 400,
                    "sourceID": 693, "targetID": 702, "targetInstance": 1, "timestamp": 6000,
                }
            ]
        ),
        "EnemyDeaths": events_payload(
            [{"type": "death", "targetID": 702, "timestamp": 15000}]
        ),
        "DamageTaken": events_payload(
            [{"type": "damage", "abilityGameID": 500, "targetID": 693, "amount": 1000,
              "timestamp": 4000}]
        ),
        "Healing": events_payload(
            [{"type": "heal", "abilityGameID": 774, "sourceID": 5, "targetID": 693,
              "amount": 9100, "timestamp": 4500}]
        ),
        "Resurrects": events_payload(
            [{"type": "resurrect", "abilityGameID": 61999, "sourceID": 7, "targetID": 693,
              "timestamp": 9000}]
        ),
        "EnemyDebuffs": events_payload(
            [
                {"type": "applydebuff", "abilityGameID": 55078, "sourceID": 693,
                 "targetID": 702, "timestamp": 10000},
                {"type": "removedebuff", "abilityGameID": 55078, "sourceID": 693,
                 "targetID": 702, "timestamp": 15000},
            ]
        ),
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        name = operation_name(json.loads(request.content))
        calls.append(name)
        if name == "Fights":
            return httpx.Response(200, json={"data": fights_payload})
        if name == "Abilities":
            return httpx.Response(200, json={"data": abilities})
        if name == "Actors":
            return httpx.Response(200, json={"data": all_actors})
        if name == "Affixes":
            answer = next(affixes_answers) if affixes_answers is not None else affixes
            return httpx.Response(200, json={"data": answer})
        if name == "DamageDoneGraph":
            return httpx.Response(200, json={"data": damage_done_graph})
        if name == "Talents":
            return httpx.Response(
                200,
                json={
                    "data": {
                        "reportData": {"report": {"fights": [{"id": 36, "a693": "C4DAAAAA"}]}}
                    }
                },
            )
        if name == "PlayerDetails":
            return httpx.Response(200, json={"data": player_details})
        return httpx.Response(200, json={"data": event_payloads[name]})

    cache_dir = tmp_path if tmp_path is not None else Path(tempfile.mkdtemp())
    return a_repository(
        malformed_once(handler, *malformed) if malformed else handler, cache_dir, now
    )


def test_the_repository_builds_a_run_from_the_api(tmp_path: Path) -> None:
    repository: RunRepository = recording_repository([], tmp_path)
    run = repository.get("abc123", None)
    assert (run.dungeon_name, run.keystone_level, len(run.pulls)) == ("Den of Nalorakk", 16, 2)


def test_a_second_get_makes_no_further_calls(tmp_path: Path) -> None:
    calls: list[str] = []
    repository = recording_repository(calls, tmp_path)
    repository.get("abc123", None)
    first_call_count = len(calls)
    repository.get("abc123", None)
    assert len(calls) == first_call_count


def test_get_fetches_only_the_fights_query_while_load_fetches_the_events(tmp_path: Path) -> None:
    """get returns a Run, so it must not pay for the paginated cast and death streams."""
    get_calls: list[str] = []
    recording_repository(get_calls, tmp_path / "get").get("abc123", None)
    assert get_calls == ["Fights", "Affixes"]

    load_calls: list[str] = []
    recording_repository(load_calls, tmp_path / "load").load("abc123", None)
    assert load_calls[0] == "Fights"
    assert set(load_calls) == {
        "Fights", "Affixes", "Abilities", "Casts", "Deaths",
        "EnemyCasts", "Interrupts", "EnemyDeaths", "DamageTaken", "DamageDoneGraph",
        "Actors", "Talents", "PlayerDetails", "Healing", "Resurrects",
    }


def test_a_get_after_a_load_costs_nothing() -> None:
    """FIGHTS_QUERY is keyed on the report code alone, so a get sees load's cache entry."""
    calls: list[str] = []
    repository = recording_repository(calls)

    repository.load("abc123", 36)
    assert sorted(set(calls)) == [
        "Abilities", "Actors", "Affixes", "Casts", "DamageDoneGraph", "DamageTaken",
        "Deaths", "EnemyCasts", "EnemyDeaths", "Fights", "Healing", "Interrupts",
        "PlayerDetails", "Resurrects", "Talents",
    ]

    calls.clear()
    repository.get("abc123", 36)
    assert calls == []


def test_a_loaded_run_carries_each_abilitys_icon_file_name(tmp_path: Path) -> None:
    repository = recording_repository(
        [],
        tmp_path,
        abilities_rows=[{"gameID": 48792, "name": "Icebound Fortitude", "icon": "spell_x.jpg"}],
    )
    loaded = repository.load("CODE", 36)
    assert loaded.ability_icon_map[48792] == "spell_x.jpg"


def test_an_ability_with_no_icon_contributes_no_pair(tmp_path: Path) -> None:
    repository = recording_repository(
        [],
        tmp_path,
        abilities_rows=[{"gameID": 48792, "name": "Icebound Fortitude", "icon": None}],
    )
    loaded = repository.load("CODE", 36)
    assert dict(loaded.ability_icon_map) == {}


def test_a_loaded_run_carries_every_stream() -> None:
    loaded = recording_repository([]).load("abc123", 36)
    assert loaded.run.keystone_level == 16
    assert [cast.ability_id for cast in loaded.casts] == [100]
    assert [death.actor_id for death in loaded.deaths] == [693]
    assert [row.ability_id for row in loaded.enemy_cast_rows] == [200]
    assert [interrupt.interrupted_ability_id for interrupt in loaded.interrupts] == [400]
    assert [death.actor_id for death in loaded.enemy_deaths] == [702]
    assert [taken.amount for taken in loaded.damage_taken] == [1000]


def test_a_full_load_carries_the_damage_done_series() -> None:
    """One graph call per run, on the profile that draws the timeline."""
    loaded = recording_repository([]).load("abc123", 36)
    assert [series.actor_id for series in loaded.damage_done] == [1]
    assert loaded.damage_done[0].amounts == (600,)


def test_a_speed_reference_never_fetches_the_damage_graph(tmp_path: Path) -> None:
    """No comparison reads it, and a reference run paying for it would spend
    quota on a track nothing draws.

    The call is what is asserted, not only the empty field: a speed reference
    builds its `LoadedRun` without a `damage_done` argument at all, so a fetch
    moved above that early return would leave the field empty and still have
    spent the point.
    """
    calls: list[str] = []
    loaded, _ = recording_repository(calls, tmp_path).load_speed_reference("abc123", None)
    assert "DamageDoneGraph" not in calls
    assert loaded.damage_done == ()


def test_load_fetches_a_healing_window_per_death_and_the_fight_s_resurrections(
    tmp_path: Path,
) -> None:
    calls: list[str] = []
    repository = recording_repository(calls, tmp_path)
    loaded = repository.load("abc123", None)
    assert calls.count("Healing") == 1
    assert calls.count("Resurrects") == 1
    assert [(h.ability_id, h.amount) for h in loaded.healing] == [(774, 9100)]
    assert [(r.caster_id, r.actor_id) for r in loaded.resurrections] == [(7, 693)]


def test_a_speed_reference_fetches_only_the_streams_the_speed_comparisons_read(
    tmp_path: Path,
) -> None:
    """Route, tempo and confounds read a speed member's run, deaths, enemy casts and
    interrupts (`grep -rn "member\\.|theirs\\." src/wowperf/domain/comparison/`).
    Casts, talents, damage taken, enemy deaths, healing and resurrections exist for
    our own analysers and death cards or for the parse axis; fetching any of them
    for a speed reference spends points and cache on data nothing here reads.
    """
    calls: list[str] = []
    repository = recording_repository(calls, tmp_path)

    repository.load_speed_reference("abc123", None)

    assert sorted(set(calls)) == [
        "Abilities", "Affixes", "Deaths", "EnemyCasts", "Fights", "Interrupts"
    ]


def test_a_speed_reference_carries_its_streams_and_leaves_the_rest_empty(tmp_path: Path) -> None:
    loaded, _ = recording_repository([], tmp_path).load_speed_reference("abc123", None)

    assert [death.actor_id for death in loaded.deaths] == [693]
    assert [row.ability_id for row in loaded.enemy_cast_rows] == [200]
    assert [row.interrupted_ability_id for row in loaded.interrupts] == [400]
    assert loaded.casts == ()
    assert loaded.damage_taken == ()
    assert loaded.enemy_deaths == ()
    assert loaded.healing == ()
    assert loaded.resurrections == ()


def test_a_speed_reference_reports_whether_it_was_served_entirely_from_cache(
    tmp_path: Path,
) -> None:
    repository = recording_repository([], tmp_path)

    _, first = repository.load_speed_reference("abc123", None)
    assert first is False

    _, second = repository.load_speed_reference("abc123", None)
    assert second is True


def test_a_parse_reference_fetches_only_the_streams_the_parse_comparisons_read(
    tmp_path: Path,
) -> None:
    """spells and compare_talents read a parse member's run and casts; compare_talents
    reaches `top.run.players[...].talent_import_string`, which is why talents is
    fetched even though it names no field of its own on `ParseMember` — grepping
    `member\\.|theirs\\.` alone misses it, because the read goes through `top.run`,
    not a `member.` attribute. Deaths, enemy casts and interrupts are the speed
    axis's queries and are never fetched here.
    """
    calls: list[str] = []
    repository = recording_repository(calls, tmp_path)

    repository.load_parse_reference("abc123", None)

    assert sorted(set(calls)) == [
        "Abilities", "Affixes", "Casts", "Fights", "PlayerDetails", "Talents",
    ]


def test_a_parse_reference_carries_its_streams_and_leaves_the_rest_empty(tmp_path: Path) -> None:
    loaded, _ = recording_repository([], tmp_path).load_parse_reference("abc123", None)

    assert [cast.ability_id for cast in loaded.casts] == [100]
    assert loaded.deaths == ()
    assert loaded.enemy_cast_rows == ()
    assert loaded.interrupts == ()
    assert loaded.damage_taken == ()
    assert loaded.enemy_deaths == ()
    assert loaded.healing == ()
    assert loaded.resurrections == ()


def test_a_parse_reference_carries_each_abilitys_icon_file_name(tmp_path: Path) -> None:
    repository = recording_repository(
        [], tmp_path,
        abilities_rows=[{"gameID": 157997, "name": "Ice Nova", "icon": "spell_x.jpg"}],
    )
    loaded, _ = repository.load_parse_reference("abc123", None)
    assert loaded.ability_icon_map[157997] == "spell_x.jpg"


def test_a_parse_reference_reports_whether_it_was_served_entirely_from_cache(
    tmp_path: Path,
) -> None:
    repository = recording_repository([], tmp_path)

    _, first = repository.load_parse_reference("abc123", None)
    assert first is False

    _, second = repository.load_parse_reference("abc123", None)
    assert second is True


def test_a_speed_reference_fetches_no_loadouts(tmp_path: Path) -> None:
    # The speed axis compares a group, not a player. One player's crit rating
    # against five players in five specialisations is a number with no meaning,
    # so the 2.00 points are not spent.
    calls: list[str] = []
    repository = recording_repository(calls, tmp_path)

    repository.load_speed_reference("abc123", None)

    assert "PlayerDetails" not in calls


def test_a_parse_reference_fetches_loadouts(tmp_path: Path) -> None:
    calls: list[str] = []
    repository = recording_repository(calls, tmp_path)

    repository.load_parse_reference("abc123", None)

    assert "PlayerDetails" in calls


def test_from_cache_reflects_a_partial_hit_before_becoming_a_full_one(tmp_path: Path) -> None:
    """Fights, Affixes and Abilities are warmed by an earlier speed load, but Casts
    and Talents are still new to a first parse load of the same report. This proves
    the aggregate catches a mixed result, not only the all-hit or all-miss case a
    flag copied from the first or the last query would also get right by accident.
    """
    repository = recording_repository([], tmp_path)
    repository.load_speed_reference("abc123", None)

    _, first_parse_load = repository.load_parse_reference("abc123", None)
    assert first_parse_load is False

    _, second_parse_load = repository.load_parse_reference("abc123", None)
    assert second_parse_load is True


def test_a_degraded_affix_fetch_counts_as_a_miss_in_the_from_cache_aggregate(
    tmp_path: Path,
) -> None:
    """A malformed affix table is never cached (see
    `test_a_malformed_affix_table_degrades_to_ids_and_caches_nothing`), so a
    reference whose affix fetch keeps failing must never report
    `from_cache=True` just because every other query it took happened to
    already be warm from an earlier load of the same report.
    """
    bad_affixes: dict[str, Any] = {"reportData": {}}
    repository = recording_repository([], tmp_path, affixes_payloads=[bad_affixes])

    repository.load_speed_reference("abc123", None)  # warms every query but Affixes
    _, from_cache = repository.load_speed_reference("abc123", None)

    assert from_cache is False


def test_load_reads_health_samples_off_the_casts(tmp_path: Path) -> None:
    loaded = recording_repository([], tmp_path).load("abc123", None)
    assert [(s.hit_points, s.max_hit_points) for s in loaded.health_samples] == [(61200, 99000)]


def test_the_healing_window_is_bounded_by_the_death_and_resurrects_span_the_fight(
    tmp_path: Path,
) -> None:
    """The healing window ends at the death; resurrections are asked for once, fight-wide."""
    from wowperf.adapters.wcl.queries import HEALING_QUERY, RESURRECTS_QUERY

    repository = recording_repository([], tmp_path)
    repository.load("abc123", None)
    healing_key = cache_key(
        HEALING_QUERY,
        {"code": "abc123", "fightId": 36, "actorId": 693,
         "startTime": 5000.0 - 10_000, "endTime": 5000.0},
    )
    resurrects_key = cache_key(
        RESURRECTS_QUERY,
        {"code": "abc123", "fightId": 36, "startTime": 0.0, "endTime": 1920000.0},
    )
    miss = {"miss": "the repository did not cache this window"}
    healing_payload, _ = repository.cache.get_or_fetch(healing_key, lambda: miss)
    resurrects_payload, _ = repository.cache.get_or_fetch(resurrects_key, lambda: miss)
    assert healing_payload != miss
    assert resurrects_payload != miss


def test_two_deaths_inside_one_run_up_share_a_single_healing_window(tmp_path: Path) -> None:
    """Overlapping run-ups are asked for once, so no heal reaches a card twice.

    A window per death would fetch the seconds the two share twice over, and
    both cards would then count every heal in them twice, health column and all.
    """
    calls: list[str] = []
    repository = recording_repository(calls, tmp_path, deaths=two_deaths(5000, 8000))

    loaded = repository.load("abc123", None)

    assert [death.timestamp_ms for death in loaded.deaths] == [5000, 8000]
    assert calls.count("Healing") == 1
    assert [(heal.ability_id, heal.timestamp_ms) for heal in loaded.healing] == [(774, 4500)]


def test_two_deaths_further_apart_than_the_run_up_keep_their_own_windows(tmp_path: Path) -> None:
    """They share no second, so merging must not reach across the gap between them."""
    calls: list[str] = []
    repository = recording_repository(calls, tmp_path, deaths=two_deaths(5000, 70_000))

    repository.load("abc123", None)

    assert calls.count("Healing") == 2


def two_deaths(first_ms: int, second_ms: int) -> list[dict[str, Any]]:
    """Two deaths of the fixture's one player, at the times the caller names."""
    return [
        {"type": "death", "sourceID": -1, "targetID": 693, "timestamp": first_ms},
        {"type": "death", "sourceID": -1, "targetID": 693, "timestamp": second_ms},
    ]


def test_the_casts_query_asks_for_the_casters_resources() -> None:
    from wowperf.adapters.wcl.queries import CASTS_QUERY

    assert "includeResources: true" in CASTS_QUERY


def test_a_run_carries_its_affix_names_from_game_data(tmp_path: Path) -> None:
    """An affix the game data does not list resolves to its id, never to nothing."""
    run = recording_repository([], tmp_path).get("abc123", None)

    assert run.affix_ids == (9, 10, 147)
    assert run.affix_names == ("Tyrannical", "Fortified", "147")


def test_the_affix_table_is_fetched_once_for_two_runs(tmp_path: Path) -> None:
    """It is game-wide and argument-free, so one cached response serves every run."""
    calls: list[str] = []
    repository = recording_repository(calls, tmp_path)

    repository.load("abc123", 36)
    repository.get("abc123", 36)

    assert calls.count("Affixes") == 1


def repository_with_affix_answers(
    affix_payloads: list[dict[str, Any]], tmp_path: Path
) -> tuple[WclRunRepository, list[str]]:
    """Build a repository whose Affixes query answers from `affix_payloads` in order,
    cycling once exhausted (so a single bad payload can answer every call, and a
    bad-then-good pair answers the first call badly and every later one well).
    Every other query answers as the fixture fight does, so `get` still builds a
    real run regardless of what the affix table says.
    """
    calls: list[str] = []
    answers = itertools.cycle(affix_payloads)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        name = operation_name(json.loads(request.content))
        calls.append(name)
        if name == "Fights":
            return httpx.Response(200, json={"data": FIGHTS_PAYLOAD})
        assert name == "Affixes"
        return httpx.Response(200, json={"data": next(answers)})

    return a_repository(handler, tmp_path), calls


def test_a_malformed_affix_table_degrades_to_ids_and_caches_nothing(tmp_path: Path) -> None:
    """A payload with no gameData.affixes must not be cached, so a later get retries it."""
    bad_payload: dict[str, Any] = {"reportData": {}}
    repository, calls = repository_with_affix_answers([bad_payload], tmp_path)

    run = repository.get("abc123", None)
    assert run.affix_names == ("9", "10", "147")

    calls.clear()
    repository.get("abc123", None)
    assert calls.count("Affixes") == 1


def test_a_good_affix_table_after_a_bad_one_is_read_and_cached(tmp_path: Path) -> None:
    """Nothing unusable is cached, so a later, well-formed answer is read normally."""
    bad_payload: dict[str, Any] = {"reportData": {}}
    good_payload: dict[str, Any] = {
        "gameData": {
            "affixes": [
                {"id": 9, "name": "Tyrannical"},
                {"id": 10, "name": "Fortified"},
                {"id": 147, "name": "Xal'atath's Guile"},
            ]
        }
    }
    repository, calls = repository_with_affix_answers([bad_payload, good_payload], tmp_path)

    first = repository.get("abc123", None)
    assert first.affix_names == ("9", "10", "147")

    second = repository.get("abc123", None)
    assert second.affix_names == ("Tyrannical", "Fortified", "Xal'atath's Guile")


def build_null_report_repository(tmp_path: Path, calls: list[str]) -> WclRunRepository:
    """A repository whose API answers HTTP 200 with a null report and no errors.

    This is what Warcraft Logs returns for an unlisted or unknown report code.
    """

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        calls.append(str(request.url))
        return httpx.Response(200, json={"data": {"reportData": {"report": None}}})

    return a_repository(handler, tmp_path)


def test_a_null_report_raises_an_ingest_error_naming_the_code(tmp_path: Path) -> None:
    repository = build_null_report_repository(tmp_path, [])
    with pytest.raises(IngestError, match="Report abc123 was not found"):
        repository.get("abc123", None)


def test_a_null_report_is_never_written_to_the_cache(tmp_path: Path) -> None:
    """A cached null would be permanent: get_or_fetch short-circuits on the file existing."""
    cache_dir = tmp_path / "cache"
    calls: list[str] = []
    repository = build_null_report_repository(cache_dir, calls)

    with pytest.raises(IngestError):
        repository.get("abc123", None)
    assert list(cache_dir.iterdir()) == []

    # The report being made public later must be reachable, so the second attempt
    # has to hit the network rather than a poisoned cache entry.
    with pytest.raises(IngestError):
        repository.get("abc123", None)
    assert len(calls) == 2


def test_a_null_report_cached_by_an_older_build_reports_the_problem(tmp_path: Path) -> None:
    """Caches written before the write-side check exists must not crash on a null."""
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir(parents=True)
    poisoned = cache_dir / f"{cache_key(FIGHTS_QUERY, {'code': 'abc123'})}.json"
    poisoned.write_text(json.dumps({"reportData": {"report": None}}), encoding="utf-8")

    repository = build_null_report_repository(cache_dir, [])
    with pytest.raises(IngestError, match="Report abc123 was not found"):
        repository.get("abc123", None)


NO_FIGHTS = {**FIGHTS_PAYLOAD["reportData"]["report"], "fights": None}
NO_PLAYERS = {**FIGHTS_PAYLOAD["reportData"]["report"], "masterData": None}

MALFORMED_ANSWERS = pytest.mark.parametrize(
    ("operation", "report", "missing"),
    [
        ("Casts", {"events": None}, "events.data"),
        ("Healing", {"events": {"data": None, "nextPageTimestamp": None}}, "events.data"),
        ("Fights", NO_FIGHTS, "fights"),
        ("Fights", NO_PLAYERS, "masterData.actors"),
        ("Abilities", {"masterData": None}, "masterData.abilities"),
        ("Actors", {"masterData": {"actors": None}}, "masterData.actors"),
    ],
    ids=["no events page", "a page without events", "fights", "players", "abilities", "actors"],
)


@MALFORMED_ANSWERS
def test_a_run_that_met_a_malformed_answer_is_healed_by_the_next_one(
    tmp_path: Path, operation: str, report: dict[str, Any], missing: str
) -> None:
    """Cached, the answer would fail every later run: for a day, or for good."""
    calls: list[str] = []
    repository = recording_repository(calls, tmp_path, malformed=(operation, report))

    with pytest.raises(WclError) as refused:
        repository.load("abc123", None)
    said = str(refused.value)
    assert operation in said and "abc123" in said and f"`{missing}`" in said
    assert "the next run asks for it again" in said

    healed = repository.load("abc123", None)

    assert healed == recording_repository([]).load("abc123", None)
    assert calls.count(operation) == 2


def test_only_the_malformed_answer_is_asked_for_again(tmp_path: Path) -> None:
    calls: list[str] = []
    repository = recording_repository(calls, tmp_path, malformed=("Healing", {"events": None}))
    with pytest.raises(WclError):
        repository.load("abc123", None)
    calls.clear()

    repository.load("abc123", None)

    assert calls == ["Healing"]


@pytest.mark.parametrize(
    ("query", "scope", "stored"),
    [
        (
            DEATHS_QUERY,
            {"fightId": 36, "startTime": 0.0, "endTime": 1920000.0},
            {"reportData": {"report": {"events": None}}},
        ),
        (FIGHTS_QUERY, {}, {"reportData": {"report": NO_FIGHTS}}),
        (ABILITIES_QUERY, {}, {"reportData": {"report": {"masterData": None}}}),
        (PLAYER_DETAILS_QUERY, {"fightId": 36}, {"reportData": {"report": None}}),
        (PLAYER_DETAILS_QUERY, {"fightId": 36}, None),
    ],
    ids=["an events page", "fights", "abilities", "a null report", "nothing at all"],
)
def test_a_malformed_answer_already_cached_is_asked_for_again_and_replaced(
    tmp_path: Path, query: str, scope: dict[str, Any], stored: dict[str, Any] | None
) -> None:
    """A cache filled by a build that kept such answers heals by itself: the entry's name is
    a hash, so a reader told to delete it could not tell which report it holds. A list of
    fights brings the names and the actors with it: with no list to compare, nothing says
    they are as recent."""
    entry = tmp_path / f"{cache_key(query, {'code': 'abc123', **scope})}.json"
    recording_repository([], tmp_path).load("abc123", None)
    sound = entry.read_bytes()
    entry.write_text(json.dumps(stored), encoding="utf-8")
    calls: list[str] = []

    healed = recording_repository(calls, tmp_path).load("abc123", None)

    assert healed == recording_repository([]).load("abc123", None)
    asked = operation_name({"query": query})
    assert calls == ([asked, "Abilities", "Actors"] if asked == "Fights" else [asked])
    assert entry.read_bytes() == sound


def test_a_report_answered_without_its_fights_is_not_read_as_a_night_without_a_boss(
    tmp_path: Path,
) -> None:
    """No fight and no answer look alike once read, and only one of them is a fact."""
    repository = recording_raid_repository([], tmp_path, malformed=("Fights", NO_FIGHTS))

    with pytest.raises(WclError, match="`fights`"):
        repository.load_night("raid123", None)

    assert repository.load_night("raid123", None).bosses


def test_a_stream_without_an_event_is_cached_like_any_other(tmp_path: Path) -> None:
    """Empty is an answer: the raid fixture's fight has no resurrection."""
    calls: list[str] = []
    repository = recording_raid_repository(calls, tmp_path)

    repository.load_encounter("raid123", 22)
    repository.load_encounter("raid123", 22)

    assert calls.count("Resurrects") == 1


def test_load_fetches_talents_and_get_does_not() -> None:
    calls: list[str] = []
    subject = recording_repository(calls)

    subject.load("abc123", 36)
    assert "Talents" in calls

    calls.clear()
    subject.get("abc123", 36)
    assert "Talents" not in calls


def test_actors_query_carries_no_type_filter() -> None:
    """Verify ACTORS_QUERY has no type argument on actors selection.

    A report's death stream contains pets, dungeon mechanics, and other non-NPC actors
    that Warcraft Logs models as hostile. If ACTORS_QUERY filters to `actors(type: "NPC")`
    only, those actors cannot resolve: the ingest fails with a missing actor error.
    This test catches any reintroduction of the type filter and prevents silent regression.
    The selection now also carries `name`, `type`, `subType` and `petOwner`, for the boss
    finder and the pet folding.
    """
    assert 'actors(type:' not in ACTORS_QUERY
    assert 'actors { id gameID name type subType petOwner }' in ACTORS_QUERY


def an_aura_payload() -> dict[str, object]:
    return {
        "data": {
            "reportData": {
                "report": {
                    "onSelf": {
                        "data": {
                            "auras": [
                                {
                                    "name": "Coagulopathy",
                                    "guid": 391477,
                                    "totalUptime": 5000,
                                    "totalUses": 1,
                                    "bands": [{"startTime": 0, "endTime": 5000}],
                                }
                            ],
                            "totalTime": 5000,
                        }
                    },
                }
            }
        }
    }


def test_auras_come_back_for_the_actor_that_was_asked_for(tmp_path: Path) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if "oauth" in str(request.url):
            return httpx.Response(200, json={"access_token": "t", "expires_in": 3600})
        body = json.loads(request.content)
        calls.append(operation_name(body))
        return httpx.Response(200, json=an_aura_payload())

    repository = a_repository(handler, tmp_path)
    auras = repository.auras("abc123", 36, 7)

    assert calls == ["AuraTable"]
    assert auras.actor_id == 7
    assert [a.name for a in auras.on_self] == ["Coagulopathy"]


def test_a_second_lookup_for_the_same_actor_is_served_from_the_cache(tmp_path: Path) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if "oauth" in str(request.url):
            return httpx.Response(200, json={"access_token": "t", "expires_in": 3600})
        body = json.loads(request.content)
        calls.append(operation_name(body))
        return httpx.Response(200, json=an_aura_payload())

    repository = a_repository(handler, tmp_path)
    repository.auras("abc123", 36, 7)
    repository.auras("abc123", 36, 7)

    assert calls == ["AuraTable"], "the second lookup should not reach the network"


def test_a_null_data_block_raises_a_wcl_error_naming_the_code(tmp_path: Path) -> None:
    """A GraphQL response can carry a null `data` block itself, not only a null
    nested report: the aura table query hits this for a fight the API cannot
    resolve. `WclClient.execute` now raises `WclError` for a null `data` block
    itself, before this repository's `require_report` guard is ever reached —
    so a null `data` block never reaches `cached_query` as a bare `None` to subscript."""

    def handler(request: httpx.Request) -> httpx.Response:
        if "oauth" in str(request.url):
            return httpx.Response(200, json={"access_token": "t", "expires_in": 3600})
        return httpx.Response(200, json={"data": None})

    repository = a_repository(handler, tmp_path)
    with pytest.raises(WclError, match="null 'data' block.*abc123"):
        repository.auras("abc123", 36, 7)


def test_two_different_actors_do_not_collide_in_the_cache(tmp_path: Path) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if "oauth" in str(request.url):
            return httpx.Response(200, json={"access_token": "t", "expires_in": 3600})
        body = json.loads(request.content)
        calls.append(operation_name(body))
        return httpx.Response(200, json=an_aura_payload())

    repository = a_repository(handler, tmp_path)
    repository.auras("abc123", 36, 7)
    repository.auras("abc123", 36, 8)

    assert len(calls) == 2, "a different actor is a different query"


def _quota_carrying_repository(tmp_path: Path) -> WclRunRepository:
    """A repository whose every response carries a quota block, as the live API's do."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        body = json.loads(request.content)
        # A degraded affix table caches nothing and so is refetched every time,
        # which would make the second run below look like a miss for the wrong
        # reason. This one parses.
        if operation_name(body) == "Affixes":
            payload: dict[str, Any] = {"gameData": {"affixes": [{"id": 9, "name": "Tyrannical"}]}}
        else:
            payload = dict(FIGHTS_PAYLOAD)
        payload["rateLimitData"] = {
            "limitPerHour": 3600,
            "pointsSpentThisHour": 5.0,
            "pointsResetIn": 900,
        }
        return httpx.Response(200, json={"data": payload})

    return a_repository(handler, tmp_path)


def test_the_cache_never_stores_the_quota_block(tmp_path: Path) -> None:
    """An entry lives for a day or forever, so a counter stored in one goes stale
    and would then be handed back as though it were current."""
    _quota_carrying_repository(tmp_path).get("abc123", None)

    entries = list(tmp_path.glob("*.json"))
    assert entries, "nothing was cached, so the assertion below would prove nothing"
    for entry in entries:
        assert "rateLimitData" not in entry.read_text(encoding="utf-8")


def test_a_cache_hit_records_no_reading_because_it_spent_no_points(tmp_path: Path) -> None:
    repository = _quota_carrying_repository(tmp_path)
    repository.get("abc123", None)
    after_first_run = len(repository.client.costs.costs())

    repository.get("abc123", None)

    assert len(repository.client.costs.costs()) == after_first_run


# A raid report, the boss-fight counterpart of FIGHTS_PAYLOAD above: trash carries
# encounterID 0, and two boss fights carry difficulty/size/fightPercentage, which a
# keystone fight never does. Report code and player names match the fixtures
# tests/adapters/wcl/test_ingest.py already builds for build_encounter, so the whole
# slice tells one consistent fixture story.
RAID_REPORT_CODE = "cW38jmwdnZfbHVL4"

RAID_FIGHTS_PAYLOAD: dict[str, Any] = {
    "reportData": {
        "report": {
            "code": RAID_REPORT_CODE,
            "title": "Raid Night",
            "startTime": 0,
            "endTime": 700_000,
            "fights": [
                {"id": 1, "name": "Trash", "encounterID": 0, "kill": None,
                 "keystoneLevel": None},
                {
                    "id": 22, "name": "The Twin Fangs", "encounterID": 3421,
                    "keystoneLevel": None, "difficulty": 4, "size": 20,
                    "kill": True, "fightPercentage": 0.01,
                    "startTime": 1_000, "endTime": 375_000,
                    "friendlyPlayers": [11, 12],
                    "friendlySpecs": ["Arcane", "Protection"],
                    "friendlyItemLevels": [700, 702],
                },
                {
                    "id": 30, "name": "Ula'tek", "encounterID": 3492,
                    "keystoneLevel": None, "difficulty": 4, "size": 20,
                    "kill": False, "fightPercentage": 16.49,
                    "startTime": 400_000, "endTime": 700_000,
                    "friendlyPlayers": [11, 12],
                    "friendlySpecs": ["Arcane", "Protection"],
                    "friendlyItemLevels": [700, 702],
                },
            ],
            "masterData": {
                "actors": [
                    {"id": 11, "name": "Emberkin", "subType": "Mage", "server": "Hyjal"},
                    {"id": 12, "name": "Stonewake", "subType": "Warrior", "server": "Hyjal"},
                ]
            },
        }
    }
}


# `Report.rankings` for fight 22 (the kill), one row per `playerMetric`. The
# two payloads give the same player a different `amount` -- 59991.462335693
# for `dps` against 44818.47826087 for `bossdps`, the ratio measured
# 2026-09-14 -- so a load that queried "dps" twice would answer identically to
# one that queried both metrics, and no test built only on identical rows
# could tell the difference.
RAID_RANKINGS_DPS_PAYLOAD: dict[str, Any] = {
    "reportData": {
        "report": {
            "rankings": {
                "data": [
                    {
                        "fightID": 22,
                        "difficulty": 4,
                        "partition": 1,
                        "size": 20,
                        "kill": True,
                        "roles": {
                            "tanks": {"characters": []},
                            "healers": {"characters": []},
                            "dps": {
                                "characters": [
                                    {
                                        "name": "Emberkin", "class": "Mage", "spec": "Arcane",
                                        "amount": 59991.462335693, "rank": "~5764",
                                        "best": "~3746", "rankPercent": 80,
                                        "bracketPercent": 73, "totalParses": 31004,
                                    }
                                ]
                            },
                        },
                    }
                ]
            }
        }
    }
}

RAID_RANKINGS_BOSSDPS_PAYLOAD: dict[str, Any] = {
    "reportData": {
        "report": {
            "rankings": {
                "data": [
                    {
                        "fightID": 22,
                        "difficulty": 4,
                        "partition": 1,
                        "size": 20,
                        "kill": True,
                        "roles": {
                            "tanks": {"characters": []},
                            "healers": {"characters": []},
                            "dps": {
                                "characters": [
                                    {
                                        "name": "Emberkin", "class": "Mage", "spec": "Arcane",
                                        "amount": 44818.47826087, "rank": "~3747",
                                        "best": "~2017", "rankPercent": 87,
                                        "bracketPercent": 81, "totalParses": 28826,
                                    }
                                ]
                            },
                        },
                    }
                ]
            }
        }
    }
}

# Fight 30 is the wipe: no row for either metric, exactly as a wipe returns
# nothing to distinguish it from a kill -- design section 14 item 7.
RAID_RANKINGS_EMPTY_PAYLOAD: dict[str, Any] = {
    "reportData": {"report": {"rankings": {"data": []}}}
}


def raid_events(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {"reportData": {"report": {"events": {"data": rows, "nextPageTimestamp": None}}}}


RAID_ABILITIES_PAYLOAD: dict[str, Any] = {
    "reportData": {
        "report": {
            "masterData": {
                "abilities": [{"gameID": 900, "name": "Venom Bolt", "icon": "spell_x.jpg"}]
            }
        }
    }
}

RAID_DAMAGE_DONE_GRAPH_PAYLOAD: dict[str, Any] = {
    "reportData": {
        "report": {
            "graph": {
                "data": {
                    "series": [
                        {
                            "id": 11, "guid": 1001, "type": "Mage",
                            "pointStart": 0, "pointInterval": 6000.0,
                            "total": 600, "data": [100.0],
                        }
                    ],
                    "startTime": 0, "endTime": 700_000,
                }
            }
        }
    }
}

RAID_TALENTS_PAYLOAD: dict[str, Any] = {
    "reportData": {"report": {"fights": [{"id": 22, "a11": "C4DAAAAA", "a12": "C4DBBBBB"}]}}
}

RAID_EVENT_PAYLOADS: dict[str, dict[str, Any]] = {
    "Casts": raid_events(
        [{"type": "cast", "sourceID": 11, "abilityGameID": 900, "timestamp": 2_000}]
    ),
    "Deaths": raid_events(
        [{"type": "death", "sourceID": -1, "targetID": 11, "timestamp": 5_000}]
    ),
    "EnemyCasts": raid_events(
        [{"type": "cast", "sourceID": 701, "abilityGameID": 950, "timestamp": 2_500}]
    ),
    "Interrupts": raid_events(
        [
            {
                "type": "interrupt", "abilityGameID": 300, "extraAbilityGameID": 950,
                "sourceID": 11, "targetID": 701, "targetInstance": 0, "timestamp": 2_600,
            }
        ]
    ),
    "DamageTaken": raid_events(
        [{"type": "damage", "abilityGameID": 900, "targetID": 11, "amount": 500,
          "timestamp": 3_000}]
    ),
    "Healing": raid_events(
        [{"type": "heal", "abilityGameID": 774, "sourceID": 12, "targetID": 11,
          "amount": 4200, "timestamp": 4_500}]
    ),
    "Resurrects": raid_events([]),
}


def raid_payload(name: str, variables: dict[str, Any]) -> dict[str, Any]:
    """The `data` block the raid fixture answers for one operation.

    An operation with no branch here raises KeyError, so a fetch nobody expected
    fails the test that made it rather than passing on an empty answer. Every
    answer is a fresh copy, so a caller that edits one cannot change the answer
    the next caller gets.
    """
    if name == "Fights":
        answer = RAID_FIGHTS_PAYLOAD
    elif name == "Abilities":
        answer = RAID_ABILITIES_PAYLOAD
    elif name == "DamageDoneGraph":
        answer = RAID_DAMAGE_DONE_GRAPH_PAYLOAD
    elif name == "ReportRankings":
        if variables["fightId"] != 22:
            answer = RAID_RANKINGS_EMPTY_PAYLOAD
        elif variables["metric"] == "bossdps":
            answer = RAID_RANKINGS_BOSSDPS_PAYLOAD
        else:
            answer = RAID_RANKINGS_DPS_PAYLOAD
    elif name == "Talents":
        answer = RAID_TALENTS_PAYLOAD
    else:
        answer = RAID_EVENT_PAYLOADS[name]
    return copy.deepcopy(answer)


def recording_raid_repository(
    calls: list[str],
    tmp_path: Path | None = None,
    malformed: tuple[str, dict[str, Any]] | None = None,
) -> WclRunRepository:
    """One repository whose mock transport answers a raid report, recording every
    GraphQL operation name -- the boss-fight counterpart of `recording_repository`.

    Every event stream carries a real row, distinguishable from every other, so a
    field swap in `load_encounter` (assigning `interrupts` the `enemy_cast_rows`
    builder's result, say) would make a test built on this fixture fail.
    """

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        body = json.loads(request.content)
        name = operation_name(body)
        calls.append(name)
        return httpx.Response(200, json={"data": raid_payload(name, body["variables"])})

    cache_dir = tmp_path if tmp_path is not None else Path(tempfile.mkdtemp())
    return a_repository(malformed_once(handler, *malformed) if malformed else handler, cache_dir)


def test_loading_a_raid_fight_fetches_the_same_streams_a_run_does() -> None:
    """The event builders are already generic; this asserts they are reached.

    A raid fight that came back with no casts and no deaths would look exactly
    like a quiet fight, which is why this asserts on the queries sent rather
    than only on the result.
    """
    calls: list[str] = []
    repository = recording_raid_repository(calls)

    loaded = repository.load_encounter(RAID_REPORT_CODE, 22)

    assert loaded.encounter.boss_name == "The Twin Fangs"
    assert loaded.encounter.kill is True
    assert loaded.casts, "casts must be fetched for a boss fight"
    assert loaded.deaths, "deaths must be fetched for a boss fight"
    assert "Casts" in calls
    assert "Deaths" in calls


def test_loading_a_wipe_is_not_refused() -> None:
    repository = recording_raid_repository([])

    loaded = repository.load_encounter(RAID_REPORT_CODE, 30)

    assert loaded.encounter.kill is False
    assert loaded.encounter.outcome == "wiped at 16.5%"


def test_loading_an_encounter_skips_the_mythic_plus_only_streams() -> None:
    """`load_encounter` must never fetch Actors or EnemyDeaths: `LoadedEncounter`
    carries no `enemy_deaths` field to put them in, and the fixture's handler has
    no branch for either -- an accidental fetch would KeyError rather than pass
    silently.
    """
    calls: list[str] = []
    repository = recording_raid_repository(calls)

    repository.load_encounter(RAID_REPORT_CODE, 22)

    assert "Actors" not in calls
    assert "EnemyDeaths" not in calls
    assert "Affixes" not in calls


def test_a_kill_takes_its_partition_from_the_report_not_the_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Design 2.2's prescription, finally built. The file's value is deliberately
    different from the API's here, so an assertion that reads the file passes
    for the wrong reason and this one does not."""
    monkeypatch.setattr(repository_module, "load_raid_partition", lambda: 99)
    repository = recording_raid_repository([])

    loaded = repository.load_encounter(RAID_REPORT_CODE, 22)

    assert loaded.encounter.partition == 1


def test_a_wipe_falls_back_to_the_file_because_no_row_exists(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(repository_module, "load_raid_partition", lambda: 99)
    repository = recording_raid_repository([])

    loaded = repository.load_encounter(RAID_REPORT_CODE, 30)

    assert loaded.encounter.partition == 99


def test_the_partition_source_is_recorded_rather_than_left_to_be_guessed() -> None:
    repository = recording_raid_repository([])

    kill = repository.load_encounter(RAID_REPORT_CODE, 22)
    wipe = repository.load_encounter(RAID_REPORT_CODE, 30)

    assert kill.partition_source == "report rankings"
    assert wipe.partition_source == "data/season.toml"


def test_a_kill_loads_both_the_dps_and_bossdps_rankings_rows() -> None:
    """Tasks 7 and 8 each read one of these two rows off `LoadedEncounter`.
    The fixture gives the same player a different `amount` per metric
    (`RAID_RANKINGS_DPS_PAYLOAD` versus `RAID_RANKINGS_BOSSDPS_PAYLOAD`), so a
    `load_encounter` that queried "dps" for both fetches could not pass this
    by coincidence. Each side is pinned to its own literal rather than only
    asserted unequal: an inequality alone would still pass if `standing` and
    `boss_standing` were swapped at construction, since the two amounts would
    still differ -- it would just be checking the wrong row against the wrong
    field, which is exactly the provenance mix-up this task exists to
    prevent."""
    repository = recording_raid_repository([])

    loaded = repository.load_encounter(RAID_REPORT_CODE, 22)

    assert loaded.standing is not None
    assert loaded.boss_standing is not None
    [dps_player] = loaded.standing.rows_named("Emberkin")
    [boss_player] = loaded.boss_standing.rows_named("Emberkin")
    assert dps_player.amount == 59991.462335693
    assert boss_player.amount == 44818.47826087
    assert dps_player.amount != boss_player.amount


def test_a_raid_parse_reference_fetches_the_roster_the_build_and_the_casts(
    tmp_path: Path,
) -> None:
    """The three values a `ParseMember` is built from, and no fourth.

    Asserted on the queries sent as well as on the result: a reference that came
    back with no casts reads exactly like a player who pressed nothing, and the
    talent string is the one thing `compare_talents` invites a reader to copy.
    """
    calls: list[str] = []
    repository = recording_raid_repository(calls, tmp_path)

    reference, from_cache = repository.load_raid_parse_reference(RAID_REPORT_CODE, 22)

    assert [player.name for player in reference.players] == ["Emberkin", "Stonewake"]
    assert reference.players[0].talent_import_string == "C4DAAAAA"
    assert reference.players[1].talent_import_string == "C4DBBBBB"
    assert reference.casts, "the cast stream every rate comparison reads never arrived"
    assert reference.ability_icons == ((900, "spell_x.jpg"),)
    assert from_cache is False
    assert "Casts" in calls


def test_a_raid_parse_reference_pays_for_nothing_the_parse_axis_never_reads(
    tmp_path: Path,
) -> None:
    """Every stream left unfetched is one a reference would be charged for.

    Each name below is a query `load_encounter` does issue for our own report,
    so this is a live distinction rather than a list of things nothing fetches.
    A reference's own rankings row is in the list too: it would say how that
    reference ranked, which is a fact about a stranger this tool has no use for.
    """
    calls: list[str] = []
    repository = recording_raid_repository(calls, tmp_path)

    repository.load_raid_parse_reference(RAID_REPORT_CODE, 22)

    for skipped in (
        "Deaths", "EnemyCasts", "Interrupts", "DamageTaken", "DamageDoneGraph",
        "Healing", "Resurrects", "ReportRankings", "Actors", "PlayerDetails",
    ):
        assert skipped not in calls, f"a raid parse reference paid for {skipped}"


def test_a_reused_raid_parse_reference_reports_itself_as_cached(tmp_path: Path) -> None:
    """A caller's provenance row distinguishes a reused reference from a fetched one."""
    calls: list[str] = []
    repository = recording_raid_repository(calls, tmp_path)

    repository.load_raid_parse_reference(RAID_REPORT_CODE, 22)
    _second, from_cache = repository.load_raid_parse_reference(RAID_REPORT_CODE, 22)

    assert from_cache is True


def test_a_raid_parse_reference_refuses_a_keystone_fight(tmp_path: Path) -> None:
    """The fight selector is the raid one, which is the whole reason this is not
    a profile of `load_parse_reference`: fight 1 of this fixture is trash, and a
    keystone selector would have taken it or raised about Mythic+."""
    repository = recording_raid_repository([], tmp_path)

    with pytest.raises(IngestError, match="not a boss fight"):
        repository.load_raid_parse_reference(RAID_REPORT_CODE, 1)


def test_the_debuff_log_reads_the_stream_and_the_actors_of_one_fight(tmp_path: Path) -> None:
    calls: list[str] = []

    log = recording_repository(calls, tmp_path).debuff_log("abc123", 36)

    assert [(event.applied, event.timestamp_ms) for event in log.events] == [
        (True, 10000),
        (False, 15000),
    ]
    assert log.end_ms == 1920000
    assert [actor.actor_id for actor in log.npc_actors if actor.sub_type == "Boss"] == [702]
    assert {"EnemyDebuffs", "Actors", "Abilities"} <= set(calls)


def test_the_debuff_log_carries_the_fights_enemy_deaths(tmp_path: Path) -> None:
    calls: list[str] = []

    log = recording_repository(calls, tmp_path).debuff_log("abc123", 36)

    assert log.deaths == ((244889, 15000),)
    assert "EnemyDeaths" in calls


def test_the_debuff_logs_deaths_cost_nothing_after_a_load(tmp_path: Path) -> None:
    """Our own run's full load already read EnemyDeaths with the same variables."""
    calls: list[str] = []
    repository = recording_repository(calls, tmp_path)

    repository.load("abc123", 36)
    repository.debuff_log("abc123", 36)

    assert calls.count("EnemyDeaths") == 1


def test_the_enemy_debuff_query_asks_for_debuffs_on_enemies() -> None:
    assert "query EnemyDebuffs(" in ENEMY_DEBUFFS_QUERY
    assert "dataType: Debuffs" in ENEMY_DEBUFFS_QUERY
    assert "hostilityType: Enemies" in ENEMY_DEBUFFS_QUERY
    assert "nextPageTimestamp" in ENEMY_DEBUFFS_QUERY

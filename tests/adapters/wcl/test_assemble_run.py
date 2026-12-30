# ABOUTME: The assembly of a key runs over any payload source, not only the API behind the cache.
# ABOUTME: The base of keys replays stored answers through it, so it must match `load`.

from collections.abc import Callable
from typing import Any

import pytest

from tests.adapters.wcl.test_repository import recording_repository
from wowperf.adapters.wcl.queries import ENEMY_DEBUFFS_QUERY, operation_name
from wowperf.adapters.wcl.repository import (
    Profile,
    RunPart,
    assemble_run,
    read_debuff_log,
)
from wowperf.domain.model import LoadedRun

CODE, KEY = "abc123", 36


def fixture_source(asked: list[str]) -> Callable[[str, dict[str, Any]], dict[str, Any]]:
    """The key's fixture as a plain function: its own API's answers, with no cache between."""
    client = recording_repository([])._client

    def source(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        name = operation_name(query)
        assert name is not None
        asked.append(name)
        return client.execute(query, variables)

    return source


def by_id(affix_ids: Any) -> tuple[str, ...]:
    """The names `load` gives the fixture's affixes: its table lacks the third."""
    known = {9: "Tyrannical", 10: "Fortified"}
    return tuple(known.get(one, str(one)) for one in affix_ids)


def assembled(
    asked: list[str] | None = None,
    profile: Profile = "full",
    skip: frozenset[RunPart] = frozenset(),
) -> LoadedRun:
    return assemble_run(
        fixture_source([] if asked is None else asked), CODE, KEY,
        affix_names=by_id, profile=profile, skip=skip,
    )


def test_a_plain_source_builds_the_run_load_builds() -> None:
    assert assembled() == recording_repository([]).load(CODE, KEY)


def test_each_reference_s_profile_builds_what_its_own_loader_builds() -> None:
    repository = recording_repository([])

    assert assembled(profile="speed") == repository.load_speed_reference(CODE, KEY)[0]
    assert assembled(profile="parse") == repository.load_parse_reference(CODE, KEY)[0]


def test_each_stream_lands_in_its_own_field() -> None:
    """Pinned to the fixture's own rows: the equality above cannot catch a stream wired into the
    wrong field, since `load` runs this same assembly."""
    loaded = assembled()

    (player,) = loaded.run.players
    assert (player.actor_id, player.talent_import_string) == (693, "C4DAAAAA")
    assert player.loadout is not None and player.loadout.stats is not None
    assert player.loadout.stats.crit == 904
    assert loaded.run.affix_names == ("Tyrannical", "Fortified", "147")
    assert [(one.actor_id, one.ability_id) for one in loaded.casts] == [(693, 100)]
    assert [(one.actor_id, one.timestamp_ms) for one in loaded.deaths] == [(693, 5_000)]
    assert [(one.source_id, one.ability_id) for one in loaded.enemy_cast_rows] == [(699, 200)]
    assert [one.interrupted_ability_id for one in loaded.interrupts] == [400]
    assert [(one.actor_id, one.game_id) for one in loaded.enemy_deaths] == [(702, 244889)]
    assert [(one.actor_id, one.amount) for one in loaded.damage_taken] == [(693, 1_000)]
    assert [one.amounts for one in loaded.damage_done] == [(600,)]
    assert [(one.ability_id, one.amount) for one in loaded.healing] == [(774, 9_100)]
    assert [(one.caster_id, one.actor_id) for one in loaded.resurrections] == [(7, 693)]
    assert [one.hit_points for one in loaded.health_samples] == [61_200]


SKIPPED: list[tuple[RunPart, str, Callable[[LoadedRun], object]]] = [
    ("talents", "Talents", lambda loaded: loaded.run.players[0].talent_import_string),
    ("loadouts", "PlayerDetails", lambda loaded: loaded.run.players[0].loadout),
    ("damage_graph", "DamageDoneGraph", lambda loaded: loaded.damage_done or None),
    ("healing", "Healing", lambda loaded: loaded.healing or None),
]


@pytest.mark.parametrize(("part", "operation", "read"), SKIPPED, ids=[one[0] for one in SKIPPED])
def test_a_part_skipped_is_never_asked_for_and_nothing_else_changes(
    part: RunPart, operation: str, read: Callable[[LoadedRun], object]
) -> None:
    everything: list[str] = []
    assembled(everything)
    asked: list[str] = []

    loaded = assembled(asked, skip=frozenset({part}))

    assert read(loaded) is None
    assert asked == [name for name in everything if name != operation]
    assert everything.count(operation) == 1


def test_the_debuff_log_is_the_one_the_repository_reads() -> None:
    asked: list[str] = []

    log = read_debuff_log(fixture_source(asked), CODE, KEY)

    assert log == recording_repository([]).debuff_log(CODE, KEY)
    assert len(log.events) == 2
    assert operation_name(ENEMY_DEBUFFS_QUERY) in asked

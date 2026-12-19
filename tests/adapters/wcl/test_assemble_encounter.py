# ABOUTME: The encounter assembly runs over any payload source, not only the API behind the cache.
# ABOUTME: The raid lab replays stored responses through it, so it must match load_encounter.

import copy
from collections.abc import Callable
from typing import Any

from tests.adapters.wcl.test_repository import (
    RAID_REPORT_CODE,
    raid_payload,
    recording_raid_repository,
)
from wowperf.adapters.wcl.queries import operation_name
from wowperf.adapters.wcl.repository import assemble_encounter


def fixture_source(asked: list[str]) -> Callable[[str, dict[str, Any]], dict[str, Any]]:
    """The raid fixture as a plain function: no client, no cache, no repository."""

    def source(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        name = operation_name(query)
        assert name is not None
        asked.append(name)
        return copy.deepcopy(raid_payload(name, variables))

    return source


def test_a_plain_source_builds_the_encounter_load_encounter_builds() -> None:
    expected = recording_raid_repository([]).load_encounter(RAID_REPORT_CODE, 22)

    assembled = assemble_encounter(fixture_source([]), RAID_REPORT_CODE, 22)

    assert assembled == expected


def test_a_wipe_assembles_as_load_encounter_loads_it() -> None:
    expected = recording_raid_repository([]).load_encounter(RAID_REPORT_CODE, 30)

    assembled = assemble_encounter(fixture_source([]), RAID_REPORT_CODE, 30)

    assert assembled == expected


def test_the_source_is_asked_for_every_stream_load_encounter_fetches() -> None:
    calls: list[str] = []
    recording_raid_repository(calls).load_encounter(RAID_REPORT_CODE, 22)
    asked: list[str] = []

    assemble_encounter(fixture_source(asked), RAID_REPORT_CODE, 22)

    assert asked == calls

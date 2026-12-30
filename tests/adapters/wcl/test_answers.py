# ABOUTME: Behaviour tests for the check made of an answer before it is kept or read from disk.
# ABOUTME: A whole answer passes, and a malformed one is named by the list its reader lacks.

from typing import Any

import pytest

from tests.adapters.wcl.test_repository import raid_events
from wowperf.adapters.wcl.answers import missing_list
from wowperf.adapters.wcl.queries import (
    ABILITIES_QUERY,
    ACTORS_QUERY,
    AURA_TABLE_QUERY,
    CASTS_QUERY,
    DAMAGE_BY_ABILITY_QUERY,
    FIGHTS_QUERY,
    LIVE_FIGHTS_QUERY,
    NPC_ACTORS_QUERY,
    PLAYER_BUFFS_QUERY,
    PLAYER_DEBUFFS_QUERY,
    REFERENCE_FIGHT_QUERY,
)


def test_a_pull_without_an_event_and_a_report_without_a_fight_lack_nothing() -> None:
    """Empty is an answer: a stream can hold no event, and a report no fight."""
    bare = {"reportData": {"report": {"fights": [], "masterData": {"actors": []}}}}

    assert missing_list(CASTS_QUERY, raid_events([])) is None
    assert missing_list(FIGHTS_QUERY, bare) is None
    nobody: dict[str, Any] = {"reportData": {"report": {"byAbility": {"data": {"entries": []}}}}}
    assert missing_list(DAMAGE_BY_ABILITY_QUERY, nobody) is None


@pytest.mark.parametrize(
    ("query", "report", "missing"),
    [
        (CASTS_QUERY, {"events": None}, "events.data"),
        (CASTS_QUERY, {"events": {"data": None, "nextPageTimestamp": None}}, "events.data"),
        (PLAYER_DEBUFFS_QUERY, {"events": None}, "events.data"),
        (PLAYER_BUFFS_QUERY, {"events": None}, "events.data"),
        (FIGHTS_QUERY, {"fights": None, "masterData": {"actors": []}}, "fights"),
        (FIGHTS_QUERY, {"fights": [], "masterData": None}, "masterData.actors"),
        (LIVE_FIGHTS_QUERY, {"fights": None}, "fights"),
        (ABILITIES_QUERY, {"masterData": None}, "masterData.abilities"),
        (ACTORS_QUERY, {"masterData": {"actors": None}}, "masterData.actors"),
        (NPC_ACTORS_QUERY, {"masterData": None}, "masterData.actors"),
        (REFERENCE_FIGHT_QUERY, {"fights": None, "masterData": {"actors": []}}, "fights"),
        (REFERENCE_FIGHT_QUERY, {"fights": [], "masterData": None}, "masterData.actors"),
        (DAMAGE_BY_ABILITY_QUERY, {"byAbility": None}, "byAbility.data.entries"),
        (DAMAGE_BY_ABILITY_QUERY, {"byAbility": {"data": None}}, "byAbility.data.entries"),
        (DAMAGE_BY_ABILITY_QUERY, {"byAbility": {"data": {}}}, "byAbility.data.entries"),
    ],
    ids=["no page", "a page without events", "a mechanic's page", "the buffs' page", "fights",
         "players",
         "live fights", "abilities", "actors", "enemies", "a reference kill's fight",
         "a reference kill's players", "no damage table", "a damage table without data",
         "a damage table without rows"],
)
def test_a_malformed_answer_is_named_by_the_list_its_reader_lacks(
    query: str, report: dict[str, Any], missing: str
) -> None:
    assert missing_list(query, {"reportData": {"report": report}}) == missing


@pytest.mark.parametrize("payload", [{}, {"reportData": None}, {"reportData": {"report": None}}])
def test_an_answer_null_above_the_list_lacks_it_too(payload: dict[str, Any]) -> None:
    assert missing_list(CASTS_QUERY, payload) == "events.data"


def test_an_answer_read_for_no_list_is_not_judged() -> None:
    """An aura table is one table per player, and its own reader refuses a null one."""
    assert missing_list(AURA_TABLE_QUERY, {"reportData": {"report": {"onSelf": None}}}) is None

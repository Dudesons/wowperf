# ABOUTME: Behaviour tests for the check the lab makes of an answer before it keeps or reads it.
# ABOUTME: A whole answer passes, and a malformed one is named by the list its reader lacks.

from typing import Any

import pytest

from tests.adapters.wcl.test_repository import raid_events
from tests.lab.fixture import CODE, LabApi
from wowperf.adapters.wcl.queries import (
    ABILITIES_QUERY,
    ACTORS_QUERY,
    AURA_TABLE_QUERY,
    CASTS_QUERY,
    FIGHTS_QUERY,
    PLAYER_DEBUFFS_QUERY,
)
from wowperf.lab.answers import missing_list
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.provision import fetch_pull


def test_no_answer_a_whole_pull_reads_lacks_a_list() -> None:
    asked: list[tuple[str, dict[str, Any]]] = []
    source = LabApi(ulatek_difficulty=5).source(asked)

    def checked(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        payload = source(query, variables)
        assert missing_list(query, payload) is None, query
        return payload

    fetch_pull(checked, CODE, 30, rules=load_boss_rules())

    assert {FIGHTS_QUERY, ABILITIES_QUERY, ACTORS_QUERY, PLAYER_DEBUFFS_QUERY} <= {
        query for query, _ in asked
    }


def test_a_pull_without_an_event_and_a_report_without_a_fight_lack_nothing() -> None:
    """Empty is an answer: a stream can hold no event, and a report no fight."""
    bare = {"reportData": {"report": {"fights": [], "masterData": {"actors": []}}}}

    assert missing_list(CASTS_QUERY, raid_events([])) is None
    assert missing_list(FIGHTS_QUERY, bare) is None


@pytest.mark.parametrize(
    ("query", "report", "missing"),
    [
        (CASTS_QUERY, {"events": None}, "events.data"),
        (CASTS_QUERY, {"events": {"data": None, "nextPageTimestamp": None}}, "events.data"),
        (PLAYER_DEBUFFS_QUERY, {"events": None}, "events.data"),
        (FIGHTS_QUERY, {"fights": None, "masterData": {"actors": []}}, "fights"),
        (FIGHTS_QUERY, {"fights": [], "masterData": None}, "masterData.actors"),
        (ABILITIES_QUERY, {"masterData": None}, "masterData.abilities"),
        (ACTORS_QUERY, {"masterData": {"actors": None}}, "masterData.actors"),
    ],
    ids=["no page", "a page without events", "a mechanic's page", "fights", "players",
         "abilities", "actors"],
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

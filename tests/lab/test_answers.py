# ABOUTME: Holds the check of an answer against everything a whole pull asks the lab's source for.
# ABOUTME: The check itself is the core's, tested in tests/adapters/wcl/test_answers.py.

from typing import Any

from tests.lab.fixture import CODE, LabApi
from wowperf.adapters.wcl.answers import missing_list
from wowperf.adapters.wcl.queries import (
    ABILITIES_QUERY,
    ACTORS_QUERY,
    FIGHTS_QUERY,
    PLAYER_DEBUFFS_QUERY,
)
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

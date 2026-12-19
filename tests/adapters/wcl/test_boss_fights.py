# ABOUTME: Behaviour tests for listing a report's boss fights, the pulls the raid lab provisions.
# ABOUTME: Trash and keystones are left out, and the report's own order is kept.

from typing import Any

from wowperf.adapters.wcl.ingest import boss_fights


def test_boss_fights_are_the_boss_pulls_in_report_order() -> None:
    fights: list[dict[str, Any]] = [
        {"id": 1, "encounterID": 0, "keystoneLevel": None},
        {"id": 30, "encounterID": 3492, "keystoneLevel": None},
        {"id": 4, "encounterID": 12660, "keystoneLevel": 16},
        {"id": 22, "encounterID": 3421, "keystoneLevel": None},
    ]

    assert [fight["id"] for fight in boss_fights(fights)] == [30, 22]

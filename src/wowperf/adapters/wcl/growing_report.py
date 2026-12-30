# ABOUTME: When a stored fight list is final, and which stored answers a changed one makes stale.
# ABOUTME: A report grows while it is logged, and the cache of our own reports never expires.

from typing import Any

from wowperf.adapters.wcl.queries import (
    ABILITIES_QUERY,
    ABILITY_TAKEN_TABLE_BY_VICTIM_QUERY,
    ABILITY_TAKEN_TABLE_QUERY,
    ACTORS_QUERY,
    AURA_TABLE_QUERY,
    DAMAGE_BY_ABILITY_QUERY,
    DAMAGE_DONE_TARGETS_QUERY,
    NPC_ACTORS_QUERY,
    PLAYER_DETAILS_QUERY,
    REPORT_RANKINGS_QUERY,
    talents_query,
)

Request = tuple[str, dict[str, Any]]
"""One query and its variables, which together name one cache entry."""

FINAL_AFTER_SECONDS = 7 * 24 * 3600.0
"""How long after its last event a report must have been read for its fight list to be final.

A group can log its next night into the same report. In the 51 reports of the repository
owner's cache (read 2026-12-30), the longest pause between two fights of one report was 69
hours, and one report first read 39 hours after its end had grown by 36 fights when it was
read again. A week leaves room for a group that raids once a week.
"""


def is_final(fight_list: dict[str, Any], written_at: float) -> bool:
    """Whether a fight list stored at `written_at`, in epoch seconds, can no longer change.

    The report's `endTime` is in epoch milliseconds and moves as the report grows (measured,
    `wcl-api` skill, "A report still being logged"), so a list read a week after the end it
    names is taken for the whole of the report.
    """
    ended_at = float(fight_list["reportData"]["report"]["endTime"]) / 1000
    return written_at - ended_at > FINAL_AFTER_SECONDS


def stale_requests(
    report_code: str, held: dict[str, Any] | None, fresh: dict[str, Any]
) -> list[Request]:
    """The requests whose stored answers may not be read beside the `fresh` fight list.

    None where the list says what the `held` one said. Otherwise the report's dictionaries,
    which are kept by report code alone and know nothing of what was logged since; and, for
    each fight whose window moved, the answers kept by its id without that window. An event
    stream needs nothing: its window is part of what it is kept by. With no list held there
    is no window to compare, and the dictionaries alone are named.
    """
    if fresh == held:
        return []
    stale: list[Request] = [
        (query, {"code": report_code})
        for query in (ABILITIES_QUERY, ACTORS_QUERY, NPC_ACTORS_QUERY)
    ]
    if held is None:
        return stale
    windows = {fight["id"]: _window(fight) for fight in _fights(fresh)}
    for fight in _fights(held):
        if windows.get(fight["id"]) != _window(fight):
            stale.extend(requests_without_the_window(report_code, fight))
    return stale


def requests_without_the_window(report_code: str, fight: dict[str, Any]) -> list[Request]:
    """Every request about one fight that names it by id and leaves its start and end out."""
    players = [int(actor_id) for actor_id in fight.get("friendlyPlayers") or []]
    of_fight = {"code": report_code, "fightId": fight["id"]}
    requests: list[Request] = [
        (PLAYER_DETAILS_QUERY, of_fight),
        (ABILITY_TAKEN_TABLE_QUERY, of_fight),
        (DAMAGE_BY_ABILITY_QUERY, of_fight),
        (talents_query(players), of_fight),
        (REPORT_RANKINGS_QUERY, {**of_fight, "metric": "dps"}),
        (REPORT_RANKINGS_QUERY, {**of_fight, "metric": "bossdps"}),
    ]
    for actor_id in players:
        requests += [
            (AURA_TABLE_QUERY, {**of_fight, "actorId": actor_id}),
            (ABILITY_TAKEN_TABLE_BY_VICTIM_QUERY, {**of_fight, "actorId": actor_id}),
            (DAMAGE_DONE_TARGETS_QUERY, {**of_fight, "sourceId": actor_id}),
        ]
    return requests


def _fights(fight_list: dict[str, Any]) -> list[dict[str, Any]]:
    fights: list[dict[str, Any]] = fight_list["reportData"]["report"]["fights"]
    return fights


def _window(fight: dict[str, Any]) -> tuple[float, float]:
    return fight["startTime"], fight["endTime"]

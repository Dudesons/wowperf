# ABOUTME: What an answer from Warcraft Logs must carry for its reader to walk it.
# ABOUTME: One check for both ends: before an answer is stored, and when it is read from disk.

import json
import re
from typing import Any

from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.queries import (
    ABILITIES_QUERY,
    ACTORS_QUERY,
    DAMAGE_BY_ABILITY_QUERY,
    FIGHTS_QUERY,
    LIVE_FIGHTS_QUERY,
    NPC_ACTORS_QUERY,
    REFERENCE_FIGHT_QUERY,
    operation_name,
)

REPORT_LISTS: dict[str, tuple[str, ...]] = {
    FIGHTS_QUERY: ("fights", "masterData.actors"),
    LIVE_FIGHTS_QUERY: ("fights",),
    ABILITIES_QUERY: ("masterData.abilities",),
    ACTORS_QUERY: ("masterData.actors",),
    NPC_ACTORS_QUERY: ("masterData.actors",),
    REFERENCE_FIGHT_QUERY: ("fights", "masterData.actors"),
    DAMAGE_BY_ABILITY_QUERY: ("byAbility.data.entries",),
}
"""The lists a reader walks in each of a report's own answers, as paths under the report."""

EVENTS = ("events.data",)
"""The list a reader walks in one page of an event stream."""

_SELECTS_EVENTS = re.compile(r"\bevents\s*\(")


def missing_list(query: str, payload: dict[str, Any]) -> str | None:
    """The first list this answer should carry and does not, by its path under the report, or
    None for a whole answer.

    A query that fails on the API's side can answer HTTP 200, no error, and a null where the
    list belongs. An empty list is whole: a stream can hold no event. An event stream is told
    by its query's text, since each of the raid lab's mechanics brings its own queries. The table
    of a party's damage by ability is judged too: without its rows it would read as a key where
    nobody did damage. The aura tables, the talents, the report rankings and the damage graphs
    are not judged here: no reader of theirs stops a pull while the raid lab fetches it.
    """
    paths = EVENTS if _SELECTS_EVENTS.search(query) else REPORT_LISTS.get(query, ())
    for path in paths:
        value: Any = payload
        for key in ("reportData", "report", *path.split(".")):
            value = value.get(key) if isinstance(value, dict) else None
        if not isinstance(value, list):
            return path
    return None


def require_lists(query: str, variables: dict[str, Any], payload: dict[str, Any]) -> None:
    """Refuse an answer just fetched that lacks a list its reader walks.

    Called before the answer is stored, whether in the response cache or in the raid lab's
    raw store: one kept would be served again to every later run.
    """
    missing = missing_list(query, payload)
    if missing is not None:
        raise WclError(
            f"Warcraft Logs answered {operation_name(query)} {json.dumps(variables)} without "
            f"its `{missing}`; the answer was not stored, so the next run asks for it again"
        )

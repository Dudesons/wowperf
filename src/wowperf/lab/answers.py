# ABOUTME: What an answer from Warcraft Logs must carry for the raid lab to read a pull.
# ABOUTME: One check for both ends: before an answer is stored, and when it is read from disk.

import re
from typing import Any

from wowperf.adapters.wcl.queries import ABILITIES_QUERY, ACTORS_QUERY, FIGHTS_QUERY

REPORT_LISTS: dict[str, tuple[str, ...]] = {
    FIGHTS_QUERY: ("fights", "masterData.actors"),
    ABILITIES_QUERY: ("masterData.abilities",),
    ACTORS_QUERY: ("masterData.actors",),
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
    by its query's text, since each mechanic brings its own queries. The aura tables, the
    talents, the report rankings and the damage graph are not judged here: no reader of theirs
    stops a pull while it is fetched.
    """
    paths = EVENTS if _SELECTS_EVENTS.search(query) else REPORT_LISTS.get(query, ())
    for path in paths:
        value: Any = payload
        for key in ("reportData", "report", *path.split(".")):
            value = value.get(key) if isinstance(value, dict) else None
        if not isinstance(value, list):
            return path
    return None

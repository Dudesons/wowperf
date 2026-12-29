# ABOUTME: A character's ranked raid kills, shaped as the API answered them on 2026-12-29.
# ABOUTME: Each rank names a guild, as a real one does, which nothing printed or kept may hold.

from typing import Any

from tests.lab.boards import GUILD

ADDRESS = "https://www.warcraftlogs.com/character/eu/kirin-tor/emberkin"
"""The page of the fixture's first player, who is in every report the fixture serves."""


def ranked_kill(
    code: str, start: int, *, fight_id: int | None = 22, duration: int = 60_000
) -> dict[str, Any]:
    """One rank: `start` is the kill's own, and the report's sits a minute before it. A kill with
    no public log has an empty code, no fight and no report start."""
    logged = bool(code)
    return {
        "report": {
            "code": code, "fightID": fight_id if logged else None,
            "startTime": start - 60_000 if logged else None,
        },
        "bracketData": 701, "spec": "Arcane", "startTime": start, "duration": duration,
        "guild": {"id": 5, "name": GUILD, "faction": 0},
    }


def character_answer(ranks: list[dict[str, Any]], counted: int | None = None) -> dict[str, Any]:
    """What `CHARACTER_KILLS_QUERY` answers, `counted` being the ranking's own count, that of its
    ranks when not given."""
    total = len(ranks) if counted is None else counted
    return {
        "worldData": {"encounter": {"id": 3421, "name": "The Twin Fangs"}},
        "characterData": {"character": {
            "id": 1, "hidden": False, "kills": {"totalKills": total, "ranks": ranks},
        }},
    }

# ABOUTME: The public reports of a zone as Warcraft Logs answered them on 2026-12-29, synthetic.
# ABOUTME: A boss, its zone and pages of reports with their pulls nested, behind a real client.

import json
from typing import Any

import httpx

from wowperf.adapters.wcl.auth import TokenProvider
from wowperf.adapters.wcl.client import WclClient
from wowperf.adapters.wcl.queries import operation_name

BOSS = 53540
ZONE = 60
NIGHT = 1_798_488_000_000
"""The start of the fixture's latest report, 2026-12-28 at 20:00 UTC, in epoch milliseconds."""

DAY = 86_400_000


def pull(
    fight_id: int,
    start: int,
    seconds: float,
    *,
    kill: bool = False,
    percentage: float = 43.21,
    difficulty: int = 4,
    size: int = 20,
) -> dict[str, Any]:
    """One pull of the boss as a report's `fights` lists it, its times counted from the
    report's start."""
    return {
        "id": fight_id, "difficulty": difficulty, "kill": kill, "size": size,
        "startTime": start, "endTime": start + int(seconds * 1000),
        "fightPercentage": 0.01 if kill else percentage,
    }


def report(code: str, start: int, *pulls: dict[str, Any]) -> dict[str, Any]:
    """One row of the list: a report's code, its start, and its pulls of the boss asked for."""
    return {"code": code, "startTime": start, "fights": list(pulls)}


class ReportsApi:
    """Answers the boss's zone and the zone's reports page by page, and records each request
    with its query's text.

    `pages` is the rows of each page in order; the last has no page after it. `boss` is what
    the encounter answers, None for an id Warcraft Logs does not know. `spent` is the quota
    reading every answer carries.
    """

    def __init__(
        self,
        pages: list[list[dict[str, Any]]],
        *,
        boss: dict[str, Any] | None | bool = True,
        spent: float = 100.0,
    ) -> None:
        self.pages = pages
        self.boss: dict[str, Any] | None = (
            {"id": BOSS, "name": "Azhemoth", "zone": {"id": ZONE, "name": "The Worldcore (PTR)"}}
            if boss is True
            else (boss or None)
        )
        self.spent = spent
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.queries: list[str] = []

    def operations(self) -> list[str]:
        return [name for name, _ in self.calls]

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        if name == "RateLimit":
            return {}
        if name == "EncounterName":
            return {"worldData": {"encounter": self.boss}}
        assert name == "ZoneReports", name
        page = int(variables["page"])
        rows = self.pages[page - 1]
        if "difficulty" in variables:
            rows = [
                {**row, "fights": [
                    fight for fight in row["fights"]
                    if fight["difficulty"] == variables["difficulty"]
                ]}
                for row in rows
            ]
        return {"reportData": {"reports": {
            "data": rows, "has_more_pages": page < len(self.pages), "current_page": page,
        }}}

    def handler(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        body = json.loads(request.content)
        name = operation_name(body["query"])
        assert name is not None
        variables: dict[str, Any] = body["variables"] or {}
        self.calls.append((name, variables))
        self.queries.append(body["query"])
        quota = {"limitPerHour": 3600, "pointsSpentThisHour": self.spent, "pointsResetIn": 600}
        data = {**self._answer(name, variables), "rateLimitData": quota}
        return httpx.Response(200, json={"data": data})

    def client(self, sleeps: list[float] | None = None) -> WclClient:
        """A real client over this fixture, whose own waits are recorded, never slept."""
        waits = sleeps if sleeps is not None else []
        http = httpx.Client(transport=httpx.MockTransport(self.handler))
        return WclClient(
            TokenProvider("id", "secret", http), http, sleep=waits.append, clock=lambda: 0.0
        )

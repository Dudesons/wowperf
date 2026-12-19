# ABOUTME: Behaviour tests for the client's last quota reading, the one that costs no query.
# ABOUTME: The reset counts down on the client's clock, and a reading past its reset is withdrawn.

from typing import Any

import httpx

from wowperf.adapters.wcl.auth import TokenProvider
from wowperf.adapters.wcl.client import RateLimit, WclClient

QUERY = "query Fights($code: String!) { reportData { report(code: $code) { code } } }"
BLOCK = {"limitPerHour": 3600, "pointsSpentThisHour": 2900.5, "pointsResetIn": 600}


def a_client(now: list[float], block: dict[str, Any] | None) -> WclClient:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        data: dict[str, Any] = {"reportData": {"report": {"code": "abc123"}}}
        if block is not None:
            data["rateLimitData"] = block
        return httpx.Response(200, json={"data": data})

    http = httpx.Client(transport=httpx.MockTransport(handler))
    return WclClient(TokenProvider("id", "secret", http), http, clock=lambda: now[0])


def test_no_reading_is_offered_before_any_response_carried_one() -> None:
    assert a_client([0.0], BLOCK).last_quota is None


def test_the_last_reading_counts_its_reset_down_on_the_clock() -> None:
    now = [100.0]
    client = a_client(now, BLOCK)
    client.execute(QUERY, {"code": "abc123"})

    now[0] = 340.0

    assert client.last_quota == RateLimit(
        limit_per_hour=3600, points_spent_this_hour=2900.5, points_reset_in=360
    )


def test_a_reading_past_its_reset_is_withdrawn() -> None:
    now = [100.0]
    client = a_client(now, BLOCK)
    client.execute(QUERY, {"code": "abc123"})

    now[0] = 700.0

    assert client.last_quota is None


def test_a_response_without_a_reading_leaves_none() -> None:
    client = a_client([0.0], None)

    client.execute(QUERY, {"code": "abc123"})

    assert client.last_quota is None

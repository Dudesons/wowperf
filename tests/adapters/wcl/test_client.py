# ABOUTME: Behaviour tests for the GraphQL transport: auth header, error surfacing, quota reads.
# ABOUTME: Routes on request path so the real TokenProvider participates rather than a stub.

from collections.abc import Callable, Sequence

import httpx
import pytest

from wowperf.adapters.wcl.auth import TokenProvider
from wowperf.adapters.wcl.client import (
    BURST_BACKOFF_SECONDS,
    CYCLE_SECONDS,
    MAX_WAITS,
    MIN_WAIT_SECONDS,
    RESET_MARGIN_SECONDS,
    TIMEOUT_PAUSE_SECONDS,
    TIMEOUT_RETRIES,
    RateLimitExceeded,
    WclClient,
)
from wowperf.adapters.wcl.cost import OperationCost, QueryCost
from wowperf.adapters.wcl.errors import WclError


def build_client(graphql: httpx.Response) -> WclClient:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        return graphql

    http = httpx.Client(transport=httpx.MockTransport(handler))
    return WclClient(TokenProvider("id", "secret", http), http)


def test_a_query_carries_the_bearer_token_and_returns_the_data_block() -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        seen["authorization"] = request.headers["authorization"]
        seen["url"] = str(request.url)
        return httpx.Response(200, json={"data": {"hello": "world"}})

    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = WclClient(TokenProvider("id", "secret", http), http)

    assert client.execute("query { hello }") == {"hello": "world"}
    assert seen["authorization"] == "Bearer abc"
    assert seen["url"] == "https://www.warcraftlogs.com/api/v2/client"


def test_graphql_errors_are_raised_with_their_messages() -> None:
    client = build_client(
        httpx.Response(200, json={"errors": [{"message": "Cannot query field dungeonPulls"}]})
    )
    with pytest.raises(WclError, match="Cannot query field dungeonPulls"):
        client.execute("query { bad }")


def test_a_200_response_with_neither_data_nor_errors_raises_a_wcl_error() -> None:
    client = build_client(httpx.Response(200, json={"extensions": {}}))
    with pytest.raises(WclError, match="neither 'data' nor 'errors'"):
        client.execute("query { hello }")


def test_a_null_data_block_raises_a_named_wcl_error() -> None:
    """{"data": null} is a real response shape, not only a null nested report.

    Casting it to a dict used to hand every caller a `None` they had no reason
    to expect, since the return type is annotated `dict[str, Any]`. Two call
    sites had no guard against it at all: the rate-limit reader in this module,
    and `rankings_block` in `ranking_repository.py` — both would raise a raw
    `AttributeError`, which is not in `analyze`'s caught exception tuple, and
    crash the CLI after the run had already been fetched and analysed.
    """
    client = build_client(httpx.Response(200, json={"data": None}))
    with pytest.raises(WclError, match="null 'data' block"):
        client.execute("query AuraTable($code: String!) { hello }", {"code": "abc123"})


def test_a_null_data_block_names_the_query_and_report_it_happened_on() -> None:
    client = build_client(httpx.Response(200, json={"data": None}))
    with pytest.raises(WclError, match="AuraTable") as exc_info:
        client.execute("query AuraTable($code: String!) { hello }", {"code": "abc123"})
    assert "abc123" in str(exc_info.value)


def test_a_null_data_block_on_the_rate_limit_query_raises_a_named_error() -> None:
    """The rate-limit reader had no guard of its own against a null `data` block:
    `self.execute(RATE_LIMIT_QUERY).get("rateLimitData")` would raise a raw
    `AttributeError` on `None`. Guarding in `execute` fixes this call site too."""
    client = build_client(httpx.Response(200, json={"data": None}))
    with pytest.raises(WclError, match="null 'data' block"):
        client.rate_limit()


def test_a_200_response_that_is_not_json_raises_a_named_wcl_error() -> None:
    """A page served in front of the API, as for maintenance, is an answer we cannot use."""
    client = build_client(httpx.Response(200, text="<html>maintenance</html>"))
    with pytest.raises(WclError, match="not JSON") as exc_info:
        client.execute("query AuraTable($code: String!) { hello }", {"code": "abc123"})
    assert "AuraTable" in str(exc_info.value)
    assert "abc123" in str(exc_info.value)
    assert isinstance(exc_info.value.__cause__, ValueError)


@pytest.mark.parametrize(
    "body",
    ["null", "[]", "3", '{"errors": null, "data": null}', '{"errors": ["no"]}', '{"data": []}'],
)
def test_an_answer_of_another_shape_raises_a_wcl_error(body: str) -> None:
    client = build_client(httpx.Response(200, text=body))
    with pytest.raises(WclError, match="AuraTable"):
        client.execute("query AuraTable($code: String!) { hello }", {"code": "abc123"})


def test_an_exhausted_point_budget_raises_a_named_error_once_the_waits_are_spent() -> None:
    slept: list[float] = []
    client, _ = scripted_client([httpx.Response(429, text="Too Many Requests")] * 3, slept)
    with pytest.raises(RateLimitExceeded):
        client.execute("query { hello }")
    assert len(slept) == MAX_WAITS


class FakeClock:
    """A monotonic clock a test moves by hand; every sleep advances it too."""

    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def quota(spent: float, reset_in: int, limit: int = 3600) -> httpx.Response:
    """A 200 whose only content is its own quota reading."""
    return httpx.Response(
        200,
        json={
            "data": {
                "rateLimitData": {
                    "limitPerHour": limit,
                    "pointsSpentThisHour": spent,
                    "pointsResetIn": reset_in,
                }
            }
        },
    )


HELLO = httpx.Response(200, json={"data": {"hello": "world"}})


def scripted_client(
    responses: Sequence[httpx.Response | httpx.TimeoutException],
    slept: list[float],
    *,
    clock: FakeClock | None = None,
    said: list[str] | None = None,
    timeout_retries: int = TIMEOUT_RETRIES,
    timeout_pause: float = TIMEOUT_PAUSE_SECONDS,
) -> tuple[WclClient, FakeClock]:
    """A client answering each GraphQL request with the next scripted response, or
    timing out on it when a timeout is scripted in its place."""
    queue = list(responses)
    ticking = clock if clock is not None else FakeClock()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 86400})
        scripted = queue.pop(0)
        if isinstance(scripted, httpx.TimeoutException):
            raise scripted
        return scripted

    def sleep(seconds: float) -> None:
        slept.append(seconds)
        ticking.now += seconds

    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = WclClient(
        TokenProvider("id", "secret", http),
        http,
        sleep=sleep,
        clock=ticking,
        on_wait=said.append if said is not None else None,
        timeout_retries=timeout_retries,
        timeout_pause=timeout_pause,
    )
    return client, ticking


def test_a_retry_after_header_is_waited_out_and_the_query_retried() -> None:
    slept: list[float] = []
    said: list[str] = []
    client, _ = scripted_client(
        [httpx.Response(429, headers={"Retry-After": "7"}), HELLO], slept, said=said
    )

    assert client.execute("query Hello { hello }") == {"hello": "world"}
    assert slept == [7.0]
    assert len(said) == 1
    assert "waiting 7 s" in said[0]
    assert "Hello" in said[0]


def test_a_spent_budget_waits_until_the_reset_the_last_reading_named() -> None:
    """The reading said 600 s to the reset; 100 s have passed since it was taken."""
    slept: list[float] = []
    clock = FakeClock()
    client, _ = scripted_client(
        [quota(3600.0, 600), httpx.Response(429), HELLO], slept, clock=clock
    )
    client.rate_limit()
    clock.now += 100.0

    assert client.execute("query { hello }") == {"hello": "world"}
    assert slept == [600.0 - 100.0 + RESET_MARGIN_SECONDS]


def test_a_refusal_with_budget_left_backs_off_briefly_before_waiting_for_the_reset() -> None:
    """Points remained, so the refusal is not the hourly budget as far as the
    reading knows: a short back-off first, and the reset only if that fails."""
    slept: list[float] = []
    client, _ = scripted_client(
        [quota(100.0, 600), httpx.Response(429), httpx.Response(429), HELLO], slept
    )
    client.rate_limit()

    assert client.execute("query { hello }") == {"hello": "world"}
    assert slept == [BURST_BACKOFF_SECONDS, 600.0 - BURST_BACKOFF_SECONDS + RESET_MARGIN_SECONDS]


def test_a_reading_older_than_its_own_reset_counts_to_the_next_cycle() -> None:
    """The budget resets on a fixed hourly cycle, so a reset already past means
    the next one is a whole cycle after it."""
    slept: list[float] = []
    clock = FakeClock()
    client, _ = scripted_client(
        [quota(3600.0, 600), httpx.Response(429), HELLO], slept, clock=clock
    )
    client.rate_limit()
    clock.now += 700.0

    client.execute("query { hello }")
    assert slept == [(600.0 - 700.0) % CYCLE_SECONDS + RESET_MARGIN_SECONDS]


def test_with_no_reading_and_no_header_the_second_wait_is_one_whole_cycle() -> None:
    slept: list[float] = []
    client, _ = scripted_client([httpx.Response(429), httpx.Response(429), HELLO], slept)

    client.execute("query { hello }")
    assert slept == [BURST_BACKOFF_SECONDS, CYCLE_SECONDS + RESET_MARGIN_SECONDS]


def test_no_wait_is_longer_than_one_cycle_whatever_the_header_says() -> None:
    slept: list[float] = []
    client, _ = scripted_client(
        [httpx.Response(429, headers={"Retry-After": "999999"}), HELLO], slept
    )

    client.execute("query { hello }")
    assert slept == [CYCLE_SECONDS + RESET_MARGIN_SECONDS]


def test_a_retry_after_date_already_past_waits_the_shortest_wait() -> None:
    slept: list[float] = []
    client, _ = scripted_client(
        [httpx.Response(429, headers={"Retry-After": "Wed, 21 Oct 2015 07:28:00 GMT"}), HELLO],
        slept,
    )

    client.execute("query { hello }")
    assert slept == [MIN_WAIT_SECONDS]


def test_an_unreadable_retry_after_falls_back_to_the_reading() -> None:
    slept: list[float] = []
    client, _ = scripted_client(
        [quota(3600.0, 600), httpx.Response(429, headers={"Retry-After": "soon"}), HELLO], slept
    )
    client.rate_limit()

    client.execute("query { hello }")
    assert slept == [600.0 + RESET_MARGIN_SECONDS]


def timeout() -> httpx.ReadTimeout:
    return httpx.ReadTimeout("The read operation timed out")


@pytest.mark.parametrize(
    "kind", [httpx.ConnectTimeout, httpx.ReadTimeout, httpx.WriteTimeout, httpx.PoolTimeout]
)
def test_a_request_that_timed_out_is_asked_again_after_a_pause(
    kind: type[httpx.TimeoutException],
) -> None:
    slept: list[float] = []
    client, _ = scripted_client([kind("timed out"), HELLO], slept)

    assert client.execute("query Hello { hello }") == {"hello": "world"}
    assert slept == [TIMEOUT_PAUSE_SECONDS]


def test_each_pause_after_a_timeout_is_twice_the_one_before() -> None:
    slept: list[float] = []
    client, _ = scripted_client(
        [timeout(), timeout(), timeout(), HELLO], slept, timeout_retries=3, timeout_pause=5.0
    )

    assert client.execute("query Hello { hello }") == {"hello": "world"}
    assert slept == [5.0, 10.0, 20.0]


def test_a_request_that_keeps_timing_out_raises_the_last_timeout_itself() -> None:
    """Callers catch `httpx.HTTPError`, so the error stays httpx's own rather than one of ours."""
    slept: list[float] = []
    last = timeout()
    client, _ = scripted_client([timeout(), timeout(), last, HELLO], slept)

    with pytest.raises(httpx.HTTPError) as raised:
        client.execute("query Hello { hello }")

    assert raised.value is last
    assert slept == [TIMEOUT_PAUSE_SECONDS, 2 * TIMEOUT_PAUSE_SECONDS]


def test_no_retry_allowed_raises_the_first_timeout_at_once_and_says_nothing() -> None:
    slept: list[float] = []
    said: list[str] = []
    client, _ = scripted_client([timeout(), HELLO], slept, said=said, timeout_retries=0)

    with pytest.raises(httpx.ReadTimeout):
        client.execute("query Hello { hello }")

    assert slept == []
    assert said == []


def server_error(status: int = 520) -> httpx.Response:
    return httpx.Response(status, text="error page")


@pytest.mark.parametrize("status", [502, 503, 504, 520, 521, 522, 523, 524])
def test_a_request_the_server_could_not_be_reached_for_is_asked_again_after_a_pause(
    status: int,
) -> None:
    slept: list[float] = []
    client, _ = scripted_client([server_error(status), HELLO], slept)

    assert client.execute("query Hello { hello }") == {"hello": "world"}
    assert slept == [TIMEOUT_PAUSE_SECONDS]


@pytest.mark.parametrize("status", [400, 401, 403, 404, 500, 501, 525, 526, 530])
def test_any_other_error_status_is_raised_at_once(status: int) -> None:
    slept: list[float] = []
    said: list[str] = []
    client, _ = scripted_client([server_error(status), HELLO], slept, said=said)

    with pytest.raises(httpx.HTTPStatusError) as raised:
        client.execute("query Hello { hello }")

    assert raised.value.response.status_code == status
    assert slept == []
    assert said == []


def test_a_server_error_that_lasts_is_raised_as_httpx_s_own_after_the_last_retry() -> None:
    """Callers catch `httpx.HTTPError`, and the last answer is the one they are shown."""
    slept: list[float] = []
    client, _ = scripted_client(
        [server_error(520), server_error(522), server_error(503), HELLO], slept
    )

    with pytest.raises(httpx.HTTPError) as raised:
        client.execute("query Hello { hello }")

    assert isinstance(raised.value, httpx.HTTPStatusError)
    assert raised.value.response.status_code == 503
    assert slept == [TIMEOUT_PAUSE_SECONDS, 2 * TIMEOUT_PAUSE_SECONDS]


def test_no_retry_allowed_raises_the_first_server_error_at_once_and_says_nothing() -> None:
    slept: list[float] = []
    said: list[str] = []
    client, _ = scripted_client([server_error(), HELLO], slept, said=said, timeout_retries=0)

    with pytest.raises(httpx.HTTPStatusError):
        client.execute("query Hello { hello }")

    assert slept == []
    assert said == []


def test_a_timeout_and_a_server_error_share_the_same_retries() -> None:
    """Two signs of one trouble: a request may be asked three times in all, not five."""
    slept: list[float] = []
    client, _ = scripted_client([timeout(), server_error(), server_error(), HELLO], slept)

    with pytest.raises(httpx.HTTPStatusError):
        client.execute("query Hello { hello }")

    assert slept == [TIMEOUT_PAUSE_SECONDS, 2 * TIMEOUT_PAUSE_SECONDS]


def test_the_reader_is_told_which_query_met_a_server_error_and_which_one() -> None:
    slept: list[float] = []
    said: list[str] = []
    client, _ = scripted_client([server_error(520), server_error(503), HELLO], slept, said=said)

    client.execute("query Hello { hello }")

    assert said == [
        "Warcraft Logs answered with a 520 error on Hello; waiting 30 s before asking again "
        "(retry 1 of 2).",
        "Warcraft Logs answered with a 503 error on Hello; waiting 1 min 0 s before asking again "
        "(retry 2 of 2).",
    ]


def test_the_reader_is_told_which_query_timed_out_and_how_long_the_pause_is() -> None:
    slept: list[float] = []
    said: list[str] = []
    client, _ = scripted_client([timeout(), timeout(), HELLO], slept, said=said)

    client.execute("query Hello { hello }")

    assert said == [
        "Warcraft Logs timed out on Hello; waiting 30 s before asking again (retry 1 of 2).",
        "Warcraft Logs timed out on Hello; waiting 1 min 0 s before asking again (retry 2 of 2).",
    ]


@pytest.mark.parametrize("lost", [timeout, server_error])
def test_a_lost_try_and_a_429_are_counted_apart(
    lost: Callable[[], httpx.Response | httpx.TimeoutException],
) -> None:
    """Neither uses up the other's tries: every retry and every wait allowed is taken here,
    one kind between the other, and the query still arrives."""
    slept: list[float] = []
    refused = httpx.Response(429, headers={"Retry-After": "7"})
    client, _ = scripted_client([lost(), refused, lost(), refused, HELLO], slept)

    assert client.execute("query Hello { hello }") == {"hello": "world"}
    assert slept == [TIMEOUT_PAUSE_SECONDS, 7.0, 2 * TIMEOUT_PAUSE_SECONDS, 7.0]


@pytest.mark.parametrize("lost", [timeout, server_error])
def test_a_429_that_outlasts_its_waits_still_raises_after_a_lost_try(
    lost: Callable[[], httpx.Response | httpx.TimeoutException],
) -> None:
    slept: list[float] = []
    refused = httpx.Response(429, headers={"Retry-After": "7"})
    client, _ = scripted_client([lost(), refused, refused, refused, HELLO], slept)

    with pytest.raises(RateLimitExceeded):
        client.execute("query Hello { hello }")

    assert slept == [TIMEOUT_PAUSE_SECONDS, 7.0, 7.0]


def test_a_token_request_that_times_out_is_not_asked_again() -> None:
    """The message would name a query that was never sent."""
    slept: list[float] = []
    said: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/oauth/token"
        raise timeout()

    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = WclClient(
        TokenProvider("id", "secret", http), http, sleep=slept.append, on_wait=said.append
    )

    with pytest.raises(httpx.ReadTimeout):
        client.execute("query Hello { hello }")

    assert slept == []
    assert said == []


@pytest.mark.parametrize("lost", [timeout, server_error])
def test_what_a_lost_try_cost_would_be_charged_to_the_query_before_it(
    lost: Callable[[], httpx.Response | httpx.TimeoutException],
) -> None:
    """A try that timed out or met a server error carried no reading, so nothing lies between
    its cost and the earlier query's. Here First cost 2 points, the lost try of Second 3,
    billed by the time its retry is read, and Second 2: First reads 5, Second's own 2 is
    right, and so is the total. Whether Warcraft Logs charges such a try is not known; if it
    does not, First reads its own 2.
    """
    client, _ = scripted_client([quota(10.0, 600), lost(), quota(15.0, 500), quota(17.0, 400)], [])
    client.execute("query First { hello }")
    client.execute("query Second { hello }")
    client.rate_limit()

    assert client.costs.costs() == [
        QueryCost(operation="First", points=5.0),
        QueryCost(operation="Second", points=2.0),
    ]
    assert OperationCost(operation="Second", calls=1, points=2.0) in client.costs.by_operation()


def test_a_rate_limit_response_missing_ratelimitdata_names_the_missing_field() -> None:
    client = build_client(httpx.Response(200, json={"data": {}}))
    with pytest.raises(WclError, match="rateLimitData"):
        client.rate_limit()


def test_the_rate_limit_is_read_from_the_api_not_assumed() -> None:
    client = build_client(
        httpx.Response(
            200,
            json={
                "data": {
                    "rateLimitData": {
                        "limitPerHour": 3600,
                        "pointsSpentThisHour": 12.5,
                        "pointsResetIn": 900,
                    }
                }
            },
        )
    )
    limit = client.rate_limit()
    assert (limit.limit_per_hour, limit.points_spent_this_hour, limit.points_reset_in) == (
        3600,
        12.5,
        900,
    )


def _capturing_client(payload: dict[str, object]) -> tuple[WclClient, dict[str, str]]:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        seen["body"] = request.content.decode("utf-8")
        return httpx.Response(200, json=payload)

    http = httpx.Client(transport=httpx.MockTransport(handler))
    return WclClient(TokenProvider("id", "secret", http), http), seen


QUOTA = {"limitPerHour": 3600, "pointsSpentThisHour": 8.01, "pointsResetIn": 900}


def test_a_query_goes_out_carrying_the_quota_block() -> None:
    client, seen = _capturing_client({"data": {"rateLimitData": QUOTA, "hello": "world"}})

    client.execute("query Hello { hello }")

    assert "rateLimitData" in seen["body"]


def test_the_quota_block_never_reaches_the_caller_and_so_never_reaches_the_cache() -> None:
    """`_fetch` hands this payload straight to DiskCache, which keeps it for a day
    or forever. A block left in would freeze an hour-old counter into the entry."""
    client, _ = _capturing_client({"data": {"rateLimitData": QUOTA, "hello": "world"}})

    assert client.execute("query Hello { hello }") == {"hello": "world"}


def test_the_reading_is_recorded_against_the_operation_that_carried_it() -> None:
    client, _ = _capturing_client({"data": {"rateLimitData": QUOTA, "hello": "world"}})

    client.execute("query Hello { hello }")

    assert client.costs.pending() == "Hello"


def test_a_response_without_a_quota_block_records_nothing_and_is_returned_intact() -> None:
    """Instrumentation must never be the reason a query stops working."""
    client, _ = _capturing_client({"data": {"hello": "world"}})

    assert client.execute("query Hello { hello }") == {"hello": "world"}
    assert client.costs.pending() is None


def test_reading_the_quota_directly_still_returns_it_and_also_records_it() -> None:
    client, _ = _capturing_client({"data": {"rateLimitData": QUOTA}})

    reading = client.rate_limit()

    assert reading.points_spent_this_hour == 8.01
    assert client.costs.pending() == "RateLimit"


def test_a_quota_block_we_did_not_add_is_kept_out_of_the_payload_all_the_same() -> None:
    """The response decides what is stripped, never the request.

    A query selecting the quota itself is left unspliced. If the strip were keyed
    on whether we spliced, such a query would keep its counter, and routing it
    through the cache would freeze that counter into an entry living for a day or
    forever — the one outcome this whole mechanism exists to avoid.
    """
    client, _ = _capturing_client({"data": {"rateLimitData": QUOTA, "hello": "world"}})

    payload = client.execute("query Hello { rateLimitData { limitPerHour } hello }")

    assert payload == {"hello": "world"}
    assert client.costs.pending() == "Hello"

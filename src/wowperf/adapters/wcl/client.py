# ABOUTME: POSTs GraphQL to the Warcraft Logs client API and surfaces its errors as exceptions.
# ABOUTME: Point cost per query is undocumented, so quota is read from the API, never assumed.

import time
from collections.abc import Callable
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any, cast

import httpx

from wowperf.adapters.wcl.auth import TokenProvider
from wowperf.adapters.wcl.cost import CostLedger
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.queries import RATE_LIMIT_QUERY, operation_name, with_rate_limit
from wowperf.domain.base import Frozen

CLIENT_ENDPOINT = "https://www.warcraftlogs.com/api/v2/client"


def _operation_name(query: str) -> str:
    """Best-effort GraphQL operation name, for error messages and for cost rows."""
    return operation_name(query) or "an unnamed query"


def _asked(query: str, variables: dict[str, Any] | None) -> str:
    """Which request an error is about: its operation, and its report where it names one."""
    on_report = f" on report {variables['code']}" if variables and "code" in variables else ""
    return f"for {_operation_name(query)}{on_report}"


def _unusable(what: str, query: str, variables: dict[str, Any] | None) -> WclError:
    """The error for a 200 response that answers nothing, `what` saying how it is wrong."""
    return WclError(
        f"Warcraft Logs returned a 200 response that is {what} {_asked(query, variables)}"
    )


class RateLimitExceeded(WclError):
    """The hourly point budget is spent. Points reset on a fixed one-hour cycle."""


class RateLimit(Frozen):
    limit_per_hour: int
    points_spent_this_hour: float
    points_reset_in: int


CYCLE_SECONDS = 3600.0
"""The budget resets on a fixed one-hour cycle, so no reset is further off than this."""

RESET_MARGIN_SECONDS = 5.0
"""Added to a wait for the reset, so the retry lands after it rather than on it."""

BURST_BACKOFF_SECONDS = 30.0
"""The first wait when the last reading says points remained.

A 429 with budget left is not the hourly budget as far as the reading knows.
Warcraft Logs documents no shorter limit, but a forum report describes 429s
under the hourly cap, so a short back-off comes before a wait for the reset.
"""

MIN_WAIT_SECONDS = 1.0
MAX_WAITS = 2
"""Waits per request before a 429 is raised: a back-off, then the reset at most."""

TIMEOUT_RETRIES = 2
"""How many times a request that timed out, or met a passing server error, is asked again,
unless the client is told otherwise.

Whether Warcraft Logs charges such a request is not known, so each retry may pay for
the request once more, and the number stays small.
"""

TIMEOUT_PAUSE_SECONDS = 30.0
"""The pause before the first of those retries; each one after it doubles."""

PASSING_SERVER_ERRORS = frozenset({502, 503, 504, 520, 521, 522, 523, 524})
"""The statuses that say the server could not be reached or did not answer properly.

502, 503 and 504 are HTTP's own: a bad gateway, a service unavailable, a gateway that
timed out. 520 to 524 are Cloudflare's, which stands in front of Warcraft Logs, for an
origin whose answer it could not read, that refused it, or that it could not reach or
wait for. None of them is an answer to the query, so the same query may well be answered
a moment later: a 520 seen on 2026-12-24 was.

The other 5xx are left out. A 500 is the server's own answer to this query, which asking
again may only repeat, and 525, 526 and 530 are a certificate or a host name to be put
right, which a pause of a minute does not do.
"""


def _retry_after(response: httpx.Response) -> float | None:
    """The response's own `Retry-After`, in seconds from now, or None if absent or unreadable.

    Whether Warcraft Logs sends one is unconfirmed -- its documentation could
    not be read, and `.claude/skills/wcl-api/SKILL.md` records that -- but
    RFC 9110 defines it for a 429 and an open-source client of this API reads
    it, so it is honoured when present and never relied on.
    """
    value = response.headers.get("Retry-After")
    if value is None:
        return None
    value = value.strip()
    if value.isdigit():
        return float(value)
    try:
        when = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    return (when - datetime.now(UTC)).total_seconds()


def _spoken(seconds: float) -> str:
    whole = round(seconds)
    minutes, rest = divmod(whole, 60)
    return f"{minutes} min {rest} s" if minutes else f"{rest} s"


class WclClient:
    def __init__(
        self,
        tokens: TokenProvider,
        http: httpx.Client,
        endpoint: str = CLIENT_ENDPOINT,
        *,
        sleep: Callable[[float], None] | None = None,
        clock: Callable[[], float] | None = None,
        on_wait: Callable[[str], None] | None = None,
        timeout_retries: int = TIMEOUT_RETRIES,
        timeout_pause: float = TIMEOUT_PAUSE_SECONDS,
    ) -> None:
        """`sleep`, `clock` and `on_wait` default to really waiting, a monotonic
        clock, and saying nothing: the adapter never prints, so the command that
        builds it passes `on_wait` to tell its reader why it paused.

        `timeout_retries` is how many times a request that timed out, or met a passing
        server error, is asked again, none at 0, and `timeout_pause` the seconds before
        the first of them."""
        self._tokens = tokens
        self._http = http
        self._endpoint = endpoint
        self._costs = CostLedger()
        self._reading: dict[str, Any] | None = None
        self._unread = 0
        self._sleep = sleep if sleep is not None else time.sleep
        self._clock = clock if clock is not None else time.monotonic
        self._on_wait = on_wait
        self._timeout_retries = timeout_retries
        self._timeout_pause = timeout_pause
        # The last usable quota reading and when it was taken, for a 429 to
        # count the reset from. Kept apart from `_reading`, which every
        # response overwrites, because a response carrying no reading says
        # nothing about when the budget resets.
        self._last_quota: tuple[float, float, float, float] | None = None

    @property
    def costs(self) -> CostLedger:
        """What every query this client sent has cost."""
        return self._costs

    @property
    def unread(self) -> int:
        """How many requests were sent since the last quota reading: those whose answer carried
        none, or that had no answer. What they cost, if anything, is not in `costs` yet."""
        return self._unread

    @property
    def last_quota(self) -> RateLimit | None:
        """The latest quota reading a response carried, its reset counted down to now.

        Free, where `rate_limit` spends a query. None before any response carried
        a complete reading, and None again once that reading's reset has passed:
        what it said was spent belongs to an hour that is over.
        """
        if self._last_quota is None:
            return None
        spent, limit, reset_in, taken_at = self._last_quota
        remaining = reset_in - (self._clock() - taken_at)
        if remaining <= 0:
            return None
        return RateLimit(
            limit_per_hour=int(limit),
            points_spent_this_hour=spent,
            points_reset_in=round(remaining),
        )

    def _wait_for(self, response: httpx.Response, waited: int) -> tuple[float, str]:
        """How long to wait before retrying a 429, and why, in words.

        A `Retry-After` wins when the response carries a readable one. Without
        it, the last quota reading decides: a spent budget waits for the reset
        it named, less the time since, on the fixed hourly cycle; budget left
        backs off briefly first, and waits for the reset only if refused again.
        With no reading at all, a whole cycle is the one wait sure to cross a
        reset. No wait is longer than a cycle.
        """
        header = _retry_after(response)
        if header is not None:
            seconds, why = header, "the response asked for that wait"
        else:
            spent = self._last_quota is not None and self._last_quota[0] >= self._last_quota[1]
            if waited == 0 and not spent:
                seconds, why = BURST_BACKOFF_SECONDS, "points remained, so a short back-off first"
            elif self._last_quota is None:
                seconds = CYCLE_SECONDS + RESET_MARGIN_SECONDS
                why = "no quota reading names the reset, so one whole cycle"
            else:
                _, _, reset_in, taken_at = self._last_quota
                age = self._clock() - taken_at
                seconds = (reset_in - age) % CYCLE_SECONDS + RESET_MARGIN_SECONDS
                why = "the hourly point budget is spent until the next reset"
        return min(max(seconds, MIN_WAIT_SECONDS), CYCLE_SECONDS + RESET_MARGIN_SECONDS), why

    def _pause(self, seconds: float, line: str) -> None:
        """Tell the reader why the command is about to pause, then pause."""
        if self._on_wait is not None:
            self._on_wait(line)
        self._sleep(seconds)

    def _pause_before_retry(self, query: str, what: str, retried: int) -> None:
        """Pause before asking `query` again after `what`, `retried` retries already spent."""
        seconds = self._timeout_pause * 2**retried
        self._pause(
            seconds,
            f"Warcraft Logs {what} on {_operation_name(query)}; waiting "
            f"{_spoken(seconds)} before asking again "
            f"(retry {retried + 1} of {self._timeout_retries}).",
        )

    def execute(self, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send one query and return its data, waiting out a 429 and asking again on a
        timeout or a passing server error.

        A timeout and a server error share their retries, and a 429 is counted apart.
        After the last retry the timeout or the status itself is raised, so a caller
        catching `httpx.HTTPError` still sees it.
        """
        instrumented = with_rate_limit(query)
        waited = 0
        retried = 0
        while True:
            # Outside the `try`: a token request that times out is not this query,
            # and the message below would name one that was never sent.
            token = self._tokens.token()
            self._unread += 1
            try:
                response = self._http.post(
                    self._endpoint,
                    json={"query": instrumented, "variables": variables or {}},
                    headers={"Authorization": f"Bearer {token}"},
                )
            except httpx.TimeoutException:
                if retried >= self._timeout_retries:
                    raise
                self._pause_before_retry(query, "timed out", retried)
                retried += 1
                continue
            status = response.status_code
            if status in PASSING_SERVER_ERRORS and retried < self._timeout_retries:
                self._pause_before_retry(query, f"answered with a {status} error", retried)
                retried += 1
                continue
            if status != httpx.codes.TOO_MANY_REQUESTS:
                break
            if waited >= MAX_WAITS:
                raise RateLimitExceeded(
                    "Warcraft Logs hourly point budget is spent, and waiting for the reset "
                    "did not lift the refusal. Run again later: everything fetched so far is "
                    "cached."
                )
            seconds, why = self._wait_for(response, waited)
            self._pause(
                seconds,
                f"Warcraft Logs refused {_operation_name(query)} with 429 Too Many "
                f"Requests ({why}); waiting {_spoken(seconds)} before retrying.",
            )
            waited += 1
        response.raise_for_status()

        try:
            payload = response.json()
        except ValueError as error:
            raise _unusable("not JSON", query, variables) from error
        if not isinstance(payload, dict):
            raise _unusable("not a JSON object", query, variables)
        if "errors" in payload:
            errors = payload["errors"]
            if not isinstance(errors, list) or not all(isinstance(e, dict) for e in errors):
                raise _unusable("carrying 'errors' of another shape", query, variables)
            messages = "; ".join(str(e.get("message", "unknown error")) for e in errors)
            raise WclError(messages)
        if "data" not in payload:
            raise WclError(
                "Warcraft Logs returned a 200 response carrying neither 'data' nor 'errors'"
            )
        data = payload["data"]
        if data is None:
            # A real response shape, not only a null nested report: casting this to
            # a dict would hand every caller a `None` the return annotation says
            # cannot happen. Raising here, once, fixes every caller at once instead
            # of requiring each one to guard against a type its annotation denies.
            raise WclError(
                "Warcraft Logs returned a 200 response with a null 'data' block "
                f"{_asked(query, variables)}"
            )

        if not isinstance(data, dict):
            raise _unusable("carrying 'data' that is not an object", query, variables)

        payload_data = cast(dict[str, Any], data)
        # Always taken out, whoever asked for it. `_fetch` hands this payload
        # straight to the cache, where an entry lives for a day or forever, and a
        # counter stored there would be served back as though it were current.
        # Keying the removal on whether we spliced would leave a query that
        # selects the quota itself carrying one.
        block = payload_data.pop("rateLimitData", None)
        self._reading = block if isinstance(block, dict) else None
        self._record_quota(query, block)
        self._remember_quota(block)
        return payload_data

    def _remember_quota(self, block: Any) -> None:
        """Keep a complete reading, with when it arrived, for a later 429 to count from."""
        if not isinstance(block, dict):
            return
        fields = ("pointsSpentThisHour", "limitPerHour", "pointsResetIn")
        if all(isinstance(block.get(field), int | float) for field in fields):
            self._last_quota = (
                float(block["pointsSpentThisHour"]),
                float(block["limitPerHour"]),
                float(block["pointsResetIn"]),
                self._clock(),
            )

    def _record_quota(self, query: str, block: Any) -> None:
        """Note what this query's own quota reading said, if it carried a usable one.

        A missing or malformed block is passed over in silence rather than
        raised: instrumentation must never be the reason a query stops working.
        `rate_limit`, whose whole purpose is the reading, still fails loudly.
        """
        if isinstance(block, dict) and isinstance(block.get("pointsSpentThisHour"), int | float):
            self._costs.record(_operation_name(query), float(block["pointsSpentThisHour"]))
            self._unread = 0

    def rate_limit(self) -> RateLimit:
        # `execute` strips the block out of every payload, so the reading it set
        # aside for this call is where the answer is.
        self.execute(RATE_LIMIT_QUERY)
        data = self._reading
        if data is None:
            raise WclError("The rate limit response is missing rateLimitData")

        missing = [
            field
            for field in ("limitPerHour", "pointsSpentThisHour", "pointsResetIn")
            if field not in data
        ]
        if missing:
            raise WclError(f"The rate limit response is missing {', '.join(missing)}")

        return RateLimit(
            limit_per_hour=data["limitPerHour"],
            points_spent_this_hour=data["pointsSpentThisHour"],
            points_reset_in=data["pointsResetIn"],
        )

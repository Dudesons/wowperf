# ABOUTME: What a run may spend of the hourly points: a share left for others, and a ceiling.
# ABOUTME: Refuses a request once what is left might not pay for it, the closing read included.

import math
from collections.abc import Callable
from typing import Any, Protocol

from wowperf.adapters.wcl.answers import require_lists
from wowperf.adapters.wcl.client import (
    CYCLE_SECONDS,
    RESET_MARGIN_SECONDS,
    RateLimit,
    RateLimitExceeded,
)
from wowperf.adapters.wcl.cost import CostLedger
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.loadouts import listed_players
from wowperf.adapters.wcl.pagination import Execute
from wowperf.adapters.wcl.queries import PLAYER_DETAILS_QUERY
from wowperf.adapters.wcl.repository import require_report
from wowperf.storage.files import Recording

DEFAULT_RESERVE = 0.2
"""Share of the hourly budget a long fetch leaves unspent: 720 of 3600
(design `2026-12-19-raid-lab-design.md` section 7.3).

It keeps a command run by hand possible while a night or a character's keys are being fetched."""

DEAREST_REQUEST = 3.5
"""What one request may cost at most: the dearest page of events on record cost 3.3 (design
`2026-12-29-lab-strat-queries-design.md` section 4)."""

IN_HAND = 8.0
"""Points a run under a ceiling keeps in hand. A request is priced by the next one's answer, so
two may be unpaid for when a third is judged, and the closing quota read costs 1 more."""


class CeilingReached(Exception):
    """A request not sent, since what is left of a run's ceiling might not pay for it. It is no
    `WclError`: nothing refused the fight it was for."""


class Client(Protocol):
    """What fetching a fight asks of a client: its answers, and its latest quota reading."""

    def execute(
        self, query: str, variables: dict[str, Any] | None = None
    ) -> dict[str, Any]: ...

    @property
    def last_quota(self) -> RateLimit | None: ...


class Metered(Client, Protocol):
    """A client that also says what each of its queries cost, and how many are not told yet."""

    @property
    def costs(self) -> CostLedger: ...

    @property
    def unread(self) -> int: ...


def spent(client: Metered) -> float:
    """What a run has spent, over every hour it ran through. The last query before each reset
    has no price of its own, so it counts for the dearest there is, and so does each request
    whose answer carried no reading, until one comes: whether a failed one is charged is not
    known. The counter is the API client's, not the run's: what anything else spends on it
    meanwhile is in here too."""
    ledger = client.costs
    unpriced = ledger.resets() + client.unread
    return sum(cost.points for cost in ledger.costs()) + unpriced * DEAREST_REQUEST


class Capped:
    """A client that sends no request once less than `IN_HAND` points are left of `most`.

    A request is judged once, and the client may send it again after a timeout or a server error:
    the ceiling can be passed by what those retries cost, if they are charged at all."""

    def __init__(self, client: Metered, most: float) -> None:
        self._client = client
        self.most = most

    @property
    def left(self) -> float:
        return self.most - spent(self._client)

    @property
    def last_quota(self) -> RateLimit | None:
        return self._client.last_quota

    def execute(self, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        if self.left < IN_HAND:
            raise CeilingReached(
                f"--max-points {self.most:g} is reached: {spent(self._client):.2f} points "
                f"are spent, and {IN_HAND:g} are kept in hand for what is not yet counted"
            )
        return self._client.execute(query, variables)


def points_left(client: Client) -> float:
    """What a client may still spend: no end of points where nothing caps it."""
    return client.left if isinstance(client, Capped) else math.inf


def fetching(client: Client) -> Execute:
    """The network as a payload source, refusing a null report or a malformed answer before it
    is stored: every later run reads the raw store first, so one kept would be read for ever."""

    def fetch(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        payload = client.execute(query, variables)
        require_report(payload, variables)
        require_lists(query, variables, payload)
        if query == PLAYER_DETAILS_QUERY and not listed_players(payload):
            raise WclError(
                f"Warcraft Logs answered PlayerDetails for fight {variables['fightId']} without "
                "any player; the answer was not stored, so the next run asks for it again"
            )
        return payload

    return fetch


def seconds_to_reset(reading: RateLimit | None) -> float:
    """How long to wait for the reset a reading names, past it by the client's margin.

    With no reading to count from, a whole cycle: the one wait sure to cross a
    reset, as `WclClient` itself reasons. Takes the reading rather than the
    client, so a caller that has just judged one reading waits on that same one.
    """
    remaining = float(reading.points_reset_in) if reading is not None else CYCLE_SECONDS
    return remaining + RESET_MARGIN_SECONDS


def wait_for_reserve(
    client: Client,
    reserve: float,
    sleep: Callable[[float], None],
    say: Callable[[str], None],
) -> None:
    """Wait for the reset when the hour's spend has reached the reserve, and say so."""
    reading = client.last_quota
    if reading is None:
        return
    if reading.points_spent_this_hour < reading.limit_per_hour * (1 - reserve):
        return
    seconds = seconds_to_reset(reading)
    say(
        f"{reading.points_spent_this_hour:.0f} of {reading.limit_per_hour} points spent this "
        f"hour, the {reserve:.0%} reserve reached; waiting {seconds:.0f} s for the reset."
    )
    sleep(seconds)


def record_fight(
    client: Client,
    source: Recording,
    fight_id: int,
    ask: Callable[[], object],
    sleep: Callable[[float], None],
    say: Callable[[str], None],
) -> int:
    """Ask for what a fight needs through its recording, commit what arrived, and say how many
    answers that was. Refused for quota, it waits for the reset and asks once more."""
    finished = False
    try:
        try:
            ask()
        except RateLimitExceeded:
            seconds = seconds_to_reset(client.last_quota)
            say(
                f"Fight {fight_id} was refused for quota; waiting {seconds:.0f} s for the "
                "reset, then fetching what is still missing."
            )
            sleep(seconds)
            ask()
        finished = True
    finally:
        # Committed even when the fight failed: what arrived was paid for. Only an answer that
        # would replace one kept under an older query text is not, until the fight is whole. The
        # loader says what such a fight lacks, and the next run completes it.
        count = source.commit(finished=finished)
    say(f"Fight {fight_id}: {count} responses fetched.")
    return count

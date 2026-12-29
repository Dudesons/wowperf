# ABOUTME: Holds a run to a number of points, whatever hour it spends them in, and estimates a kill.
# ABOUTME: Refuses a request once what is left might not pay for it, the closing read included.

import math
from typing import Any, Protocol

from wowperf.adapters.wcl.client import RateLimit
from wowperf.adapters.wcl.cost import CostLedger

DEAREST_REQUEST = 3.5
"""What one request may cost at most: the dearest page of events on record cost 3.3 (design
`2026-12-29-lab-strat-queries-design.md` section 4)."""

IN_HAND = 8.0
"""Points a run under a ceiling keeps in hand. A request is priced by the next one's answer, so
two may be unpaid for when a third is judged, and the closing quota read costs 1 more."""

POINTS_A_MINUTE = 6.0
"""What another guild's kill costs to fetch whole, by the minute it lasts: just above 5.9, 58
points for 9:51 at Ula'tek, and 5.4, 28 for 5:12 on average over ten kills of Kith'ix, both
measured in December 2026, before its players' details were asked for."""

POINTS_FOR_DETAILS = 2.0
"""What the players' details of one pull cost, whatever its length: `PlayerDetails`, 2.00 a
call (wcl-api skill, `references/cost.md`)."""


OUR_PULL_POINTS = 70.0
"""What a pull of ours should cost to fetch whole, whatever its length: no run measured it, and
it is a sum of measures rounded up. 60.93 points a pull over a Mythic night of 30 wipes on
2026-12-23, an aura table a player and a healing window a death included; 4.9 a pull for the
buffs and the debuffs on enemies, added since and measured on 2026-12-26; about 1 for the
casters' places, added since too (wcl-api skill, `references/cost.md` and `references/auras.md`).
A pull with many deaths costs more and a short one with none less, and a kill's buffs ran to
three times a wipe's."""


class CeilingReached(Exception):
    """A request not sent, since what is left of a run's ceiling might not pay for it. It is no
    `WclError`: nothing refused the kill it was for."""


class Client(Protocol):
    """What fetching a pull asks of a client: its answers, and its latest quota reading."""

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


def estimate(duration_ms: float) -> float:
    """The points another guild's kill of this length should cost to fetch whole."""
    return duration_ms / 60_000 * POINTS_A_MINUTE + POINTS_FOR_DETAILS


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

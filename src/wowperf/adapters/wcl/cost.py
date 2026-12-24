# ABOUTME: What each Warcraft Logs query cost, derived from the quota reading every query carries.
# ABOUTME: A reading reports the spend before its own query is billed, so costs shift by one.

from wowperf.domain.base import Frozen

# A reset drops the counter by hundreds of points. Anything smaller than this is
# float noise on a query that was genuinely free, not the start of a new hour.
_ROLLOVER = 1e-9


def _resets_between(spent: float, following: float) -> bool:
    """Whether the hourly counter reset between two readings: it fell, beyond float noise."""
    return following < spent - _ROLLOVER


class QueryCost(Frozen):
    operation: str
    points: float


class OperationCost(Frozen):
    operation: str
    calls: int
    points: float


class CostLedger:
    """Readings in the order they were taken, and the per-query costs they imply.

    A query's `rateLimitData` reports the points spent *before* that query is
    billed. Measured 2026-09-08: an aliased Fights query reported 8.01, exactly
    the spend the queries before it had left behind, and the gap to the next
    reading was Fights' own 2.01. So a query costs the next reading minus its
    own, and the most recent query stays unpriced until another one runs.

    Sequential requests are what make that hold. Nothing here enforces it, and
    concurrent fetches would interleave the readings and misattribute every cost
    after the first.

    A request that timed out or met a server error carries no reading, and whether it
    is charged is not known. If it is, its points fall on the query answered before it,
    or on its own retry when they are billed only after the retry's reading: no reading
    lies between them to tell them apart. Once a first reading is in, the total counts
    them either way.
    """

    def __init__(self) -> None:
        self._readings: list[tuple[str, float]] = []

    def record(self, operation: str, points_spent_this_hour: float) -> None:
        self._readings.append((operation, points_spent_this_hour))

    def pending(self) -> str | None:
        """The operation whose cost the next reading would reveal, if one comes."""
        return self._readings[-1][0] if self._readings else None

    def costs(self) -> list[QueryCost]:
        priced: list[QueryCost] = []
        pairs = zip(self._readings, self._readings[1:], strict=False)
        for (operation, spent), (_, following) in pairs:
            if _resets_between(spent, following):
                # Points reset on a fixed one-hour cycle. This pair straddles a
                # reset, so its difference is not a cost of anything.
                continue
            points = round(max(following - spent, 0.0), 2)
            priced.append(QueryCost(operation=operation, points=points))
        return priced

    def resets(self) -> int:
        """How many times the hourly counter reset between two readings.

        Each reset leaves one query unpriced, the last before it: its cost fell in
        one hour or the other, and neither reading says which.
        """
        pairs = zip(self._readings, self._readings[1:], strict=False)
        return sum(1 for (_, spent), (_, following) in pairs if _resets_between(spent, following))

    def by_operation(self) -> list[OperationCost]:
        """One row per operation, dearest first, so a reader starts at what to cut.

        `calls` counts every call, priced or not. A run reads the quota twice and
        prices one of them, and a row claiming a single call would be a plainer
        lie than a row whose points fall short of its calls.
        """
        calls: dict[str, int] = {}
        points: dict[str, float] = {}
        for operation, _ in self._readings:
            calls[operation] = calls.get(operation, 0) + 1
            points.setdefault(operation, 0.0)
        for cost in self.costs():
            points[cost.operation] += cost.points

        return sorted(
            (
                OperationCost(operation=name, calls=count, points=round(points[name], 2))
                for name, count in calls.items()
            ),
            key=lambda entry: (-entry.points, entry.operation),
        )

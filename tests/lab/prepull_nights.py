# ABOUTME: Starts of pulls built by hand, for the tests of the view and of the two pages.
# ABOUTME: `rich_prepull` reaches every branch the night page words.

from collections.abc import Iterable, Sequence
from typing import Any

from wowperf.lab.nights import NightFacts, name_nights
from wowperf.lab.prepull import Start, Starter
from wowperf.lab.prepull_rows import NightPrepull

B, L, N = Start.BEFORE, Start.LATE, Start.NEITHER
NIGHTS = name_nights([
    NightFacts(report_code="n1", report_start_ms=1_765_843_200_000),
    NightFacts(report_code="n2", report_start_ms=1_765_929_600_000),
])


def starting(
    name: str, starts: Sequence[Start], role: str | None = "damage", code: str = "n2",
    server: str = "Hyjal",
) -> list[Starter]:
    """A player's starts, one pull after the other."""
    return [
        Starter((code, n, 11), name, server, role, start) for n, start in enumerate(starts, 1)
    ]


def prepull_of(*players: Iterable[Starter], **changes: Any) -> NightPrepull:
    return NightPrepull(
        nights=NIGHTS, starters=tuple(each for player in players for each in player),
        kills=0, short=0, unread=0,
    )._replace(**changes)


def rich_prepull() -> NightPrepull:
    return prepull_of(
        starting("Emberkin", [B, B, L, N]), starting("Stonewake", [N, N, N, N], "tank"),
        starting("Bríala", [N, N, B, N], "healer"),
        starting("Emberkin", [B, N], code="n1"),
        starting("Кириллица", [B], code="k1"), starting("Кириллица", [B], code="k2"),
        starting("Кириллица", [N], "tank", code="k1"),
        kills=2, short=1, unread=2,
    )

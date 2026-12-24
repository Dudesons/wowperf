# ABOUTME: How the lab's pages state a figure: a badge for its confidence, a median and a range.
# ABOUTME: Pure formatting, in French: a decimal comma, and clocks as minutes and seconds.

import re
from collections.abc import Callable, Sequence
from enum import StrEnum
from statistics import median

from wowperf.domain.base import Frozen
from wowperf.domain.comparison.pace import clock_text
from wowperf.domain.report.narrative import lines_with_digits

PHASE_NAME = re.compile(r"\bP[1-9]\b")
"""A phase as the raid calls it: the one digit the owner's prose may write."""


class Badge(StrEnum):
    """How far a figure can be trusted: the core's three confidences and one of the lab's.

    EXPLORATORY marks a figure from SQL written during a session rather than from
    tested code (design section 5.3).
    """

    MEASURED = "measured"
    DERIVED = "derived"
    INFERRED = "inferred"
    EXPLORATORY = "exploratory"


class Spread(Frozen):
    """A median and the observed range over `count` values, never a mean."""

    median: str
    low: str
    high: str
    count: int


def spread(values: Sequence[float], show: Callable[[float], str]) -> Spread | None:
    """The median and the range of `values` as `show` writes them, or None when there are none."""
    if not values:
        return None
    return Spread(
        median=show(median(values)), low=show(min(values)), high=show(max(values)),
        count=len(values),
    )


def clock(ms: float) -> str:
    """Milliseconds as the page's clock, "2:41"."""
    return clock_text(ms / 1000)


def percent_text(value: float) -> str:
    """A percentage to one decimal, with the French decimal comma: "12,3"."""
    return f"{value:.1f}".replace(".", ",")


def tenths_text(value: float) -> str:
    """A rate to one decimal, the thousands apart: "1 087,9". One too small for that is not
    written as none: "moins de 0,1", beside "0"."""
    if not value:
        return "0"
    written = f"{value:,.1f}"
    if written == "0.0":
        return "moins de 0,1"
    return written.replace(",", "\u202f").replace(".", ",")


def thousands_text(count: int) -> str:
    """A whole number, the thousands apart: "13 094"."""
    return f"{count:,}".replace(",", "\u202f")


def seconds_text(ms: int) -> str:
    """Milliseconds as seconds, whole where they are, with the French decimal comma: "7,5"."""
    return f"{ms / 1000:g}".replace(".", ",")


def length_text(seconds: float) -> str:
    """A length of time to the second, as the raid says a cooldown: "45 s", "2 min", "1 min 30"."""
    minutes, rest = divmod(round(seconds), 60)
    if not minutes:
        return f"{rest} s"
    return f"{minutes} min {rest:02d}" if rest else f"{minutes} min"


def count_text(value: float) -> str:
    """A count, or the median of counts, whole where it is, with the French decimal comma: "2,5"."""
    return f"{value:g}".replace(".", ",")


def item_level_text(value: float) -> str:
    """An item level to two decimals, with the French decimal comma: "335,45"."""
    return f"{value:.2f}".replace(".", ",")


def rate_text(count: int, pulls: int) -> str:
    """`count` per pull, to two decimals, with the French decimal comma: "0,41"."""
    return f"{count / pulls:.2f}".replace(".", ",")


def per_second_text(value: float) -> str:
    """Damage per second, short, with the French decimal comma: "1,23 M", "45,3 k", "850".

    The unit is chosen from the figure as it would be shown, so that 999.6 reads "1,0 k"
    and 999 999 reads "1,00 M", never "1000" or "1000,0 k"."""
    if round(value / 1_000, 1) >= 1_000:
        return f"{value / 1_000_000:.2f} M".replace(".", ",")
    if round(value) >= 1_000:
        return f"{value / 1_000:.1f} k".replace(".", ",")
    return f"{value:.0f}"


def is_zero(figure: object) -> bool:
    """Whether a figure reads as nothing at all, with its `%` or without: "0", "0,00", "0 %".
    The pages dim it and still write it."""
    return not str(figure).strip("0, %")


def states_a_figure(prose: str) -> bool:
    """Whether the owner's prose holds a digit, a phase's name apart: a figure comes from
    tested code, and is never written by hand."""
    return bool(lines_with_digits(PHASE_NAME.sub("", prose)))


def share(part: int | None, whole: int | None) -> int | None:
    """`part` as a whole percentage of `whole`, or None when either is missing."""
    if part is None or not whole:
        return None
    return round(100 * part / whole)

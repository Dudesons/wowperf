# ABOUTME: The range strip: a sample's band, its median and our own figure on one scale.
# ABOUTME: Pure arithmetic, done here so that no template and no script ever places a mark.

from collections.abc import Sequence

from wowperf.domain.comparison.statistics import observed_range
from wowperf.domain.report.model import Strip


def strip_of(ours: float, median: float, values: Sequence[float]) -> Strip | None:
    """Where `ours` and `median` sit beside the range of `values`, or None with no scale.

    The scale runs from zero to the larger of `ours` and the highest of
    `values`, so the dot is on the strip wherever ours fell. A sample with no
    value has no band to draw, and figures that are all zero have no scale.
    """
    if not values:
        return None
    low, high = observed_range(values)
    top = max(ours, high)
    if top <= 0:
        return None

    def place(value: float) -> str:
        return f"{value / top * 100:.1f}"

    return Strip(low=place(low), width=place(high - low), median=place(median), ours=place(ours))

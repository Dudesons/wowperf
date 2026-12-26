# ABOUTME: Reads every night of a raider at the moments of the fight they were alive in tonight.
# ABOUTME: Pure: a pull's time counts for what the raider usually does in the moments it lived.

from bisect import bisect_right
from collections.abc import Callable, Iterable, Mapping, Sequence

from wowperf.lab.kill_cut import cut_at
from wowperf.lab.measures import Part, PullKey
from wowperf.lab.player_measures import Alive, Span
from wowperf.lab.readings import pull_of

STEP_MS = 1_000
"""A stretch of time is told second by second, each at its end."""

Happened = Mapping[PullKey, Sequence[tuple[int, float]]]
"""What each pull saw: the moment, in ms into the time read, and how much."""

Seen = Callable[[Alive], tuple[int, Sequence[tuple[int, float]]]]
"""How long one pull is read for, in ms, and what it saw in that time."""


def usual_by(stays: Mapping[PullKey, int], happened: Happened) -> dict[PullKey, float]:
    """What the raider's pulls together make usual up to the end of each: at every moment, the
    mean over the pulls that were still there, added up."""
    cut = cut_at(stays.values())
    moments: list[int] = []
    totals = [0.0]
    for at_ms, amount in sorted(
        (min(at_ms, stays[pull]), amount)
        for pull, seen in happened.items() if pull in stays for at_ms, amount in seen
    ):
        moments.append(at_ms)
        totals.append(totals[-1] + amount / (cut.share(at_ms) * len(stays)))
    return {pull: totals[bisect_right(moments, stay)] for pull, stay in stays.items()}


def at_tonights_moments(
    parts: Mapping[PullKey, Part], stays: Mapping[PullKey, int], happened: Happened,
    tonight: str,
) -> dict[PullKey, Part]:
    """The parts of a rate, each pull's `out_of` made what is usual in the moments it lived, on
    a scale that leaves tonight's own figure as it is. An earlier night then reads as what it
    would have given over tonight's moments: nothing, where nothing ever happens in them. A
    night over before anything ever happens gives no part, since it says nothing of what follows."""
    usual = usual_by(stays, happened)
    whole: dict[str, float] = {}
    spent: dict[str, float] = {}
    for pull, part in parts.items():
        whole[pull[0]] = whole.get(pull[0], 0.0) + usual[pull]
        spent[pull[0]] = spent.get(pull[0], 0.0) + part.out_of
    if not whole.get(tonight):
        return {pull: Part(0, part.out_of) for pull, part in parts.items()}
    scale = spent[tonight] / whole[tonight]
    return {
        pull: Part(part.amount, scale * usual[pull])
        for pull, part in parts.items() if whole[pull[0]]
    }


def parts_of(
    ours: Iterable[Alive], figure: Callable[[Alive], Part | None], tonight: str,
    seen: Seen | None = None,
) -> dict[PullKey, Part]:
    """What each of the raider's pulls gives a figure, those it says nothing of left out. With
    `seen`, what the figure counts as it happens, every night is read at tonight's moments."""
    read = {pull_of(each.seat): (each, figure(each)) for each in ours}
    parts = {pull: part for pull, (_, part) in read.items() if part is not None}
    if seen is None:
        return parts
    told = {pull: seen(read[pull][0]) for pull in parts}
    return at_tonights_moments(
        parts, {pull: stay for pull, (stay, _) in told.items()},
        {pull: moments for pull, (_, moments) in told.items()}, tonight,
    )


def in_steps(spans: Iterable[Span]) -> list[tuple[int, float]]:
    """How long `spans` last, as moments."""
    return [
        (min(at_ms + STEP_MS, end_ms), min(STEP_MS, end_ms - at_ms))
        for start_ms, end_ms in spans for at_ms in range(start_ms, end_ms, STEP_MS)
    ]

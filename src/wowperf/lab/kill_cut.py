# ABOUTME: Reads another guild's kill at the moments our own pulls were still in a phase.
# ABOUTME: Pure: as if each kill were cut once where each of our pulls ended, and the cuts averaged.

from bisect import bisect_left
from collections.abc import Iterable
from typing import NamedTuple


class Cut(NamedTuple):
    """How long each of our pulls that reached a phase lived in it, the shortest first.

    Our pulls end earlier than a kill, so a rate read over the whole of both compares different
    moments of the fight. What a kill does counts instead for the share of our pulls still in the
    phase at that moment (design `2026-12-23-lab-contacts-design.md` section 4)."""

    lengths: tuple[int, ...]

    def share(self, at_ms: int) -> float:
        """The share of our pulls still in the phase `at_ms` into it: nothing where none of
        them reached it."""
        if not self.lengths:
            return 0.0
        return 1 - bisect_left(self.lengths, at_ms) / len(self.lengths)

    def lived(self, spent_ms: int) -> float:
        """How long a kill that spent `spent_ms` in the phase counts for: `share` summed over
        that time."""
        if not self.lengths:
            return 0.0
        return sum(min(length, spent_ms) for length in self.lengths) / len(self.lengths)


def cut_at(lengths: Iterable[int]) -> Cut:
    """The cut our pulls make in a phase, from how long each of them lived in it."""
    return Cut(tuple(sorted(lengths)))

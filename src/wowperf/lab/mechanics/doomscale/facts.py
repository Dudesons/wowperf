# ABOUTME: The Doomscale eggs a page holds, pull by pull, and what is counted on each pull.
# ABOUTME: Shared by the measures and the sections, so that both count one way.

from wowperf.domain.base import Frozen
from wowperf.lab.measures import PullKey
from wowperf.lab.mechanics.doomscale.judge import Egg, Fate
from wowperf.lab.mechanics.doomscale.rules import DoomscaleRule


class DoomscalePull(Frozen):
    """The eggs of one pull that saw them. `hatch_ms` is when those left on the ground hatch,
    from the pull's start as `reach_ms` is. `roles` and `names` are by actor id, and a kill of
    another guild has no names."""

    report_code: str
    fight_id: int
    is_ours: bool
    outcome: str
    reach_ms: int
    hatch_ms: int
    eggs: tuple[Egg, ...]
    roles: dict[int, str | None]
    names: dict[int, str]

    @property
    def key(self) -> PullKey:
        return self.report_code, self.fight_id

    @property
    def taken(self) -> int:
        """The eggs that did not hatch on the ground."""
        return sum(egg.fate is not Fate.HATCHED for egg in self.eggs)

    @property
    def delivered(self) -> int:
        """The eggs delivered no later than the pull's loss."""
        return sum(
            egg.fate is Fate.DELIVERED and self.is_by_the_loss(egg.ended_ms) for egg in self.eggs
        )

    def is_by_the_loss(self, at_ms: int | None) -> bool:
        return at_ms is not None and at_ms <= self.reach_ms


class DoomscaleRows(Frozen):
    """The pulls of a page that saw the eggs, ours and the kills beside them."""

    rule: DoomscaleRule
    pulls: tuple[DoomscalePull, ...] = ()

    @property
    def ours(self) -> tuple[DoomscalePull, ...]:
        return tuple(pull for pull in self.pulls if pull.is_ours)

    @property
    def kills(self) -> tuple[DoomscalePull, ...]:
        return tuple(pull for pull in self.pulls if not pull.is_ours)

    def saw_the_hatch(self, pull: DoomscalePull) -> bool:
        """Whether the pull was not yet lost when its eggs hatched. One lost just before would
        count one egg taken out of one, so it counts for nothing (design section 6)."""
        return pull.reach_ms >= pull.hatch_ms + self.rule.hatch_within_ms

# ABOUTME: What the raid cooldowns' section writes its figures with: each cooldown, each phase.
# ABOUTME: Pure: a cooldown's name over its tooltip, and a phase as the raid calls it.

from collections.abc import Mapping
from typing import NamedTuple

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.base import Frozen
from wowperf.lab.cooldown_moments import Stage, phase_name
from wowperf.lab.cooldown_rows import ListedCooldowns, NightCooldowns


class Spell(Frozen):
    """A raid cooldown as the page names it, over its tooltip."""

    ability_id: int
    name: str
    icon: str | None
    tip_id: str


def spell_of(ability_id: int, listed: ListedCooldowns) -> Spell:
    return Spell(
        ability_id=ability_id, name=listed.names[ability_id],
        icon=CdnIcons(listed.icons).url(ability_id), tip_id=f"tip-raid-{ability_id}",
    )


def highest_first[Figure: float](
    by_ability: Mapping[int, Figure], names: Mapping[int, str]
) -> list[tuple[int, Figure]]:
    """Every cooldown in the mapping, the highest figure first, then by name."""
    return sorted(by_ability.items(), key=lambda each: (-each[1], names[each[0]]))


class Words(NamedTuple):
    """What the section's figures are written with: the night's names and art, and what the raid
    calls each phase."""

    night: NightCooldowns
    phases: Mapping[int, str]

    def spell(self, ability_id: int) -> Spell:
        return spell_of(ability_id, self.night)

    def phase(self, stage: Stage) -> str | None:
        if stage.phase_id is None:
            return None
        return phase_name(stage.phase_id, self.phases)

    def most_first(self, by_ability: Mapping[int, float]) -> list[tuple[int, float]]:
        """Every cooldown in the mapping, the highest figure first, then by name."""
        return highest_first(by_ability, self.night.names)

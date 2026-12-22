# ABOUTME: The eggs as the lab's base sees them: the rule a boss file's [eggs] holds.
# ABOUTME: Joins the folder's modules and decides nothing: the rules, judgement and views do.

from typing import Any

from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.mechanics.eggs.rules import EggRule, egg_rule


class Eggs(Mechanic[EggRule]):
    """The eggs a raid carries through Ula'tek's first Stage One (design
    `2026-12-22-lab-eggs-design.md`)."""

    name = "eggs"

    def rule_of(self, where: str, table: dict[str, Any]) -> EggRule:
        return egg_rule(where, table)


EGGS = Eggs()

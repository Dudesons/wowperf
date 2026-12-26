# ABOUTME: The eggs' rule the repository ships for a Mythic Ula'tek, and hand-made eggs for a page.
# ABOUTME: Shared by the tests that judge, store, read or draw eggs under the real values.

from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.mechanics.eggs.mechanic import EGGS
from wowperf.lab.mechanics.eggs.model import EggRows
from wowperf.lab.mechanics.eggs.rules import EggRule
from wowperf.lab.sections import MechanicFacts


def ulatek_eggs() -> EggRule:
    [rule] = [
        reading.rule
        for reading in load_boss_rules().readings_for(3492, 5)
        if reading.mechanic is EGGS
    ]
    assert isinstance(rule, EggRule)
    return rule


def eggs_of(found: tuple[MechanicFacts, ...]) -> MechanicFacts:
    """What a page read of the eggs, among every mechanic of its boss."""
    [facts] = [each for each in found if each.mechanic == EGGS.name]
    return facts


def every_pull_read(rows: EggRows) -> tuple[MechanicFacts, ...]:
    """What a page reads of the eggs when this version of them read each of its pulls."""
    return (MechanicFacts(mechanic="eggs", read=2, other_version=0, never=0, facts=rows),)

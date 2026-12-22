# ABOUTME: The eggs' rule the repository ships for a Mythic Ula'tek.
# ABOUTME: Shared by the tests that judge, store, read or draw eggs under the real values.

from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.mechanics.eggs.rules import EggRule


def ulatek_eggs() -> EggRule:
    [reading] = load_boss_rules().readings_for(3492, 5)
    assert isinstance(reading.rule, EggRule)
    return reading.rule

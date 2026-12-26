# ABOUTME: A [doomscale] table for the tests, with a square room whose corners are easy to place.
# ABOUTME: Its ids and windows are the shipped ones, so that a moment here is a moment there.

import tomllib

from wowperf.lab.mechanics.doomscale.rules import DoomscaleRule, doomscale_rule

WHERE = "boss.toml, [doomscale]"

TABLE = """[doomscale]
verified = "2026-12-26"
difficulties = [5]
egg = 268164
weakened = 269200
ravenous = 263900
shell = 1300314
hatch_after_seconds = 90.8
hatch_within_seconds = 0.2
strikes_apart_seconds = 2.5
delivered_within_seconds = 3.2
dead_carrier_seconds = 0.5
corner_before_seconds = 5
corner_after_seconds = 0.5
corner_yards = 40
near_yards = 15
position_seconds = 3

[[doomscale.corners]]
name = "haut gauche"
at = [-100, 100]

[[doomscale.corners]]
name = "haut droite"
at = [100, 100]

[[doomscale.corners]]
name = "bas gauche"
at = [-100, -100]

[[doomscale.corners]]
name = "bas droite"
at = [100, -100]
"""


def read(text: str) -> DoomscaleRule:
    return doomscale_rule(WHERE, tomllib.loads(text)["doomscale"])


RULE = read(TABLE)

EGG, WEAKENED, RAVENOUS, SHELL = RULE.egg, RULE.weakened, RULE.ravenous, RULE.shell

APPEARED = 174_000
"""When the eggs of these tests appear, from the pull's start."""
HATCH = APPEARED + 90_800
"""When those left on the ground hatch."""

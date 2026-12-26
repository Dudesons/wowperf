# ABOUTME: The boss mechanics the raid lab reads, in the order its pages draw them.
# ABOUTME: The one module that imports a mechanic's folder; `tests/test_boundaries.py` holds it so.

from typing import Any

from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.mechanics.doomscale.mechanic import DOOMSCALE
from wowperf.lab.mechanics.eggs.mechanic import EGGS

MECHANICS: tuple[Mechanic[Any, Any], ...] = (EGGS, DOOMSCALE)
"""Read as `mechanics.MECHANICS` at each use, so that a test can plug one more in."""


def named(name: str) -> Mechanic[Any, Any]:
    return next(mechanic for mechanic in MECHANICS if mechanic.name == name)

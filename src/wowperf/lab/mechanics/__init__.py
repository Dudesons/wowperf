# ABOUTME: The boss mechanics the raid lab reads, in the order its pages draw them.
# ABOUTME: The one module that imports a mechanic's folder; `tests/test_boundaries.py` holds it so.

from typing import Any

from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.mechanics.eggs.mechanic import EGGS

MECHANICS: tuple[Mechanic[Any], ...] = (EGGS,)
"""Read as `mechanics.MECHANICS` at each use, so that a test can plug one more in."""

# ABOUTME: What a boss mechanic is to the raid lab: the parts it provides, for the base to loop on.
# ABOUTME: The base never names one: `mechanics/__init__.py` lists them, each in its own folder.

from abc import ABC, abstractmethod
from typing import Any, Protocol


class MechanicRule(Protocol):
    """What a mechanic's rule holds, whatever else it does: the difficulties whose logs it was
    checked against. A pull at another one is not read."""

    @property
    def difficulties(self) -> tuple[int, ...]: ...


class Mechanic[Rule: MechanicRule](ABC):
    """One mechanic of a boss (design `2026-12-22-lab-any-boss-design.md` section 5).

    `name` is its table in a boss file and its folder under `mechanics/`.
    """

    name: str

    @abstractmethod
    def rule_of(self, where: str, table: dict[str, Any]) -> Rule:
        """The rule a boss file's table holds, or a `BossDataError` naming it by `where`."""

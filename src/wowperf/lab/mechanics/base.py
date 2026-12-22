# ABOUTME: What a boss mechanic is to the raid lab: the parts it provides, for the base to loop on.
# ABOUTME: The base never names one: `mechanics/__init__.py` lists them, each in its own folder.

from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Any, NamedTuple, Protocol

from wowperf.lab.database import Row, Tables
from wowperf.lab.pull import Event, PullStreams


class MechanicRule(Protocol):
    """What a mechanic's rule holds, whatever else it does: the difficulties whose logs it was
    checked against. A pull at another one is not read."""

    @property
    def difficulties(self) -> tuple[int, ...]: ...


class Request(NamedTuple):
    """One event stream a mechanic asks for on a pull, named for its own `rows` to read."""

    name: str
    query: str
    variables: dict[str, Any]


class Mechanic[Rule: MechanicRule](ABC):
    """One mechanic of a boss (design `2026-12-22-lab-any-boss-design.md` section 5).

    `name` is its table in a boss file, its folder under `mechanics/` and how `mechanic_pulls`
    names it. A database table's name starts with it, the eggs' `debuffs` alone excepted.
    `version` is raised when its tables or its judgement change, so that a pull read under the
    earlier one is told apart from one read under this one until `lab load` reads it again.
    """

    name: str
    version: int
    tables: Tables
    views: Mapping[str, str]

    @abstractmethod
    def rule_of(self, where: str, table: dict[str, Any]) -> Rule:
        """The rule a boss file's table holds, or a `BossDataError` naming it by `where`."""

    @abstractmethod
    def requests(self, rule: Rule, report_code: str, fight: dict[str, Any]) -> tuple[Request, ...]:
        """The event streams to ask for on one pull, beyond those every pull asks for. The
        provisioner fetches them and the loader replays them, so their text and variables are
        how the raw store finds the answers again: a change to either is a new request."""

    @abstractmethod
    def rows(
        self, rule: Rule, pull: PullStreams, answers: dict[str, list[Event]], cut_ms: int, key: Row
    ) -> dict[str, list[Row]]:
        """The rows of its tables for one pull, judged up to `cut_ms`, the report-relative
        moment the pull is reached at. `answers` holds its requests' events by their names."""

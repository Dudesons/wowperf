# ABOUTME: What a boss mechanic is to the raid lab: the parts it provides, for the base to loop on.
# ABOUTME: The base never names one: `mechanics/__init__.py` lists them, each in its own folder.

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, NamedTuple, Protocol

from wowperf.domain.base import Frozen
from wowperf.lab.measures import Measure
from wowperf.lab.pull import Event, PullStreams
from wowperf.storage.database import Connection, Row, Tables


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


class Mechanic[Rule: MechanicRule, Facts](ABC):
    """One mechanic of a boss (design `2026-12-22-lab-any-boss-design.md` section 5).

    `name` is its table in a boss file, its folder under `mechanics/`, its templates' prefix
    and how `mechanic_pulls` names it. A table's name starts with it, the eggs' `debuffs`
    alone excepted. `version` is raised when its tables or its judgement change: a pull read
    under another one is not drawn, and the pages say how many there are until `lab load`
    reads them again. `title` and `anchor` head its section.

    `tables` types its columns as DuckDB names them, `INTEGER` and not `INT`, since a load
    compares them with the database's. A mechanic without tables is judged when a page is
    written, from what the base already holds (design `2026-12-26-lab-doomscale-design.md`
    section 7): it asks for nothing, stores nothing, and has no pull a load could have missed,
    so its `version` tells no pull from another.

    `view_notes` says what each of its views holds, by the view's name, for `lab query --schema`.

    `pages` is the folder of six templates and a style, all required: `night_section`,
    `night_method`, `night_tips`, `boss_section`, `boss_method` and `boss_level`
    (`.html.j2`), and `style.css`. Each template is given `section`, the mechanic's
    `MechanicSection` with its own model in `section.view`, the whole `page`, and the base's
    macros as `kit`. They are drawn only where the mechanic read a pull. The style goes on
    every page, whatever its boss, so a rule starts with the section's anchor or names a class
    of the mechanic's own. It is a Jinja include as the templates are, so it holds no `{{`,
    `{%` or `{#`, not even the `{#` of a rule by id written right after its block's brace.
    """

    name: str
    version: int
    title: str
    anchor: str
    pages: Path
    tables: Tables = {}
    views: Mapping[str, str] = {}
    view_notes: Mapping[str, str] = {}

    @abstractmethod
    def rule_of(self, where: str, table: dict[str, Any]) -> Rule:
        """The rule a boss file's table holds, or a `BossDataError` naming it by `where`."""

    def requests(self, rule: Rule, report_code: str, fight: dict[str, Any]) -> tuple[Request, ...]:
        """The event streams to ask for on one pull, beyond those every pull asks for. The
        provisioner fetches them and the loader replays them, so their text and variables are
        how the raw store finds the answers again: a change to either is a new request. Never
        called on a mechanic without tables, which would have nowhere to keep the answers."""
        return ()

    def rows(
        self, rule: Rule, pull: PullStreams, answers: dict[str, list[Event]], cut_ms: int, key: Row
    ) -> dict[str, list[Row]]:
        """The rows of its tables for one pull, judged up to `cut_ms`, the report-relative
        moment the pull is reached at. `answers` holds its requests' events by their names.
        Never called on a mechanic without tables."""
        return {}

    @abstractmethod
    def read(
        self, con: Connection, rule: Rule, scope_sql: str, scope: Sequence[object]
    ) -> Facts:
        """What its sections read, for the pulls `scope_sql` keeps: only pulls it read, at
        this version. `scope_sql` names `report_code`, `fight_id`, `side`, `encounter_id` and
        `difficulty` without a prefix, so the view it filters must carry all five.

        A mechanic without tables is given the kills of other guilds near our night beside our
        pulls, told apart by `side`. It never reads the name of a player of theirs."""

    @abstractmethod
    def measures(self, facts: Facts) -> tuple[Measure, ...]:
        """What it adds to the measures every boss has, over the pulls `facts` was read from:
        ours on the nights compared, and the kills where it was given them. Empty where it has
        none. A key starts with the mechanic's name and a point, so that no two mechanics share
        one, and holds lower-case letters, digits, points and underscores alone, since a note
        names a measure by it."""

    @abstractmethod
    def night_view(self, facts: Facts, attempts: Mapping[int, int], difficulty: int) -> Frozen:
        """Its section of the night page. `attempts` numbers each pull of the night, by fight
        id, as the page's pull table does."""

    @abstractmethod
    def boss_view(self, facts: Facts, nights: Sequence[str]) -> Frozen:
        """Its section of the boss page, one column per night of `nights`, report codes in the
        page's order."""

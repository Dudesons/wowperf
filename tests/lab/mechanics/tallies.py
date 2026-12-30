# ABOUTME: A mechanic of the tests alone that stores nothing: it is read when a page is written.
# ABOUTME: It lists the pulls it is given, so that a test can see which ones the base gave it.

from collections.abc import Mapping, Sequence
from typing import Any, NamedTuple

import pytest

from wowperf.domain.base import Frozen
from wowperf.lab import mechanics
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, Part, Unit
from wowperf.lab.mechanics.base import Mechanic
from wowperf.storage.database import Connection

TALLIES_TABLE = "[tallies]\ndifficulties = [5]\n"


class TallyRule(Frozen):
    difficulties: tuple[int, ...]


class Given(NamedTuple):
    """One pull the base gave the mechanic."""

    report_code: str
    fight_id: int
    side: str


class Tallies(Mechanic[TallyRule, tuple[Given, ...]]):
    name = "tallies"
    version = 1
    title = "Les comptes"
    anchor = "comptes"

    def rule_of(self, where: str, table: dict[str, Any]) -> TallyRule:
        return TallyRule(difficulties=tuple(table["difficulties"]))

    def read(
        self, con: Connection, rule: TallyRule, scope_sql: str, scope: Sequence[object]
    ) -> tuple[Given, ...]:
        rows = con.execute(
            f"SELECT report_code, fight_id, side FROM fights WHERE {scope_sql} "
            "ORDER BY report_code, fight_id",
            list(scope),
        ).fetchall()
        return tuple(Given(*row) for row in rows)

    def measures(self, facts: tuple[Given, ...]) -> tuple[Measure, ...]:
        """How many of a hundred pulls are kills of another guild: none of ours, all of theirs."""
        return (
            Measure(
                key="tallies.others", label="Pulls des autres", unit=Unit.PERCENT,
                better=Better.LOWER, badge=Badge.MEASURED, against_kills=True,
                parts={
                    (pull.report_code, pull.fight_id): Part(pull.side == "others", 1)
                    for pull in facts
                },
            ),
        )

    def night_view(
        self, facts: tuple[Given, ...], attempts: Mapping[int, int], difficulty: int
    ) -> Frozen:
        raise AssertionError("no test draws the tallies")

    def boss_view(self, facts: tuple[Given, ...], nights: Sequence[str]) -> Frozen:
        raise AssertionError("no test draws the tallies")


TALLIES = Tallies()


def plug_tallies(monkeypatch: pytest.MonkeyPatch) -> None:
    """The tallies read after the mechanics the lab ships, for one test."""
    monkeypatch.setattr("wowperf.lab.mechanics.MECHANICS", (*mechanics.MECHANICS, TALLIES))

# ABOUTME: A mechanic of the tests alone, plugged in beside the eggs to hold the base to its word.
# ABOUTME: It counts the debuffs of one ability a pull took, which no boss of the game needs.

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest

from wowperf.adapters.wcl.queries import PLAYER_DEBUFFS_QUERY
from wowperf.adapters.wcl.repository import event_variables
from wowperf.domain.base import Frozen
from wowperf.lab import mechanics
from wowperf.lab.boss_data import check_verified, require
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, Part, Unit
from wowperf.lab.mechanics.base import Mechanic, Request
from wowperf.lab.pull import Event, PullStreams
from wowperf.storage.database import FIGHT_KEY, Column, Connection, Row, records

MARK = 900
MARKS_TABLE = f'[marks]\nability = {MARK}\ndifficulties = [4, 5]\nverified = "2026-12-22"\n'
"""The table of a boss file that has the marks read at that boss."""


class MarkRule(Frozen):
    ability: int
    difficulties: tuple[int, ...]


class PullMarks(Frozen):
    report_code: str
    fight_id: int
    taken: int


class MarksView(Frozen):
    lines: tuple[str, ...]


class Marks(Mechanic[MarkRule, tuple[PullMarks, ...]]):
    name = "marks"
    version = 1
    title = "Les marques"
    anchor = "marques"
    pages = Path(__file__).parent / "pages"
    tables: Mapping[str, tuple[Column, ...]] = {"marks": (*FIGHT_KEY, ("taken", "INTEGER"))}
    views: Mapping[str, str] = {
        "marked_pulls": "SELECT m.*, f.side, f.encounter_id, f.difficulty FROM marks m "
        "JOIN fights f USING (report_code, fight_id)"
    }

    def rule_of(self, where: str, table: dict[str, Any]) -> MarkRule:
        require(where, table, ("ability", "difficulties", "verified"))
        check_verified(where, table)
        return MarkRule(ability=table["ability"], difficulties=tuple(table["difficulties"]))

    def requests(
        self, rule: MarkRule, report_code: str, fight: dict[str, Any]
    ) -> tuple[Request, ...]:
        variables = {
            **event_variables(report_code, fight), "filter": f"ability.id = {rule.ability}"
        }
        return (Request("marked", PLAYER_DEBUFFS_QUERY, variables),)

    def rows(
        self,
        rule: MarkRule,
        pull: PullStreams,
        answers: dict[str, list[Event]],
        cut_ms: int,
        key: Row,
    ) -> dict[str, list[Row]]:
        taken = sum(event["timestamp"] <= cut_ms for event in answers["marked"])
        return {"marks": [{**key, "taken": taken}]}

    def read(
        self, con: Connection, rule: MarkRule, scope_sql: str, scope: Sequence[object]
    ) -> tuple[PullMarks, ...]:
        rows = records(
            con,
            f"SELECT report_code, fight_id, taken FROM marked_pulls WHERE {scope_sql} "
            "ORDER BY report_code, fight_id",
            scope,
        )
        return tuple(PullMarks(**row) for row in rows)

    def measures(self, facts: tuple[PullMarks, ...]) -> tuple[Measure, ...]:
        return (
            Measure(
                key="marks.taken", label="Marques prises, pour 100 pulls",
                unit=Unit.PER_HUNDRED, better=Better.LOWER, badge=Badge.MEASURED,
                parts={(pull.report_code, pull.fight_id): Part(pull.taken) for pull in facts},
            ),
        )

    def night_view(
        self, facts: tuple[PullMarks, ...], attempts: Mapping[int, int], difficulty: int
    ) -> MarksView:
        return MarksView(
            lines=tuple(f"pull {attempts[pull.fight_id]} : {pull.taken}" for pull in facts)
        )

    def boss_view(self, facts: tuple[PullMarks, ...], nights: Sequence[str]) -> MarksView:
        return MarksView(
            lines=tuple(
                f"soirée {nights.index(pull.report_code) + 1} : {pull.taken}" for pull in facts
            )
        )


MARKS = Marks()


def plug_marks(monkeypatch: pytest.MonkeyPatch, marks: Marks = MARKS) -> None:
    """The marks read after the mechanics the lab ships, for one test. Another `Marks` given
    after a first takes its place."""
    shipped = tuple(m for m in mechanics.MECHANICS if m.name != marks.name)
    monkeypatch.setattr("wowperf.lab.mechanics.MECHANICS", (*shipped, marks))

# ABOUTME: The eggs as the lab's base sees them: their request, rows, facts and sections.
# ABOUTME: Joins the folder's modules and decides nothing: the rules, judgement and views do.

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from wowperf.adapters.wcl.queries import (
    CASTS_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DEATHS_QUERY,
    PLAYER_DEBUFFS_QUERY,
)
from wowperf.adapters.wcl.repository import event_variables
from wowperf.lab.falls import positions_of
from wowperf.lab.measures import Measure
from wowperf.lab.mechanics.base import Mechanic, Request
from wowperf.lab.mechanics.eggs.judge import judge_eggs
from wowperf.lab.mechanics.eggs.measures import egg_measures
from wowperf.lab.mechanics.eggs.model import (
    BossEggs,
    EggFacts,
    EggRows,
    NightEggs,
    ViperFacts,
    build_boss_eggs,
    build_night_eggs,
)
from wowperf.lab.mechanics.eggs.rules import EggRule, egg_filter, egg_rule
from wowperf.lab.mechanics.eggs.tables import (
    TABLES,
    VIEW_NOTES,
    VIEWS,
    debuff_rows,
    egg_rows,
    late_hatch_rows,
)
from wowperf.lab.pull import Event, PullStreams
from wowperf.lab.reach import phase_windows
from wowperf.storage.database import Connection, Row, records

DEBUFFS = "debuffs"


class Eggs(Mechanic[EggRule, EggRows]):
    """The eggs a raid carries through Ula'tek's first Stage One (design
    `2026-12-22-lab-eggs-design.md`). Its tables keep the names they had before the lab had
    mechanics, `debuffs` included, so that a database made then opens as it is."""

    name = "eggs"
    version = 1
    title = "Les œufs de la P1"
    anchor = "oeufs"
    pages = Path(__file__).parent / "pages"
    tables = TABLES
    views = VIEWS
    view_notes = VIEW_NOTES

    def rule_of(self, where: str, table: dict[str, Any]) -> EggRule:
        return egg_rule(where, table)

    def requests(
        self, rule: EggRule, report_code: str, fight: dict[str, Any]
    ) -> tuple[Request, ...]:
        """The players' debuffs, filtered to the abilities the rule names."""
        variables = {**event_variables(report_code, fight), "filter": egg_filter(rule)}
        return (Request(DEBUFFS, PLAYER_DEBUFFS_QUERY, variables),)

    def rows(
        self,
        rule: EggRule,
        pull: PullStreams,
        answers: dict[str, list[Event]],
        cut_ms: int,
        key: Row,
    ) -> dict[str, list[Row]]:
        encounter = pull.loaded.encounter
        casts = pull.events[CASTS_QUERY]
        hits = pull.events[DAMAGE_TAKEN_POSITIONS_QUERY]
        eggs = judge_eggs(
            rule,
            answers[DEBUFFS],
            hits,
            pull.events[DEATHS_QUERY],
            positions_of(casts, hits),
            phase_windows(encounter.phases, encounter.phase_transitions, encounter.end_ms),
            encounter.end_ms,
            cut_ms,
        )
        return {
            "debuffs": debuff_rows(answers[DEBUFFS], key),
            "eggs": egg_rows(eggs, encounter.start_ms, key),
            "eggs_hatched_after_stage_one": late_hatch_rows(eggs, encounter.start_ms, key),
        }

    def read(
        self, con: Connection, rule: EggRule, scope_sql: str, scope: Sequence[object]
    ) -> EggRows:
        """The eggs and the vipers of the pulls `scope_sql` keeps."""
        eggs = records(
            con,
            "SELECT report_code, fight_id, series, carrier, applied_ms, pickup_ms, pickup_x, "
            "pickup_y, quarter, also_quarters, end_ms, outcome, cause, hatched_after_stage_one "
            "FROM egg_detail "
            f"WHERE {scope_sql} ORDER BY report_code, fight_id, coalesce(applied_ms, end_ms), "
            "carrier",
            scope,
        )
        vipers = records(
            con,
            "SELECT report_code, fight_id, arrived FROM stage_one_arrivals "
            f"WHERE {scope_sql} AND game_id = ? ORDER BY report_code, fight_id",
            [*scope, rule.viper],
        )
        return EggRows(
            rule=rule,
            eggs=tuple(EggFacts(**row) for row in eggs),
            vipers=tuple(ViperFacts(**row) for row in vipers),
        )

    def measures(self, facts: EggRows) -> tuple[Measure, ...]:
        return egg_measures(facts.eggs)

    def night_view(
        self, facts: EggRows, attempts: Mapping[int, int], difficulty: int
    ) -> NightEggs:
        return build_night_eggs(facts, attempts, difficulty)

    def boss_view(self, facts: EggRows, nights: Sequence[str]) -> BossEggs:
        return build_boss_eggs(facts, nights)


EGGS = Eggs()

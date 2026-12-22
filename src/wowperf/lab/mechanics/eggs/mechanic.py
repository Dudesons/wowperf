# ABOUTME: The eggs as the lab's base sees them: their rule, request and rows.
# ABOUTME: Joins the folder's modules and decides nothing: the rules, judgement and views do.

from typing import Any

from wowperf.adapters.wcl.queries import (
    CASTS_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DEATHS_QUERY,
    PLAYER_DEBUFFS_QUERY,
)
from wowperf.adapters.wcl.repository import event_variables
from wowperf.lab.database import Row
from wowperf.lab.falls import positions_of
from wowperf.lab.mechanics.base import Mechanic, Request
from wowperf.lab.mechanics.eggs.judge import judge_eggs
from wowperf.lab.mechanics.eggs.rules import EggRule, egg_filter, egg_rule
from wowperf.lab.mechanics.eggs.tables import (
    TABLES,
    VIEWS,
    debuff_rows,
    egg_rows,
    late_hatch_rows,
)
from wowperf.lab.pull import Event, PullStreams
from wowperf.lab.reach import phase_windows

DEBUFFS = "debuffs"


class Eggs(Mechanic[EggRule]):
    """The eggs a raid carries through Ula'tek's first Stage One (design
    `2026-12-22-lab-eggs-design.md`). Its tables keep the names they had before the lab had
    mechanics, `debuffs` included, so that a database made then opens as it is."""

    name = "eggs"
    version = 1
    tables = TABLES
    views = VIEWS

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


EGGS = Eggs()

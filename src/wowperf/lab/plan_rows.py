# ABOUTME: Reads what a night's plans of raid cooldowns are held against: nights, rosters, raiders.
# ABOUTME: Our side alone, over the pulls the raid's cooldowns are read on already.

from collections import defaultdict
from collections.abc import Mapping, Sequence
from pathlib import Path

from wowperf.lab.cooldown_plan import Plan, Plans, plan_path, plans_of
from wowperf.lab.cooldown_rows import NightCooldowns
from wowperf.lab.figures import clock
from wowperf.lab.measures import NightMeasures, PullKey
from wowperf.lab.night_measures import OURS_ON, nights_up_to, read_apart
from wowperf.lab.nights import NightFacts
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan_lines import (
    NO_PLAN,
    Doubt,
    NightPlan,
    PlanReading,
    plan_measures,
    read_plan_of,
)
from wowperf.lab.player_rows import Raider
from wowperf.storage.database import Connection

DOUBTS = {
    Doubt.UNKNOWN_PLAYER: "none of our pulls at this boss has this player",
    Doubt.SHARED_NAME: "two players of one pull share this name: write it Name-Server",
    Doubt.UNKNOWN_PHASE: "no pull the lab holds has reached this phase at this difficulty",
    Doubt.NO_PHASE: "this boss has phases: say which",
}
"""What a line may have wrong, as the command says it."""

NEXT_PLAN = {
    NoteStatus.DRAFT: "the next plan, a draft, is at",
    NoteStatus.VALIDATED: "the next plan, validated, is at",
}
"""How the command names the plan after the night, by its status."""


def read_difficulties(con: Connection, encounter_id: int) -> dict[str, int]:
    """The difficulty each of our nights at a boss has its page written for: its first pull's."""
    return {
        str(code): int(difficulty) for code, difficulty in con.execute(
            "SELECT report_code, arg_min(difficulty, start_ms) FROM fights "
            "WHERE side = 'ours' AND encounter_id = ? GROUP BY report_code",
            [encounter_id],
        ).fetchall()
    }


def read_night_plans(
    con: Connection, directory: Path, report_code: str, encounter_id: int, difficulty: int,
    cooldowns: frozenset[str],
) -> Plans:
    """The plans of one of our nights: the one it was held to and the one named after it.
    `cooldowns` names every raid cooldown there is."""
    return night_plans_of(
        directory, encounter_id, difficulty,
        nights_up_to(con, report_code, encounter_id, difficulty),
        read_difficulties(con, encounter_id), cooldowns,
    )


def night_plans_of(
    directory: Path, encounter_id: int, difficulty: int, nights: Sequence[NightFacts],
    difficulties: Mapping[str, int], cooldowns: frozenset[str],
) -> Plans:
    """The plans of the last of `nights`, which are those up to it at the boss and difficulty.
    `difficulties` is each night's, as `read_difficulties` gives it."""
    return plans_of(
        directory, encounter_id, [night.report_code for night in nights],
        [code for code, first in difficulties.items() if first == difficulty], cooldowns,
    )


def read_rosters(con: Connection, measures: NightMeasures) -> dict[PullKey, dict[int, Raider]]:
    """The players of each of our pulls on the nights of `measures`, whatever they played."""
    found: dict[PullKey, dict[int, Raider]] = defaultdict(dict)
    for code, fight_id, actor, name, server in con.execute(
        "SELECT p.report_code, p.fight_id, p.actor_id, p.name, p.server FROM players p "
        f"JOIN (SELECT report_code, fight_id FROM fights WHERE {OURS_ON}) f "
        "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "ORDER BY p.report_code, p.fight_id, p.actor_id",
        [
            measures.encounter_id, measures.difficulty,
            [night.report_code for night in measures.nights],
        ],
    ).fetchall():
        found[code, fight_id][actor] = Raider(str(name), None if server is None else str(server))
    return found


def _read_raiders(con: Connection, encounter_id: int) -> list[Raider]:
    """Every raider of ours the lab holds a pull of the boss with, at any difficulty."""
    return [
        Raider(str(name), None if server is None else str(server))
        for name, server in con.execute(
            "SELECT DISTINCT p.name, p.server FROM players p JOIN fights f "
            "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
            "WHERE f.side = 'ours' AND f.encounter_id = ? ORDER BY p.name, p.server",
            [encounter_id],
        ).fetchall()
    ]


def read_plan_lines(
    con: Connection, measures: NightMeasures, cooldowns: NightCooldowns, plans: Plans,
    phases: Mapping[int, str],
) -> NightPlan:
    """What became of the plans' lines on the nights of `measures`. `phases` is what the raid
    calls each phase that a pull the lab holds has reached."""
    if plans.in_force is None and plans.following is None:
        return NO_PLAN
    rosters = read_rosters(con, measures)
    raiders = _read_raiders(con, measures.encounter_id)

    def read(plan: Plan | None) -> PlanReading | None:
        if plan is None:
            return None
        return read_plan_of(
            plan, measures.nights[-1].report_code, cooldowns.pulls, rosters, phases, raiders
        )

    return NightPlan(
        in_force=read(plans.in_force), held=plans.held, following=read(plans.following)
    )


def with_plan(
    measures: NightMeasures, planned: NightPlan, phases: Mapping[int, str]
) -> NightMeasures:
    """The night's measures with those of its plans, last."""
    added = tuple(
        read_apart(each, measures.nights)
        for each in plan_measures(planned, measures.nights[-1].report_code, phases)
    )
    return measures.model_copy(update={"readings": (*measures.readings, *added)})


def plan_notices(planned: NightPlan, directory: Path, encounter_id: int) -> tuple[str, ...]:
    """What the command says of a night's plans: which it was held to, which comes next, and what
    looks written wrong in either."""
    found: list[str] = []
    for reading, said in (
        (planned.in_force, "the night was held to the plan at"),
        (
            planned.following,
            None if planned.following is None else NEXT_PLAN[planned.following.plan.status],
        ),
    ):
        if reading is None:
            continue
        path = reading.plan.source or plan_path(directory, reading.plan.night, encounter_id)
        if reading.plan.source is not None:
            said = "the night was held to the raid cooldowns of the strategy at"
        found.append(f"{said} {path}")
        found += [
            f"{path}, {line.player}'s {line.cooldown} at {clock(line.at_ms)}: {DOUBTS[doubt]}"
            for rank, line in enumerate(reading.plan.lines)
            for doubt in reading.doubts.get(rank, ())
        ]
    return tuple(found)

# ABOUTME: Writes a first plan of raid cooldowns for one of our nights, from the lab's database.
# ABOUTME: It writes over no file: a plan already there, or in force, is the raid leader's.

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.adapters.config.toml import load_externals, load_roles, load_throughput_cooldowns
from wowperf.lab.cooldown_plan import PLANS, plan_path
from wowperf.lab.cooldown_rows import read_cooldowns
from wowperf.lab.measures import NightMeasures
from wowperf.lab.night import bosses_in, choose_boss, read_phases
from wowperf.lab.night_measures import nights_up_to
from wowperf.lab.nights import NightFacts, name_nights
from wowperf.lab.plan_draft import draft_text, habits_of
from wowperf.lab.plan_rows import night_plans_of, read_difficulties, read_rosters
from wowperf.lab.raid_cooldowns import RaidCooldowns, load_raid_cooldowns
from wowperf.lab.store import open_base
from wowperf.lab.strat_plan import strategy_asking
from wowperf.storage.database import Connection
from wowperf.storage.opening import StoreError


class PlanDraft(NamedTuple):
    """The draft written: its lines, and the habits left as comments."""

    path: Path
    lines: int
    left_out: int


def path_of_draft(
    lab: Path, encounter_id: int, difficulty: int, nights: Sequence[NightFacts],
    difficulties: Mapping[str, int], listed: RaidCooldowns,
) -> Path:
    """Where the draft of the last of `nights` goes, refused where a plan is there already, where
    the night was held to one, or where a strategy's reminders are the plan. `lab` is the folder
    of the database; `nights` and `difficulties` are what `night_plans_of` takes."""
    own = nights[-1]
    directory = lab / PLANS
    path = plan_path(directory, own.report_code, encounter_id)
    if path.exists():
        raise ValueError(
            f'There is a plan at {path} already: change that one, with status = "draft" until '
            "it is agreed to"
        )
    in_force = night_plans_of(
        directory, encounter_id, difficulty, nights, difficulties, listed.names
    ).in_force
    if in_force is not None:
        raise ValueError(
            f"The night was held to the plan at "
            f"{plan_path(directory, in_force.night, encounter_id)}: copy it to {path}, "
            'set status = "draft" in the copy, and change that one'
        )
    strategy = strategy_asking(lab, own, encounter_id, difficulty, listed)
    if strategy is not None:
        raise ValueError(
            f"The night was held to the raid cooldowns of the strategy at {strategy.source}: "
            "change the reminders in raid-strats and export them again"
        )
    return path


def write_plan_draft(
    database: Path, report_code: str, boss: int | None, *, base: Connection | None = None
) -> PlanDraft:
    """Write `plans/<report>-<encounter>.toml` beside the database, a draft drawn from what the
    night's own pulls did. Refused where that file is there already, or where the night was held
    to a plan: the raid leader changes a copy of that one, not a fresh reading of habits. Refused
    too where a strategy's reminders are the plan: the next one is raid-strats' to write.

    `base` is the connection to read, left open, `database` then giving its folder alone."""
    if base is None and not database.exists():
        raise ValueError(
            f"There is no lab database at {database}; fetch the report with "
            f"`wowperf lab provision {report_code}` first"
        )
    listed = load_raid_cooldowns(load_externals(), load_throughput_cooldowns(), load_roles())
    directory = database.parent / PLANS
    con = open_base(database) if base is None else base
    try:
        chosen = choose_boss(report_code, bosses_in(con, report_code), boss)
        difficulties = read_difficulties(con, chosen.encounter_id)
        difficulty = difficulties[report_code]
        nights = nights_up_to(con, report_code, chosen.encounter_id, difficulty)
        path = path_of_draft(
            database.parent, chosen.encounter_id, difficulty, nights, difficulties, listed
        )
        own = nights[-1]
        measures = NightMeasures(
            encounter_id=chosen.encounter_id, boss=chosen.boss_name, difficulty=difficulty,
            nights=name_nights([own]), kills=0, readings=(), is_record=False, unread=(),
        )
        phases = read_phases(con, chosen.encounter_id, difficulty)
        night = read_cooldowns(con, measures, listed, phases)
        habits = habits_of(night.pulls, read_rosters(con, measures), night.names)
    except duckdb.Error as error:
        raise StoreError(f"Reading report {report_code} from {database} failed: {error}") from error
    finally:
        if base is None:
            con.close()
    directory.mkdir(exist_ok=True)
    path.write_text(draft_text(habits, night, phases), encoding="utf-8", newline="\n")
    kept = sum(habit.is_kept for habit in habits)
    return PlanDraft(path=path, lines=kept, left_out=len(habits) - kept)

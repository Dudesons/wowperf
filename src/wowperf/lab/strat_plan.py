# ABOUTME: A strategy's reminders in place of the raid leader's plan of raid cooldowns.
# ABOUTME: Which nights were held to them, and the lines they come to on the night page's clock.

from collections.abc import Collection, Mapping, Sequence
from pathlib import Path
from statistics import median
from typing import NamedTuple

from wowperf.lab.cooldown_moments import Pull
from wowperf.lab.cooldown_plan import PLANS, Plan, Plans, plan_path
from wowperf.lab.cooldown_rows import NightCooldowns
from wowperf.lab.measures import NightMeasures
from wowperf.lab.night_measures import nights_up_to
from wowperf.lab.nights import NightFacts, day_of
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan_rows import night_plans_of
from wowperf.lab.raid_cooldowns import RaidCooldowns
from wowperf.lab.strat import STRATS, Reminder, Strategy, strategy_on
from wowperf.lab.strat_reminders import lines_of, zeros_of
from wowperf.lab.strat_rows import read_zeros
from wowperf.storage.database import Connection


class StrategyPlans(NamedTuple):
    """A night's plans once its strategy is read, and what the command says of that."""

    plans: Plans
    notices: tuple[str, ...] = ()


def raid_reminders(strategy: Strategy, ids: Collection[int]) -> tuple[Reminder, ...]:
    """The reminders that ask one player for a raid cooldown, `ids` being theirs."""
    return tuple(each for each in strategy.reminders if each.player and each.spell in ids)


def _held_to(
    directory: Path, night: NightFacts, encounter_id: int, difficulty: int
) -> Strategy | None:
    day = day_of(night.report_start_ms)
    return None if day is None else strategy_on(directory, encounter_id, difficulty, day)


def strategy_asking(
    lab: Path, night: NightFacts, encounter_id: int, difficulty: int, listed: RaidCooldowns
) -> Strategy | None:
    """The strategy a night was held to, where it asks for a raid cooldown. `lab` is the folder
    of the database."""
    ids = {each.ability_id for _, abilities in listed.entries for each in abilities}
    found = _held_to(lab / STRATS, night, encounter_id, difficulty)
    return found if found is not None and raid_reminders(found, ids) else None


def _refuse_two_plans(
    lab: Path, encounter_id: int, in_force: Plan | None, strategy: Strategy
) -> None:
    """A night has one plan of raid cooldowns: the one in force in `plans/`, or the reminders of
    its strategy."""
    if in_force is not None:
        raise ValueError(
            f"The night has two plans of raid cooldowns: "
            f"{plan_path(lab / PLANS, in_force.night, encounter_id)}, and the reminders of "
            f'{strategy.source}. Set status = "draft" in the first, or move the second away'
        )


def refuse_night_of_two_plans(
    lab: Path, encounter_id: int, difficulty: int, nights: Sequence[NightFacts],
    difficulties: Mapping[str, int], listed: RaidCooldowns,
) -> None:
    """Refuse the last of `nights` where its page could not tell which plan it was held to, before
    any pull of it is read. `nights` and `difficulties` are what `night_plans_of` takes."""
    strategy = strategy_asking(lab, nights[-1], encounter_id, difficulty, listed)
    if strategy is None:
        return
    in_force = night_plans_of(
        lab / PLANS, encounter_id, difficulty, nights, difficulties, listed.names
    ).in_force
    _refuse_two_plans(lab, encounter_id, in_force, strategy)


def _zeros(
    con: Connection, cooldowns: NightCooldowns, reminders: Sequence[Reminder]
) -> dict[int, int]:
    """When each zero the reminders count from falls on the page's clock: the median of the kills
    near us, or of our own pulls where no kill has it, as the openings of the phases are read."""
    spells = zeros_of(reminders)

    def middles(pulls: Collection[Pull]) -> dict[int, int]:
        found = read_zeros(con, [pull.key for pull in pulls], spells).values()
        return {
            spell: round(median(there)) for spell in spells
            if (there := [each[spell] for each in found if spell in each])
        }

    if not spells:
        return {}
    return {**middles(cooldowns.pulls), **middles(cooldowns.kill_pulls)}


def _plan(
    strategy: Strategy, nights: Sequence[NightFacts], cooldowns: NightCooldowns,
    zeros: Mapping[int, int],
) -> tuple[Plan, tuple[Reminder, ...]]:
    """The strategy's reminders as a plan, and those no pull can date. It is named after the last
    night before it was written, as a plan is after the night it was drawn from."""
    lines, undated = lines_of(
        strategy.reminders, cooldowns.names, cooldowns.reading.opens, zeros
    )
    before = [
        night.report_code for night in nights
        if (day := day_of(night.report_start_ms)) is not None and day < strategy.written
    ]
    return Plan(
        night=before[-1] if before else "", status=NoteStatus.VALIDATED, lines=lines,
        source=strategy.source, written=strategy.written,
    ), undated


def with_strategy(
    con: Connection, lab: Path, plans: Plans, measures: NightMeasures, cooldowns: NightCooldowns
) -> StrategyPlans:
    """The night's plans, with the raid cooldowns its strategy reminds the raid of as the one in
    force. Refused where a plan is in force too: the raid was held to one of them, and the page
    cannot tell which. A strategy that asks for no raid cooldown changes nothing."""
    encounter_id, difficulty = measures.encounter_id, measures.difficulty
    nights = nights_up_to(con, measures.nights[-1].report_code, encounter_id, difficulty)
    strategies = [_held_to(lab / STRATS, night, encounter_id, difficulty) for night in nights]
    own = strategies[-1]
    if own is None:
        return StrategyPlans(plans)
    reminders = raid_reminders(own, cooldowns.names)
    if not reminders:
        return StrategyPlans(
            plans, (f"the strategy at {own.source} asks no player for a raid cooldown",)
        )
    _refuse_two_plans(lab, encounter_id, plans.in_force, own)
    zeros = _zeros(con, cooldowns, [
        each for strategy in strategies if strategy is not None for each in strategy.reminders
    ])
    in_force, undated = _plan(own, nights, cooldowns, zeros)
    held = set()
    for night, strategy in zip(reversed(nights), reversed(strategies), strict=True):
        if strategy is None:
            break
        if strategy != own:
            asks = _plan(strategy, nights, cooldowns, zeros)[0].asks
            if asks != in_force.asks:
                break
        held.add(night.report_code)
    return StrategyPlans(
        plans.model_copy(update={"in_force": in_force, "held": frozenset(held)}),
        tuple(
            f"{own.source}, {each.player[0]}'s {each.text!r}: no pull the lab holds casts "
            f"{each.when.zero}, which it counts from" for each in undated
        ),
    )

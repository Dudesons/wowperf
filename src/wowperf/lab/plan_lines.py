# ABOUTME: What became of each line of a plan of raid cooldowns, on every pull that had the time.
# ABOUTME: Pure: the states of a line, its counts, its measures, and what a button is kept for.

from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.domain.season import CooldownAbility
from wowperf.lab.cooldown_moments import (
    LEAST_PULLS,
    NEAR_MS,
    Moment,
    MomentReading,
    Pull,
    Stage,
    State,
    phase_name,
    stage_name,
    standing_at,
)
from wowperf.lab.cooldown_plan import Plan, PlanLine
from wowperf.lab.figures import Badge, clock
from wowperf.lab.measures import Better, Measure, Part, PullKey, Unit
from wowperf.lab.player_rows import Raider

ON_TIME_MS = NEAR_MS
"""A press this close to the moment asked is on time, as one this close to a moment is in it
(design `2026-12-26-lab-cooldown-plan-design.md` section 4.1)."""

CLOSE_MS = 30_000
"""One this close is early or late. Farther, it is another use of the button."""

RARE_PERCENT = 50
"""A line is marked where under this share of the pulls that count pressed it on time, over at
least `LEAST_PULLS` of them."""

PLAN = "plan"
"""The key of a phase's measure, followed by the phase, `plan.1`, and of a line's own, followed by
the name the line gives it, `plan.rallying`."""


class Outcome(StrEnum):
    """What became of a line on one pull, in the order they are tried. The last two are of pulls
    that do not count for it."""

    ON_TIME = "on_time"
    EARLY = "early"
    LATE = "late"
    DEAD = "dead"
    READY = "ready"
    RECHARGING = "recharging"
    ABSENT = "absent"
    OTHER_SPEC = "other_spec"


STANDING = {
    State.DEAD: Outcome.DEAD, State.READY: Outcome.READY, State.RECHARGING: Outcome.RECHARGING,
}

APART = frozenset({Outcome.ABSENT, Outcome.OTHER_SPEC})
"""The pulls whose player was not there, or could not have pressed it."""


class Answer(NamedTuple):
    """What became of a line on one pull. `off_ms` is how far its press was from the moment asked,
    under zero where it came before."""

    outcome: Outcome
    off_ms: int = 0

    @property
    def counts(self) -> bool:
        return self.outcome not in APART


class Doubt(StrEnum):
    """Why a line may have been written wrong. It is said, never refused: a recruit, or a phase
    nobody has seen yet, looks the same."""

    UNKNOWN_PLAYER = "unknown_player"
    SHARED_NAME = "shared_name"
    UNKNOWN_PHASE = "unknown_phase"
    NO_PHASE = "no_phase"


Roster = Mapping[int, Raider]
"""The players of one of our pulls, by actor id."""


class Tally(Frozen):
    """What became of one line over some pulls. `off_ms` holds how far each press was, by
    outcome."""

    times: Mapping[Outcome, int]
    off_ms: Mapping[Outcome, tuple[int, ...]]

    @property
    def on_time(self) -> int:
        return self.times.get(Outcome.ON_TIME, 0)

    @property
    def pulls(self) -> int:
        """How many of them count for the line."""
        return sum(count for outcome, count in self.times.items() if outcome not in APART)

    @property
    def is_rare(self) -> bool:
        return self.pulls >= LEAST_PULLS and 100 * self.on_time < RARE_PERCENT * self.pulls


def tally_of(answers: Iterable[Answer]) -> Tally:
    off_ms: dict[Outcome, list[int]] = defaultdict(list)
    for answer in answers:
        off_ms[answer.outcome].append(answer.off_ms)
    return Tally(
        times={outcome: len(each) for outcome, each in off_ms.items()},
        off_ms={outcome: tuple(each) for outcome, each in off_ms.items()},
    )


class PlanReading(Frozen):
    """A plan against our pulls. `given` is what became of its lines on each pull of the nights
    compared, by their rank in the plan, those the pull had the time for. `unpressed` are the
    lines whose player never pressed the button all night, and `doubts` what each looks wrong
    for."""

    plan: Plan
    given: Mapping[PullKey, Mapping[int, Answer]]
    unpressed: frozenset[int]
    doubts: Mapping[int, tuple[Doubt, ...]]

    @property
    def telling(self) -> tuple[PlanLine, ...]:
        """The lines that say who: all but those whose name two players share."""
        return tuple(
            line for rank, line in enumerate(self.plan.lines)
            if Doubt.SHARED_NAME not in self.doubts.get(rank, ())
        )

    def tally(self, rank: int, night: str) -> Tally:
        """What became of one line on one night."""
        return tally_of(
            given[rank] for (code, _), given in self.given.items()
            if code == night and rank in given
        )


class NightPlan(Frozen):
    """The plans of one night against its pulls: the one it was held to, and the one named after
    it. `held` are the nights that were asked for the same as the first asks."""

    in_force: PlanReading | None = None
    held: frozenset[str] = frozenset()
    following: PlanReading | None = None


NO_PLAN = NightPlan()


class Ask(NamedTuple):
    """A cooldown asked for on one pull: when, from its start, None where it never came to that,
    the pull's players who answer to the name asked, and the cooldown's name."""

    at_ms: int | None
    players: tuple[int, ...]
    cooldown: str


def _asks_at(pull: Pull, line: PlanLine) -> int | None:
    """When a line asks for its button, from the pull's start, or None where it never did: the
    pull never opened the phase, or had left it for the next by then. A line with an hour of the
    pull asks at that hour."""
    if line.pull_ms is not None:
        return line.pull_ms
    stretch = pull.stretches.get(line.stage)
    if stretch is None:
        return None
    has_left = stretch.closed_ms < pull.reach_ms and stretch.lasted_ms <= line.at_ms
    return None if has_left else stretch.opened_ms + line.at_ms


Claim = tuple[int, int]
"""A line that asks for a button: when, from the pull's start, and its rank."""


def _nearest(
    pull: Pull, player: int, ability: CooldownAbility, claims: Sequence[Claim], own: Claim
) -> int | None:
    """How far from the moment asked the line's own press is, the nearest where it has several.
    A press belongs to the nearest of the `claims` on the button, the earlier of two as near."""
    mine = [
        press.at_ms - own[0] for press in pull.presses
        if (press.player, press.ability_id) == (player, ability.ability_id)
        and min(claims, key=lambda claim: (abs(press.at_ms - claim[0]), claim)) == own
    ]
    return min(mine, key=abs, default=None)


def answers_in(pull: Pull, roster: Roster, lines: Sequence[PlanLine]) -> dict[int, Answer]:
    """What became of each line on one pull, by its rank."""
    return answers_to(pull, [
        Ask(
            _asks_at(pull, line),
            tuple(actor for actor, raider in roster.items() if line.is_for(raider)),
            line.cooldown,
        )
        for line in lines
    ])


def answers_to(pull: Pull, asks: Sequence[Ask]) -> dict[int, Answer]:
    """What became of each ask on one pull, by its rank, those the pull had the time for: it was
    not lost too soon after to see the button go. A name that two players of the pull share says
    nothing, and takes no press from an ask that does."""
    found: dict[int, Answer] = {}
    for rank, (at_ms, players, cooldown) in enumerate(asks):
        if at_ms is None or pull.reach_ms <= at_ms + ON_TIME_MS or len(players) > 1:
            continue
        if not players:
            found[rank] = Answer(Outcome.ABSENT)
            continue
        [player] = players
        ability = _button(pull, player, cooldown)
        if ability is None:
            found[rank] = Answer(Outcome.OTHER_SPEC)
            continue
        claims = [
            (other.at_ms, other_rank) for other_rank, other in enumerate(asks)
            if other.at_ms is not None and other.players == players
            and other.cooldown == cooldown
        ]
        off_ms = _nearest(pull, player, ability, claims, (at_ms, rank))
        if off_ms is not None and abs(off_ms) <= ON_TIME_MS:
            found[rank] = Answer(Outcome.ON_TIME, off_ms)
        elif off_ms is not None and abs(off_ms) <= CLOSE_MS:
            found[rank] = Answer(Outcome.EARLY if off_ms < 0 else Outcome.LATE, off_ms)
        else:
            found[rank] = Answer(STANDING[standing_at(pull, at_ms, player, ability)])
    return found


def _button(pull: Pull, player: int, cooldown: str) -> CooldownAbility | None:
    """The cooldown of that name, as the player has it in the pull; None where what they play has
    it not."""
    return next((each for each in pull.held.get(player, ()) if each.name == cooldown), None)


def _is_pressed(pull: Pull, roster: Roster, line: PlanLine) -> bool:
    """Whether the line's player pressed its button at any moment of the pull."""
    for player, raider in roster.items():
        ability = _button(pull, player, line.cooldown) if line.is_for(raider) else None
        if ability is not None and any(
            (press.player, press.ability_id) == (player, ability.ability_id)
            for press in pull.presses
        ):
            return True
    return False


def _doubts(
    line: PlanLine, phases: Collection[int], raiders: Collection[Raider],
    rosters: Iterable[Roster],
) -> tuple[Doubt, ...]:
    found = []
    if not any(line.is_for(raider) for raider in raiders):
        found.append(Doubt.UNKNOWN_PLAYER)
    if any(
        sum(line.is_for(raider) for raider in roster.values()) > 1 for roster in rosters
    ):
        found.append(Doubt.SHARED_NAME)
    if line.stage.phase_id is None and phases:
        found.append(Doubt.NO_PHASE)
    elif line.stage.phase_id is not None and line.stage.phase_id not in phases:
        found.append(Doubt.UNKNOWN_PHASE)
    return tuple(found)


def read_plan_of(
    plan: Plan, night: str, pulls: Sequence[Pull], rosters: Mapping[PullKey, Roster],
    phases: Collection[int], raiders: Collection[Raider],
) -> PlanReading:
    """A plan against `pulls`, ours on every night compared, on the page of `night`. `phases` are
    those any pull the lab holds of the boss has reached, and `raiders` all of ours it holds
    there."""
    tonight = [pull for pull in pulls if pull.key[0] == night]
    doubts = {
        rank: _doubts(line, phases, raiders, rosters.values())
        for rank, line in enumerate(plan.lines)
    }
    return PlanReading(
        plan=plan,
        given={
            pull.key: answers_in(pull, rosters.get(pull.key, {}), plan.lines) for pull in pulls
        },
        unpressed=frozenset(
            rank for rank, line in enumerate(plan.lines)
            if not any(_is_pressed(pull, rosters.get(pull.key, {}), line) for pull in tonight)
        ),
        doubts={rank: each for rank, each in doubts.items() if each},
    )


def plan_key(name: int | str | None) -> str:
    """The key of a phase's measure, or of the one a line names: `plan.1`, `plan.rallying`, or
    `plan` on a boss that names no phase."""
    return PLAN if name is None else f"{PLAN}.{name}"


def _measure(
    key: str, label: str, reading: PlanReading, ranks: Collection[int],
    nights: Collection[str] | None = None,
) -> Measure:
    """The share of `ranks` pressed on time, of those each pull counts for, on `nights`, or on
    every night compared."""
    parts: dict[PullKey, Part] = {}
    for pull, given in reading.given.items():
        asked = [given[rank] for rank in ranks if rank in given and given[rank].counts]
        if asked and (nights is None or pull[0] in nights):
            parts[pull] = Part(
                sum(each.outcome is Outcome.ON_TIME for each in asked), len(asked)
            )
    return Measure(
        key=key, label=label, unit=Unit.PERCENT, better=Better.HIGHER, badge=Badge.DERIVED,
        parts=parts,
    )


def _line_label(line: PlanLine, phases: Mapping[int, str]) -> str:
    """A line as its measure names it: what and when, never whose."""
    label, stage = f"{line.cooldown} à {clock(line.at_ms)}", stage_name(line.stage, phases)
    return f"{label} en {stage}" if stage else label


def _named(
    reading: PlanReading, phases: Mapping[int, str], nights: Collection[str] | None = None
) -> list[Measure]:
    """The measure of each line that asks for one, on `nights`, or on every night compared,
    whatever plan it had."""
    return [
        _measure(plan_key(line.measure), _line_label(line, phases), reading, [rank], nights)
        for rank, line in enumerate(reading.plan.lines) if line.measure is not None
    ]


def plan_measures(
    planned: NightPlan, night: str, phases: Mapping[int, str]
) -> tuple[Measure, ...]:
    """The measures of a night's plans: one per phase of the plan in force, on the nights held to
    it, and one per line of it that names its own, on every night compared. A line of the plan
    named after the night is measured too, so that a note written the same evening may follow it,
    and on this night alone, which is where it starts from: drawn from this night's habits, it
    would read as a gain on the one before. A measure no pull of the night gives a part to is
    none, and leaves its name to a line of the next plan."""

    def on_this_night(measures: Iterable[Measure]) -> list[Measure]:
        return [each for each in measures if any(pull[0] == night for pull in each.parts)]

    found: list[Measure] = []
    if planned.in_force is not None:
        lines = planned.in_force.plan.lines
        for phase_id in sorted({line.stage.phase_id for line in lines}, key=lambda each: each or 0):
            label = "Cooldowns posés à l'heure"
            if phase_id is not None:
                label += f" en {phase_name(phase_id, phases)}"
            ranks = [
                rank for rank, line in enumerate(lines) if line.stage.phase_id == phase_id
            ]
            found.append(
                _measure(plan_key(phase_id), label, planned.in_force, ranks, planned.held)
            )
        found += _named(planned.in_force, phases)
    kept = on_this_night(found)
    if planned.following is not None:
        known = {measure.key for measure in kept}
        kept += on_this_night(
            each for each in _named(planned.following, phases, {night}) if each.key not in known
        )
    return tuple(kept)


def is_in(line: PlanLine, moment: Moment) -> bool:
    """Whether a line asks for its button in a moment, a few seconds either side of it included."""
    return (
        line.stage == moment.stage
        and moment.from_ms - NEAR_MS <= line.at_ms <= moment.to_ms + NEAR_MS
    )


def without_line(
    moments: Iterable[MomentReading], lines: Collection[PlanLine]
) -> list[MomentReading]:
    """The moments of the kills where no line asks for a button."""
    return [each for each in moments if not any(is_in(line, each.moment) for line in lines)]


def kept_for(
    lines: Iterable[PlanLine], opens: Mapping[Stage, int], found: MomentReading, raider: Raider,
    ability: CooldownAbility,
) -> int | None:
    """What the plan keeps a player's button for at a moment, on the page's clock: the first line
    that asks for it after the moment, and before the button would be back had it gone there. None
    where no line does, or where one asks for it in the moment itself."""
    mine = [
        line for line in lines
        if line.cooldown == ability.name and line.is_for(raider)
    ]
    if any(is_in(line, found.moment) for line in mine):
        return None
    ends_ms = found.opens_ms + found.moment.to_ms
    return min(
        (
            at_ms for line in mine if line.stage in opens
            if ends_ms + NEAR_MS
            < (at_ms := opens[line.stage] + line.at_ms)
            < ends_ms + 1_000 * ability.cooldown_seconds
        ),
        default=None,
    )

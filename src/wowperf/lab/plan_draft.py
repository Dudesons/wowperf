# ABOUTME: A first plan of raid cooldowns drawn from what one night's own pulls did, as its file.
# ABOUTME: Pure: habits and what they lack, never a recommendation; the comments are in French.

import json
from collections import Counter, defaultdict
from collections.abc import Iterator, Mapping, Sequence, Set
from statistics import median

from wowperf.domain.base import Frozen
from wowperf.lab.cooldown_moments import (
    LEAST_PULLS,
    MomentReading,
    Pull,
    Stage,
    State,
    stage_name,
)
from wowperf.lab.cooldown_plan import PlanLine
from wowperf.lab.cooldown_rows import NightCooldowns
from wowperf.lab.figures import clock
from wowperf.lab.measures import PullKey
from wowperf.lab.plan_lines import Roster, Tally, answers_in, tally_of, without_line
from wowperf.lab.player_rows import Raider

GROUP_MS = 20_000
"""Presses of one button at most this far apart, from one pull to the next, are one habit (design
`2026-12-26-lab-cooldown-plan-design.md` section 7)."""

KEPT_PERCENT = 50
"""A habit is a line where at least this share of the pulls that count pressed it on time."""


class Habit(Frozen):
    """One button's presses around one moment, as a line, and what the night's pulls made of it."""

    line: PlanLine
    tally: Tally

    @property
    def is_kept(self) -> bool:
        return (
            self.tally.pulls >= LEAST_PULLS
            and 100 * self.tally.on_time >= KEPT_PERCENT * self.tally.pulls
        )


def _groups(times: Sequence[int]) -> Iterator[list[int]]:
    """The moments cut where two that follow are too far apart."""
    group: list[int] = []
    for at_ms in sorted(times):
        if group and at_ms - group[-1] > GROUP_MS:
            yield group
            group = []
        group.append(at_ms)
    if group:
        yield group


def _called(raiders: Set[Raider]) -> dict[Raider, str]:
    """Each player of the night by the name a plan gives them: with their server where another
    shares their name."""
    names = Counter(raider.name.casefold() for raider in raiders)
    return {
        raider: raider.name if names[raider.name.casefold()] == 1 else raider.label
        for raider in raiders
    }


def habits_of(
    pulls: Sequence[Pull], rosters: Mapping[PullKey, Roster], names: Mapping[int, str]
) -> list[Habit]:
    """The habits of one night's `pulls`, by phase then by time. `names` are the cooldowns', by
    id. Each is judged as a plan that would ask for it alone."""
    called = _called({raider for pull in pulls for raider in rosters[pull.key].values()})
    pressed: dict[tuple[Stage, str, str], list[int]] = defaultdict(list)
    for pull in pulls:
        for stage, stretch in pull.stretches.items():
            for press in stretch.presses:
                player = called[rosters[pull.key][press.player]]
                pressed[stage, player, names[press.ability_id]].append(press.at_ms)
    found = []
    for (stage, player, cooldown), times in pressed.items():
        for group in _groups(times):
            line = PlanLine(
                stage=stage, at_ms=1_000 * round(median(group) / 1_000), player=player,
                cooldown=cooldown,
            )
            answers = [answers_in(pull, rosters[pull.key], [line]).get(0) for pull in pulls]
            found.append(
                Habit(line=line, tally=tally_of(each for each in answers if each is not None))
            )
    return sorted(
        found,
        key=lambda habit: (
            habit.line.stage.phase_id or 0, habit.line.stage.turn, habit.line.at_ms,
            habit.line.player, habit.line.cooldown,
        ),
    )


def _stage(stage: Stage, phases: Mapping[int, str]) -> str:
    """A stage before what happens in it, "P1, ", or nothing on a boss that names no phase."""
    name = stage_name(stage, phases)
    return f"{name}, " if name else ""


def _on_time(tally: Tally) -> str:
    some = "s" if tally.on_time > 1 else ""
    return f"à l'heure dans {tally.on_time} pull{some} sur {tally.pulls}"


def _written(habit: Habit, phases: Mapping[int, str]) -> Iterator[str]:
    """A habit as a line of the file. A TOML string is written as JSON writes it."""
    line = habit.line
    yield ""
    yield f"[[line]]  # {_stage(line.stage, phases)}{_on_time(habit.tally)}"
    if line.stage.phase_id is not None:
        yield f"phase = {line.stage.phase_id}"
    if line.stage.turn > 1:
        yield f"visit = {line.stage.turn}"
    yield f'at = "{clock(line.at_ms)}"'
    yield f"player = {json.dumps(line.player, ensure_ascii=False)}"
    yield f"cooldown = {json.dumps(line.cooldown, ensure_ascii=False)}"


def _lacks(habit: Habit) -> str:
    """What a habit has too little of to be a line."""
    pulls = habit.tally.pulls
    if pulls < LEAST_PULLS:
        return f"{pulls} pull{'s' if pulls > 1 else ''} pour en juger, il en faut {LEAST_PULLS}"
    return _on_time(habit.tally)


def _ready(found: MomentReading, night: NightCooldowns) -> str:
    """Our buttons that were ready as the moment opened in at least half of the pulls, the most
    often first."""
    raiders = {actor: Raider(*player) for actor, player in night.players.items()}
    called = _called(set(raiders.values()))
    counts = [
        (states.get(State.READY, 0), night.names[ability_id], called[raiders[player]])
        for (player, ability_id), states in found.states.items()
    ]
    often = sorted(
        (each for each in counts if 2 * each[0] >= found.pulls),
        key=lambda each: (-each[0], each[1], each[2]),
    )
    return ", ".join(f"{cooldown} de {player} ({count})" for count, cooldown, player in often)


def draft_text(
    habits: Sequence[Habit], night: NightCooldowns, phases: Mapping[int, str]
) -> str:
    """The file of a first plan: a line for each habit that is kept, and as comments the others
    and the moments the kills near us cover where none of these lines asks for anything."""
    kept = [habit for habit in habits if habit.is_kept]
    start = "de l'ouverture de la phase" if phases else "du début du pull"
    lines = [
        f"# Plan de cooldowns de raid, tiré de ce que le raid a fait le {night.night.label}.",
        "# Une habitude n'est pas un conseil : à corriger, puis à valider par le raid leader.",
        '# "draft" : il ne demande rien à personne. "validated" : il vaut dès la soirée suivante.',
        f"# « at » part {start}, comme toutes les heures de ce fichier.",
        'status = "draft"',
    ]
    for habit in kept:
        lines += _written(habit, phases)
    loose = [habit for habit in habits if not habit.is_kept]
    if loose:
        lines += ["", "# Pressés aussi, mais pas assez régulièrement pour une ligne :"]
        lines += [
            f"# {_stage(each.line.stage, phases)}{clock(each.line.at_ms)}, {each.line.cooldown} "
            f"de {each.line.player} : {_lacks(each)}"
            for each in loose
        ]
    bare = without_line(night.reading.moments, [habit.line for habit in kept])
    if bare:
        lines += ["", "# Les moments que les kills proches couvrent, sans aucune de ces lignes :"]
        for each in bare:
            moment, ready = each.moment, _ready(each, night)
            when = f"{clock(moment.from_ms)} à {clock(moment.to_ms)}"
            lines.append(
                f"# {_stage(moment.stage, phases)}{when} : {round(each.kills_share)} % des kills, "
                f"{each.covered} de nos {each.pulls} pulls"
            )
            if ready:
                lines.append(f"#   prêts dans la moitié de ces pulls ou plus : {ready}")
    return "\n".join(lines) + "\n"

# ABOUTME: A strategy's reminders: which ask for a cooldown the lab lists, and what became of each.
# ABOUTME: Pure. They are judged by a plan's own rule, and can stand in for the plan itself.

from collections.abc import Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.domain.season import CooldownAbility, Defensives, Externals
from wowperf.lab.cooldown_moments import Pull, Stage
from wowperf.lab.cooldown_plan import PlanLine
from wowperf.lab.plan_lines import Answer, Ask, Roster, answers_to
from wowperf.lab.raid_cooldowns import Held, RaidCooldowns
from wowperf.lab.strat import Reminder
from wowperf.lab.strat_moments import called, hour_of


class Unread(StrEnum):
    """Why a reminder is not judged, in the order the reasons are tried."""

    NO_SPELL = "no_spell"
    NO_PLAYER = "no_player"
    UNLISTED = "unlisted"


class Asked(NamedTuple):
    """A reminder that asks one player for a cooldown the lab lists, by its name and its id."""

    reminder: Reminder
    ability_id: int
    cooldown: str


class Reminders(Frozen):
    """A strategy's reminders, sorted: those that can be judged, and why each other cannot."""

    asked: tuple[Asked, ...] = ()
    unread: tuple[tuple[Reminder, Unread], ...] = ()


class Buttons(Frozen):
    """Every cooldown the project lists: who holds which, and the id each is known by. `own_id`
    gives a press logged under another of a cooldown's ids the one it is listed by."""

    held: RaidCooldowns
    own_id: Mapping[int, int]
    names: Mapping[int, str]


def every_button(
    raid: RaidCooldowns, externals: Externals, defensives: Defensives, more: Held = (),
    everyone: tuple[CooldownAbility, ...] = (),
) -> Buttons:
    """The raid's cooldowns, the externals, the players' own and `more` as one list, and
    `everyone`'s given to each specialisation of it. One a specialisation has in two lists is of
    the first, as in the view `listed_cooldowns`. A cooldown the log gives under several ids is
    held once for each, so that every press of it is read."""
    held: dict[str, dict[int, CooldownAbility]] = {}
    own_id: dict[int, int] = {}
    listed = (*raid.entries, *externals.entries, *defensives.entries, *more)
    shared = tuple((key, everyone) for key in dict(listed))
    for key, abilities in (*listed, *shared):
        mine = held.setdefault(key, {})
        for ability in abilities:
            for cast_id in getattr(ability, "cast_ids", (ability.ability_id,)):
                own_id.setdefault(cast_id, ability.ability_id)
                mine.setdefault(cast_id, CooldownAbility(
                    ability_id=cast_id, name=ability.name,
                    cooldown_seconds=ability.cooldown_seconds, charges=ability.charges,
                ))
    return Buttons(
        held=RaidCooldowns(
            entries=tuple((key, tuple(mine.values())) for key, mine in sorted(held.items())),
            reduces=raid.reduces,
        ),
        own_id=own_id,
        names={
            cast_id: ability.name for mine in held.values() for cast_id, ability in mine.items()
        },
    )


def under_own_ids(pull: Pull, buttons: Buttons) -> Pull:
    """A pull whose presses carry the id their cooldown is listed by, each cooldown held once."""
    return pull.model_copy(update={
        "presses": tuple(
            press._replace(ability_id=buttons.own_id[press.ability_id]) for press in pull.presses
        ),
        "held": {
            player: tuple(
                each for each in abilities if buttons.own_id[each.ability_id] == each.ability_id
            )
            for player, abilities in pull.held.items()
        },
    })


def sorted_out(reminders: Iterable[Reminder], buttons: Buttons) -> Reminders:
    """Which reminders ask one player for a cooldown the lab lists."""
    asked: list[Asked] = []
    unread: list[tuple[Reminder, Unread]] = []
    for each in reminders:
        if each.spell is None:
            unread.append((each, Unread.NO_SPELL))
        elif not each.player:
            unread.append((each, Unread.NO_PLAYER))
        elif each.spell not in buttons.names:
            unread.append((each, Unread.UNLISTED))
        else:
            asked.append(Asked(each, buttons.own_id[each.spell], buttons.names[each.spell]))
    return Reminders(asked=tuple(asked), unread=tuple(unread))


def answers_on(
    pull: Pull, roster: Roster, zeros: Mapping[int, int], asked: Sequence[Asked]
) -> dict[int, Answer]:
    """What became of each reminder on one pull, by its rank, those the pull had the time for."""
    return answers_to(pull, [
        Ask(
            hour_of(each.reminder.when, zeros), tuple(called(each.reminder.player, roster)),
            each.cooldown,
        )
        for each in asked
    ])


def lines_of(
    reminders: Iterable[Reminder], names: Mapping[int, str], opens: Mapping[Stage, int],
    zeros: Mapping[int, int],
) -> tuple[tuple[PlanLine, ...], tuple[Reminder, ...]]:
    """The reminders for a raid cooldown, those `names` gives, as a plan's lines, and those of
    them no line can stand for: their zero is on no pull. `opens` is when each stage opens and
    `zeros` when each zero falls, over the pulls read, so that a line reads its hour from the
    opening of the stage that hour falls in, the last named of those that open together. One
    counted from the pull keeps that hour too, which is when the note shows it."""
    stages = sorted(
        ((at_ms, stage) for stage, at_ms in opens.items()),
        key=lambda known: (known[0], known[1].phase_id is not None, str(known[1])),
    )
    lines: list[PlanLine] = []
    undated: list[Reminder] = []
    for each in reminders:
        if each.spell is None or not each.player or each.spell not in names:
            continue
        hour = hour_of(each.when, zeros)
        if hour is None:
            undated.append(each)
            continue
        opened_ms, stage = next(
            (known for known in reversed(stages) if known[0] <= hour), (0, Stage(None))
        )
        first, *others = each.player
        line = PlanLine(
            stage=stage, at_ms=hour - opened_ms, player=first, others=tuple(others),
            cooldown=names[each.spell], pull_ms=hour if each.when.zero is None else None,
        )
        if line.asks not in {known.asks for known in lines}:
            lines.append(line)
    return tuple(lines), tuple(undated)


def zeros_of(reminders: Iterable[Reminder]) -> Collection[int]:
    """The enemies' spells the reminders count from."""
    return {each.when.zero for each in reminders if each.when.zero is not None}

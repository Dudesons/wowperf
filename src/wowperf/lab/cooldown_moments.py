# ABOUTME: The moments the kills answer with a raid cooldown, and what our pulls do at each of them.
# ABOUTME: Pure: where a moment is, who covers it, what each of ours was doing, and the measure.

from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from statistics import median
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.domain.season import CooldownAbility
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, Part, PullKey, Unit

SECOND_MS = 1_000

NEAR_MS = 5_000
"""A press this close to a second answers it, and this close to a moment is in it (design
`2026-12-26-lab-raid-cooldowns-design.md` section 4.1)."""

ANSWERED_PERCENT = 40
"""A second is answered when this share of the kills still in the phase press near it."""

JOIN_MS = 8_000
"""Answered seconds at most this far apart are one moment."""

MOST_PERCENT = 50
"""A moment is one most kills share: at least this share of those near us reached its phase, of
those as many are still in it, and as many press in the moment."""

LEAST_PULLS = 5
"""A moment is marked where at least this many of our pulls reached it."""

BARE_PERCENT = 50
"""And where the share of them that covers it is under this share of the kills'."""

BAR_MS = 5_000
"""How long one bar of the time line lasts."""

BAR_PULLS = 3
"""A bar needs this many pulls still in the phase as it opens."""

COVERED = "covered"
"""The key of the measure, followed by its phase: `covered.1`."""


class Stage(NamedTuple):
    """A phase, and the how many-th time the pull is in it: a pull may come back to one, and its
    clock starts afresh. A boss that names no phase has one stage, the whole pull."""

    phase_id: int | None
    turn: int = 1


def phase_name(phase_id: int, phases: Mapping[int, str]) -> str:
    """A phase as the raid calls it."""
    return phases.get(phase_id, "phase inconnue")


def stage_name(stage: Stage, phases: Mapping[int, str]) -> str:
    """A stage as the raid calls it, "P1" or "P1, 2e passage", and "" on a boss that names no
    phase."""
    if stage.phase_id is None:
        return ""
    name = phase_name(stage.phase_id, phases)
    return name if stage.turn == 1 else f"{name}, {stage.turn}e passage"


class Press(NamedTuple):
    """One raid cooldown pressed."""

    at_ms: int
    player: int
    ability_id: int


class Stretch(NamedTuple):
    """A pull's time in one stage, up to its loss, from the pull's start. The `presses` in it are
    timed from its opening."""

    opened_ms: int
    closed_ms: int
    presses: tuple[Press, ...]

    @property
    def lasted_ms(self) -> int:
        return self.closed_ms - self.opened_ms


class Absence(NamedTuple):
    """A time a player was dead: until their first cast after it, or None where there is none."""

    from_ms: int
    until_ms: int | None


class Pull(Frozen):
    """One pull, ours or a kill, up to its loss. `presses` are in time order from the pull's
    start. `held` and `absences` are read for our own players alone."""

    key: PullKey
    reach_ms: int
    stretches: Mapping[Stage, Stretch]
    presses: tuple[Press, ...]
    held: Mapping[int, tuple[CooldownAbility, ...]] = {}
    absences: Mapping[int, tuple[Absence, ...]] = {}


class Moment(NamedTuple):
    """Where most kills press, from the opening of its stage."""

    stage: Stage
    from_ms: int
    to_ms: int


class State(StrEnum):
    """What one cooldown was doing at a moment, in the order the states are tried."""

    PRESSED = "pressed"
    DEAD = "dead"
    READY = "ready"
    RECHARGING = "recharging"


class Spent(NamedTuple):
    """What a pull spends at a moment, on average: every cooldown, and those that reduce damage."""

    presses: float
    reducing: float


class Bar(NamedTuple):
    """What was pressed in a few seconds of a stage: how often each cooldown was, over the pulls
    still in it."""

    from_ms: int
    pulls: int
    pressed: Mapping[int, int]


class Chart(Frozen):
    """One stage's time line, `length_ms` long. `opens_ms` is the median moment it opens, over the
    kills near us, or over our own pulls where no kill reached it."""

    stage: Stage
    opens_ms: int
    length_ms: int
    kills: tuple[Bar, ...]
    ours: tuple[Bar, ...]


class MomentReading(Frozen):
    """One moment on one night of ours. `covered` of the `pulls` that reached it pressed in it.
    Every figure of the kills is read at the moments those pulls were lost: `kills_share` and
    `kills_press`, by cooldown, are in percent of the kills that reached its phase. `states`
    counts the pulls each of our cooldowns was in each state at, by player and ability."""

    moment: Moment
    opens_ms: int
    pulls: int
    covered: int
    spent: Spent
    kills_share: float
    kills_spent: Spent
    kills_press: Mapping[int, float]
    is_bare: bool
    states: Mapping[tuple[int, int], Mapping[State, int]]


class Reading(Frozen):
    """The raid's cooldowns on one night. `later` counts the moments of the kills that none of its
    pulls reached, and `pressed` how often each of our cooldowns was pressed all night. `opens`
    is when each stage opens on the page's clock, those that a kill near us or a pull of the
    night reached."""

    moments: tuple[MomentReading, ...]
    later: int
    charts: tuple[Chart, ...]
    pressed: Mapping[tuple[int, int], int]
    measures: tuple[Measure, ...]
    opens: Mapping[Stage, int]


def stretches_of(
    openings: Sequence[tuple[int, int]], reach_ms: int, presses: Sequence[Press]
) -> dict[Stage, Stretch]:
    """A pull cut at its phases' `openings`, each a phase and when it opened, in time order. One
    that opened no earlier than the loss is none, so a pull lost before any opened reached no
    phase and has no stretch. A pull with no phase is one stretch."""
    opened: list[tuple[Stage, int]] = []
    turns: Counter[int] = Counter()
    for phase_id, at_ms in openings:
        if at_ms < reach_ms:
            turns[phase_id] += 1
            opened.append((Stage(phase_id, turns[phase_id]), at_ms))
    if not openings:
        opened = [(Stage(None), 0)]
    if not opened:
        return {}
    closings = [at_ms for _, at_ms in opened[1:]] + [reach_ms]
    return {
        stage: Stretch(
            opened_ms, closed_ms,
            tuple(
                press._replace(at_ms=press.at_ms - opened_ms)
                for press in presses if opened_ms <= press.at_ms < closed_ms
            ),
        )
        for (stage, opened_ms), closed_ms in zip(opened, closings, strict=True)
    }


def _in_order(pulls: Iterable[Pull]) -> dict[Stage, list[Pull]]:
    """The pulls that reached each stage, the stages by the median moment they open."""
    found: dict[Stage, list[Pull]] = defaultdict(list)
    for pull in pulls:
        for stage in pull.stretches:
            found[stage].append(pull)
    return dict(sorted(found.items(), key=lambda each: (_opens(each[1], each[0]), str(each[0]))))


def _opens(pulls: Sequence[Pull], stage: Stage) -> int:
    return round(median(pull.stretches[stage].opened_ms for pull in pulls))


def openings_of(pulls: Sequence[Pull]) -> dict[Stage, int]:
    """When each stage opens, in the median pull of those that reached it."""
    return {stage: _opens(there, stage) for stage, there in _in_order(pulls).items()}


def _openings(tonight: Sequence[Pull], kills: Sequence[Pull]) -> dict[Stage, int]:
    """When each stage opens: over the kills near us, or over our own pulls where no kill
    reached it."""
    return {**openings_of(tonight), **openings_of(kills)}


def _is_most(part: int, whole: int) -> bool:
    return 100 * part >= MOST_PERCENT * whole


def _answered(kills: Sequence[Stretch]) -> list[int]:
    """The moments of a stage, a second apart, that enough of the kills still in it press near."""
    found = []
    for at_ms in range(0, max(kill.lasted_ms for kill in kills) + 1, SECOND_MS):
        still = [kill for kill in kills if kill.lasted_ms >= at_ms]
        if not _is_most(len(still), len(kills)):
            break
        near = sum(
            any(abs(press.at_ms - at_ms) <= NEAR_MS for press in kill.presses) for kill in still
        )
        if 100 * near >= ANSWERED_PERCENT * len(still):
            found.append(at_ms)
    return found


def presses_in(stretch: Stretch, moment: Moment, until_ms: int | None = None) -> list[Press]:
    """What was pressed in a moment, a few seconds either side of it included, before `until_ms`
    into its stage."""
    return [
        press for press in stretch.presses
        if moment.from_ms - NEAR_MS <= press.at_ms <= moment.to_ms + NEAR_MS
        and (until_ms is None or press.at_ms < until_ms)
    ]


def moments_of(kills: Sequence[Pull]) -> list[Moment]:
    """The moments most of the kills answer with a raid cooldown, in the order of the fight."""
    found = []
    for stage, reached in _in_order(kills).items():
        if not _is_most(len(reached), len(kills)):
            continue
        stretches = [kill.stretches[stage] for kill in reached]
        runs: list[list[int]] = []
        for at_ms in _answered(stretches):
            if runs and at_ms - runs[-1][-1] <= JOIN_MS:
                runs[-1].append(at_ms)
            else:
                runs.append([at_ms])
        for run in runs:
            moment = Moment(stage, run[0], run[-1])
            if _is_most(sum(bool(presses_in(each, moment)) for each in stretches), len(stretches)):
                found.append(moment)
    return found


class Answer(NamedTuple):
    """How a group of kills answers a moment: of the `kills` that reached its stage, those
    `answering` with a raid cooldown, and those pressing each one."""

    kills: int
    answering: int
    pressing: Mapping[int, int]


def _answer(pressed: Collection[Sequence[Press]]) -> Answer:
    """The answer of the kills whose presses in a moment are `pressed`, one list for each."""
    return Answer(
        kills=len(pressed), answering=sum(map(bool, pressed)),
        pressing=Counter(
            ability_id for each in pressed for ability_id in {press.ability_id for press in each}
        ),
    )


def answer_of(kills: Sequence[Pull], moment: Moment) -> Answer:
    return _answer([
        presses_in(kill.stretches[moment.stage], moment)
        for kill in kills if moment.stage in kill.stretches
    ])


def reached(pull: Pull, moment: Moment) -> bool:
    """Whether a pull was still going, in the moment's stage, as the moment opened."""
    stretch = pull.stretches.get(moment.stage)
    return stretch is not None and stretch.lasted_ms > moment.from_ms


def lost_after(pull: Pull, moment: Moment) -> int:
    """How long after its stage opened a pull was lost, which may be in a later one."""
    return pull.reach_ms - pull.stretches[moment.stage].opened_ms


def standing_at(pull: Pull, at_ms: int, player: int, ability: CooldownAbility) -> State:
    """What a player's cooldown was doing at an instant of the pull, any press of it aside: dead
    with them, ready or recharging. One not pressed yet in the pull is ready: the game gives
    these cooldowns back between two pulls (design section 4.3), which is measured for those of
    the season's length and more (`data/season.toml`, `[raid]`) and supposed for a shorter one."""
    if any(
        out.from_ms <= at_ms and (out.until_ms is None or out.until_ms > at_ms)
        for out in pull.absences.get(player, ())
    ):
        return State.DEAD
    recent = [
        press for press in pull.presses
        if (press.player, press.ability_id) == (player, ability.ability_id)
        and at_ms - 1_000 * ability.cooldown_seconds < press.at_ms <= at_ms
    ]
    return State.READY if len(recent) < ability.charges else State.RECHARGING


def state_of(pull: Pull, moment: Moment, player: int, ability: CooldownAbility) -> State:
    """What a player's cooldown was doing at a moment: pressed in it, or else what it was as the
    moment opened."""
    stretch = pull.stretches[moment.stage]
    if any(
        (press.player, press.ability_id) == (player, ability.ability_id)
        for press in presses_in(stretch, moment)
    ):
        return State.PRESSED
    return standing_at(pull, stretch.opened_ms + moment.from_ms, player, ability)


def _spent(pressed: Collection[Sequence[Press]], reduces: Collection[int]) -> Spent:
    return Spent(
        presses=sum(map(len, pressed)) / len(pressed),
        reducing=sum(
            press.ability_id in reduces for each in pressed for press in each
        ) / len(pressed),
    )


class _AtOurLosses(NamedTuple):
    """What each kill that reached a moment's stage had pressed in it as each of our pulls was
    lost, those of our pulls that reached the moment."""

    by_kill: Mapping[PullKey, Sequence[Sequence[Press]]]

    @property
    def every(self) -> list[Sequence[Press]]:
        return [pressed for each in self.by_kill.values() for pressed in each]


def _at_our_losses(
    moment: Moment, ours: Sequence[Pull], kills: Sequence[Pull]
) -> _AtOurLosses:
    losses = [lost_after(pull, moment) for pull in ours]
    return _AtOurLosses({
        kill.key: [presses_in(kill.stretches[moment.stage], moment, loss) for loss in losses]
        for kill in kills if moment.stage in kill.stretches
    })


def _read_moment(
    moment: Moment, ours: Sequence[Pull], theirs: _AtOurLosses, opens_ms: int,
    owned: Collection[tuple[int, int]], reduces: Collection[int],
) -> MomentReading:
    """`ours` are the night's pulls that reached the moment, at least one."""
    pressed = [presses_in(pull.stretches[moment.stage], moment) for pull in ours]
    covered = sum(map(bool, pressed))
    every = theirs.every
    answer = _answer(every)
    share = 100 * answer.answering / answer.kills
    states: dict[tuple[int, int], Counter[State]] = defaultdict(Counter)
    for pull in ours:
        for player, abilities in pull.held.items():
            for ability in abilities:
                if (player, ability.ability_id) in owned:
                    states[player, ability.ability_id][
                        state_of(pull, moment, player, ability)
                    ] += 1
    return MomentReading(
        moment=moment, opens_ms=opens_ms, pulls=len(ours), covered=covered,
        spent=_spent(pressed, reduces),
        kills_share=share, kills_spent=_spent(every, reduces),
        kills_press={
            ability_id: 100 * times / answer.kills
            for ability_id, times in answer.pressing.items()
        },
        is_bare=(
            len(ours) >= LEAST_PULLS
            and 100 * covered * answer.kills < BARE_PERCENT * answer.answering * len(ours)
        ),
        states=states,
    )


def _bars(pulls: Sequence[Pull], stage: Stage) -> list[Bar]:
    """A stage's bars, up to the last with enough pulls still in it."""
    stretches = [pull.stretches[stage] for pull in pulls if stage in pull.stretches]
    found = []
    for from_ms in range(0, max((each.lasted_ms for each in stretches), default=0), BAR_MS):
        still = [each for each in stretches if each.lasted_ms > from_ms]
        if len(still) < BAR_PULLS:
            break
        found.append(
            Bar(
                from_ms, len(still),
                Counter(
                    press.ability_id for each in still for press in each.presses
                    if from_ms <= press.at_ms < from_ms + BAR_MS
                ),
            )
        )
    return found


def _charts(
    tonight: Sequence[Pull], kills: Sequence[Pull], moments: Sequence[Moment],
    opens: Mapping[Stage, int],
) -> list[Chart]:
    """A time line for each stage enough of our pulls reached, or one of them reached a moment of.
    It ends with our own bars, or with the last of those moments."""
    found = []
    for stage in _in_order(tonight):
        ours = _bars(tonight, stage)
        ends = [
            *(bar.from_ms + BAR_MS for bar in ours),
            *(moment.to_ms + NEAR_MS for moment in moments if moment.stage == stage),
        ]
        if not ends:
            continue
        length_ms = -(-max(ends) // BAR_MS) * BAR_MS
        found.append(
            Chart(
                stage=stage, opens_ms=opens[stage], length_ms=length_ms,
                kills=tuple(bar for bar in _bars(kills, stage) if bar.from_ms < length_ms),
                ours=tuple(ours),
            )
        )
    return found


def covered_key(phase_id: int | None) -> str:
    """The key of a phase's measure: `covered.1`, or `covered` on a boss that names no phase."""
    return COVERED if phase_id is None else f"{COVERED}.{phase_id}"


def _measure(
    phase_id: int | None, name: str | None, moments: Sequence[Moment], ours: Sequence[Pull],
    theirs: Mapping[Moment, _AtOurLosses],
) -> Measure:
    """The share of a phase's moments that our pulls cover, of those each reached, on every night
    compared; the kills are asked as many times as tonight's pulls were."""
    parts: dict[PullKey, Part] = {}
    for pull in ours:
        met = [moment for moment in moments if reached(pull, moment)]
        if met:
            parts[pull.key] = Part(
                sum(bool(presses_in(pull.stretches[each.stage], each)) for each in met), len(met)
            )
    asked: dict[PullKey, list[Sequence[Press]]] = defaultdict(list)
    for moment in moments:
        for key, pressed in theirs[moment].by_kill.items():
            asked[key] += pressed
    parts |= {key: Part(sum(map(bool, pressed)), len(pressed)) for key, pressed in asked.items()}
    return Measure(
        key=covered_key(phase_id),
        label="Moments couverts" if phase_id is None else f"Moments couverts en {name}",
        unit=Unit.PERCENT, better=Better.HIGHER, badge=Badge.DERIVED, parts=parts,
        against_kills=True,
    )


def read_cooldowns_of(
    ours: Sequence[Pull], night: str, kills: Sequence[Pull], reduces: Collection[int],
    phases: Mapping[int, str],
) -> Reading:
    """The raid's cooldowns on `night`, one of our reports, beside the kills near it. `ours` are
    the pulls of every night compared, `reduces` the cooldowns that reduce damage, and `phases`
    what the raid calls each phase. Every night is read at the moments found beside this one."""
    tonight = [pull for pull in ours if pull.key[0] == night]
    pressed = Counter(
        (press.player, press.ability_id) for pull in tonight for press in pull.presses
    )
    every = moments_of(kills)
    moments = [each for each in every if any(reached(pull, each) for pull in tonight)]
    there = {each: [pull for pull in tonight if reached(pull, each)] for each in moments}
    theirs = {each: _at_our_losses(each, there[each], kills) for each in moments}
    opens = _openings(tonight, kills)
    phase_ids = dict.fromkeys(each.stage.phase_id for each in moments)
    return Reading(
        moments=tuple(
            _read_moment(
                each, there[each], theirs[each], opens[each.stage], pressed, reduces,
            )
            for each in moments
        ),
        later=len(every) - len(moments),
        charts=tuple(_charts(tonight, kills, moments, opens)),
        pressed=pressed,
        measures=tuple(
            _measure(
                phase_id, None if phase_id is None else phase_name(phase_id, phases),
                [each for each in moments if each.stage.phase_id == phase_id], ours, theirs,
            )
            for phase_id in phase_ids
        ),
        opens=opens,
    )

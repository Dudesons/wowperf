# ABOUTME: The measures every boss has: the loss, the first death, the phases, its life, what kills.
# ABOUTME: Pure, over rows cut at each pull's loss, ours and the kills' alike; no boss is known.

from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Sequence

from wowperf.domain.base import Frozen
from wowperf.lab.figures import Badge
from wowperf.lab.kill_cut import cut_at
from wowperf.lab.measures import Better, Measure, MeasuredAbility, Part, PullKey, Unit
from wowperf.lab.reach import Outcome

ABILITY_DEATHS = 5
"""An ability is measured in a phase where it killed at least this often over the two nights
compared (design `2026-12-22-lab-any-boss-design.md` section 6)."""

ABILITY_ROWS = 6
"""How many of those are kept, the most frequent; one tied with the last kept is kept too."""

Killer = tuple[int | None, int]
"""An ability that killed, by the phase it killed in, None on a boss that names no phase."""


class PullFacts(Frozen):
    """One pull, and how far it got, as the `boss_pulls` view reads it."""

    report_code: str
    fight_id: int
    outcome: Outcome
    reach_ms: int


class PhaseFacts(Frozen):
    """The time one pull spent in one phase by its loss, from `phase_time`."""

    report_code: str
    fight_id: int
    phase_id: int
    is_intermission: bool
    spent_ms: int


class DeathFacts(Frozen):
    """One death counted by its pull's loss and the phase it came in, from `phase_deaths`.
    `in_phase_ms` is how far into that phase it came, or into the pull where it has none."""

    report_code: str
    fight_id: int
    death_order: int
    at_ms: int
    phase_id: int | None
    in_phase_ms: int
    ability_id: int | None
    ability: str | None
    own_ready: bool


class LifeFacts(Frozen):
    """The boss's life left when one pull opened one phase, in percent (`boss_life.py`)."""

    report_code: str
    fight_id: int
    phase_id: int
    left: float


class BaseRows(Frozen):
    """What the base measures read: the pulls of our nights and of the kills beside them."""

    pulls: tuple[PullFacts, ...] = ()
    phases: tuple[PhaseFacts, ...] = ()
    deaths: tuple[DeathFacts, ...] = ()
    lives: tuple[LifeFacts, ...] = ()


def _key(row: PullFacts | PhaseFacts | DeathFacts | LifeFacts) -> PullKey:
    return row.report_code, row.fight_id


def phase_names(phases: Iterable[PhaseFacts]) -> dict[int, str]:
    """Each phase as the raid calls it: P1, P2 and on, counting past the intermissions,
    numbered only where there are several."""
    kinds = dict(sorted({phase.phase_id: phase.is_intermission for phase in phases}.items()))
    breaks = [phase_id for phase_id, is_break in kinds.items() if is_break]
    stages = [phase_id for phase_id, is_break in kinds.items() if not is_break]
    names = {phase_id: f"P{rank}" for rank, phase_id in enumerate(stages, start=1)}
    for rank, phase_id in enumerate(breaks, start=1):
        names[phase_id] = "intermission" if len(breaks) == 1 else f"intermission {rank}"
    return names


def death_key(phase_id: int | None, ability_id: int) -> str:
    """A killing ability's measure: `death.2.1317955`, or with no phase `death.1317955`."""
    return f"death.{ability_id}" if phase_id is None else f"death.{phase_id}.{ability_id}"


def _pull_measures(rows: BaseRows) -> list[Measure]:
    deaths: dict[PullKey, list[DeathFacts]] = {}
    for death in rows.deaths:
        deaths.setdefault(_key(death), []).append(death)
    return [
        Measure(
            key="pull.loss", label="Moment de la perte", unit=Unit.CLOCK,
            better=Better.HIGHER, badge=Badge.DERIVED,
            parts={
                _key(pull): Part(pull.reach_ms)
                for pull in rows.pulls
                if pull.outcome is Outcome.LOST
            },
        ),
        Measure(
            key="death.first", label="Première mort", unit=Unit.CLOCK,
            better=Better.HIGHER, badge=Badge.MEASURED,
            parts={_key(d): Part(d.at_ms) for d in rows.deaths if d.death_order == 1},
            against_kills=True,
        ),
        Measure(
            key="death.own_ready", label="Morts avec un défensif prêt et non pressé",
            unit=Unit.PERCENT, better=Better.LOWER, badge=Badge.INFERRED,
            parts={
                pull: Part(sum(death.own_ready for death in found), len(found))
                for pull, found in deaths.items()
            },
        ),
    ]


def _phase_measures(
    rows: BaseRows, ours: Collection[PullKey], compared: Collection[PullKey]
) -> list[Measure]:
    """Each phase past the first that a pull of ours reached: how many did, and how long we
    lived in it.

    The time is no longer measured once half of the pulls of the nights compared that reached
    the phase got past it: its median is then the phase's own length, and a longer one is no
    better."""
    names = phase_names(rows.phases)
    spent = {(_key(phase), phase.phase_id): phase.spent_ms for phase in rows.phases}
    pulls = [pull for pull in rows.pulls if _key(pull) in ours]
    killed = {_key(pull) for pull in pulls if pull.outcome is Outcome.KILL}
    reached = {
        phase_id: {pull for pull, found in spent if found == phase_id and pull in ours}
        for phase_id in names
    }
    measures = []
    for phase_id in sorted(names)[1:]:
        if not reached[phase_id]:
            continue
        past = killed.union(*(reached[later] for later in names if later > phase_id))
        judged = reached[phase_id] & set(compared)
        name = names[phase_id]
        measures.append(
            Measure(
                key=f"phase.{phase_id}.reached", label=f"Pulls arrivés en {name}",
                unit=Unit.PERCENT, better=Better.HIGHER, badge=Badge.DERIVED,
                parts={
                    _key(pull): Part(_key(pull) in reached[phase_id]) for pull in pulls
                },
            )
        )
        if not judged or 2 * len(judged & past) < len(judged):
            measures.append(
                Measure(
                    key=f"phase.{phase_id}.time", label=f"Temps tenu en {name}",
                    unit=Unit.CLOCK, better=Better.HIGHER, badge=Badge.DERIVED,
                    parts={
                        pull: Part(spent[pull, phase_id]) for pull in reached[phase_id]
                    },
                )
            )
    return measures


def _life_measures(rows: BaseRows, ours: Collection[PullKey]) -> list[Measure]:
    """The boss's life when each phase past the first opened, where a pull of ours opened it.
    A pull whose life could not be read has none."""
    names = phase_names(rows.phases)
    lives: dict[int, dict[PullKey, float]] = {}
    for life in rows.lives:
        lives.setdefault(life.phase_id, {})[_key(life)] = life.left
    return [
        Measure(
            key=f"life.{phase_id}",
            label=f"Vie du boss à l'ouverture {_opening(names[phase_id])}",
            unit=Unit.LEVEL, better=Better.LOWER, badge=Badge.DERIVED,
            parts={pull: Part(left) for pull, left in lives[phase_id].items()},
            against_kills=True,
        )
        for phase_id in sorted(names)[1:]
        if any(pull in ours for pull in lives.get(phase_id, ()))
    ]


def _placed(rows: BaseRows) -> list[DeathFacts]:
    """The deaths that came in a phase some pull lived in, or, on a boss that names no phase,
    every death. One at the very instant a phase opens is in that phase, where its pull spent no
    time: a phase that no pull lived in has no name and nothing to count over."""
    phases = {phase.phase_id for phase in rows.phases}
    return [
        death for death in rows.deaths
        if (death.phase_id in phases if phases else death.phase_id is None)
    ]


def _measured_deaths(
    deaths: Sequence[DeathFacts], compared: Collection[PullKey], asked: Collection[str]
) -> list[Killer]:
    """The killers to measure: the most frequent over the nights compared, then those `asked`
    names by key and some death names too, by phase and id."""
    found = [
        (_key(death), (death.phase_id, death.ability_id))
        for death in deaths
        if death.ability_id is not None
    ]

    def by_place(killer: Killer) -> tuple[int, int]:
        return killer[0] or 0, killer[1]

    counts = Counter(killer for pull, killer in found if pull in compared)
    ranked = sorted(
        (killer for killer, count in counts.items() if count >= ABILITY_DEATHS),
        key=lambda killer: (-counts[killer], by_place(killer)),
    )
    least = counts[ranked[: ABILITY_ROWS][-1]] if ranked else 0
    kept = [killer for killer in ranked if counts[killer] >= least]
    wanted = {killer for _, killer in found if death_key(*killer) in asked} - set(kept)
    return [*kept, *sorted(wanted, key=by_place)]


def measured_abilities(
    rows: BaseRows, nights: Sequence[Collection[PullKey]], asked: Collection[str] = ()
) -> tuple[MeasuredAbility, ...]:
    """The abilities whose deaths `base_measures` measures, over the same rows, nights and
    `asked`: the one place that chooses them."""
    names = phase_names(rows.phases)
    compared = {pull for night in nights[-2:] for pull in night}
    deaths = _placed(rows)
    said = {
        (death.phase_id, death.ability_id): death.ability
        for death in deaths
        if death.ability is not None
    }
    return tuple(
        MeasuredAbility(
            key=death_key(phase_id, ability_id),
            ability_id=ability_id,
            name=said.get((phase_id, ability_id)),
            phase_id=phase_id,
            phase=None if phase_id is None else names[phase_id],
        )
        for phase_id, ability_id in _measured_deaths(deaths, compared, asked)
    )


def _opening(phase: str) -> str:
    return f"de {phase}" if phase.startswith("P") else f"de l'{phase}"


def _place(phase: str | None) -> str:
    """The phase as a label counts ten minutes of it."""
    if phase is None:
        return "de pull"
    return f"de {phase}" if phase.startswith("P") else f"d'{phase}"


def _death_measures(
    rows: BaseRows, nights: Sequence[Collection[PullKey]], asked: Collection[str]
) -> list[Measure]:
    """What killed, per ten minutes of the phase it killed in, or of pull on a boss that names
    no phase. A kill of another guild is read at the moments our pulls of the last night were
    still there (`kill_cut.py`)."""
    ours = {pull for night in nights for pull in night}
    lived: dict[int | None, dict[PullKey, int]] = {}
    if rows.phases:
        for phase in rows.phases:
            lived.setdefault(phase.phase_id, {})[_key(phase)] = phase.spent_ms
    else:
        lived[None] = {_key(pull): pull.reach_ms for pull in rows.pulls}
    cuts = {
        phase_id: cut_at(spent[pull] for pull in nights[-1] if pull in spent)
        for phase_id, spent in lived.items()
    }
    deaths = _placed(rows)
    measures = []
    for ability in measured_abilities(rows, nights, asked):
        cut = cuts[ability.phase_id]
        counts: dict[PullKey, float] = defaultdict(float)
        for death in deaths:
            if (death.phase_id, death.ability_id) == (ability.phase_id, ability.ability_id):
                pull = _key(death)
                counts[pull] += 1 if pull in ours else cut.share(death.in_phase_ms)
        measures.append(
            Measure(
                key=ability.key,
                label=(
                    f"Morts par {ability.name or 'une capacité non nommée'}, "
                    f"pour 10 min {_place(ability.phase)}"
                ),
                unit=Unit.PER_TEN_MINUTES, better=Better.LOWER, badge=Badge.DERIVED,
                parts={
                    pull: Part(counts[pull], ms if pull in ours else cut.lived(ms))
                    for pull, ms in lived[ability.phase_id].items()
                },
                against_kills=True,
            )
        )
    return measures


def base_measures(
    rows: BaseRows, nights: Sequence[Collection[PullKey]], asked: Collection[str] = ()
) -> tuple[Measure, ...]:
    """Every measure any boss has, over `nights`, our pulls by night with the latest last, and
    over the kills that `rows` holds beside them. `asked` adds the abilities a note names by
    their measure's key, however few they killed since."""
    ours = {pull for night in nights for pull in night}
    compared = {pull for night in nights[-2:] for pull in night}
    return (
        *_pull_measures(rows),
        *_phase_measures(rows, ours, compared),
        *_life_measures(rows, ours),
        *_death_measures(rows, nights, asked),
    )

# ABOUTME: What the eggs add to a night's measures: the eggs lost by series, and by what lost them.
# ABOUTME: Pure, over the eggs the sections read: a part per pull, out of the eggs judged there.

from collections.abc import Sequence

from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, Part, PullKey, Unit
from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
from wowperf.lab.mechanics.eggs.model import LOST, EggFacts, is_carried

BY_CAUSE = (
    (EggCause.CONTACT, "Œufs perdus par contact, pour 100"),
    (EggCause.WAVE, "Œufs perdus sur une vague, pour 100"),
    (EggCause.VENOM, "Œufs perdus sur du venin, pour 100"),
)
"""The causes a raid can work on, each with its measure's label. A carrier's death is counted
by what killed them, and an unknown cause is nothing to work on."""


def _lost(eggs: Sequence[EggFacts], cause: EggCause | None = None) -> dict[PullKey, Part]:
    """By pull, how many of `eggs` were lost, to `cause` where one is named, out of them all."""
    by_pull: dict[PullKey, list[EggFacts]] = {}
    for egg in eggs:
        by_pull.setdefault((egg.report_code, egg.fight_id), []).append(egg)
    return {
        pull: Part(
            sum(egg.outcome in LOST and cause in (None, egg.cause) for egg in found), len(found)
        )
        for pull, found in by_pull.items()
    }


def egg_measures(eggs: Sequence[EggFacts]) -> tuple[Measure, ...]:
    """The eggs' measures, over those carried and judged: one still in hand at the loss has no
    outcome, and one left on the ground was no carrier's to lose."""
    judged = [
        egg for egg in eggs if is_carried(egg) and egg.outcome is not EggOutcome.AFTER_LOSS
    ]
    return (
        *(
            Measure(
                key=f"eggs.lost.{series}", label=f"Œufs perdus, série {series}",
                unit=Unit.PERCENT, better=Better.LOWER, badge=Badge.DERIVED,
                parts=_lost([egg for egg in judged if egg.series == series]),
            )
            for series in sorted({egg.series for egg in judged})
        ),
        *(
            Measure(
                key=f"eggs.lost.{cause.value}", label=label, unit=Unit.PER_HUNDRED,
                better=Better.LOWER, badge=Badge.DERIVED, parts=_lost(judged, cause),
            )
            for cause, label in BY_CAUSE
            if judged
        ),
    )

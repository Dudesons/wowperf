# ABOUTME: Plans of raid cooldowns read by hand on one night, for the tests of the view and page.
# ABOUTME: `IN_FORCE` ends a line in every way there is; `FOLLOWING` is the draft of the next one.

from collections.abc import Mapping, Sequence
from typing import Any

from tests.lab.cooldown_nights import BRIALA, EMBERKIN, NAMESAKE, cooldowns_of
from wowperf.domain.season import CooldownAbility
from wowperf.lab.cooldown_moments import Pull, Stage, Stretch
from wowperf.lab.cooldown_plan import Plan, PlanLine
from wowperf.lab.cooldown_rows import NightCooldowns
from wowperf.lab.measures import PullKey
from wowperf.lab.nights import NightFacts, name_nights
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan_lines import Answer, Doubt, NightPlan, Outcome, PlanReading

DAY = 86_400_000

BEFORE, TONIGHT = name_nights([
    NightFacts(report_code=f"n{n}", report_start_ms=1_765_800_000_000 + (n - 1) * DAY)
    for n in (0, 1)
])
"""The night of `cooldown_nights`, and the one before it."""

HYMN = CooldownAbility(ability_id=1, name="Long Hymn", cooldown_seconds=120)
DOME = CooldownAbility(ability_id=2, name="Grand Dome", cooldown_seconds=240)

LINES = (
    # Written out of the fight's order, which the page puts them in.
    PlanLine(stage=Stage(2), at_ms=40_000, player="emberkin-hyjal", cooldown="Grand Dome",
             measure="dome"),
    PlanLine(stage=Stage(1), at_ms=10_000, player="Emberkin-Hyjal", cooldown="Long Hymn"),
    PlanLine(stage=Stage(1), at_ms=20_000, player="Bríala", cooldown="Grand Dome"),
    PlanLine(stage=Stage(2), at_ms=2_000, player="Emberkin-Ysondre", cooldown="Long Hymn"),
    PlanLine(stage=Stage(3, 2), at_ms=5_000, player="Кириллица", cooldown="Wings"),
    PlanLine(stage=Stage(1), at_ms=35_000, player="Emberkin", cooldown="Long Hymn"),
    PlanLine(stage=Stage(None), at_ms=60_000, player="Bríala", cooldown="Grand Dome"),
)

ON_TIME, READY = Answer(Outcome.ON_TIME, 400), Answer(Outcome.READY)


def given(night: str, *lines: Sequence[Answer | None]) -> dict[PullKey, dict[int, Answer]]:
    """What became of each line, pull after pull, None where a pull had not the time for it."""
    return {
        (night, n): {
            rank: answer for rank, answers in enumerate(lines)
            if n <= len(answers) and (answer := answers[n - 1]) is not None
        }
        for n in range(1, max(map(len, lines)) + 1)
    }


IN_FORCE = PlanReading(
    plan=Plan(night="n0", status=NoteStatus.VALIDATED, lines=LINES),
    given={
        **given(
            "n1",
            [ON_TIME, ON_TIME, Answer(Outcome.EARLY, -7_250), Answer(Outcome.OTHER_SPEC), None],
            [ON_TIME, ON_TIME, ON_TIME, ON_TIME, Answer(Outcome.LATE, 5_100)],
            [
                Answer(Outcome.LATE, 9_000), Answer(Outcome.LATE, 13_000), READY,
                Answer(Outcome.RECHARGING), Answer(Outcome.DEAD), Answer(Outcome.ABSENT), READY,
            ],
            [READY, READY],
        ),
        **given("n0", [READY], [ON_TIME, READY], [READY, ON_TIME, Answer(Outcome.ABSENT)]),
    },
    unpressed=frozenset({3, 4, 6}),
    doubts={
        4: (Doubt.UNKNOWN_PLAYER, Doubt.UNKNOWN_PHASE), 5: (Doubt.SHARED_NAME,),
        6: (Doubt.NO_PHASE,),
    },
)

FOLLOWING = PlanReading(
    plan=Plan(
        night="n1", status=NoteStatus.DRAFT,
        lines=(
            PlanLine(stage=Stage(1), at_ms=10_000, player="Bríala", cooldown="Grand Dome"),
            PlanLine(stage=Stage(2), at_ms=15_000, player="Bríala", cooldown="Grand Dome"),
        ),
    ),
    given=given("n1", [READY] * 6, [ON_TIME, READY]),
    unpressed=frozenset(), doubts={},
)


def held_to(reading: PlanReading | None = IN_FORCE, *nights: str) -> NightPlan:
    """A night held to `reading`, as the `nights` before it were."""
    return NightPlan(in_force=reading, held=frozenset({"n1", *nights}))


def planned_cooldowns(**changes: Any) -> NightCooldowns:
    """The rich night, with what each of our players holds. Each of its pulls opens its second
    phase five seconds after the page's clock does."""
    held: Mapping[int, tuple[CooldownAbility, ...]] = {
        EMBERKIN: (HYMN, DOME), BRIALA: (DOME,), NAMESAKE: (HYMN,)
    }
    stretches = {
        Stage(1): Stretch(0, 100_000, ()), Stage(2): Stretch(100_000, 200_000, ()),
    }
    return cooldowns_of(**changes).model_copy(update={"pulls": tuple(
        Pull(
            key=("n1", n), reach_ms=200_000, stretches=stretches, presses=(), held=held,
            absences={},
        )
        for n in range(1, 10)
    )})

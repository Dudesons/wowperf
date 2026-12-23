# ABOUTME: Unit tests of what the eggs add to a night's measures, over hand-made eggs.
# ABOUTME: Which eggs count, by series and by cause, and what each pull's are out of.

from tests.lab.mechanics.eggs.test_model import CODE, OTHER, egg
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, Part, Unit
from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
from wowperf.lab.mechanics.eggs.measures import egg_measures
from wowperf.lab.mechanics.eggs.model import EggFacts

HATCHED, DIED, AFTER_LOSS = EggOutcome.HATCHED, EggOutcome.CARRIER_DIED, EggOutcome.AFTER_LOSS


def by_key(*eggs: EggFacts) -> dict[str, Measure]:
    return {measure.key: measure for measure in egg_measures(eggs)}


def test_the_eggs_lost_are_out_of_those_judged_in_their_series_pull_by_pull() -> None:
    found = by_key(
        egg(1, 1, "Emberkin", "haut"),
        egg(1, 1, "Stonewake", "bas", HATCHED, EggCause.WAVE),
        egg(1, 2, "Emberkin", "haut", DIED, EggCause.UNKNOWN),
        egg(2, 1, "Emberkin", "haut"),
        egg(1, 1, "Emberkin", "haut", HATCHED, EggCause.CONTACT, report_code=OTHER),
    )

    assert found["eggs.lost.1"].parts == {
        (CODE, 1): Part(1, 2), (CODE, 2): Part(0, 1), (OTHER, 1): Part(1, 1),
    }
    assert found["eggs.lost.2"].parts == {(CODE, 1): Part(1, 1)}
    assert found["eggs.lost.1"].better is Better.LOWER


def test_an_egg_in_hand_at_the_loss_or_left_on_the_ground_is_out_of_neither() -> None:
    found = by_key(
        egg(1, 1, "Emberkin", "haut"),
        egg(1, 1, "Stonewake", "bas", AFTER_LOSS),
        egg(1, 1, None, None, EggOutcome.GROUND),
        egg(2, 1, "Emberkin", "haut", AFTER_LOSS),
    )

    assert found["eggs.lost.1"].parts == {(CODE, 1): Part(0, 1)}


def test_the_eggs_lost_to_a_cause_are_out_of_every_egg_judged_in_both_series() -> None:
    found = by_key(
        egg(1, 1, "Emberkin", "haut", HATCHED, EggCause.WAVE),
        egg(1, 2, "Stonewake", "bas", DIED, EggCause.WAVE),
        egg(1, 2, "Emberkin", "haut", HATCHED, EggCause.VENOM),
        egg(1, 2, "Emberkin", "haut", DIED, EggCause.DEATH),
        egg(1, 1, "Emberkin", "haut"),
    )

    assert found["eggs.lost.wave"].parts == {(CODE, 1): Part(2, 5)}
    assert found["eggs.lost.venom"].parts == {(CODE, 1): Part(1, 5)}
    assert found["eggs.lost.contact"].parts == {(CODE, 1): Part(0, 5)}


def test_the_measures_are_the_five_the_raid_works_on() -> None:
    both = by_key(egg(1, 1, "Emberkin", "haut"), egg(1, 2, "Emberkin", "haut"))

    assert list(both) == [
        "eggs.lost.1", "eggs.lost.2", "eggs.lost.contact", "eggs.lost.wave", "eggs.lost.venom",
    ]
    # A series' eggs are a share of its own, a cause's a count for a hundred of both.
    share = (Unit.PERCENT, Better.LOWER, Badge.DERIVED)
    count = (Unit.PER_HUNDRED, Better.LOWER, Badge.DERIVED)
    assert [(m.unit, m.better, m.badge) for m in both.values()] == [
        share, share, count, count, count,
    ]


def test_no_egg_judged_makes_no_measure() -> None:
    assert egg_measures([]) == ()
    assert egg_measures([egg(1, 1, "Emberkin", "haut", AFTER_LOSS)]) == ()

# ABOUTME: What the Doomscale eggs add to a night's measures, over pulls made by hand.
# ABOUTME: Which pulls count, at both sides of the hatch, and what each counts out of its eggs.

import pytest

from tests.lab.mechanics.doomscale.pulls import (
    BRIALA,
    CODE,
    EMBERKIN,
    KILLS,
    STONEWAKE,
    carried,
    hatched,
    judged,
    rows_of,
)
from tests.lab.mechanics.doomscale.table import HATCH
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, Part, Unit
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull
from wowperf.lab.mechanics.doomscale.judge import Fate
from wowperf.lab.mechanics.doomscale.measures import doomscale_measures


def measured(*pulls: DoomscalePull) -> dict[str, Measure]:
    return {measure.key: measure for measure in doomscale_measures(rows_of(*pulls))}


THREE_TAKEN = (
    carried("haut gauche", EMBERKIN, 258_000, 268_000),
    carried("haut droite", STONEWAKE, 259_000, 270_000, Fate.CARRIER_DIED),
    carried("bas gauche", BRIALA, 262_000, 276_000),
    hatched("bas droite"),
)
"""One delivered at 4:28, one lost with its carrier, one delivered at 4:36, one never taken."""


def test_each_pull_counts_its_eggs_taken_and_those_delivered_before_its_loss() -> None:
    found = measured(judged(1, *THREE_TAKEN, reach_ms=268_000))

    assert found["doomscale.taken"].parts == {(CODE, 1): Part(3, 4)}
    assert found["doomscale.delivered"].parts == {(CODE, 1): Part(1, 4)}


@pytest.mark.parametrize(("after_ms", "counts"), [(199, False), (200, True)])
def test_only_a_pull_not_yet_lost_at_the_hatch_counts(after_ms: int, counts: bool) -> None:
    found = measured(
        judged(1, *THREE_TAKEN), judged(2, *THREE_TAKEN, reach_ms=HATCH + after_ms)
    )

    assert ((CODE, 2) in found["doomscale.taken"].parts) is counts
    assert ((CODE, 2) in found["doomscale.delivered"].parts) is counts


def test_the_kills_are_measured_beside_us() -> None:
    found = measured(judged(1, *THREE_TAKEN), *KILLS)

    for measure in found.values():
        assert measure.against_kills
        assert {key: part for key, part in measure.parts.items() if key != (CODE, 1)} == {
            ("k1", 1): Part(4, 4), ("k2", 1): Part(4, 4), ("k3", 1): Part(4, 4)
        }


def test_a_night_none_of_whose_pulls_got_there_adds_no_measure() -> None:
    assert measured(*KILLS) == {}
    assert measured(judged(1, *THREE_TAKEN, reach_ms=HATCH - 1), *KILLS) == {}


def test_both_are_shares_of_the_eggs_the_higher_the_better() -> None:
    found = measured(judged(1, *THREE_TAKEN))

    assert list(found) == ["doomscale.taken", "doomscale.delivered"]
    assert {(m.unit, m.better, m.badge) for m in found.values()} == {
        (Unit.PERCENT, Better.HIGHER, Badge.DERIVED)
    }

# ABOUTME: How fast a death came: the class a page gives it, and the time and the hits it states.
# ABOUTME: Pure rules on their edges: the tenth of a second, the same instant, no time at all.

import pytest

from wowperf.lab.death_classes import (
    CLASS_ORDER,
    CLASS_RULES,
    ClassCount,
    ClassRules,
    DeathClass,
    DeathSpeed,
    class_counts,
    classes_found,
    death_class,
    death_speed,
)
from wowperf.lab.falls import LabKind


@pytest.mark.parametrize(
    ("kind", "took_ms", "expected"),
    [
        (LabKind.SCRIPTED, None, DeathClass.SCRIPTED),
        (LabKind.ONE_SHOT, None, DeathClass.ONE_SHOT),
        (LabKind.BURST, 0, DeathClass.UNDER_ONE),
        (LabKind.BURST, 3_000, DeathClass.ONE_TO_THREE),
        (LabKind.ATTRITION, 3_001, DeathClass.OVER_THREE),
        (LabKind.ATTRITION, None, DeathClass.OVER_THREE),
        (LabKind.FALL, None, DeathClass.FALL),
        (LabKind.UNJUDGED, None, DeathClass.UNJUDGED),
    ],
)
def test_each_stored_kind_has_its_class(
    kind: LabKind, took_ms: int | None, expected: DeathClass
) -> None:
    assert death_class(kind, took_ms) is expected


@pytest.mark.parametrize(
    ("took_ms", "expected", "text"),
    [
        (940, DeathClass.UNDER_ONE, "0,9"),
        (949, DeathClass.UNDER_ONE, "0,9"),
        (950, DeathClass.ONE_TO_THREE, "1,0"),
        (1_000, DeathClass.ONE_TO_THREE, "1,0"),
    ],
)
def test_a_burst_is_cut_at_one_second_on_the_figure_the_page_writes(
    took_ms: int, expected: DeathClass, text: str
) -> None:
    """« 1,0 s » is never filed under « moins d'1 s »."""
    assert death_class(LabKind.BURST, took_ms) is expected
    assert death_speed(took_ms, 4) == DeathSpeed(hits=4, took=text)


def test_hits_less_than_half_a_tenth_apart_landed_at_the_same_instant() -> None:
    times = [death_speed(ms, 2) for ms in (0, 49, 50, 3_250)]

    assert [speed.took for speed in times if speed] == [None, None, "0,1", "3,3"]


def test_a_death_judged_on_its_killing_blow_alone_has_no_speed() -> None:
    assert death_speed(None, None) is None


def test_a_burst_whose_time_is_not_known_is_not_guessed_at() -> None:
    assert death_class(LabKind.BURST, None) is DeathClass.UNJUDGED


def test_the_classes_run_from_the_fastest_to_the_slowest_with_the_unknown_last() -> None:
    assert CLASS_ORDER == (
        DeathClass.SCRIPTED, DeathClass.ONE_SHOT, DeathClass.UNDER_ONE,
        DeathClass.ONE_TO_THREE, DeathClass.OVER_THREE, DeathClass.FALL, DeathClass.UNJUDGED,
    )
    assert set(CLASS_ORDER) == set(DeathClass)


def test_every_class_is_counted_the_unknown_and_the_fall_only_where_they_can_occur() -> None:
    found = [DeathClass.UNDER_ONE, DeathClass.ONE_SHOT, DeathClass.UNDER_ONE]
    counted = [(c.death_class.value, c.count) for c in class_counts(found, reads_falls=False)]

    assert counted == [
        ("scripted", 0), ("one_shot", 1), ("under_one", 2), ("one_to_three", 0),
        ("over_three", 0),
    ]
    with_falls = class_counts(found, reads_falls=True)
    assert with_falls[-1] == ClassCount(death_class=DeathClass.FALL, count=0)
    unknown = class_counts([DeathClass.UNJUDGED], reads_falls=False)
    assert unknown[-1] == ClassCount(death_class=DeathClass.UNJUDGED, count=1)


def test_only_the_classes_some_death_is_in_make_a_bar() -> None:
    found = [DeathClass.FALL, DeathClass.UNDER_ONE, DeathClass.FALL]

    assert classes_found(found) == (
        ClassCount(death_class=DeathClass.UNDER_ONE, count=1),
        ClassCount(death_class=DeathClass.FALL, count=2),
    )
    assert classes_found([]) == ()


def test_the_lines_the_pages_state_are_those_the_code_applies() -> None:
    """The classes are named after them: « En moins d'1 s », « En 1 à 3 s »."""
    assert CLASS_RULES == ClassRules(
        one_hit_percent=80, window_percent=70, fast_seconds=1, window_seconds=3
    )

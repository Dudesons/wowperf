# ABOUTME: Which ranked keys are kept: each dungeon's highest level and the one below.
# ABOUTME: Newest first, once each, and those without a public log counted.

from wowperf.domain.character.model import RankedRun
from wowperf.keys.chosen import choose_keys
from wowperf.keys.people import KeyId


def run(
    encounter: int, level: int, start: int, code: str | None, spec: str = "Arcane"
) -> RankedRun:
    return RankedRun(
        encounter_id=encounter, keystone_level=level, spec=spec, start_time_ms=start,
        report_code=code, fight_id=None if code is None else 1,
    )


RUNS = [
    run(1, 16, 10, "a"), run(1, 15, 30, "b"), run(1, 14, 40, "c"), run(1, 16, 50, None),
    run(2, 12, 20, "d", spec="Fire"), run(2, 11, 5, "e"),
]


def test_each_dungeon_gives_its_highest_level_and_the_one_below_newest_first() -> None:
    chosen = choose_keys(RUNS)

    assert [one.key.report_code for one in chosen.keys] == ["b", "d", "a", "e"]
    assert chosen.without_log == 1


def test_levels_named_replace_the_rule() -> None:
    chosen = choose_keys(RUNS, [14, 11])

    assert [one.key.report_code for one in chosen.keys] == ["c", "e"]
    assert chosen.without_log == 0


def test_a_key_ranked_twice_is_kept_once() -> None:
    assert [one.key for one in choose_keys([RUNS[0], RUNS[0]]).keys] == [KeyId("a", 1)]


def test_a_run_without_a_log_ranked_twice_is_counted_once() -> None:
    assert choose_keys([RUNS[3], RUNS[3]]).without_log == 1


def test_nothing_ranked_is_nothing_to_keep() -> None:
    assert choose_keys([]) == ((), 0)

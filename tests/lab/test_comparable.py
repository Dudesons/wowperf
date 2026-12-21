# ABOUTME: The choice of other guilds' kills our latest night is read against, on plain values.
# ABOUTME: Same boss, size and patch; one kill per guild, its oldest; the nearest, the fastest.

from typing import Any

import pytest

from wowperf.lab.comparable import (
    DEFAULT_COUNT,
    MIN_KILLS,
    OurPoint,
    OurPull,
    ReferencePull,
    choose,
    distance,
    nearest,
    oldest_per_guild,
    our_point,
)

POINT = OurPoint(
    encounter_id=3492, difficulty=5, report_code="ours0001", item_level=335.45, size=20
)
EARLIER = "2026-12-14T21:00:00+00:00"
LATER = "2026-12-21T10:00:00+00:00"


def kill(code: str, guild: int, item_level: float, **changes: Any) -> ReferencePull:
    """A loaded kill of another guild at the point's boss, difficulty, size and patch."""
    return ReferencePull(
        report_code=code, fight_id=1, encounter_id=3492, difficulty=5, size=20,
        wcl_partition=2, guild_id=guild, kill_start_ms=1_000, duration_ms=580_000,
        item_level=item_level, first_drawn_at=LATER, board_start_ms=1_000,
        guild_first_start_ms=None,
    )._replace(**changes)


def codes(kills: tuple[ReferencePull, ...] | list[ReferencePull]) -> list[str]:
    return [chosen.report_code for chosen in kills]


def test_the_defaults_are_the_design_s() -> None:
    assert DEFAULT_COUNT == 50
    assert MIN_KILLS == 3


def test_float_noise_does_not_split_a_tie() -> None:
    """701.0 and 701.1 sit 0.05 either side of 701.05, and differ in the fourteenth digit."""
    assert abs(701.0 - 701.05) != abs(701.1 - 701.05)

    assert distance(kill("a", 1, 701.0), 701.05) == distance(kill("b", 2, 701.1), 701.05)


def test_nearest_puts_a_tie_to_the_most_recent_kill_then_the_report_then_the_fight() -> None:
    later_fight = kill("b", 1, 335.45, fight_id=2, kill_start_ms=2_000)
    first_fight = kill("b", 2, 335.45, fight_id=1, kill_start_ms=2_000)
    first_code = kill("a", 3, 335.45, fight_id=9, kill_start_ms=2_000)
    most_recent = kill("z", 4, 335.45, kill_start_ms=3_000)
    farther = kill("a", 5, 335.40, kill_start_ms=9_000)

    ranked = nearest([later_fight, first_fight, first_code, most_recent, farther], 335.45)

    assert ranked == [most_recent, first_code, first_fight, later_fight, farther]


def test_a_guild_keeps_its_oldest_kill_even_when_a_newer_one_is_nearer() -> None:
    newer_nearer = kill("new", 1, 335.45, kill_start_ms=9_000)
    older_farther = kill("old", 1, 337.00, kill_start_ms=1_000)
    other_guild = kill("other", 2, 335.45)

    kept = oldest_per_guild([newer_nearer, older_farther, other_guild])

    assert sorted(codes(kept)) == ["old", "other"]


def test_only_the_partition_of_the_latest_draw_is_chosen() -> None:
    """A change of patch drops the older kills by itself (design section 6)."""
    old_patch = kill("old", 1, 335.45, wcl_partition=1, first_drawn_at=EARLIER)
    new_patch = [kill(f"new{index}", 10 + index, 335.45) for index in range(3)]

    choice = choose([old_patch, *new_patch], POINT)

    assert choice.partition == 2
    assert sorted(codes(choice.nearest)) == ["new0", "new1", "new2"]


def test_another_boss_difficulty_or_size_is_never_chosen() -> None:
    same = [kill(f"same{index}", index, 335.45) for index in range(3)]
    others = [
        kill("boss", 7, 335.45, encounter_id=3421),
        kill("difficulty", 8, 335.45, difficulty=4),
        kill("size", 9, 335.45, size=25),
    ]

    choice = choose([*others, *same], POINT)

    assert sorted(codes(choice.nearest)) == ["same0", "same1", "same2"]


def test_a_guild_is_chosen_once_by_its_oldest_kill() -> None:
    kills = [
        kill("newer", 1, 335.45, kill_start_ms=5_000),
        kill("older", 1, 335.95, kill_start_ms=1_000),
        kill("b", 2, 335.45),
        kill("c", 3, 335.45),
    ]

    choice = choose(kills, POINT)

    assert "newer" not in codes(choice.nearest)
    assert "older" in codes(choice.nearest)


def test_a_kill_whose_guild_has_an_older_kill_on_the_board_is_set_aside() -> None:
    """Design `2026-12-21-lab-references-later-kills-design.md` section 6. Guild 1's one
    loaded kill follows an older one on the board, so the guild has none chosen. Guild 2's
    oldest board kill is loaded, and the guild keeps it over its nearer later kill. No stored
    page names guild 3, whose kill stays."""
    kills = [
        kill("later", 1, 335.45, board_start_ms=5_000, guild_first_start_ms=1_000),
        kill("first", 2, 335.60, board_start_ms=2_000, guild_first_start_ms=2_000),
        kill("second", 2, 335.45, kill_start_ms=6_000, board_start_ms=6_000,
             guild_first_start_ms=2_000),
        kill("unnamed", 3, 335.50),
    ]

    choice = choose(kills, POINT)

    assert codes(choice.nearest) == ["unnamed", "first"]


def test_the_count_nearest_are_chosen() -> None:
    kills = [kill(f"k{index}", index, 335.45 + index / 10) for index in range(6)]

    choice = choose(kills, POINT, count=4)

    assert codes(choice.nearest) == ["k0", "k1", "k2", "k3"]


@pytest.mark.parametrize(("chosen", "fastest"), [(3, 1), (4, 1), (5, 2), (8, 2), (9, 3)])
def test_the_fastest_quarter_is_rounded_up(chosen: int, fastest: int) -> None:
    kills = [
        kill(f"k{index}", index, 335.45, duration_ms=600_000 - index * 1_000)
        for index in range(chosen)
    ]

    choice = choose(kills, POINT)

    # The fastest is the last made, its duration the shortest.
    assert codes(choice.fastest) == [f"k{chosen - 1 - index}" for index in range(fastest)]
    assert choice.drawn


def test_below_three_kills_no_comparison_is_drawn() -> None:
    choice = choose([kill("a", 1, 335.45), kill("b", 2, 335.45)], POINT)

    assert not choice.drawn
    assert len(choice.nearest) == 2
    assert choice.fastest == ()


def test_no_kill_at_the_boss_draws_nothing() -> None:
    choice = choose([kill("a", 1, 335.45, encounter_id=3421)], POINT)

    assert choice.partition is None
    assert choice.nearest == ()
    assert not choice.drawn


def test_our_item_level_is_the_median_of_our_pulls_means() -> None:
    odd = our_point(3492, 5, "ours0001", [OurPull(20, 335.45), OurPull(20, 336.0),
                                          OurPull(20, 335.5)])
    even = our_point(3492, 5, "ours0001", [OurPull(20, 700.0), OurPull(20, 701.0)])

    assert odd == OurPoint(3492, 5, "ours0001", 335.5, 20)
    assert even.item_level == 700.5


def test_a_pull_without_an_item_level_is_left_out_of_the_median() -> None:
    point = our_point(3492, 5, "ours0001", [OurPull(20, None), OurPull(20, 335.45)])

    assert point.item_level == 335.45


def test_our_size_is_the_one_most_pulls_had_and_the_larger_on_a_tie() -> None:
    most = our_point(3492, 4, "ours0001", [OurPull(20, 1.0), OurPull(20, 1.0), OurPull(25, 1.0)])
    tied = our_point(3492, 4, "ours0001", [OurPull(20, 1.0), OurPull(25, 1.0)])

    assert most.size == 20
    assert tied.size == 25


def test_a_night_with_no_item_level_is_refused() -> None:
    with pytest.raises(ValueError, match="ours0001"):
        our_point(3492, 5, "ours0001", [OurPull(20, None)])

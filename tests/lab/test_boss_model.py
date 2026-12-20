# ABOUTME: Unit tests for the boss page's model: nights, the wall, what kills, the players.
# ABOUTME: Facts are built in the test; every figure the page states is checked here.

from typing import Any

from tests.lab.rows import PHASES
from wowperf.lab.boss_model import (
    LANE_PX,
    RULE_PX,
    BossRows,
    CountedDeathFacts,
    NightFacts,
    OpeningFacts,
    PhaseTag,
    PlayerPullsFacts,
    ReachFacts,
    Tone,
    build_boss_page,
)
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import Spread
from wowperf.lab.reach import Outcome

NIGHT_14, NIGHT_16, NIGHT_17 = 1_797_276_600_000, 1_797_449_400_000, 1_797_535_800_000
"""19:30 UTC on the 14th, 16th and 17th of December 2026."""


def night(code: str, start_ms: int | None = NIGHT_17) -> NightFacts:
    return NightFacts(report_code=code, report_start_ms=start_ms)


def pull(
    code: str,
    fight_id: int,
    outcome: Outcome = Outcome.LOST,
    reach_ms: int = 200_000,
    phase_id: int | None = 1,
    **changes: Any,
) -> ReachFacts:
    """A pull of 300 s starting at `fight_id` million ms, lost to a burst unless it says."""
    start = fight_id * 1_000_000
    lost = outcome is Outcome.LOST
    values: dict[str, Any] = {
        "report_code": code, "fight_id": fight_id, "start_ms": start, "end_ms": start + 300_000,
        "boss_percentage": 40.0, "deaths_before_loss": 4, "outcome": outcome,
        "reach_ms": reach_ms, "phase_id": phase_id,
        "phase_name": None if phase_id is None else PHASES.get(phase_id),
        "since_phase_ms": None if phase_id is None else reach_ms,
        "loss_kind": LabKind.BURST if lost else None,
        "loss_ability": "Venom Bolt" if lost else None,
    }
    return ReachFacts(**{**values, **changes})


def opening(code: str, fight_id: int, phase_id: int, at_ms: int) -> OpeningFacts:
    return OpeningFacts(
        report_code=code, fight_id=fight_id, phase_id=phase_id, name=PHASES.get(phase_id),
        opened_at_ms=at_ms,
    )


def died(
    code: str,
    fight_id: int,
    name: str,
    order: int,
    at_ms: int,
    kind: LabKind = LabKind.BURST,
    **changes: Any,
) -> CountedDeathFacts:
    values: dict[str, Any] = {
        "report_code": code, "fight_id": fight_id, "name": name, "server": "Hyjal",
        "death_order": order, "at_ms": at_ms, "kind": kind, "killing_ability_id": 900,
        "ability_name": "Venom Bolt", "own_ready": False,
    }
    return CountedDeathFacts(**{**values, **changes})


def played(code: str, name: str, pulls: int, **changes: Any) -> PlayerPullsFacts:
    values: dict[str, Any] = {
        "report_code": code, "name": name, "server": "Hyjal", "pulls": pulls, "role": "damage",
    }
    return PlayerPullsFacts(**{**values, **changes})


def boss_rows(**changes: Any) -> BossRows:
    values: dict[str, Any] = {
        "encounter_id": 3492, "boss": "Ula'tek", "difficulty": 5, "nights": (), "pulls": (),
        "openings": (), "deaths": (), "players": (), "reads_falls": False,
    }
    return BossRows(**{**values, **changes})


def two_nights(**changes: Any) -> BossRows:
    """The 16th: two pulls lost and a reset. The 17th: a pull lost in Stage Two and a kill."""
    values: dict[str, Any] = {
        "nights": (night("b17", NIGHT_17), night("a16", NIGHT_16)),
        "pulls": (
            pull("a16", 3, reach_ms=150_000),
            pull("a16", 1, reach_ms=120_000),
            pull("a16", 2, Outcome.RESET, reach_ms=300_000),
            pull("b17", 4, reach_ms=210_000, phase_id=2, since_phase_ms=36_000),
            pull("b17", 5, Outcome.KILL, reach_ms=300_000, phase_id=2, boss_percentage=0.0),
        ),
    }
    return boss_rows(**{**values, **changes})


# --- Nights and their heads


def test_nights_run_by_date_named_by_day_and_month_with_the_latest_last() -> None:
    page = build_boss_page(
        boss_rows(nights=(night("c", NIGHT_17), night("a", NIGHT_14), night("b", NIGHT_16)))
    )

    assert [(n.report_code, n.label) for n in page.nights] == [
        ("a", "14/12"), ("b", "16/12"), ("c", "17/12"),
    ]
    assert [n.link for n in page.nights] == [
        f"https://www.warcraftlogs.com/reports/{code}" for code in "abc"
    ]


def test_the_latest_night_the_one_before_it_and_every_older_one_each_have_a_tone() -> None:
    three = build_boss_page(
        boss_rows(nights=(night("c", NIGHT_17), night("a", NIGHT_14), night("b", NIGHT_16)))
    )
    one = build_boss_page(boss_rows(nights=(night("a"),)))

    assert [n.tone for n in three.nights] == [Tone.OLDER, Tone.PREVIOUS, Tone.LATEST]
    assert [n.tone for n in one.nights] == [Tone.LATEST]


def test_two_nights_on_one_date_are_each_named_with_their_report_code() -> None:
    """A year apart, or two logs of one night: the date alone would not tell them apart."""
    a_year_before = NIGHT_17 - 365 * 86_400_000
    page = build_boss_page(
        boss_rows(nights=(night("b", NIGHT_17), night("a", a_year_before), night("c", NIGHT_16)))
    )

    assert [n.label for n in page.nights] == ["17/12 · a", "16/12", "17/12 · b"]


def test_a_night_whose_report_gave_no_start_is_named_by_its_code_and_comes_first() -> None:
    page = build_boss_page(boss_rows(nights=(night("b", NIGHT_17), night("a", None))))

    assert [(n.report_code, n.label) for n in page.nights] == [("a", "a"), ("b", "17/12")]


def test_a_night_s_head_counts_its_outcomes_and_names_its_latest_loss() -> None:
    page = build_boss_page(two_nights())
    sixteenth, seventeenth = page.heads

    assert (sixteenth.pulls, sixteenth.lost, sixteenth.resets, sixteenth.kills) == (3, 2, 1, 0)
    assert sixteenth.lost_at == Spread(median="2:15", low="2:00", high="2:30", count=2)
    assert sixteenth.best is not None
    assert (sixteenth.best.fight_id, sixteenth.best.rank, sixteenth.best.clock) == (3, 3, "2:30")
    assert (seventeenth.pulls, seventeenth.lost, seventeenth.kills) == (2, 1, 1)
    assert (page.pulls, page.kills) == (5, 1)


def test_of_two_losses_at_one_moment_the_best_is_the_one_pulled_first() -> None:
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(pull("a", 2, reach_ms=150_000), pull("a", 1, reach_ms=150_000)),
        )
    )

    best = page.heads[0].best
    assert best is not None
    assert (best.fight_id, best.rank) == (1, 1)


def test_a_night_with_no_loss_names_no_best_pull_and_no_moment() -> None:
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(pull("a", 1, Outcome.KILL, reach_ms=300_000), pull("a", 2, Outcome.RESET)),
        )
    )

    head = page.heads[0]
    assert (head.lost, head.resets, head.kills, head.best, head.lost_at) == (0, 1, 1, None, None)


def test_a_pull_s_mark_names_its_night_its_rank_its_reach_its_phase_and_its_loss() -> None:
    page = build_boss_page(two_nights())
    lost = page.heads[1].best

    assert lost is not None
    assert lost.tip_id == "tip-n1-p4"
    assert lost.night.report_code == "b17"
    assert lost.link == "https://www.warcraftlogs.com/reports/b17#fight=4"
    assert (lost.rank, lost.outcome, lost.clock, lost.since_clock) == (
        1, Outcome.LOST, "3:30", "0:36",
    )
    assert lost.phase == PhaseTag(phase_id=2, name="Stage Two")
    # The first phase opens with the pull: how long it had run is the reach itself.
    assert page.heads[0].best is not None and page.heads[0].best.since_clock is None
    assert (lost.loss_kind, lost.loss_ability, lost.deaths_before_loss) == (
        LabKind.BURST, "Venom Bolt", 4,
    )
    assert lost.boss_percent == "40,0"


# --- The wall


def test_a_kill_s_mark_states_no_boss_life() -> None:
    page = build_boss_page(two_nights())
    kill = page.wall.panels[1].points[1].pull

    assert (kill.outcome, kill.boss_percent, kill.loss_kind) == (Outcome.KILL, None, None)


def test_the_time_axis_runs_to_the_longest_pull_rounded_up_to_a_whole_second() -> None:
    page = build_boss_page(
        boss_rows(nights=(night("a"),), pulls=(pull("a", 1, end_ms=1_240_500),))
    )

    assert page.wall.axis_clock == "4:01"
    assert page.wall.ticks[-1].clock == "4:00"


def test_a_phase_rule_stands_at_its_median_opening_and_the_first_phase_has_none() -> None:
    page = build_boss_page(
        two_nights(
            openings=(
                opening("a16", 1, 1, 0), opening("a16", 3, 1, 0), opening("b17", 4, 1, 0),
                opening("a16", 3, 2, 170_000), opening("b17", 4, 2, 174_000),
                opening("b17", 5, 2, 180_000),
            )
        )
    )

    (rule,) = page.wall.rules
    assert rule.phase == PhaseTag(phase_id=2, name="Stage Two")
    assert rule.left == 58.0
    assert rule.opening == Spread(median="2:54", low="2:50", high="3:00", count=3)
    assert rule.tip_id == "tip-r2"
    assert (rule.top, page.wall.rule_height) == (0, 16)


def test_a_phase_name_too_close_to_the_last_one_on_its_line_takes_the_next_line() -> None:
    """On a 300-second axis a quarter is 75 seconds: phase 3 opens 26 seconds after phase 2,
    phase 4 a hundred and six seconds after it."""
    page = build_boss_page(
        two_nights(
            openings=(
                opening("b17", 5, 4, 280_000), opening("b17", 5, 2, 174_000),
                opening("b17", 5, 3, 200_000),
            )
        )
    )

    assert [(rule.phase.phase_id, rule.top) for rule in page.wall.rules] == [
        (2, 0), (3, 16), (4, 0),
    ]
    assert page.wall.rule_height == 32


def test_the_survival_curve_steps_down_at_each_loss_and_a_kill_stands_to_the_end() -> None:
    """Lost at 3,5 s and at 7 s, and a kill: three pulls counted on a ten-second axis. A
    pull lost at 3,5 s still stands at 3 s."""
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(
                pull("a", 1, reach_ms=3_500, end_ms=1_003_500),
                pull("a", 2, reach_ms=7_000, end_ms=2_007_000),
                pull("a", 3, Outcome.KILL, reach_ms=10_000, end_ms=3_010_000),
            ),
        )
    )

    (line,) = page.wall.survival
    assert line.counted == 3
    assert line.points == "0,0 40,0 40,33.33 70,33.33 70,66.67 100,66.67"


def test_a_reset_is_left_out_of_the_curve_and_counted_beside_it() -> None:
    page = build_boss_page(
        boss_rows(
            nights=(night("a", NIGHT_16), night("b", NIGHT_17)),
            pulls=(
                pull("a", 1, Outcome.RESET, reach_ms=300_000),
                pull("b", 2, reach_ms=150_000),
                pull("b", 3, Outcome.RESET, reach_ms=300_000),
            ),
        )
    )

    # The 16th, all resets, draws no curve; the 17th counts its one lost pull.
    assert [(line.night.report_code, line.counted) for line in page.wall.survival] == [("b", 1)]
    assert page.wall.resets == 2


def test_each_second_has_a_crosshair_saying_how_many_pulls_still_stand_each_night() -> None:
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(
                pull("a", 1, reach_ms=3_500, end_ms=1_003_500),
                pull("a", 2, reach_ms=7_000, end_ms=2_007_000),
                pull("a", 3, Outcome.KILL, reach_ms=10_000, end_ms=3_010_000),
            ),
        )
    )

    strips = page.wall.strips
    assert [strip.tip_id for strip in strips] == [f"tip-s{second}" for second in range(10)]
    assert (strips[4].left, strips[4].width, strips[4].clock) == (40.0, 10.0, "0:04")
    (line,) = strips[4].lines
    assert (line.standing, line.counted, line.percent) == (2, 3, 67)
    assert [strip.lines[0].standing for strip in strips] == [3, 3, 3, 3, 2, 2, 2, 1, 1, 1]


def test_with_no_curve_drawn_there_is_no_crosshair() -> None:
    page = build_boss_page(
        boss_rows(nights=(night("a"),), pulls=(pull("a", 1, Outcome.RESET, reach_ms=100_000),))
    )

    assert (page.wall.survival, page.wall.strips) == ((), ())


def test_lost_pulls_close_together_take_separate_lanes_of_the_dot_strip() -> None:
    """On a 300 s axis, 1,2 % is 3,6 s: a loss 3 s after another drops a lane, one 4 s
    after goes back to the first."""
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(
                pull("a", 1, reach_ms=100_000),
                pull("a", 2, reach_ms=103_000),
                pull("a", 3, reach_ms=104_000),
                pull("a", 4, Outcome.KILL, reach_ms=300_000),
                pull("a", 5, Outcome.RESET, reach_ms=300_000),
            ),
        )
    )

    (row,) = page.wall.dots
    assert [(dot.pull.fight_id, dot.left, dot.top) for dot in row.dots] == [
        (1, 33.33, 0), (2, 34.33, 12), (3, 34.67, 0),
    ]
    assert (row.height, row.resets, row.kills) == (24, 1, 1)


def test_small_multiples_place_every_pull_in_order_at_its_reach() -> None:
    page = build_boss_page(two_nights())
    sixteenth = page.wall.panels[0]

    assert [(p.pull.fight_id, p.left, p.bottom) for p in sixteenth.points] == [
        (1, 16.67, 40.0), (2, 50.0, 100.0), (3, 83.33, 50.0),
    ]
    assert [p.pull.outcome for p in sixteenth.points] == [
        Outcome.LOST, Outcome.RESET, Outcome.LOST,
    ]


def test_the_phases_lost_in_run_by_id_with_no_phase_last() -> None:
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(
                pull("a", 1, phase_id=None),
                pull("a", 2, phase_id=2),
                pull("a", 3, phase_id=9, phase_name=None),
                pull("a", 4, phase_id=1),
                pull("a", 5, Outcome.KILL, phase_id=4, phase_name="Stage Three"),
            ),
        )
    )

    # The kill reached a phase no pull was lost in: it has no column.
    assert page.wall.phases == (
        PhaseTag(phase_id=1, name="Stage One"),
        PhaseTag(phase_id=2, name="Stage Two"),
        PhaseTag(phase_id=9, name=None),
        PhaseTag(phase_id=None, name=None),
    )


def test_each_night_states_its_pulls_lost_in_each_phase_and_when() -> None:
    page = build_boss_page(two_nights())

    assert page.wall.phases == (
        PhaseTag(phase_id=1, name="Stage One"), PhaseTag(phase_id=2, name="Stage Two"),
    )
    sixteenth, seventeenth = page.wall.phase_rows
    assert [(cell.lost, cell.percent) for cell in sixteenth.cells] == [(2, 67), (0, 0)]
    assert sixteenth.cells[0].moment == Spread(median="2:15", low="2:00", high="2:30", count=2)
    assert sixteenth.cells[1].moment is None
    assert [(cell.lost, cell.percent) for cell in seventeenth.cells] == [(0, 0), (1, 50)]


def test_a_pull_lost_at_a_whole_second_is_down_at_that_second_and_not_before() -> None:
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(
                pull("a", 1, reach_ms=4_000),
                pull("a", 2, reach_ms=100_000),
            ),
        )
    )

    strips = page.wall.strips
    assert [strips[second].lines[0].standing for second in (3, 4)] == [2, 1]


def test_two_lost_pulls_exactly_one_gap_apart_share_a_lane_of_the_dot_strip() -> None:
    """On a 300 s axis the gap is 3 600 ms: one ms closer, the second dot drops a lane."""
    apart = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(pull("a", 1, reach_ms=3_000), pull("a", 2, reach_ms=6_600)),
        )
    )
    closer = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(pull("a", 1, reach_ms=3_000), pull("a", 2, reach_ms=6_599)),
        )
    )

    assert [dot.top for dot in apart.wall.dots[0].dots] == [0, 0]
    assert [dot.top for dot in closer.wall.dots[0].dots] == [0, LANE_PX]


def test_two_phase_names_exactly_a_quarter_of_the_axis_apart_share_a_line() -> None:
    """On a 300 s axis a quarter is 75 000 ms: one ms closer, the second name takes the
    next line."""
    apart = build_boss_page(
        two_nights(openings=(opening("b17", 5, 2, 100_000), opening("b17", 5, 3, 175_000)))
    )
    closer = build_boss_page(
        two_nights(openings=(opening("b17", 5, 2, 100_000), opening("b17", 5, 3, 174_999)))
    )

    assert [rule.top for rule in apart.wall.rules] == [0, 0]
    assert [rule.top for rule in closer.wall.rules] == [0, RULE_PX]

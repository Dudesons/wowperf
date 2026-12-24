# ABOUTME: Unit tests for the boss page's model: nights, wall, killers, adds, damage, players.
# ABOUTME: Facts are built in the test; every figure the page states is checked here.

from typing import Any

from tests.lab.rows import PHASES
from wowperf.lab.adds import AddState
from wowperf.lab.boss_model import (
    LANE_PX,
    TRACK_PX,
    AddLifeFacts,
    BossRows,
    CountedDeathFacts,
    OpeningFacts,
    PhaseTag,
    PhaseTimeFacts,
    PlayerDamageFacts,
    PlayerPullsFacts,
    ReachFacts,
    TargetCell,
    TargetDamageFacts,
    build_boss_page,
)
from wowperf.lab.death_classes import ClassCount, DeathClass
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import Spread
from wowperf.lab.glossary import Glossary
from wowperf.lab.night_model import RULE_PX
from wowperf.lab.nights import NightFacts, Tone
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
    """A pull of 300 s starting at `fight_id` million ms, lost to a burst of 0.3 s unless it
    says."""
    start = fight_id * 1_000_000
    lost = outcome is Outcome.LOST
    values: dict[str, Any] = {
        "report_code": code, "fight_id": fight_id, "start_ms": start, "end_ms": start + 300_000,
        "boss_percentage": 40.0, "deaths_before_loss": 4, "outcome": outcome,
        "reach_ms": reach_ms, "phase_id": phase_id,
        "phase_name": None if phase_id is None else PHASES.get(phase_id),
        "since_phase_ms": None if phase_id is None else reach_ms,
        "loss_kind": LabKind.BURST if lost else None, "loss_took_ms": 300 if lost else None,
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
    """A counted death; a burst took 0.3 s and an attrition 4.2 s, unless it says."""
    usual = {LabKind.BURST: 300, LabKind.ATTRITION: 4_200}
    values: dict[str, Any] = {
        "report_code": code, "fight_id": fight_id, "name": name, "server": "Hyjal",
        "death_order": order, "at_ms": at_ms, "kind": kind, "took_ms": usual.get(kind),
        "killing_ability_id": 900, "ability_name": "Venom Bolt", "own_ready": False,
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
    assert (lost.loss_class, lost.loss_ability, lost.deaths_before_loss) == (
        DeathClass.UNDER_ONE, "Venom Bolt", 4,
    )
    assert lost.boss_percent == "40,0"


# --- The wall


def test_a_kill_s_mark_states_no_boss_life() -> None:
    page = build_boss_page(two_nights())
    kill = page.wall.panels[1].points[1].pull

    assert (kill.outcome, kill.boss_percent, kill.loss_class) == (Outcome.KILL, None, None)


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


def test_a_phase_is_named_as_the_latest_night_names_it_whatever_the_order_of_the_rows() -> None:
    def rows(order: int) -> BossRows:
        old = pull("a16", 1, phase_id=2, phase_name="Stage Two (old)", reach_ms=120_000)
        new = pull("b17", 4, phase_id=2, phase_name="Stage Two", reach_ms=210_000)
        old_open = opening("a16", 1, 2, 100_000).model_copy(update={"name": "Stage Two (old)"})
        new_open = opening("b17", 4, 2, 180_000).model_copy(update={"name": "Stage Two"})
        forward = order == 0
        return boss_rows(
            nights=(night("a16", NIGHT_16), night("b17", NIGHT_17)) if forward
            else (night("b17", NIGHT_17), night("a16", NIGHT_16)),
            pulls=(old, new) if forward else (new, old),
            openings=(old_open, new_open) if forward else (new_open, old_open),
        )

    for order in (0, 1):
        page = build_boss_page(rows(order))
        (rule,) = page.wall.rules
        assert rule.phase == PhaseTag(phase_id=2, name="Stage Two")
        assert page.wall.phases == (PhaseTag(phase_id=2, name="Stage Two"),)
        # A pull's own tooltip keeps the name its own report gave.
        assert {point.pull.phase.name for panel in page.wall.panels for point in panel.points} == {
            "Stage Two (old)", "Stage Two",
        }


def test_a_phase_the_latest_night_leaves_unnamed_takes_the_next_older_night_s_name() -> None:
    old = pull("a16", 1, phase_id=2, phase_name="Stage Two", reach_ms=120_000)
    new = pull("b17", 4, phase_id=2, phase_name=None, reach_ms=210_000)
    new_open = opening("b17", 4, 2, 180_000).model_copy(update={"name": None})
    page = build_boss_page(
        boss_rows(
            nights=(night("a16", NIGHT_16), night("b17", NIGHT_17)),
            pulls=(old, new),
            openings=(opening("a16", 1, 2, 100_000), new_open),
        )
    )

    assert page.wall.rules[0].phase.name == "Stage Two"
    assert page.wall.phases == (PhaseTag(phase_id=2, name="Stage Two"),)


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


# --- What kills before the loss


def test_each_night_has_one_bar_of_its_counted_deaths_by_class() -> None:
    page = build_boss_page(
        two_nights(
            deaths=(
                died("a16", 1, "Emberkin", 1, 30_000, LabKind.ONE_SHOT),
                died("a16", 1, "Stonewake", 2, 40_000),
                died("a16", 3, "Emberkin", 1, 50_000),
                died("a16", 3, "Bríala", 2, 60_000, took_ms=1_400),
            ),
        )
    )
    sixteenth, seventeenth = page.killing.bars

    assert [(p.death_class, p.count, p.percent, p.tip_id) for p in sixteenth.parts] == [
        (DeathClass.ONE_SHOT, 1, 25, "tip-b0-one_shot"),
        (DeathClass.UNDER_ONE, 2, 50, "tip-b0-under_one"),
        (DeathClass.ONE_TO_THREE, 1, 25, "tip-b0-one_to_three"),
    ]
    assert sixteenth.deaths == 4
    # Each pull of the fixture counts four deaths before its loss, kill and reset included.
    assert sixteenth.per_pull == Spread(median="4", low="4", high="4", count=3)
    assert (seventeenth.parts, seventeenth.deaths) == ((), 0)


def test_the_median_of_counted_deaths_per_pull_reads_with_a_decimal_comma() -> None:
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(pull("a", 1, deaths_before_loss=2), pull("a", 2, deaths_before_loss=3)),
        )
    )

    assert page.killing.bars[0].per_pull == Spread(median="2,5", low="2", high="3", count=2)


def test_the_fall_is_a_class_of_the_legend_only_on_a_boss_read_for_falls() -> None:
    deaths = (died("a", 1, "Emberkin", 1, 30_000),)
    plain = build_boss_page(boss_rows(nights=(night("a"),), pulls=(pull("a", 1),), deaths=deaths))
    falls = build_boss_page(
        boss_rows(nights=(night("a"),), pulls=(pull("a", 1),), deaths=deaths, reads_falls=True)
    )

    assert DeathClass.FALL not in [count.death_class for count in plain.killing.legend]
    assert ClassCount(death_class=DeathClass.FALL, count=0) in falls.killing.legend


def test_an_ability_keeps_its_row_from_five_percent_of_one_night_and_the_rest_fold() -> None:
    """Twenty deaths on the 16th: one is five per cent, and keeps its row. Twenty-one on the
    17th: one is less, and folds into « autres »."""
    sixteenth = [died("a16", 1, "Emberkin", 1, 1_000 * n) for n in range(19)]
    sixteenth.append(died("a16", 1, "Emberkin", 2, 50_000, killing_ability_id=901,
                          ability_name="Acidic Expulsion"))
    seventeenth = [died("b17", 4, "Emberkin", 1, 1_000 * n) for n in range(20)]
    seventeenth.append(died("b17", 4, "Emberkin", 2, 50_000, killing_ability_id=902,
                            ability_name="Tail Lash"))
    page = build_boss_page(two_nights(deaths=(*sixteenth, *seventeenth)))

    assert [(k.ability, k.is_rest) for k in page.killing.killers] == [
        ("Venom Bolt", False), ("Acidic Expulsion", False), (None, True),
    ]
    rest = page.killing.killers[2]
    assert [cell.count for cell in rest.cells] == [0, 1]
    assert page.killing.killer_percent == 5


def test_killers_run_by_the_latest_night_then_by_every_night_then_by_name() -> None:
    page = build_boss_page(
        two_nights(
            deaths=(
                # Bolt: 3 on the 16th, then 1. Lash: none, then 2. Acid and Fang: 1, then 1
                # each, and apart only by name.
                *(died("a16", 1, "Emberkin", 1, 1_000 * n) for n in range(3)),
                died("b17", 4, "Emberkin", 1, 1_000),
                *(
                    died("b17", 4, "Emberkin", 2, 2_000 + n, killing_ability_id=902,
                         ability_name="Tail Lash")
                    for n in range(2)
                ),
                died("b17", 4, "Emberkin", 3, 3_000, killing_ability_id=903, ability_name="Fang"),
                died("b17", 4, "Emberkin", 3, 4_000, killing_ability_id=904, ability_name="Acid"),
                died("a16", 1, "Emberkin", 2, 5_000, killing_ability_id=904, ability_name="Acid"),
                died("a16", 1, "Emberkin", 3, 6_000, killing_ability_id=903, ability_name="Fang"),
            )
        )
    )

    assert [k.ability for k in page.killing.killers] == [
        "Tail Lash", "Venom Bolt", "Acid", "Fang",
    ]


def test_a_killer_is_named_as_the_latest_night_names_it() -> None:
    page = build_boss_page(
        two_nights(
            deaths=(
                died("a16", 1, "Emberkin", 1, 1_000, ability_name="Venom Bolt (old)"),
                died("b17", 4, "Emberkin", 1, 1_000),
            )
        )
    )

    assert [k.ability for k in page.killing.killers] == ["Venom Bolt"]


def test_a_fall_and_an_unnamed_death_each_have_a_row_of_their_own() -> None:
    page = build_boss_page(
        two_nights(
            deaths=(
                died("b17", 4, "Emberkin", 1, 1_000, LabKind.FALL, killing_ability_id=None,
                     ability_name=None),
                died("b17", 4, "Stonewake", 2, 2_000, LabKind.UNJUDGED, killing_ability_id=None,
                     ability_name=None),
            ),
            reads_falls=True,
        )
    )

    assert [(k.ability, k.is_fall, k.is_rest) for k in page.killing.killers] == [
        (None, True, False), (None, False, False),
    ]


def test_a_killer_s_cell_states_its_share_its_rate_and_what_its_tooltip_lists() -> None:
    page = build_boss_page(
        two_nights(
            deaths=(
                died("a16", 1, "Emberkin", 1, 1_000, LabKind.ONE_SHOT),
                died("a16", 3, "Emberkin", 2, 2_000),
                died("a16", 3, "Stonewake", 3, 3_000, killing_ability_id=901,
                     ability_name="Acid"),
                died("a16", 3, "Bríala", 4, 4_000, killing_ability_id=901, ability_name="Acid"),
            )
        )
    )

    # Two deaths each, none on the 17th: apart by name.
    acid, bolt = page.killing.killers
    sixteenth, seventeenth = bolt.cells
    assert (sixteenth.count, sixteenth.percent, sixteenth.rate) == (2, 50, "0,67")
    assert sixteenth.width == 100.0
    assert sixteenth.classes == (
        ClassCount(death_class=DeathClass.ONE_SHOT, count=1),
        ClassCount(death_class=DeathClass.UNDER_ONE, count=1),
    )
    assert (sixteenth.first, sixteenth.fights, sixteenth.tip_id) == (1, (1, 3), "tip-k1-n0")
    # The 17th counted no death: no share, an empty bar, and no tooltip.
    assert (seventeenth.count, seventeenth.percent, seventeenth.width) == (0, None, 0.0)
    assert (seventeenth.rate, seventeenth.tip_id) == ("0,00", None)
    assert acid.cells[0].tip_id == "tip-k0-n0"


def test_a_cell_s_bar_is_as_wide_as_its_share_of_the_largest_in_the_grid() -> None:
    page = build_boss_page(
        two_nights(
            deaths=(
                *(died("a16", 1, "Emberkin", 1, 1_000 * n) for n in range(3)),
                died("a16", 1, "Emberkin", 2, 9_000, killing_ability_id=901, ability_name="Acid"),
                died("b17", 4, "Emberkin", 1, 1_000),
                died("b17", 4, "Emberkin", 2, 2_000, killing_ability_id=901, ability_name="Acid"),
            )
        )
    )

    # Shares: Bolt 75 % then 50 %, Acid 25 % then 50 %; the largest is 75 %.
    bolt, acid = page.killing.killers
    assert [cell.width for cell in bolt.cells] == [100.0, 66.67]
    assert [cell.width for cell in acid.cells] == [33.33, 66.67]


# --- The players


def players_rows(**changes: Any) -> BossRows:
    values: dict[str, Any] = {
        "players": (
            played("a16", "Stonewake", 3, role="tank"),
            played("b17", "Stonewake", 2, role="tank"),
            played("a16", "Emberkin", 3, role="healer"),
            played("b17", "Emberkin", 2, role="damage"),
            played("b17", "Bríala", 2, role=None),
            played("a16", "Кириллица", 3, role="healer"),
            played("b17", "Кириллица", 1, role=None),
            played("a16", "Emberkin", 1, server="Dalaran"),
        ),
        "deaths": (
            died("a16", 3, "Emberkin", 2, 61_000, own_ready=True),
            died("a16", 1, "Emberkin", 1, 30_000),
            died("a16", 3, "Emberkin", 3, 62_000, LabKind.ATTRITION, ability_name=None,
                 killing_ability_id=None),
            died("b17", 4, "Stonewake", 1, 40_000),
        ),
    }
    return two_nights(**{**values, **changes})


def test_players_are_grouped_by_role_and_sorted_by_name_within_it() -> None:
    page = build_boss_page(players_rows())

    assert [(group.role, [(p.name, p.server) for p in group.players]) for group in page.roles] == [
        ("tank", [("Stonewake", "Hyjal")]),
        # A role the log gave on an earlier night stands where the latest gave none.
        ("healer", [("Кириллица", "Hyjal")]),
        ("damage", [("Emberkin", "Dalaran"), ("Emberkin", "Hyjal")]),
        (None, [("Bríala", "Hyjal")]),
    ]


def test_a_name_two_servers_share_says_so_and_a_name_alone_does_not() -> None:
    page = build_boss_page(players_rows())

    assert [
        (p.name, p.shares_name) for group in page.roles for p in group.players
    ] == [
        ("Stonewake", False), ("Кириллица", False), ("Emberkin", True), ("Emberkin", True),
        ("Bríala", False),
    ]


def test_a_player_s_night_counts_their_pulls_deaths_first_deaths_and_ready_defensives() -> None:
    page = build_boss_page(players_rows())
    emberkin = page.roles[2].players[1]
    sixteenth, seventeenth = emberkin.nights

    assert (sixteenth.pulls, sixteenth.per_pull, sixteenth.deaths) == (3, "1,00", 3)
    assert (sixteenth.first, sixteenth.ready, sixteenth.tip_id) == (1, 1, "tip-j2-n0")
    assert [(line.rank, line.fight_id, line.clock) for line in sixteenth.lines] == [
        (1, 1, "0:30"), (3, 3, "1:01"), (3, 3, "1:02"),
    ]
    assert [(line.first, line.ready) for line in sixteenth.lines] == [
        (True, False), (False, True), (False, False),
    ]
    assert sixteenth.lines[2].ability is None
    assert (seventeenth.pulls, seventeenth.per_pull, seventeenth.deaths) == (2, "0,00", 0)
    assert (seventeenth.tip_id, seventeenth.lines) == (None, ())


def test_a_night_a_player_did_not_play_states_nothing_for_them() -> None:
    page = build_boss_page(players_rows())
    other = page.roles[2].players[0]

    assert other.nights[1].pulls is None
    assert (other.nights[1].per_pull, other.nights[1].deaths) == (None, 0)


def five_nights(**changes: Any) -> BossRows:
    """One lost pull a night over five nights, oldest first: `n1` to `n5`."""
    values: dict[str, Any] = {
        "nights": tuple(
            night(f"n{day}", NIGHT_14 + (day - 1) * 86_400_000) for day in range(1, 6)
        ),
        "pulls": tuple(pull(f"n{day}", day, reach_ms=200_000) for day in range(1, 6)),
    }
    return boss_rows(**{**values, **changes})


def test_the_widest_tables_show_the_four_latest_nights_and_count_the_others() -> None:
    """Design `2026-12-23-lab-readability-design.md` section 3: at four columns a night, a
    fifth night no longer fits."""
    five, two = build_boss_page(five_nights()), build_boss_page(two_nights())

    assert [night.report_code for night in five.wide_nights] == ["n2", "n3", "n4", "n5"]
    assert five.left_out == 1
    # Every other table and chart keeps them all.
    assert len(five.nights) == len(five.heads) == len(five.wall.dots) == 5
    assert (two.wide_nights, two.left_out) == (two.nights, 0)


def test_a_player_of_none_of_the_four_latest_nights_has_no_row() -> None:
    page = build_boss_page(five_nights(
        players=(
            played("n1", "Emberkin", 1), played("n1", "Stonewake", 1, role="tank"),
            played("n5", "Stonewake", 1, role=None),
        ),
        deaths=(died("n1", 1, "Stonewake", 1, 30_000), died("n5", 5, "Stonewake", 1, 40_000)),
    ))

    [tanks] = page.roles
    [stonewake] = tanks.players
    # The role is still that of the latest night to give one, shown or not.
    assert (tanks.role, stonewake.name) == ("tank", "Stonewake")
    assert [(night.pulls, night.deaths) for night in stonewake.nights] == [
        (None, 0), (None, 0), (None, 0), (1, 1),
    ]
    assert [night.tip_id for night in stonewake.nights] == [None, None, None, "tip-j1-n3"]


# --- The adds

RAWLINGS, WRETCHES = 900_001, 900_002


def lived(
    code: str,
    fight_id: int,
    instance: int,
    arrival_ms: int,
    death_ms: int | None,
    wave: int,
    state: AddState,
    **changes: Any,
) -> AddLifeFacts:
    """A Blightscale Rawling's life unless `changes` says, its times from the pull's start."""
    values: dict[str, Any] = {
        "report_code": code, "fight_id": fight_id, "actor_id": 701, "game_id": RAWLINGS,
        "name": "Blightscale Rawling", "instance": instance, "arrival_ms": arrival_ms,
        "death_ms": death_ms, "wave": wave, "state_at_loss": state,
    }
    return AddLifeFacts(**{**values, **changes})


KILLED, ALIVE, AFTER = AddState.KILLED, AddState.ALIVE, AddState.AFTER_LOSS

# On `two_nights`: pull 1 lost at 120 s, pull 3 at 150 s, pull 4 at 210 s, pull 5 a kill.
LIVES = (
    lived("a16", 1, 0, 40_000, 52_000, 1, KILLED),
    lived("a16", 1, 1, 41_000, 130_000, 1, ALIVE),
    lived("a16", 1, 2, 134_000, None, 2, AFTER),
    lived("a16", 3, 0, 40_000, 47_000, 1, KILLED),
    lived("a16", 3, 1, 42_000, 60_000, 1, KILLED),
    lived("a16", 3, 2, 43_000, 70_000, 1, KILLED),
    lived("b17", 4, 0, 39_000, 50_000, 1, KILLED),
    lived("b17", 4, 1, 134_000, 150_000, 2, KILLED),
    lived("b17", 5, 0, 70_000, None, 1, ALIVE, actor_id=702, game_id=WRETCHES,
          name="Blightscale Wretch"),
)


def test_a_type_is_shown_once_an_add_of_it_arrived_before_a_loss_the_most_first() -> None:
    page = build_boss_page(two_nights(adds=LIVES))
    late = build_boss_page(two_nights(adds=(lived("a16", 1, 2, 134_000, None, 2, AFTER),)))

    assert page.adds.wave_gap == "14"
    assert [(kind.name, kind.arrived, kind.after_loss) for kind in page.adds.types] == [
        ("Blightscale Rawling", 7, 1), ("Blightscale Wretch", 1, 0),
    ]
    assert late.adds.types == ()


def test_a_wave_s_cell_states_its_adds_per_pull_killed_arrival_and_life_before_the_loss() -> None:
    page = build_boss_page(two_nights(adds=LIVES))
    rawling = page.adds.types[0]
    sixteenth, seventeenth = rawling.waves[0].cells

    assert [line.wave for line in rawling.waves] == [1, 2]
    # Two of the 16th's three pulls saw the first wave: two adds, then three.
    assert sixteenth.model_dump() == {
        "pulls": 2, "night_pulls": 3, "arrived": 5,
        "per_pull": {"median": "2,5", "low": "2", "high": "3", "count": 2},
        "killed": 80,
        "arrival": {"median": "0:41", "low": "0:40", "high": "0:43", "count": 5},
        "life": {"median": "0:15", "low": "0:07", "high": "0:27", "count": 4},
        "tip_id": "tip-w0-1-n0",
    }
    assert (seventeenth.pulls, seventeenth.night_pulls, seventeenth.killed) == (1, 2, 100)
    assert seventeenth.life == Spread(median="0:11", low="0:11", high="0:11", count=1)
    assert seventeenth.tip_id == "tip-w0-1-n1"


def test_a_wave_a_night_saw_none_of_before_its_losses_is_empty_and_has_no_tooltip() -> None:
    page = build_boss_page(two_nights(adds=LIVES))
    # The 16th's second wave came after pull 1's loss.
    empty = page.adds.types[0].waves[1].cells[0]
    wretch = page.adds.types[1].waves[0].cells[1]

    assert (empty.pulls, empty.arrived, empty.per_pull, empty.killed, empty.tip_id) == (
        0, 0, None, None, None,
    )
    # Alive at the kill: none killed, so no life to state.
    assert (wretch.killed, wretch.life) == (0, None)
    assert wretch.arrival == Spread(median="1:10", low="1:10", high="1:10", count=1)


def test_a_wave_of_none_of_the_four_latest_nights_has_no_row_and_keeps_its_lanes() -> None:
    page = build_boss_page(five_nights(adds=(
        lived("n1", 1, 0, 40_000, 52_000, 1, KILLED),
        lived("n1", 1, 1, 90_000, 95_000, 2, KILLED),
        lived("n5", 5, 0, 41_000, 60_000, 1, KILLED),
        lived("n1", 1, 0, 70_000, None, 1, ALIVE, actor_id=702, game_id=WRETCHES,
              name="Blightscale Wretch"),
    )))
    rawlings, wretches = page.adds.types

    assert [(line.wave, [cell.arrived for cell in line.cells]) for line in rawlings.waves] == [
        (1, [0, 0, 0, 1]),
    ]
    assert rawlings.arrived == 3
    assert len(rawlings.lanes) == len(wretches.lanes) == 5
    # Seen on the oldest night alone: no wave to show, and its lane still says where it was.
    assert (wretches.arrived, wretches.waves) == (1, ())


def test_every_pull_has_a_lane_overlaps_take_tracks_and_a_loss_is_marked() -> None:
    page = build_boss_page(two_nights(adds=LIVES))
    lanes = page.adds.types[0].lanes

    # Every pull of every night, a lane with no add included; the axis is 300 s.
    assert [(lane.pull.fight_id, lane.height, lane.loss_left) for lane in lanes] == [
        (1, 2 * TRACK_PX, 40.0), (2, TRACK_PX, None), (3, 3 * TRACK_PX, 50.0),
        (4, TRACK_PX, 70.0), (5, TRACK_PX, None),
    ]
    assert [
        (bar.left, bar.width, bar.top, bar.wave, bar.died, bar.after_loss)
        for bar in lanes[0].bars
    ] == [
        (13.33, 4.0, 0, 1, True, False),
        (13.67, 29.67, TRACK_PX, 1, True, False),
        # The first track is free again once the first add has died.
        (44.67, 55.33, 0, 2, False, True),
    ]


def test_a_bar_runs_to_the_add_s_death_or_to_its_pull_s_end() -> None:
    page = build_boss_page(two_nights(adds=LIVES))
    died, _, late = page.adds.types[0].lanes[0].bars

    assert (died.tip_id, died.arrival, died.end, died.life) == (
        "tip-a0-n0-p1-0", "0:40", "0:52", "0:12",
    )
    assert (late.tip_id, late.end, late.life) == ("tip-a0-n0-p1-2", "5:00", "2:46")


def test_a_name_two_types_bear_is_marked_so_that_the_page_adds_their_game_ids() -> None:
    # Two add types under one name no boss bears (an NPC bearing a boss's name is no add).
    twins = (
        lived("b17", 4, 0, 10_000, None, 1, ALIVE, actor_id=801, game_id=900_801,
              name="Blightscale Spawn"),
        lived("b17", 4, 0, 20_000, None, 1, ALIVE, actor_id=802, game_id=900_802,
              name="Blightscale Spawn"),
    )
    page = build_boss_page(two_nights(adds=(*twins, *LIVES)))

    assert [(kind.game_id, kind.shares_name) for kind in page.adds.types] == [
        # One arrival each: the Spawns before the Wretch by name.
        (RAWLINGS, False), (900_801, True), (900_802, True), (WRETCHES, False),
    ]


def test_an_add_arriving_as_another_dies_takes_its_track() -> None:
    page = build_boss_page(
        two_nights(
            adds=(
                lived("a16", 1, 0, 40_000, 52_000, 1, KILLED),
                lived("a16", 1, 1, 52_000, 60_000, 1, KILLED),
            )
        )
    )

    assert [bar.top for bar in page.adds.types[0].lanes[0].bars] == [0, 0]


def test_the_type_with_the_most_arrivals_comes_first_whatever_its_name() -> None:
    wretch: dict[str, Any] = {"actor_id": 702, "game_id": WRETCHES, "name": "Blightscale Wretch"}
    page = build_boss_page(
        two_nights(
            adds=(
                lived("a16", 1, 0, 40_000, None, 1, ALIVE, **wretch),
                lived("a16", 1, 1, 41_000, None, 1, ALIVE, **wretch),
                lived("a16", 1, 2, 42_000, None, 1, ALIVE),
            )
        )
    )

    assert [kind.name for kind in page.adds.types] == [
        "Blightscale Wretch", "Blightscale Rawling",
    ]


# --- Damage by target and phase

ULATEK = 257_758


def spent(code: str, fight_id: int, phase_id: int | None, ms: int) -> PhaseTimeFacts:
    return PhaseTimeFacts(
        report_code=code, fight_id=fight_id, phase_id=phase_id,
        phase_name=None if phase_id is None else PHASES.get(phase_id), spent_ms=ms,
    )


def took(
    code: str, fight_id: int, phase_id: int, game_id: int, damage: int
) -> TargetDamageFacts:
    return TargetDamageFacts(
        report_code=code, fight_id=fight_id, phase_id=phase_id, game_id=game_id,
        name="Ula'tek" if game_id == ULATEK else "Blightscale Rawling",
        is_boss=game_id == ULATEK, damage=damage,
    )


def dealt_by(
    code: str, name: str, phase_id: int, game_id: int, damage: int
) -> PlayerDamageFacts:
    return PlayerDamageFacts(
        report_code=code, name=name, server="Hyjal", phase_id=phase_id, game_id=game_id,
        is_boss=game_id == ULATEK, damage=damage,
    )


# On `two_nights`: each pull's time in each phase, then our damage to each target in it.
SPENT = (
    spent("a16", 1, 1, 120_000),
    spent("a16", 2, 1, 174_000), spent("a16", 2, 2, 126_000),
    spent("a16", 3, 1, 145_000), spent("a16", 3, 2, 5_000),
    spent("b17", 4, 1, 174_000), spent("b17", 4, 2, 36_000),
    spent("b17", 5, 1, 174_000), spent("b17", 5, 2, 126_000),
)
TARGETS = (
    took("a16", 1, 1, ULATEK, 12_000_000), took("a16", 1, 1, RAWLINGS, 2_400_000),
    took("a16", 2, 1, ULATEK, 17_400_000), took("a16", 2, 2, ULATEK, 25_200_000),
    took("a16", 3, 1, ULATEK, 29_000_000), took("a16", 3, 1, RAWLINGS, 1_450_000),
    took("a16", 3, 2, ULATEK, 1_000_000),
    took("b17", 4, 1, ULATEK, 34_800_000), took("b17", 4, 2, ULATEK, 7_200_000),
    took("b17", 4, 2, RAWLINGS, 360_000),
    took("b17", 5, 1, ULATEK, 34_800_000), took("b17", 5, 2, ULATEK, 25_200_000),
)
PLAYERS = (
    played("a16", "Emberkin", 3), played("b17", "Emberkin", 2),
    played("a16", "Stonewake", 3, role="tank"), played("b17", "Stonewake", 2, role="tank"),
    played("b17", "Bríala", 2, role="healer"),
)
DEALT = (
    dealt_by("a16", "Emberkin", 1, ULATEK, 600), dealt_by("a16", "Emberkin", 1, RAWLINGS, 400),
    dealt_by("b17", "Emberkin", 1, ULATEK, 900), dealt_by("b17", "Emberkin", 1, RAWLINGS, 100),
    dealt_by("a16", "Emberkin", 2, ULATEK, 1_000),
    dealt_by("a16", "Stonewake", 1, RAWLINGS, 300), dealt_by("a16", "Stonewake", 1, ULATEK, 100),
)


def damage_rows() -> BossRows:
    """The add lives give the add types: the Rawlings and the Wretches."""
    return two_nights(
        adds=LIVES, phase_time=SPENT, targets=TARGETS, players=PLAYERS, player_damage=DEALT
    )


def test_the_section_s_phases_are_those_some_pull_spent_ten_seconds_in() -> None:
    page = build_boss_page(damage_rows())
    short = build_boss_page(
        two_nights(
            adds=LIVES, phase_time=(spent("a16", 1, 1, 9_999),), targets=TARGETS,
            players=PLAYERS, player_damage=DEALT,
        )
    )
    floor = build_boss_page(two_nights(phase_time=(spent("a16", 1, 1, 10_000),)))

    assert page.damage.floor == "10"
    assert page.damage.phases == (
        PhaseTag(phase_id=1, name="Stage One"), PhaseTag(phase_id=2, name="Stage Two"),
    )
    # No phase to head a column: no table of the raid, and none of shares.
    assert (short.damage.phases, short.damage.raid, short.damage.shares) == ((), (), ())
    assert floor.damage.phases == (PhaseTag(phase_id=1, name="Stage One"),)


def test_a_target_s_rate_is_a_median_over_the_night_s_pulls_timed_in_the_phase() -> None:
    page = build_boss_page(damage_rows())
    stage_one, stage_two = page.damage.raid

    assert [(line.name, line.part_of_boss) for line in stage_one.targets] == [
        ("Ula'tek", True), ("Blightscale Rawling", False),
    ]
    boss, rawling = (line.cells for line in stage_one.targets)
    assert boss[0].rate == Spread(median="100,0 k", low="100,0 k", high="200,0 k", count=3)
    assert boss[1].rate == Spread(median="200,0 k", low="200,0 k", high="200,0 k", count=2)
    assert boss[0].tip_id == "tip-d0-0-n0"
    # A pull that dealt the target nothing in the phase counts as nothing.
    assert rawling[0].rate == Spread(median="10,0 k", low="0", high="20,0 k", count=3)
    assert rawling[1].rate == Spread(median="0", low="0", high="0", count=2)
    # Pull 3 spent 5 s in Stage Two: under the floor, it is left out of that phase.
    assert [cell.rate for cell in stage_two.targets[1].cells] == [
        Spread(median="0", low="0", high="0", count=1),
        Spread(median="5,0 k", low="0", high="10,0 k", count=2),
    ]
    assert stage_two.targets[0].cells[0].rate == Spread(
        median="200,0 k", low="200,0 k", high="200,0 k", count=1
    )


def test_a_player_s_share_of_an_add_type_is_of_their_damage_to_enemies_that_night() -> None:
    page = build_boss_page(damage_rows())
    (rawlings,) = page.damage.shares

    assert rawlings.name == "Blightscale Rawling"
    # Phase by phase, and night by night within a phase; nothing where they dealt nothing.
    assert [
        (group.role, [(line.name, line.cells) for line in group.players])
        for group in rawlings.groups
    ] == [
        ("tank", [("Stonewake", (75, None, None, None))]),
        ("healer", [("Bríala", (None, None, None, None))]),
        ("damage", [("Emberkin", (40, 10, 0, None))]),
    ]


def test_a_pull_counts_in_a_phase_s_rate_from_exactly_ten_seconds_in_it() -> None:
    page = build_boss_page(
        two_nights(
            phase_time=(spent("a16", 1, 1, 9_999), spent("a16", 2, 1, 10_000)),
            targets=(
                took("a16", 1, 1, ULATEK, 9_999_000), took("a16", 2, 1, ULATEK, 1_000_000),
            ),
        )
    )

    boss = page.damage.raid[0].targets[0].cells
    assert boss[0].rate == Spread(median="100,0 k", low="100,0 k", high="100,0 k", count=1)
    # The other night spent no time in the phase: no rate, and no tip to show one.
    assert boss[1] == TargetCell(rate=None, tip_id=None)


def test_a_night_whose_only_pull_in_a_phase_is_under_the_floor_has_no_rate_there() -> None:
    page = build_boss_page(
        two_nights(
            phase_time=(spent("a16", 1, 1, 5_000), spent("b17", 4, 1, 120_000)),
            targets=(
                took("a16", 1, 1, ULATEK, 1_000_000), took("b17", 4, 1, ULATEK, 12_000_000),
            ),
        )
    )

    short, timed = page.damage.raid[0].targets[0].cells
    assert short == TargetCell(rate=None, tip_id=None)
    assert timed.rate == Spread(median="100,0 k", low="100,0 k", high="100,0 k", count=1)
    assert timed.tip_id == "tip-d0-0-n1"


def test_the_bosses_head_the_raid_s_table_whatever_they_took() -> None:
    page = build_boss_page(
        two_nights(
            adds=LIVES,
            phase_time=(spent("a16", 1, 1, 120_000),),
            targets=(took("a16", 1, 1, ULATEK, 1_000), took("a16", 1, 1, RAWLINGS, 2_000_000)),
        )
    )

    assert [line.part_of_boss for line in page.damage.raid[0].targets] == [True, False]


def test_the_add_type_we_hit_hardest_heads_the_shares_whatever_its_name() -> None:
    wretch = TargetDamageFacts(
        report_code="a16", fight_id=1, phase_id=1, game_id=WRETCHES,
        name="Blightscale Wretch", is_boss=False, damage=900,
    )
    page = build_boss_page(
        two_nights(
            adds=LIVES,
            phase_time=SPENT,
            targets=(*TARGETS, wretch),
            players=PLAYERS,
            player_damage=(*DEALT, dealt_by("a16", "Emberkin", 1, WRETCHES, 900)),
        )
    )

    # 900 on the Wretches against 800 on the Rawlings: the Wretches first, though later by
    # name.
    assert [kind.name for kind in page.damage.shares] == [
        "Blightscale Wretch", "Blightscale Rawling",
    ]


def test_a_name_borne_by_two_add_types_is_followed_by_the_id_in_every_phase_table() -> None:
    """Decision 22: each Spawn is hit in one phase only, so no phase table holds both, and
    the name is still shared across the section."""
    first, second = 900_011, 900_012

    def spawn(game_id: int, phase_id: int) -> TargetDamageFacts:
        return TargetDamageFacts(
            report_code="a16", fight_id=1, phase_id=phase_id, game_id=game_id,
            name="Blightscale Spawn", is_boss=False, damage=1_000_000,
        )

    page = build_boss_page(
        two_nights(
            adds=(
                lived("a16", 1, 0, 40_000, 52_000, 1, KILLED),
                lived("a16", 1, 0, 40_000, 52_000, 1, KILLED, actor_id=711, game_id=first,
                      name="Blightscale Spawn"),
                lived("a16", 1, 0, 40_000, 52_000, 1, KILLED, actor_id=712, game_id=second,
                      name="Blightscale Spawn"),
            ),
            phase_time=(spent("a16", 1, 1, 120_000), spent("a16", 1, 2, 120_000)),
            targets=(
                took("a16", 1, 1, RAWLINGS, 500_000), spawn(first, 1), spawn(second, 2),
            ),
        )
    )

    stage_one, stage_two = page.damage.raid
    assert [(line.game_id, line.shares_name) for line in stage_one.targets] == [
        (first, True), (RAWLINGS, False),
    ]
    assert [(line.game_id, line.shares_name) for line in stage_two.targets] == [(second, True)]


def test_a_target_with_no_add_life_is_a_part_of_the_boss_and_never_an_add_type() -> None:
    """Design section 13: an NPC the add judgement left out, here one bearing the boss's
    name, heads the raid's table with the boss whatever it took. It is never an add type in
    the players' shares, and their damage to it still counts in their whole."""
    namesake = 900_903
    page = build_boss_page(
        two_nights(
            adds=LIVES,
            phase_time=(spent("a16", 1, 1, 120_000),),
            targets=(
                took("a16", 1, 1, ULATEK, 1_000_000),
                TargetDamageFacts(
                    report_code="a16", fight_id=1, phase_id=1, game_id=namesake,
                    name="Ula'tek", is_boss=False, damage=6_000_000,
                ),
                took("a16", 1, 1, RAWLINGS, 9_000_000),
            ),
            players=PLAYERS,
            player_damage=(
                dealt_by("a16", "Emberkin", 1, RAWLINGS, 400),
                dealt_by("a16", "Emberkin", 1, namesake, 600),
            ),
        )
    )

    # It took more than the boss and less than the Rawlings: it heads with the boss.
    assert [(line.game_id, line.part_of_boss) for line in page.damage.raid[0].targets] == [
        (namesake, True), (ULATEK, True), (RAWLINGS, False),
    ]
    # Two rows bear « Ula'tek »: both are flagged, the Rawlings is not.
    assert [(line.game_id, line.shares_name) for line in page.damage.raid[0].targets] == [
        (namesake, True), (ULATEK, True), (RAWLINGS, False),
    ]
    # No add type, though its 600 is the most a player dealt any NPC.
    assert [kind.game_id for kind in page.damage.shares] == [RAWLINGS]
    # Emberkin's 400 on the Rawlings is 40 % of the 1,000 they dealt every NPC.
    (rawlings,) = page.damage.shares
    assert [(line.name, line.cells) for group in rawlings.groups for line in group.players] == [
        ("Stonewake", (None, None)), ("Bríala", (None, None)), ("Emberkin", (40, None)),
    ]


# --- The spells and the monsters the page explains


def test_the_page_explains_the_abilities_it_has_a_row_for_over_all_our_nights() -> None:
    """Twenty deaths a night: an ability of one death in forty has no row, so no tooltip."""
    many = [died("a16", 1, "Emberkin", 1, 1_000 * n) for n in range(20)]
    more = [died("b17", 4, "Emberkin", 1, 1_000 * n, LabKind.ONE_SHOT) for n in range(30)]
    acid = died("b17", 4, "Emberkin", 1, 90_000, killing_ability_id=901, ability_name="Acid")
    page = build_boss_page(two_nights(
        deaths=(*many, *more, acid),
        glossary=Glossary(reviewed="23/12/2026", spells={901: "Une flaque."}),
    ))

    assert [(line.ability, line.ability_id) for line in page.killing.killers] == [
        ("Venom Bolt", 900), (None, None)
    ]
    assert {key: each.deaths for key, each in page.spells.items()} == {900: 50}
    assert page.spells[900].classes == (
        ClassCount(death_class=DeathClass.ONE_SHOT, count=30),
        ClassCount(death_class=DeathClass.UNDER_ONE, count=20),
    )
    assert page.reviewed == "23/12/2026"


def test_the_page_explains_each_monster_it_names_and_has_something_to_say_of() -> None:
    page = build_boss_page(two_nights(
        adds=LIVES,
        glossary=Glossary(reviewed="23/12/2026", npcs={WRETCHES: "Soigne les autres."}),
    ))

    assert {key: each.sentence for key, each in page.mobs.items()} == {
        WRETCHES: "Soigne les autres."
    }

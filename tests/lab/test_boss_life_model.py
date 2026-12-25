# ABOUTME: The boss's life as a view: the curve's coordinates, the key moments and the adds.
# ABOUTME: Lives in, a frozen section out; every figure is formatted here and tested here.

import pytest

from tests.lab.life_views import (
    BEFORE,
    EARLIER,
    HOUND,
    KILLS,
    OURS,
    PHASES,
    WARDEN,
    add,
    close_phases,
    life_rows,
    lived,
    lone_life,
    night,
    rich_life,
    unread_life,
    view,
)
from wowperf.lab.boss_life import LifeState, Moment, NightLives, PullLife
from wowperf.lab.boss_life_model import (
    BossLifeView,
    Curve,
    KeyMoment,
    NightAt,
    SideCell,
    StillText,
)
from wowperf.lab.figures import Spread
from wowperf.lab.nights import Tone
from wowperf.lab.reach import Outcome

CODE = "abc123"


def curve_of(life: BossLifeView) -> Curve:
    assert life.curve is not None
    return life.curve


def points(line: str) -> list[tuple[float, float]]:
    found = [each.split(",") for each in line.split()]
    return [(float(left), float(top)) for left, top in found]


@pytest.mark.parametrize("state", [LifeState.TOO_FEW, LifeState.NOT_ONE_LIFE])
def test_a_life_that_cannot_be_read_is_its_state_and_nothing_drawn(state: LifeState) -> None:
    found = unread_life(state)

    assert found.state is state
    assert (found.curve, found.moments, found.adds, found.still) == (None, (), (), ())


def test_the_section_counts_what_it_is_read_on() -> None:
    found = rich_life()

    assert (found.pulls, found.unproven, found.unsized) == (3, 1, 2)
    assert (found.kills, found.unread_kills) == (3, 2)
    assert found.night.tone is Tone.LATEST
    assert found.before is not None and found.before.report_code == EARLIER


def test_a_night_before_whose_life_is_not_read_is_not_named() -> None:
    before = night({}, EARLIER).model_copy(update={"state": LifeState.NOT_ONE_LIFE})

    assert view(life_rows(before=before)).before is None


@pytest.mark.parametrize(
    ("before", "named", "unread"),
    [
        (None, None, None),
        (night(dict(enumerate(BEFORE, start=1)), EARLIER), EARLIER, None),
        (night({}, EARLIER).model_copy(update={"state": LifeState.TOO_FEW}), None, EARLIER),
    ],
    ids=["no night before", "read", "not read"],
)
def test_the_night_before_is_said_to_be_read_or_not(
    before: NightLives | None, named: str | None, unread: str | None
) -> None:
    found = view(life_rows(before=before))

    assert (None if found.before is None else found.before.report_code) == named
    assert (None if found.unread_before is None else found.unread_before.report_code) == unread


def test_the_time_ends_with_our_longest_pull_and_the_life_with_a_mark_below_the_lowest() -> None:
    """The longest is 240 s; a kill is down to 40 % by then, and stands on the mark."""
    found = curve_of(rich_life())

    assert [tick.clock for tick in found.ticks] == ["0:00", "1:00", "2:00", "3:00", "4:00"]
    assert [level.percent for level in found.levels] == [100, 90, 80, 70, 60, 50, 40]
    assert (found.levels[0].top, found.levels[-1].top) == (0, 100)


def test_each_median_is_drawn_through_the_middle_of_its_own_side() -> None:
    """Ten seconds in, the median pull has 96.4 % left tonight and 96.7 % the night before, and
    the median kill 95.8 %. The scale holds sixty points, from 100 down to 40 %."""
    drawn = curve_of(rich_life())

    assert points(drawn.ours)[2] == (4.17, 6)
    assert points(drawn.before)[2] == (4.17, 5.5)
    assert points(drawn.kills)[2] == (4.17, 7)


def test_each_part_of_the_curve_stands_where_its_moment_and_its_life_put_it() -> None:
    """The axis is 240 s long: a step is 2.08 % of it, and P2 opens at 100 s."""
    drawn = curve_of(rich_life())

    assert [points(pull.points)[2] for pull in drawn.pulls] == [(4.17, 6), (4.17, 6), (4.17, 6.33)]
    # Lost at 150 s with 62 % left, over at 60 s with 78.4 %, and killed at 240 s with 60 %.
    assert [(pull.left, pull.top) for pull in drawn.pulls] == [
        (62.5, 63.33), (25, 36), (100, 66.67)
    ]
    assert [(rule.name, rule.left) for rule in drawn.rules] == [
        ("P2", 41.67), ("intermission", 83.33)
    ]
    assert (drawn.strips[2].left, drawn.strips[2].width) == (4.17, 2.08)
    assert (drawn.levels[3].percent, drawn.levels[3].top) == (70, 50)


def test_what_a_kill_does_past_our_longest_pull_does_not_stretch_the_scale() -> None:
    short = night({2: lived(1.8, 60)})

    # At 55 s, the lowest kill still has 75.8 %; it ends at 40 %.
    assert curve_of(view(life_rows(short))).levels[-1].percent == 70


def test_a_pull_hardly_started_still_has_a_scale() -> None:
    found = curve_of(view(life_rows(night({2: lived(0, 5)}), kills=())))

    assert [level.percent for level in found.levels] == [100, 90]


def test_each_pull_ends_on_a_mark_at_its_loss_that_opens_it() -> None:
    first, second, third = curve_of(rich_life()).pulls

    assert [(p.attempt, p.clock, p.percent) for p in (first, second, third)] == [
        (1, "2:30", "62,0"), (2, "1:00", "78,4"), (3, "4:00", "60,0")
    ]
    assert first.link.endswith("abc123#fight=1")
    # 78.4 % of life is 21.6 points down a scale of 60, and 60 s a quarter of the way.
    assert (second.left, second.top) == (25, 36)
    assert points(second.points)[0] == (0, 0)
    assert points(second.points)[-1] == (25, 36)
    assert len({p.tip_id for p in (first, second, third)}) == 3


def test_a_pull_is_lost_reset_or_a_kill_as_its_row_says() -> None:
    drawn = curve_of(rich_life())

    assert [pull.outcome for pull in drawn.pulls] == [Outcome.LOST, Outcome.RESET, Outcome.KILL]


def test_the_band_runs_along_the_highest_kill_and_back_along_the_lowest() -> None:
    found = points(curve_of(rich_life()).band)
    half = len(found) // 2

    # A step in, at 98 % and 97.8 %; the last step before 240 s, at 50 % and 40 %.
    assert found[1] == (2.08, 3.33) and found[-2] == (2.08, 3.67)
    assert found[half - 1] == (97.92, 83.33) and found[half] == (97.92, 100)


def test_the_kills_are_drawn_while_every_one_of_them_is_going() -> None:
    short = [*KILLS[:2], lived(2.2, 100, floor=40)]
    found = curve_of(view(life_rows(kills=short)))

    assert points(found.kills)[-1][0] == pytest.approx(100 * 95 / 240, abs=0.01)
    assert found.strips[19].kills is not None and found.strips[20].kills is None


def test_our_medians_stop_where_fewer_than_three_pulls_are_going() -> None:
    found = curve_of(rich_life())

    # The second pull is lost at 60 s, and the third longest of the night before at 140 s.
    assert points(found.ours)[-1][0] == pytest.approx(100 * 55 / 240, abs=0.01)
    assert points(found.before)[-1][0] == pytest.approx(100 * 135 / 240, abs=0.01)


def test_the_night_before_stays_in_the_box_where_it_outlasts_our_longest_pull() -> None:
    """At 60 s, where the axis ends, the night before falls from 71.4 % to 68.8 %."""
    before = night({n: lived(2.6, 160) for n in (1, 2, 3)}, EARLIER)
    drawn = curve_of(view(life_rows(night({2: lived(1.0, 60)}), before=before, kills=())))

    assert all(0 <= top <= 100 for _, top in points(drawn.before))
    assert points(drawn.before)[-1][0] == 100


def test_a_moment_says_each_side_and_what_it_stands_on() -> None:
    strips = curve_of(rich_life()).strips

    assert strips[2].clock == "0:10"
    assert strips[2].ours == NightAt(percent="96,4", pulls=3)
    assert strips[2].before == NightAt(percent="96,7", pulls=4)
    assert strips[2].kills == Spread(median="95,8", low="95,6", high="96,0", count=3)
    assert (strips[12].ours, strips[28].before) == (None, None)


def test_the_moments_cover_the_whole_width_and_no_more() -> None:
    """The longest pull is 62 s: the last step has two seconds left of it."""
    strips = curve_of(view(life_rows(night({2: lived(1.8, 62)})))).strips

    assert len(strips) == 13
    assert strips[0].left == 0
    assert strips[-1].left + strips[-1].width == pytest.approx(100)
    assert strips[-1].width == pytest.approx(100 * 2 / 62, abs=0.02)


def test_a_line_is_drawn_where_our_pulls_opened_a_phase_past_the_start() -> None:
    late = night({1: lived(1.8, 240), 2: lived(1.8, 240, opened_s={1: 0, 2: 120})})

    # P2 opens at 100 s and at 120 s, and the intermission in the first pull alone.
    rules = curve_of(view(life_rows(late))).rules
    assert [rule.name for rule in rules] == ["P2", "intermission"]
    assert [rule.left for rule in rules] == pytest.approx([45.83, 83.33])


def test_phases_are_named_in_the_order_they_open_and_the_close_ones_on_two_lines() -> None:
    """The intermission opens at 100 s and P2 at 130 s: an eighth of the axis apart."""
    drawn = curve_of(close_phases())

    assert [(rule.name, rule.left, rule.top) for rule in drawn.rules] == [
        ("intermission", 41.67, 0), ("P2", 54.17, 16)
    ]
    assert drawn.rule_height == 32


def test_phases_that_open_a_quarter_of_the_axis_apart_are_named_on_one_line() -> None:
    ours = night({1: lived(1.8, 240, opened_s={1: 0, 2: 100, 3: 160})})
    drawn = curve_of(view(life_rows(ours, kills=())))

    assert [(rule.name, rule.top) for rule in drawn.rules] == [("P2", 0), ("intermission", 0)]
    assert drawn.rule_height == 16


def test_a_stretch_is_said_where_a_pull_of_ours_entered_it() -> None:
    """The kills' median stops at 45 % by 135 s."""
    assert rich_life().still == (StillText(start="2:10", end="4:35"),)
    assert view(life_rows(night({2: lived(1.8, 130)}))).still == ()
    assert view(life_rows(night({2: lived(1.8, 131)}))).still != ()


def test_each_phase_past_the_first_that_anyone_reached_is_a_key_moment() -> None:
    second, third, fourth = rich_life().moments

    assert second == KeyMoment(
        phase="P2", ours_opening="1:40", kills_opening="1:40",
        ours=NightAt(percent="63,0", pulls=2), before=NightAt(percent="68,0", pulls=3),
        kills=Spread(median="58,0", low="56,0", high="60,0", count=3), within=0,
    )
    assert (third.phase, third.ours_opening, third.ours) == ("intermission", "3:20", NightAt(
        percent="60,0", pulls=1
    ))
    assert fourth == KeyMoment(
        phase="P3", ours_opening=None, kills_opening="4:30", ours=None, before=None,
        kills=Spread(median="45,0", low="40,0", high="50,0", count=3), within=None,
    )


def test_a_phase_only_the_kills_reached_has_no_figure_of_ours() -> None:
    [second] = view(life_rows(night({2: lived(1.8, 60)}), kills=KILLS)).moments[:1]

    assert (second.ours_opening, second.ours, second.before, second.within) == (
        None, None, None, None
    )
    assert second.kills_opening == "1:40"


def test_a_phase_the_night_before_alone_opened_keeps_its_figure() -> None:
    before = night(dict(enumerate(BEFORE, start=1)), EARLIER)

    [second] = view(life_rows(night({2: lived(1.8, 60)}), before=before, kills=())).moments

    assert second == KeyMoment(
        phase="P2", ours_opening=None, kills_opening=None, ours=None,
        before=NightAt(percent="68,0", pulls=3), kills=None, within=None,
    )


def test_a_pull_level_with_the_highest_kill_is_in_the_range() -> None:
    ours = night({1: lived(2, 150), 2: lived(1.99, 150), 3: lived(2.5, 150)})

    [second] = view(life_rows(ours, kills=[lived(2, 150), lived(2.1, 150)])).moments

    assert second.kills is not None and second.kills.high == "60,0"
    assert second.within == 2


@pytest.mark.parametrize(
    ("highest", "left", "within"), [(65.8, 65.84, 1), (65.8, 65.86, 0), (65.76, 65.8, 1)]
)
def test_a_pull_is_in_the_range_by_the_figures_the_page_prints(
    highest: float, left: float, within: int
) -> None:
    def opened_at(life: float) -> PullLife:
        return lived(1.8, 150).model_copy(update={"openings": {2: Moment(100_000, life)}})

    kills = [opened_at(highest)] * 3
    [second] = view(life_rows(night({1: opened_at(left)}), kills=kills)).moments

    assert second.within == within


def test_a_phase_opens_at_the_median_moment_of_each_side() -> None:
    def opening_at(*seconds: int) -> list[PullLife]:
        return [lived(2, 240, opened_s={1: 0, 2: second}) for second in seconds]

    ours = night(dict(enumerate(opening_at(100, 110, 150), start=1)))

    [second] = view(life_rows(ours, kills=opening_at(90, 95, 130))).moments

    assert (second.ours_opening, second.kills_opening) == ("1:50", "1:35")
    assert second.ours == NightAt(percent="56,0", pulls=3)


def test_a_boss_that_names_no_phase_has_no_key_moment() -> None:
    ours = night({1: lived(1.8, 150, opened_s={})})
    kills = [lived(2, 300, opened_s={})] * 3

    assert view(life_rows(ours, kills=kills), phases={}).moments == ()


def test_a_phase_the_boss_does_not_name_draws_no_line() -> None:
    found = view(life_rows(night(OURS)), phases={})

    assert (curve_of(found).rules, found.moments) == ((), ())


def test_the_adds_are_read_type_by_type_and_wave_by_wave() -> None:
    warden, hound = rich_life().adds

    assert (warden.game_id, warden.name) == (WARDEN, "Doomscale Warden")
    assert (hound.game_id, hound.name) == (HOUND, "Moult Hound")
    first, second = warden.waves
    assert (first.wave, first.arrived, first.limit) == (1, 2, "65")
    assert first.ours == SideCell(took="57", killed=1, judged=2, percent=50)
    assert first.kills == SideCell(took="45", killed=3, judged=3, percent=100)
    assert (first.standing, first.left) == (0, None)
    # It came at 120 s in a pull lost at 150 s: nothing to hold against it.
    assert (second.ours, second.standing, second.left) == (SideCell(took=None), 1, "75")


@pytest.mark.parametrize("dealt", [996, 1_000])
def test_an_add_left_standing_with_next_to_no_life_is_not_written_as_dead(dealt: int) -> None:
    kills = [add((f"k{n}", 1), WARDEN, 1, 10, took_s=20, dealt=1_000) for n in (1, 2, 3)]
    ours = add((CODE, 1), WARDEN, 1, 10, dealt=dealt)

    [warden] = view(life_rows(adds=[*kills, ours])).adds

    assert (warden.waves[0].standing, warden.waves[0].left) == (1, "moins de 1")


def test_a_time_is_written_to_the_tenth_of_a_second() -> None:
    kills = [
        add((f"k{n}", 1), WARDEN, 1, 10)._replace(killed_ms=10_000 + 45_163) for n in (1, 2, 3)
    ]
    [warden] = view(life_rows(adds=[*kills, add((CODE, 1), WARDEN, 1, 10)])).adds

    assert (warden.waves[0].kills.took, warden.waves[0].limit) == ("45,2", "45,2")


def test_two_types_of_one_name_are_told_apart() -> None:
    kills = [
        add((f"k{n}", 1), game_id, 1, 10, took_s=20)._replace(name="Egg")
        for n in (1, 2, 3) for game_id in (WARDEN, HOUND)
    ]
    ours = [add((CODE, 1), game_id, 1, 10)._replace(name="Egg") for game_id in (WARDEN, HOUND)]

    assert [kind.shares_name for kind in view(life_rows(adds=[*kills, *ours])).adds] == [
        True, True
    ]
    assert [kind.shares_name for kind in rich_life().adds] == [False, False]


def test_an_add_with_a_sentence_has_its_tooltip_and_one_without_has_none() -> None:
    mobs = rich_life().mobs

    assert set(mobs) == {WARDEN}
    assert mobs[WARDEN].sentence == "Un gardien à tuer vite."


def test_the_adds_of_a_pull_left_out_are_not_counted() -> None:
    kills = [add((f"k{n}", 1), WARDEN, 1, 10, took_s=20) for n in (1, 2, 3)]
    ours = [add((CODE, 1), WARDEN, 1, 10), add((CODE, 9), WARDEN, 1, 10)]

    [warden] = view(life_rows(adds=[*kills, *ours])).adds

    assert warden.waves[0].arrived == 1


def test_without_kills_there_is_our_side_alone_and_no_add_to_judge() -> None:
    found = lone_life()
    drawn = curve_of(found)

    assert (found.kills, found.adds, found.still, found.before) == (0, (), (), None)
    assert (drawn.band, drawn.kills, drawn.before) == ("", "", "")
    assert drawn.ours != ""
    assert all(strip.kills is None for strip in drawn.strips)
    second = found.moments[0]
    assert (second.kills_opening, second.kills, second.within) == (None, None, None)


def test_the_builders_hold_what_they_are_said_to() -> None:
    """The lines the tests above are drawn between."""
    assert [pull.end.at_ms for pull in OURS.values()] == [150_000, 60_000, 240_000]
    assert sorted(pull.end.at_ms for pull in BEFORE) == [40_000, 140_000, 150_000, 160_000]
    assert 4 in PHASES and all(4 in kill.openings for kill in KILLS)
    assert all(4 not in pull.openings for pull in (*OURS.values(), *BEFORE))

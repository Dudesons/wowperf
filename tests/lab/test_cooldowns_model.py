# ABOUTME: The view of the raid cooldowns: every figure written out, every row in its place.
# ABOUTME: Facts in, a frozen section out; the template only words it.

from tests.lab.cooldown_nights import (
    BARE,
    COVERED,
    DOME,
    EMBERKIN,
    HYMN,
    NIGHT,
    PHASES,
    cooldowns_of,
    covered_cooldowns,
    lone_cooldowns,
    rich_cooldowns,
    silent_cooldowns,
)
from wowperf.lab.cooldown_moments import Bar, Chart, Moment, MomentReading, Stage, State
from wowperf.lab.cooldown_rows import NightCooldowns
from wowperf.lab.cooldowns_model import (
    NAMED,
    NO_COOLDOWNS,
    CooldownsView,
    PressedSpell,
    StateCount,
    Tick,
    Zone,
    build_cooldowns,
)


def view(night: NightCooldowns, *, is_over: bool = True) -> CooldownsView:
    return build_cooldowns(night, PHASES, is_over=is_over)


def test_a_moment_writes_its_figures_out_on_the_pull_s_clock() -> None:
    first, second = view(rich_cooldowns()).moments

    assert (first.phase, first.start, first.end) == ("P1", "0:05", "0:25")
    # The second phase opens at 1:35.
    assert (second.phase, second.start, second.end) == ("P2", "1:45", "1:55")
    assert (second.covered, second.pulls, second.kills_share) == (1, 6, "69 %")
    assert (second.presses, second.reducing) == ("0,2", "0,2")
    assert (second.kills_presses, second.kills_reducing) == ("1,4", "0,5")
    assert [each.is_bare for each in (first, second)] == [False, True]


def test_the_kills_favourites_come_most_pressed_first_then_by_name() -> None:
    first, second = view(rich_cooldowns()).moments

    assert [(each.spell.name, each.share, each.is_ours) for each in first.favourites] == [
        ("Long Hymn", "62 %", True), ("Wings", "62 %", False)
    ]
    assert [each.spell.name for each in second.favourites] == ["Grand Dome", "Wings"]


def test_no_more_than_five_favourites_are_named() -> None:
    names = {n: f"Song {n}" for n in range(10, 17)}
    many = COVERED.model_copy(update={"kills_press": {n: 10.0 for n in names}})
    night = cooldowns_of(moments=(many,))
    night = night.model_copy(update={
        "names": {**night.names, **names},
        "cooldowns": {**night.cooldowns, **{n: (60,) for n in names}},
    })

    found = view(night)

    assert [each.spell.name for each in found.moments[0].favourites] == [
        f"Song {n}" for n in range(10, 10 + NAMED)
    ]
    # A tooltip for each name drawn, and for no other.
    assert {tip.spell.name for tip in found.tips} == {
        "Grand Dome", "Long Hymn", *(f"Song {n}" for n in range(10, 10 + NAMED))
    }


def test_the_sentence_is_the_marked_moment_with_the_widest_gap() -> None:
    def marked(from_ms: int, covered: int, kills_share: float) -> MomentReading:
        return BARE.model_copy(update={
            "moment": Moment(Stage(2), from_ms, from_ms + 5_000), "pulls": 20,
            "covered": covered, "kills_share": kills_share,
        })

    # 100 % against none, but nothing marks it: the leader is among the marked alone.
    unmarked = COVERED.model_copy(update={"covered": 0})
    # Gaps of 60, 70 and 55: the first is the least covered by us, the third the most by them.
    moments = (unmarked, marked(20_000, 0, 60), marked(30_000, 5, 95), marked(40_000, 9, 100))

    found = view(cooldowns_of(moments=moments))

    assert found.widest == found.moments[2]
    assert view(covered_cooldowns()).widest is None


def test_a_night_that_is_not_over_has_no_mark() -> None:
    found = view(rich_cooldowns(), is_over=False)

    assert (found.is_over, found.widest) == (False, None)
    assert not any(row.is_bare for row in found.moments)
    assert not any(zone.is_bare for chart in found.charts for zone in chart.zones)
    # Nor an order that would tell which moment it is: the players come by name.
    assert [(holder.player, holder.server) for holder in found.holders] == [
        ("Bríala", None), ("Emberkin", "Hyjal"), ("Emberkin", "Ysondre")
    ]


def test_a_bar_is_placed_on_its_line_and_measured_against_the_tallest() -> None:
    first, second = view(rich_cooldowns()).charts

    # Three a pull for the kills, three quarters then two for ours: empty bars are not drawn.
    [kill] = first.kills
    assert (first.width, kill.left, kill.height) == ("12.50", "12.50", "100.0")
    assert (kill.start, kill.end, kill.rate, kill.pulls) == ("0:05", "0:10", "3,0", 50)
    assert kill.pressed == (
        PressedSpell(name="Wings", times=100), PressedSpell(name="Long Hymn", times=50)
    )
    assert [(bar.left, bar.height) for bar in first.ours] == [("0.00", "25.0"), ("12.50", "66.7")]
    # The scale is the same in both phases, and the clock the pull's.
    assert [(bar.height, bar.start) for bar in second.kills] == [("16.7", "1:45")]
    assert second.ours == ()
    ids = [bar.tip_id for chart in (first, second) for bar in (*chart.kills, *chart.ours)]
    assert len(set(ids)) == len(ids) == 4


def test_a_line_has_the_moments_behind_it_and_a_tick_at_each_half_minute() -> None:
    first, second = view(rich_cooldowns()).charts

    assert first.zones == (Zone(left="12.50", width="50.00", is_bare=False),)
    assert second.zones == (Zone(left="40.00", width="40.00", is_bare=True),)
    assert first.ticks == (Tick(left="0.00", clock="0:00"), Tick(left="75.00", clock="0:30"))
    # From 1:35 to 2:00, which is the end of the line and has no room for its word.
    assert second.ticks == ()


def test_a_line_where_nothing_was_pressed_has_no_bar() -> None:
    empty = Chart(stage=Stage(1), opens_ms=0, length_ms=5_000, kills=(), ours=(Bar(0, 3, {}),))

    [chart] = view(cooldowns_of(charts=(empty,), moments=())).charts

    assert (chart.kills, chart.ours) == ((), ())


def test_the_players_left_with_one_ready_at_a_marked_moment_come_first() -> None:
    found = view(rich_cooldowns())

    # Five times, then three for each of two: those come by name.
    assert [(holder.player, holder.server) for holder in found.holders] == [
        ("Emberkin", "Ysondre"), ("Bríala", None), ("Emberkin", "Hyjal")
    ]
    emberkin = found.holders[2]
    assert [(row.spell.name, row.times) for row in emberkin.cooldowns] == [
        ("Grand Dome", 2), ("Long Hymn", 7)
    ]


def test_a_cell_counts_the_pulls_by_state_in_the_order_the_note_gives() -> None:
    dome, hymn = view(rich_cooldowns()).holders[2].cooldowns

    assert dome.cells == (
        (StateCount(state=State.READY, pulls=8),),
        (
            StateCount(state=State.READY, pulls=3), StateCount(state=State.RECHARGING, pulls=2),
            StateCount(state=State.DEAD, pulls=1),
        ),
    )
    assert hymn.cells[0] == (
        StateCount(state=State.PRESSED, pulls=7), StateCount(state=State.READY, pulls=1)
    )


def test_a_cooldown_that_reached_no_pull_of_a_moment_has_an_empty_cell() -> None:
    """Its holder left the raid before a pull got that far."""
    gone = BARE.model_copy(update={"states": {}})

    found = view(cooldowns_of(moments=(COVERED, gone)))

    assert all(row.cells[1] == () for holder in found.holders for row in holder.cooldowns)


def test_each_cooldown_named_has_one_tooltip_with_what_it_does() -> None:
    dome, hymn, wings = view(rich_cooldowns()).tips

    assert (dome.spell.name, dome.reduces, dome.cooldowns) == ("Grand Dome", True, ("4 min",))
    # Two specialisations have it on cooldowns of their own.
    assert (hymn.spell.name, hymn.reduces, hymn.cooldowns) == (
        "Long Hymn", False, ("1 min 30", "2 min")
    )
    assert wings.spell.name == "Wings"
    assert hymn.spell.icon is not None and hymn.spell.icon.endswith("spell_x.jpg")
    assert wings.spell.icon is None


def test_a_phase_the_raid_has_no_name_for_and_a_boss_with_none() -> None:
    unknown = BARE.model_copy(update={"moment": Moment(Stage(7, 2), 0, 1_000)})
    unphased = BARE.model_copy(update={"moment": Moment(Stage(None), 0, 1_000)})

    first, second = view(cooldowns_of(moments=(unknown, unphased))).moments

    assert (first.phase, first.turn) == ("phase inconnue", 2)
    assert (second.phase, second.turn) == (None, 1)


def test_with_no_kill_there_are_our_lines_and_nothing_to_set_them_against() -> None:
    found = view(lone_cooldowns())

    assert (found.night, found.kills, found.is_drawn) == (NIGHT, 0, True)
    assert (found.moments, found.holders, found.tips) == ((), (), ())
    # Our own tallest bar fills the line.
    assert [bar.height for bar in found.charts[0].ours] == ["37.5", "100.0"]


def test_a_bar_names_every_cooldown_it_holds_most_pressed_first() -> None:
    names = {n: f"Song {n}" for n in range(10, 17)}
    pressed = {n: 7 - (n - 10) for n in names}
    night = cooldowns_of(
        charts=(
            Chart(
                stage=Stage(1), opens_ms=0, length_ms=40_000, kills=(),
                ours=(Bar(0, 2, pressed),),
            ),
        ),
        moments=(),
    )
    night = night.model_copy(update={"names": {**night.names, **names}})

    [bar] = view(night).charts[0].ours

    assert [each.name for each in bar.pressed] == [f"Song {n}" for n in range(10, 17)]
    assert sum(each.times for each in bar.pressed) == sum(pressed.values()) == 28


def test_a_player_s_cooldowns_most_often_ready_at_a_marked_moment_come_first() -> None:
    ready = BARE.model_copy(update={"states": {
        (EMBERKIN, HYMN): {State.READY: 5},
        (EMBERKIN, DOME): {State.READY: 2},
    }})

    found = view(cooldowns_of(moments=(ready,)))

    [emberkin] = [holder for holder in found.holders if holder.server == "Hyjal"]
    # By name, Grand Dome would come first: it is the ready count that orders them.
    assert [row.spell.name for row in emberkin.cooldowns] == ["Long Hymn", "Grand Dome"]


def test_a_night_where_none_was_pressed_has_no_section() -> None:
    assert view(silent_cooldowns()) == NO_COOLDOWNS
    assert not NO_COOLDOWNS.is_drawn

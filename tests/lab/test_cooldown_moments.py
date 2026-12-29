# ABOUTME: Tests of the raid cooldowns' rules: moments, who covers them, states and the measure.
# ABOUTME: Pulls are made by hand, in seconds; every edge a threshold draws is tried on both sides.

from collections.abc import Mapping, Sequence

import pytest

from wowperf.domain.season import CooldownAbility
from wowperf.lab.cooldown_moments import (
    BAR_PULLS,
    LEAST_PULLS,
    Absence,
    Answer,
    Bar,
    Moment,
    MomentReading,
    Press,
    Pull,
    Reading,
    Spent,
    Stage,
    State,
    Stretch,
    answer_of,
    moments_of,
    openings_of,
    presses_in,
    reached,
    read_cooldowns_of,
    stage_name,
    state_of,
    stretches_of,
)
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Part, Unit

HYMN = CooldownAbility(ability_id=1, name="Long Hymn", cooldown_seconds=120)
DOME = CooldownAbility(ability_id=2, name="Grand Dome", cooldown_seconds=60, charges=2)
HOLDER, OTHER = 11, 12
ONE = Stage(1)

At = tuple[float, int, int]
"""A press: when, in seconds, by whom, and of what."""


def pull(
    n: int,
    lost_s: float,
    *pressed: float | At,
    code: str = "n1",
    opens: Sequence[tuple[int, float]] = ((1, 0),),
    held: Mapping[int, tuple[CooldownAbility, ...]] | None = None,
    absences: Mapping[int, tuple[Absence, ...]] | None = None,
) -> Pull:
    """A pull lost at `lost_s`, in phase 1 all along unless `opens` says. A press given by its
    moment alone is the holder's, of the first cooldown."""
    presses = tuple(
        Press(round(1_000 * at), who, what) for at, who, what in (
            each if isinstance(each, tuple) else (each, HOLDER, 1) for each in pressed
        )
    )
    reach_ms = round(1_000 * lost_s)
    return Pull(
        key=(code, n), reach_ms=reach_ms, presses=presses,
        stretches=stretches_of(
            [(phase, round(1_000 * at)) for phase, at in opens], reach_ms, presses
        ),
        held=held or {}, absences=absences or {},
    )


def kills(*pressed: Sequence[float], lasts: float = 300) -> list[Pull]:
    """A kill for each of these lists of moments."""
    return [pull(n, lasts, *each, code=f"k{n}") for n, each in enumerate(pressed)]


def seconds(moments: Sequence[Moment]) -> list[tuple[float, float]]:
    return [(each.from_ms / 1_000, each.to_ms / 1_000) for each in moments]


def read(
    ours: Sequence[Pull], theirs: Sequence[Pull], reduces: frozenset[int] = frozenset()
) -> Reading:
    return read_cooldowns_of(ours, "n1", theirs, reduces, {1: "P1", 2: "P2"})


def only(reading: Reading) -> MomentReading:
    [moment] = reading.moments
    return moment


def test_a_second_is_answered_from_two_kills_in_five() -> None:
    # Ten kills: four press at 100 s, one more at 107 s. Then three, and two more.
    four, three = [[100.0]] * 4 + [[107.0]], [[100.0]] * 3 + [[107.0]] * 2
    none: list[list[float]] = [[]] * 5

    assert seconds(moments_of(kills(*four, *none))) == [(95, 105)]
    # Three in ten is short: only the seconds both reach have five.
    assert seconds(moments_of(kills(*three, *none))) == [(102, 105)]


def test_a_moment_is_kept_where_half_of_the_kills_press_in_it() -> None:
    four = [[100.0]] * 4

    assert seconds(moments_of(kills(*four, [110.0], *[[]] * 5))) == [(95, 105)]
    # A tenth of a second later, the fifth is out of the moment, and four in ten do not make one.
    assert moments_of(kills(*four, [110.1], *[[]] * 5)) == []
    # Nor do forty-nine in ninety-nine, which one more of them would make.
    assert moments_of(kills(*[[10.0]] * 49, *[[]] * 50, lasts=20)) == []
    assert len(moments_of(kills(*[[10.0]] * 50, *[[]] * 49, lasts=20))) == 1


def test_a_second_is_answered_from_forty_kills_in_a_hundred_and_not_from_thirty_nine() -> None:
    # Within five seconds of 10 s and of 17 s are the fifty; elsewhere 39 of them, or 11.
    theirs = kills(*[[10.0]] * 39, *[[17.0]] * 11, *[[]] * 50, lasts=30)

    assert seconds(moments_of(theirs)) == [(12, 15)]


@pytest.mark.parametrize(
    ("second", "found"),
    [(118.0, [(95, 123)]), (119.0, [(95, 105), (114, 124)])],
    ids=["eight seconds apart", "nine"],
)
def test_answered_seconds_close_to_each_other_are_one_moment(
    second: float, found: list[tuple[float, float]]
) -> None:
    assert seconds(moments_of(kills([100.0, second], [100.0, second]))) == found


def test_a_moment_ends_where_fewer_than_half_of_the_kills_are_still_in_the_phase() -> None:
    def leaving(count: int) -> list[Pull]:
        """Four kills that press at 150 s, `count` of them in their second phase since 100 s."""
        return [
            pull(n, 300, 150, code=f"k{n}", opens=((1, 0), (2, 100 if n < count else 250)))
            for n in range(4)
        ]

    assert Moment(ONE, 145_000, 155_000) in moments_of(leaving(2))
    assert [each for each in moments_of(leaving(3)) if each.stage == ONE] == []


def test_a_moment_does_not_go_on_with_the_one_kill_left_in_the_phase() -> None:
    """Four kills press at 100 s; three leave phase 1 at 104 s. The fourth stays and presses again
    at 112 s, and must not carry the moment past 104 s, where fewer than half of them are left."""
    theirs = [
        pull(n, 300, 100, *([112] if n == 3 else []), code=f"k{n}",
             opens=((1, 0), (2, 104)) if n < 3 else ((1, 0),))
        for n in range(4)
    ]

    assert seconds(moments_of(theirs)) == [(95, 104)]


def test_a_second_is_asked_of_the_kills_still_in_the_phase_alone() -> None:
    """All ten press at 100 s. Four leave at 104 s, and three of the six left press again: half
    of those still there, and less than a third of them all."""
    theirs = [
        pull(n, 300, 100, *([112] if n >= 7 else []), code=f"k{n}",
             opens=((1, 0), (2, 104)) if n < 4 else ((1, 0),))
        for n in range(10)
    ]

    assert seconds(moments_of(theirs)) == [(95, 117)]


def test_a_phase_that_few_kills_reach_has_no_moment() -> None:
    def reaching(count: int) -> list[Pull]:
        return [
            pull(n, 300, 150, code=f"k{n}", opens=((1, 0), (2, 100)) if n < count else ((1, 0),))
            for n in range(4)
        ]

    assert Stage(2) in {each.stage for each in moments_of(reaching(2))}
    assert Stage(2) not in {each.stage for each in moments_of(reaching(1))}


def test_a_moment_asks_half_of_the_kills_that_reached_its_phase_not_of_them_all() -> None:
    """Six of the ten kills are in the second phase since 100 s, and three of them press in it."""
    theirs = [
        pull(n, 300, *([150] if n < 3 else []), code=f"k{n}",
             opens=((1, 0), (2, 100)) if n < 6 else ((1, 0),))
        for n in range(10)
    ]

    assert moments_of(theirs) == [Moment(Stage(2), 45_000, 55_000)]


def test_each_visit_to_a_phase_is_a_stage_of_its_own_with_its_own_clock() -> None:
    presses = [Press(at, HOLDER, 1) for at in (99_999, 100_000, 160_000, 200_000)]

    assert stretches_of([(1, 0), (2, 100_000), (1, 150_000), (2, 200_000)], 200_000, presses) == {
        Stage(1): Stretch(0, 100_000, (Press(99_999, HOLDER, 1),)),
        Stage(2): Stretch(100_000, 150_000, (Press(0, HOLDER, 1),)),
        # The last opened as the pull was lost: it is no stage, nor is a press then read.
        Stage(1, 2): Stretch(150_000, 200_000, (Press(10_000, HOLDER, 1),)),
    }


def test_a_stage_is_named_as_the_raid_calls_it() -> None:
    phases = {1: "P1", 4: "Intermission"}

    assert stage_name(Stage(1), phases) == "P1"
    assert stage_name(Stage(4, 2), phases) == "Intermission, 2e passage"
    assert stage_name(Stage(3), phases) == "phase inconnue"
    assert stage_name(Stage(None), phases) == ""


def test_a_pull_with_no_phase_is_one_stage() -> None:
    press = Press(5_000, HOLDER, 1)

    assert stretches_of([], 10_000, [press]) == {Stage(None): Stretch(0, 10_000, (press,))}


def test_a_pull_lost_as_every_phase_opens_or_before_has_no_stretch() -> None:
    assert stretches_of([(1, 5_000)], 4_000, [Press(3_000, HOLDER, 1)]) == {}
    assert stretches_of([(1, 4_000), (2, 6_000)], 4_000, []) == {}


def test_a_pull_that_reached_no_phase_counts_for_no_moment_and_keeps_its_presses() -> None:
    unreached = pull(2, 4, 3, opens=((1, 5),), held={HOLDER: (HYMN,)})

    found = read([pull(1, 200, 100), unreached], kills([100.0], [100.0], [100.0]))

    assert (only(found).pulls, only(found).covered) == (1, 1)
    assert found.pressed == {(HOLDER, 1): 2}
    [measure] = found.measures
    assert ("n1", 2) not in measure.parts


@pytest.mark.parametrize(
    ("at", "is_in"), [(94.9, False), (95.0, True), (125.0, True), (125.1, False)]
)
def test_a_press_is_in_a_moment_from_five_seconds_before_to_five_after(
    at: float, is_in: bool
) -> None:
    stretch = pull(1, 300, at).stretches[ONE]

    assert bool(presses_in(stretch, Moment(ONE, 100_000, 120_000))) is is_in


def test_a_pull_counts_for_a_moment_when_it_is_still_going_as_it_opens() -> None:
    moment = Moment(ONE, 100_000, 120_000)

    assert not reached(pull(1, 100), moment)
    assert reached(pull(1, 100.001), moment)
    # Nor does one that left the phase before, or never was in it.
    assert not reached(pull(1, 300, opens=((1, 0), (2, 90))), moment)
    assert not reached(pull(1, 300, opens=((2, 0),)), moment)


def test_the_kills_are_read_at_the_moment_each_of_our_pulls_was_lost() -> None:
    theirs = kills([100.0], [100.0], [100.0], [100.0, 104.0])
    found = only(read([pull(1, 100), pull(2, 102, 97), pull(3, 200, 101)], theirs))

    assert found.moment == Moment(ONE, 95_000, 105_000)
    assert (found.pulls, found.covered) == (3, 2)
    # Before 100 s none had pressed; at 102 s all four had, once; by 200 s one had twice.
    assert found.kills_share == pytest.approx(100 * 8 / 12)
    assert found.kills_spent.presses == pytest.approx(9 / 12)
    # That one kill pressed the same cooldown twice counts it once.
    assert found.kills_press == {1: pytest.approx(100 * 8 / 12)}


def test_a_pull_gone_to_the_next_phase_asks_what_the_kills_had_pressed_by_its_loss() -> None:
    """It left the phase at 98 s, before the kills press, and was lost long after."""
    left = pull(1, 200, opens=((1, 0), (2, 98)))

    assert only(read([left], kills([100.0], [100.0], [100.0]))).kills_share == 100


def test_a_kill_that_left_the_phase_before_a_moment_does_not_cover_it() -> None:
    early = pull(9, 300, code="k9", opens=((1, 0), (2, 90)))

    found = only(read([pull(1, 200)], [early, *kills([100.0], [100.0], [100.0])]))

    assert found.kills_share == 75


def test_what_reduces_damage_is_counted_apart() -> None:
    theirs = [
        pull(n, 300, 100, (101, OTHER, 2), 102, code=f"k{n}") for n in range(3)
    ]
    ours = [pull(1, 200, (100, OTHER, 2), 100), pull(2, 200, 100)]

    found = only(read(ours, theirs, frozenset({2})))

    assert found.spent == Spent(presses=1.5, reducing=0.5)
    assert found.kills_spent == Spent(presses=3, reducing=1)


@pytest.mark.parametrize(
    ("covering", "pulls", "is_bare"),
    [(4, 10, True), (5, 10, False), (0, LEAST_PULLS, True), (0, LEAST_PULLS - 1, False)],
)
def test_a_moment_is_marked_under_half_of_the_kills_share_and_from_five_pulls(
    covering: int, pulls: int, is_bare: bool
) -> None:
    ours = [pull(n, 200, *([100] if n < covering else [])) for n in range(pulls)]

    found = only(read(ours, kills([100.0], [100.0], [100.0])))

    assert (found.kills_share, found.covered, found.is_bare) == (100, covering, is_bare)


@pytest.mark.parametrize(("covering", "is_bare"), [(4, False), (3, False), (2, True)])
def test_a_moment_is_marked_only_under_half_of_a_kills_share_below_a_hundred(
    covering: int, is_bare: bool
) -> None:
    """Three of the five kills press at 100 s, so the kills' share is 60 %: half of it is 30 %, and
    3 of our 10 pulls is exactly that, which the rule does not mark."""
    ours = [pull(n, 200, *([100] if n < covering else [])) for n in range(10)]

    found = only(read(ours, kills([100.0], [100.0], [100.0], [], [])))

    assert (found.kills_share, found.covered, found.is_bare) == (60, covering, is_bare)


def test_a_moment_at_exactly_half_the_kills_share_is_not_bare() -> None:
    """Our share and the kills' are compared in whole numbers: 4 of our 15 pulls against the
    kills' 8 of 15 is exactly half, which the rule leaves alone, though rounded floats can read
    it as under."""
    ours = (
        [pull(n, 97) for n in range(7)]
        + [pull(n, 200, 100) for n in range(7, 11)]
        + [pull(n, 200) for n in range(11, 15)]
    )

    found = only(read(ours, kills([100.0], [100.0], [100.0], [100.0], [100.0])))

    assert (found.pulls, found.covered, found.is_bare) == (15, 4, False)


MOMENT = Moment(ONE, 200_000, 220_000)


@pytest.mark.parametrize(
    ("ability", "pressed", "absences", "state"),
    [
        (HYMN, (), (), State.READY),
        # Its base cooldown over as the moment opens, and a millisecond short of it.
        (HYMN, (80.0,), (), State.READY),
        (HYMN, (80.001,), (), State.RECHARGING),
        # The second charge is there until it is pressed too.
        (DOME, (150.0,), (), State.READY),
        (DOME, (150.0, 160.0), (), State.RECHARGING),
        (HYMN, (195.0,), (), State.PRESSED),
        (HYMN, (225.0,), (), State.PRESSED),
        # Pressed later in the pull: it was there all the moment through.
        (HYMN, (225.001,), (), State.READY),
        (HYMN, (), (Absence(200_000, None),), State.DEAD),
        (HYMN, (), (Absence(150_000, 200_001),), State.DEAD),
        # Back as it opens, or dead only later.
        (HYMN, (), (Absence(150_000, 200_000),), State.READY),
        (HYMN, (), (Absence(200_001, None),), State.READY),
        # What was pressed counts before a death, and a death before what was left.
        (HYMN, (196.0,), (Absence(198_000, None),), State.PRESSED),
        (HYMN, (150.0,), (Absence(160_000, None),), State.DEAD),
    ],
)
def test_a_cooldown_is_in_one_state_at_a_moment(
    ability: CooldownAbility, pressed: tuple[float, ...], absences: tuple[Absence, ...],
    state: State,
) -> None:
    mine = pull(
        1, 300, *((at, HOLDER, ability.ability_id) for at in pressed), (199, OTHER, 1),
        (199, OTHER, 2), absences={HOLDER: absences},
    )

    assert state_of(mine, MOMENT, HOLDER, ability) == state


def test_a_state_is_read_from_the_pull_s_start_in_a_later_phase_too() -> None:
    """The moment opens 20 s into the second phase, 120 s into the pull."""
    mine = pull(1, 300, 1, opens=((1, 0), (2, 100)))

    assert state_of(mine, Moment(Stage(2), 20_000, 30_000), HOLDER, HYMN) == State.RECHARGING
    assert state_of(mine, Moment(Stage(2), 21_000, 30_000), HOLDER, HYMN) == State.READY


def test_only_the_cooldowns_pressed_that_night_have_states() -> None:
    held = {HOLDER: (HYMN, DOME), OTHER: (HYMN,)}
    ours = [
        pull(1, 200, 100, held=held), pull(2, 200, held=held), pull(3, 90, 10, held=held),
        # The night before, the other player pressed theirs, and the holder their second.
        pull(1, 200, (100, OTHER, 1), (100, HOLDER, 2), code="n0", held=held),
    ]

    found = read(ours, kills([100.0], [100.0], [100.0]))

    assert only(found).states == {(HOLDER, 1): {State.PRESSED: 1, State.READY: 1}}
    assert found.pressed == {(HOLDER, 1): 2}


def test_the_measure_counts_the_moments_covered_out_of_those_reached() -> None:
    theirs = kills([100.0, 150.0], [100.0, 150.0], [100.0])
    ours = [
        pull(1, 200, 100, 150), pull(2, 200, 100), pull(3, 120), pull(4, 50, 10),
        pull(1, 120, 100, code="n0"),
    ]

    [measure] = read(ours, theirs).measures

    assert (measure.key, measure.label) == ("covered.1", "Moments couverts en P1")
    assert (measure.unit, measure.better, measure.badge, measure.against_kills) == (
        Unit.PERCENT, Better.HIGHER, Badge.DERIVED, True
    )
    assert measure.parts == {
        ("n1", 1): Part(2, 2), ("n1", 2): Part(1, 2), ("n1", 3): Part(0, 1),
        # The night before is read at this night's moments. The fourth pull reached none.
        ("n0", 1): Part(1, 1),
        # Three of our pulls ask for the first moment and two for the second.
        ("k0", 0): Part(5, 5), ("k1", 1): Part(5, 5), ("k2", 2): Part(3, 5),
    }


def test_each_phase_with_a_moment_we_reached_has_its_measure() -> None:
    opens = ((1, 0), (2, 100))
    theirs = [pull(n, 300, 50, 150, 290, code=f"k{n}", opens=opens) for n in range(3)]

    found = read([pull(1, 160, 50, opens=opens)], theirs)

    assert [each.key for each in found.measures] == ["covered.1", "covered.2"]
    assert [each.label for each in found.measures] == [
        "Moments couverts en P1", "Moments couverts en P2"
    ]
    assert [each.parts["n1", 1] for each in found.measures] == [Part(1, 1), Part(0, 1)]
    # The third, at 290 s, is one that no pull of ours has seen yet.
    assert (len(found.moments), found.later) == (2, 1)


def test_a_boss_that_names_no_phase_has_one_measure_for_the_pull() -> None:
    theirs = [pull(n, 300, 100, code=f"k{n}", opens=()) for n in range(3)]

    [measure] = read([pull(1, 200, opens=())], theirs).measures

    assert (measure.key, measure.label) == ("covered", "Moments couverts")


def test_a_phase_opens_at_the_median_moment_it_does_in_the_kills() -> None:
    theirs = [
        pull(n, 300, at + 20, code=f"k{n}", opens=((1, 0), (2, at)))
        for n, at in enumerate((90, 100, 120))
    ]

    found = read([pull(1, 200, opens=((1, 0), (2, 150)))], theirs)

    assert [(each.stage, each.opens_ms) for each in found.charts] == [(Stage(2), 100_000)]
    assert only(found).opens_ms == 100_000


def test_with_no_kill_there_are_our_bars_and_no_moment() -> None:
    found = read([pull(n, 12, 3, 7, held={HOLDER: (HYMN,)}) for n in range(3)], [])

    assert (found.moments, found.later, found.measures) == ((), 0, ())
    [chart] = found.charts
    assert (chart.opens_ms, chart.length_ms, chart.kills) == (0, 15_000, ())
    assert chart.ours == (Bar(0, 3, {1: 3}), Bar(5_000, 3, {1: 3}), Bar(10_000, 3, {}))
    assert found.pressed == {(HOLDER, 1): 6}


def test_a_bar_needs_three_pulls_still_going_as_it_opens() -> None:
    long = [pull(n, 11, 4.999, 5) for n in range(BAR_PULLS - 1)]

    [chart] = read([*long, pull(9, 10)], []).charts

    # The third is lost as the third bar would open.
    assert chart.ours == (Bar(0, 3, {1: 2}), Bar(5_000, 3, {1: 2}))
    assert read([*long, pull(9, 5)], []).charts[0].length_ms == 5_000
    assert read(long, []).charts == ()


def test_a_time_line_goes_to_the_last_moment_we_reached_and_the_kills_stop_there() -> None:
    """One pull of ours is still there at the moment: too few for a bar, enough for the line."""
    found = read([pull(1, 101)], kills([100.0], [100.0], [100.0]))

    [chart] = found.charts
    # The moment ends at 105 s, and a press five seconds after it is still in it.
    assert (chart.length_ms, chart.ours) == (110_000, ())
    assert chart.kills[-1].from_ms == 105_000
    assert [bar.from_ms for bar in chart.kills if bar.pressed] == [100_000]


def test_a_stage_opens_with_the_kills_and_with_our_own_pulls_where_no_kill_reached_it() -> None:
    ours = [
        pull(1, 300, opens=((1, 0), (2, 100), (3, 200))),
        # The night before is no part of tonight's clock.
        pull(1, 300, code="n0", opens=((1, 0), (5, 50))),
    ]
    theirs = [
        pull(n, 300, code=f"k{n}", opens=((1, 0), (2, at), (4, 250)))
        for n, at in enumerate((120, 130, 150))
    ]

    assert read(ours, theirs).opens == {
        ONE: 0, Stage(2): 130_000, Stage(3): 200_000, Stage(4): 250_000
    }
    assert read(ours, []).opens == {ONE: 0, Stage(2): 100_000, Stage(3): 200_000}


def test_a_moment_s_answer_counts_each_kill_once_and_each_cooldown_it_presses() -> None:
    moment = Moment(ONE, 95_000, 105_000)
    theirs = [
        # Pressed twice in the moment: one kill, and one of those pressing each.
        pull(0, 300, 97, 103, (100, OTHER, 2), code="k0"),
        pull(1, 300, (95, OTHER, 2), code="k1"),
        pull(2, 300, 200, code="k2"),
    ]

    assert answer_of(theirs, moment) == Answer(kills=3, answering=2, pressing={1: 1, 2: 2})


def test_a_kill_that_never_reached_the_phase_is_no_part_of_its_answer() -> None:
    moment = Moment(Stage(2), 0, 10_000)
    theirs = [
        pull(0, 300, 105, code="k0", opens=((1, 0), (2, 100))),
        pull(1, 300, 105, code="k1"),
    ]

    assert answer_of(theirs, moment) == Answer(kills=1, answering=1, pressing={1: 1})
    assert answer_of(theirs[1:], moment) == Answer(kills=0, answering=0, pressing={})


def test_a_stage_opens_when_the_median_of_the_pulls_that_reached_it_opens_it() -> None:
    theirs = [
        pull(n, 300, code=f"k{n}", opens=((1, 0), (2, at)))
        for n, at in enumerate((100, 110, 150))
    ]

    assert openings_of([*theirs, pull(3, 300, code="k3")]) == {ONE: 0, Stage(2): 110_000}

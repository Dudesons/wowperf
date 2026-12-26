# ABOUTME: What becomes of a plan's lines: which pulls count, each state, the marks, the measures.
# ABOUTME: Pulls are made by hand, in seconds; every edge a threshold draws is tried on both sides.

from collections.abc import Collection, Mapping, Sequence

import pytest

from tests.lab.test_cooldown_moments import DOME, HYMN, At, pull
from wowperf.domain.season import CooldownAbility
from wowperf.lab.cooldown_moments import (
    Absence,
    Moment,
    MomentReading,
    Pull,
    Spent,
    Stage,
)
from wowperf.lab.cooldown_plan import Plan, PlanLine
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Part, PullKey, Unit
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan_lines import (
    Answer,
    Doubt,
    NightPlan,
    Outcome,
    PlanReading,
    Roster,
    Tally,
    answers_in,
    is_in,
    kept_for,
    plan_key,
    plan_measures,
    read_plan_of,
    without_line,
)
from wowperf.lab.player_rows import Raider

EMBERKIN, BRIALA = 11, 12
RAID: Roster = {EMBERKIN: Raider("Emberkin", "Hyjal"), BRIALA: Raider("Bríala", "Ysondre")}
BOTH = {EMBERKIN: (HYMN, DOME), BRIALA: (DOME,)}
PHASES = {1: "P1", 2: "P2"}


def line(
    at_s: float, player: str = "Emberkin", cooldown: CooldownAbility = HYMN,
    phase: int | None = 1, visit: int = 1, measure: str | None = None,
) -> PlanLine:
    return PlanLine(
        stage=Stage(phase, visit), at_ms=round(1_000 * at_s), player=player,
        cooldown=cooldown.name, measure=measure,
    )


def played(
    n: int, lost_s: float, *pressed: float | At, code: str = "n1",
    opens: Sequence[tuple[int, float]] = ((1, 0),),
    held: Mapping[int, tuple[CooldownAbility, ...]] = BOTH,
    absences: Mapping[int, tuple[Absence, ...]] | None = None,
) -> Pull:
    return pull(n, lost_s, *pressed, code=code, opens=opens, held=held, absences=absences)


def answer(one: Pull, *lines: PlanLine, roster: Roster = RAID) -> list[Answer | None]:
    """What became of each line, None where the pull says nothing of it."""
    given = answers_in(one, roster, lines)
    return [given.get(rank) for rank in range(len(lines))]


def outcome(one: Pull, *lines: PlanLine) -> Outcome | None:
    """What became of the first of the lines."""
    found = answer(one, *lines)[0]
    return None if found is None else found.outcome


def test_a_pull_counts_when_it_was_lost_more_than_five_seconds_after_the_moment() -> None:
    assert outcome(played(1, 105), line(100)) is None
    assert outcome(played(1, 105.001), line(100)) is Outcome.READY
    # Pressed on time or not: counting it only when it was would favour the plan.
    assert outcome(played(1, 105, 100), line(100)) is None


def test_a_pull_counts_when_it_was_still_in_the_phase_at_the_moment() -> None:
    def left(at_s: float) -> Pull:
        return played(1, 300, opens=((1, 0), (2, at_s)))

    assert outcome(left(100), line(100)) is None
    assert outcome(left(100.001), line(100)) is Outcome.READY
    assert outcome(left(100), line(50, phase=2)) is Outcome.READY
    assert outcome(left(100), line(50, phase=3)) is None


def test_the_five_seconds_run_on_into_the_next_phase() -> None:
    """The phase closes two seconds after the moment, and the button goes at the fourth."""
    changed = played(1, 300, 104, opens=((1, 0), (2, 102)))

    assert answer(changed, line(100)) == [Answer(Outcome.ON_TIME, 4_000)]


def test_a_second_visit_to_a_phase_is_a_moment_of_its_own() -> None:
    back = played(1, 400, 210, opens=((1, 0), (2, 100), (1, 200)))

    assert answer(back, line(10), line(10, visit=2), line(10, visit=3)) == [
        Answer(Outcome.READY), Answer(Outcome.ON_TIME, 0), None
    ]


def test_a_boss_that_names_no_phase_is_asked_from_the_pull_s_start() -> None:
    assert answer(played(1, 200, 62, opens=()), line(60, phase=None)) == [
        Answer(Outcome.ON_TIME, 2_000)
    ]


@pytest.mark.parametrize(
    ("at_s", "found"),
    [
        (100, Answer(Outcome.ON_TIME, 0)),
        (95, Answer(Outcome.ON_TIME, -5_000)),
        (105, Answer(Outcome.ON_TIME, 5_000)),
        (94.999, Answer(Outcome.EARLY, -5_001)),
        (105.001, Answer(Outcome.LATE, 5_001)),
        (70, Answer(Outcome.EARLY, -30_000)),
        (130, Answer(Outcome.LATE, 30_000)),
        # Farther, it is another use of the button, which may still be coming back from it.
        (69.999, Answer(Outcome.RECHARGING)),
        (130.001, Answer(Outcome.READY)),
    ],
)
def test_a_press_is_on_time_within_five_seconds_and_close_within_thirty(
    at_s: float, found: Answer
) -> None:
    assert answer(played(1, 300, at_s), line(100)) == [found]


def test_the_nearest_of_several_presses_is_the_line_s() -> None:
    quick = played(1, 300, (80, EMBERKIN, DOME.ability_id), (103, EMBERKIN, DOME.ability_id))

    assert answer(quick, line(100, cooldown=DOME)) == [Answer(Outcome.ON_TIME, 3_000)]


@pytest.mark.parametrize(
    ("dead", "found"),
    [
        ((90_000, 100_001), Outcome.DEAD),
        ((90_000, None), Outcome.DEAD),
        ((100_000, None), Outcome.DEAD),
        ((90_000, 100_000), Outcome.RECHARGING),
        ((100_001, None), Outcome.RECHARGING),
    ],
)
def test_a_player_dead_at_the_moment_is_said_so_before_what_their_button_was_doing(
    dead: tuple[int, int | None], found: Outcome
) -> None:
    absences = {EMBERKIN: (Absence(*dead),)}

    assert outcome(played(1, 300, 20, absences=absences), line(100)) is found
    # On time comes first: a player may die just after they press.
    assert outcome(played(1, 300, 20, 98, absences=absences), line(100)) is Outcome.ON_TIME


def test_a_button_comes_back_once_its_base_cooldown_is_over() -> None:
    assert outcome(played(1, 400, 80), line(200)) is Outcome.READY
    assert outcome(played(1, 400, 80.001), line(200)) is Outcome.RECHARGING


def test_another_player_s_press_and_another_button_of_theirs_change_nothing() -> None:
    others = played(1, 300, (100, BRIALA, DOME.ability_id), (100, EMBERKIN, HYMN.ability_id))

    assert outcome(others, line(100, cooldown=DOME)) is Outcome.READY


def test_a_player_who_was_not_there_or_played_something_else_is_told_apart() -> None:
    healer = played(1, 300, held={EMBERKIN: (HYMN,)})

    assert answer(healer, line(100, "Stonewake"), line(100, "Bríala", DOME)) == [
        Answer(Outcome.ABSENT), Answer(Outcome.OTHER_SPEC)
    ]
    assert [Answer(each).counts for each in Outcome] == [True] * 6 + [False] * 2
    # A pull that had not the time for the line says nothing of its player either.
    assert answer(healer, line(300, "Stonewake")) == [None]


def test_a_player_is_named_with_their_server_or_without_capitals_aside() -> None:
    pressed = played(1, 300, 100)

    for name in ("emberkin", "Emberkin-Hyjal", "EMBERKIN-hyjal"):
        assert outcome(pressed, line(100, name)) is Outcome.ON_TIME
    assert outcome(pressed, line(100, "Emberkin-Ysondre")) is Outcome.ABSENT


def test_a_name_two_players_of_a_pull_share_says_nothing_until_the_server_does() -> None:
    twins = {EMBERKIN: Raider("Emberkin", "Hyjal"), BRIALA: Raider("Emberkin", "Ysondre")}
    pressed = played(1, 300, (100, BRIALA, DOME.ability_id))

    assert answer(
        pressed, line(100, cooldown=DOME), line(100, "Emberkin-Ysondre", DOME), roster=twins
    ) == [None, Answer(Outcome.ON_TIME, 0)]


def test_a_press_between_two_lines_belongs_to_the_nearer() -> None:
    lines = (line(100), line(120))

    assert answer(played(1, 300, 111), *lines) == [
        Answer(Outcome.READY), Answer(Outcome.EARLY, -9_000)
    ]
    # Half-way, it is the earlier line's, in whichever order the plan writes them.
    assert answer(played(1, 300, 110), *lines) == [
        Answer(Outcome.LATE, 10_000), Answer(Outcome.RECHARGING)
    ]
    assert answer(played(1, 300, 110), *lines[::-1]) == [
        Answer(Outcome.RECHARGING), Answer(Outcome.LATE, 10_000)
    ]


def test_a_line_the_pull_does_not_count_for_still_takes_its_press() -> None:
    """Lost at 124 s, the pull had not the time for the second line, whose press came at 119."""
    assert answer(played(1, 124, 119), line(100), line(120)) == [Answer(Outcome.READY), None]


def test_a_line_of_the_next_phase_takes_the_press_it_is_nearer_to() -> None:
    """Stage Two opens at 110 s, and its line asks at 120: the press at 118 is not the first's."""
    crossing = played(1, 300, 118, opens=((1, 0), (2, 110)))

    assert answer(crossing, line(100), line(10, phase=2)) == [
        Answer(Outcome.READY), Answer(Outcome.ON_TIME, -2_000)
    ]


def test_a_line_whose_phase_was_left_before_its_moment_takes_no_press() -> None:
    """Stage One ends at 115 s and its line asks at 170, which never comes: the press at 172 is
    that of Stage Two, which asks at 175."""
    moved = played(1, 300, 172, opens=((1, 0), (2, 115)))

    assert answer(moved, line(170), line(60, phase=2)) == [
        None, Answer(Outcome.ON_TIME, -3_000)
    ]


def test_a_line_in_a_phase_the_pull_never_opened_takes_no_press() -> None:
    assert answer(played(1, 300, 111), line(100), line(20, phase=2)) == [
        Answer(Outcome.LATE, 11_000), None
    ]


def test_a_line_of_another_player_or_button_takes_no_press_either() -> None:
    pressed = played(1, 300, (111, EMBERKIN, DOME.ability_id))

    assert answer(
        pressed, line(100, cooldown=DOME), line(112, "Bríala", DOME), line(112)
    )[0] == Answer(Outcome.LATE, 11_000)


def reading(
    *lines: PlanLine, pulls: Collection[Pull], rosters: Mapping[PullKey, Roster] | None = None,
    raiders: Collection[Raider] = tuple(RAID.values()),
    phases: Collection[int] = tuple(PHASES), night: str = "n1",
) -> PlanReading:
    return read_plan_of(
        Plan(night="n0", status=NoteStatus.VALIDATED, lines=lines), night, tuple(pulls),
        {one.key: RAID for one in pulls} if rosters is None else rosters, phases, raiders,
    )


def test_a_line_is_counted_night_by_night() -> None:
    found = reading(line(100), pulls=[
        played(1, 300, 100), played(2, 300, 112), played(3, 300, 107), played(4, 300, 80),
        played(5, 300), played(6, 90), played(1, 300, 99, code="n0"),
        played(7, 300, held={}),
    ])

    tonight, before = found.tally(0, "n1"), found.tally(0, "n0")

    assert tonight.times == {
        Outcome.ON_TIME: 1, Outcome.LATE: 2, Outcome.EARLY: 1, Outcome.READY: 1,
        Outcome.OTHER_SPEC: 1,
    }
    assert tonight.off_ms[Outcome.LATE] == (12_000, 7_000)
    assert (tonight.on_time, tonight.pulls) == (1, 5)
    assert (before.on_time, before.pulls) == (1, 1)
    assert found.tally(0, "n9") == Tally(times={}, off_ms={})


@pytest.mark.parametrize(
    ("on_time", "missed", "is_rare"),
    [(2, 3, True), (3, 3, False), (3, 2, False), (0, 4, False), (0, 5, True)],
    ids=["two of five", "half", "more than half", "four pulls", "none of five"],
)
def test_a_line_is_marked_under_half_over_at_least_five_pulls(
    on_time: int, missed: int, is_rare: bool
) -> None:
    pulls = [played(n, 300, *([100] if n < on_time else [])) for n in range(on_time + missed)]
    # A pull whose player was away weighs on neither side.
    away = [played(90 + n, 300, held={}) for n in range(5)]

    assert reading(line(100), pulls=[*pulls, *away]).tally(0, "n1").is_rare is is_rare


def test_a_button_nobody_pressed_all_night_is_told_from_one_left_ready() -> None:
    lines = (line(100), line(100, cooldown=DOME), line(100, "Bríala", DOME))
    pulls = [
        played(1, 300, (20, BRIALA, DOME.ability_id)), played(2, 90, 30),
        # The night before is another night.
        played(1, 300, (20, EMBERKIN, DOME.ability_id), code="n0"),
    ]

    assert reading(*lines, pulls=pulls).unpressed == {1}
    assert reading(line(100, "Stonewake"), pulls=pulls).unpressed == {0}


def test_what_looks_written_wrong_is_said_line_by_line() -> None:
    lines = (
        line(100), line(100, "Кириллица"), line(100, phase=3), line(100, phase=None),
        line(100, "Кириллица", phase=3),
    )

    found = reading(*lines, pulls=[played(1, 300)])

    assert found.doubts == {
        1: (Doubt.UNKNOWN_PLAYER,), 2: (Doubt.UNKNOWN_PHASE,), 3: (Doubt.NO_PHASE,),
        4: (Doubt.UNKNOWN_PLAYER, Doubt.UNKNOWN_PHASE),
    }
    # On a boss that names no phase there is none to give.
    assert reading(line(100, phase=None), pulls=[], phases=()).doubts == {}


def test_a_name_two_players_share_is_said_where_one_pull_holds_both() -> None:
    twins = (Raider("Emberkin", "Hyjal"), Raider("Emberkin", "Ysondre"))
    apart = {("n1", 1): {11: twins[0]}, ("n1", 2): {12: twins[1]}}
    together = {("n1", 1): dict(enumerate(twins))}

    assert reading(line(100), pulls=[], rosters=apart, raiders=twins).doubts == {}
    assert reading(line(100), pulls=[], rosters=together, raiders=twins).doubts == {
        0: (Doubt.SHARED_NAME,)
    }


def test_a_name_shared_in_a_pull_of_an_earlier_night_is_a_doubt_too() -> None:
    """That night is read with the plan as well, and the line says nothing of the pull."""
    twins = (Raider("Emberkin", "Hyjal"), Raider("Emberkin", "Ysondre"))
    rosters = {("n0", 1): dict(enumerate(twins)), ("n1", 1): {11: twins[0]}}

    assert reading(line(100), pulls=[], rosters=rosters, raiders=twins).doubts == {
        0: (Doubt.SHARED_NAME,)
    }


def two_nights() -> list[Pull]:
    """The hymn at 100 s goes in one pull of two on each night, and on time in P2 on n1 alone."""
    phases = ((1, 0), (2, 150))
    return [
        played(1, 300, 100, 181, opens=phases), played(2, 140, opens=phases),
        played(1, 300, 100, opens=phases, code="n0"), played(2, 300, 60, opens=phases, code="n0"),
    ]


def test_a_phase_s_measure_is_read_on_the_nights_held_to_the_plan() -> None:
    # Nobody called Stonewake is there: their line is in no share.
    lines = (
        line(30, phase=2), line(100), line(60, "Bríala", DOME), line(60, "Stonewake", DOME)
    )
    planned = NightPlan(in_force=reading(*lines, pulls=two_nights()), held=frozenset({"n1"}))

    first, second = plan_measures(planned, "n1", PHASES)

    assert (first.key, first.label) == ("plan.1", "Cooldowns posés à l'heure en P1")
    assert (second.key, second.label) == ("plan.2", "Cooldowns posés à l'heure en P2")
    assert (first.unit, first.better, first.badge) == (Unit.PERCENT, Better.HIGHER, Badge.DERIVED)
    assert not first.against_kills
    assert first.parts == {("n1", 1): Part(1, 2), ("n1", 2): Part(0, 2)}
    assert second.parts == {("n1", 1): Part(1, 1)}
    # Held to the same plan the night before, that night has its figures too.
    both = planned.model_copy(update={"held": frozenset({"n0", "n1"})})
    assert plan_measures(both, "n1", PHASES)[0].parts[("n0", 1)] == Part(1, 2)


def test_a_line_s_own_measure_is_read_on_every_night_and_names_nobody() -> None:
    lines = (line(100, measure="hymn"), line(30, phase=2, visit=2, measure="again"))
    planned = NightPlan(in_force=reading(*lines, pulls=two_nights()), held=frozenset({"n1"}))

    [_, own] = plan_measures(planned, "n1", PHASES)

    assert (own.key, own.label) == ("plan.hymn", "Long Hymn à 1:40 en P1")
    assert own.parts == {
        ("n1", 1): Part(1, 1), ("n1", 2): Part(0, 1),
        ("n0", 1): Part(1, 1), ("n0", 2): Part(0, 1),
    }


def test_a_measure_is_named_by_its_visit_and_without_a_phase() -> None:
    back = played(1, 400, 210, opens=((1, 0), (2, 100), (1, 200)))
    again = NightPlan(in_force=reading(line(10, visit=2, measure="again"), pulls=[back]))
    whole = NightPlan(
        in_force=reading(
            line(60, phase=None, measure="one"), pulls=[played(1, 200, opens=())], phases=()
        ),
        held=frozenset({"n1"}),
    )

    assert [each.label for each in plan_measures(again, "n1", PHASES)] == [
        "Long Hymn à 0:10 en P1, 2e passage"
    ]
    assert [(each.key, each.label) for each in plan_measures(whole, "n1", {})] == [
        ("plan", "Cooldowns posés à l'heure"), ("plan.one", "Long Hymn à 1:00")
    ]
    assert (plan_key(None), plan_key(2), plan_key("hymn")) == ("plan", "plan.2", "plan.hymn")


def test_a_line_of_the_next_plan_is_measured_unless_tonight_s_has_its_name() -> None:
    pulls = two_nights()
    tonight = reading(line(100, measure="hymn"), pulls=pulls)
    following = reading(
        line(60, measure="hymn"), line(60, measure="earlier"), line(20), pulls=pulls
    )

    def measured(planned: NightPlan) -> list[tuple[str, str]]:
        return [(each.key, each.label) for each in plan_measures(planned, "n1", PHASES)]

    assert measured(NightPlan(following=following)) == [
        ("plan.hymn", "Long Hymn à 1:00 en P1"), ("plan.earlier", "Long Hymn à 1:00 en P1")
    ]
    assert measured(
        NightPlan(in_force=tonight, held=frozenset({"n1"}), following=following)
    ) == [
        ("plan.1", "Cooldowns posés à l'heure en P1"), ("plan.hymn", "Long Hymn à 1:40 en P1"),
        ("plan.earlier", "Long Hymn à 1:00 en P1"),
    ]


def test_a_line_of_the_next_plan_is_measured_on_this_night_alone() -> None:
    """Nobody was asked for it, on this night or before: it is where the line starts from."""
    pulls = two_nights()
    lines = (line(100, measure="hymn"),)

    [following] = plan_measures(NightPlan(following=reading(*lines, pulls=pulls)), "n1", PHASES)
    [_, in_force] = plan_measures(
        NightPlan(in_force=reading(*lines, pulls=pulls), held=frozenset({"n1"})), "n1", PHASES
    )

    assert following.parts == {("n1", 1): Part(1, 1), ("n1", 2): Part(0, 1)}
    assert {night for night, _ in in_force.parts} == {"n0", "n1"}


def late_on_n0_alone() -> list[Pull]:
    """The hymn at 200 s: the pull of n0 lived to see it, and that of n1 did not."""
    return [played(1, 150, 100), played(1, 300, 200, code="n0")]


@pytest.mark.parametrize("name", ["in_force", "following"])
def test_a_line_only_an_earlier_night_reached_gives_no_measure_on_this_one(name: str) -> None:
    late = reading(line(200, measure="hymn"), pulls=late_on_n0_alone())

    assert late.tally(0, "n0").pulls == 1
    assert plan_measures(NightPlan().model_copy(update={name: late}), "n1", PHASES) == ()


def test_a_measure_with_no_part_this_night_leaves_its_name_to_the_next_plan() -> None:
    pulls = late_on_n0_alone()
    planned = NightPlan(
        in_force=reading(line(200, measure="hymn"), pulls=pulls), held=frozenset({"n0", "n1"}),
        following=reading(line(100, measure="hymn"), pulls=pulls),
    )

    [own] = plan_measures(planned, "n1", PHASES)

    assert (own.key, own.label) == ("plan.hymn", "Long Hymn à 1:40 en P1")
    assert own.parts == {("n1", 1): Part(1, 1)}


def test_a_night_without_a_plan_has_no_measure() -> None:
    assert plan_measures(NightPlan(), "n1", PHASES) == ()


def moment(from_s: float, to_s: float, opens_s: float = 0) -> MomentReading:
    return MomentReading(
        moment=Moment(Stage(1), round(1_000 * from_s), round(1_000 * to_s)),
        opens_ms=round(1_000 * opens_s), pulls=6, covered=0, spent=Spent(0, 0), kills_share=70,
        kills_spent=Spent(1, 0), kills_press={}, is_bare=True, states={},
    )


def test_a_line_is_in_a_moment_within_five_seconds_of_it() -> None:
    found = moment(100, 120)

    assert [is_in(line(at), found.moment) for at in (94.999, 95, 110, 125, 125.001)] == [
        False, True, True, True, False
    ]
    assert not is_in(line(110, phase=2), found.moment)
    assert not is_in(line(110, visit=2), found.moment)
    assert without_line([found, moment(200, 210)], [line(110)]) == [moment(200, 210)]
    assert without_line([found], []) == [found]


def keeps(*lines: PlanLine, found: MomentReading | None = None) -> int | None:
    """What the hymn, 120 s of base cooldown, is kept for at 1:40-2:00."""
    return kept_for(
        lines, {Stage(1): 0, Stage(2): 174_000}, found or moment(100, 120), RAID[EMBERKIN], HYMN
    )


@pytest.mark.parametrize(
    ("at_s", "kept"),
    [(125, None), (125.001, 125_001), (239.999, 239_999), (240, None), (90, None)],
    ids=["in the moment", "just after", "just before it is back", "back by then", "before"],
)
def test_a_button_is_kept_for_a_line_that_comes_before_it_would_be_back(
    at_s: float, kept: int | None
) -> None:
    assert keeps(line(at_s)) == kept


def test_a_button_asked_for_in_the_moment_itself_is_kept_for_nothing() -> None:
    assert keeps(line(97), line(200)) is None
    assert keeps(line(94), line(200)) == 200_000


def test_a_button_is_kept_for_the_first_line_and_on_the_page_s_clock() -> None:
    # Fifty seconds into P2, which opens at 2:54, is 3:44.
    assert keeps(line(50, phase=2), line(230)) == 224_000
    assert keeps(line(50, phase=2)) == 224_000
    # The moment's own phase opens 30 s in: its end is that much later.
    assert keeps(line(150), found=moment(100, 120, opens_s=30)) is None
    # A phase that neither the kills nor our pulls reached has no clock.
    assert keeps(line(10, phase=3)) is None


def test_a_line_of_the_next_phase_that_opens_with_the_moment_s_end_is_not_later() -> None:
    """The moment ends at 2:51, three seconds before Stage Two opens."""
    ending = moment(150, 171)

    assert keeps(line(2, phase=2), found=ending) is None
    assert keeps(line(2.001, phase=2), found=ending) == 176_001


def test_a_button_is_kept_for_its_own_player_and_line_alone() -> None:
    assert keeps(line(200, "Bríala"), line(200, cooldown=DOME)) is None

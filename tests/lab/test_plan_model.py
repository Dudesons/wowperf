# ABOUTME: The view of a plan of raid cooldowns: every line in its place, every figure written out.
# ABOUTME: Its card, the next plan's, the last pull's, and the buttons the plan keeps for later.

import pytest

from tests.lab.cooldown_nights import (
    BARE,
    COVERED,
    DOME,
    EMBERKIN,
    HYMN,
    PHASES,
    silent_cooldowns,
)
from tests.lab.plan_nights import (
    BEFORE,
    FOLLOWING,
    IN_FORCE,
    LINES,
    ON_TIME,
    READY,
    TONIGHT,
    given,
    held_to,
    planned_cooldowns,
)
from wowperf.lab.cooldown_moments import Stage, State
from wowperf.lab.cooldown_plan import PlanLine
from wowperf.lab.cooldowns_model import NO_COOLDOWNS, CooldownsView, build_cooldowns
from wowperf.lab.nights import Night
from wowperf.lab.plan_lines import Answer, NightPlan, Outcome, PlanReading
from wowperf.lab.plan_model import (
    Count,
    LineRow,
    OutcomeCount,
    Passage,
    PlanCard,
    build_plan_card,
    build_pull_plan,
)
from wowperf.lab.raid_words import Words


def view(
    planned: NightPlan, before: Night | None = BEFORE, *, is_over: bool = True
) -> CooldownsView:
    return build_cooldowns(planned_cooldowns(), PHASES, planned, before, is_over=is_over)


def card(planned: NightPlan, before: Night | None = BEFORE, *, is_over: bool = True) -> PlanCard:
    found = view(planned, before, is_over=is_over).plan
    assert found is not None
    return found


def rows(planned: NightPlan, *, is_over: bool = True) -> dict[tuple[str | None, str], LineRow]:
    return {
        (row.asked.clock, row.asked.player): row for row in card(planned, is_over=is_over).rows
    }


def asking(*lines: PlanLine) -> PlanReading:
    return IN_FORCE.model_copy(update={
        "plan": IN_FORCE.plan.model_copy(update={"lines": lines}), "given": {}, "doubts": {},
        "unpressed": frozenset(),
    })


def test_the_lines_are_in_the_order_of_the_fight_and_an_unknown_phase_s_last() -> None:
    found = [
        (row.asked.phase, row.asked.turn, row.asked.clock, row.asked.since)
        for row in card(held_to()).rows
    ]

    # The second phase opens at 1:35. A phase nobody reached has no clock, only its own time, and
    # a line with no phase has no opening to count from.
    assert found == [
        ("P1", 1, "0:10", None), ("P1", 1, "0:20", None), ("P1", 1, "0:35", None),
        ("P2", 1, "1:37", "0:02"), ("P2", 1, "2:15", "0:40"),
        ("phase inconnue", 2, None, "0:05"), (None, 1, "1:00", None),
    ]


def test_the_phases_nobody_reached_are_each_kept_whole_by_visit_and_no_phase_s_last() -> None:
    def line(stage: Stage, at_ms: int) -> PlanLine:
        return PlanLine(stage=stage, at_ms=at_ms, player="Bríala", cooldown="Grand Dome")

    found = card(held_to(asking(
        line(Stage(None), 1_000), line(Stage(3, 2), 5_000), line(Stage(4), 10_000),
        line(Stage(3), 90_000), line(Stage(3), 30_000),
    ))).rows

    assert [
        (row.asked.phase_id, row.asked.turn, row.asked.since or row.asked.clock) for row in found
    ] == [
        (3, 1, "0:30"), (3, 1, "1:30"), (4, 1, "0:10"), (3, 2, "0:05"), (None, 1, "0:01"),
    ]


def test_a_line_names_its_player_as_the_log_does_and_their_server_where_the_plan_does() -> None:
    found = [
        (row.asked.player, row.asked.server, row.asked.with_server)
        for row in card(held_to()).rows
    ]

    assert found == [
        ("Emberkin", "Hyjal", True), ("Bríala", None, False), ("Emberkin", None, False),
        ("Emberkin", "Ysondre", True), ("Emberkin", "Hyjal", True), ("Кириллица", None, False),
        ("Bríala", None, False),
    ]


def test_a_line_with_the_name_alone_shows_no_server() -> None:
    night = planned_cooldowns().model_copy(update={"players": {EMBERKIN: ("Emberkin", "Hyjal")}})

    [asked] = [
        row.asked for row in build_plan_card(asking(LINES[5]), Words(night, PHASES)).rows
    ]

    assert (asked.player, asked.server, asked.with_server) == ("Emberkin", "Hyjal", False)


def test_a_line_counts_its_pulls_and_says_what_the_others_did_in_a_fixed_order() -> None:
    row = rows(held_to())["0:20", "Bríala"]

    assert row.count == Count(on_time=0, pulls=6)
    assert row.missed == (
        OutcomeCount(outcome=Outcome.LATE, pulls=2, off="11,0"),
        OutcomeCount(outcome=Outcome.READY, pulls=2, off=None),
        OutcomeCount(outcome=Outcome.RECHARGING, pulls=1, off=None),
        OutcomeCount(outcome=Outcome.DEAD, pulls=1, off=None),
        OutcomeCount(outcome=Outcome.ABSENT, pulls=1, off=None),
    )
    assert row.before == Count(on_time=1, pulls=2)
    assert row.is_rare and not row.never

    early = rows(held_to())["2:15", "Emberkin"]
    # How far it was is said without its sign: the word says on which side.
    assert early.missed[0] == OutcomeCount(outcome=Outcome.EARLY, pulls=1, off="7,2")
    assert (early.count, early.missed[1].outcome) == (Count(on_time=2, pulls=3), Outcome.OTHER_SPEC)


def test_a_button_never_pressed_all_night_is_told_from_one_left_ready() -> None:
    found = card(held_to())

    assert [row.never for row in found.rows] == [False, False, False, True, False, True, True]
    assert found.names_never
    # Never pressed, but no pull had the time for its line: there is nothing to tell apart.
    alone = IN_FORCE.model_copy(update={"unpressed": frozenset({4})})
    assert not card(held_to(alone)).names_never
    # Nor where its player was away from the pulls that had it.
    away = asking(LINES[1]).model_copy(update={
        "unpressed": frozenset({0}), "given": given("n1", [Answer(Outcome.ABSENT)]),
    })
    assert not card(held_to(away)).names_never


def test_only_a_line_half_missed_is_marked_and_not_while_the_night_is_followed() -> None:
    def marked(planned: NightPlan, *, is_over: bool = True) -> list[str | None]:
        found = rows(planned, is_over=is_over).items()
        return [clock for (clock, _), row in found if row.is_rare]

    assert marked(held_to()) == ["0:20"]
    assert marked(held_to(), is_over=False) == []


def test_the_share_is_that_of_every_line_and_the_night_before_s_needs_the_same_plan() -> None:
    first, second = card(held_to()), card(held_to(IN_FORCE, "n0"))

    # 2 of 3, 4 of 5, 0 of 6 and 0 of 2.
    assert (first.total, first.share) == (Count(on_time=6, pulls=16), "37,5")
    assert (first.is_same_before, first.share_before) == (False, None)
    # 0 of 1, 1 of 2 and 1 of 2.
    assert (second.is_same_before, second.share_before) == (True, "40,0")


def test_a_first_night_has_nothing_before_it() -> None:
    found = card(held_to(), None)

    assert (found.before, found.is_same_before, found.share_before) == (None, False, None)
    assert [row.before for row in found.rows] == [None] * len(LINES)


def written_after(night: str) -> PlanReading:
    """The plan in force, named after another night."""
    return IN_FORCE.model_copy(
        update={"plan": IN_FORCE.plan.model_copy(update={"night": night})}
    )


@pytest.mark.parametrize(
    ("planned", "flatters"),
    [
        (held_to(), True),
        (held_to(written_after("older"), "n0"), False),
        (held_to(IN_FORCE, "n0"), False),
        (held_to(written_after("older")), False),
    ],
    ids=[
        "the plan's first night", "its second", "a copy that asks for the same",
        "named after an older night",
    ],
)
def test_a_plan_flatters_the_night_it_was_written_after_unless_it_was_asked_the_same(
    planned: NightPlan, flatters: bool
) -> None:
    assert BEFORE.report_code == IN_FORCE.plan.night == "n0"
    assert card(planned).flatters_before is flatters
    assert not card(planned, None).flatters_before


def test_a_plan_no_pull_had_the_time_for_has_no_share() -> None:
    found = card(held_to(asking(LINES[0])))

    assert (found.share, found.rows[0].count, found.rows[0].missed) == (
        None, Count(on_time=0, pulls=0), ()
    )


def test_the_moments_with_no_line_are_named_on_the_page_s_clock() -> None:
    # The hymn at 0:10 is in the first moment; nothing is in the second, 1:45 to 1:55. Its phase
    # opens at 1:35, and a line there counts from that.
    second = Passage(phase="P2", turn=1, start="1:45", end="1:55", since=("0:10", "0:20"))
    assert card(held_to()).bare == (second,)
    # The first phase opens with the pull: the page's clock is its own.
    first = Passage(phase="P1", turn=1, start="0:05", end="0:25", since=None)
    assert card(held_to(asking())).bare == (first, second)
    inside = PlanLine(stage=Stage(2), at_ms=15_000, player="Bríala", cooldown="Grand Dome")
    assert card(held_to(asking(LINES[1], inside))).bare == ()
    quiet = build_cooldowns(planned_cooldowns(moments=(), later=0), PHASES, held_to())
    assert quiet.plan is not None and quiet.plan.bare is None


def test_the_next_plan_is_read_on_this_night_alone_and_marks_nothing() -> None:
    found = view(NightPlan(following=FOLLOWING))

    assert found.plan is None and found.following is not None
    first, second = found.following.rows
    assert (first.count, second.count) == (Count(on_time=0, pulls=6), Count(on_time=1, pulls=2))
    assert not first.is_rare and first.before is None
    assert (found.following.is_draft, found.following.before) == (True, None)
    # The night was not held to it: how much of it went on time is no figure of the raid's.
    assert (found.following.total, found.following.share) == (Count(on_time=1, pulls=8), None)
    assert found.following.bare == ()
    both = view(held_to().model_copy(update={"following": FOLLOWING}))
    assert both.plan == card(held_to()) and both.following == found.following


def test_a_button_ready_is_kept_where_the_plan_asks_for_it_later() -> None:
    def ready(found: CooldownsView, server: str | None) -> list[list[str | None]]:
        """What each of a player's cooldowns is kept for where it was ready, moment by moment."""
        [holder] = [each for each in found.holders if each.server == server]
        return [
            [each.kept for cell in row.cells for each in cell if each.state is State.READY]
            for row in holder.cooldowns
        ]

    found = view(held_to())

    assert found.keeps
    # The dome is asked for at 2:15, less than its four minutes after either moment.
    assert ready(found, "Hyjal") == [["2:15", "2:15"], [None]]
    # Bríala's is asked for at 0:20, in the first moment, and never after.
    assert ready(found, None) == [[None, None]]
    assert not view(held_to(asking(LINES[1]))).keeps
    assert not view(NightPlan(following=IN_FORCE)).keeps


def test_a_shared_name_keeps_nobody_s_button() -> None:
    line = PlanLine(stage=Stage(2), at_ms=40_000, player="Emberkin", cooldown="Grand Dome")
    shared = asking(line).model_copy(update={"doubts": {0: IN_FORCE.doubts[5]}})

    assert view(held_to(asking(line))).keeps
    assert not view(held_to(shared)).keeps


def test_the_players_order_counts_only_what_is_left_ready() -> None:
    """At the marked moment the dome of the first is ready 9 times and kept, that of the second
    3 times and left."""
    left = BARE.model_copy(update={"states": {
        **BARE.states, (EMBERKIN, DOME): {State.READY: 9}, (13, HYMN): {State.READY: 1},
    }})
    night = planned_cooldowns(moments=(COVERED, left))

    def order(planned: NightPlan) -> list[tuple[str, str | None]]:
        found = build_cooldowns(night, PHASES, planned)
        return [(holder.player, holder.server) for holder in found.holders]

    assert order(NightPlan()) == [("Emberkin", "Hyjal"), ("Bríala", None), ("Emberkin", "Ysondre")]
    assert order(held_to()) == [("Bríala", None), ("Emberkin", "Ysondre"), ("Emberkin", "Hyjal")]


def test_every_cooldown_a_plan_asks_for_has_its_tooltip() -> None:
    alone = build_cooldowns(
        planned_cooldowns(moments=(), later=0), PHASES, held_to(asking(LINES[4]))
    )

    assert [each.spell.name for each in alone.tips] == ["Wings"]


def test_a_night_where_nobody_pressed_one_has_its_section_when_a_plan_asks() -> None:
    silent = silent_cooldowns()

    assert build_cooldowns(silent, PHASES) == NO_COOLDOWNS
    for planned in (held_to(), NightPlan(following=FOLLOWING)):
        found = build_cooldowns(silent, PHASES, planned)
        assert found.is_drawn and found.night == TONIGHT and found.holders == ()
        assert found.charts != ()
    # With no kill beside us either, the lines would be bare.
    lone = silent.model_copy(update={"kills": 0})
    assert build_cooldowns(lone, PHASES, held_to()).charts == ()


def test_the_last_pull_says_what_was_not_on_time_in_the_order_of_the_fight() -> None:
    words = Words(planned_cooldowns(), PHASES)

    found = build_pull_plan(IN_FORCE, words, ("n1", 2))

    assert found.count == Count(on_time=2, pulls=4)
    assert [
        (each.asked.clock, each.asked.spell.name, each.outcome, each.off, each.never)
        for each in found.missed
    ] == [
        ("0:20", "Grand Dome", Outcome.LATE, "13,0", False),
        # On that pull's own clock: it opened the second phase at 1:40, and not at 1:35.
        ("1:42", "Long Hymn", Outcome.READY, None, True),
    ]


@pytest.mark.parametrize(
    ("answers", "count"),
    [
        ([ON_TIME], Count(on_time=1, pulls=1)),
        ([Answer(Outcome.ABSENT)], Count(on_time=0, pulls=0)),
        ([Answer(Outcome.OTHER_SPEC)], Count(on_time=0, pulls=0)),
        ([None, READY], Count(on_time=0, pulls=0)),
    ],
    ids=["on time", "absent", "another specialisation", "no time for it"],
)
def test_the_last_pull_counts_only_the_lines_it_counts_for(
    answers: list[Answer | None], count: Count
) -> None:
    reading = asking(LINES[1]).model_copy(update={"given": given("n1", answers)})

    found = build_pull_plan(reading, Words(planned_cooldowns(), PHASES), ("n1", 1))

    assert (found.count, found.missed) == (count, ())
    nothing = build_pull_plan(reading, Words(planned_cooldowns(), PHASES), ("n1", 9))
    assert (nothing.count, nothing.missed) == (Count(on_time=0, pulls=0), ())

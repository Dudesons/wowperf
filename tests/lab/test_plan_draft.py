# ABOUTME: A first plan of raid cooldowns drawn from habits: groups, what is kept, the file's text.
# ABOUTME: Every text written is read back by the plan's own reader, which refuses nothing in it.

from collections.abc import Mapping, Sequence

import pytest

from tests.lab.cooldown_nights import BARE, COVERED, PHASES, cooldowns_of
from tests.lab.test_cooldown_moments import DOME, HYMN
from tests.lab.test_plan_lines import BRIALA, EMBERKIN, RAID, played
from wowperf.lab.cooldown_moments import Moment, Pull, Stage, State
from wowperf.lab.cooldown_plan import Plan, PlanLine, parse_plan
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan_draft import GROUP_MS, Habit, draft_text, habits_of
from wowperf.lab.plan_lines import Outcome, Roster, Tally
from wowperf.lab.player_rows import Raider

NAMES = {each.ability_id: each.name for each in (HYMN, DOME)}
NAMESAKES: Roster = {EMBERKIN: Raider("Emberkin", "Hyjal"), BRIALA: Raider("emberkin", "Ysondre")}


def habits(pulls: Sequence[Pull], roster: Roster = RAID) -> list[Habit]:
    return habits_of(pulls, {pull.key: roster for pull in pulls}, NAMES)


def asked(found: Sequence[Habit]) -> list[tuple[int | None, int, float, str, str]]:
    return [
        (
            each.line.stage.phase_id, each.line.stage.turn, each.line.at_ms / 1_000,
            each.line.player, each.line.cooldown,
        )
        for each in found
    ]


def read_back(text: str) -> Plan:
    return parse_plan("plan.toml", "n1", text, frozenset(NAMES.values()))


def drafted(
    found: Sequence[Habit], phases: Mapping[int, str] = PHASES, **changes: object
) -> str:
    """The text of a night with these habits, whose moments are those of `cooldown_nights`."""
    return draft_text(found, cooldowns_of(**changes), phases)  # type: ignore[arg-type]


def test_presses_that_follow_within_twenty_seconds_are_one_habit_at_their_median() -> None:
    # 40 and 60 are twenty seconds apart, 75 and 95.1 a little more: a group can last longer.
    pulls = [played(n, 200, at) for n, at in enumerate((60, 40, 75, 95.1), start=1)]

    assert GROUP_MS == 20_000
    assert asked(habits(pulls)) == [
        (1, 1, 60, "Emberkin", "Long Hymn"), (1, 1, 95, "Emberkin", "Long Hymn"),
    ]


def test_a_habit_is_one_button_of_one_player_in_one_visit_to_a_phase() -> None:
    pulls = [
        played(1, 200, 10, (10, EMBERKIN, 2), (12, BRIALA, 2)),
        played(2, 200, 110, 160, opens=((1, 0), (2, 50), (1, 100))),
    ]

    assert asked(habits(pulls)) == [
        # By phase, then by visit, then by time, then by player.
        (1, 1, 10, "Emberkin", "Grand Dome"), (1, 1, 10, "Emberkin", "Long Hymn"),
        (1, 1, 12, "Bríala", "Grand Dome"),
        (1, 2, 10, "Emberkin", "Long Hymn"), (1, 2, 60, "Emberkin", "Long Hymn"),
    ]


def test_a_boss_that_names_no_phase_has_its_habits_from_the_pull_s_start() -> None:
    pulls = [played(n, 200, 30, opens=()) for n in range(1, 6)]

    assert asked(habits(pulls)) == [(None, 1, 30, "Emberkin", "Long Hymn")]


def test_a_moment_between_two_seconds_is_written_to_the_nearest() -> None:
    assert asked(habits([played(1, 200, 30.4)]))[0][2] == 30
    assert asked(habits([played(1, 200, 30.6)]))[0][2] == 31


@pytest.mark.parametrize(
    ("pressed", "kept"),
    [
        ((30, 30, 30, 30, 30), True),
        ((30, 30, 30, 30), False),
        # Three of six, then three of seven, on time.
        ((30, 30, 30, None, None, None), True),
        ((30, 30, 30, None, None, None, None), False),
        # All pressed, half of them more than five seconds away from their middle.
        ((20, 20, 20, 30, 40, 40, 40), False),
    ],
    ids=["five pulls", "four pulls", "half", "under half", "pressed, but not at one moment"],
)
def test_a_habit_is_kept_from_five_pulls_and_half_of_them_on_time(
    pressed: Sequence[float | None], kept: bool
) -> None:
    pulls = [
        played(n, 200, *([] if at is None else [at])) for n, at in enumerate(pressed, start=1)
    ]

    [habit] = habits(pulls)

    assert habit.is_kept is kept
    assert habit.tally.pulls == len(pressed)


def test_a_habit_counts_the_pulls_a_line_would() -> None:
    """Lost before the moment, or without its player, a pull says nothing of it."""
    pulls = [*(played(n, 200, 30) for n in range(1, 6)), played(6, 20), played(7, 200)]
    rosters = {pull.key: RAID for pull in pulls} | {("n1", 7): {BRIALA: RAID[BRIALA]}}

    [habit] = habits_of(pulls, rosters, NAMES)

    assert (habit.tally.times, habit.tally.pulls) == ({Outcome.ON_TIME: 5, Outcome.ABSENT: 1}, 5)


def test_two_players_of_one_name_are_told_by_their_server() -> None:
    found = habits([played(1, 200, 10, (20, BRIALA, 2))], NAMESAKES)

    assert [each.line.player for each in found] == ["Emberkin-Hyjal", "emberkin-Ysondre"]


def habit(line: PlanLine, on_time: int, pulls: int) -> Habit:
    return Habit(line=line, tally=Tally(
        times={Outcome.ON_TIME: on_time, Outcome.READY: pulls - on_time}, off_ms={}
    ))


HELD = habit(
    PlanLine(stage=Stage(1), at_ms=70_000, player="Bríala", cooldown="Grand Dome"), 5, 8
)
AGAIN = habit(
    PlanLine(stage=Stage(2, 2), at_ms=5_000, player="Emberkin-Hyjal", cooldown="Long Hymn"), 5, 5
)
LOOSE = (
    habit(PlanLine(stage=Stage(1), at_ms=90_000, player="Bríala", cooldown="Grand Dome"), 1, 9),
    habit(PlanLine(stage=Stage(2, 2), at_ms=9_000, player="Bríala", cooldown="Grand Dome"), 1, 1),
    habit(PlanLine(stage=Stage(7), at_ms=9_000, player="Bríala", cooldown="Grand Dome"), 0, 0),
)


def test_the_file_is_a_draft_whose_lines_are_the_habits_kept() -> None:
    text = drafted((HELD, *LOOSE, AGAIN))

    assert read_back(text) == Plan(
        night="n1", status=NoteStatus.DRAFT, lines=(HELD.line, AGAIN.line)
    )
    assert text.startswith("# Plan de cooldowns de raid, tiré de ce que le raid a fait le ")
    assert (
        "\n# « at » part de l'ouverture de la phase, comme toutes les heures de ce fichier.\n"
    ) in text
    assert '''
status = "draft"

[[line]]  # P1, à l'heure dans 5 pulls sur 8
phase = 1
at = "1:10"
player = "Bríala"
cooldown = "Grand Dome"

[[line]]  # P2, 2e passage, à l'heure dans 5 pulls sur 5
phase = 2
visit = 2
at = "0:05"
player = "Emberkin-Hyjal"
cooldown = "Long Hymn"
''' in text
    assert text.endswith("\n") and not text.endswith("\n\n")


def test_a_habit_that_is_not_kept_says_what_it_lacks() -> None:
    assert '''
# Pressés aussi, mais pas assez régulièrement pour une ligne :
# P1, 1:30, Grand Dome de Bríala : à l'heure dans 1 pull sur 9
# P2, 2e passage, 0:09, Grand Dome de Bríala : 1 pull pour en juger, il en faut 5
# phase inconnue, 0:09, Grand Dome de Bríala : 0 pull pour en juger, il en faut 5
''' in drafted((HELD, *LOOSE))
    assert "Pressés aussi" not in drafted((HELD,))


def test_the_kills_moments_with_no_line_name_who_had_what_ready() -> None:
    """The first moment opens at 0:05, over by 0:25; the second is 0:10 to 0:20 into P2. A habit
    that is not a line covers none."""
    text = drafted((HELD, *LOOSE, habit(HELD.line.model_copy(update={"at_ms": 10_000}), 1, 5)))

    assert '''
# Les moments que les kills proches couvrent, sans aucune de ces lignes :
# P1, 0:05 à 0:25 : 100 % des kills, 8 de nos 8 pulls
#   prêts dans la moitié de ces pulls ou plus : Grand Dome de Emberkin-Hyjal (8), \
Long Hymn de Emberkin-Ysondre (8), Grand Dome de Bríala (5)
# P2, 0:10 à 0:20 : 69 % des kills, 1 de nos 6 pulls
#   prêts dans la moitié de ces pulls ou plus : Long Hymn de Emberkin-Ysondre (5), \
Grand Dome de Bríala (3), Grand Dome de Emberkin-Hyjal (3)
''' in text


def test_a_moment_with_a_line_or_no_button_ready_says_no_more_than_it_has() -> None:
    inside = habit(HELD.line.model_copy(update={"at_ms": 26_000}), 5, 5)
    spent = BARE.model_copy(update={"states": {(EMBERKIN, 1): {State.READY: 2}}})

    text = drafted((inside,), moments=(COVERED, spent))

    assert "P1, 0:05" not in text
    assert text.endswith("# P2, 0:10 à 0:20 : 69 % des kills, 1 de nos 6 pulls\n")
    assert "Les moments que les kills" not in drafted((inside,), moments=(COVERED,))


def test_a_night_with_no_habit_still_gives_a_plan_to_fill() -> None:
    text = drafted((), moments=())

    assert read_back(text) == Plan(night="n1", status=NoteStatus.DRAFT, lines=())
    assert text.endswith('status = "draft"\n')


def test_a_boss_that_names_no_phase_has_none_in_its_lines() -> None:
    line = PlanLine(stage=Stage(None), at_ms=30_000, player="Bríala", cooldown="Grand Dome")
    moment = COVERED.model_copy(update={"moment": Moment(Stage(None), 5_000, 25_000)})

    text = drafted((habit(line, 5, 5), habit(line, 1, 5)), phases={}, moments=(moment,))

    assert "\n# « at » part du début du pull, comme toutes les heures de ce fichier.\n" in text
    assert "l'ouverture de la phase" not in text
    assert "[[line]]  # à l'heure dans 5 pulls sur 5\nat = " in text
    assert "\n# 0:30, Grand Dome de Bríala : à l'heure" in text
    assert read_back(text).lines == (line,)

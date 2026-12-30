# ABOUTME: Reading a night's plans of raid cooldowns against a lab database: nights, rosters, names.
# ABOUTME: Rows are written straight in; the plans are files, in a directory of the test's own.

from pathlib import Path

import pytest

from tests.lab.plan_nights import FOLLOWING, held_to
from tests.lab.rows import ENCOUNTER, player, put
from tests.lab.test_cooldown_rows import (
    DOME,
    HYMN,
    LISTED,
    MAGE,
    PRIEST,
    casts,
    con,
    measured,
    our_night,
    pull,
    their_kills,
)
from tests.lab.test_night_measures import reading
from wowperf.lab.cooldown_plan import Plans, plan_path
from wowperf.lab.cooldown_rows import read_cooldowns
from wowperf.lab.measures import Verdict
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan_lines import NO_PLAN, Doubt, NightPlan, Outcome, PlanReading
from wowperf.lab.plan_rows import (
    plan_notices,
    read_difficulties,
    read_night_plans,
    read_plan_lines,
    with_plan,
)
from wowperf.storage.database import Connection

__all__ = ["con"]

PHASES = {1: "P1", 2: "P2"}

ASKED = '''
[[line]]
phase = 1
at = "0:50"
player = "Emberkin"
cooldown = "Long Hymn"

[[line]]
phase = 2
at = "0:20"
player = "Stonewake"
cooldown = "Grand Dome"
measure = "dome"
'''


def write(directory: Path, night: str, status: str = "validated", text: str = ASKED) -> None:
    path = plan_path(directory, night, ENCOUNTER)
    path.write_text(f'status = "{status}"\n{text}', encoding="utf-8")


def plans(con: Connection, directory: Path, night: str, difficulty: int = 5) -> Plans:
    return read_night_plans(con, directory, night, ENCOUNTER, difficulty, LISTED.names)


def planned(con: Connection, directory: Path, night: str) -> NightPlan:
    measures = measured(con, night)
    return read_plan_lines(
        con, measures, read_cooldowns(con, measures, LISTED, PHASES),
        plans(con, directory, night), PHASES,
    )


def test_a_night_is_held_to_the_plan_named_after_the_one_before(
    con: Connection, tmp_path: Path
) -> None:
    for day, code in enumerate(("n1", "n2", "n3"), start=1):
        our_night(con, code, day=day)
    write(tmp_path, "n1")
    write(tmp_path, "n3", status="draft")

    found = plans(con, tmp_path, "n3")

    assert found.in_force is not None and found.in_force.night == "n1"
    assert found.held == {"n2", "n3"}
    assert found.following is not None and found.following.night == "n3"
    assert plans(con, tmp_path, "n1").in_force is None


def test_a_plan_belongs_to_the_difficulty_of_its_night_s_first_pull(
    con: Connection, tmp_path: Path
) -> None:
    """The second night opens on a Heroic pull and goes on in Mythic: its plan is Heroic's."""
    our_night(con, "n1", day=1)
    pull(con, "n2", 1, "Emberkin", day=2, difficulty=4)
    pull(con, "n2", 2, "Emberkin", day=2)
    our_night(con, "n3", day=3)
    pull(con, "n4", 1, "Emberkin", day=4, difficulty=4)
    write(tmp_path, "n1")
    write(tmp_path, "n2")

    mythic, heroic = plans(con, tmp_path, "n3"), plans(con, tmp_path, "n4", difficulty=4)

    assert read_difficulties(con, ENCOUNTER) == {"n1": 5, "n2": 4, "n3": 5, "n4": 4}
    assert mythic.in_force is not None and mythic.in_force.night == "n1"
    assert mythic.held == {"n2", "n3"}
    assert heroic.in_force is not None and heroic.in_force.night == "n2"


def test_each_line_is_read_on_every_pull_with_who_was_there_and_what_they_played(
    con: Connection, tmp_path: Path
) -> None:
    our_night(con, "n1", pulls=1, day=1)
    our_night(con, "n2", pulls=2, day=2)
    # In a third pull the mage is away, and the priest plays what has no raid cooldown.
    pull(con, "n2", 3, day=2)
    put(con, "players", player(3, PRIEST, "Emberkin", report_code="n2", class_name="Priest",
                               spec="Shadow"))
    casts(con, "n2", 1, PRIEST, HYMN.ability_id, 53_000)
    casts(con, "n2", 1, MAGE, DOME.ability_id, 120_000)
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 50_000)
    write(tmp_path, "n1")

    found = planned(con, tmp_path, "n2")

    assert found.following is None and found.held == {"n2"}
    assert found.in_force is not None
    hymn, dome = (found.in_force.tally(rank, "n2") for rank in (0, 1))
    assert hymn.times == {Outcome.ON_TIME: 1, Outcome.READY: 1, Outcome.OTHER_SPEC: 1}
    assert dome.times == {Outcome.ON_TIME: 1, Outcome.READY: 1, Outcome.ABSENT: 1}
    # The night before had no plan of its own, and is read with this one.
    assert found.in_force.tally(0, "n1").times == {Outcome.ON_TIME: 1}
    assert found.in_force.unpressed == frozenset() and found.in_force.doubts == {}


def test_a_player_is_unknown_only_where_no_pull_of_ours_at_the_boss_holds_them(
    con: Connection, tmp_path: Path
) -> None:
    pull(con, "n0", 1, "Emberkin", "Stonewake", "Bríala", day=1, difficulty=4)
    pull(con, "n1", 1, "Emberkin", day=2)
    pull(con, "n2", 1, "Emberkin", day=3)
    their_kills(con, "k1", "k2", "k3")
    write(tmp_path, "n1", text=ASKED.replace("Emberkin", "Кириллица").replace("phase = 2", ""))

    found = planned(con, tmp_path, "n2")

    # Stonewake was seen on Heroic alone; Кириллица is another guild's, whom nobody names.
    assert found.in_force is not None
    assert found.in_force.doubts == {0: (Doubt.UNKNOWN_PLAYER,), 1: (Doubt.NO_PHASE,)}


def test_a_night_with_no_plan_reads_nothing_and_keeps_its_measures(
    con: Connection, tmp_path: Path
) -> None:
    our_night(con)
    measures = measured(con, "n1")

    assert planned(con, tmp_path, "n1") == NO_PLAN
    assert with_plan(measures, NO_PLAN, PHASES) == measures


@pytest.mark.parametrize(
    ("written", "held"),
    [
        ({"n2": ASKED}, False),
        ({"n1": ASKED}, True),
        # The copy of the plan in force, whose second line has gained a measure.
        ({"n1": ASKED.replace('measure = "dome"\n', ""), "n2": ASKED}, True),
    ],
    ids=["first night of the plan", "second", "a copy that asks for the same"],
)
def test_the_plan_s_measures_come_last_and_a_phase_s_needs_two_nights_of_it(
    con: Connection, tmp_path: Path, written: dict[str, str], held: bool
) -> None:
    for day, code in enumerate(("n1", "n2", "n3"), start=1):
        our_night(con, code, pulls=6, day=day)
    for n in range(1, 7):
        casts(con, "n3", n, PRIEST, HYMN.ability_id, 50_000)
        casts(con, "n3", n, MAGE, DOME.ability_id, 120_000)
    for night, text in written.items():
        write(tmp_path, night, text=text)
    measures = measured(con, "n3")

    read = with_plan(measures, planned(con, tmp_path, "n3"), PHASES)

    assert [each.key for each in read.readings[len(measures.readings):]] == [
        "plan.1", "plan.2", "plan.dome"
    ]
    phase, line = reading(read, "plan.1"), reading(read, "plan.dome")
    assert phase.nights == (None, "0,0 %" if held else None, "100,0 %")
    assert phase.verdict is (Verdict.BETTER if held else None)
    assert phase.kills is None
    # A line named to be followed is read on every night, whatever plan it had.
    assert (line.nights, line.verdict) == (("0,0 %", "0,0 %", "100,0 %"), Verdict.BETTER)


def test_a_line_of_the_next_plan_has_this_night_s_figure_alone_and_no_verdict(
    con: Connection, tmp_path: Path
) -> None:
    """The dome goes on time in every pull of this night and in none of the one before, which
    would read as a gain, and nobody was asked for it yet."""
    for day, code in enumerate(("n1", "n2"), start=1):
        our_night(con, code, pulls=6, day=day)
    for n in range(1, 7):
        casts(con, "n2", n, MAGE, DOME.ability_id, 120_000)
    write(tmp_path, "n2", status="draft")

    read = with_plan(measured(con, "n2"), planned(con, tmp_path, "n2"), PHASES)

    line = reading(read, "plan.dome")
    assert (line.nights, line.verdict, line.chance) == ((None, "100,0 %"), None, None)


@pytest.mark.parametrize(
    ("status", "announced"),
    [
        (NoteStatus.DRAFT, "the next plan, a draft, is at"),
        (NoteStatus.VALIDATED, "the next plan, validated, is at"),
    ],
)
def test_what_is_said_of_a_night_s_plans_names_each_one_and_each_doubt(
    tmp_path: Path, status: NoteStatus, announced: str
) -> None:
    following = PlanReading(
        plan=FOLLOWING.plan.model_copy(update={"status": status}), given=FOLLOWING.given,
        unpressed=FOLLOWING.unpressed, doubts={1: (Doubt.UNKNOWN_PHASE,)},
    )
    both = held_to().model_copy(update={"following": following})
    held = plan_path(tmp_path, "n0", ENCOUNTER)
    coming = plan_path(tmp_path, "n1", ENCOUNTER)

    assert plan_notices(both, tmp_path, ENCOUNTER) == (
        f"the night was held to the plan at {held}",
        f"{held}, Кириллица's Wings at 0:05: none of our pulls at this boss has this player",
        f"{held}, Кириллица's Wings at 0:05: no pull the lab holds has reached this phase at "
        "this difficulty",
        f"{held}, Emberkin's Long Hymn at 0:35: two players of one pull share this name: write "
        "it Name-Server",
        f"{held}, Bríala's Grand Dome at 1:00: this boss has phases: say which",
        f"{announced} {coming}",
        f"{coming}, Bríala's Grand Dome at 0:15: no pull the lab holds has reached this phase "
        "at this difficulty",
    )


def test_nothing_is_said_of_a_night_with_no_plan(tmp_path: Path) -> None:
    assert plan_notices(NO_PLAN, tmp_path, ENCOUNTER) == ()

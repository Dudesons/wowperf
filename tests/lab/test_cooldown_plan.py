# ABOUTME: The file of a plan of raid cooldowns: what it holds, each refusal and its line.
# ABOUTME: Which plan a night is held to: past a draft, a night with none, another difficulty.

from pathlib import Path

import pytest

from wowperf.lab.cooldown_moments import Stage
from wowperf.lab.cooldown_plan import (
    Plan,
    PlanError,
    PlanLine,
    Plans,
    parse_plan,
    plan_path,
    plans_of,
    read_plan,
)
from wowperf.lab.notes import NoteStatus

COOLDOWNS = frozenset({"Long Hymn", "Grand Dome"})
ENCOUNTER = 3492

HYMN = '''[[line]]
phase = 1            # P1
at = "2:10"
player = "Emberkin"
cooldown = "Long Hymn"
'''
DOME = '''[[line]]
phase = 2
visit = 2
at = "0:05"
player = "Bríala-Hyjal"
cooldown = "Grand Dome"
measure = "the_dome"
'''
LATER = HYMN.replace("2:10", "2:11")
"""The hymn asked for a second later."""


def parsed(*lines: str, status: str = "validated") -> Plan:
    text = "\n".join((f'status = "{status}"', "", *lines))
    return parse_plan("plan.toml", "n1", text, COOLDOWNS)


def refusal(*lines: str, status: str = "validated") -> list[str]:
    with pytest.raises(PlanError) as error:
        parsed(*lines, status=status)
    return str(error.value).splitlines()


def test_a_plan_is_read_line_by_line_in_the_file_s_order() -> None:
    assert parsed(DOME, HYMN) == Plan(
        night="n1", status=NoteStatus.VALIDATED,
        lines=(
            PlanLine(
                stage=Stage(2, 2), at_ms=5_000, player="Bríala-Hyjal", cooldown="Grand Dome",
                measure="the_dome",
            ),
            PlanLine(stage=Stage(1), at_ms=130_000, player="Emberkin", cooldown="Long Hymn"),
        ),
    )


def test_a_boss_that_names_no_phase_has_a_line_with_none() -> None:
    [line] = parsed(HYMN.replace("phase = 1            # P1\n", "")).lines

    assert line.stage == Stage(None)


def test_a_plan_may_hold_no_line_yet() -> None:
    assert parsed(status="draft") == Plan(night="n1", status=NoteStatus.DRAFT)


@pytest.mark.parametrize(
    ("was", "now", "place", "why"),
    [
        ('at = "2:10"', 'at = "2:60"', 5, "at must be minutes and seconds"),
        ('at = "2:10"', 'at = "130"', 5, "at must be minutes and seconds"),
        ('at = "2:10"', "at = 130", 5, "at must be minutes and seconds"),
        ("phase = 1 ", 'phase = "P1" ', 4, "phase must be a whole number from 1 on"),
        ("phase = 1 ", "phase = 0 ", 4, "phase must be a whole number from 1 on"),
        ("phase = 1 ", "visit = 1 ", 4, "this line names no phase"),
        ("phase = 1 ", "phase = 1\nvisit = 0 ", 5, "visit must be a whole number from 1 on"),
        ('"Emberkin"', '" "', 6, 'player must be "Name" or "Name-Server"'),
        ("Long Hymn", "Short Hymn", 7, "'Short Hymn' is no raid cooldown; there are Grand Dome, "
         "Long Hymn"),
        ('"Long Hymn"', '["Long Hymn"]', 7, "['Long Hymn'] is no raid cooldown"),
        ("at =", "when =", 5, "a line has no field when; it holds phase, visit, at, player, "),
        ('player = "Emberkin"\n', "", 3, "this line has no player"),
        ('Hymn"\n', 'Hymn"\nmeasure = "Hymn 1"\n', 8, "measure must be lower-case letters and "),
    ],
)
def test_what_a_line_may_not_say_is_refused_with_its_place(
    was: str, now: str, place: int, why: str
) -> None:
    changed = HYMN.replace(was, now)
    assert changed != HYMN

    said = refusal(changed, DOME)

    assert any(
        each.startswith(f"plan.toml, line {place}: ") and why in each for each in said
    ), said


def test_the_place_is_told_in_the_second_line_as_in_the_first() -> None:
    assert refusal(HYMN, DOME.replace("0:05", "5")) == [
        "plan.toml, line 12: at must be minutes and seconds, as \"2:10\", not '5'"
    ]


def test_every_refusal_is_said_at_once() -> None:
    said = refusal(HYMN.replace("2:10", "x"), DOME.replace("Grand", "Small"), status="ready")

    assert [each.split(":")[0] for each in said] == [
        "plan.toml", "plan.toml, line 5", "plan.toml, line 14"
    ]


def test_two_lines_that_ask_for_the_same_thing_are_refused() -> None:
    again = HYMN.replace("Emberkin", "emberkin") + 'measure = "again"\n'

    assert refusal(HYMN, again) == [
        "plan.toml, line 9: an earlier line asks for the same thing"
    ]
    # A second later, or by another player, it is another line.
    assert len(parsed(HYMN, HYMN.replace("2:10", "2:11")).lines) == 2
    assert len(parsed(HYMN, HYMN.replace("Emberkin", "Stonewake")).lines) == 2


def test_a_measure_s_name_that_comes_twice_is_refused() -> None:
    assert refusal(DOME, HYMN + 'measure = "the_dome"\n') == [
        "plan.toml, line 16: an earlier line has the measure 'the_dome' already"
    ]


@pytest.mark.parametrize(
    ("text", "why"),
    [
        ('status = "draft"\nat = 2:10', "is not valid TOML"),
        ('status = "ready"', 'status must be "draft" or "validated", not \'ready\''),
        ("", 'status must be "draft" or "validated", not \'\''),
        ('status = "draft"\nheadline = "x"', "a plan has no field headline; it holds status, line"),
        ('status = "draft"\nline = "2:10"', "each line must be a table, [[line]]"),
    ],
)
def test_what_a_plan_may_not_say_is_refused(text: str, why: str) -> None:
    with pytest.raises(PlanError, match="plan.toml") as error:
        parse_plan("plan.toml", "n1", text, COOLDOWNS)

    assert why in str(error.value)


def test_a_line_written_another_way_is_refused_by_its_number() -> None:
    inline = 'status = "draft"\nline = [{at = "x", player = "Emberkin", cooldown = "Long Hymn"}]'

    with pytest.raises(PlanError, match=r"plan.toml, \[\[line\]\] 1: at must be"):
        parse_plan("plan.toml", "n1", inline, COOLDOWNS)


def write(directory: Path, night: str, status: str = "validated", text: str = HYMN) -> None:
    path = plan_path(directory, night, ENCOUNTER)
    path.parent.mkdir(exist_ok=True)
    path.write_text(f'status = "{status}"\n{text}', encoding="utf-8-sig")


def of(directory: Path, *nights: str, named: tuple[str, ...] = ("n1", "n2", "n3", "n4")) -> Plans:
    return plans_of(directory, ENCOUNTER, nights, named, COOLDOWNS)


def test_a_plan_is_read_under_its_night_and_boss(tmp_path: Path) -> None:
    write(tmp_path / "plans", "n1")

    found = read_plan(tmp_path / "plans", "n1", ENCOUNTER, COOLDOWNS)

    assert found is not None and found.night == "n1" and len(found.lines) == 1
    assert plan_path(tmp_path, "n1", ENCOUNTER) == tmp_path / "n1-3492.toml"
    assert read_plan(tmp_path / "plans", "n2", ENCOUNTER, COOLDOWNS) is None
    assert read_plan(tmp_path / "plans", "n1", ENCOUNTER + 1, COOLDOWNS) is None


def test_a_plan_in_no_known_alphabet_is_refused_with_its_file(tmp_path: Path) -> None:
    plan_path(tmp_path, "n1", ENCOUNTER).write_bytes(b'status = "\xff"')

    with pytest.raises(PlanError, match="n1-3492.toml is not valid TOML"):
        read_plan(tmp_path, "n1", ENCOUNTER, COOLDOWNS)


def test_a_plan_asks_from_the_night_after_the_one_it_is_named_after(tmp_path: Path) -> None:
    write(tmp_path, "n2")

    own, after, later = of(tmp_path, "n1", "n2"), of(tmp_path, "n1", "n2", "n3"), of(
        tmp_path, "n1", "n2", "n3", "n4"
    )

    assert own.in_force is None and own.held == frozenset()
    assert own.following is not None and own.following.night == "n2"
    assert after.in_force is not None and after.in_force.night == "n2"
    assert after.following is None and after.held == {"n3"}
    assert later.in_force == after.in_force and later.held == {"n3", "n4"}


def test_the_latest_validated_plan_is_in_force_and_a_draft_never_is(tmp_path: Path) -> None:
    write(tmp_path, "n1")
    write(tmp_path, "n2", text=DOME)
    write(tmp_path, "n3", status="draft", text=HYMN + DOME)
    write(tmp_path, "n4", status="draft", text=LATER)

    found = of(tmp_path, "n1", "n2", "n3", "n4")

    assert found.in_force is not None and found.in_force.night == "n2"
    assert found.held == {"n3", "n4"}
    assert found.following is not None and found.following.status is NoteStatus.DRAFT


@pytest.mark.parametrize(
    ("copy", "held"),
    [
        (HYMN + DOME, {"n2", "n3"}),
        (HYMN + 'measure = "hymn"\n' + DOME.replace('measure = "the_dome"\n', ""), {"n2", "n3"}),
        (DOME + HYMN, {"n2", "n3"}),
        (HYMN.replace("Emberkin", "EMBERKIN") + DOME, {"n2", "n3"}),
        (LATER + DOME, {"n3"}),
        (HYMN.replace("Emberkin", "Stonewake") + DOME, {"n3"}),
        (HYMN.replace("Long Hymn", "Grand Dome") + DOME, {"n3"}),
        (HYMN.replace("phase = 1", "phase = 2") + DOME, {"n3"}),
        (HYMN, {"n3"}),
        (HYMN + DOME + LATER, {"n3"}),
    ],
    ids=[
        "the same", "its measures aside", "its lines in another order", "a name in capitals",
        "a second later", "another player", "another cooldown", "another phase", "a line less",
        "a line more",
    ],
)
def test_a_copy_that_asks_for_the_same_keeps_the_nights_of_the_plan_it_copies(
    tmp_path: Path, copy: str, held: set[str]
) -> None:
    write(tmp_path, "n1", text=HYMN + DOME)
    write(tmp_path, "n2", text=copy)

    found = of(tmp_path, "n1", "n2", "n3")

    # The copy is the plan in force either way: it is the latest, and its measures are read.
    assert found.in_force is not None and found.in_force.night == "n2"
    assert found.held == held


@pytest.mark.parametrize(
    ("texts", "held"),
    [
        ((HYMN, HYMN, LATER), {"n4"}),
        ((LATER, HYMN, HYMN), {"n3", "n4"}),
        ((HYMN, HYMN, HYMN), {"n2", "n3", "n4"}),
        ((HYMN, LATER, HYMN), {"n4"}),
    ],
    ids=["the last apart", "the first apart", "all alike", "the middle one apart"],
)
def test_the_first_plan_that_asks_for_something_else_ends_the_nights_held(
    tmp_path: Path, texts: tuple[str, ...], held: set[str]
) -> None:
    for night, text in zip(("n1", "n2", "n3"), texts, strict=True):
        write(tmp_path, night, text=text)

    assert of(tmp_path, "n1", "n2", "n3", "n4").held == held


def test_a_draft_or_a_night_with_no_plan_between_two_alike_is_passed_over(tmp_path: Path) -> None:
    nights = ("n1", "n2", "n3", "n4", "n5")
    write(tmp_path, "n1")
    write(tmp_path, "n2", status="draft", text=DOME)
    write(tmp_path, "n4")

    found = of(tmp_path, *nights, named=nights)

    assert found.in_force is not None and found.in_force.night == "n4"
    assert found.held == {"n2", "n3", "n4", "n5"}


def test_a_plan_named_after_a_night_of_another_difficulty_is_passed_over(tmp_path: Path) -> None:
    write(tmp_path, "n1")
    write(tmp_path, "n2")

    found = of(tmp_path, "n1", "n2", "n3", named=("n1", "n3"))

    assert found.in_force is not None and found.in_force.night == "n1"
    assert found.held == {"n2", "n3"}


def test_a_night_with_no_plan_reads_none(tmp_path: Path) -> None:
    assert of(tmp_path, "n1", "n2") == Plans()

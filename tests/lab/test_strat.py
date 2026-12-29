# ABOUTME: The strategy's file: what it says, everything it may not, and which one a night had.
# ABOUTME: A refusal names the file and the place in it, once for each fault.

from datetime import date
from pathlib import Path
from typing import Any

import pytest

from tests.lab.rows import ENCOUNTER
from tests.lab.strat_files import BLOW, DOME, ECLIPSE, SOAK, strategy, text_of, write_strategy
from wowperf.lab.strat import (
    Cone,
    Kind,
    StrategyError,
    When,
    parse_strategy,
    read_strategy,
    strategy_on,
)

SOURCE = Path("strats") / "3492-2026-12-20.json"


def refusals(document: Any) -> list[str]:
    with pytest.raises(StrategyError) as refused:
        parse_strategy(SOURCE, text_of(document))
    lines = str(refused.value).split("\n")
    assert all(line.startswith(f"{SOURCE}") for line in lines)
    return [line.removeprefix(f"{SOURCE}: ") for line in lines]


def with_moment(**changes: Any) -> dict[str, Any]:
    document = strategy()
    document["moments"][0].update(changes)
    return document


def with_side(**changes: Any) -> dict[str, Any]:
    document = strategy()
    document["moments"][0]["sides"][1].update(changes)
    return document


def with_reminder(**changes: Any) -> dict[str, Any]:
    document = strategy()
    document["reminders"][0].update(changes)
    return document


def without(document: dict[str, Any], *path: str | int) -> dict[str, Any]:
    *parents, last = path
    held: Any = document
    for step in parents:
        held = held[step]
    del held[last]
    return document


def test_a_strategy_is_read_whole() -> None:
    found = parse_strategy(SOURCE, text_of(strategy()))

    assert (found.source, found.encounter_id, found.difficulty) == (SOURCE, ENCOUNTER, 5)
    assert found.written == date(2026, 12, 20)
    soak, bubble, blow, wall = found.meetings
    assert (soak.name, soak.kind, soak.spell) == ("Soak de la queue", Kind.GATHER, SOAK)
    assert (soak.when, soak.radius) == (When(None, 40_400), 9.4)
    assert [side.centre for side in soak.sides] == [(24.0, 1542.4), (-24.0, 1563.4)]
    assert soak.sides[0].expected == (("Emberkin",), ("Stonewake", "Кириллица"))
    assert (bubble.around_caster, bubble.sides[0].centre, bubble.is_placed) == (True, None, True)
    assert (blow.kind, blow.spell, blow.when) == (Kind.AVOID, BLOW, When(ECLIPSE, 5_000))
    assert blow.sides[0].cone == Cone(90, 60)
    assert blow.sides[0].outside == (("Stonewake", "Кириллица"), ("Bríala",))
    assert (wall.spell, wall.is_placed) == (None, False)
    dome, leave, healers = found.reminders[1:4]
    assert (dome.spell, dome.when, dome.text) == (DOME, When(ECLIPSE, 12_000), "DOME")
    assert (leave.spell, healers.player) == (None, ())


def test_a_side_with_no_place_leaves_the_moment_without_one() -> None:
    found = parse_strategy(SOURCE, text_of(with_side(at_yd=None)))

    assert not found.meetings[0].is_placed


def test_a_circle_with_no_radius_has_no_place_even_around_its_caster() -> None:
    found = parse_strategy(SOURCE, text_of(with_moment(radius_yd=None, around_caster=True)))

    assert found.meetings[0].radius is None
    assert not found.meetings[0].is_placed


@pytest.mark.parametrize(
    ("document", "said"),
    [
        (strategy(format=2), "format must be 1, the one this lab reads, not 2"),
        (strategy(encounter="3492"), "encounter must be an id of the game"),
        (strategy(written="29/12/2026"), 'written must be a day written "YYYY-MM-DD"'),
        (strategy(written="20261229"), 'written must be a day written "YYYY-MM-DD"'),
        (strategy(moments={}), "moments must be a list of objects"),
        (strategy(more=1), "a strategy has no field more"),
        (without(strategy(), "difficulty"), "this strategy has no difficulty"),
        (with_moment(kind="soak"), 'moments, number 1: kind must be "gather" or "avoid"'),
        (with_moment(at_s="0:40"), "moments, number 1: at_s must be a number"),
        (with_moment(at_s=-1), "moments, number 1: at_s counts from the pull"),
        (with_moment(radius_yd=0), "moments, number 1: radius_yd must be a positive number"),
        (with_moment(around_caster=1), "moments, number 1: around_caster must be true or false"),
        (with_moment(spell=0), "moments, number 1: spell must be an id of the game"),
        (with_moment(sides=[]), "moments, number 1: sides must hold one side or more"),
        (with_moment(cone=[0, 90]), "moments, number 1: a moment has no field cone"),
        (with_moment(**{"from": {"spell": "x"}}), 'moments, number 1: from must be "pull" or'),
        (without(strategy(), "moments", 0, "radius_yd"),
         "moments, number 1: this moment has no radius_yd"),
        (with_side(at_yd=[1]), "moments, number 1: side 2: at_yd must be [x, y] in yards"),
        (with_side(name="Queue à droite"),
         "moments, number 1: two sides are named 'Queue à droite'"),
        (with_side(cone=[0, 0]), "moments, number 1: side 2: cone must be [direction, opening]"),
        (with_side(expected=["Emberkin"]),
         "moments, number 1: side 2: expected holds a player who must be the list of one"),
        (with_side(expected=[[]]), "moments, number 1: side 2: expected holds a player who"),
        (without(strategy(), "moments", 0, "sides", 1, "at_yd"),
         "moments, number 1: side 2: this side has no at_yd"),
        (with_reminder(player="Emberkin"), "reminders, number 1: player must be the list of one"),
        (with_reminder(text=" "), "reminders, number 1: text must be a text"),
        (with_reminder(ph=1), "reminders, number 1: a reminder has no field ph"),
    ],
)
def test_what_a_strategy_may_not_say_is_refused_where_it_says_it(
    document: dict[str, Any], said: str
) -> None:
    [refusal] = refusals(document)

    assert refusal.startswith(said)


def test_every_fault_is_said_at_once() -> None:
    document = with_moment(kind="soak", at_s=None)
    document["reminders"][1]["spell"] = -3

    assert len(refusals(document)) == 3


def test_a_reminder_that_repeats_an_earlier_one_is_refused_once_nothing_else_is_wrong() -> None:
    document = strategy()
    document["reminders"].append({**document["reminders"][0], "text": "AGAIN"})

    assert refusals(document) == [
        "reminders, number 6: an earlier one asks for the same thing"
    ]


def test_two_instructions_at_one_moment_are_no_repeat() -> None:
    document = strategy()
    document["reminders"].append({**document["reminders"][2], "text": "REVIENS"})

    assert len(parse_strategy(SOURCE, text_of(document)).reminders) == 6


@pytest.mark.parametrize("text", ["{", "[]"])
def test_a_file_that_holds_no_object_is_refused(text: str) -> None:
    with pytest.raises(StrategyError, match="3492-2026-12-20.json"):
        parse_strategy(SOURCE, text)


def test_a_file_that_is_no_text_is_refused_by_its_name(tmp_path: Path) -> None:
    path = tmp_path / "3492-2026-12-20.json"
    path.write_bytes(b"\xff\xfe\x00{")

    with pytest.raises(StrategyError, match="is not valid JSON"):
        read_strategy(path)


def test_a_night_is_held_to_the_latest_strategy_written_that_day_or_before(
    tmp_path: Path,
) -> None:
    for written in ("2026-12-20", "2026-12-22", "2026-12-29"):
        write_strategy(tmp_path, written)

    def held(day: int) -> date | None:
        found = strategy_on(tmp_path, ENCOUNTER, 5, date(2026, 12, day))
        return None if found is None else found.written

    assert [held(day) for day in (19, 20, 21, 22, 31)] == [
        None, date(2026, 12, 20), date(2026, 12, 20), date(2026, 12, 22), date(2026, 12, 29),
    ]


def test_a_strategy_of_another_boss_or_difficulty_holds_no_night(tmp_path: Path) -> None:
    write_strategy(tmp_path, "2026-12-20", encounter=99)
    write_strategy(tmp_path, "2026-12-21")
    write_strategy(tmp_path, "2026-12-22", difficulty=4)

    found = strategy_on(tmp_path, ENCOUNTER, 5, date(2026, 12, 23))

    assert found is not None and found.written == date(2026, 12, 21)
    assert strategy_on(tmp_path / "none", ENCOUNTER, 5, date(2026, 12, 23)) is None


def test_a_file_that_says_another_day_than_its_name_is_refused(tmp_path: Path) -> None:
    path = write_strategy(tmp_path, "2026-12-20")
    path.rename(tmp_path / f"{ENCOUNTER}-2026-12-21.json")

    with pytest.raises(StrategyError, match="says boss 3492 on 2026-12-20"):
        strategy_on(tmp_path, ENCOUNTER, 5, date(2026, 12, 23))


def test_a_file_of_the_boss_whose_name_holds_no_day_is_refused(tmp_path: Path) -> None:
    write_strategy(tmp_path, "2026-12-20").rename(tmp_path / f"{ENCOUNTER}-mythique.json")

    with pytest.raises(StrategyError, match="mythique"):
        strategy_on(tmp_path, ENCOUNTER, 5, date(2026, 12, 23))

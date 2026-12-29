# ABOUTME: A strategy's reminders: which can be judged, what became of each, and as a plan's lines.
# ABOUTME: Pulls are made by hand, in seconds, with the helpers of the plan's own tests.

from typing import Any

import pytest

from tests.lab.strat_files import ECLIPSE
from tests.lab.test_plan_lines import BRIALA, EMBERKIN, RAID, played
from wowperf.domain.season import (
    CooldownAbility,
    DefensiveAbility,
    Defensives,
    ExternalAbility,
    Externals,
)
from wowperf.lab.cooldown_moments import Press, Stage
from wowperf.lab.plan_lines import Answer, Outcome
from wowperf.lab.player_rows import Raider
from wowperf.lab.raid_cooldowns import RaidCooldowns
from wowperf.lab.strat import Reminder, When
from wowperf.lab.strat_reminders import (
    Unread,
    answers_on,
    every_button,
    lines_of,
    sorted_out,
    under_own_ids,
    zeros_of,
)

HYMN = CooldownAbility(ability_id=1, name="Long Hymn", cooldown_seconds=120)
HANDS = ExternalAbility(
    ability_id=30, name="Hands", cooldown_seconds=300, also_cast_as=(31,), charges=2
)
SKIN = DefensiveAbility(ability_id=40, name="Skin", cooldown_seconds=60)
GRIP = CooldownAbility(ability_id=50, name="Grip", cooldown_seconds=90)
POTION = ExternalAbility(ability_id=60, name="Potion", cooldown_seconds=300, also_cast_as=(61,))
BUTTONS = every_button(
    RaidCooldowns(entries=(("Priest/Holy", (HYMN,)),), reduces=frozenset()),
    Externals(entries=(
        ("Paladin/Holy", (HANDS,)),
        ("Priest/Holy", (ExternalAbility(ability_id=1, name="Other", cooldown_seconds=9),)),
    )),
    Defensives(entries=(("Priest/Holy", (SKIN,)),)),
    more=(("Priest/Holy", (GRIP, SKIN)), ("Priest/Shadow", (GRIP,))),
    everyone=(POTION,),
)


def reminder(at_s: float = 50, spell: int | None = 1, zero: int | None = None, *who: str,
             text: str = "GO") -> Reminder:
    return Reminder(
        player=who or ("Emberkin",), spell=spell, when=When(zero, round(1_000 * at_s)), text=text
    )


def test_every_listed_cooldown_is_a_button_the_first_list_naming_it() -> None:
    held = dict(BUTTONS.held.entries)

    assert [(each.ability_id, each.name) for each in held["Priest/Holy"]] == [
        (1, "Long Hymn"), (40, "Skin"), (50, "Grip"), (60, "Potion"), (61, "Potion"),
    ]
    assert [(each.ability_id, each.charges) for each in held["Paladin/Holy"]] == [
        (30, 2), (31, 2), (60, 1), (61, 1),
    ]
    assert [each.name for each in held["Priest/Shadow"]] == ["Grip", "Potion", "Potion"]
    assert (BUTTONS.own_id[31], BUTTONS.names[31]) == (30, "Hands")


def test_a_press_logged_under_another_id_is_of_the_cooldown_it_is_listed_by() -> None:
    hands = dict(BUTTONS.held.entries)["Paladin/Holy"]
    pull = played(1, 100, held={EMBERKIN: hands}).model_copy(
        update={"presses": (Press(50_000, EMBERKIN, 31),)}
    )

    found = under_own_ids(pull, BUTTONS)

    assert found.presses == (Press(50_000, EMBERKIN, 30),)
    assert [each.ability_id for each in found.held[EMBERKIN]] == [30, 60]
    [asked] = sorted_out([reminder(spell=31)], BUTTONS).asked
    assert answers_on(found, RAID, {}, [asked]) == {0: Answer(Outcome.ON_TIME, 0)}


def test_a_reminder_for_one_potion_is_answered_by_any() -> None:
    drinks = dict(BUTTONS.held.entries)["Priest/Shadow"]
    pull = under_own_ids(played(1, 400, held={EMBERKIN: drinks}).model_copy(
        update={"presses": (Press(50_000, EMBERKIN, 61),)}
    ), BUTTONS)
    asked = sorted_out([reminder(50, 60), reminder(200, 60)], BUTTONS).asked

    assert answers_on(pull, RAID, {}, asked) == {
        0: Answer(Outcome.ON_TIME, 0), 1: Answer(Outcome.RECHARGING),
    }


def test_a_reminder_says_why_it_cannot_be_judged() -> None:
    reminders = (
        reminder(spell=None), reminder().model_copy(update={"player": ()}), reminder(spell=999),
        reminder(), reminder(spell=None).model_copy(update={"player": ()}),
    )

    found = sorted_out(reminders, BUTTONS)

    assert [why for _, why in found.unread] == [
        Unread.NO_SPELL, Unread.NO_PLAYER, Unread.UNLISTED, Unread.NO_SPELL,
    ]
    assert [(each.ability_id, each.cooldown) for each in found.asked] == [(1, "Long Hymn")]


@pytest.mark.parametrize(
    ("pressed_s", "zeros", "outcome"),
    [
        (52, {ECLIPSE: 40_000}, Answer(Outcome.ON_TIME, 2_000)),
        (60, {ECLIPSE: 40_000}, Answer(Outcome.LATE, 10_000)),
        (52, {}, None),
    ],
)
def test_a_reminder_is_judged_by_the_plan_s_rule_from_its_own_zero(
    pressed_s: float, zeros: dict[int, int], outcome: Answer | None
) -> None:
    [asked] = sorted_out([reminder(10, 1, ECLIPSE)], BUTTONS).asked
    pull = played(1, 200, held={EMBERKIN: (HYMN,)}).model_copy(
        update={"presses": (Press(round(1_000 * pressed_s), EMBERKIN, 1),)}
    )

    assert answers_on(pull, RAID, zeros, [asked]).get(0) == outcome


def test_a_reminder_finds_its_player_by_any_of_their_characters() -> None:
    [asked] = sorted_out([reminder(50, 1, None, "Stonewake", "Bríala")], BUTTONS).asked
    pull = played(1, 200, held={BRIALA: (HYMN,)}).model_copy(
        update={"presses": (Press(50_000, BRIALA, 1),)}
    )

    assert answers_on(pull, RAID, {}, [asked]) == {0: Answer(Outcome.ON_TIME, 0)}
    assert answers_on(pull, {}, {}, [asked]) == {0: Answer(Outcome.ABSENT)}


def lines(*reminders: Reminder, **changes: Any) -> list[tuple[Stage, int]]:
    given = {"opens": {Stage(1): 0, Stage(2): 174_000}, "zeros": {ECLIPSE: 174_000}, **changes}
    found, _ = lines_of(reminders, {1: "Long Hymn"}, **given)
    return [(line.stage, line.at_ms) for line in found]


def test_a_reminder_for_a_raid_cooldown_is_a_line_from_its_stage_s_opening() -> None:
    assert lines(reminder(50), reminder(200), reminder(12, 1, ECLIPSE)) == [
        (Stage(1), 50_000), (Stage(2), 26_000), (Stage(2), 12_000),
    ]
    assert lines(reminder(50), opens={}) == [(Stage(None), 50_000)]
    assert lines(reminder(50), opens={Stage(None): 0}) == [(Stage(None), 50_000)]


def test_only_a_raid_cooldown_asked_of_a_player_is_a_line() -> None:
    assert lines(
        reminder(spell=40), reminder(spell=None), reminder().model_copy(update={"player": ()})
    ) == []


def test_two_reminders_that_come_to_one_line_are_one() -> None:
    assert lines(reminder(186), reminder(12, 1, ECLIPSE)) == [(Stage(2), 12_000)]


def test_a_reminder_whose_zero_no_pull_has_is_told_apart() -> None:
    late = reminder(12, 1, 777)

    found, undated = lines_of([late], {1: "Long Hymn"}, {Stage(1): 0}, {})

    assert (found, undated) == ((), (late,))
    assert zeros_of([late, reminder()]) == {777}


def test_a_line_is_for_its_player_by_any_character() -> None:
    [line], _ = lines_of(
        [reminder(50, 1, None, "Stonewake", "Bríala")], {1: "Long Hymn"}, {}, {}
    )

    assert (line.player, line.others) == ("Stonewake", ("Bríala",))
    assert line.is_for(Raider("Bríala", "Ysondre")) and line.is_for(Raider("Stonewake", None))
    assert not line.is_for(Raider("Emberkin", None))

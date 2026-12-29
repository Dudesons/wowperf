# ABOUTME: Unit tests for the page of a boss we never pulled: its moments and what it explains.
# ABOUTME: Five kills of other guilds and their raid cooldowns, built in the test; none is named.

from collections import Counter
from typing import Any

from tests.lab.test_boss_model import RAWLINGS, ULATEK
from tests.lab.test_cooldown_moments import At, pull
from tests.lab.test_level_model import (
    HEART,
    KILLS,
    VENOM_EGG,
    drawn,
    kill_damage,
    kill_deaths,
    kill_lives,
    kill_openings,
    kill_pulls,
    kill_time,
    kills_rows,
)
from wowperf.lab.comparable import Origin
from wowperf.lab.cooldown_rows import KillCooldowns
from wowperf.lab.prepared_model import Answered, PreparedRows, build_prepared_page
from wowperf.lab.spell_facts import MobFacts

HOLDER = 11
OPENS = {
    "ref1": ((1, 0), (2, 174), (3, 319)), "ref2": ((1, 0), (2, 174), (3, 318)),
    "ref3": ((1, 0), (2, 175), (3, 320)), "ref4": ((1, 0), (2, 174), (3, 319)),
    "ref5": ((1, 0), (2, 172), (3, 318)),
}
PRESSED: dict[str, tuple[At, ...]] = {
    # At 50 s, all but ref5 press; at 190 s, in Stage Two, ref1, ref3 and ref4 do.
    "ref1": ((50, HOLDER, 1), (50, HOLDER, 2), (190, HOLDER, 1)),
    "ref2": ((50, HOLDER, 1),),
    "ref3": ((50, HOLDER, 1), (190, HOLDER, 2)),
    "ref4": ((50, HOLDER, 2), (190, HOLDER, 2)),
    "ref5": (),
}


def cooldowns(pressed: dict[str, tuple[At, ...]] = PRESSED) -> KillCooldowns:
    return KillCooldowns(
        names={1: "Long Hymn", 2: "Grand Dome"}, cooldowns={1: (90, 120), 2: (240,)},
        reduces=frozenset({2}), icons={1: "spell_x.jpg"},
        pulls=tuple(
            pull(1, kill.duration_ms / 1000, *pressed[kill.report_code], code=kill.report_code,
                 opens=OPENS[kill.report_code])
            for kill in KILLS
        ),
    )


def prepared_rows(**changes: Any) -> PreparedRows:
    values: dict[str, Any] = {
        "encounter_id": 3500, "boss": "Ula'tek", "difficulty": 5, "size": 20,
        "origin": Origin.ELSEWHERE, "level": kills_rows(), "reads_falls": False,
        "cooldowns": cooldowns(), "draw": "wowperf lab references 3500 --difficulty 5",
    }
    return PreparedRows(**{**values, **changes})


def three_kills_rows() -> PreparedRows:
    """The smallest comparison drawn: three kills, one of them the fastest quarter."""
    three = tuple(kill for kill in KILLS if kill.report_code in {"ref1", "ref2", "ref3"})
    codes = {kill.report_code for kill in three}
    level = drawn(
        report_code=None, kills=three,
        pulls=tuple(each for each in kill_pulls() if each.report_code in codes),
        openings=tuple(each for each in kill_openings() if each.report_code in codes),
        deaths=tuple(each for each in kill_deaths() if each.report_code in codes),
        adds=tuple(each for each in kill_lives() if each.report_code in codes),
        phase_time=tuple(each for each in kill_time() if each.report_code in codes),
        targets=tuple(each for each in kill_damage() if each.report_code in codes),
    )
    few = cooldowns().model_copy(update={
        "pulls": tuple(each for each in cooldowns().pulls if each.key[0] in codes)
    })
    return prepared_rows(level=level, cooldowns=few)


def test_a_moment_is_the_kills_and_reads_the_fastest_beside_them() -> None:
    first, second = build_prepared_page(prepared_rows()).moments

    assert (first.phase, first.start, first.end) == ("Stage One", "0:45", "0:55")
    # Four of the five press; of the fastest, ref2 does and ref5 does not.
    assert first.cells == (Answered(percent=80, kills=5), Answered(percent=50, kills=2))
    # On the median kill's clock: Stage Two opens at 2:54, and two kills in five have a press
    # five seconds away from 11 s in.
    assert (second.phase, second.start) == ("Second Stage", "3:05")
    assert second.cells == (Answered(percent=60, kills=5), Answered(percent=0, kills=2))


def test_a_moment_names_what_the_nearest_kills_press_the_most_pressed_first() -> None:
    first, second = build_prepared_page(prepared_rows()).moments

    assert [(each.spell.name, each.percent) for each in first.pressed] == [
        ("Long Hymn", 60), ("Grand Dome", 40),
    ]
    assert [(each.spell.name, each.percent) for each in second.pressed] == [
        ("Grand Dome", 40), ("Long Hymn", 20),
    ]


def test_a_cooldown_shown_has_one_tooltip_and_one_never_shown_has_none() -> None:
    only_hymns = {code: tuple(p for p in each if p[2] == 1) for code, each in PRESSED.items()}

    both = build_prepared_page(prepared_rows()).raid_spells
    [hymn] = build_prepared_page(prepared_rows(cooldowns=cooldowns(only_hymns))).raid_spells

    assert [(tip.spell.name, tip.reduces, tip.cooldowns) for tip in both] == [
        ("Grand Dome", True, ("4 min",)), ("Long Hymn", False, ("1 min 30", "2 min")),
    ]
    assert hymn.spell.name == "Long Hymn"


def test_kills_that_press_nothing_have_no_moment() -> None:
    page = build_prepared_page(prepared_rows(cooldowns=cooldowns(dict.fromkeys(PRESSED, ()))))

    assert (page.moments, page.raid_spells) == ((), ())


def test_the_adds_and_the_targets_have_their_tooltips_from_the_kills_facts() -> None:
    facts = (
        MobFacts(game_id=RAWLINGS, pulls=5, arrived=16, first_ms=40_000, killed=11),
    )

    page = build_prepared_page(prepared_rows(mobs=facts))

    assert page.mobs[RAWLINGS].pulls == 5
    assert set(page.mobs) <= {RAWLINGS, ULATEK, VENOM_EGG, HEART}


def test_the_smallest_comparison_drawn_has_three_kills_and_one_fastest() -> None:
    page = build_prepared_page(three_kills_rows())

    assert [column.pulls for column in page.level.columns] == [3, 1]
    assert page.moments[0].cells == (
        Answered(percent=100, kills=3), Answered(percent=100, kills=1)
    )


def test_a_spell_s_tooltip_counts_the_deaths_the_kills_lay_to_it() -> None:
    spells = build_prepared_page(prepared_rows()).spells
    counted = Counter(death.killing_ability_id for death in kill_deaths())

    assert spells
    assert {each: tip.deaths for each, tip in spells.items()} == {
        each: counted[each] for each in spells
    }

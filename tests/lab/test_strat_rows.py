# ABOUTME: Reading a night against a strategy from a lab database: casts, places, blows, presses.
# ABOUTME: Rows are written straight in; what a pull never lived to see is no fault of anybody's.

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.lab.rows import ENCOUNTER, enemy_cast, put
from tests.lab.strat_files import strategy
from tests.lab.strat_nights import (
    GATHERS,
    MAGE,
    NIGHT,
    PRIEST,
    ROGUE,
    stands,
    strat_night,
    struck,
)
from tests.lab.test_cooldown_rows import LISTED
from wowperf.domain.season import Defensives, Externals
from wowperf.lab.gathers import NO_GATHERS, Gathers
from wowperf.lab.measures import NightMeasures
from wowperf.lab.nights import NightFacts, name_nights
from wowperf.lab.plan_lines import Answer, Outcome
from wowperf.lab.store import connect
from wowperf.lab.strat import parse_strategy
from wowperf.lab.strat_moments import Presence, Shared
from wowperf.lab.strat_reminders import every_button
from wowperf.lab.strat_rows import StrategyReading, read_strategy_on
from wowperf.storage.database import Connection

SOAKED, BUBBLED, BLOWN, WALL = range(4)
BUTTONS = every_button(LISTED, Externals(entries=()), Defensives(entries=()))


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        strat_night(con)
        yield con
    finally:
        con.close()


def read(
    con: Connection, gathers: Gathers = GATHERS, document: dict[str, Any] | None = None
) -> StrategyReading:
    measures = NightMeasures(
        encounter_id=ENCOUNTER, boss="Ula'tek", difficulty=5, kills=0, readings=(),
        nights=name_nights([NightFacts(report_code=NIGHT, report_start_ms=0)]),
        is_record=False, unread=(),
    )
    return read_strategy_on(
        con, parse_strategy(Path("x"), json.dumps(document or strategy())), measures, BUTTONS,
        gathers, {(NIGHT, n): (n, False) for n in (1, 2, 3)},
    )


def presences(reading: StrategyReading, pull: int, rank: int) -> list[Presence]:
    return [each.presence for each in reading.pulls[pull - 1].landings[rank].stood.values()]


def test_each_circle_is_read_as_its_cast_ends_and_never_past_the_loss(con: Connection) -> None:
    reading = read(con)

    assert [pull.attempt for pull in reading.pulls] == [1, 2, 3]
    assert [
        {rank: each.at_ms for rank, each in pull.landings.items()} for pull in reading.pulls
    ] == [{SOAKED: 40_000, BUBBLED: 71_000, BLOWN: 105_500}, {SOAKED: 41_000}, {}]
    assert reading.readable == {SOAKED, BUBBLED, BLOWN}


def test_the_caster_s_place_says_the_side_and_the_players_who_is_in(con: Connection) -> None:
    reading = read(con)
    first, second = (pull.landings[SOAKED] for pull in reading.pulls[:2])

    assert (first.side, second.side) == ("Queue à droite", "Queue à gauche")
    assert presences(reading, 1, SOAKED) == [Presence.INSIDE, Presence.ELSEWHERE]
    assert presences(reading, 2, SOAKED) == [Presence.INSIDE, Presence.DEAD]
    assert first.others == (ROGUE,)


def test_the_blow_s_size_says_how_many_were_in(con: Connection) -> None:
    landings = [pull.landings[SOAKED] for pull in read(con).pulls[:2]]

    # On the second pull one is in by the places, one is nowhere known, and the blow says four.
    assert [each.shared for each in landings] == [Shared(2, 8), Shared(4, 8)]
    assert [each.is_doubtful for each in landings] == [False, True]
    assert [each.landings[SOAKED].shared for each in read(con, NO_GATHERS).pulls[:2]] == [
        None, None,
    ]


def test_a_shelter_s_blow_says_who_was_out_with_no_place_at_all(con: Connection) -> None:
    assert presences(read(con), 1, BUBBLED) == [
        Presence.INSIDE, Presence.ELSEWHERE, Presence.ELSEWHERE,
    ]
    assert set(presences(read(con, NO_GATHERS), 1, BUBBLED)) == {Presence.UNKNOWN}


def test_a_tick_or_a_later_blow_of_the_same_ability_is_not_the_cast_s(con: Connection) -> None:
    put(
        con, "damage_taken",
        *({**row, "tick": True} for row in struck(1, 30, 71_000, 502, 5, PRIEST)),
        *struck(1, 40, 72_000, 502, 5, PRIEST),
    )

    assert presences(read(con), 1, BUBBLED)[0] is Presence.INSIDE


def test_a_circle_from_a_zero_counts_from_the_end_of_its_first_cast(con: Connection) -> None:
    landing = read(con).pulls[0].landings[BLOWN]

    assert landing.stood[("Emberkin",)].presence is Presence.INSIDE
    assert [each.presence for each in landing.banned.values()] == [
        Presence.ELSEWHERE, Presence.INSIDE,
    ]
    assert landing.is_held is False


def test_a_pull_that_outlived_an_hour_with_no_cast_says_so(con: Connection) -> None:
    # The second pull lives to 80 s: past the bubble's 71.4 s and five more. The third does not.
    assert [pull.uncast for pull in read(con).pulls] == [set(), {BUBBLED}, set()]


def test_a_cast_on_the_pull_s_last_instant_is_past_the_loss(con: Connection) -> None:
    put(con, "enemy_casts", enemy_cast(3, 9, 9_000, 503, report_code=NIGHT))
    document = strategy()
    document["moments"][BLOWN].update({"from": "pull", "at_s": 8})

    reading = read(con, document=document)

    assert BLOWN not in reading.pulls[2].landings
    assert BLOWN not in reading.pulls[2].uncast


def test_a_player_with_readings_too_far_apart_has_no_place(con: Connection) -> None:
    con.execute("DELETE FROM damage_taken WHERE target_id = ? AND ability_id = 999", [MAGE])
    put(con, "damage_taken", stands(1, MAGE, 38_000, 0, 0), stands(1, MAGE, 40_600, 0, 0))

    assert presences(read(con), 1, SOAKED) == [Presence.INSIDE, Presence.UNKNOWN]


def test_a_circle_with_a_blow_that_tells_nothing_and_no_place_is_not_read(con: Connection) -> None:
    document = strategy()
    document["moments"][BUBBLED]["around_caster"] = False

    assert BUBBLED in read(con, document=document).readable
    assert BUBBLED not in read(con, NO_GATHERS, document).readable


def test_a_shelter_with_no_radius_is_read_from_its_blow_and_a_soak_is_not(
    con: Connection,
) -> None:
    document = strategy()
    for rank in (SOAKED, BUBBLED):
        document["moments"][rank]["radius_yd"] = None

    reading = read(con, document=document)

    assert SOAKED not in reading.readable and BUBBLED in reading.readable
    assert presences(reading, 1, BUBBLED) == [
        Presence.INSIDE, Presence.ELSEWHERE, Presence.ELSEWHERE,
    ]


def test_a_shelter_whose_side_cannot_be_told_is_not_read(con: Connection) -> None:
    document = strategy()
    [side] = document["moments"][BUBBLED]["sides"]
    document["moments"][BUBBLED].update(
        {"radius_yd": None, "sides": [side, {**side, "name": "Autre", "expected": []}]}
    )

    assert BUBBLED not in read(con, document=document).readable

    for at, each in enumerate(document["moments"][BUBBLED]["sides"]):
        each["at_yd"] = [40 * at, 1500]

    assert BUBBLED in read(con, document=document).readable


def test_the_reminders_are_judged_on_each_pull_that_had_the_time(con: Connection) -> None:
    reading = read(con)

    assert [asked.cooldown for asked in reading.reminders.asked] == ["Long Hymn", "Grand Dome"]
    assert [pull.answers for pull in reading.pulls] == [
        {0: Answer(Outcome.ON_TIME, 1_000), 1: Answer(Outcome.LATE, 8_000)},
        {0: Answer(Outcome.RECHARGING)}, {},
    ]

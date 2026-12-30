# ABOUTME: Reading a night's raid cooldowns from a lab database: presses, phases, deaths, players.
# ABOUTME: Rows are written straight in; other guilds' kills are read, and no one in them named.

from collections.abc import Iterator
from itertools import count
from pathlib import Path
from typing import Any

import pytest

from tests.lab.rows import (
    ENCOUNTER,
    PULL_MS,
    ability,
    fight,
    player,
    put,
    reach,
    reference,
    window,
)
from tests.lab.test_night_measures import DAY, reading
from wowperf.domain.season import CooldownAbility
from wowperf.lab.cooldown_moments import (
    Absence,
    Moment,
    Press,
    Pull,
    Spent,
    Stage,
    State,
    Stretch,
)
from wowperf.lab.cooldown_rows import (
    NightCooldowns,
    read_cooldowns,
    read_kill_cooldowns,
    read_pulls,
    with_cooldowns,
)
from wowperf.lab.measures import NightMeasures
from wowperf.lab.night_measures import read_night_measures
from wowperf.lab.raid_cooldowns import RaidCooldowns
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

HYMN = CooldownAbility(ability_id=1, name="Long Hymn", cooldown_seconds=120, group=True)
QUICK_HYMN = HYMN.model_copy(update={"cooldown_seconds": 90})
DOME = CooldownAbility(ability_id=2, name="Grand Dome", cooldown_seconds=240, group=True)
LISTED = RaidCooldowns(
    entries=(
        ("Mage/Frost", (DOME,)), ("Priest/Discipline", (QUICK_HYMN,)), ("Priest/Holy", (HYMN,)),
    ),
    reduces=frozenset({2}),
)
PRIEST, MAGE, ROGUE = 11, 12, 13
SEQ = count()


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def pull(
    con: Connection, code: str, n: int, *names: str, day: int = 1, reach_ms: int = 160_000,
    phased: bool = True, **changes: Any,
) -> None:
    """A pull lost at 160 s, in Stage Two since 100 s, of a priest, a mage and a rogue."""
    put(con, "fights", fight(n, report_code=code, report_start_ms=DAY * day, **changes))
    put(con, "pull_reach", reach(n, "lost", reach_ms, 2, report_code=code))
    if phased:
        put(
            con, "phase_windows",
            window(n, 0, 1, 0, 100_000, report_code=code),
            window(n, 1, 2, 100_000, 240_000, report_code=code),
        )
    specs = (("Priest", "Holy"), ("Mage", "Frost"), ("Rogue", "Outlaw"))
    put(con, "players", *(
        player(n, 11 + at, name, report_code=code, class_name=specs[at][0], spec=specs[at][1])
        for at, name in enumerate(names)
    ))


def our_night(con: Connection, code: str = "n1", pulls: int = 2, day: int = 1) -> None:
    for n in range(1, pulls + 1):
        pull(con, code, n, "Emberkin", "Stonewake", "Bríala", day=day)


def their_kills(con: Connection, *codes: str) -> None:
    """Kills that all press their hymn 50 s in."""
    for index, code in enumerate(codes):
        pull(con, code, 1, "Кириллица", side="others", kill=True, reach_ms=240_000)
        put(con, "reference_kills", reference(1, report_code=code, guild_id=index + 1))
        casts(con, code, 1, PRIEST, HYMN.ability_id, 50_000)


def casts(
    con: Connection, code: str, n: int, who: int, what: int, *at_ms: int, kind: str = "cast"
) -> None:
    put(con, "casts", *(
        {
            "report_code": code, "fight_id": n, "seq": next(SEQ), "ts": n * PULL_MS + at,
            "event_type": kind, "source_id": who, "ability_id": what,
        }
        for at in at_ms
    ))


def dies(con: Connection, code: str, n: int, who: int, at_ms: int) -> None:
    put(con, "deaths", {
        "report_code": code, "fight_id": n, "seq": next(SEQ), "ts": n * PULL_MS + at_ms,
        "target_id": who,
    })


def measured(con: Connection, night: str) -> NightMeasures:
    return read_night_measures(con, night, ENCOUNTER, "Ula'tek", 5)


def read(con: Connection, night: str = "n1") -> NightCooldowns:
    return read_cooldowns(con, measured(con, night), LISTED, {1: "P1", 2: "P2"})


def pulls(con: Connection, night: str = "n1") -> list[Pull]:
    ours, _ = read_pulls(con, measured(con, night), (), LISTED)
    return ours


def test_a_press_is_read_in_time_order_up_to_the_loss_from_a_player_who_has_it(
    con: Connection,
) -> None:
    our_night(con, pulls=1)
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 120_000, 30_000, 159_999, 160_000)
    # The start of a cast, one the mage has not, one of no list, and one by no player.
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 40_000, kind="begincast")
    casts(con, "n1", 1, MAGE, HYMN.ability_id, 41_000)
    casts(con, "n1", 1, PRIEST, 77, 42_000)
    casts(con, "n1", 1, 701, HYMN.ability_id, 43_000)

    [mine] = pulls(con)

    assert mine.presses == tuple(
        Press(at, PRIEST, HYMN.ability_id) for at in (30_000, 120_000, 159_999)
    )
    assert mine.held == {PRIEST: (HYMN,), MAGE: (DOME,)}
    assert [(stage, each.opened_ms, each.closed_ms) for stage, each in mine.stretches.items()] == [
        (Stage(1), 0, 100_000), (Stage(2), 100_000, 160_000)
    ]


def test_a_player_who_changes_specialisation_has_what_they_play_in_each_pull(
    con: Connection,
) -> None:
    our_night(con, pulls=1)
    pull(con, "n1", 2)
    put(con, "players", player(2, PRIEST, "Emberkin", report_code="n1", class_name="Priest",
                               spec="Shadow"))
    for n in (1, 2):
        casts(con, "n1", n, PRIEST, HYMN.ability_id, 30_000)

    first, second = pulls(con)

    assert (first.held[PRIEST], second.held) == ((HYMN,), {})
    assert (len(first.presses), second.presses) == (1, ())


def test_a_player_is_back_at_their_first_cast_after_a_death(con: Connection) -> None:
    our_night(con, pulls=1)
    dies(con, "n1", 1, PRIEST, 50_000)
    # Half a second after the death, a cast was on its way.
    casts(con, "n1", 1, PRIEST, 77, 49_000, 50_500, 80_000, 61_000)
    casts(con, "n1", 1, PRIEST, 77, 55_000, kind="begincast")
    dies(con, "n1", 1, MAGE, 60_000)

    [mine] = pulls(con)

    assert mine.absences == {
        PRIEST: (Absence(50_000, 61_000),), MAGE: (Absence(60_000, None),)
    }


def test_rows_within_the_border_after_a_death_are_not_a_return(con: Connection) -> None:
    our_night(con, pulls=1)
    dies(con, "n1", 1, PRIEST, 50_000)
    # A Demon Hunter's spell is still written 1,023 ms after the death, and the border is 1,200 ms:
    # a row exactly at the border is not a return, and the first row one millisecond past it is.
    casts(con, "n1", 1, PRIEST, 77, 51_023, 51_200, 51_201)

    [mine] = pulls(con)

    assert mine.absences == {PRIEST: (Absence(50_000, 51_201),)}


def test_the_kills_near_us_give_the_moments_and_no_one_in_them_is_named(con: Connection) -> None:
    our_night(con)
    their_kills(con, "k1", "k2", "k3")
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 52_000)

    found = read(con)

    [moment] = found.reading.moments
    assert (found.kills, moment.moment) == (3, Moment(Stage(1), 45_000, 55_000))
    assert (moment.pulls, moment.covered, moment.kills_share) == (2, 1, 100)
    assert moment.states == {(PRIEST, 1): {State.PRESSED: 1, State.READY: 1}}
    assert found.players == {
        PRIEST: ("Emberkin", "Hyjal"), MAGE: ("Stonewake", "Hyjal"), ROGUE: ("Bríala", "Hyjal")
    }


def test_the_kills_are_kept_with_their_presses_for_what_else_is_read_on_them(
    con: Connection,
) -> None:
    our_night(con)
    their_kills(con, "k1", "k2", "k3")

    found = read(con)

    assert [(each.key, [press.at_ms for press in each.presses]) for each in found.kill_pulls] == [
        (("k1", 1), [50_000]), (("k2", 1), [50_000]), (("k3", 1), [50_000]),
    ]
    assert [each.key for each in found.pulls] == [("n1", 1), ("n1", 2)]


def test_what_reduces_damage_is_counted_apart_for_the_kills_and_for_us(con: Connection) -> None:
    our_night(con)
    their_kills(con, "k1", "k2", "k3")
    for code in ("k1", "k2", "k3"):
        put(con, "players", player(1, MAGE, "Stonewake", report_code=code, class_name="Mage",
                                   spec="Frost"))
        casts(con, code, 1, MAGE, DOME.ability_id, 52_000)
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 50_000)
    casts(con, "n1", 1, MAGE, DOME.ability_id, 51_000)

    [moment] = read(con).reading.moments

    assert moment.kills_spent == Spent(presses=2, reducing=1)
    assert moment.spent == Spent(presses=1, reducing=0.5)


def test_a_phase_the_pull_comes_back_to_is_a_stage_with_its_own_presses(con: Connection) -> None:
    pull(con, "n1", 1, "Emberkin", phased=False)
    put(
        con, "phase_windows",
        window(1, 0, 1, 0, 100_000, report_code="n1"),
        window(1, 1, 2, 100_000, 130_000, report_code="n1"),
        window(1, 2, 1, 130_000, 240_000, report_code="n1"),
    )
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 30_000, 110_000, 150_000)

    [mine] = pulls(con)

    def pressed(at_ms: int) -> tuple[Press, ...]:
        return (Press(at_ms, PRIEST, HYMN.ability_id),)

    assert mine.stretches == {
        Stage(1): Stretch(0, 100_000, pressed(30_000)),
        Stage(2): Stretch(100_000, 130_000, pressed(10_000)),
        Stage(1, 2): Stretch(130_000, 160_000, pressed(20_000)),
    }


def test_nothing_is_kept_of_the_players_of_a_kill(con: Connection) -> None:
    our_night(con)
    their_kills(con, "k1", "k2", "k3")
    dies(con, "k1", 1, PRIEST, 60_000)

    _, kills = read_pulls(con, measured(con, "n1"), (("k1", 1), ("k2", 1)), LISTED)

    assert [each.key for each in kills] == [("k1", 1), ("k2", 1)]
    assert [(each.held, each.absences) for each in kills] == [({}, {}), ({}, {})]


def test_the_last_night_alone_names_its_players(con: Connection) -> None:
    pull(con, "n0", 1, day=1)
    put(con, "players", player(1, 14, "Кириллица", report_code="n0"))
    our_night(con, "n1", day=2)

    assert set(read(con).players) == {PRIEST, MAGE, ROGUE}


def test_each_cooldown_has_its_name_its_base_cooldowns_and_the_log_s_art(con: Connection) -> None:
    our_night(con)
    put(con, "abilities", {**ability(1, "Long Hymn"), "report_code": "n1"})

    found = read(con)

    assert found.names == {1: "Long Hymn", 2: "Grand Dome"}
    assert found.cooldowns == {1: (90, 120), 2: (240,)}
    assert found.icons == {1: "spell_x.jpg"}
    assert found.reduces == {2}


def test_a_boss_that_names_no_phase_is_read_from_the_pull_s_start(con: Connection) -> None:
    pull(con, "n1", 1, "Emberkin", phased=False)
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 30_000)

    [mine] = pulls(con)

    assert list(mine.stretches) == [Stage(None)]


def test_the_measure_stands_last_over_the_same_nights(con: Connection) -> None:
    for day, code in enumerate(("n1", "n2"), 1):
        our_night(con, code, day=day)
    their_kills(con, "k1", "k2", "k3")
    casts(con, "n2", 1, PRIEST, HYMN.ability_id, 50_000)
    before = measured(con, "n2")

    measures = with_cooldowns(before, read(con, "n2"))

    assert measures.readings[:-1] == before.readings
    found = reading(measures, "covered.1")
    assert found == measures.readings[-1]
    assert (found.nights, found.kills) == (("0,0 %", "50,0 %"), "100,0 %")
    assert found.verdict is not None


def test_a_night_with_no_kill_keeps_its_measures_as_they_were(con: Connection) -> None:
    our_night(con)
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 50_000)
    before = measured(con, "n1")

    assert with_cooldowns(before, read(con)) == before


def test_the_kills_named_are_read_with_no_night_of_ours_beside_them(con: Connection) -> None:
    our_night(con)
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 30_000)
    their_kills(con, "k1", "k2", "k3")
    put(con, "abilities", {**ability(1, "Long Hymn"), "report_code": "k1"})
    # Named too, and fought at another difficulty.
    pull(con, "k4", 1, "Кириллица", side="others", kill=True, difficulty=4)
    casts(con, "k4", 1, PRIEST, HYMN.ability_id, 50_000)

    found = read_kill_cooldowns(con, ENCOUNTER, 5, [("k1", 1), ("k3", 1), ("k4", 1)], LISTED)

    assert [each.key for each in found.pulls] == [("k1", 1), ("k3", 1)]
    assert found.cooldowns == {1: (90, 120), 2: (240,)}
    assert [each.presses for each in found.pulls] == [(Press(50_000, PRIEST, 1),)] * 2
    assert (found.names, found.reduces, found.icons) == (
        {1: "Long Hymn", 2: "Grand Dome"}, frozenset({2}), {1: "spell_x.jpg"},
    )

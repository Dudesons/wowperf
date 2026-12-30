# ABOUTME: Reading the Doomscale eggs from a lab database: ours and the kills', each judged.
# ABOUTME: Rows are written straight in; other guilds' players are read, and none of them named.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.mechanics.doomscale.pulls import (
    BRIALA,
    CODE,
    EMBERKIN,
    KIRILLITSA,
    NAMES,
    ROLES,
    SEQ,
    STONEWAKE,
    adds,
    carries,
    delivers,
    dies,
    put_kills,
    put_pull,
    stands,
)
from tests.lab.mechanics.doomscale.table import APPEARED, HATCH, RAVENOUS, RULE, SHELL
from tests.lab.rows import ENCOUNTER, put, taken
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull, DoomscaleRows
from wowperf.lab.mechanics.doomscale.judge import Bystander, Fate
from wowperf.lab.mechanics.doomscale.read import read_doomscale
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

ALL = "encounter_id = ? AND difficulty = ?"
HIGH_LEFT = RULE.corners[0]


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def read(con: Connection, scope: str = ALL) -> DoomscaleRows:
    return read_doomscale(con, RULE, scope, [ENCOUNTER, 5])


def only(con: Connection) -> DoomscalePull:
    [pull] = read(con).pulls
    return pull


def test_a_pull_of_ours_is_read_from_its_start_with_its_players_named(con: Connection) -> None:
    put_pull(con, 3)
    delivers(con, 3, EMBERKIN, 0, 258_000)
    last_ms = carries(con, 3, KIRILLITSA, 3, 262_000)
    dies(con, 3, KIRILLITSA, last_ms + 500)
    adds(con, 3, RAVENOUS, HATCH, HATCH, last_ms + 600)
    # What another ability does to a player says nothing of an egg.
    put(con, "damage_taken", *(
        taken(3, next(SEQ), 255_000, BRIALA, 90, ability_id=other, report_code=CODE)
        for other in (SHELL - 1, SHELL + 1)
    ))

    pull = only(con)

    assert (pull.key, pull.is_ours, pull.outcome) == ((CODE, 3), True, "lost")
    assert (pull.reach_ms, pull.hatch_ms) == (HATCH + 10_000, HATCH)
    assert (pull.names, pull.roles) == (NAMES, ROLES)
    assert [(egg.corner, egg.player, egg.fate, egg.taken_ms, egg.ended_ms)
            for egg in pull.eggs] == [
        ("haut gauche", EMBERKIN, Fate.DELIVERED, 258_000, 267_000),
        ("bas droite", KIRILLITSA, Fate.CARRIER_DIED, 262_000, 270_600),
        ("haut droite", None, Fate.HATCHED, None, HATCH),
        ("bas gauche", None, Fate.HATCHED, None, HATCH),
    ]


def test_a_corner_is_told_by_a_place_as_old_as_the_rule_allows(con: Connection) -> None:
    """A mage takes the egg and leaps away: five seconds before the first strike they were at
    its corner, and since then they are out of reach of every corner."""
    put_pull(con, 1)
    stands(con, 1, EMBERKIN, 253_000, HIGH_LEFT.x, HIGH_LEFT.y)
    stands(con, 1, EMBERKIN, 257_000, 0, 0)
    put(con, "damage_taken", taken(
        1, next(SEQ), 258_000, EMBERKIN, 90, ability_id=SHELL, report_code=CODE
    ))

    [egg] = [egg for egg in only(con).eggs if egg.player == EMBERKIN]

    assert egg.corner == "haut gauche"


def test_a_kill_of_another_guild_is_read_and_no_one_in_it_named(con: Connection) -> None:
    put_kills(con, "k1")

    pull = only(con)

    assert (pull.key, pull.is_ours, pull.outcome) == (("k1", 1), False, "kill")
    assert [(egg.corner, egg.player, egg.fate) for egg in pull.eggs] == [
        (corner.name, player, Fate.DELIVERED)
        for corner, player in zip(RULE.corners, NAMES, strict=True)
    ]
    assert (pull.names, pull.roles) == ({}, ROLES)


def test_a_pull_lost_before_the_eggs_appear_is_not_one_that_saw_them(con: Connection) -> None:
    put_pull(con, 1, eggs=0)
    put_pull(con, 2)

    found = read(con)

    assert [pull.fight_id for pull in found.pulls] == [2]
    assert [egg.fate for egg in found.pulls[0].eggs] == [Fate.UNKNOWN] * 4


def test_the_scope_alone_says_which_pulls_are_read(con: Connection) -> None:
    put_pull(con, 1)
    put_pull(con, 2, encounter_id=3000)
    put_pull(con, 3, difficulty=4)
    put_kills(con, "k1")

    ours = read(con, f"side = 'ours' AND {ALL}")

    assert [pull.key for pull in ours.pulls] == [(CODE, 1)]
    assert [pull.key for pull in read(con).kills] == [("k1", 1)]


def beside(pull: DoomscalePull) -> dict[str | None, tuple[Bystander, ...] | None]:
    return {egg.corner: egg.beside for egg in pull.eggs}


def test_who_stood_beside_is_read_from_casts_and_from_hits_taken(con: Connection) -> None:
    put_pull(con, 1)
    adds(con, 1, RAVENOUS, *[HATCH] * 4)
    stands(con, 1, EMBERKIN, HATCH - 2_000, HIGH_LEFT.x + 3, HIGH_LEFT.y)
    put(con, "damage_taken", taken(
        1, next(SEQ), HATCH - 1_000, BRIALA, 90, report_code=CODE, resource_actor=2,
        x=round(100 * HIGH_LEFT.x), y=round(100 * (HIGH_LEFT.y + 4)),
    ))
    # Neither an add nor a player who has not moved for long is beside anything.
    stands(con, 1, 701, HATCH - 1_000, HIGH_LEFT.x, HIGH_LEFT.y)
    stands(con, 1, STONEWAKE, HATCH - 4_000, HIGH_LEFT.x, HIGH_LEFT.y)

    found = beside(only(con))

    assert found == {
        "haut gauche": (
            Bystander(player=EMBERKIN, yards=3, stood_ms=2_000),
            Bystander(player=BRIALA, yards=4, stood_ms=1_000),
        ),
        "haut droite": (), "bas gauche": (), "bas droite": (),
    }


def test_nobody_waits_beside_an_egg_that_is_not_there_yet(con: Connection) -> None:
    """A position every two seconds, from ten seconds before the eggs appear to the hatch."""
    put_pull(con, 1)
    adds(con, 1, RAVENOUS, *[HATCH] * 4)
    for at_ms in range(APPEARED - 10_000, HATCH, 2_000):
        stands(con, 1, EMBERKIN, at_ms, HIGH_LEFT.x, HIGH_LEFT.y)

    [stood] = beside(only(con))["haut gauche"] or ()

    assert stood.stood_ms == HATCH - APPEARED


def test_who_stood_beside_an_egg_of_a_kill_is_not_read(con: Connection) -> None:
    """No kill has let one hatch: this one did, for the test."""
    put_pull(con, 1, code="k1", side="others")
    adds(con, 1, RAVENOUS, *[HATCH] * 4, code="k1")
    stands(con, 1, EMBERKIN, HATCH - 1_000, HIGH_LEFT.x, HIGH_LEFT.y, code="k1")

    assert set(beside(only(con)).values()) == {None}


def test_a_player_s_places_read_from_a_cast_and_a_hit_are_judged_in_time_order(
    con: Connection,
) -> None:
    """The newest place is a cast and the older one a hit, so the view yields them the wrong way
    round unless the places are sorted by time: the walk back would then count two seconds too
    few."""
    put_pull(con, 1)
    adds(con, 1, RAVENOUS, *[HATCH] * 4)
    stands(con, 1, EMBERKIN, HATCH - 1_000, HIGH_LEFT.x, HIGH_LEFT.y)
    put(con, "damage_taken", taken(
        1, next(SEQ), HATCH - 3_000, EMBERKIN, 90, report_code=CODE, resource_actor=2,
        x=round(100 * HIGH_LEFT.x), y=round(100 * HIGH_LEFT.y),
    ))

    assert beside(only(con))["haut gauche"] == (
        Bystander(player=EMBERKIN, yards=0, stood_ms=3_000),
    )


def test_a_pull_is_as_long_as_its_end_less_its_start_so_its_eggs_lie_on_the_ground(
    con: Connection,
) -> None:
    """Pull 3 starts 3 000 s into the report and is lost before its eggs hatch: its eggs are on
    the ground, not hatched by the report's clock."""
    put_pull(con, 3, end_ms=APPEARED + 6_000, reach_ms=APPEARED + 6_000)

    assert [egg.fate for egg in only(con).eggs] == [Fate.GROUND] * 4

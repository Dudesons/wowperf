# ABOUTME: The rules of a raider's survival: who they are read beside, and what each player gives.
# ABOUTME: Pure facts in, small enough to count by hand; a kill's moments are cut at our pulls.

import pytest

from tests.lab.player_page import TONIGHT, lived, ours, peer
from wowperf.domain.analysis.recap import (
    COOLDOWN,
    FADED,
    HELD,
    PRESSED,
    READY,
    UNJUDGED,
    UNSEEN,
)
from wowperf.lab.contacts import Contact
from wowperf.lab.death_tools import Tool
from wowperf.lab.kill_cut import cut_at
from wowperf.lab.measures import Part
from wowperf.lab.player_measures import Alive, Seat
from wowperf.lab.survival import (
    Cause,
    Fell,
    Left,
    added_up,
    causes_of,
    companions,
    hits_taken,
    hurt_among,
    left_at,
    while_alive,
)


def mate(actor: int, fight: int) -> Alive:
    return lived((TONIGHT, fight, actor))


def touch(
    seat: Seat, at_ms: int, phase_id: int | None = 1, before: float | None = 90.0,
    in_phase_ms: int | None = None,
) -> Contact:
    return Contact(
        pull=(seat[0], seat[1]), player=seat[2], phase_id=phase_id, at_ms=at_ms,
        in_phase_ms=at_ms if in_phase_ms is None else in_phase_ms, x=None, y=None, hits=1,
        whole=None, taken=None, before=before,
    )


def tool(name: str, state: str, ability_id: int | None = 1) -> Tool:
    return Tool(ability_id=ability_id, ability=name, state=state)


def test_the_others_are_those_who_played_at_least_half_of_the_raider_s_pulls() -> None:
    mates = [*(mate(12, n) for n in range(1, 5)), mate(13, 1), mate(13, 2), mate(14, 1)]

    found = companions(mates, pulls=4)

    assert [[each.seat for each in pulls] for pulls in found] == [
        [(TONIGHT, n, 12) for n in range(1, 5)], [(TONIGHT, 1, 13), (TONIGHT, 2, 13)],
    ]
    # Half of five is two and a half.
    assert [pulls[0].seat[2] for pulls in companions(mates, pulls=5)] == [12]


def test_players_are_added_up_from_three_on_those_with_nothing_to_say_aside() -> None:
    parts = [Part(1, 10), Part(0, 20), None, Part(0, 0), Part(2, 30)]

    # One in ten, none in twenty and two in thirty are three in sixty, no median of zero.
    assert added_up(parts) == (Part(3, 60), 3)
    assert added_up(parts[:4]) is None


def test_what_touched_a_player_once_dead_is_not_theirs() -> None:
    seat = ours(1)
    alive = lived(seat, p1=50_000, reach_ms=100_000)
    contacts = [touch(seat, 50_000), touch(seat, 50_001), touch(ours(2), 10_000)]

    # The hit that killed them is.
    assert while_alive(contacts, [alive]) == {seat: [contacts[0]]}


def test_hits_are_counted_over_the_time_alive_in_their_phase() -> None:
    seat = peer(1)
    alive = lived(seat, p1=100_000, p2=60_000)
    found = [touch(seat, 10_000), touch(seat, 90_000)]

    assert hits_taken(alive, found, 1) == Part(2, 100_000)
    # Of our two pulls one had left the phase at 90 s: the kill counts for 50 s and all of 100.
    assert hits_taken(alive, found, 1, cut_at([50_000, 100_000])) == Part(1.5, 75_000)
    assert hits_taken(alive, [], 2) == Part(0, 60_000)
    assert hits_taken(alive, [], 3) is None


@pytest.mark.parametrize(("spent_ms", "counts"), [(9_999, False), (10_000, True)])
def test_a_phase_counts_from_ten_seconds_alive_in_it(spent_ms: int, counts: bool) -> None:
    found = hits_taken(lived(ours(1), p1=spent_ms), [touch(ours(1), 5_000)], 1)
    assert (found is not None) is counts


def test_already_hurt_is_under_the_line_where_the_log_says_a_life() -> None:
    seat = peer(1)
    found = [
        touch(seat, 10_000, before=69.9), touch(seat, 20_000, before=70.0),
        touch(seat, 30_000, before=None), touch(seat, 90_000, before=10.0),
    ]

    assert hurt_among(found) == Part(2, 3)
    assert hurt_among(found, cut_at([50_000, 100_000])) == Part(1.5, 2.5)


def test_causes_are_counted_night_by_night_the_most_frequent_tonight_first() -> None:
    def fell(night: str, fight: int, ability_id: int | None) -> Fell:
        return Fell((night, fight, 11), 1_000, ability_id)

    deaths = [
        fell("a", 1, 7), fell("a", 2, 7), fell("a", 3, 7),
        fell("b", 1, 8), fell("b", 2, 8), fell("b", 3, None), fell("b", 4, 9),
    ]

    # A cause of an earlier night alone comes last, however often it killed then.
    assert causes_of(deaths, ["a", "b"]) == [
        Cause(8, (0, 2)), Cause(9, (0, 1)), Cause(None, (0, 1)), Cause(7, (3, 0)),
    ]


@pytest.mark.parametrize(
    ("states", "left"),
    [
        ([READY, COOLDOWN], Left(ready=("A",), untouched=(), is_known=True)),
        ([UNSEEN, FADED], Left(ready=(), untouched=("A",), is_known=True)),
        ([COOLDOWN, HELD], Left(ready=(), untouched=(), is_known=True)),
        ([FADED, PRESSED], Left(ready=(), untouched=(), is_known=True)),
        # One that is not judged may have been ready.
        ([COOLDOWN, UNJUDGED], Left(ready=(), untouched=(), is_known=False)),
        ([READY, UNJUDGED], Left(ready=("A",), untouched=(), is_known=True)),
        ([], Left(ready=(), untouched=(), is_known=False)),
    ],
)
def test_what_was_left_at_a_death_is_named_by_state(states: list[str], left: Left) -> None:
    names = "AB"[: len(states)]
    tools = [
        tool(name, state, at)
        for at, (name, state) in enumerate(zip(names, states, strict=True))
    ]
    assert left_at(tools, {each.key for each in tools}) == left


def test_a_defensive_never_pressed_at_any_death_is_not_said_to_be_left() -> None:
    tools = [tool("A", UNSEEN, 1), tool("B", READY, 2)]
    assert left_at(tools, {(2, "B")}) == Left(ready=("B",), untouched=(), is_known=True)

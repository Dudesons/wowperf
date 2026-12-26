# ABOUTME: Two nights that play alike and end at different moments: every rate must read the same.
# ABOUTME: One test per kind of figure, since each is told what happened, and when, in its own way.

import pytest

from tests.lab.player_page import (
    BARRIER,
    BEFORE,
    BOSS,
    GARROTE,
    RAWLING,
    TONIGHT,
    cycle,
    facts,
    hit,
    lived,
    measured,
    ours,
    page_of,
    placement,
    press,
    survival,
    touches,
    track,
)
from wowperf.lab.player_measures import Alive, Dealt
from wowperf.lab.player_model import PlayerPage
from wowperf.lab.readings import AmongReading, Reading
from wowperf.lab.survival import Fell

LONG, SHORT = ours(1), ours(1, BEFORE)
NIGHTS = [lived(LONG), lived(SHORT, p1=50_000)]
"""100 s tonight and 50 s the night before."""


def texts(reading: Reading | AmongReading) -> list[str | None]:
    return [mark.text for mark in reading.marks]


def dealing(*hits: Dealt) -> PlayerPage:
    return page_of(facts(NIGHTS, dealt=hits))


def test_the_damage_of_a_phase_reads_the_same_by_target_too() -> None:
    """The same burst on both nights: over its own 50 s the short one would read twice as much."""
    page = dealing(*(
        each for seat in (LONG, SHORT)
        for each in (hit(seat, 9_900_000, at_ms=20_000), hit(seat, 100_000, RAWLING, at_ms=30_000))
    ))

    assert page.damage is not None
    assert texts(page.damage.phases[0].rate) == ["100,0 k", "100,0 k"]
    boss, rest = page.damage.targets[0].rows
    assert (boss.target.game_id, rest.target.game_id) == (BOSS, None)
    assert texts(boss.rate) == ["99,0 k", "99,0 k"]
    assert texts(rest.rate) == ["1,0 k", "1,0 k"]


def test_what_only_the_longer_pull_lived_to_see_is_not_held_against_the_other() -> None:
    page = dealing(
        hit(LONG, 1_000_000), hit(LONG, 3_000_000, at_ms=80_000), hit(SHORT, 1_000_000)
    )

    assert page.damage is not None
    assert texts(page.damage.phases[0].rate) == ["40,0 k", "40,0 k"]


def test_a_night_that_did_half_as_much_reads_half_as_much() -> None:
    page = dealing(hit(LONG, 2_000_000), hit(SHORT, 1_000_000))

    assert page.damage is not None
    assert texts(page.damage.phases[0].rate) == ["10,0 k", "20,0 k"]


def test_a_share_is_left_as_it_is() -> None:
    """Out of the damage done, and not of a time: the longer pull's last hit is all on the add."""
    page = dealing(
        hit(LONG, 100), hit(LONG, 100, RAWLING, at_ms=80_000), hit(SHORT, 100)
    )

    assert page.damage is not None
    shares = {row.target.game_id: texts(row.share) for row in page.damage.targets[0].rows}
    assert shares == {BOSS: ["100,0 %", "50,0 %"], RAWLING: ["0,0 %", "50,0 %"]}


def test_a_spell_a_defensive_and_a_silence_read_the_same() -> None:
    """Both nights open alike, with one gap of 10 s, and only the longer goes on, pressing a
    spell every 2 s: what it does past the other's end is not held against the short one."""
    opening = [
        row for seat in (LONG, SHORT)
        for row in (
            *(press(seat, at_ms, GARROTE) for at_ms in range(0, 40_001, 2_000)
              if not 10_000 < at_ms < 20_000),
            press(seat, 41_000, BARRIER), *(press(seat, at, GARROTE) for at in (42_000, 45_000)),
            press(seat, 48_000, GARROTE), press(seat, 50_000, GARROTE),
        )
    ]
    later = [press(LONG, at_ms, GARROTE) for at_ms in range(52_000, 100_001, 2_000)]
    page = page_of(facts(NIGHTS), cycle(casts=[*opening, *later]))

    assert texts(page.cycle.silent) == ["10,0 %", "10,0 %"]
    [defensive] = page.survival.defensives
    assert texts(defensive.rate) == ["6,0", "6,0"]
    [spell] = page.cycle.spells
    # 17 presses before the barrier, 4 up to 50 s and 25 past it: 46 in 100 s.
    assert texts(spell.rate) == ["27,6", "27,6"]


def test_the_two_halves_of_a_silence_read_the_same() -> None:
    """Both nights run five seconds of the same gap and stand the other five; only the longer
    goes on, casting."""
    casts = [
        press(seat, 1_000 * at, GARROTE) for seat, end in ((LONG, 101), (SHORT, 51))
        for at in range(end) if not 10 < at < 20
    ]
    places = [(5.0 * min(max(at - 9, 0), 5), 0.0) for at in range(101)]
    page = page_of(
        facts(NIGHTS), cycle(casts=casts),
        placed=placement(steps={LONG: track(LONG, places), SHORT: track(SHORT, places[:51])}),
    )

    assert texts(page.placement.running) == ["5,0 %", "5,0 %"]
    assert texts(page.placement.standing) == ["5,0 %", "5,0 %"]


def test_a_pull_lost_before_the_raider_ever_dies_says_little_of_their_deaths() -> None:
    """They die at 80 s of every pull that gets there. Out of the pulls, the night before would
    read as half as deadly."""
    long_before = ours(2, BEFORE)
    nights: list[Alive] = [
        lived(LONG, p1=80_000, reach_ms=100_000), lived(SHORT, p1=50_000),
        lived(long_before, p1=80_000, reach_ms=100_000),
    ]
    page = page_of(
        facts(nights),
        survived=survival(deaths=[Fell(LONG, 80_000, None), Fell(long_before, 80_000, None)]),
    )

    assert texts(page.survival.deaths) == ["100,0", "100,0"]
    # How many deaths, in how many pulls, stays a plain count.
    assert [(night.deaths, night.pulls) for night in page.survival.nights] == [(1, 2), (1, 1)]


def test_hits_taken_read_the_same_in_the_phase_they_come_in() -> None:
    ability = measured()
    page = page_of(
        facts(NIGHTS),
        survived=survival(
            abilities=[ability],
            contacts={
                (ability.phase_id, ability.ability_id): [*touches(LONG, 3), *touches(SHORT, 3)]
            },
        ),
    )

    [row] = page.survival.hits
    assert texts(row.rate) == ["18,0", "18,0"]


@pytest.mark.parametrize("night", [TONIGHT, BEFORE])
def test_the_first_night_at_a_boss_keeps_its_own_figure(night: str) -> None:
    rows = facts([lived(ours(1, night))], dealt=[hit(ours(1, night), 1_000_000)])
    page = page_of(rows._replace(nights=tuple(n for n in rows.nights if n.report_code == night)))

    assert page.damage is not None
    assert texts(page.damage.phases[0].rate) == ["10,0 k"]

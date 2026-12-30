# ABOUTME: Reading a night's peaks from a lab database: hits, auras, presses, deaths and players.
# ABOUTME: Rows are written straight in; other guilds' kills are read, and no one in them named.

from collections.abc import Iterator
from itertools import count
from pathlib import Path
from typing import Any

import pytest

from tests.lab.peak_nights import CLOAK, LISTED, SLOW, WALL
from tests.lab.rows import (
    ENCOUNTER,
    PULL_MS,
    Row,
    ability,
    death,
    fight,
    player,
    put,
    reach,
    reference,
    taken,
    window,
)
from tests.lab.test_night_measures import DAY, reading
from wowperf.domain.season import Defensives
from wowperf.lab.measures import NightMeasures
from wowperf.lab.night_measures import read_night_measures
from wowperf.lab.peak_rows import NightPeaks, read_peaks, with_peaks
from wowperf.lab.peaks import (
    AbilityPeaks,
    AtPeak,
    PeakSide,
    Readiness,
    Toll,
    Took,
    deaths_behind,
)
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

FOLLOWED = "ready.2.900"
PEAK_MS = 130_000
"""When the peaks of these tests open, thirty seconds into Stage Two."""
SEQ = count()

FURY: Row = {"class_name": "Warrior", "spec": "Fury"}


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def pull(con: Connection, code: str, n: int, *names: str, day: int = 1, **changes: Any) -> None:
    """A pull lost at 160 s, in Stage Two since 100 s, with these players from actor 11 on."""
    put(con, "fights", fight(n, report_code=code, report_start_ms=DAY * day, **changes))
    put(con, "pull_reach", reach(n, "lost", 160_000, 2, report_code=code))
    put(
        con, "phase_windows",
        window(n, 0, 1, 0, 100_000, report_code=code),
        window(n, 1, 2, 100_000, 240_000, report_code=code),
    )
    put(con, "players", *(
        player(n, 11 + at, name, report_code=code, **FURY) for at, name in enumerate(names)
    ))


def our_night(con: Connection, code: str = "n1", pulls: int = 3, day: int = 1) -> None:
    """Pulls of two players of ours, with an ability that killed one of them, once."""
    for n in range(1, pulls + 1):
        pull(con, code, n, "Emberkin", "Stonewake", day=day)
    put(con, "abilities", {**ability(900, "Venom Bolt"), "report_code": code})
    dies(con, code, 1, 1, 159_000)


def their_kills(con: Connection, *codes: str) -> None:
    for index, code in enumerate(codes):
        pull(con, code, 1, "Кириллица", "Bríala", side="others", kill=True)
        put(con, "reference_kills", reference(1, report_code=code, guild_id=index + 1))
        put(con, "abilities", {**ability(900, "Venom Bolt"), "report_code": code})


def hit(
    con: Connection, code: str, n: int, *players: int, at_ms: int = PEAK_MS, **changes: Any
) -> None:
    """A hit on each of these players that would take a life whole, and took three tenths."""
    put(con, "damage_taken", *(
        taken(n, next(SEQ), at_ms, target, **{
            "amount": 300, "unmitigated_amount": 1_000, "resource_actor": 2, "hit_points": 600,
            "max_hit_points": 1_000, "report_code": code, **changes,
        })
        for target in players
    ))


def presses(con: Connection, code: str, n: int, who: int, what: int, *at_ms: int) -> None:
    put(con, "casts", *(
        {
            "report_code": code, "fight_id": n, "seq": next(SEQ), "ts": n * PULL_MS + at,
            "event_type": "cast", "source_id": who, "ability_id": what,
        }
        for at in at_ms
    ))


def dies(
    con: Connection, code: str, n: int, order: int, at_ms: int, who: int = 11, **changes: Any
) -> None:
    put(con, "death_kinds", death(n, who, order, at_ms, report_code=code, **changes))


def aura(con: Connection, code: str, aura_id: int, name: str) -> None:
    put(con, "abilities", {**ability(aura_id, name), "report_code": code})


def measured(con: Connection, night: str, *asked: str) -> NightMeasures:
    return read_night_measures(con, night, ENCOUNTER, "Ula'tek", 5, deaths_behind(asked))


def read(
    con: Connection, night: str = "n1", *asked: str, listed: Defensives = LISTED
) -> NightPeaks:
    names = asked or (FOLLOWED,)
    return read_peaks(con, measured(con, night, *names), listed, names)


def only(found: NightPeaks) -> AbilityPeaks:
    [ability] = found.abilities
    return ability


def players(found: AbilityPeaks) -> list[AtPeak]:
    return [each for peak in found.peaks for each in peak.players]


def test_a_night_s_peaks_are_read_on_our_players_up_to_the_loss(con: Connection) -> None:
    our_night(con)
    for n in (1, 2, 3):
        hit(con, "n1", n, 11, 12)
    # A millisecond past the loss, an ability not measured, and an actor that is no player.
    hit(con, "n1", 1, 11, 12, at_ms=160_001)
    hit(con, "n1", 2, 11, 12, at_ms=140_000, ability_id=901)
    hit(con, "n1", 3, 701, 702, at_ms=140_000)

    found = read(con)

    assert [(peak.pull, peak.at_ms, peak.in_phase_ms) for peak in only(found).peaks] == [
        (("n1", n), PEAK_MS, 30_000) for n in (1, 2, 3)
    ]
    assert (only(found).at_ms, only(found).took) == (PEAK_MS, Took(3, 3))
    assert found.players == {11: ("Emberkin", "Hyjal"), 12: ("Stonewake", "Hyjal")}
    assert found.specs == {11: ("Warrior", "Fury"), 12: ("Warrior", "Fury")}


def test_a_player_is_said_as_what_they_played_in_their_last_pull(con: Connection) -> None:
    our_night(con)
    pull(con, "n1", 4)
    put(con, "players", player(4, 11, "Emberkin", report_code="n1", class_name="Warrior",
                               spec="Arms"))
    hit(con, "n1", 1, 11, 12)

    assert read(con).specs[11] == ("Warrior", "Arms")


def test_the_hits_are_read_in_time_order_whatever_order_they_were_written_in(
    con: Connection,
) -> None:
    our_night(con)
    hit(con, "n1", 1, 11, 12, at_ms=PEAK_MS + 2_000)
    hit(con, "n1", 1, 11, 12)

    [peak] = only(read(con)).peaks

    assert peak.at_ms == PEAK_MS


def test_a_hit_at_the_loss_is_read_and_one_that_took_nothing_too(con: Connection) -> None:
    our_night(con)
    hit(con, "n1", 1, 11, at_ms=160_000)
    hit(con, "n1", 1, 12, at_ms=160_000, amount=0, unmitigated_amount=None, resource_actor=None,
        hit_points=None, max_hit_points=None)

    # Two players of two, one of whom was immune: the log says nothing of their life.
    assert [(each.player, each.hurt) for each in players(only(read(con)))] == [
        (11, False), (12, None)
    ]


def test_a_life_is_read_before_the_hit_and_only_where_it_is_the_target_s(
    con: Connection,
) -> None:
    our_night(con)
    # 400 left and 300 taken: seven tenths before it. One less is under.
    hit(con, "n1", 1, 11, hit_points=400)
    hit(con, "n1", 1, 12, hit_points=399)
    hit(con, "n1", 2, 11, hit_points=1)
    # The boss's own life, on a hit that carries it: not the player's, nor what their hit is
    # weighed against, which would leave this blow a light one.
    hit(con, "n1", 2, 12, hit_points=1, max_hit_points=1_000_000, resource_actor=1)

    assert [each.hurt for each in players(only(read(con)))] == [False, True, True, None]


def test_the_shields_share_is_read_from_the_hits(con: Connection) -> None:
    our_night(con)
    hit(con, "n1", 1, 11, 12, amount=300, absorbed=150, overkill=50)

    [peak] = only(read(con)).peaks

    assert (peak.absorbed, peak.size) == (300, 1_000)


def test_an_aura_is_told_by_its_name_whatever_its_id(con: Connection) -> None:
    our_night(con)
    # The button is id 1: the aura it leaves carries another.
    aura(con, "n1", 871_000, WALL.name)
    aura(con, "n1", 77, "Renew")
    hit(con, "n1", 1, 11, buffs="77.871000.")
    hit(con, "n1", 1, 12, buffs="77.8710.")

    assert [each.state for each in players(only(read(con)))] == [
        Readiness.ACTIVE, Readiness.UNKNOWN
    ]


def test_the_presses_are_the_player_s_own_of_that_pull(con: Connection) -> None:
    our_night(con)
    for n in (1, 2):
        hit(con, "n1", n, 11, 12)
    # Pressed at once in pull 1 and back for the blow; not touched in pull 2.
    presses(con, "n1", 1, 11, CLOAK.ability_id, 1_000)
    # The other player pressed theirs in no pull: it is not known to be theirs.
    put(con, "casts", {
        "report_code": "n1", "fight_id": 2, "seq": next(SEQ), "ts": 2 * PULL_MS,
        "event_type": "begincast", "source_id": 12, "ability_id": WALL.ability_id,
    })

    found = only(read(con))

    assert [(each.player, each.state, each.left) for each in players(found)] == [
        (11, Readiness.READY, ((2, "Cloak of Shadows"),)), (12, Readiness.UNKNOWN, ()),
        (11, Readiness.UNTOUCHED, ((2, "Cloak of Shadows"),)), (12, Readiness.UNKNOWN, ()),
    ]


def test_the_peaks_are_read_under_the_length_they_are_handed(con: Connection) -> None:
    """Lay on Hands, 300 s, is first pressed twenty seconds after the blow. Handed the length a
    raid boss gives cooldowns back at, the read holds it ready at the blow; handed none, it is
    not judged, as before."""
    our_night(con)
    for n in (1, 2, 3):
        hit(con, "n1", n, 11, 12)
        presses(con, "n1", n, 11, SLOW.ability_id, PEAK_MS + 20_000)

    def first(found: NightPeaks) -> tuple[Readiness, tuple[tuple[int | None, str], ...]]:
        mine = players(only(found))[0]
        return mine.state, mine.left

    assert first(read_peaks(con, measured(con, "n1", FOLLOWED), LISTED, (FOLLOWED,))) == (
        Readiness.UNKNOWN, ()
    )
    assert first(
        read_peaks(
            con, measured(con, "n1", FOLLOWED), LISTED, (FOLLOWED,), given_back_seconds=300.0
        )
    ) == (Readiness.READY, ((3, "Lay on Hands"),))


def test_a_press_of_the_night_before_makes_no_defensive_theirs_tonight(con: Connection) -> None:
    our_night(con, "n1", day=1)
    our_night(con, "n2", day=2)
    presses(con, "n1", 1, 11, CLOAK.ability_id, 1_000)
    for code in ("n1", "n2"):
        hit(con, code, 1, 11, 12)

    [tonight, _] = players(only(read(con, "n2")))

    assert (tonight.player, tonight.state) == (11, Readiness.UNKNOWN)


def test_a_death_is_found_with_its_rank_and_one_after_the_loss_without(con: Connection) -> None:
    our_night(con)
    hit(con, "n1", 2, 11, 12, at_ms=158_000)
    dies(con, "n1", 2, 1, 158_500)
    dies(con, "n1", 2, 2, 160_900, who=12, before_loss=False)

    assert [(each.died, each.order) for each in players(only(read(con)))] == [
        (True, 1), (True, None)
    ]


def test_a_tank_is_told_by_the_role_the_log_gives(con: Connection) -> None:
    our_night(con)
    pull(con, "n1", 4)
    put(con, "players", player(4, 11, "Emberkin", report_code="n1", role="tank", **FURY))
    put(con, "players", player(4, 12, "Stonewake", report_code="n1", class_name="Warrior",
                               spec=None, role=None))
    hit(con, "n1", 4, 11, 12)

    assert [each.player for each in players(only(read(con)))] == [12]


def test_the_kills_near_us_are_read_and_no_one_in_them_named(con: Connection) -> None:
    our_night(con)
    their_kills(con, "k1", "k2", "k3")
    aura(con, "k1", 871_000, WALL.name)
    for n in (1, 2, 3):
        hit(con, "n1", n, 11, 12)
    hit(con, "k1", 1, 11, 12, buffs="871000.")
    hit(con, "k2", 1, 11, 12)
    # A press of theirs says nothing: a single pull tells no talent from a button left.
    presses(con, "k2", 1, 11, WALL.ability_id, 1_000)

    found = read(con)

    assert (found.kills, only(found).kills_took) == (3, Took(2, 3))
    assert only(found).kills == PeakSide(
        ready=50, hurt=0, shields=0, dead_ready=Toll(0, 2), dead_without=Toll(0, 2)
    )
    assert {name for name, _ in found.players.values()} == {"Emberkin", "Stonewake"}


def test_a_player_of_an_earlier_night_is_not_named(con: Connection) -> None:
    pull(con, "n0", 1, "Emberkin", "Stonewake", "Bríala", day=1)
    our_night(con, "n1", day=2)
    hit(con, "n1", 1, 11, 12)

    assert {name for name, _ in read(con).players.values()} == {"Emberkin", "Stonewake"}


def test_a_night_where_nothing_peaks_has_nothing(con: Connection) -> None:
    our_night(con)
    hit(con, "n1", 1, 11, 12, unmitigated_amount=700)

    found = read(con)

    assert (found.abilities, found.players, found.before) == ((), {}, None)
    # Nor does one where no ability is measured, whose hits are not even asked for.
    assert read(con, "n1", "pull.loss").abilities == ()


def test_the_measure_stands_after_its_ability_s_deaths_over_the_same_nights(
    con: Connection,
) -> None:
    for day, code in enumerate(("n1", "n2"), 1):
        our_night(con, code, day=day)
        aura(con, code, 871_000, WALL.name)
        for n in (1, 2, 3):
            hit(con, code, n, 11, buffs="871000.")
            hit(con, code, n, 12, buffs="871000." if code == "n2" and n < 3 else None)
    their_kills(con, "k1", "k2", "k3")
    for code in ("k1", "k2", "k3"):
        aura(con, code, 871_000, WALL.name)
        hit(con, code, 1, 11, 12, buffs="871000.")
    before = measured(con, "n2", FOLLOWED)

    found_peaks = read(con, "n2")
    measures = with_peaks(before, found_peaks)

    assert found_peaks.before == before.nights[-2]

    keys = [each.key for each in measures.readings]
    assert keys[keys.index("death.2.900") + 1] == FOLLOWED
    assert len(keys) == len(before.readings) + 1
    found = reading(measures, FOLLOWED)
    assert (found.nights, found.kills) == (("50,0 %", "83,3 %"), "100,0 %")
    assert found.verdict is not None


def test_a_night_with_no_peak_keeps_its_measures_as_they_were(con: Connection) -> None:
    our_night(con)
    measures = measured(con, "n1", FOLLOWED)

    assert with_peaks(measures, read(con)) == measures

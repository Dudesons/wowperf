# ABOUTME: Reading a night's contacts from a lab database: which hits, whose, when and where.
# ABOUTME: Rows are written straight in; other guilds' kills are read, and no one in them named.

from collections.abc import Iterator
from itertools import count
from pathlib import Path
from typing import Any

import pytest

from tests.lab.rows import ENCOUNTER, ability, death, fight, player, put, reach, taken, window
from tests.lab.test_night_measures import DAY, their_kills
from wowperf.lab.contact_rows import read_contacts
from wowperf.lab.contacts import (
    AbilityBefore,
    AbilityContacts,
    Before,
    Cell,
    HitPlayer,
    Kind,
    NightContacts,
    Rates,
    Toll,
    TollPair,
)
from wowperf.lab.measures import NightMeasures, Unit, value_text
from wowperf.lab.night_measures import read_night_measures
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

KILL_CODES = ("k1", "k2", "k3")


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def our_pulls(con: Connection, code: str = "n1", count: int = 4, day: int = 1) -> None:
    """A night of pulls lost at 160 s, in Stage Two since 100 s, with two players."""
    for n in range(1, count + 1):
        put(con, "fights", fight(n, report_code=code, report_start_ms=DAY * day))
        put(con, "pull_reach", reach(n, "lost", 160_000, 2, report_code=code))
        put(
            con, "phase_windows",
            window(n, 0, 1, 0, 100_000, report_code=code),
            window(n, 1, 2, 100_000, 240_000, report_code=code),
        )
        put(
            con, "players",
            player(n, 11, "Emberkin", report_code=code),
            player(n, 12, "Stonewake", report_code=code),
        )
    put(con, "abilities", {**ability(900, "Venom Bolt"), "report_code": code})


SEQ = count()


def hits(con: Connection, code: str, n: int, player: int, *at_ms: int, **changes: Any) -> None:
    put(
        con, "damage_taken",
        *(
            taken(n, next(SEQ), at, player, **{"amount": 1_000, "report_code": code, **changes})
            for at in at_ms
        ),
    )


def dies(con: Connection, code: str, n: int, order: int, at_ms: int, player: int = 11) -> None:
    put(con, "death_kinds", death(n, player, order, at_ms, report_code=code))


def measured(con: Connection, night: str, *asked: str) -> NightMeasures:
    return read_night_measures(con, night, ENCOUNTER, "Ula'tek", 5, asked)


def read(con: Connection, night: str, *asked: str) -> NightContacts:
    return read_contacts(con, measured(con, night, *asked))


def only(found: NightContacts) -> AbilityContacts:
    [ability] = found.abilities
    return ability


def test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players(
    con: Connection,
) -> None:
    our_pulls(con, count=1)
    dies(con, "n1", 1, 1, 120_000)
    # In Stage Two and at the loss, then, on the other player, a millisecond after it.
    hits(con, "n1", 1, 11, 120_000, 160_000)
    hits(con, "n1", 1, 12, 160_001)
    # In Stage One, of another ability, and on an actor that is no player of the pull.
    hits(con, "n1", 1, 11, 50_000)
    hits(con, "n1", 1, 11, 130_000, ability_id=901)
    hits(con, "n1", 1, 701, 131_000)

    found = only(read(con, "n1", "death.2.900"))

    # Two contacts and one death in a minute of Stage Two.
    assert found.ours == Rates(contacts=20, deaths=50)
    assert (found.pulls, found.kills) == (1, None)


def test_a_hit_that_took_nothing_is_no_contact(con: Connection) -> None:
    our_pulls(con, count=1)
    dies(con, "n1", 1, 1, 120_000)
    hits(con, "n1", 1, 11, 110_000, amount=0)
    # A shield took the whole of this one, and it is a hit all the same.
    hits(con, "n1", 1, 11, 120_000, amount=0, absorbed=400)

    assert only(read(con, "n1", "death.2.900")).ours == Rates(contacts=10, deaths=100)


def test_a_contact_that_runs_into_the_next_phase_is_counted_once(con: Connection) -> None:
    our_pulls(con, count=1)
    dies(con, "n1", 1, 1, 90_000)
    dies(con, "n1", 1, 2, 120_000, player=12)
    hits(con, "n1", 1, 11, 99_900, 100_200)

    found = read(con, "n1", "death.1.900", "death.2.900").abilities

    assert [(each.ability.phase, each.ours.contacts) for each in found] == [("P1", 6), ("P2", 0)]


def test_a_contact_s_moment_is_its_time_in_the_phase(con: Connection) -> None:
    our_pulls(con, count=3)
    dies(con, "n1", 1, 1, 120_000)
    hits(con, "n1", 1, 11, 115_000)

    bars = only(read(con, "n1", "death.2.900")).bars

    # Fifteen seconds into Stage Two: one contact in the half minute three pulls lived there.
    assert [bar.ours for bar in bars] == [0, 2, 0, 0, 0, 0]


def test_a_hit_at_the_very_instant_a_phase_opens_is_in_that_phase(con: Connection) -> None:
    our_pulls(con, count=3)
    dies(con, "n1", 1, 1, 120_000)
    hits(con, "n1", 1, 11, 100_000)

    assert [bar.ours for bar in only(read(con, "n1", "death.2.900")).bars] == [2, 0, 0, 0, 0, 0]


def test_a_phase_that_comes_back_goes_on_where_it_was_left(con: Connection) -> None:
    """20 s of it, 30 s of another, and a hit 5 s after it came back is 25 s into it."""
    our_pulls(con, count=3)
    con.execute("DELETE FROM phase_windows")
    for n in (1, 2, 3):
        put(
            con, "phase_windows",
            window(n, 0, 1, 0, 20_000, report_code="n1"),
            window(n, 1, 2, 20_000, 50_000, report_code="n1"),
            window(n, 2, 1, 50_000, 240_000, report_code="n1"),
        )
    dies(con, "n1", 1, 1, 60_000)
    hits(con, "n1", 1, 11, 55_000)

    bars = only(read(con, "n1", "death.1.900")).bars

    assert [index for index, bar in enumerate(bars) if bar.ours] == [2]


def test_on_a_boss_that_names_no_phase_the_pull_is_the_phase(con: Connection) -> None:
    our_pulls(con, count=3)
    con.execute("DELETE FROM phase_windows")
    con.execute("UPDATE pull_reach SET phase_id = NULL, phase_name = NULL")
    dies(con, "n1", 1, 1, 120_000)
    hits(con, "n1", 1, 11, 115_000)

    found = only(read(con, "n1", "death.900"))

    assert (found.ability.phase, found.pulls) == (None, 3)
    assert [index for index, bar in enumerate(found.bars) if bar.ours] == [11]


@pytest.fixture
def beside_the_kills(con: Connection) -> Connection:
    """Four pulls of ours beside three kills, in Stage One. The kills' player, whom no page may
    name, is hit at 20 s and on, and dies at 90 s."""
    our_pulls(con)
    their_kills(con)
    con.execute("UPDATE death_kinds SET ts = ts - 110_000 WHERE report_code LIKE 'k%'")
    for n in range(1, 5):
        dies(con, "n1", n, 1, 60_000)
        hits(con, "n1", n, 11, 10_000, 20_000, 30_000, 60_000)
        hits(con, "n1", n, 12, 20_000)
    for code in KILL_CODES:
        hits(con, code, 1, 21, 20_000, 40_000, 90_000)
        # Our pulls had all left Stage One by then.
        hits(con, code, 1, 21, 150_000, 180_000)
    return con


def test_the_contacts_and_their_deaths_multiply_to_the_deaths_the_page_opens_on(
    beside_the_kills: Connection,
) -> None:
    measures = measured(beside_the_kills, "n1", "death.1.900")
    [reading] = [found for found in measures.readings if found.key == "death.1.900"]

    found = only(read_contacts(beside_the_kills, measures))

    # Five contacts to a pull in the 100 s of Stage One, and one death; three to a kill, and one.
    assert found.ours == Rates(contacts=30, deaths=20)
    assert found.kills is not None and found.kills.contacts == 18
    for rates, written in ((found.ours, reading.now), (found.kills, reading.kills)):
        assert rates.contacts is not None and rates.deaths is not None
        for_ten = rates.contacts * rates.deaths / 100
        assert value_text(Unit.PER_TEN_MINUTES, for_ten) == written == "6,0"


def test_a_kill_the_choice_leaves_out_gives_no_contact(beside_the_kills: Connection) -> None:
    """A later kill by the first guild, which the boss page sets aside."""
    con = beside_the_kills
    before = read(con, "n1", "death.1.900")
    their_kills(con, ("k9",))
    con.execute(
        "UPDATE reference_kills SET kill_start_ms = kill_start_ms + 1 WHERE report_code = 'k9'"
    )
    hits(con, "k9", 1, 21, *range(1_000, 90_000, 1_000))

    assert before.kills == 3
    assert read(con, "n1", "death.1.900") == before


def test_a_hit_has_a_place_only_where_its_readings_are_the_player_s(
    beside_the_kills: Connection,
) -> None:
    con = beside_the_kills
    # Ours at 12.5 yards right and 3 yards under the origin, the kills' far from there; one of
    # our hits gives its caster's place, and the others none.
    con.execute(
        "UPDATE damage_taken SET resource_actor = 2, x = 1250, y = -300 "
        "WHERE report_code = 'n1' AND target_id = 11 AND ts % 1000000 = 10000"
    )
    con.execute(
        "UPDATE damage_taken SET resource_actor = 1, x = 9000, y = 9000 "
        "WHERE report_code = 'n1' AND target_id = 12"
    )
    con.execute(
        "UPDATE damage_taken SET resource_actor = 2, x = -5000, y = 5000 "
        "WHERE report_code LIKE 'k%'"
    )

    places = only(read(con, "n1", "death.1.900")).places

    assert places is not None
    assert places.ours == (Cell(column=2, row=-1, share=1),)
    assert places.kills == (Cell(column=-9, row=8, share=1),)
    # Four pulls, four contacts each with no place of the player's.
    assert (places.unplaced, places.kills_unplaced) == (16, 0)


def test_a_hit_takes_health_shield_and_overkill_from_what_the_player_had_before_it(
    con: Connection,
) -> None:
    """The log gives the health a hit left, so what it took is added back. The first hit takes
    650 of a thousand from a player at 690, and the second kills one at 400 with 300 to spare."""
    our_pulls(con, count=1)
    dies(con, "n1", 1, 1, 30_000)
    own = {"resource_actor": 2, "max_hit_points": 1_000}
    hits(con, "n1", 1, 11, 10_000, amount=600, absorbed=50, hit_points=90, **own)
    hits(con, "n1", 1, 11, 30_000, amount=400, overkill=300, hit_points=0, **own)
    hits(con, "n1", 1, 11, 50_000, amount=100, hit_points=600, **own)

    found = only(read(con, "n1", "death.1.900"))

    # Two players of three under 70 %: the third had exactly that.
    [pair] = found.tolls
    assert pair == TollPair(
        kind=Kind.EVERY,
        ours=Toll(share=100, taken=65, hurt=200 / 3, deaths=100 / 3), kills=None,
    )


def test_the_caster_s_health_is_not_the_player_s(con: Connection) -> None:
    our_pulls(con, count=1)
    dies(con, "n1", 1, 1, 30_000)
    hits(
        con, "n1", 1, 11, 10_000, 30_000,
        resource_actor=1, amount=600, hit_points=1, max_hit_points=2_000,
    )

    [pair] = only(read(con, "n1", "death.1.900")).tolls

    assert pair.ours == Toll(share=100, taken=None, hurt=None, deaths=50)


def test_several_hits_at_once_are_read_apart_beside_the_kills(con: Connection) -> None:
    """In each of our four pulls, one player takes five contacts of two hits a fifth of a second
    apart and one of a single hit, and the other eight single ones. The kills take single ones."""
    our_pulls(con)
    their_kills(con)
    dies(con, "n1", 1, 1, 60_000)
    own = {"resource_actor": 2, "max_hit_points": 10_000, "hit_points": 9_000}
    for n in range(1, 5):
        hits(con, "n1", n, 11, *range(10_000, 70_000, 10_000), **own)
        hits(con, "n1", n, 11, *range(10_200, 60_200, 10_000), **own)
        hits(con, "n1", n, 12, *range(10_000, 90_000, 10_000), **own)
    for code in KILL_CODES:
        # The last is what the kills' own deaths follow, once our pulls have all left the phase.
        hits(con, code, 1, 21, *range(1_000, 9_000, 1_000), 195_000, **own)

    found = only(read(con, "n1", "death.1.900"))

    assert found.touches == 4 * (6 + 8)
    single, several = found.tolls
    assert (single.kind, several.kind) == (Kind.ONE, Kind.SEVERAL)
    # Four pulls of eight and one, and of five; one death, at the player's last single hit.
    assert single.ours == Toll(share=900 / 14, taken=10, hurt=0, deaths=100 / 36)
    assert several.ours == Toll(share=500 / 14, taken=20, hurt=0, deaths=0)
    assert single.kills == Toll(share=100, taken=10, hurt=0, deaths=0)
    assert several.kills == Toll(share=0, taken=None, hurt=None, deaths=None)


def test_what_came_before_is_every_hit_on_the_player_whatever_its_ability(
    con: Connection,
) -> None:
    """A contact 5 s into Stage Two, on a player of a thousand health."""
    our_pulls(con, count=2)
    put(con, "abilities", {**ability(901, "Caustic Pool"), "report_code": "n1"})
    dies(con, "n1", 1, 1, 105_000)
    own = {"resource_actor": 2, "hit_points": 400, "max_hit_points": 1_000}
    hits(con, "n1", 1, 11, 105_000, amount=600, **own)
    # In Stage One: a tick, what a shield took whole, and what a dead player could not lose.
    hits(con, "n1", 1, 11, 95_000, ability_id=901, amount=100, tick=True)
    hits(con, "n1", 1, 11, 96_000, ability_id=901, amount=0, absorbed=150)
    hits(con, "n1", 1, 11, 97_000, ability_id=901, amount=50, overkill=700)
    # Of an ability the log does not name; and one hit too early, one that took nothing, one they
    # dealt themselves, one on another player and one in another pull.
    hits(con, "n1", 1, 11, 104_999, ability_id=902, amount=20)
    hits(con, "n1", 1, 11, 94_999, ability_id=901, amount=9_000)
    hits(con, "n1", 1, 11, 100_000, ability_id=901, amount=0)
    hits(con, "n1", 1, 11, 100_000, ability_id=903, amount=9_000, source_id=11)
    hits(con, "n1", 1, 12, 100_000, ability_id=901, amount=9_000)
    hits(con, "n1", 2, 11, 100_000, ability_id=901, amount=9_000)

    assert only(read(con, "n1", "death.2.900")).before == Before(
        ours=32, kills=None,
        abilities=(
            AbilityBefore(ability_id=901, name="Caustic Pool", ours=30, kills=None),
            AbilityBefore(ability_id=902, name=None, ours=2, kills=None),
        ),
    )


def test_what_came_before_stands_beside_the_kills(con: Connection) -> None:
    """Each of our contacts comes a second after a pool that takes a tenth of a life, and each of
    the kills' after one that takes a fifth, and of an ability no report of ours names."""
    our_pulls(con)
    their_kills(con)
    for code in ("n1", *KILL_CODES):
        put(con, "abilities", {**ability(901, "Caustic Pool"), "report_code": code})
        if code != "n1":
            put(con, "abilities", {**ability(902, "Tail Sweep"), "report_code": code})
    dies(con, "n1", 1, 1, 60_000)
    own = {"resource_actor": 2, "hit_points": 400, "max_hit_points": 1_000}
    for n in range(1, 5):
        hits(con, "n1", n, 11, 20_000, 40_000, 60_000, amount=600, **own)
        hits(con, "n1", n, 11, 19_000, 39_000, 59_000, ability_id=901, amount=100)
    for code in KILL_CODES:
        hits(con, code, 1, 21, *range(12_000, 96_000, 12_000), amount=600, **own)
        hits(con, code, 1, 21, *range(11_000, 95_000, 12_000), ability_id=901, amount=200)
        hits(con, code, 1, 21, *range(11_000, 95_000, 12_000), ability_id=902, amount=300)

    found = only(read(con, "n1", "death.1.900"))

    assert found.before == Before(
        ours=10, kills=50,
        abilities=(
            AbilityBefore(ability_id=902, name="Tail Sweep", ours=0, kills=30),
            AbilityBefore(ability_id=901, name="Caustic Pool", ours=10, kills=20),
        ),
    )


def test_the_players_named_are_ours_alone(con: Connection) -> None:
    our_pulls(con, count=8)
    their_kills(con)
    for n in range(1, 9):
        dies(con, "n1", n, 1, 60_000)
        # Seven more players, whom nothing hits.
        put(con, "players", *(player(n, 30 + k, "Bríala", report_code="n1") for k in range(7)))
        hits(con, "n1", n, 11, 10_000, 20_000, 60_000)

    found = read(con, "n1", "death.1.900")

    assert only(found).most_hit[0] == HitPlayer(player=11, contacts=24, pulls=8, deaths=8)
    assert found.players[11] == "Emberkin"
    assert set(found.players.values()) == {"Emberkin", "Stonewake", "Bríala"}
    assert "Кириллица" not in found.model_dump_json()


def test_an_ability_whose_deaths_follow_no_direct_hit_is_read_on_its_ticks(
    con: Connection,
) -> None:
    """Two deaths of three come over 10 s after the last direct hit on that player, or after
    none. What killed after the losses, with its own direct hits, says nothing."""
    our_pulls(con, count=3)
    for n, tick in ((1, False), (2, True), (3, True)):
        dies(con, "n1", n, 1, 60_000)
        hits(con, "n1", n, 11, 50_000, tick=tick)
        hits(con, "n1", n, 11, 58_000, 60_000, tick=True)
        # One too early, one that took nothing, and one after the death, once raised.
        hits(con, "n1", n, 11, 49_999, 61_000)
        hits(con, "n1", n, 11, 59_000, amount=0)
        hits(con, "n1", n, 12, 59_000)
        put(
            con, "death_kinds",
            *(
                death(n, 12, order, 170_000, report_code="n1", before_loss=False)
                for order in (2, 3)
            ),
        )
        hits(con, "n1", n, 12, 169_000)

    assert only(read(con, "n1", "death.1.900")).on_ticks
    # The second's hit becomes a direct one, 10 s before the death: two of three follow one now.
    con.execute("UPDATE damage_taken SET tick = NULL WHERE fight_id = 2 AND ts = 2050000")
    found = only(read(con, "n1", "death.1.900"))
    assert not found.on_ticks


def test_how_an_ability_kills_is_read_on_every_death_beside_the_page(con: Connection) -> None:
    """Tonight's one death follows a direct hit; both of the night before follow none. Read on
    tonight alone, it would be a direct ability."""
    our_pulls(con, "n1", 2, day=1)
    our_pulls(con, "n2", 1, day=2)
    for n in (1, 2):
        dies(con, "n1", n, 1, 60_000)
        hits(con, "n1", n, 11, 59_000, tick=True)
    dies(con, "n2", 1, 1, 60_000)
    hits(con, "n2", 1, 11, 59_000)

    assert only(read(con, "n2", "death.1.900")).on_ticks


def test_how_an_ability_kills_is_read_on_the_kills_deaths_too(con: Connection) -> None:
    """Our one death follows no direct hit, and each of the three kills' does. Read on ours alone,
    it would be read on its ticks."""
    our_pulls(con, count=1)
    their_kills(con)
    dies(con, "n1", 1, 1, 60_000)
    hits(con, "n1", 1, 11, 59_000, tick=True)
    for code in KILL_CODES:
        hits(con, code, 1, 21, 195_000)

    found = only(read(con, "n1", "death.1.900"))

    assert found.kills is not None
    assert not found.on_ticks


def by_role(found: AbilityContacts) -> list[tuple[str | None, float | None, float | None]]:
    """Each role with its contacts for ten minutes of the phase, ours and the kills'."""
    return [
        (each.role, each.ours.contacts, None if each.kills is None else each.kills.contacts)
        for each in found.roles
    ]


def test_a_contact_counts_for_the_role_its_player_has_in_that_pull(
    beside_the_kills: Connection,
) -> None:
    """Our first player tanks, and heals in the fourth pull alone; the kills' player heals."""
    con = beside_the_kills
    con.execute("UPDATE players SET role = 'tank' WHERE report_code = 'n1' AND actor_id = 11")
    con.execute(
        "UPDATE players SET role = 'healer' "
        "WHERE report_code LIKE 'k%' OR (actor_id = 11 AND fight_id = 4)"
    )

    found = only(read(con, "n1", "death.1.900"))

    # Four contacts to a pull on the first player and one on the second, in 100 s of Stage One.
    assert by_role(found) == [("tank", 18, 0), ("healer", 6, 18), ("damage", 6, 0)]
    assert found.ours.contacts == 30


def test_a_player_whose_specialisation_the_lab_does_not_know_has_no_role(
    beside_the_kills: Connection,
) -> None:
    con = beside_the_kills
    con.execute("UPDATE players SET role = NULL WHERE report_code = 'n1' AND actor_id = 12")

    found = only(read(con, "n1", "death.1.900"))

    assert by_role(found) == [("tank", 0, 0), ("healer", 0, 0), ("damage", 24, 18), (None, 6, 0)]


def test_a_night_with_no_measured_ability_has_no_contact(con: Connection) -> None:
    our_pulls(con)
    hits(con, "n1", 1, 11, 10_000)

    assert read(con, "n1") == NightContacts(kills=0, abilities=(), players={})


def test_the_same_night_reads_the_same_twice(beside_the_kills: Connection) -> None:
    first, second = (read(beside_the_kills, "n1", "death.1.900") for _ in range(2))

    assert first == second
    assert first.kills == 3

# ABOUTME: Reading one raider's nights and the players of their spec, from rows written straight in.
# ABOUTME: Who is meant, how long they lived, what they did and what others gave them.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import (
    CODE,
    ability,
    actor,
    buff_band,
    dealt,
    death,
    fight,
    player,
    put,
    reach,
    reference,
    upkeep,
    window,
)
from wowperf.lab.player_measures import Alive, Dealt, Held
from wowperf.lab.player_rows import (
    Enemy,
    OtherSpec,
    PlayerChoice,
    PlayerRows,
    Raider,
    choose_player,
    find_raider,
    read_player,
    shares_name,
)
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

LATER = "def456"
DAY = 86_400_000
INFUSION, LUST, SHOUT = 10060, 2825, 6673


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def emberkin(con: Connection, report_code: str | None = None) -> PlayerChoice:
    return choose_player(con, "Emberkin", None, report_code)


def rows_of(con: Connection) -> PlayerRows:
    return read_player(con, emberkin(con), {LUST})


def one_pull(con: Connection, reach_ms: int = 200_000) -> None:
    """One pull of Emberkin, a Frost Mage, beside Stonewake, a priest."""
    put(con, "fights", fight(1))
    put(con, "pull_reach", reach(1, "lost", reach_ms, 2))
    put(
        con, "players",
        player(1, 11, "Emberkin"),
        player(1, 12, "Stonewake", class_name="Priest", spec="Holy", role="healer"),
    )
    put(
        con, "actors",
        actor(1, 11, "Emberkin", "Player"), actor(1, 12, "Stonewake", "Player"),
        actor(1, 13, "Imp", "Pet", pet_owner=11), actor(1, 14, "Wolf", "Pet", pet_owner=12),
        actor(1, 701, "Blightscale Rawling"), actor(1, 702, "Ula'tek", sub_type="Boss"),
    )


def their_kill(con: Connection, code: str, index: int, **changes: object) -> None:
    """Another guild's kill with one Frost Mage in it, or whoever `changes` says."""
    put(
        con, "fights",
        fight(1, report_code=code, side="others", kill=True, report_start_ms=DAY * index),
    )
    put(con, "reference_kills", reference(1, report_code=code, guild_id=index))
    put(con, "players", player(1, 21, "Кириллица", report_code=code, server="Kirin Tor",
                               **changes))
    put(con, "pull_reach", reach(1, "kill", 240_000, report_code=code))


def test_a_raider_is_found_by_name_whatever_the_capitals_and_by_server(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(
        con, "players",
        player(1, 11, "Emberkin"), player(1, 12, "Bríala", server="Azjol-Nerub"),
    )

    assert find_raider(con, "emberkin") == Raider("Emberkin", "Hyjal")
    assert find_raider(con, "BRÍALA-azjol-nerub") == Raider("Bríala", "Azjol-Nerub")


@pytest.mark.parametrize(
    ("asked", "is_called"),
    [
        ("BRÍALA", True), (" bríala ", True), ("Bríala-AZJOL-nerub", True),
        ("Bríala-Azjol", False), ("Briala", False), ("", False),
    ],
)
def test_a_raider_is_called_by_their_name_alone_or_with_their_server(
    asked: str, is_called: bool
) -> None:
    assert Raider("Bríala", "Azjol-Nerub").is_called(asked) is is_called


def test_a_raider_whose_server_the_log_does_not_give_is_called_by_no_server() -> None:
    assert Raider("Bríala", None).is_called("bríala")
    assert not Raider("Bríala", None).is_called("Bríala-Hyjal")


def test_a_name_two_servers_share_is_refused_with_the_choices(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(
        con, "players",
        player(1, 11, "Emberkin"), player(1, 12, "Emberkin", server="Archimonde"),
        player(1, 13, "Stonewake"),
    )

    with pytest.raises(ValueError, match="Emberkin-Archimonde, Emberkin-Hyjal"):
        find_raider(con, "Emberkin")
    found = find_raider(con, "Emberkin-Hyjal")
    assert found == Raider("Emberkin", "Hyjal")
    assert shares_name(con, found)
    assert not shares_name(con, Raider("Stonewake", "Hyjal"))


def test_an_unknown_name_is_refused_with_our_raiders_and_no_one_else_s(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(con, "players", player(1, 11, "Emberkin"))
    their_kill(con, "refA", 1)

    with pytest.raises(ValueError, match="Emberkin-Hyjal") as refused:
        find_raider(con, "Кириллица")
    assert "Kirin Tor" not in str(refused.value)


def test_the_page_is_that_of_the_latest_pull_unless_a_boss_or_a_night_is_named(
    con: Connection,
) -> None:
    put(
        con, "fights",
        fight(1), fight(2, encounter_id=3429, boss_name="The Coiled Altar"),
        fight(1, report_code=LATER, report_start_ms=DAY, difficulty=4),
        fight(2, report_code=LATER, report_start_ms=DAY),
    )
    put(
        con, "players",
        player(1, 11, "Emberkin"), player(2, 11, "Emberkin"),
        player(1, 31, "Emberkin", report_code=LATER), player(2, 31, "Emberkin", report_code=LATER),
    )
    who = Raider("Emberkin", "Hyjal")

    # The difficulty is that of the night's first pull at the boss, and the rest are told.
    assert choose_player(con, "Emberkin", None, None) == PlayerChoice(
        who, LATER, 3492, "Ula'tek", 4, left_out=(2,)
    )
    assert choose_player(con, "Emberkin", 3429, None) == PlayerChoice(
        who, CODE, 3429, "The Coiled Altar", 5
    )
    assert choose_player(con, "Emberkin", 3492, CODE) == PlayerChoice(
        who, CODE, 3492, "Ula'tek", 5
    )
    with pytest.raises(ValueError, match=r"abc123, 3429 The Coiled Altar \(1 pull\)"):
        choose_player(con, "Emberkin", 3429, LATER)


@pytest.mark.parametrize(
    ("deaths", "alive_ms"),
    [((), 200_000), ((210_000,), 200_000), ((150_000,), 150_000), ((60_000, 90_000), 60_000)],
)
def test_a_player_is_read_up_to_their_first_death_or_the_loss(
    con: Connection, deaths: tuple[int, ...], alive_ms: int
) -> None:
    one_pull(con)
    put(
        con, "death_kinds",
        *(death(1, 11, order, at) for order, at in enumerate(deaths, start=1)),
        death(1, 12, 9, 5_000),
    )
    put(con, "phase_windows", window(1, 0, 1, 0, 100_000), window(1, 1, 2, 100_000, 240_000))

    phases: dict[int | None, int] = {1: min(alive_ms, 100_000)}
    if alive_ms > 100_000:
        phases[2] = alive_ms - 100_000
    assert rows_of(con).ours == (Alive((CODE, 1, 11), 200_000, alive_ms, phases),)


def test_time_no_phase_covers_is_kept_apart_as_a_whole_pull_is_on_a_boss_that_names_none(
    con: Connection,
) -> None:
    one_pull(con)
    assert rows_of(con).ours[0].phases == {None: 200_000}

    put(con, "phase_windows", window(1, 0, 1, 20_000, 240_000))
    assert rows_of(con).ours[0].phases == {1: 180_000, None: 20_000}


def test_a_player_s_damage_is_theirs_and_their_pets_while_alive_on_enemies_alone(
    con: Connection,
) -> None:
    one_pull(con)
    put(con, "death_kinds", death(1, 11, 1, 150_000))
    # Stage One is come back to: a hit there is as far into it as was lived before.
    put(
        con, "phase_windows",
        window(1, 0, 1, 0, 50_000), window(1, 1, 2, 50_000, 100_000),
        window(1, 2, 1, 100_000, 240_000),
    )
    put(
        con, "damage_done",
        dealt(1, 0, 10_000, 11, 701, 1_000, absorbed=50),
        dealt(1, 1, 10_000, 13, 701, 400),
        dealt(1, 2, 120_000, 11, 702, 300),
        dealt(1, 3, 120_000, 12, 702, 9),
        dealt(1, 4, 30_000, 11, 12, 70),
        dealt(1, 5, 150_001, 11, 702, 5_000),
    )

    rows = rows_of(con)

    seat = (CODE, 1, 11)
    assert rows.dealt == [
        Dealt(seat, 1, 10_000, 900_701, 1_450), Dealt(seat, 1, 70_000, 900_702, 300),
    ]
    assert rows.enemies == {
        900_701: Enemy("Blightscale Rawling", False), 900_702: Enemy("Ula'tek", True),
    }


def test_a_buff_is_received_from_another_player_or_their_pet_within_the_time_alive(
    con: Connection,
) -> None:
    one_pull(con)
    put(con, "death_kinds", death(1, 11, 1, 100_000))
    put(con, "upkeep_pulls", upkeep(1))
    put(con, "abilities", ability(INFUSION, "Power Infusion"), ability(SHOUT, "Battle Shout"))
    put(
        con, "buff_bands",
        buff_band(1, 12, 11, INFUSION, 10_000, 25_000),
        buff_band(1, 14, 11, SHOUT, 90_000, 130_000),
        # Their own, their own pet's, and a monster's: none of them a gift.
        buff_band(1, 11, 11, SHOUT, 0, 50_000),
        buff_band(1, 13, 11, SHOUT, 0, 50_000),
        buff_band(1, 701, 11, 77, 0, 50_000),
        # The haste of the whole raid counts whoever gave it.
        buff_band(1, 11, 11, LUST, 60_000, 100_000),
        # Given once they were dead, and given to someone else.
        buff_band(1, 12, 11, INFUSION, 120_000, 135_000),
        buff_band(1, 11, 12, INFUSION, 10_000, 25_000),
    )

    rows = rows_of(con)

    seat, priest = (CODE, 1, 11), ("Priest", "Holy")
    assert rows.held == [
        Held(seat, LUST, None, 60_000, 100_000),
        Held(seat, SHOUT, priest, 90_000, 100_000),
        Held(seat, INFUSION, priest, 10_000, 25_000),
    ]
    assert rows.read == {seat}
    assert rows.abilities == {INFUSION: "Power Infusion", SHOUT: "Battle Shout"}


def test_a_pull_whose_buffs_were_not_read_is_not_among_those_read(con: Connection) -> None:
    one_pull(con)

    assert rows_of(con).read == frozenset()


def test_the_page_reads_the_specialisation_most_played_that_night_and_says_the_rest(
    con: Connection,
) -> None:
    put(
        con, "fights",
        *(fight(n) for n in (1, 2)),
        *(fight(n, report_code=LATER, report_start_ms=DAY) for n in (1, 2, 3)),
    )
    put(
        con, "players",
        player(1, 11, "Emberkin", spec="Fire"), player(2, 11, "Emberkin"),
        player(1, 31, "Emberkin", report_code=LATER, item_level=710),
        player(2, 31, "Emberkin", report_code=LATER, spec=None, role=None),
        player(3, 31, "Emberkin", report_code=LATER, item_level=None),
    )
    for code, pulls in ((CODE, (1, 2)), (LATER, (1, 2, 3))):
        put(con, "pull_reach", *(reach(n, "lost", 200_000, report_code=code) for n in pulls))

    rows = rows_of(con)

    assert (rows.class_name, rows.spec, rows.role) == ("Mage", "Frost", "damage")
    assert [each.seat for each in rows.ours] == [
        (CODE, 2, 11), (LATER, 1, 31), (LATER, 3, 31)
    ]
    assert rows.other_specs == (OtherSpec(CODE, "Fire", 1), OtherSpec(LATER, None, 1))
    assert rows.item_levels == {(CODE, 2, 11): 700, (LATER, 1, 31): 710}
    assert rows.absent == ()


def test_a_night_wholly_on_another_specialisation_is_no_absence(con: Connection) -> None:
    put(con, "fights", fight(1), fight(1, report_code=LATER, report_start_ms=DAY))
    put(
        con, "players",
        player(1, 11, "Emberkin", spec="Fire"), player(1, 31, "Emberkin", report_code=LATER),
    )
    put(
        con, "pull_reach",
        reach(1, "lost", 200_000), reach(1, "lost", 200_000, report_code=LATER),
    )

    rows = rows_of(con)

    assert [each.seat for each in rows.ours] == [(LATER, 1, 31)]
    assert (rows.absent, rows.other_specs) == ((), (OtherSpec(CODE, "Fire", 1),))


def test_of_two_specialisations_played_as_much_the_page_reads_the_later(con: Connection) -> None:
    put(con, "fights", fight(1), fight(2))
    put(con, "players", player(1, 11, "Emberkin", spec="Fire"), player(2, 11, "Emberkin"))
    put(con, "pull_reach", reach(1, "lost", 200_000), reach(2, "lost", 200_000))

    assert rows_of(con).spec == "Frost"


def test_a_raider_the_log_gives_no_specialisation_is_refused(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(con, "players", player(1, 11, "Emberkin", spec=None))

    with pytest.raises(ValueError, match="no specialisation on report abc123"):
        rows_of(con)


def test_the_page_reads_two_nights_before_its_own_and_none_after(con: Connection) -> None:
    codes = ("n1", "n2", "n3", "n4", "n5")
    for index, code in enumerate(codes):
        put(con, "fights", fight(1, report_code=code, report_start_ms=DAY * index))
        put(con, "pull_reach", reach(1, "lost", 200_000, report_code=code))
        name = "Stonewake" if code == "n3" else "Emberkin"
        put(con, "players", player(1, 11, name, report_code=code))

    rows = read_player(con, emberkin(con, "n4"), {LUST})

    assert [night.report_code for night in rows.nights] == ["n2", "n3", "n4"]
    assert rows.absent == ("n3",)
    assert [each.seat[0] for each in rows.ours] == ["n2", "n4"]


def test_the_peers_are_the_players_of_the_specialisation_in_the_kills_near_the_night(
    con: Connection,
) -> None:
    one_pull(con)
    their_kill(con, "refA", 1)
    their_kill(con, "refB", 2, spec="Fire")
    # Another class has a specialisation of the same name.
    their_kill(con, "refC", 3, class_name="DeathKnight")
    their_kill(con, "refD", 4, item_level=705)
    put(con, "death_kinds", death(1, 21, 1, 80_000, report_code="refD"))
    put(con, "upkeep_pulls", upkeep(1, report_code="refA"))

    rows = rows_of(con)

    assert rows.kills == 4
    assert [(each.seat, each.reach_ms, each.alive_ms) for each in rows.peers] == [
        (("refA", 1, 21), 240_000, 240_000), (("refD", 1, 21), 240_000, 80_000)
    ]
    assert rows.item_levels[("refD", 1, 21)] == 705
    assert rows.read == {("refA", 1, 21)}


def test_with_fewer_than_three_kills_near_nobody_is_read_beside_the_raider(
    con: Connection,
) -> None:
    one_pull(con)
    their_kill(con, "refA", 1)
    their_kill(con, "refB", 2)

    rows = rows_of(con)

    assert (rows.kills, rows.peers) == (0, ())
    assert len(rows.ours) == 1


def test_each_pull_is_read_with_its_own_rows_and_no_one_else_s(con: Connection) -> None:
    """The log gives a player one actor id for the whole report: what happened in one pull must
    not reach another. Beside them, everything that is not this raider's page: a pull at another
    difficulty, one at another boss, and their namesake of another server."""
    put(
        con, "fights",
        fight(1), fight(2), fight(3, difficulty=4),
        fight(4, encounter_id=3429, boss_name="The Coiled Altar"),
    )
    put(con, "pull_reach", *(reach(n, "lost", 200_000) for n in (1, 2, 3, 4)))
    put(
        con, "players", *(player(n, 11, "Emberkin") for n in (1, 2, 3, 4)),
        *(player(n, 15, "Emberkin", server="Archimonde") for n in (1, 2)),
        *(player(n, 12, "Stonewake", class_name="Priest", spec="Holy") for n in (1, 2)),
    )
    put(
        con, "actors",
        *(actor(n, seat, "Emberkin", "Player") for n in (1, 2, 3, 4) for seat in (11, 15)),
        *(actor(n, 12, "Stonewake", "Player") for n in (1, 2)),
        *(actor(n, 702, "Ula'tek", sub_type="Boss") for n in (1, 2, 3, 4)),
    )
    put(con, "death_kinds", death(1, 11, 1, 50_000))
    put(con, "upkeep_pulls", upkeep(2))
    put(con, "buff_bands", buff_band(2, 12, 11, INFUSION, 10_000, 25_000))
    put(
        con, "damage_done",
        dealt(1, 0, 10_000, 11, 702, 100), dealt(2, 1, 20_000, 11, 702, 200),
        dealt(2, 2, 20_000, 15, 702, 9), dealt(3, 3, 20_000, 11, 702, 9),
        dealt(4, 4, 20_000, 11, 702, 9),
    )

    rows = read_player(con, choose_player(con, "Emberkin-Hyjal", 3492, None), {LUST})

    first, second = (CODE, 1, 11), (CODE, 2, 11)
    assert [(each.seat, each.alive_ms) for each in rows.ours] == [
        (first, 50_000), (second, 200_000)
    ]
    # On a boss that names no phase, a moment is told from the pull's start.
    assert rows.dealt == [
        Dealt(first, None, 10_000, 900_702, 100), Dealt(second, None, 20_000, 900_702, 200),
    ]
    assert rows.held == [Held(second, INFUSION, ("Priest", "Holy"), 10_000, 25_000)]
    assert rows.read == {second}
    assert rows.choice.left_out == (3,)


def test_the_latest_night_is_that_of_the_raider_named_and_not_of_their_namesake(
    con: Connection,
) -> None:
    put(con, "fights", fight(1), fight(1, report_code=LATER, report_start_ms=DAY))
    put(
        con, "players",
        player(1, 11, "Emberkin"),
        player(1, 11, "Emberkin", report_code=LATER, server="Archimonde"),
    )

    assert choose_player(con, "Emberkin-Hyjal", None, None).report_code == CODE


def test_what_an_evoker_added_to_a_hit_is_not_the_raider_s(con: Connection) -> None:
    one_pull(con)
    put(con, "actors", actor(1, 16, "Bríala", "Player"))
    put(
        con, "damage_done",
        dealt(1, 0, 10_000, 11, 702, 1_000),
        dealt(1, 1, 10_000, 11, 702, -300, support_id=16, subtracts=True),
    )

    [mine] = rows_of(con).dealt
    assert (mine.seat, mine.damage) == ((CODE, 1, 11), 700)


def test_only_the_enemies_that_were_hit_are_listed(con: Connection) -> None:
    """A second actor of the boss's name that nobody hits would have the page tell them apart."""
    one_pull(con)
    put(con, "actors", actor(1, 703, "Ula'tek"))
    put(con, "damage_done", dealt(1, 0, 10_000, 11, 702, 1_000))

    assert rows_of(con).enemies == {900_702: Enemy("Ula'tek", True)}


def test_the_enemies_that_were_hit_come_by_their_id(con: Connection) -> None:
    """The page writes their tooltips in this order: it is the same file whichever base is read.
    Ids far apart, as the game's are: DuckDB groups those that are close in order by itself."""
    one_pull(con)
    adds = range(730, 710, -1)
    put(con, "actors", *(
        actor(1, each, f"Add {each}", game_id=each * 10_007) for each in adds
    ))
    put(con, "damage_done", *(
        dealt(1, seq, 10_000, 11, each, 1_000) for seq, each in enumerate(adds)
    ))

    assert list(rows_of(con).enemies) == [each * 10_007 for each in sorted(adds)]

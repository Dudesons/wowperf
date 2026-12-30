# ABOUTME: Reading how a raider survives, from rows written straight in the database.
# ABOUTME: The raid's others and the kills' players of their role, the deaths, and the hits.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import (
    ability,
    death,
    fight,
    player,
    put,
    reach,
    reference,
    state,
    taken,
    window,
)
from wowperf.lab.death_tools import Tool
from wowperf.lab.falls import LabKind
from wowperf.lab.player_rows import PlayerRows, choose_player, read_player
from wowperf.lab.store import connect
from wowperf.lab.survival import Fell
from wowperf.lab.survival_rows import OwnDeath, SurvivalRows, read_survival
from wowperf.storage.database import Connection

DAY = 86_400_000
VENOM, OTHER = 900, 901
EARLIER, TONIGHT, KILL = "n1", "n2", "k1"
MINE = (TONIGHT, 1, 11)


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def night(con: Connection, code: str, day: int, pulls: int = 2) -> None:
    """Pulls lost at 160 s, in Stage Two since 100 s: Emberkin, two others who deal damage and
    one who heals."""
    put(con, "abilities", {**ability(VENOM, "Venom Bolt"), "report_code": code})
    for n in range(1, pulls + 1):
        put(con, "fights", fight(n, report_code=code, report_start_ms=DAY * day))
        put(con, "pull_reach", reach(n, "lost", 160_000, 2, report_code=code))
        put(
            con, "phase_windows", window(n, 0, 1, 0, 100_000, report_code=code),
            window(n, 1, 2, 100_000, 240_000, report_code=code),
        )
        put(
            con, "players", player(n, 11, "Emberkin", report_code=code),
            player(n, 12, "Stonewake", report_code=code, class_name="Rogue", spec="Outlaw"),
            player(n, 13, "Bríala", report_code=code, class_name="Warrior", spec="Arms"),
            player(n, 14, "Кириллица", report_code=code, class_name="Priest", spec="Holy",
                   role="healer"),
        )


def kills(con: Connection, count: int = 3) -> None:
    """Kills near our level, each with one who deals damage, of another spec, and one tank."""
    for index in range(1, count + 1):
        code = f"k{index}"
        put(con, "fights", fight(1, report_code=code, side="others", kill=True))
        put(con, "reference_kills", reference(1, report_code=code, guild_id=index))
        put(con, "pull_reach", reach(1, "kill", 240_000, 1, report_code=code))
        put(con, "phase_windows", window(1, 0, 1, 0, 240_000, report_code=code))
        put(
            con, "players",
            player(1, 21, "Кириллица", report_code=code, class_name="Rogue", spec="Outlaw"),
            player(1, 22, "Stonewake", report_code=code, class_name="Monk", spec="Brewmaster",
                   role="tank"),
        )


def deadly(con: Connection, code: str = TONIGHT, first: int = 1) -> None:
    """Enough deaths to the ability in Stage One for it to be measured, on the healer."""
    put(con, "death_kinds", *(
        death(1, 14, order, 20_000 + order, report_code=code)
        for order in range(first, first + 5)
    ))


def rows_of(con: Connection) -> tuple[PlayerRows, SurvivalRows]:
    rows = read_player(con, choose_player(con, "Emberkin", None, None), set())
    return rows, read_survival(con, rows)


def test_the_raid_s_others_are_of_the_raider_s_role_in_the_raider_s_own_pulls(
    con: Connection,
) -> None:
    night(con, EARLIER, 1)
    night(con, TONIGHT, 2)
    # A pull the raider sat out.
    put(con, "fights", fight(3, report_code=TONIGHT, report_start_ms=2 * DAY))
    put(con, "pull_reach", reach(3, "lost", 160_000, 2, report_code=TONIGHT))
    put(con, "players", player(3, 12, "Stonewake", report_code=TONIGHT))

    _, found = rows_of(con)

    assert {each.seat for each in found.mates} == {
        (TONIGHT, n, actor) for n in (1, 2) for actor in (12, 13)
    }
    assert found.role_peers == ()


def test_the_kills_players_are_of_the_role_whatever_their_specialisation(
    con: Connection,
) -> None:
    night(con, TONIGHT, 1)
    kills(con)

    rows, found = rows_of(con)

    assert rows.peers == ()
    assert [each.seat for each in found.role_peers] == [("k1", 1, 21), ("k2", 1, 21), ("k3", 1, 21)]


def test_a_raider_of_no_known_role_is_read_beside_nobody(con: Connection) -> None:
    night(con, TONIGHT, 1)
    kills(con)
    con.execute("UPDATE players SET role = NULL WHERE actor_id IN (11, 12, 21)")

    _, found = rows_of(con)

    assert (found.mates, found.role_peers) == ((), ())


def test_every_death_before_a_loss_is_read_a_second_one_included(con: Connection) -> None:
    night(con, EARLIER, 1, pulls=1)
    night(con, TONIGHT, 2)
    kills(con)
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000, report_code=TONIGHT),
        death(1, 11, 2, 90_000, report_code=TONIGHT, killing_ability_id=None),
        death(1, 12, 3, 91_000, report_code=TONIGHT),
        # Of a healer, and past the loss.
        death(1, 14, 4, 92_000, report_code=TONIGHT),
        death(2, 11, 5, 170_000, report_code=TONIGHT, before_loss=False),
        death(1, 11, 1, 40_000, report_code=EARLIER),
        death(1, 12, 2, 41_000, report_code=EARLIER),
        death(1, 21, 1, 50_000, report_code=KILL),
    )

    _, found = rows_of(con)

    assert set(found.deaths) == {
        Fell(MINE, 30_000, VENOM), Fell(MINE, 90_000, None), Fell((TONIGHT, 1, 12), 91_000, VENOM),
        Fell((EARLIER, 1, 11), 40_000, VENOM), Fell((KILL, 1, 21), 50_000, VENOM),
    }
    assert len(found.deaths) == 5
    assert found.names[VENOM] == "Venom Bolt"


def test_a_death_of_the_night_carries_its_place_and_what_was_left(con: Connection) -> None:
    night(con, EARLIER, 1)
    night(con, TONIGHT, 2)
    # The raid's first pull of the night, and one at another difficulty, which the night's page
    # does not number.
    put(con, "fights", fight(0, report_code=TONIGHT, report_start_ms=2 * DAY, difficulty=4))
    put(
        con, "death_kinds",
        death(2, 11, 1, 130_000, report_code=TONIGHT, took_ms=700, hits=3),
        death(1, 11, 1, 130_000, report_code=EARLIER),
    )
    put(
        con, "damage_taken",
        *(
            taken(2, seq, at_ms, 11, 300_000, report_code=TONIGHT, resource_actor=2,
                  hit_points=0, max_hit_points=1_000_000)
            for seq, at_ms in enumerate((129_300, 129_900, 130_000))
        ),
    )
    put(
        con, "death_defensives",
        state(2, 11, 130_000, "Barkskin", "ready", report_code=TONIGHT, ability_id=22812),
        state(2, 11, 130_000, "healthstone", "ready", report_code=TONIGHT, grp="consumable"),
        # Another's to give.
        state(2, 11, 130_000, "Ironbark", "ready", report_code=TONIGHT, grp="external",
              owner_id=14),
    )

    _, found = rows_of(con)

    assert found.own == [
        OwnDeath(
            fight_id=2, attempt=2, at_ms=130_000, phase_id=2, ability_id=VENOM,
            kind=LabKind.BURST, took_ms=700, hits=3,
            defensives=(Tool(ability_id=22812, ability="Barkskin", state="ready"),),
            consumables=(Tool(ability_id=None, ability="healthstone", state="ready"),),
        )
    ]


def test_the_hits_of_the_abilities_the_night_page_measures_are_read(con: Connection) -> None:
    night(con, EARLIER, 1)
    night(con, TONIGHT, 2)
    kills(con)
    deadly(con)

    def hit(seq: int, code: str, target: int, at_ms: int, ability_id: int = VENOM) -> None:
        put(con, "damage_taken", taken(1, seq, at_ms, target, 100, report_code=code,
                                       ability_id=ability_id))

    hit(0, TONIGHT, 11, 10_000)
    hit(1, TONIGHT, 12, 11_000)
    hit(2, EARLIER, 11, 12_000)
    hit(3, KILL, 21, 13_000)
    # In a phase it kills nobody in, and of an ability that kills nobody.
    hit(4, TONIGHT, 11, 120_000)
    hit(5, TONIGHT, 11, 14_000, OTHER)

    _, found = rows_of(con)

    [measured] = found.abilities
    assert (measured.ability_id, measured.phase_id) == (VENOM, 1)
    assert {(*each.pull, each.player, each.at_ms) for each in found.contacts[1, VENOM]} == {
        (TONIGHT, 1, 11, 10_000), (TONIGHT, 1, 12, 11_000), (EARLIER, 1, 11, 12_000),
        (KILL, 1, 21, 13_000),
    }


def test_the_abilities_and_how_they_are_read_are_told_over_every_night(con: Connection) -> None:
    """The fifth death comes the night before, and most of the five follow no direct hit: the
    ability kills by its ticks, though tonight's death alone says it does not."""
    night(con, EARLIER, 1)
    night(con, TONIGHT, 2)
    put(con, "death_kinds", death(1, 14, 1, 20_000, report_code=TONIGHT), *(
        death(1, 14, order, 20_000 + order, report_code=EARLIER) for order in range(1, 5)
    ))
    put(
        con, "damage_taken", taken(1, 0, 19_999, 14, 100, report_code=TONIGHT),
        taken(1, 1, 30_000, 11, 100, report_code=TONIGHT, tick=True),
        taken(1, 2, 30_000, 11, 100, report_code=EARLIER, ability_id=OTHER),
    )

    _, found = rows_of(con)

    assert [each.ability_id for each in found.abilities] == [VENOM]
    assert (TONIGHT, 11, 30_000) in {
        (each.pull[0], each.player, each.at_ms) for each in found.contacts[1, VENOM]
    }
    # A tooltip speaks of the page's own night: what met nobody then has no facts to give.
    assert {each.ability_id for each in found.spells} == {VENOM}


def test_the_hits_a_note_follows_are_read_however_few_they_kill(con: Connection) -> None:
    night(con, EARLIER, 1)
    night(con, TONIGHT, 2)
    put(con, "death_kinds", death(1, 14, 1, 20_000, report_code=TONIGHT))
    rows, unasked = rows_of(con)

    asked = [
        read_survival(con, rows, [key]).abilities
        for key in (f"player.hits.1.{VENOM}", f"player.hurt.1.{VENOM}", f"player.casts.{VENOM}")
    ]

    assert unasked.abilities == ()
    assert [[each.key for each in found] for found in asked] == [
        [f"death.1.{VENOM}"], [f"death.1.{VENOM}"], []
    ]


def test_a_night_that_measures_no_ability_has_no_hit(con: Connection) -> None:
    night(con, TONIGHT, 1)

    _, found = rows_of(con)

    assert (found.abilities, found.contacts) == ((), {})

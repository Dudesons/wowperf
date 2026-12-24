# ABOUTME: What a death card reads from the database: the hits and healing of the last seconds,
# ABOUTME: and what the other players could give, told apart from what a dead one could not.

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.lab.rows import (
    CODE,
    ENCOUNTER,
    PULL_MS,
    Row,
    ability,
    death,
    fight,
    player,
    put,
    state,
    taken,
)
from wowperf.lab.card_rows import (
    RUN_UP_MS,
    CardRows,
    ExternalFacts,
    HealedFacts,
    HitFacts,
    read_card_rows,
)
from wowperf.lab.database import Connection
from wowperf.lab.store import connect

DIES = 60_000
OURS = "report_code = ? AND side = 'ours'"


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        put(con, "fights", fight(1))
        put(
            con, "players",
            player(1, 11, "Emberkin"), player(1, 12, "Stonewake"), player(1, 13, "Bríala"),
        )
        put(con, "abilities", ability(900, "Venom Bolt"), ability(33206, "Pain Suppression"))
        put(con, "death_kinds", death(1, 11, 1, DIES))
        yield con
    finally:
        con.close()


def read(con: Connection) -> CardRows:
    return read_card_rows(con, OURS, [CODE])


def stated(seq: int, at_ms: int, amount: int, life: int, **changes: Any) -> Row:
    """A hit on Emberkin that states their own life after it."""
    return taken(
        1, seq, at_ms, 11, amount, resource_actor=2, hit_points=life, max_hit_points=1_000,
        **changes,
    )


def healing(seq: int, at_ms: int, amount: int, event_type: str = "heal", target: int = 11) -> Row:
    return {
        "report_code": CODE, "fight_id": 1, "seq": seq, "ts": PULL_MS + at_ms,
        "event_type": event_type, "source_id": 12, "target_id": target, "ability_id": 139,
        "amount": amount, "soaked_ability_id": None, "attacker_id": None,
    }


def cast(seq: int, at_ms: int, source: int, event_type: str = "cast") -> Row:
    return {
        "report_code": CODE, "fight_id": 1, "seq": seq, "ts": PULL_MS + at_ms,
        "event_type": event_type, "source_id": source, "target_id": 11, "ability_id": 139,
    }


def died(seq: int, at_ms: int, target: int) -> Row:
    return {
        "report_code": CODE, "fight_id": 1, "seq": seq, "ts": PULL_MS + at_ms,
        "target_id": target,
    }


def external(value: str, owner: int = 12, **changes: Any) -> Row:
    return state(
        1, 11, DIES, "Pain Suppression", value, grp="external", owner_id=owner,
        ability_id=33206, **changes,
    )


def test_a_hit_is_read_with_what_it_took_and_the_life_it_left(con: Connection) -> None:
    put(con, "damage_taken", stated(1, DIES - 500, 300, 200, absorbed=50))

    assert read(con).hits == (
        HitFacts(
            fight_id=1, order=1, ago_ms=500, ability_id=900, ability="Venom Bolt", took=350,
            lost=300, life=200, max_life=1_000,
        ),
    )


@pytest.mark.parametrize("step", [1, -1])
def test_the_hits_are_those_of_the_last_ten_seconds_the_death_included(
    con: Connection, step: int
) -> None:
    """In the order of the log, two at the same instant too, whatever order they are stored in."""
    put(con, "damage_taken", *[
        stated(1, DIES - RUN_UP_MS - 1, 10, 900), stated(2, DIES - RUN_UP_MS, 10, 890),
        stated(3, DIES, 10, 10), stated(4, DIES, 10, 0), stated(5, DIES + 1, 10, 0),
    ][::step])

    assert RUN_UP_MS == 10_000
    assert [(hit.ago_ms, hit.life) for hit in read(con).hits] == [(10_000, 890), (0, 10), (0, 0)]


def test_a_hit_that_took_nothing_and_a_hit_on_another_player_are_not_read(
    con: Connection,
) -> None:
    put(
        con, "damage_taken",
        taken(1, 1, DIES - 900, 11, 0), taken(1, 2, DIES - 800, 12, 400),
        taken(1, 3, DIES - 700, 11, 0, absorbed=70),
    )

    assert [(hit.took, hit.lost) for hit in read(con).hits] == [(70, 0)]


@pytest.mark.parametrize(
    "changes",
    [{"resource_actor": 1}, {"resource_actor": None}, {"max_hit_points": 0},
     {"hit_points": None}],
)
def test_a_life_that_is_not_the_player_s_own_is_not_read(
    con: Connection, changes: dict[str, Any]
) -> None:
    put(con, "damage_taken", {**stated(1, DIES - 500, 300, 200), **changes})
    [hit] = read(con).hits

    assert (hit.took, hit.life, hit.max_life) == (300, None, None)


def test_a_player_brought_back_is_read_over_their_last_life_alone(con: Connection) -> None:
    """The first death at 55 s takes its own hits and its own healing, even at its own instant."""
    put(con, "death_kinds", death(1, 12, 2, DIES + 1_000), death(1, 11, 3, DIES + 5_000))
    put(
        con, "damage_taken",
        stated(1, DIES, 100, 0), stated(2, DIES + 1, 40, 960), stated(3, DIES + 5_000, 960, 0),
    )
    put(con, "healing", healing(1, DIES, 70), healing(2, DIES + 2_000, 30))
    rows = read(con)

    assert [(hit.order, hit.took) for hit in rows.hits] == [(1, 100), (3, 40), (3, 960)]
    assert [(each.order, each.healed) for each in rows.healed] == [(1, 70), (3, 30)]


def test_a_death_after_the_loss_and_another_guild_s_have_no_card(con: Connection) -> None:
    put(con, "fights", fight(2, side="others"))
    put(con, "players", player(2, 11, "Кириллица"))
    put(con, "death_kinds", death(1, 12, 2, DIES, before_loss=False), death(2, 11, 1, DIES))
    put(con, "damage_taken", taken(1, 1, DIES, 12, 400), taken(2, 2, DIES, 11, 400))
    put(con, "healing", healing(1, DIES, 70, target=12))
    put(
        con, "death_defensives",
        state(1, 12, DIES, "Pain Suppression", "ready", grp="external", owner_id=13),
        state(2, 11, DIES, "Pain Suppression", "ready", grp="external", owner_id=11),
    )

    assert read(con) == CardRows()


def test_healing_is_parted_between_what_was_given_back_and_what_a_shield_took(
    con: Connection,
) -> None:
    put(
        con, "healing",
        healing(1, DIES - RUN_UP_MS - 1, 999), healing(2, DIES - 9_000, 40),
        healing(3, DIES - 100, 20), healing(4, DIES - 100, 5, "absorbed"),
        healing(5, DIES - 100, 888, target=12),
    )

    assert read(con).healed == (HealedFacts(fight_id=1, order=1, healed=60, shielded=5),)


def test_an_external_is_read_with_who_could_give_it(con: Connection) -> None:
    put(con, "death_defensives", external("cooldown", seconds=12.5), external("ready", 13))
    put(
        con, "death_defensives",
        state(1, 11, DIES, "Ice Block", "ready", owner_id=11, ability_id=45438),
    )

    assert read(con).externals == (
        ExternalFacts(
            fight_id=1, order=1, ability_id=33206, ability="Pain Suppression", state="ready",
            seconds=None, owner="Bríala", owner_server="Hyjal", owner_dead=False,
        ),
        ExternalFacts(
            fight_id=1, order=1, ability_id=33206, ability="Pain Suppression",
            state="cooldown", seconds=12.5, owner="Stonewake", owner_server="Hyjal",
            owner_dead=False,
        ),
    )


@pytest.mark.parametrize(
    ("deaths", "casts", "is_dead"),
    [
        ([died(1, DIES - 5_000, 12)], [], True),
        # Cast before they fell, begun but not cast since, or cast by another: still dead.
        ([died(1, DIES - 5_000, 12)], [cast(1, DIES - 5_000, 12)], True),
        ([died(1, DIES - 5_000, 12)], [cast(1, DIES - 1_000, 12, "begincast")], True),
        ([died(1, DIES - 5_000, 12)], [cast(1, DIES - 1_000, 13)], True),
        ([died(1, DIES - 5_000, 12)], [cast(1, DIES + 1, 12)], True),
        # Back up, then dead again.
        ([died(1, DIES - 9_000, 12), died(2, DIES - 2_000, 12)], [cast(1, DIES - 5_000, 12)], True),
        ([died(1, DIES - 5_000, 12)], [cast(1, DIES, 12)], False),
        # Falling at the same instant, or later, they could still have pressed it.
        ([died(1, DIES, 12)], [], False),
        ([died(1, DIES + 1, 12)], [], False),
        ([died(1, DIES - 5_000, 13)], [], False),
    ],
)
def test_an_owner_is_dead_who_fell_earlier_and_has_cast_nothing_since(
    con: Connection, deaths: list[Row], casts: list[Row], is_dead: bool
) -> None:
    put(con, "death_defensives", external("ready"))
    put(con, "deaths", *deaths)
    put(con, "casts", *casts)

    assert [each.owner_dead for each in read(con).externals] == [is_dead]


def test_an_owner_who_died_in_the_pull_before_is_not_dead_in_this_one(con: Connection) -> None:
    """They have cast nothing since that death, this pull's start included."""
    put(con, "fights", fight(2))
    put(con, "players", player(2, 11, "Emberkin"), player(2, 12, "Stonewake"))
    put(con, "death_kinds", death(2, 11, 1, DIES))
    put(
        con, "death_defensives",
        state(2, 11, DIES, "Pain Suppression", "ready", grp="external", owner_id=12),
    )
    put(con, "deaths", died(1, DIES, 12))

    assert [(each.fight_id, each.owner_dead) for each in read(con).externals] == [(2, False)]


def test_the_defensives_the_deaths_name_come_with_their_art(con: Connection) -> None:
    put(con, "abilities", {**ability(45438, "Ice Block"), "icon": None})
    put(
        con, "death_defensives",
        external("ready"), state(1, 11, DIES, "Ice Block", "ready", ability_id=45438),
        state(1, 11, DIES, "healthstone", "ready", grp="consumable"),
    )

    assert read(con).icons == {33206: "spell_x.jpg"}


def test_the_rows_name_the_encounter_s_pulls_alone(con: Connection) -> None:
    put(con, "damage_taken", stated(1, DIES, 300, 0))

    assert len(read_card_rows(con, "encounter_id = ?", [ENCOUNTER]).hits) == 1
    assert read_card_rows(con, "encounter_id = ?", [ENCOUNTER + 1]) == CardRows()

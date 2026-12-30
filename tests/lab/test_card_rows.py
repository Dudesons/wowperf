# ABOUTME: What a death card reads from the database: the hits, heals and presses of the last
# ABOUTME: seconds, what the others could give, a dead one told apart, and the other healers.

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
from wowperf.domain.season import ExternalAbility
from wowperf.lab.card_rows import (
    RUN_UP_MS,
    CardRows,
    CheatFacts,
    ExternalFacts,
    HealerCooldownFacts,
    HealerFacts,
    HealFacts,
    HitFacts,
    PressFacts,
    read_card_rows,
)
from wowperf.lab.cheat_deaths import load_cheat_deaths
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

DIES = 60_000
BARRIER = 11426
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


def healing(
    seq: int, at_ms: int, amount: int, event_type: str = "heal", target: int = 11, **changes: Any
) -> Row:
    return {
        "report_code": CODE, "fight_id": 1, "seq": seq, "ts": PULL_MS + at_ms,
        "event_type": event_type, "source_id": 12, "target_id": target, "ability_id": 139,
        "amount": amount, "soaked_ability_id": None, "attacker_id": None, **changes,
    }


def cast(
    seq: int, at_ms: int, source: int, event_type: str = "cast", ability_id: int = 139
) -> Row:
    return {
        "report_code": CODE, "fight_id": 1, "seq": seq, "ts": PULL_MS + at_ms,
        "event_type": event_type, "source_id": source, "target_id": 11, "ability_id": ability_id,
    }


def barrier(at_ms: int = DIES, **changes: Any) -> Row:
    """Emberkin's own Ice Barrier, judged at the death of `at_ms`."""
    return state(1, 11, at_ms, "Ice Barrier", "held", owner_id=11, ability_id=BARRIER, **changes)


def aura(ability_id: int, name: str, start_ms: int, end_ms: int, actor_id: int = 11) -> Row:
    """A stretch a buff was up, its times given from the pull's start."""
    return {
        "report_code": CODE, "fight_id": 1, "actor_id": actor_id, "ability_id": ability_id,
        "name": name, "start_ms": PULL_MS + start_ms, "end_ms": PULL_MS + end_ms,
    }


def other_healer(healer_id: int, at_ms: int = DIES, **changes: Any) -> Row:
    """Another healer at Emberkin's death of `at_ms`, alive and casting nothing."""
    return {
        "report_code": CODE, "fight_id": 1, "actor_id": 11, "ts": PULL_MS + at_ms,
        "healer_id": healer_id, "died_ts": None, "at_player": 0, "at_self": 0,
        "at_other_players": 0, "at_non_players": 0, "untargeted": 0, "last_at_player_ts": None,
        "listed": 0, **changes,
    }


def healer_cooldown(healer_id: int, at_ms: int = DIES, **changes: Any) -> Row:
    return {
        "report_code": CODE, "fight_id": 1, "actor_id": 11, "ts": PULL_MS + at_ms,
        "healer_id": healer_id, "ability_id": 64843, "name": "Divine Hymn",
        "cooldown_seconds": 180.0, "state": "ready", "press_ts": PULL_MS + 1_000, **changes,
    }


def died(seq: int, at_ms: int, target: int) -> Row:
    return {
        "report_code": CODE, "fight_id": 1, "seq": seq, "ts": PULL_MS + at_ms,
        "target_id": target,
    }


def brought_back(at_ms: int, target: int) -> Row:
    """Emberkin casts a resurrection on a player."""
    return {
        "report_code": CODE, "fight_id": 1, "seq": 1, "ts": PULL_MS + at_ms, "source_id": 11,
        "target_id": target, "ability_id": 20484,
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
            lost=300, life=200, max_life=1_000, struck=300, mitigated=0, absorbed=50, overkill=0,
            is_area=False, is_tick=False,
        ),
    )


def test_a_hit_carries_its_own_figures_and_its_two_flags(con: Connection) -> None:
    put(
        con, "damage_taken",
        stated(1, DIES - 500, 300, 0, unmitigated_amount=900, mitigated=400, absorbed=50,
               overkill=150, is_aoe=True),
        stated(2, DIES - 400, 300, 0, tick=True, is_aoe=None),
    )

    assert [
        (hit.struck, hit.mitigated, hit.absorbed, hit.overkill, hit.is_area, hit.is_tick)
        for hit in read(con).hits
    ] == [(900, 400, 50, 150, True, False), (300, 0, 0, 0, False, True)]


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
    assert [(each.order, each.amount) for each in rows.heals] == [(1, 70), (3, 30)]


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
        state(1, 12, DIES, "Ice Barrier", "held", ability_id=BARRIER),
    )
    put(con, "casts", cast(1, DIES - 500, 12, ability_id=BARRIER))
    put(con, "death_healers", other_healer(13, actor_id=12))
    put(con, "death_healer_cooldowns", healer_cooldown(13, actor_id=12))

    assert read(con) == CardRows()


def test_a_heal_and_a_soak_are_read_with_their_spell_and_who_cast_it(con: Connection) -> None:
    put(con, "abilities", ability(139, "Renew"), ability(17, "Power Word: Shield"))
    put(
        con, "healing",
        healing(1, DIES - 900, 40),
        healing(2, DIES - 100, 5, "absorbed", ability_id=17, source_id=13, soaked_ability_id=900),
    )

    assert read(con).heals == (
        HealFacts(fight_id=1, order=1, ago_ms=900, is_soak=False, ability_id=139, ability="Renew",
                  amount=40, caster_id=12, caster="Stonewake"),
        HealFacts(fight_id=1, order=1, ago_ms=100, is_soak=True, ability_id=17,
                  ability="Power Word: Shield", amount=5, caster_id=13, caster="Bríala"),
    )


def test_a_heal_is_read_once_though_its_caster_is_on_the_roster_of_two_pulls(
    con: Connection,
) -> None:
    put(con, "fights", fight(2))
    put(con, "players", player(2, 12, "Stonewake"))
    put(con, "healing", healing(1, DIES - 900, 40))

    assert [(heal.amount, heal.caster) for heal in read(con).heals] == [(40, "Stonewake")]


def test_two_casters_of_one_name_are_told_apart_by_their_id(con: Connection) -> None:
    put(con, "players", player(1, 14, "Stonewake", server="Dalaran"))
    put(con, "healing", healing(1, DIES - 900, 40), healing(2, DIES - 100, 5, source_id=14))

    assert [(heal.caster_id, heal.caster) for heal in read(con).heals] == [
        (12, "Stonewake"), (14, "Stonewake")
    ]


@pytest.mark.parametrize("step", [1, -1])
def test_the_heals_are_those_of_the_last_ten_seconds_on_the_dying_player(
    con: Connection, step: int
) -> None:
    """In the order of the log, two at the same instant too, whatever order they are stored in."""
    put(con, "healing", *[
        healing(1, DIES - RUN_UP_MS - 1, 999), healing(2, DIES - RUN_UP_MS, 40),
        healing(3, DIES, 20), healing(4, DIES, 5, "absorbed"), healing(5, DIES + 1, 999),
        healing(6, DIES - 100, 888, target=12),
    ][::step])

    assert [(heal.ago_ms, heal.amount) for heal in read(con).heals] == [
        (10_000, 40), (0, 20), (0, 5)
    ]


def test_a_row_that_only_says_a_buff_ended_is_no_heal(con: Connection) -> None:
    put(con, "healing", healing(1, DIES - 100, 0, "removebuff"), healing(2, DIES - 100, 0))

    assert [(heal.is_soak, heal.amount) for heal in read(con).heals] == [(False, 0)]


def test_a_heal_of_a_caster_who_is_no_player_names_no_one(con: Connection) -> None:
    put(
        con, "healing",
        healing(1, DIES - 100, 7, source_id=55), healing(2, DIES, 8, source_id=None),
    )

    assert [(heal.amount, heal.caster_id, heal.caster) for heal in read(con).heals] == [
        (7, None, None), (8, None, None)
    ]


def test_a_press_of_an_own_defensive_is_read_with_the_window_its_buff_covered(
    con: Connection,
) -> None:
    put(con, "abilities", ability(BARRIER, "Ice Barrier"))
    put(con, "death_defensives", barrier())
    put(con, "casts", cast(1, DIES - 4_000, 11, ability_id=BARRIER))
    put(con, "auras", aura(BARRIER, "Ice Barrier", DIES - 4_000, DIES - 1_500))

    assert read(con).presses == (
        PressFacts(fight_id=1, order=1, ago_ms=4_000, ability_id=BARRIER, ability="Ice Barrier",
                   covered_ago_ms=(4_000, 1_500)),
    )


def test_two_defensives_pressed_at_one_instant_are_two_presses(con: Connection) -> None:
    put(
        con, "death_defensives",
        barrier(), state(1, 11, DIES, "Ice Block", "held", owner_id=11, ability_id=45438),
    )
    put(
        con, "casts",
        cast(1, DIES - 4_000, 11, ability_id=BARRIER), cast(2, DIES - 4_000, 11, ability_id=45438),
    )

    assert [(press.ago_ms, press.ability) for press in read(con).presses] == [
        (4_000, "Ice Barrier"), (4_000, "Ice Block")
    ]


def test_only_a_cast_of_the_player_s_own_listed_defensive_is_a_press(con: Connection) -> None:
    """Not one begun, nor another spell, nor another player's, nor an external's id."""
    put(con, "death_defensives", barrier(), external("ready"))
    put(
        con, "casts",
        cast(1, DIES - 900, 11, "begincast", BARRIER), cast(2, DIES - 800, 11),
        cast(3, DIES - 700, 12, ability_id=BARRIER), cast(4, DIES - 600, 11, ability_id=33206),
        cast(5, DIES - 500, 11, ability_id=BARRIER),
    )

    assert [press.ago_ms for press in read(con).presses] == [500]


HANDS = ExternalAbility(
    ability_id=633, name="Lay on Hands", cooldown_seconds=600.0, also_cast_as=(471195,),
    on_self=True,
)


def test_a_player_s_own_external_is_a_press_under_any_of_its_ids_and_on_themself_alone(
    con: Connection,
) -> None:
    """The third press saves the second player: it is no press of the one who dies."""
    put(con, "abilities", ability(633, "Lay on Hands"), ability(471195, "Lay on Hands"))
    put(
        con, "death_defensives",
        state(1, 11, DIES, "Lay on Hands", "pressed", ability_id=633), barrier(),
    )
    put(
        con, "casts",
        cast(1, DIES - 5_000, 11, ability_id=471195),
        {**cast(2, DIES - 4_000, 11, ability_id=633), "target_id": None},
        {**cast(3, DIES - 3_000, 11, ability_id=471195), "target_id": 12},
        # A defensive is the player's own wherever the log says it was aimed.
        {**cast(4, DIES - 2_000, 11, ability_id=BARRIER), "target_id": 12},
    )

    found = read_card_rows(con, OURS, [CODE], own_externals=(HANDS,)).presses

    assert [(press.ago_ms, press.ability_id) for press in found] == [
        (5_000, 633), (4_000, 633), (2_000, BARRIER),
    ]


def test_a_press_is_read_over_the_card_s_seconds_alone(con: Connection) -> None:
    put(con, "death_defensives", barrier())
    put(con, "casts", *[
        cast(seq, at_ms, 11, ability_id=BARRIER)
        for seq, at_ms in enumerate((DIES - RUN_UP_MS - 1, DIES - RUN_UP_MS, DIES, DIES + 1))
    ])

    assert [press.ago_ms for press in read(con).presses] == [10_000, 0]


def test_a_press_with_no_band_is_still_a_press_and_has_no_window(con: Connection) -> None:
    """The aura is known, but its one band is another press's; so is another player's."""
    put(con, "death_defensives", barrier())
    put(con, "casts", cast(1, DIES - 4_000, 11, ability_id=BARRIER))
    put(
        con, "auras",
        aura(BARRIER, "Ice Barrier", DIES - 9_000, DIES - 6_000),
        aura(BARRIER, "Ice Barrier", DIES - 5_000, DIES, actor_id=12),
    )

    [press] = read(con).presses
    assert (press.ability, press.covered_ago_ms) == ("Ice Barrier", None)


def test_a_buff_whose_id_is_not_its_cast_s_is_found_by_the_log_s_name(con: Connection) -> None:
    put(con, "abilities", ability(BARRIER, "Alter Time"))
    put(con, "death_defensives", barrier())
    put(con, "casts", cast(1, DIES - 4_000, 11, ability_id=BARRIER))
    put(con, "auras", aura(BARRIER + 1, "Alter Time", DIES - 4_000, DIES - 100))

    assert [press.covered_ago_ms for press in read(con).presses] == [(4_000, 100)]


def test_a_buff_found_by_its_id_is_never_looked_for_by_its_name(con: Connection) -> None:
    """The core's order: the id's own aura answers, even with no band at the press."""
    put(con, "abilities", ability(BARRIER, "Ice Barrier"))
    put(con, "death_defensives", barrier())
    put(con, "casts", cast(1, DIES - 4_000, 11, ability_id=BARRIER))
    put(
        con, "auras",
        aura(BARRIER, "Ice Barrier", DIES - 50_000, DIES - 45_000),
        aura(BARRIER - 1, "Ice Barrier", DIES - 4_000, DIES - 100),
    )

    assert [press.covered_ago_ms for press in read(con).presses] == [None]


def test_a_window_is_clipped_to_the_card_s_seconds(con: Connection) -> None:
    """At the first second of the card, at the death, and, for a player brought back, at their
    previous death."""
    again = DIES + 5_000
    put(con, "death_kinds", death(1, 11, 2, again))
    put(con, "death_defensives", barrier(), barrier(again))
    put(
        con, "casts",
        cast(1, DIES - RUN_UP_MS, 11, ability_id=BARRIER),
        cast(2, DIES + 1_000, 11, ability_id=BARRIER),
    )
    put(
        con, "auras",
        aura(BARRIER, "Ice Barrier", DIES - 12_000, DIES - 8_000),
        aura(BARRIER, "Ice Barrier", DIES - 1_000, again + 3_000),
    )

    assert [(press.order, press.ago_ms, press.covered_ago_ms) for press in read(con).presses] == [
        (1, 10_000, (10_000, 8_000)), (2, 4_000, (4_999, 0))
    ]


def test_another_healer_is_read_with_where_their_casts_went(con: Connection) -> None:
    put(con, "players", player(1, 14, "Кириллица", class_name="Priest", spec="Holy"))
    put(
        con, "death_healers",
        other_healer(14, at_player=2, at_self=1, at_other_players=4, at_non_players=3,
                     untargeted=5, last_at_player_ts=PULL_MS + DIES - 1_200, listed=2),
    )

    assert read(con).healers == (
        HealerFacts(
            fight_id=1, order=1, healer_id=14, healer="Кириллица", class_name="Priest",
            spec="Holy", died_ago_ms=None, at_player=2, at_self=1, at_other_players=4,
            at_non_players=3, untargeted=5, last_at_player_ago_ms=1_200, listed=2,
        ),
    )


def test_another_healer_is_read_once_though_on_the_roster_of_two_pulls(con: Connection) -> None:
    put(con, "fights", fight(2))
    put(con, "players", player(2, 12, "Stonewake"))
    put(con, "death_healers", other_healer(12))

    assert [(each.order, each.healer) for each in read(con).healers] == [(1, "Stonewake")]


def test_a_healer_dead_at_the_death_says_since_when(con: Connection) -> None:
    put(con, "death_healers", other_healer(12, died_ts=PULL_MS + DIES - 8_000), other_healer(13))

    assert [
        (each.healer, each.died_ago_ms, each.last_at_player_ago_ms) for each in read(con).healers
    ] == [("Bríala", None, None), ("Stonewake", 8_000, None)]


def test_a_healer_s_cooldown_is_read_with_its_state_and_its_press(con: Connection) -> None:
    put(con, "death_healers", other_healer(12), other_healer(13))
    put(
        con, "death_healer_cooldowns",
        healer_cooldown(12, state="unjudged", press_ts=None),
        healer_cooldown(13, state="pressed", press_ts=PULL_MS + DIES - 3_000),
        healer_cooldown(13, ability_id=47788, name="Apotheosis", state="within"),
    )

    cooldowns = read(con).healer_cooldowns
    assert cooldowns[1] == HealerCooldownFacts(
        fight_id=1, order=1, healer_id=13, ability_id=64843, ability="Divine Hymn",
        state="pressed", press_ago_ms=3_000, cooldown_seconds=180.0,
    )
    assert [(each.healer_id, each.ability, each.press_ago_ms) for each in cooldowns] == [
        (13, "Apotheosis", 59_000), (13, "Divine Hymn", 3_000), (12, "Divine Hymn", None)
    ]


def test_a_healer_s_cooldown_is_read_once_though_they_are_on_the_roster_of_two_pulls(
    con: Connection,
) -> None:
    put(con, "fights", fight(2))
    put(con, "players", player(2, 12, "Stonewake"))
    put(con, "death_healer_cooldowns", healer_cooldown(12))

    assert [(each.order, each.ability) for each in read(con).healer_cooldowns] == [
        (1, "Divine Hymn")
    ]


def test_each_death_has_its_own_healers_and_may_have_none(con: Connection) -> None:
    again = DIES + 5_000
    put(con, "death_kinds", death(1, 11, 2, again))
    put(con, "death_healers", other_healer(12, again))
    put(con, "death_healer_cooldowns", healer_cooldown(12, again))
    rows = read(con)

    assert [each.order for each in rows.healers] == [2]
    assert [each.order for each in rows.healer_cooldowns] == [2]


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


@pytest.mark.parametrize(
    ("casts", "is_dead"),
    [
        ([], True),
        # Cast before they fell, begun but not cast since, cast by another, or too late.
        ([cast(1, DIES - 5_000, 12)], True),
        ([cast(1, DIES - 500, 12, "begincast")], True),
        ([cast(1, DIES - 500, 13)], True),
        ([cast(1, DIES + 1, 12)], True),
        ([cast(1, DIES - 500, 12)], False),
        ([cast(1, DIES, 12)], False),
    ],
)
@pytest.mark.parametrize("at_ms", [DIES - 4_000, DIES - 1_000, DIES])
def test_an_owner_brought_back_is_dead_until_their_first_cast(
    con: Connection, at_ms: int, casts: list[Row], is_dead: bool
) -> None:
    """A resurrection row dates the spell, not the return: on our nights, most of the time it would
    have called an owner alive here, they showed no sign of life again. The core's `dead_at`, which
    the other healers' rows read, holds the same rule (`test_dead_rule.py`)."""
    put(con, "death_defensives", external("ready"))
    put(con, "deaths", died(1, DIES - 5_000, 12))
    put(con, "resurrections", brought_back(at_ms, 12))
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


def test_the_healers_cooldowns_come_with_their_art_too(con: Connection) -> None:
    put(con, "abilities", ability(64843, "Divine Hymn"))
    put(con, "death_healers", other_healer(13))
    put(con, "death_healer_cooldowns", healer_cooldown(13))

    assert read(con).icons == {64843: "spell_x.jpg"}


def test_the_rows_name_the_encounter_s_pulls_alone(con: Connection) -> None:
    put(con, "damage_taken", stated(1, DIES, 300, 0))

    assert len(read_card_rows(con, "encounter_id = ?", [ENCOUNTER]).hits) == 1
    assert read_card_rows(con, "encounter_id = ?", [ENCOUNTER + 1]) == CardRows()


PURGATORY, BLOOD_DRAW = 114556, 374598
BLOOD = {"class_name": "DeathKnight", "spec": "Blood"}


@pytest.fixture
def knight(tmp_path: Path) -> Iterator[Connection]:
    """A Blood Death Knight dead once in each of two pulls, the first alone read for the cheat
    deaths, with Purgatory taken and Blood Draw not."""
    con = connect(tmp_path / "knight.duckdb")
    taken_talent = next(
        each.talent_id for each in load_cheat_deaths() if each.spell_id == PURGATORY
    )
    try:
        put(con, "fights", fight(1), fight(2))
        put(con, "players", player(1, 11, "Emberkin", **BLOOD), player(2, 11, "Emberkin", **BLOOD))
        put(con, "death_kinds", death(1, 11, 1, DIES), death(2, 11, 1, DIES))
        put(con, "cheat_death_pulls", {"report_code": CODE, "fight_id": 1})
        put(con, "player_talents", {
            "report_code": CODE, "fight_id": 1, "actor_id": 11, "entry_id": taken_talent,
            "node_id": 1, "rank": 1,
        })
        yield con
    finally:
        con.close()


def triggered(at_ms: int, spell_id: int = PURGATORY, actor: int = 11) -> Row:
    return {
        "report_code": CODE, "fight_id": 1, "actor_id": actor, "spell_id": spell_id,
        "at_ms": PULL_MS + at_ms, "effect_end_ms": None,
    }


def cheats(con: Connection) -> dict[int, tuple[str, int | None]]:
    """The state of each cheat death at the first death of pull 1, and how long before it."""
    found = read_card_rows(con, OURS, [CODE], load_cheat_deaths()).cheats
    assert {(each.fight_id, each.order) for each in found} <= {(1, 1)}
    return {each.spell_id: (each.state, each.ago_ms) for each in found}


def test_a_cheat_death_is_read_as_triggered_quiet_or_not_taken(knight: Connection) -> None:
    before = cheats(knight)
    put(
        knight, "cheat_deaths",
        triggered(10_000), triggered(DIES - 2_900), triggered(DIES + 1),
        triggered(DIES - 100, actor=12),
    )

    assert before == {PURGATORY: ("quiet", None), BLOOD_DRAW: ("untaken", None)}
    # The last one before the death, and none after it nor of another player.
    assert cheats(knight) == {PURGATORY: ("triggered", 2_900), BLOOD_DRAW: ("untaken", None)}


def test_a_cheat_death_has_its_name_and_its_recharge(knight: Connection) -> None:
    [found] = [
        each for each in read_card_rows(knight, OURS, [CODE], load_cheat_deaths()).cheats
        if each.spell_id == PURGATORY
    ]

    assert found == CheatFacts(
        fight_id=1, order=1, spell_id=PURGATORY, ability="Purgatory", state="quiet", ago_ms=None,
        recharge_ms=240_000,
    )


def test_a_death_of_a_pull_never_read_says_nothing_and_the_pull_is_counted(
    knight: Connection,
) -> None:
    assert read_card_rows(knight, OURS, [CODE], load_cheat_deaths()).unread == 1


def test_a_player_the_log_gives_no_talent_of_has_what_triggered_alone(
    knight: Connection,
) -> None:
    knight.execute("DELETE FROM player_talents")
    unknown = cheats(knight)
    put(knight, "cheat_deaths", triggered(DIES - 1_000, BLOOD_DRAW))

    assert unknown == {}
    assert cheats(knight) == {BLOOD_DRAW: ("triggered", 1_000)}


def test_a_class_without_a_cheat_death_has_none_and_another_spec_only_its_own(
    knight: Connection,
) -> None:
    knight.execute("UPDATE players SET spec = 'Frost'")
    frost = cheats(knight)
    knight.execute("UPDATE players SET class_name = 'Hunter', spec = 'Survival'")

    assert set(frost) == {BLOOD_DRAW}
    assert cheats(knight) == {}


def test_the_art_of_a_cheat_death_nobody_casts_is_that_of_what_it_puts_on_the_player(
    knight: Connection,
) -> None:
    [purgatory] = [each for each in load_cheat_deaths() if each.spell_id == PURGATORY]
    # A log names what somebody in it had, so the art can come from another report's.
    put(knight, "abilities", {
        **ability(purgatory.trigger_id, "Perdition"), "report_code": "another",
    })

    assert read_card_rows(knight, OURS, [CODE], load_cheat_deaths()).icons == {
        PURGATORY: "spell_x.jpg",
    }

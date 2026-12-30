# ABOUTME: Reading the damage timeline from a lab database: hits, presses, effects, enemy casts.
# ABOUTME: Rows are written straight in; other guilds' kills are read, and no one in them named.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import (
    PULL_MS,
    ability,
    actor,
    buff_band,
    enemy_cast,
    put,
    taken,
    window,
)
from tests.lab.test_cooldown_rows import (
    DOME,
    HYMN,
    MAGE,
    PRIEST,
    ROGUE,
    casts,
    measured,
    our_night,
    pull,
    read,
    their_kills,
)
from wowperf.domain.season import DefensiveAbility, Defensives
from wowperf.lab.cheat_deaths import load_cheat_deaths
from wowperf.lab.cooldown_moments import Stage
from wowperf.lab.cooldown_rows import read_cooldowns
from wowperf.lab.raid_cooldowns import RaidCooldowns
from wowperf.lab.store import connect
from wowperf.lab.timeline import Shown, Struck
from wowperf.lab.timeline_rows import UNNAMED, Button, Member, TimelineRows, read_timeline
from wowperf.storage.database import Connection

VEIL = DefensiveAbility(ability_id=5, name="Pale Veil", cooldown_seconds=60)
GUARD = DefensiveAbility(ability_id=6, name="Iron Guard", cooldown_seconds=90)
OWN = Defensives(entries=(("Rogue/Outlaw", (VEIL, GUARD)),))
BOTH = RaidCooldowns(entries=(("Mage/Frost", (DOME, HYMN)),), reduces=frozenset({2}))
BOLT, OTHER_BOLT, POOL = 900, 901, 902
ZONE = 801


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def timeline(con: Connection, night: str = "n1") -> TimelineRows | None:
    return read_timeline(con, measured(con, night), read(con, night), OWN)


def drawn(con: Connection, night: str = "n1") -> TimelineRows:
    found = timeline(con, night)
    assert found is not None
    return found


def drawn_with(con: Connection, listed: RaidCooldowns, night: str = "n1") -> TimelineRows:
    """The timeline of a night whose raid cooldowns are `listed` instead of the shared list."""
    measures = measured(con, night)
    cooldowns = read_cooldowns(con, measures, listed, {1: "P1", 2: "P2"})
    found = read_timeline(con, measures, cooldowns, OWN)
    assert found is not None
    return found


def named(con: Connection, *names: tuple[int, str], code: str = "n1") -> None:
    put(con, "abilities", *({**ability(each, name), "report_code": code} for each, name in names))


def worn(con: Connection, n: int, ability_id: int, name: str, from_ms: int, to_ms: int) -> None:
    put(con, "auras", {
        "report_code": "n1", "fight_id": n, "actor_id": ROGUE, "ability_id": ability_id,
        "name": name, "start_ms": n * PULL_MS + from_ms, "end_ms": n * PULL_MS + to_ms,
    })


def test_a_hit_is_what_the_player_lost_and_what_a_shield_took_by_second_and_source(
    con: Connection,
) -> None:
    our_night(con, pulls=2)
    named(con, (BOLT, "Bolt"), (OTHER_BOLT, "Bolt"), (POOL, "Pool"))
    # The kill names the same ability id as ours: a hit of ours must still be counted once.
    named(con, (BOLT, "Bolt"), code="k1")
    put(
        con, "damage_taken",
        taken(1, 1, 1_000, MAGE, 100, report_code="n1", ability_id=BOLT, absorbed=20),
        taken(1, 2, 1_999, MAGE, 10, report_code="n1", ability_id=OTHER_BOLT),
        taken(1, 3, 2_000, MAGE, 7, report_code="n1", ability_id=BOLT, is_aoe=True, absorbed=1),
        taken(1, 4, 2_000, MAGE, 5, report_code="n1", ability_id=BOLT),
        taken(1, 5, 3_000, PRIEST, 9, report_code="n1", ability_id=POOL, is_aoe=True),
        taken(1, 6, 4_000, PRIEST, 3, report_code="n1", ability_id=999),
        # Pull 2 has the same player: a hit is counted in its own pull, once.
        taken(2, 7, 1_500, MAGE, 3, report_code="n1", ability_id=BOLT),
    )

    # Sorted lists, not sets: a row counted twice must show as a second row.
    assert sorted(drawn(con).struck) == sorted([
        Struck(("n1", 1), MAGE, "Bolt", 1, 130, 0),
        Struck(("n1", 1), MAGE, "Bolt", 2, 13, 8),
        Struck(("n1", 1), PRIEST, "Pool", 3, 9, 9),
        Struck(("n1", 1), PRIEST, UNNAMED, 4, 3, 0),
        Struck(("n1", 2), MAGE, "Bolt", 1, 3, 0),
    ])


def test_a_hit_before_the_pull_after_its_loss_or_on_no_player_is_not_read(con: Connection) -> None:
    our_night(con, pulls=1)
    named(con, (BOLT, "Bolt"))
    put(
        con, "damage_taken",
        taken(1, 1, 159_999, MAGE, 1, report_code="n1"),
        taken(1, 2, 160_000, MAGE, 2, report_code="n1"),
        taken(1, 3, 1_000, 77, 4, report_code="n1"),
        taken(1, 4, -1, MAGE, 8, report_code="n1"),
    )

    assert [hit.amount for hit in drawn(con).struck] == [1]


def test_the_kills_are_read_apart_and_no_one_in_them_is_named(con: Connection) -> None:
    our_night(con, pulls=1)
    their_kills(con, "k1", "k2", "k3")
    named(con, (BOLT, "Bolt"), code="k1")
    put(con, "damage_taken", taken(1, 1, 1_000, PRIEST, 6, report_code="k1"))

    found = drawn(con)

    assert set(found.ours) == {("n1", 1)}
    assert set(found.kills) == {("k1", 1), ("k2", 1), ("k3", 1)}
    assert found.kills["k1", 1].reach_ms == 240_000
    assert found.struck == ()
    assert found.kills_struck == (Struck(("k1", 1), PRIEST, "Bolt", 1, 6, 0),)
    assert found.kill_presses == {(code, 1): (50_000,) for code in ("k1", "k2", "k3")}
    assert "Кириллица" not in found.model_dump_json()


def test_a_player_has_the_role_of_each_pull_and_is_named_by_the_last(con: Connection) -> None:
    our_night(con, pulls=2)
    con.execute("UPDATE players SET role = 'tank' WHERE fight_id = 1 AND actor_id = ?", [MAGE])

    found = drawn(con)

    assert found.ours["n1", 1].roles[MAGE] == "tank"
    assert found.ours["n1", 2].roles[MAGE] == "damage"
    assert found.members[MAGE] == Member(name="Stonewake", server="Hyjal", role="damage")


def test_a_raid_cooldown_has_its_presses_by_pull_with_what_each_gave(con: Connection) -> None:
    """The dome's effect has another id and is given by the zone it lays down."""
    our_night(con, pulls=3)
    named(con, (HYMN.ability_id, "Long Hymn"), (DOME.ability_id, "Grand Dome"), (77, "Grand Dome"))
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 10_000)
    casts(con, "n1", 1, MAGE, DOME.ability_id, 20_000)
    casts(con, "n1", 2, MAGE, DOME.ability_id, 30_000)
    put(con, "actors", actor(1, ZONE, "Grand Dome", report_code="n1"))
    put(con, "buff_bands", buff_band(1, ZONE, ROGUE, 77, 20_100, 28_100, report_code="n1"))

    found = drawn(con)

    assert found.raid == (
        Button(
            player=PRIEST, ability_id=1, name="Long Hymn", cooldown_seconds=120, is_raid=True,
            held=frozenset({1, 2, 3}), shown={1: (Shown(10_000, None),)},
        ),
        Button(
            player=MAGE, ability_id=2, name="Grand Dome", cooldown_seconds=240, is_raid=True,
            held=frozenset({1, 2, 3}),
            shown={1: (Shown(20_000, 8_100),), 2: (Shown(30_000, None),)},
        ),
    )
    assert found.our_presses == {
        ("n1", 1): (10_000, 20_000), ("n1", 2): (30_000,), ("n1", 3): (),
    }


@pytest.mark.parametrize(("source", "owner", "is_the_mage_s"), [
    (MAGE, None, True), (ZONE, MAGE, True), (PRIEST, None, False), (ZONE, PRIEST, False),
])
def test_an_effect_is_its_giver_s_and_a_pet_s_its_owner_s(
    con: Connection, source: int, owner: int | None, is_the_mage_s: bool
) -> None:
    our_night(con, pulls=1)
    named(con, (DOME.ability_id, "Grand Dome"))
    casts(con, "n1", 1, MAGE, DOME.ability_id, 20_000)
    if owner is not None:
        put(con, "actors", actor(1, ZONE, "Totem", "Pet", report_code="n1", pet_owner=owner))
    put(con, "buff_bands", buff_band(1, source, ROGUE, 2, 20_000, 28_000, report_code="n1"))

    [button] = drawn(con).raid

    assert button.shown[1] == (Shown(20_000, 8_000 if is_the_mage_s else None),)


def test_a_player_s_own_defensive_has_its_presses_and_its_effect(con: Connection) -> None:
    our_night(con, pulls=3)
    casts(con, "n1", 1, ROGUE, VEIL.ability_id, 5_000, 161_000)
    casts(con, "n1", 1, ROGUE, VEIL.ability_id, 90_000, kind="begincast")
    worn(con, 1, 55, "Pale Veil", 5_000, 11_000)
    # Another listed defensive of the same rogue, running longer: it must not lengthen Pale Veil.
    worn(con, 1, GUARD.ability_id, "Iron Guard", 5_000, 15_000)
    worn(con, 2, VEIL.ability_id, "Pale Veil", 0, 4_000)
    # A mage has no such button, whatever the log holds.
    casts(con, "n1", 3, MAGE, VEIL.ability_id, 5_000)

    assert drawn(con).own == (
        Button(
            player=ROGUE, ability_id=5, name="Pale Veil", cooldown_seconds=60, is_raid=False,
            held=frozenset({1, 2, 3}),
            shown={1: (Shown(5_000, 6_000),), 2: (Shown(0, 4_000, is_before=True),)},
        ),
    )


def test_a_boss_s_spell_is_marked_where_it_starts_in_our_pulls_up_to_the_loss(
    con: Connection,
) -> None:
    our_night(con, pulls=2)
    their_kills(con, "k1", "k2", "k3")
    for code in ("n1", "k1"):
        named(con, (BOLT, "Bolt"), code=code)
    put(
        con, "enemy_casts",
        *(
            enemy_cast(1, seq, at_ms, BOLT, report_code="n1", event_type="begincast")
            for seq, at_ms in enumerate((3_000, 5_000, 40_000, 160_000))
        ),
        enemy_cast(2, 1, 3_000, BOLT, report_code="n1"),
        # Far from our marks: a kill's cast within six seconds of ours would merge into them.
        enemy_cast(1, 1, 20_000, BOLT, report_code="k1", event_type="begincast"),
    )

    assert drawn(con).casts == {1: {"Bolt": (3_000, 40_000)}}


def test_two_spells_started_at_once_come_in_the_order_of_their_names(con: Connection) -> None:
    """The page stacks their names in this order: it is the same file whichever base is read."""
    our_night(con, pulls=1)
    named(con, (POOL, "Pool"), (BOLT, "Bolt"))
    put(con, "enemy_casts", *(
        enemy_cast(1, seq, 3_000, each, report_code="n1", event_type="begincast")
        for seq, each in enumerate((POOL, BOLT))
    ))

    assert list(drawn(con).casts[1]) == ["Bolt", "Pool"]


def test_a_phase_opens_where_the_pull_reached_it(con: Connection) -> None:
    our_night(con, pulls=1)
    pull(con, "n1", 2, "Emberkin", reach_ms=90_000)
    put(con, "phase_windows", window(1, 2, 1, 140_000, 240_000, report_code="n1"))

    # The first phase opens the pull, so it is no opening of its own; coming back to it is one.
    assert drawn(con).phases == {1: ((Stage(2), 100_000), (Stage(1, 2), 140_000)), 2: ()}


def test_a_name_has_its_ids_and_each_id_its_art(con: Connection) -> None:
    our_night(con, pulls=1)
    named(con, (BOLT, "Bolt"), (OTHER_BOLT, "Bolt"))
    # A kill's ability is not ours to draw: its art stays in the kill's report.
    named(con, (950, "Other"), code="k1")
    con.execute("UPDATE abilities SET icon = NULL WHERE ability_id = ?", [BOLT])

    found = drawn(con)

    assert found.spell_ids["Bolt"] == (BOLT, OTHER_BOLT)
    assert found.icons == {OTHER_BOLT: "spell_x.jpg"}


def test_the_last_night_alone_is_drawn(con: Connection) -> None:
    our_night(con, "n1", pulls=1, day=1)
    our_night(con, "n2", pulls=2, day=2)

    found = drawn(con, "n2")

    assert found.report_code == "n2"
    assert set(found.ours) == {("n2", 1), ("n2", 2)}
    assert set(found.our_presses) == {("n2", 1), ("n2", 2)}


def test_a_night_whose_pulls_have_no_length_has_no_timeline(con: Connection) -> None:
    pull(con, "n1", 1, "Emberkin", reach_ms=0)

    assert timeline(con) is None


def test_a_band_is_read_in_its_own_pull_only(con: Connection) -> None:
    """Pull 1's effect must not reach pull 2, where the same player pressed and no effect came."""
    our_night(con, pulls=2)
    named(con, (DOME.ability_id, "Grand Dome"))
    casts(con, "n1", 1, MAGE, DOME.ability_id, 20_000)
    put(con, "buff_bands", buff_band(
        1, MAGE, ROGUE, DOME.ability_id, 20_100, 28_100, report_code="n1",
    ))

    [button] = drawn(con).raid

    assert button.shown == {1: (Shown(20_000, 8_100),)}


def test_a_band_takes_the_name_its_own_report_gives_its_ability(con: Connection) -> None:
    """The kill names ability 2, our report does not: our band has no name, so no effect."""
    our_night(con, pulls=1)
    named(con, (DOME.ability_id, "Grand Dome"), code="k1")
    casts(con, "n1", 1, MAGE, DOME.ability_id, 20_000)
    put(con, "buff_bands", buff_band(
        1, MAGE, ROGUE, DOME.ability_id, 20_100, 28_100, report_code="n1",
    ))

    [button] = drawn(con).raid

    assert button.shown == {1: (Shown(20_000, None),)}


def test_a_pet_takes_its_owner_from_its_own_pull(con: Connection) -> None:
    """The same pet id is owned by a rogue in pull 1 and by a mage in pull 2: the band of pull 1
    is the rogue's, so it gives the mage nothing."""
    our_night(con, pulls=2)
    named(con, (DOME.ability_id, "Grand Dome"))
    casts(con, "n1", 1, MAGE, DOME.ability_id, 20_000)
    put(con, "actors",
        actor(1, 50, "Totem", "Pet", report_code="n1", pet_owner=ROGUE),
        actor(2, 50, "Totem", "Pet", report_code="n1", pet_owner=MAGE))
    put(con, "buff_bands", buff_band(
        1, 50, MAGE, DOME.ability_id, 20_100, 28_100, report_code="n1",
    ))

    [button] = drawn(con).raid

    assert button.shown == {1: (Shown(20_000, None),)}


def test_a_pet_has_no_owner_among_a_pulls_players_when_it_is_only_in_another(
    con: Connection,
) -> None:
    """The rogue who owns the pet joins pull 2 alone: in pull 1 the band is given by no player."""
    pull(con, "n1", 1, "Emberkin", "Stonewake")
    pull(con, "n1", 2, "Emberkin", "Stonewake", "Bríala")
    named(con, (DOME.ability_id, "Grand Dome"))
    casts(con, "n1", 1, MAGE, DOME.ability_id, 20_000)
    put(con, "actors", actor(1, 50, "Totem", "Pet", report_code="n1", pet_owner=ROGUE))
    put(con, "buff_bands", buff_band(
        1, 50, MAGE, DOME.ability_id, 20_100, 28_100, report_code="n1",
    ))

    [button] = drawn(con).raid

    assert button.shown == {1: (Shown(20_000, 8_100),)}


def test_a_player_s_two_raid_cooldowns_each_have_their_own_presses(con: Connection) -> None:
    our_night(con, pulls=1)
    named(con, (HYMN.ability_id, "Long Hymn"), (DOME.ability_id, "Grand Dome"))
    casts(con, "n1", 1, MAGE, HYMN.ability_id, 10_000)
    casts(con, "n1", 1, MAGE, DOME.ability_id, 20_000)

    found = drawn_with(con, BOTH)

    assert {(each.player, each.ability_id): each.shown for each in found.raid} == {
        (MAGE, HYMN.ability_id): {1: (Shown(10_000, None),)},
        (MAGE, DOME.ability_id): {1: (Shown(20_000, None),)},
    }


def test_a_button_is_held_in_the_pulls_the_player_s_specialisation_gave_it(
    con: Connection,
) -> None:
    """In pull 2 the mage and the rogue play another specialisation, in pull 3 they are away, and
    in pull 4 they have the button and do not press it."""
    our_night(con, pulls=2)
    pull(con, "n1", 3, "Emberkin")
    pull(con, "n1", 4, "Emberkin", "Stonewake", "Bríala")
    con.execute("UPDATE players SET spec = 'Fire' WHERE fight_id = 2 AND actor_id = ?", [MAGE])
    con.execute(
        "UPDATE players SET spec = 'Subtlety' WHERE fight_id = 2 AND actor_id = ?", [ROGUE]
    )
    casts(con, "n1", 1, MAGE, DOME.ability_id, 20_000)
    casts(con, "n1", 1, ROGUE, VEIL.ability_id, 5_000)

    found = drawn(con)

    assert [(each.name, each.held) for each in (*found.raid, *found.own)] == [
        ("Grand Dome", frozenset({1, 4})), ("Pale Veil", frozenset({1, 4})),
    ]


def test_an_effect_up_at_the_start_is_a_press_of_an_own_defensive_and_of_no_raid_cooldown(
    con: Connection,
) -> None:
    """A raid cooldown's effect can come without a press, so one with no press in the pull is
    not read as pressed before it."""
    our_night(con, pulls=2)
    named(con, (DOME.ability_id, "Grand Dome"))
    casts(con, "n1", 2, MAGE, DOME.ability_id, 30_000)
    put(con, "buff_bands", buff_band(
        1, MAGE, ROGUE, DOME.ability_id, 0, 8_000, report_code="n1",
    ))
    worn(con, 1, VEIL.ability_id, "Pale Veil", 0, 4_000)

    found = drawn(con)

    [raid] = found.raid
    assert (raid.held, raid.shown) == (frozenset({1, 2}), {2: (Shown(30_000, None),)})
    [own] = found.own
    assert own.shown == {1: (Shown(0, 4_000, is_before=True),)}


def test_another_report_s_cast_in_a_pull_of_the_same_number_is_not_ours(
    con: Connection,
) -> None:
    our_night(con, pulls=1)
    their_kills(con, "k1", "k2", "k3")
    for code in ("n1", "k1"):
        named(con, (BOLT, "Bolt"), code=code)
    put(
        con, "enemy_casts",
        enemy_cast(1, 1, 20_000, BOLT, report_code="k1", event_type="begincast"),
    )

    assert drawn(con).casts == {}


def test_a_pull_has_the_roles_of_its_own_players_alone(con: Connection) -> None:
    pull(con, "n1", 1, "Emberkin")
    pull(con, "n1", 2, "Emberkin", "Stonewake")

    found = drawn(con)

    assert set(found.ours["n1", 1].roles) == {PRIEST}
    assert set(found.ours["n1", 2].roles) == {PRIEST, MAGE}


def test_a_cheat_death_that_triggered_is_a_row_of_its_player_s(con: Connection) -> None:
    """The rogue took the talent in pulls 1 and 2, pull 3 was never read for it, and pull 4 was
    without a talent of theirs. What triggers past the loss is not drawn, as no press past it is."""
    [cheat] = [each for each in load_cheat_deaths() if each.name == "Cheat Death"]
    our_night(con, pulls=4)
    put(con, "cheat_death_pulls", *({"report_code": "n1", "fight_id": n} for n in (1, 2, 4)))
    put(con, "player_talents", *(
        {"report_code": "n1", "fight_id": n, "actor_id": who, "entry_id": entry, "node_id": 1,
         "rank": 1}
        for n, who, entry in (
            (1, ROGUE, cheat.talent_id), (2, ROGUE, cheat.talent_id), (1, ROGUE, 1),
            (1, MAGE, cheat.talent_id), (4, MAGE, cheat.talent_id),
        )
    ))
    put(con, "cheat_deaths", *(
        {"report_code": "n1", "fight_id": 1, "actor_id": ROGUE, "spell_id": cheat.spell_id,
         "at_ms": PULL_MS + at_ms, "effect_end_ms": None if ends is None else PULL_MS + ends}
        for at_ms, ends in ((20_000, 23_000), (30_000, None), (161_000, None))
    ))

    measures = measured(con, "n1")
    found = read_timeline(con, measures, read(con, "n1"), OWN, load_cheat_deaths())

    assert found is not None
    assert found.own == (
        Button(
            player=ROGUE, ability_id=cheat.spell_id, name="Cheat Death", cooldown_seconds=360,
            is_raid=False, is_cheat=True, held=frozenset({1, 2}), unread=frozenset({3}),
            untold=frozenset({4}),
            shown={1: (Shown(20_000, 3_000), Shown(30_000, None))},
        ),
    )
    assert drawn(con).own == ()


def test_a_cheat_death_a_player_can_take_is_a_row_though_it_never_triggered(
    con: Connection,
) -> None:
    """The rogue never took theirs. The mage played Fire, whose talent Cauterize is, in pull 2
    alone, and has no row for any that another class or specialisation takes."""
    listed = {each.name: each for each in load_cheat_deaths()}
    our_night(con, pulls=2)
    con.execute(
        "UPDATE players SET spec = 'Fire' WHERE report_code = 'n1' AND fight_id = 2 "
        "AND actor_id = ?", [MAGE],
    )
    put(con, "cheat_death_pulls", *({"report_code": "n1", "fight_id": n} for n in (1, 2)))
    put(con, "player_talents", *(
        {"report_code": "n1", "fight_id": n, "actor_id": who, "entry_id": entry, "node_id": 1,
         "rank": 1}
        for n, who, entry in (
            (1, ROGUE, 1), (2, ROGUE, 1), (1, MAGE, 1), (2, MAGE, listed["Cauterize"].talent_id),
        )
    ))

    found = read_timeline(
        con, measured(con, "n1"), read(con, "n1"), OWN, load_cheat_deaths()
    )

    assert found is not None
    assert {
        (each.player, each.name): (each.held, each.off_spec, each.shown) for each in found.own
    } == {
        (ROGUE, "Cheat Death"): (frozenset(), frozenset(), {}),
        (MAGE, "Cauterize"): (frozenset({2}), frozenset({1}), {}),
    }


def test_the_art_of_a_cheat_death_no_log_of_that_night_names_is_another_report_s(
    con: Connection,
) -> None:
    our_night(con, pulls=1)
    put(con, "abilities", {
        **ability(45182, "Cheating Death"), "report_code": "k1", "icon": "spell_x.jpg",
    }, {**ability(OTHER_BOLT, "Bolt"), "report_code": "k1", "icon": "spell_y.jpg"})

    found = read_timeline(
        con, measured(con, "n1"), read(con, "n1"), OWN, load_cheat_deaths()
    )

    assert found is not None
    assert found.icons == {31230: "spell_x.jpg"}

# ABOUTME: Reading the damage timeline from a lab database: hits, presses, effects, enemy casts.
# ABOUTME: Rows are written straight in; other guilds' kills are read, and no one in them named.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import PULL_MS, ability, actor, buff_band, enemy_cast, put, taken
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
from wowperf.lab.database import Connection
from wowperf.lab.store import connect
from wowperf.lab.timeline import Shown, Struck
from wowperf.lab.timeline_rows import UNNAMED, Button, Member, TimelineRows, read_timeline

VEIL = DefensiveAbility(ability_id=5, name="Pale Veil", cooldown_seconds=60)
OWN = Defensives(entries=(("Rogue/Outlaw", (VEIL,)),))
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
    our_night(con, pulls=1)
    named(con, (BOLT, "Bolt"), (OTHER_BOLT, "Bolt"), (POOL, "Pool"))
    put(
        con, "damage_taken",
        taken(1, 1, 1_000, MAGE, 100, report_code="n1", ability_id=BOLT, absorbed=20),
        taken(1, 2, 1_999, MAGE, 10, report_code="n1", ability_id=OTHER_BOLT),
        taken(1, 3, 2_000, MAGE, 7, report_code="n1", ability_id=BOLT, is_aoe=True, absorbed=1),
        taken(1, 4, 2_000, MAGE, 5, report_code="n1", ability_id=BOLT),
        taken(1, 5, 3_000, PRIEST, 9, report_code="n1", ability_id=POOL, is_aoe=True),
        taken(1, 6, 4_000, PRIEST, 3, report_code="n1", ability_id=999),
    )

    assert set(drawn(con).struck) == {
        Struck(("n1", 1), MAGE, "Bolt", 1, 130, 0),
        Struck(("n1", 1), MAGE, "Bolt", 2, 13, 8),
        Struck(("n1", 1), PRIEST, "Pool", 3, 9, 9),
        Struck(("n1", 1), PRIEST, UNNAMED, 4, 3, 0),
    }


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
            shown={1: (Shown(10_000, None),)},
        ),
        Button(
            player=MAGE, ability_id=2, name="Grand Dome", cooldown_seconds=240, is_raid=True,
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
    worn(con, 2, VEIL.ability_id, "Pale Veil", 0, 4_000)
    # A mage has no such button, whatever the log holds.
    casts(con, "n1", 3, MAGE, VEIL.ability_id, 5_000)

    assert drawn(con).own == (
        Button(
            player=ROGUE, ability_id=5, name="Pale Veil", cooldown_seconds=60, is_raid=False,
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
        enemy_cast(1, 1, 3_000, BOLT, report_code="k1", event_type="begincast"),
    )

    assert drawn(con).casts == {1: {"Bolt": (3_000, 40_000)}}


def test_a_phase_opens_where_the_pull_reached_it(con: Connection) -> None:
    our_night(con, pulls=1)
    pull(con, "n1", 2, "Emberkin", reach_ms=90_000)

    # The first phase opens the pull, so it is no opening of its own.
    assert drawn(con).phases == {1: ((2, 100_000),), 2: ()}


def test_a_name_has_its_ids_and_each_id_its_art(con: Connection) -> None:
    our_night(con, pulls=1)
    named(con, (BOLT, "Bolt"), (OTHER_BOLT, "Bolt"))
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

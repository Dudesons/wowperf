# ABOUTME: The cooldowns the project lists, as a view of the lab's base, and who presses them.
# ABOUTME: Each kind by its own list, a raid cooldown told from an external and from a defensive.

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import duckdb
import pytest

from tests.lab.rows import PULL_MS, fight, player, put
from wowperf.adapters.config.toml import (
    load_defensives,
    load_externals,
    load_roles,
    load_throughput_cooldowns,
)
from wowperf.domain.season import (
    CooldownAbility,
    DefensiveAbility,
    Defensives,
    ExternalAbility,
    Externals,
)
from wowperf.lab.listed_cooldowns import listed_cooldowns_view
from wowperf.lab.raid_cooldowns import RaidCooldowns, load_raid_cooldowns
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

RALLYING_CRY, PAIN_SUPPRESSION, DISPERSION = 97462, 33206, 47585


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def listed(
    raid: RaidCooldowns, externals: Externals, defensives: Defensives
) -> list[tuple[Any, ...]]:
    con = duckdb.connect()
    try:
        con.execute(f"CREATE VIEW listed AS {listed_cooldowns_view(raid, externals, defensives)}")
        return con.execute("FROM listed ORDER BY class_name, spec, ability_id").fetchall()
    finally:
        con.close()


def of(kind: type[CooldownAbility], ability_id: int, name: str) -> Any:
    return kind(ability_id=ability_id, name=name, cooldown_seconds=60.0)


def test_each_cooldown_is_listed_once_by_what_it_is_for() -> None:
    raid = RaidCooldowns(
        entries=(("Priest/Holy", (
            of(CooldownAbility, 1, "Divine Hymn"), of(CooldownAbility, 2, "Shared Wall"),
        )),),
        reduces=frozenset({2}),
    )
    externals = Externals(entries=(("Priest/Holy", (
        of(ExternalAbility, 2, "Shared Wall"), of(ExternalAbility, 3, "Guardian Spirit"),
    )),))
    defensives = Defensives(entries=(
        ("Priest/Holy", (of(DefensiveAbility, 3, "Guardian Spirit"),
                         of(DefensiveAbility, 4, "Desperate Prayer"))),
        ("Priest/Shadow", (of(DefensiveAbility, 2, "Shared Wall"),)),
    ))

    assert listed(raid, externals, defensives) == [
        ("Priest", "Holy", 1, "Divine Hymn", "raid", False),
        ("Priest", "Holy", 2, "Shared Wall", "raid", True),
        ("Priest", "Holy", 3, "Guardian Spirit", "external", None),
        ("Priest", "Holy", 4, "Desperate Prayer", "own", None),
        ("Priest", "Shadow", 2, "Shared Wall", "own", None),
    ]


def test_a_name_with_an_apostrophe_is_listed_as_written() -> None:
    defensives = Defensives(entries=(("Mage/Frost", (of(DefensiveAbility, 1, "Mage's Ward"),)),))

    assert listed(RaidCooldowns(), Externals(), defensives) == [
        ("Mage", "Frost", 1, "Mage's Ward", "own", None)
    ]


def test_the_base_lists_every_cooldown_of_the_project_s_files(con: Connection) -> None:
    externals, defensives = load_externals(), load_defensives()
    raid = load_raid_cooldowns(externals, load_throughput_cooldowns(), load_roles())
    files = {
        (*key.split("/"), each.ability_id)
        for held in (raid.entries, externals.entries, defensives.entries)
        for key, abilities in held for each in abilities
    }

    rows = con.execute("SELECT class_name, spec, ability_id FROM listed_cooldowns").fetchall()

    assert len(rows) == len(files) and set(rows) == files
    assert con.execute(
        "SELECT ability_id, kind, reduces FROM listed_cooldowns WHERE (spec, ability_id) IN "
        "(VALUES ('Protection', $1), ('Discipline', $2), ('Shadow', $3)) "
        "AND class_name IN ('Warrior', 'Priest') ORDER BY kind",
        [RALLYING_CRY, PAIN_SUPPRESSION, DISPERSION],
    ).fetchall() == [
        (PAIN_SUPPRESSION, "external", None), (DISPERSION, "own", None),
        (RALLYING_CRY, "raid", True),
    ]


def press(
    fight_id: int, seq: int, at_ms: int, actor_id: int, ability_id: int, **changes: Any
) -> dict[str, Any]:
    return {
        "report_code": "abc123", "fight_id": fight_id, "seq": seq,
        "ts": fight_id * PULL_MS + at_ms, "event_type": "cast", "source_id": actor_id,
        "ability_id": ability_id, **changes,
    }


def test_a_press_says_who_pressed_what_and_when(con: Connection) -> None:
    put(con, "fights", fight(1, side="others", kill=True))
    put(
        con, "players",
        player(1, 11, "Emberkin", class_name="Priest", spec="Discipline", role="healer"),
        player(1, 12, "Stonewake", class_name="Warrior", spec="Protection", role="tank"),
        player(1, 13, "Bríala", class_name="Priest", spec="Shadow"),
    )
    put(
        con, "casts",
        # The log's target for a spell cast on nobody.
        press(1, 0, 10_000, 12, RALLYING_CRY, target_id=-1),
        press(1, 1, 20_000, 11, PAIN_SUPPRESSION, target_id=12),
        press(1, 2, 30_500, 13, DISPERSION),
        # Not their specialisation's, not a press, and not a cooldown the project lists.
        press(1, 3, 40_000, 13, PAIN_SUPPRESSION),
        press(1, 4, 50_000, 13, DISPERSION, event_type="begincast"),
        press(1, 5, 60_000, 13, 589),
    )

    assert con.execute(
        "SELECT side, encounter_id, difficulty, kill, drawn, actor_id, class_name, spec, role, "
        "kind, ability_id, ability_name, reduces, target_id, at_ms, at_s "
        "FROM cooldown_presses ORDER BY at_ms"
    ).fetchall() == [
        ("others", 3492, 5, True, False, 12, "Warrior", "Protection", "tank", "raid",
         RALLYING_CRY, "Rallying Cry", True, None, 10_000, 10.0),
        ("others", 3492, 5, True, False, 11, "Priest", "Discipline", "healer", "external",
         PAIN_SUPPRESSION, "Pain Suppression", None, 12, 20_000, 20.0),
        ("others", 3492, 5, True, False, 13, "Priest", "Shadow", "damage", "own",
         DISPERSION, "Dispersion", None, None, 30_500, 30.5),
    ]

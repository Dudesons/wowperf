# ABOUTME: What each specialisation casts in the lab's base: counted apart, over every pull.
# ABOUTME: A specialisation somebody played is there even when it cast nothing.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import CODE, PULL_MS, Row, ability, fight, player, put
from wowperf.domain.data_audit import Pressed
from wowperf.lab.audit import SpecCasts, read_pressed, read_spec_casts
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

HOLY, RETRIBUTION = 498, 403876


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def cast(fight_id: int, seq: int, source: int, ability_id: int, kind: str = "cast") -> Row:
    return {
        "report_code": CODE, "fight_id": fight_id, "seq": seq, "ts": PULL_MS + seq,
        "event_type": kind, "source_id": source, "ability_id": ability_id,
    }


def test_the_casts_of_a_button_are_counted_for_each_specialisation_apart(con: Connection) -> None:
    put(con, "fights", fight(1), fight(2, side="others"))
    put(
        con, "players",
        player(1, 11, "Emberkin", class_name="Paladin", spec="Holy"),
        player(1, 12, "Stonewake", class_name="Paladin", spec="Retribution"),
        player(2, 11, "Br\u00edala", class_name="Paladin", spec="Retribution"),
        player(2, 12, "Stonewake", class_name="Rogue", spec="Outlaw"),
    )
    put(
        con, "abilities",
        ability(HOLY, "Divine Protection"), ability(RETRIBUTION, "Divine Protection"),
    )
    put(
        con, "casts",
        cast(1, 1, 11, HOLY), cast(1, 2, 12, RETRIBUTION), cast(2, 1, 11, RETRIBUTION),
        cast(1, 3, 12, HOLY, "begincast"), cast(1, 4, 99, HOLY),
    )
    assert read_spec_casts(con) == SpecCasts(
        pulls=2,
        casts={
            "Paladin/Holy": {HOLY: 1}, "Paladin/Retribution": {RETRIBUTION: 2},
            "Rogue/Outlaw": {},
        },
        named={"divine protection": frozenset({HOLY, RETRIBUTION})},
    )


def test_how_a_specialisation_presses_a_button_is_read_over_its_players_and_their_pulls(
    con: Connection,
) -> None:
    """The gaps are of one player within one pull: 60 s and 90 s here, never the time between two
    players' presses, nor between two pulls. A player met in two pulls is one."""
    put(con, "fights", fight(1), fight(2, side="others"))
    put(
        con, "players",
        player(1, 11, "Emberkin", class_name="Paladin", spec="Holy"),
        player(1, 12, "Stonewake", class_name="Paladin", spec="Holy"),
        player(2, 11, "Emberkin", class_name="Paladin", spec="Holy"),
        player(2, 12, "Stonewake", class_name="Rogue", spec="Outlaw"),
    )
    put(con, "abilities", ability(HOLY, "Divine Protection"))
    put(
        con, "casts",
        *(
            {**cast(fight_id, seq, source, HOLY), "ts": at_ms}
            for seq, (fight_id, source, at_ms) in enumerate((
                (1, 11, 10_000), (1, 11, 70_000), (1, 12, 71_000), (1, 12, 161_000),
                (2, 11, 162_000), (2, 12, 163_000),
            ))
        ),
        cast(1, 20, 11, HOLY, "begincast"),
        cast(1, 21, 11, RETRIBUTION),
    )

    found = {(one.spec, one.ability_id): one for one in read_pressed(con)}

    assert found == {
        ("Paladin/Holy", HOLY): Pressed(
            spec="Paladin/Holy", ability_id=HOLY, name="Divine Protection", presses=5,
            players=2, gap_seconds=60.6, classes=2,
        ),
        ("Rogue/Outlaw", HOLY): Pressed(
            spec="Rogue/Outlaw", ability_id=HOLY, name="Divine Protection", presses=1,
            players=1, gap_seconds=None, classes=2,
        ),
        ("Paladin/Holy", RETRIBUTION): Pressed(
            spec="Paladin/Holy", ability_id=RETRIBUTION, name=None, presses=1,
            players=1, gap_seconds=None, classes=1,
        ),
    }

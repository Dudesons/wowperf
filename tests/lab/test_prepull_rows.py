# ABOUTME: Reading who started a pull with a combat potion on from a lab database.
# ABOUTME: Rows are written straight in; a pull too short, or never read, gives nobody.

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.lab.rows import (
    ENCOUNTER,
    PULL_MS,
    buff_band,
    fight,
    player,
    put,
    reach,
    reference,
    upkeep,
)
from tests.lab.test_night_measures import DAY
from wowperf.adapters.config.toml import load_consumables
from wowperf.domain.season import ConsumableCategory, Consumables
from wowperf.lab.measures import NightMeasures, Reading, Verdict
from wowperf.lab.night_measures import read_night_measures
from wowperf.lab.prepull import KEY, OPENING_MS, Start, combat_potions, start_of
from wowperf.lab.prepull_rows import NightPrepull, read_prepull, read_starts, with_prepull
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

RECKLESS, LIGHT = 1236994, 1236616
POTIONS = frozenset({RECKLESS, LIGHT})
DEALER, OTHER, TANK, HEALER = 11, 12, 13, 14


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def pull(
    con: Connection, *numbers: int, code: str = "n1", day: int = 1, is_read: bool = True,
    **changes: Any,
) -> None:
    """Pulls of two damage dealers, a tank and a healer, their buffs read: one unless told."""
    numbers = numbers or (1,)
    put(con, "fights", *(
        fight(n, report_code=code, report_start_ms=DAY * day, **changes) for n in numbers
    ))
    put(con, "pull_reach", *(
        reach(n, "lost", 160_000, None, report_code=code) for n in numbers
    ))
    put(con, "players", *(
        player(n, actor, name, report_code=code, role=role)
        for n in numbers
        for actor, name, role in (
            (DEALER, "Emberkin", "damage"), (OTHER, "Stonewake", "damage"),
            (TANK, "Bríala", "tank"), (HEALER, "Кириллица", "healer"),
        )
    ))
    if is_read:
        put(con, "upkeep_pulls", *(upkeep(n, report_code=code) for n in numbers))


def kill(con: Connection, *codes: str, **changes: Any) -> None:
    """A kill of each guild, near our level: a page compares with none under three."""
    for code in codes:
        pull(con, code=code, side="others", kill=True, **changes)
        put(con, "reference_kills", reference(1, report_code=code, guild_id=ord(code[-1])))


def drinks(
    con: Connection, who: int, start_ms: int, *numbers: int, code: str = "n1",
    potion: int = RECKLESS,
) -> None:
    put(con, "buff_bands", *(
        buff_band(n, who, who, potion, start_ms, start_ms + 30_000, report_code=code)
        for n in numbers or (1,)
    ))


def measured(con: Connection, night: str = "n1") -> NightMeasures:
    return read_night_measures(con, night, ENCOUNTER, "Ula'tek", 5)


def read(con: Connection, night: str = "n1") -> NightPrepull:
    return read_prepull(con, measured(con, night), POTIONS)


def starts(found: NightPrepull) -> dict[tuple[str, int, int], Start]:
    return {each.seat: each.start for each in found.starters}


def reading(con: Connection, night: str = "n1") -> Reading:
    found = measured(con, night)
    [kept] = [
        each for each in with_prepull(found, read_prepull(con, found, POTIONS)).readings
        if each.key == KEY
    ]
    return kept


@pytest.mark.parametrize(("first_ms", "start"), [
    (-20_000, Start.BEFORE), (0, Start.BEFORE), (1, Start.LATE), (OPENING_MS, Start.LATE),
    (OPENING_MS + 1, Start.NEITHER), (None, Start.NEITHER),
])
def test_when_the_first_potion_goes_on_says_how_the_pull_was_started(
    first_ms: int | None, start: Start
) -> None:
    assert start_of(first_ms) is start


def test_the_potions_are_the_cores_group() -> None:
    listed = Consumables(categories=(
        ConsumableCategory(name="health potion", cooldown_seconds=300, ability_ids=(1,)),
        ConsumableCategory(name="combat potion", cooldown_seconds=300, ability_ids=(2, 3)),
    ))
    assert combat_potions(listed) == {2, 3}
    assert RECKLESS in combat_potions(load_consumables())


def test_a_list_without_the_group_is_refused_and_not_read_as_nobody_drinking() -> None:
    with pytest.raises(ValueError, match="combat potion"):
        combat_potions(Consumables())


def test_each_player_of_a_pull_has_one_start(con: Connection) -> None:
    pull(con)
    drinks(con, DEALER, 0)
    drinks(con, OTHER, 4_000, potion=LIGHT)
    drinks(con, TANK, 45_000)
    assert starts(read(con)) == {
        ("n1", 1, DEALER): Start.BEFORE, ("n1", 1, OTHER): Start.LATE,
        ("n1", 1, TANK): Start.NEITHER, ("n1", 1, HEALER): Start.NEITHER,
    }
    [first] = [each for each in read(con).starters if each.seat[2] == DEALER]
    assert (first.name, first.server, first.role) == ("Emberkin", "Hyjal", "damage")


def test_the_first_potion_of_a_pull_is_the_one_that_counts(con: Connection) -> None:
    pull(con)
    drinks(con, DEALER, 20_000, potion=LIGHT)
    drinks(con, DEALER, 0)
    assert starts(read(con))["n1", 1, DEALER] is Start.BEFORE


def test_neither_another_buff_nor_what_sits_on_another_player_is_a_potion(
    con: Connection,
) -> None:
    pull(con)
    drinks(con, DEALER, 0, potion=900)
    put(con, "buff_bands", buff_band(1, DEALER, OTHER, RECKLESS, 0, 30_000, report_code="n1"))
    found = starts(read(con))
    assert found["n1", 1, DEALER] is Start.NEITHER
    assert found["n1", 1, OTHER] is Start.BEFORE


def test_a_pull_too_short_or_never_read_gives_nobody_and_is_counted(con: Connection) -> None:
    pull(con, 1)
    pull(con, 2, end_ms=2 * PULL_MS + OPENING_MS - 1)
    pull(con, 3, is_read=False)
    pull(con, 4, end_ms=4 * PULL_MS + OPENING_MS)
    # Too short is said first: reading its buffs would change nothing.
    pull(con, 5, is_read=False, end_ms=5 * PULL_MS + 1_000)
    found = read(con)
    assert {seat[1] for seat in starts(found)} == {1, 4}
    assert (found.short, found.unread) == (2, 1)


def test_what_is_left_out_is_counted_on_the_pages_own_night_alone(con: Connection) -> None:
    pull(con, 1)
    pull(con, 2, is_read=False)
    pull(con, code="n2", day=2)
    found = read(con, "n2")
    assert (found.short, found.unread) == (0, 0)


def test_the_nights_compared_and_the_kills_chosen_are_read_and_no_other_pull(
    con: Connection,
) -> None:
    pull(con, code="n1", day=1)
    pull(con, code="n2", day=2)
    pull(con, code="n3", day=3)
    pull(con, 9, code="n2", day=2, encounter_id=ENCOUNTER + 1)
    kill(con, "k1", "k2")
    # A kill of another size is not near us, and one never read says nothing.
    kill(con, "k3", size=25)
    kill(con, "k4", is_read=False)
    found = read(con, "n2")
    assert {seat[:2] for seat in starts(found)} == {("n1", 1), ("n2", 1), ("k1", 1), ("k2", 1)}
    assert found.kills == 2


def test_the_measure_counts_the_damage_dealers_alone(con: Connection) -> None:
    pull(con)
    drinks(con, DEALER, 0)
    drinks(con, OTHER, 5_000)
    drinks(con, TANK, 0)
    drinks(con, HEALER, 0)
    assert reading(con).nights == ("50,0 %",)


def test_the_measure_has_its_verdict_and_its_kills(con: Connection) -> None:
    fifteen = range(1, 16)
    pull(con, *fifteen, code="n1", day=1)
    pull(con, *fifteen, code="n2", day=2)
    for who in (DEALER, OTHER):
        drinks(con, who, 0, *fifteen, code="n2")
    kill(con, "k1", "k2", "k3")
    for code in ("k1", "k2", "k3"):
        drinks(con, DEALER, 0, code=code)
    found = reading(con, "n2")
    assert found.nights == ("0,0 %", "100,0 %")
    assert found.verdict is Verdict.BETTER
    assert found.kills == "50,0 %"


def test_there_is_no_measure_where_no_pull_of_the_night_was_read(con: Connection) -> None:
    pull(con, code="n1", day=1)
    pull(con, code="n2", day=2, is_read=False)
    found = measured(con, "n2")
    assert with_prepull(found, read_prepull(con, found, POTIONS)) == found


def test_the_starts_of_named_pulls_are_read_by_seat(con: Connection) -> None:
    pull(con, 1, 2)
    kill(con, "k1")
    drinks(con, DEALER, 0)
    drinks(con, DEALER, 0, code="k1")
    found = read_starts(con, {("n1", 1), ("k1", 1)}, POTIONS)
    assert {seat[:2] for seat in found} == {("n1", 1), ("k1", 1)}
    assert found["n1", 1, DEALER] is found["k1", 1, DEALER] is Start.BEFORE
    assert read_starts(con, set(), POTIONS) == {}

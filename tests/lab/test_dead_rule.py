# ABOUTME: One table of cases for whether a player is dead at an instant of a pull.
# ABOUTME: Holds the core's rule and the lab's two SQL readers of it to the same answers.

from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

import pytest

from tests.lab.rows import PULL_MS, ability, death, fight, player, put
from tests.lab.test_card_rows import DIES, brought_back, cast, died, external
from tests.lab.test_card_rows import read as read_card
from tests.lab.test_cooldown_rows import HYMN, MAGE, PRIEST, casts, dies, our_night, pulls
from wowperf.domain.analysis.cooldown_reading import DEATH_ECHO_MS, dead_at
from wowperf.domain.events import CastEvent, Death
from wowperf.lab.cooldown_moments import State, standing_at
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

AT = DIES
"""The instant judged, from the pull's start: the death a card's externals are read at."""
OWNER = 12
"""The player judged on a death card: Stonewake, who could give Emberkin an external."""


class Case(NamedTuple):
    """What the log holds of one player before `AT`, each time from the pull's start."""

    told: str
    deaths: tuple[int, ...]
    casts: tuple[int, ...]
    brought_back: tuple[int, ...]
    dead: bool


# No case sits at the very millisecond of a death. `dead_at` and the card's reader ask for a
# death before the instant, and the raid cooldowns read the player dead at it. The table holds
# the three to one answer on every case below, and no page judges a button at that millisecond.
CASES = (
    Case("never died", (), (), (), False),
    Case("a death", (50_000,), (), (), True),
    Case("a cast before the death", (50_000,), (49_000,), (), True),
    Case("a cast inside the border", (50_000,), (50_500,), (), True),
    Case("a cast at the border", (50_000,), (50_000 + DEATH_ECHO_MS,), (), True),
    Case("a cast one millisecond past it", (50_000,), (50_000 + DEATH_ECHO_MS + 1,), (), False),
    Case("a resurrection row alone", (50_000,), (), (55_000,), True),
    Case("a first cast after that row", (50_000,), (57_000,), (55_000,), False),
    Case("a second death after that cast", (40_000, 55_000), (50_000,), (45_000,), True),
    Case("brought back and dead again before any cast", (40_000, 55_000), (), (45_000,), True),
    Case("a cast at the instant judged", (50_000,), (AT,), (), False),
    Case("a cast later than the instant judged", (50_000,), (AT + 1,), (), True),
    Case("a death later than the instant judged", (AT + 1,), (), (), False),
)

each_case = pytest.mark.parametrize("case", CASES, ids=[case.told for case in CASES])


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def test_the_border_is_the_one_the_lab_measured() -> None:
    assert DEATH_ECHO_MS == 1_200


@each_case
def test_the_core_reads_it(case: Case) -> None:
    """`dead_at` is handed no resurrection row, so a case that holds one is read here as the
    same case without it: the two readers below are the ones a row could mislead."""
    deaths = [
        Death(player_name="Stonewake", actor_id=OWNER, timestamp_ms=PULL_MS + at,
              killing_blow="Venom Bolt")
        for at in case.deaths
    ]
    pressed = [
        CastEvent(actor_id=OWNER, ability_id=139, ability_name="Renew", timestamp_ms=PULL_MS + at)
        for at in case.casts
    ]
    assert dead_at(OWNER, PULL_MS + AT, pressed, deaths) is case.dead


@each_case
def test_a_death_card_reads_an_externals_owner_the_same(con: Connection, case: Case) -> None:
    """Emberkin dies at `AT`, and an external of Stonewake's is judged at that death."""
    put(con, "fights", fight(1))
    put(con, "players", player(1, 11, "Emberkin"), player(1, OWNER, "Stonewake"))
    put(con, "abilities", ability(33206, "Pain Suppression"))
    put(con, "death_kinds", death(1, 11, 1, AT))
    put(con, "death_defensives", external("ready", OWNER))
    put(con, "deaths", *(died(seq, at, OWNER) for seq, at in enumerate(case.deaths)))
    put(con, "casts", *(cast(seq, at, OWNER) for seq, at in enumerate(case.casts)))
    put(con, "resurrections", *(
        {**brought_back(at, OWNER), "seq": seq} for seq, at in enumerate(case.brought_back)
    ))

    assert [each.owner_dead for each in read_card(con).externals] == [case.dead]


@each_case
def test_the_raid_cooldowns_read_their_holder_the_same(con: Connection, case: Case) -> None:
    """The priest's cooldown, never pressed, is dead with them or ready at `AT`."""
    our_night(con, pulls=1)
    for at in case.deaths:
        dies(con, "n1", 1, PRIEST, at)
    casts(con, "n1", 1, PRIEST, 77, *case.casts)
    put(con, "resurrections", *(
        {"report_code": "n1", "fight_id": 1, "seq": seq, "ts": PULL_MS + at, "source_id": MAGE,
         "target_id": PRIEST, "ability_id": 20484}
        for seq, at in enumerate(case.brought_back)
    ))

    [mine] = pulls(con)

    assert (standing_at(mine, AT, PRIEST, HYMN) is State.DEAD) is case.dead

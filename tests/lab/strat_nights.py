# ABOUTME: A night in a lab database that meets a strategy in every way, for the lab's tests.
# ABOUTME: Places are in yards from the pull's start; every row is written at once.

from collections.abc import Mapping
from itertools import count
from typing import Any

from tests.lab.rows import (
    PULL_MS,
    ability,
    enemy_cast,
    fight,
    player,
    put,
    reach,
    taken,
    window,
)
from tests.lab.strat_files import BLOW, BUBBLE, ECLIPSE, SOAK
from wowperf.lab.gathers import Gathers, Shelter, Soak
from wowperf.storage.database import Connection

NIGHT = "aBcDeFgH12345678"
NIGHT_MS = 1_797_890_400_000
"""The evening of 21 December 2026."""

PRIEST, MAGE, ROGUE, TAIL = 11, 12, 13, 701
SOAK_HIT = 601
RIGHT, LEFT, FAR = (24.0, 1542.4), (-24.0, 1563.4), (0.0, 1500.0)
HYMN_ID, DOME_ID = 1, 2

GATHERS = Gathers(
    difficulties=(5,),
    soaks={SOAK: Soak(cast=SOAK, hit=SOAK_HIT, empty=1_000, step_percent=5, most=8)},
    shelters={BUBBLE: Shelter(cast=BUBBLE, hit=BUBBLE)},
)

Places = Mapping[int, tuple[float, float]]


SEQ = count(1_000)


def stands(n: int, who: int, at_ms: int, x: float, y: float) -> dict[str, Any]:
    """A reading of a player's place, as a hit of no matter gives it."""
    return taken(
        n, next(SEQ), at_ms, who, 5, report_code=NIGHT, ability_id=999, resource_actor=2,
        x=round(100 * x), y=round(100 * y),
    )


def around(n: int, at_ms: int, places: Places) -> list[dict[str, Any]]:
    """Two readings a second apart, so that the place at `at_ms` lies between them."""
    return [
        stands(n, who, at_ms + off, x, y)
        for who, (x, y) in places.items() for off in (-500, 500)
    ]


def struck(n: int, seq: int, at_ms: int, hit: int, amount: int, *who: int) -> list[dict[str, Any]]:
    return [
        taken(
            n, seq + at, at_ms + 300, target, 10, report_code=NIGHT, ability_id=hit,
            unmitigated_amount=amount,
        )
        for at, target in enumerate(who)
    ]


def tail_at(n: int, seq: int, at_ms: int, place: tuple[float, float]) -> dict[str, Any]:
    return {
        "report_code": NIGHT, "fight_id": n, "seq": seq, "ts": n * PULL_MS + at_ms,
        "event_type": "cast", "source_id": TAIL, "source_instance": 0, "ability_id": SOAK,
        "resource_actor": 1, "x": round(100 * place[0]), "y": round(100 * place[1]),
        "facing": 0,
    }


def press(n: int, seq: int, who: int, what: int, at_ms: int) -> dict[str, Any]:
    return {
        "report_code": NIGHT, "fight_id": n, "seq": seq, "ts": n * PULL_MS + at_ms,
        "event_type": "cast", "source_id": who, "ability_id": what,
    }


def strat_night(con: Connection, **changes: Any) -> None:
    """Three pulls of a priest, a mage and a rogue. On the first, lost at 160 s, the tail falls on
    the right with the priest in and the mage out, the bubble spares the priest alone, and the
    eclipse ends at 100 s. On the second, lost at 80 s, the tail falls on the left, the rogue is
    dead and nobody bursts a bubble. The third ends before anything lands."""
    put(con, "fights", *(
        fight(n, report_code=NIGHT, report_start_ms=NIGHT_MS, **changes) for n in (1, 2, 3)
    ))
    put(con, "pull_reach", *(
        reach(n, "lost", ms, report_code=NIGHT) for n, ms in ((1, 160_000), (2, 80_000), (3, 9_000))
    ))
    put(con, "phase_windows", *(
        window(n, 0, 1, 0, 240_000, report_code=NIGHT) for n in (1, 2, 3)
    ))
    specs = (("Priest", "Holy"), ("Mage", "Frost"), ("Rogue", "Outlaw"))
    put(con, "players", *(
        player(n, 11 + at, name, report_code=NIGHT, class_name=specs[at][0], spec=specs[at][1])
        for n in (1, 2, 3) for at, name in enumerate(("Emberkin", "Кириллица", "Bríala"))
    ))
    put(con, "abilities", *(
        {**ability(which, name), "report_code": NIGHT, "icon": f"spell_{which}.jpg"}
        for which, name in (
            (SOAK, "Lashing Coils"), (BUBBLE, "Festering"), (BLOW, "Breath"),
            (ECLIPSE, "Eclipse"),
        )
    ))
    put(con, "enemy_casts", *(
        enemy_cast(n, seq, at_ms, spell, report_code=NIGHT, event_type=kind)
        for n, seq, at_ms, spell, kind in (
            (1, 1, 40_000, SOAK, "cast"), (1, 2, 39_000, SOAK, "begincast"),
            (1, 3, 71_000, BUBBLE, "cast"), (1, 4, 100_000, ECLIPSE, "cast"),
            (1, 5, 98_000, ECLIPSE, "begincast"), (1, 6, 105_500, BLOW, "cast"),
            (1, 7, 130_000, ECLIPSE, "cast"), (2, 1, 41_000, SOAK, "cast"),
        )
    ))
    put(
        con, "enemy_cast_positions", tail_at(1, 1, 40_000, (30, 1540)),
        tail_at(2, 1, 41_000, (-30, 1560)),
    )
    front, behind = (0.0, 1560.0), (0.0, 1500.0)
    put(
        con, "damage_taken",
        *around(1, 40_000, {PRIEST: RIGHT, MAGE: FAR, ROGUE: RIGHT}),
        *around(1, 105_500, {PRIEST: front, MAGE: behind, ROGUE: front}),
        *around(2, 41_000, {PRIEST: LEFT, ROGUE: LEFT}),
    )
    put(
        con, "damage_taken", *struck(1, 10, 40_000, SOAK_HIT, 900, PRIEST, MAGE, ROGUE),
        *struck(1, 20, 71_000, BUBBLE, 500, MAGE, ROGUE),
        *struck(2, 10, 41_000, SOAK_HIT, 800, PRIEST, MAGE),
    )
    put(con, "deaths", {
        "report_code": NIGHT, "fight_id": 2, "seq": 90, "ts": 2 * PULL_MS + 30_000,
        "target_id": ROGUE,
    })
    put(
        con, "casts", press(1, 1, PRIEST, HYMN_ID, 51_000), press(1, 2, MAGE, DOME_ID, 120_000),
        press(2, 1, PRIEST, HYMN_ID, 15_000),
    )

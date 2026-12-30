# ABOUTME: A small lab whose night has enough kills beside it: our two pulls, and three kills of the
# ABOUTME: same boss drawn from a board, for what a page reads from one base or from two.

from datetime import UTC, datetime
from pathlib import Path

from tests.lab.boards import board_page, board_row, zone_payload
from tests.lab.fixture import CODE, provisioned
from tests.lab.two_sides import TWINS, ULATEK, their_report
from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY, KILL_BOARD_QUERY
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import load_into
from wowperf.storage.files import RawEntry

KILLS = ("refkillA", "refkillB", "refkillC")


def build_shared_night(root: Path) -> None:
    store = provisioned(root / "raw", fight_ids=(22, 30))
    draw_three(store)
    for code in KILLS:
        their_report(store, code, (22,))
    load_into(root / "lab.duckdb", store, "ours", CODE)
    for code in KILLS:
        load_into(root / "lab.duckdb", store, "others", code)


def build_night_alone(root: Path) -> None:
    """The same night of ours, and no kill beside it."""
    store = provisioned(root / "raw", fight_ids=(22, 30))
    load_into(root / "lab.duckdb", store, "ours", CODE)


def build_kills_alone(root: Path) -> None:
    """The same three kills, and no pull of ours."""
    store = RawStore(root / "raw")
    draw_three(store)
    for code in KILLS:
        their_report(store, code, (22,))
        load_into(root / "lab.duckdb", store, "others", code)


def build_night_and_kills_elsewhere(root: Path) -> None:
    """The same night of ours, and in the same three reports the guilds' kills at the night's
    other boss alone."""
    store = provisioned(root / "raw", fight_ids=(22, 30))
    draw_three(store, ULATEK, 30)
    for code in KILLS:
        their_report(store, code, (30,))
    load_into(root / "lab.duckdb", store, "ours", CODE)
    for code in KILLS:
        load_into(root / "lab.duckdb", store, "others", code)


def build_night_and_every_kill(root: Path) -> None:
    """The same night of ours, and the guilds' kills at both of its bosses."""
    store = provisioned(root / "raw", fight_ids=(22, 30))
    draw_three(store)
    draw_three(store, ULATEK, 30)
    for code in KILLS:
        their_report(store, code, (22, 30))
    load_into(root / "lab.duckdb", store, "ours", CODE)
    for code in KILLS:
        load_into(root / "lab.duckdb", store, "others", code)


def draw_three(store: RawStore, encounter_id: int = TWINS, fight_id: int = 22) -> None:
    """One draw of a boss's board, which names that fight of the three reports, and its zone."""
    when = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
    rows = [
        board_row(code, n, 701.0, n * 1_000, fight_id=fight_id)
        for n, code in enumerate(KILLS, start=1)
    ]
    variables = {
        "encounterId": encounter_id, "difficulty": 4, "partition": 2, "bracket": 6, "page": 1,
    }
    store.save_draw(encounter_id, 4, when, "bracket-6", [
        RawEntry(KILL_BOARD_QUERY, variables, board_page(rows, more=False), when.isoformat())
    ])
    payload = zone_payload()
    payload["worldData"]["encounter"]["id"] = encounter_id
    store.save_draw(encounter_id, 4, when, "EncounterZone", [
        RawEntry(
            ENCOUNTER_ZONE_QUERY, {"encounterId": encounter_id}, payload, when.isoformat()
        )
    ])

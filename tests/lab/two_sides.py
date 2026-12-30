# ABOUTME: A small lab of two bosses on both sides: our two pulls, and three kills of two reports.
# ABOUTME: Raw store, board draws and database, for what tells ours from the other guilds'.

from datetime import UTC, datetime
from pathlib import Path

from tests.lab.boards import board_page, board_row, zone_payload
from tests.lab.fixture import CODE, LabApi, provisioned
from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY, KILL_BOARD_QUERY
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import load_into
from wowperf.storage.files import RawEntry

TWINS, ULATEK = 3421, 3492
"""The bosses of the fixture's fights 22 and 30."""
BOTH, ONE = "refkillA", "refkillB"
"""Two reports of other guilds: the first holds a kill of each boss, the second one of the twins."""


def drawn(store: RawStore, encounter_id: int) -> None:
    """One draw of a boss's kill board, naming the kills of the two reports, and its zone."""
    when = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
    variables = {
        "encounterId": encounter_id, "difficulty": 4, "partition": 2, "bracket": 6, "page": 1,
    }
    rows = [board_row(BOTH, 1, 701.0, 1_000), board_row(ONE, 2, 701.0, 2_000)]
    page = RawEntry(KILL_BOARD_QUERY, variables, board_page(rows, more=False), when.isoformat())
    store.save_draw(encounter_id, 4, when, "bracket-6", [page])
    payload = zone_payload()
    payload["worldData"]["encounter"]["id"] = encounter_id
    zone = RawEntry(
        ENCOUNTER_ZONE_QUERY, {"encounterId": encounter_id}, payload, when.isoformat()
    )
    store.save_draw(encounter_id, 4, when, "EncounterZone", [zone])


def their_report(store: RawStore, code: str, fight_ids: tuple[int, ...]) -> None:
    provision_report(
        LabApi().client(), store, code, fight_ids=fight_ids, side="others", sleep=lambda _: None,
    )


def build_two_sides(root: Path) -> Path:
    """Our two pulls, then a draw of each boss and the three kills of two reports, all loaded."""
    store = provisioned(root / "raw", fight_ids=(22, 30))
    drawn(store, TWINS)
    drawn(store, ULATEK)
    their_report(store, BOTH, (22, 30))
    their_report(store, ONE, (22,))
    load_into(root / "lab.duckdb", store, "ours", CODE)
    for code in (BOTH, ONE):
        load_into(root / "lab.duckdb", store, "others", code)
    return root

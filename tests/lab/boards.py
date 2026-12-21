# ABOUTME: Kill board rows, pages and a boss's zone, shaped as the API answered them on 2026-12-21.
# ABOUTME: Every row names the fixture's reference guild and realm, which no table may keep.

from typing import Any

from tests.adapters.wcl.test_repository import RAID_REPORT_CODE as CODE

GUILD = "Кириллица"
"""The guild every board row names. No table the pages read may hold it."""

REALM = "Dalaran"
"""The realm every board row names. No table the pages read may hold it."""

THEIR_REALM = "Kirin Tor"
"""The realm of a reference report's players, distinct from ours: kept by `players` alone,
which no page reads for another guild."""


def board_row(
    code: str,
    guild_id: int,
    item_level: float,
    start: int,
    *,
    fight_id: int = 22,
    size: int | None = None,
    duration: int = 374_000,
    deaths: int = 2,
) -> dict[str, Any]:
    """One kill as a board row: the keys the board answered (design
    `2026-12-21-lab-references-design.md` section 3.1), four role counts summing to 20, and
    `size` only when given, as a Mythic row carries none. The report's own start sits a minute
    before the kill's, so that reading one for the other cannot pass."""
    row: dict[str, Any] = {
        "bracketData": item_level,
        "damageTaken": 1_000_000,
        "deaths": deaths,
        "duration": duration,
        "guild": {"faction": 0, "id": guild_id, "name": GUILD},
        "tanks": 2,
        "healers": 4,
        "melee": 7,
        "ranged": 7,
        "report": {"code": code, "fightID": fight_id, "startTime": start - 60_000},
        "server": {"id": 1, "name": REALM, "region": "EU"},
        "startTime": start,
    }
    if size is not None:
        row["size"] = size
    return row


def board_page(rows: list[dict[str, Any]], more: bool, page: int = 1) -> dict[str, Any]:
    """One page of the board, as `KILL_BOARD_QUERY` answers it."""
    rankings = {"page": page, "hasMorePages": more, "count": len(rows), "rankings": rows}
    return {"worldData": {"encounter": {"id": 3421, "name": "The Twin Fangs",
                                        "fightRankings": rankings}}}


def zone_payload() -> dict[str, Any]:
    """The fixture boss's zone, as `ENCOUNTER_ZONE_QUERY` answers it: ten brackets four item
    levels wide from 680, and two partitions, the second the default."""
    return {
        "worldData": {
            "encounter": {
                "id": 3421,
                "zone": {
                    "id": 53,
                    "brackets": {"min": 680, "max": 720, "bucket": 4, "type": "Item Level"},
                    "partitions": [
                        {"id": 1, "name": "12.1", "default": False},
                        {"id": 2, "name": "12.1.5", "default": True},
                    ],
                },
            }
        }
    }


NO_REPORT: dict[str, Any] = {
    key: value for key, value in board_row("unused", 9, 701.0, 1).items() if key != "report"
}
"""A row naming no report: an anonymous kill no one can fetch."""

BOARD: dict[int, list[dict[str, Any]]] = {
    6: [
        board_page(
            [
                board_row(CODE, 5, 701.0, 500),
                board_row("refkillA", 1, 701.0, 1_000),
                board_row("refkillB", 1, 701.2, 2_000),
                board_row("refkillC", 2, 701.0, 1_500, size=25),
            ],
            more=True,
        ),
        board_page(
            [
                board_row("refkillD", 3, 700.6, 3_000),
                board_row("refkillE", 4, 701.9, 4_000),
                NO_REPORT,
            ],
            more=False,
            page=2,
        ),
    ],
}
"""The fixture boss's board at difficulty 4, by bracket, each bracket's pages in order. Our
item level, 701.0, sits in bracket 6, from 700 up to 704. Bracket 6 holds our own kill, a
guild's two kills, a kill at size 25, two more guilds' kills and a row with no report; every
other bracket is empty. Kept by guild and size, the nearest are A at 0, D at 0.4 and E at 0.9,
all within the 1.0 to bracket 5's edge, so a draw of three reads bracket 6, then bracket 5
below the chosen, which is empty, and stops."""


def board_answer(
    board: dict[int, list[dict[str, Any]]], name: str, variables: dict[str, Any]
) -> dict[str, Any]:
    """What the fixture answers a zone or a board request: a bracket the board does not hold
    answers one empty last page."""
    if name == "EncounterZone":
        return zone_payload()
    assert name == "KillBoard", name
    pages = board.get(int(variables["bracket"]))
    if not pages:
        return board_page([], more=False)
    return pages[int(variables["page"]) - 1]

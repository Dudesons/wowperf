# ABOUTME: End-to-end: one character's raid kills read live, under a ceiling no kill fits in.
# ABOUTME: Marked e2e: the ranking still answers as recorded, and the ceiling holds on real costs.

import os
import time
from datetime import UTC, datetime
from pathlib import Path

import pytest

from wowperf.adapters.config.dotenv import apply_dotenv
from wowperf.adapters.wcl.queries import FIGHTS_QUERY
from wowperf.cli import build_client
from wowperf.lab.character_kills import fetch_character
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import connect
from wowperf.storage.budget import Capped, spent
from wowperf.urls import parse_character_url, parse_report_url

MOST = 14.0
"""Room for the fight list and the ranking, and, past the 8 points kept in hand, for no kill that
lasts a minute."""


@pytest.mark.e2e
def test_a_character_s_kills_are_listed_and_left_out_under_a_low_ceiling(tmp_path: Path) -> None:
    """The character is a real person, named only in the untracked `.env`: nothing here prints
    or asserts a name."""
    apply_dotenv(Path.cwd() / ".env", os.environ)
    address = os.environ.get("WOWPERF_E2E_RAID_CHARACTER")
    kill = os.environ.get("WOWPERF_E2E_RAID_KILL")
    if not address or not kill:
        pytest.fail(
            "Set WOWPERF_E2E_RAID_CHARACTER and WOWPERF_E2E_RAID_KILL in .env; see .env.example."
        )
    code, fight_id = parse_report_url(kill)
    client = build_client()
    client.rate_limit()
    fights = client.execute(FIGHTS_QUERY, {"code": code})["reportData"]["report"]["fights"]
    [fight] = [one for one in fights if one["id"] == fight_id]
    database = tmp_path / "lab.duckdb"
    connect(database).close()
    store = RawStore(tmp_path / "raw")
    heard: list[str] = []

    try:
        outcome = fetch_character(
            Capped(client, MOST), store, database, parse_character_url(address),
            fight["encounterID"], fight["difficulty"],
            reserve=0.0, sleep=time.sleep, say=heard.append, now=lambda: datetime.now(UTC),
        )
    except Exception as error:
        # A traceback would show the arguments of the call that failed, the name among them.
        pytest.fail(f"reading the character's kills raised {type(error).__name__}", pytrace=False)
    client.rate_limit()

    found = outcome.found
    assert outcome.boss == fight["name"]
    assert found.kills, "this character has no logged kill of the boss, so nothing is checked"
    assert (found.ours, found.elsewhere) == (0, 0)
    assert outcome.kills.left == len(found.kills)
    assert outcome.kills.fetched == outcome.kills.already == 0
    assert store.reports("others") == ()
    assert heard[-1].startswith("Fetching ")
    assert spent(client) <= MOST

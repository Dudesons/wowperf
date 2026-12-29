# ABOUTME: End-to-end: the public pulls of a boss on the test server listed from its zone, and
# ABOUTME: one of them read as another guild's pull, with its places. Marked e2e.

import time
from pathlib import Path

import pytest

from wowperf.cli import build_client
from wowperf.lab.provision import provision_theirs
from wowperf.lab.raw_store import RawStore
from wowperf.lab.reports import PAGE_POINTS, list_reports, read_boss
from wowperf.lab.store import connect, load_into

# The first boss of the test server's zone 60, as `wowperf zones 60` lists it. A test zone
# closes when its raid opens: this id then lists nothing, and the test needs another.
BOSS = 53540


@pytest.mark.e2e
def test_a_test_server_s_boss_is_listed_and_one_pull_of_it_read_as_another_guild_s(
    tmp_path: Path,
) -> None:
    """Not measured yet: written on 2026-12-29 and left for the owner's first live run. A page
    of the list should cost 20 points, and the pull 6 points a minute and 2 for its players'
    details. The reports are other guilds': nothing here asks for a guild or prints a name, and
    no report's code is written down."""
    client = build_client()
    client.rate_limit()
    boss = read_boss(client.execute, BOSS)

    # No reserve: with the default, an hour already well spent would hold the test in a
    # silent wait for the reset before it fetched anything.
    listing = list_reports(
        client, boss, difficulty=None, count=1, most=PAGE_POINTS, reserve=0.0,
        sleep=time.sleep, say=lambda _: None,
    )

    assert boss.zone_id == 60
    assert listing.pages == 1
    [report] = listing.reports
    assert report.pulls
    shortest = min(report.pulls, key=lambda pull: pull.duration_ms)

    store = RawStore(tmp_path / "raw")
    outcome = provision_theirs(
        client, store, report.report_code, (shortest.fight_id,), reserve=0.0
    )
    database = tmp_path / "lab.duckdb"
    load_into(database, store, "others", report.report_code)

    assert outcome.pulls == (shortest.fight_id,)
    con = connect(database)
    try:
        assert con.execute("SELECT side, encounter_id FROM fights").fetchall() == [
            ("others", BOSS)
        ]
        [(players,)] = con.execute("SELECT count(*) FROM positions").fetchall()
        [(kills,)] = con.execute("SELECT count(*) FROM reference_kills").fetchall()
    finally:
        con.close()
    assert players > 0
    assert kills == 0

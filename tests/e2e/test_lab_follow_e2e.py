# ABOUTME: End-to-end: a finished report read as `lab follow` reads one, then one boss followed.
# ABOUTME: The boss was pulled once, so one pull is fetched. Marked e2e; it spends quota.

from pathlib import Path

import pytest

from tests.lab.page_rules import assert_self_contained
from wowperf.adapters.wcl.queries import FIGHTS_QUERY, LIVE_FIGHTS_QUERY
from wowperf.cli import build_client
from wowperf.lab.follow import boss_pulls, follow_report
from wowperf.lab.raw_store import RawStore, ReplaySource
from wowperf.lab.store import windows_held

REPORT = "cW38jmwdnZfbHVL4"
KILL = 2  # the canonical kill CLAUDE.md names
KILLED = 3470  # its boss, pulled once that night


@pytest.mark.e2e
def test_a_finished_report_shows_no_pull_in_progress_and_one_boss_is_followed_to_its_end(
    tmp_path: Path,
) -> None:
    client = build_client()
    live = client.execute(LIVE_FIGHTS_QUERY, {"code": REPORT})["reportData"]["report"]["fights"]
    said: list[str] = []
    store = RawStore(tmp_path / "raw")
    database = tmp_path / "lab.duckdb"

    def follow() -> dict[str, int]:
        """Follow the boss for one look: how often it asked for each operation."""
        client = build_client()
        follow_report(
            client, store, database, REPORT, tmp_path / "out", boss=KILLED, reserve=0.0,
            quiet=0.0, say=said.append,
        )
        return {cost.operation: cost.calls for cost in client.costs.by_operation()}

    fetched = follow()

    # What only the live API can say: the field exists, a report that is over sets it to false on
    # every fight rather than leaving it out, and both fight lists give a pull the same window.
    assert [fight["inProgress"] for fight in live] == [False] * len(live)
    whole = ReplaySource(store, "ours")(FIGHTS_QUERY, {"code": REPORT})
    assert boss_pulls(live, None) == boss_pulls(whole["reportData"]["report"]["fights"], None)

    [pull] = boss_pulls(live, KILLED)
    assert pull.fight_id == KILL
    assert windows_held(database, REPORT) == {KILL: pull.window}
    assert f"Reading fight {KILL}, 1 of 1." in said
    assert {"LiveFights", "Casts", "AuraTable"} <= set(fetched)
    page = (tmp_path / "out" / f"{REPORT}-{KILLED}.html").read_text(encoding="utf-8")
    assert_self_contained(page)

    # Taken up again, it has nothing to read: the look is the one request it makes.
    assert follow() == {"LiveFights": 1}

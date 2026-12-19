# ABOUTME: End-to-end: the canonical wipe provisioned into the lab and loaded, against the live API.
# ABOUTME: Spends about sixty points cold, as measured. Marked e2e so the offline gate skips it.

from pathlib import Path

import pytest

from wowperf.cli import build_client
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import connect, load_report

REPORT = "cW38jmwdnZfbHVL4"
WIPE = 30  # the canonical wipe CLAUDE.md names


@pytest.mark.e2e
def test_the_canonical_wipe_is_provisioned_and_answers_offline(tmp_path: Path) -> None:
    store = RawStore(tmp_path / "raw")
    # No reserve: with the default, an hour already well spent would hold the
    # test in a silent wait for the reset, up to an hour, before it fetched
    # anything. A real refusal still waits in the client, as in every e2e test.
    outcome = provision_report(build_client(), store, REPORT, fight_ids=(WIPE,), reserve=0.0)
    assert outcome.pulls == (WIPE,)

    con = connect(tmp_path / "lab.duckdb")
    try:
        summary = load_report(con, store, "ours", REPORT)
        fight = con.execute("SELECT kill, size FROM fights").fetchall()
        players = con.execute("SELECT count(*), count(server) FROM players").fetchall()
        hits = con.execute("SELECT count(*) FROM damage_taken").fetchall()
        sources = dict(
            con.execute("SELECT source, count(*) FROM positions GROUP BY source").fetchall()
        )
        unplaced = con.execute(
            "SELECT count(*) FROM players p WHERE NOT EXISTS (SELECT 1 FROM positions q "
            "WHERE q.fight_id = p.fight_id AND q.actor_id = p.actor_id)"
        ).fetchall()
        aura_players = con.execute("SELECT count(DISTINCT actor_id) FROM auras").fetchall()
    finally:
        con.close()

    plain = store.entries("ours", REPORT, WIPE, "DamageTaken") or []
    plain_rows = sum(len(e.payload["reportData"]["report"]["events"]["data"]) for e in plain)

    assert summary.loaded == (WIPE,)
    assert summary.incomplete == ()
    assert fight == [(False, 20)]
    assert players == [(20, 20)]
    # The design's assumption, re-checked on every live run: the positions stream
    # holds the same hits as the plain one the core reads.
    assert hits == [(plain_rows,)]
    assert sources.get("cast", 0) > 0
    assert sources.get("hit", 0) > 0
    assert unplaced == [(0,)]
    assert aura_players == [(20,)]

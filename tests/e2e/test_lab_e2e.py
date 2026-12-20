# ABOUTME: End-to-end: the canonical wipe and kill provisioned into the lab, against the live API.
# ABOUTME: Each spends under seventy points cold; the pages are drawn offline. Marked e2e.

from collections import Counter
from pathlib import Path

import pytest

from tests.lab.page_rules import assert_self_contained
from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_POSITIONS_QUERY
from wowperf.cli import build_client
from wowperf.lab.boss import write_boss_page
from wowperf.lab.falls import positions_of
from wowperf.lab.night import write_night_page
from wowperf.lab.provision import fetch_pull, provision_report
from wowperf.lab.raw_store import RawStore, ReplaySource
from wowperf.lab.store import connect, load_report

REPORT = "cW38jmwdnZfbHVL4"
WIPE = 30  # the canonical wipe CLAUDE.md names
KILL = 2  # the canonical kill CLAUDE.md names


@pytest.mark.e2e
def test_the_canonical_wipe_is_provisioned_judged_and_drawn_offline(tmp_path: Path) -> None:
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
        judged = con.execute("SELECT count(*) FROM death_kinds").fetchall()
        roster_deaths = con.execute(
            "SELECT count(*) FROM deaths d JOIN players p ON p.report_code = d.report_code "
            "AND p.fight_id = d.fight_id AND p.actor_id = d.target_id"
        ).fetchall()
        losses = con.execute("SELECT count(*) FROM death_kinds WHERE is_loss").fetchall()
        reasons = con.execute("SELECT loss_reason FROM death_kinds WHERE is_loss").fetchall()
        falls = con.execute("SELECT count(*) FROM death_kinds WHERE kind = 'fall'").fetchall()
        rule = con.execute("SELECT wipe_call_suicide, wipe_call_lead_ms FROM fights").fetchall()
        view_positions = Counter(
            con.execute("SELECT actor_id, ts, x, y FROM positions").fetchall()
        )
        findings = con.execute("SELECT count(*) FROM findings").fetchall()
        # The windows tile the pull: the first opens at its start, each closes where the
        # next opens, and the last closes at its end.
        tiling = con.execute(
            "SELECT min(w.start_ms) = any_value(f.start_ms), max(w.end_ms) = any_value(f.end_ms), "
            "count(*) FILTER (WHERE n.seq IS NOT NULL AND n.start_ms <> w.end_ms) "
            "FROM phase_windows w JOIN fights f USING (report_code, fight_id) "
            "LEFT JOIN phase_windows n ON n.report_code = w.report_code "
            "AND n.fight_id = w.fight_id AND n.seq = w.seq + 1"
        ).fetchall()
        reached = con.execute(
            "SELECT r.outcome, r.reach_ms > 0, r.phase_id IS NOT NULL, r.phase_name IS NOT NULL "
            "FROM pull_reach r"
        ).fetchall()
    finally:
        con.close()
    page = write_night_page(tmp_path / "lab.duckdb", REPORT, None, tmp_path / "out")
    boss_page = write_boss_page(tmp_path / "lab.duckdb", 3492, None, tmp_path / "out")

    plain = store.entries("ours", REPORT, WIPE, "DamageTaken") or []
    plain_rows = sum(len(e.payload["reportData"]["report"]["events"]["data"]) for e in plain)
    pull = fetch_pull(ReplaySource(store, "ours"), REPORT, WIPE)
    read_positions = Counter(
        (position.actor_id, position.ts, position.x, position.y)
        for position in positions_of(
            pull.events[CASTS_QUERY], pull.events[DAMAGE_TAKEN_POSITIONS_QUERY]
        )
    )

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
    # Every roster death the log lists is judged, and the canonical wipe, with its
    # twenty-odd deaths, is lost at exactly one of them.
    assert judged == roster_deaths
    assert losses == [(1,)]
    # Ula'tek has no entry in data/lab/wipe_calls.toml: no death is a fall, and the
    # canonical wipe is lost at its fourth death. An entry for it changes these three.
    assert reasons == [("fourth_death",)]
    assert falls == [(0,)]
    assert rule == [(None, None)]
    # A fall reads positions by the view's rule; the live stream mixes every kind of row.
    assert read_positions == view_positions
    assert findings[0][0] > 0
    html = page.path.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert "Pourquoi on wipe" in html
    assert tiling == [(True, True, 0)]
    # Lost at its fourth death, in a phase the encounter's list names.
    assert reached == [("lost", True, True, True)]
    boss_html = boss_page.path.read_text(encoding="utf-8")
    assert_self_contained(boss_html)
    assert "Le mur" in boss_html


@pytest.mark.e2e
def test_the_canonical_kill_reaches_its_end_and_draws_on_the_boss_page(tmp_path: Path) -> None:
    store = RawStore(tmp_path / "raw")
    outcome = provision_report(build_client(), store, REPORT, fight_ids=(KILL,), reserve=0.0)
    assert outcome.pulls == (KILL,)

    con = connect(tmp_path / "lab.duckdb")
    try:
        summary = load_report(con, store, "ours", REPORT)
        encounter = con.execute("SELECT encounter_id, kill FROM fights").fetchall()
        reached = con.execute(
            "SELECT r.outcome, r.reach_ms = f.end_ms - f.start_ms "
            "FROM pull_reach r JOIN fights f USING (report_code, fight_id)"
        ).fetchall()
    finally:
        con.close()
    ((encounter_id, kill),) = encounter
    page = write_boss_page(tmp_path / "lab.duckdb", encounter_id, None, tmp_path / "out")

    assert summary.loaded == (KILL,)
    assert kill is True
    # A kill reaches its end, whatever deaths came before it.
    assert reached == [("kill", True)]
    html = page.path.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert "Le mur" in html

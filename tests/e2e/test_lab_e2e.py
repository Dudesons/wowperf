# ABOUTME: End-to-end: the canonical wipe and kill and one Mythic pull of ours, provisioned live.
# ABOUTME: With the references' file, 323 points cold on 2026-12-26; pages offline. Marked e2e.

import gzip
import json
import re
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from statistics import median
from typing import Any

import pytest

from tests.lab.fixture import uncompressed
from tests.lab.page_rules import assert_self_contained
from wowperf.adapters.config.toml import (
    load_defensives,
    load_externals,
    load_raid_cooldowns_given_back,
    load_roles,
    load_throughput_cooldowns,
)
from wowperf.adapters.wcl.client import WclClient
from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_POSITIONS_QUERY
from wowperf.cli import build_client
from wowperf.lab.bands import UPKEEP_VERSION
from wowperf.lab.base_measures import death_key
from wowperf.lab.boss import write_boss_page
from wowperf.lab.boss_life import full_lives
from wowperf.lab.boss_life_rows import read_totals
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.compress import compress
from wowperf.lab.contact_rows import read_contacts
from wowperf.lab.cooldown_moments import Moment, Pull, Stage, State, state_of
from wowperf.lab.cooldown_rows import read_cooldowns, read_pulls
from wowperf.lab.enemies import fetch_enemies, read_asked
from wowperf.lab.falls import positions_of
from wowperf.lab.figures import clock
from wowperf.lab.mechanics.doomscale.judge import Fate
from wowperf.lab.mechanics.doomscale.mechanic import DOOMSCALE
from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
from wowperf.lab.mechanics.eggs.mechanic import EGGS
from wowperf.lab.mechanics.eggs.rules import EggRule
from wowperf.lab.night import BossPulls, read_night, read_phases, write_night_page
from wowperf.lab.night_measures import read_night_measures
from wowperf.lab.notes import NoteStatus, note_path
from wowperf.lab.peak_rows import read_peaks
from wowperf.lab.peaks import Readiness, peak_key
from wowperf.lab.plan import write_plan_draft
from wowperf.lab.plan_rows import read_rosters
from wowperf.lab.player import write_player_page
from wowperf.lab.provision import fetch_pull, provision_report
from wowperf.lab.raid_cooldowns import load_raid_cooldowns
from wowperf.lab.raw_store import RawStore, ReplaySource
from wowperf.lab.reductions import read_fatal_blows, read_removed
from wowperf.lab.store import connect, load_report
from wowperf.lab.strat_buttons import load_strat_buttons
from wowperf.lab.strat_moments import Presence
from wowperf.lab.strat_page import write_strat_page
from wowperf.lab.timeline_rows import read_timeline
from wowperf.storage.database import Connection

REPORT = "cW38jmwdnZfbHVL4"
WIPE = 30  # the canonical wipe CLAUDE.md names
KILL = 2  # the canonical kill CLAUDE.md names
MYTHIC_REPORT = "jMB8vZQWh7N6PyD1"  # one of our own Mythic Ula'tek nights
MYTHIC_PULL = 21  # a pull of it that reached Stage Two
BLIGHT_VEIN = 1317955  # strikes the whole raid at once there

STATES = {"killed", "alive", "after_loss"}

# One target's damage-done table, as the measurement of 2026-12-20 read it (wcl-api skill,
# "What the damage-done stream sums to, and where the tables fall short"). The product never
# sends it: it is the check that the stream sums to Warcraft Logs' own figure.
TARGET_TABLE_QUERY = """
query DamageDoneTargetTable(
  $code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!, $targetId: Int!
) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      table(
        dataType: DamageDone
        hostilityType: Friendlies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        targetID: $targetId
      )
    }
  }
}
"""

# Each enemy cast as both of its streams hold it, in the log's order: the one the core reads, and
# the one that places the casters. The flag that places them changes no row (wcl-api skill,
# "Positions, and what the resource flag adds").
CASTS_BOTH_WAYS_QUERY = """
SELECT count(*) AS casts,
       count(*) FILTER (WHERE (c.ts, c.event_type, c.source_id, c.source_instance, c.target_id,
                               c.ability_id)
                 IS DISTINCT FROM (p.ts, p.event_type, p.source_id, p.source_instance, p.target_id,
                                   p.ability_id)) AS apart
FROM enemy_casts c
FULL JOIN caster_places p USING (report_code, fight_id, seq)
"""

# How many casts the view places, those of them it gives no direction, and the starts of a cast it
# places, which the log never does.
PLACES_QUERY = """
SELECT count(x) AS placed,
       count(x) FILTER (WHERE y IS NULL OR direction IS NULL) AS half_placed,
       count(x) FILTER (WHERE event_type = 'begincast') AS starts
FROM caster_places
"""

# What is left of a life at each counted death, as a share of it: the life at the player's first
# reading of the last ten seconds, plus the healing since, less the damage since. The product never
# sums it: it is the check that a death card reads the hits and the healing whole.
BALANCE_QUERY = """
WITH own AS (
  SELECT d.fight_id, d.death_order, d.actor_id, d.ts AS died_ts, t.ts, t.seq,
         coalesce(t.amount, 0) AS lost, t.max_hit_points AS most,
         CASE WHEN t.resource_actor = 2 THEN t.hit_points END AS life
  FROM death_kinds d
  JOIN damage_taken t
    ON t.report_code = d.report_code AND t.fight_id = d.fight_id AND t.target_id = d.actor_id
   AND t.ts BETWEEN d.ts - 10000 AND d.ts
  WHERE d.before_loss
),
opening AS (
  SELECT fight_id, death_order, actor_id, died_ts, min(ts) AS since,
         arg_min(life + lost, (ts, seq)) AS life, max(most) AS most
  FROM own WHERE life IS NOT NULL
  GROUP BY fight_id, death_order, actor_id, died_ts
)
SELECT (o.life
        + coalesce((SELECT sum(h.amount) FROM healing h
                    WHERE h.event_type = 'heal' AND h.fight_id = o.fight_id
                      AND h.target_id = o.actor_id AND h.ts > o.since AND h.ts <= o.died_ts), 0)
        - (SELECT sum(w.lost) FROM own w
           WHERE w.fight_id = o.fight_id AND w.death_order = o.death_order AND w.ts >= o.since)
       ) / o.most
FROM opening o
"""


def measures_in(path: Path) -> dict[str, dict[str, Any]]:
    """Each measure of a measures file, by its key."""
    written = json.loads(path.read_text(encoding="utf-8"))
    return {measure["key"]: measure for measure in written["measures"]}


def table_total(client: WclClient, window: dict[str, Any], target_id: int) -> int:
    """The damage-done table scoped to one target: the sum of its entries' totals."""
    payload = client.execute(TARGET_TABLE_QUERY, {**window, "targetId": target_id})
    entries = payload["reportData"]["report"]["table"]["data"]["entries"]
    return sum(int(entry["total"]) for entry in entries)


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
        [(enemy_casts, apart)] = con.execute(CASTS_BOTH_WAYS_QUERY).fetchall()
        [(placed, half_placed, starts)] = con.execute(PLACES_QUERY).fetchall()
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
        # How long the last of a life took, against the kind the same hits gave the death.
        speeds = con.execute(
            "SELECT count(*) FILTER (WHERE kind = 'burst' AND took_ms > 3000), "
            "count(*) FILTER (WHERE kind = 'attrition' AND took_ms <= 3000), "
            "count(*) FILTER (WHERE kind IN ('burst', 'attrition') AND took_ms IS NULL) "
            "FROM death_detail WHERE before_loss"
        ).fetchall()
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
        ((start_ms, end_ms),) = con.execute("SELECT start_ms, end_ms FROM fights").fetchall()
        # Each boss actor we hit, and what the stream says it took: `amount` plus `absorbed`
        # over the rows that are not a second attribution.
        bosses = con.execute(
            "SELECT d.target_id, any_value(a.name), "
            "sum(coalesce(d.amount, 0) + coalesce(d.absorbed, 0)) "
            "FROM damage_done d JOIN actors a ON a.report_code = d.report_code "
            "AND a.fight_id = d.fight_id AND a.actor_id = d.target_id "
            "WHERE a.sub_type = 'Boss' AND d.subtracts IS NOT TRUE GROUP BY d.target_id"
        ).fetchall()
        enemy_deaths = con.execute("SELECT count(*) FROM enemy_deaths").fetchall()
        pets = con.execute("SELECT count(*) FROM actors WHERE pet_owner IS NOT NULL").fetchall()
        lives = con.execute(
            "SELECT count(*), min(arrival_ms) >= 0, max(arrival_ms) <= ?, "
            "max(arrival_ms) > 1000, count(*) FILTER (WHERE state_at_loss = 'killed' "
            "AND (death_ms IS NULL OR death_ms < arrival_ms)) FROM add_lives",
            [end_ms - start_ms],
        ).fetchall()
        states = {
            str(state)
            for (state,) in con.execute("SELECT DISTINCT state_at_loss FROM add_lives").fetchall()
        }
        difficulty = con.execute("SELECT difficulty FROM fights").fetchall()
        debuff_rows = con.execute("SELECT count(*) FROM debuffs").fetchall()
        egg_rows = con.execute("SELECT count(*) FROM eggs").fetchall()
    finally:
        con.close()
    page = write_night_page(tmp_path / "lab.duckdb", REPORT, None, tmp_path / "out")
    boss_page = write_boss_page(tmp_path / "lab.duckdb", 3492, None, tmp_path / "out")

    plain = store.entries("ours", REPORT, WIPE, "DamageTaken") or []
    plain_rows = sum(len(e.payload["reportData"]["report"]["events"]["data"]) for e in plain)
    pull = fetch_pull(ReplaySource(store, "ours"), REPORT, WIPE, rules=load_boss_rules())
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
    # The same assumption for the enemies' casts: the stream that places them holds the core's.
    assert summary.without_enemy_places == ()
    assert summary.without_cheat_deaths == ()
    assert summary.without_details == ()
    assert (enemy_casts > 0, apart) == (True, 0)
    # A cast is placed as it ends, whole or not at all.
    assert (placed > 0, half_placed, starts) == (True, 0, 0)
    assert sources.get("cast", 0) > 0
    assert sources.get("hit", 0) > 0
    assert unplaced == [(0,)]
    assert aura_players == [(20,)]
    # Every roster death the log lists is judged, and the canonical wipe, with its
    # twenty-odd deaths, is lost at exactly one of them.
    assert judged == roster_deaths
    assert losses == [(1,)]
    # data/lab/bosses/ulatek.toml holds no [wipe_call]: no death is a fall, and the
    # canonical wipe is lost at its fourth death. An entry for it changes these three.
    assert reasons == [("fourth_death",)]
    assert falls == [(0,)]
    assert rule == [(None, None)]
    # A fall reads positions by the view's rule; the live stream mixes every kind of row.
    assert read_positions == view_positions
    assert findings[0][0] > 0
    assert speeds == [(0, 0, 0)]
    html = page.path.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert "Pourquoi on wipe" in html
    assert tiling == [(True, True, 0)]
    # Lost at its fourth death, in a phase the encounter's list names.
    assert reached == [("lost", True, True, True)]
    boss_html = boss_page.path.read_text(encoding="utf-8")
    assert_self_contained(boss_html)
    assert "Le mur" in boss_html
    assert "Les adds" in boss_html and "Dégâts par cible et par phase" in boss_html
    # What killed, what came and what each player had left are explained, from the live log and
    # the lab's own files.
    # Booleans by name: a failed search of a whole page would print the page, real names too.
    found = {
        "a spell on the night page": 'data-tip="tip-spell-' in html,
        "a spell on the boss page": 'data-tip="tip-spell-' in boss_html,
        "a monster on the boss page": 'data-tip="tip-mob-' in boss_html,
        "a caster on the boss page": "Lancé par " in boss_html,
        "a defensive on the night page": 'data-tip="tip-own-' in html,
        "a defensive's base cooldown": "Recharge de base : " in html,
        "the sentences on the defensives": "Les phrases sur les défensifs" in html,
        # One pull may hold too few hits for a figure: the tooltip then says that it has none.
        "a defensive's reduction, or why it has none": "<br>Réduction" in html,
    }
    assert all(found.values()), found
    # The large streams are kept compressed, and nothing else is.
    pull_files = {path.name for path in (tmp_path / "raw" / "ours" / REPORT / str(WIPE)).iterdir()}
    assert {name for name in pull_files if name.endswith(".gz")} == {
        "AuraTable.json.gz", "Casts.json.gz", "DamageDonePlaces.json.gz", "DamageTaken.json.gz",
        "DamageTakenPositions.json.gz", "EnemyDebuffs.json.gz", "Healing.json.gz",
        "PlayerBuffs.json.gz", "PlayerDetails.json.gz",
    }
    assert not {name for name in pull_files if name.startswith("DamageDone.")}
    # A live answer kept as plain JSON, as the lab once kept it, is compressed byte for byte.
    casts = store.directory("ours", REPORT, WIPE) / "Casts.json.gz"
    held = gzip.decompress(casts.read_bytes())
    compress(uncompressed(casts))
    assert gzip.decompress(casts.read_bytes()) == held
    # Design section 13: the stream sums to Warcraft Logs' own figure on a target the tables
    # count whole, the boss. A player's total is never compared: the tables leave out part
    # of one add.
    window = {
        "code": REPORT, "fightId": WIPE, "startTime": float(start_ms), "endTime": float(end_ms)
    }
    client = build_client()
    assert bosses
    # Exact on purpose: the measurement matched to the unit (design section 13, wcl-api skill,
    # "What the damage-done stream sums to, and where the tables fall short"), so a drift of
    # one is a defect, not rounding.
    for target_id, name, streamed in bosses:
        table = table_total(client, window, int(target_id))
        assert streamed == table, f"{name} ({target_id}): stream {streamed}, table {table}"
    assert enemy_deaths[0][0] > 0
    assert pets[0][0] > 0
    # Every add arrives within its pull, and every one killed dies after it arrived. Some
    # arrival is past one second, which a column stored in seconds would not reach.
    ((count, from_start, within, in_ms, misdated),) = lives
    assert count > 0 and from_start and within and in_ms and misdated == 0
    assert "killed" in states and states <= STATES
    # The canonical wipe is a Heroic pull, which the egg entry does not list, so it is read
    # as a boss with no egg entry (`docs/plans/2026-12-22-lab-eggs-design.md` section 8).
    assert difficulty == [(4,)]
    assert load_boss_rules().readings_for(3492, 5) != ()
    assert load_boss_rules().readings_for(3492, 4) == ()
    assert debuff_rows == [(0,)]
    assert egg_rows == [(0,)]
    drawn = "Les œufs" in html
    assert not drawn
    # The lab's first night at the boss: what any boss has is measured, and nothing is judged.
    assert page.note_status is None
    measures = measures_in(page.measures)
    assert {"pull.best", "pull.loss", "death.first", "death.own_ready"} <= measures.keys()
    assert [key for key in measures if key.startswith(("eggs.", "doomscale."))] == []
    assert None not in measures["pull.loss"]["nights"] + measures["death.first"]["nights"]
    assert {measure["verdict"] for measure in measures.values()} == {None}
    first = "Les mesures de la soirée" in html
    assert first


@pytest.mark.e2e
def test_the_canonical_kill_reaches_its_end_and_draws_on_the_boss_page(tmp_path: Path) -> None:
    store = RawStore(tmp_path / "raw")
    outcome = provision_report(build_client(), store, REPORT, fight_ids=(KILL,), reserve=0.0)
    assert outcome.pulls == (KILL,)

    con = connect(tmp_path / "lab.duckdb")
    try:
        summary = load_report(con, store, "ours", REPORT)
        encounter = con.execute("SELECT encounter_id, kill FROM fights").fetchall()
        lives = con.execute(
            "SELECT count(*), count(*) FILTER (WHERE state_at_loss = 'after_loss') "
            "FROM add_lives"
        ).fetchall()
        reached = con.execute(
            "SELECT r.outcome, r.reach_ms = f.end_ms - f.start_ms "
            "FROM pull_reach r JOIN fights f USING (report_code, fight_id)"
        ).fetchall()
    finally:
        con.close()
    ((encounter_id, kill),) = encounter
    enemies = fetch_enemies(
        build_client(), store, tmp_path / "lab.duckdb", read_asked(store, REPORT, (KILL,)),
        reserve=0.0, sleep=time.sleep, say=lambda _: None, now=lambda: datetime.now(UTC),
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        [(asked, readings, strangers)] = con.execute(
            "SELECT (SELECT count(*) FROM enemy_buff_pulls), count(*), "
            "count(*) FILTER (WHERE a.actor_type IS DISTINCT FROM 'NPC') "
            "FROM enemy_positions p LEFT JOIN actors a USING (report_code, fight_id, actor_id)"
        ).fetchall()
        [(standing, placed)] = con.execute(
            "SELECT count(*), count(x) FROM enemy_places_at(60_000)"
        ).fetchall()
    finally:
        con.close()
    page = write_boss_page(tmp_path / "lab.duckdb", encounter_id, None, tmp_path / "out")

    assert summary.loaded == (KILL,)
    assert kill is True
    # Its places came with its damage, so the buffs on its enemies are all it was asked for.
    assert enemies.fetched == 1
    assert [summary.loaded for summary in enemies.summaries] == [(KILL,)]
    held = {path.name for path in store.directory("ours", REPORT, KILL).iterdir()}
    assert {"EnemyBuffs.json", "DamageDonePlaces.json.gz"} <= held
    assert "DamageDone.json.gz" not in held
    assert asked == 1 and readings > 0 and strangers == 0
    assert standing >= placed > 0
    # A kill reaches its end, whatever deaths came before it.
    assert reached == [("kill", True)]
    # Its adds are read at its end, so none can have arrived after a loss.
    ((count, after_loss),) = lives
    assert count > 0 and after_loss == 0
    html = page.path.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert "Le mur" in html


def strategy_drawn_from(con: Connection, report: str, fight_id: int, raid: Pull) -> dict[str, Any]:
    """A strategy one pull of ours keeps to: its first soak and its first bubble, each with the
    whole raid in a circle around its caster, its first raid cooldown, and the first press of a
    button only a strategy asks for. The names go from the base to a file of the test's own
    folder, and are never printed."""
    everyone = con.execute(
        "SELECT actor_id, name FROM players WHERE report_code = ? AND fight_id = ?",
        [report, fight_id],
    ).fetchall()

    def moment(name: str, spell: int, radius: float) -> dict[str, Any]:
        [(at_ms,)] = con.execute(
            "SELECT min(e.ts) - any_value(f.start_ms) FROM enemy_casts e "
            "JOIN fights f USING (report_code, fight_id) WHERE e.report_code = ? "
            "AND e.fight_id = ? AND e.ability_id = ? AND e.event_type = 'cast'",
            [report, fight_id, spell],
        ).fetchall()
        return {
            "name": name, "kind": "gather", "spell": spell, "at_s": at_ms / 1000, "from": "pull",
            "radius_yd": radius, "around_caster": True,
            "sides": [{"name": name, "at_yd": None, "expected": [[each] for _, each in everyone]}],
        }

    def reminder(actor_id: int, spell: int, at_ms: int) -> dict[str, Any]:
        return {
            "player": [dict(everyone)[actor_id]], "spell": spell, "at_s": at_ms / 1000,
            "from": "pull", "text": "COOLDOWN",
        }

    press = min(raid.presses, key=lambda each: each.at_ms)
    asked_alone = {each.ability_id for _, held in load_strat_buttons() for each in held}
    [other] = con.execute(
        "SELECT c.source_id, c.ability_id, c.ts - f.start_ms FROM casts c "
        "JOIN fights f USING (report_code, fight_id) JOIN players p ON "
        "p.report_code = c.report_code AND p.fight_id = c.fight_id AND p.actor_id = c.source_id "
        "WHERE c.report_code = ? AND c.fight_id = ? AND c.event_type = 'cast' "
        "AND c.ability_id IN (SELECT unnest(?)) AND c.ts >= f.start_ms ORDER BY c.ts LIMIT 1",
        [report, fight_id, sorted(asked_alone)],
    ).fetchall()
    return {
        "format": 1, "encounter": 3492, "difficulty": 5, "written": "2026-12-01",
        "moments": [moment("Soak", 1299010, 30), moment("Bulle", 1310763, 12)],
        "reminders": [reminder(press.player, press.ability_id, press.at_ms), reminder(*other)],
    }


def check_strategy_pages(database: Path, report: str, strategy: dict[str, Any], out: Path) -> None:
    """What `lab strat` and the night page say of a pull that kept to its strategy."""
    path = database.parent / "strats" / "3492-2026-12-01.json"
    path.parent.mkdir()
    path.write_text(json.dumps(strategy), encoding="utf-8")

    page = write_strat_page(database, report, None, None, out)

    assert_self_contained(page.path.read_text(encoding="utf-8"))
    soak, bubble = page.page.cards
    assert (soak.landed, bubble.landed, page.page.left_out) == (1, 1, ())
    [soaked], [sheltered] = soak.pulls, bubble.pulls
    # The blow counts the soak's players, and says who was out of the bubble with no place asked.
    assert soaked.shared is not None and soaked.shared > 0
    assert soaked.inside > 0 and sheltered.inside > 0
    assert Presence.UNKNOWN not in {fault.presence for fault in sheltered.faults}
    assert (page.page.total.on_time, page.page.total.pulls, page.page.unread) == (2, 2, ())
    # The raid cooldown's reminder is the plan the night page holds the pull to.
    night = write_night_page(database, report, None, out)
    held = night.plans[0].startswith("the night was held to the raid cooldowns of the strategy")
    worded = "Les rappels de la strat du 01/12/2026" in night.path.read_text(encoding="utf-8")
    assert held and worded


@pytest.mark.e2e
def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
    store = RawStore(tmp_path / "raw")
    outcome = provision_report(
        build_client(), store, MYTHIC_REPORT, fight_ids=(MYTHIC_PULL,), reserve=0.0
    )
    assert outcome.pulls == (MYTHIC_PULL,)

    con = connect(tmp_path / "lab.duckdb")
    try:
        summary = load_report(con, store, "ours", MYTHIC_REPORT)
        fight = con.execute("SELECT encounter_id, difficulty FROM fights").fetchall()
        debuff_abilities = {
            int(ability)
            for (ability,) in con.execute("SELECT DISTINCT ability_id FROM debuffs").fetchall()
        }
        carried = con.execute("SELECT count(*) FROM eggs WHERE carrier_id IS NOT NULL").fetchall()
        # A carried egg has an application; its carrier's name is never read into the test.
        unnamed = con.execute(
            "SELECT count(*) FROM egg_detail WHERE applied_ms IS NOT NULL AND carrier IS NULL"
        ).fetchall()
        series = {
            int(number)
            for (number,) in con.execute(
                "SELECT DISTINCT series FROM eggs WHERE carrier_id IS NOT NULL"
            ).fetchall()
        }
        outcomes = {
            str(value)
            for (value,) in con.execute("SELECT DISTINCT outcome FROM eggs").fetchall()
        }
        causes = {
            str(value)
            for (value,) in con.execute(
                "SELECT DISTINCT cause FROM eggs WHERE cause IS NOT NULL"
            ).fetchall()
        }
        [(start_ms,)] = con.execute("SELECT report_start_ms FROM fights").fetchall()
        listed = {
            ability.name for _, abilities in load_defensives().entries for ability in abilities
        }
        shares = [pair.share for pair in read_removed(con, MYTHIC_REPORT, start_ms, listed)]
        blows = read_fatal_blows(con, "side = 'ours'", ())
        # One pull kills too rarely for the page to measure an ability, so every one is asked for.
        asked = [
            death_key(phase_id, ability_id)
            for phase_id, ability_id in con.execute(
                "SELECT DISTINCT phase_id, ability_id FROM phase_deaths "
                "WHERE ability_id IS NOT NULL"
            ).fetchall()
        ]
        measures = read_night_measures(con, MYTHIC_REPORT, 3492, "Ula'tek", 5, asked)
        contacts = read_contacts(con, measures)
        # One pull is under the three an ability needs, so its peak is asked for too.
        peaks = read_peaks(
            con, measures, load_defensives(), [peak_key(each) for each in measures.abilities],
            given_back_seconds=load_raid_cooldowns_given_back(),
        )
        raid_cooldowns = load_raid_cooldowns(
            load_externals(), load_throughput_cooldowns(), load_roles()
        )
        [[raid], _] = read_pulls(con, measures, (), raid_cooldowns)
        strategy = strategy_drawn_from(con, MYTHIC_REPORT, MYTHIC_PULL, raid)
        cooldowns = read_cooldowns(con, measures, raid_cooldowns, read_phases(con, 3492, 5))
        timeline = read_timeline(con, measures, cooldowns, load_defensives())
        roster = read_rosters(con, measures)[MYTHIC_REPORT, MYTHIC_PULL]
        read = read_night(
            con, MYTHIC_REPORT, BossPulls(3492, "Ula'tek", 1), load_boss_rules()
        ).mechanics
        [doomscale] = [each.facts for each in read if each.mechanic == DOOMSCALE.name]
        [(placed,)] = con.execute(
            "SELECT count(*) FROM damage_taken t JOIN players p "
            "ON p.report_code = t.report_code AND p.fight_id = t.fight_id "
            "AND p.actor_id = t.target_id "
            "WHERE t.resource_actor = 2 AND t.x IS NOT NULL AND t.y IS NOT NULL"
        ).fetchall()
        [(counted,)] = con.execute(
            "SELECT count(*) FROM death_kinds WHERE before_loss"
        ).fetchall()
        left = [float(share) for (share,) in con.execute(BALANCE_QUERY).fetchall()]
        [hurt] = read_totals(con, 3492, 5)
        lives_at_openings = con.execute(
            "SELECT phase_id, life_left, off_by, readable FROM phase_life ORDER BY phase_id"
        ).fetchall()
        # The page of the damage dealer with the lowest actor id; the test never prints them.
        [(name, server)] = con.execute(
            "SELECT name, server FROM players WHERE role = 'damage' ORDER BY actor_id LIMIT 1"
        ).fetchall()
        raiders = [
            str(other) for (other,) in con.execute(
                "SELECT name FROM players WHERE name <> ?", [name]
            ).fetchall()
        ]
        tallies = con.execute(
            "SELECT version, buff_from_before, buff_orphans, buff_closed_at_end, "
            "debuff_orphans, debuff_closed_at_end, debuff_unresolved "
            "FROM upkeep_pulls"
        ).fetchall()
        # A band of either table lies within its pull and never ends before it starts.
        buff_bands = con.execute(
            "SELECT count(*), count(*) FILTER (WHERE b.end_ms < b.start_ms "
            "OR b.start_ms < f.start_ms OR b.end_ms > f.end_ms) "
            "FROM buff_bands b JOIN fights f USING (report_code, fight_id)"
        ).fetchall()
        debuff_bands = con.execute(
            "SELECT count(*), count(*) FILTER (WHERE b.end_ms < b.start_ms "
            "OR b.start_ms < f.start_ms OR b.end_ms > f.end_ms) "
            "FROM enemy_debuff_bands b JOIN fights f USING (report_code, fight_id)"
        ).fetchall()
    finally:
        con.close()
    source = note_path(tmp_path / "notes", MYTHIC_REPORT, 3492)
    source.parent.mkdir()
    source.write_text(
        'status = "draft"\nheadline = "On tient en P1"\n'
        'summary = "Perdu à {pull.loss}, {eggs.lost.1} de la première série perdus."\n',
        encoding="utf-8",
    )
    page = write_night_page(tmp_path / "lab.duckdb", MYTHIC_REPORT, None, tmp_path / "out")
    html = page.path.read_text(encoding="utf-8")

    assert summary.loaded == (MYTHIC_PULL,)
    assert fight == [(3492, 5)]
    # The pull the pairing was measured on (wcl-api skill, "The buff stream and the enemy-debuff
    # stream on a 20-player pull", 2026-12-25): 50,739 rows of buffs pair into 12,335 bands,
    # 346 of them on before the pull and 72 closed at its end, 208 removals dropped. Its debuffs
    # on enemies give 3,143 bands, 468 closed at its end, with 77 removals dropped. Exact on
    # purpose: a log does not change, so a drift of one is the pairing's.
    assert summary.without_upkeep == ()
    assert tallies == [(UPKEEP_VERSION, 346, 208, 72, 77, 468, 0)]
    assert buff_bands == [(12_335, 0)]
    assert debuff_bands == [(3_143, 0)]
    # Only the abilities the eggs' table names come back: the filter works on the server.
    [egg_rule] = [
        reading.rule
        for reading in load_boss_rules().readings_for(3492, 5)
        if reading.mechanic is EGGS
    ]
    assert isinstance(egg_rule, EggRule)
    assert debuff_abilities <= {egg_rule.shell, egg_rule.hatch, *egg_rule.causes}
    assert {egg_rule.shell, egg_rule.hatch} <= debuff_abilities
    assert carried[0][0] > 0
    assert unnamed == [(0,)]
    # The pull went through both Stage One series.
    assert {1, 2} <= series
    assert outcomes <= {str(value) for value in EggOutcome}
    assert causes <= {str(value) for value in EggCause}
    # Read as booleans, so that a failure prints no page, and no name with it.
    drawn, planned = "Les œufs de la P1" in html, "Porteurs du plan" in html
    assert drawn and planned
    # The night page's third view: its tab, the pull's own pane, the raid's presses of the pull
    # as the page's reading of the pulls holds them, and one dot of the night for each card.
    tab = 'href="#la-frise"' in html and '<div id="la-frise">' in html
    pane = f'data-pane="f{MYTHIC_PULL}"' in html
    assert tab and pane
    assert timeline is not None
    assert Counter(
        (button.player, button.ability_id, shown.at_ms)
        for button in timeline.raid for shown in button.shown.get(MYTHIC_PULL, ())
    ) == Counter((press.player, press.ability_id, press.at_ms) for press in raid.presses)
    cards = re.findall(r'<article class="mort card" id="(mort-[^"]+)"', html)
    dots = re.findall(r'<a href="#(mort-[^"]+)" draggable="false" class="fr-dot', html)
    assert cards and sorted(dots) == sorted(cards)
    # The raider's page: their buffs were read, the kills are missing, and no one else is named.
    theirs = write_player_page(
        tmp_path / "lab.duckdb", f"{name}-{server}", None, None, tmp_path / "out"
    )
    theirs_html = theirs.path.read_text(encoding="utf-8")
    assert_self_contained(theirs_html)
    others_named = any(re.search(rf"\b{re.escape(other)}\b", theirs_html) for other in raiders)
    assert not others_named
    written = json.loads(theirs.measures.read_text(encoding="utf-8"))
    received = [night["received"] for night in written["nights"]]
    assert written["footing"] == "no_kill"
    assert len(received) == 1 and received[0] is not None
    measured = {each["key"]: each for each in written["measures"]}
    # The pull reached Stage Two: both phases are drawn, and neither rate is empty.
    for key in ("player.damage.1", "player.damage.2"):
        [rate] = measured[key]["nights"]
        assert rate not in (None, "0,0 k") and measured[key]["peers"] is None
    # Their cycle: spells pressed, a silence, and something kept up on the boss and on themself.
    for kind in ("casts", "silent", "own", "on.257758"):
        figures = [
            each["nights"][0] for key, each in measured.items()
            if key.startswith(f"player.{kind}")
        ]
        assert any(figure not in (None, "0,0", "0,0 %") for figure in figures), kind
    # Their survival: read beside the rest of their role in the one pull, with no kill, and at
    # least one of their own defensives pressed before they died or the pull was lost.
    deaths = measured["player.deaths"]
    assert deaths["nights"][0] is not None
    assert deaths["raid"] is not None and deaths["kills"] is None
    defensives = [
        each["nights"][0] for key, each in measured.items()
        if key.startswith("player.defensive.")
    ]
    assert any(figure not in (None, "0,0") for figure in defensives)
    # How they move: the log places them often enough to say what their silence was spent on, and
    # with no kill nobody can be said to move more than the others.
    halves = [measured[f"player.silent.{way}"]["nights"][0] for way in ("running", "standing")]
    assert None not in halves
    assert "où tu bouges plus que les autres" in theirs_html
    # What the page opens on: a first night has its judged measures and no verdict, and a note
    # drafted from the figures it holds is taken.
    ways = {key: each["better"] for key, each in measured.items() if each["better"]}
    assert ways["player.damage.1"] == "higher" and ways["player.deaths"] == "lower"
    assert not any(each["verdict"] for each in measured.values())
    assert theirs.note_status is None
    theirs.note.parent.mkdir(parents=True)
    theirs.note.write_text(
        'status = "draft"\nheadline = "Une ouverture"\n'
        'summary = "{player.damage.1} en P1, {player.deaths:raid} chez les autres."\n',
        encoding="utf-8",
    )
    noted = write_player_page(
        tmp_path / "lab.duckdb", f"{name}-{server}", None, None, tmp_path / "out"
    )
    assert noted.note_status is NoteStatus.DRAFT
    assert "<h1>Une ouverture</h1>" in noted.path.read_text(encoding="utf-8")
    # One pull is too short for a figure, but the live log gives what one is made of: hits with
    # a defensive up beside hits with none, and the overkill of the blows that killed.
    assert shares and all(share < 1 for share in shares)
    assert blows and all(0 < blow.overkill <= blow.size for blow in blows)
    # Blight Vein strikes most of the raid at once past three and a half minutes, before this
    # pull is lost: the log's auras say who had a defensive up, and its casts who had one left.
    [vein] = [each for each in peaks.abilities if each.ability.ability_id == BLIGHT_VEIN]
    [peak] = vein.peaks
    states = [each.state for each in peak.players]
    assert 210_000 < peak.at_ms < 225_000
    assert len(states) >= 10 and {Readiness.ACTIVE, Readiness.READY, Readiness.USED} <= set(states)
    assert vein.night.shields is not None and vein.night.hurt is not None
    # Its raid cooldowns up to the loss, those of players who do not heal among them.
    named = {
        ability.ability_id: ability.name
        for _, abilities in raid_cooldowns.entries for ability in abilities
    }
    assert Counter(named[press.ability_id] for press in raid.presses) == {
        "Anti-Magic Zone": 2, "Apotheosis": 3, "Ascendance": 1, "Convoke the Spirits": 3,
        "Darkness": 1, "Divine Hymn": 3, "Rallying Cry": 2, "Spirit Link Totem": 2,
        "Tranquility": 1,
    }
    # One report has no kill beside it, so the moment is the test's own: from 3:14 to 3:41, where
    # the kills near us answer Blight Vein's peak.
    pressed = {(press.player, press.ability_id) for press in raid.presses}
    assert Counter(
        state_of(raid, Moment(Stage(2), 20_000, 47_000), player, ability)
        for player, abilities in raid.held.items() for ability in abilities
        if (player, ability.ability_id) in pressed
    ) == {State.PRESSED: 9, State.RECHARGING: 3, State.READY: 1}
    asked_of = html.split('id="cooldowns-raid"')[1].split("</section>")[0]
    assert "Aucun kill de référence" in asked_of
    assert [key for key in measures_in(page.measures) if key.startswith("covered")] == []
    # A plan named after this night, written from its own presses, each a line of its player's: the
    # page reads them back, all on time, none being too close to the loss to be told. One pull is
    # under the five a habit needs, so the lab's own draft has no line. The names stay in the files.
    drafted = write_plan_draft(tmp_path / "lab.duckdb", MYTHIC_REPORT, None)
    assert (drafted.lines, drafted.left_out) == (0, len(raid.presses))
    drafted.path.write_text('status = "draft"\n' + "".join(
        f'[[line]]\nphase = {stage.phase_id}\nat = "{clock(press.at_ms)}"\n'
        f"player = {json.dumps(roster[press.player].label, ensure_ascii=False)}\n"
        f'cooldown = "{named[press.ability_id]}"\n'
        for stage, stretch in raid.stretches.items() for press in stretch.presses
    ), encoding="utf-8")
    planned_page = write_night_page(tmp_path / "lab.duckdb", MYTHIC_REPORT, None, tmp_path / "out")
    planned_html = planned_page.path.read_text(encoding="utf-8")
    assert_self_contained(planned_html)
    card = planned_html.split('id="raid-plan-suivant"')[1].split("</table>")[0]
    counted_lines = re.findall(r"(\d+)(?:</span>)? <small>sur (\d+)</small>", card)
    assert Counter(counted_lines) == {("1", "1"): len(raid.presses)}
    assert len(planned_page.plans) == 1 and 'id="raid-plan"' not in planned_html

    # Four Doomscale eggs, one per corner: three were taken before those left on the ground
    # hatched, and the fourth hatched with one player beside it. The pull was lost a second later,
    # before any was delivered.
    [saw] = doomscale.pulls
    assert Counter(egg.fate for egg in saw.eggs) == {
        Fate.DELIVERED: 2, Fate.CARRIER_DIED: 1, Fate.HATCHED: 1
    }
    assert {egg.corner for egg in saw.eggs} == {corner.name for corner in doomscale.rule.corners}
    assert [len(egg.beside or ()) for egg in saw.eggs if egg.fate is Fate.HATCHED] == [1]
    assert all(egg.player in saw.names for egg in saw.eggs if egg.player is not None)
    assert (saw.taken, saw.delivered, doomscale.saw_the_hatch(saw)) == (3, 0, True)
    section, ended_late = 'id="doomscale"' in html, html.count("après la perte</small>")
    assert section and ended_late == 3
    # Each ability that killed has hit before, in its phase, and hits on players carry the place
    # the maps are drawn from. No kill of another guild is loaded here, so nothing is marked.
    unhit = [
        each.ability.key for each in contacts.abilities
        if not (each.ours.contacts and each.ours.deaths)
    ]
    assert contacts.abilities and unhit == []
    # The log gives a player's health on the hits that kill, so every one says what it took and
    # whether the player was hurt before it.
    unread = [
        each.ability.key for each in contacts.abilities for pair in each.tolls
        if pair.ours.taken is None or pair.ours.hurt is None
    ]
    assert all(each.tolls for each in contacts.abilities) and unread == []
    # A boss hurts the raid before it kills: each one says what came before it, by its name.
    silent = [
        each.ability.key for each in contacts.abilities
        if each.before is None or not each.before.ours or not each.before.abilities
        or not all(earlier.name for earlier in each.before.abilities)
    ]
    assert silent == []
    assert placed > 0
    assert contacts.kills == 0 and not any(each.is_marked for each in contacts.abilities)
    touched = "Trop touchés, ou pas assez solides ?" in html
    assert touched
    # Each counted death has its card, and the log's life, healing and hits come back to nought at
    # the death. Not at every one: a maximum life that changes on the way moves the sum.
    assert html.count('<article class="mort card"') == counted > 0
    assert left and abs(median(left)) <= 0.05
    # One pull says nothing of the boss's life, since it would be its own check: the page says that
    # it lacks some. Counted three times over, its hits give the life every pull we hold of this
    # boss agrees on, 1,673 million (design 2026-12-24-lab-boss-life-design.md section 3.2).
    lacking = "Trop peu de pulls pour lire la vie du boss" in html
    assert lacking and full_lives([hurt]) == {}
    assert full_lives([hurt] * 3) == {20: pytest.approx(1_673_000_000, rel=0.01)}
    # The view that `lab query` reads says so too: the phases that opened, and no life at them.
    assert lives_at_openings[:2] == [(1, None, None, False), (2, None, None, False)]
    # The page opens on the note, its figures the eggs' own as the measures file writes them.
    assert page.note_status is NoteStatus.DRAFT
    [lost] = measures_in(page.measures)["eggs.lost.1"]["nights"]
    opened, marked = "<h1>On tient en P1</h1>" in html, "Proposition, à valider" in html
    written = f">{lost}</span> de la première série perdus" in html
    assert opened and marked and written
    check_strategy_pages(tmp_path / "lab.duckdb", MYTHIC_REPORT, strategy, tmp_path / "strat")

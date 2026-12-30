# ABOUTME: Reads the Doomscale eggs of our pulls and of the kills near them, and judges each.
# ABOUTME: Everything comes from the lab's own tables; no player of another guild is named.

from collections import defaultdict
from collections.abc import Callable, Sequence
from operator import itemgetter
from typing import Any

from wowperf.lab.measures import PullKey
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull, DoomscaleRows
from wowperf.lab.mechanics.doomscale.judge import PullLog, Standing, hatch_of, judge_eggs
from wowperf.lab.mechanics.doomscale.rules import DoomscaleRule
from wowperf.storage.database import Connection, records

ByPull = dict[PullKey, dict[int, list[Any]]]
"""What each pull holds under an id: moments, or places."""


def _by_pull(rows: Sequence[dict[str, Any]], value: Callable[[dict[str, Any]], Any]) -> ByPull:
    """Each row's `value`, grouped by its pull and by its id, in the order the rows come."""
    found: ByPull = defaultdict(lambda: defaultdict(list))
    for row in rows:
        found[row["report_code"], row["fight_id"]][row["id"]].append(value(row))
    return found


def _standing(row: dict[str, Any]) -> Standing:
    return Standing(row["at_ms"], row["x"], row["y"])


def read_doomscale(
    con: Connection, rule: DoomscaleRule, scope_sql: str, scope: Sequence[object]
) -> DoomscaleRows:
    """The eggs of every pull `scope_sql` keeps, each judged. Positions are read only where a
    rule asks for them: the struck players' around their carry, and everyone's in our pulls
    where an egg hatched, while the eggs were there."""
    seen = (
        "seen AS (SELECT f.report_code, f.fight_id, f.side, f.start_ms, f.end_ms, "
        "min(a.arrival_ms) AS appeared_ms "
        f"FROM (SELECT * FROM fights WHERE {scope_sql}) f "
        "JOIN add_lives a USING (report_code, fight_id) WHERE a.game_id = ? GROUP BY ALL)"
    )
    asked = [*scope, rule.egg]
    pulls = records(
        con,
        f"WITH {seen} SELECT s.*, r.outcome, r.reach_ms FROM seen s "
        "JOIN pull_reach r USING (report_code, fight_id) ORDER BY s.report_code, s.start_ms",
        asked,
    )
    adds = _by_pull(records(
        con,
        f"WITH {seen} SELECT report_code, fight_id, a.game_id AS id, a.arrival_ms AS at_ms "
        "FROM seen JOIN add_lives a USING (report_code, fight_id) "
        "WHERE a.game_id IN (?, ?, ?)",
        [*asked, rule.egg, rule.weakened, rule.ravenous],
    ), itemgetter("at_ms"))
    strikes = _by_pull(records(
        con,
        f"WITH {seen} SELECT report_code, fight_id, d.target_id AS id, "
        "d.ts - s.start_ms AS at_ms FROM seen s "
        "JOIN damage_taken d USING (report_code, fight_id) WHERE d.ability_id = ?",
        [*asked, rule.shell],
    ), itemgetter("at_ms"))
    deaths = _by_pull(records(
        con,
        f"WITH {seen} SELECT report_code, fight_id, d.target_id AS id, "
        "d.ts - s.start_ms AS at_ms FROM seen s JOIN deaths d USING (report_code, fight_id)",
        asked,
    ), itemgetter("at_ms"))
    pickups = _by_pull(records(
        con,
        f"""
WITH {seen}, struck AS (
  SELECT report_code, fight_id, d.target_id AS actor_id, s.start_ms,
         min(d.ts) - ? AS from_ts, max(d.ts) + ? AS to_ts
  FROM seen s JOIN damage_taken d USING (report_code, fight_id)
  WHERE d.ability_id = ? GROUP BY ALL
)
SELECT report_code, fight_id, p.actor_id AS id, p.ts - s.start_ms AS at_ms,
       p.x / 100.0 AS x, p.y / 100.0 AS y
FROM struck s JOIN positions p USING (report_code, fight_id, actor_id)
WHERE p.ts BETWEEN s.from_ts AND s.to_ts ORDER BY p.ts, x, y
""",
        [*asked, rule.corner_before_ms, rule.corner_after_ms, rule.shell],
    ), _standing)
    roster = _by_pull(records(
        con,
        f"""
WITH {seen}, hatched AS (
  SELECT report_code, fight_id, s.start_ms, s.appeared_ms, max(a.arrival_ms) AS last_ms
  FROM seen s JOIN add_lives a USING (report_code, fight_id)
  WHERE s.side = 'ours' AND a.game_id = ? GROUP BY ALL
)
SELECT report_code, fight_id, p.actor_id AS id, p.ts - h.start_ms AS at_ms,
       p.x / 100.0 AS x, p.y / 100.0 AS y
FROM hatched h JOIN players w USING (report_code, fight_id)
JOIN positions p USING (report_code, fight_id, actor_id)
WHERE p.ts - h.start_ms BETWEEN h.appeared_ms AND h.last_ms ORDER BY p.ts, x, y
""",
        [*asked, rule.ravenous],
    ), _standing)
    # A name is read on our side alone: the page never names another guild's player, and this
    # reader never holds one.
    players: dict[PullKey, list[dict[str, Any]]] = defaultdict(list)
    for row in records(
        con,
        f"WITH {seen} SELECT report_code, fight_id, w.actor_id, w.role, "
        "CASE WHEN s.side = 'ours' THEN w.name END AS name "
        "FROM seen s JOIN players w USING (report_code, fight_id)",
        asked,
    ):
        players[row["report_code"], row["fight_id"]].append(row)
    found = []
    for pull in pulls:
        key = (pull["report_code"], pull["fight_id"])
        appeared = adds[key][rule.egg]
        log = PullLog(
            end_ms=pull["end_ms"] - pull["start_ms"], eggs=appeared,
            weakened=adds[key][rule.weakened], ravenous=adds[key][rule.ravenous],
            strikes=strikes[key], deaths=deaths[key], pickups=pickups[key], roster=roster[key],
        )
        found.append(
            DoomscalePull(
                report_code=key[0], fight_id=key[1], is_ours=pull["side"] == "ours",
                outcome=pull["outcome"], reach_ms=pull["reach_ms"],
                hatch_ms=hatch_of(rule, appeared), eggs=judge_eggs(rule, log),
                roles={row["actor_id"]: row["role"] for row in players[key]},
                names={
                    row["actor_id"]: row["name"] for row in players[key] if row["name"]
                },
            )
        )
    return DoomscaleRows(rule=rule, pulls=tuple(found))

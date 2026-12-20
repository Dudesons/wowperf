# ABOUTME: The lab's tested views: the stored judgements counted and joined, never re-judged.
# ABOUTME: Pulls, deaths, killers and defensives cut at the loss; reach, phases, players by night.

VIEWS: dict[str, str] = {
    # One row per pull: its length, its roster deaths, those counted before the
    # loss, the loss's moment into the pull where it was lost, and why it was lost
    # there: its fourth death, or the wipe call before it.
    "wipe_summary": """
SELECT f.report_code, f.fight_id, f.side, f.encounter_id, f.boss_name, f.difficulty, f.kill,
       f.boss_percentage, f.start_ms, f.end_ms, f.end_ms - f.start_ms AS duration_ms,
       count(d.actor_id) AS roster_deaths,
       count(d.actor_id) FILTER (WHERE d.before_loss) AS deaths_before_loss,
       max(d.ts) FILTER (WHERE d.is_loss) - f.start_ms AS lost_at_ms,
       max(d.loss_reason) FILTER (WHERE d.is_loss) AS loss_reason
FROM fights f
LEFT JOIN death_kinds d ON d.report_code = f.report_code AND d.fight_id = f.fight_id
GROUP BY f.report_code, f.fight_id, f.side, f.encounter_id, f.boss_name, f.difficulty,
         f.kill, f.boss_percentage, f.start_ms, f.end_ms
""",
    # Every roster death with its player, its killing ability's name and its moment.
    "death_detail": """
SELECT d.report_code, d.fight_id, f.side, f.encounter_id, f.difficulty, d.actor_id,
       p.name, p.server, p.class_name, p.role, d.death_order, d.ts, d.ts - f.start_ms AS at_ms,
       d.before_loss, d.is_loss, d.kind, d.killing_ability_id, a.name AS ability_name,
       d.max_hit_points, d.killing_hit, d.window_damage
FROM death_kinds d
JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
LEFT JOIN players p
  ON p.report_code = d.report_code AND p.fight_id = d.fight_id AND p.actor_id = d.actor_id
LEFT JOIN abilities a
  ON a.report_code = d.report_code AND a.ability_id = d.killing_ability_id
""",
    # What killed, before each pull's loss, by kind. A fall names no ability, so falls
    # are counted in the row whose ability is NULL, beside any other unnamed death.
    "killing_abilities": """
SELECT report_code, side, encounter_id, difficulty, killing_ability_id, ability_name,
       count(*) AS deaths,
       count(*) FILTER (WHERE kind = 'scripted') AS scripted,
       count(*) FILTER (WHERE kind = 'one_shot') AS one_shot,
       count(*) FILTER (WHERE kind = 'burst') AS burst,
       count(*) FILTER (WHERE kind = 'attrition') AS attrition,
       count(*) FILTER (WHERE kind = 'fall') AS fall,
       count(*) FILTER (WHERE kind = 'unjudged') AS unjudged
FROM death_detail
WHERE before_loss
GROUP BY report_code, side, encounter_id, difficulty, killing_ability_id, ability_name
""",
    # Each saving tool's states over the deaths before each loss, keyed by the dying
    # player's name and server: an actor id holds within one report only. An external
    # is also keyed by its owner, the teammate who held it; own and consumable rows
    # have no owner and pool as before.
    "pooled_defensives": """
SELECT x.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server, x.grp,
       x.owner_id, x.ability_id, x.name AS ability_name,
       count(*) AS deaths,
       count(*) FILTER (WHERE x.state = 'ready') AS ready,
       count(*) FILTER (WHERE x.state = 'held') AS held,
       count(*) FILTER (WHERE x.state = 'faded') AS faded,
       count(*) FILTER (WHERE x.state = 'pressed') AS pressed,
       count(*) FILTER (WHERE x.state = 'cooldown') AS cooldown,
       count(*) FILTER (WHERE x.state = 'unjudged') AS unjudged,
       count(*) FILTER (WHERE x.state = 'unseen') AS unseen
FROM death_defensives x
JOIN death_kinds d
  ON d.report_code = x.report_code AND d.fight_id = x.fight_id
 AND d.actor_id = x.actor_id AND d.ts = x.ts
JOIN fights f ON f.report_code = x.report_code AND f.fight_id = x.fight_id
LEFT JOIN players p
  ON p.report_code = x.report_code AND p.fight_id = x.fight_id AND p.actor_id = x.actor_id
WHERE d.before_loss
GROUP BY x.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server, x.grp,
         x.owner_id, x.ability_id, x.name
""",
    # One row per pull for the comparison of nights: its summary, how far it got and the
    # phase it was in then (`pull_reach`), and the death it was lost at, where it was lost.
    "boss_pulls": """
SELECT w.report_code, w.fight_id, w.side, w.encounter_id, w.boss_name, w.difficulty, w.kill,
       w.boss_percentage, w.start_ms, w.end_ms, w.deaths_before_loss, w.loss_reason,
       f.report_start_ms, f.last_phase, r.outcome, r.reach_ms, r.phase_id, r.phase_name,
       r.since_phase_ms, l.kind AS loss_kind, l.ability_name AS loss_ability
FROM wipe_summary w
JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id
JOIN pull_reach r ON r.report_code = w.report_code AND r.fight_id = w.fight_id
LEFT JOIN death_detail l
  ON l.report_code = w.report_code AND l.fight_id = w.fight_id AND l.is_loss
""",
    # When each phase first opened in each pull, from the pull's start. The boss page draws
    # a phase's rule at the median of these over the pulls that reached the phase.
    "phase_openings": """
SELECT w.report_code, w.fight_id, f.side, f.encounter_id, f.difficulty, w.phase_id,
       min(w.name) AS name, min(w.start_ms) - f.start_ms AS opened_at_ms
FROM phase_windows w
JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id
GROUP BY w.report_code, w.fight_id, f.side, f.encounter_id, f.difficulty, w.phase_id,
         f.start_ms
""",
    # Every death counted up to its pull's loss, with the player's name and server, which
    # key a player across reports, and whether one of their own defensives was ready and
    # unpressed at it: the death card's state, judged at load and only read here.
    "counted_deaths": """
SELECT d.report_code, d.fight_id, d.side, d.encounter_id, d.difficulty, d.actor_id, d.name,
       d.server, d.role, d.death_order, d.at_ms, d.kind, d.killing_ability_id, d.ability_name,
       EXISTS (
         SELECT 1 FROM death_defensives x
         WHERE x.report_code = d.report_code AND x.fight_id = d.fight_id
           AND x.actor_id = d.actor_id AND x.ts = d.ts
           AND x.grp = 'own' AND x.state = 'ready'
       ) AS own_ready
FROM death_detail d
WHERE d.before_loss
""",
    # The pulls each player played in each report, keyed by name and server, since an
    # actor id holds within one report only, with the role of their latest pull whose spec
    # the log gave: `arg_max` passes over a NULL role (DuckDB 2.0.1, 2026-12-20).
    "player_pulls": """
SELECT p.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server,
       count(*) AS pulls, arg_max(p.role, f.start_ms) AS role
FROM players p
JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id
GROUP BY p.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server
""",
}

# ABOUTME: The lab's tested views: the stored judgements counted and joined, never re-judged.
# ABOUTME: Deaths, killers, defensives, adds, damage and eggs at the loss; reach, phases, players.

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
    # Each add's life as the load judged it (`lab/adds.py`), with its pull and its name.
    "boss_adds": """
SELECT l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.actor_id, l.game_id,
       a.name, l.instance, l.arrival_ms, l.death_ms, l.wave, l.state_at_loss
FROM add_lives l
JOIN fights f ON f.report_code = l.report_code AND f.fight_id = l.fight_id
JOIN actors a
  ON a.report_code = l.report_code AND a.fight_id = l.fight_id AND a.actor_id = l.actor_id
""",
    # The time each pull spent in each phase up to its loss, or its end on a kill or a
    # reset: each window clipped at that moment. The reach no window covers is a row of its
    # own with no phase, as a whole pull is on a boss that names none.
    "phase_time": """
WITH reached AS (
  SELECT f.report_code, f.fight_id, f.side, f.encounter_id, f.difficulty, r.reach_ms,
         f.start_ms + r.reach_ms AS cut_ms
  FROM fights f
  JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
),
windowed AS (
  SELECT c.report_code, c.fight_id, w.phase_id, min(w.name) AS phase_name,
         sum(greatest(least(w.end_ms, c.cut_ms) - w.start_ms, 0)) AS spent_ms
  FROM phase_windows w
  JOIN reached c ON c.report_code = w.report_code AND c.fight_id = w.fight_id
  GROUP BY c.report_code, c.fight_id, w.phase_id
)
SELECT c.report_code, c.fight_id, c.side, c.encounter_id, c.difficulty, w.phase_id,
       w.phase_name, w.spent_ms
FROM reached c
JOIN windowed w ON w.report_code = c.report_code AND w.fight_id = c.fight_id
WHERE w.spent_ms > 0
UNION ALL
SELECT c.report_code, c.fight_id, c.side, c.encounter_id, c.difficulty, NULL, NULL,
       c.reach_ms - coalesce(sum(w.spent_ms), 0)
FROM reached c
LEFT JOIN windowed w ON w.report_code = c.report_code AND w.fight_id = c.fight_id
GROUP BY c.report_code, c.fight_id, c.side, c.encounter_id, c.difficulty, c.reach_ms
HAVING c.reach_ms - coalesce(sum(w.spent_ms), 0) > 0
""",
    # Our damage to each enemy type in each phase of each pull, up to its loss: `amount` plus
    # `absorbed`, over the rows that are not a second attribution (wcl-api skill, "What the
    # damage-done stream sums to"). A hit is in the phase of the latest window opened at or
    # before it, the rule `domain/phase_windows.phase_at` reads; with no window, in none.
    "target_damage": """
WITH hits AS (
  SELECT d.report_code, d.fight_id, d.ts, d.target_id,
         coalesce(d.amount, 0) + coalesce(d.absorbed, 0) AS damage
  FROM damage_done d
  WHERE d.subtracts IS NOT TRUE
),
phased AS (
  SELECT h.report_code, h.fight_id, h.ts, h.target_id, h.damage, w.phase_id
  FROM hits h
  ASOF LEFT JOIN phase_windows w
    ON w.report_code = h.report_code AND w.fight_id = h.fight_id AND h.ts >= w.start_ms
)
SELECT p.report_code, p.fight_id, f.side, f.encounter_id, f.difficulty, p.phase_id,
       a.game_id, any_value(a.name) AS name,
       coalesce(bool_or(a.sub_type = 'Boss'), false) AS is_boss,
       sum(p.damage) AS damage
FROM phased p
JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id
JOIN pull_reach r ON r.report_code = p.report_code AND r.fight_id = p.fight_id
JOIN actors a
  ON a.report_code = p.report_code AND a.fight_id = p.fight_id AND a.actor_id = p.target_id
WHERE a.actor_type = 'NPC' AND p.ts <= f.start_ms + r.reach_ms
GROUP BY p.report_code, p.fight_id, f.side, f.encounter_id, f.difficulty, p.phase_id,
         a.game_id
""",
    # Each player's damage to each enemy type in each phase, over each report's pulls, each
    # cut at its loss, as Warcraft Logs attributes it: their own hits and their pets',
    # folded by `pet_owner`, plus the support they gave, less the support given them or
    # their pets. A hit on a friendly target counts for no one. Keyed by name and server.
    "player_damage": """
WITH credited AS (
  SELECT d.report_code, d.fight_id, d.ts, d.target_id, d.source_id AS actor_id,
         coalesce(d.amount, 0) + coalesce(d.absorbed, 0) AS damage
  FROM damage_done d
  UNION ALL
  SELECT d.report_code, d.fight_id, d.ts, d.target_id, d.support_id,
         -(coalesce(d.amount, 0) + coalesce(d.absorbed, 0))
  FROM damage_done d
  WHERE d.subtracts IS TRUE
),
owned AS (
  SELECT c.report_code, c.fight_id, c.ts, c.target_id,
         coalesce(o.pet_owner, c.actor_id) AS actor_id, c.damage
  FROM credited c
  LEFT JOIN actors o
    ON o.report_code = c.report_code AND o.fight_id = c.fight_id AND o.actor_id = c.actor_id
),
phased AS (
  SELECT o.report_code, o.fight_id, o.ts, o.target_id, o.actor_id, o.damage, w.phase_id
  FROM owned o
  ASOF LEFT JOIN phase_windows w
    ON w.report_code = o.report_code AND w.fight_id = o.fight_id AND o.ts >= w.start_ms
)
SELECT p.report_code, f.side, f.encounter_id, f.difficulty, pl.name, pl.server, p.phase_id,
       t.game_id, coalesce(bool_or(t.sub_type = 'Boss'), false) AS is_boss,
       sum(p.damage) AS damage
FROM phased p
JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id
JOIN pull_reach r ON r.report_code = p.report_code AND r.fight_id = p.fight_id
JOIN actors t
  ON t.report_code = p.report_code AND t.fight_id = p.fight_id AND t.actor_id = p.target_id
JOIN players pl
  ON pl.report_code = p.report_code AND pl.fight_id = p.fight_id AND pl.actor_id = p.actor_id
WHERE t.actor_type = 'NPC' AND p.ts <= f.start_ms + r.reach_ms
GROUP BY p.report_code, f.side, f.encounter_id, f.difficulty, pl.name, pl.server, p.phase_id,
         t.game_id
""",
    # A pull's item level: its players' mean, where the log gives one. Ours and the kills of
    # other guilds are measured by this one formula (design
    # `2026-12-21-lab-references-design.md` section 6).
    "pull_item_levels": """
SELECT p.report_code, p.fight_id, avg(p.item_level) AS item_level
FROM players p
GROUP BY p.report_code, p.fight_id
""",
    # Every loaded kill of another guild a draw named, as `lab/comparable.py` chooses from it:
    # the board's partition and guild, and the pull's own start, duration and item level,
    # read as ours are. A kill whose players carry no item level cannot be placed, and is
    # left out. Beside them, the kill's start as the board gave it, and the start of its
    # guild's oldest kill on the board at its boss, difficulty, partition and size, NULL
    # where no stored page names the guild there.
    "reference_pulls": """
SELECT k.report_code, k.fight_id, f.encounter_id, f.difficulty, f.size, k.wcl_partition,
       k.guild_id, f.report_start_ms + f.start_ms AS kill_start_ms,
       f.end_ms - f.start_ms AS duration_ms, i.item_level, k.board_item_level,
       k.first_drawn_at, k.kill_start_ms AS board_start_ms,
       g.kill_start_ms AS guild_first_start_ms
FROM reference_kills k
JOIN fights f ON f.report_code = k.report_code AND f.fight_id = k.fight_id
JOIN pull_item_levels i ON i.report_code = k.report_code AND i.fight_id = k.fight_id
LEFT JOIN guild_first_kills g
  ON g.encounter_id = k.encounter_id AND g.difficulty = k.difficulty
 AND g.wcl_partition = k.wcl_partition AND g.size = f.size AND g.guild_id = k.guild_id
WHERE f.side = 'others' AND f.kill AND i.item_level IS NOT NULL
""",
    # Each stored egg with its pull's side, boss and difficulty, its carrier's name, NULL
    # for an egg on the ground, and whether its hatch was read past Stage One's end.
    "egg_detail": """
SELECT e.report_code, e.fight_id, f.side, f.encounter_id, f.difficulty, e.series,
       p.name AS carrier, e.applied_ms, e.pickup_ms, e.pickup_x, e.pickup_y, e.quarter,
       e.also_quarters, e.end_ms, e.outcome, e.cause,
       h.applied_ms IS NOT NULL AS hatched_after_stage_one
FROM eggs e
JOIN fights f ON f.report_code = e.report_code AND f.fight_id = e.fight_id
LEFT JOIN players p
  ON p.report_code = e.report_code AND p.fight_id = e.fight_id AND p.actor_id = e.carrier_id
LEFT JOIN eggs_hatched_after_stage_one h
  ON h.report_code = e.report_code AND h.fight_id = e.fight_id
 AND h.carrier_id = e.carrier_id AND h.applied_ms = e.applied_ms
""",
    # The adds of each type that arrived in each pull's first Stage One, the window the eggs
    # are read in, by its loss: phase 1 opens it, an intermission never does, and the first
    # such window of the pull is the one read (`lab/mechanics/eggs/judge.py`, `stage_one`).
    "stage_one_arrivals": """
WITH first_stage AS (
  SELECT report_code, fight_id, arg_min(start_ms, seq) AS start_ms,
         arg_min(end_ms, seq) AS end_ms
  FROM phase_windows
  WHERE phase_id = 1 AND NOT is_intermission
  GROUP BY report_code, fight_id
)
SELECT l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.game_id,
       count(*) AS arrived
FROM add_lives l
JOIN fights f ON f.report_code = l.report_code AND f.fight_id = l.fight_id
JOIN first_stage s ON s.report_code = l.report_code AND s.fight_id = l.fight_id
JOIN pull_reach r ON r.report_code = l.report_code AND r.fight_id = l.fight_id
WHERE f.start_ms + l.arrival_ms >= s.start_ms AND f.start_ms + l.arrival_ms < s.end_ms
  AND l.arrival_ms <= r.reach_ms
GROUP BY l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.game_id
""",
}

# ABOUTME: The lab's tested views: the stored judgements counted and joined, never re-judged.
# ABOUTME: Deaths, killers, defensives, adds and damage at the loss; reach, phases, players.

from wowperf.domain.analysis.death_kinds import WINDOW_SHARE

SPEED_LOOK_BACK_MS = 60_000
"""How long before a death the hits that took its life are looked for. Ten seconds misses a few
slow deaths of the base (read 2026-12-23, over every counted death of it)."""

TOOK_SOMETHING = "coalesce(t.amount, 0) + coalesce(t.absorbed, 0) > 0"
"""What makes a row `t` of `damage_taken` a hit: it cost the player health or a shield. A blow
dodged, parried or met while immune is in the log too, and took nothing."""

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
    # How long a counted death took: the time over which the last of its life went, by the
    # share and the damage the burst rule reads (`domain/analysis/death_kinds.py`), and how
    # many hits took it. Read back from the death, the hits run to the one that makes the
    # share. A life is read back to the player's previous death at most, of any kind, and a
    # hit that took nothing is not counted. A death judged on its killing blow alone has no row,
    # nor one whose last minute of that life does not make the share.
    "death_speed": f"""
WITH lives AS (
  SELECT *, lag(ts) OVER (PARTITION BY report_code, fight_id, actor_id ORDER BY ts) AS previous_ts
  FROM death_kinds
),
taken AS (
  SELECT d.report_code, d.fight_id, d.actor_id, d.ts, d.max_hit_points, d.ts - t.ts AS ago_ms,
         row_number() OVER latest AS hits,
         sum(coalesce(t.amount, 0) + coalesce(t.absorbed, 0)) OVER latest AS lost
  FROM lives d
  JOIN damage_taken t
    ON t.report_code = d.report_code AND t.fight_id = d.fight_id AND t.target_id = d.actor_id
   AND t.ts BETWEEN d.ts - {SPEED_LOOK_BACK_MS} AND d.ts
   AND (d.previous_ts IS NULL OR t.ts > d.previous_ts)
   AND {TOOK_SOMETHING}
  WHERE d.before_loss AND d.kind IN ('burst', 'attrition')
  WINDOW latest AS (
    PARTITION BY d.report_code, d.fight_id, d.actor_id, d.ts ORDER BY t.ts DESC, t.seq DESC
  )
)
SELECT report_code, fight_id, actor_id, ts, min(ago_ms) AS took_ms, min(hits) AS hits
FROM taken
WHERE lost >= {WINDOW_SHARE}::DOUBLE * max_hit_points
GROUP BY report_code, fight_id, actor_id, ts
""",
    # Every roster death with its player, its killing ability's name and its moment, and how
    # long it took.
    "death_detail": """
SELECT d.report_code, d.fight_id, f.side, f.encounter_id, f.difficulty, d.actor_id,
       p.name, p.server, p.class_name, p.spec, p.role, d.death_order, d.ts,
       d.ts - f.start_ms AS at_ms, d.before_loss, d.is_loss, d.kind, d.killing_ability_id,
       a.name AS ability_name,
       d.max_hit_points, d.killing_hit, d.window_damage, s.took_ms, s.hits
FROM death_kinds d
JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
LEFT JOIN death_speed s
  ON s.report_code = d.report_code AND s.fight_id = d.fight_id
 AND s.actor_id = d.actor_id AND s.ts = d.ts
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
       r.since_phase_ms, l.kind AS loss_kind, l.took_ms AS loss_took_ms,
       l.ability_name AS loss_ability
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
       d.server, d.role, d.death_order, d.at_ms, d.kind, d.took_ms, d.hits,
       d.killing_ability_id, d.ability_name,
       EXISTS (
         SELECT 1 FROM death_defensives x
         WHERE x.report_code = d.report_code AND x.fight_id = d.fight_id
           AND x.actor_id = d.actor_id AND x.ts = d.ts
           AND x.grp = 'own' AND x.state = 'ready'
       ) AS own_ready
FROM death_detail d
WHERE d.before_loss
""",
    # Each window of a pull, with how long the pull had already lived in its phase when it
    # opened: a pull may come back to a phase, and a moment in a phase is the time lived in it.
    "phase_visits": """
SELECT w.report_code, w.fight_id, w.seq, w.phase_id, w.start_ms,
       coalesce(sum(w.end_ms - w.start_ms) OVER (
         PARTITION BY w.report_code, w.fight_id, w.phase_id ORDER BY w.seq
         ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
       ), 0)::BIGINT AS lived_ms
FROM phase_windows w
""",
    # Every death counted up to its pull's loss, with the phase it came in, as the hits of
    # `target_damage` are given theirs, and how far into that phase, or into the pull where no
    # phase was open. No player: the measures count deaths, ours and another guild's, and name
    # no one.
    "phase_deaths": """
SELECT d.report_code, d.fight_id, d.side, d.encounter_id, d.difficulty, d.death_order,
       d.at_ms, v.phase_id,
       coalesce(f.start_ms + d.at_ms - v.start_ms + v.lived_ms, d.at_ms) AS in_phase_ms,
       d.killing_ability_id AS ability_id, d.ability_name AS ability, d.own_ready
FROM counted_deaths d
JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
ASOF LEFT JOIN phase_visits v
  ON v.report_code = d.report_code AND v.fight_id = d.fight_id
 AND f.start_ms + d.at_ms >= v.start_ms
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
         bool_or(w.is_intermission) AS is_intermission,
         sum(greatest(least(w.end_ms, c.cut_ms) - w.start_ms, 0)) AS spent_ms
  FROM phase_windows w
  JOIN reached c ON c.report_code = w.report_code AND c.fight_id = w.fight_id
  GROUP BY c.report_code, c.fight_id, w.phase_id
)
SELECT c.report_code, c.fight_id, c.side, c.encounter_id, c.difficulty, w.phase_id,
       w.phase_name, w.spent_ms, w.is_intermission
FROM reached c
JOIN windowed w ON w.report_code = c.report_code AND w.fight_id = c.fight_id
WHERE w.spent_ms > 0
UNION ALL
SELECT c.report_code, c.fight_id, c.side, c.encounter_id, c.difficulty, NULL, NULL,
       c.reach_ms - coalesce(sum(w.spent_ms), 0), NULL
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
    # Every hit we dealt, and whose damage it is as Warcraft Logs attributes it: a player's own
    # and their pets', folded by `pet_owner`, plus the support they gave, less the support given
    # them or their pets, which is a row of its own with a negative amount. Neither cut at a
    # loss nor kept to the enemies: whatever reads it does both.
    "player_hits": """
WITH credited AS (
  SELECT d.report_code, d.fight_id, d.ts, d.target_id, d.source_id AS actor_id,
         coalesce(d.amount, 0) + coalesce(d.absorbed, 0) AS damage
  FROM damage_done d
  UNION ALL
  SELECT d.report_code, d.fight_id, d.ts, d.target_id, d.support_id,
         -(coalesce(d.amount, 0) + coalesce(d.absorbed, 0))
  FROM damage_done d
  WHERE d.subtracts IS TRUE
)
SELECT c.report_code, c.fight_id, c.ts, c.target_id,
       coalesce(o.pet_owner, c.actor_id) AS actor_id, c.damage
FROM credited c
LEFT JOIN actors o
  ON o.report_code = c.report_code AND o.fight_id = c.fight_id AND o.actor_id = c.actor_id
""",
    # Each player's damage to each enemy type in each phase, over each report's pulls, each
    # cut at its loss, as `player_hits` attributes it. A hit on a friendly target counts for no
    # one. Keyed by name and server.
    "player_damage": """
WITH phased AS (
  SELECT o.report_code, o.fight_id, o.ts, o.target_id, o.actor_id, o.damage, w.phase_id
  FROM player_hits o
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
}

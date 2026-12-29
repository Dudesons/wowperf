# ABOUTME: The lab's tested views: the stored judgements counted and joined, never re-judged.
# ABOUTME: Deaths, killers, defensives, adds, damage, the boss's life; reach, phases, players.

from wowperf.lab.boss_life import LEAST_PULLS, OFF_POINTS, STATED_AT_MOST
from wowperf.lab.reach import Outcome

TOOK_SOMETHING = "coalesce(t.amount, 0) + coalesce(t.absorbed, 0) > 0"
"""What makes a row `t` of `damage_taken` a hit: it cost the player health or a shield. A blow
dodged, parried or met while immune is in the log too, and took nothing."""

VIEWS: dict[str, str] = {
    "caster_places": """
SELECT report_code, fight_id, seq, ts, event_type, source_id, source_instance, target_id,
       ability_id,
       CASE WHEN resource_actor = 1 THEN x END AS x,
       CASE WHEN resource_actor = 1 THEN y END AS y,
       CASE WHEN resource_actor = 1
            THEN fmod(fmod(-facing / 100, 2 * pi()) + 2 * pi(), 2 * pi()) END AS direction
FROM enemy_cast_positions
""",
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
    "death_detail": """
SELECT d.report_code, d.fight_id, f.side, f.encounter_id, f.difficulty, d.actor_id,
       p.name, p.server, p.class_name, p.spec, p.role, d.death_order, d.ts,
       d.ts - f.start_ms AS at_ms, d.before_loss, d.is_loss, d.kind, d.killing_ability_id,
       a.name AS ability_name,
       d.max_hit_points, d.killing_hit, d.window_damage, d.took_ms, d.hits
FROM death_kinds d
JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
LEFT JOIN players p
  ON p.report_code = d.report_code AND p.fight_id = d.fight_id AND p.actor_id = d.actor_id
LEFT JOIN abilities a
  ON a.report_code = d.report_code AND a.ability_id = d.killing_ability_id
""",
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
    "phase_openings": """
SELECT w.report_code, w.fight_id, f.side, f.encounter_id, f.difficulty, w.phase_id,
       min(w.name) AS name, min(w.start_ms) - f.start_ms AS opened_at_ms
FROM phase_windows w
JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id
GROUP BY w.report_code, w.fight_id, f.side, f.encounter_id, f.difficulty, w.phase_id,
         f.start_ms
""",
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
    "phase_visits": """
SELECT w.report_code, w.fight_id, w.seq, w.phase_id, w.start_ms,
       coalesce(sum(w.end_ms - w.start_ms) OVER (
         PARTITION BY w.report_code, w.fight_id, w.phase_id ORDER BY w.seq
         ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
       ), 0)::BIGINT AS lived_ms
FROM phase_windows w
""",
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
    "player_pulls": """
SELECT p.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server,
       count(*) AS pulls, arg_max(p.role, f.start_ms) AS role
FROM players p
JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id
GROUP BY p.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server
""",
    "boss_adds": """
SELECT l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.actor_id, l.game_id,
       a.name, l.instance, l.arrival_ms, l.death_ms, l.wave, l.state_at_loss
FROM add_lives l
JOIN fights f ON f.report_code = l.report_code AND f.fight_id = l.fight_id
JOIN actors a
  ON a.report_code = l.report_code AND a.fight_id = l.fight_id AND a.actor_id = l.actor_id
""",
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
    "boss_hits": """
SELECT d.report_code, d.fight_id, f.encounter_id, f.difficulty, d.ts - f.start_ms AS at_ms,
       d.amount
FROM damage_done d
JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
JOIN actors a
  ON a.report_code = d.report_code AND a.fight_id = d.fight_id AND a.actor_id = d.target_id
WHERE a.actor_type = 'NPC' AND a.sub_type = 'Boss' AND d.subtracts IS NOT TRUE
""",
    "phase_life": f"""
WITH pulls AS (
  SELECT f.report_code, f.fight_id, f.side, f.encounter_id, f.boss_name, f.difficulty, f.size,
         f.report_start_ms, f.boss_percentage AS stated, coalesce(sum(h.amount), 0) AS dealt
  FROM fights f
  LEFT JOIN boss_hits h ON h.report_code = f.report_code AND h.fight_id = f.fight_id
  GROUP BY ALL
),
full_lives AS (
  SELECT encounter_id, difficulty, size, median(dealt / (1 - stated / 100)) AS full_life
  FROM pulls
  WHERE stated <= {STATED_AT_MOST} AND dealt > 0
  GROUP BY encounter_id, difficulty, size
  HAVING count(*) >= {LEAST_PULLS}
),
checked AS (
  SELECT p.*, l.full_life, 100 * (1 - p.dealt / l.full_life) - p.stated AS off_by,
         coalesce(abs(off_by) <= {OFF_POINTS}, false) AS agrees
  FROM pulls p
  LEFT JOIN full_lives l
    ON l.encounter_id = p.encounter_id AND l.difficulty = p.difficulty AND l.size = p.size
),
judged AS (
  SELECT *, agrees AND (side = 'others' OR
           2 * count(*) FILTER (WHERE full_life IS NOT NULL AND NOT agrees) OVER night
             <= count(full_life) OVER night) AS readable
  FROM checked
  WINDOW night AS (PARTITION BY report_code, encounter_id, difficulty)
),
opened AS (
  SELECT o.report_code, o.fight_id, o.phase_id, o.name, o.opened_at_ms,
         coalesce(sum(h.amount), 0) AS dealt
  FROM phase_openings o
  LEFT JOIN boss_hits h
    ON h.report_code = o.report_code AND h.fight_id = o.fight_id AND h.at_ms <= o.opened_at_ms
  GROUP BY ALL
)
SELECT j.report_code, j.fight_id, j.side, j.encounter_id, j.boss_name, j.difficulty, j.size,
       make_timestamp(j.report_start_ms * 1000)::DATE AS night,
       o.phase_id, o.name AS phase_name, o.opened_at_ms,
       CASE WHEN j.full_life IS NOT NULL
            THEN greatest(0, 100 * (1 - o.dealt / j.full_life)) END AS life_left,
       r.outcome,
       CASE WHEN r.outcome = '{Outcome.LOST}' THEN r.reach_ms END AS lost_at_ms,
       r.outcome = '{Outcome.LOST}' AND r.reach_ms <= o.opened_at_ms AS lost_by_then,
       j.stated, j.off_by, j.readable
FROM opened o
JOIN judged j ON j.report_code = o.report_code AND j.fight_id = o.fight_id
JOIN pull_reach r ON r.report_code = o.report_code AND r.fight_id = o.fight_id
""",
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
    "pull_item_levels": """
SELECT p.report_code, p.fight_id, avg(p.item_level) AS item_level
FROM players p
GROUP BY p.report_code, p.fight_id
""",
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

VIEW_NOTES: dict[str, str] = {
    "caster_places": (
        "Where each enemy stood as its cast ended, in hundredths of a yard, and which way it "
        "faced, in radians from +x towards +y, from 0 up to a full turn: the log's `facing` is "
        "hundredths of a radian the other way round, and past one turn at times "
        '(`.claude/skills/wcl-api/references/events.md`, "Positions, and what the resource flag '
        'adds"). Every cast has its row, its place NULL where the log gives none or gives its '
        "target's."
    ),
    "wipe_summary": (
        "One row per pull: its length, its roster deaths, those counted before the loss, the "
        "loss's moment into the pull where it was lost, and why it was lost there: its fourth "
        "death, or the wipe call before it."
    ),
    "death_detail": (
        "Every roster death with its player, its killing ability's name and its moment, and how "
        "long it took."
    ),
    "killing_abilities": (
        "What killed, before each pull's loss, by kind. A fall names no ability, so falls are "
        "counted in the row whose ability is NULL, beside any other unnamed death."
    ),
    "pooled_defensives": (
        "Each saving tool's states over the deaths before each loss, keyed by the dying "
        "player's name and server: an actor id holds within one report only. An external is "
        "also keyed by its owner, the teammate who held it; own and consumable rows have no "
        "owner and pool as before."
    ),
    "boss_pulls": (
        "One row per pull for the comparison of nights: its summary, how far it got and the "
        "phase it was in then (`pull_reach`), and the death it was lost at, where it was lost."
    ),
    "phase_openings": (
        "When each phase first opened in each pull, from the pull's start. The boss page draws "
        "a phase's rule at the median of these over the pulls that reached the phase."
    ),
    "counted_deaths": (
        "Every death counted up to its pull's loss, with the player's name and server, which "
        "key a player across reports, and whether one of their own defensives was ready and "
        "unpressed at it: the death card's state, judged at load and only read here."
    ),
    "phase_visits": (
        "Each window of a pull, with how long the pull had already lived in its phase when it "
        "opened: a pull may come back to a phase, and a moment in a phase is the time lived in "
        "it."
    ),
    "phase_deaths": (
        "Every death counted up to its pull's loss, with the phase it came in, as the hits of "
        "`target_damage` are given theirs, and how far into that phase, or into the pull where "
        "no phase was open. No player: the measures count deaths, ours and another guild's, and "
        "name no one."
    ),
    "player_pulls": (
        "The pulls each player played in each report, keyed by name and server, since an actor "
        "id holds within one report only, with the role of their latest pull whose spec the log "
        "gave: `arg_max` passes over a NULL role (DuckDB 2.0.1, 2026-12-20)."
    ),
    "boss_adds": (
        "Each add's life as the load judged it (`lab/adds.py`), with its pull and its name."
    ),
    "phase_time": (
        "The time each pull spent in each phase up to its loss, or its end on a kill or a "
        "reset: each window clipped at that moment. The reach no window covers is a row of its "
        "own with no phase, as a whole pull is on a boss that names none."
    ),
    "target_damage": (
        "The raid's damage to each enemy type in each phase of each pull, up to its loss: "
        "`amount` plus `absorbed`, over the rows that are not a second attribution (wcl-api "
        'skill, "What the damage-done stream sums to"). `side` tells our pulls from the kills of '
        "other guilds. A hit is in the phase of the latest window opened at or before it, the "
        "rule `domain/phase_windows.phase_at` reads; with no window, in none."
    ),
    "boss_hits": (
        "Each hit on a unit the log marks as a boss, by when it landed in the pull, in our pulls "
        "and in the kills of other guilds. Those units are read as one life. A row that "
        "`subtracts` is a hit already counted; what a shield took and what went past a death are "
        "in columns of their own, and neither takes life."
    ),
    "phase_life": (
        "What was left of the boss as each phase of each pull first opened, in percent, in our "
        "pulls and in the kills of other guilds: rebuilt from our hits, since the log states it "
        "only where a pull ends. `stated` is what it states there and `off_by` how far above it "
        "the rebuilt life ends, in points. Read `life_left` where `readable`: the pull ends "
        f"within {OFF_POINTS} point of the log, and so do at least half of its night's, for ours. "
        f"It is NULL where fewer than {LEAST_PULLS} pulls of the boss, difficulty and size say "
        "what its full life is. A phase opened at the loss or past it is here too, "
        "`lost_by_then`; `lost_at_ms` is NULL on a kill or a reset. `night` is the day the report "
        "starts, in UTC. A boss whose log names no phase has no row. `boss_life.py` reads the "
        "same rule in Python; `tests/lab/test_phase_life.py` holds the two equal."
    ),
    "player_hits": (
        "Every hit the raid dealt, in our pulls and in the kills of other guilds, and whose "
        "damage it is as Warcraft Logs attributes it: a player's own and their pets', folded by "
        "`pet_owner`, plus the support they gave, less the support given them or their pets, "
        "which is a row of its own with a negative amount. Neither cut at a loss nor kept to the "
        "enemies: whatever reads it does both. The side of a pull is in `fights`."
    ),
    "player_damage": (
        "Each player's damage to each enemy type in each phase, over each report's pulls, each "
        "cut at its loss, as `player_hits` attributes it. A hit on a friendly target counts for "
        "no one. Keyed by name and server."
    ),
    "pull_item_levels": (
        "A pull's item level: its players' mean, where the log gives one. Ours and the kills of "
        "other guilds are measured by this one formula (design "
        "`2026-12-21-lab-references-design.md` section 6)."
    ),
    "reference_pulls": (
        "Every loaded kill of another guild a draw named, as `lab/comparable.py` chooses from "
        "it: the board's partition and guild, and the pull's own start, duration and item "
        "level, read as ours are. A kill whose players carry no item level cannot be placed, "
        "and is left out. Beside them, the kill's start as the board gave it, and the start of "
        "its guild's oldest kill on the board at its boss, difficulty, partition and size, NULL "
        "where no stored page names the guild there."
    ),
}
"""What each view holds, for whoever reads this file and for `lab query --schema`."""

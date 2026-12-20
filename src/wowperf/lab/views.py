# ABOUTME: The lab's tested views: the stored judgements counted and joined, never re-judged.
# ABOUTME: Wipe summary, death detail, killing abilities and defensive states pooled up to the loss.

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
}

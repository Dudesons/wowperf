# ABOUTME: The questions a raid's strategies ask of any boss, as views of the lab's base.
# ABOUTME: When enemies cast, where players stand, whom a spell hits, how low the raid goes.

from typing import NamedTuple

from wowperf.lab.contacts import CONTACT_GAP_MS
from wowperf.lab.views import TOOK_SOMETHING

SAME_CAST_MS = 1_000
"""Casts of one spell are one occurrence where each comes this long after the one before, or less,
whoever casts: adds that cast together do not all do so on the same tick."""

PULL_FACTS = """f.report_code, f.fight_id, f.side, f.encounter_id, f.boss_name, f.difficulty,
       f.kill,
       EXISTS (
         FROM reference_kills k
         WHERE k.report_code = f.report_code AND k.fight_id = f.fight_id
       ) AS drawn"""
"""What each question says of the pull `f` it was asked of. `drawn` tells the kills a board draw
chose near our level from any other kill of another guild."""

PLAYER = "l.actor_id, l.class_name, l.spec, l.role"
"""How each question names a player `l`: by no name."""

NOBODY = -1
"""The target the log gives a cast that is on nobody in particular, such as a raid cooldown's."""

LONGEST_GAP_MS = 2_500
"""Between two readings further apart than this, a player's place is not guessed. Measured
2026-12-29 on 107 kills, by hiding places that are known: between readings two to three seconds
apart the guess is 1.2 yards off at the median and 4.1 at the 90th percentile, and gaps of two
seconds or less cover 97 % of the time."""


class Macro(NamedTuple):
    """A question that takes a moment or a window: a function of the base that answers a table.
    `parameters` are as SQL declares them, a default included.

    An argument is pasted where its parameter stands, and a column of the asker's then reads as
    the body's own of that name, without a word. So each body reads its parameters once, in a
    first step that names no table."""

    parameters: str
    body: str
    note: str


def _schedule(
    start: str, end: str, occurrence: str, among: str = "", named: str = "", where: str = ""
) -> str:
    """The kills' occurrences gathered by spell, and by what `among` adds to it, which `named`
    gives a name: two logs may name one thing apart, so nothing is gathered by a name."""
    figures = ",\n       ".join(
        f"round({each}({moment}), 3) AS {each}_{moment}"
        for moment in ("start_s", "end_s") for each in ("median", "min", "max")
    )
    return f"""
WITH kills AS (
  SELECT encounter_id, difficulty, side, drawn, count(*) AS kills_in_all
  FROM (SELECT {PULL_FACTS} FROM fights f WHERE f.kill)
  GROUP BY ALL
),
occurrences AS (
  SELECT encounter_id, difficulty, side, drawn, report_code, fight_id, ability_id,
         {among}{named}{occurrence} AS occurrence, min(boss_name) AS boss_name,
         min(ability_name) AS ability_name, count(DISTINCT (source_id, source_instance)) AS casters,
         min({start}) AS start_s, max({end}) AS end_s
  FROM enemy_spells
  WHERE kill{where}
  GROUP BY ALL
)
SELECT encounter_id, min(boss_name) AS boss_name, difficulty, side, drawn, ability_id,
       min(ability_name) AS ability_name, {among}{named}occurrence,
       count(*) AS kills, any_value(kills_in_all) AS kills_in_all, median(casters) AS casters,
       {figures}
FROM occurrences JOIN kills USING (encounter_id, difficulty, side, drawn)
GROUP BY encounter_id, difficulty, side, drawn, ability_id, {among}occurrence
"""


LONGEST_ENEMY_GAP_MS = 5_000
"""Between two readings of an enemy further apart than this, its place is not guessed: about how
long an enemy nobody hits stays drawn on the raid's own replay. Measured 2026-12-29 on one kill
of Kith'ix, no copy went that long unseen, and six stretches went over a second."""

QUESTION_VIEWS: dict[str, str] = {
    "enemy_track": """
SELECT report_code, fight_id, actor_id, instance, ts, x, y, 'hit' AS source
FROM enemy_positions
UNION ALL
SELECT c.report_code, c.fight_id, c.source_id AS actor_id, c.source_instance AS instance, c.ts,
       c.x, c.y, 'cast' AS source
FROM caster_places c
JOIN actors a
  ON a.report_code = c.report_code AND a.fight_id = c.fight_id AND a.actor_id = c.source_id
 AND a.actor_type = 'NPC'
WHERE c.x IS NOT NULL AND c.y IS NOT NULL
""",
    "add_places": f"""
WITH seen AS (
  SELECT report_code, fight_id, actor_id, instance, min(ts) AS first_ts,
         arg_min(x, ts) AS first_x, arg_min(y, ts) AS first_y, max(ts) AS last_ts,
         arg_max(x, ts) AS last_x, arg_max(y, ts) AS last_y
  FROM enemy_track
  GROUP BY report_code, fight_id, actor_id, instance
)
SELECT {PULL_FACTS}, a.actor_id, a.instance, a.game_id, a.name, a.wave,
       a.arrival_ms, s.first_ts - f.start_ms AS first_ms,
       s.first_x / 100 AS first_x, s.first_y / 100 AS first_y,
       a.death_ms, s.last_ts - f.start_ms AS last_ms,
       s.last_x / 100 AS last_x, s.last_y / 100 AS last_y
FROM boss_adds a
JOIN fights f ON f.report_code = a.report_code AND f.fight_id = a.fight_id
LEFT JOIN seen s
  ON s.report_code = a.report_code AND s.fight_id = a.fight_id AND s.actor_id = a.actor_id
 AND s.instance = a.instance
""",
    "enemy_buffs": f"""
SELECT {PULL_FACTS}, b.ability_id, n.name AS ability_name,
       b.target_id AS holder_id, b.target_instance AS holder_instance, h.name AS holder,
       h.game_id AS holder_game_id, b.source_id AS giver_id,
       b.source_instance AS giver_instance, g.name AS giver,
       (b.start_ms - f.start_ms) / 1000 AS start_s, (b.end_ms - f.start_ms) / 1000 AS end_s
FROM enemy_buff_bands b
JOIN fights f ON f.report_code = b.report_code AND f.fight_id = b.fight_id
LEFT JOIN actors h
  ON h.report_code = b.report_code AND h.fight_id = b.fight_id AND h.actor_id = b.target_id
 AND h.actor_type = 'NPC'
LEFT JOIN actors g
  ON g.report_code = b.report_code AND g.fight_id = b.fight_id AND g.actor_id = b.source_id
 AND g.actor_type = 'NPC'
LEFT JOIN abilities n ON n.report_code = b.report_code AND n.ability_id = b.ability_id
""",
    "enemy_spells": f"""
WITH logged AS (
  SELECT c.report_code, c.fight_id, c.seq, c.ts, c.event_type, c.source_id, c.source_instance,
         c.ability_id, a.name AS caster, a.game_id,
         lag(c.event_type) OVER same_caster AS previous,
         lead(c.event_type) OVER same_caster AS following,
         lead(c.ts) OVER same_caster AS following_ts
  FROM enemy_casts c
  JOIN actors a
    ON a.report_code = c.report_code AND a.fight_id = c.fight_id AND a.actor_id = c.source_id
   AND a.actor_type = 'NPC' AND a.game_id <> 0
  WINDOW same_caster AS (
    PARTITION BY c.report_code, c.fight_id, c.source_id, c.source_instance, c.ability_id
    ORDER BY c.ts, c.seq
  )
),
whole AS (
  SELECT * EXCLUDE (event_type, previous, following, following_ts),
         CASE WHEN event_type = 'begincast' THEN ts END AS start_ts,
         CASE WHEN event_type = 'cast' THEN ts
              WHEN following = 'cast' THEN following_ts END AS end_ts,
         ts - lag(ts) OVER (
           PARTITION BY report_code, fight_id, ability_id ORDER BY ts, seq
         ) AS since_previous_ms
  FROM logged
  WHERE event_type = 'begincast' OR previous IS DISTINCT FROM 'begincast'
),
counted AS (
  SELECT *, count(*) FILTER (WHERE since_previous_ms IS NULL OR since_previous_ms > {SAME_CAST_MS})
              OVER (PARTITION BY report_code, fight_id, ability_id ORDER BY ts, seq) AS occurrence
  FROM whole
),
opened AS (
  SELECT *, min(ts) OVER (
           PARTITION BY report_code, fight_id, ability_id, occurrence
         ) AS opened_ts
  FROM counted
),
visits AS (
  SELECT report_code, fight_id, phase_id, name, start_ms,
         row_number() OVER (PARTITION BY report_code, fight_id, phase_id ORDER BY seq) AS visit
  FROM phase_windows
)
SELECT {PULL_FACTS},
       o.ability_id, b.name AS ability_name, o.source_id, o.source_instance, o.caster, o.game_id,
       o.occurrence, o.start_ts - f.start_ms AS start_ms, o.end_ts - f.start_ms AS end_ms,
       (o.start_ts - f.start_ms) / 1000 AS start_s, (o.end_ts - f.start_ms) / 1000 AS end_s,
       v.phase_id, v.name AS phase_name, v.visit,
       CASE WHEN v.visit IS NOT NULL THEN dense_rank() OVER (
         PARTITION BY o.report_code, o.fight_id, o.ability_id, v.phase_id, v.visit
         ORDER BY o.occurrence
       ) END AS phase_occurrence,
       (o.start_ts - v.start_ms) / 1000 AS phase_start_s,
       (o.end_ts - v.start_ms) / 1000 AS phase_end_s
FROM opened o
JOIN fights f ON f.report_code = o.report_code AND f.fight_id = o.fight_id
ASOF LEFT JOIN visits v
  ON v.report_code = o.report_code AND v.fight_id = o.fight_id AND o.opened_ts >= v.start_ms
LEFT JOIN abilities b ON b.report_code = o.report_code AND b.ability_id = o.ability_id
""",
    "spell_schedule": _schedule("start_s", "end_s", "occurrence"),
    "spell_schedule_by_phase": _schedule(
        "phase_start_s", "phase_end_s", "phase_occurrence", among="phase_id, visit, ",
        named="min(phase_name) AS phase_name, ", where=" AND phase_id IS NOT NULL",
    ),
    "spell_hits": f"""
WITH hits AS (
  SELECT t.*, t.ts - lag(t.ts) OVER (
           PARTITION BY t.report_code, t.fight_id, t.ability_id ORDER BY t.ts, t.seq
         ) AS since_previous_ms
  FROM damage_taken t
  SEMI JOIN players l
    ON l.report_code = t.report_code AND l.fight_id = t.fight_id AND l.actor_id = t.target_id
  WHERE t.source_id IS DISTINCT FROM t.target_id
),
counted AS (
  SELECT *, count(*) FILTER (
           WHERE since_previous_ms IS NULL OR since_previous_ms > {CONTACT_GAP_MS}
         ) OVER (PARTITION BY report_code, fight_id, ability_id ORDER BY ts, seq) AS occurrence
  FROM hits
)
SELECT {PULL_FACTS},
       t.ability_id, b.name AS ability_name, t.occurrence, t.ts - f.start_ms AS at_ms,
       (t.ts - f.start_ms) / 1000 AS at_s, {PLAYER},
       CASE WHEN t.resource_actor = 2 THEN t.x / 100 END AS x,
       CASE WHEN t.resource_actor = 2 THEN t.y / 100 END AS y,
       {TOOK_SOMETHING} AS took, t.tick IS TRUE AS tick
FROM counted t
JOIN fights f ON f.report_code = t.report_code AND f.fight_id = t.fight_id
JOIN players l
  ON l.report_code = t.report_code AND l.fight_id = t.fight_id AND l.actor_id = t.target_id
LEFT JOIN abilities b ON b.report_code = t.report_code AND b.ability_id = t.ability_id
""",
    "spell_hit_counts": """
SELECT report_code, fight_id, side, encounter_id, boss_name, difficulty, kill, drawn,
       ability_id, ability_name, occurrence, min(at_ms) AS first_ms, max(at_ms) AS last_ms,
       min(at_s) AS first_s, count(DISTINCT actor_id) AS players,
       count(DISTINCT actor_id) FILTER (WHERE role = 'tank') AS tanks,
       count(DISTINCT actor_id) FILTER (WHERE role = 'healer') AS healers,
       count(DISTINCT actor_id) FILTER (WHERE role = 'damage') AS damage,
       count(DISTINCT actor_id) FILTER (WHERE took) AS took
FROM spell_hits
GROUP BY report_code, fight_id, side, encounter_id, boss_name, difficulty, kill, drawn,
         ability_id, ability_name, occurrence
""",
    "cooldown_presses": f"""
SELECT {PULL_FACTS}, {PLAYER},
       h.kind, h.ability_id, h.ability_name, h.reduces, nullif(c.target_id, {NOBODY}) AS target_id,
       c.ts - f.start_ms AS at_ms, (c.ts - f.start_ms) / 1000 AS at_s
FROM casts c
JOIN fights f ON f.report_code = c.report_code AND f.fight_id = c.fight_id
JOIN players l
  ON l.report_code = c.report_code AND l.fight_id = c.fight_id AND l.actor_id = c.source_id
JOIN listed_cooldowns h
  ON h.class_name = l.class_name AND h.spec = l.spec AND h.ability_id = c.ability_id
WHERE c.event_type = 'cast'
""",
}

QUESTION_NOTES: dict[str, str] = {
    "enemy_track": (
        "Each moment an enemy's place is known, in the log's hundredths of a yard: as a hit of "
        "ours lands on it (`hit`, one reading every fifth of a second at most) and as its own "
        "cast ends (`cast`). `instance` tells the copies of one add apart. A pull whose hits were "
        "read without their places has its casts alone."
    ),
    "add_places": (
        "Each add's first and last known place, in yards, beside when it arrived and died. An add "
        "nobody hits, and that casts nothing, has none, and on a pull with no row in "
        "`enemy_positions` every add is known by its casts alone: `wowperf lab enemies` fetches "
        "the rest. `first_ms` can come well after "
        "`arrival_ms` for an add the raid leaves alone: the place is then where it was found, not "
        "where it appeared."
    ),
    "enemy_buffs": (
        "Each buff on each enemy, such as a shield or an enrage: which copy holds it, who gave it, "
        "from when to when since the pull. `giver` is NULL where a player gave it, and "
        "`holder` where one held it on the enemies' side. A pull with no row in "
        "`enemy_buff_pulls` was never asked: `wowperf lab enemies` fetches it. A buff still on "
        "when its holder dies may read as lasting to the end of the pull."
    ),
    "enemy_spells": (
        "Each cast of each enemy, its start and its end since the pull. `end_ms` is NULL where the "
        "log has no end, such as a cast interrupted, and `start_ms` for a spell with no cast "
        "time. "
        "`occurrence` counts a spell's casts in the pull, those within a second of the one before "
        "being one, whoever casts. The phase is the one the occurrence opened in, `visit` how "
        "many times the pull had been in it by then, and `phase_occurrence` counts afresh in each."
    ),
    "spell_schedule": (
        "When each occurrence of each enemy spell starts and ends over the kills, in seconds "
        "since the pull: from its first cast's start to its last one's end. `kills` have that "
        "occurrence, out of `kills_in_all`: a rare early cast shifts the count of those after it, "
        "and a low `kills` or a wide min to max is where to look. `casters` is a median. Ours, "
        "those a draw chose near our level (`drawn`) and any other kill are apart."
    ),
    "spell_schedule_by_phase": (
        "`spell_schedule` counted afresh each time a phase opens, in seconds since it did. A boss "
        "whose log names no phase has no row."
    ),
    "spell_hits": (
        "Each hit on each player, its moment since the pull, the player's role and where they "
        "stood, in yards, NULL where the log gives no place of theirs. `occurrence` counts a "
        "spell's hits in the pull, those within half a second of the one before being one, "
        "whoever they hit: a spell that strikes the raid every second has one a strike, but one "
        "that ticks on several players, each in their own time, may run on as a single one, so "
        "look at `last_ms` in `spell_hit_counts`. `took` is false "
        "for a blow dodged or met while immune. A hit a player deals themself is left out; one "
        "from a teammate is not."
    ),
    "spell_hit_counts": (
        "How many players each occurrence of `spell_hits` hits, each once, by role, and how many "
        "of them it took something from (`took`)."
    ),
    "cooldown_presses": (
        "Each cooldown of `listed_cooldowns` pressed by a player whose specialisation has it, its "
        "moment since the pull and whom it was cast on, NULL where on nobody in particular: a "
        "window is a `BETWEEN` on `at_ms`. One pressed before the pull is not in the log. "
        "`external` says what the button is, not that it was given to someone else."
    ),
}

BETWEEN_READINGS = """       CASE WHEN gap_ms <= allowed_ms THEN
         (from_x + (to_x - from_x) * coalesce((at_ts - from_ts) / nullif(gap_ms, 0), 0)) / 100
       END AS x,
       CASE WHEN gap_ms <= allowed_ms THEN
         (from_y + (to_y - from_y) * coalesce((at_ts - from_ts) / nullif(gap_ms, 0), 0)) / 100
       END AS y"""
"""The place on the straight line between the two readings around a moment, in yards, for a
player as for an enemy: none where they are too far apart."""

MACROS: dict[str, Macro] = {
    "player_places_at": Macro(
        f"at_ms, longest_gap_ms := {LONGEST_GAP_MS}",
        f"""
WITH moment AS (SELECT at_ms AS moment_ms, longest_gap_ms AS allowed_ms),
asked AS (
  SELECT {PULL_FACTS}, {PLAYER}, f.start_ms + m.moment_ms AS at_ts, m.allowed_ms
  FROM fights f
  CROSS JOIN moment m
  JOIN players l ON l.report_code = f.report_code AND l.fight_id = f.fight_id
  WHERE f.start_ms + m.moment_ms <= f.end_ms
),
around AS (
  SELECT a.*, p.ts AS from_ts, p.x AS from_x, p.y AS from_y,
         n.ts AS to_ts, n.x AS to_x, n.y AS to_y, n.ts - p.ts AS gap_ms
  FROM asked a
  ASOF LEFT JOIN positions p
    ON p.report_code = a.report_code AND p.fight_id = a.fight_id AND p.actor_id = a.actor_id
   AND a.at_ts >= p.ts
  ASOF LEFT JOIN positions n
    ON n.report_code = a.report_code AND n.fight_id = a.fight_id AND n.actor_id = a.actor_id
   AND a.at_ts <= n.ts
)
SELECT * EXCLUDE (at_ts, allowed_ms, from_ts, from_x, from_y, to_ts, to_x, to_y),
{BETWEEN_READINGS}
FROM around
""",
        "Where each player stood, in yards, `at_ms` after the pull, on every pull still going "
        "then: on the straight line between the two readings around it. `gap_ms` is the time "
        "between those two, and the place is NULL where it is longer than `longest_gap_ms`, or "
        "where there is no reading before or after.",
    ),
    "enemy_places_at": Macro(
        f"at_ms, longest_gap_ms := {LONGEST_ENEMY_GAP_MS}",
        f"""
WITH moment AS (SELECT at_ms AS moment_ms, longest_gap_ms AS allowed_ms),
copies AS (
  SELECT DISTINCT report_code, fight_id, actor_id, instance FROM enemy_track
),
asked AS (
  SELECT {PULL_FACTS}, c.actor_id, c.instance, a.game_id, a.name,
         f.start_ms + m.moment_ms AS at_ts, m.allowed_ms
  FROM fights f
  CROSS JOIN moment m
  JOIN copies c ON c.report_code = f.report_code AND c.fight_id = f.fight_id
  JOIN actors a
    ON a.report_code = c.report_code AND a.fight_id = c.fight_id AND a.actor_id = c.actor_id
  WHERE f.start_ms + m.moment_ms <= f.end_ms
),
around AS (
  SELECT a.*, p.ts AS from_ts, p.x AS from_x, p.y AS from_y,
         n.ts AS to_ts, n.x AS to_x, n.y AS to_y, n.ts - p.ts AS gap_ms
  FROM asked a
  ASOF JOIN enemy_track p
    ON p.report_code = a.report_code AND p.fight_id = a.fight_id AND p.actor_id = a.actor_id
   AND p.instance = a.instance AND a.at_ts >= p.ts
  ASOF JOIN enemy_track n
    ON n.report_code = a.report_code AND n.fight_id = a.fight_id AND n.actor_id = a.actor_id
   AND n.instance = a.instance AND a.at_ts <= n.ts
)
SELECT * EXCLUDE (at_ts, allowed_ms, from_ts, from_x, from_y, to_ts, to_x, to_y),
{BETWEEN_READINGS}
FROM around
""",
        "Where each enemy stood, in yards, `at_ms` after the pull, on every pull still going then: "
        "on the straight line between the two readings around it, a hit of ours or a cast of its "
        "own. One not yet seen, or not seen again, has no row, and one between two readings "
        "further apart than `longest_gap_ms` has no place. A pull with no row in "
        "`enemy_positions` is known by its casts alone: `wowperf lab enemies` fetches the rest.",
    ),
    "lowest_life": Macro(
        "from_ms, to_ms",
        f"""
WITH moments AS (SELECT from_ms AS opens_ms, to_ms AS closes_ms),
asked AS (
  SELECT {PULL_FACTS}, f.start_ms, f.start_ms + m.opens_ms AS from_ts,
         f.start_ms + m.closes_ms AS to_ts
  FROM fights f
  CROSS JOIN moments m
  WHERE f.start_ms + m.opens_ms <= f.end_ms
),
stated AS (
  SELECT report_code, fight_id, target_id AS actor_id, ts, hit_points, max_hit_points
  FROM damage_taken WHERE resource_actor = 2
  UNION ALL
  SELECT report_code, fight_id, source_id, ts, hit_points, max_hit_points
  FROM casts WHERE resource_actor = 1
),
lowest AS (
  SELECT s.report_code, s.fight_id, s.hit_points / s.max_hit_points AS life, {PLAYER}, s.ts
  FROM stated s
  JOIN asked a
    ON a.report_code = s.report_code AND a.fight_id = s.fight_id
   AND s.ts BETWEEN a.from_ts AND a.to_ts
  JOIN players l
    ON l.report_code = s.report_code AND l.fight_id = s.fight_id AND l.actor_id = s.actor_id
  WHERE s.hit_points > 0 AND s.max_hit_points > 0
  QUALIFY row_number() OVER (
    PARTITION BY s.report_code, s.fight_id ORDER BY life, s.ts, s.actor_id
  ) = 1
)
SELECT a.* EXCLUDE (start_ms, from_ts, to_ts),
       w.life, w.actor_id, w.class_name, w.spec, w.role, w.ts - a.start_ms AS at_ms,
       (w.ts - a.start_ms) / 1000 AS at_s,
       (
         SELECT count(*) FROM death_kinds d
         WHERE d.report_code = a.report_code AND d.fight_id = a.fight_id
           AND d.ts BETWEEN a.from_ts AND a.to_ts
       ) AS deaths
FROM asked a
LEFT JOIN lowest w ON w.report_code = a.report_code AND w.fight_id = a.fight_id
""",
        "The lowest share of a life, from 0 to 1, that the log states of a living player between "
        "`from_ms` and `to_ms` after the pull, both included, whose it was and when, on every "
        "pull still going when the window opens. A life is stated after each hit taken and at "
        "most casts, so it may have gone lower unseen. A killing blow leaves 0 and is left out: "
        "`deaths` counts who died in the window.",
    ),
}

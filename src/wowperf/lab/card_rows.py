# ABOUTME: Reads what a death card shows, for each counted death of one night: the hits and the
# ABOUTME: healing of its last seconds, and what the other players could give at that moment.

from collections.abc import Sequence

from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
from wowperf.domain.base import Frozen
from wowperf.lab.database import Connection, records
from wowperf.lab.views import TOOK_SOMETHING

RUN_UP_MS = round(1000 * RUN_UP_SECONDS)
"""How far back a card goes: the core's run-up, which is also how far the healing a dying player
received is stored."""


class HitFacts(Frozen):
    """A hit on a player in the last seconds before their death `order` of the pull, `ago_ms`
    before it. `took` is the health and the shields it took, and `lost` the health alone. `life`
    is what was left after it, None with `max_life` where the log does not state the player's."""

    fight_id: int
    order: int
    ago_ms: int
    ability_id: int
    ability: str | None
    took: int
    lost: int
    life: int | None
    max_life: int | None


class HealedFacts(Frozen):
    """What a player received in the last seconds before their death: health given back, and
    damage a shield took for them."""

    fight_id: int
    order: int
    healed: int
    shielded: int


class ExternalFacts(Frozen):
    """The state, at a counted death, of a defensive another player could give. `owner_dead` is
    whether that player had died earlier in the pull and had cast nothing since."""

    fight_id: int
    order: int
    ability_id: int | None
    ability: str
    state: str
    seconds: float | None
    owner: str
    owner_server: str | None
    owner_dead: bool


class CardRows(Frozen):
    """What the cards read beside the night's own rows. `icons` holds the art of the defensives,
    by ability id: of every one judged at a death of any report, so of more than the cards name."""

    hits: tuple[HitFacts, ...] = ()
    healed: tuple[HealedFacts, ...] = ()
    externals: tuple[ExternalFacts, ...] = ()
    icons: dict[int, str] = {}


NO_CARD_ROWS = CardRows()

LAST_SECONDS = f"BETWEEN greatest(d.ts - {RUN_UP_MS}, coalesce(d.previous_ts + 1, 0)) AND d.ts"
"""The moments a card of the death `d` covers: a player brought back a few seconds before dying
again is read over their last life alone, as the core's `last_of_life` reads it."""


def _counted(scope_sql: str) -> str:
    """The counted deaths of the pulls `scope_sql` keeps, each with its player's previous one."""
    return f"""
counted AS (
  SELECT * FROM (
    SELECT k.report_code, k.fight_id, k.actor_id, k.ts, k.death_order, k.before_loss,
           lag(k.ts) OVER (
             PARTITION BY k.report_code, k.fight_id, k.actor_id ORDER BY k.ts
           ) AS previous_ts
    FROM (SELECT * FROM fights WHERE {scope_sql}) f
    JOIN death_kinds k ON k.report_code = f.report_code AND k.fight_id = f.fight_id
  )
  WHERE before_loss
)"""


def _read_hits(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[HitFacts, ...]:
    rows = records(
        con,
        f"""
WITH {_counted(scope_sql)}
SELECT d.fight_id, d.death_order AS "order", d.ts - t.ts AS ago_ms, t.ability_id,
       a.name AS ability, coalesce(t.amount, 0) + coalesce(t.absorbed, 0) AS took,
       coalesce(t.amount, 0) AS lost,
       CASE WHEN t.resource_actor = 2 AND t.max_hit_points > 0 THEN t.hit_points END AS life,
       CASE WHEN t.resource_actor = 2 AND t.hit_points IS NOT NULL AND t.max_hit_points > 0
            THEN t.max_hit_points END AS max_life
FROM counted d
JOIN damage_taken t
  ON t.report_code = d.report_code AND t.fight_id = d.fight_id AND t.target_id = d.actor_id
 AND t.ts {LAST_SECONDS}
 AND {TOOK_SOMETHING}
LEFT JOIN abilities a ON a.report_code = t.report_code AND a.ability_id = t.ability_id
ORDER BY d.fight_id, d.death_order, t.ts, t.seq
""",
        scope,
    )
    return tuple(HitFacts(**row) for row in rows)


def _read_healed(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[HealedFacts, ...]:
    rows = records(
        con,
        f"""
WITH {_counted(scope_sql)}
SELECT d.fight_id, d.death_order AS "order",
       coalesce(sum(h.amount) FILTER (WHERE h.event_type = 'heal'), 0)::BIGINT AS healed,
       coalesce(sum(h.amount) FILTER (WHERE h.event_type = 'absorbed'), 0)::BIGINT AS shielded
FROM counted d
JOIN healing h
  ON h.report_code = d.report_code AND h.fight_id = d.fight_id AND h.target_id = d.actor_id
 AND h.ts {LAST_SECONDS}
GROUP BY d.fight_id, d.death_order
ORDER BY d.fight_id, d.death_order
""",
        scope,
    )
    return tuple(HealedFacts(**row) for row in rows)


def _read_externals(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[ExternalFacts, ...]:
    """`dead` holds the owners who had died earlier in the pull: `fallen` is their last death
    before the one judged, and one who has cast since was brought back."""
    rows = records(
        con,
        f"""
WITH {_counted(scope_sql)},
given AS (
  SELECT d.report_code, d.fight_id, d.death_order, d.ts, x.owner_id, x.ability_id, x.name,
         x.state, x.seconds
  FROM counted d
  JOIN death_defensives x
    ON x.report_code = d.report_code AND x.fight_id = d.fight_id
   AND x.actor_id = d.actor_id AND x.ts = d.ts
  WHERE x.grp = 'external'
),
fallen AS (
  SELECT g.report_code, g.fight_id, g.ts, g.owner_id, max(k.ts) AS died_ts
  FROM (SELECT DISTINCT report_code, fight_id, ts, owner_id FROM given) g
  JOIN deaths k
    ON k.report_code = g.report_code AND k.fight_id = g.fight_id
   AND k.target_id = g.owner_id AND k.ts < g.ts
  GROUP BY g.report_code, g.fight_id, g.ts, g.owner_id
),
dead AS (
  SELECT l.report_code, l.fight_id, l.ts, l.owner_id
  FROM fallen l
  ANTI JOIN casts c
    ON c.report_code = l.report_code AND c.fight_id = l.fight_id AND c.source_id = l.owner_id
   AND c.event_type = 'cast' AND c.ts > l.died_ts AND c.ts <= l.ts
)
SELECT g.fight_id, g.death_order AS "order", g.ability_id, g.name AS ability, g.state,
       g.seconds, p.name AS owner, p.server AS owner_server, l.ts IS NOT NULL AS owner_dead
FROM given g
JOIN players p
  ON p.report_code = g.report_code AND p.fight_id = g.fight_id AND p.actor_id = g.owner_id
LEFT JOIN dead l
  ON l.report_code = g.report_code AND l.fight_id = g.fight_id AND l.ts = g.ts
 AND l.owner_id = g.owner_id
ORDER BY g.fight_id, g.death_order, g.name, g.ability_id, p.name, p.server, g.owner_id
""",
        scope,
    )
    return tuple(ExternalFacts(**row) for row in rows)


def read_card_rows(con: Connection, scope_sql: str, scope: Sequence[object]) -> CardRows:
    """The rows of the counted deaths of the pulls `scope_sql` keeps, in the order of the deaths
    and, for the hits, of time."""
    # The ids are those of every report's deaths: more art than these pulls' cards name.
    icons = con.execute(
        f"""
SELECT DISTINCT a.ability_id, a.icon
FROM (SELECT DISTINCT report_code FROM fights WHERE {scope_sql}) f
JOIN abilities a ON a.report_code = f.report_code
WHERE a.icon IS NOT NULL AND a.ability_id IN (SELECT ability_id FROM death_defensives)
ORDER BY a.ability_id
""",
        list(scope),
    ).fetchall()
    return CardRows(
        hits=_read_hits(con, scope_sql, scope),
        healed=_read_healed(con, scope_sql, scope),
        externals=_read_externals(con, scope_sql, scope),
        icons={int(ability_id): str(icon) for ability_id, icon in icons},
    )

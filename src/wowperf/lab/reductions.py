# ABOUTME: How much of a hit each player's defensive takes off, measured on our own nights' hits.
# ABOUTME: Then the blow that killed at each counted death, and whether that would have covered it.

from collections.abc import Collection, Iterable, Sequence
from statistics import median, quantiles

from wowperf.domain.base import Frozen
from wowperf.lab.glossary import Covers
from wowperf.storage.database import Connection, records

NEAR_DAYS = 28
"""Our nights this near the page's are measured with it. A patch can change a reduction, and
the log names no patch on a wipe."""

COVERED_HITS = 5
BARE_HITS = 20
"""The hits of one ability on one night that a pair needs, with the defensive up and with none."""

PAIRS = 3
MIDDLE_HALF = 0.10
"""A figure needs this many pairs, the middle half of them no further apart than this share."""

DAY_MS = 24 * 3600 * 1000


class ReductionRules(Frozen):
    """The rules of a figure, as the page states them."""

    near_days: int
    covered_hits: int
    bare_hits: int
    pairs: int
    spread_points: int


REDUCTION_RULES = ReductionRules(
    near_days=NEAR_DAYS,
    covered_hits=COVERED_HITS,
    bare_hits=BARE_HITS,
    pairs=PAIRS,
    spread_points=round(100 * MIDDLE_HALF),
)


class Removed(Frozen):
    """A pair: the share that a defensive, up alone, took off one ability's hits on a player on
    one night. `area` is whether those were its area hits."""

    player: str
    server: str | None
    spec: str
    defensive: str
    area: bool
    share: float


class FatalBlow(Frozen):
    """The hit a counted death was read on. `size` is all of it once reduced: what reached the
    player, what a shield absorbed and the overkill."""

    fight_id: int
    order: int
    size: int
    overkill: int
    area: bool


class Reduction(Frozen):
    """The share a player's defensive takes off an area hit, and off another. None where too few
    pairs, or too uneven, were found to give one."""

    covers: Covers
    area: float | None
    others: float | None


def read_removed(
    con: Connection, report_code: str, start_ms: int | None, listed: Collection[str]
) -> tuple[Removed, ...]:
    """Every pair of our nights near the report's, which starts at `start_ms`, at any boss. A
    report with no start is measured alone.

    `listed` names the defensives and the externals: a hit counts for one of them where no other
    is up, and as bare where none is. An aura is told by its name, since its id is not always
    that of the button.
    """
    rows = records(
        con,
        f"""
WITH pulls AS (
  SELECT report_code, fight_id FROM fights
  WHERE side = 'ours'
    AND (report_code = ? OR abs(report_start_ms - ?::BIGINT) <= {NEAR_DAYS * DAY_MS})
),
hits AS (
  SELECT t.report_code, t.fight_id, t.seq, t.target_id, p.name AS player, p.server, p.spec,
         t.ability_id, coalesce(t.is_aoe, false) AS area, t.buffs,
         (coalesce(t.amount, 0) + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0))::DOUBLE
           / t.unmitigated_amount AS kept
  FROM damage_taken t
  JOIN pulls USING (report_code, fight_id)
  JOIN players p
    ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND p.actor_id = t.target_id
  JOIN actors a
    ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
   AND a.actor_type = 'NPC'
  WHERE t.unmitigated_amount > 0 AND p.spec IS NOT NULL
),
worn AS (
  SELECT h.report_code, h.fight_id, h.seq, min(b.name) AS defensive,
         count(DISTINCT b.name) AS up
  FROM (
    SELECT report_code, fight_id, seq,
           try_cast(unnest(string_split(buffs, '.')) AS BIGINT) AS aura_id
    FROM hits
  ) h
  JOIN abilities b ON b.report_code = h.report_code AND b.ability_id = h.aura_id
  WHERE b.name IN (SELECT unnest(?::VARCHAR[]))
  GROUP BY h.report_code, h.fight_id, h.seq
),
sides AS (
  SELECT h.report_code, h.target_id, h.spec, h.ability_id, h.area, w.defensive,
         any_value(h.player) AS player, any_value(h.server) AS server,
         median(h.kept) AS kept, count(*) AS hits
  FROM hits h
  LEFT JOIN worn w USING (report_code, fight_id, seq)
  WHERE w.up IS NULL OR w.up = 1
  GROUP BY h.report_code, h.target_id, h.spec, h.ability_id, h.area, w.defensive
)
SELECT c.player, c.server, c.spec, c.defensive, c.area, 1 - c.kept / n.kept AS share
FROM sides c
JOIN sides n USING (report_code, target_id, spec, ability_id, area)
WHERE c.defensive IS NOT NULL AND c.hits >= {COVERED_HITS}
  AND n.defensive IS NULL AND n.hits >= {BARE_HITS} AND n.kept > 0
ORDER BY c.player, c.server, c.defensive, c.spec, c.area, c.report_code, c.ability_id
""",
        [report_code, start_ms, sorted(listed)],
    )
    return tuple(Removed(**row) for row in rows)


def read_fatal_blows(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[FatalBlow, ...]:
    """The blow of each counted death of the pulls `scope_sql` keeps: the last hit of the ability
    that killed, of the size the death was judged on. One the log gives no overkill is left
    out."""
    rows = records(
        con,
        f"""
SELECT d.fight_id, d.death_order AS "order", d.killing_hit AS size, t.overkill,
       coalesce(t.is_aoe, false) AS area
FROM (SELECT * FROM death_detail WHERE {scope_sql} AND before_loss) d
JOIN damage_taken t
  ON t.report_code = d.report_code AND t.fight_id = d.fight_id AND t.target_id = d.actor_id
 AND t.ability_id = d.killing_ability_id AND t.ts <= d.ts
 AND coalesce(t.amount, 0) + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0) = d.killing_hit
QUALIFY t.overkill > 0 AND row_number() OVER (
  PARTITION BY d.report_code, d.fight_id, d.death_order ORDER BY t.ts DESC, t.seq DESC
) = 1
ORDER BY d.fight_id, d.death_order
""",
        scope,
    )
    return tuple(FatalBlow(**row) for row in rows)


def reduction_of(pairs: Iterable[Removed], covers: Covers) -> Reduction:
    """What one player's defensive takes off, from its `pairs` in one specialisation."""
    found = [(pair.area, pair.share) for pair in pairs]
    if covers is Covers.AREA:
        return Reduction(
            covers=covers,
            area=_figure([share for area, share in found if area]),
            others=_figure([share for area, share in found if not area]),
        )
    figure = _figure([share for _, share in found])
    return Reduction(covers=covers, area=figure, others=figure)


def _figure(shares: Sequence[float]) -> float | None:
    if len(shares) < PAIRS:
        return None
    low, _, high = quantiles(shares, n=4, method="inclusive")
    return median(shares) if high - low <= MIDDLE_HALF else None


def enough(reduction: Reduction, blow: FatalBlow | None) -> bool | None:
    """Whether it takes more off that blow than its overkill, so that the player lives through
    it. None where that is unknown: no blow, no figure for its kind, or a defensive against magic
    alone, since the lab keeps no hit's school. One that does more than reduce is never said to
    fall short: a parry or more health may have covered what the figure does not."""
    if blow is None or reduction.covers is Covers.MAGIC:
        return None
    share = reduction.area if blow.area else reduction.others
    if share is None:
        return None
    if share * blow.size > blow.overkill:
        return True
    return None if reduction.covers is Covers.PART else False

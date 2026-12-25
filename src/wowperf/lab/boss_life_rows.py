# ABOUTME: Reads the damage behind the boss's life, and the adds, from the lab's database.
# ABOUTME: Our pulls and the kills beside them, by report and fight id; it names no player.

from collections.abc import Collection, Sequence

from wowperf.lab.boss_life import (
    LEAST_PULLS,
    STEP_MS,
    AddCopy,
    BossLives,
    LifeState,
    Moment,
    NightLives,
    PullLife,
    PullTotal,
    full_lives,
    life_left,
    night_state,
    read_pulls,
)
from wowperf.lab.database import Connection
from wowperf.lab.measures import PullKey

ON_THE_BOSS = """
  SELECT d.report_code, d.fight_id, d.ts - f.start_ms AS at_ms, d.amount
  FROM damage_done d
  JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
  JOIN actors a
    ON a.report_code = d.report_code AND a.fight_id = d.fight_id AND a.actor_id = d.target_id
  WHERE a.actor_type = 'NPC' AND a.sub_type = 'Boss' AND d.subtracts IS NOT TRUE
    AND f.encounter_id = ? AND f.difficulty = ?
"""
"""Each hit on a unit the log marks as a boss, by when it landed. Those units are read as one
life. A row that `subtracts` is a hit already counted; what a shield took and what went past a
death are in columns of their own, and neither takes life."""


def _named(pulls: Collection[PullKey]) -> list[str]:
    return sorted(f"{code}#{fight_id}" for code, fight_id in pulls)


def read_totals(con: Connection, encounter_id: int, difficulty: int) -> list[PullTotal]:
    """Every pull held of the boss at the difficulty, whoever's: a full life is read on them all,
    and a kill the page leaves out adds a number to it and names nothing."""
    rows = con.execute(
        f"""
WITH hits AS ({ON_THE_BOSS}),
dealt AS (SELECT report_code, fight_id, sum(amount) AS dealt FROM hits GROUP BY ALL)
SELECT f.report_code, f.fight_id, f.size, coalesce(d.dealt, 0)::BIGINT, f.boss_percentage
FROM fights f
LEFT JOIN dealt d ON d.report_code = f.report_code AND d.fight_id = f.fight_id
WHERE f.encounter_id = ? AND f.difficulty = ?
ORDER BY f.report_code, f.fight_id
""",
        [encounter_id, difficulty, encounter_id, difficulty],
    ).fetchall()
    return [PullTotal((code, fight), size, dealt, stated)
            for code, fight, size, dealt, stated in rows]


def _read_lives(
    con: Connection, encounter_id: int, difficulty: int, full: dict[PullKey, float]
) -> dict[PullKey, PullLife]:
    """The life at each step before the pull's loss, at its loss, and at each phase's opening."""
    rows = con.execute(
        f"""
WITH hits AS ({ON_THE_BOSS}),
going AS (
  SELECT DISTINCT report_code, fight_id, at_ms,
         sum(amount) OVER (PARTITION BY report_code, fight_id ORDER BY at_ms) AS dealt
  FROM hits
),
pulls AS (
  SELECT r.report_code, r.fight_id, r.reach_ms FROM pull_reach r
  WHERE r.report_code || '#' || r.fight_id IN (SELECT unnest(?))
),
moments AS (
  SELECT report_code, fight_id, 'step' AS kind, NULL::INTEGER AS phase_id,
         unnest(range(0, reach_ms, {STEP_MS})) AS at_ms
  FROM pulls
  UNION ALL
  SELECT report_code, fight_id, 'end', NULL, reach_ms FROM pulls
  UNION ALL
  SELECT p.report_code, p.fight_id, 'opening', o.phase_id, o.opened_at_ms
  FROM pulls p
  JOIN phase_openings o ON o.report_code = p.report_code AND o.fight_id = p.fight_id
  WHERE o.opened_at_ms < p.reach_ms
)
SELECT m.report_code, m.fight_id, m.kind, m.phase_id, m.at_ms::BIGINT,
       coalesce(g.dealt, 0)::BIGINT
FROM moments m
ASOF LEFT JOIN going g
  ON g.report_code = m.report_code AND g.fight_id = m.fight_id AND m.at_ms >= g.at_ms
ORDER BY m.report_code, m.fight_id, m.kind, m.at_ms, m.phase_id
""",
        [encounter_id, difficulty, _named(full)],
    ).fetchall()
    steps: dict[PullKey, list[float]] = {pull: [] for pull in full}
    openings: dict[PullKey, dict[int, Moment]] = {pull: {} for pull in full}
    ends: dict[PullKey, Moment] = {}
    for code, fight_id, kind, phase_id, at_ms, dealt in rows:
        pull = (code, fight_id)
        left = life_left(dealt, full[pull])
        if kind == "step":
            steps[pull].append(left)
        elif kind == "end":
            ends[pull] = Moment(at_ms, left)
        else:
            openings[pull][phase_id] = Moment(at_ms, left)
    return {
        pull: PullLife(steps=tuple(steps[pull]), end=end, openings=openings[pull])
        for pull, end in ends.items()
    }


def read_boss_lives(
    con: Connection,
    encounter_id: int,
    difficulty: int,
    nights: Sequence[str],
    kills: Collection[PullKey],
) -> BossLives:
    """The boss's life on every pull of our `nights` and on the `kills` beside them, each left
    out where it does not end at the health the log states."""
    totals = read_totals(con, encounter_id, difficulty)
    full = full_lives(totals)
    ours = {night: [t for t in totals if t.pull[0] == night] for night in nights}
    states = {night: night_state(found, full) for night, found in ours.items()}
    agreeing = {night: read_pulls(found, full) for night, found in ours.items()}
    read = {
        night: found if states[night] is LifeState.READ else {}
        for night, found in agreeing.items()
    }
    theirs = read_pulls([total for total in totals if total.pull in kills], full)
    lives = _read_lives(
        con, encounter_id, difficulty,
        {pull: life for found in (*read.values(), theirs) for pull, life in found.items()},
    )
    beside = {pull: life for pull, life in lives.items() if pull in theirs}
    unsized = {night: sum(t.size not in full for t in found) for night, found in ours.items()}
    return BossLives(
        nights={
            night: NightLives(
                state=states[night],
                pulls={pull: life for pull, life in lives.items() if pull in read[night]},
                unproven=len(ours[night]) - len(agreeing[night]) - unsized[night],
                unsized=unsized[night],
            )
            for night in nights
        },
        kills=beside if len(beside) >= LEAST_PULLS else {},
        unread_kills=len(kills) - len(beside),
    )


def read_add_copies(
    con: Connection, encounter_id: int, difficulty: int, pulls: Collection[PullKey]
) -> list[AddCopy]:
    """Every add that arrived in `pulls` by the loss, with the damage it had taken by then."""
    rows = con.execute(
        """
WITH dealt AS (
  SELECT d.report_code, d.fight_id, d.target_id, coalesce(d.target_instance, 0) AS instance,
         sum(d.amount) AS dealt
  FROM damage_done d
  JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
  JOIN pull_reach r ON r.report_code = d.report_code AND r.fight_id = d.fight_id
  WHERE d.subtracts IS NOT TRUE AND d.ts <= f.start_ms + r.reach_ms
    AND d.report_code || '#' || d.fight_id IN (SELECT unnest(?))
  GROUP BY ALL
)
SELECT b.report_code, b.fight_id, b.game_id, b.name, f.size, b.wave, b.arrival_ms,
       CASE WHEN b.death_ms <= r.reach_ms THEN b.death_ms END, r.reach_ms,
       coalesce(d.dealt, 0)::BIGINT
FROM boss_adds b
JOIN fights f ON f.report_code = b.report_code AND f.fight_id = b.fight_id
JOIN pull_reach r ON r.report_code = b.report_code AND r.fight_id = b.fight_id
LEFT JOIN dealt d
  ON d.report_code = b.report_code AND d.fight_id = b.fight_id AND d.target_id = b.actor_id
 AND d.instance = b.instance
WHERE b.encounter_id = ? AND b.difficulty = ? AND b.arrival_ms <= r.reach_ms
  AND b.report_code || '#' || b.fight_id IN (SELECT unnest(?))
ORDER BY b.report_code, b.fight_id, b.arrival_ms, b.actor_id, b.instance
""",
        [_named(pulls), encounter_id, difficulty, _named(pulls)],
    ).fetchall()
    return [AddCopy((code, fight_id), *rest) for code, fight_id, *rest in rows]

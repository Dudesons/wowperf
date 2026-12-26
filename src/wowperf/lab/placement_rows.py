# ABOUTME: Reads how players move: yards second by second, and window by window of each phase.
# ABOUTME: From the positions the log puts on their casts and on the hits they take.

from collections.abc import Iterable, Mapping, Sequence
from typing import NamedTuple

from wowperf.lab.database import Connection
from wowperf.lab.placement import SECOND_MS, WINDOW_MS, Moment, Run, moments_of
from wowperf.lab.player_measures import Alive, Seat
from wowperf.lab.player_rows import SEATS, PlayerRows, read_teammates, seats_of

PLACED_SECONDS = 3
"""A window is read where the log tells how far the player went in so many of its seconds."""

LOST_SECONDS = 3
"""A place older than this says nothing of how far a player moved since."""


class Step(NamedTuple):
    """Where a player was in one second of the pull, in yards, and how far they moved a second
    since the last place the log gives; None where that is too old."""

    second: int
    x: float
    y: float
    yards: float | None


STEPS = f"""
{SEATS},
places AS (
  SELECT s.report_code, s.fight_id, s.actor_id, (p.ts - f.start_ms) // {SECOND_MS} AS second,
         avg(p.x) / 100 AS x, avg(p.y) / 100 AS y
  FROM seats s
  JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
  JOIN positions p ON p.report_code = s.report_code AND p.fight_id = s.fight_id
   AND p.actor_id = s.actor_id AND p.ts BETWEEN f.start_ms AND f.start_ms + s.alive_ms
  GROUP BY ALL
),
steps AS (
  SELECT *, second - lag(second) OVER one AS since,
         sqrt((x - lag(x) OVER one) ** 2 + (y - lag(y) OVER one) ** 2) AS moved
  FROM places WINDOW one AS (PARTITION BY report_code, fight_id, actor_id ORDER BY second)
),
paces AS (
  SELECT report_code, fight_id, actor_id,
         unnest(range(second - since + 1, second + 1)) AS second, moved / since AS yards
  FROM steps WHERE since <= {LOST_SECONDS}
)"""
"""Each player's places, then `paces`: how far they went in each second, those between two places
near enough in time included."""


def paces_of(steps: Iterable[Step]) -> dict[int, float]:
    """How far a player moved in each second told by `steps`, in their order: those between two
    places near enough in time went at one speed."""
    found: dict[int, float] = {}
    last = 0
    for step in steps:
        if step.yards is not None:
            found.update(dict.fromkeys(range(last + 1, step.second + 1), step.yards))
        last = step.second
    return found


def read_steps(con: Connection, alive: Sequence[Alive]) -> dict[Seat, list[Step]]:
    found: dict[Seat, list[Step]] = {}
    for code, fight, actor, *step in con.execute(
        f"WITH {STEPS} SELECT report_code, fight_id, actor_id, second, x, y, "
        f"CASE WHEN since <= {LOST_SECONDS} THEN moved / since END FROM steps ORDER BY ALL",
        seats_of(alive),
    ).fetchall():
        found.setdefault((code, fight, actor), []).append(Step(*step))
    return found


def read_runs(con: Connection, alive: Sequence[Alive]) -> list[Run]:
    """Each player's yards in every window they lived whole, three seconds of it told at least.
    A window counts from the phase's start, or the pull's on a boss that names no phase."""
    rows = con.execute(
        f"""
WITH {STEPS},
windows AS (
  SELECT w.report_code, w.fight_id, w.phase_id, w.start_ms - f.start_ms AS start_ms,
         w.end_ms - f.start_ms AS end_ms, v.lived_ms
  FROM phase_windows w
  JOIN phase_visits v
    ON v.report_code = w.report_code AND v.fight_id = w.fight_id AND v.seq = w.seq
  JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id
),
placed AS (
  SELECT p.*, s.alive_ms, w.phase_id, coalesce(w.start_ms, 0) AS from_ms, w.end_ms,
         p.second * {SECOND_MS} - coalesce(w.start_ms, 0) + coalesce(w.lived_ms, 0) AS in_phase_ms
  FROM paces p
  JOIN seats s ON s.report_code = p.report_code AND s.fight_id = p.fight_id
   AND s.actor_id = p.actor_id
  LEFT JOIN windows w ON w.report_code = p.report_code AND w.fight_id = p.fight_id
   AND p.second * {SECOND_MS} >= w.start_ms AND p.second * {SECOND_MS} < w.end_ms
)
SELECT report_code, fight_id, actor_id, phase_id, (in_phase_ms // {WINDOW_MS})::INTEGER AS win,
       (min(second * {SECOND_MS} - in_phase_ms) + win * {WINDOW_MS})::INTEGER AS at_ms,
       {WINDOW_MS // SECOND_MS} * avg(yards) AS yards
FROM placed
GROUP BY report_code, fight_id, actor_id, phase_id, win
HAVING count(yards) >= {PLACED_SECONDS} AND at_ms >= min(from_ms)
   AND at_ms + {WINDOW_MS} <= min(least(alive_ms, coalesce(end_ms, alive_ms)))
ORDER BY ALL
""",
        seats_of(alive),
    ).fetchall()
    return [
        Run((code, fight, actor), phase_id, window, at_ms, yards)
        for code, fight, actor, phase_id, window, at_ms, yards in rows
    ]


class PlacementRows(NamedTuple):
    """How the raider and their peers move, on every night and kill of the page, and the moments
    of each of the raid's others on the page's night. `others` is empty where no kill says who
    runs more than whom."""

    steps: Mapping[Seat, Sequence[Step]]
    runs: Sequence[Run]
    others: Sequence[Sequence[Moment]]


def read_placement(con: Connection, rows: PlayerRows) -> PlacementRows:
    alive = (*rows.ours, *rows.peers)
    mates = read_teammates(con, rows.choice) if rows.kills else []
    everyone = {each.seat: each for mate in mates for each in (*mate.ours, *mate.peers)}
    by_seat: dict[Seat, list[Run]] = {}
    for run in read_runs(con, list(everyone.values())) if everyone else ():
        by_seat.setdefault(run.seat, []).append(run)

    def of(players: Sequence[Alive]) -> list[Run]:
        return [run for each in players for run in by_seat.get(each.seat, ())]

    return PlacementRows(
        steps=read_steps(con, alive), runs=read_runs(con, alive),
        others=[moments_of(of(mate.ours), of(mate.peers)) for mate in mates],
    )

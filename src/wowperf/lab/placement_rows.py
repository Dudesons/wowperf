# ABOUTME: Reads how players move, second by second and window by window, and what is around them:
# ABOUTME: who strikes a tank, where the bosses strike, what is cast, and what hits the raider.

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from typing import NamedTuple

from wowperf.lab.glossary import MELEE
from wowperf.lab.measures import PullKey
from wowperf.lab.placement import (
    LEAP_YARDS,
    SECOND_MS,
    WINDOW_MS,
    Moves,
    Run,
    Swing,
    held_in,
    moves_of,
    seldom,
)
from wowperf.lab.player_measures import Alive, Seat
from wowperf.lab.player_rows import (
    SEATS,
    Enemy,
    PlayerRows,
    enemies_of,
    read_teammates,
    seats_of,
)
from wowperf.storage.database import Connection

PLACED_SECONDS = 3
"""A window is read where the log tells how far the player went in so many of its seconds."""

LOST_SECONDS = 3
"""A place older than this says nothing of how far a player moved since."""

HELD_MS = 10_000
"""Who strikes a tank as a window opens is read on so long before it."""


class Step(NamedTuple):
    """Where a player was in one second of the pull, in yards, and how far they moved a second
    since the last place the log gives; None where that is too old."""

    second: int
    x: float
    y: float
    yards: float | None


class Strike(NamedTuple):
    """A boss's melee hit on somebody, and where that player stood, in yards."""

    game_id: int
    at_ms: int
    x: float
    y: float


class Seen(NamedTuple):
    """When one ability came in each pull. Of several ids that share its name, the one seen
    most."""

    ability_id: int
    at: Sequence[tuple[PullKey, int]]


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


def read_swings(con: Connection, alive: Sequence[Alive]) -> dict[Seat, list[Swing]]:
    """The melee hits each tank among the players took from an enemy while alive, in order."""
    found: dict[Seat, list[Swing]] = {}
    for code, fight, actor, *swing in con.execute(
        f"""
WITH {SEATS}
SELECT s.report_code, s.fight_id, s.actor_id, t.ts - f.start_ms, a.game_id,
       coalesce(a.sub_type = 'Boss', false)
FROM seats s
JOIN players p
  ON p.report_code = s.report_code AND p.fight_id = s.fight_id AND p.actor_id = s.actor_id
 AND p.role = 'tank'
JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
JOIN damage_taken t
  ON t.report_code = s.report_code AND t.fight_id = s.fight_id AND t.target_id = s.actor_id
 AND t.ability_id = {MELEE} AND t.ts <= f.start_ms + s.alive_ms
JOIN actors a
  ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
WHERE a.actor_type = 'NPC'
ORDER BY s.report_code, s.fight_id, s.actor_id, t.ts, t.seq
""",
        seats_of(alive),
    ).fetchall():
        found.setdefault((code, fight, actor), []).append(Swing(*swing))
    return found


def read_strikes(con: Connection, pulls: Iterable[PullKey]) -> dict[PullKey, list[Strike]]:
    """Where each boss of the pulls strikes somebody in melee, in order: a player it hits
    stands at its feet, while `caster_places` says where it stood only as it cast, and nothing of
    a pull fetched before the lab asked for that."""
    asked = sorted(set(pulls))
    found: dict[PullKey, list[Strike]] = {}
    for code, fight, *strike in con.execute(
        f"""
WITH pulls AS (SELECT unnest(?) AS report_code, unnest(?) AS fight_id)
SELECT t.report_code, t.fight_id, a.game_id, t.ts - f.start_ms, t.x / 100, t.y / 100
FROM pulls p
JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id
JOIN damage_taken t
  ON t.report_code = p.report_code AND t.fight_id = p.fight_id AND t.ability_id = {MELEE}
JOIN actors a
  ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
WHERE a.actor_type = 'NPC' AND a.sub_type = 'Boss'
  AND t.resource_actor = 2 AND t.x IS NOT NULL AND t.y IS NOT NULL
ORDER BY t.report_code, t.fight_id, t.ts, t.seq
""",
        [[code for code, _ in asked], [fight for _, fight in asked]],
    ).fetchall():
        found.setdefault((code, fight), []).append(Strike(*strike))
    return found


def _seldom_seen(
    rows: Sequence[tuple[str, int, str, int, int]], alive: Sequence[Alive]
) -> dict[str, Seen]:
    """What says something of the moment it comes in, by name: `rows` are the pull, the name,
    the moment and the id."""
    lengths = {(each.seat[0], each.seat[1]): each.alive_ms for each in alive}
    kept = seldom((((code, fight), name, at_ms) for code, fight, name, at_ms, _ in rows), lengths)
    found = {}
    for name in sorted(kept):
        here = [row for row in rows if row[2] == name]
        ids = Counter(row[4] for row in here)
        found[name] = Seen(
            max(ids, key=lambda each: (ids[each], -each)),
            [
                ((code, fight), at_ms) for code, fight, _, at_ms, _ in here
                if at_ms < lengths[code, fight]
            ],
        )
    return found


def read_casts(con: Connection, alive: Sequence[Alive]) -> dict[str, Seen]:
    """What the enemies cast while the raider was alive, all through a cast's start aside, those
    seen too often to say anything of a moment left out. One pull each. The log also files casts
    under the environment, whose game id is nought: our own Anti-Magic Zones are among them."""
    return _seldom_seen(
        con.execute(
            f"""
WITH {SEATS}
SELECT s.report_code, s.fight_id, b.name, c.ts - f.start_ms, c.ability_id
FROM seats s
JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
JOIN enemy_casts c ON c.report_code = s.report_code AND c.fight_id = s.fight_id
JOIN actors a
  ON a.report_code = c.report_code AND a.fight_id = c.fight_id AND a.actor_id = c.source_id
 AND a.actor_type = 'NPC' AND a.game_id <> 0
JOIN abilities b ON b.report_code = c.report_code AND b.ability_id = c.ability_id
WHERE c.event_type = 'cast' AND b.name IS NOT NULL
ORDER BY s.report_code, s.fight_id, c.ts, c.seq
""",
            seats_of(alive),
        ).fetchall(),
        alive,
    )


def read_hits(con: Connection, alive: Sequence[Alive]) -> dict[str, Seen]:
    """The direct hits of an enemy on the raider while alive, those that come too often to say
    anything of a moment left out. One pull each."""
    return _seldom_seen(
        con.execute(
            f"""
WITH {SEATS}
SELECT s.report_code, s.fight_id, b.name, t.ts - f.start_ms, t.ability_id
FROM seats s
JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
JOIN damage_taken t
  ON t.report_code = s.report_code AND t.fight_id = s.fight_id AND t.target_id = s.actor_id
JOIN actors a
  ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
JOIN abilities b ON b.report_code = t.report_code AND b.ability_id = t.ability_id
WHERE a.actor_type = 'NPC' AND NOT coalesce(t.tick, false) AND b.name IS NOT NULL
ORDER BY s.report_code, s.fight_id, t.ts, t.seq
""",
            seats_of(alive),
        ).fetchall(),
        alive,
    )


def read_runs(
    con: Connection, alive: Sequence[Alive],
    swings: Mapping[Seat, Sequence[Swing]] | None = None,
) -> list[Run]:
    """Each player's yards in every window they lived whole, three seconds of it told at least
    that are no leap. A window counts from the phase's start, or the pull's on a boss that names
    no phase. `swings` are the players' own, where they are read already."""
    struck = read_swings(con, alive) if swings is None else swings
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
       {WINDOW_MS // SECOND_MS} * avg(yards) FILTER (yards < {LEAP_YARDS}) AS yards,
       max(yards) AS fastest, arg_max(second, (yards, -second))::INTEGER AS fastest_at
FROM placed
GROUP BY report_code, fight_id, actor_id, phase_id, win
HAVING count(*) FILTER (yards < {LEAP_YARDS}) >= {PLACED_SECONDS} AND at_ms >= min(from_ms)
   AND at_ms + {WINDOW_MS} <= min(least(alive_ms, coalesce(end_ms, alive_ms)))
ORDER BY ALL
""",
        seats_of(alive),
    ).fetchall()
    return [
        Run(
            (code, fight, actor), phase_id, window, at_ms, yards, fastest, fastest_at,
            held_in(struck.get((code, fight, actor), ()), at_ms - HELD_MS, at_ms),
        )
        for code, fight, actor, phase_id, window, at_ms, yards, fastest, fastest_at in rows
    ]


class PlacementRows(NamedTuple):
    """How the raider and their peers move, on every night and kill of the page, and the moments
    of each of the raid's others on the page's night. `others` is empty where no kill says who
    moves more than whom. `swings` are the raider's and their peers', where they are tanks. The
    last three are of the page's night, but `strikes`, of its kills too; `casts` and `hits`
    are by name, and `hits` those the raider takes."""

    steps: Mapping[Seat, Sequence[Step]]
    runs: Sequence[Run]
    others: Sequence[Moves]
    swings: Mapping[Seat, Sequence[Swing]]
    enemies: Mapping[int, Enemy]
    strikes: Mapping[PullKey, Sequence[Strike]]
    casts: Mapping[str, Seen]
    hits: Mapping[str, Seen]


def read_placement(con: Connection, rows: PlayerRows) -> PlacementRows:
    alive = (*rows.ours, *rows.peers)
    mates = read_teammates(con, rows.choice) if rows.kills else []
    everyone = {each.seat: each for mate in mates for each in (*mate.ours, *mate.peers)}
    by_seat: dict[Seat, list[Run]] = {}
    for run in read_runs(con, list(everyone.values())) if everyone else ():
        by_seat.setdefault(run.seat, []).append(run)

    def of(players: Sequence[Alive]) -> list[Run]:
        return [run for each in players for run in by_seat.get(each.seat, ())]

    tonight = [each for each in rows.ours if each.seat[0] == rows.choice.report_code]
    swings = read_swings(con, alive)
    strikes = read_strikes(con, ((each.seat[0], each.seat[1]) for each in (*tonight, *rows.peers)))
    met = {swing.game_id for each in swings.values() for swing in each}
    met |= {strike.game_id for each in strikes.values() for strike in each}
    return PlacementRows(
        steps=read_steps(con, alive), runs=read_runs(con, alive, swings),
        others=[moves_of(of(mate.ours), of(mate.peers)) for mate in mates],
        swings=swings, enemies=enemies_of(con, alive, met), strikes=strikes,
        casts=read_casts(con, tonight), hits=read_hits(con, tonight),
    )

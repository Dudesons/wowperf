# ABOUTME: Reads who started each pull with a combat potion on, from the bands of buffs.
# ABOUTME: A pull too short or whose buffs were never read gives nobody, and is counted.

from collections.abc import Collection, Sequence
from typing import NamedTuple

from wowperf.lab.level import kills_near
from wowperf.lab.measures import NightMeasures, PullKey
from wowperf.lab.night_measures import COMPARED_PULLS, OURS_ON, compared_scope, read_apart
from wowperf.lab.nights import Night
from wowperf.lab.player_measures import Seat
from wowperf.lab.prepull import OPENING_MS, Start, Starter, prepull_measure, start_of
from wowperf.storage.database import Connection

NAMED_PULLS = "report_code || '#' || fight_id IN (SELECT unnest(?))"


class NightPrepull(NamedTuple):
    """The starts of every pull read of `nights`, the page's own last, and of the near kills, of
    which `kills` were read. `short` and `unread` count the pulls of the page's own night left
    out, one both too short and never read being short."""

    nights: tuple[Night, ...]
    starters: tuple[Starter, ...]
    kills: int
    short: int
    unread: int


def _read(
    con: Connection, pulls: str, scope: Sequence[object], potions: Collection[int]
) -> list[Starter]:
    """The players of the pulls that `pulls`, a condition `scope` fills, keeps."""
    rows = con.execute(
        f"""
SELECT f.report_code, f.fight_id, p.actor_id, p.name, p.server, p.role,
       min(b.start_ms) - any_value(f.start_ms) AS first_ms
FROM (SELECT * FROM fights WHERE {pulls} AND end_ms - start_ms >= {OPENING_MS}) f
JOIN upkeep_pulls u ON u.report_code = f.report_code AND u.fight_id = f.fight_id
JOIN players p ON p.report_code = f.report_code AND p.fight_id = f.fight_id
LEFT JOIN buff_bands b
  ON b.report_code = f.report_code AND b.fight_id = f.fight_id AND b.target_id = p.actor_id
 AND b.ability_id IN (SELECT unnest(?))
GROUP BY f.report_code, f.fight_id, p.actor_id, p.name, p.server, p.role
ORDER BY f.report_code, f.fight_id, p.actor_id
""",
        [*scope, sorted(potions)],
    ).fetchall()
    return [
        Starter((code, fight, actor), name, server, role, start_of(first_ms))
        for code, fight, actor, name, server, role, first_ms in rows
    ]


def read_prepull(
    con: Connection, measures: NightMeasures, potions: Collection[int]
) -> NightPrepull:
    """The starts over the nights `measures` compares and the same kills near the last."""
    at = measures.encounter_id, measures.difficulty
    nights = [night.report_code for night in measures.nights]
    kills = frozenset(kills_near(con, nights[-1], *at))
    starters = _read(con, COMPARED_PULLS, compared_scope(*at, nights, kills), potions)
    left_out = con.execute(
        f"""
SELECT count(*) FILTER (WHERE f.end_ms - f.start_ms < {OPENING_MS}),
       count(*) FILTER (WHERE f.end_ms - f.start_ms >= {OPENING_MS} AND u.fight_id IS NULL)
FROM (SELECT * FROM fights WHERE {OURS_ON}) f
LEFT JOIN upkeep_pulls u ON u.report_code = f.report_code AND u.fight_id = f.fight_id
""",
        [*at, nights[-1:]],
    ).fetchall()
    [(short, unread)] = left_out
    return NightPrepull(
        nights=measures.nights, starters=tuple(starters),
        kills=len({each.seat[:2] for each in starters} & kills), short=short, unread=unread,
    )


def with_prepull(measures: NightMeasures, prepull: NightPrepull) -> NightMeasures:
    """The night's measures with the potion's last, where a pull of the page's own night was
    read."""
    measure = prepull_measure(prepull.starters)
    tonight = measures.nights[-1].report_code
    if not any(code == tonight for code, _ in measure.parts):
        return measures
    return measures.model_copy(
        update={"readings": (*measures.readings, read_apart(measure, measures.nights))}
    )


def read_starts(
    con: Connection, pulls: Collection[PullKey], potions: Collection[int]
) -> dict[Seat, Start]:
    """How each player of `pulls` started, but for the pulls too short or never read."""
    named = sorted(f"{code}#{fight_id}" for code, fight_id in pulls)
    return {each.seat: each.start for each in _read(con, NAMED_PULLS, [named], potions)}

# ABOUTME: Reads one boss's night from the lab's views, for our side only, and picks the boss.
# ABOUTME: The page's facts come from tested views; nothing here judges or computes a figure.

from collections.abc import Sequence
from typing import Any, NamedTuple

from wowperf.lab.night_model import (
    DeathFacts,
    KillerFacts,
    NightRows,
    PooledFacts,
    PullFacts,
)
from wowperf.lab.store import Connection

OURS = "report_code = ? AND side = 'ours' AND encounter_id = ? AND difficulty = ?"
"""The page's scope: one report, our side, one boss, one difficulty. No other guild's row
passes it, which is how no name of theirs reaches the page."""


class BossPulls(NamedTuple):
    encounter_id: int
    boss_name: str
    pulls: int


def bosses_in(con: Connection, report_code: str) -> tuple[BossPulls, ...]:
    """Our bosses in the report, in the order each was first pulled, with their pull counts."""
    rows = con.execute(
        "SELECT encounter_id, any_value(boss_name), count(*) FROM fights "
        "WHERE report_code = ? AND side = 'ours' "
        "GROUP BY encounter_id ORDER BY min(start_ms)",
        [report_code],
    ).fetchall()
    return tuple(
        BossPulls(int(encounter), str(name), int(pulls)) for encounter, name, pulls in rows
    )


def choose_boss(report_code: str, bosses: Sequence[BossPulls], boss: int | None) -> BossPulls:
    """The boss the page is drawn for: the one named, or the report's only one."""
    if not bosses:
        raise ValueError(
            f"Report {report_code} is not in the lab database; fetch it with "
            f"`wowperf lab provision {report_code}`, or rebuild it from the raw store with "
            f"`wowperf lab load {report_code}`"
        )
    listing = "; ".join(
        f"{b.encounter_id} {b.boss_name} ({b.pulls} pull{'' if b.pulls == 1 else 's'})"
        for b in bosses
    )
    if boss is None:
        if len(bosses) == 1:
            return bosses[0]
        raise ValueError(
            f"Report {report_code} holds several bosses; name one with --boss: {listing}"
        )
    for candidate in bosses:
        if candidate.encounter_id == boss:
            return candidate
    raise ValueError(f"Report {report_code} holds no boss {boss}; it holds: {listing}")


def read_night(con: Connection, report_code: str, boss: BossPulls) -> NightRows:
    """Everything the page draws for `boss`, at the difficulty of its first pull."""
    first = con.execute(
        "SELECT difficulty, report_start_ms FROM fights WHERE report_code = ? AND side = 'ours' "
        "AND encounter_id = ? ORDER BY start_ms LIMIT 1",
        [report_code, boss.encounter_id],
    ).fetchone()
    if first is None:
        raise ValueError(f"Report {report_code} holds no pull of boss {boss.encounter_id}")
    difficulty, report_start_ms = int(first[0]), first[1]
    scope = [report_code, boss.encounter_id, difficulty]

    # Each query names its columns after the fields of the facts it fills.
    pulls = _records(
        con,
        "SELECT fight_id, kill, boss_percentage, start_ms, end_ms, deaths_before_loss, "
        f"lost_at_ms FROM wipe_summary WHERE {OURS} ORDER BY start_ms",
        scope,
    )
    deaths = _records(
        con,
        'SELECT fight_id, death_order AS "order", at_ms, is_loss, kind, name AS player, '
        "ability_name AS ability, max_hit_points, killing_hit, window_damage "
        f"FROM death_detail WHERE {OURS} AND before_loss ORDER BY fight_id, death_order",
        scope,
    )
    killers = _records(
        con,
        "SELECT ability_name AS ability, scripted, one_shot, burst, attrition, unjudged "
        f"FROM killing_abilities WHERE {OURS}",
        scope,
    )
    pooled = _records(
        con,
        'SELECT grp AS "group", name AS player, ability_name AS ability, deaths, ready, held, '
        f"faded, pressed, cooldown, unjudged, unseen FROM pooled_defensives WHERE {OURS} "
        "AND grp IN ('own', 'consumable')",
        scope,
    )
    left_out = _records(
        con,
        "SELECT fight_id FROM fights WHERE report_code = ? AND side = 'ours' "
        "AND encounter_id = ? AND difficulty <> ? ORDER BY start_ms",
        scope,
    )
    return NightRows(
        report_code=report_code, boss=boss.boss_name, difficulty=difficulty,
        report_start_ms=report_start_ms,
        pulls=tuple(PullFacts(**row) for row in pulls),
        deaths=tuple(DeathFacts(**row) for row in deaths),
        killers=tuple(KillerFacts(**row) for row in killers),
        pooled=tuple(PooledFacts(**row) for row in pooled),
        left_out=tuple(int(row["fight_id"]) for row in left_out),
    )


def _records(con: Connection, sql: str, params: Sequence[object]) -> list[dict[str, Any]]:
    """Each row of a query as a dict keyed by its column names."""
    cursor = con.execute(sql, list(params))
    names = [column[0] for column in cursor.description or ()]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]

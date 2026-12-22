# ABOUTME: Reads one boss's night from the lab's views, for our side only, and picks the boss.
# ABOUTME: The page's facts come from tested views; nothing here judges or computes a figure.

from collections.abc import Sequence
from pathlib import Path
from typing import Any, NamedTuple

import duckdb

from wowperf.lab.egg_model import EggFacts, EggRows, ViperFacts
from wowperf.lab.egg_rules import NO_EGGS, EggRule, EggRules, load_egg_rules
from wowperf.lab.night_model import (
    DeathFacts,
    KillerFacts,
    NightRows,
    PooledFacts,
    PullFacts,
    build_night_page,
)
from wowperf.lab.pages.render import render_night_page
from wowperf.lab.store import Connection, StoreError, connect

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


def read_eggs(
    con: Connection, rule: EggRule | None, scope_sql: str, scope: Sequence[object]
) -> EggRows | None:
    """The eggs and the vipers of the pulls `scope_sql` keeps, under the boss's entry; None
    on a boss with no entry, or at a difficulty its entry does not list, whose page has no
    eggs section."""
    if rule is None:
        return None
    eggs = records(
        con,
        "SELECT report_code, fight_id, series, carrier, applied_ms, pickup_ms, pickup_x, "
        "pickup_y, quarter, also_quarters, end_ms, outcome, cause, hatched_after_stage_one "
        "FROM egg_detail "
        f"WHERE {scope_sql} ORDER BY report_code, fight_id, coalesce(applied_ms, end_ms), "
        "carrier",
        scope,
    )
    vipers = records(
        con,
        "SELECT report_code, fight_id, arrived FROM stage_one_arrivals "
        f"WHERE {scope_sql} AND game_id = ? ORDER BY report_code, fight_id",
        [*scope, rule.viper],
    )
    return EggRows(
        rule=rule,
        eggs=tuple(EggFacts(**row) for row in eggs),
        vipers=tuple(ViperFacts(**row) for row in vipers),
    )


def read_night(
    con: Connection, report_code: str, boss: BossPulls, eggs: EggRules = NO_EGGS
) -> NightRows:
    """Everything the page draws for `boss`, at the difficulty of its first pull.

    The wipe-call rule is read from that first pull too: one load reads a whole
    report under one data file, so every pull of the boss carries the same rule.
    The eggs are read under the boss's entry in `eggs`, the data file as it is now.
    """
    first = con.execute(
        "SELECT difficulty, report_start_ms, wipe_call_suicide, wipe_call_lead_ms FROM fights "
        "WHERE report_code = ? AND side = 'ours' AND encounter_id = ? ORDER BY start_ms LIMIT 1",
        [report_code, boss.encounter_id],
    ).fetchone()
    if first is None:
        raise ValueError(f"Report {report_code} holds no pull of boss {boss.encounter_id}")
    difficulty, report_start_ms, suicide, lead_ms = int(first[0]), first[1], first[2], first[3]
    scope = [report_code, boss.encounter_id, difficulty]

    # Each query names its columns after the fields of the facts it fills.
    pulls = records(
        con,
        "SELECT fight_id, kill, boss_percentage, start_ms, end_ms, deaths_before_loss, "
        f"lost_at_ms, loss_reason FROM wipe_summary WHERE {OURS} ORDER BY start_ms",
        scope,
    )
    deaths = records(
        con,
        'SELECT fight_id, death_order AS "order", at_ms, is_loss, kind, name AS player, '
        "ability_name AS ability, max_hit_points, killing_hit, window_damage "
        f"FROM death_detail WHERE {OURS} AND before_loss ORDER BY fight_id, death_order",
        scope,
    )
    killers = records(
        con,
        "SELECT ability_name AS ability, killing_ability_id AS ability_id, scripted, one_shot, "
        "burst, attrition, fall, unjudged "
        f"FROM killing_abilities WHERE {OURS}",
        scope,
    )
    pooled = records(
        con,
        'SELECT grp AS "group", name AS player, ability_name AS ability, ability_id, deaths, '
        "ready, held, "
        f"faded, pressed, cooldown, unjudged, unseen FROM pooled_defensives WHERE {OURS} "
        "AND grp IN ('own', 'consumable')",
        scope,
    )
    left_out = records(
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
        suicide=suicide, lead_ms=lead_ms,
        eggs=read_eggs(con, eggs.rule_for(boss.encounter_id, difficulty), OURS, scope),
    )


def records(con: Connection, sql: str, params: Sequence[object]) -> list[dict[str, Any]]:
    """Each row of a query as a dict keyed by its column names."""
    cursor = con.execute(sql, list(params))
    names = [column[0] for column in cursor.description or ()]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


class NightPageFile(NamedTuple):
    path: Path
    left_out: tuple[int, ...]


def write_night_page(
    database: Path, report_code: str, boss: int | None, out: Path
) -> NightPageFile:
    """Read one boss's night from the database and write its page as `<code>-<encounter>.html`.

    Offline. A missing database is refused rather than created: `connect` would
    make an empty one, and the page would then report a report never loaded.
    """
    if not database.exists():
        raise ValueError(
            f"There is no lab database at {database}; fetch the report with "
            f"`wowperf lab provision {report_code}` first"
        )
    eggs = load_egg_rules()
    try:
        con = connect(database)
    except duckdb.Error as error:
        raise StoreError(f"The lab database at {database} could not be opened: {error}") from error
    try:
        chosen = choose_boss(report_code, bosses_in(con, report_code), boss)
        rows = read_night(con, report_code, chosen, eggs)
    except duckdb.Error as error:
        raise StoreError(f"Reading report {report_code} from {database} failed: {error}") from error
    finally:
        con.close()
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{report_code}-{chosen.encounter_id}.html"
    path.write_text(render_night_page(build_night_page(rows)), encoding="utf-8")
    return NightPageFile(path, rows.left_out)

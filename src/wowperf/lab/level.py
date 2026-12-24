# ABOUTME: Reads a night of ours as a point at a boss, and other guilds' kills chosen near it.
# ABOUTME: `lab references` and the boss page read the point one way; no other name is selected.

from typing import Any

from wowperf.lab.boss_model import (
    AddLifeFacts,
    ChosenKill,
    CountedDeathFacts,
    LevelRows,
    LevelState,
    OpeningFacts,
    PhaseTimeFacts,
    ReachFacts,
    TargetDamageFacts,
)
from wowperf.lab.comparable import (
    DEFAULT_COUNT,
    OurPoint,
    OurPull,
    ReferenceChoice,
    ReferencePull,
    choose,
    our_point,
)
from wowperf.lab.database import Connection, records

OTHERS = "side = 'others' AND encounter_id = ? AND difficulty = ?"
"""Every loaded kill of another guild at the boss and difficulty; the chosen ones are kept
in Python, where the choice is made."""


def our_pulls_at(
    con: Connection, encounter_id: int, difficulty: int
) -> tuple[str, list[OurPull]]:
    """Our latest night at the boss and difficulty, by its report's start then its code, the
    order the boss page names its latest night by; and each of its pulls' size and item
    level. The caller has checked that we have a pull there."""
    [(report_code,)] = con.execute(
        "SELECT report_code FROM fights "
        "WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? "
        "GROUP BY report_code "
        "ORDER BY max(coalesce(report_start_ms, 0)) DESC, report_code DESC LIMIT 1",
        [encounter_id, difficulty],
    ).fetchall()
    return str(report_code), _pulls_of(con, str(report_code), encounter_id, difficulty)


def _pulls_of(
    con: Connection, report_code: str, encounter_id: int, difficulty: int
) -> list[OurPull]:
    """Each pull's size and item level on one night of ours."""
    pulls = con.execute(
        "SELECT f.size, i.item_level FROM fights f "
        "LEFT JOIN pull_item_levels i "
        "ON i.report_code = f.report_code AND i.fight_id = f.fight_id "
        "WHERE f.side = 'ours' AND f.report_code = ? AND f.encounter_id = ? "
        "AND f.difficulty = ? ORDER BY f.fight_id",
        [report_code, encounter_id, difficulty],
    ).fetchall()
    return [OurPull(int(size), level) for size, level in pulls]


def our_reports(con: Connection) -> frozenset[str]:
    """Every report of ours, whatever the boss: none may be drawn as another guild's kill."""
    return frozenset(
        str(code)
        for (code,) in con.execute(
            "SELECT DISTINCT report_code FROM fights WHERE side = 'ours'"
        ).fetchall()
    )


def read_choice(con: Connection, point: OurPoint, count: int = DEFAULT_COUNT) -> ReferenceChoice:
    """The kills our point is read against, chosen from every loaded reference kill."""
    kills = [
        ReferencePull(**row)
        for row in records(
            con,
            "SELECT report_code, fight_id, encounter_id, difficulty, size, wcl_partition, "
            "guild_id, kill_start_ms, duration_ms, item_level, first_drawn_at, "
            "board_start_ms, guild_first_start_ms FROM reference_pulls",
            (),
        )
    ]
    return choose(kills, point, count)


def kills_near(
    con: Connection, report_code: str, encounter_id: int, difficulty: int
) -> frozenset[tuple[str, int]]:
    """The kills one night of ours is read against, by report and fight id, chosen as the boss
    page chooses them for our latest night; none where it would draw none."""
    pulls = _pulls_of(con, report_code, encounter_id, difficulty)
    if all(pull.item_level is None for pull in pulls):
        return frozenset()
    choice = read_choice(con, our_point(encounter_id, difficulty, report_code, pulls))
    if not choice.drawn:
        return frozenset()
    return frozenset((kill.report_code, kill.fight_id) for kill in choice.nearest)


def _chosen(
    con: Connection, sql: str, scope: list[object], keys: frozenset[tuple[str, int]]
) -> list[dict[str, Any]]:
    """The rows of the chosen kills alone."""
    return [
        row for row in records(con, sql, scope) if (row["report_code"], row["fight_id"]) in keys
    ]


def _partition_name(con: Connection, encounter_id: int, partition: int) -> str | None:
    """The partition's name as the latest draw's zone gave it, None where no draw kept one."""
    found = con.execute(
        "SELECT name FROM partitions WHERE encounter_id = ? AND wcl_partition = ?",
        [encounter_id, partition],
    ).fetchall()
    return str(found[0][0]) if found else None


def read_level(con: Connection, encounter_id: int, difficulty: int) -> LevelRows:
    """The kills of other guilds our latest night at the boss is read against, and their
    rows, or why there are none (design `2026-12-21-lab-references-design.md` sections 6
    and 7). The caller has checked that we have a pull there.

    A kill's deaths are read without the dying player's name or server: the page never
    names another guild's player, and this reader never holds one."""
    report_code, pulls = our_pulls_at(con, encounter_id, difficulty)
    if all(pull.item_level is None for pull in pulls):
        return LevelRows(state=LevelState.NO_ITEM_LEVEL)
    point = our_point(encounter_id, difficulty, report_code, pulls)
    choice = read_choice(con, point)
    if choice.partition is None:
        return LevelRows(state=LevelState.NO_KILLS)
    partition_name = _partition_name(con, encounter_id, choice.partition)
    fastest = {(kill.report_code, kill.fight_id) for kill in choice.fastest}
    kills = tuple(
        ChosenKill(
            report_code=kill.report_code,
            fight_id=kill.fight_id,
            kill_start_ms=kill.kill_start_ms,
            duration_ms=kill.duration_ms,
            item_level=kill.item_level,
            fastest=(kill.report_code, kill.fight_id) in fastest,
        )
        for kill in choice.nearest
    )
    if not choice.drawn:
        return LevelRows(
            state=LevelState.TOO_FEW, report_code=report_code, item_level=point.item_level,
            partition=choice.partition, partition_name=partition_name, kills=kills,
        )
    keys = frozenset((kill.report_code, kill.fight_id) for kill in kills)
    scope: list[object] = [encounter_id, difficulty]
    # Each query names its columns after the fields of the facts it fills, as the boss
    # page's own reader does.
    return LevelRows(
        state=LevelState.DRAWN,
        report_code=report_code,
        item_level=point.item_level,
        partition=choice.partition,
        partition_name=partition_name,
        kills=kills,
        pulls=tuple(
            ReachFacts(**row)
            for row in _chosen(
                con,
                "SELECT report_code, fight_id, start_ms, end_ms, boss_percentage, "
                "deaths_before_loss, outcome, reach_ms, phase_id, phase_name, since_phase_ms, "
                f"loss_kind, loss_took_ms, loss_ability FROM boss_pulls WHERE {OTHERS}",
                scope, keys,
            )
        ),
        openings=tuple(
            OpeningFacts(**row)
            for row in _chosen(
                con,
                "SELECT report_code, fight_id, phase_id, name, opened_at_ms "
                f"FROM phase_openings WHERE {OTHERS}",
                scope, keys,
            )
        ),
        deaths=tuple(
            CountedDeathFacts(**row)
            for row in _chosen(
                con,
                "SELECT report_code, fight_id, NULL AS name, NULL AS server, death_order, "
                "at_ms, kind, took_ms, killing_ability_id, ability_name, own_ready "
                f"FROM counted_deaths WHERE {OTHERS}",
                scope, keys,
            )
        ),
        adds=tuple(
            AddLifeFacts(**row)
            for row in _chosen(
                con,
                "SELECT report_code, fight_id, actor_id, game_id, name, instance, arrival_ms, "
                f"death_ms, wave, state_at_loss FROM boss_adds WHERE {OTHERS}",
                scope, keys,
            )
        ),
        phase_time=tuple(
            PhaseTimeFacts(**row)
            for row in _chosen(
                con,
                "SELECT report_code, fight_id, phase_id, phase_name, spent_ms "
                f"FROM phase_time WHERE {OTHERS}",
                scope, keys,
            )
        ),
        targets=tuple(
            TargetDamageFacts(**row)
            for row in _chosen(
                con,
                "SELECT report_code, fight_id, phase_id, game_id, name, is_boss, damage "
                f"FROM target_damage WHERE {OTHERS}",
                scope, keys,
            )
        ),
    )

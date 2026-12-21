# ABOUTME: Reads our latest night's point at a boss, and the kills of other guilds chosen near it.
# ABOUTME: `lab references` and the boss page read the point one way; no other name is selected.

from wowperf.lab.comparable import (
    DEFAULT_COUNT,
    OurPoint,
    OurPull,
    ReferenceChoice,
    ReferencePull,
    choose,
)
from wowperf.lab.night import records
from wowperf.lab.store import Connection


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
    pulls = con.execute(
        "SELECT f.size, i.item_level FROM fights f "
        "LEFT JOIN pull_item_levels i "
        "ON i.report_code = f.report_code AND i.fight_id = f.fight_id "
        "WHERE f.side = 'ours' AND f.report_code = ? AND f.encounter_id = ? "
        "AND f.difficulty = ? ORDER BY f.fight_id",
        [report_code, encounter_id, difficulty],
    ).fetchall()
    return str(report_code), [OurPull(int(size), level) for size, level in pulls]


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
            "guild_id, kill_start_ms, duration_ms, item_level, first_drawn_at "
            "FROM reference_pulls",
            (),
        )
    ]
    return choose(kills, point, count)

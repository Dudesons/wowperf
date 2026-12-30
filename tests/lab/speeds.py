# ABOUTME: The speed a load stored of each death beside the core's rule, on the same database.
# ABOUTME: A test that reads a death's time through here fails where the two would disagree.

from wowperf.domain.analysis.death_kinds import DeathKind, last_of_life
from wowperf.domain.events import DamageTakenEvent, Death
from wowperf.storage.database import Connection

Speed = tuple[str, int, int, int, int]
"""A report, a pull, a player, the time the last of their life took, and its hits."""

ORDER = "ORDER BY report_code, fight_id, ts, actor_id"


def stored_speeds(con: Connection) -> list[Speed]:
    """What the load stored, a row per death it timed."""
    return con.execute(
        "SELECT report_code, fight_id, actor_id, took_ms, hits FROM death_kinds "
        f"WHERE took_ms IS NOT NULL OR hits IS NOT NULL {ORDER}"
    ).fetchall()


def core_speeds(con: Connection) -> list[Speed]:
    """What the core's rule gives for each death counted before a loss, a fall aside, on every
    hit the base holds for its pull, on any player, in the order the stream gave them."""
    deaths = con.execute(
        "SELECT report_code, fight_id, actor_id, ts, kind, max_hit_points, "
        "lag(ts) OVER (PARTITION BY report_code, fight_id, actor_id ORDER BY ts), before_loss "
        f"FROM death_kinds {ORDER}"
    ).fetchall()
    found: list[Speed] = []
    for code, fight_id, actor_id, ts, kind, life, previous, before_loss in deaths:
        if not before_loss or kind == "fall":
            continue
        hits = con.execute(
            "SELECT target_id, ts, coalesce(amount, 0), coalesce(absorbed, 0), "
            "coalesce(overkill, 0) FROM damage_taken "
            "WHERE report_code = ? AND fight_id = ? ORDER BY ts, seq",
            [code, fight_id],
        ).fetchall()
        speed = last_of_life(
            tuple(
                DamageTakenEvent(
                    actor_id=target, ability_id=900, ability_name="Venom Bolt",
                    amount=health + absorbed, timestamp_ms=at, health_damage=health,
                    absorbed=absorbed, overkill=overkill,
                )
                for target, at, health, absorbed, overkill in hits
            ),
            Death(player_name="Emberkin", actor_id=actor_id, timestamp_ms=ts, killing_blow=""),
            DeathKind(kind),
            life,
            previous,
        )
        if speed is not None:
            found.append((code, fight_id, actor_id, speed.took_ms, speed.hits))
    return found

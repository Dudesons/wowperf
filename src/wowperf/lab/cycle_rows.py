# ABOUTME: Reads what a raider's cycle is made of, and their peers': casts, buffs and debuffs kept.
# ABOUTME: And what they are read against: the adds' lives and the windows of the phases.

from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import NamedTuple

from wowperf.lab.cycle import Life, Row, Visit
from wowperf.lab.measures import PullKey
from wowperf.lab.player_measures import Alive, Seat, Span
from wowperf.lab.player_rows import SEATS, Enemy, enemies_of, seats_of
from wowperf.storage.database import Connection

UNNAMED = 0
"""The report's own row for an ability it could not name, which it calls "Unknown Ability"."""


class Kept(NamedTuple):
    """One stretch of a buff a player, or their pet, gave that player while alive."""

    seat: Seat
    name: str
    start_ms: int
    end_ms: int


class OnEnemy(NamedTuple):
    """One stretch of a debuff a player, or their pet, put on one copy of an enemy while the
    player was alive."""

    seat: Seat
    name: str
    game_id: int
    instance: int
    start_ms: int
    end_ms: int


class Spell(NamedTuple):
    """A name the page writes: the lowest of its ids, and that one's art."""

    ability_id: int
    icon: str | None


class CycleRows(NamedTuple):
    """`hit` is when the raid hit each boss, from its first hit to its last in each window of a
    phase: the log gives a boss no life, and does not always say when a debuff left it. `carried` is
    what a player's aura table lists and no band dates: they had it from before the pull to its
    end. Only our pulls have that table."""

    casts: Sequence[Row]
    kept: Sequence[Kept]
    carried: Collection[tuple[Seat, str]]
    on_enemies: Sequence[OnEnemy]
    lives: Sequence[Life]
    visits: Mapping[PullKey, Sequence[Visit]]
    hit: Mapping[tuple[PullKey, int], Sequence[Span]]
    spells: Mapping[str, Spell]
    names: Mapping[int, str]
    enemies: Mapping[int, Enemy]


BY_NAME = ("casts", "cooldown", "first", "on", "own")
"""The kinds of measure keyed by the id that stands for a spell's name."""


def key_as_read(key: str, cycle: CycleRows) -> str:
    """The key a measure has with the reports held today. A name is told by the lowest of its
    ids any report lists, which a report read since can lower: a note keeps the older one."""
    head, _, last = key.rpartition(".")
    name = cycle.names.get(int(last)) if last.isdigit() else None
    if name is None or head.split(".")[1:2] not in [[kind] for kind in BY_NAME]:
        return key
    return f"{head}.{cycle.spells[name].ability_id}"


def _spells(con: Connection) -> tuple[dict[str, Spell], dict[int, str]]:
    """Every ability the reports name: each name with its lowest id, and each id's name. A
    report's list is the game's, so it is one for our reports and another guild's."""
    rows = con.execute(
        "SELECT ability_id, min(name), min(icon) FROM abilities "
        "WHERE name IS NOT NULL AND ability_id <> ? GROUP BY ability_id ORDER BY ability_id",
        [UNNAMED],
    ).fetchall()
    spells: dict[str, Spell] = {}
    for ability_id, name, icon in rows:
        spells.setdefault(str(name), Spell(int(ability_id), icon))
    return spells, {int(ability_id): str(name) for ability_id, name, _ in rows}


def _casts(con: Connection, alive: Sequence[Alive], names: Mapping[int, str]) -> list[Row]:
    """Every row of each player's casts while alive. One of an ability nobody names is a sign of
    life under no name, and is no press."""
    rows = con.execute(
        f"""
WITH {SEATS}
SELECT c.report_code, c.fight_id, c.source_id, c.ts - f.start_ms AS at_ms, c.ability_id,
       c.event_type = 'cast' AS is_press
FROM casts c
JOIN seats s
  ON s.report_code = c.report_code AND s.fight_id = c.fight_id AND s.actor_id = c.source_id
JOIN fights f
  ON f.report_code = c.report_code AND f.fight_id = c.fight_id
 AND c.ts <= f.start_ms + s.alive_ms
ORDER BY c.report_code, c.fight_id, c.source_id, c.ts, c.seq
""",
        seats_of(alive),
    ).fetchall()
    return [
        Row((code, fight, actor), at_ms, names.get(ability, ""), is_press and ability in names,
            ability)
        for code, fight, actor, at_ms, ability, is_press in rows
    ]


def _kept(
    con: Connection, alive: Sequence[Alive], raid_wide: Iterable[int], names: Mapping[int, str]
) -> list[Kept]:
    """The buffs each player gave themself, a pet's as its owner's, the `raid_wide` ones aside."""
    rows = con.execute(
        f"""
WITH {SEATS}
SELECT b.report_code, b.fight_id, b.target_id, b.ability_id,
       greatest(b.start_ms - f.start_ms, 0) AS from_ms,
       least(b.end_ms - f.start_ms, s.alive_ms) AS to_ms
FROM buff_bands b
JOIN seats s
  ON s.report_code = b.report_code AND s.fight_id = b.fight_id AND s.actor_id = b.target_id
JOIN fights f ON f.report_code = b.report_code AND f.fight_id = b.fight_id
LEFT JOIN actors a
  ON a.report_code = b.report_code AND a.fight_id = b.fight_id AND a.actor_id = b.source_id
WHERE coalesce(a.pet_owner, b.source_id) = b.target_id
  AND b.ability_id NOT IN (SELECT unnest(?))
  AND least(b.end_ms - f.start_ms, s.alive_ms) > greatest(b.start_ms - f.start_ms, 0)
ORDER BY ALL
""",
        [*seats_of(alive), sorted(raid_wide)],
    ).fetchall()
    return [
        Kept((code, fight, actor), names[ability], start, end)
        for code, fight, actor, ability, start, end in rows if ability in names
    ]


def _carried(
    con: Connection, alive: Sequence[Alive], names: Mapping[int, str]
) -> frozenset[tuple[Seat, str]]:
    """The table is what a player gave, to whom it does not say. A band on a teammate that starts
    with the pull was there before it, so it dates nothing; a later one says who was given it."""
    rows = con.execute(
        f"""
WITH {SEATS}
SELECT DISTINCT s.report_code, s.fight_id, s.actor_id, x.ability_id
FROM seats s
JOIN auras x
  ON x.report_code = s.report_code AND x.fight_id = s.fight_id AND x.actor_id = s.actor_id
JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
WHERE NOT EXISTS (
  SELECT 1 FROM buff_bands b
  WHERE b.report_code = s.report_code AND b.fight_id = s.fight_id
    AND b.source_id = s.actor_id AND b.ability_id = x.ability_id
    AND (b.target_id = s.actor_id OR b.start_ms > f.start_ms)
)
""",
        seats_of(alive),
    ).fetchall()
    return frozenset(
        ((code, fight, actor), names[ability])
        for code, fight, actor, ability in rows if ability in names
    )


def _on_enemies(
    con: Connection, alive: Sequence[Alive], names: Mapping[int, str]
) -> list[OnEnemy]:
    rows = con.execute(
        f"""
WITH {SEATS}
SELECT b.report_code, b.fight_id, b.owner_id, b.ability_id, b.target_game_id, b.target_instance,
       greatest(b.start_ms - f.start_ms, 0) AS from_ms,
       least(b.end_ms - f.start_ms, s.alive_ms) AS to_ms
FROM enemy_debuff_bands b
JOIN seats s
  ON s.report_code = b.report_code AND s.fight_id = b.fight_id AND s.actor_id = b.owner_id
JOIN fights f ON f.report_code = b.report_code AND f.fight_id = b.fight_id
WHERE least(b.end_ms - f.start_ms, s.alive_ms) > greatest(b.start_ms - f.start_ms, 0)
ORDER BY ALL
""",
        seats_of(alive),
    ).fetchall()
    return [
        OnEnemy((code, fight, actor), names[ability], game_id, instance, start, end)
        for code, fight, actor, ability, game_id, instance, start, end in rows
        if ability in names
    ]


def _lives(con: Connection, alive: Sequence[Alive]) -> list[Life]:
    rows = con.execute(
        f"WITH {SEATS} SELECT l.report_code, l.fight_id, l.game_id, l.instance, l.arrival_ms, "
        "l.death_ms FROM add_lives l "
        "WHERE (l.report_code, l.fight_id) IN (SELECT (report_code, fight_id) FROM seats) "
        "ORDER BY ALL",
        seats_of(alive),
    ).fetchall()
    return [Life((code, fight), *rest) for code, fight, *rest in rows]


def _visits(con: Connection, alive: Sequence[Alive]) -> dict[PullKey, list[Visit]]:
    rows = con.execute(
        f"WITH {SEATS} SELECT w.report_code, w.fight_id, w.phase_id, w.start_ms - f.start_ms, "
        "w.end_ms - f.start_ms, v.lived_ms FROM phase_windows w "
        "JOIN phase_visits v ON v.report_code = w.report_code AND v.fight_id = w.fight_id "
        "AND v.seq = w.seq "
        "JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id "
        "WHERE (w.report_code, w.fight_id) IN (SELECT (report_code, fight_id) FROM seats) "
        "ORDER BY w.report_code, w.fight_id, w.seq",
        seats_of(alive),
    ).fetchall()
    found: dict[PullKey, list[Visit]] = {}
    for code, fight, *rest in rows:
        found.setdefault((code, fight), []).append(Visit(*rest))
    return found


def _hit(con: Connection, alive: Sequence[Alive]) -> dict[tuple[PullKey, int], list[Span]]:
    rows = con.execute(
        f"""
WITH {SEATS},
hits AS (
  SELECT d.report_code, d.fight_id, a.game_id, d.ts, f.start_ms
  FROM damage_done d
  JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
  JOIN actors a
    ON a.report_code = d.report_code AND a.fight_id = d.fight_id AND a.actor_id = d.target_id
   AND a.actor_type = 'NPC' AND a.sub_type = 'Boss'
  WHERE (d.report_code, d.fight_id) IN (SELECT (report_code, fight_id) FROM seats)
)
SELECT h.report_code, h.fight_id, h.game_id, min(h.ts) - h.start_ms, max(h.ts) - h.start_ms
FROM hits h
ASOF LEFT JOIN phase_windows w
  ON w.report_code = h.report_code AND w.fight_id = h.fight_id AND h.ts >= w.start_ms
GROUP BY h.report_code, h.fight_id, h.game_id, w.seq, h.start_ms
ORDER BY h.report_code, h.fight_id, h.game_id, min(h.ts)
""",
        seats_of(alive),
    ).fetchall()
    found: dict[tuple[PullKey, int], list[Span]] = {}
    for code, fight, game_id, first_ms, last_ms in rows:
        found.setdefault(((code, fight), game_id), []).append((first_ms, last_ms))
    return found


def read_cycle(
    con: Connection, alive: Sequence[Alive], raid_wide: Iterable[int]
) -> CycleRows:
    """What each of these players did and kept up while alive, ours and their peers alike."""
    spells, names = _spells(con)
    on_enemies = _on_enemies(con, alive, names)
    return CycleRows(
        casts=_casts(con, alive, names),
        kept=_kept(con, alive, raid_wide, names),
        carried=_carried(con, alive, names),
        on_enemies=on_enemies,
        lives=_lives(con, alive),
        visits=_visits(con, alive),
        hit=_hit(con, alive),
        spells=spells,
        names=names,
        enemies=enemies_of(con, alive, (band.game_id for band in on_enemies)),
    )

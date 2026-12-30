# ABOUTME: Reads one raider's nights at a boss, and the players of their spec in the kills near.
# ABOUTME: A player of another guild is a class and a specialisation; no name of theirs is read.

from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import NamedTuple

from wowperf.lab.level import kills_near
from wowperf.lab.night_measures import COMPARED, nights_up_to
from wowperf.lab.nights import NightFacts
from wowperf.lab.player_measures import Alive, Dealt, Held, Seat
from wowperf.storage.database import Connection, records


class Raider(NamedTuple):
    """One of ours. A name alone does not say who: two servers may each have one."""

    name: str
    server: str | None

    @property
    def label(self) -> str:
        return self.name if self.server is None else f"{self.name}-{self.server}"

    def is_called(self, asked: str) -> bool:
        """Whether `asked` names them, as "Name" or "Name-Server", capitals aside: a character's
        name holds no hyphen, a server's may."""
        name, _, server = asked.strip().partition("-")
        return self.name.casefold() == name.casefold() and (
            not server or (self.server or "").casefold() == server.casefold()
        )


class PlayerChoice(NamedTuple):
    """Whose page it is, and its night: the pulls of one boss at one difficulty. `left_out` are
    the raider's pulls of that boss and night at another."""

    raider: Raider
    report_code: str
    encounter_id: int
    boss_name: str
    difficulty: int
    left_out: tuple[int, ...] = ()


class OtherSpec(NamedTuple):
    """Pulls of one night the raider played on another specialisation than the page's."""

    report_code: str
    spec: str | None
    pulls: int


class Enemy(NamedTuple):
    name: str | None
    is_boss: bool


def shared_names(enemies: Mapping[int, Enemy]) -> frozenset[str | None]:
    """The names that two types bear, which the page tells apart by their game id."""
    counts = Counter(enemy.name for enemy in enemies.values())
    return frozenset(name for name, count in counts.items() if count > 1)


class PlayerRows(NamedTuple):
    """What the page is made of. `ours` holds the raider's pulls on the page's specialisation,
    on every night of `nights`, the page's own last, and `peers` the players of that
    specialisation in the `kills` kills. `read` are the seats of both whose buffs were read."""

    choice: PlayerChoice
    class_name: str
    spec: str
    role: str | None
    nights: tuple[NightFacts, ...]
    absent: tuple[str, ...]
    other_specs: tuple[OtherSpec, ...]
    kills: int
    ours: tuple[Alive, ...]
    peers: tuple[Alive, ...]
    item_levels: Mapping[Seat, int]
    read: frozenset[Seat]
    dealt: Sequence[Dealt]
    held: Sequence[Held]
    abilities: Mapping[int, str]
    enemies: Mapping[int, Enemy]


class Teammate(NamedTuple):
    """Another raider's pulls of one night, and the players of their specialisation in the
    kills. Who they are is not kept."""

    ours: tuple[Alive, ...]
    peers: tuple[Alive, ...]


class _Played(NamedTuple):
    seat: Seat
    class_name: str
    spec: str | None
    role: str | None
    item_level: int | None


SEATS = """
seats AS (
  SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
         unnest(?) AS alive_ms
)"""
"""The players read, each with how long they were alive; `seats_of` fills it."""


def seats_of(alive: Sequence[Alive]) -> list[object]:
    return [
        [each.seat[0] for each in alive], [each.seat[1] for each in alive],
        [each.seat[2] for each in alive], [each.alive_ms for each in alive],
    ]


def find_raider(con: Connection, asked: str) -> Raider:
    """The raider of ours `asked` names, as "Name" or "Name-Server", capitals aside. A name two
    servers share is refused with both."""
    ours = [
        Raider(str(found), None if of is None else str(of))
        for found, of in con.execute(
            "SELECT DISTINCT p.name, p.server FROM players p JOIN fights f "
            "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
            "WHERE f.side = 'ours' ORDER BY p.name, p.server"
        ).fetchall()
    ]
    fits = [raider for raider in ours if raider.is_called(asked)]
    if not fits:
        listing = ", ".join(raider.label for raider in ours) or "nobody yet"
        raise ValueError(f"No raider of ours is named {asked}; the lab's pulls hold: {listing}")
    if len(fits) > 1:
        listing = ", ".join(raider.label for raider in fits)
        raise ValueError(
            f"Several raiders of ours are named {fits[0].name}; say which: {listing}"
        )
    return fits[0]


def shares_name(con: Connection, raider: Raider) -> bool:
    """Whether another raider of ours has the same name, on another server."""
    [(count,)] = con.execute(
        "SELECT count(DISTINCT coalesce(p.server, '')) FROM players p JOIN fights f "
        "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "WHERE f.side = 'ours' AND lower(p.name) = lower(?)",
        [raider.name],
    ).fetchall()
    return int(count) > 1


def others_of_ours(con: Connection, raider: Raider, nights: Iterable[str]) -> tuple[str, ...]:
    """The names of the raiders who played with `raider` on those nights, theirs left out."""
    rows = con.execute(
        "SELECT DISTINCT p.name FROM players p JOIN fights f "
        "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "WHERE f.side = 'ours' AND f.report_code IN (SELECT unnest(?)) AND p.name <> ? "
        "ORDER BY p.name",
        [list(nights), raider.name],
    ).fetchall()
    return tuple(str(name) for (name,) in rows)


def choose_player(
    con: Connection, asked: str, boss: int | None, report_code: str | None
) -> PlayerChoice:
    """The raider, and the night of their latest pull: of the boss and in the report named,
    where they are. The difficulty is that of their first pull of the boss that night."""
    raider = find_raider(con, asked)
    pulls = records(
        con,
        "SELECT f.report_code, f.fight_id, f.encounter_id, f.boss_name, f.difficulty "
        "FROM players p JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "WHERE f.side = 'ours' AND p.name = ? AND p.server IS NOT DISTINCT FROM ? "
        "ORDER BY coalesce(f.report_start_ms, 0) + f.start_ms",
        [raider.name, raider.server],
    )
    fits = [
        pull for pull in pulls
        if (boss is None or pull["encounter_id"] == boss)
        and (report_code is None or pull["report_code"] == report_code)
    ]
    if not fits:
        played = Counter(
            (str(pull["report_code"]), int(pull["encounter_id"]), str(pull["boss_name"]))
            for pull in pulls
        )
        listing = "; ".join(
            f"{code}, {encounter} {name} ({count} pull{'' if count == 1 else 's'})"
            for (code, encounter, name), count in played.items()
        )
        raise ValueError(f"{raider.label} has no such pull in the lab; it holds: {listing}")
    latest = fits[-1]
    night = [
        pull for pull in fits
        if (pull["report_code"], pull["encounter_id"])
        == (latest["report_code"], latest["encounter_id"])
    ]
    difficulty = int(night[0]["difficulty"])
    return PlayerChoice(
        raider=raider, report_code=str(latest["report_code"]),
        encounter_id=int(latest["encounter_id"]), boss_name=str(latest["boss_name"]),
        difficulty=difficulty,
        left_out=tuple(
            int(pull["fight_id"]) for pull in night if pull["difficulty"] != difficulty
        ),
    )


def _our_seats(
    con: Connection, choice: PlayerChoice, nights: Sequence[NightFacts]
) -> list[_Played]:
    rows = con.execute(
        "SELECT p.report_code, p.fight_id, p.actor_id, p.class_name, p.spec, p.role, "
        "p.item_level FROM players p "
        "JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "WHERE f.side = 'ours' AND f.encounter_id = ? AND f.difficulty = ? "
        "AND f.report_code IN (SELECT unnest(?)) "
        "AND p.name = ? AND p.server IS NOT DISTINCT FROM ? "
        "ORDER BY p.report_code, f.start_ms, p.fight_id",
        [
            choice.encounter_id, choice.difficulty, [night.report_code for night in nights],
            choice.raider.name, choice.raider.server,
        ],
    ).fetchall()
    return [_Played((code, fight, actor), *rest) for code, fight, actor, *rest in rows]


def _peer_seats(
    con: Connection, kills: Collection[tuple[str, int]], class_name: str, spec: str
) -> list[_Played]:
    rows = con.execute(
        "SELECT p.report_code, p.fight_id, p.actor_id, p.class_name, p.spec, p.role, "
        "p.item_level FROM players p "
        "WHERE p.report_code || '#' || p.fight_id IN (SELECT unnest(?)) "
        "AND p.class_name = ? AND p.spec = ? "
        "ORDER BY p.report_code, p.fight_id, p.actor_id",
        [sorted(f"{code}#{fight_id}" for code, fight_id in kills), class_name, spec],
    ).fetchall()
    return [_Played((code, fight, actor), *rest) for code, fight, actor, *rest in rows]


def alive_of(con: Connection, seats: Sequence[Seat]) -> tuple[Alive, ...]:
    """How long each player was alive, in the pull and in each phase, up to their first death or
    the pull's loss: a player brought back is not read again."""
    rows = con.execute(
        """
WITH seats AS (
  SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id
),
lived AS (
  SELECT s.report_code, s.fight_id, s.actor_id, f.start_ms, r.reach_ms,
         least(r.reach_ms, coalesce(min(d.ts) - f.start_ms, r.reach_ms)) AS alive_ms
  FROM seats s
  JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
  JOIN pull_reach r ON r.report_code = s.report_code AND r.fight_id = s.fight_id
  LEFT JOIN death_kinds d
    ON d.report_code = s.report_code AND d.fight_id = s.fight_id AND d.actor_id = s.actor_id
  GROUP BY s.report_code, s.fight_id, s.actor_id, f.start_ms, r.reach_ms
)
SELECT l.report_code, l.fight_id, l.actor_id, l.reach_ms, l.alive_ms, w.phase_id,
       coalesce(sum(greatest(least(w.end_ms, l.start_ms + l.alive_ms) - w.start_ms, 0)), 0)
         ::BIGINT AS spent_ms
FROM lived l
LEFT JOIN phase_windows w ON w.report_code = l.report_code AND w.fight_id = l.fight_id
GROUP BY l.report_code, l.fight_id, l.actor_id, l.reach_ms, l.alive_ms, w.phase_id
ORDER BY ALL
""",
        [
            [seat[0] for seat in seats], [seat[1] for seat in seats],
            [seat[2] for seat in seats],
        ],
    ).fetchall()
    phases: dict[Seat, dict[int | None, int]] = {}
    lengths: dict[Seat, tuple[int, int]] = {}
    for code, fight_id, actor_id, reach_ms, alive_ms, phase_id, spent_ms in rows:
        seat = (code, fight_id, actor_id)
        lengths[seat] = (reach_ms, alive_ms)
        found = phases.setdefault(seat, {})
        if phase_id is not None and spent_ms:
            found[phase_id] = spent_ms
    for seat, found in phases.items():
        outside = lengths[seat][1] - sum(found.values())
        if outside > 0:
            found[None] = outside
    return tuple(
        Alive(seat=seat, reach_ms=reach, alive_ms=alive, phases=phases[seat])
        for seat, (reach, alive) in lengths.items()
    )


def _dealt(con: Connection, alive: Sequence[Alive]) -> list[Dealt]:
    """What each player did to the enemies while alive, by moment, as `player_hits` attributes
    it. A hit is in the phase of the latest window opened at or before it."""
    rows = con.execute(
        f"""
WITH {SEATS},
hits AS (
  SELECT h.report_code, h.fight_id, h.actor_id, h.ts, f.start_ms, a.game_id, h.damage
  FROM player_hits h
  JOIN seats s
    ON s.report_code = h.report_code AND s.fight_id = h.fight_id AND s.actor_id = h.actor_id
  JOIN fights f
    ON f.report_code = h.report_code AND f.fight_id = h.fight_id
   AND h.ts <= f.start_ms + s.alive_ms
  JOIN actors a
    ON a.report_code = h.report_code AND a.fight_id = h.fight_id AND a.actor_id = h.target_id
  WHERE a.actor_type = 'NPC'
)
SELECT h.report_code, h.fight_id, h.actor_id, v.phase_id,
       coalesce(h.ts - v.start_ms + v.lived_ms, h.ts - h.start_ms) AS in_phase_ms,
       h.game_id, sum(h.damage)::BIGINT AS damage
FROM hits h
ASOF LEFT JOIN phase_visits v
  ON v.report_code = h.report_code AND v.fight_id = h.fight_id AND h.ts >= v.start_ms
GROUP BY ALL
ORDER BY ALL
""",
        seats_of(alive),
    ).fetchall()
    return [
        Dealt((code, fight, actor), phase, at_ms, game_id, damage)
        for code, fight, actor, phase, at_ms, game_id, damage in rows
    ]


def _held(con: Connection, alive: Sequence[Alive], raid_wide: Iterable[int]) -> list[Held]:
    """The buffs other players gave each player while alive, a pet's as its owner's, and every
    stretch of the `raid_wide` ones, whoever gave them. What a monster or the room put on a
    player is no player's gift, and is left out."""
    rows = con.execute(
        f"""
WITH {SEATS},
given AS (
  SELECT b.report_code, b.fight_id, b.target_id, b.ability_id,
         coalesce(a.pet_owner, b.source_id) AS giver_id,
         greatest(b.start_ms - f.start_ms, 0) AS start_ms,
         least(b.end_ms - f.start_ms, s.alive_ms) AS end_ms
  FROM buff_bands b
  JOIN seats s
    ON s.report_code = b.report_code AND s.fight_id = b.fight_id AND s.actor_id = b.target_id
  JOIN fights f ON f.report_code = b.report_code AND f.fight_id = b.fight_id
  LEFT JOIN actors a
    ON a.report_code = b.report_code AND a.fight_id = b.fight_id AND a.actor_id = b.source_id
)
SELECT g.report_code, g.fight_id, g.target_id, g.ability_id, p.class_name, p.spec,
       g.giver_id = g.target_id AS is_own, g.start_ms, g.end_ms
FROM given g
LEFT JOIN players p
  ON p.report_code = g.report_code AND p.fight_id = g.fight_id AND p.actor_id = g.giver_id
WHERE g.end_ms > g.start_ms
  AND (g.ability_id IN (SELECT unnest(?))
       OR (p.actor_id IS NOT NULL AND g.giver_id <> g.target_id))
ORDER BY ALL
""",
        [*seats_of(alive), sorted(raid_wide)],
    ).fetchall()
    return [
        Held(
            seat=(code, fight, actor), ability_id=ability,
            giver=None if is_own or class_name is None else (class_name, spec or ""),
            start_ms=start, end_ms=end,
        )
        for code, fight, actor, ability, class_name, spec, is_own, start, end in rows
    ]


def _read_seats(con: Connection, alive: Sequence[Alive]) -> frozenset[Seat]:
    """The seats of the pulls whose buffs were read: the others say nothing of what was held."""
    rows = con.execute(
        f"WITH {SEATS} SELECT s.report_code, s.fight_id, s.actor_id FROM seats s "
        "JOIN upkeep_pulls u ON u.report_code = s.report_code AND u.fight_id = s.fight_id",
        seats_of(alive),
    ).fetchall()
    return frozenset((code, fight, actor) for code, fight, actor in rows)


def ability_names(con: Connection, ability_ids: Iterable[int]) -> dict[int, str]:
    rows = con.execute(
        "SELECT ability_id, min(name) FROM abilities "
        "WHERE name IS NOT NULL AND ability_id IN (SELECT unnest(?)) GROUP BY ability_id",
        [sorted(set(ability_ids))],
    ).fetchall()
    return {int(ability_id): str(name) for ability_id, name in rows}


def enemies_of(
    con: Connection, alive: Sequence[Alive], game_ids: Iterable[int]
) -> dict[int, Enemy]:
    """The types of enemy among `game_ids`, those that the page speaks of: a report lists
    others, some of them of the same name."""
    rows = con.execute(
        f"WITH {SEATS} SELECT a.game_id, min(a.name), "
        "coalesce(bool_or(a.sub_type = 'Boss'), false) FROM actors a "
        "WHERE a.actor_type = 'NPC' AND a.game_id IN (SELECT unnest(?)) "
        "AND (a.report_code, a.fight_id) IN (SELECT (report_code, fight_id) FROM seats) "
        "GROUP BY a.game_id ORDER BY a.game_id",
        [*seats_of(alive), sorted(set(game_ids))],
    ).fetchall()
    return {int(game_id): Enemy(name, bool(is_boss)) for game_id, name, is_boss in rows}


def _most_played(pulls: Sequence[_Played]) -> tuple[str, str] | None:
    """The class and specialisation played on most of `pulls`, in their order, the later of two
    played as much. None where the log gives none."""
    counts = Counter((each.class_name, each.spec) for each in pulls if each.spec is not None)
    last = {(each.class_name, each.spec): at for at, each in enumerate(pulls)}
    return max(counts, key=lambda kind: (counts[kind], last[kind]), default=None)


def read_teammates(con: Connection, choice: PlayerChoice) -> list[Teammate]:
    """The raid's others at the boss on the page's night, each as a page of theirs would read
    them: on the specialisation they played most, up to their first death or the loss, beside
    the players of it in the same kills."""
    at = choice.encounter_id, choice.difficulty
    rows = con.execute(
        "SELECT p.name, p.server, p.report_code, p.fight_id, p.actor_id, p.class_name, p.spec, "
        "p.role, p.item_level FROM players p "
        "JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "WHERE f.side = 'ours' AND f.encounter_id = ? AND f.difficulty = ? "
        "AND f.report_code = ? AND NOT (p.name = ? AND p.server IS NOT DISTINCT FROM ?) "
        "ORDER BY f.start_ms, p.fight_id, p.actor_id",
        [*at, choice.report_code, choice.raider.name, choice.raider.server],
    ).fetchall()
    played: dict[tuple[str, str | None], list[_Played]] = {}
    for name, server, code, fight, actor, *rest in rows:
        played.setdefault((name, server), []).append(_Played((code, fight, actor), *rest))
    kills = kills_near(con, choice.report_code, *at)
    peers: dict[tuple[str, str], tuple[Alive, ...]] = {}
    found = []
    for pulls in played.values():
        kind = _most_played(pulls)
        if kind is None:
            continue
        if kind not in peers:
            peers[kind] = alive_of(con, [each.seat for each in _peer_seats(con, kills, *kind)])
        own = [each.seat for each in pulls if (each.class_name, each.spec) == kind]
        found.append(Teammate(alive_of(con, own), peers[kind]))
    return found


def read_player(
    con: Connection, choice: PlayerChoice, raid_wide: Iterable[int]
) -> PlayerRows:
    """Everything the page draws. The page's specialisation is the one the raider played most on
    its night, the later of two played as much (design section 3.1)."""
    nights = nights_up_to(
        con, choice.report_code, choice.encounter_id, choice.difficulty
    )[-COMPARED:]
    played = _our_seats(con, choice, nights)
    tonight = [each for each in played if each.seat[0] == choice.report_code]
    kind = _most_played(tonight)
    if kind is None:
        raise ValueError(
            f"The log gives {choice.raider.label} no specialisation on report "
            f"{choice.report_code}: there is nobody to read them beside"
        )
    class_name, spec = kind
    own = [each for each in played if (each.class_name, each.spec) == (class_name, spec)]
    others = Counter(
        (each.seat[0], each.spec) for each in played
        if (each.class_name, each.spec) != (class_name, spec)
    )
    present = {each.seat[0] for each in played}
    kills = kills_near(con, choice.report_code, choice.encounter_id, choice.difficulty)
    peers = _peer_seats(con, kills, class_name, spec)
    ours_alive = alive_of(con, [each.seat for each in own])
    peers_alive = alive_of(con, [each.seat for each in peers])
    everyone = (*ours_alive, *peers_alive)
    held = _held(con, everyone, raid_wide)
    damage = _dealt(con, everyone)
    return PlayerRows(
        choice=choice, class_name=class_name, spec=spec,
        role=next(each.role for each in reversed(own)),
        nights=nights,
        absent=tuple(
            night.report_code for night in nights if night.report_code not in present
        ),
        other_specs=tuple(
            OtherSpec(night.report_code, other, count)
            for night in nights
            for (code, other), count in others.items() if code == night.report_code
        ),
        kills=len(kills), ours=ours_alive, peers=peers_alive,
        item_levels={
            each.seat: each.item_level for each in (*own, *peers) if each.item_level is not None
        },
        read=_read_seats(con, everyone),
        dealt=damage,
        held=held,
        abilities=ability_names(con, (band.ability_id for band in held)),
        enemies=enemies_of(con, everyone, (hit.game_id for hit in damage)),
    )

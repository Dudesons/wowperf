# ABOUTME: Reads the hits and deaths behind a night's contacts: our pulls and the kills near it.
# ABOUTME: The players it names are our own; no name of another guild leaves the database.

from collections import defaultdict
from collections.abc import Collection, Sequence

from wowperf.lab.base_measures import Killer
from wowperf.lab.contacts import (
    FOLLOWED_MS,
    AbilityDeath,
    AbilityRows,
    Blows,
    Contact,
    Hit,
    NightContacts,
    blows_of,
    contacts_of,
    is_read_on_ticks,
    read_ability,
)
from wowperf.lab.level import kills_near
from wowperf.lab.measures import NightMeasures, PullKey
from wowperf.lab.night_measures import COMPARED_PULLS, compared_scope
from wowperf.lab.views import TOOK_SOMETHING
from wowperf.storage.database import Connection, records


def killing_over_time(
    con: Connection, scope: Sequence[object], ability_ids: Sequence[int]
) -> set[int]:
    """The abilities read on their ticks, over every death the page counts to each: those of
    all its nights and of the kills beside them, whatever the phase."""
    rows = con.execute(
        f"""
WITH dead AS (
  SELECT d.report_code, d.fight_id, d.actor_id, d.ts, d.killing_ability_id AS ability_id
  FROM (SELECT * FROM death_detail WHERE {COMPARED_PULLS}) d
  WHERE d.before_loss AND d.killing_ability_id IN (SELECT unnest(?))
)
SELECT d.ability_id, count(*), count(*) FILTER (WHERE EXISTS (
         SELECT 1 FROM damage_taken t
         WHERE t.report_code = d.report_code AND t.fight_id = d.fight_id
           AND t.target_id = d.actor_id AND t.ability_id = d.ability_id
           AND t.tick IS NOT TRUE AND t.ts BETWEEN d.ts - ? AND d.ts AND {TOOK_SOMETHING}
       ))
FROM dead d
GROUP BY d.ability_id
""",
        [*scope, list(ability_ids), FOLLOWED_MS],
    ).fetchall()
    return {ability for ability, deaths, followed in rows if is_read_on_ticks(deaths, followed)}


def read_ability_contacts(
    con: Connection, scope: Sequence[object], ability_ids: Sequence[int], on_ticks: Collection[int]
) -> dict[Killer, list[Contact]]:
    """The contacts of each ability with a player up to each pull's loss, by the phase they open
    in. The log gives a player's place and health on a hit only where the hit's readings are the
    target's: the place in hundredths of a yard, the health as the hit left it."""
    rows = con.execute(
        f"""
WITH pulls AS (
  SELECT f.report_code, f.fight_id, f.start_ms, f.start_ms + r.reach_ms AS cut_ms
  FROM (SELECT * FROM fights WHERE {COMPARED_PULLS}) f
  JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
),
hits AS (
  SELECT t.report_code, t.fight_id, t.target_id, t.ts, t.seq, t.ability_id,
         t.tick IS TRUE AS tick, p.start_ms,
         CASE WHEN t.resource_actor = 2 THEN t.x / 100 END AS x,
         CASE WHEN t.resource_actor = 2 THEN t.y / 100 END AS y,
         coalesce(t.amount, 0) + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0) AS size,
         CASE WHEN t.resource_actor = 2 THEN t.hit_points + coalesce(t.amount, 0) END AS health,
         CASE WHEN t.resource_actor = 2 THEN t.max_hit_points END AS max_health
  FROM damage_taken t
  JOIN pulls p ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND t.ts <= p.cut_ms
  JOIN players l
    ON l.report_code = t.report_code AND l.fight_id = t.fight_id AND l.actor_id = t.target_id
  WHERE t.ability_id IN (SELECT unnest(?)) AND {TOOK_SOMETHING}
)
SELECT h.ability_id, h.report_code, h.fight_id, h.target_id, v.phase_id, h.ts - h.start_ms,
       coalesce(h.ts - v.start_ms + v.lived_ms, h.ts - h.start_ms), h.tick, h.x, h.y,
       h.size, h.health, h.max_health
FROM hits h
ASOF LEFT JOIN phase_visits v
  ON v.report_code = h.report_code AND v.fight_id = h.fight_id AND h.ts >= v.start_ms
ORDER BY h.report_code, h.fight_id, h.target_id, h.ts, h.seq
""",
        [*scope, list(ability_ids)],
    ).fetchall()
    hits: dict[int, list[Hit]] = defaultdict(list)
    for ability, code, fight_id, *hit in rows:
        hits[ability].append(Hit((code, fight_id), *hit))
    found: dict[Killer, list[Contact]] = defaultdict(list)
    for ability, taken in hits.items():
        for contact in contacts_of(taken, ability in on_ticks):
            found[contact.phase_id, ability].append(contact)
    return found


def _read_blows(
    con: Connection, scope: Sequence[object]
) -> dict[tuple[PullKey, int], list[Blows]]:
    """Every hit on each player up to each pull's loss, by the ability that made it: what it took
    from their health and their shields. A hit they dealt themselves is left out: a defensive
    that spreads a hit over time deals it again, once the log has counted it whole. A name is
    that of any report, since one may not name an ability that another does."""
    rows = con.execute(
        f"""
WITH hits AS (
  SELECT t.report_code, t.fight_id, t.target_id, t.ability_id,
         list(t.ts - f.start_ms ORDER BY t.ts, t.seq) AS at_ms,
         list(coalesce(t.amount, 0) + coalesce(t.absorbed, 0) ORDER BY t.ts, t.seq) AS sizes
  FROM damage_taken t
  JOIN (SELECT * FROM fights WHERE {COMPARED_PULLS}) f
    ON f.report_code = t.report_code AND f.fight_id = t.fight_id
  JOIN pull_reach r
    ON r.report_code = f.report_code AND r.fight_id = f.fight_id
   AND t.ts <= f.start_ms + r.reach_ms
  JOIN players l
    ON l.report_code = t.report_code AND l.fight_id = t.fight_id AND l.actor_id = t.target_id
  WHERE {TOOK_SOMETHING} AND t.source_id IS DISTINCT FROM t.target_id
  GROUP BY t.report_code, t.fight_id, t.target_id, t.ability_id
)
SELECT h.report_code, h.fight_id, h.target_id, h.ability_id, a.name, h.at_ms, h.sizes
FROM hits h
LEFT JOIN (SELECT ability_id, min(name) AS name FROM abilities GROUP BY ability_id) a
  ON a.ability_id = h.ability_id
ORDER BY h.report_code, h.fight_id, h.target_id, h.ability_id
""",
        scope,
    ).fetchall()
    found: dict[tuple[PullKey, int], list[Blows]] = defaultdict(list)
    for code, fight_id, player, *hits in rows:
        found[(code, fight_id), player].append(blows_of(*hits))
    return found


def _read_deaths(con: Connection, scope: Sequence[object]) -> dict[Killer, list[AbilityDeath]]:
    rows = con.execute(
        "SELECT d.phase_id, d.ability_id, d.report_code, d.fight_id, k.actor_id, d.in_phase_ms "
        f"FROM (SELECT * FROM phase_deaths WHERE {COMPARED_PULLS}) d "
        "JOIN death_kinds k ON k.report_code = d.report_code AND k.fight_id = d.fight_id "
        "AND k.death_order = d.death_order "
        "ORDER BY d.report_code, d.fight_id, d.death_order",
        scope,
    ).fetchall()
    found: dict[Killer, list[AbilityDeath]] = defaultdict(list)
    for phase, ability, code, fight_id, player, at_ms in rows:
        found[phase, ability].append(AbilityDeath((code, fight_id), player, at_ms))
    return found


def read_lived(
    con: Connection, scope: Sequence[object]
) -> dict[int | None, dict[PullKey, int]]:
    """How long each pull lived in each phase, or with no phase in all of it."""
    found: dict[int | None, dict[PullKey, int]] = defaultdict(dict)
    for row in records(
        con,
        "SELECT report_code, fight_id, phase_id, spent_ms FROM phase_time "
        f"WHERE {COMPARED_PULLS}",
        scope,
    ):
        found[row["phase_id"]][row["report_code"], row["fight_id"]] = int(row["spent_ms"])
    return found


def _read_players(
    con: Connection, scope: Sequence[object]
) -> tuple[dict[PullKey, list[int]], dict[int, str], dict[tuple[PullKey, int], str | None]]:
    """The players of each of our pulls, and each one's name: an actor id holds over the whole
    of a report, which a night is. Then the role of every player in each pull, ours and the
    kills': a role is all that is read of another guild's player."""
    rosters: dict[PullKey, list[int]] = defaultdict(list)
    names: dict[int, str] = {}
    roles: dict[tuple[PullKey, int], str | None] = {}
    for row in records(
        con,
        "SELECT p.report_code, p.fight_id, p.actor_id, p.role, f.side, "
        "CASE WHEN f.side = 'ours' THEN p.name END AS name FROM players p "
        f"JOIN (SELECT * FROM fights WHERE {COMPARED_PULLS}) f "
        "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "ORDER BY p.report_code, p.fight_id, p.actor_id",
        scope,
    ):
        pull = row["report_code"], row["fight_id"]
        roles[pull, row["actor_id"]] = row["role"]
        if row["side"] == "ours":
            rosters[pull].append(row["actor_id"])
            names[row["actor_id"]] = row["name"]
    return rosters, names, roles


def read_contacts(con: Connection, measures: NightMeasures) -> NightContacts:
    """The contacts of the abilities `measures` measures, over its last night and the same
    kills near it."""
    encounter_id, difficulty = measures.encounter_id, measures.difficulty
    nights = [night.report_code for night in measures.nights]
    kills = frozenset(kills_near(con, nights[-1], encounter_id, difficulty))
    ids = sorted({ability.ability_id for ability in measures.abilities})
    if not ids:
        return NightContacts(kills=len(kills), abilities=(), players={})
    on_ticks = killing_over_time(
        con, compared_scope(encounter_id, difficulty, nights, kills), ids
    )
    scope = compared_scope(encounter_id, difficulty, nights[-1:], kills)
    contacts = read_ability_contacts(con, scope, ids, on_ticks)
    lived, deaths = read_lived(con, scope), _read_deaths(con, scope)
    blows = _read_blows(con, scope)
    rosters, names, roles = _read_players(con, scope)
    return NightContacts(
        kills=len(kills),
        abilities=tuple(
            read_ability(
                AbilityRows(
                    ability=ability,
                    on_ticks=ability.ability_id in on_ticks,
                    lived=lived[ability.phase_id],
                    contacts=contacts[ability.phase_id, ability.ability_id],
                    deaths=deaths[ability.phase_id, ability.ability_id],
                    blows=blows,
                    roles=roles,
                ),
                kills, rosters,
            )
            for ability in measures.abilities
        ),
        players=names,
    )

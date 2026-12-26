# ABOUTME: Reads what a night's peaks are made of: hits with the auras on them, presses, deaths.
# ABOUTME: Our nights and the kills near the last; the players it names are our own.

from collections import defaultdict
from collections.abc import Collection, Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.domain.season import Defensives
from wowperf.lab.contact_rows import read_lived
from wowperf.lab.database import Connection, records
from wowperf.lab.death_tools import Player
from wowperf.lab.level import kills_near
from wowperf.lab.measures import NightMeasures, PullKey, read_measure
from wowperf.lab.night_measures import COMPARED_PULLS, compared_scope
from wowperf.lab.nights import Night
from wowperf.lab.peaks import (
    AbilityPeaks,
    AbilityStrikes,
    Fell,
    Raid,
    Raider,
    Strike,
    peak_key,
    read_ability_peaks,
)


class NightPeaks(Frozen):
    """The peaks of one night of ours, and its players' names and specialisations by actor id.
    `night` and `before` are the nights the peaks are set side by side on, `before` None where
    there is none, and `kills` counts the kills near us."""

    night: Night
    before: Night | None
    kills: int
    abilities: tuple[AbilityPeaks, ...]
    players: dict[int, Player]
    specs: dict[int, tuple[str, str]]


def _read_rosters(
    con: Connection, scope: Sequence[object], defensives: Defensives
) -> dict[PullKey, dict[int, Raider]]:
    rosters: dict[PullKey, dict[int, Raider]] = defaultdict(dict)
    for row in records(
        con,
        "SELECT p.report_code, p.fight_id, p.actor_id, p.class_name, p.spec, p.role "
        f"FROM players p JOIN (SELECT * FROM fights WHERE {COMPARED_PULLS}) f "
        "ON f.report_code = p.report_code AND f.fight_id = p.fight_id",
        scope,
    ):
        rosters[row["report_code"], row["fight_id"]][row["actor_id"]] = Raider(
            row["role"], defensives.for_spec(row["class_name"] or "", row["spec"] or "")
        )
    return rosters


def _read_worn(con: Connection, defensives: Defensives) -> dict[str, str]:
    """The auras of the listed defensives, by id as a hit writes it. An aura is told by its
    name: its id is not always that of the button."""
    listed = sorted({each.name for _, found in defensives.entries for each in found})
    rows = con.execute(
        "SELECT DISTINCT ability_id, name FROM abilities WHERE name IN (SELECT unnest(?))",
        [listed],
    ).fetchall()
    return {str(aura): str(name) for aura, name in rows}


def _read_strikes(
    con: Connection, scope: Sequence[object], ability_ids: Sequence[int], worn: Mapping[str, str]
) -> dict[int, list[Strike]]:
    """Every hit of each ability on a player up to each pull's loss, one that took nothing
    included: the player was there, and the log gives the auras on them."""
    rows = con.execute(
        f"""
WITH pulls AS (
  SELECT f.report_code, f.fight_id, f.start_ms, f.start_ms + r.reach_ms AS cut_ms
  FROM (SELECT * FROM fights WHERE {COMPARED_PULLS}) f
  JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
),
hits AS (
  SELECT t.report_code, t.fight_id, t.target_id, t.ts, t.seq, t.ability_id, p.start_ms,
         coalesce(t.unmitigated_amount, 0) AS raw, coalesce(t.amount, 0) AS amount,
         coalesce(t.absorbed, 0) AS absorbed, coalesce(t.overkill, 0) AS overkill,
         CASE WHEN t.resource_actor = 2 THEN t.hit_points + coalesce(t.amount, 0) END AS health,
         CASE WHEN t.resource_actor = 2 THEN t.max_hit_points END AS whole, t.buffs
  FROM damage_taken t
  JOIN pulls p ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND t.ts <= p.cut_ms
  JOIN players l
    ON l.report_code = t.report_code AND l.fight_id = t.fight_id AND l.actor_id = t.target_id
  WHERE t.ability_id IN (SELECT unnest(?))
)
SELECT h.ability_id, h.report_code, h.fight_id, h.target_id, v.phase_id, h.ts - h.start_ms,
       coalesce(h.ts - v.start_ms + v.lived_ms, h.ts - h.start_ms), h.raw, h.amount, h.absorbed,
       h.overkill, h.health, h.whole, h.buffs
FROM hits h
ASOF LEFT JOIN phase_visits v
  ON v.report_code = h.report_code AND v.fight_id = h.fight_id AND h.ts >= v.start_ms
ORDER BY h.report_code, h.fight_id, h.ts, h.seq
""",
        [*scope, list(ability_ids)],
    ).fetchall()
    auras: dict[str | None, frozenset[str]] = {None: frozenset()}
    found: dict[int, list[Strike]] = defaultdict(list)
    for ability, code, fight_id, *hit, buffs in rows:
        if buffs not in auras:
            auras[buffs] = frozenset(
                worn[aura] for aura in buffs.split(".") if aura in worn
            )
        found[ability].append(Strike._make(((code, fight_id), *hit, auras[buffs])))
    return found


def _read_fallen(
    con: Connection, scope: Sequence[object]
) -> dict[tuple[PullKey, int], list[Fell]]:
    """Every death of each player, in time order, one after the pull's loss included."""
    found: dict[tuple[PullKey, int], list[Fell]] = defaultdict(list)
    for code, fight_id, player, at_ms, order in con.execute(
        "SELECT d.report_code, d.fight_id, d.actor_id, d.ts - f.start_ms, "
        "CASE WHEN d.before_loss THEN d.death_order END "
        f"FROM death_kinds d JOIN (SELECT * FROM fights WHERE {COMPARED_PULLS}) f "
        "ON f.report_code = d.report_code AND f.fight_id = d.fight_id "
        "ORDER BY d.report_code, d.fight_id, d.ts, d.death_order",
        scope,
    ).fetchall():
        found[(code, fight_id), player].append(Fell(at_ms, order))
    return found


def _read_presses(
    con: Connection, scope: Sequence[object], defensives: Defensives
) -> dict[tuple[PullKey, int, int], list[int]]:
    """When each listed defensive was pressed in each of our pulls, by player and ability."""
    listed = sorted({each.ability_id for _, found in defensives.entries for each in found})
    found: dict[tuple[PullKey, int, int], list[int]] = defaultdict(list)
    for code, fight_id, player, ability, at_ms in con.execute(
        "SELECT c.report_code, c.fight_id, c.source_id, c.ability_id, c.ts - f.start_ms "
        f"FROM casts c JOIN (SELECT * FROM fights WHERE {COMPARED_PULLS}) f "
        "ON f.report_code = c.report_code AND f.fight_id = c.fight_id "
        "WHERE f.side = 'ours' AND c.event_type = 'cast' AND c.ability_id IN (SELECT unnest(?)) "
        "ORDER BY c.report_code, c.fight_id, c.ts, c.seq",
        [*scope, listed],
    ).fetchall():
        found[(code, fight_id), player, ability].append(at_ms)
    return found


def _read_players(
    con: Connection, scope: Sequence[object]
) -> tuple[dict[int, Player], dict[int, tuple[str, str]]]:
    """Each player of our own pulls by actor id, which holds over the whole of a report, and
    what they played in the last of them."""
    players: dict[int, Player] = {}
    specs: dict[int, tuple[str, str]] = {}
    for actor, name, server, class_name, spec in con.execute(
        "SELECT p.actor_id, p.name, p.server, p.class_name, p.spec FROM players p "
        f"JOIN (SELECT * FROM fights WHERE {COMPARED_PULLS}) f "
        "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "WHERE f.side = 'ours' ORDER BY f.start_ms, p.actor_id",
        scope,
    ).fetchall():
        players[actor] = (name, server)
        specs[actor] = (class_name or "", spec or "")
    return players, specs


def read_peaks(
    con: Connection,
    measures: NightMeasures,
    defensives: Defensives,
    asked: Collection[str] = (),
) -> NightPeaks:
    """The peaks of the abilities `measures` measures, over its nights and the same kills near
    the last. `defensives` is the project's list, and `asked` the measures a note follows."""
    encounter_id, difficulty = measures.encounter_id, measures.difficulty
    nights = [night.report_code for night in measures.nights]
    kills = frozenset(kills_near(con, nights[-1], encounter_id, difficulty))
    ids = sorted({ability.ability_id for ability in measures.abilities})
    found: list[AbilityPeaks] = []
    if ids:
        scope = compared_scope(encounter_id, difficulty, nights, kills)
        strikes = _read_strikes(con, scope, ids, _read_worn(con, defensives))
        lived = read_lived(con, scope)
        presses = _read_presses(con, scope, defensives)
        pressed: dict[tuple[str, int], set[int]] = defaultdict(set)
        for (code, _), player, ability_id in presses:
            pressed[code, player].add(ability_id)
        raid = Raid(
            rosters=_read_rosters(con, scope, defensives), deaths=_read_fallen(con, scope),
            presses=presses, pressed=pressed,
        )
        for ability in measures.abilities:
            read = read_ability_peaks(
                AbilityStrikes(
                    ability, strikes.get(ability.ability_id, ()), lived.get(ability.phase_id, {})
                ),
                raid, nights, kills, is_asked=peak_key(ability) in asked,
            )
            if read is not None:
                found.append(read)
    players, specs = (
        _read_players(con, compared_scope(encounter_id, difficulty, nights[-1:], ()))
        if found else ({}, {})
    )
    return NightPeaks(
        night=measures.nights[-1],
        before=measures.nights[-2] if len(measures.nights) > 1 else None,
        kills=len(kills), abilities=tuple(found), players=players, specs=specs,
    )


def with_peaks(measures: NightMeasures, peaks: NightPeaks) -> NightMeasures:
    """The night's measures with each peak's own after the deaths of its ability, read over the
    pulls the peaks were found on: the section and « Ce qui bouge » state one figure."""
    added = {}
    for each in peaks.abilities:
        pulls = sorted(each.measure.parts)
        nights = [
            [pull for pull in pulls if pull[0] == night.report_code] for night in measures.nights
        ]
        own = {pull for night in nights for pull in night}
        added[each.ability.key] = read_measure(
            each.measure, nights, [pull for pull in pulls if pull not in own]
        )
    readings = []
    for reading in measures.readings:
        readings.append(reading)
        if reading.key in added:
            readings.append(added[reading.key])
    return measures.model_copy(update={"readings": tuple(readings)})

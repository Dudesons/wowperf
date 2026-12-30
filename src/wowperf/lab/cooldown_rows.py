# ABOUTME: Reads a night's raid cooldowns: presses, phases, losses, rosters and deaths.
# ABOUTME: Our nights and the kills near the last; the players it names are our own.

from collections import defaultdict
from collections.abc import Collection, Mapping, Sequence

from wowperf.domain.analysis.cooldown_reading import DEATH_ECHO_MS
from wowperf.domain.base import Frozen
from wowperf.domain.season import CooldownAbility
from wowperf.lab.cooldown_moments import (
    Absence,
    Press,
    Pull,
    Reading,
    read_cooldowns_of,
    stretches_of,
)
from wowperf.lab.death_tools import Player
from wowperf.lab.level import kills_near
from wowperf.lab.measures import NightMeasures, PullKey
from wowperf.lab.night_measures import COMPARED_PULLS, compared_scope, read_apart
from wowperf.lab.nights import Night
from wowperf.lab.raid_cooldowns import RaidCooldowns
from wowperf.storage.database import Connection

PULLS = (
    "SELECT f.report_code, f.fight_id, f.side, f.start_ms, f.start_ms + r.reach_ms AS cut_ms, "
    f"r.reach_ms FROM (SELECT * FROM fights WHERE {COMPARED_PULLS}) f "
    "JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id"
)
"""Each pull compared, up to its loss."""


class ListedCooldowns(Frozen):
    """What the project lists for each raid cooldown: its name, its base cooldowns, one for each
    it has in the specialisations that hold it, whether it reduces damage, and its art, where the
    log gives one."""

    names: dict[int, str]
    cooldowns: dict[int, tuple[float, ...]]
    reduces: frozenset[int]
    icons: dict[int, str]


class NightCooldowns(ListedCooldowns):
    """The raid's cooldowns on one night of ours. `kills` counts the kills near it, and `pulls`
    are ours on every night compared, for what else is read on them, as `kill_pulls` are the
    kills."""

    night: Night
    kills: int
    reading: Reading
    players: dict[int, Player]
    pulls: tuple[Pull, ...]
    kill_pulls: tuple[Pull, ...] = ()


class KillCooldowns(ListedCooldowns):
    """The raid cooldowns of some kills of other guilds, no one in them named."""

    pulls: tuple[Pull, ...]


def _read_held(
    con: Connection, scope: Sequence[object], listed: RaidCooldowns
) -> dict[PullKey, dict[int, tuple[CooldownAbility, ...]]]:
    """The raid cooldowns each player of each pull has, by what they played in it."""
    held: dict[PullKey, dict[int, tuple[CooldownAbility, ...]]] = defaultdict(dict)
    for code, fight_id, player, class_name, spec in con.execute(
        "SELECT p.report_code, p.fight_id, p.actor_id, p.class_name, p.spec FROM players p "
        f"JOIN ({PULLS}) f ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "ORDER BY p.report_code, p.fight_id, p.actor_id",
        scope,
    ).fetchall():
        abilities = listed.for_spec(class_name or "", spec or "")
        if abilities:
            held[code, fight_id][player] = abilities
    return held


def _read_presses(
    con: Connection, scope: Sequence[object],
    held: Mapping[PullKey, Mapping[int, tuple[CooldownAbility, ...]]],
) -> dict[PullKey, list[Press]]:
    """Every raid cooldown pressed before each pull's loss by a player who has it, in time order:
    Avenging Wrath answers for the raid when a healer presses it, and for nobody otherwise."""
    ids = {
        each.ability_id
        for by_player in held.values() for abilities in by_player.values() for each in abilities
    }
    found: dict[PullKey, list[Press]] = defaultdict(list)
    for code, fight_id, player, ability_id, at_ms in con.execute(
        "SELECT c.report_code, c.fight_id, c.source_id, c.ability_id, c.ts - f.start_ms "
        f"FROM casts c JOIN ({PULLS}) f "
        "ON f.report_code = c.report_code AND f.fight_id = c.fight_id AND c.ts < f.cut_ms "
        "WHERE c.event_type = 'cast' AND c.ability_id IN (SELECT unnest(?)) "
        "ORDER BY c.report_code, c.fight_id, c.ts, c.seq",
        [*scope, sorted(ids)],
    ).fetchall():
        key = (code, fight_id)
        if any(each.ability_id == ability_id for each in held.get(key, {}).get(player, ())):
            found[key].append(Press(at_ms, player, ability_id))
    return found


def _read_openings(
    con: Connection, scope: Sequence[object]
) -> dict[PullKey, list[tuple[int, int]]]:
    """When each phase of each pull opened, in time order, one the pull came back to included."""
    found: dict[PullKey, list[tuple[int, int]]] = defaultdict(list)
    for code, fight_id, phase_id, at_ms in con.execute(
        "SELECT w.report_code, w.fight_id, w.phase_id, w.start_ms - f.start_ms "
        f"FROM phase_windows w JOIN ({PULLS}) f "
        "ON f.report_code = w.report_code AND f.fight_id = w.fight_id "
        "ORDER BY w.report_code, w.fight_id, w.seq",
        scope,
    ).fetchall():
        found[code, fight_id].append((phase_id, at_ms))
    return found


def _read_absences(
    con: Connection, scope: Sequence[object]
) -> dict[PullKey, dict[int, list[Absence]]]:
    """Each death of our players, and their first cast after it, which says that they are back:
    the first later than the core's `DEATH_ECHO_MS`, the border `dead_at` reads by."""
    found: dict[PullKey, dict[int, list[Absence]]] = defaultdict(lambda: defaultdict(list))
    for code, fight_id, player, from_ms, until_ms in con.execute(
        "SELECT d.report_code, d.fight_id, d.target_id, d.ts - f.start_ms, "
        "min(c.ts) - f.start_ms "
        f"FROM deaths d JOIN ({PULLS}) f "
        "ON f.report_code = d.report_code AND f.fight_id = d.fight_id AND f.side = 'ours' "
        "LEFT JOIN casts c ON c.report_code = d.report_code AND c.fight_id = d.fight_id "
        "AND c.source_id = d.target_id AND c.event_type = 'cast' AND c.ts > d.ts + ? "
        "GROUP BY d.report_code, d.fight_id, d.target_id, d.ts, f.start_ms "
        "ORDER BY d.report_code, d.fight_id, d.ts, d.target_id",
        [*scope, DEATH_ECHO_MS],
    ).fetchall():
        found[code, fight_id][player].append(Absence(from_ms, until_ms))
    return found


def _read_players(con: Connection, night: str) -> dict[int, Player]:
    """The players of one of our reports by actor id, which holds over the whole of it."""
    return {
        actor: (name, server) for actor, name, server in con.execute(
            "SELECT DISTINCT actor_id, name, server FROM players WHERE report_code = ?", [night]
        ).fetchall()
    }


def _read_icons(con: Connection, ids: Collection[int]) -> dict[int, str]:
    """The art of each cooldown, from any log that names it: an ability is no one's name."""
    return {
        int(ability_id): str(icon) for ability_id, icon in con.execute(
            "SELECT ability_id, min(icon) FROM abilities "
            "WHERE icon IS NOT NULL AND ability_id IN (SELECT unnest(?)) GROUP BY ability_id",
            [sorted(ids)],
        ).fetchall()
    }


def _by_side(
    con: Connection, scope: Sequence[object], listed: RaidCooldowns
) -> tuple[list[Pull], list[Pull]]:
    """Each pull of ours that `scope`, a `compared_scope`, keeps, and each kill."""
    held = _read_held(con, scope, listed)
    presses = _read_presses(con, scope, held)
    openings, absences = _read_openings(con, scope), _read_absences(con, scope)
    ours: list[Pull] = []
    kills: list[Pull] = []
    for code, fight_id, side, reach_ms in con.execute(
        f"SELECT report_code, fight_id, side, reach_ms FROM ({PULLS}) "
        "ORDER BY report_code, fight_id",
        scope,
    ).fetchall():
        key = (code, fight_id)
        pressed = tuple(presses.get(key, ()))
        is_ours = side == "ours"
        pull = Pull(
            key=key, reach_ms=reach_ms, presses=pressed,
            stretches=stretches_of(openings.get(key, ()), reach_ms, pressed),
            held=held.get(key, {}) if is_ours else {},
            absences={player: tuple(each) for player, each in absences.get(key, {}).items()},
        )
        (ours if is_ours else kills).append(pull)
    return ours, kills


def read_pulls(
    con: Connection, measures: NightMeasures, near: Collection[PullKey], listed: RaidCooldowns
) -> tuple[list[Pull], list[Pull]]:
    """Each pull of the nights of `measures`, and each of the kills `near` the last."""
    scope = compared_scope(
        measures.encounter_id, measures.difficulty,
        [night.report_code for night in measures.nights], near,
    )
    return _by_side(con, scope, listed)


def _what_is_listed(con: Connection, listed: RaidCooldowns) -> ListedCooldowns:
    names: dict[int, str] = {}
    cooldowns: dict[int, set[float]] = defaultdict(set)
    for _, abilities in listed.entries:
        for each in abilities:
            names[each.ability_id] = each.name
            cooldowns[each.ability_id].add(each.cooldown_seconds)
    return ListedCooldowns(
        names=names,
        cooldowns={ability_id: tuple(sorted(each)) for ability_id, each in cooldowns.items()},
        reduces=listed.reduces, icons=_read_icons(con, names),
    )


def read_kill_cooldowns(
    con: Connection, encounter_id: int, difficulty: int, kills: Collection[PullKey],
    listed: RaidCooldowns,
) -> KillCooldowns:
    """The raid cooldowns of the kills named, with no night of ours beside them."""
    _, pulls = _by_side(con, compared_scope(encounter_id, difficulty, [], kills), listed)
    return KillCooldowns(pulls=tuple(pulls), **dict(_what_is_listed(con, listed)))


def read_cooldowns(
    con: Connection, measures: NightMeasures, listed: RaidCooldowns, phases: Mapping[int, str]
) -> NightCooldowns:
    """The raid's cooldowns over the nights of `measures`, and the same kills near the last.
    `listed` is every raid cooldown there is, and `phases` what the raid calls each phase."""
    night = measures.nights[-1]
    near = kills_near(con, night.report_code, measures.encounter_id, measures.difficulty)
    ours, kills = read_pulls(con, measures, near, listed)
    return NightCooldowns(
        night=night, kills=len(near),
        reading=read_cooldowns_of(ours, night.report_code, kills, listed.reduces, phases),
        players=_read_players(con, night.report_code), pulls=tuple(ours),
        kill_pulls=tuple(kills), **dict(_what_is_listed(con, listed)),
    )


def with_cooldowns(measures: NightMeasures, cooldowns: NightCooldowns) -> NightMeasures:
    """The night's measures with the share of the kills' moments our pulls cover, last."""
    added = tuple(read_apart(each, measures.nights) for each in cooldowns.reading.measures)
    return measures.model_copy(update={"readings": (*measures.readings, *added)})

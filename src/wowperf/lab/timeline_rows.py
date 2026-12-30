# ABOUTME: Reads what the damage timeline draws: hits by the second, presses, effects, enemy casts.
# ABOUTME: One night of ours and the kills near it; the players and the names are our own alone.

from collections import defaultdict
from collections.abc import Collection, Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.domain.season import CooldownAbility, Defensives
from wowperf.lab.card_rows import read_cheat_art
from wowperf.lab.cheat_deaths import CheatDeath
from wowperf.lab.cooldown_moments import Pull, Stage
from wowperf.lab.cooldown_rows import PULLS, NightCooldowns
from wowperf.lab.measures import NightMeasures, PullKey
from wowperf.lab.night_measures import compared_scope
from wowperf.lab.timeline import Band, Sat, Shown, Struck, effects_of, turns_of
from wowperf.storage.database import Connection

UNNAMED = "Source non nommée"
"""What the page calls a hit whose ability the log does not name."""


class Member(Frozen):
    """A player of the night, by what they were in the last pull they were in."""

    name: str
    server: str | None
    role: str | None


class Button(Frozen):
    """One button of one player, a raid cooldown or a defensive of their own: its spell, the pulls
    of ours in which the player held it, and what each pull shows of it, by fight id. With
    `is_cheat` it is a cheat death, which nobody presses: `held` is then the pulls where the
    player had the talent, `off_spec` those they played in a specialisation that cannot take it,
    `unread` those never read for it, and `untold` those whose log gives no talent of the
    player."""

    player: int
    ability_id: int
    name: str
    cooldown_seconds: float
    is_raid: bool
    held: frozenset[int]
    shown: dict[int, tuple[Shown, ...]]
    is_cheat: bool = False
    off_spec: frozenset[int] = frozenset()
    unread: frozenset[int] = frozenset()
    untold: frozenset[int] = frozenset()


class TimelineRows(Frozen):
    """What the timeline is made of. `ours` and `kills` are the pulls by key, `phases` when each
    phase of each of our pulls opened, and `casts` the marks of each spell in each of them. The
    `icons` and the `spell_ids` of a name are the report's: several ids can share one name."""

    report_code: str
    ours: dict[PullKey, Sat]
    kills: dict[PullKey, Sat]
    struck: tuple[Struck, ...]
    kills_struck: tuple[Struck, ...]
    members: dict[int, Member]
    raid: tuple[Button, ...]
    own: tuple[Button, ...]
    our_presses: dict[PullKey, tuple[int, ...]]
    kill_presses: dict[PullKey, tuple[int, ...]]
    phases: dict[int, tuple[tuple[Stage, int], ...]]
    casts: dict[int, dict[str, tuple[int, ...]]]
    icons: dict[int, str]
    spell_ids: dict[str, tuple[int, ...]]


def _read_sats(
    con: Connection, scope: Sequence[object]
) -> tuple[dict[PullKey, Sat], dict[PullKey, Sat]]:
    """Our pulls and the kills, each with who was in it."""
    roles: dict[PullKey, dict[int, str | None]] = defaultdict(dict)
    for code, fight_id, player, role in con.execute(
        "SELECT p.report_code, p.fight_id, p.actor_id, p.role FROM players p "
        f"JOIN ({PULLS}) f ON f.report_code = p.report_code AND f.fight_id = p.fight_id",
        scope,
    ).fetchall():
        roles[code, fight_id][player] = role
    ours: dict[PullKey, Sat] = {}
    kills: dict[PullKey, Sat] = {}
    for code, fight_id, side, reach_ms in con.execute(
        f"SELECT report_code, fight_id, side, reach_ms FROM ({PULLS}) "
        "ORDER BY report_code, start_ms",
        scope,
    ).fetchall():
        key = (code, fight_id)
        (ours if side == "ours" else kills)[key] = Sat(reach_ms, roles.get(key, {}))
    return ours, kills


def _read_struck(con: Connection, scope: Sequence[object]) -> list[tuple[bool, Struck]]:
    """What each source took from each player, second by second, from each pull's start up to its
    loss, and whether the pull is ours."""
    rows = con.execute(
        "SELECT h.report_code, h.fight_id, f.side = 'ours', h.target_id, coalesce(a.name, ?), "
        "(h.ts - f.start_ms) // 1000, CAST(sum(h.amount + coalesce(h.absorbed, 0)) AS BIGINT), "
        "CAST(sum(CASE WHEN h.is_aoe THEN h.amount + coalesce(h.absorbed, 0) ELSE 0 END) "
        f"AS BIGINT) FROM damage_taken h JOIN ({PULLS}) f "
        "ON f.report_code = h.report_code AND f.fight_id = h.fight_id "
        "AND h.ts >= f.start_ms AND h.ts < f.cut_ms "
        "JOIN players p ON p.report_code = h.report_code AND p.fight_id = h.fight_id "
        "AND p.actor_id = h.target_id "
        "LEFT JOIN abilities a ON a.report_code = h.report_code AND a.ability_id = h.ability_id "
        "WHERE h.amount IS NOT NULL GROUP BY ALL ORDER BY ALL",
        [UNNAMED, *scope],
    ).fetchall()
    return [
        (is_ours, Struck((code, fight_id), player, source, second, amount, area))
        for code, fight_id, is_ours, player, source, second, amount, area in rows
    ]


def _read_members(con: Connection, scope: Sequence[object]) -> dict[int, Member]:
    return {
        actor: Member(name=name, server=server, role=role)
        for actor, name, server, role in con.execute(
            "SELECT p.actor_id, p.name, p.server, p.role FROM players p "
            f"JOIN ({PULLS}) f ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
            "WHERE f.side = 'ours' ORDER BY f.start_ms, p.actor_id",
            scope,
        ).fetchall()
    }


def _read_bands(
    con: Connection, scope: Sequence[object], names: Collection[str]
) -> dict[tuple[int, str], list[Band]]:
    """The effects of the raid cooldowns in each of our pulls, by name. A pet's is its owner's."""
    found: dict[tuple[int, str], list[Band]] = defaultdict(list)
    for fight_id, name, *band in con.execute(
        "SELECT b.fight_id, a.name, b.start_ms - f.start_ms, b.end_ms - f.start_ms, "
        "b.ability_id, CASE WHEN p.actor_id IS NOT NULL THEN p.actor_id END "
        f"FROM buff_bands b JOIN ({PULLS}) f "
        "ON f.report_code = b.report_code AND f.fight_id = b.fight_id AND f.side = 'ours' "
        "JOIN abilities a ON a.report_code = b.report_code AND a.ability_id = b.ability_id "
        "LEFT JOIN actors x ON x.report_code = b.report_code AND x.fight_id = b.fight_id "
        "AND x.actor_id = b.source_id "
        "LEFT JOIN players p ON p.report_code = b.report_code AND p.fight_id = b.fight_id "
        "AND p.actor_id = coalesce(x.pet_owner, b.source_id) "
        "WHERE a.name IN (SELECT unnest(?)) ORDER BY ALL",
        [*scope, sorted(names)],
    ).fetchall():
        found[fight_id, name].append(Band(*band))
    return found


def _read_worn(
    con: Connection, scope: Sequence[object], ids: Collection[int], names: Collection[str]
) -> dict[tuple[int, int], list[tuple[str, Band]]]:
    """The effects of the players' own defensives, by pull and player, each with its name: the
    log's own table of what a player gave, which every pull of ours has."""
    found: dict[tuple[int, int], list[tuple[str, Band]]] = defaultdict(list)
    for fight_id, player, name, from_ms, to_ms, ability_id in con.execute(
        "SELECT u.fight_id, u.actor_id, u.name, u.start_ms - f.start_ms, u.end_ms - f.start_ms, "
        f"u.ability_id FROM auras u JOIN ({PULLS}) f "
        "ON f.report_code = u.report_code AND f.fight_id = u.fight_id AND f.side = 'ours' "
        "WHERE u.ability_id IN (SELECT unnest(?)) OR u.name IN (SELECT unnest(?)) ORDER BY ALL",
        [*scope, sorted(ids), sorted(names)],
    ).fetchall():
        found[fight_id, player].append((name, Band(from_ms, to_ms, ability_id, player)))
    return found


def _raid_buttons(
    pulls: Sequence[Pull], bands: Mapping[tuple[int, str], Sequence[Band]]
) -> tuple[Button, ...]:
    """The raid cooldowns our players pressed that night, the pulls each holds nothing in left
    out of its presses."""
    abilities: dict[tuple[int, int], CooldownAbility] = {}
    holding: dict[tuple[int, int], set[int]] = defaultdict(set)
    shown: dict[tuple[int, int], dict[int, tuple[Shown, ...]]] = defaultdict(dict)
    for pull in pulls:
        for player, held in pull.held.items():
            for ability in held:
                holding[player, ability.ability_id].add(pull.key[1])
                presses = [
                    press.at_ms for press in pull.presses
                    if (press.player, press.ability_id) == (player, ability.ability_id)
                ]
                found = effects_of(
                    presses, bands.get((pull.key[1], ability.name), ()), player,
                    ability.ability_id, infers_before=False,
                )
                if found:
                    abilities[player, ability.ability_id] = ability
                    shown[player, ability.ability_id][pull.key[1]] = found
    return _buttons(abilities, holding, shown, is_raid=True)


def _buttons(
    abilities: Mapping[tuple[int, int], CooldownAbility],
    holding: Mapping[tuple[int, int], Collection[int]],
    shown: Mapping[tuple[int, int], dict[int, tuple[Shown, ...]]], *, is_raid: bool,
) -> tuple[Button, ...]:
    return tuple(
        Button(
            player=player, ability_id=ability_id, name=ability.name,
            cooldown_seconds=ability.cooldown_seconds, is_raid=is_raid,
            held=frozenset(holding[player, ability_id]), shown=shown[player, ability_id],
        )
        for (player, ability_id), ability in abilities.items()
    )


def _read_own_buttons(
    con: Connection, scope: Sequence[object], defensives: Defensives
) -> tuple[Button, ...]:
    """The defensives of their own our players pressed that night, by what each played in each
    pull."""
    listed = {each for _, found in defensives.entries for each in found}
    worn = _read_worn(
        con, scope, {each.ability_id for each in listed}, {each.name for each in listed}
    )
    presses: dict[tuple[int, int, int], list[int]] = defaultdict(list)
    for fight_id, player, ability_id, at_ms in con.execute(
        "SELECT c.fight_id, c.source_id, c.ability_id, c.ts - f.start_ms "
        f"FROM casts c JOIN ({PULLS}) f ON f.report_code = c.report_code "
        "AND f.fight_id = c.fight_id AND f.side = 'ours' AND c.ts < f.cut_ms "
        "WHERE c.event_type = 'cast' AND c.ability_id IN (SELECT unnest(?)) "
        "ORDER BY c.fight_id, c.ts, c.seq",
        [*scope, sorted(each.ability_id for each in listed)],
    ).fetchall():
        presses[fight_id, player, ability_id].append(at_ms)
    abilities: dict[tuple[int, int], CooldownAbility] = {}
    holding: dict[tuple[int, int], set[int]] = defaultdict(set)
    shown: dict[tuple[int, int], dict[int, tuple[Shown, ...]]] = defaultdict(dict)
    for fight_id, player, class_name, spec in con.execute(
        "SELECT p.fight_id, p.actor_id, p.class_name, p.spec FROM players p "
        f"JOIN ({PULLS}) f ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "WHERE f.side = 'ours' ORDER BY f.start_ms, p.actor_id",
        scope,
    ).fetchall():
        for ability in defensives.for_spec(class_name or "", spec or ""):
            holding[player, ability.ability_id].add(fight_id)
            bands = [
                band for name, band in worn.get((fight_id, player), ())
                if name == ability.name or band.ability_id == ability.ability_id
            ]
            found = effects_of(
                presses.get((fight_id, player, ability.ability_id), ()), bands, player,
                ability.ability_id, infers_before=True,
            )
            if found:
                abilities[player, ability.ability_id] = ability
                shown[player, ability.ability_id][fight_id] = found
    return _buttons(abilities, holding, shown, is_raid=False)


def _read_cheat_buttons(
    con: Connection, scope: Sequence[object], listed: Sequence[CheatDeath]
) -> tuple[Button, ...]:
    """The cheat deaths our players could take that night, by what each played in each pull,
    and any other that triggered: each a row of its player's own, triggered or not."""
    shown: dict[tuple[int, int], dict[int, list[Shown]]] = defaultdict(lambda: defaultdict(list))
    for fight_id, player, spell_id, at_ms, lasted_ms in con.execute(
        "SELECT c.fight_id, c.actor_id, c.spell_id, c.at_ms - f.start_ms, "
        f"c.effect_end_ms - c.at_ms FROM cheat_deaths c JOIN ({PULLS}) f "
        "ON f.report_code = c.report_code AND f.fight_id = c.fight_id AND f.side = 'ours' "
        "AND c.at_ms < f.cut_ms ORDER BY f.start_ms, c.at_ms, c.actor_id, c.spell_id",
        scope,
    ).fetchall():
        shown[player, spell_id][fight_id].append(Shown(at_ms, lasted_ms))
    ours = (
        f"JOIN ({PULLS}) f ON f.report_code = x.report_code AND f.fight_id = x.fight_id "
        "AND f.side = 'ours'"
    )
    seats: dict[int, dict[int, tuple[str | None, str | None]]] = defaultdict(dict)
    for fight_id, player, class_name, spec in con.execute(
        f"SELECT x.fight_id, x.actor_id, x.class_name, x.spec FROM players x {ours} "
        "ORDER BY f.start_ms, x.actor_id",
        scope,
    ).fetchall():
        seats[player][fight_id] = class_name, spec
    taken: dict[tuple[int, int], set[int]] = defaultdict(set)
    for fight_id, player, entry_id in con.execute(
        f"SELECT x.fight_id, x.actor_id, x.entry_id FROM player_talents x {ours} "
        "WHERE x.entry_id IN (SELECT unnest(?))",
        [*scope, [each.talent_id for each in listed]],
    ).fetchall():
        taken[player, entry_id].add(fight_id)
    untold: dict[int, set[int]] = defaultdict(set)
    for fight_id, player in con.execute(
        f"SELECT x.fight_id, x.actor_id FROM players x {ours} JOIN cheat_death_pulls r "
        "ON r.report_code = x.report_code AND r.fight_id = x.fight_id "
        "ANTI JOIN player_talents t ON t.report_code = x.report_code "
        "AND t.fight_id = x.fight_id AND t.actor_id = x.actor_id",
        scope,
    ).fetchall():
        untold[player].add(fight_id)
    unread = frozenset(fight_id for (fight_id,) in con.execute(
        f"SELECT f.fight_id FROM ({PULLS}) f ANTI JOIN cheat_death_pulls r "
        "ON r.report_code = f.report_code AND r.fight_id = f.fight_id WHERE f.side = 'ours'",
        scope,
    ).fetchall())
    found = []
    for player, played in seats.items():
        for each in listed:
            pulls = shown.get((player, each.spell_id), {})
            off_spec = {
                fight_id for fight_id, seat in played.items() if not each.is_open_to(*seat)
            } - set(pulls)
            if len(off_spec) == len(played):
                continue
            found.append(Button(
                player=player, ability_id=each.spell_id, name=each.name,
                cooldown_seconds=each.recharge_ms / 1000, is_raid=False, is_cheat=True,
                held=frozenset(taken[player, each.talent_id] | set(pulls)),
                shown={fight_id: tuple(times) for fight_id, times in pulls.items()},
                off_spec=frozenset(off_spec), unread=unread,
                untold=frozenset(untold[player] - set(pulls)),
            ))
    return tuple(found)


def _read_casts(
    con: Connection, scope: Sequence[object]
) -> dict[int, dict[str, tuple[int, ...]]]:
    """The marks of each spell an enemy starts to cast, in each of our pulls up to its loss."""
    starts: dict[int, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for fight_id, name, at_ms in con.execute(
        "SELECT c.fight_id, a.name, c.ts - f.start_ms "
        f"FROM enemy_casts c JOIN ({PULLS}) f ON f.report_code = c.report_code "
        "AND f.fight_id = c.fight_id AND f.side = 'ours' AND c.ts < f.cut_ms "
        "JOIN abilities a ON a.report_code = c.report_code AND a.ability_id = c.ability_id "
        "WHERE c.event_type = 'begincast' AND a.name IS NOT NULL "
        "ORDER BY c.fight_id, c.ts, a.name",
        scope,
    ).fetchall():
        starts[fight_id][name].append(at_ms)
    return {
        fight_id: {name: tuple(turns_of(each)) for name, each in by_name.items()}
        for fight_id, by_name in starts.items()
    }


def read_timeline(
    con: Connection, measures: NightMeasures, cooldowns: NightCooldowns, defensives: Defensives,
    listed: Sequence[CheatDeath] = (),
) -> TimelineRows | None:
    """The last night of `measures` beside the same kills as its raid cooldowns, `cooldowns`,
    which holds the presses of both. `listed` are the cheat deaths. None where no pull of ours
    has a length."""
    night = cooldowns.night.report_code
    scope = compared_scope(
        measures.encounter_id, measures.difficulty, [night],
        [pull.key for pull in cooldowns.kill_pulls],
    )
    ours, kills = _read_sats(con, scope)
    if not any(sat.reach_ms > 0 for sat in ours.values()):
        return None
    pulls = [pull for pull in cooldowns.pulls if pull.key[0] == night]
    struck = _read_struck(con, scope)
    icons: dict[int, str] = {}
    spell_ids: dict[str, list[int]] = defaultdict(list)
    for name, ability_id, icon in con.execute(
        "SELECT name, ability_id, icon FROM abilities "
        "WHERE report_code = ? AND name IS NOT NULL ORDER BY name, ability_id",
        [night],
    ).fetchall():
        spell_ids[name].append(ability_id)
        if icon:
            icons[ability_id] = icon
    return TimelineRows(
        report_code=night, ours=ours, kills=kills,
        struck=tuple(hit for is_ours, hit in struck if is_ours),
        kills_struck=tuple(hit for is_ours, hit in struck if not is_ours),
        members=_read_members(con, scope),
        raid=_raid_buttons(
            pulls, _read_bands(con, scope, {
                ability.name for pull in pulls for held in pull.held.values() for ability in held
            }),
        ),
        own=(
            *_read_own_buttons(con, scope, defensives), *_read_cheat_buttons(con, scope, listed)
        ),
        our_presses={pull.key: tuple(press.at_ms for press in pull.presses) for pull in pulls},
        kill_presses={
            pull.key: tuple(press.at_ms for press in pull.presses)
            for pull in cooldowns.kill_pulls
        },
        phases={
            pull.key[1]: tuple(
                (stage, stretch.opened_ms)
                for stage, stretch in pull.stretches.items()
                if stage.phase_id is not None and stretch.opened_ms > 0
            )
            for pull in pulls
        },
        casts=_read_casts(con, scope),
        icons={**icons, **read_cheat_art(con, listed)},
        spell_ids={name: tuple(ids) for name, ids in spell_ids.items()},
    )

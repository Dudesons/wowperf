# ABOUTME: Reads what a death card shows, for each counted death of one night: the hits, the heals
# ABOUTME: and the presses of its last seconds, what the others could give, and the other healers.

from bisect import bisect_right
from collections import defaultdict
from collections.abc import Collection, Sequence
from itertools import groupby

from wowperf.domain.analysis.cooldown_reading import DEATH_ECHO_MS
from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
from wowperf.domain.auras import Aura, AuraBand, PlayerAuras, band_holding, resolve_aura
from wowperf.domain.base import Frozen
from wowperf.domain.season import ExternalAbility
from wowperf.lab.cheat_deaths import CheatDeath, art_of, state_at
from wowperf.lab.views import TOOK_SOMETHING
from wowperf.storage.database import Connection, Row, records

RUN_UP_MS = round(1000 * RUN_UP_SECONDS)
"""How far back a card goes: the core's run-up, which is also how far the healing a dying player
received is stored."""


class LastSecondsFact(Frozen):
    """Something of a player's last seconds, `ago_ms` before their death `order` of the pull."""

    fight_id: int
    order: int
    ago_ms: int

    @property
    def timestamp_ms(self) -> int:
        """Its moment on the card's own clock, which reads `RUN_UP_MS` at the death."""
        return RUN_UP_MS - self.ago_ms


class HitFacts(LastSecondsFact):
    """A hit on a player in the last seconds before their death. `took` is the health and the
    shields it took, and `lost` the health alone. `life` is what was left after it, None with
    `max_life` where the log does not state the player's. `struck` is what it was worth before
    anything was taken off, or what reached the health where the log does not say, as the core
    reads it; `mitigated`, `absorbed` and `overkill` are what the game took off, what a shield
    took, and what went past nothing."""

    ability_id: int
    ability: str | None
    took: int
    lost: int
    life: int | None
    max_life: int | None
    struck: int
    mitigated: int
    absorbed: int
    overkill: int
    is_area: bool
    is_tick: bool


class HealFacts(LastSecondsFact):
    """A heal that landed on a player in the last seconds before their death or, where `is_soak`,
    damage a shield on them took: the ability is then the shield's. `caster_id` tells its caster
    from another player of the same name, and is None with `caster` where no player of the pull
    cast it, as for a pet or a totem."""

    is_soak: bool
    ability_id: int
    ability: str | None
    amount: int
    caster_id: int | None
    caster: str | None


class PressFacts(LastSecondsFact):
    """A press, in the last seconds before their death, of one of the player's own defensives.
    `covered_ago_ms` is how long before the death its buff came up and went down, cut to the
    card's seconds, None where the log shows no buff over that press."""

    ability_id: int
    ability: str
    covered_ago_ms: tuple[int, int] | None


class HealerFacts(Frozen):
    """Another healer at a counted death. `died_ago_ms` is how long before it they had died, None
    for one alive; the five counts say where their casts of the last seconds were aimed; `listed`
    is how many group healing cooldowns their specialisation has."""

    fight_id: int
    order: int
    healer_id: int
    healer: str
    class_name: str | None
    spec: str | None
    died_ago_ms: int | None
    at_player: int
    at_self: int
    at_other_players: int
    at_non_players: int
    untargeted: int
    last_at_player_ago_ms: int | None
    listed: int


class HealerCooldownFacts(Frozen):
    """Where a group healing cooldown of the healer `healer_id` stood at a counted death: `state`
    is the core's `Reading`, and `press_ago_ms` how long before the death the press it rests on
    was, None where it rests on none."""

    fight_id: int
    order: int
    healer_id: int
    ability_id: int
    ability: str
    state: str
    press_ago_ms: int | None
    cooldown_seconds: float


class ExternalFacts(Frozen):
    """The state, at a counted death, of a defensive another player could give. `owner_dead` is
    whether that player had died earlier in the pull and had cast nothing later than
    `DEATH_ECHO_MS` after their latest death, brought back or not."""

    fight_id: int
    order: int
    ability_id: int | None
    ability: str
    state: str
    seconds: float | None
    owner: str
    owner_server: str | None
    owner_dead: bool


class CheatFacts(Frozen):
    """Where a cheat death the dying player's specialisation can take stood at a counted death
    (`cheat_deaths.state_at`), and how long before the death it last triggered, None where it had
    not in the pull."""

    fight_id: int
    order: int
    spell_id: int
    ability: str
    state: str
    ago_ms: int | None
    recharge_ms: int


class CardRows(Frozen):
    """What the cards read beside the night's own rows. `icons` holds the art of the defensives,
    of the healers' cooldowns and of the cheat deaths, by ability id: of every one judged at a
    death of any report, so of more than the cards name. `unread` counts the pulls with a counted
    death whose cheat deaths were never read."""

    hits: tuple[HitFacts, ...] = ()
    heals: tuple[HealFacts, ...] = ()
    presses: tuple[PressFacts, ...] = ()
    externals: tuple[ExternalFacts, ...] = ()
    healers: tuple[HealerFacts, ...] = ()
    healer_cooldowns: tuple[HealerCooldownFacts, ...] = ()
    cheats: tuple[CheatFacts, ...] = ()
    unread: int = 0
    icons: dict[int, str] = {}


NO_CARD_ROWS = CardRows()

FIRST_MOMENT = f"greatest(d.ts - {RUN_UP_MS}, coalesce(d.previous_ts + 1, 0))"
LAST_SECONDS = f"BETWEEN {FIRST_MOMENT} AND d.ts"
"""The moments a card of the death `d` covers: a player brought back a few seconds before dying
again is read over their last life alone, as the core's `last_of_life` reads it."""


def _counted(scope_sql: str) -> str:
    """The counted deaths of the pulls `scope_sql` keeps, each with its player's previous one."""
    return f"""
counted AS (
  SELECT * FROM (
    SELECT k.report_code, k.fight_id, k.actor_id, k.ts, k.death_order, k.before_loss,
           lag(k.ts) OVER (
             PARTITION BY k.report_code, k.fight_id, k.actor_id ORDER BY k.ts
           ) AS previous_ts
    FROM (SELECT * FROM fights WHERE {scope_sql}) f
    JOIN death_kinds k ON k.report_code = f.report_code AND k.fight_id = f.fight_id
  )
  WHERE before_loss
)"""


def _read_hits(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[HitFacts, ...]:
    rows = records(
        con,
        f"""
WITH {_counted(scope_sql)}
SELECT d.fight_id, d.death_order AS "order", d.ts - t.ts AS ago_ms, t.ability_id,
       a.name AS ability, coalesce(t.amount, 0) + coalesce(t.absorbed, 0) AS took,
       coalesce(t.amount, 0) AS lost,
       CASE WHEN t.resource_actor = 2 AND t.max_hit_points > 0 THEN t.hit_points END AS life,
       CASE WHEN t.resource_actor = 2 AND t.hit_points IS NOT NULL AND t.max_hit_points > 0
            THEN t.max_hit_points END AS max_life,
       coalesce(t.unmitigated_amount, t.amount, 0) AS struck,
       coalesce(t.mitigated, 0) AS mitigated, coalesce(t.absorbed, 0) AS absorbed,
       coalesce(t.overkill, 0) AS overkill, coalesce(t.is_aoe, false) AS is_area,
       coalesce(t.tick, false) AS is_tick
FROM counted d
JOIN damage_taken t
  ON t.report_code = d.report_code AND t.fight_id = d.fight_id AND t.target_id = d.actor_id
 AND t.ts {LAST_SECONDS}
 AND {TOOK_SOMETHING}
LEFT JOIN abilities a ON a.report_code = t.report_code AND a.ability_id = t.ability_id
ORDER BY d.fight_id, d.death_order, t.ts, t.seq
""",
        scope,
    )
    return tuple(HitFacts(**row) for row in rows)


def _read_heals(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[HealFacts, ...]:
    """The log's third type of row in that stream, `removebuff`, only says that a buff ended."""
    rows = records(
        con,
        f"""
WITH {_counted(scope_sql)}
SELECT d.fight_id, d.death_order AS "order", d.ts - h.ts AS ago_ms,
       h.event_type = 'absorbed' AS is_soak, h.ability_id, a.name AS ability,
       coalesce(h.amount, 0) AS amount, p.actor_id AS caster_id, p.name AS caster
FROM counted d
JOIN healing h
  ON h.report_code = d.report_code AND h.fight_id = d.fight_id AND h.target_id = d.actor_id
 AND h.ts {LAST_SECONDS}
 AND h.event_type IN ('heal', 'absorbed')
LEFT JOIN abilities a ON a.report_code = h.report_code AND a.ability_id = h.ability_id
LEFT JOIN players p
  ON p.report_code = h.report_code AND p.fight_id = h.fight_id AND p.actor_id = h.source_id
ORDER BY d.fight_id, d.death_order, h.ts, h.seq
""",
        scope,
    )
    return tuple(HealFacts(**row) for row in rows)


def _covered(press: Row, bands: Sequence[Row]) -> tuple[int, int] | None:
    """The window of a press's own buff, looked for as the core's card looks for it: `bands` are
    those of the player's auras that carry its id or its name."""
    auras = PlayerAuras(
        actor_id=press["actor_id"],
        on_self=tuple(
            Aura(
                ability_id=ability_id, name=name, total_uptime_ms=0, uses=0,
                bands=tuple(
                    AuraBand(start_ms=band["start_ms"], end_ms=band["end_ms"]) for band in each
                ),
            )
            for (ability_id, name), each in groupby(
                bands, key=lambda band: (band["aura_id"], band["aura"])
            )
        ),
    )
    aura = resolve_aura(auras, press["ability_id"], press["ability"])
    if aura is None:
        return None
    band = band_holding(aura, press["first_ts"], press["died_ts"], press["ts"])
    return None if band is None else (press["died_ts"] - band[0], press["died_ts"] - band[1])


def _read_presses(
    con: Connection, scope_sql: str, scope: Sequence[object],
    own_externals: Collection[ExternalAbility],
) -> tuple[PressFacts, ...]:
    """One row per press and per stretch a buff of its id or its name was up, or one row alone
    where there is none; the rows of one press are folded into it. One of `own_externals` is
    pressed under any id it is cast as, on the player themself or on no one in particular: given
    to a teammate, it is no press for the one who dies."""
    ids = sorted({(one.ability_id, cast_id) for one in own_externals for cast_id in one.cast_ids})
    rows = records(
        con,
        f"""
WITH {_counted(scope_sql)},
own_externals AS (SELECT unnest(?::INTEGER[]) AS ability_id, unnest(?::INTEGER[]) AS cast_id),
pressed AS (
  SELECT d.report_code, d.fight_id, d.actor_id, d.death_order, d.ts AS died_ts,
         {FIRST_MOMENT} AS first_ts, c.ts, c.seq, x.ability_id,
         coalesce(a.name, x.name) AS ability
  FROM counted d
  JOIN death_defensives x
    ON x.report_code = d.report_code AND x.fight_id = d.fight_id
   AND x.actor_id = d.actor_id AND x.ts = d.ts AND x.grp = 'own'
  LEFT JOIN own_externals o ON o.ability_id = x.ability_id
  JOIN casts c
    ON c.report_code = d.report_code AND c.fight_id = d.fight_id AND c.source_id = d.actor_id
   AND c.ability_id = coalesce(o.cast_id, x.ability_id) AND c.event_type = 'cast'
   AND c.ts {LAST_SECONDS}
   AND (o.cast_id IS NULL OR coalesce(c.target_id, -1) IN (-1, d.actor_id))
  LEFT JOIN abilities a ON a.report_code = c.report_code AND a.ability_id = c.ability_id
)
SELECT p.*, u.ability_id AS aura_id, u.name AS aura, u.start_ms, u.end_ms
FROM pressed p
LEFT JOIN auras u
  ON u.report_code = p.report_code AND u.fight_id = p.fight_id AND u.actor_id = p.actor_id
 AND (u.ability_id = p.ability_id OR u.name = p.ability)
ORDER BY p.fight_id, p.death_order, p.ts, p.seq, aura_id, aura, u.start_ms
""",
        [*scope, [one for one, _ in ids], [cast_id for _, cast_id in ids]],
    )
    found: list[PressFacts] = []
    for _, each in groupby(rows, key=lambda row: (row["fight_id"], row["death_order"], row["seq"])):
        press, *more = each
        bands = [row for row in (press, *more) if row["aura_id"] is not None]
        found.append(
            PressFacts(
                fight_id=press["fight_id"], order=press["death_order"],
                ago_ms=press["died_ts"] - press["ts"], ability_id=press["ability_id"],
                ability=press["ability"], covered_ago_ms=_covered(press, bands),
            )
        )
    return tuple(found)


def _read_healers(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[HealerFacts, ...]:
    rows = records(
        con,
        f"""
WITH {_counted(scope_sql)}
SELECT d.fight_id, d.death_order AS "order", h.healer_id, p.name AS healer, p.class_name, p.spec,
       d.ts - h.died_ts AS died_ago_ms, h.at_player, h.at_self, h.at_other_players,
       h.at_non_players, h.untargeted, d.ts - h.last_at_player_ts AS last_at_player_ago_ms,
       h.listed
FROM counted d
JOIN death_healers h
  ON h.report_code = d.report_code AND h.fight_id = d.fight_id
 AND h.actor_id = d.actor_id AND h.ts = d.ts
JOIN players p
  ON p.report_code = h.report_code AND p.fight_id = h.fight_id AND p.actor_id = h.healer_id
ORDER BY d.fight_id, d.death_order, p.name, p.server, h.healer_id
""",
        scope,
    )
    return tuple(HealerFacts(**row) for row in rows)


def _read_healer_cooldowns(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[HealerCooldownFacts, ...]:
    rows = records(
        con,
        f"""
WITH {_counted(scope_sql)}
SELECT d.fight_id, d.death_order AS "order", h.healer_id, h.ability_id, h.name AS ability,
       h.state, d.ts - h.press_ts AS press_ago_ms, h.cooldown_seconds
FROM counted d
JOIN death_healer_cooldowns h
  ON h.report_code = d.report_code AND h.fight_id = d.fight_id
 AND h.actor_id = d.actor_id AND h.ts = d.ts
JOIN players p
  ON p.report_code = h.report_code AND p.fight_id = h.fight_id AND p.actor_id = h.healer_id
ORDER BY d.fight_id, d.death_order, p.name, p.server, h.healer_id, h.name, h.ability_id
""",
        scope,
    )
    return tuple(HealerCooldownFacts(**row) for row in rows)


def _read_externals(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[ExternalFacts, ...]:
    """`dead` holds the owners who had died earlier in the pull: `fallen` is their last death
    before the one judged, and one who has cast later than `DEATH_ECHO_MS` after it was brought
    back. It is the core's `dead_at`, in SQL.

    A row of `resurrections` is not read: it dates the spell, not the return. On five of our
    nights it would have called an owner alive at 7 deaths more, and at 6 of them that owner shows
    no sign of life until the pull ends, not a cast nor a hit dealt or taken (measured
    2026-12-27)."""
    rows = records(
        con,
        f"""
WITH {_counted(scope_sql)},
given AS (
  SELECT d.report_code, d.fight_id, d.death_order, d.ts, x.owner_id, x.ability_id, x.name,
         x.state, x.seconds
  FROM counted d
  JOIN death_defensives x
    ON x.report_code = d.report_code AND x.fight_id = d.fight_id
   AND x.actor_id = d.actor_id AND x.ts = d.ts
  WHERE x.grp = 'external'
),
fallen AS (
  SELECT g.report_code, g.fight_id, g.ts, g.owner_id, max(k.ts) AS died_ts
  FROM (SELECT DISTINCT report_code, fight_id, ts, owner_id FROM given) g
  JOIN deaths k
    ON k.report_code = g.report_code AND k.fight_id = g.fight_id
   AND k.target_id = g.owner_id AND k.ts < g.ts
  GROUP BY g.report_code, g.fight_id, g.ts, g.owner_id
),
dead AS (
  SELECT l.report_code, l.fight_id, l.ts, l.owner_id
  FROM fallen l
  ANTI JOIN casts c
    ON c.report_code = l.report_code AND c.fight_id = l.fight_id AND c.source_id = l.owner_id
   AND c.event_type = 'cast' AND c.ts > l.died_ts + ? AND c.ts <= l.ts
)
SELECT g.fight_id, g.death_order AS "order", g.ability_id, g.name AS ability, g.state,
       g.seconds, p.name AS owner, p.server AS owner_server, l.ts IS NOT NULL AS owner_dead
FROM given g
JOIN players p
  ON p.report_code = g.report_code AND p.fight_id = g.fight_id AND p.actor_id = g.owner_id
LEFT JOIN dead l
  ON l.report_code = g.report_code AND l.fight_id = g.fight_id AND l.ts = g.ts
 AND l.owner_id = g.owner_id
ORDER BY g.fight_id, g.death_order, g.name, g.ability_id, p.name, p.server, g.owner_id
""",
        [*scope, DEATH_ECHO_MS],
    )
    return tuple(ExternalFacts(**row) for row in rows)


def _read_cheats(
    con: Connection, scope_sql: str, scope: Sequence[object], listed: Sequence[CheatDeath]
) -> tuple[tuple[CheatFacts, ...], int]:
    """The cheat deaths open to each dying player, and how many pulls of theirs were never read
    for them. A death of a player the log gives no talent of has the one that triggered alone."""
    if not listed:
        return (), 0
    deaths = con.execute(
        f"""
WITH {_counted(scope_sql)}
SELECT d.fight_id, d.death_order, d.actor_id, d.ts, p.class_name, p.spec,
       r.report_code IS NOT NULL
FROM counted d
JOIN players p
  ON p.report_code = d.report_code AND p.fight_id = d.fight_id AND p.actor_id = d.actor_id
LEFT JOIN cheat_death_pulls r ON r.report_code = d.report_code AND r.fight_id = d.fight_id
ORDER BY d.fight_id, d.death_order
""",
        list(scope),
    ).fetchall()
    pulls = f"(SELECT report_code, fight_id FROM fights WHERE {scope_sql}) f"
    talents = {
        (fight_id, actor): frozenset(entries)
        for fight_id, actor, entries in con.execute(
            f"SELECT t.fight_id, t.actor_id, list(t.entry_id) FROM player_talents t JOIN {pulls} "
            "ON f.report_code = t.report_code AND f.fight_id = t.fight_id GROUP BY ALL",
            list(scope),
        ).fetchall()
    }
    triggers: dict[tuple[int, int, int], list[int]] = defaultdict(list)
    for fight_id, actor, spell_id, at_ms in con.execute(
        f"SELECT c.fight_id, c.actor_id, c.spell_id, c.at_ms FROM cheat_deaths c JOIN {pulls} "
        "ON f.report_code = c.report_code AND f.fight_id = c.fight_id ORDER BY c.at_ms",
        list(scope),
    ).fetchall():
        triggers[fight_id, actor, spell_id].append(at_ms)
    found = []
    for fight_id, order, actor, died_ms, class_name, spec, is_read in deaths:
        for each in (listed if is_read else ()):
            if not each.is_open_to(class_name, spec):
                continue
            times = triggers.get((fight_id, actor, each.spell_id), [])
            before = bisect_right(times, died_ms)
            state = state_at(each, before > 0, talents.get((fight_id, actor)))
            if state is not None:
                found.append(CheatFacts(
                    fight_id=fight_id, order=order, spell_id=each.spell_id, ability=each.name,
                    state=state, ago_ms=died_ms - times[before - 1] if before else None,
                    recharge_ms=each.recharge_ms,
                ))
    return tuple(found), len({fight_id for fight_id, *_, is_read in deaths if not is_read})


def read_cheat_art(con: Connection, listed: Sequence[CheatDeath]) -> dict[int, str]:
    """The art of each cheat death, from any report held: a log names what somebody in it had, and
    a page also draws the talent nobody took."""
    ids = [
        one for each in listed for one in (each.spell_id, each.trigger_id, each.effect_id) if one
    ]
    return art_of(listed, dict(con.execute(
        "SELECT ability_id, min(icon) FROM abilities "
        "WHERE icon IS NOT NULL AND ability_id IN (SELECT unnest(?)) GROUP BY ability_id",
        [ids],
    ).fetchall()))


def read_card_rows(
    con: Connection, scope_sql: str, scope: Sequence[object], listed: Sequence[CheatDeath] = (),
    own_externals: Collection[ExternalAbility] = (),
) -> CardRows:
    """The rows of the counted deaths of the pulls `scope_sql` keeps, in the order of the deaths
    and, for the hits, the heals and the presses, of time. `listed` are the cheat deaths, and
    `own_externals` the externals a player can cast on themself."""
    cheats, unread = _read_cheats(con, scope_sql, scope, listed)
    # The ids are those of every report's deaths: more art than these pulls' cards name.
    icons = con.execute(
        f"""
SELECT DISTINCT a.ability_id, a.icon
FROM (SELECT DISTINCT report_code FROM fights WHERE {scope_sql}) f
JOIN abilities a ON a.report_code = f.report_code
WHERE a.icon IS NOT NULL AND a.ability_id IN (
  SELECT ability_id FROM death_defensives UNION SELECT ability_id FROM death_healer_cooldowns
)
ORDER BY a.ability_id
""",
        list(scope),
    ).fetchall()
    art = {int(ability_id): str(icon) for ability_id, icon in icons}
    return CardRows(
        hits=_read_hits(con, scope_sql, scope),
        heals=_read_heals(con, scope_sql, scope),
        presses=_read_presses(con, scope_sql, scope, own_externals),
        externals=_read_externals(con, scope_sql, scope),
        healers=_read_healers(con, scope_sql, scope),
        healer_cooldowns=_read_healer_cooldowns(con, scope_sql, scope),
        cheats=cheats, unread=unread,
        icons={**art, **read_cheat_art(con, listed)},
    )

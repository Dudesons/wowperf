# ABOUTME: What a page's tooltips say of a spell and of a monster, over its pulls up to each loss.
# ABOUTME: Read from the log, beside the boss file's sentence; a line neither gives is left out.

from collections.abc import Iterable, Mapping, Sequence

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.base import Frozen
from wowperf.lab.death_classes import ClassCount, DeathClass, classes_found
from wowperf.lab.figures import clock
from wowperf.lab.glossary import Glossary
from wowperf.storage.database import Connection, records

HIGH_SHARE = 0.9
"""The hits that take at least `Spell.high_share` of a life are one in ten."""

HIGH_SHARE_HITS = 10
"""Below this many direct hits none is one in ten, and `Spell.high_share` is left out."""


class SpellFacts(Frozen):
    """An ability that hit a player before a loss, or killed one. `casters` are the monsters that
    dealt it, none where the room did. `share` and `high_share` are what one direct hit takes of
    a life, in percent, the median and the ninth decile, None where no hit that took something
    carries its victim's life; `high_share` is also None below `HIGH_SHARE_HITS` direct hits."""

    ability_id: int
    icon: str | None
    casters: tuple[str, ...]
    over_time: bool
    share: float | None
    high_share: float | None


class MobFacts(Frozen):
    """A type of monster that came as an add, or that killed. `first_ms` is when its first one
    arrives, the median of the pulls that saw it. `ability` is what it killed most with."""

    game_id: int
    arrived: int = 0
    pulls: int = 0
    first_ms: float | None = None
    killed: int = 0
    ability: str | None = None
    ability_deaths: int = 0


class Spell(Frozen):
    """A spell's tooltip. `deaths` counts the page's own, by class in `classes`. `read` is
    whether the page's own pulls say something of it."""

    tip_id: str
    name: str | None
    read: bool
    icon: str | None
    sentence: str | None
    caster: str | None
    many_casters: bool
    share: int | None
    high_share: int | None
    over_time: bool
    deaths: int
    classes: tuple[ClassCount, ...]


class Mob(Frozen):
    """A monster's tooltip. `read` is whether the page's own pulls say something of it."""

    tip_id: str
    name: str | None
    read: bool
    sentence: str | None
    arrived: int
    pulls: int
    first: str | None
    killed: int
    ability: str | None
    ability_deaths: int


def read_spells(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[SpellFacts, ...]:
    """Every ability that hit a player before a loss of the pulls `scope_sql` keeps, or that the
    log names for a death, by id. A hit counts what its victim's shields took and what it did
    past their death. One that took nothing has no share of a life, though it still says who
    casts and whether over time."""
    rows = records(
        con,
        f"""
WITH pulls AS (
  SELECT f.report_code, f.fight_id, f.start_ms + r.reach_ms AS cut_ms
  FROM (SELECT * FROM fights WHERE {scope_sql}) f
  JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
),
icons AS (
  SELECT b.ability_id, min(b.icon) AS icon
  FROM abilities b
  WHERE b.report_code IN (SELECT report_code FROM pulls)
  GROUP BY b.ability_id
),
hits AS (
  SELECT t.ability_id, coalesce(t.tick, false) AS tick, a.name AS caster,
         CASE WHEN t.resource_actor = 2 AND t.max_hit_points > 0
                   AND t.amount + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0) > 0
              THEN 100.0 * (t.amount + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0))
                   / t.max_hit_points END AS share
  FROM damage_taken t
  JOIN pulls p
    ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND t.ts <= p.cut_ms
  LEFT JOIN actors a
    ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
   AND a.actor_type = 'NPC' AND a.game_id > 0
),
met AS (
  SELECT ability_id FROM hits
  UNION
  SELECT d.killing_ability_id
  FROM death_kinds d
  JOIN pulls p ON p.report_code = d.report_code AND p.fight_id = d.fight_id
  WHERE d.before_loss AND d.killing_ability_id IS NOT NULL
)
SELECT m.ability_id, any_value(i.icon) AS icon,
       coalesce(list(DISTINCT h.caster ORDER BY h.caster)
                FILTER (WHERE h.caster IS NOT NULL), []) AS casters,
       coalesce(bool_or(h.tick), false) AS over_time,
       median(h.share) FILTER (WHERE NOT h.tick) AS share,
       CASE WHEN count(h.share) FILTER (WHERE NOT h.tick) >= {HIGH_SHARE_HITS}
            THEN quantile_cont(h.share, {HIGH_SHARE}) FILTER (WHERE NOT h.tick)
       END AS high_share
FROM met m
LEFT JOIN icons i ON i.ability_id = m.ability_id
LEFT JOIN hits h ON h.ability_id = m.ability_id
GROUP BY m.ability_id
ORDER BY m.ability_id
""",
        scope,
    )
    return tuple(SpellFacts(**row) for row in rows)


def read_mobs(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[MobFacts, ...]:
    """Every type that came as an add before a loss of the pulls `scope_sql` keeps, or that
    killed before one, by game id."""
    seen = records(
        con,
        f"""
WITH arrived AS (
  SELECT report_code, fight_id, game_id, count(*) AS arrived, min(arrival_ms) AS first_ms,
         count(*) FILTER (WHERE state_at_loss = 'killed') AS killed
  FROM boss_adds
  WHERE {scope_sql} AND state_at_loss <> 'after_loss'
  GROUP BY report_code, fight_id, game_id
)
SELECT game_id, sum(arrived)::BIGINT AS arrived, count(*) AS pulls,
       median(first_ms) AS first_ms, sum(killed)::BIGINT AS killed
FROM arrived
GROUP BY game_id
""",
        scope,
    )
    kills = records(
        con,
        f"""
SELECT a.game_id, d.killing_ability_id AS ability_id, min(d.ability_name) AS ability,
       count(*) AS ability_deaths
FROM (SELECT * FROM death_detail WHERE {scope_sql} AND before_loss) d
JOIN deaths k
  ON k.report_code = d.report_code AND k.fight_id = d.fight_id AND k.target_id = d.actor_id
 AND k.ts = d.ts
JOIN actors a
  ON a.report_code = k.report_code AND a.fight_id = k.fight_id AND a.actor_id = k.killer_id
 AND a.actor_type = 'NPC' AND a.game_id > 0
WHERE d.killing_ability_id IS NOT NULL
GROUP BY a.game_id, d.killing_ability_id
ORDER BY ability_deaths, ability_id DESC
""",
        scope,
    )
    # The rows end on each type's deadliest ability, which is therefore the one that stays.
    deadliest = {
        row["game_id"]: {key: row[key] for key in ("ability", "ability_deaths")}
        for row in kills
    }
    lives = {row["game_id"]: row for row in seen}
    return tuple(
        MobFacts(**{"game_id": game_id, **lives.get(game_id, {}), **deadliest.get(game_id, {})})
        for game_id in sorted(lives.keys() | deadliest.keys())
    )


def spell_tips(
    named: Mapping[int, str | None],
    facts: Iterable[SpellFacts],
    deaths: Iterable[tuple[int | None, DeathClass]],
    glossary: Glossary,
) -> dict[int, Spell]:
    """The tooltip of each ability the page names, by id. One that none of the page's own
    pulls met has its sentence alone, and no tooltip where it has none either."""
    read = {each.ability_id: each for each in facts}
    icons = CdnIcons({each.ability_id: each.icon for each in read.values() if each.icon})
    found: dict[int, list[DeathClass]] = {}
    for ability_id, death_class in deaths:
        if ability_id is not None:
            found.setdefault(ability_id, []).append(death_class)
    tips: dict[int, Spell] = {}
    for ability_id, name in named.items():
        known, sentence = read.get(ability_id), glossary.spell(ability_id)
        killed = found.get(ability_id, [])
        if known is None and sentence is None and not killed:
            continue
        casters = () if known is None else known.casters
        tips[ability_id] = Spell(
            tip_id=f"tip-spell-{ability_id}",
            name=name,
            read=known is not None or bool(killed),
            icon=icons.url(ability_id),
            sentence=sentence,
            caster=casters[0] if len(casters) == 1 else None,
            many_casters=len(casters) > 1,
            share=None if known is None else _whole(known.share),
            high_share=None if known is None else _whole(known.high_share),
            over_time=known is not None and known.over_time,
            deaths=len(killed),
            classes=classes_found(killed),
        )
    return tips


def _whole(share: float | None) -> int | None:
    return None if share is None else round(share)


def mob_tips(
    named: Mapping[int, str | None], facts: Iterable[MobFacts], glossary: Glossary
) -> dict[int, Mob]:
    """The tooltip of each monster the page names, by game id, where there is something to say
    of it."""
    read = {each.game_id: each for each in facts}
    tips: dict[int, Mob] = {}
    for game_id, name in named.items():
        sentence = glossary.mob(game_id)
        if game_id not in read and sentence is None:
            continue
        known = read.get(game_id, MobFacts(game_id=game_id))
        tips[game_id] = Mob(
            tip_id=f"tip-mob-{game_id}",
            name=name,
            read=game_id in read,
            sentence=sentence,
            arrived=known.arrived,
            pulls=known.pulls,
            first=None if known.first_ms is None else clock(known.first_ms),
            killed=known.killed,
            ability=known.ability,
            ability_deaths=known.ability_deaths,
        )
    return tips

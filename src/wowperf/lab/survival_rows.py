# ABOUTME: Reads how a raider survives: their deaths, what they had left, and what touches them.
# ABOUTME: And the same of the raid's others and the kills' players of their role, none named.

import re
from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import NamedTuple

from wowperf.lab.base_measures import Killer
from wowperf.lab.contact_rows import killing_over_time, read_ability_contacts
from wowperf.lab.contacts import Contact
from wowperf.lab.death_tools import Tool
from wowperf.lab.falls import LabKind
from wowperf.lab.level import kills_near
from wowperf.lab.measures import MeasuredAbility, PullKey
from wowperf.lab.night_measures import OURS_ON, compared_scope, read_measured_abilities
from wowperf.lab.player_measures import Alive, Seat
from wowperf.lab.player_rows import SEATS, PlayerRows, ability_names, alive_of, seats_of
from wowperf.lab.spell_facts import SpellFacts, read_spells
from wowperf.lab.survival import Fell
from wowperf.storage.database import Connection, records

HIT_KEY = re.compile(r"player\.(?:hits|hurt)\.(.+)")
"""The key of what one ability's hits do to the raider, as `lab/survival_model.py` writes it: in
a phase or none, as its deaths' key is on the night's page."""


class OwnDeath(NamedTuple):
    """One of the raider's deaths of the page's night, before a loss. `attempt` is the pull's
    rank among the raid's, as the night's page numbers it."""

    fight_id: int
    attempt: int
    at_ms: int
    phase_id: int | None
    ability_id: int | None
    kind: LabKind
    took_ms: int | None
    hits: int | None
    defensives: tuple[Tool, ...]
    consumables: tuple[Tool, ...]


class SurvivalRows(NamedTuple):
    """`mates` are the raid's others of the raider's role, in the raider's own pulls of the
    page's night, and `role_peers` the kills' players of that role. `deaths` are theirs and the
    raider's on every night, and `own` the raider's of the page's night. `contacts` are those of
    each of `abilities`, by its phase and id, on every player of those nights and kills."""

    mates: Sequence[Alive]
    role_peers: Sequence[Alive]
    deaths: Sequence[Fell]
    own: Sequence[OwnDeath]
    abilities: Sequence[MeasuredAbility]
    contacts: Mapping[Killer, Sequence[Contact]]
    names: Mapping[int, str]
    spells: Sequence[SpellFacts]


def _seats_of_role(
    con: Connection, role: str | None, pulls: Iterable[PullKey], aside: Collection[Seat] = ()
) -> list[Seat]:
    """The players of `role` in `pulls`, those `aside` left out: nobody where the role is not
    known."""
    rows = con.execute(
        "SELECT p.report_code, p.fight_id, p.actor_id FROM players p "
        "WHERE p.role = ? AND p.report_code || '#' || p.fight_id IN (SELECT unnest(?)) "
        "ORDER BY p.report_code, p.fight_id, p.actor_id",
        [role, sorted(f"{code}#{fight_id}" for code, fight_id in pulls)],
    ).fetchall()
    return [seat for seat in rows if seat not in aside]


def _deaths(con: Connection, players: Sequence[Alive]) -> list[Fell]:
    """Every death of each player before their pull's loss, one after they were brought back
    included."""
    rows = con.execute(
        f"""
WITH {SEATS}
SELECT d.report_code, d.fight_id, d.actor_id, d.ts - f.start_ms, d.killing_ability_id
FROM death_kinds d
JOIN seats s
  ON s.report_code = d.report_code AND s.fight_id = d.fight_id AND s.actor_id = d.actor_id
JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
WHERE d.before_loss
ORDER BY ALL
""",
        seats_of(players),
    ).fetchall()
    return [
        Fell((code, fight, actor), at_ms, ability) for code, fight, actor, at_ms, ability in rows
    ]


def _own_deaths(
    con: Connection, tonight: Sequence[Alive], scope: Sequence[object]
) -> list[OwnDeath]:
    ranks = {
        row["fight_id"]: attempt
        for attempt, row in enumerate(
            records(
                con, f"SELECT fight_id FROM fights WHERE {OURS_ON} ORDER BY start_ms",
                scope,
            ),
            start=1,
        )
    }
    tools: dict[tuple[int, int, str], list[Tool]] = defaultdict(list)
    for fight_id, ts, group, ability_id, name, state in con.execute(
        f"""
WITH {SEATS}
SELECT t.fight_id, t.ts, t.grp, t.ability_id, t.name, t.state
FROM death_defensives t
JOIN seats s
  ON s.report_code = t.report_code AND s.fight_id = t.fight_id AND s.actor_id = t.actor_id
WHERE t.grp IN ('own', 'consumable')
ORDER BY t.fight_id, t.ts, t.grp, t.name, t.ability_id
""",
        seats_of(tonight),
    ).fetchall():
        tools[fight_id, ts, group].append(Tool(ability_id=ability_id, ability=name, state=state))
    rows = con.execute(
        f"""
WITH {SEATS}
SELECT d.fight_id, d.ts, d.at_ms, p.phase_id, d.killing_ability_id, d.kind, d.took_ms, d.hits
FROM death_detail d
JOIN seats s
  ON s.report_code = d.report_code AND s.fight_id = d.fight_id AND s.actor_id = d.actor_id
JOIN phase_deaths p
  ON p.report_code = d.report_code AND p.fight_id = d.fight_id
 AND p.death_order = d.death_order
WHERE d.before_loss
ORDER BY d.fight_id, d.ts
""",
        seats_of(tonight),
    ).fetchall()
    found = [
        OwnDeath(
            fight_id, ranks[fight_id], at_ms, phase_id, ability_id, LabKind(kind), took_ms, hits,
            tuple(tools[fight_id, ts, "own"]), tuple(tools[fight_id, ts, "consumable"]),
        )
        for fight_id, ts, at_ms, phase_id, ability_id, kind, took_ms, hits in rows
    ]
    return sorted(found, key=lambda death: (death.attempt, death.at_ms))


def _deaths_behind(asked: Iterable[str]) -> list[str]:
    """The deaths' measures of the abilities whose hits `asked` names: an ability's hits are
    read only where its deaths are measured."""
    return [f"death.{found[1]}" for key in asked if (found := HIT_KEY.fullmatch(key))]


def read_survival(
    con: Connection, rows: PlayerRows, asked: Collection[str] = ()
) -> SurvivalRows:
    """What the block on `rows`' raider is made of, over the nights and the kills of their page.
    The hits that `asked` names by their measure's key are read too, where they still kill."""
    choice = rows.choice
    at = choice.encounter_id, choice.difficulty
    nights = [night.report_code for night in rows.nights]
    kills = kills_near(con, choice.report_code, *at)
    tonight = [each for each in rows.ours if each.seat[0] == choice.report_code]
    mates = alive_of(
        con,
        _seats_of_role(
            con, rows.role, {(each.seat[0], each.seat[1]) for each in tonight},
            {each.seat for each in tonight},
        ),
    )
    role_peers = alive_of(con, _seats_of_role(con, rows.role, kills))
    deaths = _deaths(con, (*rows.ours, *mates, *role_peers))
    abilities = read_measured_abilities(con, *at, nights, kills, _deaths_behind(asked))
    ids = sorted({each.ability_id for each in abilities})
    scope = compared_scope(*at, nights, kills)
    contacts = (
        read_ability_contacts(con, scope, ids, killing_over_time(con, scope, ids)) if ids else {}
    )
    that_night = [*at, [choice.report_code]]
    own = {death.ability_id for death in deaths if death.ability_id is not None}
    return SurvivalRows(
        mates=mates, role_peers=role_peers, deaths=deaths,
        own=_own_deaths(con, tonight, that_night), abilities=abilities, contacts=contacts,
        names=ability_names(con, own | set(ids)),
        spells=read_spells(con, OURS_ON, that_night),
    )

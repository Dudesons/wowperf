# ABOUTME: Each mechanic's section of a page: which pulls it read, and what its section draws.
# ABOUTME: The base counts the pulls a mechanic did not read, so that unread never reads as none.

from collections.abc import Sequence
from typing import Any

from wowperf.domain.base import Frozen
from wowperf.lab import mechanics
from wowperf.lab.boss_rules import BossRules
from wowperf.lab.database import Connection, records
from wowperf.lab.measures import Measure, Unread
from wowperf.lab.nights import Night


class MechanicFacts(Frozen):
    """What a page reads of one mechanic, over its pulls: how many this version of the
    mechanic read, how many another version did, how many none did; and what it reads of the
    first, None where there is no such pull."""

    mechanic: str
    read: int
    other_version: int
    never: int
    facts: Any


class MechanicSection(Frozen):
    """One mechanic's section, ready to draw. `view` is the mechanic's own page model, None
    where it read no pull of the page."""

    name: str
    title: str
    anchor: str
    other_version: int
    never: int
    view: Any


def read_mechanics(
    con: Connection,
    rules: BossRules,
    encounter_id: int,
    difficulty: int,
    scope_sql: str,
    scope: Sequence[object],
) -> tuple[MechanicFacts, ...]:
    """Each mechanic that reads this boss at this difficulty, over the pulls `scope_sql`
    keeps, under the boss's file as it is now. A mechanic reads its own tables only where
    this version of it read a pull: made by another version, they may lack its columns."""
    found: list[MechanicFacts] = []
    for mechanic, rule in rules.readings_for(encounter_id, difficulty):
        [counted] = records(
            con,
            "SELECT count(*) FILTER (WHERE m.version = ?) AS read, "
            "count(*) FILTER (WHERE m.version <> ?) AS other_version, "
            "count(*) FILTER (WHERE m.version IS NULL) AS never "
            f"FROM (SELECT report_code, fight_id FROM fights WHERE {scope_sql}) f "
            "LEFT JOIN mechanic_pulls m ON m.report_code = f.report_code "
            "AND m.fight_id = f.fight_id AND m.mechanic = ?",
            [mechanic.version, mechanic.version, *scope, mechanic.name],
        )
        read_here = (
            f"{scope_sql} AND (report_code, fight_id) IN (SELECT (report_code, fight_id) "
            "FROM mechanic_pulls WHERE mechanic = ? AND version = ?)"
        )
        facts = (
            mechanic.read(con, rule, read_here, [*scope, mechanic.name, mechanic.version])
            if counted["read"]
            else None
        )
        found.append(MechanicFacts(mechanic=mechanic.name, facts=facts, **counted))
    return tuple(found)


def unread_pulls(
    con: Connection,
    rules: BossRules,
    encounter_id: int,
    difficulty: int,
    scope_sql: str,
    scope: Sequence[object],
    nights: Sequence[Night],
) -> tuple[Unread, ...]:
    """The pulls `scope_sql` keeps that the current version of a mechanic did not read, never
    read or read by another, counted for each mechanic reading this boss at this difficulty on
    each of `nights`. By mechanic, then in the nights' order; a night wholly read has no
    count."""
    found: list[Unread] = []
    for mechanic, _ in rules.readings_for(encounter_id, difficulty):
        counted = {
            row["report_code"]: row["pulls"]
            for row in records(
                con,
                "SELECT f.report_code, count(*) AS pulls "
                f"FROM (SELECT report_code, fight_id FROM fights WHERE {scope_sql}) f "
                "WHERE NOT EXISTS (SELECT 1 FROM mechanic_pulls m "
                "WHERE m.report_code = f.report_code AND m.fight_id = f.fight_id "
                "AND m.mechanic = ? AND m.version = ?) "
                "GROUP BY f.report_code",
                [*scope, mechanic.name, mechanic.version],
            )
        }
        found.extend(
            Unread(title=mechanic.title, night=night, pulls=counted[night.report_code])
            for night in nights
            if night.report_code in counted
        )
    return tuple(found)


def measures_of(facts: Sequence[MechanicFacts]) -> tuple[Measure, ...]:
    """What the mechanics add to the measures every boss has. One that read none of the pulls
    adds nothing: a measure of what was not read would read as none lost."""
    return tuple(
        measure
        for found in facts
        if found.facts is not None
        for measure in mechanics.named(found.mechanic).measures(found.facts)
    )


def section(facts: MechanicFacts, view: Any) -> MechanicSection:
    mechanic = mechanics.named(facts.mechanic)
    return MechanicSection(
        name=mechanic.name, title=mechanic.title, anchor=mechanic.anchor,
        other_version=facts.other_version, never=facts.never, view=view,
    )

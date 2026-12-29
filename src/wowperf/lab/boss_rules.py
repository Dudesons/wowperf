# ABOUTME: What the lab knows of each boss: wipe call, sentences, circles, mechanics.
# ABOUTME: One place claims each table of each file, so a table nothing reads is refused by name.

from pathlib import Path
from typing import Any, NamedTuple

from wowperf.lab import mechanics
from wowperf.lab.boss_data import BossDataError, BossFile, read_boss_files, table_place
from wowperf.lab.gathers import NO_GATHERS, Gathers, gathers
from wowperf.lab.glossary import NO_GLOSSARY, Glossary, glossary
from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.wipe_calls import WipeCallRule, wipe_call_rule

WIPE_CALL = "wipe_call"
GLOSSARY = "glossary"
GATHERS = "gathers"
OWN_TABLES = (WIPE_CALL, GLOSSARY, GATHERS)
"""The tables of a boss file the base reads: the first moves every pull's loss, the second only
words the pages' tooltips, and the third is read by the strategy's page alone. Every other table
is named after the mechanic that reads it."""


class Reading(NamedTuple):
    """A mechanic, and the rule it reads one boss under."""

    mechanic: Mechanic[Any, Any]
    rule: Any


class BossRules(NamedTuple):
    """Every boss file, read, by encounter. A boss without a file has no wipe-call rule, no
    mechanic and no sentence, and every section that knows no boss still draws it."""

    wipe_calls: dict[int, WipeCallRule]
    glossaries: dict[int, Glossary]
    readings: dict[int, tuple[Reading, ...]]
    gathers: dict[int, Gathers] = {}

    def wipe_call_for(self, encounter_id: int) -> WipeCallRule | None:
        return self.wipe_calls.get(encounter_id)

    def glossary_for(self, encounter_id: int) -> Glossary:
        return self.glossaries.get(encounter_id, NO_GLOSSARY)

    def gathers_for(self, encounter_id: int, difficulty: int) -> Gathers:
        """The circles the boss's blows tell of, at a difficulty they were measured on."""
        found = self.gathers.get(encounter_id, NO_GATHERS)
        return found if difficulty in found.difficulties else NO_GATHERS

    def readings_for(self, encounter_id: int, difficulty: int) -> tuple[Reading, ...]:
        """The mechanics that read a pull of this boss at this difficulty, in the order of
        `mechanics.MECHANICS`. A difficulty a rule does not list is one it was never checked
        against, so it is read as on a boss without that table."""
        return tuple(
            reading
            for reading in self.readings.get(encounter_id, ())
            if difficulty in reading.rule.difficulties
        )


NO_BOSS_RULES = BossRules({}, {}, {})
"""No boss's file: what a caller is given that is to read no table of any."""


def load_boss_rules(directory: Path | None = None) -> BossRules:
    """Read every boss file, and each table through the reader that claims it. The first table
    the lab cannot apply refuses them all: a load read under a broken table would store what
    the wrong rule judged."""
    files = read_boss_files(directory)
    return BossRules(
        wipe_calls={
            file.encounter_id: wipe_call_rule(table_place(file, WIPE_CALL), file.tables[WIPE_CALL])
            for file in files
            if WIPE_CALL in file.tables
        },
        glossaries={
            file.encounter_id: glossary(table_place(file, GLOSSARY), file.tables[GLOSSARY])
            for file in files
            if GLOSSARY in file.tables
        },
        readings={file.encounter_id: _readings(file) for file in files},
        gathers={
            file.encounter_id: gathers(table_place(file, GATHERS), file.tables[GATHERS])
            for file in files
            if GATHERS in file.tables
        },
    )


def _readings(file: BossFile) -> tuple[Reading, ...]:
    known = {mechanic.name for mechanic in mechanics.MECHANICS}
    for name in file.tables:
        if name not in OWN_TABLES and name not in known:
            raise BossDataError(
                f"{table_place(file, name)} is read by nothing: a boss file's tables are "
                f"{', '.join(f'[{own}]' for own in OWN_TABLES)} and one per mechanic: "
                f"{', '.join(sorted(known))}"
            )
    return tuple(
        Reading(mechanic, mechanic.rule_of(table_place(file, mechanic.name), table))
        for mechanic in mechanics.MECHANICS
        if (table := file.tables.get(mechanic.name)) is not None
    )

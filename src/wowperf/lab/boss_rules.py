# ABOUTME: What the lab knows of each boss, from data/lab/bosses/: its wipe call and its mechanics.
# ABOUTME: One place claims each table of each file, so a table nothing reads is refused by name.

from pathlib import Path
from typing import Any, NamedTuple

from wowperf.lab import mechanics
from wowperf.lab.boss_data import BossDataError, BossFile, read_boss_files, table_place
from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.mechanics.eggs.mechanic import EGGS
from wowperf.lab.mechanics.eggs.rules import EggRule
from wowperf.lab.wipe_calls import WipeCallRule, wipe_call_rule

WIPE_CALL = "wipe_call"
"""The one table of a boss file the base reads: it moves every pull's loss. Every other table
is named after the mechanic that reads it."""


class Reading(NamedTuple):
    """A mechanic, and the rule it reads one boss under."""

    mechanic: Mechanic[Any]
    rule: Any


class BossRules(NamedTuple):
    """Every boss file, read, by encounter. A boss without a file has no wipe-call rule and
    no mechanic, and every section that knows no boss still draws it."""

    wipe_calls: dict[int, WipeCallRule]
    readings: dict[int, tuple[Reading, ...]]

    def wipe_call_for(self, encounter_id: int) -> WipeCallRule | None:
        return self.wipe_calls.get(encounter_id)

    def readings_for(self, encounter_id: int, difficulty: int) -> tuple[Reading, ...]:
        """The mechanics that read a pull of this boss at this difficulty, in the order of
        `mechanics.MECHANICS`. A difficulty a rule does not list is one it was never checked
        against, so it is read as on a boss without that table."""
        return tuple(
            reading
            for reading in self.readings.get(encounter_id, ())
            if difficulty in reading.rule.difficulties
        )

    def eggs_at(self, encounter_id: int, difficulty: int) -> EggRule | None:
        """The eggs' rule of a pull, for the readers that still know the eggs by name."""
        return next(
            (
                reading.rule
                for reading in self.readings_for(encounter_id, difficulty)
                if reading.mechanic is EGGS
            ),
            None,
        )


NO_BOSS_RULES = BossRules({}, {})
"""No boss's file: what a caller is given that is to read no wipe call and no mechanic."""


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
        readings={file.encounter_id: _readings(file) for file in files},
    )


def _readings(file: BossFile) -> tuple[Reading, ...]:
    known = {mechanic.name for mechanic in mechanics.MECHANICS}
    for name in file.tables:
        if name != WIPE_CALL and name not in known:
            raise BossDataError(
                f"{table_place(file, name)} is read by nothing: a boss file's tables are "
                f"[{WIPE_CALL}] and one per mechanic: {', '.join(sorted(known))}"
            )
    return tuple(
        Reading(mechanic, mechanic.rule_of(table_place(file, mechanic.name), table))
        for mechanic in mechanics.MECHANICS
        if (table := file.tables.get(mechanic.name)) is not None
    )

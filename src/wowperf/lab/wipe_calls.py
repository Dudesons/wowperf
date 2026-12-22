# ABOUTME: The raid lab's boss knowledge of the wipe call: how the raid kills itself, per boss.
# ABOUTME: Read from data/lab/wipe_calls.toml; an entry the lab cannot apply refuses the load.

import math
from enum import StrEnum
from pathlib import Path
from typing import Any

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import boss_entries, entry_place, is_date

WIPE_CALLS_PATH = DATA_DIR / "lab" / "wipe_calls.toml"
FIELDS = ("encounter_id", "suicide", "lead_seconds", "verified")


class Suicide(StrEnum):
    """How the raid kills itself at the call, on a boss where that leaves a signature.

    A value is added when a boss's way is measured, not before
    (`docs/plans/2026-12-20-lab-wipe-call-design.md` section 2.1).
    """

    FALL = "fall"


class WipeCallRule(Frozen):
    """One boss's entry. `lead_ms` is how long before the first fall of a cascade an
    earlier fall still belongs to the call."""

    encounter_id: int
    suicide: Suicide
    lead_ms: int


class WipeCalls(Frozen):
    """Every boss whose suicide the lab reads. A boss without an entry keeps the
    fourth-death rule alone."""

    rules: tuple[WipeCallRule, ...] = ()

    def rule_for(self, encounter_id: int) -> WipeCallRule | None:
        return next((rule for rule in self.rules if rule.encounter_id == encounter_id), None)


class WipeCallsError(ValueError):
    """The data file holds what the lab cannot apply. The message names the file and the entry."""


def load_wipe_calls(path: Path = WIPE_CALLS_PATH) -> WipeCalls:
    """Read every boss's entry. The first entry the lab cannot apply refuses the whole file:
    a load read under a broken entry would store deaths cut by the wrong rule."""
    entries = boss_entries(path, WipeCallsError)
    rules: list[WipeCallRule] = []
    for number, entry in enumerate(entries, start=1):
        rule = _rule(path, number, entry)
        if any(known.encounter_id == rule.encounter_id for known in rules):
            raise WipeCallsError(
                f"{entry_place(path, number, entry)} repeats encounter {rule.encounter_id}: "
                "one entry per boss"
            )
        rules.append(rule)
    return WipeCalls(rules=tuple(rules))


def _rule(path: Path, number: int, entry: dict[str, Any]) -> WipeCallRule:
    where = entry_place(path, number, entry)
    missing = [field for field in FIELDS if field not in entry]
    if missing:
        raise WipeCallsError(f"{where} has no {', '.join(missing)}")
    encounter = entry["encounter_id"]
    if not isinstance(encounter, int) or isinstance(encounter, bool):
        raise WipeCallsError(f"{where}: encounter_id must be a whole number, not {encounter!r}")
    suicide = entry["suicide"]
    known = [value.value for value in Suicide]
    if not isinstance(suicide, str) or suicide not in known:
        raise WipeCallsError(f"{where}: suicide {suicide!r} is not one of: {', '.join(known)}")
    lead = entry["lead_seconds"]
    if (
        not isinstance(lead, int | float)
        or isinstance(lead, bool)
        or not math.isfinite(lead)
        or round(lead * 1000) <= 0
    ):
        raise WipeCallsError(
            f"{where}: lead_seconds must be a positive number of seconds, not {lead!r}"
        )
    verified = entry["verified"]
    if not isinstance(verified, str) or not is_date(verified):
        raise WipeCallsError(
            f'{where}: verified must be a date written "YYYY-MM-DD", not {verified!r}'
        )
    return WipeCallRule(
        encounter_id=encounter, suicide=Suicide(suicide), lead_ms=round(lead * 1000)
    )

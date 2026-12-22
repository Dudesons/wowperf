# ABOUTME: The raid lab's boss knowledge of the wipe call: how the raid kills itself, per boss.
# ABOUTME: Read from data/lab/wipe_calls.toml; an entry the lab cannot apply refuses the load.

from enum import StrEnum
from pathlib import Path
from typing import Any

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import (
    check_verified,
    encounter_of,
    milliseconds,
    one_per_boss,
    require,
)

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
    return WipeCalls(rules=one_per_boss(path, WipeCallsError, _rule))


def _rule(where: str, entry: dict[str, Any]) -> WipeCallRule:
    require(where, entry, FIELDS, WipeCallsError)
    encounter = encounter_of(where, entry, WipeCallsError)
    suicide = entry["suicide"]
    known = [value.value for value in Suicide]
    if not isinstance(suicide, str) or suicide not in known:
        raise WipeCallsError(f"{where}: suicide {suicide!r} is not one of: {', '.join(known)}")
    lead_ms = milliseconds(where, entry, "lead_seconds", WipeCallsError)
    check_verified(where, entry, WipeCallsError)
    return WipeCallRule(encounter_id=encounter, suicide=Suicide(suicide), lead_ms=lead_ms)

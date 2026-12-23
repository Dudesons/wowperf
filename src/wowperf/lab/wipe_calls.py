# ABOUTME: The raid lab's boss knowledge of the wipe call: how the raid kills itself, per boss.
# ABOUTME: Read from a boss file's [wipe_call]; a table the lab cannot apply refuses the load.

from enum import StrEnum
from typing import Any

from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import BossDataError, check_verified, milliseconds, require

FIELDS = ("suicide", "lead_seconds", "verified")


class Suicide(StrEnum):
    """How the raid kills itself at the call, on a boss where that leaves a signature.

    A value is added when a boss's way is measured, not before
    (`docs/plans/2026-12-20-lab-wipe-call-design.md` section 2.1).
    """

    FALL = "fall"


class WipeCallRule(Frozen):
    """One boss's table. `lead_ms` is how long before the first fall of a cascade an
    earlier fall still belongs to the call."""

    suicide: Suicide
    lead_ms: int


def wipe_call_rule(where: str, table: dict[str, Any]) -> WipeCallRule:
    """The rule a boss file's [wipe_call] holds, `where` naming it in a refusal. A load read
    under a broken one would store deaths cut by the wrong rule."""
    require(where, table, FIELDS)
    suicide = table["suicide"]
    known = [value.value for value in Suicide]
    if not isinstance(suicide, str) or suicide not in known:
        raise BossDataError(f"{where}: suicide {suicide!r} is not one of: {', '.join(known)}")
    lead_ms = milliseconds(where, table, "lead_seconds")
    check_verified(where, table)
    return WipeCallRule(suicide=Suicide(suicide), lead_ms=lead_ms)

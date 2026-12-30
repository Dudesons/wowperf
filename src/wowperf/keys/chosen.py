# ABOUTME: Which of a character's ranked keys are kept: the top level of each dungeon and the next.
# ABOUTME: Whatever the specialisation: the page and the questions sort them by it afterwards.

from collections.abc import Collection, Sequence
from typing import NamedTuple

from wowperf.domain.character.model import RankedRun
from wowperf.domain.character.selection import LEVELS_BELOW_TOP
from wowperf.keys.people import KeyId


class ChosenKey(NamedTuple):
    key: KeyId
    encounter_id: int
    keystone_level: int
    start_time_ms: int


class Chosen(NamedTuple):
    """The keys to keep, newest first, and how many more the rule names that have no public log."""

    keys: tuple[ChosenKey, ...]
    without_log: int


def choose_keys(runs: Sequence[RankedRun], levels: Collection[int] = ()) -> Chosen:
    """The ranked keys at these levels or, when none is named, at the highest level of each
    dungeon and down to `LEVELS_BELOW_TOP` below it."""
    top: dict[int, int] = {}
    for run in runs:
        top[run.encounter_id] = max(run.keystone_level, top.get(run.encounter_id, 0))
    wanted = [
        run for run in runs
        if (
            run.keystone_level in levels if levels
            else run.keystone_level >= top[run.encounter_id] - LEVELS_BELOW_TOP
        )
    ]
    found = {
        KeyId(run.report_code, run.fight_id): run
        for run in wanted
        if run.report_code is not None and run.fight_id is not None
    }
    keys = [
        ChosenKey(key, run.encounter_id, run.keystone_level, run.start_time_ms)
        for key, run in found.items()
    ]
    without_log = {
        (run.encounter_id, run.keystone_level, run.start_time_ms)
        for run in wanted
        if run.report_code is None or run.fight_id is None
    }
    return Chosen(
        tuple(sorted(keys, key=lambda one: one.start_time_ms, reverse=True)),
        len(without_log),
    )

# ABOUTME: Follows one of our reports while it is being logged, reading each pull once it is over.
# ABOUTME: Which pulls to read is a pure rule over the fight list and what the database holds.

from collections.abc import Iterable, Mapping, Sequence
from typing import Any, NamedTuple

from wowperf.adapters.wcl.ingest import boss_fights

Window = tuple[int, int]
"""A pull's start and end, in milliseconds from the start of its report."""


class LivePull(NamedTuple):
    """One boss pull as the live fight list gives it. `in_progress` is the log's own word: the
    pull is still being uploaded, so its end will move."""

    fight_id: int
    encounter_id: int
    window: Window
    in_progress: bool


def boss_pulls(fights: Iterable[dict[str, Any]], boss: int | None) -> tuple[LivePull, ...]:
    """The boss pulls of a live fight list, oldest first; those of `boss` alone when named.

    A list that does not say whether a pull is in progress is read as saying it is over: were
    it not, its end would move, and `pulls_to_read` has it read again.
    """
    pulls = [
        LivePull(
            fight_id=int(fight["id"]),
            encounter_id=int(fight["encounterID"]),
            window=(int(fight["startTime"]), int(fight["endTime"])),
            in_progress=bool(fight.get("inProgress")),
        )
        for fight in boss_fights(list(fights))
        if boss is None or fight["encounterID"] == boss
    ]
    return tuple(sorted(pulls, key=lambda pull: pull.window))


def pulls_to_read(
    pulls: Sequence[LivePull], before: Mapping[int, Window], held: Mapping[int, Window]
) -> tuple[LivePull, ...]:
    """The pulls that are over and that the database does not hold as they are.

    `before` is each pull's window at the look before, and `held` the one it was read over. A
    pull read over another window than the list now gives had not ended when it was read: it
    is read again once two looks in a row give it the same window.
    """
    return tuple(
        pull
        for pull in pulls
        if not pull.in_progress
        and held.get(pull.fight_id) != pull.window
        and (pull.fight_id not in held or before.get(pull.fight_id) == pull.window)
    )

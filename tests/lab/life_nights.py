# ABOUTME: Pulls that hurt a boss of a known life, written into a lab database for the tests.
# ABOUTME: The boss has a million of life, so that a hit of 10,000 takes one percent of it.

from collections.abc import Sequence
from typing import Any

from tests.lab.rows import CODE, actor, dealt, fight, put, reach, window
from wowperf.storage.database import Connection

PERCENT = 10_000
"""What takes one percent of the boss's life."""

BOSS, HEART, GUARD, RAIDER = 702, 703, 704, 11
"""Two units the log marks as bosses, an add that it does not, and who hits them."""

Hit = tuple[int, int]
"""When a hit lands, in seconds into the pull, and what it takes, in percent of the life."""


def hurt(con: Connection, fight_id: int, hits: Sequence[Hit], code: str = CODE) -> None:
    """Land `hits` on the boss of a pull already written."""
    put(con, "actors", actor(fight_id, BOSS, "Ula'tek", sub_type="Boss", report_code=code))
    put(
        con, "damage_done",
        *(
            dealt(fight_id, seq, 1_000 * at_s, RAIDER, BOSS, percent * PERCENT, report_code=code)
            for seq, (at_s, percent) in enumerate(hits)
        ),
    )


def boss_pull(
    con: Connection,
    fight_id: int,
    hits: Sequence[Hit],
    *,
    lost_s: int = 200,
    phases_s: Sequence[int] = (0, 100),
    code: str = CODE,
    kill: bool = False,
    stated: float | None = None,
    **changes: Any,
) -> None:
    """A pull that lands `hits` on the boss, over at `lost_s`, each phase opening at one of
    `phases_s`. The health the log states is what the hits leave, unless `stated` says."""
    left = 100 - sum(percent for _, percent in hits) if stated is None else stated
    put(
        con, "fights",
        fight(fight_id, report_code=code, kill=kill, boss_percentage=float(left), **changes),
    )
    hurt(con, fight_id, hits, code)
    put(
        con, "pull_reach",
        reach(fight_id, "kill" if kill else "lost", 1_000 * lost_s, report_code=code),
    )
    ends = [*phases_s[1:], 1_000]
    put(
        con, "phase_windows",
        *(
            window(fight_id, n, n, 1_000 * start, 1_000 * end, report_code=code)
            for n, (start, end) in enumerate(zip(phases_s, ends, strict=True), start=1)
        ),
    )


def steady(percent: int, by_s: int = 95) -> list[Hit]:
    """`percent` of the life taken in one hit at `by_s`."""
    return [(by_s, percent)]


def steady_night(con: Connection, code: str, *percents: int, **changes: Any) -> None:
    """A night of ours with one pull for each of `percents`, taken in Stage One."""
    for n, percent in enumerate(percents, start=1):
        boss_pull(con, n, steady(percent), code=code, **changes)

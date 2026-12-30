# ABOUTME: The eggs' tables and views in the lab database, and the rows one pull fills them with.
# ABOUTME: Shapes only: judge.py decides what an egg is, and the views count and join its rows.

from collections.abc import Iterable

from wowperf.lab.mechanics.eggs.judge import Egg
from wowperf.lab.pull import Event
from wowperf.storage.database import EVENT_KEY, FIGHT_KEY, Column, Row

TABLES: dict[str, tuple[Column, ...]] = {
    # The debuffs our players took of the abilities the boss's `[eggs]` names: an egg's
    # shell, its hatching, and what breaks one. Empty on a boss whose file holds no `[eggs]`,
    # at a difficulty it does not list, on a pull the eggs did not read, and on another
    # guild's kill, which asks for none.
    "debuffs": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("ability_id", "BIGINT"),
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("stack", "INTEGER"),
    ),
    # Each egg of the pull's first Stage One (`judge.py`), in ms from the pull's start as
    # `reach_ms` is: a carried egg from its shell's application, an egg on the ground from
    # its hatching alone, with no carrier, pickup or cause. The pickup is in yards.
    # `also_quarters` lists the quarters a pickup on the line also borders, empty when
    # none does. `cause` and `cause_read` are NULL on an egg delivered, on the ground or
    # carried past the loss.
    "eggs": (
        *FIGHT_KEY,
        ("series", "INTEGER"),
        ("carrier_id", "INTEGER"),
        ("applied_ms", "BIGINT"),
        ("pickup_ms", "BIGINT"),
        ("pickup_x", "DOUBLE"),
        ("pickup_y", "DOUBLE"),
        ("quarter", "VARCHAR"),
        ("also_quarters", "VARCHAR[]"),
        ("end_ms", "BIGINT"),
        ("outcome", "VARCHAR"),
        ("cause", "VARCHAR"),
        ("cause_read", "VARCHAR"),
    ),
    # The carried eggs of `eggs` whose hatch was read past Stage One's end, by carrier and
    # application: the vipers are counted in Stage One, so the cross-check leaves these out.
    "eggs_hatched_after_stage_one": (
        *FIGHT_KEY,
        ("carrier_id", "INTEGER"),
        ("applied_ms", "BIGINT"),
    ),
}

VIEWS: dict[str, str] = {
    "egg_detail": """
SELECT e.report_code, e.fight_id, f.side, f.encounter_id, f.difficulty, e.series,
       p.name AS carrier, e.applied_ms, e.pickup_ms, e.pickup_x, e.pickup_y, e.quarter,
       e.also_quarters, e.end_ms, e.outcome, e.cause,
       h.applied_ms IS NOT NULL AS hatched_after_stage_one
FROM eggs e
JOIN fights f ON f.report_code = e.report_code AND f.fight_id = e.fight_id
LEFT JOIN players p
  ON p.report_code = e.report_code AND p.fight_id = e.fight_id AND p.actor_id = e.carrier_id
LEFT JOIN eggs_hatched_after_stage_one h
  ON h.report_code = e.report_code AND h.fight_id = e.fight_id
 AND h.carrier_id = e.carrier_id AND h.applied_ms = e.applied_ms
""",
    "stage_one_arrivals": """
WITH first_stage AS (
  SELECT report_code, fight_id, arg_min(start_ms, seq) AS start_ms,
         arg_min(end_ms, seq) AS end_ms
  FROM phase_windows
  WHERE phase_id = 1 AND NOT is_intermission
  GROUP BY report_code, fight_id
)
SELECT l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.game_id,
       count(*) AS arrived
FROM add_lives l
JOIN fights f ON f.report_code = l.report_code AND f.fight_id = l.fight_id
JOIN first_stage s ON s.report_code = l.report_code AND s.fight_id = l.fight_id
JOIN pull_reach r ON r.report_code = l.report_code AND r.fight_id = l.fight_id
WHERE f.start_ms + l.arrival_ms >= s.start_ms AND f.start_ms + l.arrival_ms < s.end_ms
  AND l.arrival_ms <= r.reach_ms
GROUP BY l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.game_id
""",
}

VIEW_NOTES: dict[str, str] = {
    "egg_detail": (
        "Each stored egg with its pull's side, boss and difficulty, its carrier's name, NULL "
        "for an egg on the ground, and whether its hatch was read past Stage One's end."
    ),
    "stage_one_arrivals": (
        "The adds of each type that arrived in each pull's first Stage One, the window the eggs "
        "are read in, by its loss: phase 1 opens it, an intermission never does, and the first "
        "such window of the pull is the one read (`judge.py`, `stage_one`)."
    ),
}
"""What each view holds, for whoever reads this file and for `lab query --schema`."""


def debuff_rows(events: Iterable[Event], key: Row) -> list[Row]:
    return [
        {**key, "seq": seq, "ts": event.get("timestamp"), **_debuff_row(event)}
        for seq, event in enumerate(events)
    ]


def _debuff_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "ability_id": event.get("abilityGameID"),
        "source_id": event.get("sourceID"),
        "source_instance": event.get("sourceInstance") or 0,
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance") or 0,
        "stack": event.get("stack"),
    }


def egg_rows(eggs: Iterable[Egg], start_ms: int, key: Row) -> list[Row]:
    """One row per egg, its times in ms from `start_ms`, the pull's start."""
    return [
        {
            **key,
            "series": egg.series,
            "carrier_id": egg.carrier_id,
            "applied_ms": None if egg.applied_ms is None else egg.applied_ms - start_ms,
            "pickup_ms": None if egg.pickup is None else egg.pickup.ms - start_ms,
            "pickup_x": None if egg.pickup is None else egg.pickup.x,
            "pickup_y": None if egg.pickup is None else egg.pickup.y,
            "quarter": None if egg.pickup is None else egg.pickup.quarter,
            "also_quarters": [] if egg.pickup is None else list(egg.pickup.also),
            "end_ms": egg.end_ms - start_ms,
            "outcome": egg.outcome.value,
            "cause": None if egg.cause is None else egg.cause.value,
            "cause_read": None if egg.cause_read is None else egg.cause_read.value,
        }
        for egg in eggs
    ]


def late_hatch_rows(eggs: Iterable[Egg], start_ms: int, key: Row) -> list[Row]:
    """The carried eggs whose hatch was read past Stage One's end."""
    return [
        {
            **key,
            "carrier_id": egg.carrier_id,
            "applied_ms": None if egg.applied_ms is None else egg.applied_ms - start_ms,
        }
        for egg in eggs
        if egg.hatched_after_stage_one
    ]

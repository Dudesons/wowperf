# ABOUTME: Each add's life in one pull: when the log first shows it, when it died, and its wave.
# ABOUTME: Pure judgements read at load from the pull's streams; the lab's SQL only counts them.

from collections.abc import Iterable, Iterator, Mapping, Sequence
from enum import StrEnum
from typing import Any

from wowperf.domain.base import Frozen

Event = Mapping[str, Any]

WAVE_GAP_MS = 14_000
"""W of design `2026-12-20-lab-across-nights-design.md` section 5.3: within one pull, an
arrival more than this after the previous arrival of its type opens the next wave, and one
exactly this after stays in the same wave. Measured 2026-12-20 on 17 December
(`jMB8vZQWh7N6PyD1`), over the arrivals of the Blightscale Rawlings (26 pulls) and Wretches
(27 pulls) read from their casts and their hits on us: within a wave no gap exceeds 9.35 s
(fight 9), between waves none is under 18.62 s (fight 18), and no gap falls between 10 and
15 s (design section 13, item 5)."""


class AddState(StrEnum):
    """Where an add stood at its pull's loss, or at the pull's end on a kill or a reset."""

    KILLED = "killed"
    ALIVE = "alive"
    AFTER_LOSS = "after_loss"


class AddLife(Frozen):
    """One NPC actor and one of its copies, in milliseconds from the pull's start.

    `death_ms` is None for an add that did not die. `wave` counts from 1 within the add's type,
    its `game_id`, in its pull.
    """

    actor_id: int
    game_id: int
    instance: int
    arrival_ms: int
    death_ms: int | None
    wave: int
    state: AddState


def add_types(actors: Iterable[Event]) -> dict[int, int]:
    """Each actor that can be an add, with its game id: an NPC Warcraft Logs does not type
    `Boss`, and whose name is not the whole name, as written, of an actor it types `Boss`.

    An NPC bearing a boss's name is left out as the boss is (design section 13, decided with
    the owner on 2026-12-20): on 17 December four such actors act in every pull and never
    die. The actors are the report's, so the names are those of every boss of the report.
    The log's Environment is typed NPC too, as actor -1 with game id 0 (17 December's
    actors, measured 2026-12-20): it is no creature, so an actor needs a positive id and a
    positive game id."""
    listed = list(actors)
    bosses = {actor.get("name") for actor in listed if actor.get("subType") == "Boss"} - {None}
    return {
        int(actor["id"]): int(actor["gameID"])
        for actor in listed
        if actor.get("type") == "NPC"
        and actor.get("subType") != "Boss"
        and actor.get("name") not in bosses
        and int(actor.get("id") or 0) > 0
        and int(actor.get("gameID") or 0) > 0
    }


def waves(arrivals: Sequence[int], gap_ms: int = WAVE_GAP_MS) -> list[int]:
    """The wave of each arrival of one type in one pull, `arrivals` in ascending order: a gap
    longer than `gap_ms` after the previous arrival opens the next wave."""
    found: list[int] = []
    for index, at in enumerate(arrivals):
        if index == 0:
            found.append(1)
        elif at - arrivals[index - 1] > gap_ms:
            found.append(found[-1] + 1)
        else:
            found.append(found[-1])
    return found


def _sightings(
    events: Iterable[Event], actor_key: str, instance_key: str
) -> Iterator[tuple[int, int, int]]:
    """Each event as (actor, instance, moment); a missing instance is the first copy, 0."""
    for event in events:
        actor, at = event.get(actor_key), event.get("timestamp")
        if actor is not None and at is not None:
            yield int(actor), int(event.get(instance_key) or 0), int(at)


def _state(arrival: int, death: int | None, cut_ms: int) -> AddState:
    if death is not None and death <= cut_ms:
        return AddState.KILLED
    if arrival <= cut_ms:
        return AddState.ALIVE
    return AddState.AFTER_LOSS


def add_lives(
    actors: Sequence[Event],
    damage_done: Sequence[Event],
    enemy_casts: Sequence[Event],
    damage_taken: Sequence[Event],
    enemy_deaths: Sequence[Event],
    start_ms: int,
    end_ms: int,
    cut_ms: int,
) -> tuple[AddLife, ...]:
    """Every add the log shows in the pull: its arrival, its death, its wave and its state.

    The arrival is the first moment the log shows the copy: a hit we deal it, a cast it makes
    or a hit it deals us. A copy the log shows in none of the three is not an add of the pull,
    even with a death row. Every stream is asked for over the pull's window, so a row outside
    it belongs to no pull, and one there is left out. The death is the copy's first death row.
    `start_ms`, `end_ms` and `cut_ms` are report-relative; `cut_ms` is the loss on a lost pull
    and the pull's end on a kill or a reset. A death at the cut is a kill before it, and an
    arrival at the cut is there for it.
    """
    adds = add_types(actors)
    arrivals: dict[tuple[int, int], int] = {}
    deaths: dict[tuple[int, int], int] = {}
    seen = (
        *_sightings(damage_done, "targetID", "targetInstance"),
        *_sightings(enemy_casts, "sourceID", "sourceInstance"),
        *_sightings(damage_taken, "sourceID", "sourceInstance"),
    )
    died = _sightings(
        (event for event in enemy_deaths if event.get("type") == "death"),
        "targetID", "targetInstance",
    )
    for actor, instance, at in seen:
        if actor in adds and start_ms <= at <= end_ms:
            arrivals[(actor, instance)] = min(at, arrivals.get((actor, instance), at))
    for actor, instance, at in died:
        if (actor, instance) in arrivals and start_ms <= at <= end_ms:
            deaths[(actor, instance)] = min(at, deaths.get((actor, instance), at))

    by_type: dict[int, list[tuple[int, int]]] = {}
    for copy in arrivals:
        by_type.setdefault(adds[copy[0]], []).append(copy)
    lives: list[AddLife] = []
    for game_id in sorted(by_type):
        copies = sorted(by_type[game_id], key=lambda copy: (arrivals[copy], copy))
        for copy, wave in zip(copies, waves([arrivals[c] for c in copies]), strict=True):
            arrival, death = arrivals[copy], deaths.get(copy)
            lives.append(
                AddLife(
                    actor_id=copy[0],
                    game_id=game_id,
                    instance=copy[1],
                    arrival_ms=arrival - start_ms,
                    death_ms=None if death is None else death - start_ms,
                    wave=wave,
                    state=_state(arrival, death, cut_ms),
                )
            )
    return tuple(lives)

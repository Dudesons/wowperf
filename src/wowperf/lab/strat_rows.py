# ABOUTME: Reads one of our nights against a strategy: casts, places, blows, deaths and presses.
# ABOUTME: Our pulls alone, up to each one's loss; a zero is also read on the kills beside them.

from collections import Counter, defaultdict
from collections.abc import Collection, Mapping, Sequence
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.cooldown_moments import Pull
from wowperf.lab.cooldown_rows import read_pulls
from wowperf.lab.gathers import Gathers, Shelter, Soak
from wowperf.lab.measures import NightMeasures, PullKey
from wowperf.lab.plan_lines import Answer, Roster
from wowperf.lab.plan_rows import read_rosters
from wowperf.lab.questions import BETWEEN_READINGS, LONGEST_GAP_MS
from wowperf.lab.strat import Meeting, Strategy
from wowperf.lab.strat_moments import (
    NEAR_CAST_MS,
    Cast,
    Landing,
    Place,
    Scene,
    Shared,
    casts_for,
    hour_of,
    landing_of,
)
from wowperf.lab.strat_reminders import (
    Buttons,
    Reminders,
    answers_on,
    sorted_out,
    under_own_ids,
    zeros_of,
)
from wowperf.storage.database import Connection

BLOW_BEFORE_MS, BLOW_AFTER_MS = 100, 1_000
"""Around a cast, the hits that are its blow: on Ula'tek they land within 600 ms of it, and no two
casts of one spell are nearer than 3 s (measured 2026-12-29)."""

At = tuple[str, int, int]
"""A moment of a pull: its report, its fight, and when, from the pull's start."""

Strike = tuple[str, int, int, int]
"""An ability that strikes as a cast lands: the moment, and the ability."""


class PullReading(Frozen):
    """One of our pulls against a strategy, `attempt` counting the night's. `landings` are the
    circles that landed before the loss, by rank, and `uncast` those whose hour the pull outlived
    with no cast near it. `answers` is what became of each reminder that can be judged, by rank,
    where the pull had the time."""

    key: PullKey
    attempt: int
    kill: bool
    reach_ms: int
    landings: Mapping[int, Landing]
    uncast: frozenset[int]
    answers: Mapping[int, Answer]


class StrategyReading(Frozen):
    """A night against a strategy, pull by pull in order. `readable` are the ranks of the circles
    that can be read at all."""

    strategy: Strategy
    readable: frozenset[int]
    reminders: Reminders
    pulls: tuple[PullReading, ...]
    rosters: Mapping[PullKey, Roster]


class _Blow(NamedTuple):
    """Whom a blow hit, and what it dealt most of them before any reduction."""

    struck: frozenset[int]
    amount: int | None


def read_zeros(
    con: Connection, pulls: Collection[PullKey], spells: Collection[int]
) -> dict[PullKey, dict[int, int]]:
    """When each spell of the enemies is first cast on each pull, as the cast ends, from its
    start."""
    found: dict[PullKey, dict[int, int]] = defaultdict(dict)
    for code, fight_id, spell, at_ms in con.execute(
        "SELECT c.report_code, c.fight_id, c.ability_id, min(c.ts) - f.start_ms "
        "FROM enemy_casts c JOIN fights f USING (report_code, fight_id) "
        "WHERE c.event_type = 'cast' AND c.ability_id IN (SELECT unnest(?)) "
        "AND c.report_code || '#' || c.fight_id IN (SELECT unnest(?)) "
        "GROUP BY c.report_code, c.fight_id, c.ability_id, f.start_ms",
        [sorted(spells), sorted(f"{code}#{fight_id}" for code, fight_id in pulls)],
    ).fetchall():
        found[code, fight_id][spell] = at_ms
    return found


def _read_casts(
    con: Connection, pulls: Collection[PullKey], spells: Collection[int]
) -> dict[PullKey, dict[int, list[Cast]]]:
    """Each cast of the spells, as it ends, with the caster's place where the log gives one."""
    found: dict[PullKey, dict[int, list[Cast]]] = defaultdict(lambda: defaultdict(list))
    for code, fight_id, spell, at_ms, x, y in con.execute(
        "SELECT c.report_code, c.fight_id, c.ability_id, c.ts - f.start_ms, "
        "any_value(p.x) / 100, any_value(p.y) / 100 "
        "FROM enemy_casts c JOIN fights f USING (report_code, fight_id) "
        "LEFT JOIN caster_places p ON p.report_code = c.report_code AND p.fight_id = c.fight_id "
        "AND p.ts = c.ts AND p.ability_id = c.ability_id AND p.event_type = 'cast' "
        "AND p.source_id = c.source_id AND p.source_instance = c.source_instance "
        "AND NOT (p.x = 0 AND p.y = 0) "
        "WHERE c.event_type = 'cast' AND c.ability_id IN (SELECT unnest(?)) "
        "AND c.report_code || '#' || c.fight_id IN (SELECT unnest(?)) "
        "GROUP BY c.report_code, c.fight_id, c.ability_id, c.ts, c.source_id, "
        "c.source_instance, f.start_ms ORDER BY ALL",
        [sorted(spells), sorted(f"{code}#{fight_id}" for code, fight_id in pulls)],
    ).fetchall():
        found[code, fight_id][spell].append(Cast(at_ms, None if x is None else (x, y)))
    return found


ASKED = "(SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS at_ms)"
"""The moments a query is asked about; `_columns` fills it."""


def _columns(asked: Sequence[At] | Sequence[Strike]) -> list[object]:
    return [list(each) for each in zip(*asked, strict=True)]


def _read_places(con: Connection, asked: Sequence[At]) -> dict[At, dict[int, Place]]:
    """Where each player stood at each moment, by the rule of the function `player_places_at`:
    between the two readings around it, where they are near enough."""
    found: dict[At, dict[int, Place]] = defaultdict(dict)
    if not asked:
        return found
    for code, fight_id, at_ms, actor, x, y in con.execute(
        "WITH asked AS (SELECT a.*, l.actor_id, f.start_ms + a.at_ms AS at_ts, "
        f"{LONGEST_GAP_MS} AS allowed_ms FROM {ASKED} a "
        "JOIN fights f USING (report_code, fight_id) "
        "JOIN players l USING (report_code, fight_id)), "
        "around AS (SELECT a.*, p.ts AS from_ts, p.x AS from_x, p.y AS from_y, "
        "n.ts AS to_ts, n.x AS to_x, n.y AS to_y, n.ts - p.ts AS gap_ms FROM asked a "
        "ASOF JOIN positions p ON p.report_code = a.report_code AND p.fight_id = a.fight_id "
        "AND p.actor_id = a.actor_id AND a.at_ts >= p.ts "
        "ASOF JOIN positions n ON n.report_code = a.report_code AND n.fight_id = a.fight_id "
        "AND n.actor_id = a.actor_id AND a.at_ts <= n.ts) "
        f"SELECT report_code, fight_id, at_ms, actor_id, {BETWEEN_READINGS} "
        "FROM around WHERE gap_ms <= allowed_ms",
        _columns(asked),
    ).fetchall():
        found[code, fight_id, at_ms][actor] = (x, y)
    return found


def _read_blows(con: Connection, asked: Collection[Strike]) -> dict[Strike, _Blow]:
    """What each ability deals around the cast it follows. A tick is no blow."""
    if not asked:
        return {}
    struck: dict[Strike, set[int]] = defaultdict(set)
    amounts: dict[Strike, Counter[int]] = defaultdict(Counter)
    for code, fight_id, at_ms, hit, target, amount in con.execute(
        "SELECT a.report_code, a.fight_id, a.at_ms, a.hit, t.target_id, t.unmitigated_amount "
        "FROM (SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS at_ms, "
        "unnest(?) AS hit) a JOIN fights f USING (report_code, fight_id) "
        "JOIN damage_taken t ON t.report_code = a.report_code AND t.fight_id = a.fight_id "
        "AND t.ability_id = a.hit AND t.ts BETWEEN f.start_ms + a.at_ms - ? "
        "AND f.start_ms + a.at_ms + ? WHERE NOT coalesce(t.tick, FALSE)",
        [*_columns(sorted(asked)), BLOW_BEFORE_MS, BLOW_AFTER_MS],
    ).fetchall():
        struck[code, fight_id, at_ms, hit].add(target)
        if amount:
            amounts[code, fight_id, at_ms, hit][amount] += 1
    return {
        strike: _Blow(
            frozenset(struck[strike]),
            amounts[strike].most_common(1)[0][0] if amounts[strike] else None,
        )
        for strike in asked
    }


def _dead_at(pull: Pull, at_ms: int) -> frozenset[int]:
    return frozenset(
        player for player, absences in pull.absences.items()
        if any(
            each.from_ms <= at_ms and (each.until_ms is None or each.until_ms > at_ms)
            for each in absences
        )
    )


def _told[Circle: (Soak, Shelter)](
    meeting: Meeting, circles: Mapping[int, Circle]
) -> Circle | None:
    return None if meeting.spell is None else circles.get(meeting.spell)


def _scene(
    cast: Cast, meeting: Meeting, gathers: Gathers, places: Mapping[int, Place],
    blow: _Blow | None, dead: frozenset[int],
) -> Scene:
    shared, soak = None, _told(meeting, gathers.soaks)
    if soak is not None and blow is not None and blow.amount is not None:
        players = soak.shared_by(blow.amount)
        shared = None if players is None else Shared(players, soak.most)
    return Scene(
        cast=cast, places=places, dead=dead, shared=shared,
        struck=(
            None if blow is None or _told(meeting, gathers.shelters) is None else blow.struck
        ),
    )


def _hit_of(meeting: Meeting, gathers: Gathers) -> int | None:
    """The ability that strikes as a circle lands, where the boss's file says what it tells."""
    told = _told(meeting, gathers.soaks) or _told(meeting, gathers.shelters)
    return None if told is None else told.hit


def can_be_read(meeting: Meeting, gathers: Gathers) -> bool:
    """Whether a circle can be read on a pull: its cast is known, and so is where it is, unless
    its blow says who was in it and the side drawn is no question."""
    is_told = meeting.spell in gathers.shelters and (
        len(meeting.sides) == 1 or all(side.centre is not None for side in meeting.sides)
    )
    return meeting.spell is not None and (meeting.is_placed or is_told)


def read_strategy_on(
    con: Connection, strategy: Strategy, measures: NightMeasures, buttons: Buttons,
    gathers: Gathers, attempts: Mapping[PullKey, tuple[int, bool]],
) -> StrategyReading:
    """The night of `measures`, one of ours alone, against a strategy. `attempts` gives each
    pull's rank in the night and whether it killed the boss."""
    reminders = sorted_out(strategy.reminders, buttons)
    ours, _ = read_pulls(con, measures, (), buttons.held)
    pulls = sorted(
        (under_own_ids(pull, buttons) for pull in ours), key=lambda pull: attempts[pull.key]
    )
    keys = [pull.key for pull in pulls]
    meetings = strategy.meetings
    zeros = read_zeros(con, keys, {
        *zeros_of(strategy.reminders),
        *(each.when.zero for each in meetings if each.when.zero is not None),
    })
    casts = _read_casts(con, keys, {each.spell for each in meetings if each.spell is not None})
    readable = {rank for rank, each in enumerate(meetings) if can_be_read(each, gathers)}
    matched = {
        key: casts_for(meetings, zeros.get(key, {}), casts.get(key, {})) for key in keys
    }
    landed = {
        pull.key: {
            rank: cast for rank, cast in matched[pull.key].items()
            if rank in readable and cast.at_ms < pull.reach_ms
        }
        for pull in pulls
    }
    places = _read_places(con, sorted({
        (*key, cast.at_ms) for key, found in landed.items() for cast in found.values()
    }))
    blows = _read_blows(con, {
        (*key, cast.at_ms, hit) for key, found in landed.items() for rank, cast in found.items()
        if (hit := _hit_of(meetings[rank], gathers)) is not None
    })
    rosters = read_rosters(con, measures)

    def landing(pull: Pull, rank: int, cast: Cast) -> Landing:
        meeting, at = meetings[rank], (*pull.key, cast.at_ms)
        hit = _hit_of(meeting, gathers)
        scene = _scene(
            cast, meeting, gathers, places.get(at, {}),
            None if hit is None else blows[(*at, hit)], _dead_at(pull, cast.at_ms),
        )
        return landing_of(meeting, scene, rosters[pull.key])

    def uncast(pull: Pull) -> frozenset[int]:
        hours = {rank: hour_of(meetings[rank].when, zeros.get(pull.key, {})) for rank in readable}
        return frozenset(
            rank for rank, hour in hours.items()
            if hour is not None and rank not in matched[pull.key]
            and hour + NEAR_CAST_MS < pull.reach_ms
        )

    return StrategyReading(
        strategy=strategy, reminders=reminders, rosters=rosters, readable=frozenset(readable),
        pulls=tuple(
            PullReading(
                key=pull.key, attempt=attempts[pull.key][0], kill=attempts[pull.key][1],
                reach_ms=pull.reach_ms, uncast=uncast(pull),
                landings={
                    rank: landing(pull, rank, cast) for rank, cast in landed[pull.key].items()
                },
                answers=answers_on(
                    pull, rosters[pull.key], zeros.get(pull.key, {}), reminders.asked
                ),
            )
            for pull in pulls
        ),
    )

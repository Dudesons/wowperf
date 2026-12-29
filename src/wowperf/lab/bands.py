# ABOUTME: Pairs one pull's buffs, and its debuffs on enemies, into bands: who, on whom, when.
# ABOUTME: Pure. A band whose start or end the log does not show takes the pull's own edge, counted.

from collections.abc import Callable, Iterable, Mapping
from typing import Any, NamedTuple

from wowperf.adapters.wcl.ingest import build_debuff_log
from wowperf.domain.debuffs import DebuffInterval, PairingTally, pair_debuffs

UPKEEP_VERSION = 1
"""The version of the pairing a pull's bands were made under, kept beside them. Raised when
`pair_buffs` or the pairing of the debuffs on enemies changes what it writes: a pull paired
under another version is to be read again by `lab load`. A change to the columns of one of
the tables raises the schema's version instead (`store.py`, `SCHEMA_VERSION`)."""


ENEMY_BUFF_VERSION = 1
"""The version of the pairing the bands on the enemies were made under (`pair_enemy_buffs`),
kept beside them as `UPKEEP_VERSION` is."""


class BuffBand(NamedTuple):
    """One unbroken stretch a buff from one giver sat on one holder, in the log's own
    milliseconds. The giver is the log's own source, a pet as itself and never its owner."""

    source_id: int
    target_id: int
    ability_id: int
    start_ms: int
    end_ms: int


class EnemyBuffBand(NamedTuple):
    """One unbroken stretch a buff from one giver sat on one copy of an enemy, in the log's own
    milliseconds. A copy the log does not number is 0."""

    source_id: int
    source_instance: int
    target_id: int
    target_instance: int
    ability_id: int
    start_ms: int
    end_ms: int


class BuffTally(NamedTuple):
    """What the pairing met that a stream holding every application and removal would not.
    Recorded, never judged: a band counted here is still written."""

    from_before: int = 0
    """Bands opened at the pull's start, their buff having been on before it."""
    orphan_removes: int = 0
    """Removals with nothing open, on a key already seen: dropped."""
    closed_at_end: int = 0
    """Bands still open when the stream ended, closed at the pull's end."""


Key = tuple[int, ...]
"""What tells one band from another: who gave which buff to whom."""


def _buff_key(event: Mapping[str, Any]) -> Key:
    """(source id, target id, ability id). The same buff from two givers on one holder is two
    bands. The rows' instance numbers are left out, so the copies of one pet are read as one:
    the first removal closes the band and the next is counted as an orphan."""
    return int(event["sourceID"]), int(event["targetID"]), int(event["abilityGameID"])


def _enemy_buff_key(event: Mapping[str, Any]) -> Key:
    """(source id, its copy, target id, its copy, ability id): adds of one type hold the same buff
    side by side, and which one holds it is the question."""
    return (
        int(event["sourceID"]), int(event.get("sourceInstance") or 0),
        int(event["targetID"]), int(event.get("targetInstance") or 0),
        int(event["abilityGameID"]),
    )


def pair_buffs(
    events: Iterable[Mapping[str, Any]], start_ms: int, end_ms: int
) -> tuple[tuple[BuffBand, ...], BuffTally]:
    """Every band of the buffs on our side, and what did not pair (`_pair`)."""
    bands, tally = _pair(events, _buff_key, start_ms, end_ms)
    return tuple(BuffBand._make((*key, opened, closed)) for key, opened, closed in bands), tally


def pair_enemy_buffs(
    events: Iterable[Mapping[str, Any]], start_ms: int, end_ms: int
) -> tuple[tuple[EnemyBuffBand, ...], BuffTally]:
    """Every band of the buffs on the enemies, each copy apart, and what did not pair (`_pair`).

    An enemy that dies with a buff on may leave no removal: its band then runs to the pull's end,
    and is counted in `closed_at_end`."""
    bands, tally = _pair(events, _enemy_buff_key, start_ms, end_ms)
    return (
        tuple(EnemyBuffBand._make((*key, opened, closed)) for key, opened, closed in bands),
        tally,
    )


def _pair(
    events: Iterable[Mapping[str, Any]],
    key_of: Callable[[Mapping[str, Any]], Key],
    start_ms: int,
    end_ms: int,
) -> tuple[list[tuple[Key, int, int]], BuffTally]:
    """Every band the stream's rows describe over a pull from `start_ms` to `end_ms`, and
    what did not pair.

    Measured 2026-12-25 (`.claude/skills/wcl-api/SKILL.md`, "The buff stream and the
    enemy-debuff stream on a 20-player pull"): the stream opens at the pull's start and says
    nothing of a buff given before it, except by that buff's later rows. So a key whose very
    first row is anything but an application was on before the pull, and its band opens at
    `start_ms`: a removal closes it there and then, and a refresh or a stack change leaves
    it open. Only the very first row of a key is read so: a removal with nothing open on a
    key already seen is counted and dropped, and a refresh or a stack change there opens
    nothing.

    A second application while a band is open keeps the first start: the buff never came
    off. A band still open when the stream ends is closed at `end_ms`.
    """
    opened: dict[Key, int] = {}
    seen: set[Key] = set()
    bands: list[tuple[Key, int, int]] = []
    from_before = 0
    orphan_removes = 0

    # Stable, so rows sharing a millisecond keep the order the log wrote them in.
    for event in sorted(events, key=lambda one: int(one["timestamp"])):
        key = key_of(event)
        at_ms = int(event["timestamp"])
        first = key not in seen
        seen.add(key)
        kind = event["type"]
        if kind == "applybuff":
            opened.setdefault(key, at_ms)
        elif kind == "removebuff":
            if key in opened:
                bands.append((key, opened.pop(key), at_ms))
            elif first:
                from_before += 1
                bands.append((key, start_ms, at_ms))
            else:
                orphan_removes += 1
        elif first:
            from_before += 1
            opened[key] = start_ms

    for key, since_ms in opened.items():
        bands.append((key, since_ms, max(since_ms, end_ms)))

    return bands, BuffTally(
        from_before=from_before, orphan_removes=orphan_removes, closed_at_end=len(opened)
    )


def pair_enemy_debuffs(
    events: list[dict[str, Any]], actors: list[dict[str, Any]], end_ms: int
) -> tuple[tuple[DebuffInterval, ...], PairingTally]:
    """Every band the debuffs on enemies describe over one pull, and what did not pair: the
    core's own pairing (`wowperf.domain.debuffs.pair_debuffs`), unchanged, over the report's
    actors.

    So a band names its owner, a pet's debuff being its owner's and an enemy's its own, and its
    target by game id and copy, never by actor id: one enemy can be logged under two actor ids.
    An application or a removal on a target with no game id is counted as unresolved, and a band
    still open when the stream ends is closed at `end_ms`. Unlike `pair_buffs`, a debuff on
    before the pull is not rebuilt: its removal is counted as an orphan.
    """
    return pair_debuffs(build_debuff_log(events, actors, {}, end_ms))

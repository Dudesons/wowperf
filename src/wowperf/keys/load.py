# ABOUTME: Fills the base from the raw answers, the files of people and of samples; no network.
# ABOUTME: The keys in one transaction, their measures in another: each goes whole or not at all.

from collections.abc import Callable, Collection, Iterable, Sequence
from itertools import groupby
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.adapters.config.toml import load_aura_groups
from wowperf.adapters.wcl.queries import HEALING_QUERY
from wowperf.domain.findings import quantity
from wowperf.keys.draw import plain
from wowperf.keys.judge import load_catalogue
from wowperf.keys.measure import Reader, are_comparable, measure_rows
from wowperf.keys.people import KeyId, Person
from wowperf.keys.raw import COMPLETED_BY, keys_held, stamp
from wowperf.keys.rows import key_rows
from wowperf.keys.samples import Sample, held_by, only_references, zones_of
from wowperf.keys.streams import UNREADABLE, read_key, why
from wowperf.keys.tables import (
    KEY_TABLES,
    MEASURE_TABLES,
    PEOPLE_TABLES,
    SAMPLE_TABLES,
    open_base,
    open_question,
)
from wowperf.storage.database import Connection, Row, insert
from wowperf.storage.files import NotInRawStore, RawFiles, Replay, operation
from wowperf.storage.opening import StoreError


class LoadSummary(NamedTuple):
    """What a load did: the keys it read, those it left out and why, and those it read without a
    stream, with the streams' names. `unmeasured` are the keys the base holds and whose answers
    could not be read again or measured, to compare them, and why. `outdated` are those that could
    not be loaded again, and why: the base keeps the rows it had of them."""

    loaded: tuple[KeyId, ...]
    left_out: tuple[tuple[KeyId, str], ...]
    lacking: tuple[tuple[KeyId, tuple[str, ...]], ...]
    unmeasured: tuple[tuple[KeyId, str], ...] = ()
    outdated: tuple[tuple[KeyId, str], ...] = ()


def actor_of(name: str, realm: str, players: Sequence[Row]) -> int | None:
    """Who a player is in one key's party: the one of their name, or the one of their name and
    realm where two share it. None where neither tells, as after a change of name."""
    named = [row for row in players if row["name"].casefold() == name.casefold()]
    if len(named) > 1:
        named = [row for row in named if plain(row["server"] or "") == plain(realm)]
    return int(named[0]["actor_id"]) if len(named) == 1 else None


def _keys_of(con: Connection) -> frozenset[KeyId]:
    """The keys the base holds rows of."""
    rows = con.execute("SELECT report_code, fight_id FROM keys").fetchall()
    return frozenset(KeyId(code, fight_id) for code, fight_id in rows)


def _put_holders(con: Connection, people: Iterable[Person], samples: Iterable[Sample]) -> None:
    """Fill again the tables of who the keys are kept for, each with who that player is in it."""
    parties: dict[KeyId, list[Row]] = {}
    for code, fight_id, actor_id, name, server in con.execute(
        "SELECT report_code, fight_id, actor_id, name, server FROM players"
    ).fetchall():
        parties.setdefault(KeyId(code, fight_id), []).append(
            {"actor_id": actor_id, "name": name, "server": server}
        )
    in_base = _keys_of(con)
    rows: dict[str, list[Row]] = {
        "people": [], "people_keys": [], "samples": [], "reference_keys": [],
    }
    for one in people:
        who = {"region": one.region, "realm": one.realm, "name": one.name}
        rows["people"].append({**who, "kind": one.kind, "added": one.added.isoformat()})
        rows["people_keys"] += [
            {
                **who, **key._asdict(),
                "actor_id": actor_of(one.name, one.realm, parties.get(key, ())),
            }
            for key in sorted(one.held)
        ]
    for sample in samples:
        of = {
            "region": sample.region, "realm": sample.realm, "name": sample.name,
            "zone_id": sample.zone_id, "encounter_id": sample.encounter_id,
            "spec": sample.spec, "kind": sample.kind,
        }
        rows["samples"].append({
            **sample.model_dump(exclude={"references"}), "held": len(sample.references),
            "loaded": sum(one.key in in_base for one in sample.references),
            "missing": sample.missing or None,
        })
        rows["reference_keys"] += [
            {
                **of, **one.key._asdict(), "player_name": one.name, "player_server": one.server,
                "player_region": one.region, "score": one.score, "drawn": one.drawn.isoformat(),
                "actor_id": actor_of(one.name, one.server, parties.get(one.key, ())),
            }
            for one in sample.references
        ]
    for table, columns in {**PEOPLE_TABLES, **SAMPLE_TABLES}.items():
        con.execute(f"DELETE FROM {table}")
        insert(con, table, columns, rows[table])


class _Pair(NamedTuple):
    """One key of a character's beside one sample of theirs: what the measures are of."""

    report_code: str
    fight_id: int
    region: str
    realm: str
    name: str
    zone_id: int
    encounter_id: int
    spec: str
    kind: str


_PAIR = ", ".join(_Pair._fields)


class _Side(NamedTuple):
    """Who one player is in one key."""

    key: KeyId
    actor_id: int


def _pairs(con: Connection) -> dict[_Pair, tuple[_Side, frozenset[_Side]]]:
    """Each key of a character's that can be read beside a sample of theirs: who they are in it,
    and the sample's players the base holds."""
    found: dict[_Pair, tuple[_Side, set[_Side]]] = {}
    for *pair, own_level, level, actor_id, code, fight_id, their_id in con.execute(
        "SELECT o.report_code, o.fight_id, o.region, o.realm, o.character, s.zone_id, "
        "s.encounter_id, s.spec, s.kind, o.keystone_level, s.keystone_level, o.actor_id, "
        "r.report_code, r.fight_id, r.actor_id "
        "FROM runs o "
        "JOIN samples s ON (s.region, s.realm, s.name, s.zone_id, s.encounter_id, s.spec) "
        "= (o.region, o.realm, o.character, o.zone_id, o.encounter_id, o.spec) "
        "JOIN reference_keys r "
        "ON (r.region, r.realm, r.name, r.zone_id, r.encounter_id, r.spec, r.kind) "
        "= (s.region, s.realm, s.name, s.zone_id, s.encounter_id, s.spec, s.kind) "
        "WHERE r.actor_id IS NOT NULL"
    ).fetchall():
        if are_comparable(own_level, level):
            of = _Pair(*pair)
            own = _Side(KeyId(of.report_code, of.fight_id), actor_id)
            found.setdefault(of, (own, set()))[1].add(_Side(KeyId(code, fight_id), their_id))
    return {pair: (own, frozenset(theirs)) for pair, (own, theirs) in found.items()}


def _dungeon(pair: _Pair) -> tuple[int, str, str, str]:
    """Whose sample a pair is read beside, and at which dungeon: the pairs that share streams."""
    return pair.encounter_id, pair.region, pair.realm, pair.name


def _said(own: _Side, theirs: Collection[_Side]) -> str:
    """Who a pair was measured from, written one way whatever order they come in."""
    def one(side: _Side) -> str:
        return f"{side.key} {side.actor_id}"

    return f"{one(own)} beside {', '.join(one(side) for side in sorted(theirs))}"


_Unmeasured = dict[_Pair, tuple[_Side, frozenset[_Side]]]
"""The pairs to be measured, each with who the character is in the key and the sample's players."""


def _drop_outdated(
    con: Connection, loaded: frozenset[KeyId] = frozenset()
) -> _Unmeasured:
    """Take out what was measured of each pair that is gone, and of each that is not recorded as
    measured from who is in it today, or that a key loaded just now is part of. Gives those of
    today that are left without, to be measured.

    A pair measured without a key that could not be read has no record, so it goes each time."""
    now = _pairs(con)
    recorded = {
        _Pair(*pair): sides
        for *pair, sides in con.execute(f"SELECT {_PAIR}, sides FROM measured").fetchall()
    }
    fresh = {
        pair for pair, (own, theirs) in now.items()
        if recorded.get(pair) == _said(own, theirs)
        and loaded.isdisjoint({own.key, *(one.key for one in theirs)})
    }
    filled = {
        _Pair(*pair)
        for pair in con.execute(f"SELECT DISTINCT {_PAIR} FROM measures").fetchall()
    }
    for pair in (filled | recorded.keys()) - fresh:
        for table in MEASURE_TABLES:
            con.execute(
                f"DELETE FROM {table} WHERE ({_PAIR}) = ({', '.join('?' * len(pair))})", [*pair]
            )
    return {pair: sides for pair, sides in now.items() if pair not in fresh}


def _in_words(error: Exception, files: RawFiles, key: KeyId) -> str:
    """Why a key could not be read, and what to do about it."""
    if isinstance(error, NotInRawStore):
        return f"{error}; {COMPLETED_BY}"
    return why(error, files, key)


def _measure(
    con: Connection, files: RawFiles, stale: _Unmeasured
) -> tuple[tuple[KeyId, str], ...]:
    """Fill the measures of these pairs, which have none. Gives each key that could not be read
    again or measured, and why: it is left out of what it was read for, and the pairs it is in are
    not recorded as measured, so that the next load tries again.

    One dungeon at a time: the streams of a sample are the heaviest thing a load holds."""
    source = Replay(files)
    groups = load_aura_groups()
    failed: dict[KeyId, str] = {}

    def attempt[**P, T](
        key: KeyId, act: Callable[P, T], *args: P.args, **kwargs: P.kwargs
    ) -> T | None:
        """What `act` gives, or None where this key's answers break it: the key is named, and the
        others go on."""
        try:
            return act(*args, **kwargs)
        except UNREADABLE as error:
            failed[key] = _in_words(error, files, key)
            return None

    for _, of_one in groupby(sorted(stale, key=_dungeon), _dungeon):
        wanted = tuple(of_one)
        readers: dict[_Side, Reader] = {}
        for key, sides in groupby(
            sorted(frozenset().union(*(stale[pair][1] for pair in wanted))), lambda side: side.key
        ):
            streams = attempt(key, read_key, source, *key)
            if streams is None:
                continue
            for side in sides:
                reader = attempt(key, Reader, streams, side.actor_id)
                if reader is not None:
                    readers[side] = reader
        for own, pairs in groupby(
            sorted(wanted, key=lambda pair: stale[pair][0]), lambda pair: stale[pair][0]
        ):
            streams = attempt(own.key, read_key, source, *own.key)
            if streams is None:
                continue
            for pair in pairs:
                theirs = stale[pair][1]
                sample = [readers[side] for side in sorted(theirs) if side in readers]
                rows = attempt(own.key, measure_rows, streams, own.actor_id, sample, groups)
                if rows is None:
                    continue
                insert(
                    con, "measures", MEASURE_TABLES["measures"],
                    [{**pair._asdict(), **row} for row in rows],
                )
                if len(sample) == len(theirs):
                    insert(
                        con, "measured", MEASURE_TABLES["measured"],
                        [{**pair._asdict(), "sides": _said(own, theirs)}],
                    )
    return tuple(failed.items())


def _forget(con: Connection, keys: Collection[KeyId]) -> None:
    for table in KEY_TABLES:
        for key in keys:
            con.execute(f"DELETE FROM {table} WHERE report_code = ? AND fight_id = ?", [*key])


def _fill(
    con: Connection, files: RawFiles, people: Sequence[Person], samples: Sequence[Sample],
    keys: Collection[KeyId] | None,
) -> tuple[LoadSummary, _Unmeasured]:
    """Load the keys, and take out every measure that this, or who the samples hold today, makes
    false. Gives the pairs left to measure too: the base says nothing of them until they are.

    A key that cannot be read, or that lacks a stream its rows were read with, keeps those rows
    and the stamp of the answers they are from: its fetch may have been stopped partway, and the
    next load tries again."""
    catalogue = load_catalogue()
    zones = zones_of(people, samples)
    unhealed = only_references(people, samples)
    source = Replay(files)
    loaded, lacking = [], []
    left_out: list[tuple[KeyId, str]] = []
    outdated: list[tuple[KeyId, str]] = []
    if keys is None:
        for table in KEY_TABLES:
            con.execute(f"DELETE FROM {table}")
    in_base = _keys_of(con)
    lacked = set(
        con.execute("SELECT report_code, fight_id, stream FROM missing_streams").fetchall()
    )
    for key in sorted(keys_held(files) if keys is None else keys):
        try:
            streams = read_key(source, *key)
            tables = key_rows(streams, catalogue, zones.get(key))
        except UNREADABLE as error:
            (outdated if key in in_base else left_out).append((key, _in_words(error, files, key)))
            continue
        # The healing of a key here for a comparison alone was never asked for.
        gaps = tuple(
            name for name in streams.lacking
            if key not in unhealed or name != operation(HEALING_QUERY)
        )
        lost = [name for name in gaps if key in in_base and (*key, name) not in lacked]
        if lost:
            named = ", ".join(lost)
            outdated.append((key, f"its answers hold no {named} any longer; {COMPLETED_BY}"))
            continue
        _forget(con, [key])
        tables["loaded_from"] = [{**key._asdict(), "stamp": stamp(files, key)}]
        for table, rows in tables.items():
            insert(con, table, KEY_TABLES[table], rows)
        loaded.append(key)
        if gaps:
            lacking.append((key, gaps))
    _put_holders(con, people, samples)
    stale = _drop_outdated(con, frozenset(loaded))
    return LoadSummary(
        tuple(loaded), tuple(left_out), tuple(lacking), outdated=tuple(outdated)
    ), stale


def _changed[T](database: Path, change: str, act: Callable[[Connection], T]) -> T:
    """Do one thing to the base, whole or not at all, the file open for no longer than that."""
    con = open_base(database)
    try:
        con.execute("BEGIN TRANSACTION")
        try:
            done = act(con)
            con.execute("COMMIT")
        except BaseException:
            con.execute("ROLLBACK")
            raise
        return done
    except duckdb.Error as error:
        raise StoreError(f"{change} in {database} failed: {error}") from error
    finally:
        con.close()


def load_keys(
    database: Path, files: RawFiles, people: Sequence[Person], samples: Sequence[Sample],
    keys: Collection[KeyId] | None = None, say: Callable[[str], None] = lambda _: None,
) -> LoadSummary:
    """Replace the rows of these keys with what the raw store holds of them, or of every key
    there is when none is named, and the tables of people and of samples with what their files
    say.

    A key lacking a stream it can be read without is loaded, and named; one lacking any other,
    or holding an answer or a file that cannot be read, is left out and named (`UNREADABLE`).
    Where keys are named, one the base already holds keeps the rows it had instead, and so does
    one that lacks a stream those rows were read with.

    The measures are made once the keys are in the base for good. Stopped in between, it holds the
    keys and no measure that is false, and the next load makes those missing, whatever keys it is
    given, none included. `say` is told before they are made, since that is the long part."""
    summary, stale = _changed(
        database, "Loading the keys", lambda con: _fill(con, files, people, samples, keys)
    )
    if not stale:
        return summary
    count = quantity(len({own.key for own, _ in stale.values()}), "key", "keys")
    say(
        f"Measuring {count} beside their samples, which may take minutes. If it is stopped, the "
        "keys stay loaded, and the same command run again measures them"
    )
    return summary._replace(unmeasured=_changed(
        database, "Measuring the keys", lambda con: _measure(con, files, stale)
    ))


def classes_played(database: Path, person: Person) -> dict[str, str]:
    """The class of each specialisation the base holds a key of this character in: the rankings
    name a class by a number alone."""
    con = open_question(database)
    try:
        rows = con.execute(
            "SELECT DISTINCT spec, class_name FROM runs WHERE spec IS NOT NULL "
            "AND (region, realm, character) = (?, ?, ?)",
            [person.region, person.realm, person.name],
        ).fetchall()
    except duckdb.Error as error:
        raise StoreError(f"Reading the keys of {database} failed: {error}") from error
    finally:
        con.close()
    return {str(spec): str(class_name) for spec, class_name in rows}


def _stamps(database: Path) -> dict[KeyId, str]:
    """Each key the base holds rows of, with the stamp of the answers they were read from."""
    if not database.exists():
        return {}
    con = open_question(database)
    try:
        rows = con.execute("SELECT report_code, fight_id, stamp FROM loaded_from").fetchall()
    except duckdb.Error as error:
        raise StoreError(f"Reading the keys of {database} failed: {error}") from error
    finally:
        con.close()
    return {KeyId(code, fight_id): of for code, fight_id, of in rows}


def keys_in_base(database: Path) -> frozenset[KeyId]:
    """The keys the base holds rows of, none where there is no base."""
    return frozenset(_stamps(database))


def keys_to_load(
    database: Path, files: RawFiles, people: Sequence[Person], samples: Sequence[Sample],
    fetched: Collection[KeyId], left: Collection[KeyId],
) -> frozenset[KeyId]:
    """What a load after a fetch reads: the keys of `fetched`, whatever the base holds of them, and
    every key on disk whose answers are not those its rows were read from, or that has no rows.
    A run stopped before its load leaves such keys, and so does a fetch that failed, whose answers
    may be readable without what they lack (`_fill`). Those left under a ceiling wait for another
    run, and one that neither the base, nor anybody of `people`, nor a sample holds is read for
    nobody."""
    stamps = _stamps(database)
    changed = frozenset(
        key for key in keys_held(files) if stamps.get(key) != stamp(files, key)
    )
    needed = held_by(people, samples) | stamps.keys()
    return (changed.union(fetched) & needed).difference(left)


def forget_keys(
    database: Path, people: Sequence[Person], samples: Sequence[Sample], keys: Collection[KeyId]
) -> None:
    """Take these keys' rows out of the base, and fill the tables of who keys are kept for
    again. What was measured beside a sample that changed goes too, and the next load measures
    it again: this reads no answer."""

    def forget(con: Connection) -> None:
        _forget(con, keys)
        _put_holders(con, people, samples)
        _drop_outdated(con)

    if database.exists():
        _changed(database, "Removing keys", forget)

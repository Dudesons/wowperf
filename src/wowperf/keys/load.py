# ABOUTME: Fills the base from the raw answers, the files of people and of samples; no network.
# ABOUTME: One key or all of them, in one transaction: a load that stops leaves the base as it was.

from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from itertools import groupby
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.adapters.config.toml import load_aura_groups
from wowperf.adapters.wcl.queries import HEALING_QUERY
from wowperf.keys.draw import plain
from wowperf.keys.judge import load_catalogue
from wowperf.keys.measure import Reader, are_comparable, measure_rows
from wowperf.keys.people import KeyId, Person
from wowperf.keys.raw import COMPLETED_BY, keys_held
from wowperf.keys.rows import key_rows
from wowperf.keys.samples import Sample, held_by, only_references, zones_of
from wowperf.keys.streams import UNREADABLE, KeyStreams, read_key, why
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
    could not be read again to compare them, and why."""

    loaded: tuple[KeyId, ...]
    left_out: tuple[tuple[KeyId, str], ...]
    lacking: tuple[tuple[KeyId, tuple[str, ...]], ...]
    unmeasured: tuple[tuple[KeyId, str], ...] = ()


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


def _drop_measures(con: Connection, pairs: Iterable[_Pair]) -> None:
    for pair in pairs:
        con.execute(
            f"DELETE FROM measures WHERE ({_PAIR}) = ({', '.join('?' * len(pair))})", [*pair]
        )


def _measure(
    con: Connection, source: Replay, before: Mapping[_Pair, object], loaded: frozenset[KeyId]
) -> tuple[tuple[KeyId, str], ...]:
    """Fill again the measures of each key read beside a sample whose own streams, players or
    players' streams changed, and take out those of a key or a sample that is gone. Gives each
    key whose answers could not be read, and why: it is left out of what it was read for.

    One dungeon at a time: the streams of a sample are the heaviest thing a load holds."""
    now = _pairs(con)
    stale = {
        pair for pair, sides in now.items()
        if before.get(pair) != sides
        or not loaded.isdisjoint({sides[0].key, *(one.key for one in sides[1])})
    }
    _drop_measures(con, (before.keys() - now.keys()) | stale)
    groups = load_aura_groups()
    failed: dict[KeyId, str] = {}

    def read(key: KeyId) -> KeyStreams | None:
        try:
            return read_key(source, *key)
        except UNREADABLE as error:
            failed[key] = str(error)
            return None

    for _, of_one in groupby(
        sorted(stale), lambda pair: (pair.encounter_id, pair.region, pair.realm, pair.name)
    ):
        wanted = tuple(of_one)
        readers: dict[_Side, Reader] = {}
        for key, sides in groupby(
            sorted(frozenset().union(*(now[pair][1] for pair in wanted))), lambda side: side.key
        ):
            streams = read(key)
            if streams is not None:
                readers |= {side: Reader(streams, side.actor_id) for side in sides}
        for own, pairs in groupby(
            sorted(wanted, key=lambda pair: now[pair][0]), lambda pair: now[pair][0]
        ):
            streams = read(own.key)
            if streams is None:
                continue
            for pair in pairs:
                sample = [readers[side] for side in sorted(now[pair][1]) if side in readers]
                rows = measure_rows(streams, own.actor_id, sample, groups)
                insert(
                    con, "measures", MEASURE_TABLES["measures"],
                    [{**pair._asdict(), **row} for row in rows],
                )
    return tuple(failed.items())


def _forget(con: Connection, keys: Collection[KeyId]) -> None:
    for table in KEY_TABLES:
        for key in keys:
            con.execute(f"DELETE FROM {table} WHERE report_code = ? AND fight_id = ?", [*key])


def _fill(
    con: Connection, files: RawFiles, people: Sequence[Person], samples: Sequence[Sample],
    keys: Collection[KeyId] | None,
) -> LoadSummary:
    catalogue = load_catalogue()
    zones = zones_of(people, samples)
    unhealed = only_references(people, samples)
    source = Replay(files)
    loaded, left_out, lacking = [], [], []
    before = _pairs(con)
    if keys is None:
        for table in KEY_TABLES:
            con.execute(f"DELETE FROM {table}")
    for key in sorted(keys_held(files) if keys is None else keys):
        _forget(con, [key])
        try:
            streams = read_key(source, *key)
            tables = key_rows(streams, catalogue, zones.get(key))
        except NotInRawStore as error:
            left_out.append((key, f"{error}; {COMPLETED_BY}"))
            continue
        except UNREADABLE as error:
            left_out.append((key, why(error, files, key)))
            continue
        for table, rows in tables.items():
            insert(con, table, KEY_TABLES[table], rows)
        loaded.append(key)
        # The healing of a key here for a comparison alone was never asked for.
        gaps = tuple(
            name for name in streams.lacking
            if key not in unhealed or name != operation(HEALING_QUERY)
        )
        if gaps:
            lacking.append((key, gaps))
    _put_holders(con, people, samples)
    unmeasured = _measure(con, source, before, frozenset(loaded))
    return LoadSummary(tuple(loaded), tuple(left_out), tuple(lacking), unmeasured)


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
    keys: Collection[KeyId] | None = None,
) -> LoadSummary:
    """Replace the rows of these keys with what the raw store holds of them, or of every key
    there is when none is named, and the tables of people and of samples with what their files
    say.

    A key lacking a stream it can be read without is loaded, and named; one lacking any other,
    or holding an answer or a file that cannot be read, is left out and named (`UNREADABLE`)."""
    return _changed(
        database, "Loading the keys", lambda con: _fill(con, files, people, samples, keys)
    )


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


def keys_in_base(database: Path) -> frozenset[KeyId]:
    """The keys the base holds rows of, none where there is no base."""
    if not database.exists():
        return frozenset()
    con = open_question(database)
    try:
        return _keys_of(con)
    except duckdb.Error as error:
        raise StoreError(f"Reading the keys of {database} failed: {error}") from error
    finally:
        con.close()


def keys_to_load(
    database: Path, files: RawFiles, people: Sequence[Person], samples: Sequence[Sample],
    fetched: Collection[KeyId], left: Collection[KeyId],
) -> frozenset[KeyId]:
    """What a load after a fetch reads: the keys fetched, and every key on disk the base does not
    hold, as one a stopped run paid for or one this fetch failed, which may be readable without
    what it lacks; but for those left under a ceiling, and for one that neither the base, nor
    anybody of `people`, nor a sample holds. A failed key the base holds stays there as it is:
    read again, one whose bounds moved would lose its rows until it is fetched whole."""
    in_base = keys_in_base(database)
    found = frozenset(fetched) | (frozenset(keys_held(files)) - in_base)
    return (found & (held_by(people, samples) | in_base)) - frozenset(left)


def forget_keys(
    database: Path, people: Sequence[Person], samples: Sequence[Sample], keys: Collection[KeyId]
) -> None:
    """Take these keys' rows out of the base, and fill the tables of who keys are kept for
    again."""

    def forget(con: Connection) -> None:
        before = _pairs(con)
        _forget(con, keys)
        _put_holders(con, people, samples)
        _drop_measures(con, before.keys() - _pairs(con).keys())

    if database.exists():
        _changed(database, "Removing keys", forget)

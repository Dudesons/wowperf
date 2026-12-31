# ABOUTME: Fills the base from the raw answers, the files of people and of samples; no network.
# ABOUTME: One key or all of them, in one transaction: a load that stops leaves the base as it was.

from collections.abc import Callable, Collection, Iterable, Sequence
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.adapters.wcl.queries import HEALING_QUERY
from wowperf.keys.draw import plain
from wowperf.keys.judge import load_catalogue
from wowperf.keys.people import KeyId, Person
from wowperf.keys.raw import COMPLETED_BY, keys_held
from wowperf.keys.rows import key_rows
from wowperf.keys.samples import Sample, held_by, only_references, zones_of
from wowperf.keys.streams import UNREADABLE, read_key, why
from wowperf.keys.tables import (
    KEY_TABLES,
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
    stream, with the streams' names."""

    loaded: tuple[KeyId, ...]
    left_out: tuple[tuple[KeyId, str], ...]
    lacking: tuple[tuple[KeyId, tuple[str, ...]], ...]


def actor_of(name: str, realm: str, players: Sequence[Row]) -> int | None:
    """Who a player is in one key's party: the one of their name, or the one of their name and
    realm where two share it. None where neither tells, as after a change of name."""
    named = [row for row in players if row["name"].casefold() == name.casefold()]
    if len(named) > 1:
        named = [row for row in named if plain(row["server"] or "") == plain(realm)]
    return int(named[0]["actor_id"]) if len(named) == 1 else None


def _put_holders(con: Connection, people: Iterable[Person], samples: Iterable[Sample]) -> None:
    """Fill again the tables of who the keys are kept for, each with who that player is in it."""
    parties: dict[KeyId, list[Row]] = {}
    for code, fight_id, actor_id, name, server in con.execute(
        "SELECT report_code, fight_id, actor_id, name, server FROM players"
    ).fetchall():
        parties.setdefault(KeyId(code, fight_id), []).append(
            {"actor_id": actor_id, "name": name, "server": server}
        )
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
    return LoadSummary(tuple(loaded), tuple(left_out), tuple(lacking))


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


def _keys_in_base(database: Path) -> frozenset[KeyId]:
    """The keys the base holds rows of, none where there is no base."""
    if not database.exists():
        return frozenset()
    con = open_question(database)
    try:
        rows = con.execute("SELECT report_code, fight_id FROM keys").fetchall()
    except duckdb.Error as error:
        raise StoreError(f"Reading the keys of {database} failed: {error}") from error
    finally:
        con.close()
    return frozenset(KeyId(code, fight_id) for code, fight_id in rows)


def base_names(database: Path, keys: Collection[KeyId]) -> bool:
    """Whether the base says anything of one of these keys: its rows, or who it is kept for."""
    if not keys or not database.exists():
        return False
    con = open_question(database)
    try:
        rows = con.execute(
            "SELECT report_code, fight_id FROM keys "
            "UNION SELECT report_code, fight_id FROM people_keys "
            "UNION SELECT report_code, fight_id FROM reference_keys"
        ).fetchall()
    except duckdb.Error as error:
        raise StoreError(f"Reading the keys of {database} failed: {error}") from error
    finally:
        con.close()
    return not frozenset(keys).isdisjoint(KeyId(code, fight_id) for code, fight_id in rows)


def keys_to_load(
    database: Path, files: RawFiles, people: Sequence[Person], samples: Sequence[Sample],
    fetched: Collection[KeyId], left: Collection[KeyId],
) -> frozenset[KeyId]:
    """What a load after a fetch reads: the keys fetched, and every key on disk the base does not
    hold, as one a stopped run paid for or one this fetch failed, which may be readable without
    what it lacks; but for those left under a ceiling, and for one that neither the base, nor
    anybody of `people`, nor a sample holds. A failed key the base holds stays there as it is:
    read again, one whose bounds moved would lose its rows until it is fetched whole."""
    in_base = _keys_in_base(database)
    found = frozenset(fetched) | (frozenset(keys_held(files)) - in_base)
    return (found & (held_by(people, samples) | in_base)) - frozenset(left)


def forget_keys(
    database: Path, people: Sequence[Person], samples: Sequence[Sample], keys: Collection[KeyId]
) -> None:
    """Take these keys' rows out of the base, and fill the tables of who keys are kept for
    again."""

    def forget(con: Connection) -> None:
        _forget(con, keys)
        _put_holders(con, people, samples)

    if database.exists():
        _changed(database, "Removing keys", forget)

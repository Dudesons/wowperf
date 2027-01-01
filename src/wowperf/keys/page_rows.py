# ABOUTME: What the page of one character reads of the base: their keys, samples and measures.
# ABOUTME: One season and one specialisation at a time, each row as its table holds it.

from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.keys.tables import open_question
from wowperf.storage.database import Connection, Row, records
from wowperf.storage.opening import StoreError
from wowperf.urls import CharacterRef


class PageRows(NamedTuple):
    """`character` is their name as their latest key writes it, since the address may not have
    its capitals. `keys` go in the order they were played, whatever the specialisation. A row of
    `samples` also has `identified`: how many of its players are found in the party of their key,
    the only ones that can be measured. `builds` are the players of the samples with their
    talents' code, the best score first. `missing_streams` are those of `keys`."""

    character: str
    region: str
    realm: str
    zone_id: int
    spec: str
    keys: list[Row]
    samples: list[Row]
    measures: list[Row]
    builds: list[Row]
    missing_streams: list[Row]


_OWN = "(r.region, r.realm, lower(r.character)) = (?, ?, lower(?))"
"""Whose keys. The base alone reads a name's case, on both sides: Python's rule is another."""

_OF_SAMPLE = "(region, realm, lower(name), zone_id, spec) = (?, ?, lower(?), ?, ?)"
"""Whose samples, in which season and for which specialisation."""


def read_page_rows(
    con: Connection, ref: CharacterRef, zone_id: int | None, spec: str | None
) -> PageRows:
    """The rows of one character's page. The season is the one asked for, or that of their latest
    key, and the specialisation the one asked for, or the one most of its keys are in."""
    whose = (ref.region, ref.realm, ref.name)
    everything = records(
        con,
        "SELECT r.*, p.talents, p.name AS player_name FROM runs r "
        "LEFT JOIN players p USING (report_code, fight_id, actor_id) "
        f"WHERE {_OWN} ORDER BY started_at, report_code, fight_id",
        whose,
    )
    if not everything:
        raise ValueError(
            f"The base holds no key of {ref.name} ({ref.region}, {ref.realm}): `wowperf keys add` "
            "keeps some, and `wowperf keys load` fills the base again"
        )
    zone = zone_id if zone_id is not None else everything[-1]["zone_id"]
    keys = [one for one in everything if one["zone_id"] == zone]
    played = [one["spec"] for one in keys if one["spec"] is not None]
    if keys and not played:
        raise ValueError(
            f"The base knows the specialisation of none of the keys of {ref.name} in zone {zone}: "
            "their logs do not give it, or their parties hold no one of that name"
        )
    if not played or (spec is not None and spec not in played):
        zones = ", ".join(str(one) for one in sorted({one["zone_id"] for one in everything}))
        raise ValueError(
            f"The base holds no key of {ref.name} in zone {zone}"
            + (f" as {spec}: it holds {', '.join(sorted(set(played)))}" if played else
               f": those it holds are of {zones}")
        )
    # The latest of two specialisations played as often.
    chosen = spec or max(played, key=lambda one: (
        played.count(one), len(played) - played[::-1].index(one)
    ))
    compared = (*whose, zone, chosen)
    return PageRows(
        character=keys[-1]["player_name"] or keys[-1]["character"],
        region=ref.region, realm=ref.realm, zone_id=zone,
        spec=chosen, keys=keys,
        samples=records(
            con,
            "SELECT s.*, count(r.actor_id) AS identified FROM samples s "
            "LEFT JOIN reference_keys r "
            "USING (region, realm, name, zone_id, encounter_id, spec, kind) "
            f"WHERE {_OF_SAMPLE} GROUP BY ALL ORDER BY encounter_id, kind",
            compared,
        ),
        measures=records(
            con,
            f"SELECT * FROM measures WHERE {_OF_SAMPLE} "
            "ORDER BY report_code, fight_id, kind, family, ability_id, measure",
            compared,
        ),
        builds=records(
            con,
            "SELECT r.encounter_id, r.sample, r.drawn, p.talents FROM reference_runs r "
            "JOIN players p USING (report_code, fight_id, actor_id) "
            f"WHERE {_OWN} AND (r.sample_zone_id, r.sample_spec) = (?, ?) "
            "ORDER BY r.score DESC, r.report_code, r.fight_id",
            compared,
        ),
        missing_streams=records(
            con,
            "SELECT m.* FROM missing_streams m JOIN runs r USING (report_code, fight_id) "
            f"WHERE {_OWN} AND r.zone_id = ? ORDER BY report_code, fight_id, stream",
            (*whose, zone),
        ),
    )


def page_rows_of(
    database: Path, ref: CharacterRef, zone_id: int | None, spec: str | None
) -> PageRows:
    """`read_page_rows` over the base at this path, which is open for no longer than that."""
    con = open_question(database)
    try:
        return read_page_rows(con, ref, zone_id, spec)
    except duckdb.Error as error:
        raise StoreError(
            f"Reading the keys of {ref.name} from {database} failed: {error}"
        ) from error
    finally:
        con.close()

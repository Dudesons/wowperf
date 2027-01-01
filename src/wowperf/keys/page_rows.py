# ABOUTME: What the page of one character reads of the base: their keys, samples and measures.
# ABOUTME: One season and one specialisation at a time, each row as its table holds it.

from typing import NamedTuple

from wowperf.storage.database import Connection, Row, records
from wowperf.urls import CharacterRef


class PageRows(NamedTuple):
    """`character` is their name as their latest key writes it, since the address may not have
    its capitals. `keys` go in the order they were played, whatever the specialisation. `builds`
    are the players of the samples with their talents' code, the best score first."""

    character: str
    region: str
    realm: str
    zone_id: int
    spec: str
    keys: list[Row]
    samples: list[Row]
    measures: list[Row]
    builds: list[Row]


def _of(ref: CharacterRef) -> tuple[str, str, str]:
    return ref.region, ref.realm, ref.name.casefold()


def read_page_rows(
    con: Connection, ref: CharacterRef, zone_id: int | None, spec: str | None
) -> PageRows:
    """The rows of one character's page. The season is the one asked for, or that of their latest
    key, and the specialisation the one asked for, or the one most of its keys are in."""
    everything = records(
        con,
        "SELECT r.*, p.talents, p.name AS player_name FROM runs r "
        "LEFT JOIN players p USING (report_code, fight_id, actor_id) "
        "WHERE (r.region, r.realm, lower(r.character)) = (?, ?, ?) "
        "ORDER BY started_at, report_code, fight_id",
        _of(ref),
    )
    if not everything:
        raise ValueError(
            f"The base holds no key of {ref.name} ({ref.region}, {ref.realm}): `wowperf keys add` "
            "keeps some, and `wowperf keys load` fills the base again"
        )
    zone = zone_id if zone_id is not None else everything[-1]["zone_id"]
    keys = [one for one in everything if one["zone_id"] == zone]
    played = [one["spec"] for one in keys if one["spec"] is not None]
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
    whose = (*_of(ref), zone, chosen)
    where = "(region, realm, lower({name}), {zone}, {spec}) = (?, ?, ?, ?, ?)"
    held = where.format(name="name", zone="zone_id", spec="spec")
    return PageRows(
        character=keys[-1]["player_name"] or keys[-1]["character"],
        region=ref.region, realm=ref.realm, zone_id=zone,
        spec=chosen, keys=keys,
        samples=records(con, f"SELECT * FROM samples WHERE {held}", whose),
        measures=records(con, f"SELECT * FROM measures WHERE {held}", whose),
        builds=records(
            con,
            "SELECT r.encounter_id, r.sample, r.drawn, p.talents FROM reference_runs r "
            "JOIN players p USING (report_code, fight_id, actor_id) WHERE "
            + where.format(name="r.character", zone="r.sample_zone_id", spec="r.sample_spec")
            .replace("(region, realm", "(r.region, r.realm")
            + " ORDER BY r.score DESC, r.report_code, r.fight_id",
            whose,
        ),
    )

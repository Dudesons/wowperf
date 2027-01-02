# ABOUTME: What the base of Mythic+ keys holds: its tables, its views, and how it is opened.
# ABOUTME: Every row comes from the raw answers and the files beside them, so it can be rebuilt.

from collections.abc import Mapping
from pathlib import Path

from wowperf.keys.raw import RAW, key_files, keys_held
from wowperf.storage import opening, question
from wowperf.storage.database import EVENT_KEY, FIGHT_KEY, Column, Connection, create_views
from wowperf.storage.findings import FINDINGS
from wowperf.storage.opening import Blueprint
from wowperf.storage.question import Relation

SCHEMA_VERSION = 4
"""Raised when a table's columns or what fills them change: a base of another version is refused,
with how to rebuild it."""

_PACK: tuple[Column, ...] = (("pack", "INTEGER"),)
"""Which pull of the key the row fell in, counted from 0; NULL between two."""

KEY_TABLES: dict[str, tuple[Column, ...]] = {
    # A time ending in `_ms` or named `ts` counts from the report's start, as the log does.
    # `started_at` is the key's own start on the clock, in UTC. `chests` is 0 on a key over time.
    # `zone_id` is NULL for a key neither `people.toml` nor `samples.json` holds.
    "keys": (
        *FIGHT_KEY,
        ("zone_id", "INTEGER"),
        ("encounter_id", "INTEGER"),
        ("dungeon", "VARCHAR"),
        ("keystone_level", "INTEGER"),
        ("affixes", "VARCHAR[]"),
        ("started_at", "TIMESTAMP"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
        ("keystone_time_ms", "BIGINT"),
        ("chests", "INTEGER"),
        ("forces_reached", "INTEGER"),
        ("forces_required", "INTEGER"),
    ),
    "packs": (
        *FIGHT_KEY,
        *_PACK,
        ("name", "VARCHAR"),
        ("encounter_id", "INTEGER"),
        ("is_boss", "BOOLEAN"),
        ("killed", "BOOLEAN"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
        ("x", "INTEGER"),
        ("y", "INTEGER"),
        ("enemy_game_ids", "BIGINT[]"),
    ),
    "players": (
        *FIGHT_KEY,
        ("actor_id", "INTEGER"),
        ("name", "VARCHAR"),
        ("server", "VARCHAR"),
        ("class_name", "VARCHAR"),
        ("spec", "VARCHAR"),
        ("role", "VARCHAR"),
        ("item_level", "INTEGER"),
        ("talents", "VARCHAR"),
        ("crit", "INTEGER"),
        ("haste", "INTEGER"),
        ("mastery", "INTEGER"),
        ("versatility", "INTEGER"),
    ),
    "casts": (
        *EVENT_KEY,
        *_PACK,
        ("actor_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("ability_name", "VARCHAR"),
        ("target_id", "INTEGER"),
    ),
    # `amount` is the hit before anything reduced it; what reached the player's health, what a
    # shield soaked and what was reduced stand beside it.
    "damage_taken": (
        *EVENT_KEY,
        *_PACK,
        ("actor_id", "INTEGER"),
        ("source_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("ability_name", "VARCHAR"),
        ("amount", "BIGINT"),
        ("health_damage", "BIGINT"),
        ("absorbed", "BIGINT"),
        ("mitigated", "BIGINT"),
        ("overkill", "BIGINT"),
        ("is_area", "BOOLEAN"),
        ("is_tick", "BOOLEAN"),
        ("buff_ids", "BIGINT[]"),
    ),
    "deaths": (
        *EVENT_KEY,
        *_PACK,
        ("actor_id", "INTEGER"),
        ("killing_ability_id", "BIGINT"),
        ("killing_ability", "VARCHAR"),
        ("seconds_until_next_action", "DOUBLE"),
    ),
    "resurrections": (
        *EVENT_KEY,
        ("actor_id", "INTEGER"),
        ("caster_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("ability_name", "VARCHAR"),
    ),
    # Not the key's healing: what landed on a dying player in the run-up to each of their deaths.
    # `absorbed` marks a hit a shield soaked, `ability_name` being the shield's.
    "healing": (
        *EVENT_KEY,
        ("actor_id", "INTEGER"),
        ("source_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("ability_name", "VARCHAR"),
        ("amount", "BIGINT"),
        ("absorbed", "BOOLEAN"),
    ),
    "enemy_casts": (
        *EVENT_KEY,
        *_PACK,
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("ability_name", "VARCHAR"),
        ("is_start", "BOOLEAN"),
    ),
    "enemy_deaths": (
        *EVENT_KEY,
        *_PACK,
        ("actor_id", "INTEGER"),
        ("game_id", "BIGINT"),
        ("forces", "INTEGER"),
    ),
    "interrupts": (
        *EVENT_KEY,
        *_PACK,
        ("actor_id", "INTEGER"),
        ("interrupted_ability_id", "BIGINT"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
    ),
    "buff_bands": (
        *FIGHT_KEY,
        ("actor_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("ability_name", "VARCHAR"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
    ),
    # Whose debuff sat on which copy of which enemy. A pet's is its owner's.
    "debuff_bands": (
        *FIGHT_KEY,
        ("actor_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("ability_name", "VARCHAR"),
        ("target_game_id", "BIGINT"),
        ("target_instance", "INTEGER"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
    ),
    "damage_by_ability": (
        *FIGHT_KEY,
        ("actor_id", "INTEGER"),
        ("player_name", "VARCHAR"),
        ("ability_id", "BIGINT"),
        ("ability_name", "VARCHAR"),
        ("amount", "BIGINT"),
    ),
    "findings": FINDINGS,
    # Each stream a key was loaded without, by its query's name: its table is empty for that key
    # because nothing is known, not because nothing happened.
    "missing_streams": (*FIGHT_KEY, ("stream", "VARCHAR")),
    # One row for each key: `stamp` tells the stored answers its rows were read from (`raw.stamp`).
    # Where those on disk have another, a load after a fetch reads the key again.
    "loaded_from": (*FIGHT_KEY, ("stamp", "VARCHAR")),
}
"""The tables a key's own answers fill, deleted and filled again together."""

PEOPLE_TABLES: dict[str, tuple[Column, ...]] = {
    "people": (
        ("region", "VARCHAR"),
        ("realm", "VARCHAR"),
        ("name", "VARCHAR"),
        ("kind", "VARCHAR"),
        ("added", "DATE"),
    ),
    # `actor_id` is who they are in the key, NULL where the party holds no one of their name, and
    # for a key the base holds no rows of, which `runs` leaves out.
    "people_keys": (
        *FIGHT_KEY,
        ("region", "VARCHAR"),
        ("realm", "VARCHAR"),
        ("name", "VARCHAR"),
        ("actor_id", "INTEGER"),
    ),
}
"""The tables `people.toml` fills."""

_SAMPLE: tuple[Column, ...] = (
    ("region", "VARCHAR"),
    ("realm", "VARCHAR"),
    ("name", "VARCHAR"),
    ("zone_id", "INTEGER"),
    ("encounter_id", "INTEGER"),
    ("spec", "VARCHAR"),
    ("kind", "VARCHAR"),
)
"""Which sample a row is of: whose, in which season, at which dungeon, for which specialisation,
and `level`, the players nearest their score in their region, or `best`, the first of the world's
board."""

SAMPLE_TABLES: dict[str, tuple[Column, ...]] = {
    # `score` is the character's own when the sample's first players were drawn. `held` under
    # `wanted` is a sample that came up short, and `missing` says why the board gave no more where
    # it is known, NULL otherwise: a sample with no player always says it. `loaded` counts the
    # players held whose key the base has rows of: under `held`, the others were not fetched yet,
    # or could not be read.
    # `unreadable` counts the players drawn whose key was refused before the base held it.
    "samples": (
        *_SAMPLE,
        ("dungeon", "VARCHAR"),
        ("keystone_level", "INTEGER"),
        ("class_name", "VARCHAR"),
        ("score", "DOUBLE"),
        ("wanted", "INTEGER"),
        ("held", "INTEGER"),
        ("loaded", "INTEGER"),
        ("unreadable", "INTEGER"),
        ("missing", "VARCHAR"),
    ),
    # `actor_id` is who the player drawn is in the key, NULL where its party holds no one of
    # their name, and for a key the base holds no rows of, which `reference_runs` leaves out.
    "reference_keys": (
        *FIGHT_KEY,
        *_SAMPLE,
        ("player_name", "VARCHAR"),
        ("player_server", "VARCHAR"),
        ("player_region", "VARCHAR"),
        ("score", "DOUBLE"),
        ("drawn", "DATE"),
        ("actor_id", "INTEGER"),
    ),
}
"""The tables `samples.json` fills."""

MEASURE_TABLES: dict[str, tuple[Column, ...]] = {
    # One measure of one key of a character's, `report_code` and `fight_id`, beside one sample.
    # `family` is what it is of: `boss` and `trash`, casts a minute there; `buff` and `debuff`, a
    # share of the time, from 0 to 1; `stat`, a share of the player's own ratings; `key`, a figure
    # of the whole key. `players` counts those the median and the range are over, which for a cast
    # or a buff are those of the sample who have it. `verdict` is the core's, NULL for a `key`.
    # A cast the sample makes and the character does not is at 0: `below` where they cast it
    # elsewhere in that key, `unjudged` where nowhere in it.
    "measures": (
        *FIGHT_KEY,
        *_SAMPLE,
        ("family", "VARCHAR"),
        ("ability_id", "BIGINT"),
        ("measure", "VARCHAR"),
        ("icon", "VARCHAR"),
        ("ours", "DOUBLE"),
        ("their_median", "DOUBLE"),
        ("their_low", "DOUBLE"),
        ("their_high", "DOUBLE"),
        ("players", "INTEGER"),
        ("verdict", "VARCHAR"),
    ),
    # One row for each key beside each sample whose every key was read: `sides` says which
    # player of which key the measures are of, the character's first. Where it does not say who
    # is there today, or there is none, a load measures again.
    "measured": (*FIGHT_KEY, *_SAMPLE, ("sides", "VARCHAR")),
}
"""The tables a character's keys and their samples fill together."""

TABLES: Mapping[str, tuple[Column, ...]] = {
    **KEY_TABLES, **PEOPLE_TABLES, **SAMPLE_TABLES, **MEASURE_TABLES,
}

_KEY_AND_PLAYER = """
               k.*, a.actor_id, a.class_name, a.spec, a.role, a.item_level,
               CASE WHEN held.actor_id IS NOT NULL THEN
                   (SELECT count(*) FROM deaths d
                    WHERE d.report_code = k.report_code AND d.fight_id = k.fight_id
                      AND d.actor_id = held.actor_id)
               END AS own_deaths,
               (SELECT count(*) FROM deaths d
                WHERE d.report_code = k.report_code AND d.fight_id = k.fight_id) AS party_deaths
"""
_ITS_PLAYER = """
        JOIN keys k USING (report_code, fight_id)
        LEFT JOIN players a ON a.report_code = held.report_code AND a.fight_id = held.fight_id
                           AND a.actor_id = held.actor_id
"""

VIEWS = {
    "runs": f"""
        SELECT p.name AS character, p.realm, p.region, p.kind, {_KEY_AND_PLAYER}
        FROM people_keys held
        JOIN people p USING (region, realm, name)
        {_ITS_PLAYER}
    """,
    "reference_runs": f"""
        SELECT held.name AS character, held.realm, held.region, held.kind AS sample,
               held.zone_id AS sample_zone_id, held.spec AS sample_spec, held.player_name,
               held.player_server, held.player_region, held.score, held.drawn, {_KEY_AND_PLAYER}
        FROM reference_keys held
        {_ITS_PLAYER}
    """,
}

NOTES = {
    "keys": "`keystone_time_ms` is the key's official time, what its deaths added included, and "
    "not the dungeon's time limit, which the log does not give",
    "samples": "one row for each sample drawn for a character: `held` counts its players, and "
    "under `wanted` is one that came up short; `loaded` counts those whose key the base holds, "
    "the only ones `reference_runs` has a row for; `missing` says why the board gave "
    "no more, where it is known, and always for one that holds nobody",
    "measures": "one row for each measure of each key of a character, beside each sample: `ours`, "
    "and the median and the range of the sample's players; a key more than one level from its "
    "sample, in another specialisation, or whose sample has under three keys loaded has none, "
    "nor has one whose answers could not be read again, nor, until the next load, one whose "
    "measuring was stopped; for a cast, `ours` at 0 is one the sample "
    "makes and the character did not make there: `below` where they made it elsewhere in that "
    "key, `unjudged` where nowhere in it, since the log does not say whether they had it; "
    "`report_code` and `fight_id` name the character's key",
    "measured": "one row for each key of a character beside each sample that was measured whole: "
    "`sides` names each key read, with its player's `actor_id`, the character's first; one that "
    "has rows in `measures` and none here was measured without a key that could not be read, and "
    "the next load tries it again",
    "loaded_from": "one row for each key: `stamp` tells the stored answers its rows were read "
    "from, so that the next load knows a key whose answers changed since",
    "runs": "one row for each key of each character followed: the key, who they were in it, "
    "and the deaths, their own and the party's; a key that is not loaded has no row here, and is "
    "in `people_keys` alone; `actor_id` and `own_deaths` are NULL where the party holds no one of "
    "their name",
    "reference_runs": "one row for each player of each sample drawn for a character: the key of "
    "theirs the sample holds, who they were in it, and the deaths, their own and the party's; "
    "a player whose key is not loaded has no row here, so a median over a sample is read against "
    "`loaded`, in `samples`; "
    "`sample` is `level`, the players nearest the character's score in their region, or `best`, "
    "the first of the world's board, and `sample_zone_id` the season it was drawn in",
}


def make_views(con: Connection, *, temporary: bool = False) -> None:
    create_views(con, VIEWS, temporary=temporary)


def _rebuild(path: Path, found: int) -> str:
    return (
        f"The base of keys at {path} holds schema version {found}, and this wowperf reads version "
        f"{SCHEMA_VERSION}. Delete {path}, then run `wowperf keys load`, which rebuilds it "
        "offline from the raw answers. It is not deleted for you, because it may hold tables of "
        "your own."
    )


def _missing(path: Path) -> str:
    """What makes the base: a load alone, offline, where raw answers are there to fill it."""
    if keys_held(key_files(path.parent / RAW)):
        makes = "`wowperf keys load` fills one from the raw answers beside it, offline"
    else:
        makes = "`wowperf keys add <character-url>` makes one"
    return f"There is no base of keys at {path}: {makes}"


KEYS = Blueprint(
    called="base of keys",
    maker="`wowperf keys`",
    versions="keys_schema",
    version=SCHEMA_VERSION,
    tables=lambda: TABLES,
    declared=lambda: (TABLES, VIEWS),
    make_views=make_views,
    outdated=_rebuild,
    missing=_missing,
    writing="wowperf keys load",
)


def open_base(database: Path) -> Connection:
    """The base open to write, made where it is missing (`opening.open_base`)."""
    return opening.open_base(database, KEYS)


def open_question(database: Path) -> Connection:
    """The base open to read alone, with this code's views (`opening.open_question`)."""
    return opening.open_question(database, KEYS)


def relations(con: Connection) -> tuple[Relation, ...]:
    """Every table of the base, then its views, by name (`question.relations`)."""
    return question.relations(con, NOTES, TABLES)

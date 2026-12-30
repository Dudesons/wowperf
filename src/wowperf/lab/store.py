# ABOUTME: The raid lab's DuckDB schema, and the loader that fills it from the raw store.
# ABOUTME: Rows keep what ingestion drops; beside them, the core's judgements of each pull.

import hashlib
import re
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, NamedTuple

import duckdb

from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.ingest import IngestError, build_player_auras
from wowperf.adapters.wcl.loadouts import build_loadouts, build_talents
from wowperf.adapters.wcl.queries import (
    CASTS_QUERY,
    DAMAGE_DONE_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DEATHS_QUERY,
    ENEMY_CASTS_QUERY,
    ENEMY_DEATHS_QUERY,
    ENEMY_DEBUFFS_QUERY,
    HEALING_QUERY,
    INTERRUPTS_QUERY,
    PLAYER_BUFFS_QUERY,
    RESURRECTS_QUERY,
)
from wowperf.adapters.wcl.repository import read_ability_dictionary, read_report
from wowperf.lab import mechanics
from wowperf.lab.bands import (
    ENEMY_BUFF_VERSION,
    UPKEEP_VERSION,
    pair_buffs,
    pair_enemy_buffs,
    pair_enemy_debuffs,
)
from wowperf.lab.board import (
    Draws,
    KillFacts,
    first_kills,
    kill_facts,
    partition_names,
    read_draws,
)
from wowperf.lab.cheat_deaths import load_cheat_deaths, read_triggers
from wowperf.lab.database import (
    EVENT_KEY,
    PULL_KEY,
    Column,
    Connection,
    Row,
    create_macros,
    create_missing_tables,
    create_tables,
    create_views,
    holds,
    insert,
)
from wowperf.lab.enemy_places import read_places
from wowperf.lab.judge import Catalogue, judge_pull, load_catalogue
from wowperf.lab.listed_cooldowns import project_cooldowns_view
from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.provision import PROFILES, fetch_pull
from wowperf.lab.pull import PullStreams
from wowperf.lab.questions import MACROS, QUESTION_VIEWS
from wowperf.lab.raw_store import (
    MalformedAnswer,
    NotInRawStore,
    RawStore,
    ReplaySource,
    Side,
)
from wowperf.lab.views import VIEWS

# Declared, never inferred: inference typed some ids HUGEINT in the spike (design
# section 10). Timestamps are milliseconds, as the log gives them, and stay so.
TABLES: dict[str, tuple[Column, ...]] = {
    "fights": (
        *PULL_KEY,
        ("side", "VARCHAR"),
        ("encounter_id", "INTEGER"),
        ("boss_name", "VARCHAR"),
        ("difficulty", "INTEGER"),
        ("size", "INTEGER"),
        ("kill", "BOOLEAN"),
        ("fight_percentage", "DOUBLE"),
        ("boss_percentage", "DOUBLE"),
        ("last_phase", "INTEGER"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
        ("report_start_ms", "BIGINT"),
        ("wcl_partition", "INTEGER"),
        ("partition_source", "VARCHAR"),
        # The wipe-call rule the pull's deaths were read under (`lab/wipe_calls.py`),
        # NULL for a boss whose file holds no `[wipe_call]`: the page states the rule applied,
        # not one edited in the data file since.
        ("wipe_call_suicide", "VARCHAR"),
        ("wipe_call_lead_ms", "BIGINT"),
    ),
    "players": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("name", "VARCHAR"),
        ("server", "VARCHAR"),
        ("class_name", "VARCHAR"),
        ("spec", "VARCHAR"),
        ("item_level", "INTEGER"),
        ("role", "VARCHAR"),
    ),
    "abilities": (
        ("report_code", "VARCHAR"),
        ("ability_id", "BIGINT"),
        ("name", "VARCHAR"),
        ("icon", "VARCHAR"),
    ),
    "casts": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("hit_points", "BIGINT"),
        ("max_hit_points", "BIGINT"),
        ("resource_actor", "INTEGER"),
        ("x", "INTEGER"),
        ("y", "INTEGER"),
    ),
    "enemy_casts": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("target_id", "INTEGER"),
        ("ability_id", "BIGINT"),
    ),
    "deaths": (
        *EVENT_KEY,
        ("target_id", "INTEGER"),
        ("killer_id", "INTEGER"),
        ("killer_instance", "INTEGER"),
        ("killing_ability_id", "BIGINT"),
    ),
    "damage_taken": (
        *EVENT_KEY,
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("target_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("amount", "BIGINT"),
        ("unmitigated_amount", "BIGINT"),
        ("absorbed", "BIGINT"),
        ("mitigated", "BIGINT"),
        ("overkill", "BIGINT"),
        ("hit_type", "INTEGER"),
        ("tick", "BOOLEAN"),
        ("is_aoe", "BOOLEAN"),
        ("buffs", "VARCHAR"),
        ("resource_actor", "INTEGER"),
        ("hit_points", "BIGINT"),
        ("max_hit_points", "BIGINT"),
        ("x", "INTEGER"),
        ("y", "INTEGER"),
    ),
    "interrupts": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("interrupted_ability_id", "BIGINT"),
    ),
    "resurrections": (
        *EVENT_KEY,
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("ability_id", "BIGINT"),
    ),
    # Not a pull's healing. Only what landed on a dying player in the run-up to each
    # of their deaths: the core fetches the stream scoped to that player, over the
    # windows `healing_windows` cuts. A pull without deaths has no rows here.
    # `seq` counts through those windows one after another, player by player, so
    # it is not time order across them: order by `(ts, seq)`.
    "healing": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("amount", "BIGINT"),
        ("soaked_ability_id", "BIGINT"),
        ("attacker_id", "INTEGER"),
    ),
    "auras": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("name", "VARCHAR"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
    ),
    # One row per finding the core returns for the pull, in its order. Evidence and
    # facts are kept as JSON text: SQL reads them with `CAST(evidence AS JSON)`.
    "findings": (
        *PULL_KEY,
        ("seq", "INTEGER"),
        ("finding_id", "VARCHAR"),
        ("title", "VARCHAR"),
        ("detail", "VARCHAR"),
        ("confidence", "VARCHAR"),
        ("seconds_lost", "DOUBLE"),
        ("evidence", "VARCHAR"),
        ("facts", "VARCHAR"),
        ("pull_index", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("ability_name", "VARCHAR"),
        ("quantifier", "VARCHAR"),
        ("player_slug", "VARCHAR"),
    ),
    # Every roster death, with how it happened: the core's kind
    # (`domain/analysis/death_kinds.py`), refined into a fall on a boss whose `[wipe_call]`
    # reads falls (`lab/falls.py`). `before_loss` is the cut the night page counts up
    # to; every death is kept. `loss_reason` is set on the death the pull is lost at:
    # `fourth_death`, or `wipe_call` where the call came first, and that death is then
    # not counted. `took_ms` and `hits` are the core's `last_of_life`: over how long the last of
    # the life went and in how many hits, NULL on a death it does not time and on every death
    # after the loss.
    "death_kinds": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("ts", "BIGINT"),
        ("death_order", "INTEGER"),
        ("before_loss", "BOOLEAN"),
        ("is_loss", "BOOLEAN"),
        ("kind", "VARCHAR"),
        ("max_hit_points", "BIGINT"),
        ("killing_hit", "BIGINT"),
        ("window_damage", "BIGINT"),
        ("took_ms", "BIGINT"),
        ("hits", "INTEGER"),
        ("killing_ability_id", "BIGINT"),
        ("loss_reason", "VARCHAR"),
    ),
    # At each roster death, every saving tool in the death card's seven states.
    # `grp` is own, consumable or external; a death is (pull, actor_id, ts).
    "death_defensives": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("ts", "BIGINT"),
        ("grp", "VARCHAR"),
        ("owner_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("name", "VARCHAR"),
        ("state", "VARCHAR"),
        ("seconds", "DOUBLE"),
    ),
    # At each roster death of a pull of ours, every other healer, as the core reads them
    # (`domain/analysis/healer_side.py`): `died_ts` where they were dead at it, their casts of
    # the run-up counted by where each was aimed, the last one at the dying player, and how many
    # group healing cooldowns their specialisation lists. A death is (pull, actor_id, ts), as in
    # `death_defensives`, and every `_ts` is in the log's own milliseconds, as `ts` is.
    "death_healers": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("ts", "BIGINT"),
        ("healer_id", "INTEGER"),
        ("died_ts", "BIGINT"),
        ("at_player", "INTEGER"),
        ("at_self", "INTEGER"),
        ("at_other_players", "INTEGER"),
        ("at_non_players", "INTEGER"),
        ("untargeted", "INTEGER"),
        ("last_at_player_ts", "BIGINT"),
        ("listed", "INTEGER"),
    ),
    # Where each of those healers' group healing cooldowns stood as the run-up opened. A table
    # of its own, since one healer has several: one row per death, healer and cooldown read.
    # `state` is the core's `Reading`, and `press_ts` the press it rests on, where there is one.
    # A cooldown never pressed in the pull has no row, and `listed` counts it.
    "death_healer_cooldowns": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("ts", "BIGINT"),
        ("healer_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("name", "VARCHAR"),
        ("cooldown_seconds", "DOUBLE"),
        ("state", "VARCHAR"),
        ("press_ts", "BIGINT"),
    ),
    # A pull cut into the phases its log names (`lab/reach.py`, by the core's `phase_at`
    # rule), report-relative as `ts` is. A boss whose log names no phase has no row; a
    # transition naming an id the encounter's list lacks has a row with no name.
    "phase_windows": (
        *PULL_KEY,
        ("seq", "INTEGER"),
        ("phase_id", "INTEGER"),
        ("name", "VARCHAR"),
        ("is_intermission", "BOOLEAN"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
    ),
    # How far each pull got (`lab/reach.py`): lost, reset or kill, the moment reached in ms
    # from the pull's start, and the phase it was in then, with how long it had been open.
    "pull_reach": (
        *PULL_KEY,
        ("outcome", "VARCHAR"),
        ("reach_ms", "BIGINT"),
        ("phase_id", "INTEGER"),
        ("phase_name", "VARCHAR"),
        ("since_phase_ms", "BIGINT"),
    ),
    # The report's actors, copied onto each of its pulls so that a pull's rows are deleted
    # and replaced together. `actor_type` is the log's `type`: Player, Pet or NPC; an NPC's
    # `sub_type` reads Boss, NPC or Unknown; a pet names its owner.
    "actors": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("game_id", "BIGINT"),
        ("name", "VARCHAR"),
        ("actor_type", "VARCHAR"),
        ("sub_type", "VARCHAR"),
        ("pet_owner", "INTEGER"),
    ),
    # Every hit our side dealt. A row whose `subtracts` is true is a second attribution of
    # damage another row already counts: its source is the supporting player, `support_id`
    # the actor supported (wcl-api skill, "What the damage-done stream sums to").
    "damage_done": (
        *EVENT_KEY,
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("amount", "BIGINT"),
        ("absorbed", "BIGINT"),
        ("overkill", "BIGINT"),
        ("mitigated", "BIGINT"),
        ("unmitigated_amount", "BIGINT"),
        ("hit_type", "INTEGER"),
        ("tick", "BOOLEAN"),
        ("is_aoe", "BOOLEAN"),
        ("support_id", "INTEGER"),
        ("subtracts", "BOOLEAN"),
    ),
    "enemy_deaths": (
        *EVENT_KEY,
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("killer_id", "INTEGER"),
        ("killing_ability_id", "BIGINT"),
        ("ability_id", "BIGINT"),
    ),
    # Each add's life in its pull (`lab/adds.py`), in ms from the pull's start as `reach_ms`
    # is: first seen, dead (NULL where the log shows no death), its wave among the arrivals
    # of its type, and where it stood at the pull's loss, or its end on a kill or a reset.
    "add_lives": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("game_id", "BIGINT"),
        ("instance", "INTEGER"),
        ("arrival_ms", "BIGINT"),
        ("death_ms", "BIGINT"),
        ("wave", "INTEGER"),
        ("state_at_loss", "VARCHAR"),
    ),
    # Another guild's kill as the board named it (`lab/board.py`), with the facts of the
    # earliest draw naming it: its guild is an id, never a name. Rebuilt by every load from
    # the draws the raw store keeps; a pull of ours never has one.
    "reference_kills": (
        *PULL_KEY,
        ("encounter_id", "INTEGER"),
        ("difficulty", "INTEGER"),
        ("wcl_partition", "INTEGER"),
        ("bracket", "INTEGER"),
        ("guild_id", "BIGINT"),
        ("board_item_level", "DOUBLE"),
        ("duration_ms", "BIGINT"),
        ("deaths", "INTEGER"),
        ("kill_start_ms", "BIGINT"),
        ("first_drawn_at", "VARCHAR"),
    ),
    # Each guild's oldest kill on the stored board pages, by boss, difficulty, partition and
    # raid size, and each partition's name as the latest draw's zone gives it (design
    # `2026-12-21-lab-references-later-kills-design.md` section 5): a guild is an id, never a
    # name. Rebuilt whole from the draws by every load of another guild's report; no pull has
    # a row.
    "guild_first_kills": (
        ("encounter_id", "INTEGER"),
        ("difficulty", "INTEGER"),
        ("wcl_partition", "INTEGER"),
        ("size", "INTEGER"),
        ("guild_id", "BIGINT"),
        ("kill_start_ms", "BIGINT"),
    ),
    "partitions": (
        ("encounter_id", "INTEGER"),
        ("wcl_partition", "INTEGER"),
        ("name", "VARCHAR"),
    ),
    # Which mechanic read each pull of ours, and at which version of it (design
    # `2026-12-22-lab-any-boss-design.md` section 5.1). A pull a mechanic with tables of
    # its own should have read and has no row for was not read, and its page says so.
    "mechanic_pulls": (
        *PULL_KEY,
        ("mechanic", "VARCHAR"),
        ("version", "INTEGER"),
    ),
    # Each unbroken stretch a debuff sat on one copy of one kind of enemy (`lab/bands.py`), in
    # the log's own milliseconds, as `ts` is. `owner_id` is who put it there, a pet's being its
    # owner's; an enemy's debuff on itself or on another enemy is here too, so a reader of ours
    # joins `players`. The enemy is its game id and its copy, never an actor id: one enemy can
    # be logged under two (`wowperf.domain.debuffs`).
    "enemy_debuff_bands": (
        *PULL_KEY,
        ("owner_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("target_game_id", "BIGINT"),
        ("target_instance", "INTEGER"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
    ),
    # Each unbroken stretch a buff sat on one actor of our side, in the log's own
    # milliseconds. `source_id` is who gave it, as the log names them: a pet stays the pet, and
    # the `actors` table names its owner. `target_id` is who held it.
    "buff_bands": (
        *PULL_KEY,
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
    ),
    # One row per pull whose two streams were read, with the version of the pairing and what
    # did not pair (`PairingTally`, `BuffTally`). A pull with no row here was not read for
    # them, its streams not in the raw store or its rows loaded before these tables existed,
    # so its having no band says nothing of what was kept up: every reader of the bands joins
    # this table first.
    "upkeep_pulls": (
        *PULL_KEY,
        ("version", "INTEGER"),
        ("debuff_orphans", "INTEGER"),
        ("debuff_closed_at_end", "INTEGER"),
        ("debuff_unresolved", "INTEGER"),
        ("buff_from_before", "INTEGER"),
        ("buff_orphans", "INTEGER"),
        ("buff_closed_at_end", "INTEGER"),
    ),
    # The enemies' casts again, from the request that places them, a row for each of
    # `enemy_casts`. `x`, `y` and `facing` are the caster's where `resource_actor` is 1 and the
    # target's where it is 2, so a reader asks the view `caster_places` instead. The start of a
    # cast has none. A pull with rows in `enemy_casts` and none here was never asked for them.
    "enemy_cast_positions": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("target_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("resource_actor", "INTEGER"),
        ("x", "INTEGER"),
        ("y", "INTEGER"),
        ("facing", "INTEGER"),
    ),
    # Where each copy of an enemy we hit stood, a reading every fifth of a second at most
    # (`lab/enemy_places.py`), in the log's milliseconds and hundredths of a yard. A pull with
    # rows in `damage_done` and none here holds its hits without their places.
    "enemy_positions": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("instance", "INTEGER"),
        ("ts", "BIGINT"),
        ("x", "INTEGER"),
        ("y", "INTEGER"),
    ),
    # Which copy of an enemy held which buff, given by whom, from when to when, in the log's
    # milliseconds (`lab/bands.py`, `pair_enemy_buffs`).
    "enemy_buff_bands": (
        *PULL_KEY,
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
    ),
    # One row per pull asked for the buffs on its enemies, with the version of the pairing and
    # what did not pair. A pull with none was never asked, so its having no band says nothing:
    # every reader of the bands joins this table first.
    "enemy_buff_pulls": (
        *PULL_KEY,
        ("version", "INTEGER"),
        ("from_before", "INTEGER"),
        ("orphans", "INTEGER"),
        ("closed_at_end", "INTEGER"),
    ),
    # Each time a talent kept its player alive by itself (`lab/cheat_deaths.py`), in the log's
    # own milliseconds. `spell_id` is the talent's in `data/lab/cheat_deaths.toml`, never the id
    # the log shows as it triggers. `effect_end_ms` is NULL where the log shows no effect.
    "cheat_deaths": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("spell_id", "BIGINT"),
        ("at_ms", "BIGINT"),
        ("effect_end_ms", "BIGINT"),
    ),
    # One row per pull the table above was read for. A pull with none was not, so its having no
    # trigger says nothing: every reader of them joins this table first. The kills of other
    # guilds are never asked.
    "cheat_death_pulls": PULL_KEY,
    # Every talent each player had in the pull. `entry_id` is the game's TraitNodeEntry id. A
    # player of a pull read (`detail_pulls`) who has no row here is one the log gives no talent of.
    "player_talents": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("entry_id", "BIGINT"),
        ("node_id", "BIGINT"),
        ("rank", "INTEGER"),
    ),
    # The four ratings a player chooses between, never percentages. A player of a pull read who has
    # no row here had one that moved during the pull, or a block that could not be read.
    "player_stats": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("crit", "INTEGER"),
        ("haste", "INTEGER"),
        ("mastery", "INTEGER"),
        ("versatility", "INTEGER"),
    ),
    # One row per pull the two tables above were read for, ours and another guild's: every reader
    # of them joins this table first.
    "detail_pulls": PULL_KEY,
}
"""The base's tables. Each mechanic declares its own; `declared_tables` joins them."""

BOARD_TABLES = ("guild_first_kills", "partitions")
"""The tables a load rebuilds whole from the stored draws, rather than pull by pull."""

UPKEEP_TABLES = ("enemy_debuff_bands", "buff_bands", "upkeep_pulls")
"""The tables filled from a pull's debuffs on enemies and its buffs, or left without a row
for a pull whose raw store lacks either stream."""


CHEAT_DEATH_TABLES = ("cheat_deaths", "cheat_death_pulls")
"""The tables filled from the players' debuffs of the cheat deaths, or left without a row for a
pull whose raw store lacks them, the players' details or the buffs."""

DETAIL_TABLES = ("player_talents", "player_stats", "detail_pulls")
"""The tables filled from the players' details, or left without a row for a pull whose raw store
lacks them."""


def declared_tables() -> dict[str, tuple[Column, ...]]:
    """Every table of the lab: the base's, then each mechanic's."""
    declared = dict(TABLES)
    for mechanic in mechanics.MECHANICS:
        declared.update(mechanic.tables)
    return declared


def pull_tables() -> tuple[str, ...]:
    """The tables whose rows belong to one pull, and are deleted and replaced with it."""
    return tuple(
        table for table in declared_tables() if table not in ("abilities", *BOARD_TABLES)
    )


POSITIONS_VIEW = """
SELECT report_code, fight_id, source_id AS actor_id, ts, x, y, 'cast' AS source
FROM casts
WHERE resource_actor = 1 AND x IS NOT NULL AND y IS NOT NULL
UNION ALL
SELECT report_code, fight_id, target_id AS actor_id, ts, x, y, 'hit' AS source
FROM damage_taken
WHERE resource_actor = 2 AND x IS NOT NULL AND y IS NOT NULL
"""
POSITIONS_NOTE = (
    "Where a player stood, in hundredths of a yard: a cast places its caster on rows whose "
    "resourceActor is 1, a hit places its victim on rows whose resourceActor is 2 "
    '(`.claude/skills/wcl-api/SKILL.md`, "Positions, and what the resource flag adds"). '
    "`falls.positions_of` reads the same rule in Python; `tests/lab/test_falls.py` holds the two "
    "equal."
)
SCHEMA_VERSION = 12
"""Raised whenever a table of the base changes shape, and whenever the rule of a judgement
stored at load changes with the columns unmoved: the findings, the defensives and the healers
at each death hold no version of the rule that wrote them, so rows of two rules would stand
side by side without a word. The length a raid boss gives cooldowns back at
(`data/season.toml`) is part of that rule: a change of it raises this too. A database of
another version is refused, not migrated: the raw store keeps every response, so
`lab load --all` rebuilds it and spends nothing. The exception is a pull fetched before a
request the base now makes existed: one lacking the debuffs on enemies or the buffs is loaded
without its bands and named in `LoadSummary.without_upkeep`, one lacking the places of the
enemies' casters is loaded without them and named in `LoadSummary.without_enemy_places`, one
of ours lacking what the cheat deaths are read from is loaded without them and named in
`LoadSummary.without_cheat_deaths`, one lacking the players' details is loaded without their
talents and stats and named in `LoadSummary.without_details`, one lacking any other answer is
named incomplete, and the
next `lab provision`, or `lab references` for a kill it draws, fetches what it lacks.
Version 1 is slice 1's, which recorded no version. Version 3 added each death's loss
reason and the wipe-call rule each pull was read under. Version 4 added each pull's phase
windows and how far it got. Version 5 added the report's actors, the hits we dealt, the
enemies' deaths and each add's life. Version 6 added the kills of other guilds a board
draw named. Version 7 added each guild's oldest kill on the board and each partition's
name. Version 8 added the eggs' tables, before a mechanic had a version of its own
(`mechanics/base.py`): a mechanic's tables no longer raise this one. A table that is accurate
while empty raises no version either: `connect()` adds it, so a file of the same version may
lack it until it is next opened. The three tables of `UPKEEP_TABLES` were added in that way,
without raising it from 8. Version 9 added to each death over how long the last of its life went
and in how many hits, and the other healers at it. `enemy_cast_positions` was added in that way
too, without raising it from 9, and the three tables of what `lab enemies` fetches,
`enemy_positions`, `enemy_buff_bands` and `enemy_buff_pulls`, without raising it from 11, and
`player_stats` and `detail_pulls`: a pull with no row in the second is one no page counts as read.
Version 10 changed no table: a player is dead until their first
cast later than `DEATH_ECHO_MS` after the death, and a cooldown a raid boss gives back between
two pulls is judged from the pull's first second
(`docs/plans/2026-12-28-dead-and-ready-on-a-boss-design.md`). Version 11 judges three abilities
under the ids their specialisation casts, and added the tables of `CHEAT_DEATH_TABLES` and
`player_talents`
(`docs/plans/2026-12-29-lab-cheat-deaths-design.md`): a trigger is read at load under
`data/lab/cheat_deaths.toml`, so a change of an id there that asks no pull again raises this
too. Version 12 changed no table: a player's own externals are judged at their death, and an
external never pressed is judged where its talent was taken
(`docs/plans/2026-12-30-own-externals-design.md`)."""


class StoreError(Exception):
    """The database refused to open or to load. Carries DuckDB's own message."""


class SchemaOutdated(StoreError):
    """The database was made under another schema version than this code reads."""


class DatabaseUnavailable(StoreError):
    """The database file could not be opened, so nothing was read from it or written to it."""


class Unread(NamedTuple):
    """A pull loaded without a mechanic that reads its boss, and why."""

    fight_id: int
    mechanic: str
    reason: str


class LoadSummary(NamedTuple):
    """The pulls loaded, those left out with why, those loaded without a mechanic, and the
    mechanics whose tables the load replaced, so that every other report's pulls are to be
    read again. `malformed` repeats the reasons, among those of `incomplete`, that name a file
    to delete, one for each pull it left out. `without_upkeep` names the pulls loaded without
    their buffs and their debuffs on enemies, the raw store not holding both streams.
    `without_enemy_places` names those loaded without the places of the enemies' casters,
    `without_cheat_deaths` those of ours loaded without their cheat deaths, and
    `without_details` those loaded without their players' talents and stats."""

    loaded: tuple[int, ...]
    incomplete: tuple[tuple[int, str], ...]
    unread: tuple[Unread, ...] = ()
    replaced: tuple[str, ...] = ()
    malformed: tuple[str, ...] = ()
    without_upkeep: tuple[int, ...] = ()
    without_enemy_places: tuple[int, ...] = ()
    without_cheat_deaths: tuple[int, ...] = ()
    without_details: tuple[int, ...] = ()


# The log leaves an instance out when it is the first copy, and the core reads a
# missing one as 0 (`.claude/skills/wcl-api/SKILL.md`, "Event streams `ingest.py`
# reads"). Stored as 0, so that a join on (actor, instance) finds the first copy.
# Every other absent field stays NULL: absent is not zero.
def _cast_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "source_id": event.get("sourceID"),
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance") or 0,
        "ability_id": event.get("abilityGameID"),
        "hit_points": event.get("hitPoints"),
        "max_hit_points": event.get("maxHitPoints"),
        "resource_actor": event.get("resourceActor"),
        "x": event.get("x"),
        "y": event.get("y"),
    }


def _enemy_cast_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "source_id": event.get("sourceID"),
        "source_instance": event.get("sourceInstance") or 0,
        "target_id": event.get("targetID"),
        "ability_id": event.get("abilityGameID"),
    }


def _enemy_place_row(event: Row) -> Row:
    return {
        **_enemy_cast_row(event),
        "resource_actor": event.get("resourceActor"),
        "x": event.get("x"),
        "y": event.get("y"),
        "facing": event.get("facing"),
    }


def _death_row(event: Row) -> Row:
    return {
        "target_id": event.get("targetID"),
        "killer_id": event.get("killerID"),
        "killer_instance": event.get("killerInstance") or 0,
        "killing_ability_id": event.get("killingAbilityGameID"),
    }


def _damage_row(event: Row) -> Row:
    return {
        "source_id": event.get("sourceID"),
        "source_instance": event.get("sourceInstance") or 0,
        "target_id": event.get("targetID"),
        "ability_id": event.get("abilityGameID"),
        "amount": event.get("amount"),
        "unmitigated_amount": event.get("unmitigatedAmount"),
        "absorbed": event.get("absorbed"),
        "mitigated": event.get("mitigated"),
        "overkill": event.get("overkill"),
        "hit_type": event.get("hitType"),
        "tick": event.get("tick"),
        "is_aoe": event.get("isAoE"),
        "buffs": event.get("buffs"),
        "resource_actor": event.get("resourceActor"),
        "hit_points": event.get("hitPoints"),
        "max_hit_points": event.get("maxHitPoints"),
        "x": event.get("x"),
        "y": event.get("y"),
    }


def _interrupt_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "source_id": event.get("sourceID"),
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance") or 0,
        "ability_id": event.get("abilityGameID"),
        "interrupted_ability_id": event.get("extraAbilityGameID"),
    }


def _resurrection_row(event: Row) -> Row:
    return {
        "source_id": event.get("sourceID"),
        "target_id": event.get("targetID"),
        "ability_id": event.get("abilityGameID"),
    }


def _healing_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "source_id": event.get("sourceID"),
        "target_id": event.get("targetID"),
        "ability_id": event.get("abilityGameID"),
        "amount": event.get("amount"),
        "soaked_ability_id": event.get("extraAbilityGameID"),
        "attacker_id": event.get("attackerID"),
    }


def _damage_done_row(event: Row) -> Row:
    return {
        "source_id": event.get("sourceID"),
        "source_instance": event.get("sourceInstance") or 0,
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance") or 0,
        "ability_id": event.get("abilityGameID"),
        "amount": event.get("amount"),
        "absorbed": event.get("absorbed"),
        "overkill": event.get("overkill"),
        "mitigated": event.get("mitigated"),
        "unmitigated_amount": event.get("unmitigatedAmount"),
        "hit_type": event.get("hitType"),
        "tick": event.get("tick"),
        "is_aoe": event.get("isAoE"),
        "support_id": event.get("supportID"),
        "subtracts": event.get("subtractsFromSupportedActor"),
    }


def _enemy_death_row(event: Row) -> Row:
    return {
        "source_id": event.get("sourceID"),
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance") or 0,
        "killer_id": event.get("killerID"),
        "killing_ability_id": event.get("killingAbilityGameID"),
        "ability_id": event.get("abilityGameID"),
    }


def _actor_row(actor: Row) -> Row:
    return {
        "actor_id": actor.get("id"),
        "game_id": actor.get("gameID"),
        "name": actor.get("name"),
        "actor_type": actor.get("type"),
        "sub_type": actor.get("subType"),
        "pet_owner": actor.get("petOwner"),
    }


# Which query's events fill which table. Healing is asked for only around deaths,
# so a pull without deaths reads none and is still whole.
EVENT_STREAMS: tuple[tuple[str, str, Callable[[Row], Row]], ...] = (
    ("casts", CASTS_QUERY, _cast_row),
    ("enemy_casts", ENEMY_CASTS_QUERY, _enemy_cast_row),
    ("deaths", DEATHS_QUERY, _death_row),
    ("damage_taken", DAMAGE_TAKEN_POSITIONS_QUERY, _damage_row),
    ("interrupts", INTERRUPTS_QUERY, _interrupt_row),
    ("resurrections", RESURRECTS_QUERY, _resurrection_row),
    ("healing", HEALING_QUERY, _healing_row),
    ("damage_done", DAMAGE_DONE_QUERY, _damage_done_row),
    ("enemy_deaths", ENEMY_DEATHS_QUERY, _enemy_death_row),
)


def _schema_version(con: Connection) -> int | None:
    """The version the database was made under, or None for a new database."""
    tables = {
        name
        for (name,) in con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'main' AND table_type = 'BASE TABLE' "
            "AND table_catalog = current_database()"
        ).fetchall()
    }
    if "lab_schema" in tables:
        row = con.execute("SELECT max(version) FROM lab_schema").fetchone()
        return None if row is None or row[0] is None else int(row[0])
    # Slice 1 made its tables and recorded no version.
    return 1 if "fights" in tables else None


def _outdated(path: Path, found: int) -> str:
    return (
        f"The lab database at {path} holds schema version {found}, and this wowperf "
        f"reads version {SCHEMA_VERSION}. Delete {path}, then run `wowperf lab load "
        "--all`, which rebuilds it offline from the raw store, our reports and the kills "
        "of other guilds, and fetches nothing. A pull of ours that it leaves out for "
        "want of an answer needs `wowperf lab provision <report>`, which fetches what is "
        "missing and spends quota. It is not deleted for you, because it may hold tables "
        "of your own."
    )


HELD_ELSEWHERE = ("Cannot open file", "Could not set lock on file")
"""How DuckDB 2.0.1 begins its refusal of a file another process holds, on Windows and on Linux.
On Windows it then names that process only if it still holds the file by the time DuckDB looks,
so its name is no sign to go by. A file that is no database is refused in other words, and is not
worth waiting on."""

WAIT_SECONDS = 60.0
"""How long an opening waits for the file: loading one of our nights holds it some 35 s, and the
slowest question asked of the base took 7 s (measured 2026-12-28 on the owner's machine)."""

RETRY_SECONDS = 0.1

OFFLINE: dict[str, Any] = {
    "autoinstall_known_extensions": False, "autoload_known_extensions": False,
}
"""How a base is opened where a question written elsewhere runs. By default DuckDB answers `FROM
'https://...'` by downloading an extension into the user's home, loading it and making the
request, and a question is to do none of the three."""


def _patiently(database: Path, opened: Callable[[], Connection]) -> Connection:
    """Open the database by `opened`, trying again while another process holds the file, up to
    `WAIT_SECONDS`; DuckDB's own refusal is raised after that, or at once for any other reason."""
    until = time.monotonic() + WAIT_SECONDS
    while True:
        try:
            return opened()
        except duckdb.IOException as error:
            held = database.is_file() and any(said in str(error) for said in HELD_ELSEWHERE)
            if not held or time.monotonic() >= until:
                raise
        time.sleep(RETRY_SECONDS)


def _views() -> dict[str, str]:
    """Each view of the lab that no mechanic declares, in the order they are made."""
    return {
        "positions": POSITIONS_VIEW,
        **VIEWS,
        "listed_cooldowns": project_cooldowns_view(),
        **QUESTION_VIEWS,
    }


def make_views(con: Connection, *, temporary: bool = False) -> None:
    """Every view and macro of the lab, made afresh over tables that are there already: those of a
    base, or those a mirror makes of its files. `temporary` ones are this connection's alone."""
    create_views(con, _views(), temporary=temporary)
    create_macros(con, MACROS, temporary=temporary)
    for mechanic in mechanics.MECHANICS:
        # Tables made by another version of the mechanic are left as they are, for a
        # load to replace: its views may name columns they lack, and no page reads
        # them, since no pull is recorded as read at this version.
        if holds(con, mechanic.tables):
            create_views(con, mechanic.views, temporary=temporary)


_LEFT_OUT = re.compile(r"EXCLUDE \(([^)]*)\)")
"""The columns a view leaves out, as DuckDB writes the view back."""


def _settled(sql: str) -> str:
    """A view's text with the columns it leaves out in one order. DuckDB keeps them in none: on
    Linux it writes them back otherwise once the file has been read again."""
    return _LEFT_OUT.sub(lambda found: " ".join(sorted(found[1].split(", "))), sql)


def _mark(con: Connection) -> str:
    """What tells a database this code has nothing to make in: what the code declares, with the
    tables and views the database holds. Both, since a code that leaves no mark, or a hand, may
    have changed the database since.

    The functions it holds are left out: reading them costs more than the rest together, and
    `lab query`, which alone asks them, makes its own."""
    declared = (
        declared_tables(), _views(), MACROS, [mechanic.views for mechanic in mechanics.MECHANICS]
    )
    held = con.execute(
        "SELECT table_name, sql FROM duckdb_tables() WHERE NOT internal UNION ALL "
        "SELECT view_name, sql FROM duckdb_views() WHERE NOT internal ORDER BY ALL"
    ).fetchall()
    settled = [(name, _settled(sql)) for name, sql in held]
    return hashlib.sha256(repr((declared, settled)).encode("utf-8")).hexdigest()


def _marked(con: Connection) -> str | None:
    """The mark the last code to make this database's tables and views left in it."""
    row = con.execute(
        "SELECT comment FROM duckdb_tables() WHERE table_name = 'lab_schema' AND NOT internal"
    ).fetchone()
    return None if row is None else row[0]


def connect(path: Path) -> Connection:
    """Open the lab database, creating its tables and views where they are missing or are not
    those of this code (`_mark`).

    A database made under another schema version is refused with how to rebuild
    it. It is never deleted here: the owner may keep tables of his own in it. Nor is
    a mechanic's table replaced here: only a load does that (`_replace_outdated`).
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    try:
        # One transaction for the whole setup: each statement left to commit alone waits for the
        # disk, some fifty times, and a setup cut short would leave a database made in part.
        con.execute("BEGIN TRANSACTION")
        found = _schema_version(con)
        if found is not None and found != SCHEMA_VERSION:
            raise SchemaOutdated(_outdated(path, found))
        if found is None or _marked(con) != _mark(con):
            create_tables(con, declared_tables())
            if found is None:
                con.execute("CREATE TABLE lab_schema (version INTEGER)")
                con.execute("INSERT INTO lab_schema VALUES (?)", [SCHEMA_VERSION])
            make_views(con)
            con.execute(f"COMMENT ON TABLE lab_schema IS '{_mark(con)}'")
        con.execute("COMMIT")
    except BaseException:
        # An open connection holds the file's lock: one left behind by a failed
        # setup would lock every other process out for as long as it lived.
        con.close()
        raise
    return con


def _reference_row(facts: KillFacts) -> Row:
    return {
        "report_code": facts.report_code,
        "fight_id": facts.fight_id,
        "encounter_id": facts.encounter_id,
        "difficulty": facts.difficulty,
        "wcl_partition": facts.partition,
        "bracket": facts.bracket,
        "guild_id": facts.guild_id,
        "board_item_level": facts.item_level,
        "duration_ms": facts.duration_ms,
        "deaths": facts.deaths,
        "kill_start_ms": facts.kill_start_ms,
        "first_drawn_at": facts.first_drawn_at,
    }


def _upkeep_rows(pull: PullStreams, key: Row) -> dict[str, list[Row]]:
    """The pull's bands and the one row of their tallies, or no row in any of the three
    tables for a pull whose streams the raw store does not hold."""
    if pull.upkeep is None:
        return {table: [] for table in UPKEEP_TABLES}
    encounter = pull.loaded.encounter
    debuffs, unpaired = pair_enemy_debuffs(
        pull.upkeep[ENEMY_DEBUFFS_QUERY], pull.actors, encounter.end_ms
    )
    buffs, tally = pair_buffs(
        pull.upkeep[PLAYER_BUFFS_QUERY], encounter.start_ms, encounter.end_ms
    )
    return {
        "enemy_debuff_bands": [{**key, **band.model_dump()} for band in debuffs],
        "buff_bands": [{**key, **band._asdict()} for band in buffs],
        "upkeep_pulls": [
            {
                **key,
                "version": UPKEEP_VERSION,
                "debuff_orphans": unpaired.orphan_removes,
                "debuff_closed_at_end": unpaired.closed_at_end,
                "debuff_unresolved": unpaired.unresolved_targets,
                "buff_from_before": tally.from_before,
                "buff_orphans": tally.orphan_removes,
                "buff_closed_at_end": tally.closed_at_end,
            }
        ],
    }


def _enemy_buff_rows(pull: PullStreams, key: Row) -> dict[str, list[Row]]:
    """The bands of the buffs on the enemies and the one row that says the pull was asked for
    them; none of either when it was not."""
    if pull.enemy_buffs is None:
        return {"enemy_buff_bands": [], "enemy_buff_pulls": []}
    encounter = pull.loaded.encounter
    bands, tally = pair_enemy_buffs(pull.enemy_buffs, encounter.start_ms, encounter.end_ms)
    return {
        "enemy_buff_bands": [{**key, **band._asdict()} for band in bands],
        "enemy_buff_pulls": [
            {
                **key,
                "version": ENEMY_BUFF_VERSION,
                "from_before": tally.from_before,
                "orphans": tally.orphan_removes,
                "closed_at_end": tally.closed_at_end,
            }
        ],
    }


def _cheat_death_rows(pull: PullStreams, key: Row) -> dict[str, list[Row]]:
    """The rows of `CHEAT_DEATH_TABLES` for one pull: each trigger, and the one row that says the
    pull was read for them; none of either when it was not."""
    if pull.cheat_deaths is None or pull.upkeep is None:
        return {table: [] for table in CHEAT_DEATH_TABLES}
    encounter = pull.loaded.encounter
    triggers = read_triggers(
        load_cheat_deaths(), pull.cheat_deaths, pull.upkeep[PLAYER_BUFFS_QUERY],
        encounter.start_ms, encounter.end_ms,
    )
    return {
        "cheat_deaths": [{**key, **trigger._asdict()} for trigger in triggers],
        "cheat_death_pulls": [key],
    }


def _detail_rows(pull: PullStreams, key: Row) -> dict[str, list[Row]]:
    """The rows of `DETAIL_TABLES` for one pull: each player's talents and ratings, and the one
    row that says the pull was read for them; none of any when it was not."""
    if pull.details is None:
        return {table: [] for table in DETAIL_TABLES}
    return {
        "player_talents": [
            {**key, "actor_id": actor_id, **talent._asdict()}
            for actor_id, taken in build_talents(pull.details).items()
            for talent in taken
        ],
        "player_stats": [
            {**key, "actor_id": actor_id, "crit": stats.crit, "haste": stats.haste,
             "mastery": stats.mastery, "versatility": stats.versatility}
            for actor_id, loadout in build_loadouts(pull.details).items()
            if (stats := loadout.stats) is not None
        ],
        "detail_pulls": [key],
    }


class _PullRead(NamedTuple):
    """One pull's rows by table, why each mechanic that did not read it could not, and whether
    each stream it is whole without was read: its buffs with its debuffs on enemies, the
    places of its enemies' casters, its cheat deaths, true too where they are not asked, and its
    players' details."""

    rows: dict[str, list[Row]]
    unanswered: dict[str, str]
    upkept: bool
    placed: bool
    cheated: bool
    detailed: bool


def _pull_rows(
    side: Side,
    source: ReplaySource,
    report: dict[str, Any],
    report_code: str,
    fight_id: int,
    catalogue: Catalogue,
    named: dict[tuple[str, int], KillFacts],
) -> _PullRead:
    pull = fetch_pull(source, report_code, fight_id, PROFILES[side], rules=catalogue.bosses)
    loaded = pull.loaded
    encounter = loaded.encounter
    key: Row = {"report_code": report_code, "fight_id": fight_id}
    rule = catalogue.bosses.wipe_call_for(encounter.encounter_id)
    actors = (report.get("masterData") or {}).get("actors") or []
    servers = {int(actor["id"]): actor.get("server") for actor in actors}

    rows: dict[str, list[Row]] = {
        "fights": [
            {
                **key,
                "side": side,
                "encounter_id": encounter.encounter_id,
                "boss_name": encounter.boss_name,
                "difficulty": encounter.difficulty,
                "size": encounter.size,
                "kill": encounter.kill,
                "fight_percentage": encounter.fight_percentage,
                "boss_percentage": encounter.boss_percentage,
                "last_phase": encounter.last_phase,
                "start_ms": encounter.start_ms,
                "end_ms": encounter.end_ms,
                "report_start_ms": report.get("startTime"),
                # Kept only when the report's own rankings row gave it. On a wipe
                # the core falls back to data/season.toml, whose value the lab
                # design records as stale (section 6.4), and a known-wrong value
                # would read as a measured one.
                "wcl_partition": (
                    encounter.partition if loaded.partition_source == "report rankings" else None
                ),
                "partition_source": loaded.partition_source,
                "wipe_call_suicide": None if rule is None else rule.suicide.value,
                "wipe_call_lead_ms": None if rule is None else rule.lead_ms,
            }
        ],
        "players": [
            {
                **key,
                "actor_id": player.actor_id,
                "name": player.name,
                "server": servers.get(player.actor_id),
                "class_name": player.class_name,
                # The core reads a spec or item level the log does not give as ""
                # and 0; stored, those would read as values.
                "spec": player.spec or None,
                "item_level": player.item_level or None,
                # Read off the spec: an unknown spec has no role, not "damage".
                "role": (
                    catalogue.roles.role_of(player.class_name, player.spec)
                    if player.spec
                    else None
                ),
            }
            for player in encounter.players
        ],
    }

    def event_rows(events: Sequence[Row], row_of: Callable[[Row], Row]) -> list[Row]:
        return [
            {**key, "seq": seq, "ts": event.get("timestamp"), **row_of(event)}
            for seq, event in enumerate(events)
        ]

    for table, query, row_of in EVENT_STREAMS:
        rows[table] = event_rows(pull.events[query], row_of)
    rows["enemy_cast_positions"] = event_rows(pull.enemy_places or [], _enemy_place_row)
    rows["enemy_positions"] = [
        {**key, **place._asdict()}
        for place in read_places(pull.events[DAMAGE_DONE_QUERY], pull.actors)
    ]

    rows["auras"] = [
        {
            **key,
            "actor_id": actor_id,
            "ability_id": aura.ability_id,
            "name": aura.name,
            "start_ms": band.start_ms,
            "end_ms": band.end_ms,
        }
        for actor_id, aura_table in pull.auras.items()
        for aura in build_player_auras(aura_table, actor_id).on_self
        for band in aura.bands
    ]
    rows["actors"] = [{**key, **_actor_row(actor)} for actor in pull.actors]
    facts = named.get((report_code, fight_id))
    rows["reference_kills"] = [] if facts is None else [_reference_row(facts)]
    rows.update(_upkeep_rows(pull, key))
    rows.update(_enemy_buff_rows(pull, key))
    rows.update(_cheat_death_rows(pull, key))
    rows.update(_detail_rows(pull, key))
    rows.update(judge_pull(pull, catalogue, key))
    return _PullRead(
        rows, pull.unanswered, pull.upkeep is not None, pull.enemy_places is not None,
        pull.cheat_deaths is not None or not pull.profile.cheat_deaths,
        pull.details is not None,
    )


def _replace_outdated(con: Connection) -> tuple[str, ...]:
    """Make afresh the tables of each mechanic whose tables another version of it made, and
    forget which pulls it read: their rows went with the tables. The mechanics replaced."""
    replaced: list[Mechanic[Any, Any]] = [
        mechanic for mechanic in mechanics.MECHANICS if not holds(con, mechanic.tables)
    ]
    for mechanic in replaced:
        for table in mechanic.tables:
            con.execute(f"DROP TABLE IF EXISTS {table}")
        create_tables(con, mechanic.tables)
        create_views(con, mechanic.views)
        con.execute("DELETE FROM mechanic_pulls WHERE mechanic = ?", [mechanic.name])
    return tuple(mechanic.name for mechanic in replaced)


def _replace_board(con: Connection, draws: Draws) -> None:
    """Rebuild `guild_first_kills` and `partitions` whole from every draw kept, so that a
    draw read since the last load is counted and none is counted twice."""
    for table in BOARD_TABLES:
        con.execute(f"DELETE FROM {table}")
    insert(
        con,
        "guild_first_kills",
        TABLES["guild_first_kills"],
        [
            {"encounter_id": kill.encounter_id, "difficulty": kill.difficulty,
             "wcl_partition": kill.partition, "size": kill.size, "guild_id": kill.guild_id,
             "kill_start_ms": kill.kill_start_ms}
            for kill in first_kills(draws.pages)
        ],
    )
    insert(
        con,
        "partitions",
        TABLES["partitions"],
        [
            {"encounter_id": encounter_id, "wcl_partition": partition, "name": name}
            for (encounter_id, partition), name in partition_names(draws.zones).items()
        ],
    )


def load_report(
    con: Connection,
    store: RawStore,
    side: Side,
    report_code: str,
    *,
    fight_ids: Sequence[int] = (),
) -> LoadSummary:
    """Replace one report's rows with what its raw store holds, in one transaction: those of the
    pulls named, every other pull's left as they are, or of every pull when none is named or
    a mechanic's tables were replaced.

    A pull lacking on disk a stream it cannot do without is left out and named, rather than
    loaded in part: a missing stream would read as a quiet pull. Each pull is replayed
    through `fetch_pull`, the provisioner's own definition of a whole pull, so a request with
    no answer on disk under its exact query text and variables, whether a page, a window or
    one player's aura table, is a missing stream. Five kinds are done without: a mechanic's
    missing answer leaves out that mechanic alone, and is named in the summary; a missing page
    of the debuffs on enemies or of the buffs leaves the pull without its bands of either, and
    it is named in `without_upkeep`; a missing page of the casts that place the enemies leaves
    it without those places, and it is named in `without_enemy_places`; a missing answer of the
    cheat deaths leaves a pull of ours without them, and it is named in `without_cheat_deaths`;
    missing players' details leave it without them and without the cheat deaths, and it is named
    in `without_details` too. A pull with a stored answer the ingest cannot read, a mechanic's
    and those streams' included, is left out and named too, with the file to delete where the
    answer is malformed: only an answer never fetched lets a pull load without its mechanic, its
    bands, its places, its cheat deaths or its players' details. A malformed fight list or
    ability list is read for the whole report, and stops its load.

    Each pull loaded is also judged (`judge.py`): the class data those judgements
    read is loaded once for the report. Another guild's pull is also given the facts of
    the earliest board draw naming it, read once for the report from every draw kept, and
    each guild's oldest board kill and each partition's name are rebuilt from those draws. A
    draw file that cannot be read stops the load by its name (`read_draws`).

    A load of ours first replaces the tables of a mechanic that another version of it made:
    no mechanic with tables reads another guild's kill, so a load of theirs replaces none.
    """
    source = ReplaySource(store, side)
    try:
        report = read_report(source, report_code)
    except NotInRawStore as error:
        raise NotInRawStore(
            f"Report {report_code} is not in the raw store at {store.root}; fetch it with "
            f"`wowperf lab provision {report_code}` first"
        ) from error
    names, icons = read_ability_dictionary(source, report_code)
    icon_of = dict(icons)
    catalogue = load_catalogue()
    draws = read_draws(store) if side == "others" else Draws([], [])
    named = kill_facts(draws.pages)

    loaded: list[int] = []
    incomplete: list[tuple[int, str]] = []
    malformed: list[str] = []
    unread: list[Unread] = []
    without_upkeep: list[int] = []
    without_enemy_places: list[int] = []
    without_cheat_deaths: list[int] = []
    without_details: list[int] = []
    declared = declared_tables()
    con.execute("BEGIN TRANSACTION")
    try:
        replaced = _replace_outdated(con) if PROFILES[side].mechanics else ()
        if side == "others":
            _replace_board(con, draws)
        con.execute("DELETE FROM abilities WHERE report_code = ?", [report_code])
        insert(
            con,
            "abilities",
            TABLES["abilities"],
            [
                {"report_code": report_code, "ability_id": ability_id, "name": name,
                 "icon": icon_of.get(ability_id)}
                for ability_id, name in names.items()
            ],
        )
        # Replaced tables lost every pull's rows, so naming some would leave the others unread.
        pulls = fight_ids if fight_ids and not replaced else store.fight_ids(side, report_code)
        for fight_id in pulls:
            for table in pull_tables():
                con.execute(
                    f"DELETE FROM {table} WHERE report_code = ? AND fight_id = ?",
                    [report_code, fight_id],
                )
            try:
                # A character's kill is no reference, though a stored board page may name it.
                apart = store.is_apart(side, report_code, fight_id)
                read = _pull_rows(
                    side, source, report, report_code, fight_id, catalogue, {} if apart else named
                )
            except (NotInRawStore, IngestError, WclError, MalformedAnswer) as error:
                incomplete.append((fight_id, str(error)))
                if isinstance(error, MalformedAnswer):
                    malformed.append(str(error))
                continue
            for table, table_rows in read.rows.items():
                insert(con, table, declared[table], table_rows)
            loaded.append(fight_id)
            unread.extend(
                Unread(fight_id, name, reason) for name, reason in read.unanswered.items()
            )
            if not read.upkept:
                without_upkeep.append(fight_id)
            if not read.placed:
                without_enemy_places.append(fight_id)
            if not read.cheated:
                without_cheat_deaths.append(fight_id)
            if not read.detailed:
                without_details.append(fight_id)
        con.execute("COMMIT")
    except BaseException:
        con.execute("ROLLBACK")
        raise
    return LoadSummary(
        tuple(loaded), tuple(incomplete), tuple(unread), replaced, tuple(malformed),
        tuple(without_upkeep), tuple(without_enemy_places), tuple(without_cheat_deaths),
        tuple(without_details),
    )


def open_base(database: Path) -> Connection:
    """`connect`, once no other process holds the file, with DuckDB's own refusal said as a
    `StoreError`: the file held for longer than `WAIT_SECONDS`, or no database at all."""
    try:
        return _patiently(database, lambda: connect(database))
    except duckdb.Error as error:
        raise DatabaseUnavailable(
            f"The lab database at {database} could not be opened: {error}"
        ) from error


def open_reading(database: Path) -> Connection:
    """Open the database to read it alone, once no other process is writing it.

    Nothing is created: its tables and its views are those `connect` last made. One of another
    schema version is refused, as `connect` refuses it. What is asked of it cannot fetch anything
    from an address nor install an extension (`OFFLINE`).
    """
    if not database.is_file():
        raise DatabaseUnavailable(
            f"There is no lab database at {database}: `wowperf lab provision <report>` makes one, "
            "and `wowperf lab query` and the lab's pages read the raid's shared one where a bucket "
            "is named (WOWPERF_R2_ENDPOINT and the three beside it in .env.example)"
        )
    try:
        con = _patiently(
            database, lambda: duckdb.connect(str(database), read_only=True, config=OFFLINE)
        )
    except duckdb.Error as error:
        raise DatabaseUnavailable(
            f"The lab database at {database} could not be opened, and a `wowperf lab load` may be "
            f"writing it: {error}"
        ) from error
    try:
        _checked(con, database)
    except BaseException:
        con.close()
        raise
    return con


def _checked(con: Connection, database: Path) -> None:
    """Refuse the database `con` is the current one of if the lab did not make it, or made it under
    another schema version than this code reads. Nothing is written, and `con` is left open."""
    try:
        found = _schema_version(con)
    except duckdb.Error as error:
        raise DatabaseUnavailable(
            f"The schema version of the lab database at {database} could not be read: {error}"
        ) from error
    if found == SCHEMA_VERSION:
        return
    if found is None:
        raise DatabaseUnavailable(f"The database at {database} is not one the lab made")
    raise SchemaOutdated(_outdated(database, found))


def attach_base(con: Connection, database: Path, name: str) -> None:
    """Attach the database to `con` under `name`, read only, once no other process is writing it,
    and check its schema version as `open_reading` does. The file stays attached until `con`
    closes, so the caller reads it through `name` and does not open it again in this process. The
    current database of `con` is what it was on return, whatever happened."""
    quoted = database.resolve().as_posix().replace("'", "''")
    home = con.execute("SELECT current_database()").fetchall()[0][0]
    try:
        _patiently(database, lambda: con.execute(f"ATTACH '{quoted}' AS {name} (READ_ONLY)"))
        con.execute(f"USE {name}")
    except duckdb.Error as error:
        raise DatabaseUnavailable(
            f"The lab database at {database} could not be read beside the shared one: {error}"
        ) from error
    try:
        _checked(con, database)
    finally:
        con.execute(f"USE {home}")


def open_question(database: Path) -> Connection:
    """`open_reading`, with this code's own views and macros, and a table it declares and the
    database lacks, empty, as `connect` would have made them.

    They are this connection's alone, so that a question is answered by the rules of the code it
    is asked through, whatever code last wrote the database, and the file is left as it was."""
    con = open_reading(database)
    try:
        create_missing_tables(con, declared_tables())
        make_views(con, temporary=True)
    except duckdb.Error as error:
        con.close()
        raise StoreError(
            f"The views of the lab could not be made over the database at {database}: {error}"
        ) from error
    return con


def windows_held(database: Path, report_code: str) -> dict[int, tuple[int, int]]:
    """The start and the end, by fight, of each pull of ours the database holds of the report.
    A database not made yet holds none, and is not made here."""
    if not database.exists():
        return {}
    con = open_reading(database)
    try:
        rows = con.execute(
            "SELECT fight_id, start_ms, end_ms FROM fights WHERE report_code = ? "
            "AND side = 'ours'",
            [report_code],
        ).fetchall()
    finally:
        con.close()
    return {int(fight_id): (int(start), int(end)) for fight_id, start, end in rows}


def drop_loaded_as_theirs(database: Path, report_codes: Sequence[str]) -> None:
    """Remove the rows of every pull of these reports of ours that the database holds as another
    guild's. A report's ability names stay: loading it as ours writes them again."""
    con = open_base(database)
    try:
        con.execute("BEGIN TRANSACTION")
        pulls = con.execute(
            "SELECT report_code, fight_id FROM fights "
            "WHERE side = 'others' AND list_contains(?, report_code)", [list(report_codes)],
        ).fetchall()
        for pull in pulls:
            for table in pull_tables():
                con.execute(f"DELETE FROM {table} WHERE report_code = ? AND fight_id = ?", pull)
        con.execute("COMMIT")
    except duckdb.Error as error:
        raise StoreError(
            f"Removing from {database} what it holds of our reports as another guild's failed: "
            f"{error}"
        ) from error
    finally:
        con.close()


def load_into(
    database: Path,
    store: RawStore,
    side: Side,
    report_code: str,
    *,
    fight_ids: Sequence[int] = (),
) -> LoadSummary:
    """Open the database only for the length of one load, so that another command can read it
    between two of them (design `2026-12-25-lab-follow-design.md` section 4.4)."""
    con = open_base(database)
    try:
        return load_report(con, store, side, report_code, fight_ids=fight_ids)
    except duckdb.Error as error:
        # Another guild's report is never named: its code is left out of the message.
        report = f"report {report_code}" if side == "ours" else "a report of another guild"
        raise StoreError(f"Loading {report} into {database} failed: {error}") from error
    finally:
        con.close()

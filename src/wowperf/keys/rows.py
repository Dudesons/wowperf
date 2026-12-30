# ABOUTME: One key's streams as rows of the base's tables.
# ABOUTME: Read from the core's own events, so a row and the core's page of a key cannot disagree.

from collections.abc import Iterable
from datetime import UTC, datetime

from wowperf.domain.base import Frozen
from wowperf.domain.debuffs import pair_debuffs
from wowperf.domain.model import LoadedRun, Player
from wowperf.domain.season import Roles
from wowperf.keys.judge import Catalogue, judge
from wowperf.keys.streams import KeyStreams
from wowperf.storage.database import Row
from wowperf.storage.findings import finding_rows


def _event_rows(key: Row, events: Iterable[Frozen]) -> list[Row]:
    """Each event as a row under its own fields' names, numbered in the log's order. A field the
    table does not declare is left out by the insert."""
    rows = []
    for seq, event in enumerate(events):
        held = dict(event)
        rows.append(
            {**key, "seq": seq, "ts": held.pop("timestamp_ms"),
             "pack": held.pop("pull_index", None), **held}
        )
    return rows


def _key_row(streams: KeyStreams, key: Row, zone_id: int | None) -> Row:
    run = streams.loaded.run
    start_ms, end_ms = run.fight_ms if run.fight_ms is not None else run.window_ms
    started_at = datetime.fromtimestamp((streams.report_start_ms + start_ms) / 1000, UTC)
    return {
        **key,
        "zone_id": zone_id,
        "encounter_id": run.encounter_id,
        "dungeon": run.dungeon_name,
        "keystone_level": run.keystone_level,
        "affixes": list(run.affix_names),
        "started_at": started_at.strftime("%Y-%m-%d %H:%M:%S"),
        "start_ms": start_ms,
        "end_ms": end_ms,
        "keystone_time_ms": run.keystone_time_ms,
        "chests": run.keystone_bonus,
        "forces_reached": run.count_reached,
        "forces_required": run.count_required,
    }


def _pack_rows(loaded: LoadedRun, key: Row) -> list[Row]:
    return [
        {
            **key, "pack": pull.index, "name": pull.name, "encounter_id": pull.encounter_id,
            "is_boss": pull.is_boss, "killed": pull.killed, "start_ms": pull.start_ms,
            "end_ms": pull.end_ms, "x": pull.x, "y": pull.y,
            "enemy_game_ids": list(pull.signature),
        }
        for pull in loaded.run.pulls
    ]


def _player_row(player: Player, key: Row, server: str | None, roles: Roles) -> Row:
    stats = None if player.loadout is None else player.loadout.stats
    return {
        **key,
        "actor_id": player.actor_id,
        "name": player.name,
        "server": server,
        "class_name": player.class_name,
        # The core reads a spec or item level the log does not give as "" and 0; stored, those
        # would read as values.
        "spec": player.spec or None,
        # Read off the spec: an unknown spec has no role, not "damage".
        "role": roles.role_of(player.class_name, player.spec) if player.spec else None,
        "item_level": player.item_level or None,
        "talents": player.talent_import_string,
        "crit": None if stats is None else stats.crit,
        "haste": None if stats is None else stats.haste,
        "mastery": None if stats is None else stats.mastery,
        "versatility": None if stats is None else stats.versatility,
    }


def _debuff_rows(streams: KeyStreams, key: Row) -> list[Row]:
    if streams.debuffs is None:
        return []
    names = dict(streams.debuffs.ability_names)
    intervals, _ = pair_debuffs(streams.debuffs)
    return [
        {
            **key, "actor_id": one.owner_id, "ability_id": one.ability_id,
            "ability_name": names.get(one.ability_id, f"Unknown ability {one.ability_id}"),
            "target_game_id": one.target_game_id,
            "target_instance": one.target_instance, "start_ms": one.start_ms,
            "end_ms": one.end_ms,
        }
        for one in intervals
    ]


def key_rows(
    streams: KeyStreams, catalogue: Catalogue, zone_id: int | None
) -> dict[str, list[Row]]:
    """The rows of `KEY_TABLES` for one key, by table."""
    loaded = streams.loaded
    key: Row = {"report_code": loaded.run.report_code, "fight_id": loaded.run.fight_id}
    # The core reads a death with no killing ability as ability 0, under a name made for it.
    deaths = [
        {**row, "killing_ability_id": row["killing_blow_id"] or None,
         "killing_ability": row["killing_blow"] if row["killing_blow_id"] else None}
        for row in _event_rows(key, loaded.deaths)
    ]
    return {
        "keys": [_key_row(streams, key, zone_id)],
        "packs": _pack_rows(loaded, key),
        "players": [
            _player_row(player, key, streams.servers.get(player.actor_id), catalogue.roles)
            for player in loaded.run.players
        ],
        "casts": _event_rows(key, loaded.casts),
        "damage_taken": _event_rows(key, loaded.damage_taken),
        "deaths": deaths,
        "resurrections": _event_rows(key, loaded.resurrections),
        "healing": _event_rows(key, loaded.healing),
        "enemy_casts": _event_rows(key, loaded.enemy_cast_rows),
        "enemy_deaths": _event_rows(key, loaded.enemy_deaths),
        "interrupts": _event_rows(key, loaded.interrupts),
        "buff_bands": [
            {**key, "actor_id": one.actor_id, "ability_id": aura.ability_id,
             "ability_name": aura.name, "start_ms": band.start_ms, "end_ms": band.end_ms}
            for one in loaded.auras
            for aura in one.on_self
            for band in aura.bands
        ],
        "debuff_bands": _debuff_rows(streams, key),
        "damage_by_ability": [{**key, **one._asdict()} for one in streams.damage or ()],
        "findings": finding_rows(judge(loaded, catalogue), key),
        "missing_streams": [{**key, "stream": name} for name in streams.lacking],
    }

# ABOUTME: Everything the base keeps of one Mythic+ key, read through any payload source.
# ABOUTME: Fetching a key and loading it both call this, so neither can want what the other lacks.

from collections.abc import Callable, Sequence
from typing import Any, NamedTuple

from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.ingest import IngestError, build_player_auras, select_keystone_fight
from wowperf.adapters.wcl.pagination import Execute
from wowperf.adapters.wcl.queries import (
    AFFIXES_QUERY,
    AURA_TABLE_QUERY,
    DAMAGE_BY_ABILITY_QUERY,
    DAMAGE_DONE_GRAPH_QUERY,
    ENEMY_DEBUFFS_QUERY,
    HEALING_QUERY,
    PLAYER_DETAILS_QUERY,
)
from wowperf.adapters.wcl.repository import RunPart, assemble_run, read_debuff_log, read_report
from wowperf.domain.auras import PlayerAuras
from wowperf.domain.debuffs import DebuffLog
from wowperf.domain.model import LoadedRun, Player
from wowperf.keys.people import KeyId
from wowperf.keys.raw import COMPLETED_BY
from wowperf.storage.files import DamagedRawFile, NotInRawStore, RawFiles, operation

KEY_POINTS = 30.0
"""What one whole key costs to fetch: 27.6 on average over six, from 24.4 to 33.3, and 2.17 for
the damage by ability (2026-12-30, design section 3 and `references/damage.md`)."""

DONE_WITHOUT: dict[str, RunPart] = {
    "Talents": "talents",
    operation(PLAYER_DETAILS_QUERY): "loadouts",
    operation(DAMAGE_DONE_GRAPH_QUERY): "damage_graph",
    operation(HEALING_QUERY): "healing",
}
"""The streams of the core's assembly a key is read without, by the part each one is. Any other
it lacks stops the key: read without its casts or its deaths, it would look like a quiet one."""


_SAID_WHOLE = (NotInRawStore, DamagedRawFile, IngestError, WclError)
"""The errors whose message was written to be read by itself."""

UNREADABLE: tuple[type[Exception], ...] = (
    *_SAID_WHOLE, LookupError, TypeError, AttributeError, ValueError
)
"""What `read_key` raises over one key's answers, and what the rows made of them raise: the
store's and the core's own refusals, then what a malformed answer does to the code reading it
(pydantic's ValidationError is a ValueError). Each spoils its key and no other."""


def why(error: Exception, files: RawFiles, key: KeyId) -> str:
    """A key's error in words. Python's own say little without their type: a KeyError's message
    is the missing name alone. Nor do they say what to do. Where the key has answers on disk, one
    of them may be what broke its reader, and would break it on every run: they are named, with
    what replaces them. Only as a possibility, since the fault may be in this program: they are
    set aside and not deleted, a report gone since being the one place they came from."""
    if isinstance(error, _SAID_WHOLE):
        return str(error)
    said, folder = f"{type(error).__name__}: {error}", files.directory(*key)
    if not folder.is_dir():
        return said
    return (
        f"{said}; if the answers in {folder} are at fault, move that folder elsewhere, "
        f"then {COMPLETED_BY}: the whole key, about {KEY_POINTS:.0f} points; put it back if "
        "Warcraft Logs no longer gives the report"
    )


class AbilityDamage(NamedTuple):
    """What one player did with one ability over the key, their pets' share included.
    `actor_id` is None where the party does not say whose it is (`_dealer`)."""

    actor_id: int | None
    player_name: str
    ability_id: int
    ability_name: str
    amount: int


class KeyStreams(NamedTuple):
    """One key as its answers tell it. `debuffs` and `damage` are None where the raw store lacks
    them, and `lacking` names every stream the key was read without."""

    loaded: LoadedRun
    servers: dict[int, str]
    report_start_ms: int
    debuffs: DebuffLog | None
    damage: tuple[AbilityDamage, ...] | None
    lacking: tuple[str, ...]


def affix_names(source: Execute, affix_ids: Sequence[int]) -> tuple[str, ...]:
    """The affixes by name, or by their id as text where the game's table is not here or does
    not list one: a header of ids is better than a key left out."""
    try:
        rows = source(AFFIXES_QUERY, {})["gameData"]["affixes"]
    except NotInRawStore:
        rows = []
    names = {int(row["id"]): str(row["name"]) for row in rows}
    return tuple(names.get(affix_id, str(affix_id)) for affix_id in affix_ids)


def _assembled(source: Execute, report_code: str, fight_id: int, lacking: list[str]) -> LoadedRun:
    """The key as the core assembles it, without the parts the raw store lacks, each named."""
    skip: frozenset[RunPart] = frozenset()
    while True:
        try:
            return assemble_run(
                source, report_code, fight_id, skip=skip,
                affix_names=lambda affix_ids: affix_names(source, affix_ids),
            )
        except NotInRawStore as error:
            part = DONE_WITHOUT.get(error.operation)
            if part is None:
                raise
            lacking.append(error.operation)
            skip |= {part}


def _dealer(players: Sequence[Player], name: str, class_name: str) -> int | None:
    """The one member of the party of this name and class: the table says no more of whose damage
    it is. None where two share both."""
    found = [one.actor_id for one in players if (one.name, one.class_name) == (name, class_name)]
    return found[0] if len(found) == 1 else None


def build_damage_by_ability(
    payload: dict[str, Any], players: Sequence[Player]
) -> tuple[AbilityDamage, ...]:
    """Each player's damage by ability, from one table for the whole party.

    A row's `sources` stop at five, and a party is five, so one request answers for everybody
    (`wcl-api` skill, `references/damage.md`)."""
    rows = payload["reportData"]["report"]["byAbility"]["data"]["entries"]
    return tuple(
        AbilityDamage(
            _dealer(players, str(one["name"]), str(one["type"])), str(one["name"]),
            int(row["guid"]), str(row["name"]), int(one["total"]),
        )
        for row in rows
        for one in row["sources"]
    )


def read_key(source: Execute, report_code: str, fight_id: int) -> KeyStreams:
    """Every stream of one key. Over a raw store that lacks one the key can be read without, it
    is left out and named; over the network, everything is asked for."""
    lacking: list[str] = []

    def optional[T](query: str, ask: Callable[[], T]) -> T | None:
        try:
            return ask()
        except NotInRawStore as error:
            if error.operation != operation(query):
                raise
            lacking.append(error.operation)
            return None

    report = read_report(source, report_code)
    fight = select_keystone_fight(report["fights"], fight_id)
    loaded = _assembled(source, report_code, fight_id, lacking)
    players = loaded.run.players

    def auras() -> tuple[PlayerAuras, ...]:
        return tuple(
            build_player_auras(
                source(
                    AURA_TABLE_QUERY,
                    {"code": report_code, "fightId": fight_id, "actorId": player.actor_id},
                ),
                player.actor_id,
            )
            for player in players
        )

    def damage() -> tuple[AbilityDamage, ...]:
        payload = source(DAMAGE_BY_ABILITY_QUERY, {"code": report_code, "fightId": fight_id})
        return build_damage_by_ability(payload, players)

    present = set(fight.get("friendlyPlayers") or ())
    return KeyStreams(
        loaded=loaded.model_copy(update={"auras": optional(AURA_TABLE_QUERY, auras) or ()}),
        servers={
            actor["id"]: actor["server"]
            for actor in (report.get("masterData") or {}).get("actors") or ()
            if actor["id"] in present and actor.get("server")
        },
        report_start_ms=int(report["startTime"]),
        debuffs=optional(
            ENEMY_DEBUFFS_QUERY, lambda: read_debuff_log(source, report_code, fight_id)
        ),
        damage=optional(DAMAGE_BY_ABILITY_QUERY, damage),
        lacking=tuple(lacking),
    )

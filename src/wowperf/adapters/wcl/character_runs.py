# ABOUTME: Reads a zone's dungeons and one character's ranked runs and raid kills off the API.
# ABOUTME: A rank with no public report is kept with no code, so selection can say why it skipped.

from collections.abc import Iterator, Sequence
from typing import Any, NamedTuple

from wowperf.domain.character.model import Dungeon, RankedRun, Zone
from wowperf.urls import REPORT_CODE


def build_zone(payload: dict[str, Any]) -> Zone:
    zone = (payload.get("worldData") or {}).get("zone")
    if zone is None:
        raise ValueError("Warcraft Logs has no zone with that id")
    return Zone(
        zone_id=int(zone["id"]),
        name=str(zone["name"]),
        difficulty_ids=tuple(int(one["id"]) for one in zone.get("difficulties") or ()),
        dungeons=tuple(
            Dungeon(encounter_id=int(one["id"]), name=str(one["name"]))
            for one in zone.get("encounters") or ()
        ),
    )


def _ranked_character(payload: dict[str, Any]) -> dict[str, Any]:
    character = (payload.get("characterData") or {}).get("character")
    if character is None:
        raise ValueError("Warcraft Logs has no such character on that realm")
    if character.get("hidden"):
        raise ValueError("This character has hidden its rankings on Warcraft Logs")
    return dict(character)


class _Ranked(NamedTuple):
    """One rank as the API gives it, and where its log is, None where none is public."""

    rank: dict[str, Any]
    report_code: str | None
    fight_id: int | None


def _ranked(character: dict[str, Any], alias: str, where: str) -> Iterator[_Ranked]:
    """Every rank of one encounter, in the rankings' own order."""
    # Warcraft Logs may change this field without notice, so a missing key is a
    # changed shape and refused; only a null block means an encounter with no runs.
    if alias not in character:
        raise ValueError(f"The character's rankings carry no answer for {where}")
    block = character[alias]
    if block is None:
        return
    if "ranks" not in block:
        raise ValueError(f"The rankings for {where} carry no ranks list")
    for rank in block["ranks"] or ():
        if "report" not in rank:
            raise ValueError(f"A rank for {where} carries no report")
        report = rank["report"] or {}
        # A run with no public log arrives with an empty code, no fight and a
        # null report start (wcl-api skill, "A character's ranked runs"), so the
        # start time is the rank's own, never the report's.
        code = report.get("code") or None
        # The code becomes part of the run's two file names, so anything but
        # a report code's own alphabet is refused before it can name a path.
        if code is not None and not REPORT_CODE.fullmatch(code):
            raise ValueError(f"A rank for {where} names {code!r}, which is not a report code")
        fight = report.get("fightID")
        yield _Ranked(rank, code, int(fight) if code is not None and fight is not None else None)


def build_ranked_runs(
    payload: dict[str, Any], dungeons: Sequence[Dungeon]
) -> tuple[RankedRun, ...]:
    """Every rank of every dungeon, in dungeon order then the rankings' own order."""
    character = _ranked_character(payload)
    return tuple(
        RankedRun(
            encounter_id=dungeon.encounter_id,
            keystone_level=int(rank["bracketData"]),
            spec=str(rank["spec"]),
            start_time_ms=int(rank["startTime"]),
            report_code=code,
            fight_id=fight_id,
            score=None if rank.get("score") is None else float(rank["score"]),
        )
        for dungeon in dungeons
        for rank, code, fight_id in _ranked(
            character, f"e{dungeon.encounter_id}", f"{dungeon.name} ({dungeon.encounter_id})"
        )
    )


class RankedRaidKill(NamedTuple):
    """One kill of a raid boss ranked for a character, by its own start on the clock.
    `report_code` and `fight_id` are None for a kill with no public log."""

    start_time_ms: int
    duration_ms: int
    report_code: str | None
    fight_id: int | None


class RankedRaidKills(NamedTuple):
    """The boss's name, its kills ranked for a character, and how many the ranking says there
    are, None where it does not say."""

    boss: str
    kills: tuple[RankedRaidKill, ...]
    counted: int | None


def build_ranked_raid_kills(payload: dict[str, Any], encounter_id: int) -> RankedRaidKills:
    """Every kill `CHARACTER_KILLS_QUERY` answers, in the ranking's own order."""
    encounter = (payload.get("worldData") or {}).get("encounter")
    if encounter is None:
        raise ValueError(f"Warcraft Logs has no boss with the id {encounter_id}")
    boss = str(encounter["name"])
    character = _ranked_character(payload)
    kills = tuple(
        RankedRaidKill(int(rank["startTime"]), int(rank["duration"]), code, fight_id)
        for rank, code, fight_id in _ranked(character, "kills", f"{boss} ({encounter_id})")
    )
    counted = (character["kills"] or {}).get("totalKills")
    return RankedRaidKills(boss, kills, None if counted is None else int(counted))

# ABOUTME: A small Warcraft Logs for the keys' tests: one report, two keys, a party of two.
# ABOUTME: Answers every operation a key asks for, records each, and can refuse or fail some.

import copy
import json
import re
from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import httpx

from wowperf.adapters.wcl.auth import TokenProvider
from wowperf.adapters.wcl.client import WclClient
from wowperf.keys.people import KeyId
from wowperf.keys.raw import key_files
from wowperf.keys.samples import Kind, Reference, Sample
from wowperf.storage.files import RawFiles

CODE = "abc123"
WHEN = datetime(2026, 12, 30, 20, 0, tzinfo=UTC)
ENDED_LONG_AGO = 1_700_000_000_000
"""The report's start, in epoch ms: read at `WHEN`, its fight list can no longer change."""

MAGE, WARRIOR = 693, 694
FIRST, SECOND = 36, 40
"""The two keys: the first at +16, the second at +15, an hour later."""

HOUR_MS = 3_600_000
CHARACTER_URL = "https://www.warcraftlogs.com/character/eu/argent-dawn/Emberkin?zone=47"
GUEST_URL = "https://www.warcraftlogs.com/character/eu/argent-dawn/Stonewake?zone=47"


def fight(fight_id: int, start: int, level: int) -> dict[str, Any]:
    return {
        "id": fight_id, "name": "Den of Nalorakk", "encounterID": 12660,
        "startTime": start, "endTime": start + 1_920_000, "kill": True,
        "keystoneLevel": level, "keystoneAffixes": [9, 10], "keystoneTime": 1_909_000,
        "keystoneBonus": 1, "countReached": 744, "countRequired": 729,
        "npcCountMap": {"241874": 5, "244889": 35},
        "friendlyPlayers": [MAGE, WARRIOR], "friendlySpecs": ["Arcane", "Protection"],
        "friendlyItemLevels": [318, 321],
        "dungeonPulls": [
            {"id": 1, "name": "Trash", "encounterID": 0, "startTime": start + 1_000,
             "endTime": start + 5_000, "kill": True, "x": 10, "y": 20,
             "enemyNPCs": [{"id": 699, "gameID": 241874}]},
            {"id": 2, "name": "Boss", "encounterID": 99001, "startTime": start + 9_000,
             "endTime": start + 20_000, "kill": True, "x": 30, "y": 40,
             "enemyNPCs": [{"id": 702, "gameID": 244889}]},
        ],
    }


def report_of(**fields: Any) -> dict[str, Any]:
    return {"reportData": {"report": fields}}


def event_rows(name: str, start: int) -> list[dict[str, Any]]:
    """Each stream's rows for the key that starts at `start`, in the log's own milliseconds."""
    rows: dict[str, list[dict[str, Any]]] = {
        "Casts": [
            {"type": "cast", "sourceID": MAGE, "abilityGameID": 100, "timestamp": 2_000,
             "targetID": 699, "hitPoints": 61_200, "maxHitPoints": 99_000},
            {"type": "cast", "sourceID": WARRIOR, "abilityGameID": 101, "timestamp": 2_500},
        ],
        "Deaths": [{"type": "death", "sourceID": -1, "targetID": MAGE, "timestamp": 4_800,
                    "killingAbilityGameID": 500}],
        "EnemyCasts": [{"type": "begincast", "sourceID": 699, "abilityGameID": 200,
                        "sourceInstance": 2, "timestamp": 3_000}],
        "Interrupts": [{"type": "interrupt", "abilityGameID": 300, "extraAbilityGameID": 200,
                        "sourceID": WARRIOR, "targetID": 699, "targetInstance": 1,
                        "timestamp": 3_500}],
        "EnemyDeaths": [{"type": "death", "targetID": 702, "timestamp": 15_000}],
        "DamageTaken": [{"type": "damage", "abilityGameID": 500, "targetID": MAGE,
                         "sourceID": 699, "amount": 700, "unmitigatedAmount": 1_000,
                         "absorbed": 100, "mitigated": 200, "buffs": "774.100.",
                         "overkill": 50, "isAoE": True, "tick": True,
                         "timestamp": 4_000}],
        "Healing": [{"type": "heal", "abilityGameID": 774, "sourceID": WARRIOR,
                     "targetID": MAGE, "amount": 300, "timestamp": 4_500}],
        "Resurrects": [{"type": "resurrect", "abilityGameID": 61999, "sourceID": WARRIOR,
                        "targetID": MAGE, "timestamp": 9_000}],
        "EnemyDebuffs": [
            {"type": "applydebuff", "abilityGameID": 55078, "sourceID": WARRIOR,
             "targetID": 702, "targetInstance": 3, "timestamp": 10_000},
            {"type": "removedebuff", "abilityGameID": 55078, "sourceID": WARRIOR,
             "targetID": 702, "targetInstance": 3, "timestamp": 15_000},
        ],
    }
    return [{**row, "timestamp": start + row["timestamp"]} for row in rows[name]]


def board_row(
    place: int, score: float, *, code: str = "", fight_id: int = FIRST, name: str = "",
    server: str = "Hyjal", level: int = 16,
) -> dict[str, Any]:
    """One row of a score board. Unless told otherwise, each place is another player's key, an
    hour from the next, in a report of its own, days after the character's."""
    return {
        "name": name or f"Player{place}", "class": "Mage", "spec": "Arcane", "score": score,
        "amount": score, "duration": 1_920_000,
        "startTime": ENDED_LONG_AGO + (100 + place) * HOUR_MS,
        "bracketData": level, "server": {"id": 1, "name": server, "region": "EU"},
        "report": {
            "code": code or f"board{place}", "fightID": fight_id, "startTime": ENDED_LONG_AGO,
        },
    }


def a_sample(*keys: KeyId, kind: Kind = "level", **fields: Any) -> Sample:
    """A sample of Emberkin's, holding Stonewake once for each of these keys."""
    return Sample(**{
        "region": "eu", "realm": "argent-dawn", "name": "Emberkin", "zone_id": 47,
        "encounter_id": 12660, "dungeon": "Den of Nalorakk", "keystone_level": 16,
        "class_name": "Mage", "spec": "Arcane", "kind": kind, "score": 460.0, "wanted": 2,
        "references": tuple(
            Reference(
                report_code=key.report_code, fight_id=key.fight_id, name="Stonewake",
                server="Hyjal", region="eu", score=460.5, start_time_ms=ENDED_LONG_AGO,
                duration_ms=1_920_000, drawn=date(2026, 12, 30),
            )
            for key in keys
        ),
        **fields,
    })


class KeysApi:
    """The API, as a plain `Client` and as the transport of a real one.

    `asked` lists each operation with the fight it names, 0 where it names none. `outages` maps
    such a pair to how many times it fails, by an error of the API's. `null` names the operations
    whose table comes back null. `gone` answers a null report, as one not found or not accessible
    does; an archived one fails its query with an error instead, and `gone_reports` names those of
    one report alone. `ranks` is what the character's rankings hold, by dungeon. `boards` holds
    the rows of each score board, best first, by region, None being the world's, and gives them
    a hundred a page."""

    def __init__(self) -> None:
        self.asked: list[tuple[str, int]] = []
        self.outages: dict[tuple[str, int], int] = {}
        self.gone = False
        self.gone_reports: set[str] = set()
        self.boards: dict[str | None, list[dict[str, Any]]] = {"EU": [], None: []}
        self.null: set[str] = set()
        self.started = ENDED_LONG_AGO
        self.fights = [fight(FIRST, 0, 16), fight(SECOND, HOUR_MS, 15)]
        self.ranks = [self.rank(FIRST, 16, 0), self.rank(SECOND, 15, HOUR_MS)]
        self.spent = 10.0
        self.cost = 1.0

    def rank(
        self, fight_id: int | None, level: int, start: int, code: str = CODE,
        score: float | None = None,
    ) -> dict[str, Any]:
        """One ranked key, whose score is 300 and ten a level unless told otherwise."""
        return {
            "bracketData": level, "spec": "Arcane", "startTime": ENDED_LONG_AGO + start,
            "score": 300.0 + 10 * level if score is None else score,
            "report": {"code": code, "fightID": fight_id},
        }

    def count(self, name: str) -> int:
        return sum(1 for asked, _ in self.asked if asked == name)

    def answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        """The `data` block of one operation."""
        if "code" in variables and (self.gone or variables["code"] in self.gone_reports):
            return {"reportData": {"report": None}}
        board = [
            row for row in self.boards.get(variables.get("serverRegion"), ())
            if row["bracketData"] == variables.get("bracket", 0) + 1
        ]
        page = 100 * variables.get("page", 1)
        of_fight = {one["id"]: one["startTime"] for one in self.fights}
        start = of_fight.get(variables.get("fightId"), 0)
        whole: dict[str, Callable[[], dict[str, Any]]] = {
            "Fights": lambda: report_of(
                code=variables["code"], title="Keys", startTime=self.started,
                endTime=self.started + max(one["endTime"] for one in self.fights),
                fights=self.fights,
                masterData={"actors": [
                    {"id": MAGE, "name": "Emberkin", "subType": "Mage", "server": "ArgentDawn"},
                    {"id": WARRIOR, "name": "Stonewake", "subType": "Warrior", "server": "Hyjal"},
                ]},
            ),
            "Abilities": lambda: report_of(masterData={"abilities": [
                {"gameID": 100, "name": "Arcane Blast", "icon": "spell_a.jpg"},
                {"gameID": 500, "name": "Shadow Crash", "icon": "spell_b.jpg"},
                {"gameID": 55078, "name": "Rend", "icon": "spell_c.jpg"},
            ]}),
            "Actors": lambda: report_of(masterData={"actors": [
                {"id": 699, "gameID": 241874, "type": "NPC", "subType": "NPC", "name": "Add"},
                {"id": 702, "gameID": 244889, "type": "NPC", "subType": "Boss", "name": "Boss"},
            ]}),
            "Talents": lambda: report_of(
                fights=[{"id": variables["fightId"], f"a{MAGE}": "C4DAAAAA"}]
            ),
            "PlayerDetails": lambda: report_of(playerDetails={"data": {"playerDetails": {"dps": [
                {"id": MAGE, "combatantInfo": {
                    "gear": [], "stats": {"Crit": {"min": 904, "max": 904},
                                          "Haste": {"min": 1_200, "max": 1_200}},
                }},
            ]}}}),
            "DamageDoneGraph": lambda: report_of(graph={"data": {
                "series": [], "startTime": 0, "endTime": 0,
            }}),
            "AuraTable": lambda: report_of(onSelf={"data": {"auras": [
                {"guid": 774, "name": "Rejuvenation", "totalUptime": 3_000, "totalUses": 1,
                 "bands": [{"startTime": start + 1_000, "endTime": start + 4_000}]},
            ]}}),
            "DamageByAbility": lambda: report_of(byAbility={"data": {"entries": [
                {"guid": 100, "name": "Arcane Blast", "total": 900, "sources": [
                    {"name": "Emberkin", "total": 900, "type": "Mage"},
                ]},
                {"guid": 1, "name": "Melee", "total": 60, "sources": [
                    {"name": "Stonewake", "total": 50, "type": "Warrior"},
                    {"name": "Emberkin", "total": 10, "type": "Mage"},
                ]},
            ]}}),
            "Affixes": lambda: {"gameData": {"affixes": [
                {"id": 9, "name": "Tyrannical"}, {"id": 10, "name": "Fortified"},
            ]}},
            "Zone": lambda: {"worldData": {"zone": {
                "id": 47, "name": "Season 1", "expansion": {"id": 6, "name": "Midnight"},
                "difficulties": [{"id": 10, "name": "Dungeon"}],
                "encounters": [{"id": 12660, "name": "Den of Nalorakk"}],
            }}},
            "CharacterRuns": lambda: {"characterData": {"character": {
                "id": 1, "hidden": False, "e12660": {"ranks": self.ranks},
            }}},
            "ScoreBoard": lambda: {"worldData": {"encounter": {"characterRankings": {
                "page": variables["page"], "hasMorePages": len(board) > page,
                "rankings": board[page - 100:page],
            }}}},
            "RateLimit": dict,
        }
        if name in self.null:
            return report_of(onSelf=None, byAbility=None)
        if name in whole:
            return whole[name]()
        return report_of(events={"data": event_rows(name, start), "nextPageTimestamp": None})

    def handler(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        body = json.loads(request.content)
        found = re.search(r"query\s+(\w+)", body["query"])
        assert found is not None
        name, variables = found[1], body.get("variables") or {}
        key = (name, int(variables.get("fightId") or 0))
        if name != "RateLimit":
            self.asked.append(key)
        if self.outages.get(key, 0):
            self.outages[key] -= 1
            return httpx.Response(200, json={"errors": [{"message": "the query failed"}]})
        quota = {"limitPerHour": 3600, "pointsSpentThisHour": self.spent, "pointsResetIn": 1_800}
        self.spent += self.cost
        data = copy.deepcopy(self.answer(name, variables))
        return httpx.Response(200, json={"data": {**data, "rateLimitData": quota}})

    def client(self) -> WclClient:
        http = httpx.Client(transport=httpx.MockTransport(self.handler))
        return WclClient(TokenProvider("id", "secret", http), http)


def no_wait(_: float) -> None:
    raise AssertionError("nothing here waits for a reset")


def files_under(root: Path) -> RawFiles:
    return key_files(root / "raw")

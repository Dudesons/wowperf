# ABOUTME: The raid report the lab provisions offline: the core's raid fixture, lab streams added.
# ABOUTME: Casts and hits carry positions, each player has an aura table, hits dealt name adds.

import gzip
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import httpx

from tests.adapters.wcl.test_repository import RAID_REPORT_CODE, raid_events, raid_payload
from tests.lab.boards import BOARD, board_answer
from wowperf.adapters.wcl.auth import TokenProvider
from wowperf.adapters.wcl.client import WclClient
from wowperf.adapters.wcl.pagination import Execute
from wowperf.adapters.wcl.queries import DAMAGE_DONE_QUERY, operation_name
from wowperf.lab.cheat_deaths import debuff_filter, load_cheat_deaths
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore, Side
from wowperf.storage.files import RawEntry

CODE = RAID_REPORT_CODE

CAST_ROWS: list[dict[str, Any]] = [
    {
        "type": "cast", "sourceID": 11, "targetID": -1, "abilityGameID": 900,
        "timestamp": 2_000, "resourceActor": 1, "hitPoints": 700_000,
        "maxHitPoints": 1_000_000, "x": 12_000, "y": 34_000,
    }
]

# The three kinds of row the live stream mixes (wcl-api, "Positions, and what the
# resource flag adds"): a `resourceActor: 2` row positions its victim; a
# `resourceActor: 1` row carries a position and health never shown to be the
# victim's, placed here where neither player stood; a row with no `resourceActor`
# carries neither.
HIT_ROWS: list[dict[str, Any]] = [
    {
        "type": "damage", "sourceID": 701, "sourceInstance": 2, "targetID": 11,
        "abilityGameID": 900, "amount": 500, "unmitigatedAmount": 650, "absorbed": 150,
        "mitigated": 120, "hitType": 1, "isAoE": False, "buffs": "391395.",
        "timestamp": 3_000, "resourceActor": 2, "hitPoints": 690_000,
        "maxHitPoints": 1_000_000, "x": 12_100, "y": 34_050,
    },
    {
        "type": "damage", "sourceID": 701, "targetID": 12, "abilityGameID": 900,
        "amount": 800, "unmitigatedAmount": 800, "absorbed": 0, "hitType": 1,
        "isAoE": False, "timestamp": 3_200, "resourceActor": 1,
        "hitPoints": 40_000_000, "maxHitPoints": 50_000_000, "x": 20_000, "y": 20_000,
    },
    {
        "type": "damage", "sourceID": 701, "targetID": 11, "abilityGameID": 900,
        "amount": 300, "unmitigatedAmount": 300, "absorbed": 0, "overkill": 25,
        "hitType": 1, "tick": True, "isAoE": False, "timestamp": 3_400,
    },
]

# Where the core's raid fixture leaves a field the lab stores unset, the lab answers
# its own rows, so that a misspelt key cannot read as an absent one. The core's
# tests never see these: `raid_payload` serves them unchanged.
DEATH_ROWS: list[dict[str, Any]] = [
    {
        "type": "death", "sourceID": -1, "targetID": 11, "timestamp": 5_000,
        "killerID": 701, "killerInstance": 2, "killingAbilityGameID": 900,
    }
]

HEALING_ROWS: list[dict[str, Any]] = [
    {
        "type": "heal", "abilityGameID": 774, "sourceID": 12, "targetID": 11,
        "amount": 4200, "timestamp": 4_500,
    },
    {
        "type": "absorbed", "abilityGameID": 1_100, "sourceID": 11, "targetID": 11,
        "amount": 1_800, "extraAbilityGameID": 900, "attackerID": 701, "timestamp": 4_700,
    },
]

RESURRECT_ROWS: list[dict[str, Any]] = [
    {"type": "resurrect", "abilityGameID": 1_200, "sourceID": 12, "targetID": 11,
     "timestamp": 6_000}
]

# The report's actors as `ACTORS_QUERY` reads them: the two players, a pet of the first,
# an add type, the boss, and the log's Environment, which is no creature. The Environment's
# row is as 17 December's actors carry it, and so is Ula'tek's boss actor, both measured
# 2026-12-20; the other game ids are the fixture's own.
ACTOR_ROWS: list[dict[str, Any]] = [
    {"id": 11, "name": "Emberkin", "type": "Player", "subType": "Mage"},
    {"id": 12, "name": "Stonewake", "type": "Player", "subType": "Warrior"},
    {"id": 13, "gameID": 900_013, "name": "Imp", "type": "Pet", "subType": "Pet",
     "petOwner": 11},
    {"id": 701, "gameID": 900_001, "name": "Blightscale Rawling", "type": "NPC",
     "subType": "NPC"},
    {"id": 702, "gameID": 257_758, "name": "Ula'tek", "type": "NPC", "subType": "Boss"},
    {"id": -1, "gameID": 0, "name": "Environment", "type": "NPC", "subType": "NPC"},
]


def _damage_done_rows(start: int) -> list[dict[str, Any]]:
    """Our hits in a pull, placed from its start so that every pull holds them: the first
    player's hit on the add's third copy, their pet's on its first, both players' hits on
    the boss, a support row the second player carries for the first, a hit on a friendly
    player, and a hit on a fourth copy 250 s in."""
    return [
        {"type": "damage", "sourceID": 11, "targetID": 701, "targetInstance": 2,
         "abilityGameID": 900, "amount": 1_000, "absorbed": 200, "hitType": 1,
         "isAoE": False, "timestamp": start + 2_500},
        {"type": "damage", "sourceID": 13, "sourceInstance": 1, "targetID": 701,
         "abilityGameID": 901, "amount": 400, "hitType": 1, "isAoE": False,
         "timestamp": start + 1_800},
        {"type": "damage", "sourceID": 12, "targetID": 702, "abilityGameID": 902,
         "amount": 5_000, "unmitigatedAmount": 6_000, "mitigated": 1_000, "overkill": 0,
         "hitType": 2, "tick": True, "isAoE": True, "timestamp": start + 2_000},
        {"type": "damage", "sourceID": 11, "targetID": 702, "abilityGameID": 900,
         "amount": 2_000, "hitType": 1, "isAoE": False, "timestamp": start + 2_050},
        {"type": "damage", "sourceID": 12, "targetID": 702, "abilityGameID": 903,
         "amount": 300, "hitType": 1, "isAoE": False, "supportID": 11,
         "subtractsFromSupportedActor": True, "timestamp": start + 2_100},
        {"type": "damage", "sourceID": 11, "targetID": 12, "abilityGameID": 900,
         "amount": 50, "hitType": 1, "isAoE": False, "timestamp": start + 2_200},
        {"type": "damage", "sourceID": 11, "targetID": 701, "targetInstance": 3,
         "abilityGameID": 900, "amount": 700, "hitType": 1, "isAoE": False,
         "timestamp": start + 250_000},
    ]


ENEMY_SPOTS: dict[tuple[int, int], tuple[int, int]] = {
    (701, 0): (-2_000, 5_000), (701, 2): (-2_400, 5_200), (701, 3): (-2_600, 5_300),
    (702, 0): (100, -300), (12, 0): (900, 900),
}
"""Where each target of `_damage_done_rows` stands, by its id and its copy."""


def _placed(row: dict[str, Any]) -> dict[str, Any]:
    """A hit as the resource flag answers it: with its target's place and life, measured on
    2026-12-29 (wcl-api skill, "Positions, and what the resource flag adds")."""
    x, y = ENEMY_SPOTS[row["targetID"], row.get("targetInstance", 0)]
    return {**row, "resourceActor": 2, "x": x, "y": y, "hitPoints": 5_000, "maxHitPoints": 9_000}


def enemy_buff_rows(start: int) -> list[dict[str, Any]]:
    """The buffs on the enemies of a pull, placed from its start: one the boss gives the add's
    third copy for a second and a half, and one on the boss before the pull, which it loses."""
    return [
        {"type": "applybuff", "sourceID": 702, "targetID": 701, "targetInstance": 2,
         "abilityGameID": 990, "fight": 22, "timestamp": start + 1_000},
        {"type": "removebuff", "sourceID": 702, "targetID": 701, "targetInstance": 2,
         "abilityGameID": 990, "fight": 22, "timestamp": start + 2_500},
        {"type": "removebuff", "sourceID": 702, "targetID": 702, "abilityGameID": 991,
         "fight": 22, "timestamp": start + 4_000},
    ]


def _enemy_death_rows(start: int) -> list[dict[str, Any]]:
    """The add's third copy dies 2.8 s into the pull."""
    return [
        {"type": "death", "sourceID": -1, "targetID": 701, "targetInstance": 2,
         "killerID": 11, "killingAbilityGameID": 900, "abilityGameID": 0,
         "timestamp": start + 2_800},
    ]


def enemy_debuff_rows(start: int) -> list[dict[str, Any]]:
    """The debuffs on enemies in a pull, placed from its start: the first player's on the
    add's third copy, applied, refreshed and removed; their pet's on the boss, never removed;
    a removal by the second player of one never applied; and a debuff on a player, who has no
    game id. Paired: two bands, one orphan removal, one band closed at the end, one row on a
    target that cannot be named."""
    return [
        {"type": "applydebuff", "sourceID": 11, "targetID": 701, "targetInstance": 2,
         "abilityGameID": 980, "timestamp": start + 2_000},
        {"type": "applydebuff", "sourceID": 13, "sourceInstance": 1, "targetID": 702,
         "abilityGameID": 981, "timestamp": start + 2_200},
        {"type": "refreshdebuff", "sourceID": 11, "targetID": 701, "targetInstance": 2,
         "abilityGameID": 980, "timestamp": start + 2_400},
        {"type": "removedebuff", "sourceID": 11, "targetID": 701, "targetInstance": 2,
         "abilityGameID": 980, "timestamp": start + 2_800},
        {"type": "removedebuff", "sourceID": 12, "targetID": 702, "abilityGameID": 982,
         "timestamp": start + 3_000},
        {"type": "applydebuff", "sourceID": 12, "targetID": 11, "abilityGameID": 983,
         "timestamp": start + 3_100},
    ]


def buff_rows(start: int) -> list[dict[str, Any]]:
    """The buffs on our side in a pull, placed from its start: one the second player carried
    in, whose removal the log writes twice; that player's Power Infusion on the first, given
    and removed; the pet's own, never removed; and one the first player carried in, refreshed
    and never removed. Paired: four bands, two on before the pull, one orphan removal, two
    closed at the end."""
    return [
        {"type": "removebuff", "sourceID": 12, "targetID": 12, "abilityGameID": 6673,
         "timestamp": start + 1_500},
        {"type": "applybuff", "sourceID": 12, "targetID": 11, "abilityGameID": 10060,
         "timestamp": start + 2_000},
        {"type": "applybuff", "sourceID": 13, "targetID": 13, "abilityGameID": 901,
         "timestamp": start + 2_500},
        {"type": "refreshbuff", "sourceID": 11, "targetID": 11, "abilityGameID": 1459,
         "timestamp": start + 3_000},
        {"type": "removebuff", "sourceID": 12, "targetID": 12, "abilityGameID": 6673,
         "timestamp": start + 4_000},
        {"type": "removebuff", "sourceID": 12, "targetID": 11, "abilityGameID": 10060,
         "timestamp": start + 17_000},
    ]


def enemy_place_rows(start: int) -> list[dict[str, Any]]:
    """The enemy casts of a pull as the resource flag answers them, placed from its start, in
    the four kinds measured on 2026-12-27 (wcl-api skill, "Positions, and what the resource flag
    adds"): the start of the boss's cast, which has no place; its end, which has the boss's; one
    of the add's third copy, at the origin and facing the angle nought, both given; and two of a
    player's own zone, filed under the Environment, the first placed where its target stood."""
    return [
        {"type": "begincast", "sourceID": 702, "targetID": -1, "abilityGameID": 910,
         "timestamp": start + 1_000},
        {"type": "cast", "sourceID": 702, "targetID": -1, "abilityGameID": 910,
         "timestamp": start + 2_500, "resourceActor": 1, "x": -4_100, "y": 155_400,
         "facing": -157, "mapID": 2610},
        {"type": "cast", "sourceID": 701, "sourceInstance": 2, "targetID": 11,
         "abilityGameID": 911, "timestamp": start + 3_000, "resourceActor": 1, "x": 0, "y": 0,
         "facing": 0, "mapID": 2610},
        {"type": "cast", "sourceID": -1, "targetID": 12, "abilityGameID": 912,
         "timestamp": start + 3_500, "resourceActor": 2, "x": 12_300, "y": 34_100,
         "facing": -300, "mapID": 2610},
        {"type": "cast", "sourceID": -1, "targetID": -1, "abilityGameID": 912,
         "timestamp": start + 3_600},
    ]


# Ula'tek's phases as the report lists them, and fight 30's transitions. The wipe goes back
# to Stage One, as live attempts do: a transition list is not a ladder (wcl-api skill,
# 2026-09-18). The Twin Fangs names no phase.
ULATEK_PHASES: dict[str, Any] = {
    "encounterID": 3492,
    "separatesWipes": True,
    "phases": [
        {"id": 1, "name": "Stage One", "isIntermission": False},
        {"id": 2, "name": "Stage Two", "isIntermission": False},
    ],
}
ULATEK_TRANSITIONS: list[dict[str, Any]] = [
    {"id": 1, "startTime": 400_000},
    {"id": 2, "startTime": 574_000},
    {"id": 1, "startTime": 650_000},
]


def _fights(variables: dict[str, Any]) -> dict[str, Any]:
    """The core's fight list, with the kill's boss percentage and last phase given, and
    Ula'tek's phases and its wipe's transitions."""
    payload = raid_payload("Fights", variables)
    report = payload["reportData"]["report"]
    report["phases"] = [ULATEK_PHASES]
    for fight in report["fights"]:
        if fight["id"] == 22:
            fight.update({"bossPercentage": 0.0, "lastPhase": 2})
        if fight["id"] == 30:
            fight["phaseTransitions"] = ULATEK_TRANSITIONS
    return payload


LIVE_KEYS = ("id", "encounterID", "keystoneLevel", "startTime", "endTime")
"""What the live fight list says of a fight, beside whether it is still being uploaded."""


def _aura_table(actor_id: int) -> dict[str, Any]:
    aura = {
        "guid": 2825, "name": "Bloodlust", "totalUptime": 40_000, "totalUses": 1,
        "abilityIcon": "spell_nature_bloodlust.jpg",
        "bands": [{"startTime": 10_000 + actor_id, "endTime": 50_000}],
    }
    return {"reportData": {"report": {"onSelf": {"data": {"auras": [aura]}}}}}


def player_details(
    talents: dict[int, tuple[int, ...]], stats: dict[int, dict[str, Any]] | None = None
) -> dict[str, Any]:
    """What the API answers for the players' details, with these talent entries by actor id, and
    these stat blocks of its own spelling."""
    seats = [
        {"id": actor_id, "combatantInfo": {
            "talentTree": [{"id": entry, "nodeID": entry + 5, "rank": 1} for entry in entries],
            **({} if stats is None or actor_id not in stats else {"stats": stats[actor_id]}),
        }}
        for actor_id, entries in talents.items()
    ]
    roster = {"tanks": seats[:1], "healers": [], "dps": seats[1:]}
    return {"reportData": {"report": {"playerDetails": {"data": {"playerDetails": roster}}}}}


class LabApi:
    """The fixture's API: answers every operation the lab sends, and records each one.

    `refusals` maps an operation and a fight id to how many 429s it answers
    before it answers properly, and `outages` maps them to how many 520s. `malformed` maps
    them to how many answers come back with every field of the report null, as a query that
    failed on the API's side can, before a proper one; a report's own answers have fight id
    0. `private` makes the report answer as a private one does: a null report. `bossless`
    logs every fight as trash, encounterID 0, so the report holds no boss fight. `deaths`
    replaces the one death the fixture logs in every fight. `board` is the kill board it
    answers, by bracket, `BOARD` when not given.
    `names` renames actors in the reports it names, by report code and actor id, in the fight
    list and in the actor list alike. `realms` gives the players of the reports it names that
    realm, in the fight list, the one list that carries a server.
    `debuffs` is the players' debuff stream it answers, none when not given; `casts` and `hits`
    replace the casts and the hits it logs. `ulatek_difficulty` is fight 30's difficulty,
    Heroic as the core's fixture has it unless given; the shipped egg entry lists Mythic alone.
    `ends` moves the end of the fights it names, as a log still growing does.
    `enemy_debuffs` and `buffs` replace the debuffs on enemies and the buffs it logs in every
    fight, `enemy_debuff_rows` and `buff_rows` from the fight's start when not given.
    `cheats` is the players' debuff stream it answers to the filter of the cheat deaths, none when
    not given, and `talents` the talent entries of the players it lists, by actor id: its two,
    without a talent, when not given.
    `enemy_places` replaces the enemy casts it answers with the resource flag in every fight,
    `enemy_place_rows` from the fight's start when not given.
    `cost` is what each request adds to the points spent, after the reading its own answer
    carries, as Warcraft Logs bills one: nothing, when not given.
    `starts` moves the start of the reports it names, at zero otherwise, and `character` is what
    it answers about a character's ranked kills.
    """

    def __init__(
        self,
        spent: float = 100.0,
        refusals: dict[tuple[str, int], int] | None = None,
        outages: dict[tuple[str, int], int] | None = None,
        malformed: dict[tuple[str, int], int] | None = None,
        private: bool = False,
        bossless: bool = False,
        deaths: list[dict[str, Any]] | None = None,
        board: dict[int, list[dict[str, Any]]] | None = None,
        names: dict[str, dict[int, str]] | None = None,
        realms: dict[str, str] | None = None,
        debuffs: list[dict[str, Any]] | None = None,
        casts: list[dict[str, Any]] | None = None,
        hits: list[dict[str, Any]] | None = None,
        ulatek_difficulty: int | None = 4,
        ends: dict[int, int] | None = None,
        enemy_debuffs: list[dict[str, Any]] | None = None,
        buffs: list[dict[str, Any]] | None = None,
        enemy_places: list[dict[str, Any]] | None = None,
        cheats: list[dict[str, Any]] | None = None,
        talents: dict[int, tuple[int, ...]] | None = None,
        stats: dict[int, dict[str, Any]] | None = None,
        cost: float = 0.0,
        starts: dict[str, int] | None = None,
        character: dict[str, Any] | None = None,
    ) -> None:
        self.starts = dict(starts or {})
        self.character = character
        self.cost = cost
        self.cheats = [] if cheats is None else cheats
        self.talents: dict[int, tuple[int, ...]] = talents or {11: (), 12: ()}
        self.stats = stats
        self.enemy_places = enemy_places
        self.enemy_debuffs = enemy_debuffs
        self.buffs = buffs
        self.ulatek_difficulty = ulatek_difficulty
        self.ends = dict(ends or {})
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.spent = spent
        self.refusals = dict(refusals or {})
        self.outages = dict(outages or {})
        self.malformed = dict(malformed or {})
        self.private = private
        self.bossless = bossless
        self.deaths = DEATH_ROWS if deaths is None else deaths
        self.board = BOARD if board is None else board
        self.names = dict(names or {})
        self.realms = dict(realms or {})
        self.debuffs = [] if debuffs is None else debuffs
        self.casts = CAST_ROWS if casts is None else casts
        self.hits = HIT_ROWS if hits is None else hits

    def operations(self) -> list[str]:
        return [name for name, _ in self.calls]

    def operations_of(self, fight_id: int) -> list[str]:
        return [name for name, variables in self.calls if variables.get("fightId") == fight_id]

    def _renamed(
        self, actors: list[dict[str, Any]], variables: dict[str, Any]
    ) -> list[dict[str, Any]]:
        code = str(variables.get("code"))
        names = self.names.get(code, {})
        realm = self.realms.get(code)
        return [
            {
                **actor,
                "name": names.get(int(actor["id"]), actor["name"]),
                **({"server": realm} if realm is not None and "server" in actor else {}),
            }
            for actor in actors
        ]

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        if self.private and name in ("Fights", "LiveFights"):
            return {"reportData": {"report": None}}
        if name == "LiveFights":
            fights = self._answer("Fights", variables)["reportData"]["report"]["fights"]
            return {"reportData": {"report": {"fights": [
                {**{key: fight.get(key) for key in LIVE_KEYS}, "inProgress": False}
                for fight in fights
            ]}}}
        if name == "RateLimit":
            return {}
        if name == "CharacterKills":
            assert self.character is not None, "the test names no character's answer"
            return self.character
        if name in ("EncounterZone", "KillBoard"):
            return board_answer(self.board, name, variables)
        if name == "Fights":
            payload = _fights(variables)
            report = payload["reportData"]["report"]
            report["startTime"] = self.starts.get(str(variables["code"]), report["startTime"])
            for fight in report["fights"]:
                if fight["id"] == 30:
                    fight["difficulty"] = self.ulatek_difficulty
                if fight["id"] in self.ends:
                    fight["endTime"] = self.ends[fight["id"]]
            if self.bossless:
                for fight in report["fights"]:
                    fight["encounterID"] = 0
            report["masterData"]["actors"] = self._renamed(
                report["masterData"]["actors"], variables
            )
            return payload
        if name == "Casts":
            return raid_events(self.casts)
        if name == "PlayerDebuffs":
            is_cheats = variables["filter"] == debuff_filter(load_cheat_deaths())
            return raid_events(self.cheats if is_cheats else self.debuffs)
        if name == "PlayerDetails":
            return player_details(self.talents, self.stats)
        if name == "Deaths":
            return raid_events(self.deaths)
        if name == "Healing":
            return raid_events(HEALING_ROWS)
        if name == "Resurrects":
            return raid_events(RESURRECT_ROWS)
        if name == "DamageTakenPositions":
            return raid_events(self.hits)
        if name == "Actors":
            actors = self._renamed(ACTOR_ROWS, variables)
            return {"reportData": {"report": {"masterData": {"actors": actors}}}}
        if name == "DamageDone":
            return raid_events(_damage_done_rows(int(variables["startTime"])))
        if name == "DamageDonePlaces":
            rows = _damage_done_rows(int(variables["startTime"]))
            return raid_events([_placed(row) for row in rows])
        if name == "EnemyBuffs":
            return raid_events(enemy_buff_rows(int(variables["startTime"])))
        if name == "EnemyDeaths":
            return raid_events(_enemy_death_rows(int(variables["startTime"])))
        if name == "EnemyDebuffs":
            if self.enemy_debuffs is not None:
                return raid_events(self.enemy_debuffs)
            return raid_events(enemy_debuff_rows(int(variables["startTime"])))
        if name == "PlayerBuffs":
            if self.buffs is not None:
                return raid_events(self.buffs)
            return raid_events(buff_rows(int(variables["startTime"])))
        if name == "EnemyCastPositions":
            if self.enemy_places is not None:
                return raid_events(self.enemy_places)
            return raid_events(enemy_place_rows(int(variables["startTime"])))
        if name == "AuraTable":
            return _aura_table(int(variables["actorId"]))
        return raid_payload(name, variables)

    def source(self, asked: list[tuple[str, dict[str, Any]]]) -> Execute:
        """The fixture as a plain payload source, with no client between: each request's
        query text and variables are recorded in `asked`, in the order they came."""

        def answer(query: str, variables: dict[str, Any]) -> dict[str, Any]:
            name = operation_name(query)
            assert name is not None
            asked.append((query, dict(variables)))
            return self._answer(name, variables)

        return answer

    def handler(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        body = json.loads(request.content)
        name = operation_name(body["query"])
        assert name is not None
        variables: dict[str, Any] = body["variables"]
        self.calls.append((name, variables))
        asked = (name, int(variables.get("fightId", 0)))
        if self.refusals.get(asked, 0) > 0:
            self.refusals[asked] -= 1
            return httpx.Response(429)
        if self.outages.get(asked, 0) > 0:
            self.outages[asked] -= 1
            return httpx.Response(520)
        quota = {"limitPerHour": 3600, "pointsSpentThisHour": self.spent, "pointsResetIn": 600}
        self.spent += self.cost
        answer = self._answer(name, variables)
        if self.malformed.get(asked, 0) > 0:
            self.malformed[asked] -= 1
            answer = {"reportData": {"report": dict.fromkeys(answer["reportData"]["report"])}}
        data = {**answer, "rateLimitData": quota}
        return httpx.Response(200, json={"data": data})

    def client(
        self, sleeps: list[float] | None = None, now: list[float] | None = None
    ) -> WclClient:
        """A real client over this fixture, whose own waits are recorded, never slept.

        Its clock stands still at zero, so every quota reading stays as fresh as
        when it arrived. Given `now`, the clock reads `now[0]` instead, and each of
        the client's own waits moves it on, as a real wait would.
        """
        waits = sleeps if sleeps is not None else []
        clock = now if now is not None else [0.0]
        moves = now is not None

        def wait(seconds: float) -> None:
            waits.append(seconds)
            if moves:
                clock[0] += seconds

        http = httpx.Client(transport=httpx.MockTransport(self.handler))
        return WclClient(
            TokenProvider("id", "secret", http), http, sleep=wait, clock=lambda: clock[0]
        )


def stored_document(path: Path) -> dict[str, Any]:
    """What a stream's file holds, compressed or not."""
    raw = path.read_bytes()
    document: dict[str, Any] = json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)
    return document


def store_document(path: Path, document: dict[str, Any]) -> None:
    """Write a stream's file by hand, compressed where its name says so."""
    raw = json.dumps(document).encode("utf-8")
    path.write_bytes(gzip.compress(raw) if path.suffix == ".gz" else raw)


def uncompressed(path: Path) -> Path:
    """Put a compressed stream back in the plain JSON file it was once kept in, and say where."""
    plain = path.with_suffix("")
    plain.write_bytes(gzip.decompress(path.read_bytes()))
    path.unlink()
    return plain


def provisioned(
    root: Path, fight_ids: Sequence[int] = (22,), api: LabApi | None = None,
    side: Side = "ours",
) -> RawStore:
    """A raw store holding the fixture's pulls, provisioned the way the command does it."""
    store = RawStore(root)
    provision_report(
        (api or LabApi()).client(), store, CODE, fight_ids=fight_ids, side=side,
        sleep=lambda _: None,
    )
    return store


def as_it_was_before(raw: Path, side: Side, fight_id: int = 22) -> RawStore:
    """A store holding the pull with its damage asked for without the places, as every pull was
    fetched before the lab asked for them."""
    store = provisioned(raw, side=side, fight_ids=(fight_id,))
    entries = store.entries(side, CODE, fight_id, "DamageDonePlaces")
    assert entries
    bare = [
        {key: value for key, value in event.items() if key not in ("resourceActor", "x", "y")}
        for entry in entries
        for event in entry.payload["reportData"]["report"]["events"]["data"]
    ]
    payload = {"reportData": {"report": {"events": {"data": bare, "nextPageTimestamp": None}}}}
    store.save(side, [
        RawEntry(DAMAGE_DONE_QUERY, entries[0].variables, payload, entries[0].fetched_at)
    ])
    (raw / side / CODE / str(fight_id) / "DamageDonePlaces.json.gz").unlink()
    return store

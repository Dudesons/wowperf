# ABOUTME: Dispatch tests for the wowperf CLI, driven through Typer's CliRunner.
# ABOUTME: Exercises argument parsing, error reporting and quota logging; makes no network call.

import json
import re
import time
from pathlib import Path
from typing import Any, cast

import httpx
import pytest
from typer.testing import CliRunner

from tests.adapters.render.test_html_invariants import player_cards
from wowperf.adapters.cache.disk import DiskCache
from wowperf.adapters.config.toml import (
    load_aura_groups,
    load_consumable_buffs,
    load_consumables,
    load_raid_cooldowns_given_back,
    load_slot_names,
)
from wowperf.adapters.wcl.auth import TokenProvider
from wowperf.adapters.wcl.client import RateLimit, RateLimitExceeded, WclClient
from wowperf.adapters.wcl.cost import CostLedger
from wowperf.adapters.wcl.encounter_rankings import WclEncounterRankingRepository
from wowperf.adapters.wcl.ranking_repository import WclRankingRepository
from wowperf.adapters.wcl.rankings import bracket_for
from wowperf.adapters.wcl.repository import WclRunRepository
from wowperf.cli import (
    FINDINGS_ARE_RANKED_NOT_ADDITIVE,
    PROGRESSION_FINDINGS_ARE_RANKED_NOT_ADDITIVE,
    RAID_FINDINGS_ARE_RANKED_NOT_ADDITIVE,
    RequestedPlayer,
    _cost_breakdown,
    _fetch_parse_auras,
    _quota_sentence,
    _resolve_player,
    _roster_hint,
    _samples,
    app,
    build_icons,
    load_encounter_with_auras,
    load_run_with_auras,
)
from wowperf.domain.analysis.encounter_service import analyse_encounter
from wowperf.domain.analysis.roster import display_names
from wowperf.domain.analysis.spikes import SPIKES_ID, UNAVAILABLE_ID
from wowperf.domain.auras import Aura, PlayerAuras
from wowperf.domain.comparison.alignment import Alignment
from wowperf.domain.comparison.measures import AbilityRate, PlayerMeasures, Stretch, Verdict
from wowperf.domain.comparison.raid_reference import RaidParseRow
from wowperf.domain.comparison.sample import SAMPLE_SIZE, ParseMember, ParseSample
from wowperf.domain.comparison.service import ComparisonSubject
from wowperf.domain.encounter import Encounter, LoadedEncounter
from wowperf.domain.model import LoadedRun, Player, Run
from wowperf.domain.report.frame import NO_COMPARISON_RAN, NOT_REQUESTED
from wowperf.domain.report.ledger import DECOMPOSITION_IDS, NESTS_INSIDE
from wowperf.domain.report.model import ReferenceRecord
from wowperf.domain.report.players import slugs_by_actor

runner = CliRunner()

FIXTURE = Path(__file__).parent / "adapters" / "wcl" / "fixtures" / "report_fights.json"

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def plain(output: str) -> str:
    """Command output with Rich's styling removed, so that a search reads the text.

    Rich colourises whenever it believes it is writing to a terminal, and under
    GitHub Actions it believes that however the output is captured. It styles an
    option by splitting it: `--fight` reaches the buffer as escape codes wrapped
    around `--` and around `fight`, which no plain substring or regex finds. An
    assertion that a flag is offered then fails, and one that a flag is absent
    passes without ever having looked.
    """
    return ANSI.sub("", output)


def quota_response(spent: float) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "data": {
                "rateLimitData": {
                    "limitPerHour": 3600,
                    "pointsSpentThisHour": spent,
                    "pointsResetIn": 900,
                }
            }
        },
    )


def operation_name(query: str) -> str:
    """The GraphQL operation name.

    Every query also selects `rateLimitData`, so only the name distinguishes
    a quota read from a real query that happens to carry its own reading. An
    operation takes variables or it does not, so the name ends at whichever of
    `(` or `{` follows it.
    """
    return query.split("query ")[1].split("(")[0].split("{")[0].strip()


def build_transport(
    quota: list[float], step: float = 1.0, readings: list[float] | None = None
) -> httpx.MockTransport:
    """Answer the fights query from the fixture and report a rising point count.

    Every response carries a quota block, as the live API's do when each query
    selects one: the explicit reads report `quota` in order, and each real query
    reports a counter climbing from the first of them by `step` -- or, given
    `readings`, the next of those in order, so that a run can cross the reset.
    """
    running = quota[0] if quota else 0.0

    def carrying_quota(payload: dict[str, Any]) -> httpx.Response:
        nonlocal running
        running = readings.pop(0) if readings is not None else running + step
        return httpx.Response(
            200,
            json={
                "data": {
                    **payload,
                    "rateLimitData": {
                        "limitPerHour": 3600,
                        "pointsSpentThisHour": running,
                        "pointsResetIn": 900,
                    },
                }
            },
        )

    fights = json.loads(FIXTURE.read_text(encoding="utf-8"))
    affixes: dict[str, Any] = {
        "gameData": {
            "affixes": [{"id": 9, "name": "Tyrannical"}, {"id": 10, "name": "Fortified"}]
        }
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        name = operation_name(json.loads(request.content)["query"])
        if name == "RateLimit":
            return quota_response(quota.pop(0))
        return carrying_quota(affixes if name == "Affixes" else fights)

    return httpx.MockTransport(handler)


@pytest.fixture
def wired_cli(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Point the CLI at a mock transport, keeping the real wiring otherwise intact."""
    transport = build_transport([100.0, 112.5])
    real_client = httpx.Client

    def fake_client(*args: Any, **kwargs: Any) -> httpx.Client:
        return real_client(transport=transport)

    monkeypatch.setattr(httpx, "Client", fake_client)
    monkeypatch.setenv("WCL_CLIENT_ID", "id")
    monkeypatch.setenv("WCL_CLIENT_SECRET", "secret")


def test_fetch_help_exits_cleanly() -> None:
    result = runner.invoke(app, ["fetch", "--help"])
    assert result.exit_code == 0
    assert "report" in result.output.lower()
    assert "--fight" in plain(result.output)
    assert "--cache-dir" in plain(result.output)


def test_top_level_help_lists_fetch_as_a_subcommand() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "Commands" in result.output
    assert "fetch" in result.output


def test_raid_is_a_subcommand_of_its_own() -> None:
    result = runner.invoke(app, ["raid", "--help"])
    assert result.exit_code == 0
    assert "--fight" in plain(result.output)
    assert "--out" in plain(result.output)
    assert "Traceback" not in result.output


def test_the_keystone_flags_are_not_offered_by_raid() -> None:
    """`raid` is a sibling of `analyze`, not a copy of it.

    --throughput-ceiling ranks pulls worth a cooldown, which a boss fight has
    none of. Offering a flag that cannot work is worse than not offering it.
    """
    offered = plain(runner.invoke(app, ["raid", "--help"]).output)
    assert "--fight" in offered, "the guard below proves nothing against empty output"
    assert "--throughput-ceiling" not in offered


@pytest.mark.usefixtures("wired_cli")
def test_raid_on_a_keystone_report_names_the_command_that_does_handle_it(
    tmp_path: Path,
) -> None:
    """`wired_cli`'s mock transport serves a Mythic+ report.

    Pointing `raid` at one is the mistake a reader will actually make, and the
    error has to be a signpost rather than a complaint.

    `--cache-dir` must be given explicitly: `wired_cli` takes a `tmp_path` of
    its own but never wires it to the cache directory, so a bare invocation
    here would fetch the report for real and cache the response under this
    repository's own `cache/`, gitignored but real, rather than in a
    directory pytest cleans up.
    """
    result = runner.invoke(
        app, ["raid", "abc123", "--cache-dir", str(tmp_path / "cache")]
    )

    assert result.exit_code != 0
    assert "analyze" in plain(result.output)
    assert "Traceback" not in result.output


RAID_REPORT_CODE = "abc123"
RAID_FIGHT_ID = 22
RAID_ENCOUNTER_ID = 3421
RAID_DIFFICULTY = 5
RAID_SIZE = 20
RAID_REFERENCE_CODE = "refcode1"
RAID_REFERENCE_FIGHT = 5

RAID_WIPE_FIGHT_ID = 30
PACE_BOSS_GAME_ID = 950
PACE_BOSS_OUR_ACTOR_ID = 61
PACE_BOSS_REFERENCE_ACTOR_ID = 62
KILL_BOSS_GAME_ID = 951
KILL_BOSS_OUR_ACTOR_ID = 71
KILL_BOSS_REFERENCE_ACTOR_ID = 72
RAID_REFERENCE_PLAYER_ACTOR_ID = 63
"""One reference kill's Mage/Arcane player -- the same class and spec as
`RAID_ROSTER[0]` (Emberkin), so the per-player pace comparison has a peer to
pool. Distinct from every boss actor id above: `build_player_boss_damage`
splits a graph's series by whichever id it carries, and a shared id would
read the boss's own damage as a player's."""
"""The wipe fight's boss (named "Ula'tek", matching `_raid_fights_payload`'s
own wipe fight) as the pace comparison's own queries find it: one game id
shared by our actor and the reference kill's, and distinct actor ids on each
side -- the join `find_bosses` and the reference-fight lookup are meant
to make, not one a shared id could pass by accident."""
RAID_PARSE_CODES = ("refpa", "refpb", "refpc", "refpd", "refpe")
RAID_PARSE_FIGHT = 8
RAID_PARSE_CHARACTER = "Кириллица"
"""Who the parse leaderboard names on every reference kill.

Not one of our own roster's names, or `_parse_samples` would drop each
reference as a run of our own -- and the sample would be empty for a reason no
assertion below is about."""

RAID_PARSE_ABILITY = 900
RAID_PARSE_ABILITY_THEIRS = 901
RAID_PARSE_AURA = 800

RAID_ROSTER: tuple[dict[str, Any], ...] = (
    {"actor_id": 11, "name": "Emberkin", "class_name": "Mage", "spec": "Arcane", "item_level": 700},
    {
        "actor_id": 12, "name": "Stonewake", "class_name": "Warrior",
        "spec": "Protection", "item_level": 702,
    },
    {"actor_id": 13, "name": "Bríala", "class_name": "Priest", "spec": "Holy", "item_level": 705},
)
"""The report owner and two teammates, so a run has more than one subject to
choose between and `--all-players` differs visibly from the default."""

RAID_ROSTER_SLUGS = slugs_by_actor(tuple(Player(**player) for player in RAID_ROSTER))
"""Every `RAID_ROSTER` member's fragment id, minted the one way `cli.py` mints one."""

RAID_SHARED_SPEC_ROSTER: tuple[dict[str, Any], ...] = (
    {
        "actor_id": 11, "name": "Emberkin", "class_name": "Evoker",
        "spec": "Devastation", "item_level": 700,
    },
    {
        "actor_id": 12, "name": "Stonewake", "class_name": "Evoker",
        "spec": "Devastation", "item_level": 702,
    },
    {"actor_id": 13, "name": "Bríala", "class_name": "Priest", "spec": "Holy", "item_level": 705},
)
"""Three players holding two distinct class-and-specialisation pairs.

The counts differ on purpose, and that is the whole test: at three players and
three pairs, a command drawing one sample per player and a command drawing one
per specialisation issue the same number of queries, and an assertion on that
number would pass for either."""


def _raid_fights_payload(roster: tuple[dict[str, Any], ...] = RAID_ROSTER) -> dict[str, Any]:
    """Our own report: one boss killed, and one attempt on another boss that was not.

    The wipe is a fight of this same report rather than a fixture of its own,
    because that is how a raid night logs: `--fight` picks between them, and
    `Report.rankings` answers for one and not the other.
    """
    def a_fight(fight_id: int, **overrides: Any) -> dict[str, Any]:
        return {
            "id": fight_id,
            "name": "The Twin Fangs",
            "encounterID": RAID_ENCOUNTER_ID,
            "keystoneLevel": None,
            "difficulty": RAID_DIFFICULTY,
            "size": RAID_SIZE,
            "kill": True,
            "fightPercentage": 0.01,
            "startTime": 1_000,
            "endTime": 375_000,
            "friendlyPlayers": [p["actor_id"] for p in roster],
            "friendlySpecs": [p["spec"] for p in roster],
            "friendlyItemLevels": [p["item_level"] for p in roster],
            **overrides,
        }

    return {
        "reportData": {
            "report": {
                "code": RAID_REPORT_CODE,
                "title": "Raid Night",
                "startTime": 0,
                "endTime": 700_000,
                "owner": {"name": roster[0]["name"].lower()},
                "fights": [
                    a_fight(
                        RAID_FIGHT_ID,
                        enemyNPCs=[{"id": KILL_BOSS_OUR_ACTOR_ID, "gameID": KILL_BOSS_GAME_ID}],
                    ),
                    a_fight(
                        RAID_WIPE_FIGHT_ID,
                        name="Ula'tek",
                        encounterID=RAID_ENCOUNTER_ID + 71,
                        kill=False,
                        fightPercentage=16.49,
                        startTime=400_000,
                        endTime=700_000,
                        enemyNPCs=[{"id": PACE_BOSS_OUR_ACTOR_ID, "gameID": PACE_BOSS_GAME_ID}],
                    ),
                ],
                "masterData": {
                    "actors": [
                        {
                            "id": p["actor_id"], "name": p["name"],
                            "subType": p["class_name"], "server": "Hyjal",
                        }
                        for p in roster
                    ]
                },
            }
        }
    }


def _raid_reference_fights_payload(code: str) -> dict[str, Any]:
    """One reference kill of the same boss, in somebody else's report.

    Its fight runs 300 seconds against our own 374, and its roster names one
    player. Both matter: a reference sharing our denominator would make every
    rate `count / seconds * 60` compares a comparison of two counts, and a
    roster that does not name the leaderboard row's character is a member whose
    own casts can never be found.
    """
    return {
        "reportData": {
            "report": {
                "code": code,
                "title": "Somebody Else's Raid Night",
                "startTime": 0,
                "endTime": 500_000,
                "owner": {"name": RAID_PARSE_CHARACTER.lower()},
                "fights": [
                    {
                        "id": RAID_PARSE_FIGHT,
                        "name": "The Twin Fangs",
                        "encounterID": RAID_ENCOUNTER_ID,
                        "keystoneLevel": None,
                        "difficulty": RAID_DIFFICULTY,
                        "size": RAID_SIZE,
                        "kill": True,
                        "fightPercentage": 0.01,
                        "startTime": 2_000,
                        "endTime": 302_000,
                        "friendlyPlayers": [55],
                        "friendlySpecs": ["Arcane"],
                        "friendlyItemLevels": [710],
                    },
                ],
                "masterData": {
                    "actors": [
                        {
                            "id": 55, "name": RAID_PARSE_CHARACTER,
                            "subType": "Mage", "server": "Hyjal",
                        }
                    ]
                },
            }
        }
    }


def _raid_parse_row(code: str, amount: float) -> dict[str, Any]:
    """One row of a raid specialisation's parse leaderboard, as `build_raid_parse_rows`
    reads it. No `score`, `medal` or `affixes`: a raid row carries none."""
    return {
        "report": {"code": code, "fightID": RAID_PARSE_FIGHT, "startTime": 1},
        "name": RAID_PARSE_CHARACTER,
        "class": "Mage",
        "spec": "Arcane",
        "amount": amount,
        "duration": 300_000,
        "size": RAID_SIZE,
    }


# Five references, no two at the same throughput, so a median is a real
# choice among them rather than a number any one row could have supplied.
RAID_PARSE_AMOUNTS = (58_000.0, 62_000.0, 60_000.0, 65_000.0, 59_000.0)

BOSS_DPS_SHARE = 0.676
"""What `bossdps` measured as a share of `dps` for one run, design section 14
item 5. Used here only to keep the two boards from being the same numbers
twice: a fixture whose metrics agree cannot tell a command that read one board
for both from one that read each."""

RAID_OUR_DPS = 45_000.0
"""Our own throughput, below every row of the board above, so the title this
produces says "below" and would say something else if the median moved."""


def _reference_kill_row(
    report_code: str = RAID_REFERENCE_CODE,
    fight_id: int = RAID_REFERENCE_FIGHT,
    *,
    size: int = RAID_SIZE,
    duration_ms: int = 380_000,
    deaths: int = 1,
) -> dict[str, Any]:
    # No `difficulty` key: a live `fightRankings(metric: execution)` row never
    # carries one -- see `.claude/skills/wcl-api/SKILL.md`, "`fightRankings`
    # echoes no `difficulty` per row" -- so a fixture inventing one would be
    # exactly the defect that let this comparison ship broken against real
    # data.
    return {
        "report": {"code": report_code, "fightID": fight_id, "startTime": 1},
        "size": size,
        "duration": duration_ms,
        "deaths": deaths,
    }


def build_raid_transport(
    *,
    roster: tuple[dict[str, Any], ...] = RAID_ROSTER,
    kill_rankings: list[dict[str, Any]] | None = None,
    parse_rankings: list[dict[str, Any]] | None = None,
    ability_entries: list[dict[str, Any]] | None = None,
    our_ability_entries: list[dict[str, Any]] | None = None,
    broken_ability_reports: frozenset[tuple[str, int]] = frozenset(),
    broken_parse_reports: frozenset[str] = frozenset(),
    status_errors: dict[tuple[str, str], int] | None = None,
    death_events: list[dict[str, Any]] | None = None,
    calls: list[str] | None = None,
) -> httpx.MockTransport:
    """Answer every query `raid` issues for report abc123, fight 22 or fight 30.

    `kill_rankings` answers `EncounterKillRankings` with the rows given, in
    place of one matching reference kill -- a working comparison by default,
    the same convention `build_analyze_transport` uses for its own two
    leaderboards. Pass `[]` for a leaderboard with nothing to offer.

    `parse_rankings` does the same for `RaidCharacterRankings`, the parse axis's
    own leaderboard: five reference kills by default, whose `amount` differs
    per row and again per metric, so neither a median nor the two boards can be
    reproduced by reading one row or one board twice. Pass `[]` for a
    specialisation the board has nothing for.

    `ability_entries` answers a reference kill's `AbilityTakenTable`, and
    `our_ability_entries` answers our own report's. They differ by default --
    twenty landings of one ability against five -- so the mechanics comparison
    has a real difference to find rather than two identical tables, which would
    produce no finding and let a test asserting one pass only by never having
    one to assert about.

    `broken_ability_reports` names `(code, fight id)` pairs whose
    `AbilityTakenTable` request answers a GraphQL error instead of a table, so
    a caller can simulate a reference row whose ability table fails to load
    without the row itself failing to load. `broken_parse_reports` names report
    codes whose `Fights` request answers a null report, so a parse reference can
    fail to load at all. `status_errors` answers one request with a bare HTTP
    status instead, keyed by operation name and report code: a 500 is how one
    reference fails in transport, a 429 how the hourly budget runs out.

    `roster` is our own report's roster. `death_events` answers our own
    report's `Deaths` with the raw events given, in place of the default empty
    stream -- matching `build_analyze_transport`'s own parameter of the same
    name -- letting a caller put a real death, with a real killing blow, on
    the report a death card is built from. `calls` records every operation
    name this transport answers, in order -- requests, not calls into the
    repository: the reference cache answers a repeated query without one, so a
    count taken here is a count of distinct queries.
    """
    if kill_rankings is None:
        kill_rankings = [_reference_kill_row()]
    if parse_rankings is None:
        parse_rankings = [
            _raid_parse_row(code, amount)
            for code, amount in zip(RAID_PARSE_CODES, RAID_PARSE_AMOUNTS, strict=True)
        ]
    if ability_entries is None:
        ability_entries = [
            {"guid": 900, "name": "Venom Bolt", "hitCount": 5, "sources": [{"type": "Boss"}]}
        ]
    if our_ability_entries is None:
        our_ability_entries = [
            {"guid": 900, "name": "Venom Bolt", "hitCount": 20, "sources": [{"type": "Boss"}]}
        ]

    fights_payload = _raid_fights_payload(roster)
    reference_fights = {
        code: _raid_reference_fights_payload(code) for code in RAID_PARSE_CODES
    }
    abilities_payload: dict[str, Any] = {
        "reportData": {
            "report": {
                "masterData": {
                    "abilities": [
                        {"gameID": RAID_PARSE_ABILITY, "name": "Arcane Blast",
                         "icon": "spell_arcane.jpg"},
                        {"gameID": RAID_PARSE_ABILITY_THEIRS, "name": "Meteor",
                         "icon": "spell_meteor.jpg"},
                    ]
                }
            }
        }
    }
    empty_events: dict[str, Any] = {
        "reportData": {"report": {"events": {"data": [], "nextPageTimestamp": None}}}
    }
    deaths_payload: dict[str, Any] = {
        "reportData": {
            "report": {"events": {"data": death_events or [], "nextPageTimestamp": None}}
        }
    }
    damage_done_graph: dict[str, Any] = {
        "reportData": {
            "report": {"graph": {"data": {"series": [], "startTime": 1_000, "endTime": 375_000}}}
        }
    }
    def ability_taken_payload(entries: list[dict[str, Any]]) -> dict[str, Any]:
        return {"reportData": {"report": {"taken": {"data": {"entries": entries}}}}}
    broken_ability_response: dict[str, Any] = {
        "errors": [{"message": "no damage-taken table for this report"}]
    }
    rankings_payload: dict[str, Any] = {
        "worldData": {
            "encounter": {
                "id": RAID_ENCOUNTER_ID,
                "name": "The Twin Fangs",
                "fightRankings": {"page": 1, "hasMorePages": False, "rankings": kill_rankings},
            }
        }
    }
    talents_payload: dict[str, Any] = {
        "reportData": {
            "report": {
                "fights": [
                    {
                        "id": RAID_FIGHT_ID,
                        **{f"a{p['actor_id']}": "C4DAAAAA" for p in roster},
                        "a55": "C4DZZZZZ",
                    }
                ]
            }
        }
    }

    # The pace comparison's own three queries: a boss actor for each of the
    # report's two fights (named after the fight itself, `_raid_fights_payload`'s
    # own rule -- "Ula'tek" for the wipe, "The Twin Fangs" for the kill), a
    # reference fight naming both bosses by game id, and each side's boss-only
    # damage graph. Ours deals the boss far less than the reference every
    # second, so a fight reads as behind rather than landing on a state this
    # harness does not need to prove.
    npc_actors_payload: dict[str, Any] = {
        "reportData": {
            "report": {
                "masterData": {
                    "actors": [
                        {
                            "id": PACE_BOSS_OUR_ACTOR_ID, "gameID": PACE_BOSS_GAME_ID,
                            "name": "Ula'tek", "subType": "Boss",
                        },
                        {
                            "id": KILL_BOSS_OUR_ACTOR_ID, "gameID": KILL_BOSS_GAME_ID,
                            "name": "The Twin Fangs", "subType": "Boss",
                        },
                    ]
                }
            }
        }
    }

    def reference_fight_payload(fight_id: int) -> dict[str, Any]:
        # `friendlyPlayers`/`friendlySpecs` plus `masterData.actors` are the
        # roster the per-player pace comparison pools its peers from -- one
        # Mage/Arcane player per reference, the same pair `RAID_ROSTER[0]`
        # plays, so a wipe run has three same-pair peers across the three
        # reference kills the pace tests below name.
        return {
            "reportData": {
                "report": {
                    "fights": [
                        {
                            "id": fight_id, "startTime": 1_000, "endTime": 381_000,
                            "enemyNPCs": [
                                {"id": PACE_BOSS_REFERENCE_ACTOR_ID, "gameID": PACE_BOSS_GAME_ID},
                                {"id": KILL_BOSS_REFERENCE_ACTOR_ID, "gameID": KILL_BOSS_GAME_ID},
                            ],
                            "friendlyPlayers": [RAID_REFERENCE_PLAYER_ACTOR_ID],
                            "friendlySpecs": ["Arcane"],
                        }
                    ],
                    "masterData": {
                        "actors": [
                            {"id": RAID_REFERENCE_PLAYER_ACTOR_ID, "subType": "Mage"},
                        ]
                    },
                }
            }
        }

    def boss_damage_graph_payload(
        point_start: float,
        amount_per_second: float,
        *,
        player_actor_id: int | None = None,
        player_amount: float | None = None,
    ) -> dict[str, Any]:
        series = [
            {
                "id": "Total", "pointStart": point_start,
                "pointInterval": 1_000.0,
                "data": [amount_per_second] * 400,
            }
        ]
        if player_actor_id is not None:
            series.append(
                {
                    "id": player_actor_id, "pointStart": point_start,
                    "pointInterval": 1_000.0,
                    "data": [player_amount if player_amount is not None else amount_per_second]
                    * 400,
                }
            )
        return {
            "reportData": {
                "report": {
                    "graph": {
                        "data": {
                            "series": series
                        }
                    }
                }
            }
        }

    def cast_rows(
        actor_id: int, ability_id: int, count: int, first_ms: int
    ) -> list[dict[str, Any]]:
        return [
            {"type": "cast", "sourceID": actor_id, "abilityGameID": ability_id,
             "timestamp": first_ms + one * 1_000}
            for one in range(count)
        ]

    # Ten casts over our own 374-second fight against fourteen over the
    # reference's 300, which is 1.6 a minute against 2.8 -- past
    # RATE_GAP_MULTIPLE, and a figure neither side's count alone produces.
    # Meteor is cast only by the references, which is the missing-cast row.
    our_casts = cast_rows(roster[0]["actor_id"], RAID_PARSE_ABILITY, 10, 5_000)
    their_casts = cast_rows(55, RAID_PARSE_ABILITY, 14, 5_000) + cast_rows(
        55, RAID_PARSE_ABILITY_THEIRS, 4, 200_000
    )

    def aura_payload(uptime_ms: int, start_ms: int) -> dict[str, Any]:
        return {
            "reportData": {
                "report": {
                    "onSelf": {
                        "data": {
                            "auras": [
                                {
                                    "guid": RAID_PARSE_AURA,
                                    "name": "Arcane Surge",
                                    "totalUptime": uptime_ms,
                                    "totalUses": 1,
                                    "abilityIcon": "spell_surge.jpg",
                                    "bands": [
                                        {"startTime": start_ms,
                                         "endTime": start_ms + uptime_ms}
                                    ],
                                }
                            ],
                            "totalTime": uptime_ms,
                        }
                    }
                }
            }
        }

    def targets_payload(boss_total: int, add_total: int) -> dict[str, Any]:
        return {
            "reportData": {
                "report": {
                    "targets": {
                        "data": {
                            "entries": [
                                {"id": 57, "name": "The Twin Fangs", "type": "Boss",
                                 "total": boss_total},
                                {"id": 88, "name": "Venom Spitter", "type": "NPC",
                                 "total": add_total},
                            ]
                        }
                    }
                }
            }
        }

    def report_rankings_payload(fight_id: int, metric: str) -> dict[str, Any]:
        # A wipe returns no row at all, and no field on a row distinguishes the
        # two cases -- design section 14 item 7, measured 2026-09-14.
        if fight_id != RAID_FIGHT_ID:
            return {"reportData": {"report": {"rankings": {"data": []}}}}
        amount = RAID_OUR_DPS if metric == "dps" else RAID_OUR_DPS * BOSS_DPS_SHARE
        return {
            "reportData": {
                "report": {
                    "rankings": {
                        "data": [
                            {
                                "fightID": fight_id,
                                "difficulty": RAID_DIFFICULTY,
                                "partition": 2,
                                "size": RAID_SIZE,
                                "kill": True,
                                "roles": {
                                    "tanks": {"characters": []},
                                    "healers": {"characters": []},
                                    "dps": {
                                        "characters": [
                                            {
                                                "name": player["name"],
                                                "class": player["class_name"],
                                                "spec": player["spec"],
                                                "amount": amount,
                                                "rank": "~5764",
                                                "best": "~3746",
                                                "rankPercent": 62 if metric == "dps" else 48,
                                                "bracketPercent": 60,
                                                "totalParses": 31_004,
                                            }
                                            for player in roster
                                        ]
                                    },
                                },
                            }
                        ]
                    }
                }
            }
        }

    running = 100.0

    def answer(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        body = json.loads(request.content)
        name = operation_name(body["query"])
        if calls is not None:
            calls.append(name)
        variables = body.get("variables") or {}
        code = variables.get("code")
        if status_errors and (name, str(code)) in status_errors:
            return httpx.Response(status_errors[(name, str(code))])
        if name == "RateLimit":
            return httpx.Response(200, json={"data": {}})
        if name == "Fights":
            if code == RAID_REPORT_CODE:
                payload = fights_payload
            elif code in reference_fights and code not in broken_parse_reports:
                payload = reference_fights[code]
            else:
                payload = {"reportData": {"report": None}}
            return httpx.Response(200, json={"data": payload})
        if name == "Abilities":
            return httpx.Response(200, json={"data": abilities_payload})
        if name == "Talents":
            return httpx.Response(200, json={"data": talents_payload})
        if name == "DamageDoneGraph":
            return httpx.Response(200, json={"data": damage_done_graph})
        if name == "EncounterKillRankings":
            return httpx.Response(200, json={"data": rankings_payload})
        if name == "RaidCharacterRankings":
            amounts = (
                parse_rankings
                if variables.get("metric") == "dps"
                else [
                    {**row, "amount": row["amount"] * BOSS_DPS_SHARE} for row in parse_rankings
                ]
            )
            return httpx.Response(
                200,
                json={
                    "data": {
                        "worldData": {
                            "encounter": {
                                "id": RAID_ENCOUNTER_ID,
                                "name": "The Twin Fangs",
                                "characterRankings": {
                                    "page": 1, "hasMorePages": False, "rankings": amounts,
                                },
                            }
                        }
                    }
                },
            )
        if name == "ReportRankings":
            return httpx.Response(
                200,
                json={
                    "data": report_rankings_payload(
                        int(variables["fightId"]), str(variables["metric"])
                    )
                },
            )
        if name == "AuraTable":
            # A tenth of our fight against a half of theirs, so an uptime row
            # states a real gap rather than two equal shares.
            ours = code == RAID_REPORT_CODE
            return httpx.Response(
                200,
                json={"data": aura_payload(37_400 if ours else 150_000, 10_000)},
            )
        if name == "DamageDoneTargets":
            # 88% of ours into the boss against 94% of theirs: a difference
            # neither side's own total states on its own.
            ours = code == RAID_REPORT_CODE
            return httpx.Response(
                200,
                json={
                    "data": targets_payload(880_000_000, 120_000_000)
                    if ours
                    else targets_payload(470_000_000, 30_000_000)
                },
            )
        if name == "AbilityTakenTable":
            key = (code, variables.get("fightId"))
            if key in broken_ability_reports:
                return httpx.Response(200, json=broken_ability_response)
            entries = our_ability_entries if code == RAID_REPORT_CODE else ability_entries
            return httpx.Response(200, json={"data": ability_taken_payload(entries)})
        if name == "Casts":
            rows = our_casts if code == RAID_REPORT_CODE else their_casts
            return httpx.Response(
                200,
                json={
                    "data": {
                        "reportData": {
                            "report": {"events": {"data": rows, "nextPageTimestamp": None}}
                        }
                    }
                },
            )
        if name == "NpcActors":
            return httpx.Response(200, json={"data": npc_actors_payload})
        if name == "ReferenceFight":
            return httpx.Response(
                200, json={"data": reference_fight_payload(int(variables["fightId"]))}
            )
        if name == "BossDamageGraph":
            ours = code == RAID_REPORT_CODE
            amount = 5.0 if ours else 50.0
            player_actor_id = (
                roster[0]["actor_id"] if ours else RAID_REFERENCE_PLAYER_ACTOR_ID
            )
            return httpx.Response(
                200,
                json={
                    "data": boss_damage_graph_payload(
                        float(variables["startTime"]), amount,
                        player_actor_id=player_actor_id, player_amount=amount,
                    )
                },
            )
        if name == "Deaths":
            return httpx.Response(200, json={"data": deaths_payload})
        return httpx.Response(200, json={"data": empty_events})

    def handler(request: httpx.Request) -> httpx.Response:
        """Every answer leaves carrying a quota block, as the live API's do."""
        nonlocal running
        response = answer(request)
        if response.status_code != httpx.codes.OK:
            # A bare status carries no JSON to add a block to.
            return response
        payload = response.json()
        data = payload.get("data")
        if not isinstance(data, dict) or "rateLimitData" in data:
            return response
        running += 1.0
        data["rateLimitData"] = {
            "limitPerHour": 3600,
            "pointsSpentThisHour": running,
            "pointsResetIn": 900,
        }
        return httpx.Response(200, json=payload)

    return httpx.MockTransport(handler)


def run_raid(
    tmp_path: Path, *extra_args: str, fight_id: int = RAID_FIGHT_ID, **transport_kwargs: Any
) -> Any:
    """Invoke `raid abc123 --fight 22` against the mock transport.

    `fight_id` picks the other fight of the same report -- the attempt that did
    not kill -- without any other part of the fixture changing.
    """
    transport = build_raid_transport(**transport_kwargs)
    real_client = httpx.Client

    def fake_client(*args: Any, **kwargs: Any) -> httpx.Client:
        return real_client(transport=transport)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(httpx, "Client", fake_client)
        mp.setenv("WCL_CLIENT_ID", "id")
        mp.setenv("WCL_CLIENT_SECRET", "secret")
        return runner.invoke(
            app,
            [
                "raid", RAID_REPORT_CODE, "--fight", str(fight_id),
                "--cache-dir", str(tmp_path / "cache"),
                "--out", str(tmp_path / "out"),
                *extra_args,
            ],
        )


def written_raid_findings(tmp_path: Path) -> dict[str, Any]:
    """Read back the single findings file `raid` wrote under `tmp_path/out`."""
    [written] = (tmp_path / "out").glob("*.findings.json")
    return cast(dict[str, Any], json.loads(written.read_text(encoding="utf-8")))


def test_the_raid_flags_no_longer_announce_themselves_as_inert() -> None:
    # Read from the command's own help rather than from cli.py's source: typer
    # infers `--player` from the parameter name, so the string is not in the
    # source at all. `plain` strips the box-drawing Rich wraps help text in.
    help_text = plain(CliRunner().invoke(app, ["raid", "--help"]).output)
    assert "not yet implemented" not in help_text.lower()


def test_raid_all_players_does_not_promise_a_comparison_it_cannot_narrow() -> None:
    """The flag names players in the findings file; it narrows nothing.

    The mechanics comparison is drawn once for the whole encounter --
    `analyse_encounter` hands `compare_mechanics` one raid-wide ability-taken
    table and one scope -- so "Compare every player in the run", which is true
    of `analyze`, arrived here by copy as a promise this command cannot keep.

    Asserted on single tokens: Rich wraps an option's help at the terminal
    width, so a phrase spanning a wrap can never be found in the output at all,
    and the `not in` half would pass without having looked at anything.
    """
    help_text = plain(CliRunner().invoke(app, ["raid", "--help"]).output)
    assert "--all-players" in help_text, "the flag itself must be documented"
    assert "raid-wide" in help_text
    assert "Compare" not in help_text, "the raid help offers a per-player comparison"


def test_no_compare_writes_a_findings_file_that_compared_nothing(tmp_path: Path) -> None:
    """The flag has to be observable in the artefact, not only in the absence of
    a network call a unit test cannot see. The fixture's default leaderboard
    carries a real, matching reference kill, so a `--no-compare` that quietly
    fetched it anyway would still show up here.
    """
    result = run_raid(tmp_path, "--no-compare")

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    assert payload["comparison"]["compared"] is False
    assert payload["comparison"]["references"] == []


def test_raid_compares_against_the_execution_leaderboard_sample(tmp_path: Path) -> None:
    """Without `--no-compare`, the one matching reference kill the fixture
    offers is fetched, weighed and recorded."""
    result = run_raid(tmp_path)

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    assert payload["comparison"]["compared"] is True
    assert payload["comparison"]["sample_size"] == {
        "mechanics": 1, "parse": {"Emberkin": 5}
    }
    [record] = [
        one for one in payload["comparison"]["references"] if one["axis"] == "mechanics"
    ]
    assert record["axis"] == "mechanics"
    assert record["report_code"] == RAID_REFERENCE_CODE
    assert record["fight_id"] == RAID_REFERENCE_FIGHT
    assert record["loaded"] is True


def test_a_reference_kill_matching_our_own_report_is_excluded(tmp_path: Path) -> None:
    """Comparing a kill against itself would report a perfect match and teach
    the reader nothing, so the leaderboard's own row for this report and fight
    is recorded but never counted toward the sample."""
    result = run_raid(
        tmp_path,
        kill_rankings=[
            _reference_kill_row(RAID_REPORT_CODE, RAID_FIGHT_ID),
            _reference_kill_row(),
        ],
    )

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    assert payload["comparison"]["sample_size"] == {
        "mechanics": 1, "parse": {"Emberkin": 5}
    }
    references = [one for one in payload["comparison"]["references"] if one["axis"] == "mechanics"]
    assert len(references) == 2
    reasons = {record["report_code"]: record["reason"] for record in references}
    assert reasons[RAID_REPORT_CODE] == "this is the run under analysis"


def test_a_discarded_reference_kill_is_refilled_from_the_rows_behind_it(
    tmp_path: Path,
) -> None:
    """A discard must cost the sample nothing while the leaderboard has more.

    The page below holds eight rows at our own size -- three more than
    SAMPLE_SIZE -- and two are discarded after the size filter has already run:
    the first is this very report and fight, and one further down answers its
    ability table with an error. Slicing to SAMPLE_SIZE before the loop hands
    it five rows, two of which never become members, and the sample comes out
    at three though the leaderboard offered enough. Every matching row reaches
    the loop instead, and it stops once it holds SAMPLE_SIZE.

    The cap still holds: the eighth row is never weighed at all, so the break
    caps the fetches exactly as the old slice did.

    Size-matching rows are scarce in practice (measured 2026-09-14: none on one
    live kill's leaderboard page, two on a wipe's), so this is most of a sample
    rather than a rounding error.
    """
    broken_code = "refbroken"
    result = run_raid(
        tmp_path,
        kill_rankings=[
            _reference_kill_row(RAID_REPORT_CODE, RAID_FIGHT_ID),
            _reference_kill_row("refa", 1),
            _reference_kill_row(broken_code, 2),
            _reference_kill_row("refc", 3),
            _reference_kill_row("refd", 4),
            _reference_kill_row("refe", 5),
            _reference_kill_row("reff", 6),
            _reference_kill_row("refbeyond", 7),
        ],
        broken_ability_reports=frozenset({(broken_code, 2)}),
    )

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    assert payload["comparison"]["sample_size"] == {
        "mechanics": SAMPLE_SIZE, "parse": {"Emberkin": 5}
    }
    references = [one for one in payload["comparison"]["references"] if one["axis"] == "mechanics"]
    loaded = [
        record["report_code"] for record in references if record["loaded"] and not record["reason"]
    ]
    assert loaded == ["refa", "refc", "refd", "refe", "reff"]
    weighed = {record["report_code"] for record in references}
    assert "refbeyond" not in weighed, "a row past the cap was weighed and paid for"


def test_a_reference_kills_broken_ability_table_is_skipped_not_fatal(tmp_path: Path) -> None:
    """A row that fails to load is recorded, never fatal -- the whole comparison
    does not abort over one unreachable table."""
    result = run_raid(
        tmp_path,
        broken_ability_reports=frozenset({(RAID_REFERENCE_CODE, RAID_REFERENCE_FIGHT)}),
    )

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    assert payload["comparison"]["sample_size"] == {
        "mechanics": 0, "parse": {"Emberkin": 5}
    }
    [record] = [
        one for one in payload["comparison"]["references"] if one["axis"] == "mechanics"
    ]
    assert record["loaded"] is False
    assert record["reason"]


def test_raid_player_selects_the_subject_and_names_it_in_the_comparison(
    tmp_path: Path,
) -> None:
    result = run_raid(tmp_path, "--player", "Stonewake")

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    assert payload["player"] == "Stonewake"
    assert payload["comparison"]["players"] == ["Stonewake"]


def test_raid_all_players_lists_the_whole_roster_subject_first(tmp_path: Path) -> None:
    result = run_raid(tmp_path, "--all-players")

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    assert payload["player"] == "Emberkin"
    assert payload["comparison"]["players"] == ["Emberkin", "Stonewake", "Bríala"]


def test_an_unknown_player_name_is_refused_for_raid_too(tmp_path: Path) -> None:
    result = run_raid(tmp_path, "--player", "Nobodyhere")

    assert result.exit_code == 1
    assert "Pass --player with one of:" in result.output


def test_raid_names_both_damage_metrics_in_the_findings_file(tmp_path: Path) -> None:
    """A reader given one throughput figure cannot tell which metric it is.

    Measured 2026-09-14, the same tank read 59991.46 under `dps` and 44818.48
    under `bossdps`, and the two boards hold different reports entirely -- so
    the file says which metrics it reports and which single board the reference
    kills themselves were drawn from (Ruling R1).
    """
    result = run_raid(tmp_path)

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    assert payload["comparison"]["metrics"] == ["dps", "bossdps"]
    assert payload["comparison"]["sample_board"] == "dps"


def test_raid_records_where_the_partition_came_from(tmp_path: Path) -> None:
    """A kill's partition is the report's own; a wipe has no row to read it off.

    The two sources date differently -- one is this fight's, the other is a
    file with a verified-on date that a patch eventually invalidates -- so a
    reader has to be able to tell which was used.
    """
    kill = run_raid(tmp_path / "kill")
    wipe = run_raid(tmp_path / "wipe", fight_id=RAID_WIPE_FIGHT_ID)

    assert kill.exit_code == 0, kill.output
    assert wipe.exit_code == 0, wipe.output
    assert written_raid_findings(tmp_path / "kill")["partition_source"] == "report rankings"
    assert written_raid_findings(tmp_path / "wipe")["partition_source"] == "data/season.toml"


def test_raid_on_a_wipe_still_answers_with_the_internal_frame(tmp_path: Path) -> None:
    """Design 15's whole reason for building plan 2 first."""
    result = run_raid(tmp_path, fight_id=RAID_WIPE_FIGHT_ID)

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    ids = [one["id"] for one in payload["findings"]]
    slug = RAID_ROSTER_SLUGS[11]
    assert any(one.startswith("mechanics.") for one in ids)
    assert f"compare.parse.unavailable.{slug}" in ids
    assert not any(one.startswith("compare.rank") and "unavailable" not in one for one in ids)


def test_a_wipe_pays_for_no_parse_leaderboard_at_all(tmp_path: Path) -> None:
    """Withholding the *comparison* frame on a wipe is a saving, not only a sentence.

    Every external comparison reads either this report's own rankings row or a
    sample drawn against it, and a wipe has no row -- so a leaderboard query, a
    reference report and a target table would each be paid for and then thrown
    away.

    The roster's own aura table is not part of that comparison frame:
    `load_encounter_with_auras` runs right after the encounter loads, before the
    `if not no_compare` gate, because the held-or-faded split it feeds needs
    every player's bands whether or not this attempt has anything to compare
    against. So it still fires here, same as `load_run_with_auras` already does
    for a `--no-compare` run on the Mythic+ side.
    """
    calls: list[str] = []
    result = run_raid(tmp_path, fight_id=RAID_WIPE_FIGHT_ID, calls=calls)

    assert result.exit_code == 0, result.output
    assert "RaidCharacterRankings" not in calls
    assert "DamageDoneTargets" not in calls
    assert "AuraTable" in calls
    # The internal frame still paid for its own streams, so this is a narrowing
    # of what was fetched rather than a run that fetched nothing.
    assert "Casts" in calls
    assert "EncounterKillRankings" in calls


PACE_OPERATIONS = ("NpcActors", "ReferenceFight", "BossDamageGraph")


def test_a_wipe_run_writes_the_pace_finding_and_one_reference_per_mechanics_member(
    tmp_path: Path,
) -> None:
    """The wiring this task adds, seen through the artefact `analyse_encounter` writes.

    The references are the mechanics comparison's own accepted members, not
    every leaderboard row the mechanics loop looked at: the fixture's
    leaderboard also names this very report and fight, which the mechanics
    loop discards as a self-match, leaving one member. Passing the raw
    leaderboard rows instead of `mechanics_sample.members` would carry that
    discard through to the pace axis and record two, not one.
    """
    result = run_raid(
        tmp_path,
        fight_id=RAID_WIPE_FIGHT_ID,
        kill_rankings=[
            _reference_kill_row(RAID_REPORT_CODE, RAID_WIPE_FIGHT_ID),
            _reference_kill_row(),
        ],
    )

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    ids = [one["id"] for one in payload["findings"]]
    assert any(one.startswith("compare.pace.") for one in ids), ids
    assert payload["comparison"]["sample_size"]["mechanics"] == 1
    pace_records = [
        one for one in payload["comparison"]["references"] if one["axis"] == "pace"
    ]
    assert len(pace_records) == 1, pace_records


def test_a_kill_run_asks_for_each_of_the_pace_operations(tmp_path: Path) -> None:
    """A kill reads its damage pace against the reference kills, as a wipe does."""
    calls: list[str] = []
    result = run_raid(tmp_path, calls=calls)

    assert result.exit_code == 0, result.output
    for operation in PACE_OPERATIONS:
        assert operation in calls, (operation, calls)


def test_a_kill_reads_its_damage_pace_and_its_time_against_the_kills(tmp_path: Path) -> None:
    result = run_raid(tmp_path)

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    ids = [one["id"] for one in payload["findings"]]
    assert "compare.pace.boss" in ids
    assert "compare.kill.time" in ids
    assert "compare.pace.projection" not in ids
    assert "compare.pace.player" not in " ".join(ids)


def test_no_compare_on_a_kill_asks_for_none_of_the_pace_operations(tmp_path: Path) -> None:
    calls: list[str] = []
    result = run_raid(tmp_path, "--no-compare", calls=calls)

    assert result.exit_code == 0, result.output
    assert not any(one in PACE_OPERATIONS for one in calls), calls
    payload = written_raid_findings(tmp_path)
    ids = [one["id"] for one in payload["findings"]]
    assert not any(one.startswith("compare.pace.") for one in ids), ids


def test_no_compare_on_a_wipe_asks_for_none_of_the_pace_operations(tmp_path: Path) -> None:
    calls: list[str] = []
    result = run_raid(tmp_path, "--no-compare", fight_id=RAID_WIPE_FIGHT_ID, calls=calls)

    assert result.exit_code == 0, result.output
    assert not any(one in PACE_OPERATIONS for one in calls), calls
    payload = written_raid_findings(tmp_path)
    ids = [one["id"] for one in payload["findings"]]
    assert not any(one.startswith("compare.pace.") for one in ids), ids


THREE_REFERENCE_KILLS = [
    _reference_kill_row("refcode1", 5),
    _reference_kill_row("refcode2", 6),
    _reference_kill_row("refcode3", 7),
]
"""Three reference kills, none of them a self-match of the report under test.

Each one's `ReferenceFight` answers with one Mage/Arcane player (see
`reference_fight_payload` above), so the default subject -- Emberkin, the
report owner, Mage/Arcane -- is compared against exactly
`MIN_SAMPLE_FOR_AGGREGATE` peers rather than withheld for too few."""


def test_a_wipe_run_writes_the_per_player_pace_finding(tmp_path: Path) -> None:
    """The per-player half this task wires into the `raid` command.

    Slice 1's Task 5 fixture already proves the raid-wide `compare.pace.`
    finding; this is the same wipe, with a roster and per-player damage series
    thick enough for the per-player half to have something to compare.
    """
    result = run_raid(
        tmp_path, fight_id=RAID_WIPE_FIGHT_ID, kill_rankings=THREE_REFERENCE_KILLS,
    )

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    ids = [one["id"] for one in payload["findings"]]
    slug = RAID_ROSTER_SLUGS[11]
    assert f"compare.pace.player.{slug}" in ids, ids


def test_a_kill_run_writes_no_per_player_pace_finding(tmp_path: Path) -> None:
    """A kill has the parse comparison; the per-player pace half never runs."""
    result = run_raid(tmp_path, kill_rankings=THREE_REFERENCE_KILLS)

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    ids = [one["id"] for one in payload["findings"]]
    assert not any(one.startswith("compare.pace.player.") for one in ids), ids


def test_no_compare_on_a_wipe_writes_no_per_player_pace_finding(tmp_path: Path) -> None:
    """`--no-compare` skips the reference kills, so the per-player half has nothing to read."""
    result = run_raid(
        tmp_path, "--no-compare", fight_id=RAID_WIPE_FIGHT_ID, kill_rankings=THREE_REFERENCE_KILLS,
    )

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    ids = [one["id"] for one in payload["findings"]]
    assert not any(one.startswith("compare.pace.player.") for one in ids), ids


def test_raid_writes_a_page_beside_its_findings(tmp_path: Path) -> None:
    """Section 11: the command's output is both files, under `--out`."""
    # Create a roster with an accented name to verify UTF-8 encoding
    roster_with_accents = (
        {
            "actor_id": 11,
            "name": "Bríala",
            "class_name": "Mage",
            "spec": "Arcane",
            "item_level": 700,
        },
        *RAID_ROSTER[1:],
    )
    result = run_raid(tmp_path, roster=roster_with_accents)

    assert result.exit_code == 0, f"{result.stderr}\n{result.exception!r}"
    [findings] = (tmp_path / "out").glob("*.findings.json")
    [page] = (tmp_path / "out").glob("*.html")
    assert page.stem == findings.stem.removesuffix(".findings")
    html_text = page.read_text(encoding="utf-8")
    assert "<section class=\"panel\"" in html_text
    assert "Bríala" in html_text


def test_the_raid_subjects_carry_the_aura_groups_cli_loads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`ParseSubject.aura_groups` is what the raid's buff comparison folds by; the real
    analyser runs, wrapped, so the page is still written and only the hand-over is read."""
    captured: dict[str, Any] = {}
    real = analyse_encounter

    def spying(*args: Any, **kwargs: Any) -> Any:
        captured["parse_subjects"] = kwargs["parse_subjects"]
        return real(*args, **kwargs)

    monkeypatch.setattr("wowperf.cli.analyse_encounter", spying)

    result = run_raid(tmp_path)

    assert result.exit_code == 0, f"{result.stderr}\n{result.exception!r}"
    subjects = captured["parse_subjects"]
    assert subjects
    assert all(one.aura_groups == load_aura_groups() for one in subjects)
    assert load_aura_groups().groups  # not empty


def heavy_moment_readings(findings: list[dict[str, Any]]) -> list[str]:
    """The ids of a findings list's heavy-moment reading: the ranked one or its notice."""
    return [one["id"] for one in findings if one["id"] in (SPIKES_ID, UNAVAILABLE_ID)]


@pytest.mark.parametrize("fight_id", [RAID_FIGHT_ID, RAID_WIPE_FIGHT_ID])
def test_raid_reads_the_fights_heaviest_moments_once(tmp_path: Path, fight_id: int) -> None:
    result = run_raid(tmp_path, fight_id=fight_id)

    assert result.exit_code == 0, result.output
    findings = written_raid_findings(tmp_path)["findings"]
    [reading] = [one for one in findings if one["id"] in heavy_moment_readings(findings)]
    # Past both "not judged" notices, which only a roster holding a group answer
    # reaches: the Protection Warrior's Rallying Cry, from the real data file.
    assert reading["title"] == "No moment of this fight was heavy enough to rank"


def test_raid_command_names_both_files_it_wrote(tmp_path: Path) -> None:
    """A path printed is a path a person can open. Two files, two lines."""
    result = run_raid(tmp_path)

    assert ".findings.json" in result.output
    assert ".html" in result.output


def test_raid_draws_the_healers_group_on_the_death_card(tmp_path: Path) -> None:
    """`throughput=throughput` reaches `build_raid_report`, so `RAID_ROSTER`'s own
    Holy Priest -- already in every raid fixture -- draws the Healers group on
    the death card of the Protection Warrior who dies here.

    The card's own note must say what only a real, non-empty cooldown list can
    say: `data/throughput_cooldowns.toml` lists Priest/Holy's own group
    cooldowns, so the note reads "None of their group healing cooldowns was
    pressed", never "No group healing cooldown is listed for" -- the sentence
    a spec with no entry in that file, or an empty list handed in its place,
    would draw instead."""
    result = run_raid(
        tmp_path, death_events=[{"type": "death", "targetID": 12, "timestamp": 200_000}],
    )
    assert result.exit_code == 0, result.output

    [html] = (tmp_path / "out").glob("*.html")
    text = html.read_text(encoding="utf-8")
    assert 'class="avail healers"' in text
    assert "No group healing cooldown is listed for" not in text
    assert (
        "None of their group healing cooldowns was pressed in the log read for this fight."
        in text
    )


def test_raid_hands_its_two_readers_the_seasons_length_cooldowns_are_given_back_at(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The fight's findings and its death cards read one length.

    A reader left without it would judge a raid boss as a key is judged, and a
    card and a finding of one page would then disagree on the same cooldown.
    """
    import wowperf.cli as cli

    readers = ("analyse_encounter", "build_raid_report")
    seen: dict[str, set[float | None]] = {name: set() for name in readers}

    def spying(name: str) -> Any:
        real = getattr(cli, name)

        def spy(*args: Any, **kwargs: Any) -> Any:
            seen[name].add(kwargs.get("given_back_seconds"))
            return real(*args, **kwargs)

        return spy

    for name in readers:
        monkeypatch.setattr(cli, name, spying(name))
    result = run_raid(tmp_path)

    assert result.exit_code == 0, result.output
    assert seen == {name: {load_raid_cooldowns_given_back()} for name in readers}


def test_raid_findings_file_is_unaffected_by_the_healers_group(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The Healers group is page-only: proved differentially, not by a substring guess.

    See `test_analyze_findings_file_is_unaffected_by_the_healers_group`'s own
    docstring for the full shape of this proof: the same fixture analysed
    twice, into separate cache and out directories, once as is and once with
    `wowperf.domain.report.deaths.healer_side` patched to answer no side at
    all. The findings files must come out byte-identical -- `analyse` never
    calls that function, so nothing it draws can reach a finding -- and the
    HTML files must differ, proving the patch took hold.
    """
    death = {"type": "death", "targetID": 12, "timestamp": 200_000}

    with_group = run_raid(tmp_path / "with-group", death_events=[death])
    assert with_group.exit_code == 0, with_group.output

    monkeypatch.setattr("wowperf.domain.report.deaths.healer_side", lambda *a, **k: ())
    without_group = run_raid(tmp_path / "without-group", death_events=[death])
    assert without_group.exit_code == 0, without_group.output

    [with_findings_path] = (tmp_path / "with-group" / "out").glob("*.findings.json")
    [without_findings_path] = (tmp_path / "without-group" / "out").glob("*.findings.json")
    assert with_findings_path.read_bytes() == without_findings_path.read_bytes()

    [with_html_path] = (tmp_path / "with-group" / "out").glob("*.html")
    [without_html_path] = (tmp_path / "without-group" / "out").glob("*.html")
    with_html = with_html_path.read_text(encoding="utf-8")
    without_html = without_html_path.read_text(encoding="utf-8")
    assert 'class="avail healers"' in with_html
    assert with_html != without_html


def test_the_parse_axis_reaches_the_findings_file_with_its_own_figures(tmp_path: Path) -> None:
    """The wiring this task exists for, read off the artefact a user gets.

    Every figure asserted is one only a fetched reference side produces: our
    throughput against a median of five board rows, our share of damage into the
    boss against theirs, and a cast rate over two different fight lengths. A
    comparison that ran but compared nothing would emit the unavailable rows
    instead, and every assertion here would fail.
    """
    result = run_raid(tmp_path)

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    by_id = {one["id"]: one for one in payload["findings"]}
    slug = RAID_ROSTER_SLUGS[11]

    damage = by_id[f"compare.damage.total.{slug}"]
    assert damage["title"] == (
        "Emberkin sat below the sample median on both all damage and boss damage"
    )
    # 45000.0 against the board's median of 60000.0, and the bossdps board's
    # own median of 40560.0 -- neither reproducible from the other board.
    assert damage["facts"][0]["value"] == "45000.0 against a median of 60000.0"
    assert damage["facts"][1]["value"] == "30420.0 against a median of 40560.0"

    targets = by_id[f"compare.damage.targets.{slug}"]
    assert targets["title"] == (
        "Emberkin sent 88.0% of their damage into The Twin Fangs, against 94.0% for the sample"
    )

    rank = by_id[f"compare.rank.{slug}"]
    assert rank["title"] == (
        "Emberkin ranks in the 62nd percentile on all damage and the 48th percentile "
        "on boss damage only"
    )

    [rate] = [one for one in payload["findings"] if one["id"].startswith("compare.spells.rate")]
    # Ten casts over our 374 seconds against fourteen over the references' 300.
    assert "2.8" in rate["title"] and "1.6" in rate["title"]
    assert "ours over 374s of the fight" in rate["evidence"]


def test_the_raid_findings_file_names_no_reference_character(tmp_path: Path) -> None:
    """RPGLogs terms section 5d: a reference is a link, never a stranger's name.

    Dumped with `ensure_ascii=False`, for the reason the Mythic+ sibling of this
    test gives: the default escaping would hide a non-ASCII name from a
    substring search and let this pass without having looked.
    """
    result = run_raid(tmp_path)

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    dumped = json.dumps(payload, ensure_ascii=False)
    assert RAID_PARSE_CHARACTER not in dumped
    # The references themselves are in the file, or the assertion above holds
    # over a comparison that never drew one.
    assert [one for one in payload["comparison"]["references"] if one["axis"] == "parse"]


def test_every_parse_reference_is_recorded_with_its_report_and_whether_it_loaded(
    tmp_path: Path,
) -> None:
    result = run_raid(tmp_path)

    assert result.exit_code == 0, result.output
    references = written_raid_findings(tmp_path)["comparison"]["references"]
    parse = [one for one in references if one["axis"] == "parse"]
    assert [one["report_code"] for one in parse] == list(RAID_PARSE_CODES)
    for record in parse:
        assert record["loaded"] is True
        assert record["fight_id"] == RAID_PARSE_FIGHT
        assert record["url"].startswith("https://www.warcraftlogs.com/reports/")
        # A raid parse sample is drawn per specialisation and shared by every
        # player of it, so no candidate was weighed for one player in particular.
        assert record["player_name"] == ""
        assert record["player_slug"] == ""


def test_a_parse_reference_that_fails_to_load_is_skipped_not_fatal(tmp_path: Path) -> None:
    result = run_raid(tmp_path, broken_parse_reports=frozenset({RAID_PARSE_CODES[0]}))

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    assert payload["comparison"]["sample_size"]["parse"] == {"Emberkin": 4}
    [broken] = [
        one
        for one in payload["comparison"]["references"]
        if one["report_code"] == RAID_PARSE_CODES[0]
    ]
    assert broken["loaded"] is False
    assert broken["reason"]


def test_a_parse_reference_answering_a_server_error_is_dropped_and_refilled(
    tmp_path: Path,
) -> None:
    """A transport error on one parse reference is that reference's failure, not the fight's.

    `WclClient.execute` raises `httpx.HTTPStatusError` for a 500, which is
    neither an `IngestError` nor a `WclError`: the reference is listed in
    Provenance with the reason, and the comparison is drawn from the rest.
    """
    dropped = RAID_PARSE_CODES[0]

    result = run_raid(tmp_path, status_errors={("Fights", dropped): 500})

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    assert payload["comparison"]["sample_size"]["parse"] == {"Emberkin": 4}
    [record] = [one for one in payload["comparison"]["references"] if one["report_code"] == dropped]
    assert record["loaded"] is False
    assert "500 Internal Server Error" in record["reason"]


def test_a_parse_references_target_table_answering_a_server_error_keeps_the_member(
    tmp_path: Path,
) -> None:
    """A member whose per-target table fails is still compared on every other family."""
    result = run_raid(tmp_path, status_errors={("DamageDoneTargets", RAID_PARSE_CODES[0]): 500})

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    assert payload["comparison"]["sample_size"]["parse"] == {"Emberkin": SAMPLE_SIZE}


@pytest.mark.parametrize("operation", ["Fights", "AuraTable", "DamageDoneTargets"])
def test_a_spent_budget_on_a_parse_reference_stops_raid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, operation: str
) -> None:
    """A refusal that outlasts the client's waits is every later request's failure.

    `RateLimitExceeded` is a `WclError`, so a per-reference guard catching
    `WclError` would record it against one reference -- or swallow it as one
    member's missing auras or target table -- and walk on into every later
    request; it must stop the command instead, before anything is written.
    """
    monkeypatch.setattr(time, "sleep", lambda _seconds: None)

    result = run_raid(tmp_path, status_errors={(operation, RAID_PARSE_CODES[0]): 429})

    assert result.exit_code == 1
    assert "hourly point budget is spent" in plain(result.output)
    assert not list((tmp_path / "out").glob("*.findings.json"))


def test_an_empty_parse_board_says_so_rather_than_comparing_nothing(tmp_path: Path) -> None:
    result = run_raid(tmp_path, parse_rankings=[])

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    ids = [one["id"] for one in payload["findings"]]
    assert f"compare.parse.unavailable.{RAID_ROSTER_SLUGS[11]}" in ids
    assert payload["comparison"]["sample_size"]["parse"] == {"Emberkin": 0}


def test_no_compare_skips_the_parse_axis_along_with_the_reference_kills(
    tmp_path: Path,
) -> None:
    calls: list[str] = []
    result = run_raid(tmp_path, "--no-compare", calls=calls)

    assert result.exit_code == 0, result.output
    assert "RaidCharacterRankings" not in calls
    assert "DamageDoneTargets" not in calls
    payload = written_raid_findings(tmp_path)
    assert not [one for one in payload["findings"] if one["id"].startswith("compare.")]


def test_all_players_draws_one_sample_per_specialisation_not_one_per_player(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Design 14 item 6: a 20-player roster held 19 distinct class and spec
    pairs. Two players sharing a spec share a leaderboard query.

    The fixture roster is three players holding two pairs, so the two counts
    differ: one draw per player is six and one per specialisation is four, and
    an assertion that could not tell them apart would prove nothing.

    Counted at `top_parses` rather than at the transport, and that is the whole
    point of the spy. The reference cache answers a repeated leaderboard query
    without a request, so counting HTTP requests counts distinct queries and
    would pass for a command that asked once per player -- measured here by
    mutation: keying the sample by actor id left the transport seeing four
    requests exactly as before.
    """
    drawn: list[tuple[str, str, str]] = []
    real_top_parses = WclEncounterRankingRepository.top_parses

    def recording_top_parses(
        self: WclEncounterRankingRepository,
        encounter_id: int,
        difficulty: int,
        partition: int,
        class_name: str,
        spec: str,
        metric: str,
    ) -> tuple[RaidParseRow, ...]:
        drawn.append((class_name, spec, metric))
        return real_top_parses(
            self, encounter_id, difficulty, partition, class_name, spec, metric
        )

    monkeypatch.setattr(WclEncounterRankingRepository, "top_parses", recording_top_parses)
    result = run_raid(tmp_path, "--all-players", roster=RAID_SHARED_SPEC_ROSTER)

    assert result.exit_code == 0, result.output
    assert {(class_name, spec) for class_name, spec, _ in drawn} == {
        ("Evoker", "Devastation"), ("Priest", "Holy")
    }
    assert len(drawn) == 4, "a board per specialisation and metric, not one per player"
    assert {metric for _, _, metric in drawn} == {"dps", "bossdps"}


def test_all_players_compares_every_player_and_not_only_the_subject(tmp_path: Path) -> None:
    """The flag narrows this axis, unlike the mechanics comparison beside it."""
    result = run_raid(tmp_path, "--all-players")

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    assert payload["comparison"]["sample_size"]["parse"] == {
        "Emberkin": 5, "Stonewake": 5, "Bríala": 5
    }
    expected = {f"compare.rank.{RAID_ROSTER_SLUGS[actor]}" for actor in (11, 12, 13)}
    ranked = {one["id"]: one["title"] for one in payload["findings"] if one["id"] in expected}
    assert len(ranked) == 3
    for name in ("Emberkin", "Stonewake", "Bríala"):
        assert any(title.startswith(name) for title in ranked.values())


def test_by_default_only_the_subject_is_compared(tmp_path: Path) -> None:
    result = run_raid(tmp_path)

    assert result.exit_code == 0, result.output
    payload = written_raid_findings(tmp_path)
    assert payload["comparison"]["sample_size"]["parse"] == {"Emberkin": 5}


def test_fetch_rejects_a_value_that_is_not_a_report_url() -> None:
    result = runner.invoke(app, ["fetch", "https://example.com/nope"])

    assert result.exit_code == 1
    assert "is not a Warcraft Logs report code or URL" in result.stderr
    assert "Traceback" not in result.output
    assert not isinstance(result.exception, ValueError)
    assert "unexpected extra argument" not in result.output.lower()


def test_fetch_without_credentials_names_the_missing_variable(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # Runs from an empty directory: credentials are read from a dotfile beside
    # the working directory as well as from the environment, and the real
    # repository has one.
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("WCL_CLIENT_ID", raising=False)
    monkeypatch.delenv("WCL_CLIENT_SECRET", raising=False)

    result = runner.invoke(app, ["fetch", "aBc123XyZ"])

    assert result.exit_code != 0
    assert "WCL_CLIENT_ID" in result.output
    assert "Traceback" not in result.output


def test_fetch_reads_credentials_from_a_dotfile_in_the_working_directory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Someone who followed the README has the two values in a file and none in their shell.

    The assertion is on the token request itself rather than on the exit code,
    because a run can succeed off the cache without ever authenticating.
    """
    inner = build_transport([100.0, 112.5])
    credentials: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            credentials.append(request.headers["Authorization"])
        return inner.handle_request(request)

    real_client = httpx.Client

    def fake_client(*args: Any, **kwargs: Any) -> httpx.Client:
        return real_client(transport=httpx.MockTransport(handler))

    monkeypatch.setattr(httpx, "Client", fake_client)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("WCL_CLIENT_ID", raising=False)
    monkeypatch.delenv("WCL_CLIENT_SECRET", raising=False)
    (tmp_path / ".env").write_text(
        "WCL_CLIENT_ID=file-id\nWCL_CLIENT_SECRET=file-secret\n", encoding="utf-8"
    )

    result = runner.invoke(app, ["fetch", "abc123", "--cache-dir", str(tmp_path / "cache")])

    assert result.exit_code == 0, result.output
    # Basic base64("file-id:file-secret"), hand-derived.
    assert credentials == ["Basic ZmlsZS1pZDpmaWxlLXNlY3JldA=="]


def fetch_through_timeouts(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, timeouts: int, status: int | None = None
) -> tuple[Any, list[float], int]:
    """Run `fetch` in `tmp_path`, its first `timeouts` queries timing out, or answered with
    `status` when one is given: the result, the pauses it took, and how many queries went out."""
    inner = build_transport([100.0, 112.5])
    slept: list[float] = []
    sent = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal sent
        if request.url.path != "/oauth/token":
            sent += 1
            if sent <= timeouts:
                if status is not None:
                    return httpx.Response(status)
                raise httpx.ReadTimeout("The read operation timed out", request=request)
        return inner.handle_request(request)

    real_client = httpx.Client

    def fake_client(*args: Any, **kwargs: Any) -> httpx.Client:
        return real_client(transport=httpx.MockTransport(handler))

    monkeypatch.setattr(httpx, "Client", fake_client)
    monkeypatch.setattr(time, "sleep", slept.append)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("WCL_CLIENT_ID", "id")
    monkeypatch.setenv("WCL_CLIENT_SECRET", "secret")
    result = runner.invoke(app, ["fetch", "abc123", "--cache-dir", str(tmp_path / "cache")])
    return result, slept, sent


@pytest.fixture
def no_timeout_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Neither setting in the environment, during the test or after it.

    Set before it is deleted: a `.env` file is read into the real environment, and
    `monkeypatch` only undoes a variable it saw, so deleting one that was never there
    would leave the file's value behind for every later test.
    """
    for name in ("WOWPERF_TIMEOUT_RETRIES", "WOWPERF_TIMEOUT_PAUSE_SECONDS"):
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)


def test_a_command_asks_again_after_a_timeout_and_says_so_on_stderr(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, no_timeout_settings: None
) -> None:
    result, slept, _ = fetch_through_timeouts(monkeypatch, tmp_path, timeouts=2)

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["dungeon_name"] == "Murder Row"
    assert slept == [30.0, 60.0]
    assert "timed out on RateLimit; waiting 30 s before asking again (retry 1 of 2)" in (
        result.stderr
    )


def test_a_command_whose_query_keeps_timing_out_ends_on_a_message_not_a_traceback(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, no_timeout_settings: None
) -> None:
    result, slept, sent = fetch_through_timeouts(monkeypatch, tmp_path, timeouts=99)

    assert result.exit_code == 1
    assert "The read operation timed out" in result.stderr
    assert "Traceback" not in result.output
    assert slept == [30.0, 60.0]
    assert sent == 3


def test_a_command_asks_again_after_a_passing_server_error_and_says_so_on_stderr(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, no_timeout_settings: None
) -> None:
    result, slept, _ = fetch_through_timeouts(monkeypatch, tmp_path, timeouts=2, status=520)

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["dungeon_name"] == "Murder Row"
    assert slept == [30.0, 60.0]
    assert "a 520 error on RateLimit; waiting 30 s before asking again (retry 1 of 2)" in (
        result.stderr
    )


def test_a_command_whose_query_keeps_meeting_a_server_error_ends_on_its_status(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, no_timeout_settings: None
) -> None:
    result, slept, sent = fetch_through_timeouts(monkeypatch, tmp_path, timeouts=99, status=520)

    assert result.exit_code == 1
    assert "Server error '520" in result.stderr
    assert "Traceback" not in result.output
    assert slept == [30.0, 60.0]
    assert sent == 3


def test_the_retries_and_their_pause_are_read_from_the_environment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("WOWPERF_TIMEOUT_RETRIES", "3")
    monkeypatch.setenv("WOWPERF_TIMEOUT_PAUSE_SECONDS", "5")

    result, slept, _ = fetch_through_timeouts(monkeypatch, tmp_path, timeouts=3)

    assert result.exit_code == 0, result.output
    assert slept == [5.0, 10.0, 20.0]


def test_the_retries_and_their_pause_are_read_from_a_dotenv_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, no_timeout_settings: None
) -> None:
    (tmp_path / ".env").write_text(
        "WOWPERF_TIMEOUT_RETRIES=1\nWOWPERF_TIMEOUT_PAUSE_SECONDS=4\n", encoding="utf-8"
    )

    result, slept, _ = fetch_through_timeouts(monkeypatch, tmp_path, timeouts=99)

    assert result.exit_code == 1
    assert slept == [4.0]


def test_a_setting_left_empty_keeps_its_default(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("WOWPERF_TIMEOUT_RETRIES", "")
    monkeypatch.setenv("WOWPERF_TIMEOUT_PAUSE_SECONDS", " ")

    _, slept, _ = fetch_through_timeouts(monkeypatch, tmp_path, timeouts=99)

    assert slept == [30.0, 60.0]


def test_the_most_retries_a_setting_may_ask_for_are_taken(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, no_timeout_settings: None
) -> None:
    monkeypatch.setenv("WOWPERF_TIMEOUT_RETRIES", "5")

    _, slept, _ = fetch_through_timeouts(monkeypatch, tmp_path, timeouts=99)

    assert slept == [30.0, 60.0, 120.0, 240.0, 480.0]


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("WOWPERF_TIMEOUT_RETRIES", "6"),
        ("WOWPERF_TIMEOUT_RETRIES", "-1"),
        ("WOWPERF_TIMEOUT_RETRIES", "two"),
        ("WOWPERF_TIMEOUT_RETRIES", "1.5"),
        ("WOWPERF_TIMEOUT_PAUSE_SECONDS", "-30"),
        ("WOWPERF_TIMEOUT_PAUSE_SECONDS", "soon"),
        ("WOWPERF_TIMEOUT_PAUSE_SECONDS", "3601"),
    ],
)
def test_a_setting_that_cannot_be_used_stops_the_command_before_anything_is_sent(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    no_timeout_settings: None,
    name: str,
    value: str,
) -> None:
    monkeypatch.setenv(name, value)

    result, slept, sent = fetch_through_timeouts(monkeypatch, tmp_path, timeouts=0)

    assert result.exit_code == 2
    assert name in plain(result.output)
    assert value in plain(result.output)
    assert (slept, sent) == ([], 0)


def test_an_unreadable_report_is_reported_as_a_message_not_a_traceback(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        if operation_name(json.loads(request.content)["query"]) == "RateLimit":
            return quota_response(100.0)
        return httpx.Response(200, json={"data": {"reportData": {"report": None}}})

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def fake_client(*args: Any, **kwargs: Any) -> httpx.Client:
        return real_client(transport=transport)

    monkeypatch.setattr(httpx, "Client", fake_client)
    monkeypatch.setenv("WCL_CLIENT_ID", "id")
    monkeypatch.setenv("WCL_CLIENT_SECRET", "secret")

    result = runner.invoke(app, ["fetch", "aBc123XyZ", "--cache-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert "Report aBc123XyZ was not found" in result.stderr
    assert "Traceback" not in result.output
    assert result.stdout == ""


def test_fetch_prints_the_run_on_stdout_and_the_quota_on_stderr(
    wired_cli: None, tmp_path: Path
) -> None:
    result = runner.invoke(app, ["fetch", "abc123", "--cache-dir", str(tmp_path / "cache")])

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["dungeon_name"] == "Murder Row"
    assert "12.50 points spent, the opening quota read included" in result.stderr
    assert "3487.50 of 3600 remain" in result.stderr


ANALYZE_FIGHTS_PAYLOAD: dict[str, Any] = {
    "reportData": {
        "report": {
            "code": "abc123",
            "title": "Keys",
            "startTime": 0,
            "endTime": 1920000,
            "fights": [
                {
                    "id": 36,
                    "name": "Den of Nalorakk",
                    "encounterID": 12660,
                    "startTime": 0,
                    "endTime": 1920000,
                    "kill": True,
                    "keystoneLevel": 16,
                    "keystoneAffixes": [9, 10, 147],
                    "keystoneTime": 1909000,
                    "keystoneBonus": 1,
                    "countReached": 744,
                    "countRequired": 729,
                    "npcCountMap": {"241874": 5},
                    "friendlyPlayers": [693],
                    "friendlySpecs": ["Arcane"],
                    "friendlyItemLevels": [318],
                    "dungeonPulls": [
                        {
                            "id": 1, "name": "Trash", "encounterID": 0,
                            "startTime": 1000, "endTime": 5000, "kill": True,
                            "x": 10, "y": 20,
                            "enemyNPCs": [{"id": 699, "gameID": 241874}],
                        },
                    ],
                }
            ],
            "masterData": {
                "actors": [
                    {"id": 693, "name": "Emberkin", "subType": "Mage", "server": "Hyjal"},
                ]
            },
        }
    }
}


SPEED_REFERENCE_CODE = "71cv4MRdNCp8ZFjG"
SPEED_REFERENCE_FIGHT = 28
PARSE_REFERENCE_CODE = "37FzMg9pVPH6fnJT"
PARSE_REFERENCE_FIGHT = 41
"""Deliberately unlike every other integer this fixture could confuse it with.

Not the analysed run's own fight (36), not the speed reference's (28), and
above all not the keystone level (16), which it used to equal. `cli._samples`
copies six separate values off a leaderboard row onto a `ParseMember`, and a
fight id that coincided with any of them would let the wrong one be copied and
still satisfy every assertion made about it.
"""
# The character name the default `_parse_row()` puts on the top-parse leaderboard row.
# The parse reference's own roster fixture must carry an actor under this same name —
# see `build_analyze_transport`'s `fights_by_code` — or `find_player` can never resolve
# the counterpart and the counterpart's aura fetch silently never fires.
PARSE_REFERENCE_CHARACTER_NAME = "Bríala"
# The speed reference's own roster fixture carries an actor under this name rather
# than under the analysed player's own name: `_samples` now excludes a candidate
# whose roster holds one of our own characters, and the speed reference must
# survive that check in every test that does not deliberately exercise it.
SPEED_REFERENCE_CHARACTER_NAME = "Speedrunner"


ANALYZE_TEAMMATES = (("Stonewake", "Warrior", "Protection"), ("Кириллица", "Priest", "Holy"))
"""The roster behind the report owner, for the tests that compare more than one player.

Two teammates rather than one, so "the whole roster" is distinguishable from
"the subject and one more"; two specialisations neither of which is the
owner's, so each player draws a leaderboard of their own rather than sharing
one; and a wholly non-Latin name, because a real roster has them and its slug
falls back to the roster index alone.
"""

ANALYZE_ROSTER_SIZE = 1 + len(ANALYZE_TEAMMATES)
"""The whole roster: the report owner, and every teammate behind them."""


def _fights_payload_for(
    code: str,
    fight_id: int,
    player_name: str,
    teammates: tuple[tuple[str, str, str], ...] = (),
) -> dict[str, Any]:
    """A copy of the shared fixture, addressed at one report code and fight id.

    The rankings tests need `WclRunRepository.load` to succeed for the two
    reference report codes as well as the main one, and the Fights query only
    carries `code` — `select_keystone_fight` picks the fight id afterwards, in
    Python — so the fixture returned for a code must already carry the fight id
    that code's caller is going to ask for.

    `teammates` are (name, class, specialisation) triples appended behind the
    owner. The roster's order is `friendlyPlayers`' order, and a player's slug
    carries their roster index, so the owner stays index 0 whatever follows.
    """
    payload: dict[str, Any] = json.loads(json.dumps(ANALYZE_FIGHTS_PAYLOAD))
    report = payload["reportData"]["report"]
    report["code"] = code
    # The API lowercases the report owner's name; the roster keeps the
    # character's own capitalisation, which is what the default-player test
    # relies on `find_player`'s case-folding to bridge.
    report["owner"] = {"name": player_name.lower()}
    fight = report["fights"][0]
    fight["id"] = fight_id
    report["masterData"]["actors"][0]["name"] = player_name
    for index, (name, class_name, spec) in enumerate(teammates):
        actor_id = 700 + index
        report["masterData"]["actors"].append(
            {"id": actor_id, "name": name, "subType": class_name, "server": "Hyjal"}
        )
        fight["friendlyPlayers"].append(actor_id)
        fight["friendlySpecs"].append(spec)
        fight["friendlyItemLevels"].append(318)
    return payload


def _speed_row(bracket_data: int) -> dict[str, Any]:
    return {
        "duration": 1379452,
        "report": {"code": SPEED_REFERENCE_CODE, "fightID": SPEED_REFERENCE_FIGHT, "startTime": 1},
        "deaths": 0,
        "bracketData": bracket_data,
        "affixes": [9, 10, 147],
        "team": [{"class": "Warrior", "spec": "Protection"}],
        "medal": "silver",
        "score": 435.5,
    }


def _parse_row(bracket_data: int) -> dict[str, Any]:
    return {
        "name": PARSE_REFERENCE_CHARACTER_NAME,
        "class": "Mage",
        "spec": "Arcane",
        "duration": 1399143,
        "report": {"code": PARSE_REFERENCE_CODE, "fightID": PARSE_REFERENCE_FIGHT, "startTime": 1},
        "bracketData": bracket_data,
        "affixes": [9, 10, 147],
        "medal": "silver",
        "score": 435.1,
    }


def _broken_speed_row(code: str, fight_id: int) -> dict[str, Any]:
    """A speed-leaderboard row pointing at a report code the Fights handler does
    not recognise, so `WclRunRepository.load` raises `IngestError` for it."""
    return {
        "duration": 999999,
        "report": {"code": code, "fightID": fight_id, "startTime": 1},
        "deaths": 0,
        "bracketData": 16,
        "affixes": [9, 10, 147],
        "team": [{"class": "Warrior", "spec": "Protection"}],
        "medal": "silver",
        "score": 100.0,
    }


def _broken_parse_row(code: str, fight_id: int) -> dict[str, Any]:
    """A parse-leaderboard row pointing at a report code the Fights handler does
    not recognise, so `WclRunRepository.load` raises `IngestError` for it."""
    return {
        "name": "Nobody",
        "class": "Mage",
        "spec": "Arcane",
        "duration": 999999,
        "report": {"code": code, "fightID": fight_id, "startTime": 1},
        "bracketData": 16,
        "affixes": [9, 10, 147],
        "medal": "silver",
        "score": 100.0,
    }


def build_analyze_transport(
    player_name: str = "Emberkin",
    *,
    bracket_data: int = 16,
    rankings: list[dict[str, Any]] | None = None,
    speed_rows: list[dict[str, Any]] | None = None,
    parse_rows: list[dict[str, Any]] | None = None,
    calls: list[str] | None = None,
    aura_response: httpx.Response | None = None,
    boss_pull_reports: tuple[str, ...] = (),
    aura_rows_by_code: dict[str, dict[str, list[dict[str, Any]]]] | None = None,
    abilities: list[dict[str, Any]] | None = None,
    death_events: list[dict[str, Any]] | None = None,
    teammates: tuple[tuple[str, str, str], ...] = (),
    debuff_rows_by_code: dict[str, list[dict[str, Any]]] | None = None,
    debuff_status_by_code: dict[str, int] | None = None,
    debuff_requests: list[str] | None = None,
) -> httpx.MockTransport:
    """Answer every query `WclRunRepository.load` issues for report abc123, fight 36.

    Extends the `fetch` tests' single-fixture transport with the operation names
    `load` also fetches: abilities, the actor lookup, and the six paginated
    event streams. Every stream answers with no rows, which is enough for
    `analyse` to run without raising (see `test_an_empty_run_analyses_without_raising`
    in `tests/domain/analysis/test_service.py`) while still exercising a real run.

    Also answers `FightRankings` and `CharacterRankings`, so `analyze` can run its
    comparison unless `--no-compare` is passed. `rankings=None` answers with one
    row on each leaderboard (a working comparison by default); `rankings=[]`
    answers with no rows at all (an unavailable comparison, at every bracket the
    repository falls back through). `bracket_data` is the `bracketData` the rows
    claim, so a value other than the run's own keystone level exercises the
    bracket assertion. `speed_rows`/`parse_rows` override `rankings` for one
    leaderboard only — a caller wanting the two leaderboards to answer
    differently (e.g. a broken row ahead of a working one) passes those instead.
    A Fights query for a report code this transport does not recognise answers
    "report not found", so a reference row can point at a code that will fail
    to load without any extra wiring.

    Also answers `AuraTable` with an empty-but-valid pair of aura tables, so a
    comparison against a parse reference has real (if empty) aura data on both
    sides. `aura_response` overrides that answer for every `AuraTable` request,
    letting a caller simulate a fetch that fails. `calls` records every
    operation name this transport answers, in order, so a caller can prove a
    query was (or was not) issued rather than only checking the exit code.

    The parse reference's roster carries its own actor under
    `PARSE_REFERENCE_CHARACTER_NAME` rather than under `player_name`: the
    top-parse leaderboard row names that player as the one to compare against,
    and `find_player` must be able to find them on that report for the
    counterpart's aura fetch to fire at all.

    `boss_pull_reports` turns a named report's only dungeon pull from trash
    (encounter id 0) into a boss pull. A comparison that reads boss pulls, such
    as the boss cast rates, needs one: with the fixture's default all-trash pull
    every run reports zero boss seconds. Buff uptime is judged over the fight's
    own key clock, so it reads a populated figure without one.
    `aura_rows_by_code` answers `AuraTable` with real aura rows for the report
    codes named (`{"onSelf": [...]}`, a list of
    `{"guid", "name", "totalUptime", "totalUses", "bands"}` rows, the shape
    `build_player_auras` reads), in place of the default empty-but-valid tables
    — letting a caller give the two players aura data that actually differs.

    `abilities` answers `Abilities` with the rows given (each a `gameID`,
    `name` and `icon`) in place of the default empty dictionary, and
    `death_events` answers `Deaths` with the raw events given in place of the
    default empty stream — together letting a caller put a real death, with a
    real killing blow, on the report a death card is built from.

    `teammates` widens the roster of the run under analysis, and only that run:
    a reference whose roster grew would be a different fixture, and one of these
    names appearing on a reference would get it excluded as a run of our own.

    `debuff_rows_by_code` answers `EnemyDebuffs` with the rows given for the
    report codes named, in place of the default empty stream.
    `debuff_status_by_code` answers `EnemyDebuffs` with that HTTP status and no
    rows for the report codes named, so one stream can fail (a 500) or run the
    budget out (a 429) as `aura_response` does for auras. `debuff_requests`
    records the report code of every `EnemyDebuffs` request, since `calls`
    keeps operation names only and cannot say whose stream was asked for.

    Every answer, `RateLimit` included, carries a quota block off one rising
    counter. Two counters would let the closing read fall below the reading before
    it, which the ledger would take for an hour rollover — silently dropping the
    last query and putting the printed table out of step with the spent sentence.
    """
    reference_roster_name = {
        SPEED_REFERENCE_CODE: SPEED_REFERENCE_CHARACTER_NAME,
        PARSE_REFERENCE_CODE: PARSE_REFERENCE_CHARACTER_NAME,
    }
    fights_by_code = {
        code: _fights_payload_for(
            code,
            fight_id,
            reference_roster_name.get(code, player_name),
            teammates=teammates if code == "abc123" else (),
        )
        for code, fight_id in (
            ("abc123", 36),
            (SPEED_REFERENCE_CODE, SPEED_REFERENCE_FIGHT),
            (PARSE_REFERENCE_CODE, PARSE_REFERENCE_FIGHT),
        )
    }
    for code in boss_pull_reports:
        fight = fights_by_code[code]["reportData"]["report"]["fights"][0]
        fight["dungeonPulls"] = [
            {**pull, "encounterID": fight["encounterID"]} for pull in fight["dungeonPulls"]
        ]

    abilities_payload: dict[str, Any] = {
        "reportData": {"report": {"masterData": {"abilities": abilities or []}}}
    }
    actors_payload: dict[str, Any] = {
        "reportData": {
            "report": {
                "masterData": {
                    "actors": [
                        {"id": 699, "gameID": 241874, "type": "NPC", "subType": "Boss",
                         "name": "Trash"}
                    ]
                }
            }
        }
    }
    affixes_payload: dict[str, Any] = {
        "gameData": {
            "affixes": [
                {"id": 9, "name": "Tyrannical"},
                {"id": 10, "name": "Fortified"},
                {"id": 147, "name": "Xal'atath's Guile"},
            ]
        }
    }
    empty_events: dict[str, Any] = {
        "reportData": {"report": {"events": {"data": [], "nextPageTimestamp": None}}}
    }
    deaths_payload: dict[str, Any] = {
        "reportData": {
            "report": {"events": {"data": death_events or [], "nextPageTimestamp": None}}
        }
    }
    empty_auras: dict[str, Any] = {
        "reportData": {
            "report": {
                "onSelf": {"data": {"auras": [], "totalTime": 0}},
            }
        }
    }
    if speed_rows is None:
        speed_rows = [_speed_row(bracket_data)] if rankings is None else rankings
    if parse_rows is None:
        parse_rows = [_parse_row(bracket_data)] if rankings is None else rankings

    def rankings_response(
        field: str, rows: list[dict[str, Any]], requested_bracket: int
    ) -> httpx.Response:
        # The run under analysis is always a +16, so its own bracket is the only
        # one these rows belong to; every other bracket `_samples`' widening now
        # tries (to fill the sample past what one bracket offers) must answer
        # empty, or a fixture built for a single row would fail the live
        # bracket-convention assertion the moment it widened past that row.
        matching = rows if requested_bracket == bracket_for(16) else []
        return httpx.Response(
            200,
            json={
                "data": {
                    "worldData": {
                        "encounter": {
                            "id": 12660,
                            "name": "Den of Nalorakk",
                            field: {"page": 1, "hasMorePages": False, "rankings": matching},
                        }
                    }
                }
            },
        )

    running = 100.0

    def answer(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        body = json.loads(request.content)
        name = operation_name(body["query"])
        if calls is not None:
            calls.append(name)
        if name == "RateLimit":
            # The block the wrapper adds below is the whole answer.
            return httpx.Response(200, json={"data": {}})
        if name == "Fights":
            code = body["variables"]["code"]
            payload = fights_by_code.get(code, {"reportData": {"report": None}})
            return httpx.Response(200, json={"data": payload})
        if name == "Abilities":
            return httpx.Response(200, json={"data": abilities_payload})
        if name == "Deaths":
            return httpx.Response(200, json={"data": deaths_payload})
        if name == "Actors":
            return httpx.Response(200, json={"data": actors_payload})
        if name == "Affixes":
            return httpx.Response(200, json={"data": affixes_payload})
        if name == "Talents":
            return httpx.Response(
                200,
                json={
                    "data": {
                        "reportData": {"report": {"fights": [{"id": 36, "a693": "C4DAAAAA"}]}}
                    }
                },
            )
        if name == "FightRankings":
            return rankings_response("fightRankings", speed_rows, body["variables"]["bracket"])
        if name == "CharacterRankings":
            return rankings_response(
                "characterRankings", parse_rows, body["variables"]["bracket"]
            )
        if name == "AuraTable":
            code = body["variables"]["code"]
            if aura_rows_by_code is not None and code in aura_rows_by_code:
                rows = aura_rows_by_code[code]
                return httpx.Response(
                    200,
                    json={
                        "data": {
                            "reportData": {
                                "report": {
                                    "onSelf": {
                                        "data": {
                                            "auras": rows.get("onSelf", []),
                                            "totalTime": 0,
                                        }
                                    },
                                }
                            }
                        }
                    },
                )
            return aura_response if aura_response is not None else httpx.Response(
                200, json={"data": empty_auras}
            )
        if name == "EnemyDebuffs":
            if debuff_requests is not None:
                debuff_requests.append(body["variables"]["code"])
            failing = (debuff_status_by_code or {}).get(body["variables"]["code"])
            if failing is not None:
                return httpx.Response(failing, json={"error": "boom"})
        if name == "EnemyDebuffs" and debuff_rows_by_code is not None:
            debuff_rows = debuff_rows_by_code.get(body["variables"]["code"], [])
            return httpx.Response(
                200,
                json={
                    "data": {
                        "reportData": {
                            "report": {
                                "events": {"data": debuff_rows, "nextPageTimestamp": None}
                            }
                        }
                    }
                },
            )
        return httpx.Response(200, json={"data": empty_events})

    def handler(request: httpx.Request) -> httpx.Response:
        """Every answer leaves carrying a quota block, as the live API's do."""
        nonlocal running
        response = answer(request)
        if response.status_code != httpx.codes.OK:
            # A fixture standing in for a 500 carries no JSON to add a block to,
            # and the real API sends no reading with a failure either.
            return response

        payload = response.json()
        data = payload.get("data")
        if not isinstance(data, dict) or "rateLimitData" in data:
            return response

        running += 1.0
        data["rateLimitData"] = {
            "limitPerHour": 3600,
            "pointsSpentThisHour": running,
            "pointsResetIn": 900,
        }
        return httpx.Response(response.status_code, json=payload)

    return httpx.MockTransport(handler)


def _invoke(tmp_path: Path, extra_args: list[str], transport: httpx.MockTransport) -> Any:
    real_client = httpx.Client

    def fake_client(*args: Any, **kwargs: Any) -> httpx.Client:
        return real_client(transport=transport)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(httpx, "Client", fake_client)
        mp.setenv("WCL_CLIENT_ID", "id")
        mp.setenv("WCL_CLIENT_SECRET", "secret")
        return runner.invoke(
            app,
            [
                "analyze", "abc123",
                "--cache-dir", str(tmp_path / "cache"),
                "--out", str(tmp_path / "out"),
                *extra_args,
            ],
        )


def invoke_analyze(tmp_path: Path, player_name: str = "Emberkin", *extra_args: str) -> Any:
    """Invoke `analyze abc123` against the mock transport, writing into tmp_path/out."""
    return _invoke(tmp_path, list(extra_args), build_analyze_transport(player_name))


def run_analyze(
    tmp_path: Path,
    *extra_args: str,
    bracket_data: int = 16,
    rankings: list[dict[str, Any]] | None = None,
    calls: list[str] | None = None,
    aura_response: httpx.Response | None = None,
    boss_pull_reports: tuple[str, ...] = (),
    aura_rows_by_code: dict[str, dict[str, list[dict[str, Any]]]] | None = None,
    abilities: list[dict[str, Any]] | None = None,
    death_events: list[dict[str, Any]] | None = None,
    teammates: tuple[tuple[str, str, str], ...] = (),
    debuff_rows_by_code: dict[str, list[dict[str, Any]]] | None = None,
    debuff_status_by_code: dict[str, int] | None = None,
    debuff_requests: list[str] | None = None,
) -> Any:
    """Invoke `analyze abc123`, mocking the report queries and both leaderboards."""
    transport = build_analyze_transport(
        bracket_data=bracket_data,
        rankings=rankings,
        calls=calls,
        aura_response=aura_response,
        boss_pull_reports=boss_pull_reports,
        abilities=abilities,
        death_events=death_events,
        aura_rows_by_code=aura_rows_by_code,
        teammates=teammates,
        debuff_rows_by_code=debuff_rows_by_code,
        debuff_status_by_code=debuff_status_by_code,
        debuff_requests=debuff_requests,
    )
    return _invoke(tmp_path, list(extra_args), transport)


def written_findings(tmp_path: Path) -> dict[str, Any]:
    """Read back the single findings file `analyze` wrote under `tmp_path/out`."""
    [written] = (tmp_path / "out").glob("*.findings.json")
    return cast(dict[str, Any], json.loads(written.read_text(encoding="utf-8")))


def test_analyze_writes_a_findings_file(tmp_path: Path) -> None:
    result = invoke_analyze(tmp_path)
    assert result.exit_code == 0, result.output
    written = tmp_path / "out" / "abc123-36.findings.json"
    assert written.is_file()
    payload = json.loads(written.read_text(encoding="utf-8"))
    assert payload["report_code"] == "abc123"
    assert payload["keystone_level"] == 16
    assert isinstance(payload["findings"], list)


def test_analyze_reads_the_runs_heaviest_moments_once(tmp_path: Path) -> None:
    result = invoke_analyze(tmp_path)

    assert result.exit_code == 0, result.output
    assert len(heavy_moment_readings(written_findings(tmp_path)["findings"])) == 1


def test_analyze_prints_the_points_it_spent_on_stderr(tmp_path: Path) -> None:
    result = run_analyze(tmp_path, "--no-compare")
    assert result.exit_code == 0, result.output
    assert "points spent, the opening quota read included and the closing one" in result.stderr
    assert "of 3600 remain this hour" in result.stderr


def test_analyze_prints_which_operations_the_points_went_on(tmp_path: Path) -> None:
    result = run_analyze(tmp_path, "--no-compare")
    assert result.exit_code == 0, result.output

    normalised = " ".join(result.stderr.split())
    assert "Where they went:" in normalised
    assert "Fights" in normalised and "points" in normalised
    assert "ran last, so one of its calls is unpriced" in normalised


def test_every_written_finding_carries_a_confidence(tmp_path: Path) -> None:
    invoke_analyze(tmp_path)
    payload = json.loads(
        (tmp_path / "out" / "abc123-36.findings.json").read_text(encoding="utf-8")
    )
    for finding in payload["findings"]:
        assert finding["confidence"] in {"measured", "derived", "inferred"}


def test_analyze_writes_the_full_findings_shape(tmp_path: Path) -> None:
    result = invoke_analyze(tmp_path)
    assert result.exit_code == 0, result.output
    payload = json.loads(
        (tmp_path / "out" / "abc123-36.findings.json").read_text(encoding="utf-8")
    )
    assert payload == {
        "report_code": "abc123",
        "fight_id": 36,
        "dungeon_name": "Den of Nalorakk",
        "keystone_level": 16,
        "keystone_time_seconds": 1909.0,
        "in_time": True,
        "player": "Emberkin",
        "comparison": payload["comparison"],
        "findings_are_ranked_not_additive": payload["findings_are_ranked_not_additive"],
        "findings": payload["findings"],
        "figures": payload["figures"],
        "comparison_tables": payload["comparison_tables"],
    }
    for figure in payload["figures"]:
        assert set(figure.keys()) == {
            "key", "label", "ours", "median", "low", "high", "sample", "confidence",
            "verdict", "finding_id",
        }
    sentence = payload["findings_are_ranked_not_additive"]
    assert "not additive" in sentence
    assert "compare.duration" in sentence
    assert "time.gap" in sentence
    assert "compare.downtime" in sentence
    assert "time.residual" in sentence
    assert "deaths.total" in sentence
    assert "compare.route.skipped" in sentence
    assert "trash.overage" in sentence
    for finding in payload["findings"]:
        assert set(finding.keys()) == {
            "id", "title", "detail", "confidence", "seconds_lost", "evidence", "facts",
            "pull_index", "ability_id", "ability_name", "quantifier", "player_slug",
        }


def test_the_findings_file_carries_the_tables_outside_the_ranked_list(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The table is evidence, not a finding: it must not enter the ranked array,
    where every entry is a claim with a badge and a place in the order.

    Real ability rates need three aggregatable parse members
    (`MIN_SAMPLE_FOR_AGGREGATE`) with real cast data behind each -- arithmetic
    Tasks 1-5's own suites already cover. Standing that fixture up again here
    would test that arithmetic a second time and nothing about this task's own
    wiring, so `comparison_measures` (the module-level import `cli.py` now
    carries) is patched to hand back one concrete measure instead. The stub
    also records the keywords it was called with: what this test proves is not
    only that whatever `comparison_measures` returns lands under its own key,
    verbatim, and never inside `findings`, but that `cli.py` calls it with its
    own `ours` and its own `subjects` -- not an empty list, and not
    `to_compare`, the raw requested players that carry no slug at all.
    """
    measured = {
        "emberkin-0": PlayerMeasures(
            boss=(
                AbilityRate(ability_id=1, name="Meteor", ours=2.0, their_median=9.0,
                            their_rates=(9.0, 8.0, 7.0), stretch=Stretch.BOSS,
                            verdict=Verdict.BELOW),
            ),
            boss_seconds=600.0,
        )
    }
    captured: dict[str, Any] = {}

    def fake_comparison_measures(**kwargs: Any) -> dict[str, PlayerMeasures]:
        captured.update(kwargs)
        return measured

    monkeypatch.setattr("wowperf.cli.comparison_measures", fake_comparison_measures)

    result = invoke_analyze(tmp_path)
    assert result.exit_code == 0, result.output
    payload = written_findings(tmp_path)

    assert isinstance(captured["ours"], LoadedRun)
    assert captured["ours"].run.report_code == "abc123"
    subjects = captured["subjects"]
    assert len(subjects) == 1
    assert all(isinstance(one, ComparisonSubject) for one in subjects)
    assert subjects[0].slug == "emberkin-0"

    assert payload["comparison_tables"] == {
        "emberkin-0": measured["emberkin-0"].model_dump(mode="json")
    }
    assert payload["comparison_tables"]["emberkin-0"]["boss"][0]["name"] == "Meteor"
    for finding in payload["findings"]:
        assert set(finding.keys()) == {
            "id", "title", "detail", "confidence", "seconds_lost", "evidence", "facts",
            "pull_index", "ability_id", "ability_name", "quantifier", "player_slug",
        }


def test_the_findings_file_names_the_subject_s_figures_and_no_teammate_s(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """What a note may quote is the subject's: the tables of anyone else compared are in
    the file, and none of their rows is a figure. `comparison_measures` is patched for the
    reason the test above gives."""

    def a_rate(ability_id: int, name: str) -> AbilityRate:
        return AbilityRate(ability_id=ability_id, name=name, ours=2.0, their_median=9.0,
                           their_rates=(9.0, 8.0, 7.0), stretch=Stretch.BOSS,
                           verdict=Verdict.BELOW)

    measured = {
        "emberkin-0": PlayerMeasures(boss=(a_rate(1, "Meteor"),)),
        "stonewake-1": PlayerMeasures(boss=(a_rate(2, "Shield Slam"),)),
    }
    monkeypatch.setattr("wowperf.cli.comparison_measures", lambda **kwargs: measured)

    result = invoke_analyze(tmp_path)
    assert result.exit_code == 0, result.output
    figures = {figure["key"]: figure for figure in written_findings(tmp_path)["figures"]}

    assert figures["cast.boss.1"] == {
        "key": "cast.boss.1", "label": "Meteor, casts a minute on bosses", "ours": "2.0",
        "median": "9.0", "low": "7.0", "high": "9.0", "sample": 3, "confidence": "derived",
        "verdict": "below", "finding_id": None,
    }
    assert "cast.boss.2" not in figures


def test_the_subjects_carry_the_curated_consumable_data_cli_loads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`ComparisonSubject.consumable_buffs`, `.potion_ids` and `.slot_names` are
    fields the gear/consumable comparison families need something to read; all
    default to empty, so a caller that built a subject without filling them in
    would fail silently -- `compare_consumable_buffs`, `compare_potions` and
    `compare_enchants` would simply find nothing to compare or nothing to name,
    and no finding-level test could tell "nothing to report" apart from "never
    wired up".

    `compare` itself is stubbed, the same way `comparison_measures` is stubbed
    above, so this needs no fixture that also clears MIN_SAMPLE_FOR_AGGREGATE
    through the mock transport -- it only proves `cli.py` calls `compare` with
    subjects already carrying the real data `load_consumable_buffs()` and the
    `["combat potion"]` category of `load_consumables()` hold.
    """
    captured: dict[str, Any] = {}

    def fake_compare(**kwargs: Any) -> list[Any]:
        captured.update(kwargs)
        return []

    monkeypatch.setattr("wowperf.cli.compare", fake_compare)

    result = invoke_analyze(tmp_path)
    assert result.exit_code == 0, result.output

    subjects = captured["subjects"]
    assert len(subjects) == 1
    subject = subjects[0]

    expected_potion_ids = next(
        category.ability_ids
        for category in load_consumables().categories
        if category.name == "combat potion"
    )
    assert subject.potion_ids == expected_potion_ids
    assert subject.potion_ids  # not empty -- a caller passing () would pass this vacuously
    assert subject.consumable_buffs == load_consumable_buffs()
    assert subject.slot_names == load_slot_names()
    assert subject.slot_names.name_for(7) == "feet"  # not empty either


def test_the_analyze_subjects_carry_the_aura_groups_cli_loads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`ComparisonSubject.aura_groups` defaults to empty, so a caller that never filled it
    in would fold nothing and no finding-level test could tell that from "nothing to
    fold". `compare` is stubbed, as above, so this only proves what `analyze` hands it."""
    captured: dict[str, Any] = {}

    def fake_compare(**kwargs: Any) -> list[Any]:
        captured.update(kwargs)
        return []

    monkeypatch.setattr("wowperf.cli.compare", fake_compare)

    result = invoke_analyze(tmp_path)
    assert result.exit_code == 0, result.output

    [subject] = captured["subjects"]
    assert subject.aura_groups == load_aura_groups()
    assert subject.aura_groups.groups  # not empty -- an unfilled default would pass the line above


def test_analyze_is_a_subcommand_of_its_own() -> None:
    result = CliRunner().invoke(app, ["analyze", "--help"])
    assert result.exit_code == 0
    assert "--out" in plain(result.output)


def test_analyze_reports_a_bad_url_as_a_message_not_a_traceback() -> None:
    result = CliRunner().invoke(app, ["analyze", "https://example.com/nope"])
    assert result.exit_code != 0
    assert not isinstance(result.exception, ValueError)
    assert "is not a Warcraft Logs report code or URL" in result.stderr


def test_analyze_reports_a_missing_data_file_as_a_message_not_a_traceback(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A missing data/*.toml file raises FileNotFoundError, an OSError subclass.

    load_season_data runs after the report has already been fetched, so this is
    also a case where the user has already spent quota by the time it fails;
    it must still be reported as a message, not a traceback.
    """
    def raise_missing_file() -> None:
        raise FileNotFoundError("No data file at data/season.toml")

    monkeypatch.setattr("wowperf.cli.load_season_data", raise_missing_file)
    result = invoke_analyze(tmp_path)

    assert result.exit_code == 1
    assert "No data file at data/season.toml" in result.stderr
    assert "Traceback" not in result.output


def test_analyze_writes_non_ascii_player_names_intact(tmp_path: Path) -> None:
    """A real roster contains non-ASCII names; the write must not mangle them,
    the way `fetch` had to reconfigure stdout to survive a cp1252 console."""
    result = invoke_analyze(tmp_path, player_name="Кириллица")
    assert result.exit_code == 0, result.output
    written = tmp_path / "out" / "abc123-36.findings.json"
    raw = written.read_bytes()
    assert "Кириллица".encode() in raw


def test_fetch_prints_non_ascii_names_intact_on_a_non_utf8_console(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Real rosters carry non-ASCII names, and Windows gives the process a
    locale-dependent stdout encoding (commonly cp1252) that cannot hold them.
    A CliRunner with charset="cp1252" reproduces exactly that: without the
    stdout reconfigure, writing the JSON raises UnicodeEncodeError, the same
    crash seen against the real report, after the API quota was already spent.
    """
    fights = json.loads(FIXTURE.read_text(encoding="utf-8"))
    report = fights["reportData"]["report"]
    report["fights"][1]["name"] = "Подземелье"
    report["masterData"]["actors"][0]["name"] = "Кириллица"
    affixes: dict[str, Any] = {
        "gameData": {
            "affixes": [{"id": 9, "name": "Tyrannical"}, {"id": 10, "name": "Fortified"}]
        }
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        name = operation_name(json.loads(request.content)["query"])
        if name == "RateLimit":
            return quota_response(100.0)
        if name == "Affixes":
            return httpx.Response(200, json={"data": affixes})
        return httpx.Response(200, json={"data": fights})

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def fake_client(*args: Any, **kwargs: Any) -> httpx.Client:
        return real_client(transport=transport)

    monkeypatch.setattr(httpx, "Client", fake_client)
    monkeypatch.setenv("WCL_CLIENT_ID", "id")
    monkeypatch.setenv("WCL_CLIENT_SECRET", "secret")

    cp1252_runner = CliRunner(charset="cp1252")
    result = cp1252_runner.invoke(
        app, ["fetch", "abc123", "--cache-dir", str(tmp_path / "cache")]
    )

    assert result.exit_code == 0, result.output
    assert result.exception is None
    # result.stdout would mis-decode: the runner's own charset is cp1252, but the
    # bytes it captured are UTF-8 once the command reconfigures stdout. Decode the
    # raw bytes as UTF-8 to check what actually reached the stream.
    payload = json.loads(result.stdout_bytes.decode("utf-8"))
    assert payload["dungeon_name"] == "Подземелье"
    assert payload["players"][0]["name"] == "Кириллица"


def test_analyze_writes_a_comparison_block(tmp_path: Path) -> None:
    result = run_analyze(tmp_path, "--player", "Emberkin")

    assert result.exit_code == 0
    payload = written_findings(tmp_path)
    assert payload["player"] == "Emberkin"
    assert payload["comparison"]["compared"] is True
    assert payload["comparison"]["sample_size"] == {"speed": 1, "parse": {"emberkin-0": 1}}
    assert any(reference["report_code"] for reference in payload["comparison"]["references"])
    assert any(f["id"].startswith("compare.") for f in payload["findings"])


def test_the_findings_json_names_no_reference_character(tmp_path: Path) -> None:
    """The comparison block carries a link, never who ran the reference: the
    findings file is kept forever, and a table of other players' names is
    exactly the corpus the reference cache exists to avoid accumulating.

    Scoped to the comparison block rather than the whole file: the below-floor
    spells fallback (see `compare_spells_sample`'s docstring) is a documented,
    unrelated exception that still names one reference player in its own
    finding, kept deliberately because there it is one pairwise comparison,
    not a population claim drawn from the sample.

    Dumped with `ensure_ascii=False`: the default `ensure_ascii=True` would
    escape "Bríala" to `\\u00ed` and let the name's presence pass unnoticed.
    """
    result = run_analyze(tmp_path, "--player", "Emberkin")

    assert result.exit_code == 0
    payload = written_findings(tmp_path)
    dumped = json.dumps(payload["comparison"], ensure_ascii=False)
    assert PARSE_REFERENCE_CHARACTER_NAME not in dumped
    assert SPEED_REFERENCE_CHARACTER_NAME not in dumped


def test_every_reference_in_the_json_carries_a_url_and_no_duration(tmp_path: Path) -> None:
    result = run_analyze(tmp_path, "--player", "Emberkin")

    assert result.exit_code == 0
    payload = written_findings(tmp_path)
    references = payload["comparison"]["references"]
    assert references, "the fixture must produce at least one reference to make this a real test"
    for reference in references:
        assert reference["url"].startswith("https://www.warcraftlogs.com/reports/")
        assert "duration_seconds" not in reference
        assert "character_name" not in reference
        assert "medal" not in reference


def test_a_parse_reference_carries_the_disambiguated_name_not_the_raw_one(tmp_path: Path) -> None:
    """Two roster members can share a name — a cross-realm group ordinarily
    produces one — and `display_names` is what tells them apart. A record
    built from `player.name` would label both players' candidates identically,
    which is precisely what naming them was for."""
    result = run_analyze(
        tmp_path, "--all-players", teammates=(("Emberkin", "Warrior", "Protection"),)
    )

    assert result.exit_code == 0, result.output
    references = written_findings(tmp_path)["comparison"]["references"]
    parse_names = {
        reference["player_name"] for reference in references if reference["axis"] == "parse"
    }
    assert len(parse_names) == 2, parse_names
    assert all(name.startswith("Emberkin (actor ") for name in parse_names)


def test_a_reference_does_not_pay_for_the_streams_no_comparison_reads(tmp_path: Path) -> None:
    """Our own run loads every stream. A reference loads only the five that are read.

    Counted at the boundary rather than in the repository, because the saving is
    only real if the command actually asks for references the trimmed way.
    """
    calls: list[str] = []

    result = run_analyze(tmp_path, "--player", "Emberkin", calls=calls)

    assert result.exit_code == 0, result.output
    # More than one Casts proves references were loaded at all, so the counts
    # of one below are a trimmed reference and not an absent one.
    assert calls.count("Casts") > 1
    assert calls.count("DamageTaken") == 1
    # Ours, from its full load, and the parse reference's own: a council boss's
    # life ends at its death on either side. Our own second read, inside
    # debuff_log, is a cache hit; the speed reference reads none.
    assert calls.count("EnemyDeaths") == 2
    assert calls.count("Resurrects") == 1
    # Ours, and the parse reference's own: its boss debuffs need its pets and
    # its boss flags. Our own second read is a cache hit. The speed reference
    # reads no actors at all, which is what keeps this at two.
    assert calls.count("Actors") == 2


def on_the_boss(apply_ms: int, remove_ms: int) -> list[dict[str, Any]]:
    """One debuff of actor 693's, on the fixture's one boss (actor 699), over a span."""
    return [
        {"type": "applydebuff", "abilityGameID": 55078, "sourceID": 693,
         "targetID": 699, "timestamp": apply_ms},
        {"type": "removedebuff", "abilityGameID": 55078, "sourceID": 693,
         "targetID": 699, "timestamp": remove_ms},
    ]


def test_a_compared_run_reads_both_sides_debuffs_on_the_boss(tmp_path: Path) -> None:
    """One parse reference is below the floor, so the gap is stated pairwise.
    Ours kept the debuff on the boss for 1s of its 4s pull and theirs for all
    4s, a 25% against 100% gap that clears every threshold.
    """
    calls: list[str] = []
    result = run_analyze(
        tmp_path,
        calls=calls,
        boss_pull_reports=("abc123", PARSE_REFERENCE_CODE),
        debuff_rows_by_code={
            "abc123": on_the_boss(1000, 2000),
            PARSE_REFERENCE_CODE: on_the_boss(1000, 5000),
        },
    )

    assert result.exit_code == 0, result.output
    assert calls.count("EnemyDebuffs") == 2
    ids = [finding["id"] for finding in written_findings(tmp_path)["findings"]]
    assert "compare.uptime.debuff.0.emberkin-0" in ids
    debuffs = written_findings(tmp_path)["comparison_tables"]["emberkin-0"]["debuffs"]
    assert (debuffs["unmeasured_no_death"], debuffs["undebuffed_deaths"]) == (0, 0)


def test_a_teammate_taking_our_debuff_over_leaves_no_gap(tmp_path: Path) -> None:
    """The run above, with a teammate (actor 700) holding the same debuff on the
    boss for the 3s ours was off, never at once. Our 25% is then shared, not a
    gap: only the run's own roster, handed down from `analyze`, can say so."""
    teammate = [{**row, "sourceID": 700} for row in on_the_boss(2000, 5000)]
    result = run_analyze(
        tmp_path,
        teammates=(("Stonewake", "Warrior", "Arms"),),
        boss_pull_reports=("abc123", PARSE_REFERENCE_CODE),
        debuff_rows_by_code={
            "abc123": on_the_boss(1000, 2000) + teammate,
            PARSE_REFERENCE_CODE: on_the_boss(1000, 5000),
        },
    )

    assert result.exit_code == 0, result.output
    ids = [finding["id"] for finding in written_findings(tmp_path)["findings"]]
    assert not [one for one in ids if one.startswith("compare.uptime.debuff.")]


def test_no_compare_reads_no_debuff_stream(tmp_path: Path) -> None:
    calls: list[str] = []

    result = run_analyze(tmp_path, "--no-compare", calls=calls)

    assert result.exit_code == 0, result.output
    assert "EnemyDebuffs" not in calls


def boss_finding(tmp_path: Path, finding_id: str) -> dict[str, Any]:
    """The one finding of that id in the findings file `analyze` wrote."""
    [found] = [
        one for one in written_findings(tmp_path)["findings"] if one["id"] == finding_id
    ]
    return cast(dict[str, Any], found)


def test_our_own_failed_debuff_stream_still_writes_the_report_and_says_so(
    tmp_path: Path,
) -> None:
    """Drives the swallow in `cli._debuff_log`: a 500 on our stream must not
    discard a report already paid for, and the finding names our side as absent."""
    result = run_analyze(
        tmp_path,
        boss_pull_reports=("abc123", PARSE_REFERENCE_CODE),
        debuff_rows_by_code={PARSE_REFERENCE_CODE: on_the_boss(1000, 5000)},
        debuff_status_by_code={"abc123": 500},
    )

    assert result.exit_code == 0, result.output
    unavailable = boss_finding(tmp_path, "compare.uptime.debuff.unavailable.emberkin-0")
    assert "our debuff data absent" in unavailable["evidence"]
    ids = [one["id"] for one in written_findings(tmp_path)["findings"]]
    assert "compare.uptime.debuff.0.emberkin-0" not in ids


def test_a_reference_whose_debuff_stream_failed_is_counted_as_having_none(
    tmp_path: Path,
) -> None:
    """The run survives, and the finding is not the gap a working reference
    would give: no reference in the sample returned any debuff data."""
    result = run_analyze(
        tmp_path,
        boss_pull_reports=("abc123", PARSE_REFERENCE_CODE),
        debuff_rows_by_code={"abc123": on_the_boss(1000, 2000)},
        debuff_status_by_code={PARSE_REFERENCE_CODE: 500},
    )

    assert result.exit_code == 0, result.output
    unavailable = boss_finding(tmp_path, "compare.uptime.debuff.unavailable.emberkin-0")
    assert "0 of 1 references returned debuff data" in unavailable["evidence"]
    ids = [one["id"] for one in written_findings(tmp_path)["findings"]]
    assert "compare.uptime.debuff.0.emberkin-0" not in ids


def test_our_failed_debuff_stream_is_asked_for_once_across_subjects(tmp_path: Path) -> None:
    """A failure is not cached on disk, so only the memoised reader keeps the
    second subject from asking for our stream again."""
    requests: list[str] = []

    result = run_analyze(
        tmp_path,
        "--player", "Emberkin", "--player", "Stonewake",
        teammates=ANALYZE_TEAMMATES,
        boss_pull_reports=("abc123", PARSE_REFERENCE_CODE),
        debuff_status_by_code={"abc123": 500},
        debuff_requests=requests,
    )

    assert result.exit_code == 0, result.output
    assert written_findings(tmp_path)["comparison"]["players"] == ["emberkin-0", "stonewake-1"]
    assert requests.count("abc123") == 1


@pytest.mark.parametrize("spent", ["abc123", PARSE_REFERENCE_CODE])
def test_a_spent_budget_on_a_debuff_stream_stops_analyze(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, spent: str
) -> None:
    """A refusal that outlasts the client's waits is every later request's
    failure, ours or a reference's: `RateLimitExceeded` is a `WclError`, and
    swallowing it as one stream's absence would walk on into the next."""
    monkeypatch.setattr(time, "sleep", lambda _seconds: None)

    result = run_analyze(
        tmp_path,
        boss_pull_reports=("abc123", PARSE_REFERENCE_CODE),
        debuff_status_by_code={spent: 429},
    )

    assert result.exit_code == 1
    assert "hourly point budget is spent" in plain(result.output)
    assert not list((tmp_path / "out").glob("*.findings.json"))


def test_no_compare_skips_both_references(tmp_path: Path) -> None:
    result = run_analyze(tmp_path, "--no-compare")

    assert result.exit_code == 0
    payload = written_findings(tmp_path)
    assert payload["comparison"]["compared"] is False
    # Nobody was compared at all, so the parse axis names no player.
    assert payload["comparison"]["sample_size"] == {"speed": 0, "parse": {}}
    assert payload["comparison"]["references"] == []
    assert not any(f["id"].startswith("compare.") for f in payload["findings"])
    # An empty table and an absent key are different claims: this one says the
    # tool measured nobody, not that it forgot to say.
    assert payload["comparison_tables"] == {}


def test_reference_responses_are_cached_apart_from_the_runs_own(tmp_path: Path) -> None:
    result = invoke_analyze(tmp_path)
    assert result.exit_code == 0, result.output
    own = [p.read_text(encoding="utf-8") for p in (tmp_path / "cache").glob("*.json")]
    references = [
        p.read_text(encoding="utf-8")
        for p in (tmp_path / "cache" / "references").glob("*.json")
    ]
    assert own and references
    # The leaderboard rows and the reference report's own responses name its code;
    # nothing fetched for our own run does. (The affix table, argument-free, may
    # legitimately be cached in both tiers.)
    assert not any(SPEED_REFERENCE_CODE in text for text in own)
    assert any(SPEED_REFERENCE_CODE in text for text in references)


def test_no_compare_writes_nothing_under_references(tmp_path: Path) -> None:
    result = run_analyze(tmp_path, "--no-compare")
    assert result.exit_code == 0, result.output
    assert not (tmp_path / "cache" / "references").exists()


def test_an_unknown_player_exits_and_lists_the_roster(tmp_path: Path) -> None:
    result = run_analyze(tmp_path, "--player", "Nobody")

    assert result.exit_code == 1
    assert "Emberkin" in result.output


def test_the_player_defaults_to_the_report_owner(tmp_path: Path) -> None:
    # The API lowercases the owner's name; the roster does not.
    result = run_analyze(tmp_path)

    assert result.exit_code == 0
    assert written_findings(tmp_path)["player"] == "Emberkin"


def test_by_default_only_the_report_owner_is_compared(tmp_path: Path) -> None:
    """The default costs what it always cost: a run given a full roster and
    neither flag draws one parse sample, not one per player."""
    result = run_analyze(tmp_path, teammates=ANALYZE_TEAMMATES)

    assert result.exit_code == 0, result.output
    assert written_findings(tmp_path)["comparison"]["players"] == ["emberkin-0"]


def test_naming_two_players_compares_both_and_makes_the_first_the_subject(
    tmp_path: Path,
) -> None:
    result = run_analyze(
        tmp_path, "--player", "Stonewake", "--player", "Emberkin", teammates=ANALYZE_TEAMMATES
    )

    assert result.exit_code == 0, result.output
    payload = written_findings(tmp_path)
    assert payload["player"] == "Stonewake"
    assert payload["comparison"]["players"] == ["stonewake-1", "emberkin-0"]


def test_all_players_compares_the_whole_roster(tmp_path: Path) -> None:
    result = run_analyze(tmp_path, "--all-players", teammates=ANALYZE_TEAMMATES)

    assert result.exit_code == 0, result.output
    payload = written_findings(tmp_path)
    assert len(payload["comparison"]["players"]) == ANALYZE_ROSTER_SIZE
    # The wholly non-Latin name keeps no ASCII letter, so its slug is the
    # fallback plus its roster index — and the whole roster means it too.
    assert payload["comparison"]["players"] == ["emberkin-0", "stonewake-1", "player-2"]


def test_all_players_with_a_named_player_keeps_that_player_as_the_subject(
    tmp_path: Path,
) -> None:
    """The two flags combine rather than conflict: one decides who the report is
    about, the other how many players it compares."""
    result = run_analyze(
        tmp_path, "--all-players", "--player", "Stonewake", teammates=ANALYZE_TEAMMATES
    )

    assert result.exit_code == 0, result.output
    payload = written_findings(tmp_path)
    assert payload["player"] == "Stonewake"
    assert len(payload["comparison"]["players"]) == ANALYZE_ROSTER_SIZE
    assert payload["comparison"]["players"][0] == "stonewake-1"


def test_the_same_player_named_twice_is_compared_once(tmp_path: Path) -> None:
    """Two subjects sharing a slug would mint two findings under one id, so the
    page would draw that player's rows twice under duplicate element ids."""
    result = run_analyze(
        tmp_path, "--player", "Emberkin", "--player", "emberkin", teammates=ANALYZE_TEAMMATES
    )

    assert result.exit_code == 0, result.output
    payload = written_findings(tmp_path)
    assert payload["comparison"]["players"] == ["emberkin-0"]
    ids = [finding["id"] for finding in payload["findings"]]
    assert len(ids) == len(set(ids))


def test_no_compare_makes_both_flags_inert_rather_than_an_error(tmp_path: Path) -> None:
    result = run_analyze(
        tmp_path, "--all-players", "--no-compare", teammates=ANALYZE_TEAMMATES
    )

    assert result.exit_code == 0, result.output
    assert written_findings(tmp_path)["comparison"]["players"] == []


def test_an_unknown_name_says_which_one_missed(tmp_path: Path) -> None:
    result = run_analyze(
        tmp_path, "--player", "Emberkin", "--player", "Nobodyhere", teammates=ANALYZE_TEAMMATES
    )

    assert result.exit_code == 1
    assert "Nobodyhere" in result.output
    # The message names the one that missed, not the last one checked: only the
    # roster listing that follows may mention the name that resolved.
    assert "Emberkin" not in result.output.split("is not in this run's roster")[0]


def test_an_empty_player_name_is_refused_rather_than_read_as_the_owner(tmp_path: Path) -> None:
    """`--player "$WHO"` with `WHO` unset asks for a player the tool cannot
    name. Substituting the report owner would add a compared player, and a
    leaderboard query for them, that nobody asked for."""
    result = run_analyze(
        tmp_path, "--player", "Stonewake", "--player", "", teammates=ANALYZE_TEAMMATES
    )

    assert result.exit_code == 1
    assert "is not a name" in result.output
    # The same closing sentence an unknown name gets, so the two read as one rule.
    assert "Pass --player with one of:" in result.output


ROSTER_HINT_PREFIX = "Pass --player with one of: "


def _roster_offered(hint: str) -> list[str]:
    """The spellings a roster hint offered, in the order it printed them."""
    assert ROSTER_HINT_PREFIX in hint, hint
    return hint.split(ROSTER_HINT_PREFIX, 1)[1].splitlines()[0].strip().split(", ")


def _roster_run(*roster: tuple[int, str]) -> Run:
    """A run whose roster is exactly these (actor id, name) pairs.

    Resolving a `--player` name reads the roster and the report owner and
    nothing else, so everything else is left at its emptiest.
    """
    return Run(
        report_code="abc123",
        fight_id=36,
        dungeon_name="Den of Nalorakk",
        encounter_id=12660,
        keystone_level=16,
        affix_ids=(),
        keystone_time_ms=1_909_000,
        keystone_bonus=1,
        count_reached=744,
        count_required=729,
        npc_counts=(),
        players=tuple(
            Player(
                actor_id=actor_id, name=name, class_name="Mage", spec="Arcane", item_level=318
            )
            for actor_id, name in roster
        ),
        pulls=(),
    )


def test_a_disambiguated_spelling_resolves_to_the_member_it_names() -> None:
    """The second of two same-named members is reachable, not merely visible.

    `display_names` is what tells them apart, and the raw name reaches only the
    first, so without this the second player could be listed and never asked for.
    """
    run = _roster_run((693, "Emberkin"), (700, "Emberkin"))
    names = display_names(run.players)

    assert _resolve_player(run.players, run.owner_name, names[700], names).actor_id == 700
    assert _resolve_player(run.players, run.owner_name, names[693], names).actor_id == 693


def test_every_spelling_the_roster_hint_offers_resolves_to_a_member_of_its_own() -> None:
    """The hint and the set of accepted names, asserted against each other.

    A message that suggests a value the tool then refuses is a loop, and two
    hand-written literals here would let the two drift apart again.
    """
    run = _roster_run((693, "Emberkin"), (700, "Emberkin"), (701, "Stonewake"))
    names = display_names(run.players)

    offered = _roster_offered(_roster_hint(names))

    assert len(offered) == len(run.players)
    assert {
        _resolve_player(run.players, run.owner_name, one, names).actor_id for one in offered
    } == {693, 700, 701}


def test_a_raw_name_resolves_as_it_always_did_and_an_ambiguous_one_takes_the_first() -> None:
    """The overwhelmingly common invocation, unchanged.

    Where a name is held by two members it still reaches the first rather than
    becoming an error, and the match still folds case because Warcraft Logs
    lowercases the report owner's name.
    """
    run = _roster_run((693, "Emberkin"), (700, "Emberkin"), (701, "Stonewake"))
    names = display_names(run.players)

    assert _resolve_player(run.players, run.owner_name, "Stonewake", names).actor_id == 701
    assert _resolve_player(run.players, run.owner_name, "stonewake", names).actor_id == 701
    assert _resolve_player(run.players, run.owner_name, "Emberkin", names).actor_id == 693


def test_an_empty_owner_name_matches_nobody_rather_than_the_first_member() -> None:
    """`"" == ""` is as true as `"" in anything`.

    A display name compared against an empty request must miss: a run whose
    owner Warcraft Logs named with an empty string would otherwise be analysed
    as whoever the roster happens to list first, silently and under the wrong
    player's name.
    """
    run = _roster_run((693, "Emberkin")).model_copy(update={"owner_name": ""})
    names = display_names(run.players)

    with pytest.raises(ValueError, match="is not in this run's roster"):
        _resolve_player(run.players, run.owner_name, None, names)


def test_the_second_of_two_same_named_players_is_addressable_from_the_command_line(
    tmp_path: Path,
) -> None:
    """The whole loop, end to end: refuse a name, then use what the refusal offered.

    Both spellings are read out of the hint rather than written down here, so
    the command's own message is what this test types back at it.
    """
    two_emberkins = (("Emberkin", "Warrior", "Protection"),)
    refused = run_analyze(
        tmp_path / "refused", "--player", "Nobodyhere", teammates=two_emberkins
    )
    assert refused.exit_code == 1
    offered = _roster_offered(refused.output)
    assert len(offered) == 2, offered

    compared: list[list[str]] = []
    for index, name in enumerate(offered):
        out = tmp_path / f"named{index}"
        result = run_analyze(out, "--player", name, teammates=two_emberkins)
        assert result.exit_code == 0, (name, result.output)
        compared.append(written_findings(out)["comparison"]["players"])

    # One player each, and not the same one: the two spellings reach the two
    # members, rather than both landing on whichever the raw name reaches.
    assert [len(one) for one in compared] == [1, 1], compared
    assert compared[0] != compared[1], compared


def test_the_compared_players_are_exactly_the_ones_the_findings_and_the_cards_name(
    tmp_path: Path,
) -> None:
    """`comparison.players`, the slugs stamped onto the findings, and the cards
    the page gives a comparison section all come off one list of subjects.

    Were they rebuilt separately they could drift, and a card would then read
    "no parse comparison was requested for this player" while carrying that
    player's own comparison rows.
    """
    result = run_analyze(
        tmp_path, "--player", "Emberkin", "--player", "Stonewake", teammates=ANALYZE_TEAMMATES
    )

    assert result.exit_code == 0, result.output
    payload = written_findings(tmp_path)
    requested = set(payload["comparison"]["players"])
    assert requested == {"emberkin-0", "stonewake-1"}
    stamped = {
        finding["player_slug"] for finding in payload["findings"] if finding["player_slug"]
    }
    assert stamped == requested
    html = (tmp_path / "out" / "abc123-36.html").read_text(encoding="utf-8")
    cards = player_cards(html)
    assert len(cards) == ANALYZE_ROSTER_SIZE
    # Which card, not how many. The sentence and the comparison rows are
    # decided separately, so a page that landed one player's rows on another
    # player's card carries exactly as many of each as this run should, and
    # satisfies any count written over the whole page.
    for slug in sorted(requested):
        assert NOT_REQUESTED not in cards[slug], slug
        assert 'id="finding-compare.' in cards[slug], slug
    for slug in sorted(set(cards) - requested):
        assert NOT_REQUESTED in cards[slug], slug
        assert 'id="finding-compare.' not in cards[slug], slug


def test_all_players_draws_one_parse_leaderboard_per_player_and_one_speed_leaderboard(
    tmp_path: Path,
) -> None:
    """What `--all-players` costs, counted rather than reasoned about.

    The parse axis is a specialisation's own leaderboard, so it is drawn once
    per compared player; the speed axis is a fact about the run and is drawn
    once however many players are compared. Stated as a ratio against the
    default run rather than as a figure, because how many queries one draw
    takes is `top_parses`' widening loop's business and not this claim's.
    """
    everyone: list[str] = []
    owner_only: list[str] = []
    widened = run_analyze(
        tmp_path / "everyone", "--all-players", teammates=ANALYZE_TEAMMATES, calls=everyone
    )
    default = run_analyze(tmp_path / "owner", teammates=ANALYZE_TEAMMATES, calls=owner_only)

    assert widened.exit_code == 0, widened.output
    assert default.exit_code == 0, default.output
    one_draw = owner_only.count("CharacterRankings")
    # Without this the two assertions below would both hold at zero queries.
    assert one_draw
    assert owner_only.count("FightRankings")
    assert everyone.count("CharacterRankings") == one_draw * ANALYZE_ROSTER_SIZE
    assert everyone.count("FightRankings") == owner_only.count("FightRankings")


def test_a_player_with_no_specialisation_gets_a_card_saying_why_not(tmp_path: Path) -> None:
    """A log can leave `friendlySpecs` short, and the roster then carries a
    player with no specialisation. Their card must say that, rather than
    reporting the leaderboard as empty when none was ever asked."""
    result = run_analyze(tmp_path, "--all-players", teammates=(("Bríala", "Priest", ""),))

    assert result.exit_code == 0, result.output
    payload = written_findings(tmp_path)
    # They were compared, so the absence is theirs rather than "not requested".
    assert payload["comparison"]["sample_size"]["parse"]["briala-1"] == 0
    html = (tmp_path / "out" / "abc123-36.html").read_text(encoding="utf-8")
    assert "no specialisation" in html
    assert "Spell and talent comparison for Bríala" in html


def test_the_sample_size_names_every_compared_players_own_sample(tmp_path: Path) -> None:
    """The parse axis is drawn once per player, so its size is a figure per
    player: a scalar read off the subject alone would under-report the rest."""
    result = run_analyze(
        tmp_path, "--player", "Emberkin", "--player", "Stonewake", teammates=ANALYZE_TEAMMATES
    )

    assert result.exit_code == 0, result.output
    payload = written_findings(tmp_path)
    assert payload["comparison"]["sample_size"] == {
        "speed": 1,
        "parse": {"emberkin-0": 1, "stonewake-1": 1},
    }


def test_a_bracket_that_lies_stops_the_command(tmp_path: Path) -> None:
    result = run_analyze(tmp_path, bracket_data=11)

    assert result.exit_code == 1
    assert "bracket" in result.output.lower()


def test_a_reference_that_fails_to_load_falls_through_to_the_next_row(tmp_path: Path) -> None:
    """Reproduces a reference fight whose report cannot be loaded (deleted, private,
    an unfinished fight, or a roster gap): the first leaderboard row is unusable, so
    `analyze` must fall through to the next row rather than aborting the command."""
    transport = build_analyze_transport(
        speed_rows=[_broken_speed_row("brokenspeed1", 901), _speed_row(16)],
        parse_rows=[_broken_parse_row("brokenparse1", 902), _parse_row(16)],
    )
    result = _invoke(tmp_path, ["--player", "Emberkin"], transport)

    assert result.exit_code == 0, result.output
    payload = written_findings(tmp_path)
    assert payload["comparison"]["compared"] is True
    references = payload["comparison"]["references"]
    loaded_speed = [r["report_code"] for r in references if r["axis"] == "speed" and r["loaded"]]
    loaded_parse = [r["report_code"] for r in references if r["axis"] == "parse" and r["loaded"]]
    assert loaded_speed == [SPEED_REFERENCE_CODE]
    assert loaded_parse == [PARSE_REFERENCE_CODE]


def test_every_candidate_failing_to_load_yields_compared_false(tmp_path: Path) -> None:
    """Every row on both leaderboards fails to load: the command must still write
    the findings already computed for the run under analysis, with no reference."""
    transport = build_analyze_transport(
        speed_rows=[
            _broken_speed_row("brokenspeed1", 901),
            _broken_speed_row("brokenspeed2", 902),
        ],
        parse_rows=[
            _broken_parse_row("brokenparse1", 903),
            _broken_parse_row("brokenparse2", 904),
        ],
    )
    result = _invoke(tmp_path, [], transport)

    assert result.exit_code == 0, result.output
    payload = written_findings(tmp_path)
    assert payload["comparison"]["compared"] is False
    # The owner was compared and their leaderboard yielded nothing, which is
    # not the same as nobody having been compared at all.
    assert payload["comparison"]["sample_size"] == {"speed": 0, "parse": {"emberkin-0": 0}}
    assert all(not r["loaded"] for r in payload["comparison"]["references"])
    assert any(f["id"] == "compare.speed.unavailable" for f in payload["findings"])


def test_an_empty_leaderboard_degrades_to_no_comparison(tmp_path: Path) -> None:
    result = run_analyze(tmp_path, rankings=[])

    assert result.exit_code == 0
    payload = written_findings(tmp_path)
    assert payload["comparison"]["compared"] is False
    assert any(f["id"] == "compare.speed.unavailable" for f in payload["findings"])


def test_comparison_fields_hold_correct_values(tmp_path: Path) -> None:
    """Asserts the values in the references list, not just their keys.

    The fixture's mock data is chosen to match the task brief's specimen values.
    This test pins the contract to fixed literals so a future swap (e.g. report
    code or keystone level) would fail, not silently produce wrong output on
    screen.
    """
    result = run_analyze(tmp_path, "--player", "Emberkin")

    assert result.exit_code == 0
    payload = written_findings(tmp_path)
    references = {r["axis"]: r for r in payload["comparison"]["references"]}

    speed_reference = references["speed"]
    assert speed_reference["report_code"] == "71cv4MRdNCp8ZFjG"
    assert speed_reference["fight_id"] == 28
    assert speed_reference["keystone_level"] == 16
    assert (
        speed_reference["url"] == "https://www.warcraftlogs.com/reports/71cv4MRdNCp8ZFjG?fight=28"
    )
    assert speed_reference["loaded"] is True
    assert speed_reference["reason"] == ""
    # The speed axis is drawn once for the run, so its records name no player.
    assert speed_reference["player_slug"] == ""
    assert speed_reference["player_name"] == ""
    assert set(speed_reference.keys()) == {
        "axis", "report_code", "fight_id", "keystone_level", "url", "loaded", "reason",
        "from_cache", "player_slug", "player_name",
    }

    parse_reference = references["parse"]
    assert parse_reference["report_code"] == "37FzMg9pVPH6fnJT"
    assert parse_reference["fight_id"] == 41
    assert parse_reference["keystone_level"] == 16
    assert (
        parse_reference["url"] == "https://www.warcraftlogs.com/reports/37FzMg9pVPH6fnJT?fight=41"
    )
    assert parse_reference["loaded"] is True
    assert parse_reference["reason"] == ""
    # The parse axis is drawn per player, and the record says for whom.
    assert parse_reference["player_slug"] == "emberkin-0"
    assert parse_reference["player_name"] == "Emberkin"
    assert set(parse_reference.keys()) == {
        "axis", "report_code", "fight_id", "keystone_level", "url", "loaded", "reason",
        "from_cache", "player_slug", "player_name",
    }


def test_the_findings_json_mirrors_every_field_a_reference_record_carries(
    tmp_path: Path,
) -> None:
    """The JSON's reference block is hand-built rather than dumped from the
    model, so nothing but this notices a field of `ReferenceRecord` that never
    reaches the file. A reader who cannot see which player's sample weighed a
    candidate cannot check that comparison's provenance at all."""
    result = run_analyze(tmp_path, "--player", "Emberkin")

    assert result.exit_code == 0, result.output
    references = written_findings(tmp_path)["comparison"]["references"]
    assert references, "the fixture must produce at least one reference to make this a real test"
    for reference in references:
        assert set(reference) == set(ReferenceRecord.model_fields)


def test_a_compared_run_fetches_both_players_auras_and_reports_uptime(tmp_path: Path) -> None:
    """The defining feature of this task: two `AuraTable` queries, one per player,
    feeding a real, populated uptime finding -- not the `unavailable` fallback a
    missing counterpart (or a fixture with no key clock at all) would silently
    produce instead, satisfying `any(id.startswith("compare.uptime."))` either
    way and hiding the bug.

    Both fights run 1,920s by the shared fixture's own clock, and buffs are
    judged over it. `aura_rows_by_code` gives both sides the same ability, ours
    for half the key and theirs for all of it, so the gap clears the reporting
    thresholds in `wowperf.domain.comparison.uptime` -- and our own side must
    carry the ability at all, or `_gap_findings` drops it as attributed to
    someone else's kit rather than this player's.
    """
    calls: list[str] = []
    result = run_analyze(
        tmp_path,
        calls=calls,
        aura_rows_by_code={
            "abc123": {
                "onSelf": [
                    {
                        "guid": 999,
                        "name": "Power Infusion",
                        "totalUptime": 960000,
                        "totalUses": 1,
                        "bands": [{"startTime": 0, "endTime": 960000}],
                    }
                ],
            },
            PARSE_REFERENCE_CODE: {
                "onSelf": [
                    {
                        "guid": 999,
                        "name": "Power Infusion",
                        "totalUptime": 1920000,
                        "totalUses": 1,
                        "bands": [{"startTime": 0, "endTime": 1920000}],
                    }
                ],
            },
        },
    )

    payload = written_findings(tmp_path)
    ids = [f["id"] for f in payload["findings"]]

    assert result.exit_code == 0, result.output
    assert calls.count("AuraTable") == 2
    assert "compare.uptime.self.0.emberkin-0" in ids


def test_the_talent_row_links_the_reference_fight_the_member_was_built_from(
    tmp_path: Path,
) -> None:
    """The sixth value `_samples` copies onto a member, and the only one nothing else pins.

    A `ParseMember` is built from six values read off one leaderboard row, and
    five are already held to the row by other tests here: the report code twice
    over in the provenance records, and the character name, roster, route and
    boss seconds by the uptime test above, which cannot report a gap unless all
    four are the reference's own.

    `fight_id` had nothing. The aura fake keys on report code alone, so a wrong
    fight id still returns the reference's auras; and the provenance record's
    url is built straight from the row rather than from the member, so it
    cannot notice either. The one thing built from `theirs.fight_id` is the
    link `compare_talents` hands a reader who is being asked to copy a
    stranger's build -- so that link is what this pins, and a mistyped field
    sends the reader to the wrong fight of the right report.

    The url is spelled out rather than composed from `PARSE_REFERENCE_FIGHT`:
    an expected value read off the same constant the code read would agree with
    itself however the wiring was crossed.
    """
    result = run_analyze(tmp_path, "--player", "Emberkin")

    assert result.exit_code == 0, result.output
    findings = {f["id"]: f for f in written_findings(tmp_path)["findings"]}
    talents = findings["compare.talents.emberkin-0"]

    assert (
        "top-ranked parse: https://www.warcraftlogs.com/reports/37FzMg9pVPH6fnJT?fight=41"
        in talents["evidence"]
    )


def test_a_counterpart_missing_from_the_references_own_roster_fetches_no_extra_auras(
    tmp_path: Path,
) -> None:
    """When the parse leaderboard names a player the reference's own roster does
    not contain, `find_player` can never resolve the counterpart, and the
    counterpart's aura fetch never fires — a state `cli.analyze` already handles.
    Our own auras must not be fetched a second time for the comparison once
    `load_run_with_auras` has already fetched them for the whole roster before
    the comparison ever runs: the only `AuraTable` queries this run issues are
    that roster-wide fetch, one per roster player (`OUR_RUN`, the roster
    `build_analyze_transport`'s default `player_name` answers for report
    abc123). Nothing pays for the ghost's unresolved counterpart, and nothing
    pays for `our_auras` again."""
    calls: list[str] = []
    ghost_row = {**_parse_row(16), "name": "Ghost"}
    transport = build_analyze_transport(parse_rows=[ghost_row], calls=calls)
    result = _invoke(tmp_path, [], transport)

    assert result.exit_code == 0, result.output
    assert calls.count("AuraTable") == len(OUR_RUN.players)


def test_no_compare_still_fetches_the_roster_aura_table(tmp_path: Path) -> None:
    """`--no-compare` skips the reference lookups
    (`test_no_compare_skips_both_references`), but still fetches every roster
    player's own aura table: `load_run_with_auras` runs before the `if not
    no_compare` branch, which is what lets a --no-compare report draw cover
    windows at all."""
    calls: list[str] = []
    result = run_analyze(tmp_path, "--no-compare", calls=calls)

    assert result.exit_code == 0
    assert "AuraTable" in calls


def test_an_aura_fetch_that_fails_still_writes_the_report(tmp_path: Path) -> None:
    """Drives the `WclError` branch of `cli._auras`: a null `data` block now makes
    `WclClient.execute` itself raise `WclError`, before `cached_query`'s own
    `require_report` guard is ever reached."""
    result = run_analyze(tmp_path, aura_response=httpx.Response(200, json={"data": None}))

    payload = written_findings(tmp_path)
    ids = [f["id"] for f in payload["findings"]]

    assert result.exit_code == 0, result.output
    assert "compare.uptime.unavailable.emberkin-0" in ids


def test_a_graphql_error_on_the_aura_query_still_writes_the_report(tmp_path: Path) -> None:
    """Drives the `WclError` branch of `cli._auras`: a GraphQL `errors` array makes
    `WclClient.execute` raise `WclError`, the same shape `test_client.py` uses."""
    result = run_analyze(
        tmp_path,
        aura_response=httpx.Response(
            200, json={"errors": [{"message": "aura table is temporarily unavailable"}]}
        ),
    )

    payload = written_findings(tmp_path)
    ids = [f["id"] for f in payload["findings"]]

    assert result.exit_code == 0, result.output
    assert "compare.uptime.unavailable.emberkin-0" in ids


def test_a_non_429_http_failure_on_the_aura_query_still_writes_the_report(tmp_path: Path) -> None:
    """A 500 on the aura query raises `httpx.HTTPStatusError` from
    `WclClient.execute`'s `response.raise_for_status()` — neither `IngestError` nor
    `WclError`, so `_auras` must catch `httpx.HTTPError` too or this kills the whole
    command and discards findings the user already paid quota for."""
    result = run_analyze(tmp_path, aura_response=httpx.Response(500, text="internal error"))

    payload = written_findings(tmp_path)
    ids = [f["id"] for f in payload["findings"]]

    assert result.exit_code == 0, result.output
    assert "compare.uptime.unavailable.emberkin-0" in ids


# ---------------------------------------------------------------------------
# `_samples`: drawing up to `SAMPLE_SIZE` references per axis, and recording
# every candidate the leaderboard offered along the way. Exercised directly,
# against a `WclRankingRepository`/`WclRunRepository` pair backed by a mock
# transport, rather than through the full `analyze` command: what matters here
# is the sampling and exclusion logic, not argument parsing or file output.
# ---------------------------------------------------------------------------

OUR_RUN = Run(
    report_code="abc123",
    fight_id=36,
    dungeon_name="Den of Nalorakk",
    encounter_id=12660,
    keystone_level=16,
    affix_ids=(9, 10, 147),
    keystone_time_ms=1909000,
    keystone_bonus=1,
    count_reached=744,
    count_required=729,
    npc_counts=(),
    players=(
        Player(actor_id=1, name="Emberkin", class_name="Mage", spec="Arcane", item_level=300),
    ),
    pulls=(),
)
SUBJECT = OUR_RUN.players[0]

# A second roster member, distinct from `SUBJECT`, so a test can pin "excludes
# a candidate containing one of our teammates" apart from "excludes a
# candidate containing the analysed player" — every other roster-exclusion
# test below gives `OUR_RUN` a single-player roster, which cannot tell the
# two apart.
OUR_TEAMMATE = Player(
    actor_id=2, name="Shieldmate", class_name="Warrior", spec="Protection", item_level=300
)
OUR_RUN_WITH_TEAMMATE = OUR_RUN.model_copy(update={"players": (*OUR_RUN.players, OUR_TEAMMATE)})

# A roster for the per-player parse tests: a second member whose
# specialisation differs from `SUBJECT`'s, so the two draw from different
# leaderboards, and whose name mints the slug those tests name.
OUR_TANK = Player(
    actor_id=2, name="Stonewake", class_name="Warrior", spec="Protection", item_level=300
)
OUR_RUN_WITH_TANK = OUR_RUN.model_copy(update={"players": (*OUR_RUN.players, OUR_TANK)})

# A roster member whose specialisation never arrived: `friendlySpecs` can be
# short or absent, and `ingest` then leaves `spec` empty rather than guessing.
OUR_SPECLESS = Player(actor_id=3, name="Bríala", class_name="Priest", spec="", item_level=300)
OUR_RUN_WITH_SPECLESS = OUR_RUN.model_copy(update={"players": (*OUR_RUN.players, OUR_SPECLESS)})

# Who `_samples` draws a parse sample for, each paired with the slug
# `slugs_by_actor` mints from their roster position and the name
# `display_names` spells them by.
SUBJECT_ONLY = (RequestedPlayer(SUBJECT, "emberkin-0", "Emberkin"),)
TWO_SUBJECTS = (
    RequestedPlayer(SUBJECT, "emberkin-0", "Emberkin"),
    RequestedPlayer(OUR_TANK, "stonewake-1", "Stonewake"),
)
SPECLESS_SUBJECTS = (
    RequestedPlayer(SUBJECT, "emberkin-0", "Emberkin"),
    RequestedPlayer(OUR_SPECLESS, "briala-1", "Bríala"),
)


def _candidate_speed_row(code: str, fight_id: int = 1, level: int = 16) -> dict[str, Any]:
    return {
        "duration": 1000000,
        "report": {"code": code, "fightID": fight_id, "startTime": 1},
        "deaths": 0,
        "bracketData": level,
        "affixes": [9, 10, 147],
        "team": [{"class": "Warrior", "spec": "Protection"}],
        "medal": "silver",
        "score": 400.0,
    }


def _candidate_parse_row(
    code: str,
    fight_id: int = 1,
    level: int = 16,
    character_name: str = "Someone",
    class_name: str = "Mage",
    spec: str = "Arcane",
) -> dict[str, Any]:
    """A leaderboard row naming `character_name` in report `code`.

    `character_name` must be on the roster the paired `_candidate_fights_payload`
    gives that report: `_fetch_parse_auras` resolves the parser with
    `find_player(member.players, member.character_name)`, both carried onto the
    member from this row's report, so a row naming somebody the reference's own
    roster does not hold is a reference no comparison can ever use. The default
    pairs with the default roster.
    """
    return {
        "name": character_name,
        "class": class_name,
        "spec": spec,
        "duration": 1000000,
        "report": {"code": code, "fightID": fight_id, "startTime": 1},
        "bracketData": level,
        "affixes": [9, 10, 147],
        "medal": "silver",
        "score": 400.0,
    }


def _candidate_fights_payload(
    code: str,
    fight_id: int = 1,
    roster: tuple[str, ...] = ("Someone",),
    keystone_level: int = 16,
) -> dict[str, Any]:
    actors = [
        {"id": index + 1, "name": name, "subType": "Mage", "server": "Hyjal"}
        for index, name in enumerate(roster)
    ]
    return {
        "reportData": {
            "report": {
                "code": code,
                "title": "Keys",
                "startTime": 0,
                "endTime": 1000000,
                "owner": {"name": roster[0].lower()},
                "fights": [
                    {
                        "id": fight_id,
                        "name": "Den of Nalorakk",
                        "encounterID": 12660,
                        "startTime": 0,
                        "endTime": 1000000,
                        "kill": True,
                        "keystoneLevel": keystone_level,
                        "keystoneAffixes": [9, 10, 147],
                        "keystoneTime": 900000,
                        "keystoneBonus": 1,
                        "countReached": 100,
                        "countRequired": 100,
                        "npcCountMap": {},
                        "friendlyPlayers": [actor["id"] for actor in actors],
                        "friendlySpecs": ["Arcane"] * len(actors),
                        "friendlyItemLevels": [300] * len(actors),
                        "dungeonPulls": [],
                    }
                ],
                "masterData": {"actors": actors},
            }
        }
    }


def _samples_run_repository(
    tmp_path: Path,
    fights_by_code: dict[str, dict[str, Any]],
    abilities_rows: list[dict[str, Any]] | None = None,
    fights_status_by_code: dict[str, int] | None = None,
    asked: list[str] | None = None,
) -> WclRunRepository:
    """A `WclRunRepository` whose Fights query answers from `fights_by_code`; a
    code it does not recognise answers "report not found", reproducing a
    leaderboard row that fails to load. Every other query answers with the
    emptiest shape the speed and parse profiles accept. `abilities_rows`
    replaces the empty ability dictionary, for the test that needs a
    reference's own Abilities query to carry a real `gameID` and `icon`.

    `fights_status_by_code` answers one code's Fights query with a bare HTTP
    status instead: a 500 is how one reference fails in transport, a 429 how
    the hourly budget runs out. The client's waits for a reset are not really
    slept. `asked` collects every code a Fights query asked for."""
    abilities: dict[str, Any] = {
        "reportData": {"report": {"masterData": {"abilities": abilities_rows or []}}}
    }
    actors_payload: dict[str, Any] = {"reportData": {"report": {"masterData": {"actors": []}}}}
    affixes_payload: dict[str, Any] = {"gameData": {"affixes": [{"id": 9, "name": "Tyrannical"}]}}
    empty_events: dict[str, Any] = {
        "reportData": {"report": {"events": {"data": [], "nextPageTimestamp": None}}}
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "t", "expires_in": 3600})
        body = json.loads(request.content)
        query = body["query"]
        name = query.split("query ")[1].split("(")[0].split("{")[0].strip()
        if name == "Fights":
            code = body["variables"]["code"]
            if asked is not None:
                asked.append(code)
            if fights_status_by_code and code in fights_status_by_code:
                return httpx.Response(fights_status_by_code[code])
            payload = fights_by_code.get(code, {"reportData": {"report": None}})
            return httpx.Response(200, json={"data": payload})
        if name == "Abilities":
            return httpx.Response(200, json={"data": abilities})
        if name == "Actors":
            return httpx.Response(200, json={"data": actors_payload})
        if name == "Affixes":
            return httpx.Response(200, json={"data": affixes_payload})
        if name == "Talents":
            return httpx.Response(
                200, json={"data": {"reportData": {"report": {"fights": [{"id": 1}]}}}}
            )
        return httpx.Response(200, json={"data": empty_events})

    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = WclClient(TokenProvider("id", "secret", http), http, sleep=lambda _seconds: None)
    return WclRunRepository(client, DiskCache(tmp_path / "runs"))


def _samples_ranking_repository(
    tmp_path: Path,
    speed_rows_by_bracket: dict[int, list[dict[str, Any]]] | None = None,
    parse_rows_by_bracket: dict[int, list[dict[str, Any]]] | None = None,
    parse_rows_by_spec: dict[str, dict[int, list[dict[str, Any]]]] | None = None,
    queried_specs: list[str] | None = None,
) -> WclRankingRepository:
    """A `WclRankingRepository` answering FightRankings/CharacterRankings by
    whichever bracket the query actually asked for, so a fixture with rows in
    only one bracket does not fail `assert_bracket` the moment `_samples`
    widens past it looking for more.

    `parse_rows_by_spec` answers the parse leaderboard by the specialisation
    the query named, for the tests that draw one sample per player;
    `parse_rows_by_bracket` answers any specialisation it does not name.
    `queried_specs` collects every specialisation a parse query actually
    asked for, for the test that a query is not issued at all."""
    speed_by_bracket = speed_rows_by_bracket or {}
    parse_by_bracket = parse_rows_by_bracket or {}
    parse_by_spec = parse_rows_by_spec or {}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "t", "expires_in": 3600})
        body = json.loads(request.content)
        variables = body["variables"]
        bracket = variables["bracket"]
        is_parse = "className" in variables
        field = "characterRankings" if is_parse else "fightRankings"
        if is_parse:
            if queried_specs is not None:
                queried_specs.append(variables["specName"])
            rows = parse_by_spec.get(variables["specName"], parse_by_bracket).get(bracket, [])
        else:
            rows = speed_by_bracket.get(bracket, [])
        return httpx.Response(
            200,
            json={
                "data": {
                    "worldData": {
                        "encounter": {
                            "id": 12660,
                            "name": "Den of Nalorakk",
                            field: {"page": 1, "hasMorePages": False, "rankings": rows},
                        }
                    }
                }
            },
        )

    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = WclClient(TokenProvider("id", "secret", http), http)
    return WclRankingRepository(client, DiskCache(tmp_path / "rankings"))


def test_the_sample_stops_at_the_configured_size(tmp_path: Path) -> None:
    codes = [f"ref{i}" for i in range(SAMPLE_SIZE + 1)]
    fights_by_code = {
        code: _candidate_fights_payload(code, roster=(f"Player{i}",))
        for i, code in enumerate(codes)
    }
    rankings = _samples_ranking_repository(
        tmp_path,
        speed_rows_by_bracket={bracket_for(16): [_candidate_speed_row(code) for code in codes]},
    )
    runs = _samples_run_repository(tmp_path, fights_by_code)

    speed, _parse, records = _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)

    assert len(speed.members) == SAMPLE_SIZE
    # The row past the sample size was never even weighed, once the sample was full.
    assert len([record for record in records if record.axis == "speed"]) == SAMPLE_SIZE


def test_our_own_run_is_never_a_member(tmp_path: Path) -> None:
    codes = [f"ref{i}" for i in range(SAMPLE_SIZE)]
    fights_by_code = {
        code: _candidate_fights_payload(code, roster=(f"Player{i}",))
        for i, code in enumerate(codes)
    }
    rows = [_candidate_speed_row(OUR_RUN.report_code, OUR_RUN.fight_id)] + [
        _candidate_speed_row(code) for code in codes
    ]
    rankings = _samples_ranking_repository(tmp_path, speed_rows_by_bracket={bracket_for(16): rows})
    runs = _samples_run_repository(tmp_path, fights_by_code)

    speed, _parse, records = _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)

    assert all(member.row.report_code != OUR_RUN.report_code for member in speed.members)
    self_record = next(record for record in records if record.report_code == OUR_RUN.report_code)
    assert self_record.loaded is False
    assert self_record.reason


def test_a_candidate_whose_roster_holds_one_of_our_characters_is_skipped(tmp_path: Path) -> None:
    fights_by_code = {
        "cleanrun": _candidate_fights_payload("cleanrun", roster=("Someone",)),
        # The second leaderboard row's roster contains SUBJECT's own name.
        "sameplayer": _candidate_fights_payload("sameplayer", roster=(SUBJECT.name,)),
    }
    rows = [_candidate_speed_row("cleanrun"), _candidate_speed_row("sameplayer")]
    rankings = _samples_ranking_repository(tmp_path, speed_rows_by_bracket={bracket_for(16): rows})
    runs = _samples_run_repository(tmp_path, fights_by_code)

    speed, _parse, records = _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)

    assert all(member.row.report_code != "sameplayer" for member in speed.members)
    assert len(speed.members) == 1
    excluded = next(record for record in records if record.report_code == "sameplayer")
    # The load itself succeeded — the roster is what got it rejected — so it is
    # recorded as loaded, with the reason carrying the actual verdict.
    assert excluded.loaded is True
    assert excluded.reason


def test_a_candidate_whose_roster_holds_one_of_our_teammates_is_skipped(tmp_path: Path) -> None:
    """The self-match check reads the whole roster (`run.players`, plural), not
    only the analysed player's own name — "the fast runs did this" would still
    be a small lie if one of them fielded a teammate rather than the player
    under analysis. Uses `OUR_RUN_WITH_TEAMMATE` because `OUR_RUN` itself has a
    single-player roster and so cannot distinguish this case from
    `test_a_candidate_whose_roster_holds_one_of_our_characters_is_skipped`."""
    fights_by_code = {
        "cleanrun": _candidate_fights_payload("cleanrun", roster=("Someone",)),
        # The second row's roster carries our teammate's name, not SUBJECT's own.
        "teammate": _candidate_fights_payload("teammate", roster=(OUR_TEAMMATE.name,)),
    }
    rows = [_candidate_speed_row("cleanrun"), _candidate_speed_row("teammate")]
    rankings = _samples_ranking_repository(tmp_path, speed_rows_by_bracket={bracket_for(16): rows})
    runs = _samples_run_repository(tmp_path, fights_by_code)

    speed, _parse, records = _samples(rankings, runs, OUR_RUN_WITH_TEAMMATE, SUBJECT_ONLY)

    assert all(member.row.report_code != "teammate" for member in speed.members)
    excluded = next(record for record in records if record.report_code == "teammate")
    assert excluded.loaded is True
    assert excluded.reason == "the roster includes one of our own characters"


def test_a_candidate_that_failed_to_load_is_recorded_with_its_reason(tmp_path: Path) -> None:
    fights_by_code = {"cleanrun": _candidate_fights_payload("cleanrun", roster=("Someone",))}
    rows = [_candidate_speed_row("brokenrun"), _candidate_speed_row("cleanrun")]
    rankings = _samples_ranking_repository(tmp_path, speed_rows_by_bracket={bracket_for(16): rows})
    runs = _samples_run_repository(tmp_path, fights_by_code)

    _speed, _parse, records = _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)

    failed = next(
        record for record in records if not record.loaded and record.report_code == "brokenrun"
    )
    assert failed.reason


def test_a_speed_candidate_answering_a_server_error_is_recorded_and_refilled(
    tmp_path: Path,
) -> None:
    """A transport error on one reference is that reference's failure, not the run's.

    `WclClient.execute` raises `httpx.HTTPStatusError` for a 500, which is
    neither an `IngestError` nor a `WclError`: the speed loop must record it and
    fill the sample from the rows behind it rather than lose the comparison.
    """
    fights_by_code = {
        "cleanrun": _candidate_fights_payload("cleanrun", roster=("Someone",)),
    }
    rows = [_candidate_speed_row("failsrun"), _candidate_speed_row("cleanrun")]
    rankings = _samples_ranking_repository(tmp_path, speed_rows_by_bracket={bracket_for(16): rows})
    runs = _samples_run_repository(
        tmp_path, fights_by_code, fights_status_by_code={"failsrun": 500}
    )

    speed, _parse, records = _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)

    assert [member.row.report_code for member in speed.members] == ["cleanrun"]
    [failed] = [record for record in records if record.report_code == "failsrun"]
    assert failed.axis == "speed"
    assert failed.loaded is False
    assert "500 Internal Server Error" in failed.reason


def test_a_spent_budget_on_a_speed_candidate_is_raised_not_recorded(tmp_path: Path) -> None:
    """`RateLimitExceeded` is a `WclError`, but it is no one reference's failure.

    The client raises it only once its waits for the reset are spent, so
    recording it and asking for the next row would spend the rest of the loop
    on refusals. The next row is never asked for.
    """
    fights_by_code = {
        "cleanrun": _candidate_fights_payload("cleanrun", roster=("Someone",)),
    }
    rows = [_candidate_speed_row("refusedrun"), _candidate_speed_row("cleanrun")]
    rankings = _samples_ranking_repository(tmp_path, speed_rows_by_bracket={bracket_for(16): rows})
    asked: list[str] = []
    runs = _samples_run_repository(
        tmp_path, fights_by_code, fights_status_by_code={"refusedrun": 429}, asked=asked
    )

    with pytest.raises(RateLimitExceeded):
        _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)
    assert set(asked) == {"refusedrun"}


def test_a_parse_candidate_answering_a_server_error_is_recorded_and_refilled(
    tmp_path: Path,
) -> None:
    """The parse loop's guard is the speed loop's: a 500 drops one reference."""
    fights_by_code = {
        "cleanparse": _candidate_fights_payload("cleanparse", roster=("Someone",)),
    }
    rows = [_candidate_parse_row("failsparse"), _candidate_parse_row("cleanparse")]
    rankings = _samples_ranking_repository(
        tmp_path, parse_rows_by_bracket={bracket_for(16): rows}
    )
    runs = _samples_run_repository(
        tmp_path, fights_by_code, fights_status_by_code={"failsparse": 500}
    )

    _speed, parse, records = _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)

    assert [member.report_code for member in parse[SUBJECT.actor_id].members] == ["cleanparse"]
    [failed] = [record for record in records if record.report_code == "failsparse"]
    assert failed.axis == "parse"
    assert failed.loaded is False
    assert "500 Internal Server Error" in failed.reason
    assert failed.player_slug == "emberkin-0"


def test_a_spent_budget_on_a_parse_candidate_is_raised_not_recorded(tmp_path: Path) -> None:
    """A refusal that outlasts the client's waits stops the parse loop too."""
    fights_by_code = {
        "cleanparse": _candidate_fights_payload("cleanparse", roster=("Someone",)),
    }
    rows = [_candidate_parse_row("refusedparse"), _candidate_parse_row("cleanparse")]
    rankings = _samples_ranking_repository(
        tmp_path, parse_rows_by_bracket={bracket_for(16): rows}
    )
    asked: list[str] = []
    runs = _samples_run_repository(
        tmp_path, fights_by_code, fights_status_by_code={"refusedparse": 429}, asked=asked
    )

    with pytest.raises(RateLimitExceeded):
        _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)
    assert set(asked) == {"refusedparse"}


def test_a_short_leaderboard_yields_a_short_sample_rather_than_an_error(tmp_path: Path) -> None:
    fights_by_code = {
        "ref0": _candidate_fights_payload("ref0", roster=("Player0",)),
        "ref1": _candidate_fights_payload("ref1", roster=("Player1",)),
    }
    rows = [_candidate_speed_row("ref0"), _candidate_speed_row("ref1")]
    rankings = _samples_ranking_repository(tmp_path, speed_rows_by_bracket={bracket_for(16): rows})
    runs = _samples_run_repository(tmp_path, fights_by_code)

    speed, _parse, _records = _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)

    assert len(speed.members) == 2


def test_a_narrow_bracket_widens_to_the_next_one_to_fill_the_sample(tmp_path: Path) -> None:
    fights_by_code = {
        code: _candidate_fights_payload(code, roster=(name,))
        for code, name in (
            ("near0", "PlayerA"), ("near1", "PlayerB"), ("far0", "PlayerC"),
            ("far1", "PlayerD"), ("far2", "PlayerE"),
        )
    }
    rankings = _samples_ranking_repository(
        tmp_path,
        speed_rows_by_bracket={
            bracket_for(16): [_candidate_speed_row("near0"), _candidate_speed_row("near1")],
            # One level down from our own, which is what `_samples` asks
            # `fastest_runs` to widen into once the first bracket falls short
            # of `SAMPLE_SIZE`.
            bracket_for(15): [
                _candidate_speed_row("far0", level=15),
                _candidate_speed_row("far1", level=15),
                _candidate_speed_row("far2", level=15),
            ],
        },
    )
    runs = _samples_run_repository(tmp_path, fights_by_code)

    speed, _parse, _records = _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)

    assert len(speed.members) == SAMPLE_SIZE
    assert {member.row.report_code for member in speed.members} == {
        "near0", "near1", "far0", "far1", "far2",
    }


def test_the_parse_axis_mirrors_every_speed_exclusion(tmp_path: Path) -> None:
    """One fixture exercising all four outcomes on the parse axis: our own run,
    a load failure, a roster self-match, and a clean member — proving the
    parse loop was actually wired the same way as the speed loop, not merely
    written to look the same."""
    fights_by_code = {
        "selfmatch": _candidate_fights_payload("selfmatch", roster=(SUBJECT.name,)),
        "cleanparse": _candidate_fights_payload("cleanparse", roster=("Someone",)),
    }
    rows = [
        _candidate_parse_row(OUR_RUN.report_code, OUR_RUN.fight_id),
        _candidate_parse_row("brokenparse"),
        _candidate_parse_row("selfmatch", character_name=SUBJECT.name),
        _candidate_parse_row("cleanparse"),
    ]
    rankings = _samples_ranking_repository(tmp_path, parse_rows_by_bracket={bracket_for(16): rows})
    runs = _samples_run_repository(tmp_path, fights_by_code)

    _speed, parses, records = _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)

    assert [member.report_code for member in parses[SUBJECT.actor_id].members] == ["cleanparse"]

    by_code = {record.report_code: record for record in records if record.axis == "parse"}
    # Every outcome names whose comparison weighed it, not only the clean one:
    # a record dropped for any reason is provenance for that player's sample.
    assert {record.player_slug for record in by_code.values()} == {"emberkin-0"}
    assert by_code[OUR_RUN.report_code].loaded is False
    assert by_code[OUR_RUN.report_code].reason == "this is the run under analysis"
    assert by_code["brokenparse"].loaded is False
    assert by_code["brokenparse"].reason
    assert by_code["selfmatch"].loaded is True
    assert by_code["selfmatch"].reason
    assert by_code["cleanparse"].loaded is True
    assert by_code["cleanparse"].reason == ""
    assert by_code["cleanparse"].from_cache is False


def test_the_parse_sample_also_stops_at_the_configured_size(tmp_path: Path) -> None:
    codes = [f"parseref{i}" for i in range(SAMPLE_SIZE + 1)]
    fights_by_code = {
        code: _candidate_fights_payload(code, roster=(f"ParsePlayer{i}",))
        for i, code in enumerate(codes)
    }
    rankings = _samples_ranking_repository(
        tmp_path,
        parse_rows_by_bracket={
            bracket_for(16): [
                _candidate_parse_row(code, character_name=f"ParsePlayer{i}")
                for i, code in enumerate(codes)
            ]
        },
    )
    runs = _samples_run_repository(tmp_path, fights_by_code)

    _speed, parses, records = _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)

    assert len(parses[SUBJECT.actor_id].members) == SAMPLE_SIZE
    assert len([record for record in records if record.axis == "parse"]) == SAMPLE_SIZE


def test_a_fresh_candidate_is_recorded_as_not_from_the_cache(tmp_path: Path) -> None:
    fights_by_code = {"cleanrun": _candidate_fights_payload("cleanrun", roster=("Someone",))}
    rows = [_candidate_speed_row("cleanrun")]
    rankings = _samples_ranking_repository(tmp_path, speed_rows_by_bracket={bracket_for(16): rows})
    runs = _samples_run_repository(tmp_path, fights_by_code)

    _speed, _parse, records = _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)

    [record] = records
    assert record.from_cache is False


def test_a_reused_candidate_is_recorded_as_served_from_the_cache(tmp_path: Path) -> None:
    fights_by_code = {"cleanrun": _candidate_fights_payload("cleanrun", roster=("Someone",))}
    rows = [_candidate_speed_row("cleanrun")]
    rankings = _samples_ranking_repository(tmp_path, speed_rows_by_bracket={bracket_for(16): rows})
    runs = _samples_run_repository(tmp_path, fights_by_code)

    _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)
    _speed, _parse, records = _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)

    [record] = records
    assert record.from_cache is True


def test_a_record_names_its_report_fight_level_axis_and_url(tmp_path: Path) -> None:
    fights_by_code = {"cleanrun": _candidate_fights_payload("cleanrun", roster=("Someone",))}
    rows = [_candidate_speed_row("cleanrun", fight_id=7)]
    rankings = _samples_ranking_repository(tmp_path, speed_rows_by_bracket={bracket_for(16): rows})
    runs = _samples_run_repository(tmp_path, fights_by_code)

    _speed, _parse, records = _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)

    [record] = records
    assert record.report_code == "cleanrun"
    assert record.fight_id == 7
    assert record.keystone_level == 16
    assert record.axis == "speed"
    assert record.url == "https://www.warcraftlogs.com/reports/cleanrun?fight=7"


def test_each_speed_member_carries_its_own_comparability_and_alignment(tmp_path: Path) -> None:
    # One level below ours, so `Comparability` has something other than a zero
    # gap to report — reached by `_samples`' own widening, the same as a real
    # short bracket would be, rather than asserting on a bracket 16 rows can
    # never legitimately arrive on.
    fights_by_code = {
        "cleanrun": _candidate_fights_payload("cleanrun", roster=("Someone",), keystone_level=15)
    }
    rows = [_candidate_speed_row("cleanrun", level=15)]
    rankings = _samples_ranking_repository(tmp_path, speed_rows_by_bracket={bracket_for(15): rows})
    runs = _samples_run_repository(tmp_path, fights_by_code)

    speed, _parse, _records = _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)

    [member] = speed.members
    assert member.comparability.our_level == 16
    assert member.comparability.their_level == 15
    assert isinstance(member.alignment, Alignment)


def test_a_parse_members_ability_icons_come_from_its_own_reference_report(
    tmp_path: Path,
) -> None:
    """`ParseMember.ability_icons` is the one seam carrying `LoadedRun.ability_icons`
    -- what `load_parse_reference` read off a reference's own Abilities query --
    into `build_icons`'s merge (`cli.py`'s `ability_icons=theirs.ability_icons`).
    Every other icon test hand-builds a `ParseMember` with `ability_icons=`
    already set, which jumps straight over this line: deleting it leaves this
    test the only one that notices, because `ParseMember.ability_icons`
    defaults to `()` and the assertion below would then fail."""
    fights_by_code = {"cleanparse": _candidate_fights_payload("cleanparse", roster=("Someone",))}
    rows = [_candidate_parse_row("cleanparse")]
    rankings = _samples_ranking_repository(tmp_path, parse_rows_by_bracket={bracket_for(16): rows})
    runs = _samples_run_repository(
        tmp_path,
        fights_by_code,
        abilities_rows=[{"gameID": 157997, "name": "Ice Nova", "icon": "spell_ice_nova.jpg"}],
    )

    _speed, parses, _records = _samples(rankings, runs, OUR_RUN, SUBJECT_ONLY)

    [member] = parses[SUBJECT.actor_id].members
    assert member.ability_icons == ((157997, "spell_ice_nova.jpg"),)


def _two_spec_rankings(
    tmp_path: Path,
    arcane: list[dict[str, Any]],
    protection: list[dict[str, Any]],
    speed: list[dict[str, Any]] | None = None,
) -> WclRankingRepository:
    """Leaderboards for both of `TWO_SUBJECTS`' specialisations at our own level."""
    return _samples_ranking_repository(
        tmp_path,
        speed_rows_by_bracket={bracket_for(16): speed or []},
        parse_rows_by_spec={
            "Arcane": {bracket_for(16): arcane},
            "Protection": {bracket_for(16): protection},
        },
    )


def _protection_parse_row(code: str, character_name: str = "Fastblock") -> dict[str, Any]:
    return _candidate_parse_row(
        code, character_name=character_name, class_name="Warrior", spec="Protection"
    )


def test_each_player_gets_their_own_specialisations_sample(tmp_path: Path) -> None:
    """Two players of different specialisations draw from different parse
    leaderboards, and each sample is keyed by the actor it belongs to — a
    single shared sample would hand the tank the mage's references."""
    fights_by_code = {
        "arcaneref": _candidate_fights_payload("arcaneref", roster=("Fastcast",)),
        "protref": _candidate_fights_payload("protref", roster=("Fastblock",)),
    }
    rankings = _two_spec_rankings(
        tmp_path,
        arcane=[_candidate_parse_row("arcaneref", character_name="Fastcast")],
        protection=[_protection_parse_row("protref")],
    )
    runs = _samples_run_repository(tmp_path, fights_by_code)

    _speed, parses, _records = _samples(rankings, runs, OUR_RUN_WITH_TANK, TWO_SUBJECTS)

    assert set(parses) == {SUBJECT.actor_id, OUR_TANK.actor_id}
    assert [member.report_code for member in parses[SUBJECT.actor_id].members] == ["arcaneref"]
    assert [member.report_code for member in parses[OUR_TANK.actor_id].members] == ["protref"]


def test_a_reference_naming_one_of_our_own_is_dropped_from_every_players_sample(
    tmp_path: Path,
) -> None:
    """`our_names` is our whole roster, computed once and applied to every
    player's sample: a reference fielding our mage is as unusable for the
    tank's comparison as for the mage's own."""
    fights_by_code = {
        "arcaneref": _candidate_fights_payload("arcaneref", roster=("Fastcast",)),
        "protref": _candidate_fights_payload("protref", roster=("Fastblock",)),
        "ourown": _candidate_fights_payload("ourown", roster=(SUBJECT.name,)),
    }
    rankings = _two_spec_rankings(
        tmp_path,
        arcane=[
            _candidate_parse_row("ourown", character_name=SUBJECT.name),
            _candidate_parse_row("arcaneref", character_name="Fastcast"),
        ],
        protection=[
            _protection_parse_row("ourown", character_name=SUBJECT.name),
            _protection_parse_row("protref"),
        ],
    )
    runs = _samples_run_repository(tmp_path, fights_by_code)

    _speed, parses, records = _samples(rankings, runs, OUR_RUN_WITH_TANK, TWO_SUBJECTS)

    for sample in parses.values():
        # A clean candidate followed the tainted one, so an empty sample would
        # pass the exclusion below while proving nothing.
        assert sample.members
        assert all(member.report_code != "ourown" for member in sample.members)
    dropped = [record for record in records if record.report_code == "ourown"]
    assert len(dropped) == 2
    assert all("one of our own characters" in record.reason for record in dropped)
    # One record per player, each naming the sample it was dropped from — the
    # same candidate is weighed once for the mage and once for the tank.
    assert {record.player_slug for record in dropped} == {"emberkin-0", "stonewake-1"}


def test_a_parse_candidate_records_whose_comparison_weighed_it(tmp_path: Path) -> None:
    """Provenance names the player each parse candidate was drawn for. The
    speed axis is drawn once for the run, so its records name nobody."""
    fights_by_code = {
        "arcaneref": _candidate_fights_payload("arcaneref", roster=("Fastcast",)),
        "protref": _candidate_fights_payload("protref", roster=("Fastblock",)),
        "speedref": _candidate_fights_payload("speedref", roster=("Fastclear",)),
    }
    rankings = _two_spec_rankings(
        tmp_path,
        arcane=[_candidate_parse_row("arcaneref", character_name="Fastcast")],
        protection=[_protection_parse_row("protref")],
        speed=[_candidate_speed_row("speedref")],
    )
    runs = _samples_run_repository(tmp_path, fights_by_code)

    _speed, _parses, records = _samples(rankings, runs, OUR_RUN_WITH_TANK, TWO_SUBJECTS)

    parse_records = [record for record in records if record.axis == "parse"]
    assert {record.player_slug for record in parse_records} == {"emberkin-0", "stonewake-1"}
    # The slug matches the card; the name is what the panel prints.
    assert {record.player_name for record in parse_records} == {"Emberkin", "Stonewake"}
    speed_records = [record for record in records if record.axis == "speed"]
    assert speed_records
    assert all(record.player_slug == "" for record in speed_records)
    assert all(record.player_name == "" for record in speed_records)


def test_a_player_with_no_ingested_specialisation_is_never_queried_for(tmp_path: Path) -> None:
    """`specName: ""` matches no leaderboard row at any keystone level, so
    asking costs a whole widening loop of queries for nothing. Their sample is
    empty and their card says why."""
    queried: list[str] = []
    rankings = _samples_ranking_repository(
        tmp_path,
        parse_rows_by_spec={
            "Arcane": {
                bracket_for(16): [
                    _candidate_parse_row("arcaneref", character_name="Fastcast")
                ]
            }
        },
        queried_specs=queried,
    )
    runs = _samples_run_repository(
        tmp_path, {"arcaneref": _candidate_fights_payload("arcaneref", roster=("Fastcast",))}
    )

    _speed, parses, _records = _samples(
        rankings, runs, OUR_RUN_WITH_SPECLESS, SPECLESS_SUBJECTS
    )

    # A set, because a short leaderboard widens a bracket at a time and asks
    # for the same specialisation several times over.
    assert set(queried) == {"Arcane"}
    # Still keyed, so the caller's own lookup does not have to know about the skip.
    assert parses[OUR_SPECLESS.actor_id].members == ()


# ---------------------------------------------------------------------------
# `_fetch_parse_auras`: every parse member's own aura data, and our own side's,
# fetched at most once. Before this fix, `cli.analyze` fetched auras for only
# `parse_sample.members[0]`, so `ParseSample.aura_eligible` could never hold
# more than one member and `compare_uptime_sample`'s aggregate path
# (`MIN_SAMPLE_FOR_AGGREGATE`) was dead code against a real run. Exercised
# directly against `ParseMember`/`ParseSample` values built in memory, with a
# `WclRunRepository` backed by a mock transport that records every `AuraTable`
# query it answers.
# ---------------------------------------------------------------------------


def _member_run(actor_id: int, name: str) -> Run:
    """A minimal reference run whose roster holds exactly one player, for
    `find_player` to resolve (or fail to resolve) a member's character name
    against."""
    return Run(
        report_code="irrelevant",
        fight_id=1,
        dungeon_name="Den of Nalorakk",
        encounter_id=12660,
        keystone_level=16,
        affix_ids=(9, 10, 147),
        keystone_time_ms=1000000,
        keystone_bonus=1,
        count_reached=100,
        count_required=100,
        npc_counts=(),
        players=(
            Player(actor_id=actor_id, name=name, class_name="Mage", spec="Arcane", item_level=300),
        ),
        pulls=(),
    )


def _parse_member(code: str, actor_id: int, roster_name: str, row_name: str) -> ParseMember:
    """One parse member whose row names `row_name` and whose own roster names
    `roster_name` — the same name for a resolvable counterpart, different
    names to reproduce a leaderboard row `find_player` can never resolve."""
    return ParseMember(
        character_name=row_name,
        report_code=code,
        fight_id=1,
        boss_seconds=0.0,
        players=_member_run(actor_id, roster_name).players,
    )


def _aura_repository(
    tmp_path: Path,
    subdir: str,
    calls: list[tuple[str, int, int]],
    failing_actor_ids: frozenset[int] = frozenset(),
    failure_status: int = 500,
) -> WclRunRepository:
    """A `WclRunRepository` that answers only `AuraTable`, with empty-but-valid
    aura tables, recording each query's (report_code, fight_id, actor_id) so a
    caller can assert on exactly which aura queries fired and how many times —
    not merely on the outcome. An actor id in `failing_actor_ids` gets a
    `failure_status` response instead, so a caller can exercise `_auras`' own
    fallback to `None` without faking a malformed payload: a 500 by default, a
    429 for a spent hourly budget, whose waits for a reset are not really
    slept."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "t", "expires_in": 3600})
        variables = json.loads(request.content)["variables"]
        calls.append((variables["code"], variables["fightId"], variables["actorId"]))
        if variables["actorId"] in failing_actor_ids:
            return httpx.Response(failure_status, json={"error": "boom"})
        return httpx.Response(
            200,
            json={
                "data": {
                    "reportData": {
                        "report": {
                            "onSelf": {"data": {"auras": [], "totalTime": 0}},
                        }
                    }
                }
            },
        )

    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = WclClient(TokenProvider("id", "secret", http), http, sleep=lambda _seconds: None)
    return WclRunRepository(client, DiskCache(tmp_path / subdir))


def test_analyze_fetches_the_aura_table_once_for_every_roster_player(tmp_path: Path) -> None:
    """Cover windows on a death card and on a player timeline are drawn from
    these bands. Fetching them per report rather than per comparison is what
    lets a --no-compare report draw them at all.

    Adapted from the plan's `FakeRunRepository`-based sketch, which names a
    fake this file has no counterpart for: every neighbouring test that
    exercises a `WclRunRepository`-typed function drives a real one over a
    mock transport (`_aura_repository`, just above), so this follows that
    pattern instead and counts calls off the recorded list rather than off an
    attribute no such fake here carries.
    """
    aura_calls: list[tuple[str, int, int]] = []
    runs = _aura_repository(tmp_path, "ours", aura_calls)
    loaded = LoadedRun(run=OUR_RUN_WITH_TEAMMATE)

    result = load_run_with_auras(
        runs, OUR_RUN_WITH_TEAMMATE.report_code, OUR_RUN_WITH_TEAMMATE.fight_id, loaded
    )

    assert {one.actor_id for one in result.auras} == {
        player.actor_id for player in loaded.run.players
    }
    assert len(aura_calls) == len(loaded.run.players)


def test_a_failed_aura_fetch_costs_that_player_their_bands_and_nothing_else(
    tmp_path: Path,
) -> None:
    """`_auras` already swallows IngestError, WclError and httpx.HTTPError for
    the comparison path, for the reason its docstring gives: everything else
    has been fetched and paid for. The same rule holds here."""
    aura_calls: list[tuple[str, int, int]] = []
    runs = _aura_repository(tmp_path, "ours", aura_calls, failing_actor_ids=frozenset({2}))
    loaded = LoadedRun(run=OUR_RUN_WITH_TEAMMATE)

    result = load_run_with_auras(
        runs, OUR_RUN_WITH_TEAMMATE.report_code, OUR_RUN_WITH_TEAMMATE.fight_id, loaded
    )

    assert 2 not in result.auras_by_actor
    assert len(result.auras) == len(loaded.run.players) - 1


def test_a_spent_budget_on_one_players_auras_is_raised_not_swallowed(tmp_path: Path) -> None:
    """A spent budget is no one player's missing bands: it stops the loop.

    `RateLimitExceeded` is a `WclError`, so swallowing it with the rest would
    cost that player their bands and send every later player's query into the
    same refusal, each after the client's own waits for a reset.
    """
    aura_calls: list[tuple[str, int, int]] = []
    runs = _aura_repository(
        tmp_path, "ours", aura_calls, failing_actor_ids=frozenset({1}), failure_status=429
    )
    loaded = LoadedRun(run=OUR_RUN_WITH_TEAMMATE)

    with pytest.raises(RateLimitExceeded):
        load_run_with_auras(
            runs, OUR_RUN_WITH_TEAMMATE.report_code, OUR_RUN_WITH_TEAMMATE.fight_id, loaded
        )
    assert {call[2] for call in aura_calls} == {1}


def test_every_resolvable_parse_member_fetches_its_own_auras(tmp_path: Path) -> None:
    """A five-member parse sample, each member's own roster naming exactly the
    player its row does, so every counterpart resolves — proving the fetch is
    no longer scoped to the sample's top member alone."""
    aura_calls: list[tuple[str, int, int]] = []
    references = _aura_repository(tmp_path, "references", aura_calls)
    ours = _aura_repository(tmp_path, "ours", aura_calls)
    sample = ParseSample(
        members=tuple(
            _parse_member(f"ref{i}", 100 + i, f"Player{i}", f"Player{i}") for i in range(5)
        )
    )

    updated, our_auras = _fetch_parse_auras(sample, ours, references, OUR_RUN, SUBJECT)

    assert len(updated.aura_eligible) == 5
    assert our_auras is not None


def test_our_auras_is_fetched_exactly_once_across_every_member(tmp_path: Path) -> None:
    """`our_auras` is our own player's data, shared across every member inside
    `compare_uptime_sample` — not a per-member fetch. Asserts on the fake's
    call count, not just on the result, so a regression that re-fetched it per
    member would be caught even though every member's own auras would still
    end up populated either way."""
    aura_calls: list[tuple[str, int, int]] = []
    references = _aura_repository(tmp_path, "references", aura_calls)
    ours = _aura_repository(tmp_path, "ours", aura_calls)
    sample = ParseSample(
        members=tuple(
            _parse_member(f"ref{i}", 100 + i, f"Player{i}", f"Player{i}") for i in range(5)
        )
    )

    _fetch_parse_auras(sample, ours, references, OUR_RUN, SUBJECT)

    our_side_calls = [call for call in aura_calls if call[0] == OUR_RUN.report_code]
    assert len(our_side_calls) == 1
    assert len(aura_calls) == 6  # 5 counterparts + our own side, fetched once


def test_a_member_whose_counterpart_cannot_be_resolved_keeps_auras_none(tmp_path: Path) -> None:
    """One member's row names a player its own roster does not contain —
    `find_player` can never resolve them, so that member's `auras` stays
    `None` — while a second, resolvable member still gets its own aura data.
    A member that cannot resolve must not block the ones that can."""
    aura_calls: list[tuple[str, int, int]] = []
    references = _aura_repository(tmp_path, "references", aura_calls)
    ours = _aura_repository(tmp_path, "ours", aura_calls)
    resolvable = _parse_member("ref0", 101, "Player0", "Player0")
    ghost = _parse_member("ref1", 102, "Player1", "Ghost")
    sample = ParseSample(members=(resolvable, ghost))

    updated, our_auras = _fetch_parse_auras(sample, ours, references, OUR_RUN, SUBJECT)

    by_code = {member.report_code: member for member in updated.members}
    assert by_code["ref0"].auras is not None
    assert by_code["ref1"].auras is None
    assert our_auras is not None
    # One counterpart query (ref0) plus our own side, fetched once — the
    # unresolvable member costs no query at all, ours included.
    assert len(aura_calls) == 2


def test_no_member_resolving_fetches_our_own_auras_not_at_all(tmp_path: Path) -> None:
    """When not one member's counterpart can be resolved, `our_auras` is never
    fetched either — there is nothing for it to be compared against."""
    aura_calls: list[tuple[str, int, int]] = []
    references = _aura_repository(tmp_path, "references", aura_calls)
    ours = _aura_repository(tmp_path, "ours", aura_calls)
    ghost = _parse_member("ref0", 101, "Player0", "Ghost")
    sample = ParseSample(members=(ghost,))

    updated, our_auras = _fetch_parse_auras(sample, ours, references, OUR_RUN, SUBJECT)

    assert updated.members[0].auras is None
    assert our_auras is None
    assert aura_calls == []


def test_a_parse_member_whose_auras_answer_a_server_error_keeps_auras_none(
    tmp_path: Path,
) -> None:
    """A 500 on one member's aura table costs that member its bands and no more."""
    aura_calls: list[tuple[str, int, int]] = []
    references = _aura_repository(
        tmp_path, "references", aura_calls, failing_actor_ids=frozenset({101})
    )
    ours = _aura_repository(tmp_path, "ours", aura_calls)
    sample = ParseSample(
        members=(
            _parse_member("ref0", 101, "Player0", "Player0"),
            _parse_member("ref1", 102, "Player1", "Player1"),
        )
    )

    updated, our_auras = _fetch_parse_auras(sample, ours, references, OUR_RUN, SUBJECT)

    by_code = {member.report_code: member for member in updated.members}
    assert by_code["ref0"].auras is None
    assert by_code["ref1"].auras is not None
    assert our_auras is not None


def test_a_spent_budget_on_a_parse_members_auras_is_raised_not_swallowed(
    tmp_path: Path,
) -> None:
    """A 429 that outlasts the client's waits stops the members' loop.

    The second member's aura table is never asked for: recording the refusal
    against the first and moving on would only buy the second the same one.
    """
    aura_calls: list[tuple[str, int, int]] = []
    references = _aura_repository(
        tmp_path, "references", aura_calls, failing_actor_ids=frozenset({101}),
        failure_status=429,
    )
    ours = _aura_repository(tmp_path, "ours", aura_calls)
    sample = ParseSample(
        members=(
            _parse_member("ref0", 101, "Player0", "Player0"),
            _parse_member("ref1", 102, "Player1", "Player1"),
        )
    )

    with pytest.raises(RateLimitExceeded):
        _fetch_parse_auras(sample, ours, references, OUR_RUN, SUBJECT)
    assert "ref1" not in {call[0] for call in aura_calls}


def test_analyze_writes_an_html_report_beside_the_findings(tmp_path: Path) -> None:
    result = run_analyze(tmp_path)
    assert result.exit_code == 0, result.output
    written = tmp_path / "out" / "abc123-36.html"
    assert written.exists()
    assert written.read_text(encoding="utf-8").lstrip().lower().startswith("<!doctype html>")


KILLING_BLOW_ABILITY_ID = 1234
KILLING_BLOW_ICON = "spell_frost_frostbolt02.jpg"


def test_analyze_writes_a_report_whose_icons_address_the_cdn(tmp_path: Path) -> None:
    """The CLI wires a real `CdnIcons` into `render`, built from the run's own
    ability dictionary: a death card's killing blow draws its icon as an address
    the reader's browser resolves, never as bytes baked into the file. Nothing is
    stubbed, because nothing is fetched -- the whole report is written without a
    single request for an image."""
    result = run_analyze(
        tmp_path,
        abilities=[
            {"gameID": KILLING_BLOW_ABILITY_ID, "name": "Frostbolt", "icon": KILLING_BLOW_ICON}
        ],
        death_events=[
            {
                "type": "death",
                "targetID": 693,
                "timestamp": 4000,
                "killingAbilityGameID": KILLING_BLOW_ABILITY_ID,
            }
        ],
    )
    assert result.exit_code == 0, result.output

    html = (tmp_path / "out" / "abc123-36.html").read_text(encoding="utf-8")
    assert (
        "url(https://wow.zamimg.com/images/wow/icons/medium/spell_frost_frostbolt02.jpg)"
    ) in html
    assert "data:image" not in html


def test_analyze_draws_the_healers_group_on_the_death_card(tmp_path: Path) -> None:
    """`roles=roles` reaches `build_report`, so a teammate the real `data/roles.toml`
    lists as a healer draws the Healers group on the death card of a roster-mate
    who died -- Bríala, Priest/Holy, survives Emberkin's death here.

    `class="avail healers"` alone would also pass with an empty `Roles()`, which
    draws the group with no other healer found; the holder label and the
    absence of that fallback sentence are what only real roles produce.
    """
    result = run_analyze(
        tmp_path,
        teammates=(("Bríala", "Priest", "Holy"),),
        death_events=[{"type": "death", "targetID": 693, "timestamp": 4000}],
    )
    assert result.exit_code == 0, result.output

    html = (tmp_path / "out" / "abc123-36.html").read_text(encoding="utf-8")
    assert 'class="avail healers"' in html
    assert "Holy Priest, Bríala" in html
    assert "No other healer was in the group." not in html


def test_analyze_findings_file_is_unaffected_by_the_healers_group(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The Healers group is page-only: proved differentially, not by a substring guess.

    The same fixture is analysed twice, into two separate cache and out
    directories so the second run reads nothing the first one cached.
    `wowperf.domain.report.deaths.healer_side` -- the one function
    `build_deaths` calls to learn who else was healing -- is patched to answer
    no side at all for the second run, which removes the Healers group from
    its card without touching anything findings are computed from (`analyse`
    never calls it). The findings files must then come out byte-identical:
    if the group ever leaked into a finding, the two runs would disagree on
    that finding's `detail`, `evidence` or `facts`, since one run's group
    would have content the other's lacks. The HTML files must differ, which
    is what proves the patch actually took hold rather than merely doing
    nothing.
    """
    kwargs: dict[str, Any] = {
        "teammates": (("Bríala", "Priest", "Holy"),),
        "death_events": [{"type": "death", "targetID": 693, "timestamp": 4000}],
    }
    with_group = run_analyze(tmp_path / "with-group", **kwargs)
    assert with_group.exit_code == 0, with_group.output

    monkeypatch.setattr("wowperf.domain.report.deaths.healer_side", lambda *a, **k: ())
    without_group = run_analyze(tmp_path / "without-group", **kwargs)
    assert without_group.exit_code == 0, without_group.output

    with_findings = (tmp_path / "with-group" / "out" / "abc123-36.findings.json").read_bytes()
    without_findings = (
        tmp_path / "without-group" / "out" / "abc123-36.findings.json"
    ).read_bytes()
    assert with_findings == without_findings

    with_html = (tmp_path / "with-group" / "out" / "abc123-36.html").read_text(encoding="utf-8")
    without_html = (
        tmp_path / "without-group" / "out" / "abc123-36.html"
    ).read_text(encoding="utf-8")
    assert 'class="avail healers"' in with_html
    assert with_html != without_html




def a_minimal_run() -> Run:
    """A run barely enough to construct: one player, no pulls, nothing fetched."""
    return _member_run(693, "Emberkin")


def a_minimal_member(
    ability_icons: tuple[tuple[int, str], ...] = (), auras: PlayerAuras | None = None
) -> ParseMember:
    """A parse reference barely enough to construct, unrelated to any roster."""
    return ParseMember(
        character_name="Stonewake",
        report_code="ref1",
        fight_id=1,
        boss_seconds=0.0,
        ability_icons=ability_icons,
        auras=auras,
    )


def test_the_resolver_knows_an_icon_named_only_by_a_reference_report() -> None:
    """A comparison finding names an ability our player never cast, so its file
    name is in the reference's dictionary and in no other."""
    ours = LoadedRun(run=a_minimal_run())
    theirs = a_minimal_member(ability_icons=((157997, "spell_ice_nova.jpg"),))

    icons = build_icons(ours, (ParseSample(members=(theirs,)),))

    assert icons.url(157997) == "https://wow.zamimg.com/images/wow/icons/medium/spell_ice_nova.jpg"


def test_the_resolver_knows_an_icon_named_only_by_a_teammates_sample() -> None:
    """Every compared player's sample feeds the resolver, not the subject's alone.

    A teammate's comparison names abilities out of their own specialisation's
    references, which nothing else on the page has ever heard of; a resolver
    built from the subject's sample would draw that card's rows with no icons
    at all.
    """
    ours = LoadedRun(run=a_minimal_run())
    mine = a_minimal_member(ability_icons=((157997, "spell_ice_nova.jpg"),))
    theirs = a_minimal_member(ability_icons=((6572, "ability_warrior_revenge.jpg"),))

    icons = build_icons(
        ours, (ParseSample(members=(mine,)), ParseSample(members=(theirs,)))
    )

    assert icons.url(157997) == "https://wow.zamimg.com/images/wow/icons/medium/spell_ice_nova.jpg"
    assert icons.url(6572) == "https://wow.zamimg.com/images/wow/icons/medium/ability_warrior_revenge.jpg"


def an_aura(ability_id: int, name: str, icon: str) -> Aura:
    return Aura(
        ability_id=ability_id, name=name, total_uptime_ms=1_000, uses=1, icon=icon
    )


def test_the_resolver_knows_an_icon_only_the_aura_table_names() -> None:
    """A permanently applied talent is never cast, so its id reaches no cast
    dictionary and the report can address its art from nowhere else. Measured on
    report 43HaCNQwPrKqtYgn fight 2: eleven of one card's fifty-four uptime rows
    drew no icon, and all eleven were passive auras of exactly this kind.
    """
    ours = LoadedRun(run=a_minimal_run())
    theirs = a_minimal_member(
        ability_icons=(),
        auras=PlayerAuras(
            actor_id=11,
            on_self=(an_aura(391477, "Coagulopathy", "spell_deathknight_butcher2.jpg"),),
        ),
    )

    icons = build_icons(ours, (ParseSample(members=(theirs,)),))

    assert icons.url(391477) == (
        "https://wow.zamimg.com/images/wow/icons/medium/spell_deathknight_butcher2.jpg"
    )


def test_the_resolver_knows_an_icon_only_our_own_aura_table_names() -> None:
    # Our own passive auras reach the page through the same rows, and our own
    # aura table is fetched separately from the sample's.
    ours = LoadedRun(run=a_minimal_run())
    mine = PlayerAuras(
        actor_id=1, on_self=(an_aura(391395, "Iron Heart", "spell_shadow_lifedrain.jpg"),)
    )

    icons = build_icons(ours, (), (mine,))

    assert icons.url(391395) == (
        "https://wow.zamimg.com/images/wow/icons/medium/spell_shadow_lifedrain.jpg"
    )


def test_an_aura_the_table_named_no_icon_for_is_left_unaddressed() -> None:
    # An empty name is not a file name. Addressing it would point the page at
    # the icon host's root and draw a broken image in place of a clean gap.
    ours = LoadedRun(run=a_minimal_run())
    mine = PlayerAuras(actor_id=1, on_self=(an_aura(42, "Nameless", ""),))

    assert build_icons(ours, (), (mine,)).url(42) is None


def test_our_own_dictionary_wins_where_both_name_an_ability() -> None:
    ours = LoadedRun(run=a_minimal_run(), ability_icons=((1, "ours.jpg"),))
    theirs = a_minimal_member(ability_icons=((1, "theirs.jpg"),))

    icons = build_icons(ours, (ParseSample(members=(theirs,)),))

    assert icons.url(1) == "https://wow.zamimg.com/images/wow/icons/medium/ours.jpg"


def test_an_out_directory_that_cannot_be_created_fails_without_a_traceback(
    tmp_path: Path,
) -> None:
    """Unlike the icons, the output is the run: there is no degraded page to fall back
    to, so this ends the run. It ends it the way every other failure does -- one red
    line naming the path -- rather than as the traceback the unguarded write phase gave.

    A file where the directory belongs makes `mkdir` raise however permissive its
    flags are, which is the same shape of failure as a directory this process may not
    create, without needing a permission the suite cannot portably arrange.
    """
    (tmp_path / "reports").write_text("a file, where a directory belongs", encoding="utf-8")

    result = run_analyze(tmp_path, "--no-compare", "--out", str(tmp_path / "reports"))

    assert result.exit_code == 1
    assert "reports" in result.stderr
    assert "Traceback" not in result.output
    assert not isinstance(result.exception, OSError)


def test_a_findings_file_that_cannot_be_written_fails_without_a_traceback(
    tmp_path: Path,
) -> None:
    """A directory standing where the findings file goes makes the write raise -- an
    `IsADirectoryError` here, a `PermissionError` on Windows, both `OSError`. It stands
    in for the disk being full or the volume read-only, neither of which a test can ask
    for, and it reaches the same handler."""
    (tmp_path / "out" / "abc123-36.findings.json").mkdir(parents=True)

    result = run_analyze(tmp_path, "--no-compare")

    assert result.exit_code == 1
    assert "abc123-36.findings.json" in result.stderr
    assert "Traceback" not in result.output
    assert not isinstance(result.exception, OSError)


def test_a_report_that_cannot_be_written_fails_after_the_findings_were_written(
    tmp_path: Path,
) -> None:
    """The findings land, the page does not. This is the one that matters: the run has
    already told the reader where the findings went, so the failure has to arrive as a
    statement about the page rather than as a traceback under a success line."""
    (tmp_path / "out" / "abc123-36.html").mkdir(parents=True)

    result = run_analyze(tmp_path, "--no-compare")

    assert result.exit_code == 1
    assert (tmp_path / "out" / "abc123-36.findings.json").is_file()
    assert "findings written to" in result.stdout
    assert "abc123-36.html" in result.stderr
    assert "Traceback" not in result.output
    assert not isinstance(result.exception, OSError)


def test_the_html_report_fetches_nothing_from_the_network(tmp_path: Path) -> None:
    """Mirrors `test_the_page_executes_only_its_own_script` in `test_html_invariants.py`: an
    `href` to the reference run on warcraftlogs.com is a link the reader may follow,
    not a resource the page loads, so only `src=` and script/stylesheet tags are checked."""
    result = run_analyze(tmp_path)
    assert result.exit_code == 0, result.output
    html = (tmp_path / "out" / "abc123-36.html").read_text(encoding="utf-8")
    scripts = re.findall(r"<script\b([^>]*)>", html, flags=re.I)
    assert len(scripts) == 1 and "src=" not in scripts[0].lower()
    assert "@import" not in html.lower()
    assert "<link rel=" not in html.lower()
    for src in re.findall(r'src="([^"]*)"', html, flags=re.IGNORECASE):
        assert not src.startswith(("http://", "https://", "//")), src


def test_the_report_names_the_affixes(tmp_path: Path) -> None:
    invoke_analyze(tmp_path)
    [html] = (tmp_path / "out").glob("*.html")
    assert "Tyrannical" in html.read_text(encoding="utf-8")


def test_no_compare_still_writes_a_report(tmp_path: Path) -> None:
    result = run_analyze(tmp_path, "--no-compare")
    assert result.exit_code == 0, result.output
    assert (tmp_path / "out" / "abc123-36.html").exists()


def test_without_a_note_the_report_opens_on_the_key_s_figures(tmp_path: Path) -> None:
    result = run_analyze(tmp_path)

    assert result.exit_code == 0, result.output
    html = (tmp_path / "out" / "abc123-36.html").read_text(encoding="utf-8")
    assert '<div class="opening bare" id="opening">' in html
    assert '<div class="fig1"><b>31:49</b><span>Key time ' in html
    assert 'id="headline"' not in html


A_NOTE = """\
status = "draft"
headline = "Both of your largest losses were travel"
summary = "The key took {key.time}."

[[work]]
title = "Plan the route before the key"
why = "{cost.time.residual} were spent outside pulls."
measure = "cost.time.residual"
"""
"""A note about the mock run, which draws one fast run: its figures have no median."""


def a_note_file(tmp_path: Path, text: str = A_NOTE) -> Path:
    note = tmp_path / "abc123-36.note.toml"
    note.write_text(text, encoding="utf-8")
    return note


def test_a_note_file_reaches_the_report_its_figures_written_out(tmp_path: Path) -> None:
    result = run_analyze(tmp_path, "--note", str(a_note_file(tmp_path)))

    assert result.exit_code == 0, result.output
    html = (tmp_path / "out" / "abc123-36.html").read_text(encoding="utf-8")
    assert '<h2 id="headline">Both of your largest losses were travel</h2>' in html
    assert '<p class="draft">Draft, to validate</p>' in html
    assert re.search(r'The key took <span class="fg"[^>]*>31:49</span>\.', html)
    assert "<h3>Plan the route before the key</h3>" in html
    assert '<a href="#finding-time.residual">its finding</a>' in html


def test_a_note_saved_with_a_byte_order_mark_is_read(tmp_path: Path) -> None:
    # What Notepad writes on Windows, where the reader who validates a note edits it.
    note = tmp_path / "abc123-36.note.toml"
    note.write_text(A_NOTE, encoding="utf-8-sig")

    result = run_analyze(tmp_path, "--note", str(note))

    assert result.exit_code == 0, result.output


def test_a_missing_note_file_fails_before_anything_is_fetched(tmp_path: Path) -> None:
    calls: list[str] = []
    result = run_analyze(tmp_path, "--note", str(tmp_path / "absent.toml"), calls=calls)
    assert result.exit_code == 1
    assert "absent.toml" in result.output
    # The whole point: a typo must not cost an API round trip.
    assert calls == []


def test_an_undecodable_note_file_names_the_path_before_anything_is_fetched(
    tmp_path: Path,
) -> None:
    """`UnicodeDecodeError`'s own message never names the file it came from — without
    the wrapping in `cli._read_note`, a bad-encoding note would print only a codec
    complaint, leaving the reader no way to tell which path caused it."""
    note = tmp_path / "abc123-36.note.toml"
    note.write_bytes(b"\xff\xfe not valid utf-8")
    calls: list[str] = []
    result = run_analyze(tmp_path, "--note", str(note), calls=calls)
    assert result.exit_code == 1
    assert "abc123-36.note.toml" in result.output
    assert calls == []


def test_a_note_that_is_not_toml_fails_before_anything_is_fetched(tmp_path: Path) -> None:
    calls: list[str] = []
    note = a_note_file(tmp_path, "Your losses are route, not execution.")
    result = run_analyze(tmp_path, "--note", str(note), calls=calls)
    assert result.exit_code == 1
    assert "abc123-36.note.toml is not valid TOML" in result.output
    assert calls == []


def test_a_note_with_markup_is_escaped_in_the_report(tmp_path: Path) -> None:
    """A note is free text a session or a reader wrote: its markup must be escaped, or
    it could inject a script or break the page. Both halves are asserted, that the raw
    tag is not on the page and that the escaped form is."""
    note = a_note_file(tmp_path, A_NOTE.replace("The key took", "<script>alert('x')</script> took"))
    result = run_analyze(tmp_path, "--note", str(note))
    assert result.exit_code == 0, result.output
    html = (tmp_path / "out" / "abc123-36.html").read_text(encoding="utf-8")
    assert "<script>alert('x')</script>" not in html
    assert "&lt;script&gt;alert(&#39;x&#39;)&lt;/script&gt; took" in html


def test_a_note_stating_a_figure_of_its_own_fails_before_anything_is_fetched(
    tmp_path: Path,
) -> None:
    """Every figure is written by the code from the run's own, so a number typed into a
    note is a second, unbadged claim. The refusal must cost no API quota, exactly as an
    unreadable path does."""
    note = a_note_file(
        tmp_path,
        A_NOTE.replace("The key took {key.time}.", "Travel cost 3:13.").replace(
            "were spent outside pulls", "were spent outside 4 pulls"
        ),
    )
    calls: list[str] = []
    result = run_analyze(tmp_path, "--note", str(note), calls=calls)
    assert result.exit_code == 1
    assert calls == []
    # Every offending line, not only the first, each with its file and its line.
    assert "abc123-36.note.toml, line 3: a note states no figure of its own" in result.output
    assert "Travel cost 3:13." in result.output
    assert "abc123-36.note.toml, line 7: a note states no figure of its own" in result.output


def test_a_note_naming_a_figure_the_run_does_not_have_writes_nothing(tmp_path: Path) -> None:
    """Refused once the run is analysed, since only then are its figures known, and
    before any file is written: a page that opens on half a sentence is worse than none,
    and a findings file beside no page would say the run was reported."""
    note = a_note_file(tmp_path, A_NOTE.replace("{key.time}", "{cast.boss.2001}"))

    result = run_analyze(tmp_path, "--note", str(note))

    assert result.exit_code == 1
    assert "{cast.boss.2001} names no measure of this run" in result.output
    assert "Traceback" not in result.output
    assert not (tmp_path / "out").exists()


def test_a_note_naming_a_median_the_run_was_not_given_writes_nothing(tmp_path: Path) -> None:
    # The mock run draws one fast run, below the sample's floor: no figure has a median.
    note = a_note_file(tmp_path, A_NOTE.replace("{key.time}", "{key.time:median}"))

    result = run_analyze(tmp_path, "--note", str(note))

    assert result.exit_code == 1
    assert "{key.time:median} has no figure as a sample's median" in result.output
    assert not (tmp_path / "out").exists()


def test_a_point_following_a_figure_the_run_does_not_have_writes_nothing(tmp_path: Path) -> None:
    note = a_note_file(
        tmp_path, A_NOTE.replace('measure = "cost.time.residual"', 'measure = "key.kicks"')
    )

    result = run_analyze(tmp_path, "--note", str(note))

    assert result.exit_code == 1
    assert "follows key.kicks, no measure of this run" in result.output
    assert not (tmp_path / "out").exists()


def test_analyze_takes_no_narrative(tmp_path: Path) -> None:
    # The note replaced it: a session that still passes the old flag is told at once.
    notes = tmp_path / "notes.md"
    notes.write_text("Your losses are route, not execution.", encoding="utf-8")
    calls: list[str] = []

    result = run_analyze(tmp_path, "--narrative", str(notes), calls=calls)

    assert result.exit_code == 2
    assert "No such option" in plain(result.output)
    assert calls == []


def test_no_compare_report_contains_the_withheld_reason(tmp_path: Path) -> None:
    """When `--no-compare` is passed, many report sections are withheld and
    replaced with a reason message. The reader must be told explicitly why those
    sections are empty, not left guessing."""
    result = run_analyze(tmp_path, "--no-compare")
    assert result.exit_code == 0, result.output
    html = (tmp_path / "out" / "abc123-36.html").read_text(encoding="utf-8")
    assert NO_COMPARISON_RAN in html


# A finding id as the warning writes it: dotted, lower-case, optionally a `.*` suffix.
FINDING_ID_IN_PROSE = re.compile(r"[a-z]+(?:\.[a-z]+)+\.?\*?")


def test_the_warning_names_exactly_the_nestings_the_report_draws() -> None:
    """The warning and NESTS_INSIDE are one claim written twice; hold them in step.

    Nothing copies one from the other, so they drift silently, and each
    direction of drift lies to a different reader. A containment the warning
    omits invites whoever reads the findings file to sum two figures that
    overlap. A containment NESTS_INSIDE omits drops the "Already counted
    inside" note from the row that needs it, and invites the same addition of
    whoever reads the report instead.
    """
    named = {
        match.rstrip("*").rstrip(".")
        for match in FINDING_ID_IN_PROSE.findall(FINDINGS_ARE_RANKED_NOT_ADDITIVE)
    }
    drawn = {prefix.rstrip(".") for prefix, _ in NESTS_INSIDE}
    drawn |= {parent for _, parent in NESTS_INSIDE}

    # The decomposition ids head the ledger rather than nesting, so the warning
    # may name them without NESTS_INSIDE carrying an entry for them.
    assert named - set(DECOMPOSITION_IDS) == drawn - set(DECOMPOSITION_IDS)


def test_the_raid_warning_names_only_findings_the_encounter_analyser_emits() -> None:
    """`raid`'s findings file must not claim accounting `analyse_encounter` cannot emit.

    `analyse_encounter` deliberately omits `decompose_time` and `analyse_trash` -- a
    boss fight carries no keystone timer and no enemy-forces requirement, and its own
    docstring says so -- so none of compare.duration, time.gap.*, compare.downtime,
    time.residual or compare.route.skipped.* may appear in the raid warning, and
    neither may trash.overage. Only the deaths.* nesting the Mythic+ warning also
    states applies to a raid fight; the reader-facing regression this guards
    against is the JSON claiming an accounting the tool never runs.

    `analyse_encounter` also ranks with `rank_raid_findings`, which sorts by
    severity before it ever looks at `seconds_lost` -- unlike `rank_findings`'s
    pure time ordering, which is all `FINDINGS_ARE_RANKED_NOT_ADDITIVE` states
    for Mythic+. The raid warning must state that one rule and no other: it
    once opened "findings are ranked by seconds_lost" and closed by saying
    severity decides the order, so a reader could take either away, and the one
    they took first was false.
    """
    named = {
        match.rstrip("*").rstrip(".")
        for match in FINDING_ID_IN_PROSE.findall(RAID_FINDINGS_ARE_RANKED_NOT_ADDITIVE)
    }
    keystone_only = {
        "compare.duration", "time.gap", "compare.downtime", "time.residual",
        "compare.route.skipped", "trash.overage",
    }
    assert named & keystone_only == set(), named & keystone_only
    assert "deaths.total" in named
    assert "ranked by severity" in RAID_FINDINGS_ARE_RANKED_NOT_ADDITIVE
    assert "ranked by seconds_lost" not in RAID_FINDINGS_ARE_RANKED_NOT_ADDITIVE
    # The sibling states the other rule, and truthfully: `analyze` ranks with
    # `rank_findings`, which reads nothing but the clock. Pinned here so the
    # two notices cannot be collapsed into one wording that fits neither.
    assert "ranked by seconds_lost" in FINDINGS_ARE_RANKED_NOT_ADDITIVE


def test_the_throughput_ceiling_is_offered_by_analyze_and_not_by_fetch() -> None:
    """The noisier of the two throughput claims, so it is asked for rather than given.

    Its behaviour is covered where the decision lives, in the analysis service.
    What this pins is that only the command which runs analysers offers it — a
    bulk edit once put it on `fetch`, which runs none and would have advertised
    output it cannot produce.
    """
    from typer.testing import CliRunner

    runner = CliRunner()
    assert "--throughput-ceiling" in plain(runner.invoke(app, ["analyze", "--help"]).output)
    assert "--throughput-ceiling" not in plain(runner.invoke(app, ["fetch", "--help"]).output)


def test_the_breakdown_names_each_operation_its_calls_and_its_points() -> None:
    ledger = CostLedger()
    ledger.record("Fights", 100.0)
    ledger.record("Casts", 102.0)
    ledger.record("Casts", 103.5)
    ledger.record("RateLimit", 112.5)

    # Column padding is presentation; pinning it would make this brittle without
    # protecting anything. The order, counts, plural and rounding are the claims.
    lines = [" ".join(line.split()) for line in _cost_breakdown(ledger).splitlines()]

    assert lines == [
        "Where they went:",
        "Casts 2 calls 10.50 points",
        "Fights 1 call 2.00 points",
        "RateLimit 1 call 0.00 points",
        "RateLimit ran last, so one of its calls is unpriced: a query's cost is only "
        "known once the next one runs.",
    ]


def test_the_breakdown_of_an_empty_ledger_is_empty() -> None:
    """--no-compare on a fully cached run can spend nothing worth listing."""
    assert _cost_breakdown(CostLedger()) == ""


def test_fetch_prints_where_the_points_went(wired_cli: None, tmp_path: Path) -> None:
    result = runner.invoke(app, ["fetch", "abc123", "--cache-dir", str(tmp_path / "cache")])

    assert result.exit_code == 0, result.output
    normalised = " ".join(result.stderr.split())
    assert "Where they went:" in normalised
    assert "Affixes 1 call 10.50 points" in normalised
    assert "RateLimit ran last" in normalised


def test_the_breakdown_accounts_for_exactly_the_points_the_sentence_reports(
    wired_cli: None, tmp_path: Path
) -> None:
    """The two figures come from different arithmetic and must still agree.

    The sentence subtracts one quota reading from another. The table sums a
    difference per query. They match only if every point is attributed to
    exactly one operation — and their agreement is what shows the sentence
    counts the opening quota read but not the closing one, since the table
    cannot price its own last query.
    """
    result = runner.invoke(app, ["fetch", "abc123", "--cache-dir", str(tmp_path / "cache")])
    assert result.exit_code == 0, result.output

    normalised = " ".join(result.stderr.split())
    [spent] = re.findall(r"Rate limit: ([\d.]+) points spent", normalised)
    tabled = [float(points) for points in re.findall(r"([\d.]+) points\b", normalised)[1:]]

    assert tabled, "the table listed nothing, so this proves nothing"
    assert round(sum(tabled), 2) == float(spent)


def test_a_quota_sentence_across_an_hour_boundary_reports_no_spend() -> None:
    """Points reset on a fixed one-hour cycle. Subtracting across the reset used
    to print a negative spend, which the cost table beside it already refuses."""
    ledger = CostLedger()
    ledger.record("RateLimit", 3550.0)
    ledger.record("RateLimit", 40.0)
    after = RateLimit(limit_per_hour=3600, points_spent_this_hour=40.0, points_reset_in=3595)

    sentence = _quota_sentence(after, ledger)

    assert "-" not in sentence
    assert "reset" in sentence
    assert "3560.00 of 3600 remain" in sentence


@pytest.mark.parametrize(
    ("readings", "expected"),
    [
        pytest.param(
            [3000.0, 3010.0, 5.0, 15.0],
            "Rate limit: 20.00 points spent, counting neither the closing quota read nor the "
            "last query before the hourly reset this command ran across; 3585.00 of 3600 "
            "remain this hour.",
            id="one-reset",
        ),
        pytest.param(
            [3000.0, 3010.0, 5.0, 3400.0, 2.0, 12.0],
            "Rate limit: 3415.00 points spent, counting neither the closing quota read nor the "
            "last query before each of the 2 hourly resets this command ran across; "
            "3588.00 of 3600 remain this hour.",
            id="two-resets",
        ),
    ],
)
def test_a_quota_sentence_names_every_reset_the_run_crossed(
    readings: list[float], expected: str
) -> None:
    """A long night can wait the budget out more than once, and each reset it
    crosses leaves one more query out of the sum."""
    ledger = CostLedger()
    for spent in readings:
        ledger.record("Casts", spent)
    after = RateLimit(
        limit_per_hour=3600, points_spent_this_hour=readings[-1], points_reset_in=3000
    )

    assert _quota_sentence(after, ledger) == expected


@pytest.mark.parametrize(
    ("closing", "spent", "remaining"),
    [
        pytest.param(400.0, "399.00", "3200.00", id="then-spends-more-than-it-started-with"),
        pytest.param(40.0, "39.00", "3560.00", id="then-spends-less-than-it-started-with"),
    ],
)
def test_a_run_across_the_hourly_reset_states_what_its_breakdown_prices(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, closing: float, spent: str, remaining: str
) -> None:
    """The counter resets on a fixed hourly cycle, whatever the command is doing.

    Here the reset lands between `fetch`'s two real queries. The opening read
    finds 100 spent, the first query reads 101, the counter has fallen to 2 by
    the second, and the closing read finds `closing`. The first query's cost fell
    in one hour or the other and no reading says which, so the breakdown leaves
    it unpriced: the opening read cost 1 and the second query `closing` less 2.
    Subtracting the opening reading from the closing one says 300 where 399 were
    priced, and cannot answer at all once the closing reading is the lower.
    """
    transport = build_transport([100.0, closing], readings=[101.0, 2.0])
    real_client = httpx.Client

    def fake_client(*args: Any, **kwargs: Any) -> httpx.Client:
        return real_client(transport=transport)

    monkeypatch.setattr(httpx, "Client", fake_client)
    monkeypatch.setenv("WCL_CLIENT_ID", "id")
    monkeypatch.setenv("WCL_CLIENT_SECRET", "secret")

    result = runner.invoke(app, ["fetch", "abc123", "--cache-dir", str(tmp_path / "cache")])

    assert result.exit_code == 0, result.output
    [sentence] = [line for line in result.stderr.splitlines() if line.startswith("Rate limit:")]
    assert sentence.startswith(f"Rate limit: {spent} points spent")
    assert "reset" in sentence
    assert f"{remaining} of 3600 remain this hour" in sentence
    breakdown = " ".join(result.stderr.split("Where they went:")[1].split())
    tabled = [float(points) for points in re.findall(r"([\d.]+) points\b", breakdown)]
    assert tabled, "the table listed nothing, so this proves nothing"
    assert round(sum(tabled), 2) == float(spent)


def test_a_compared_analyze_accounts_for_every_point_it_reports(tmp_path: Path) -> None:
    """The same invariant as for `fetch`, on the run that issues thirty queries.

    The two figures come from different arithmetic — one subtraction of readings
    against a sum of per-query differences — so they agree only if every point
    lands on exactly one operation. A run this long is also the one where an
    off-by-one, a dropped pair or a miscounted call has room to hide.
    """
    result = invoke_analyze(tmp_path)
    assert result.exit_code == 0, result.output

    normalised = " ".join(result.stderr.split())
    [spent] = re.findall(r"Rate limit: ([\d.]+) points spent", normalised)
    tabled = [float(points) for points in re.findall(r"([\d.]+) points", normalised)[1:]]

    assert len(tabled) > 5, "a compared run touches many operations; this listed few"
    assert round(sum(tabled), 2) == float(spent)


# --- progression -----------------------------------------------------------

PROGRESSION_REPORT_CODE = "abc123"
PROGRESSION_ENCOUNTER_ID = 3492
PROGRESSION_OTHER_ENCOUNTER_ID = 3493
PROGRESSION_DIFFICULTY = 5
PROGRESSION_SIZE = 20


def _progression_fight(
    fight_id: int,
    *,
    encounter_id: int = PROGRESSION_ENCOUNTER_ID,
    kill: bool = False,
    fight_percentage: float = 40.0,
    start_ms: int = 0,
    end_ms: int = 120_000,
) -> dict[str, Any]:
    """One boss attempt: long enough to count (`MIN_ATTEMPT_SECONDS` is 44s)
    and carrying a `fightPercentage` so it has somewhere to sit in a finding.

    No roster: `friendlyPlayers` is empty, so `build_raid_roster` never looks
    a friendly id up in `masterData.actors` at all, which `analyse_progression`
    reads no player data from anyway.
    """
    return {
        "id": fight_id,
        "name": "The Twin Fangs",
        "encounterID": encounter_id,
        "difficulty": PROGRESSION_DIFFICULTY,
        "size": PROGRESSION_SIZE,
        "kill": kill,
        "fightPercentage": fight_percentage,
        "startTime": start_ms,
        "endTime": end_ms,
        "friendlyPlayers": [],
        "friendlySpecs": [],
        "friendlyItemLevels": [],
    }


def _progression_fights_payload(fights: list[dict[str, Any]]) -> dict[str, Any]:
    """The one `Fights` query response `load_progression` reads everything from."""
    return {
        "reportData": {
            "report": {
                "code": PROGRESSION_REPORT_CODE,
                "title": "Raid Night",
                "startTime": 0,
                "endTime": 700_000,
                "owner": {"name": "emberkin"},
                "fights": fights,
                "masterData": {"actors": []},
            }
        }
    }


def build_progression_transport(fights: list[dict[str, Any]]) -> httpx.MockTransport:
    """Answer the token exchange, the one `Fights` query, both quota reads, and
    the deepening `load_progression_attempts` now issues for every attempt.

    A sibling of `build_transport`, not a reuse of it: that helper always
    serves `report_fights.json`, a Mythic+ fixture `load_progression` has no
    use for, so this carries its own raid-shaped payload instead.

    `Abilities` is answered whenever it is asked for: the ability dictionary is
    fetched once per report, before `load_progression_attempts` looks at any
    attempt, for every test here that has at least one qualifying attempt. When
    every fight is discarded, `load_progression_attempts` returns before
    fetching anything at all, so this handler is never asked for `Abilities` in
    that case -- it stays here regardless, since most tests in this file do
    have a qualifying attempt. `Deaths` and `DamageTaken` answer with no rows
    for every qualifying attempt -- `attempts_deepened` only needs a count, and
    no test here reads what a Layer 2 analyser makes of an attempt with
    nothing in it.
    """
    quota = [100.0, 101.0]
    running = 100.0

    def carrying_quota(payload: dict[str, Any]) -> httpx.Response:
        nonlocal running
        running += 1.0
        return httpx.Response(
            200,
            json={
                "data": {
                    **payload,
                    "rateLimitData": {
                        "limitPerHour": 3600,
                        "pointsSpentThisHour": running,
                        "pointsResetIn": 900,
                    },
                }
            },
        )

    abilities_payload: dict[str, Any] = {
        "reportData": {"report": {"masterData": {"abilities": []}}}
    }
    empty_events: dict[str, Any] = {
        "reportData": {"report": {"events": {"data": [], "nextPageTimestamp": None}}}
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        name = operation_name(json.loads(request.content)["query"])
        if name == "RateLimit":
            return quota_response(quota.pop(0))
        if name == "Abilities":
            return carrying_quota(abilities_payload)
        if name in ("Deaths", "DamageTaken"):
            return carrying_quota(empty_events)
        return carrying_quota(_progression_fights_payload(fights))

    return httpx.MockTransport(handler)


def _progression_written_path(tmp_path: Path, encounter_id: int = PROGRESSION_ENCOUNTER_ID) -> Path:
    return tmp_path / "out" / f"{PROGRESSION_REPORT_CODE}-{encounter_id}.progression.json"


def run_progression(tmp_path: Path, fights: list[dict[str, Any]], *extra_args: str) -> Any:
    transport = build_progression_transport(fights)
    real_client = httpx.Client

    def fake_client(*args: Any, **kwargs: Any) -> httpx.Client:
        return real_client(transport=transport)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(httpx, "Client", fake_client)
        mp.setenv("WCL_CLIENT_ID", "id")
        mp.setenv("WCL_CLIENT_SECRET", "secret")
        return runner.invoke(
            app,
            [
                "progression", PROGRESSION_REPORT_CODE,
                "--cache-dir", str(tmp_path / "cache"),
                "--out", str(tmp_path / "out"),
                *extra_args,
            ],
        )


def test_progression_writes_findings_keyed_on_the_boss(tmp_path: Path) -> None:
    """The three-behaviour brief's first claim: exit 0, the boss-keyed
    filename, and a payload with an encounter id, at least one counted
    attempt and something to say.

    Two attempts, at two different depths, are enough for `progression.best`
    and `progression.cluster` to both fire -- an implementation that dropped
    `analyse_progression` entirely, or that never wrote `findings` into the
    payload at all, leaves this list empty. An implementation that mixed up
    `report_code`/`encounter_id` in the filename, or wrote the sibling
    `raid` command's `<code>-<fight>.findings.json` name instead, finds no
    file at the path this asserts.
    """
    fights = [
        _progression_fight(11, fight_percentage=40.0, start_ms=0, end_ms=120_000),
        _progression_fight(12, fight_percentage=20.0, start_ms=200_000, end_ms=320_000),
    ]
    result = run_progression(tmp_path, fights, "--boss", str(PROGRESSION_ENCOUNTER_ID))

    assert result.exit_code == 0, result.output
    written = _progression_written_path(tmp_path)
    assert written.exists()

    payload = json.loads(written.read_text(encoding="utf-8"))
    assert payload["encounter_id"] == PROGRESSION_ENCOUNTER_ID
    assert payload["attempts_counted"] >= 1
    assert payload["attempts_counted"] == 2
    # Both qualifying attempts get deepened: R6 wires `load_progression_attempts`
    # into the command, and this is the one field naming how many it deepened.
    assert payload["attempts_deepened"] == 2
    assert payload["findings"], "a run that writes no finding has nothing to say"
    expected_note = PROGRESSION_FINDINGS_ARE_RANKED_NOT_ADDITIVE
    assert payload["findings_are_ranked_not_additive"] == expected_note


def test_progression_states_what_it_spent(tmp_path: Path) -> None:
    """The second claim: the command prints what it spent from the hourly
    point budget, the same promise `fetch` and `raid` keep.

    An implementation that swallowed `_quota_sentence`'s return value instead
    of echoing it -- or never called it at all -- leaves no digit followed by
    "points" anywhere in the output, and this fails without needing to name
    which line was supposed to carry it.
    """
    fights = [_progression_fight(11, fight_percentage=40.0)]
    result = run_progression(tmp_path, fights, "--boss", str(PROGRESSION_ENCOUNTER_ID))

    assert result.exit_code == 0, result.output
    assert "points" in plain(result.output)


def test_progression_names_the_bosses_when_the_report_holds_several(tmp_path: Path) -> None:
    """The third claim: with several bosses in the report and no `--boss`,
    the command refuses rather than silently guessing one, and says which
    flag would resolve it.

    `load_progression` raises this from `_pick_boss`, already covered at the
    repository layer; what this pins is that the CLI's `except` clause
    actually reaches that `ValueError`, prints its message, and exits
    non-zero -- an implementation that let the exception escape uncaught
    would fail this on `exit_code` (Typer reports a crash as a nonzero code
    too, but `plain(result.output)` would then hold a traceback with no
    `--boss` in it, so the second assertion still catches that case).
    """
    fights = [
        _progression_fight(11, encounter_id=PROGRESSION_ENCOUNTER_ID),
        _progression_fight(21, encounter_id=PROGRESSION_OTHER_ENCOUNTER_ID),
    ]
    result = run_progression(tmp_path, fights)

    assert result.exit_code != 0
    assert "--boss" in plain(result.output)


def test_progression_discards_short_attempts_and_says_how_many(tmp_path: Path) -> None:
    """A fourth behaviour worth pinning on its own: an attempt under
    `MIN_ATTEMPT_SECONDS` is excluded from `attempts_counted` and counted
    separately in `attempts_discarded`, rather than silently vanishing or
    being counted as a real attempt.

    One real attempt (120s) and one reset (20s, under the 44s floor). An
    implementation that counted every fight as an attempt regardless of
    duration would report `attempts_counted == 2` and
    `attempts_discarded == 0`; one that dropped the short attempt with no
    record of it would report `attempts_discarded == 0` too. Only the
    boss-fight-selection floor this task inherits from `Progression` itself
    produces exactly one of each.
    """
    fights = [
        _progression_fight(11, fight_percentage=40.0, start_ms=0, end_ms=120_000),
        _progression_fight(12, fight_percentage=99.9, start_ms=200_000, end_ms=220_000),
    ]
    result = run_progression(tmp_path, fights, "--boss", str(PROGRESSION_ENCOUNTER_ID))

    assert result.exit_code == 0, result.output
    written = _progression_written_path(tmp_path)
    payload = json.loads(written.read_text(encoding="utf-8"))

    assert payload["attempts_counted"] == 1
    assert payload["attempts_discarded"] == 1
    assert payload["attempts_deepened"] == 1


def test_progression_reports_zero_deepened_attempts_when_every_attempt_is_discarded(
    tmp_path: Path,
) -> None:
    """R6's trap case, run through the CLI: a night where every attempt falls
    below `MIN_ATTEMPT_SECONDS` leaves `progression.attempts` empty, so
    `load_progression_attempts` has nothing to deepen. `attempts_deepened`
    must read 0 rather than the command raising or the field going missing,
    and Layer 1's discard finding must still be the whole story.

    Both fights run 20s and 30s -- under the 44s floor -- so both are
    discarded and none counted.
    """
    fights = [
        _progression_fight(11, fight_percentage=90.0, start_ms=0, end_ms=20_000),
        _progression_fight(12, fight_percentage=80.0, start_ms=100_000, end_ms=130_000),
    ]
    result = run_progression(tmp_path, fights, "--boss", str(PROGRESSION_ENCOUNTER_ID))

    assert result.exit_code == 0, result.output
    written = _progression_written_path(tmp_path)
    payload = json.loads(written.read_text(encoding="utf-8"))

    assert payload["attempts_counted"] == 0
    assert payload["attempts_discarded"] == 2
    assert payload["attempts_deepened"] == 0
    finding_ids = [f["id"] for f in payload["findings"]]
    assert finding_ids == ["progression.attempts.discarded"]


def a_loaded_encounter(players: int) -> LoadedEncounter:
    """A `LoadedEncounter` whose roster holds `players` members, actor ids 1..players,
    named from the sanctioned test-name set. Report code "ABC", fight id 1 -- the
    literals `load_encounter_with_auras` is called with below."""
    names = ("Emberkin", "Stonewake", "Bríala")
    roster = tuple(
        Player(
            actor_id=index + 1, name=names[index], class_name="Mage", spec="Arcane",
            item_level=300,
        )
        for index in range(players)
    )
    encounter = Encounter(
        report_code="ABC",
        fight_id=1,
        encounter_id=1,
        boss_name="Test Boss",
        difficulty=4,
        partition=1,
        size=players,
        kill=True,
        start_ms=0,
        end_ms=1_000,
        players=roster,
    )
    return LoadedEncounter(encounter=encounter)


def a_repository_returning_auras_for_every_actor(tmp_path: Path) -> WclRunRepository:
    """A `WclRunRepository` whose `AuraTable` query succeeds for every actor asked."""
    return _aura_repository(tmp_path, "every-actor", [])


def a_repository_failing_auras_for(tmp_path: Path, actor_id: int) -> WclRunRepository:
    """A `WclRunRepository` whose `AuraTable` query fails for `actor_id` only."""
    return _aura_repository(tmp_path, "failing-actor", [], failing_actor_ids=frozenset({actor_id}))


def test_every_roster_player_gets_their_aura_table(tmp_path: Path) -> None:
    """One table per player, or the split below is silent for nineteen in twenty."""
    loaded = a_loaded_encounter(players=3)
    runs = a_repository_returning_auras_for_every_actor(tmp_path)

    with_auras = load_encounter_with_auras(runs, "ABC", 1, loaded)

    assert len(with_auras.auras) == 3
    assert {one.actor_id for one in with_auras.auras} == {1, 2, 3}


def test_one_failed_aura_fetch_does_not_cost_the_others(tmp_path: Path) -> None:
    """A report already paid for is never discarded over one player's table."""
    loaded = a_loaded_encounter(players=3)
    runs = a_repository_failing_auras_for(tmp_path, actor_id=2)

    with_auras = load_encounter_with_auras(runs, "ABC", 1, loaded)

    assert {one.actor_id for one in with_auras.auras} == {1, 3}


def test_both_sides_of_a_parse_comparison_carry_their_fights_own_clock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Buffs are judged over each side's key clock. A reference's clock is read
    from the report the cache already holds, so no query is added for it, and
    the shared fixture's fight runs 0 to 1,920,000ms on both sides."""
    captured: dict[str, Any] = {}

    def fake_compare(**kwargs: Any) -> list[Any]:
        captured.update(kwargs)
        return []

    monkeypatch.setattr("wowperf.cli.compare", fake_compare)

    result = run_analyze(tmp_path, "--player", "Emberkin")

    assert result.exit_code == 0, result.output
    assert captured["ours"].run.fight_ms == (0, 1_920_000)
    [subject] = captured["subjects"]
    assert subject.parse is not None
    assert subject.parse.members
    assert {member.fight_ms for member in subject.parse.members} == {(0, 1_920_000)}

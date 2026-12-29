# ABOUTME: Command-level tests for `zones`: the lines it prints, its JSON, and what it refuses.
# ABOUTME: The transport answers the list of zones, one zone by its id and the quota, nothing else.

import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from typer.testing import CliRunner

from tests.test_cli import operation_name
from wowperf.cli import app

QUOTA = {"limitPerHour": 3600, "pointsSpentThisHour": 10.0, "pointsResetIn": 60}
MIDNIGHT = {"id": 7, "name": "Midnight"}
ZONES = [
    {"id": 55, "name": "Mythic+ Season 2", "expansion": MIDNIGHT,
     "difficulties": [{"id": 10, "name": "Dungeon"}],
     "encounters": [{"id": 101, "name": "Den of Nalorakk"}]},
    {"id": 53, "name": "The Venomous Abyss", "expansion": MIDNIGHT,
     "difficulties": [{"id": 5, "name": "Mythic"}, {"id": 4, "name": "Heroic"}],
     "encounters": [{"id": 3492, "name": "Ula'tek"}, {"id": 3513, "name": "Kith'ix"}]},
]


NOT_OPEN = {"id": 59, "name": "The Worldcore", "expansion": MIDNIGHT,
            "difficulties": [{"id": 108, "name": ""}, {"id": 109, "name": ""}],
            "encounters": [{"id": 3540, "name": "Azhemoth"}]}
"""A zone the API answers by its id and leaves out of its list."""


def invoke(tmp_path: Path, *args: str, zones: Any = ZONES) -> Any:
    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "t", "expires_in": 86400})
        body = json.loads(request.content)
        name = operation_name(body["query"])
        assert name in {"RateLimit", "Zones", "Zone"}
        data: dict[str, Any] = {"rateLimitData": QUOTA}
        if name == "Zones":
            data["worldData"] = {"zones": zones}
        if name == "Zone":
            by_id = {one["id"]: one for one in [*ZONES, NOT_OPEN]}
            data["worldData"] = {"zone": by_id.get(body["variables"]["zoneId"])}
        return httpx.Response(200, json={"data": data})

    real_client = httpx.Client
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(httpx, "Client",
                   lambda *_, **__: real_client(transport=httpx.MockTransport(handle)))
        mp.setenv("WCL_CLIENT_ID", "id")
        mp.setenv("WCL_CLIENT_SECRET", "secret")
        return CliRunner().invoke(app, ["zones", *args, "--cache-dir", str(tmp_path)])


def test_with_nothing_asked_it_prints_one_line_a_zone(tmp_path: Path) -> None:
    result = invoke(tmp_path)

    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines() == [
        "53  The Venomous Abyss  Midnight  5 Mythic, 4 Heroic",
        "55  Mythic+ Season 2    Midnight  10 Dungeon",
    ]


@pytest.mark.parametrize("sought", ["53", "kith"])
def test_a_zone_asked_for_is_followed_by_one_line_a_boss(tmp_path: Path, sought: str) -> None:
    result = invoke(tmp_path, sought)

    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines() == [
        "53  The Venomous Abyss  Midnight  5 Mythic, 4 Heroic",
        "    3492  Ula'tek",
        "    3513  Kith'ix",
    ]


def test_json_carries_the_ids_of_the_zone_its_difficulties_and_its_bosses(tmp_path: Path) -> None:
    result = invoke(tmp_path, "53", "--json")

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == [ZONES[1]]


def test_json_with_nothing_asked_carries_every_zone(tmp_path: Path) -> None:
    result = invoke(tmp_path, "--json")

    assert json.loads(result.stdout) == [ZONES[1], ZONES[0]]


def test_the_cost_is_said_apart_from_the_answer(tmp_path: Path) -> None:
    result = invoke(tmp_path, "53", "--json")

    assert "Rate limit:" in result.stderr
    assert "Zone " in result.stderr


def test_a_zone_the_list_leaves_out_is_found_by_its_id(tmp_path: Path) -> None:
    assert "59" not in invoke(tmp_path).stdout

    result = invoke(tmp_path, "59")

    assert result.exit_code == 0, result.output
    # A difficulty Warcraft Logs gives no name is its id alone.
    assert result.stdout.splitlines() == [
        "59  The Worldcore  Midnight  108, 109",
        "    3540  Azhemoth",
    ]


def test_a_name_that_finds_nothing_is_an_error(tmp_path: Path) -> None:
    result = invoke(tmp_path, "worldcore")

    assert result.exit_code == 1
    assert result.stdout == ""
    assert "by its id alone" in result.stderr


def test_a_zone_that_is_not_there_is_an_error_and_prints_no_answer(tmp_path: Path) -> None:
    result = invoke(tmp_path, "60", "--json")

    assert result.exit_code == 1
    assert result.stdout == ""
    assert "no zone 60" in result.stderr


def test_a_list_warcraft_logs_does_not_give_is_an_error(tmp_path: Path) -> None:
    result = invoke(tmp_path, zones=None)

    assert result.exit_code == 1
    assert "no list of zones" in result.stderr

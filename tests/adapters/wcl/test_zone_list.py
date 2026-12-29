# ABOUTME: Behaviour tests for reading Warcraft Logs' list of zones through the cache.
# ABOUTME: Pins one request for everything, the order, and that an empty answer is never stored.

import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from wowperf.adapters.cache.disk import DiskCache
from wowperf.adapters.wcl.auth import TokenProvider
from wowperf.adapters.wcl.client import WclClient
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.zone_list import load_zone, load_zones
from wowperf.domain.zones import Named, ZoneEntry

RAID = {
    "id": 53, "name": "The Venomous Abyss", "expansion": {"id": 7, "name": "Midnight"},
    "difficulties": [{"id": 5, "name": "Mythic"}],
    "encounters": [{"id": 3492, "name": "Ula'tek"}],
}
BARE = {"id": 9, "name": "Bare", "expansion": {"id": 1, "name": "Old"},
        "difficulties": None, "encounters": None}


def client(answers: list[Any], bodies: list[dict[str, Any]]) -> WclClient:
    """A client answering each request, for the list or for one zone, with the next of `answers`."""

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "t", "expires_in": 86400})
        bodies.append(json.loads(request.content))
        key = "zone" if "zoneId" in bodies[-1]["variables"] else "zones"
        return httpx.Response(200, json={"data": {"worldData": {key: answers.pop(0)}}})

    http = httpx.Client(transport=httpx.MockTransport(handle))
    return WclClient(TokenProvider("id", "secret", http), http)


def test_every_zone_is_read_in_the_order_of_its_id(tmp_path: Path) -> None:
    zones = load_zones(client([[RAID, BARE]], []), DiskCache(tmp_path))

    assert zones == (
        ZoneEntry(id=9, name="Bare", expansion=Named(id=1, name="Old")),
        ZoneEntry(id=53, name="The Venomous Abyss", expansion=Named(id=7, name="Midnight"),
                   difficulties=(Named(id=5, name="Mythic"),),
                   encounters=(Named(id=3492, name="Ula'tek"),)),
    )


def test_a_second_read_is_served_from_the_cache(tmp_path: Path) -> None:
    bodies: list[dict[str, Any]] = []
    asked = client([[RAID]], bodies)

    first = load_zones(asked, DiskCache(tmp_path))

    assert load_zones(asked, DiskCache(tmp_path)) == first
    assert len(bodies) == 1


@pytest.mark.parametrize("nothing", [None, []])
def test_an_answer_with_no_zone_is_refused_and_not_stored(tmp_path: Path, nothing: Any) -> None:
    bodies: list[dict[str, Any]] = []
    asked = client([nothing, [RAID]], bodies)

    with pytest.raises(WclError, match="no list of zones"):
        load_zones(asked, DiskCache(tmp_path))

    assert [zone.id for zone in load_zones(asked, DiskCache(tmp_path))] == [53]
    assert len(bodies) == 2


def test_one_zone_is_asked_for_by_its_id_and_kept(tmp_path: Path) -> None:
    bodies: list[dict[str, Any]] = []
    asked = client([RAID], bodies)

    zone = load_zone(asked, DiskCache(tmp_path), 53)

    assert zone.encounters == (Named(id=3492, name="Ula'tek"),)
    assert load_zone(asked, DiskCache(tmp_path), 53) == zone
    assert [body["variables"] for body in bodies] == [{"zoneId": 53}]


def test_a_zone_that_is_not_there_is_refused_and_not_stored(tmp_path: Path) -> None:
    asked = client([None, RAID], [])

    with pytest.raises(WclError, match="no zone 53"):
        load_zone(asked, DiskCache(tmp_path), 53)

    assert load_zone(asked, DiskCache(tmp_path), 53).id == 53

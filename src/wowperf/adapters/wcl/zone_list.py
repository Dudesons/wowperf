# ABOUTME: Reads every zone Warcraft Logs lists, or one by its id, each with its bosses.
# ABOUTME: An answer with no zone is refused before it is stored, so the next run asks again.

from typing import Any

from wowperf.adapters.cache.disk import DiskCache, cache_key
from wowperf.adapters.wcl.client import WclClient
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.queries import ZONE_QUERY, ZONES_QUERY
from wowperf.domain.zones import Named, ZoneEntry


def _named(row: dict[str, Any]) -> Named:
    return Named(id=int(row["id"]), name=str(row["name"]))


def _zone(row: dict[str, Any]) -> ZoneEntry:
    return ZoneEntry(
        id=int(row["id"]),
        name=str(row["name"]),
        expansion=_named(row["expansion"]),
        difficulties=tuple(_named(one) for one in row["difficulties"] or ()),
        encounters=tuple(_named(one) for one in row["encounters"] or ()),
    )


def _build_zones(payload: dict[str, Any]) -> tuple[ZoneEntry, ...]:
    """Every zone, by id: the API states no order."""
    rows = (payload.get("worldData") or {}).get("zones")
    if not rows:
        raise WclError("Warcraft Logs answered no list of zones")
    return tuple(sorted((_zone(row) for row in rows), key=lambda zone: zone.id))


def load_zones(client: WclClient, cache: DiskCache) -> tuple[ZoneEntry, ...]:
    def fetch() -> dict[str, Any]:
        payload = client.execute(ZONES_QUERY, {})
        _build_zones(payload)  # raises on what must not be stored
        return payload

    payload, _ = cache.get_or_fetch(cache_key(ZONES_QUERY, {}), fetch)
    return _build_zones(payload)


def load_zone(client: WclClient, cache: DiskCache, zone_id: int) -> ZoneEntry:
    """One zone by its id, those the list leaves out because they are not open yet included."""
    variables = {"zoneId": zone_id}

    def fetch() -> dict[str, Any]:
        payload = client.execute(ZONE_QUERY, variables)
        if (payload.get("worldData") or {}).get("zone") is None:
            raise WclError(f"Warcraft Logs has no zone {zone_id}")
        return payload

    payload, _ = cache.get_or_fetch(cache_key(ZONE_QUERY, variables), fetch)
    return _zone(payload["worldData"]["zone"])

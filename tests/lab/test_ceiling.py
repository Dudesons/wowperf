# ABOUTME: Behaviour tests for the ceiling in points a run holds to, and for a kill's estimate.
# ABOUTME: A real client over the fixture's API, whose counter moves as Warcraft Logs' does.

import contextlib

import httpx
import pytest

from tests.lab.fixture import LabApi
from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY
from wowperf.lab.ceiling import estimate
from wowperf.storage.budget import Capped, CeilingReached, spent

ZONE = {"encounterId": 3421}


def asked_until_refused(api: LabApi, most: float) -> int:
    """How many requests a run under this ceiling sends before one is refused, the opening quota
    read left out, as a command makes it before the ceiling is there."""
    client = api.client()
    client.rate_limit()
    capped = Capped(client, most)
    before = len(api.calls)
    with pytest.raises(CeilingReached):
        for _ in range(1_000):
            capped.execute(ENCOUNTER_ZONE_QUERY, ZONE)
    return len(api.calls) - before


def test_what_a_run_spends_stays_under_its_ceiling_at_the_dearest_page_on_record() -> None:
    """Each request costs 3.3, and a closing quota read of 1 point comes after the last."""
    api = LabApi(spent=500.0, cost=3.3)

    sent = asked_until_refused(api, 40.0)

    assert sent > 5
    assert api.spent - 500.0 + 1.0 <= 40.0


def test_the_requests_go_through_until_less_than_the_margin_is_left() -> None:
    """At 1 point each, the opening read included: a request is priced by the next one's
    answer, so a thirteenth is sent on 8 points left, and a fourteenth refused on 7."""
    api = LabApi(spent=0.0, cost=1.0)

    assert asked_until_refused(api, 20.0) == 13


def test_a_run_that_spends_nothing_is_never_refused() -> None:
    api = LabApi(spent=0.0, cost=0.0)
    capped = Capped(api.client(), 8.0)

    for _ in range(20):
        capped.execute(ENCOUNTER_ZONE_QUERY, ZONE)

    assert len(api.calls) == 20


def test_the_ceiling_holds_across_an_hour_s_reset() -> None:
    """The counter falls back, and what was spent before it still counts, with the one query the
    reset leaves unpriced."""
    client = LabApi().client()
    for reading in (3_000.0, 3_010.0, 3_020.0, 4.0, 10.0):
        client.costs.record("Casts", reading)

    assert spent(client) == pytest.approx(10 + 10 + 3.5 + 6)


def test_requests_answered_without_a_reading_count_until_the_next_one() -> None:
    """Whether a failed request is charged is not known, so it counts for the dearest there is,
    until a reading says what was spent: nothing here, but for the opening quota read. Three are
    sent for one that keeps meeting a 520."""
    api = LabApi(spent=0.0, cost=1.0, outages={("EncounterZone", 0): 3})
    client = api.client()
    client.rate_limit()

    with pytest.raises(httpx.HTTPStatusError):
        client.execute(ENCOUNTER_ZONE_QUERY, ZONE)
    failing = spent(client)
    client.execute(ENCOUNTER_ZONE_QUERY, ZONE)

    assert failing == pytest.approx(3 * 3.5)
    assert spent(client) == pytest.approx(1.0)


def test_a_run_whose_requests_all_fail_stops_at_its_ceiling() -> None:
    """Six at 3.5 points: the second three are let go with 9.5 left, as one request would be."""
    api = LabApi(spent=0.0, cost=1.0, outages={("EncounterZone", 0): 1_000})
    client = api.client()
    client.rate_limit()
    capped = Capped(client, 20.0)

    with pytest.raises(CeilingReached):
        for _ in range(100):
            with contextlib.suppress(httpx.HTTPStatusError):
                capped.execute(ENCOUNTER_ZONE_QUERY, ZONE)

    assert len([name for name, _ in api.calls if name == "EncounterZone"]) == 6


def test_what_is_left_is_the_ceiling_less_what_was_spent() -> None:
    api = LabApi(spent=0.0, cost=2.0)
    client = api.client()
    capped = Capped(client, 30.0)
    capped.execute(ENCOUNTER_ZONE_QUERY, ZONE)
    capped.execute(ENCOUNTER_ZONE_QUERY, ZONE)

    assert capped.left == pytest.approx(28.0)
    assert capped.last_quota == client.last_quota


def test_the_refusal_says_the_ceiling_and_the_option() -> None:
    capped = Capped(LabApi().client(), 5.0)

    with pytest.raises(CeilingReached, match=r"--max-points 5\b"):
        capped.execute(ENCOUNTER_ZONE_QUERY, ZONE)


def test_a_kill_is_estimated_by_its_length() -> None:
    assert estimate(5 * 60_000) == pytest.approx(32.0)
    assert estimate(90_000) == pytest.approx(11.0)

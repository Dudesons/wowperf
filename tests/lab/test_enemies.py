# ABOUTME: Behaviour tests for fetching the enemies of chosen pulls: what it asks, spends and loads.
# ABOUTME: Pulls of ours and of another guild, fetched before and since the lab reads places.

from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.lab.fixture import CODE, LabApi, as_it_was_before, provisioned
from wowperf.adapters.wcl.client import RateLimitExceeded
from wowperf.lab.enemies import (
    BUFFS_POINTS,
    PAGE_POINTS,
    EnemiesOutcome,
    PullNotHere,
    fetch_enemies,
    read_asked,
)
from wowperf.lab.raw_store import RawStore, Side
from wowperf.lab.store import load_into, open_reading
from wowperf.storage.budget import Capped, Client

WHEN = datetime(2026, 12, 29, 20, 0, tzinfo=UTC)
BOTH = ["EnemyBuffs", "DamageDonePlaces"]


def run(
    client: Client, store: RawStore, root: Path, *fight_ids: int, said: list[str] | None = None
) -> EnemiesOutcome:
    return fetch_enemies(
        client, store, root / "lab.duckdb", read_asked(store, CODE, fight_ids), reserve=0.2,
        sleep=lambda _: None, say=(said if said is not None else []).append, now=lambda: WHEN,
    )


def count(root: Path, table: str) -> int:
    con = open_reading(root / "lab.duckdb")
    try:
        [(found,)] = con.execute(f"SELECT count(*) FROM {table}").fetchall()
        return int(found)
    finally:
        con.close()


@pytest.mark.parametrize("side", ["ours", "others"])
def test_an_older_pull_is_asked_for_both_and_loaded_with_them(tmp_path: Path, side: Side) -> None:
    store = as_it_was_before(tmp_path / "raw", side)
    load_into(tmp_path / "lab.duckdb", store, side, CODE)
    assert count(tmp_path, "enemy_positions") == 0
    api = LabApi()

    outcome = run(api.client(), store, tmp_path, 22)

    assert api.operations() == BOTH
    assert (outcome.fetched, outcome.already, outcome.left) == (1, 0, 0)
    assert [summary.loaded for summary in outcome.summaries] == [(22,)]
    assert count(tmp_path, "enemy_positions") == 5
    assert count(tmp_path, "enemy_buff_bands") == 2
    assert count(tmp_path, "damage_done") == 7


def test_a_pull_fetched_with_its_places_is_asked_for_the_buffs_alone(tmp_path: Path) -> None:
    api = LabApi()

    run(api.client(), provisioned(tmp_path / "raw"), tmp_path, 22)

    assert api.operations() == ["EnemyBuffs"]


def test_a_pull_asked_for_twice_is_paid_for_once_and_loaded_twice(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw")
    run(LabApi().client(), store, tmp_path, 22, 22)
    again = LabApi()

    outcome = run(again.client(), store, tmp_path, 22)

    assert again.operations() == []
    assert (outcome.fetched, outcome.already) == (0, 1)
    assert count(tmp_path, "enemy_buff_pulls") == 1


def test_provisioning_again_keeps_what_was_fetched_on_demand(tmp_path: Path) -> None:
    store = as_it_was_before(tmp_path / "raw", "ours")
    run(LabApi().client(), store, tmp_path, 22)

    provisioned(tmp_path / "raw")
    load_into(tmp_path / "lab.duckdb", store, "ours", CODE)

    assert count(tmp_path, "enemy_buff_bands") == 2
    assert count(tmp_path, "enemy_positions") == 5


def test_the_cost_is_said_before_anything_is_asked(tmp_path: Path) -> None:
    store = as_it_was_before(tmp_path / "raw", "ours")
    [pull] = read_asked(store, CODE, (22,)).pulls
    said: list[str] = []

    run(LabApi().client(), store, tmp_path, 22, said=said)

    assert pull.points == BUFFS_POINTS + PAGE_POINTS
    assert said[0] == "1 pull to fetch, about 2 points; 0 already there."


def test_a_pull_whose_estimate_does_not_fit_is_left_out(tmp_path: Path) -> None:
    """8 points are kept in hand, so 10 leave 2 for a pull estimated at 2.35."""
    store = as_it_was_before(tmp_path / "raw", "ours")
    api = LabApi()

    outcome = run(Capped(api.client(), 10), store, tmp_path, 22)

    assert api.operations() == []
    assert (outcome.fetched, outcome.left, outcome.summaries) == (0, 1, ())


def test_the_ceiling_met_partway_leaves_what_arrived_loaded_and_the_rest_to_ask(
    tmp_path: Path,
) -> None:
    store = as_it_was_before(tmp_path / "raw", "ours")
    api = LabApi(spent=0.0, cost=4.0)

    client = api.client()
    client.rate_limit()
    outcome = run(Capped(client, 11.5), store, tmp_path, 22)

    assert api.operations() == ["RateLimit", "EnemyBuffs"]
    assert (outcome.fetched, outcome.left) == (0, 1)
    assert count(tmp_path, "enemy_buff_bands") == 2
    assert count(tmp_path, "enemy_positions") == 0

    after = LabApi()
    run(after.client(), store, tmp_path, 22)
    assert after.operations() == ["DamageDonePlaces"]


def test_a_pull_refused_for_quota_waits_and_asks_only_for_the_rest(tmp_path: Path) -> None:
    store = as_it_was_before(tmp_path / "raw", "ours")
    api = LabApi(refusals={("DamageDonePlaces", 22): 1})

    outcome = run(api.client(), store, tmp_path, 22)

    assert outcome.fetched == 1
    assert api.operations().count("EnemyBuffs") == 1


def test_a_pull_refused_again_stops_the_run_and_keeps_what_was_paid_for(tmp_path: Path) -> None:
    store = as_it_was_before(tmp_path / "raw", "ours")
    api = LabApi(refusals={("DamageDonePlaces", 22): 1_000})

    with pytest.raises(RateLimitExceeded):
        run(api.client(), store, tmp_path, 22)

    after = LabApi()
    run(after.client(), store, tmp_path, 22)
    assert after.operations() == ["DamageDonePlaces"]


def test_a_run_stopped_on_a_pull_leaves_those_before_it_loaded(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw", (22, 30))
    api = LabApi(refusals={("EnemyBuffs", 30): 1_000})

    with pytest.raises(RateLimitExceeded):
        run(api.client(), store, tmp_path, 22, 30)

    assert count(tmp_path, "enemy_buff_pulls") == 1


def test_a_pull_that_is_not_here_is_refused_with_how_to_fetch_it(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw")

    with pytest.raises(PullNotHere, match="lab provision .* lab references"):
        read_asked(store, CODE, (22, 30))


def test_a_pull_fetched_before_it_ended_is_refused(tmp_path: Path) -> None:
    """The fight list now says it ended later than the window it was fetched over."""
    store = provisioned(tmp_path / "raw")
    provisioned(tmp_path / "raw", (30,), LabApi(ends={22: 390_000}))

    with pytest.raises(PullNotHere, match="Fight 22 was fetched before it ended"):
        read_asked(store, CODE, (22,))


@pytest.mark.parametrize("lost", ["DamageDonePlaces.json.gz", "Interrupts.json"])
def test_a_pull_that_is_not_whole_is_refused(tmp_path: Path, lost: str) -> None:
    """Its load would leave it out, and what it was paid for would be read by nobody."""
    store = provisioned(tmp_path / "raw", side="others")
    (tmp_path / "raw" / "others" / CODE / "22" / lost).unlink()

    with pytest.raises(PullNotHere, match="Fight 22 is not here whole.*lab references") as refused:
        read_asked(store, CODE, (22,))

    assert CODE not in str(refused.value)

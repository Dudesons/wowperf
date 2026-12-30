# ABOUTME: Behaviour tests for provisioning under a ceiling in points, and for a pull read as
# ABOUTME: another guild's by hand: what is left out, what stays on disk, what is kept apart.

from pathlib import Path

import pytest

from tests.lab.fixture import CODE, LabApi, provisioned
from wowperf.adapters.wcl.client import RateLimitExceeded
from wowperf.lab.ceiling import OUR_PULL_POINTS, estimate
from wowperf.lab.provision import provision_report, provision_theirs, pull_estimate
from wowperf.lab.raw_store import RawStore
from wowperf.storage.budget import Capped


def nothing(_: object) -> None:
    return None


def test_another_guild_s_pull_is_estimated_by_its_length_and_ours_by_the_pull() -> None:
    fight = {"id": 22, "startTime": 1_000, "endTime": 375_000}

    assert pull_estimate("others", fight) == estimate(374_000)
    assert pull_estimate("ours", fight) == OUR_PULL_POINTS


def test_under_a_ceiling_a_pull_whose_estimate_does_not_fit_is_left_out(tmp_path: Path) -> None:
    """8 points are kept in hand, so 45 leave 37: fight 22, 374 s, is estimated at 39.4 as
    another guild's, and fight 30, 300 s, at 32."""
    api = LabApi()
    store = RawStore(tmp_path)

    outcome = provision_report(
        Capped(api.client(), 45), store, CODE, fight_ids=(22, 30), side="others",
        leaving_out=True, sleep=nothing,
    )

    assert (outcome.pulls, outcome.left) == ((22, 30), (22,))
    assert api.operations_of(22) == []
    assert not store.directory("others", CODE, 22).exists()
    assert store.window("others", CODE, 30) is not None


def test_a_pull_already_here_is_not_left_out_whatever_its_estimate(tmp_path: Path) -> None:
    store = provisioned(tmp_path, side="others")
    api = LabApi()

    outcome = provision_report(
        Capped(api.client(), 10), store, CODE, fight_ids=(22,), side="others",
        leaving_out=True, sleep=nothing,
    )

    assert (outcome.left, outcome.fetched) == ((), 0)


def test_a_pull_that_meets_the_ceiling_partway_is_left_out_and_keeps_what_arrived(
    tmp_path: Path,
) -> None:
    """Each request costs 4 points here, so the pull, started with enough for its estimate, is
    stopped before its last stream."""
    api = LabApi(spent=0.0, cost=4.0)
    client = api.client()
    client.rate_limit()
    store = RawStore(tmp_path)

    outcome = provision_report(
        Capped(client, 64), store, CODE, fight_ids=(22,), side="others", leaving_out=True,
        sleep=nothing,
    )

    assert outcome.left == (22,)
    kept = {path.name for path in store.directory("others", CODE, 22).iterdir()}
    assert "Casts.json.gz" in kept
    assert "PlayerDetails.json.gz" not in kept


def test_a_pull_read_by_hand_as_another_guild_s_is_kept_apart_from_the_kills_drawn(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)

    outcome = provision_theirs(LabApi().client(), store, CODE, (22,), sleep=nothing)

    assert outcome.pulls == (22,)
    assert store.is_apart("others", CODE, 22)
    assert not (tmp_path / "ours").exists()


def test_a_kill_a_draw_had_chosen_stays_one_when_it_is_read_by_hand(tmp_path: Path) -> None:
    store = provisioned(tmp_path, side="others")

    provision_theirs(LabApi().client(), store, CODE, (22, 30), sleep=nothing)

    assert not store.is_apart("others", CODE, 22)
    assert store.is_apart("others", CODE, 30)


def test_a_pull_read_by_hand_and_stopped_partway_is_apart_all_the_same(tmp_path: Path) -> None:
    store = RawStore(tmp_path)

    with pytest.raises(RateLimitExceeded):
        provision_theirs(
            LabApi(refusals={("PlayerDetails", 22): 1_000}).client(), store, CODE, (22,),
            sleep=nothing,
        )

    assert store.is_apart("others", CODE, 22)

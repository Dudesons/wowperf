# ABOUTME: Behaviour tests for provisioning a raid night into the raw store, pull by pull.
# ABOUTME: A re-run fetches only what is missing, the reserve waits, and a refusal is retried once.

from pathlib import Path

import pytest

from tests.lab.fixture import CODE, LabApi
from wowperf.adapters.wcl.client import RateLimitExceeded
from wowperf.adapters.wcl.ingest import IngestError
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore

PULL_STREAMS = {
    "Talents", "ReportRankings", "Casts", "Deaths", "EnemyCasts", "Interrupts", "DamageTaken",
    "DamageDoneGraph", "Resurrects", "Healing", "DamageTakenPositions", "AuraTable",
}


def nothing(_: float) -> None:
    return None


def test_every_boss_fight_is_provisioned_when_none_is_named(tmp_path: Path) -> None:
    store = RawStore(tmp_path)

    outcome = provision_report(LabApi().client(), store, CODE, sleep=nothing)

    assert outcome.pulls == (22, 30)
    assert store.fight_ids("ours", CODE) == (22, 30)


def test_a_named_fight_is_the_only_one_fetched(tmp_path: Path) -> None:
    api = LabApi()
    store = RawStore(tmp_path)

    provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=nothing)

    assert store.fight_ids("ours", CODE) == (22,)
    assert all(variables.get("fightId") in (None, 22) for _, variables in api.calls)


def test_a_trash_fight_is_refused_before_any_pull_is_fetched(tmp_path: Path) -> None:
    store = RawStore(tmp_path)

    with pytest.raises(IngestError, match="Fight 1 is not a boss fight"):
        provision_report(LabApi().client(), store, CODE, fight_ids=(22, 1), sleep=nothing)

    assert store.fight_ids("ours", CODE) == ()


def test_a_pull_holds_the_core_streams_the_positions_and_one_aura_table_per_player(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)

    provision_report(LabApi().client(), store, CODE, fight_ids=(22,), sleep=nothing)

    pull = tmp_path / "ours" / CODE / "22"
    assert {path.stem for path in pull.glob("*.json")} == PULL_STREAMS
    assert {path.stem for path in (tmp_path / "ours" / CODE).glob("*.json")} == {
        "Fights", "Abilities",
    }
    auras = store.entries("ours", CODE, 22, "AuraTable")
    assert auras is not None
    assert sorted(entry.variables["actorId"] for entry in auras) == [11, 12]


def test_a_second_run_reads_the_report_afresh_and_fetches_nothing_of_the_pull(
    tmp_path: Path,
) -> None:
    api = LabApi()
    store = RawStore(tmp_path)
    provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=nothing)
    api.calls.clear()

    outcome = provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=nothing)

    assert api.operations() == ["Fights", "Abilities"]
    assert outcome.fetched == 2


def test_at_the_reserve_each_pull_waits_for_the_reset_first(tmp_path: Path) -> None:
    """The fixture reports 3000 of 3600 spent on every answer, above the 2880 the
    reserve allows, so the reading taken before each pull says to wait. Each wait
    is recorded with how many requests had gone out, to show it came before that
    pull's first one rather than once for the whole run."""
    api = LabApi(spent=3000.0)
    waits: list[tuple[float, int]] = []

    provision_report(
        api.client(), RawStore(tmp_path), CODE,
        fight_ids=(22, 30), reserve=0.2,
        sleep=lambda seconds: waits.append((seconds, len(api.calls))),
    )

    first_request = {
        fight_id: next(
            index
            for index, (_, variables) in enumerate(api.calls)
            if variables.get("fightId") == fight_id
        )
        for fight_id in (22, 30)
    }
    assert waits == [(605.0, first_request[22]), (605.0, first_request[30])]


def test_below_the_reserve_nothing_waits(tmp_path: Path) -> None:
    waits: list[float] = []

    provision_report(
        LabApi(spent=100.0).client(), RawStore(tmp_path), CODE,
        fight_ids=(22,), reserve=0.2, sleep=waits.append,
    )

    assert waits == []


def test_a_spend_exactly_at_the_reserve_waits(tmp_path: Path) -> None:
    """2880 of 3600 is the hour less a 20% reserve: reached, so the pull waits."""
    waits: list[float] = []

    provision_report(
        LabApi(spent=2880.0).client(), RawStore(tmp_path), CODE,
        fight_ids=(22,), reserve=0.2, sleep=waits.append,
    )

    assert waits == [605.0]


def test_a_refused_pull_waits_for_the_reset_and_is_fetched_again(tmp_path: Path) -> None:
    api = LabApi(refusals={("AuraTable", 22): 3})
    store = RawStore(tmp_path)
    waits: list[float] = []

    outcome = provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=waits.append)

    assert waits == [605.0]
    assert outcome.pulls == (22,)
    auras = store.entries("ours", CODE, 22, "AuraTable")
    assert auras is not None
    assert len(auras) == 2


def test_a_pull_refused_twice_stops_the_run_and_keeps_what_was_committed(
    tmp_path: Path,
) -> None:
    api = LabApi(refusals={("AuraTable", 30): 6})
    store = RawStore(tmp_path)

    with pytest.raises(RateLimitExceeded):
        provision_report(api.client(), store, CODE, fight_ids=(22, 30), sleep=nothing)

    assert store.fight_ids("ours", CODE) == (22,)


def test_a_private_report_is_refused_before_anything_is_stored(tmp_path: Path) -> None:
    with pytest.raises(IngestError, match="not accessible"):
        provision_report(LabApi(private=True).client(), RawStore(tmp_path), CODE, sleep=nothing)

    assert not (tmp_path / "ours").exists()

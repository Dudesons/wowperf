# ABOUTME: Behaviour tests for provisioning a raid night into the raw store, pull by pull.
# ABOUTME: A re-run fetches only what is missing, the reserve waits, and a refusal is retried once.

from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from tests.lab.fixture import CODE, LabApi
from wowperf.adapters.wcl.client import RateLimitExceeded
from wowperf.adapters.wcl.ingest import IngestError
from wowperf.lab.provision import provision_report, report_actors
from wowperf.lab.raw_store import RawStore, canonical
from wowperf.lab.store import LoadSummary, connect, load_report

PULL_STREAMS = {
    "Talents", "ReportRankings", "Casts", "Deaths", "EnemyCasts", "Interrupts", "DamageTaken",
    "DamageDoneGraph", "Resurrects", "Healing", "DamageTakenPositions", "AuraTable",
    "EnemyDeaths",
}
"""Every stream of a pull kept as plain JSON. The damage-done stream is kept under gzip."""


def nothing(_: float) -> None:
    return None


def load(tmp_path: Path, store: RawStore) -> LoadSummary:
    con = connect(tmp_path / "lab.duckdb")
    try:
        return load_report(con, store, "ours", CODE)
    finally:
        con.close()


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
    assert (pull / "DamageDone.json.gz").is_file()
    assert {path.stem for path in (tmp_path / "ours" / CODE).glob("*.json")} == {
        "Fights", "Abilities", "Actors",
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

    assert api.operations() == ["Fights", "Abilities", "Actors"]
    assert outcome.fetched == 3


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


def test_a_spend_short_of_the_hour_less_its_reserve_does_not_wait(tmp_path: Path) -> None:
    """2000 is past 720, the reserve itself, but short of 2880, the hour less it."""
    waits: list[float] = []

    provision_report(
        LabApi(spent=2000.0).client(), RawStore(tmp_path), CODE,
        fight_ids=(22,), reserve=0.2, sleep=waits.append,
    )

    assert waits == []


def test_a_larger_reserve_waits_at_a_smaller_spend(tmp_path: Path) -> None:
    """Half the hour held back leaves 1800 to spend, and 2000 is past it."""
    waits: list[float] = []

    provision_report(
        LabApi(spent=2000.0).client(), RawStore(tmp_path), CODE,
        fight_ids=(22,), reserve=0.5, sleep=waits.append,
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
    # What arrived before the refusal is not asked for again: the refused table
    # went out three times under the client's own waits and once on the retry,
    # and every other request went out once.
    sent = Counter((name, canonical(variables)) for name, variables in api.calls)
    refused = ("AuraTable", canonical({"code": CODE, "fightId": 22, "actorId": 11}))
    assert {request: times for request, times in sent.items() if times > 1} == {refused: 4}


def test_a_refusal_that_outlasts_the_client_s_own_waits_waits_a_whole_cycle(
    tmp_path: Path,
) -> None:
    """On a clock that moves as the waits do, the client backs off, then waits out
    the reset its reading named, and is refused again. That reading's hour is over
    by then, and no nearer reset is known, so the provisioner waits a whole cycle."""
    api = LabApi(refusals={("AuraTable", 22): 3})
    now = [0.0]
    client_waits: list[float] = []
    waits: list[float] = []

    def sleep(seconds: float) -> None:
        waits.append(seconds)
        now[0] += seconds

    outcome = provision_report(
        api.client(client_waits, now=now), RawStore(tmp_path), CODE,
        fight_ids=(22,), sleep=sleep,
    )

    assert client_waits == [30.0, 575.0]
    assert waits == [3605.0]
    assert outcome.pulls == (22,)


def test_a_pull_refused_twice_stops_the_run_and_keeps_what_was_committed(
    tmp_path: Path,
) -> None:
    api = LabApi(refusals={("AuraTable", 30): 6})
    store = RawStore(tmp_path / "raw")

    with pytest.raises(RateLimitExceeded):
        provision_report(api.client(), store, CODE, fight_ids=(22, 30), sleep=nothing)

    assert load(tmp_path, store).loaded == (22,)


def test_a_pull_that_fails_midway_keeps_on_disk_what_it_fetched(tmp_path: Path) -> None:
    """Refused for good at its first aura table, the pull has already paid for every
    other stream, and none of that is thrown away."""
    store = RawStore(tmp_path)

    with pytest.raises(RateLimitExceeded):
        provision_report(
            LabApi(refusals={("AuraTable", 22): 6}).client(), store, CODE,
            fight_ids=(22,), sleep=nothing,
        )

    pull = tmp_path / "ours" / CODE / "22"
    assert {path.stem for path in pull.glob("*.json")} == PULL_STREAMS - {"AuraTable"}


def test_a_rerun_fetches_only_what_an_unfinished_pull_lacks_and_then_loads_it(
    tmp_path: Path,
) -> None:
    api = LabApi(refusals={("AuraTable", 22): 6})
    store = RawStore(tmp_path / "raw")
    with pytest.raises(RateLimitExceeded):
        provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=nothing)
    api.calls.clear()

    outcome = provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=nothing)

    assert api.operations() == ["Fights", "Abilities", "Actors", "AuraTable", "AuraTable"]
    assert outcome.fetched == 5
    assert load(tmp_path, store).loaded == (22,)


def test_a_private_report_is_refused_before_anything_is_stored(tmp_path: Path) -> None:
    with pytest.raises(IngestError, match="not accessible"):
        provision_report(LabApi(private=True).client(), RawStore(tmp_path), CODE, sleep=nothing)

    assert not (tmp_path / "ours").exists()


def test_a_pull_asks_for_our_hits_and_the_enemies_deaths_over_its_window(
    tmp_path: Path,
) -> None:
    api = LabApi()

    provision_report(api.client(), RawStore(tmp_path), CODE, fight_ids=(30,), sleep=nothing)

    window = {"code": CODE, "fightId": 30, "startTime": 400_000.0, "endTime": 700_000.0}
    assert ("DamageDone", window) in api.calls
    assert ("EnemyDeaths", window) in api.calls
    # Read once per run, beside the fights: the pull's own request is served from disk.
    assert [variables for name, variables in api.calls if name == "Actors"] == [{"code": CODE}]


@pytest.mark.parametrize(
    "lost",
    ["Actors.json", "30/DamageDone.json.gz", "30/EnemyDeaths.json"],
    ids=["the report's actors", "the damage we dealt", "the enemies' deaths"],
)
def test_a_pull_without_a_new_stream_is_named_incomplete_until_provisioned_again(
    tmp_path: Path, lost: str
) -> None:
    """A raw store filled before part 3b holds none of the three: each pull of it is named
    incomplete, and provisioning it again fetches what it lacks."""
    store = RawStore(tmp_path / "raw")
    provision_report(LabApi().client(), store, CODE, fight_ids=(22, 30), sleep=nothing)
    (tmp_path / "raw" / "ours" / CODE / lost).unlink()

    summary = load(tmp_path, store)

    stem = lost.split("/")[-1].split(".")[0]
    named = [fight_id for fight_id, reason in summary.incomplete if stem in reason]
    assert named == ([22, 30] if lost == "Actors.json" else [30])

    provision_report(LabApi().client(), store, CODE, fight_ids=(22, 30), sleep=nothing)

    assert load(tmp_path, store).loaded == (22, 30)


def test_an_actor_list_that_comes_back_without_its_actors_is_refused() -> None:
    def answer(_: str, __: dict[str, Any]) -> dict[str, Any]:
        return {"reportData": {"report": {"masterData": None}}}

    with pytest.raises(IngestError, match="without its actors"):
        report_actors(answer, CODE)

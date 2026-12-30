# ABOUTME: Behaviour tests for provisioning a raid night into the raw store, pull by pull.
# ABOUTME: A re-run fetches only what is missing, the reserve waits, and a refusal is retried once.

from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tests.lab.boss_files import use_boss_files
from tests.lab.fixture import (
    CODE,
    LabApi,
    buff_rows,
    enemy_debuff_rows,
    enemy_place_rows,
    provisioned,
    uncompressed,
)
from wowperf.adapters.wcl.client import RateLimitExceeded
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.ingest import IngestError
from wowperf.adapters.wcl.pagination import Execute
from wowperf.adapters.wcl.queries import (
    ABILITIES_QUERY,
    ACTORS_QUERY,
    AURA_TABLE_QUERY,
    CASTS_QUERY,
    DAMAGE_DONE_GRAPH_QUERY,
    DAMAGE_DONE_PLACES_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DAMAGE_TAKEN_QUERY,
    DEATHS_QUERY,
    ENEMY_BUFFS_QUERY,
    ENEMY_CAST_POSITIONS_QUERY,
    ENEMY_CASTS_QUERY,
    ENEMY_DEATHS_QUERY,
    ENEMY_DEBUFFS_QUERY,
    FIGHTS_QUERY,
    HEALING_QUERY,
    INTERRUPTS_QUERY,
    PLAYER_BUFFS_QUERY,
    PLAYER_DEBUFFS_QUERY,
    PLAYER_DETAILS_QUERY,
    REPORT_RANKINGS_QUERY,
    RESURRECTS_QUERY,
    operation_name,
    talents_query,
)
from wowperf.lab.boss_data import BossDataError
from wowperf.lab.boss_rules import NO_BOSS_RULES, load_boss_rules
from wowperf.lab.cheat_deaths import debuff_filter, load_cheat_deaths
from wowperf.lab.provision import (
    OURS,
    PROFILES,
    REFERENCE,
    fetch_pull,
    provision_report,
    report_actors,
)
from wowperf.lab.pull import PullProfile
from wowperf.lab.raw_store import RawStore, ReplaySource, Side
from wowperf.lab.store import LoadSummary, connect, load_report
from wowperf.storage.files import NotInRawStore, canonical

PULL_STREAMS = {
    "Talents", "ReportRankings", "Deaths", "EnemyCasts", "Interrupts", "DamageDoneGraph",
    "Resurrects", "EnemyDeaths", "EnemyCastPositions", "PlayerDebuffs",
}
"""Every stream of a pull kept as plain JSON. The others are kept under gzip (`COMPRESSED`)."""

REFERENCE_STREAMS = {
    "Deaths", "EnemyCasts", "Interrupts", "Resurrects", "EnemyDeaths", "EnemyCastPositions",
}
"""Every stream of a reference kill kept as plain JSON: no report rankings, no talents and no
damage graph (design `2026-12-21-lab-references-design.md` section 5.2). The others are kept
under gzip (`COMPRESSED`)."""

REFERENCE_COMPRESSED = {
    "Casts.json.gz", "DamageDonePlaces.json.gz", "DamageTaken.json.gz",
    "DamageTakenPositions.json.gz", "EnemyDebuffs.json.gz", "PlayerBuffs.json.gz",
    "PlayerDetails.json.gz",
}
"""Every stream of a reference kill kept under gzip: no aura table and no healing, by the same
section."""

COMPRESSED_STREAMS = {
    *REFERENCE_COMPRESSED, "AuraTable.json.gz", "Healing.json.gz",
}
"""Every stream of a pull of ours kept under gzip."""

UPKEEP_FILES = ("EnemyDebuffs.json.gz", "PlayerBuffs.json.gz")
"""The two streams a pull is whole without (design `2026-12-25-lab-player-page-design.md`
section 7.3)."""

ULATEK = 30
"""The fixture's Ula'tek pull, the boss whose file holds `[eggs]`; fight 22 is The Twin Fangs,
which has no file."""

WINDOW: dict[str, Any] = {
    "code": CODE, "fightId": 22, "startTime": 1_000.0, "endTime": 375_000.0
}
"""Fight 22's window, over which every stream of the pull is asked for."""

RUN_UP: dict[str, Any] = {
    "code": CODE, "fightId": 22, "actorId": 11, "startTime": -5_000.0, "endTime": 5_000.0
}
"""The healing window before the fixture's one death, player 11's at 5 s."""

CHEATS: dict[str, Any] = {
    **WINDOW,
    "filter": "ability.id in (45181, 87023, 87024, 116888, 123981, 209261, 404369)",
}
"""What the players' debuffs are asked for of the shipped list of cheat deaths."""

OUR_PULL: list[tuple[str, dict[str, Any]]] = [
    (FIGHTS_QUERY, {"code": CODE}),
    (talents_query([11, 12]), {"code": CODE, "fightId": 22}),
    (REPORT_RANKINGS_QUERY, {"code": CODE, "fightId": 22, "metric": "dps"}),
    (REPORT_RANKINGS_QUERY, {"code": CODE, "fightId": 22, "metric": "bossdps"}),
    (ABILITIES_QUERY, {"code": CODE}),
    (CASTS_QUERY, WINDOW),
    (DEATHS_QUERY, WINDOW),
    (ENEMY_CASTS_QUERY, WINDOW),
    (INTERRUPTS_QUERY, WINDOW),
    (DAMAGE_TAKEN_QUERY, WINDOW),
    (DAMAGE_DONE_GRAPH_QUERY, WINDOW),
    (RESURRECTS_QUERY, WINDOW),
    (HEALING_QUERY, RUN_UP),
    (FIGHTS_QUERY, {"code": CODE}),
    (ACTORS_QUERY, {"code": CODE}),
    (CASTS_QUERY, WINDOW),
    (ENEMY_CASTS_QUERY, WINDOW),
    (DEATHS_QUERY, WINDOW),
    (INTERRUPTS_QUERY, WINDOW),
    (RESURRECTS_QUERY, WINDOW),
    (DAMAGE_TAKEN_POSITIONS_QUERY, WINDOW),
    (ENEMY_DEATHS_QUERY, WINDOW),
    (DAMAGE_DONE_PLACES_QUERY, WINDOW),
    (ENEMY_DEBUFFS_QUERY, WINDOW),
    (PLAYER_BUFFS_QUERY, WINDOW),
    (ENEMY_CAST_POSITIONS_QUERY, WINDOW),
    (ENEMY_BUFFS_QUERY, WINDOW),
    (PLAYER_DEBUFFS_QUERY, CHEATS),
    (PLAYER_DETAILS_QUERY, {"code": CODE, "fightId": 22}),
    (HEALING_QUERY, RUN_UP),
    (AURA_TABLE_QUERY, {"code": CODE, "fightId": 22, "actorId": 11}),
    (AURA_TABLE_QUERY, {"code": CODE, "fightId": 22, "actorId": 12}),
]
"""Every request one pull of ours makes, query text and variables, in order, as the code
made them on 2026-12-21, the debuffs on enemies and the buffs it has asked for since
2026-12-25, the places of enemy casters since 2026-12-27, and the cheat deaths and the
places of the enemies we hit since 2026-12-29. The buffs on the enemies are asked of the
source and never of the network: the provisioner withholds them (`ON_DEMAND`). Pinned so that
the reference profile cannot change what our nights fetch
(design section 5.2)."""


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
    assert {path.name for path in pull.glob("*.gz")} == COMPRESSED_STREAMS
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


EARLIER = datetime(2026, 12, 25, 20, 0, tzinfo=UTC)
LATER = datetime(2026, 12, 25, 20, 5, tzinfo=UTC)


def files_of(root: Path, fight_id: int = 22) -> dict[str, bytes]:
    pull = root / "ours" / CODE / str(fight_id)
    return {path.name: path.read_bytes() for path in pull.iterdir()}


def test_a_pull_fetched_before_it_ended_is_fetched_whole_again(tmp_path: Path) -> None:
    """The aura tables are asked for without the pull's end: kept, they would stay cut short.
    Each file says when its answers came, so equal bytes mean that none is of the first run."""
    store = RawStore(tmp_path / "grown")
    provision_report(
        LabApi(ends={22: 200_000}).client(), store, CODE, fight_ids=(22,), sleep=nothing,
        now=lambda: EARLIER,
    )
    said: list[str] = []
    api = LabApi()

    outcome = provision_report(
        api.client(), store, CODE, fight_ids=(22,), sleep=nothing, say=said.append,
        now=lambda: LATER,
    )

    whole = LabApi()
    provision_report(
        whole.client(), RawStore(tmp_path / "whole"), CODE, fight_ids=(22,), sleep=nothing,
        now=lambda: LATER,
    )
    assert api.calls == whole.calls
    assert files_of(tmp_path / "grown") == files_of(tmp_path / "whole")
    assert outcome.fetched == len(api.calls)
    assert said[0] == "Fight 22 was fetched before it ended; fetching it whole again."


def test_a_second_fetch_that_stops_partway_leaves_no_answer_of_the_first(tmp_path: Path) -> None:
    store = RawStore(tmp_path / "grown")
    provision_report(
        LabApi(ends={22: 200_000}).client(), store, CODE, fight_ids=(22,), sleep=nothing,
        now=lambda: EARLIER,
    )
    with pytest.raises(RateLimitExceeded):
        provision_report(
            LabApi(refusals={("AuraTable", 22): 6}).client(), store, CODE, fight_ids=(22,),
            sleep=nothing, now=lambda: LATER,
        )
    assert "AuraTable.json.gz" not in files_of(tmp_path / "grown")
    api = LabApi()

    provision_report(
        api.client(), store, CODE, fight_ids=(22,), sleep=nothing, now=lambda: LATER
    )

    assert api.operations() == ["Fights", "Abilities", "Actors", "AuraTable", "AuraTable"]


UNDATED_PULL = (
    "Fight 22 was left without the stream that says when it ended; fetching it whole again."
)


def assert_fetched_whole_again(tmp_path: Path, store: RawStore) -> None:
    """The next run over the whole pull asks and keeps what a first fetch of it would."""
    said: list[str] = []
    api = LabApi()

    provision_report(
        api.client(), store, CODE, fight_ids=(22,), sleep=nothing, say=said.append,
        now=lambda: LATER,
    )

    whole = LabApi()
    provision_report(
        whole.client(), RawStore(tmp_path / "whole"), CODE, fight_ids=(22,), sleep=nothing,
        now=lambda: LATER,
    )
    assert said[0] == UNDATED_PULL
    assert api.calls == whole.calls
    assert files_of(tmp_path / "grown") == files_of(tmp_path / "whole")
    assert load(tmp_path, store).loaded == (22,)


def test_a_first_fetch_stopped_before_the_window_is_known_is_fetched_whole_again(
    tmp_path: Path,
) -> None:
    """The talents and the report rankings are asked for before any stream that says the
    window, so what a pull still being fought left of them cannot be dated."""
    store = RawStore(tmp_path / "grown")
    with pytest.raises(RateLimitExceeded):
        provision_report(
            LabApi(ends={22: 200_000}, refusals={("Casts", 22): 6}).client(), store, CODE,
            fight_ids=(22,), sleep=nothing, now=lambda: EARLIER,
        )

    assert_fetched_whole_again(tmp_path, store)


def test_a_short_pull_whose_window_stream_was_removed_is_fetched_whole_again(
    tmp_path: Path,
) -> None:
    """A damaged file is removed by hand, as the store's own message asks."""
    store = RawStore(tmp_path / "grown")
    provision_report(
        LabApi(ends={22: 200_000}).client(), store, CODE, fight_ids=(22,), sleep=nothing,
        now=lambda: EARLIER,
    )
    (store.directory("ours", CODE, 22) / "Resurrects.json").unlink()

    assert_fetched_whole_again(tmp_path, store)


def test_a_pull_never_fetched_is_not_said_to_be_fetched_again(tmp_path: Path) -> None:
    said: list[str] = []

    provision_report(
        LabApi().client(), RawStore(tmp_path), CODE, fight_ids=(22,), sleep=nothing,
        say=said.append,
    )

    assert not [line for line in said if "again" in line]


def test_a_pull_that_moved_leaves_its_neighbour_s_answers_alone(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    provision_report(LabApi(ends={22: 200_000}).client(), store, CODE, sleep=nothing)
    api = LabApi()

    provision_report(api.client(), store, CODE, sleep=nothing)

    assert {variables.get("fightId") for _, variables in api.calls} == {None, 22}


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


def test_a_passing_server_error_does_not_stop_the_night(tmp_path: Path) -> None:
    """The client asks again by itself: the pull it struck is whole, and so is the one after."""
    api = LabApi(outages={("Casts", 22): 1, ("AuraTable", 22): 2})
    store = RawStore(tmp_path / "raw")
    client_waits: list[float] = []

    outcome = provision_report(api.client(client_waits), store, CODE, sleep=nothing)

    assert outcome.pulls == (22, 30)
    assert client_waits == [30.0, 30.0, 60.0]
    assert load(tmp_path, store).loaded == (22, 30)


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
    assert {path.stem for path in pull.glob("*.json")} == PULL_STREAMS
    assert {path.name for path in pull.glob("*.gz")} == COMPRESSED_STREAMS - {"AuraTable.json.gz"}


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


@pytest.mark.parametrize(
    ("operation", "fight_id", "file"),
    [
        ("Casts", 22, "Casts.json.gz"),
        ("DamageDonePlaces", 22, "DamageDonePlaces.json.gz"),
        ("Healing", 22, "Healing.json.gz"),
        ("PlayerDebuffs", ULATEK, "PlayerDebuffs.json"),
        ("EnemyDebuffs", 22, "EnemyDebuffs.json.gz"),
        ("PlayerBuffs", 22, "PlayerBuffs.json.gz"),
        ("EnemyCastPositions", 22, "EnemyCastPositions.json"),
    ],
    ids=[
        "a core stream", "a compressed stream", "the healing before a death", "a mechanic's",
        "the debuffs on enemies", "the buffs", "the places of enemy casters",
    ],
)
def test_a_malformed_events_page_is_never_stored_so_the_next_run_heals_the_pull(
    tmp_path: Path, operation: str, fight_id: int, file: str
) -> None:
    """Stored, the page would be read from disk before the network by every later run: the
    pull would fail for ever, and the pulls after it would never be fetched."""
    api = LabApi(malformed={(operation, fight_id): 1}, ulatek_difficulty=5)
    store = RawStore(tmp_path / "raw")

    with pytest.raises(WclError) as refused:
        provision_report(api.client(), store, CODE, sleep=nothing)

    pull = tmp_path / "raw" / "ours" / CODE / str(fight_id)
    assert not (pull / file).exists()
    assert (pull / "Talents.json").exists()
    assert operation in str(refused.value)
    assert "events.data" in str(refused.value)
    assert "was not stored" in str(refused.value)

    outcome = provision_report(api.client(), store, CODE, sleep=nothing)

    assert outcome.pulls == (22, ULATEK)
    assert load(tmp_path, store).loaded == (22, ULATEK)


def test_players_details_that_name_nobody_are_never_stored(tmp_path: Path) -> None:
    """Stored, they would be read as a pull whose talents the log does not give, for ever."""
    api = LabApi(malformed={("PlayerDetails", 22): 1})
    store = RawStore(tmp_path / "raw")
    pull = tmp_path / "raw" / "ours" / CODE / "22"

    with pytest.raises(WclError, match="PlayerDetails .* was not stored"):
        provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=nothing)
    assert not list(pull.glob("PlayerDetails.json*"))

    provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=nothing)
    assert (pull / "PlayerDetails.json.gz").exists()


@pytest.mark.parametrize("operation", ["Fights", "Abilities", "Actors"])
def test_a_malformed_answer_for_our_report_leaves_the_sound_one_on_disk(
    tmp_path: Path, operation: str
) -> None:
    """Our report's own answers are read afresh on every run, and each replaces the last."""
    store = provisioned(tmp_path / "raw")
    file = tmp_path / "raw" / "ours" / CODE / f"{operation}.json"
    sound = file.read_bytes()
    api = LabApi(malformed={(operation, 0): 1})

    with pytest.raises(WclError, match=f"{operation} .* was not stored"):
        provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=nothing)

    assert file.read_bytes() == sound
    assert load(tmp_path, store).loaded == (22,)


@pytest.mark.parametrize("operation", ["Fights", "Abilities", "Actors"])
def test_a_malformed_answer_for_another_guild_s_report_is_asked_for_again(
    tmp_path: Path, operation: str
) -> None:
    """A reference kill's report is read once: a malformed answer stored would stay."""
    api = LabApi(malformed={(operation, 0): 1})
    store = RawStore(tmp_path / "raw")

    with pytest.raises(WclError, match=f"{operation} .* was not stored"):
        provision_report(
            api.client(), store, CODE, fight_ids=(22,), side="others", sleep=nothing
        )
    assert not (tmp_path / "raw" / "others" / CODE / f"{operation}.json").exists()

    outcome = provision_report(
        api.client(), store, CODE, fight_ids=(22,), side="others", sleep=nothing
    )

    assert outcome.pulls == (22,)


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
    assert ("DamageDonePlaces", window) in api.calls
    assert ("EnemyDeaths", window) in api.calls
    # Read once per run, beside the fights: the pull's own request is served from disk.
    assert [variables for name, variables in api.calls if name == "Actors"] == [{"code": CODE}]


@pytest.mark.parametrize(
    "lost",
    ["Actors.json", "30/DamageDonePlaces.json.gz", "30/EnemyDeaths.json"],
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


def test_a_pull_of_ours_asks_for_exactly_what_it_asked_for_before_references() -> None:
    asked: list[tuple[str, dict[str, Any]]] = []

    pull = fetch_pull(LabApi().source(asked), CODE, 22, rules=load_boss_rules())

    assert asked == OUR_PULL
    assert pull.profile is OURS
    assert PROFILES["ours"] is OURS


def test_a_reference_pull_asks_for_no_aura_healing_ranking_talent_or_damage_graph() -> None:
    asked: list[tuple[str, dict[str, Any]]] = []

    pull = fetch_pull(LabApi().source(asked), CODE, 22, REFERENCE, rules=load_boss_rules())

    assert [operation_name(query) for query, _ in asked] == [
        "Fights", "Abilities", "Casts", "Deaths", "EnemyCasts", "Interrupts", "DamageTaken",
        "Resurrects", "Fights", "Actors", "Casts", "EnemyCasts", "Deaths", "Interrupts",
        "Resurrects", "DamageTakenPositions", "EnemyDeaths", "DamageDonePlaces", "EnemyDebuffs",
        "PlayerBuffs", "EnemyCastPositions", "EnemyBuffs", "PlayerDetails",
    ]
    assert pull.auras == {}
    assert pull.events[HEALING_QUERY] == []
    assert pull.loaded.healing == () and pull.loaded.damage_done == ()
    assert pull.profile is REFERENCE
    assert PROFILES["others"] is REFERENCE


def test_a_reference_kill_is_stored_with_the_lean_streams_alone(tmp_path: Path) -> None:
    store = RawStore(tmp_path)

    provision_report(
        LabApi().client(), store, CODE, fight_ids=(22,), side="others", sleep=nothing
    )

    pull = tmp_path / "others" / CODE / "22"
    assert {path.stem for path in pull.glob("*.json")} == REFERENCE_STREAMS
    assert {path.name for path in pull.glob("*.gz")} == REFERENCE_COMPRESSED
    assert {path.stem for path in (tmp_path / "others" / CODE).glob("*.json")} == {
        "Fights", "Abilities", "Actors",
    }
    assert not (tmp_path / "ours").exists()


def test_a_reference_kill_already_on_disk_costs_no_request_at_all(tmp_path: Path) -> None:
    """A logged kill does not change, so its report's fight list, abilities and actors are
    read once, unlike ours, which are read afresh on every run."""
    api = LabApi()
    store = RawStore(tmp_path)
    provision_report(api.client(), store, CODE, fight_ids=(22,), side="others", sleep=nothing)
    api.calls.clear()

    outcome = provision_report(
        api.client(), store, CODE, fight_ids=(22,), side="others", sleep=nothing
    )

    assert api.operations() == []
    assert outcome.pulls == (22,)
    assert outcome.fetched == 0


ULATEK_WINDOW: dict[str, Any] = {
    "code": CODE, "fightId": ULATEK, "startTime": 400_000.0, "endTime": 700_000.0
}

EGG_FILTER = "ability.id in (1307612, 1301268, 1307635, 1292403, 1297338)"
"""The shipped table's filter, spelled out: the shell, the hatching, contact, the wave and
the venom."""

SHELL: dict[str, Any] = {
    "timestamp": 410_000, "type": "applydebuff", "sourceID": 701, "targetID": 11,
    "abilityGameID": 1307612, "fight": ULATEK,
}


def asked_by_the_mechanics(asked: list[tuple[str, dict[str, Any]]]) -> list[dict[str, Any]]:
    """The requests for players' debuffs, those of the cheat deaths left out: the base's own,
    asked for every pull of ours whatever its boss."""
    cheats = debuff_filter(load_cheat_deaths())
    return [
        variables for query, variables in asked
        if query == PLAYER_DEBUFFS_QUERY and variables["filter"] != cheats
    ]


def test_our_pull_asks_for_what_its_boss_s_mechanic_wants_once_and_keeps_the_answer() -> None:
    asked: list[tuple[str, dict[str, Any]]] = []
    api = LabApi(debuffs=[SHELL], ulatek_difficulty=5)

    pull = fetch_pull(api.source(asked), CODE, ULATEK, rules=load_boss_rules())

    assert asked_by_the_mechanics(asked) == [{**ULATEK_WINDOW, "filter": EGG_FILTER}]
    assert pull.answers == {"eggs": {"debuffs": [SHELL]}}
    assert pull.unanswered == {}


def test_our_pull_at_a_difficulty_the_table_does_not_list_asks_for_no_debuff() -> None:
    """The fixture's Ula'tek pull as it is, Heroic, on a boss whose eggs are Mythic."""
    asked: list[tuple[str, dict[str, Any]]] = []

    pull = fetch_pull(
        LabApi(debuffs=[SHELL]).source(asked), CODE, ULATEK, rules=load_boss_rules()
    )

    assert asked_by_the_mechanics(asked) == []
    assert pull.answers == {}


def test_a_pull_without_a_boss_file_and_a_kill_of_another_guild_ask_no_mechanic() -> None:
    asked: list[tuple[str, dict[str, Any]]] = []
    api = LabApi(debuffs=[SHELL], ulatek_difficulty=5)

    unnamed = fetch_pull(api.source(asked), CODE, ULATEK, rules=NO_BOSS_RULES)
    other = fetch_pull(api.source(asked), CODE, ULATEK, REFERENCE, rules=load_boss_rules())

    assert asked_by_the_mechanics(asked) == []
    assert (unnamed.answers, unnamed.unanswered) == ({}, {})
    assert (other.answers, other.unanswered) == ({}, {})


def test_a_refused_answer_to_a_mechanic_is_not_a_missing_one() -> None:
    """Only the raw store says it lacks an answer. Whatever else goes wrong with a mechanic's
    request stops the pull, as it does for every other request."""
    source = LabApi(ulatek_difficulty=5).source([])

    def refuses_debuffs(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        if query == PLAYER_DEBUFFS_QUERY:
            raise IngestError("no events")
        return source(query, variables)

    with pytest.raises(IngestError, match="no events"):
        fetch_pull(refuses_debuffs, CODE, ULATEK, rules=load_boss_rules())


def test_the_debuffs_are_stored_for_our_pull_and_not_for_another_guild_s(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)

    provision_report(
        LabApi(ulatek_difficulty=5).client(), store, CODE, fight_ids=(ULATEK,), sleep=nothing
    )
    provision_report(
        LabApi(ulatek_difficulty=5).client(), store, CODE, fight_ids=(ULATEK,), side="others",
        sleep=nothing,
    )

    assert (tmp_path / "ours" / CODE / "30" / "PlayerDebuffs.json").is_file()
    assert not (tmp_path / "others" / CODE / "30" / "PlayerDebuffs.json").exists()


def test_a_broken_boss_file_refuses_our_night_before_anything_is_fetched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_boss_files(monkeypatch, tmp_path / "bosses", broken="encounter_id = 3492\n[eggs]\n")
    api = LabApi()

    with pytest.raises(BossDataError, match="has no verified"):
        provision_report(api.client(), RawStore(tmp_path / "raw"), CODE, sleep=nothing)

    assert api.calls == []


def test_a_pull_provisioned_before_a_mechanic_is_loaded_without_it_until_provisioned_again(
    tmp_path: Path,
) -> None:
    """Design section 5.1: a pull of ours provisioned before its boss's mechanic existed lacks
    that mechanic's answer. It is loaded, and named as not read for it; the next provision
    fetches that answer and nothing else of the pull. One file holds it and the debuffs of the
    cheat deaths, so the test that drops the file drops both."""
    store = RawStore(tmp_path / "raw")
    provision_report(
        LabApi(ulatek_difficulty=5).client(), store, CODE, fight_ids=(22, ULATEK), sleep=nothing
    )
    (tmp_path / "raw" / "ours" / CODE / "30" / "PlayerDebuffs.json").unlink()

    summary = load(tmp_path, store)

    assert summary.loaded == (22, ULATEK)
    assert summary.incomplete == ()
    [unread] = summary.unread
    assert (unread.fight_id, unread.mechanic) == (ULATEK, "eggs")
    assert "PlayerDebuffs" in unread.reason
    assert "wowperf lab provision" in unread.reason

    api = LabApi(ulatek_difficulty=5)
    provision_report(api.client(), store, CODE, fight_ids=(22, ULATEK), sleep=nothing)

    assert api.operations() == [
        "Fights", "Abilities", "Actors", "PlayerDebuffs", "PlayerDebuffs",
    ]
    assert load(tmp_path, store).unread == ()


@pytest.mark.parametrize("profile", [OURS, REFERENCE], ids=["ours", "another guild's"])
def test_a_pull_keeps_its_debuffs_on_enemies_and_its_buffs_by_query_on_either_side(
    profile: Any,
) -> None:
    pull = fetch_pull(LabApi().source([]), CODE, 22, profile, rules=load_boss_rules())

    assert pull.upkeep == {
        ENEMY_DEBUFFS_QUERY: enemy_debuff_rows(1_000),
        PLAYER_BUFFS_QUERY: buff_rows(1_000),
    }


@pytest.mark.parametrize(
    "lost",
    [UPKEEP_FILES[:1], UPKEEP_FILES[1:], UPKEEP_FILES],
    ids=["no debuffs on enemies", "no buffs", "neither"],
)
@pytest.mark.parametrize("side", ["ours", "others"])
def test_a_store_lacking_either_stream_replays_the_pull_whole_and_holding_neither(
    tmp_path: Path, side: Any, lost: tuple[str, ...]
) -> None:
    """A pull fetched before the lab asked for the two streams is whole without them (design
    `2026-12-25-lab-player-page-design.md` section 7.3). One stream alone is of no use: the
    tallies' row would say the pull was read."""
    store = RawStore(tmp_path)
    provision_report(
        LabApi().client(), store, CODE, fight_ids=(22,), side=side, sleep=nothing
    )
    source = ReplaySource(store, side)
    whole = fetch_pull(source, CODE, 22, PROFILES[side], rules=load_boss_rules())
    for name in lost:
        (tmp_path / side / CODE / "22" / name).unlink()

    pull = fetch_pull(source, CODE, 22, PROFILES[side], rules=load_boss_rules())

    assert whole.upkeep is not None and set(whole.upkeep) == {
        ENEMY_DEBUFFS_QUERY, PLAYER_BUFFS_QUERY,
    }
    assert pull.upkeep is None
    # The cheat deaths are read from the buffs too, so they go with them.
    assert pull.cheat_deaths is None
    assert pull._replace(upkeep=whole.upkeep, cheat_deaths=whole.cheat_deaths) == whole


def test_a_stream_whose_later_page_the_store_lacks_is_not_held() -> None:
    """A fetch stopped between two pages leaves the first on disk. Read as the whole stream,
    it would close every band at the pull's end that the missing pages close earlier."""
    answers = LabApi().source([])

    def one_page_short(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        if query != PLAYER_BUFFS_QUERY:
            return answers(query, variables)
        if variables["startTime"] != WINDOW["startTime"]:
            raise NotInRawStore("the second page is not in the raw store")
        payload = answers(query, variables)
        payload["reportData"]["report"]["events"]["nextPageTimestamp"] = 9_000
        return payload

    pull = fetch_pull(one_page_short, CODE, 22, rules=load_boss_rules())

    assert pull.upkeep is None


@pytest.mark.parametrize(
    "query",
    [ENEMY_DEBUFFS_QUERY, PLAYER_BUFFS_QUERY, ENEMY_CAST_POSITIONS_QUERY],
    ids=["the debuffs on enemies", "the buffs", "the places of enemy casters"],
)
def test_a_refused_answer_to_an_optional_stream_is_not_a_missing_one(query: str) -> None:
    """Only the raw store says it lacks an answer. Whatever else goes wrong stops the pull,
    as it does for every other request: a quota refusal swallowed here would leave every
    pull of a night without its bands or its places, and the run would call it done."""
    source = LabApi().source([])

    def refuses(asked: str, variables: dict[str, Any]) -> dict[str, Any]:
        if asked == query:
            raise IngestError("no events")
        return source(asked, variables)

    with pytest.raises(IngestError, match="no events"):
        fetch_pull(refuses, CODE, 22, rules=load_boss_rules())


@pytest.mark.parametrize("side", ["ours", "others"])
def test_a_pull_still_kept_as_plain_json_costs_nothing_and_loads_the_same_rows(
    tmp_path: Path, side: Side
) -> None:
    """A store filled before most streams were compressed: a stream looked for under its
    compressed name alone would be fetched again, and paid for again."""
    store = RawStore(tmp_path / "raw")
    provision_report(LabApi().client(), store, CODE, fight_ids=(22,), side=side, sleep=nothing)
    pull = store.directory(side, CODE, 22)
    compressed_rows = every_row(tmp_path / "compressed.duckdb", store, side)
    for path in list(pull.glob("*.gz")):
        uncompressed(path)
    api = LabApi()

    provision_report(api.client(), store, CODE, fight_ids=(22,), side=side, sleep=nothing)

    assert api.operations() == (["Fights", "Abilities", "Actors"] if side == "ours" else [])
    assert list(pull.glob("*.gz")) == []
    assert every_row(tmp_path / "plain.duckdb", store, side) == compressed_rows


def every_row(database: Path, store: RawStore, side: Side) -> dict[str, list[tuple[Any, ...]]]:
    """Every row of every table of a database loaded from this store, in a stable order."""
    con = connect(database)
    try:
        assert load_report(con, store, side, CODE).loaded == (22,)
        tables = [name for (name,) in con.execute(
            "SELECT table_name FROM duckdb_tables() ORDER BY table_name"
        ).fetchall()]
        return {name: con.execute(f"SELECT * FROM {name} ORDER BY ALL").fetchall()
                for name in tables}
    finally:
        con.close()


def test_a_pull_of_ours_fetched_before_the_two_streams_is_given_them_alone(
    tmp_path: Path,
) -> None:
    """What `lab provision <report>` fetches of a night already on disk: the report's own
    answers, read afresh as ever, and each pull's two streams."""
    store = RawStore(tmp_path / "raw")
    provision_report(LabApi().client(), store, CODE, fight_ids=(22,), sleep=nothing)
    for name in UPKEEP_FILES:
        (tmp_path / "raw" / "ours" / CODE / "22" / name).unlink()
    api = LabApi()

    outcome = provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=nothing)

    assert api.operations() == ["Fights", "Abilities", "Actors", "EnemyDebuffs", "PlayerBuffs"]
    assert outcome.fetched == 5
    assert {path.name for path in (tmp_path / "raw" / "ours" / CODE / "22").glob("*.gz")} == (
        COMPRESSED_STREAMS
    )


def test_a_reference_kill_fetched_before_the_two_streams_is_given_them_alone(
    tmp_path: Path,
) -> None:
    """What `lab references <encounter>` fetches of a kill already on disk that it draws
    again: the two streams, and nothing of the kill's report."""
    store = RawStore(tmp_path)
    provision_report(
        LabApi().client(), store, CODE, fight_ids=(22,), side="others", sleep=nothing
    )
    for name in UPKEEP_FILES:
        (tmp_path / "others" / CODE / "22" / name).unlink()
    api = LabApi()

    outcome = provision_report(
        api.client(), store, CODE, fight_ids=(22,), side="others", sleep=nothing
    )

    assert api.operations() == ["EnemyDebuffs", "PlayerBuffs"]
    assert outcome.fetched == 2


@pytest.mark.parametrize("profile", [OURS, REFERENCE], ids=["ours", "another guild's"])
def test_a_pull_holds_its_enemy_casts_with_the_flag_as_they_were_answered(
    profile: PullProfile,
) -> None:
    pull = fetch_pull(LabApi().source([]), CODE, 22, profile, rules=load_boss_rules())

    assert pull.enemy_places == enemy_place_rows(int(WINDOW["startTime"]))


def lacking(*queries: str) -> Execute:
    """The fixture as a raw store that holds every answer but those to these queries."""
    answers = LabApi().source([])

    def replay(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        if query in queries:
            raise NotInRawStore("never asked for")
        return answers(query, variables)

    return replay


def test_a_pull_lacking_its_enemies_places_is_whole_and_keeps_its_buffs_and_debuffs() -> None:
    pull = fetch_pull(lacking(ENEMY_CAST_POSITIONS_QUERY), CODE, 22, rules=load_boss_rules())

    assert pull.enemy_places is None
    assert pull.upkeep is not None and all(pull.upkeep.values())
    assert pull.events[ENEMY_CASTS_QUERY]


def test_a_pull_lacking_its_buffs_keeps_its_enemies_places() -> None:
    pull = fetch_pull(lacking(PLAYER_BUFFS_QUERY), CODE, 22, rules=load_boss_rules())

    assert pull.upkeep is None
    assert pull.enemy_places


def test_a_pull_holding_a_part_of_its_enemies_places_holds_none() -> None:
    """A fetch stopped partway leaves the first page alone: read, it would show a fight whose
    enemies stop casting."""
    answers = LabApi().source([])

    def one_page_short(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        if query != ENEMY_CAST_POSITIONS_QUERY:
            return answers(query, variables)
        if variables["startTime"] != WINDOW["startTime"]:
            raise NotInRawStore("the second page is not in the raw store")
        payload = answers(query, variables)
        payload["reportData"]["report"]["events"]["nextPageTimestamp"] = 9_000
        return payload

    pull = fetch_pull(one_page_short, CODE, 22, rules=load_boss_rules())

    assert pull.enemy_places is None


@pytest.mark.parametrize(
    ("side", "asked"),
    [
        ("ours", ["Fights", "Abilities", "Actors", "EnemyCastPositions"]),
        ("others", ["EnemyCastPositions"]),
    ],
    ids=["ours", "another guild's"],
)
def test_a_pull_fetched_before_its_enemies_places_were_asked_for_is_given_them_alone(
    tmp_path: Path, side: Side, asked: list[str]
) -> None:
    """One request for each pull already on disk, beside what a night of ours reads afresh."""
    store = RawStore(tmp_path)
    provision_report(
        LabApi().client(), store, CODE, fight_ids=(22,), side=side, sleep=nothing
    )
    (tmp_path / side / CODE / "22" / "EnemyCastPositions.json").unlink()
    api = LabApi()

    outcome = provision_report(
        api.client(), store, CODE, fight_ids=(22,), side=side, sleep=nothing
    )

    assert api.operations() == asked
    assert outcome.fetched == len(asked)
    assert (tmp_path / side / CODE / "22" / "EnemyCastPositions.json").exists()

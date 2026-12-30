# ABOUTME: Tests of the players' details in the base: their talents, their ratings, on both sides.
# ABOUTME: A pull whose answer the raw store lacks loads whole, says nothing of them, and is named.

from pathlib import Path
from typing import Any

import pytest

from tests.lab.fixture import CODE, LabApi, player_details, provisioned
from tests.lab.test_cheat_deaths import ask, load, nothing
from wowperf.adapters.wcl.queries import PLAYER_DETAILS_QUERY
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.provision import PROFILES, fetch_pull, provision_report
from wowperf.lab.raw_store import RawStore, Side
from wowperf.lab.store import DETAIL_TABLES, LoadSummary, pull_tables
from wowperf.storage.files import NotInRawStore

DETAILS_FILE = "PlayerDetails.json.gz"


def ratings(crit: int, haste: int, mastery: int, versatility: int) -> dict[str, Any]:
    """A stat block as the API spells it, no rating of which moved."""
    named = {"Crit": crit, "Haste": haste, "Mastery": mastery, "Versatility": versatility,
             "Stamina": 9}
    return {name: {"min": value, "max": value} for name, value in named.items()}


@pytest.mark.parametrize("side", ["ours", "others"])
def test_a_pull_is_asked_for_its_players_details_on_either_side(side: Side) -> None:
    asked: list[tuple[str, dict[str, Any]]] = []
    api = LabApi(talents={11: (96264,)})

    pull = fetch_pull(api.source(asked), CODE, 22, PROFILES[side], rules=load_boss_rules())

    assert pull.details == player_details({11: (96264,)})
    assert [each for each in asked if each[0] == PLAYER_DETAILS_QUERY] == [
        (PLAYER_DETAILS_QUERY, {"code": CODE, "fightId": 22})
    ]


@pytest.mark.parametrize("side", ["ours", "others"])
def test_a_pull_lacking_them_is_whole_without(side: Side) -> None:
    answers = LabApi().source([])

    def replay(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        if query == PLAYER_DETAILS_QUERY:
            raise NotInRawStore("never asked for")
        return answers(query, variables)

    pull = fetch_pull(replay, CODE, 22, PROFILES[side], rules=load_boss_rules())

    assert pull.details is None
    assert pull.upkeep is not None and pull.enemy_places


def test_the_three_tables_belong_to_a_pull() -> None:
    assert set(DETAIL_TABLES) <= set(pull_tables())


@pytest.mark.parametrize("side", ["ours", "others"])
def test_talents_and_ratings_are_kept_and_the_pull_is_said_read(tmp_path: Path, side: Side) -> None:
    moved = ratings(1, 2, 3, 4) | {"Haste": {"min": 2, "max": 5}}
    api = LabApi(
        talents={11: (96264, 96184), 12: (1,)},
        stats={11: ratings(700, 800, 900, 100), 12: moved},
    )

    summary = load(tmp_path, provisioned(tmp_path / "raw", api=api, side=side), side)

    database = tmp_path / "lab.duckdb"
    assert summary.without_details == ()
    assert ask(database, "SELECT * FROM player_talents ORDER BY ALL") == [
        (CODE, 22, 11, 96184, 96189, 1), (CODE, 22, 11, 96264, 96269, 1), (CODE, 22, 12, 1, 6, 1),
    ]
    # A rating that moved during the pull has no one value, so its player has no row.
    assert ask(database, "SELECT * FROM player_stats") == [(CODE, 22, 11, 700, 800, 900, 100)]
    assert ask(database, "SELECT * FROM detail_pulls") == [(CODE, 22)]


def test_a_kill_fetched_before_is_whole_without_them_named_and_then_given_them_alone(
    tmp_path: Path,
) -> None:
    store = provisioned(tmp_path / "raw", side="others")
    (tmp_path / "raw" / "others" / CODE / "22" / DETAILS_FILE).unlink()

    summary = load(tmp_path, store, "others")

    assert summary == LoadSummary(loaded=(22,), incomplete=(), without_details=(22,))
    for table in DETAIL_TABLES:
        assert ask(tmp_path / "lab.duckdb", f"SELECT * FROM {table}") == []

    api = LabApi()
    provision_report(api.client(), RawStore(tmp_path / "raw"), CODE, fight_ids=(22,),
                     side="others", sleep=nothing)

    assert api.operations() == ["PlayerDetails"]
    assert load(tmp_path, store, "others").without_details == ()
    assert ask(tmp_path / "lab.duckdb", "SELECT * FROM detail_pulls") == [(CODE, 22)]

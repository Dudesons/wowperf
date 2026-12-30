# ABOUTME: Fetching keys into the raw store: whole, once, again when a log grew, or under a ceiling.
# ABOUTME: Over the fixture's API, through the project's own client.

from datetime import datetime
from pathlib import Path

import pytest

from tests.keys.fixture import CODE, FIRST, SECOND, WHEN, KeysApi, files_under, no_wait
from wowperf.adapters.wcl.queries import AURA_TABLE_QUERY, DEATHS_QUERY, FIGHTS_QUERY
from wowperf.keys import streams
from wowperf.keys.fetch import KEY_POINTS, Fetched, fetch_keys
from wowperf.keys.people import KeyId
from wowperf.keys.streams import read_key
from wowperf.storage.budget import Capped, Client
from wowperf.storage.files import RawFiles, Replay

ONE, TWO = KeyId(CODE, FIRST), KeyId(CODE, SECOND)


def fetch(client: Client, files: RawFiles, *keys: KeyId) -> Fetched:
    return fetch_keys(client, files, keys, sleep=no_wait, now=lambda: WHEN)


def test_a_fetched_key_is_read_back_whole_without_the_network(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)

    fetched = fetch(api.client(), files, ONE)

    assert fetched == Fetched((ONE,), (), ())
    assert read_key(Replay(files), CODE, FIRST).lacking == ()
    assert files.fight_ids(CODE) == (FIRST,)


def test_every_stream_is_compressed_and_the_game_s_own_sits_at_the_root(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)

    fetch(api.client(), files, ONE)

    kept = [path for path in (tmp_path / "raw").rglob("*") if path.is_file()]
    assert {path.suffix for path in kept} == {".gz"}
    assert (tmp_path / "raw" / "Affixes.json.gz").is_file()


def test_a_key_already_here_asks_for_nothing(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    fetch(api.client(), files, ONE, TWO)
    api.asked.clear()

    fetched = fetch(api.client(), files, ONE, TWO)

    assert fetched.here == (ONE, TWO)
    assert api.asked == []


def test_a_stream_missing_from_a_key_is_the_only_one_asked_for(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    fetch(api.client(), files, ONE)
    (files.directory(CODE, FIRST) / "DamageByAbility.json.gz").unlink()
    api.asked.clear()

    fetch(api.client(), files, ONE)

    assert api.asked == [("DamageByAbility", FIRST)]


def test_the_fight_list_is_asked_for_again_while_the_report_can_grow(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    api.started = int(WHEN.timestamp() * 1000) - 10_000_000
    fetch(api.client(), files, ONE)
    api.asked.clear()

    fetch(api.client(), files, ONE)

    assert api.asked == [("Fights", 0)]


def test_a_list_that_changed_has_the_names_and_the_actors_asked_for_again(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    api.started = int(WHEN.timestamp() * 1000) - 10_000_000
    second = api.fights.pop()
    fetch(api.client(), files, ONE)
    api.fights.append(second)
    api.asked.clear()

    fetch(api.client(), files, ONE)

    assert api.asked == [("Fights", 0), ("Abilities", 0), ("Actors", 0)]


def test_a_key_whose_bounds_moved_is_fetched_whole_again_whoever_it_is_for(
    tmp_path: Path,
) -> None:
    """Only the second key is asked for: the first, on disk for somebody else, moved."""
    api, files = KeysApi(), files_under(tmp_path)
    api.started = int(WHEN.timestamp() * 1000) - 10_000_000
    fetch(api.client(), files, ONE)
    api.fights[0]["endTime"] += 60_000
    said: list[str] = []

    fetched = fetch_keys(
        api.client(), files, [TWO], sleep=no_wait, say=said.append, now=lambda: WHEN
    )

    assert fetched.here == (TWO, ONE)
    assert files.window(CODE, FIRST) == (0.0, 1_980_000.0)
    assert any("before its log ended" in one for one in said)
    assert read_key(Replay(files), CODE, FIRST).lacking == ()


def test_a_key_that_fails_is_named_and_the_next_one_is_fetched(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    api.outages[("Deaths", FIRST)] = 1

    fetched = fetch(api.client(), files, ONE, TWO)

    assert fetched.here == (TWO,)
    assert fetched.failed == ((ONE, "the query failed"),)
    api.asked.clear()
    assert fetch(api.client(), files, ONE).here == (ONE,)
    assert ("Casts", FIRST) in api.asked


@pytest.mark.parametrize("name", ["AuraTable", "DamageByAbility"])
def test_a_table_that_comes_back_null_is_not_stored(tmp_path: Path, name: str) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    api.null = {name}

    fetched = fetch(api.client(), files, ONE)

    assert [key for key, _ in fetched.failed] == [ONE]
    api.null = set()
    assert fetch(api.client(), files, ONE).here == (ONE,)


def test_a_report_that_is_gone_keeps_what_was_stored_of_it(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    api.started = int(WHEN.timestamp() * 1000) - 10_000_000
    fetch(api.client(), files, ONE)
    api.gone = True

    fetched = fetch(api.client(), files, ONE)

    assert [key for key, _ in fetched.failed] == [ONE]
    assert files.lookup(FIGHTS_QUERY, {"code": CODE}) is not None
    assert read_key(Replay(files), CODE, FIRST).lacking == ()


def test_under_a_ceiling_a_key_that_does_not_fit_is_left_and_one_here_is_not(
    tmp_path: Path,
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    fetch(api.client(), files, TWO)
    client = api.client()
    client.rate_limit()

    fetched = fetch(Capped(client, KEY_POINTS), files, ONE, TWO)

    assert fetched == Fetched((TWO,), (ONE,), ())


def test_a_new_text_of_a_query_replaces_the_answers_only_once_all_are_in_hand(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The aura tables, one a player, are kept under an older text; the second one fails."""
    api, files = KeysApi(), files_under(tmp_path)
    fetch(api.client(), files, ONE)
    old = AURA_TABLE_QUERY
    monkeypatch.setattr(streams, "AURA_TABLE_QUERY", old + "\n# another text\n")
    answered = api.answer
    given: list[str] = []

    def one_only(name: str, variables: dict[str, object]) -> dict[str, object]:
        given.append(name)
        if given.count("AuraTable") == 2:
            return {"reportData": {"report": None}}
        return answered(name, variables)

    monkeypatch.setattr(api, "answer", one_only)
    failed = fetch(api.client(), files, ONE)

    held = files.entries(CODE, FIRST, "AuraTable")
    assert [key for key, _ in failed.failed] == [ONE]
    assert held is not None and [one.query for one in held] == [old, old]
    assert fetch(api.client(), files, ONE).here == (ONE,)
    held = files.entries(CODE, FIRST, "AuraTable")
    assert held is not None and {one.query for one in held} == {old + "\n# another text\n"}


def test_an_answer_says_when_it_was_fetched(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)

    fetch(api.client(), files, ONE)

    held = files.entries(CODE, FIRST, "Deaths")
    assert held is not None and held[0].query == DEATHS_QUERY
    assert datetime.fromisoformat(held[0].fetched_at) == WHEN

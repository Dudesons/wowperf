# ABOUTME: Fetching keys into the raw store: whole, once, again when a log grew, or under a ceiling.
# ABOUTME: Over the fixture's API, through the project's own client.

import copy
from datetime import datetime
from pathlib import Path

import httpx
import pytest

from tests.keys.fixture import CODE, FIRST, SECOND, WHEN, KeysApi, files_under, no_wait
from wowperf.adapters.wcl.client import RateLimitExceeded
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.ingest import IngestError
from wowperf.adapters.wcl.queries import (
    AURA_TABLE_QUERY,
    DEATHS_QUERY,
    FIGHTS_QUERY,
    RESURRECTS_QUERY,
)
from wowperf.keys import streams
from wowperf.keys.fetch import Fetched, fetch_keys
from wowperf.keys.people import KeyId
from wowperf.keys.streams import KEY_POINTS, read_key
from wowperf.storage.budget import Capped, Client
from wowperf.storage.files import RawEntry, RawFiles, Replay

ONE, TWO = KeyId(CODE, FIRST), KeyId(CODE, SECOND)

STREAMS = (
    "Resurrects", "Talents", "PlayerDetails", "Deaths", "EnemyCasts", "Interrupts", "Casts",
    "EnemyDeaths", "DamageTaken", "DamageDoneGraph", "Healing", "AuraTable", "AuraTable",
    "EnemyDebuffs", "DamageByAbility",
)
"""What a key is asked for by its own id, in order: the stream that says its window first."""
FROM_DEATHS = STREAMS[STREAMS.index("Deaths"):]


def names(api: KeysApi) -> list[str]:
    return [name for name, _ in api.asked]


def growing(api: KeysApi) -> None:
    """A report young enough for its fight list to be asked for again."""
    api.started = int(WHEN.timestamp() * 1000) - 10_000_000


def answering(
    monkeypatch: pytest.MonkeyPatch, api: KeysApi, name: str, instead: object, times: int = 99
) -> None:
    """Answer `name` otherwise, `times` times: with this `data` block, or by raising it."""
    answered = api.answer
    given: list[str] = []

    def answer(asked: str, variables: dict[str, object]) -> dict[str, object]:
        if asked == name and len(given) < times:
            given.append(asked)
            if isinstance(instead, Exception):
                raise instead
            return instead  # type: ignore[return-value]
        return answered(asked, variables)

    monkeypatch.setattr(api, "answer", answer)


def said_by(client: Client, files: RawFiles, *keys: KeyId) -> tuple[Fetched, list[str]]:
    said: list[str] = []
    fetched = fetch_keys(
        client, files, keys, sleep=no_wait, say=said.append, now=lambda: WHEN
    )
    return fetched, said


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


def test_a_malformed_answer_fails_its_key_by_name_and_the_next_is_fetched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    entries = [{"guid": 100, "name": "Arcane Blast", "total": 900}]
    answering(
        monkeypatch, api, "DamageByAbility",
        {"reportData": {"report": {"byAbility": {"data": {"entries": entries}}}}}, times=1,
    )

    fetched = fetch(api.client(), files, ONE, TWO)

    assert (fetched.here, fetched.left) == ((TWO,), ())
    ((key, reason),) = fetched.failed
    assert key == ONE and reason.startswith("KeyError: 'sources'")
    assert f"if the answers in {files.directory(CODE, FIRST)} are at fault" in reason


def refusing(*_: object) -> None:
    raise IngestError("no such actor")


@pytest.mark.parametrize("listed_again", [False, True])
def test_a_key_read_from_the_disk_alone_is_not_refused_by_our_reader(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, listed_again: bool
) -> None:
    """A new fight list is no answer of the key's own."""
    api, files = KeysApi(), files_under(tmp_path)
    if listed_again:
        growing(api)
    fetch(api.client(), files, ONE)
    api.asked.clear()
    monkeypatch.setattr("wowperf.keys.fetch.read_key", refusing)

    fetched = fetch(api.client(), files, ONE)

    assert names(api) == (["Fights"] if listed_again else [])
    assert (fetched.failed, fetched.refused) == (((ONE, "no such actor"),), ())


@pytest.mark.parametrize("listed_again", [False, True])
def test_a_fight_list_refuses_a_key_only_where_it_was_asked_for(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, listed_again: bool
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    if listed_again:
        growing(api)
    fetch(api.client(), files, ONE)
    monkeypatch.setattr("wowperf.keys.fetch.select_keystone_fight", refusing)

    fetched = fetch(api.client(), files, ONE)

    assert fetched.failed == ((ONE, "no such actor"),)
    assert fetched.refused == ((ONE,) if listed_again else ())


def test_a_held_fight_list_that_could_not_be_asked_for_again_refuses_no_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    growing(api)
    fetch(api.client(), files, ONE)
    answering(monkeypatch, api, "Fights", WclError("the query failed"))
    monkeypatch.setattr("wowperf.keys.fetch.select_keystone_fight", refusing)

    assert fetch(api.client(), files, ONE).refused == ()


@pytest.mark.parametrize(
    ("error", "refused"),
    [
        (None, True), (WclError("This report has been archived"), True),
        (httpx.ConnectError("the host is unreachable"), False),
    ],
)
def test_a_key_the_held_fight_list_does_not_have_is_refused_unless_the_network_kept_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error: Exception | None, refused: bool
) -> None:
    """Nothing of the key is on disk, so nothing paid for goes with it. A list the network kept
    from being asked for again may lack a key the report has."""
    api, files, absent = KeysApi(), files_under(tmp_path), KeyId(CODE, 77)
    if error is not None:
        growing(api)
    fetch(api.client(), files, ONE)
    api.asked.clear()
    if error is not None:
        answering(monkeypatch, api, "Fights", error)

    fetched = fetch(api.client(), files, absent)

    assert names(api) == ([] if error is None else ["Fights"])
    assert [key for key, _ in fetched.failed] == [absent]
    assert fetched.refused == ((absent,) if refused else ())


def test_a_key_whose_one_missing_stream_comes_back_with_no_report_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    fetch(api.client(), files, ONE)
    (files.directory(CODE, FIRST) / "Casts.json.gz").unlink()
    answering(monkeypatch, api, "Casts", {"reportData": {"report": None}})

    fetched = fetch(api.client(), files, ONE)

    assert [key for key, _ in fetched.failed] == [ONE]
    assert fetched.refused == (ONE,)


def test_a_key_that_fails_with_no_answer_on_disk_names_no_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    listed = copy.deepcopy(api.answer("Fights", {"code": CODE}))
    del listed["reportData"]["report"]["fights"][0]["startTime"]
    answering(monkeypatch, api, "Fights", listed)

    fetched = fetch(api.client(), files, ONE)

    assert fetched.failed == ((ONE, "KeyError: 'startTime'"),)
    assert fetched.refused == ()
    assert "Resurrects" not in names(api)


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
    assert names(api) == list(FROM_DEATHS)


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
    growing(api)
    fetch(api.client(), files, ONE)
    api.gone = True

    fetched, said = said_by(api.client(), files, ONE)

    assert fetched == Fetched((ONE,), (), ())
    assert [one for one in said if "not found" in one and "list held" in one]
    assert files.lookup(FIGHTS_QUERY, {"code": CODE}) is not None
    assert read_key(Replay(files), CODE, FIRST).lacking == ()


def test_a_key_that_lacks_a_stream_of_a_report_that_is_gone_fails_by_name(
    tmp_path: Path,
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    growing(api)
    fetch(api.client(), files, ONE)
    (files.directory(CODE, FIRST) / "DamageByAbility.json.gz").unlink()
    api.gone = True

    fetched = fetch(api.client(), files, ONE)

    assert [key for key, _ in fetched.failed] == [ONE]
    assert fetched.here == ()


def test_a_report_gone_before_it_was_ever_read_is_asked_for_once(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    api.gone = True

    fetched = fetch(api.client(), files, ONE, TWO)

    assert [key for key, _ in fetched.failed] == [ONE, TWO]
    assert names(api) == ["Fights"]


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


@pytest.mark.parametrize(
    "answered", [{"gameData": None}, {"gameData": {"affixes": None}}, {"gameData": {"affixes": []}}]
)
def test_an_affix_table_that_is_no_use_is_asked_for_once_and_not_stored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, answered: dict[str, object]
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    answering(monkeypatch, api, "Affixes", answered, times=1)

    fetched = fetch(api.client(), files, ONE, TWO)

    assert fetched == Fetched((ONE, TWO), (), ())
    assert api.count("Affixes") == 1
    assert not (files.root / "Affixes.json.gz").exists()
    assert read_key(Replay(files), CODE, FIRST).loaded.run.affix_names == ("9", "10")
    api.asked.clear()
    fetch(api.client(), files, ONE, TWO)
    assert names(api) == ["Affixes"]
    named = read_key(Replay(files), CODE, FIRST).loaded.run.affix_names
    assert named == ("Tyrannical", "Fortified")


@pytest.mark.parametrize("seen", [True, False])
def test_the_affixes_query_being_down_fails_no_key(tmp_path: Path, seen: bool) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    if seen:
        fetch(api.client(), files, ONE, TWO)
        (files.root / "Affixes.json.gz").unlink()
        api.asked.clear()
    api.outages[("Affixes", 0)] = 99

    fetched = fetch(api.client(), files, ONE, TWO)

    assert fetched == Fetched((ONE, TWO), (), ())
    assert api.count("Affixes") == 1
    # Whole on disk already, the two keys themselves ask for nothing.
    assert {fight_id for _, fight_id in api.asked} == ({0} if seen else {0, FIRST, SECOND})


def test_a_table_that_lacks_an_id_is_asked_for_once_a_run(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    for one in api.fights:
        one["keystoneAffixes"] = [9, 147]

    fetch(api.client(), files, ONE, TWO)

    assert api.count("Affixes") == 1


def test_a_quota_refusal_at_the_affixes_is_not_passed_over(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    answering(monkeypatch, api, "Affixes", RateLimitExceeded("the budget is spent"))

    with pytest.raises(RateLimitExceeded):
        fetch(api.client(), files, ONE)

    assert "Resurrects" not in names(api)


def test_a_ceiling_spent_at_the_affixes_does_not_leave_out_a_key_already_whole(
    tmp_path: Path,
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    api.fights[0]["keystoneAffixes"] = [9, 147]
    fetch(api.client(), files, ONE)
    api.asked.clear()

    fetched = fetch(Capped(api.client(), 0), files, ONE, TWO)

    assert fetched == Fetched((ONE,), (TWO,), ())
    assert api.asked == []


def reserve_reached(api: KeysApi) -> Client:
    api.spent = 3_000.0
    client = api.client()
    client.rate_limit()
    api.asked.clear()
    return client


def test_a_key_already_whole_never_waits_for_the_reset(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    fetch(api.client(), files, ONE, TWO)

    fetched = fetch(reserve_reached(api), files, ONE, TWO)

    assert fetched.here == (ONE, TWO)
    assert api.asked == []


def test_a_new_key_waits_for_the_reset_before_its_first_stream(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    waits: list[list[str]] = []

    fetch_keys(
        reserve_reached(api), files, [ONE],
        sleep=lambda _: waits.append(names(api)), now=lambda: WHEN,
    )

    assert waits == [["Fights", "Abilities", "Actors", "Affixes"]]


def test_a_new_key_is_asked_for_the_stream_that_says_its_window_first_and_each_once(
    tmp_path: Path,
) -> None:
    api, files = KeysApi(), files_under(tmp_path)

    fetch(api.client(), files, ONE)

    assert names(api) == ["Fights", "Abilities", "Actors", "Affixes", *STREAMS]


def test_a_key_whose_files_say_no_window_is_fetched_whole_and_said_so(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    fetch(api.client(), files, ONE)
    (files.directory(CODE, FIRST) / "Resurrects.json.gz").unlink()
    api.asked.clear()

    fetched, said = said_by(api.client(), files, ONE)

    assert fetched.here == (ONE,)
    assert names(api) == list(STREAMS)
    assert any("without the stream that says when it ended" in one for one in said)
    assert not any("before its log ended" in one for one in said)


def test_each_line_said_of_a_key_names_its_report(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    fetch(api.client(), files, ONE)
    (files.directory(CODE, FIRST) / "Resurrects.json.gz").unlink()

    _, said = said_by(api.client(), files, ONE)

    assert len(said) == 2
    assert all(one.startswith(f"{CODE}/{FIRST}: ") for one in said)


def test_a_first_refusal_for_quota_waits_and_asks_only_for_what_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    answering(monkeypatch, api, "Deaths", RateLimitExceeded("the budget is spent"), times=1)
    waits: list[float] = []

    fetched = fetch_keys(api.client(), files, [ONE], sleep=waits.append, now=lambda: WHEN)

    assert fetched.here == (ONE,)
    assert len(waits) == 1
    assert names(api)[4:] == [*STREAMS[:STREAMS.index("Deaths") + 1], *FROM_DEATHS]


def test_a_second_refusal_for_quota_stops_the_run_with_what_arrived_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    answering(monkeypatch, api, "Deaths", RateLimitExceeded("the budget is spent"))

    with pytest.raises(RateLimitExceeded):
        fetch_keys(api.client(), files, [ONE, TWO], sleep=lambda _: None, now=lambda: WHEN)

    assert files.entries(CODE, FIRST, "PlayerDetails") is not None
    assert files.entries(CODE, FIRST, "Resurrects") is not None
    assert ("Resurrects", SECOND) not in api.asked


def test_a_ceiling_reached_in_the_middle_of_a_key_keeps_what_arrived(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    api.cost = 5.0

    fetched = fetch(Capped(api.client(), KEY_POINTS * 2), files, ONE)

    assert fetched == Fetched((), (ONE,), ())
    had = [name for name, fight_id in api.asked if fight_id == FIRST]
    assert had and had == list(STREAMS[:len(had)]) and len(had) < len(STREAMS)
    api.asked.clear()
    assert fetch(api.client(), files, ONE).here == (ONE,)
    assert names(api) == list(STREAMS[len(had):])


@pytest.mark.parametrize("name", ["Deaths", "Resurrects"])
@pytest.mark.parametrize("asked", [(ONE, TWO), (TWO,)])
def test_a_damaged_file_is_named_under_its_own_key_and_the_next_is_fetched(
    tmp_path: Path, name: str, asked: tuple[KeyId, ...]
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    growing(api)
    fetch(api.client(), files, ONE)
    (files.directory(CODE, FIRST) / f"{name}.json.gz").write_bytes(b"not gzip")

    fetched = fetch(api.client(), files, *asked)

    assert fetched.here == (TWO,)
    if ONE in asked or name == "Resurrects":
        assert [key for key, _ in fetched.failed] == [ONE]
        assert f"{name}.json.gz" in fetched.failed[0][1]
    else:
        assert fetched.failed == ()


def test_an_answer_that_does_not_say_its_window_fails_its_own_key_alone(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    growing(api)
    fetch(api.client(), files, ONE)
    files.replace(RawEntry(RESURRECTS_QUERY, {"code": CODE, "fightId": FIRST}, {}, "2026-12-30"))

    fetched = fetch(api.client(), files, TWO)

    assert fetched.here == (TWO,)
    ((key, reason),) = fetched.failed
    assert key == ONE and reason.startswith("KeyError: 'startTime'")


def test_the_names_and_the_actors_are_written_before_the_list(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    growing(api)
    second = api.fights.pop()
    fetch(api.client(), files, ONE)
    api.fights.append(second)
    api.outages[("Actors", 0)] = 1

    fetch(api.client(), files, ONE)

    held = files.lookup(FIGHTS_QUERY, {"code": CODE})
    assert held is not None and len(held["reportData"]["report"]["fights"]) == 1
    api.asked.clear()
    fetch(api.client(), files, ONE)
    assert names(api) == ["Fights", "Abilities", "Actors"]


UNREADABLE = [
    WclError("This report has been archived"), httpx.ConnectError("the host is unreachable")
]


@pytest.mark.parametrize("error", UNREADABLE)
def test_keys_whole_on_disk_are_here_when_the_fight_list_cannot_be_asked_for(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    growing(api)
    fetch(api.client(), files, ONE, TWO)
    api.asked.clear()
    answering(monkeypatch, api, "Fights", error)

    fetched, said = said_by(api.client(), files, ONE, TWO)

    assert fetched == Fetched((ONE, TWO), (), ())
    assert names(api) == ["Fights"]
    assert [one for one in said if str(error) in one and "list held" in one]


@pytest.mark.parametrize("error", UNREADABLE)
def test_a_fight_list_that_cannot_be_asked_for_and_is_not_held_is_asked_for_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    answering(monkeypatch, api, "Fights", error)

    fetched = fetch(api.client(), files, ONE, TWO)

    # An error of the network's says nothing of the keys themselves.
    refused = () if isinstance(error, httpx.HTTPError) else (ONE, TWO)
    assert fetched == Fetched(
        (), (), ((ONE, str(error)), (TWO, str(error))), refused=refused
    )
    assert names(api) == ["Fights"]


def test_a_quota_refusal_at_the_fight_list_stops_the_run_though_one_is_held(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    growing(api)
    fetch(api.client(), files, ONE)
    answering(monkeypatch, api, "Fights", RateLimitExceeded("the budget is spent"))

    with pytest.raises(RateLimitExceeded):
        fetch(api.client(), files, ONE)


def test_a_ceiling_spent_at_the_fight_list_leaves_the_key_though_one_is_held(
    tmp_path: Path,
) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    growing(api)
    fetch(api.client(), files, ONE)

    assert fetch(Capped(api.client(), 0), files, ONE) == Fetched((), (ONE,), ())


def test_a_key_here_to_be_compared_with_is_not_asked_for_its_healing(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)

    fetched = fetch_keys(
        api.client(), files, [ONE, TWO], sleep=no_wait, now=lambda: WHEN, unhealed={ONE}
    )

    assert fetched.here == (ONE, TWO)
    assert [one for one in api.asked if one[0] == "Healing"] == [("Healing", SECOND)]
    assert read_key(Replay(files), CODE, FIRST).lacking == ("Healing",)


def test_a_key_kept_whole_then_only_compared_with_keeps_its_healing(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    fetch(api.client(), files, ONE)
    api.asked.clear()

    fetched = fetch_keys(
        api.client(), files, [ONE], sleep=no_wait, now=lambda: WHEN, unhealed={ONE}
    )

    assert fetched == Fetched((ONE,), (), ())
    assert api.asked == []
    assert read_key(Replay(files), CODE, FIRST).lacking == ()


def test_its_healing_is_asked_for_once_the_key_is_kept_for_itself(tmp_path: Path) -> None:
    api, files = KeysApi(), files_under(tmp_path)
    fetch_keys(api.client(), files, [ONE], sleep=no_wait, now=lambda: WHEN, unhealed={ONE})
    api.asked.clear()

    fetched = fetch(api.client(), files, ONE)

    assert api.asked == [("Healing", FIRST)]
    assert fetched.here == (ONE,)
    assert read_key(Replay(files), CODE, FIRST).lacking == ()

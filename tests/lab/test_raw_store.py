# ABOUTME: Behaviour tests for the raid lab's raw store: where a stream lives, what is served back.
# ABOUTME: A recording fetches only what the store lacks, and writes nothing until it is committed.

import gzip
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.lab.fixture import uncompressed
from wowperf.adapters.wcl.pagination import fetch_all_events
from wowperf.adapters.wcl.queries import (
    ABILITIES_QUERY,
    ACTORS_QUERY,
    AURA_TABLE_QUERY,
    CASTS_QUERY,
    DAMAGE_DONE_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DAMAGE_TAKEN_QUERY,
    DEATHS_QUERY,
    ENEMY_DEBUFFS_QUERY,
    FIGHTS_QUERY,
    HEALING_QUERY,
    PLAYER_BUFFS_QUERY,
    RESURRECTS_QUERY,
    operation_name,
)
from wowperf.lab.raw_store import BOARDS, COMPRESSED, RawStore, ReplaySource, Side
from wowperf.storage.files import (
    DamagedRawFile,
    MalformedAnswer,
    NotInRawStore,
    RawEntry,
    Recording,
)

CASTS = (
    "query Casts($code: String!, $fightId: Int!) "
    "{ reportData { report(code: $code) { code } } }"
)
DEATHS = (
    "query Deaths($code: String!, $fightId: Int!) "
    "{ reportData { report(code: $code) { code } } }"
)
FIGHTS = "query Fights($code: String!) { reportData { report(code: $code) { code } } }"
DAMAGE = (
    "query DamageDone($code: String!, $fightId: Int!) "
    "{ reportData { report(code: $code) { code } } }"
)
WHOLE = gzip.compress(json.dumps({"query": DAMAGE, "responses": []}).encode("utf-8"))
"""A compressed stream file as the store writes one, holding no response yet."""
PULL: dict[str, Any] = {"code": "abc123", "fightId": 22, "startTime": 1000.0, "endTime": 2000.0}
WHEN = datetime(2026, 12, 19, 20, 0, tzinfo=UTC)


def page(marker: int) -> dict[str, Any]:
    return {"reportData": {"report": {"events": {"data": [{"timestamp": marker}]}}}}


def entry(query: str, variables: dict[str, Any], marker: int) -> RawEntry:
    return RawEntry(query, variables, page(marker), "2026-12-19T20:00:00+00:00")


class Network:
    """Stands where the API would, answering each request with a page of its own."""

    def __init__(self) -> None:
        self.asked: list[dict[str, Any]] = []

    def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        self.asked.append(dict(variables))
        return page(len(self.asked))


def test_a_pull_stream_lives_under_its_fight_and_a_report_stream_under_the_report(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    report = tmp_path / "ours" / "abc123"

    assert store.stream_path("ours", "Deaths", PULL) == report / "22" / "Deaths.json"
    assert store.stream_path("ours", "Fights", {"code": "abc123"}) == report / "Fights.json"


def test_a_stored_response_is_found_whatever_order_its_variables_come_in(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(CASTS, PULL, 1)])

    reordered = dict(reversed(list(PULL.items())))

    assert store.lookup("ours", CASTS, reordered) == page(1)


def test_a_response_stored_for_another_query_text_is_not_served(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(CASTS, PULL, 1)])

    other = CASTS.replace("{ code }", "{ title }")

    assert store.lookup("ours", other, PULL) is None


def test_a_recording_fetches_what_the_store_lacks_and_writes_it_only_on_commit(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    source = Recording(store.files("ours"), Network(), lambda: WHEN)

    assert source(CASTS, PULL) == page(1)
    assert store.lookup("ours", CASTS, PULL) is None

    assert source.commit() == 1
    assert store.lookup("ours", CASTS, PULL) == page(1)


def test_a_recording_serves_the_store_before_the_network(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(CASTS, PULL, 7)])
    network = Network()

    answer = Recording(store.files("ours"), network, lambda: WHEN)(CASTS, PULL)

    assert answer == page(7)
    assert network.asked == []


def test_a_query_named_with_another_is_fetched_only_where_the_store_lacks_that_one(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(DEATHS, PULL, 7)])
    network = Network()
    source = Recording(store.files("ours"), network, lambda: WHEN, unless={CASTS: DEATHS})

    with pytest.raises(NotInRawStore, match="Casts"):
        source(CASTS, PULL)
    assert network.asked == []

    elsewhere = {**PULL, "startTime": 1500}
    assert source(CASTS, elsewhere) == page(1)


def test_a_query_named_with_none_is_served_from_the_store_and_never_fetched(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    network = Network()
    source = Recording(store.files("ours"), network, lambda: WHEN, unless={CASTS: None})

    with pytest.raises(NotInRawStore):
        source(CASTS, PULL)
    store.save("ours", [entry(CASTS, PULL, 7)])

    assert source(CASTS, PULL) == page(7)
    assert network.asked == []


def test_an_answer_set_aside_does_not_stand_in_for_another(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(DEATHS, PULL, 7)])
    source = Recording(
        store.files("ours"), Network(), lambda: WHEN, afresh=("abc123", 22), unless={CASTS: DEATHS}
    )

    assert source(CASTS, PULL) == page(1)


def test_a_request_repeated_before_commit_reaches_the_network_once(tmp_path: Path) -> None:
    network = Network()
    source = Recording(RawStore(tmp_path).files("ours"), network, lambda: WHEN)

    source(CASTS, PULL)
    source(CASTS, PULL)

    assert len(network.asked) == 1


def test_entries_keep_the_order_their_pages_arrived_in(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    source = Recording(store.files("ours"), Network(), lambda: WHEN)
    second = {**PULL, "startTime": 1500}
    source(CASTS, PULL)
    source(CASTS, second)

    source.commit()

    entries = store.entries("ours", "abc123", 22, "Casts")
    assert entries is not None
    assert [stored.variables for stored in entries] == [PULL, second]
    assert entries[0].fetched_at == "2026-12-19T20:00:00+00:00"


def test_a_later_commit_adds_to_a_stream_rather_than_replacing_it(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(CASTS, PULL, 1)])

    store.save("ours", [entry(CASTS, {**PULL, "startTime": 1500}, 2)])

    entries = store.entries("ours", "abc123", 22, "Casts")
    assert entries is not None
    assert [stored.payload for stored in entries] == [page(1), page(2)]


def test_replacing_a_report_stream_keeps_only_the_new_response(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.replace("ours", entry(FIGHTS, {"code": "abc123"}, 1))

    store.replace("ours", entry(FIGHTS, {"code": "abc123"}, 2))

    entries = store.entries("ours", "abc123", None, "Fights")
    assert entries is not None
    assert [stored.payload for stored in entries] == [page(2)]


def test_a_replay_names_the_stream_it_does_not_hold(tmp_path: Path) -> None:
    replay = ReplaySource(RawStore(tmp_path), "ours")

    with pytest.raises(NotInRawStore, match="Casts"):
        replay(CASTS, PULL)


def test_a_replay_of_ours_names_the_command_that_fetches_what_is_missing(tmp_path: Path) -> None:
    replay = ReplaySource(RawStore(tmp_path), "ours")

    with pytest.raises(NotInRawStore) as refused:
        replay(CASTS, PULL)

    assert str(refused.value).endswith(
        "; `wowperf lab provision abc123` fetches it, and spends quota"
    )


def test_a_replay_of_another_guild_never_names_the_command_that_files_a_report_as_ours(
    tmp_path: Path,
) -> None:
    replay = ReplaySource(RawStore(tmp_path), "others")

    with pytest.raises(NotInRawStore) as refused:
        replay(CASTS, PULL)

    assert "lab provision" not in str(refused.value)


def test_a_pull_s_window_is_the_one_its_first_answer_was_asked_over(tmp_path: Path) -> None:
    """A pull read twice while it grew holds the answers to both windows in one file."""
    store = RawStore(tmp_path)
    assert store.window("ours", "abc123", 22) is None
    store.save("ours", [entry(RESURRECTS_QUERY, PULL, 1)])
    store.save("ours", [entry(RESURRECTS_QUERY, {**PULL, "endTime": 2500.0}, 2)])

    assert store.window("ours", "abc123", 22) == (1000.0, 2000.0)
    assert store.window("others", "abc123", 22) is None


def test_replacing_a_pull_leaves_nothing_of_what_it_held(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    neighbour = {**PULL, "fightId": 23}
    store.save("ours", [
        entry(CASTS, PULL, 1), entry(DEATHS, PULL, 2), entry(CASTS, neighbour, 3),
        entry(FIGHTS, {"code": "abc123"}, 4),
    ])
    longer = {**PULL, "endTime": 2500.0}

    store.files("ours").replace_fight("abc123", 22, [entry(CASTS, longer, 5)])

    assert [path.name for path in store.directory("ours", "abc123", 22).iterdir()] == [
        "Casts.json.gz"
    ]
    assert store.lookup("ours", CASTS, PULL) is None
    assert store.lookup("ours", CASTS, longer) == page(5)
    assert store.lookup("ours", CASTS, neighbour) == page(3)
    assert store.lookup("ours", FIGHTS, {"code": "abc123"}) == page(4)


def test_a_replacement_stopped_partway_leaves_the_window_that_has_it_made_again(
    tmp_path: Path,
) -> None:
    """What cannot be removed stops it, here a directory: the stream that says over which window
    the pull was fetched is still there, so that the next run finds it out of date."""
    store = RawStore(tmp_path)
    store.save("ours", [entry(RESURRECTS_QUERY, PULL, 1), entry(CASTS, PULL, 2)])
    (store.directory("ours", "abc123", 22) / "stray").mkdir()

    with pytest.raises(OSError):
        store.files("ours").replace_fight(
            "abc123", 22, [entry(CASTS, {**PULL, "endTime": 2500.0}, 3)]
        )

    assert store.window("ours", "abc123", 22) == (PULL["startTime"], PULL["endTime"])


def test_a_kill_kept_apart_is_still_apart_once_it_is_fetched_afresh(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.save("others", [entry(RESURRECTS_QUERY, PULL, 90), entry(CASTS, PULL, 91)])
    store.set_apart("abc123", 22, apart=True)
    longer = {**PULL, "endTime": 2500.0}
    source = Recording(store.files("others"), Network(), lambda: WHEN, afresh=("abc123", 22))

    source(RESURRECTS_QUERY, longer)
    source.commit()

    assert store.is_apart("others", "abc123", 22)
    assert store.lookup("others", RESURRECTS_QUERY, PULL) is None
    assert store.lookup("others", CASTS, PULL) is None
    assert store.lookup("others", RESURRECTS_QUERY, longer) == page(1)


def test_a_recording_made_afresh_serves_the_report_s_answers_and_none_of_the_pull_s(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(CASTS, PULL, 90), entry(FIGHTS, {"code": "abc123"}, 91)])
    network = Network()
    source = Recording(store.files("ours"), network, lambda: WHEN, afresh=("abc123", 22))

    assert source(FIGHTS, {"code": "abc123"}) == page(91)
    assert source(CASTS, PULL) == page(1)
    assert source(CASTS, PULL) == page(1)
    assert network.asked == [PULL]
    assert source.commit() == 1
    assert store.lookup("ours", CASTS, PULL) == page(1)


def test_a_recording_made_afresh_that_fetched_nothing_leaves_the_pull_as_it_was(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(CASTS, PULL, 90)])

    source = Recording(store.files("ours"), Network(), lambda: WHEN, afresh=("abc123", 22))

    assert source.commit() == 0
    assert store.lookup("ours", CASTS, PULL) == page(90)


def test_a_second_commit_after_a_replacement_keeps_what_the_first_wrote(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(RESURRECTS_QUERY, PULL, 90)])
    longer = {**PULL, "endTime": 2500.0}
    network = Network()
    source = Recording(store.files("ours"), network, lambda: WHEN, afresh=("abc123", 22))

    source(RESURRECTS_QUERY, longer)
    source.commit()
    source(CASTS, longer)
    assert source(RESURRECTS_QUERY, longer) == page(1)
    source.commit()

    assert store.lookup("ours", RESURRECTS_QUERY, longer) == page(1)
    assert store.lookup("ours", CASTS, longer) == page(2)
    assert network.asked == [longer, longer]


def test_the_pulls_on_disk_are_listed_in_order(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(CASTS, {**PULL, "fightId": 30}, 1), entry(CASTS, PULL, 2)])
    store.replace("ours", entry(FIGHTS, {"code": "abc123"}, 3))

    assert store.fight_ids("ours", "abc123") == (22, 30)


def test_the_reports_on_disk_are_listed_by_side_without_the_draws_or_a_stray_directory(
    tmp_path: Path,
) -> None:
    for path in ("ours/bbb222/22", "ours/aaa111", "others/ccc333/7", f"others/{BOARDS}/3421",
                 "ours/not a code"):
        (tmp_path / path).mkdir(parents=True)
    (tmp_path / "ours" / "note").write_text("kept by hand", encoding="utf-8")
    store = RawStore(tmp_path)

    assert store.reports("ours") == ("aaa111", "bbb222")
    assert store.reports("others") == ("ccc333",)
    assert RawStore(tmp_path / "absent").reports("ours") == ()


def test_a_report_never_stored_has_no_pulls(tmp_path: Path) -> None:
    assert RawStore(tmp_path).fight_ids("ours", "abc123") == ()


def test_an_unnamed_query_is_refused(tmp_path: Path) -> None:
    unnamed = "{ reportData { report(code: $code) { code } } }"

    with pytest.raises(ValueError, match="operation name"):
        RawStore(tmp_path).save("ours", [entry(unnamed, PULL, 1)])


class PagedNetwork:
    """Answers with a cursor on its first page and none on its second, and never a third."""

    def __init__(self) -> None:
        self.asked: list[dict[str, Any]] = []

    def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        self.asked.append(dict(variables))
        if len(self.asked) > 3:
            raise AssertionError("The paginator asked for a page the stream does not have")
        answer = page(len(self.asked))
        if len(self.asked) == 1:
            answer["reportData"]["report"]["events"]["nextPageTimestamp"] = 1500
        return answer


def test_a_paginated_stream_is_recorded_page_by_page_and_replays_the_same_events(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    source = Recording(store.files("ours"), PagedNetwork(), lambda: WHEN)
    requests = 0

    def capped(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        # A source answering a later page with an earlier one would loop forever.
        nonlocal requests
        requests += 1
        if requests > 3:
            raise AssertionError("The paginator never reached the last page")
        return source(query, variables)

    recorded = fetch_all_events(capped, CASTS, PULL)
    source.commit()

    entries = store.entries("ours", "abc123", 22, "Casts")
    assert entries is not None
    assert [stored.variables["startTime"] for stored in entries] == [1000.0, 1500]
    replayed = fetch_all_events(ReplaySource(store, "ours"), CASTS, PULL)
    assert replayed == recorded == [{"timestamp": 1}, {"timestamp": 2}]


def test_a_replay_reads_a_stream_once_for_all_the_pages_asked_in_a_row(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = RawStore(tmp_path)
    pages = [{**PULL, "startTime": float(start)} for start in (1000, 1300, 1600)]
    store.save("ours", [entry(DAMAGE, asked, n) for n, asked in enumerate(pages)])
    opened: list[str] = []
    read_bytes = Path.read_bytes

    def counted(path: Path) -> bytes:
        opened.append(path.name)
        return read_bytes(path)

    monkeypatch.setattr(Path, "read_bytes", counted)
    replay = ReplaySource(store, "ours")

    assert [replay(DAMAGE, asked) for asked in pages] == [page(0), page(1), page(2)]
    assert opened == ["DamageDone.json.gz"]


def test_a_replay_answers_each_request_from_its_own_stream_and_its_own_pull(
    tmp_path: Path,
) -> None:
    other_pull = {**PULL, "fightId": 23}
    store = RawStore(tmp_path)
    store.save("ours", [entry(CASTS, PULL, 1), entry(DEATHS, PULL, 2)])
    store.save("ours", [entry(CASTS, other_pull, 3)])
    replay = ReplaySource(store, "ours")

    asked = [(CASTS, PULL), (DEATHS, PULL), (CASTS, other_pull), (CASTS, PULL)]

    assert [replay(query, variables) for query, variables in asked] == [
        page(1), page(2), page(3), page(1)
    ]


def test_a_replay_that_just_read_a_stream_still_refuses_what_it_does_not_hold(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(CASTS, PULL, 1)])
    replay = ReplaySource(store, "ours")
    replay(CASTS, PULL)

    with pytest.raises(NotInRawStore, match="Casts"):
        replay(CASTS, {**PULL, "startTime": 1500.0})
    with pytest.raises(NotInRawStore, match="Casts"):
        replay(CASTS.replace("{ code }", "{ title }"), PULL)


def test_a_stream_recorded_under_an_older_query_text_is_discarded_when_the_text_changes(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    other = CASTS.replace("{ code }", "{ title }")
    store.save("ours", [entry(CASTS, PULL, 1)])

    store.save("ours", [entry(other, PULL, 2)])

    assert store.lookup("ours", other, PULL) == page(2)
    assert store.lookup("ours", CASTS, PULL) is None
    entries = store.entries("ours", "abc123", 22, "Casts")
    assert entries is not None
    assert [stored.payload for stored in entries] == [page(2)]


def test_a_commit_that_fails_to_write_keeps_what_was_fetched_for_the_next_try(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    network = Network()
    source = Recording(store.files("ours"), network, lambda: WHEN)
    source(CASTS, PULL)
    blocker = store.stream_path("ours", "Casts", PULL)
    blocker.mkdir(parents=True)

    with pytest.raises(OSError):
        source.commit()

    blocker.rmdir()
    assert source.commit() == 1
    assert store.lookup("ours", CASTS, PULL) == page(1)
    assert len(network.asked) == 1


def test_a_commit_retried_after_a_partial_write_stores_each_response_once(
    tmp_path: Path,
) -> None:
    """The first try writes Casts, then fails on Deaths; the retry writes both again."""
    store = RawStore(tmp_path)
    source = Recording(store.files("ours"), Network(), lambda: WHEN)
    source(CASTS, PULL)
    source(DEATHS, PULL)
    blocker = store.stream_path("ours", "Deaths", PULL)
    blocker.mkdir(parents=True)
    with pytest.raises(OSError):
        source.commit()
    assert store.entries("ours", "abc123", 22, "Casts") is not None

    blocker.rmdir()
    source.commit()

    casts = store.entries("ours", "abc123", 22, "Casts")
    deaths = store.entries("ours", "abc123", 22, "Deaths")
    assert casts is not None and deaths is not None
    assert [stored.payload for stored in casts] == [page(1)]
    assert [stored.payload for stored in deaths] == [page(2)]


def test_saving_a_response_again_replaces_it_rather_than_adding_a_copy(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(CASTS, PULL, 1), entry(CASTS, {**PULL, "startTime": 1500}, 2)])

    store.save("ours", [entry(CASTS, dict(reversed(list(PULL.items()))), 3)])

    entries = store.entries("ours", "abc123", 22, "Casts")
    assert entries is not None
    assert [stored.payload for stored in entries] == [page(2), page(3)]


@pytest.mark.parametrize(
    ("query", "operation"),
    [
        (DAMAGE, "DamageDone"),
        (ENEMY_DEBUFFS_QUERY, "EnemyDebuffs"),
        (PLAYER_BUFFS_QUERY, "PlayerBuffs"),
        (DAMAGE_TAKEN_POSITIONS_QUERY, "DamageTakenPositions"),
        (DAMAGE_TAKEN_QUERY, "DamageTaken"),
        (CASTS_QUERY, "Casts"),
        (HEALING_QUERY, "Healing"),
        (AURA_TABLE_QUERY, "AuraTable"),
    ],
    ids=[
        "our hits", "the debuffs on enemies", "the buffs on players",
        "the damage taken with places", "the damage taken", "the casts", "the healing",
        "the aura tables",
    ],
)
def test_a_large_stream_is_kept_compressed_and_read_back(
    tmp_path: Path, query: str, operation: str
) -> None:
    store = RawStore(tmp_path)

    store.save("ours", [entry(query, PULL, 1), entry(DEATHS, PULL, 2)])

    pull = tmp_path / "ours" / "abc123" / "22"
    kept = f"{operation}.json.gz"
    assert {path.name for path in pull.iterdir()} == {"Deaths.json", kept}
    stored = json.loads(gzip.decompress((pull / kept).read_bytes()))
    assert stored["query"] == query
    assert store.stream_path("ours", operation, PULL) == pull / kept
    assert store.lookup("ours", query, PULL) == page(1)
    entries = store.entries("ours", "abc123", 22, operation)
    assert entries is not None
    assert [stored_entry.payload for stored_entry in entries] == [page(1)]


def test_no_other_stream_is_kept_compressed() -> None:
    """The others weigh little, and stay readable as they are."""
    assert COMPRESSED == {
        "AuraTable", "Casts", "DamageDone", "DamageDonePlaces", "DamageTaken",
        "DamageTakenPositions", "EnemyDebuffs", "Healing", "PlayerBuffs", "PlayerDetails",
    }


def kept_plain(store: RawStore, side: Side, *entries: RawEntry) -> Path:
    """Save one stream, then leave its file as plain JSON, as the store kept it before that
    stream was compressed. The plain file's path."""
    store.save(side, entries)
    return uncompressed(
        store.stream_path(side, str(operation_name(entries[0].query)), entries[0].variables)
    )


def test_a_stream_still_kept_as_plain_json_is_served_and_never_fetched_again(
    tmp_path: Path,
) -> None:
    """Looked for under its compressed name alone, it would read as missing, and `lab provision`
    would spend quota on what is already on disk."""
    store = RawStore(tmp_path)
    plain = kept_plain(store, "ours", entry(CASTS, PULL, 1))
    network = Network()

    assert store.stream_path("ours", "Casts", PULL) == plain
    assert store.lookup("ours", CASTS, PULL) == page(1)
    assert store.entries("ours", "abc123", 22, "Casts") == [entry(CASTS, PULL, 1)]
    assert ReplaySource(store, "ours")(CASTS, PULL) == page(1)
    assert Recording(store.files("ours"), network, lambda: WHEN)(CASTS, PULL) == page(1)
    assert network.asked == []
    assert plain.exists()


def test_saving_to_a_stream_kept_as_plain_json_compresses_it_with_all_it_held(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    plain = kept_plain(store, "ours", entry(CASTS, PULL, 1))
    later = {**PULL, "startTime": 1500.0}

    store.save("ours", [entry(CASTS, later, 2)])

    assert [path.name for path in plain.parent.iterdir()] == ["Casts.json.gz"]
    assert store.lookup("ours", CASTS, PULL) == page(1)
    assert store.lookup("ours", CASTS, later) == page(2)


def test_replacing_a_stream_kept_as_plain_json_leaves_the_compressed_one_alone(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    plain = kept_plain(store, "ours", entry(CASTS, PULL, 1))

    store.replace("ours", entry(CASTS, PULL, 2))

    assert [path.name for path in plain.parent.iterdir()] == ["Casts.json.gz"]
    assert store.entries("ours", "abc123", 22, "Casts") == [entry(CASTS, PULL, 2)]


def test_a_plain_stream_outlives_a_save_that_could_not_be_written(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The disk is full, say: what was paid for is removed only once its replacement is there."""
    store = RawStore(tmp_path)
    plain = kept_plain(store, "ours", entry(CASTS, PULL, 1))

    def refuse(path: Path, content: str | bytes) -> None:
        raise OSError("No space left on device")

    monkeypatch.setattr("wowperf.storage.files.write_atomically", refuse)
    with pytest.raises(OSError):
        store.save("ours", [entry(CASTS, {**PULL, "startTime": 1500.0}, 2)])

    assert [path.name for path in plain.parent.iterdir()] == ["Casts.json"]
    assert store.lookup("ours", CASTS, PULL) == page(1)


def test_the_compressed_file_is_the_one_read_where_a_stream_has_both(tmp_path: Path) -> None:
    """A save stopped before it removed the plain file leaves both, and the compressed one holds
    all the plain one did and more."""
    store = RawStore(tmp_path)
    plain = kept_plain(store, "ours", entry(CASTS, PULL, 1))
    held = plain.read_bytes()
    store.replace("ours", entry(CASTS, PULL, 2))
    plain.write_bytes(held)

    assert store.lookup("ours", CASTS, PULL) == page(2)


def test_a_compressed_stream_carries_no_timestamp(tmp_path: Path) -> None:
    """gzip writes the time into its header unless told not to, and a stream saved twice
    would then differ for nothing. Bytes 4 to 7 of the header hold that time (RFC 1952)."""
    store = RawStore(tmp_path)

    store.save("ours", [entry(DAMAGE, PULL, 1)])

    data = store.stream_path("ours", "DamageDone", PULL).read_bytes()
    assert data[:2] == bytes([0x1F, 0x8B])
    assert data[4:8] == bytes(4)


@pytest.mark.parametrize(
    ("damage", "problem"),
    [
        (WHOLE[:-12], "is not a whole gzip file"),
        (b"{not gzip", "is not a whole gzip file"),
        (WHOLE[:10] + bytes([0xFF] * 20), "is not a whole gzip file"),
        (gzip.compress(b"not json"), "is not valid JSON"),
    ],
    ids=["cut short", "not gzip", "a corrupt deflate stream", "not JSON inside"],
)
def test_a_damaged_compressed_stream_is_named_with_what_to_do_about_it(
    tmp_path: Path, damage: bytes, problem: str
) -> None:
    """Cut short, gzip raises EOFError; not gzip, BadGzipFile; a corrupt deflate stream,
    zlib.error (each checked with Python 3.12 on 2026-12-20). All three are one damage."""
    store = RawStore(tmp_path)
    path = store.stream_path("ours", "DamageDone", PULL)
    path.parent.mkdir(parents=True)
    path.write_bytes(damage)

    with pytest.raises(DamagedRawFile, match=problem) as refused:
        store.lookup("ours", DAMAGE, PULL)

    assert str(path) in str(refused.value)
    assert "Delete it" in str(refused.value)


@pytest.mark.parametrize(
    ("side", "remedy"),
    [
        ("ours", "Delete it, then run `wowperf lab provision` for its report again: that "
         "fetches what the file held, or its whole pull."),
        ("others", "Delete it, then run `wowperf lab references <encounter>`: a kill drawn "
         "again is fetched again, and spends quota."),
    ],
)
def test_a_damaged_stream_is_named_with_the_remedy_of_its_side(
    tmp_path: Path, side: Side, remedy: str
) -> None:
    """`lab provision` files a report as ours, so it is the remedy on our side alone."""
    store = RawStore(tmp_path)
    path = store.stream_path(side, "Deaths", PULL)
    path.parent.mkdir(parents=True)
    path.write_text("{", encoding="utf-8")

    with pytest.raises(DamagedRawFile) as refused:
        store.lookup(side, DEATHS, PULL)

    assert str(refused.value).endswith(remedy)


def malformed(side: Side, query: str, variables: dict[str, Any], tmp_path: Path) -> Path:
    """A whole file of the store whose one answer holds a null where every list belongs, as a
    fetch kept it before such answers were refused. The file's path."""
    store = RawStore(tmp_path)
    payload = {"reportData": {"report": {"events": None, "fights": None, "masterData": None}}}
    store.replace(side, RawEntry(query, variables, payload, "2026-12-19T20:00:00+00:00"))
    return store.stream_path(side, str(operation_name(query)), variables)


@pytest.mark.parametrize(
    ("query", "variables", "missing"),
    [
        (DEATHS_QUERY, PULL, "events.data"),
        (DAMAGE_DONE_QUERY, PULL, "events.data"),
        (FIGHTS_QUERY, {"code": "abc123"}, "fights"),
        (ABILITIES_QUERY, {"code": "abc123"}, "masterData.abilities"),
        (ACTORS_QUERY, {"code": "abc123"}, "masterData.actors"),
    ],
    ids=["events", "compressed events", "fights", "abilities", "actors"],
)
@pytest.mark.parametrize(
    ("side", "remedy"),
    [
        ("ours", "Delete it, then run `wowperf lab provision` for its report again: that "
         "fetches what the file held, or its whole pull."),
        ("others", "Delete it, then run `wowperf lab references <encounter>`: a kill drawn "
         "again is fetched again, and spends quota."),
    ],
)
def test_a_malformed_answer_on_disk_is_named_with_its_file_and_the_remedy_of_its_side(
    tmp_path: Path, side: Side, remedy: str, query: str, variables: dict[str, Any], missing: str
) -> None:
    """Whoever reads it, a load replaying it or a provision about to fetch what is missing."""
    path = malformed(side, query, variables, tmp_path)
    network = Network()
    store = RawStore(tmp_path)

    for source in (
        ReplaySource(store, side), Recording(store.files(side), network, lambda: WHEN)
    ):
        with pytest.raises(MalformedAnswer) as refused:
            source(query, variables)
        assert str(refused.value) == (
            f"The raw store file {path} holds an answer without its `{missing}`. {remedy}"
        )
    assert network.asked == []


BOARD = "query KillBoard($bracket: Int!, $page: Int!) { worldData { encounter { id } } }"
ZONE = "query EncounterZone($encounterId: Int!) { worldData { encounter { id } } }"
LATER = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)


def board_entry(bracket: int, number: int) -> RawEntry:
    """One page of a kill board's bracket, marked by its page number."""
    return RawEntry(
        BOARD, {"bracket": bracket, "page": number}, page(number), "2026-12-19T20:00:00+00:00"
    )


def any_page(payload: dict[str, Any]) -> dict[str, Any]:
    """A reader that refuses no page: these tests are about which pages are listed."""
    return payload


def test_a_draw_keeps_each_file_under_its_boss_and_the_moment_it_began(tmp_path: Path) -> None:
    store = RawStore(tmp_path)

    path = store.save_draw(3492, 5, WHEN, "bracket-22", [board_entry(22, 1), board_entry(22, 2)])

    draw = tmp_path / "others" / "boards" / "3492-5" / "20261219T200000000000Z"
    assert path == draw / "bracket-22.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["operation"] == "KillBoard"
    assert [response["variables"]["page"] for response in document["responses"]] == [1, 2]


def test_a_draw_file_is_never_replaced(tmp_path: Path) -> None:
    """A guild's row can change between two draws (design
    `2026-12-21-lab-references-design.md` section 5.1), so what a draw read is kept."""
    store = RawStore(tmp_path)
    path = store.save_draw(3492, 5, WHEN, "bracket-22", [board_entry(22, 1)])

    with pytest.raises(FileExistsError, match="never replaced"):
        store.save_draw(3492, 5, WHEN, "bracket-22", [board_entry(22, 2)])

    document = json.loads(path.read_text(encoding="utf-8"))
    assert [response["payload"] for response in document["responses"]] == [page(1)]


def test_a_draw_file_holds_at_least_one_response_and_one_query_text(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    zone = RawEntry(ZONE, {"encounterId": 3492}, page(0), "2026-12-19T20:00:00+00:00")

    with pytest.raises(ValueError, match="has none"):
        store.save_draw(3492, 5, WHEN, "bracket-22", [])
    with pytest.raises(ValueError, match="Two query texts"):
        store.save_draw(3492, 5, WHEN, "bracket-22", [board_entry(22, 1), zone])

    assert list(tmp_path.rglob("*")) == []


def test_the_board_pages_are_every_bracket_of_every_draw_without_the_zone(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    store.save_draw(3492, 5, LATER, "bracket-22", [board_entry(22, 7)])
    store.save_draw(
        3492,
        5,
        WHEN,
        "EncounterZone",
        [RawEntry(ZONE, {"encounterId": 3492}, page(0), "2026-12-19T20:00:00+00:00")],
    )
    store.save_draw(3492, 5, WHEN, "bracket-21", [board_entry(21, 5)])
    store.save_draw(3492, 5, WHEN, "bracket-22", [board_entry(22, 6)])

    pages = store.board_pages(any_page)

    assert [(entry.variables["bracket"], entry.variables["page"]) for entry in pages] == [
        (21, 5),
        (22, 6),
        (22, 7),
    ]
    assert all(entry.query == BOARD for entry in pages)


def test_a_store_that_never_drew_holds_no_board_page(tmp_path: Path) -> None:
    assert RawStore(tmp_path).board_pages(any_page) == []


def test_the_board_zones_are_the_zone_of_every_draw_without_its_pages(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    for when, marker in ((LATER, 2), (WHEN, 1)):
        zone = RawEntry(ZONE, {"encounterId": 3492}, page(marker), when.isoformat())
        store.save_draw(3492, 5, when, "EncounterZone", [zone])
    store.save_draw(3492, 5, WHEN, "bracket-22", [board_entry(22, 6)])

    zones = store.board_zones()

    assert [entry.payload for entry in zones] == [page(1), page(2)]
    assert all(entry.query == ZONE for entry in zones)


def test_a_store_that_never_drew_holds_no_zone(tmp_path: Path) -> None:
    assert RawStore(tmp_path).board_zones() == []


@pytest.mark.parametrize(
    "code", ["../Emberkin", "Emberkin/..", "abc\\123", "abc 123", "abc123\n", ".", ""]
)
def test_a_report_code_that_is_not_one_path_segment_is_refused_before_any_path(
    tmp_path: Path, code: str
) -> None:
    """A report code read from a kill board is the API's to choose, and it names a directory:
    nothing may write outside `<root>/<side>/`."""
    store = RawStore(tmp_path / "raw")
    entry = RawEntry("query Casts { x }", {"code": code, "fightId": 1}, page(1), "2026")

    with pytest.raises(ValueError, match="not a report code"):
        store.replace("others", entry)
    with pytest.raises(ValueError, match="not a report code"):
        store.lookup("others", entry.query, entry.variables)
    with pytest.raises(ValueError, match="not a report code"):
        store.fight_ids("others", code)

    assert list(tmp_path.rglob("*")) == []


def test_a_kill_was_fetched_since_a_moment_only_where_every_answer_was(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    later = WHEN + timedelta(days=1)
    store.save("others", [
        RawEntry(CASTS, PULL, {"rows": []}, later.isoformat()),
        RawEntry(DAMAGE, PULL, {"rows": ["the one that was there first"]}, WHEN.isoformat()),
    ])

    assert store.fetched_since("abc123", 22, WHEN - timedelta(seconds=1))
    assert not store.fetched_since("abc123", 22, WHEN)
    assert not store.fetched_since("abc123", 23, WHEN - timedelta(days=9))


def test_a_boss_s_boards_were_drawn_since_a_moment_only_where_every_draw_was(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    for boss, day in ((3492, 0), (3492, 2), (3421, 2)):
        store.draw_directory(boss, 5, WHEN + timedelta(days=day)).mkdir(parents=True)

    between = WHEN + timedelta(days=1)
    assert (store.drawn_since(3492, between), store.drawn_since(3421, between)) == (False, True)
    assert store.drawn_since(3492, WHEN - timedelta(microseconds=1))
    assert not store.drawn_since(9999, between)

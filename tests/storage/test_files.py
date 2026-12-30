# ABOUTME: What the raw files do that no component's own tests cover: older texts, and a removal.
# ABOUTME: The rest is held by the lab's raw store tests, which run over the same class.

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from wowperf.storage.files import NotInRawStore, RawEntry, RawFiles, Recording, Replay

OLD = "query Casts($code: String!, $fightId: Int!, $actor: Int!) { old }"
NEW = "query Casts($code: String!, $fightId: Int!, $actor: Int!) { new }"
AFFIXES = "query Affixes { gameData }"
WHEN = datetime(2026, 12, 30, tzinfo=UTC)


def files(root: Path, earlier: dict[str, frozenset[str]] | None = None) -> RawFiles:
    return RawFiles(root, compressed=lambda _: True, remedy="fetch it again", earlier=earlier)


def asked(actor: int, fight: int = 1, code: str = "abc123") -> dict[str, Any]:
    return {"code": code, "fightId": fight, "actor": actor}


def entry(query: str, actor: int, marker: str, fight: int = 1) -> RawEntry:
    return RawEntry(query, asked(actor, fight), {"marker": marker}, WHEN.isoformat())


def recording(kept: RawFiles) -> Recording:
    return Recording(
        kept, lambda _, variables: {"marker": f"new {variables['actor']}"}, lambda: WHEN
    )


def test_an_answer_kept_under_a_text_its_reader_still_accepts_is_served_and_stays(
    tmp_path: Path,
) -> None:
    files(tmp_path).save([entry(OLD, 1, "old 1")])
    kept = files(tmp_path, {NEW: frozenset({OLD})})
    source = recording(kept)

    assert source(NEW, asked(1)) == {"marker": "old 1"}
    assert source(NEW, asked(2)) == {"marker": "new 2"}
    source.commit()

    assert Replay(kept)(NEW, asked(1)) == {"marker": "old 1"}
    assert Replay(kept)(NEW, asked(2)) == {"marker": "new 2"}


def test_an_answer_kept_under_any_other_text_is_not(tmp_path: Path) -> None:
    kept = files(tmp_path)
    kept.save([entry(OLD, 1, "old 1")])

    with pytest.raises(NotInRawStore) as refused:
        Replay(kept)(NEW, asked(1))

    assert refused.value.operation == "Casts"


def test_older_answers_go_only_once_all_that_replace_them_are_in_hand(tmp_path: Path) -> None:
    kept = files(tmp_path)
    kept.save([entry(OLD, 1, "old 1"), entry(OLD, 2, "old 2")])
    source = recording(kept)
    source(NEW, asked(1))

    assert source.commit(finished=False) == 0
    assert Replay(kept)(OLD, asked(2)) == {"marker": "old 2"}

    source = recording(kept)
    source(NEW, asked(1))
    source(NEW, asked(2))
    assert source.commit() == 2
    assert Replay(kept)(NEW, asked(2)) == {"marker": "new 2"}


def test_an_unfinished_fight_keeps_what_drops_nothing(tmp_path: Path) -> None:
    kept = files(tmp_path)
    source = recording(kept)
    source(NEW, asked(1))

    assert source.commit(finished=False) == 1
    assert Replay(kept)(NEW, asked(1)) == {"marker": "new 1"}


def test_a_request_that_names_no_report_is_kept_at_the_root(tmp_path: Path) -> None:
    kept = files(tmp_path)
    kept.save([RawEntry(AFFIXES, {}, {"gameData": 1}, WHEN.isoformat())])

    assert kept.lookup(AFFIXES, {}) == {"gameData": 1}
    assert (tmp_path / "Affixes.json.gz").is_file()
    assert kept.reports() == ()


def test_a_fight_removed_takes_the_report_s_answers_with_the_last_one(tmp_path: Path) -> None:
    kept = files(tmp_path)
    fights = RawEntry("query Fights { f }", {"code": "abc123"}, {"f": 1}, WHEN.isoformat())
    kept.save([entry(NEW, 1, "one"), entry(NEW, 1, "two", fight=2), fights])

    kept.remove_fight("abc123", 1)
    assert kept.fight_ids("abc123") == (2,)
    assert kept.lookup("query Fights { f }", {"code": "abc123"}) == {"f": 1}

    kept.remove_fight("abc123", 2)
    assert kept.reports() == ()
    assert not kept.directory("abc123", None).exists()


def test_a_fight_fetched_afresh_keeps_all_it_fetched_even_unfinished(tmp_path: Path) -> None:
    kept = files(tmp_path)
    kept.save([entry(OLD, 1, "old 1"), entry(OLD, 2, "old 2")])
    source = Recording(kept, lambda *_: {"marker": "new 1"}, lambda: WHEN, afresh=("abc123", 1))
    source(NEW, asked(1))

    assert source.commit(finished=False) == 1
    assert Replay(kept)(NEW, asked(1)) == {"marker": "new 1"}
    for actor in (1, 2):
        with pytest.raises(NotInRawStore):
            Replay(kept)(OLD, asked(actor))

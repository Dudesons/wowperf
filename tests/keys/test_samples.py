# ABOUTME: The file of samples: written whole, read strictly, one sample a slot.
# ABOUTME: Also what is kept, and for which reason: somebody followed, or a comparison alone.

import json
from datetime import date
from pathlib import Path

import pytest

from tests.keys.fixture import a_sample
from wowperf.keys.board import BoardRow
from wowperf.keys.people import KeyId, Person
from wowperf.keys.samples import (
    Sample,
    SamplesFileError,
    held_by,
    only_references,
    put,
    read_samples,
    reference,
    write_samples,
    zones_of,
)

ONE, TWO, THREE = KeyId("abc123", 36), KeyId("abc123", 40), KeyId("def456", 2)
OURS = Person("eu", "argent-dawn", "Emberkin", "mine", date(2026, 12, 30), {47: (ONE,)})


def test_what_is_written_is_read_back(tmp_path: Path) -> None:
    path = tmp_path / "keys-data" / "guild" / "samples.json"
    samples = (a_sample(TWO, THREE), a_sample(kind="best", missing="the board is empty"))

    write_samples(path, samples)

    assert read_samples(path) == samples


def test_a_write_that_is_cut_short_leaves_the_file_before_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "samples.json"
    write_samples(path, [a_sample(ONE)])

    def stop(*_: object) -> None:
        raise OSError("the disk is full")

    with monkeypatch.context() as broken:
        broken.setattr("os.replace", stop)
        with pytest.raises(OSError, match="full"):
            write_samples(path, [a_sample(ONE), a_sample(TWO, kind="best")])

    assert read_samples(path) == (a_sample(ONE),)
    assert [one.name for one in tmp_path.iterdir()] == ["samples.json"]


def test_no_file_is_no_sample(tmp_path: Path) -> None:
    assert read_samples(tmp_path / "samples.json") == ()


def test_a_file_a_hand_broke_is_refused_with_where(tmp_path: Path) -> None:
    path = tmp_path / "samples.json"
    write_samples(path, [a_sample(TWO)])
    whole = json.loads(path.read_text(encoding="utf-8"))

    def broken(change: str, value: object) -> str:
        document = json.loads(json.dumps(whole))
        place = document["samples"][0]
        if change in ("report_code", "fight_id"):
            place = place["references"][0]
        place[change] = value
        path.write_text(json.dumps(document), encoding="utf-8")
        with pytest.raises(SamplesFileError) as refused:
            read_samples(path)
        return str(refused.value)

    assert "samples.0.kind" in broken("kind", "worst")
    assert "samples.0.comment" in broken("comment", "mine")
    # It names a folder of the raw store, so it may not leave it.
    assert "samples.0.references.0.report_code" in broken("report_code", "../people")
    assert "samples.0.references.0.report_code" in broken("report_code", "abc123/..")
    assert "samples.0.references.0.fight_id" in broken("fight_id", 0)
    path.write_text("{", encoding="utf-8")
    with pytest.raises(SamplesFileError, match=r"samples\.json cannot be read"):
        read_samples(path)


def test_what_a_sample_need_not_say() -> None:
    written = a_sample().model_dump()
    for field in ("unreadable", "missing", "references"):
        del written[field]

    read = Sample.model_validate(written)

    assert (read.unreadable, read.missing, read.references) == (0, "", ())


def test_a_row_of_the_board_is_kept_whole() -> None:
    row = BoardRow("Stonewake", "Hyjal", "eu", 460.5, 1_700_000_000_000, 1_920_000, KeyId("a1", 1))

    kept = reference(row, date(2026, 12, 29))

    assert (kept.row, kept.drawn) == (row, date(2026, 12, 29))


def test_a_sample_is_its_characters_however_their_name_is_cased() -> None:
    assert a_sample(name="EMBERKIN").is_for(OURS)
    for other in ({"region": "us"}, {"realm": "hyjal"}, {"name": "Stonewake"}):
        assert not a_sample().model_copy(update=other).is_for(OURS)


def test_one_sample_twice_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "samples.json"
    write_samples(path, [a_sample(TWO), a_sample(THREE)])

    with pytest.raises(SamplesFileError, match="one sample twice"):
        read_samples(path)


def test_a_sample_drawn_again_takes_the_place_of_the_one_before() -> None:
    before, other = a_sample(TWO), a_sample(TWO, kind="best")
    after = before.model_copy(update={"keystone_level": 17, "references": ()})

    assert put((before, other), after) == (after, other)
    assert put((other,), after) == (other, after)


def test_a_character_has_a_sample_for_each_dungeon_specialisation_and_kind() -> None:
    first = a_sample()

    for other in (
        {"region": "us"}, {"realm": "hyjal"}, {"name": "Stonewake"}, {"encounter_id": 12661},
        {"zone_id": 46},
        {"spec": "Frost"}, {"kind": "best"},
    ):
        second = first.model_copy(update=other)
        assert put((first,), second) == (first, second)
    again = a_sample(name="EMBERKIN")
    assert put((first,), again) == (again,)


def test_a_key_somebody_followed_holds_is_not_here_for_a_comparison_alone() -> None:
    samples = [a_sample(ONE, TWO)]

    assert held_by([OURS], samples) == {ONE, TWO}
    assert only_references([OURS], samples) == {TWO}
    assert zones_of([OURS], samples) == {ONE: 47, TWO: 47}


def test_a_key_followed_keeps_its_own_zone_and_needs_no_sample() -> None:
    theirs = OURS._replace(keys={46: (ONE, THREE)})

    assert only_references([theirs], [a_sample(TWO)]) == {TWO}
    assert zones_of([theirs], [a_sample(ONE, TWO)]) == {ONE: 46, TWO: 47, THREE: 46}

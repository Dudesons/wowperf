# ABOUTME: The file of samples: written whole, read strictly, one sample a slot.
# ABOUTME: Also what is kept, and for which reason: somebody followed, or a comparison alone.

import json
from datetime import date
from pathlib import Path

import pytest

from tests.keys.fixture import a_sample
from wowperf.keys.people import KeyId, Person
from wowperf.keys.samples import (
    SamplesFileError,
    held_by,
    only_references,
    put,
    read_samples,
    write_samples,
    zones_of,
)

ONE, TWO, THREE = KeyId("abc123", 36), KeyId("abc123", 40), KeyId("def456", 2)
OURS = Person("eu", "argent-dawn", "Emberkin", "mine", date(2026, 12, 30), {47: (ONE,)})


def test_what_is_written_is_read_back(tmp_path: Path) -> None:
    path = tmp_path / "samples.json"
    samples = (a_sample(TWO, THREE), a_sample(kind="best", missing="the board is empty"))

    write_samples(path, samples)

    assert read_samples(path) == samples


def test_no_file_is_no_sample(tmp_path: Path) -> None:
    assert read_samples(tmp_path / "samples.json") == ()


def test_a_file_a_hand_broke_is_refused_with_where(tmp_path: Path) -> None:
    path = tmp_path / "samples.json"
    write_samples(path, [a_sample(TWO)])
    whole = json.loads(path.read_text(encoding="utf-8"))

    def broken(change: str, value: object) -> str:
        document = json.loads(json.dumps(whole))
        place = document["samples"][0]
        if change == "report_code":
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
    path.write_text("{", encoding="utf-8")
    with pytest.raises(SamplesFileError, match=r"samples\.json cannot be read"):
        read_samples(path)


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


def test_a_key_somebody_followed_holds_is_not_here_for_a_comparison_alone() -> None:
    samples = [a_sample(ONE, TWO)]

    assert held_by([OURS], samples) == {ONE, TWO}
    assert only_references([OURS], samples) == {TWO}
    assert zones_of([OURS], samples) == {ONE: 47, TWO: 47}

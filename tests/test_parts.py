# ABOUTME: Tests the cut of the suite into parts, which the gate runs on machines of their own.
# ABOUTME: A test in no part would never run, and the gate would be green without it.

import re
from pathlib import Path

import pytest

from tests.parts import Part, part

GATE = Path(__file__).parents[1] / ".github" / "workflows" / "gate.yml"
NODES = [f"tests/lab/test_{file}.py::test_it[{n}]" for file in "abc" for n in range(300)]


@pytest.mark.parametrize("count", [1, 2, 3, 5])
def test_every_test_is_in_one_part_and_one_only(count: int) -> None:
    parts = [Part(number, count) for number in range(1, count + 1)]

    assert all(sum(one.holds(node) for one in parts) == 1 for node in NODES)


def test_the_tests_of_one_file_are_shared_among_the_parts() -> None:
    """A file kept whole would leave one part with most of the work: one holds a quarter of it."""
    of_one_file = NODES[:300]

    held = [sum(Part(number, 3).holds(node) for node in of_one_file) for number in (1, 2, 3)]

    assert min(held) > 70


def test_a_test_is_in_the_same_part_in_every_process() -> None:
    """The workers of one run must agree on what they collected; Python's own hash of a string
    changes from one process to the next."""
    assert [Part(1, 3).holds(node) for node in NODES[:8]] == [
        True, True, False, False, False, False, False, True,
    ]


def test_a_part_is_read_as_its_number_out_of_how_many() -> None:
    assert part("2/3") == Part(2, 3)


@pytest.mark.parametrize("said", ["0/3", "4/3", "1/0", "2", "a/b", "1/3/5", ""])
def test_a_part_that_is_none_is_refused(said: str) -> None:
    """Run as no part, it would leave its tests out without a word."""
    with pytest.raises(ValueError, match="1/3"):
        part(said)


def test_the_gate_runs_every_part_of_the_cut_it_asks_for() -> None:
    gate = GATE.read_text(encoding="utf-8")
    listed = re.search(r"part: \[([\d, ]+)\]", gate)
    asked = re.search(r"--part \$\{\{ matrix\.part \}\}/(\d+)", gate)

    assert listed is not None and asked is not None
    numbers = [int(number) for number in listed[1].split(",")]
    assert numbers == list(range(1, int(asked[1]) + 1))

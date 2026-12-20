# ABOUTME: Behaviour tests for the atomic file write the cache and the raid lab's raw store share.
# ABOUTME: The file holds the whole text, and no temporary neighbour is left behind.

from pathlib import Path

from wowperf.adapters.cache.disk import write_atomically


def test_the_whole_text_lands_and_no_temporary_file_is_left(tmp_path: Path) -> None:
    target = tmp_path / "entry.json"

    write_atomically(target, '{"a": 1}')

    assert target.read_text(encoding="utf-8") == '{"a": 1}'
    assert [path.name for path in tmp_path.iterdir()] == ["entry.json"]


def test_a_second_write_replaces_the_first(tmp_path: Path) -> None:
    target = tmp_path / "entry.json"
    write_atomically(target, "first")

    write_atomically(target, "second")

    assert target.read_text(encoding="utf-8") == "second"


def test_bytes_land_as_they_are(tmp_path: Path) -> None:
    """Every byte value, a newline among them: a text-mode write would turn it into two on
    Windows and corrupt a compressed file."""
    target = tmp_path / "entry.json.gz"

    write_atomically(target, bytes(range(256)))

    assert target.read_bytes() == bytes(range(256))
    assert [path.name for path in tmp_path.iterdir()] == ["entry.json.gz"]

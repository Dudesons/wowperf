# ABOUTME: Behaviour tests for the records of what this machine sent: one file per schema version.
# ABOUTME: They may say too much and never too little, and one that cannot be read is left as it is.

from pathlib import Path

import pytest

from wowperf.lab.records import PurgeNotes, Records, UnwritableNote
from wowperf.lab.share import Manifest, Shared, SharedBoard, UnreadableManifest

TWINS, ULATEK = 3421, 3492
UNREADABLE = b'{"reports": "refkillA"}'


def report(code: str, digest: str, pulls: int, *encounters: int, side: str = "others") -> Shared:
    return Shared.model_validate({
        "report_code": code, "side": side, "digest": digest, "folder": f"{side}/{code}/{digest}",
        "pulls": pulls, "encounters": encounters, "mechanics": {}, "tables": ("fights",),
    })


def manifest(version: int, *reports: Shared, board: SharedBoard | None = None) -> Manifest:
    return Manifest(
        schema_version=version, written_at="2026-12-28T20:00:00+00:00", reports=reports, board=board
    )


FORMER, LATER = report("refkillA", "aaa", 2, TWINS, ULATEK), report("refkillA", "bbb", 1, TWINS)
OTHER = report("refkillB", "ccc", 1, ULATEK)


@pytest.fixture
def records(tmp_path: Path) -> Records:
    return Records(tmp_path / "lab")


def test_a_version_never_sent_has_no_record(records: Records) -> None:
    assert records.read(10) is None
    assert records.read_all() == ((), ())
    assert records.read_all().kills() == 0


def test_a_record_widened_keeps_all_it_said_and_counts_a_report_once(records: Records) -> None:
    board = SharedBoard(digest="ddd", folder="board/ddd", tables=("partitions",))
    records.widen(manifest(10, FORMER, board=board))
    records.widen(manifest(10, LATER, OTHER))
    records.widen(manifest(10, LATER))

    read = records.read(10)
    assert read is not None
    assert sorted(report.digest for report in read.reports) == ["aaa", "bbb", "ccc"]
    assert read.board == board
    assert records.read_all().kills() == 3
    assert records.read_all().kills(ULATEK) == 3
    assert records.read_all().kills(TWINS) == 2


def test_a_record_replaced_says_just_what_is_left(records: Records) -> None:
    records.widen(manifest(10, FORMER, OTHER))
    records.replace(manifest(10, OTHER))

    assert records.read(10) == manifest(10, OTHER)


def test_a_record_replaced_keeps_what_the_sweep_left_and_no_manifest_names(
    records: Records,
) -> None:
    """A report of ours it never removes, and what an export stopped the same day had sent."""
    lost, former, later = (
        report(code, digest, 3, ULATEK, side="ours")
        for code, digest in (("ourA", "eee"), ("ourB", "fff"), ("ourB", "ggg"))
    )
    board = SharedBoard(digest="ddd", folder="board/ddd", tables=("partitions",))
    records.widen(manifest(10, lost, former, FORMER, OTHER, board=board))
    records.replace(manifest(10, later), (lost.folder, OTHER.folder, board.folder, "ours/x/y"))

    assert records.read(10) == manifest(10, later, lost, OTHER, board=board)
    records.replace(manifest(10, later))
    assert records.read(10) == manifest(10, later)


def test_a_record_after_a_withdrawal_still_names_every_report_of_ours(records: Records) -> None:
    """Those the bucket's manifest does not name too: a withdrawal removes none of their files."""
    ours, night = (report(code, "eee", 3, ULATEK, side="ours") for code in ("ourA", "ourB"))
    records.widen(manifest(10, ours, night, FORMER, OTHER))
    records.take_back(manifest(10, night, OTHER))

    assert records.read(10) == manifest(10, night, OTHER, ours)


def test_each_schema_version_has_a_record_of_its_own(records: Records, tmp_path: Path) -> None:
    records.widen(manifest(10, LATER))
    records.widen(manifest(9, FORMER, OTHER))
    records.replace(manifest(10))

    read = records.read_all()
    assert [each.schema_version for each in read.manifests] == [9, 10]
    assert read.kills() == 3
    names = sorted(path.name for path in (tmp_path / "lab" / "shared").iterdir())
    assert names == ["v10.json", "v9.json"]


def test_a_kill_recorded_at_two_versions_counts_once(records: Records) -> None:
    records.widen(manifest(9, FORMER))
    records.widen(manifest(10, LATER))

    assert records.read_all().kills() == 2


@pytest.mark.parametrize(
    ("held", "why"),
    [
        (UNREADABLE, "cannot be read"),
        (manifest(9).model_dump_json().encode(), "says version 9, not 10"),
        (b'{"schema_version": 10, "written_at": "", "sent_from": "x"}', "update wowperf"),
    ],
    ids=["damaged", "another version's", "a later wowperf's"],
)
def test_a_record_that_cannot_be_read_is_named_and_never_written_over(
    records: Records, tmp_path: Path, held: bytes, why: str
) -> None:
    records.widen(manifest(9, OTHER))
    file = tmp_path / "lab" / "shared" / "v10.json"
    file.write_bytes(held)

    for act in (records.widen, records.replace):
        with pytest.raises(UnreadableManifest, match=why) as refused:
            act(manifest(10, LATER))
        assert str(file) in str(refused.value) and "refkill" not in str(refused.value)
        assert refused.value.versions == (10,)
    with pytest.raises(UnreadableManifest, match="move it away.*lab export` to its end"):
        records.check(10)

    read = records.read_all()
    assert file.read_bytes() == held
    assert read.kills() == 1
    assert [str(file) in str(error) for error in read.unreadable] == [True]


@pytest.fixture
def notes(tmp_path: Path) -> PurgeNotes:
    return PurgeNotes(tmp_path / "lab")


def test_the_purges_noted_are_known_until_each_has_ended(notes: PurgeNotes) -> None:
    assert notes.read() == (frozenset(), None)

    notes.start(TWINS)
    notes.start(ULATEK)
    notes.start(ULATEK)

    assert notes.read().bosses == {TWINS, ULATEK}
    assert notes.read().covers(TWINS) and not notes.read().covers(9999)
    notes.end(ULATEK)
    notes.end(ULATEK)
    assert notes.read().bosses == {TWINS}


def test_a_purge_of_every_boss_covers_each_and_ends_them_all(notes: PurgeNotes) -> None:
    notes.start(TWINS)
    notes.start(None)
    assert notes.read().covers(ULATEK)

    notes.end(TWINS)
    assert notes.read().bosses == {None}

    notes.start(TWINS)
    notes.end(None)
    assert notes.read().bosses == frozenset()


def test_the_end_of_a_purge_of_every_boss_where_the_notes_cannot_be_listed(
    notes: PurgeNotes, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Its own note is known by name, and goes. Those at one boss may be there, which is said."""
    notes.start(TWINS)
    notes.start(None)

    def refuse(_: Path) -> None:
        raise PermissionError(13, "Access is denied")

    with monkeypatch.context() as unlisted:
        unlisted.setattr(Path, "iterdir", refuse)
        with pytest.raises(UnwritableNote, match="Access is denied.*may be there still"):
            notes.end(None)
        notes.end(ULATEK)

    assert notes.read().bosses == {TWINS}


def test_a_note_and_a_record_are_not_taken_for_one_another(
    notes: PurgeNotes, records: Records
) -> None:
    records.widen(manifest(10, OTHER))
    notes.start(ULATEK)
    notes.start(None)

    assert notes.read().bosses == {ULATEK, None}
    assert [each.schema_version for each in records.read_all().manifests] == [10]
    assert records.read_all().unreadable == ()


def test_a_note_the_disk_refuses_leaves_nothing_half_written(
    notes: PurgeNotes, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*_: object) -> None:
        raise PermissionError(13, "Access is denied")

    monkeypatch.setattr("wowperf.adapters.cache.disk.os.replace", refuse)

    with pytest.raises(UnwritableNote, match="3492.*Access is denied"):
        notes.start(ULATEK)

    assert list((tmp_path / "lab" / "shared").iterdir()) == []
    assert notes.read().bosses == frozenset()


def test_notes_that_cannot_be_listed_or_removed_are_said(
    notes: PurgeNotes, tmp_path: Path
) -> None:
    (tmp_path / "lab").mkdir()
    folder = tmp_path / "lab" / "shared"
    folder.write_bytes(b"not a folder")

    read = notes.read()
    assert read.bosses == frozenset()
    assert read.unreadable is not None and str(folder) in read.unreadable
    with pytest.raises(UnwritableNote):
        notes.start(ULATEK)

    folder.unlink()
    (folder / "purge-3492.txt").mkdir(parents=True)
    with pytest.raises(UnwritableNote, match="could not be removed"):
        notes.end(ULATEK)


def test_a_record_the_disk_refuses_is_said_the_same(records: Records, tmp_path: Path) -> None:
    (tmp_path / "lab" / "shared" / "v10.json").mkdir(parents=True)

    with pytest.raises(UnreadableManifest, match="cannot be read"):
        records.widen(manifest(10, LATER))
    assert len(records.read_all().unreadable) == 1

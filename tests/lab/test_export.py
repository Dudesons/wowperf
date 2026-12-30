# ABOUTME: Behaviour tests for an export beside others: nothing is lost, nothing purged comes back.
# ABOUTME: Another export or a purge is made to run at each step of one, by hand and not by chance.

import shutil
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from functools import partial
from itertools import count
from pathlib import Path
from typing import Any

import pytest
from obstore.store import LocalStore, MemoryStore

from tests.lab.fixture import CODE
from tests.lab.folder_bucket import FolderBucket
from tests.lab.test_share import aged
from tests.lab.two_sides import BOTH, ONE, TWINS, ULATEK, build_two_sides
from wowperf.lab import bands, mechanics, share
from wowperf.lab.bucket import Bucket, BucketError
from wowperf.lab.copies import READ
from wowperf.lab.export import Exported, Split, export
from wowperf.lab.mirror import bring_up_to_date, open_mirror
from wowperf.lab.raw_store import RawStore
from wowperf.lab.share import (
    Manifest,
    change_manifest,
    finish_withdrawal,
    read_manifest,
    withdraw,
)
from wowperf.lab.store import (
    SCHEMA_VERSION,
    connect,
    declared_tables,
    open_reading,
)

TOP = f"v{SCHEMA_VERSION}"
LATER = datetime.now(UTC) + timedelta(days=30)


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_two_sides(tmp_path_factory.mktemp("lab"))


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(share, "WAIT", 0.0)


@pytest.fixture
def owner(built: Path, tmp_path: Path) -> Path:
    return machine(built, tmp_path / "owner")


@pytest.fixture
def officer(built: Path, tmp_path: Path) -> Path:
    return machine(built, tmp_path / "officer")


@pytest.fixture
def bucket(tmp_path: Path) -> Bucket:
    return FolderBucket(LocalStore(str(tmp_path / "bucket"), mkdir=True))


def machine(built: Path, root: Path) -> Path:
    """A lab of its own, with the same base and the same raw store."""
    root.mkdir()
    shutil.copy(built / "lab.duckdb", root)
    shutil.copytree(built / "raw", root / "raw")
    return root


def change(lab: Path, *statements: str) -> None:
    con = connect(lab / "lab.duckdb")
    for statement in statements:
        con.execute(statement)
    con.close()


def without(lab: Path, report_code: str, fight_id: int) -> None:
    """Take one pull out of a base, whole."""
    change(lab, *(
        f"DELETE FROM {table} WHERE report_code = '{report_code}' AND fight_id = {fight_id}"
        for table, columns in declared_tables().items() if ("fight_id", "INTEGER") in columns
    ))


def sent(lab: Path, bucket: Bucket, **options: Any) -> Exported:
    con = open_reading(lab / "lab.duckdb")
    try:
        return export(con, bucket, lab / ".sending", RawStore(lab / "raw"), **options)[0]
    finally:
        con.close()


def manifest_of(bucket: Bucket) -> Manifest:
    manifest = read_manifest(bucket, SCHEMA_VERSION)
    assert manifest is not None
    return manifest


def asked(bucket: Bucket, root: Path, question: str) -> list[tuple[Any, ...]]:
    """What an officer who reads the bucket is answered, and that every file it names is there."""
    manifest = bring_up_to_date(bucket, root).manifest
    con = open_mirror(root, manifest)
    try:
        return con.execute(question).fetchall()
    finally:
        con.close()


PULLS = "SELECT report_code, fight_id FROM fights ORDER BY ALL"
EVERY_PULL = sorted([(CODE, 22), (CODE, 30), (BOTH, 22), (BOTH, 30), (ONE, 22)])


def test_a_night_with_fewer_pulls_does_not_replace_the_whole_one(
    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
) -> None:
    sent(owner, bucket)
    without(officer, CODE, 30)

    exported = sent(officer, bucket)

    assert (exported.ours, exported.fuller, exported.split) == (0, 1, ())
    assert asked(bucket, tmp_path / "mirror", PULLS) == EVERY_PULL


def test_a_night_with_more_pulls_takes_the_place_of_the_poorer_one(
    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
) -> None:
    without(officer, CODE, 30)
    sent(officer, bucket)

    exported = sent(owner, bucket)

    assert (exported.ours, exported.fuller, exported.split) == (1, 0, ())
    assert asked(bucket, tmp_path / "mirror", PULLS) == EVERY_PULL


def test_two_nights_that_each_lack_a_pull_are_not_mixed(
    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
) -> None:
    without(owner, CODE, 22)
    without(officer, CODE, 30)
    sent(owner, bucket)

    exported = sent(officer, bucket)

    assert (exported.ours, exported.fuller) == (0, 0)
    assert exported.split == (Split(CODE, provision=True, enemies=()),)
    ours = f"SELECT fight_id FROM fights WHERE report_code = '{CODE}'"
    assert asked(bucket, tmp_path / "mirror", ours) == [(30,)]


FILLED = {
    "mechanic_pulls": f"INSERT INTO mechanic_pulls VALUES ('{CODE}', 22, 'eggs', 1)",
    "enemy_buff_pulls": f"INSERT INTO enemy_buff_pulls VALUES ('{CODE}', 22, 1, 0, 0, 0)",
    "enemy_positions": f"INSERT INTO enemy_positions VALUES ('{CODE}', 22, 1, 1, 0, 0, 0)",
}


@pytest.mark.parametrize(
    ("lacked", "expected"),
    [
        (("enemy_buff_pulls",), Split(CODE, provision=False, enemies=(22,))),
        (("enemy_positions",), Split(CODE, provision=False, enemies=(22,))),
        (("enemy_buff_pulls", "upkeep_pulls"), Split(CODE, provision=True, enemies=(22,))),
        (("upkeep_pulls",), Split(CODE, provision=True, enemies=())),
    ],
    ids=["the buffs", "the places", "the buffs and a stream", "a stream"],
)
def test_a_split_night_says_which_pulls_lack_what_a_provisioning_does_not_fetch(
    owner: Path, officer: Path, bucket: Bucket, lacked: tuple[str, ...], expected: Split
) -> None:
    con = connect(owner / "lab.duckdb")
    for table in {"enemy_buff_pulls", "enemy_positions"} & set(lacked):
        con.execute(f"DELETE FROM {table}")
        con.execute(FILLED[table])
    con.close()
    without(owner, CODE, 30)
    change(officer, *(
        f"DELETE FROM {table} WHERE report_code = '{CODE}' AND fight_id = 22" for table in lacked
    ))
    sent(owner, bucket)

    assert sent(officer, bucket, only=[CODE]).split == (expected,)


def test_a_pull_that_is_not_here_is_provisioned_before_its_enemies_are_asked_for(
    owner: Path, officer: Path, bucket: Bucket
) -> None:
    """Provisioning it brings the places of its enemies, and never their buffs."""
    change(owner, "DELETE FROM enemy_buff_pulls", "DELETE FROM enemy_positions",
           FILLED["enemy_buff_pulls"], FILLED["enemy_positions"])
    without(owner, CODE, 30)
    without(officer, CODE, 22)
    sent(owner, bucket)

    [split] = sent(officer, bucket, only=[CODE]).split

    assert split == Split(CODE, provision=True, enemies=(22,))
    change(owner, "DELETE FROM enemy_buff_pulls")
    bucket.remove(bucket.names(TOP))
    sent(owner, bucket)
    assert sent(officer, bucket, only=[CODE]).split == (Split(CODE, provision=True, enemies=()),)


def test_a_night_held_there_as_ours_and_here_as_another_guild_s_is_counted(
    owner: Path, officer: Path, bucket: Bucket
) -> None:
    change(owner, f"UPDATE fights SET side = 'ours' WHERE report_code = '{ONE}'")
    sent(owner, bucket)
    before = manifest_of(bucket).report(ONE)

    exported = sent(officer, bucket)

    assert (exported.others, exported.held_as_ours) == (0, 1)
    assert manifest_of(bucket).report(ONE) == before
    assert sent(owner, bucket).held_as_ours == 0


@pytest.mark.parametrize("table", sorted(set(READ) - {"fights"}))
def test_a_night_read_without_a_stream_does_not_replace_the_one_read_with_it(
    owner: Path, officer: Path, bucket: Bucket, table: str
) -> None:
    held = f"SELECT count(*) FROM {table} WHERE report_code = '{CODE}'"
    con = connect(owner / "lab.duckdb")
    if con.execute(held).fetchall() == [(0,)]:
        con.execute(FILLED[table])
    con.close()
    change(officer, f"DELETE FROM {table}")
    sent(owner, bucket)
    before = manifest_of(bucket).report(CODE)

    exported = sent(officer, bucket, only=[CODE])

    assert (exported.ours, exported.fuller) == (0, 1)
    assert manifest_of(bucket).report(CODE) == before


@pytest.mark.parametrize("table", ["mechanic_pulls", "upkeep_pulls", "enemy_buff_pulls"])
def test_a_night_read_by_an_earlier_version_does_not_replace_one_read_by_a_later(
    owner: Path, officer: Path, bucket: Bucket, monkeypatch: pytest.MonkeyPatch, table: str
) -> None:
    """This code reads at the third version, and neither base was loaded again since."""
    for version in ("UPKEEP_VERSION", "ENEMY_BUFF_VERSION"):
        monkeypatch.setattr(bands, version, 3)
    monkeypatch.setattr(mechanics.named("eggs"), "version", 3)
    for lab in (owner, officer):
        change(lab, *([FILLED[table]] if table in FILLED else []))
    change(owner, f"UPDATE {table} SET version = version + 1")
    sent(owner, bucket)

    assert sent(officer, bucket, only=[CODE]).fuller == 1
    change(officer, f"UPDATE {table} SET version = version + 2")
    assert sent(officer, bucket, only=[CODE]).ours == 1


@pytest.mark.parametrize("adds", [False, True], ids=["nothing of its own", "a pull to add"])
@pytest.mark.parametrize("side", ["ours", "ours here alone", "others"])
@pytest.mark.parametrize("table", ["mechanic_pulls", "upkeep_pulls", "enemy_buff_pulls"])
def test_a_report_a_later_version_read_a_part_of_is_left_to_a_later_wowperf(
    owner: Path, officer: Path, bucket: Bucket, table: str, side: str, adds: bool
) -> None:
    """The manifest does not say it: a mechanic with no row of its own is not named there, nor
    is the version of the bands."""
    code = CODE if side == "ours" else BOTH
    if table in FILLED:
        change(owner, FILLED[table].replace(CODE, code))
    change(owner, f"UPDATE {table} SET version = version + 1")
    if side == "ours here alone":
        change(officer, f"UPDATE fights SET side = 'ours' WHERE report_code = '{code}'")
    if adds:
        without(owner, code, 30)
    sent(owner, bucket)
    before = manifest_of(bucket).report(code)
    change(officer, "UPDATE deaths SET killer_id = 2")

    exported = sent(officer, bucket, only=[code])

    assert (exported.later, exported.fuller, exported.split) == (1, 0, ())
    assert manifest_of(bucket).report(code) == before


def test_the_kills_of_two_bases_in_one_report_are_sent_as_one(
    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
) -> None:
    without(owner, BOTH, 22)
    without(officer, BOTH, 30)
    # Each names a spell the other does not, as two readings of other pulls do.
    for lab, spell in ((owner, 41), (officer, 42)):
        change(lab, f"INSERT INTO abilities BY NAME SELECT '{BOTH}' AS report_code, "
               f"{spell} AS ability_id, 'Spell' AS name")
    sent(owner, bucket)

    assert sent(officer, bucket).others == 1

    mirror = tmp_path / "mirror"
    assert asked(bucket, mirror, PULLS) == EVERY_PULL
    named = f"SELECT ability_id FROM abilities WHERE report_code = '{BOTH}' AND name = 'Spell'"
    assert sorted(asked(bucket, mirror, named)) == [(41,), (42,)]
    [there] = [each for each in manifest_of(bucket).reports if each.report_code == BOTH]
    assert (there.pulls, there.encounters) == (2, (TWINS, ULATEK))
    # Neither has anything to add any more, whatever its own rows are.
    before = manifest_of(bucket)
    assert sent(owner, bucket)[:3] == sent(officer, bucket)[:3] == (0, 0, 0)
    assert manifest_of(bucket) == before


def with_another_version_s_eggs(lab: Path) -> None:
    """Give a base the eggs' table as another version of the mechanic made it, which waits for a
    load."""
    change(
        lab, "DROP VIEW IF EXISTS egg_carriers", "DROP TABLE eggs",
        "CREATE TABLE eggs (report_code VARCHAR, fight_id INTEGER, former INTEGER)",
    )


@pytest.mark.parametrize("adds", [False, True], ids=["nothing to add", "a pull to add"])
def test_a_base_not_loaded_again_hides_no_mechanic_of_another_guild_s_kill(
    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path, adds: bool
) -> None:
    """The sender's own eggs are left out, and the bucket's have to stay readable."""
    version = mechanics.named("eggs").version
    change(owner, f"INSERT INTO eggs (report_code, fight_id) VALUES ('{BOTH}', 22)",
           f"INSERT INTO mechanic_pulls VALUES ('{BOTH}', 22, 'eggs', {version})")
    if adds:
        without(owner, BOTH, 30)
    sent(owner, bucket)
    before = manifest_of(bucket)
    with_another_version_s_eggs(officer)

    exported = sent(officer, bucket)

    if adds:
        assert exported.others == 1
    else:
        assert exported[:3] == (0, 0, 0) and manifest_of(bucket) == before
    mirror = tmp_path / "mirror"
    assert asked(bucket, mirror, PULLS) == EVERY_PULL
    eggs = "SELECT report_code, fight_id FROM eggs"
    assert asked(bucket, mirror, eggs) == [(BOTH, 22)]


def test_a_kill_comes_whole_from_the_side_that_read_more_of_it(
    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
) -> None:
    change(owner, "DELETE FROM detail_pulls", "UPDATE deaths SET killer_id = 1")
    change(officer, "UPDATE deaths SET killer_id = 2")
    sent(owner, bucket)
    sent(officer, bucket)
    sent(owner, bucket)

    killers = (
        f"SELECT DISTINCT killer_id FROM deaths WHERE report_code = '{ONE}'"
    )
    assert asked(bucket, tmp_path / "mirror", killers) == [(2,)]


def test_a_kill_either_side_drew_is_a_reference_by_its_earliest_draw(
    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
) -> None:
    earlier, later = "2026-12-01T00:00:00+00:00", "2026-12-02T00:00:00+00:00"
    change(owner, f"DELETE FROM reference_kills WHERE report_code = '{ONE}'",
           f"UPDATE reference_kills SET first_drawn_at = '{later}'")
    change(officer, f"UPDATE reference_kills SET first_drawn_at = '{earlier}'")
    drawn = "SELECT report_code, fight_id, first_drawn_at FROM reference_kills ORDER BY ALL"
    sent(owner, bucket)
    sent(officer, bucket)

    found = asked(bucket, tmp_path / "mirror", drawn)

    assert {code for code, _, _ in found} == {BOTH, ONE}
    assert {when for _, _, when in found} == {earlier}
    assert sent(owner, bucket)[:3] == (0, 0, 0)


def test_the_kill_boards_of_two_bases_are_sent_as_one(
    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
) -> None:
    change(owner, f"DELETE FROM guild_first_kills WHERE encounter_id = {ULATEK}",
           "UPDATE guild_first_kills SET kill_start_ms = 5")
    change(officer, "UPDATE guild_first_kills SET kill_start_ms = 7")
    sent(owner, bucket)

    assert sent(officer, bucket).board_sent

    oldest = "SELECT DISTINCT encounter_id, kill_start_ms FROM guild_first_kills ORDER BY ALL"
    assert asked(bucket, tmp_path / "mirror", oldest) == [(TWINS, 5), (ULATEK, 7)]
    assert not sent(owner, bucket).board_sent


@pytest.mark.parametrize("code", [ONE, CODE], ids=["another guild's", "ours"])
def test_a_report_read_by_a_later_mechanic_is_left_as_it_is(
    owner: Path, officer: Path, bucket: Bucket, monkeypatch: pytest.MonkeyPatch, code: str
) -> None:
    eggs = mechanics.named("eggs")
    change(owner, f"INSERT INTO eggs (report_code, fight_id) VALUES ('{code}', 22)")
    monkeypatch.setattr(eggs, "version", eggs.version + 1)
    sent(owner, bucket)
    monkeypatch.undo()
    before = manifest_of(bucket).report(code)
    change(officer, "UPDATE deaths SET killer_id = 2")

    exported = sent(officer, bucket, only=[code])

    assert (exported.later, exported.fuller, exported.split) == (1, 0, ())
    assert manifest_of(bucket).report(code) == before


def test_a_report_a_later_wowperf_wrote_is_left_alone_whatever_side_it_is_on(
    owner: Path, officer: Path, bucket: Bucket, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The bucket holds it as another guild's, and this machine as ours."""
    eggs = mechanics.named("eggs")
    change(owner, f"INSERT INTO eggs (report_code, fight_id) VALUES ('{ONE}', 22)")
    monkeypatch.setattr(eggs, "version", eggs.version + 1)
    sent(owner, bucket)
    monkeypatch.undo()
    before = manifest_of(bucket).report(ONE)
    change(officer, f"UPDATE fights SET side = 'ours' WHERE report_code = '{ONE}'")

    exported = sent(officer, bucket, only=[ONE])

    assert (exported.ours, exported.later) == (0, 1)
    assert manifest_of(bucket).report(ONE) == before


def test_kill_boards_with_a_table_this_code_does_not_declare_are_left_as_they_are(
    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
) -> None:
    sent(owner, bucket)
    there = manifest_of(bucket).board
    assert there is not None
    added = tmp_path / "glimmers.parquet"
    added.write_bytes(b"rows of a later wowperf")
    bucket.send({f"{TOP}/{there.folder}/glimmers.parquet": added})
    change_manifest(bucket, SCHEMA_VERSION, lambda manifest: manifest.model_copy(update={
        "board": there.model_copy(update={"tables": (*there.tables, "glimmers")})
    }))
    before = manifest_of(bucket).board
    change(officer, "UPDATE guild_first_kills SET kill_start_ms = 7")

    exported = sent(officer, bucket)

    assert (exported.board_sent, exported.later) == (False, 1)
    assert manifest_of(bucket).board == before


@pytest.mark.parametrize(
    ("lacked", "fuller", "split"),
    [((), 1, ()), (("upkeep_pulls",), 0, (Split(CODE, provision=True, enemies=()),))],
    ids=["nothing of its own", "a stream the bucket lacks"],
)
def test_a_night_does_not_drop_a_mechanic_an_earlier_version_read(
    owner: Path, officer: Path, bucket: Bucket, monkeypatch: pytest.MonkeyPatch,
    lacked: tuple[str, ...], fuller: int, split: tuple[Split, ...],
) -> None:
    """The sender has no eggs read for the night, and a later version of the mechanic."""
    change(owner, f"INSERT INTO eggs (report_code, fight_id) VALUES ('{CODE}', 22)",
           FILLED["mechanic_pulls"], *(f"DELETE FROM {table}" for table in lacked))
    change(officer, "UPDATE deaths SET killer_id = 2")
    sent(owner, bucket)
    before = manifest_of(bucket).report(CODE)
    eggs = mechanics.named("eggs")
    monkeypatch.setattr(eggs, "version", eggs.version + 1)

    exported = sent(officer, bucket, only=[CODE])

    assert (exported.ours, exported.fuller, exported.split) == (0, fuller, split)
    assert manifest_of(bucket).report(CODE) == before


@pytest.mark.parametrize("code", [ONE, CODE], ids=["another guild's", "ours"])
def test_a_report_with_a_table_this_code_does_not_declare_is_left_as_it_is(
    owner: Path, officer: Path, bucket: Bucket, code: str, tmp_path: Path
) -> None:
    sent(owner, bucket)
    there = manifest_of(bucket).report(code)
    assert there is not None
    added = tmp_path / "glimmers.parquet"
    added.write_bytes(b"rows of a later wowperf")
    bucket.send({f"{TOP}/{there.folder}/glimmers.parquet": added})

    def widened(manifest: Manifest) -> Manifest:
        return manifest.model_copy(update={"reports": tuple(
            each.model_copy(update={"tables": (*each.tables, "glimmers")})
            if each.report_code == code else each
            for each in manifest.reports
        )})

    change_manifest(bucket, SCHEMA_VERSION, widened)
    before = manifest_of(bucket).report(code)
    change(officer, "UPDATE deaths SET killer_id = 2")

    exported = sent(officer, bucket, only=[code])

    assert (exported.later, exported.fuller, exported.split) == (1, 0, ())
    assert manifest_of(bucket).report(code) == before


# A purge that lasts.


def fetched_again(lab: Path, when: datetime) -> None:
    """Date every answer and every draw of other guilds' in a raw store."""
    raw = RawStore(lab / "raw")
    for code in raw.reports("others"):
        for path in (lab / "raw" / "others" / code).rglob("*.json*"):
            document = raw.document("others", path)
            assert document is not None
            responses = [{**each, "fetched_at": when.isoformat()} for each in document["responses"]]
            raw._write(path, document["query"], responses)
    for _, directory in raw.draw_directories():
        for draw in directory.iterdir():
            draw.rename(directory / when.strftime("%Y%m%dT%H%M%S%fZ"))


def of_theirs(bucket: Bucket) -> list[str]:
    return [name for name in bucket.names(TOP) if "/others/" in name or "/board/" in name]


def test_what_was_purged_does_not_come_back_with_another_s_export(
    owner: Path, officer: Path, bucket: Bucket
) -> None:
    sent(owner, bucket)
    withdraw(bucket)

    exported = sent(officer, bucket)

    assert (exported.others, exported.board_sent) == (0, False)
    assert [(each.encounter_id, each.kills) for each in exported.held_back] == [
        (TWINS, 2), (ULATEK, 1),
    ]
    assert of_theirs(bucket) == []


def test_a_kill_fetched_again_after_a_purge_is_sent(
    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
) -> None:
    sent(owner, bucket)
    withdraw(bucket)
    fetched_again(officer, LATER)

    exported = sent(officer, bucket)

    assert (exported.others, exported.board_sent, exported.held_back) == (2, True, ())
    assert asked(bucket, tmp_path / "mirror", PULLS) == EVERY_PULL


def test_a_kill_with_no_raw_file_here_is_not_sent_after_a_purge(
    officer: Path, bucket: Bucket
) -> None:
    withdraw(bucket)
    fetched_again(officer, LATER)
    shutil.rmtree(officer / "raw" / "others" / ONE)

    exported = sent(officer, bucket)

    assert [(each.encounter_id, each.kills) for each in exported.held_back] == [(TWINS, 1)]
    assert {each.report_code for each in manifest_of(bucket).theirs()} == {BOTH}


def test_a_purge_at_one_boss_lets_the_kills_of_the_others_go(
    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
) -> None:
    sent(owner, bucket)
    withdraw(bucket, TWINS)

    exported = sent(officer, bucket)

    assert exported.others == 1 and exported.board_sent
    mirror = tmp_path / "mirror"
    kills = "SELECT report_code, fight_id FROM fights WHERE side = 'others'"
    assert asked(bucket, mirror, kills) == [(BOTH, 30)]
    assert asked(bucket, mirror, "SELECT DISTINCT encounter_id FROM guild_first_kills") == [
        (ULATEK,)
    ]
    assert sent(owner, bucket)[:4] == (0, 0, 0, False)


def test_a_purge_of_one_boss_leaves_the_others_purges_remembered(bucket: Bucket) -> None:
    withdraw(bucket, TWINS)
    twins = manifest_of(bucket).purged_at(TWINS)
    withdraw(bucket, ULATEK)

    assert twins is not None and manifest_of(bucket).purged_at(TWINS) == twins
    assert manifest_of(bucket).purged_at(1) is None

    withdraw(bucket)
    [purge] = manifest_of(bucket).withdrawn
    assert purge.encounter_id is None and purge.at > twins


def test_a_kill_fetched_between_two_purges_that_both_bind_it_stays_out(
    officer: Path, bucket: Bucket
) -> None:
    """A purge of every boss, then one at a boss: the last of the two is the one that counts."""
    withdraw(bucket)
    first = manifest_of(bucket).purged_at(TWINS)
    assert first is not None
    between = first + timedelta(milliseconds=5)
    while datetime.now(UTC) <= between + timedelta(milliseconds=5):
        time.sleep(0.001)
    withdraw(bucket, TWINS)
    fetched_again(officer, between)

    exported = sent(officer, bucket)

    last = manifest_of(bucket).purged_at(TWINS)
    assert last is not None and last > between
    assert exported.held_back == ((TWINS, 2, last),)
    assert manifest_of(bucket).purged_at(ULATEK) == first
    [kept] = manifest_of(bucket).theirs()
    assert (kept.report_code, kept.pulls, kept.encounters) == (BOTH, 1, (ULATEK,))


def test_the_kills_held_back_by_two_purges_are_said_with_the_date_of_the_last(
    officer: Path, bucket: Bucket
) -> None:
    """The second comes while the export is running, between the two reports with a kill."""
    withdraw(bucket, TWINS)
    first = manifest_of(bucket).purged_at(TWINS)

    def purged_again(line: str) -> None:
        if line == "report 2 of 3 done":
            time.sleep(0.01)
            withdraw(bucket, TWINS)

    exported = sent(officer, bucket, say=purged_again)

    last = manifest_of(bucket).purged_at(TWINS)
    assert first is not None and last is not None and last > first
    assert exported.held_back == ((TWINS, 2, last),)


def test_a_new_schema_version_starts_with_the_purges_of_the_one_before(
    officer: Path, bucket: Bucket, monkeypatch: pytest.MonkeyPatch
) -> None:
    earlier = Manifest(schema_version=SCHEMA_VERSION - 1, written_at="")
    withdraw(bucket)
    purge = manifest_of(bucket).withdrawn
    bucket.remove(bucket.names(TOP))
    bucket.write(
        f"v{SCHEMA_VERSION - 1}/manifest.json",
        earlier.model_copy(update={"withdrawn": purge}).model_dump_json().encode(),
    )

    assert sent(officer, bucket).others == 0

    assert manifest_of(bucket).withdrawn == purge


def test_a_schema_version_removed_by_hand_and_sent_again_remembers_what_a_later_one_does(
    officer: Path, bucket: Bucket
) -> None:
    """Whoever sends still has this version's wowperf, and the purge was made at both."""
    later = SCHEMA_VERSION + 1
    bucket.write(
        f"v{later}/manifest.json",
        Manifest(schema_version=later, written_at="").model_dump_json().encode(),
    )
    withdraw(bucket)
    purge = read_manifest(bucket, later)
    assert purge is not None and purge.withdrawn
    bucket.remove(bucket.names(TOP))

    assert sent(officer, bucket).others == 0

    assert manifest_of(bucket).withdrawn == purge.withdrawn


# Others at the same time.


class Interrupted(FolderBucket):
    """Lets somebody else do something whole, once, just before the n-th call."""

    def __init__(self, folder: Path, at: int, meanwhile: Callable[[], object]) -> None:
        super().__init__(LocalStore(str(folder), mkdir=True))
        self._left, self._meanwhile = at, meanwhile

    @property
    def reached(self) -> bool:
        return self._left <= 0

    def _step(self) -> None:
        self._left -= 1
        if self._left == 0:
            self._meanwhile()

    def read_tagged(self, name: str) -> tuple[bytes, str] | None:
        self._step()
        return super().read_tagged(name)

    def write_over(self, name: str, content: bytes, tag: str | None) -> bool:
        self._step()
        return super().write_over(name, content, tag)

    def send(self, files: Mapping[str, Path]) -> None:
        self._step()
        super().send(files)

    def fetch(self, files: Mapping[str, Path]) -> None:
        self._step()
        super().fetch(files)

    def names(self, folder: str) -> list[str]:
        self._step()
        return super().names(folder)

    def dates(self, folder: str) -> dict[str, datetime]:
        self._step()
        return super().dates(folder)

    def remove(self, names: Sequence[str]) -> None:
        self._step()
        super().remove(names)


def whole(bucket: Bucket) -> None:
    """Every file the manifest names is there."""
    manifest, there = manifest_of(bucket), set(bucket.names(TOP))
    named = [(each.folder, each.tables) for each in manifest.reports]
    if manifest.board is not None:
        named.append((manifest.board.folder, manifest.board.tables))
    for folder, tables in named:
        assert {f"{TOP}/{folder}/{table}.parquet" for table in tables} <= there


def each_step(
    tmp_path: Path, act: Callable[[Bucket], object], meanwhile: Callable[[Bucket], object],
    start: Callable[[Bucket], object] = lambda _: None,
) -> Iterator[Bucket]:
    """The bucket after `act`, with `meanwhile` done whole just before each of its calls."""
    first = tmp_path / "start"
    first.mkdir()
    start(FolderBucket(LocalStore(str(first))))
    for step in count(1):
        folder = tmp_path / f"step{step}"
        shutil.copytree(first, folder)
        bucket = FolderBucket(LocalStore(str(folder)))
        interrupted = Interrupted(folder, step, partial(meanwhile, bucket))
        act(interrupted)
        if not interrupted.reached:
            assert step > 4
            return
        whole(bucket)
        yield bucket
        shutil.rmtree(folder)


def test_an_export_at_any_step_of_another_loses_nothing_of_either(
    owner: Path, officer: Path, tmp_path: Path
) -> None:
    """The officer lacks one of our pulls, and each has a kill the other lacks."""
    without(officer, CODE, 30)
    without(owner, BOTH, 22)
    change(officer, f"DELETE FROM fights WHERE report_code = '{ONE}'")
    want = {(CODE, 2), (BOTH, 2), (ONE, 1)}

    for bucket in each_step(
        tmp_path, lambda one: sent(owner, one), lambda one: sent(officer, one)
    ):
        assert {(r.report_code, r.pulls) for r in manifest_of(bucket).reports} == want
        assert manifest_of(bucket).board is not None


def test_a_report_replaced_while_it_is_being_fetched_is_decided_again(
    built: Path, owner: Path, officer: Path, tmp_path: Path
) -> None:
    """The owner reads the poorer copies the officer sent, and the third, who has everything,
    replaces them and removes their files."""
    third = machine(built, tmp_path / "third")
    without(officer, CODE, 30)
    without(officer, BOTH, 30)
    without(owner, BOTH, 22)
    change(third, "UPDATE deaths SET killer_id = 3")

    for bucket in each_step(
        tmp_path, lambda one: sent(owner, one), lambda one: sent(third, one),
        start=lambda one: sent(officer, one),
    ):
        pulls = {r.report_code: r.pulls for r in manifest_of(bucket).reports}
        assert pulls == {CODE: 2, BOTH: 2, ONE: 1}


@pytest.mark.parametrize(
    ("days", "times", "while_sending"),
    [(0.4, 1, False), (0.6, 2, False), (1.2, 2, False), (1.2, 2, True)],
    ids=[
        "less than half a day", "more than half a day", "more than a day",
        "more than a day, as it sent",
    ],
)
def test_a_sender_that_slept_before_it_named_its_files_sends_them_again(
    owner: Path, officer: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, days: float,
    times: int, while_sending: bool,
) -> None:
    """An officer exports another report meanwhile, and their sweep removes what is a day old."""
    folder = tmp_path / "bucket"
    bucket = FolderBucket(LocalStore(str(folder), mkdir=True))
    slept = timedelta(0)

    class Clock(datetime):
        @classmethod
        def now(cls, tz: Any = None) -> Any:
            return datetime.now(tz) + slept

    monkeypatch.setattr("wowperf.lab.export.datetime", Clock)
    of_both: list[str] = []

    class Sleeps(FolderBucket):
        def send(self, files: Mapping[str, Path]) -> None:
            of_both.extend(name for name in files if BOTH in name and "/fights." in name)
            super().send(files)
            if while_sending:
                self._sleep()

        def write_over(self, name: str, content: bytes, tag: str | None) -> bool:
            if not while_sending:
                self._sleep()
            return super().write_over(name, content, tag)

        def _sleep(self) -> None:
            nonlocal slept
            if of_both and not slept:
                slept = timedelta(days=days)
                for path in folder.rglob("*.parquet"):
                    aged(folder, path.relative_to(folder).as_posix(), days)
                sent(officer, bucket, only=[ONE])

    exported = sent(owner, Sleeps(LocalStore(str(folder))), only=[CODE, BOTH])

    assert (exported.ours, exported.others) == (1, 1)
    whole(bucket)
    assert asked(bucket, tmp_path / "mirror", PULLS) == EVERY_PULL
    assert len(of_both) == len(set(of_both)) == times
    assert len({name.rpartition("/")[0] for name in bucket.names(TOP)} - {TOP}) == 3


def test_a_file_the_manifest_names_and_the_bucket_lost_is_said_at_once(
    owner: Path, officer: Path, bucket: Bucket
) -> None:
    sent(owner, bucket)
    there = manifest_of(bucket).report(CODE)
    assert there is not None
    bucket.remove([f"{TOP}/{there.folder}/fights.parquet"])
    change(officer, "UPDATE deaths SET killer_id = 3")

    with pytest.raises(BucketError, match="has just gone"):
        sent(officer, bucket)


def test_a_purge_at_any_step_of_an_export_leaves_no_kill_and_no_missing_file(
    owner: Path, tmp_path: Path
) -> None:
    for bucket in each_step(tmp_path, lambda one: sent(owner, one), withdraw):
        assert [each.report_code for each in manifest_of(bucket).reports] == [CODE]
        assert of_theirs(bucket) == []


def test_a_purge_that_finishes_another_at_any_step_of_an_export_leaves_no_missing_file(
    owner: Path, tmp_path: Path
) -> None:
    """It takes nothing out of the manifest and purges no boss: `cleared` alone says that files
    not named yet have gone."""
    cleared = set()

    for bucket in each_step(tmp_path, lambda one: sent(owner, one), finish_withdrawal):
        manifest = manifest_of(bucket)
        cleared.add(manifest.cleared is not None)
        assert manifest.withdrawn == ()
        assert {(r.report_code, r.pulls) for r in manifest.reports} == {
            (CODE, 2), (BOTH, 2), (ONE, 1),
        }

    assert cleared == {False, True}


def test_an_export_at_any_step_of_a_purge_leaves_no_kill_and_no_missing_file(
    owner: Path, officer: Path, tmp_path: Path
) -> None:
    for bucket in each_step(
        tmp_path, withdraw, lambda one: sent(officer, one), start=lambda one: sent(owner, one)
    ):
        assert [each.report_code for each in manifest_of(bucket).reports] == [CODE]
        assert of_theirs(bucket) == []


def test_kills_fetched_again_and_sent_at_any_step_of_a_purge_keep_their_files(
    owner: Path, officer: Path, tmp_path: Path
) -> None:
    """The officer sends the very rows the purge is taking out, which it may not remove again."""
    fetched_again(officer, LATER)
    kept = set()

    for bucket in each_step(
        tmp_path, withdraw, lambda one: sent(officer, one), start=lambda one: sent(owner, one)
    ):
        kept.add(len(manifest_of(bucket).theirs()))

    assert kept == {0, 2}


def test_exports_at_once_over_the_store_s_own_conditional_write_lose_nothing(
    built: Path, tmp_path: Path
) -> None:
    """The folder of the other tests judges the condition itself: this store does as R2 does."""
    store = MemoryStore()
    labs = [machine(built, tmp_path / name) for name in ("one", "two", "three")]
    without(labs[0], BOTH, 22)
    without(labs[1], BOTH, 30)
    without(labs[2], CODE, 22)

    with ThreadPoolExecutor(len(labs)) as pool:
        list(pool.map(lambda lab: sent(lab, Bucket(store)), labs))

    whole(Bucket(store))
    assert asked(Bucket(store), tmp_path / "mirror", PULLS) == EVERY_PULL


def test_a_write_that_landed_and_was_told_refused_is_not_done_twice(
    owner: Path, tmp_path: Path
) -> None:
    class AnswerLost(FolderBucket):
        def write_over(self, name: str, content: bytes, tag: str | None) -> bool:
            super().write_over(name, content, tag)
            return False

    bucket = AnswerLost(LocalStore(str(tmp_path / "bucket"), mkdir=True))

    exported = sent(owner, bucket)

    assert (exported.ours, exported.others, exported.board_sent) == (1, 2, True)
    folders = {name.rpartition("/")[0] for name in bucket.names(TOP)} - {TOP}
    assert len(folders) == 4


def test_a_manifest_others_keep_changing_is_given_up_and_said(
    bucket: Bucket, tmp_path: Path
) -> None:
    asked_for = []

    class Busy(FolderBucket):
        def write_over(self, name: str, content: bytes, tag: str | None) -> bool:
            asked_for.append(name)
            return False

    with pytest.raises(BucketError, match="somebody else is sending"):
        change_manifest(
            Busy(LocalStore(str(tmp_path / "bucket"))), SCHEMA_VERSION, lambda manifest: manifest
        )

    assert len(asked_for) == share.TRIES

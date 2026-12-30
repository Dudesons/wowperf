# ABOUTME: Behaviour tests for the lab's two bases read as one, and for what a page asks of a base.
# ABOUTME: Our night is on one side and the kills on the other, or a report is on both.

import subprocess
import sys
from collections.abc import Callable, Mapping
from pathlib import Path

import pytest
from obstore.store import LocalStore

from tests.lab.built_once import copy_of
from tests.lab.fixture import CODE
from tests.lab.holding import held
from tests.lab.rows import put
from tests.lab.shared_night import KILLS, build_kills_alone, build_night_alone, build_shared_night
from tests.lab.test_mirror import content, send
from tests.lab.two_sides import TWINS, ULATEK
from wowperf.lab import bases, mechanics
from wowperf.lab.bases import (
    Asks,
    Coverage,
    asks_boss,
    asks_night,
    asks_player,
    from_local,
    look,
    open_both,
)
from wowperf.lab.bucket import Bucket
from wowperf.lab.database import Connection
from wowperf.lab.mirror import bring_up_to_date
from wowperf.lab.raw_store import Side
from wowperf.lab.share import Manifest, Shared
from wowperf.lab.store import (
    SCHEMA_VERSION,
    SchemaOutdated,
    StoreError,
    connect,
    declared_tables,
    open_reading,
)


def a_lab(root: Path, build: Callable[[Path], None]) -> Path:
    root.mkdir()
    copy_of(build, root)
    return root / "lab.duckdb"


def both(database: Path, sent: Path, root: Path) -> Connection:
    """`database` and the export of `sent`, read as one."""
    bucket = Bucket(LocalStore(str(root / "bucket"), mkdir=True))
    send(sent, bucket)
    mirror = root / "mirror"
    return open_both(mirror, bring_up_to_date(bucket, mirror).manifest, database)


@pytest.mark.parametrize("here", ["the night", "the kills", "all of it"])
def test_the_two_read_as_the_base_that_holds_everything(tmp_path: Path, here: str) -> None:
    whole = a_lab(tmp_path / "whole", build_shared_night)
    night = a_lab(tmp_path / "night", build_night_alone)
    kills = a_lab(tmp_path / "kills", build_kills_alone)
    local, sent = {
        "the night": (night, kills), "the kills": (kills, night), "all of it": (whole, whole),
    }[here]

    con, alone = both(local, sent, tmp_path), open_reading(whole)
    try:
        for table in declared_tables():
            assert content(con, table) == content(alone, table), table
        for view in ("reference_pulls", "wipe_summary", "death_detail"):
            assert content(con, view) == content(alone, view), view
    finally:
        con.close()
        alone.close()


def manifest_of(*reports: tuple[Side, int]) -> Manifest:
    """A manifest that names report `r` once, on that side with that many pulls, or not at all."""
    return Manifest(
        schema_version=SCHEMA_VERSION, written_at="2026-12-30T10:00:00+00:00", board=None,
        reports=tuple(
            Shared(
                report_code="r", side=side, digest="d", folder=f"{side}/r/d", pulls=pulls,
                encounters=(TWINS,), mechanics={}, tables=("fights",),
            )
            for side, pulls in reports
        ),
    )


@pytest.mark.parametrize(("local", "shared", "here"), [
    ((True, 2), None, True),
    ((True, 2), ("ours", 2), True),
    ((True, 1), ("ours", 2), False),
    ((True, 3), ("ours", 2), True),
    ((True, 1), ("others", 9), True),
    ((False, 9), ("ours", 1), False),
    ((False, 1), ("others", 1), True),
])
def test_a_report_is_read_from_one_side_ours_first_then_the_fuller_then_here(
    local: tuple[bool, int], shared: tuple[Side, int] | None, here: bool
) -> None:
    manifest = manifest_of() if shared is None else manifest_of(shared)

    assert from_local({"r": local}, manifest) == (frozenset({"r"}) if here else frozenset())


def test_the_boards_keep_each_guild_s_oldest_kill_and_one_name_a_partition(tmp_path: Path) -> None:
    here = a_lab(tmp_path / "here", build_shared_night)
    there = a_lab(tmp_path / "there", build_shared_night)
    for database, start, name in ((here, 5, "ours"), (there, 9, "theirs")):
        con = connect(database)
        con.execute("DELETE FROM guild_first_kills")
        con.execute("DELETE FROM partitions")
        con.execute("INSERT INTO guild_first_kills VALUES (?, 4, 2, 20, 77, ?)", [TWINS, start])
        con.execute("INSERT INTO partitions VALUES (?, 2, ?)", [TWINS, name])
        con.close()

    con = both(here, there, tmp_path)
    try:
        assert con.execute("SELECT guild_id, kill_start_ms FROM guild_first_kills").fetchall() == [
            (77, 5)
        ]
        assert con.execute("SELECT name FROM partitions").fetchall() == [("theirs",)]
    finally:
        con.close()


def refused_while_held(database: Path) -> bool:
    """Whether another process is refused to open `database` to write, at this moment."""
    probe = subprocess.run(
        [sys.executable, "-c", "import sys, duckdb; duckdb.connect(sys.argv[1])", str(database)],
        capture_output=True,
    )
    return probe.returncode != 0


def test_the_local_base_is_held_from_the_decision_to_the_end(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    here = a_lab(tmp_path / "here", build_night_alone)
    there = a_lab(tmp_path / "there", build_kills_alone)
    refused: list[bool] = []
    decide = bases.from_local

    def deciding(local: Mapping[str, tuple[bool, int]], manifest: Manifest) -> frozenset[str]:
        refused.append(refused_while_held(here))
        return decide(local, manifest)

    monkeypatch.setattr(bases, "from_local", deciding)
    con = both(here, there, tmp_path)
    try:
        refused.append(refused_while_held(here))
    finally:
        con.close()

    assert refused == [True, True]


def test_a_mechanic_s_tables_of_another_shape_here_are_left_out(tmp_path: Path) -> None:
    eggs = next(mechanic for mechanic in mechanics.MECHANICS if "eggs" in mechanic.tables)
    here = a_lab(tmp_path / "here", build_night_alone)
    there = a_lab(tmp_path / "there", build_kills_alone)
    rows = {
        "debuffs": {
            "report_code": CODE, "fight_id": 1, "seq": 1, "ts": 1_000,
            "event_type": "applydebuff", "ability_id": 900, "source_id": 701, "target_id": 11,
        },
        "eggs": {
            "report_code": CODE, "fight_id": 1, "series": 1, "carrier_id": 11,
            "applied_ms": 10_000, "end_ms": 20_000, "outcome": "hatched",
        },
        "eggs_hatched_after_stage_one": {
            "report_code": CODE, "fight_id": 1, "carrier_id": 11, "applied_ms": 10_000,
        },
    }
    assert set(rows) == set(eggs.tables)
    con = connect(here)
    for table, row in rows.items():
        put(con, table, row)
    con.close()

    con = both(here, there, tmp_path)
    try:
        for table in eggs.tables:
            assert con.execute(f"SELECT count(*) FROM {table}").fetchone() == (1,), table
    finally:
        con.close()

    con = connect(here)
    con.execute("DROP VIEW IF EXISTS egg_outcomes CASCADE")
    con.execute("ALTER TABLE eggs ADD COLUMN another INTEGER")
    con.close()

    con = both(here, there, tmp_path)
    try:
        for table in eggs.tables:
            assert con.execute(f"SELECT count(*) FROM {table}").fetchone() == (0,), table
        assert con.execute("SELECT count(*) FROM fights").fetchone() == (5,)
    finally:
        con.close()


def test_a_local_base_of_another_schema_version_is_refused(tmp_path: Path) -> None:
    here = a_lab(tmp_path / "here", build_night_alone)
    con = connect(here)
    con.execute("UPDATE lab_schema SET version = 1")
    con.close()

    with pytest.raises(SchemaOutdated, match="schema version 1"):
        both(here, a_lab(tmp_path / "there", build_kills_alone), tmp_path)


def test_a_local_base_held_by_a_load_is_waited_for(tmp_path: Path) -> None:
    here = a_lab(tmp_path / "here", build_night_alone)
    there = a_lab(tmp_path / "there", build_kills_alone)

    with held(here, "writing", 1):
        con = both(here, there, tmp_path)

    assert con.execute("SELECT count(*) FROM fights").fetchone() == (5,)
    con.close()


ASKED: dict[str, tuple[Asks, Coverage, Coverage, Coverage]] = {
    "a night": (
        asks_night(CODE, TWINS), Coverage.ENOUGH, Coverage.OURS_ALONE, Coverage.NOTHING
    ),
    "a night read beside nothing": (
        asks_night(CODE, TWINS, kills=False), Coverage.ENOUGH, Coverage.ENOUGH, Coverage.NOTHING
    ),
    "a night of two bosses, none named": (
        asks_night(CODE, None), Coverage.ENOUGH, Coverage.ENOUGH, Coverage.NOTHING
    ),
    "a boss the night does not hold": (
        asks_night(CODE, 99), Coverage.NOTHING, Coverage.NOTHING, Coverage.NOTHING
    ),
    "a boss no kill was drawn of": (
        asks_night(CODE, ULATEK), Coverage.OURS_ALONE, Coverage.OURS_ALONE, Coverage.NOTHING
    ),
    "a raider": (
        asks_player("Emberkin", TWINS, None),
        Coverage.ENOUGH, Coverage.OURS_ALONE, Coverage.NOTHING,
    ),
    "a raider on another night": (
        asks_player("Emberkin", TWINS, "elsewhere"),
        Coverage.NOTHING, Coverage.NOTHING, Coverage.NOTHING,
    ),
    "a boss": (
        asks_boss(TWINS, None, None), Coverage.ENOUGH, Coverage.OURS_ALONE, Coverage.NOTHING
    ),
    "a boss we pulled, near a level, which the page refuses": (
        asks_boss(TWINS, 4, 700.0), Coverage.ENOUGH, Coverage.ENOUGH, Coverage.NOTHING
    ),
    "a boss at a difficulty we have no pull at, near a level": (
        asks_boss(TWINS, 5, 700.0), Coverage.NOTHING, Coverage.NOTHING, Coverage.NOTHING
    ),
}


@pytest.mark.parametrize("asked", ASKED)
def test_a_base_says_how_much_of_a_page_it_holds(tmp_path: Path, asked: str) -> None:
    asks, whole, night, kills = ASKED[asked]

    assert look(a_lab(tmp_path / "whole", build_shared_night), asks) is whole
    assert look(a_lab(tmp_path / "night", build_night_alone), asks) is night
    assert look(a_lab(tmp_path / "kills", build_kills_alone), asks) is kills


def test_no_base_holds_nothing_and_none_is_made(tmp_path: Path) -> None:
    assert look(tmp_path / "lab.duckdb", asks_night(CODE, None)) is Coverage.NOTHING
    assert list(tmp_path.iterdir()) == []


def test_a_report_held_as_another_guild_s_is_no_night_of_ours(tmp_path: Path) -> None:
    whole = a_lab(tmp_path / "whole", build_shared_night)

    assert look(whole, asks_night(KILLS[0], TWINS)) is Coverage.NOTHING


def test_a_boss_we_never_pulled_is_read_from_its_kills_alone(tmp_path: Path) -> None:
    kills = a_lab(tmp_path / "kills", build_shared_night)
    con = connect(kills)
    con.execute("DELETE FROM fights WHERE side = 'ours' AND encounter_id = ?", [TWINS])
    con.close()

    assert look(kills, asks_boss(TWINS, None, None)) is Coverage.ENOUGH
    assert look(kills, asks_boss(TWINS, None, 700.0)) is Coverage.ENOUGH

    bare = a_lab(tmp_path / "bare", build_night_alone)
    con = connect(bare)
    con.execute("DELETE FROM fights WHERE side = 'ours' AND encounter_id = ?", [TWINS])
    con.close()

    assert look(bare, asks_boss(TWINS, None, None)) is Coverage.NOTHING
    assert look(bare, asks_boss(TWINS, None, 700.0)) is Coverage.NOTHING


def test_a_base_damaged_so_that_a_page_cannot_read_it_is_named_by_its_file(tmp_path: Path) -> None:
    database = a_lab(tmp_path / "damaged", build_shared_night)
    con = connect(database)
    con.execute("ALTER TABLE fights ALTER encounter_id TYPE VARCHAR")
    con.close()

    with pytest.raises(StoreError) as refused:
        look(database, asks_boss(TWINS, None, None))
    assert str(database) in str(refused.value)

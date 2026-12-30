# ABOUTME: The eggs as the load stores them: our debuffs raw, and each egg judged at load.
# ABOUTME: The fixture's Ula'tek pull carries three eggs and drops one, read back from DuckDB.

from pathlib import Path
from typing import Any

import pytest

from tests.lab.fixture import CAST_ROWS, CODE, LabApi, provisioned
from tests.lab.mechanics.eggs.shipped import ulatek_eggs
from tests.lab.rows import fight, put, stored_egg
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.judge import judge_pull, load_catalogue
from wowperf.lab.mechanics.eggs.mechanic import EGGS
from wowperf.lab.provision import fetch_pull, provision_report
from wowperf.lab.pull import PullStreams
from wowperf.lab.raw_store import RawStore, Side
from wowperf.lab.store import SCHEMA_VERSION, connect, load_into, load_report
from wowperf.storage.files import DamagedRawFile

SHELL, HATCH, CONTACT = 1307612, 1301268, 1307635
# The fixture's Ula'tek pull, fight 30, starts at 400 000; its first Stage One runs to 574 000.


def debuff(ability: int, target: int, at: int, kind: str = "applydebuff") -> dict[str, Any]:
    return {"timestamp": at, "type": kind, "sourceID": 701, "targetID": target,
            "abilityGameID": ability, "fight": 30}


EGG_DEBUFFS: list[dict[str, Any]] = [
    # Emberkin's first egg, hatched by contact on its delivery.
    debuff(SHELL, 11, 410_000),
    debuff(CONTACT, 11, 419_800),
    debuff(SHELL, 11, 420_000, "removedebuff"),
    debuff(HATCH, 11, 420_050),
    debuff(HATCH, 12, 420_050),
    # Stonewake's egg, delivered.
    debuff(SHELL, 12, 415_000),
    debuff(SHELL, 12, 430_000, "removedebuff"),
    # An egg left on the ground: a hatch no carry ends near.
    debuff(HATCH, 11, 440_000),
    debuff(HATCH, 12, 440_000, "refreshdebuff"),
    # Emberkin's second egg, applied 85 s after the first series' last application.
    debuff(SHELL, 11, 500_000),
    {**debuff(SHELL, 11, 505_000, "removedebuff"), "sourceInstance": 3, "stack": 2},
]


def mythic(**answers: Any) -> LabApi:
    """The fixture's API with fight 30 at Mythic, the difficulty the egg entry lists."""
    return LabApi(ulatek_difficulty=5, **answers)


def stored(tmp_path: Path, sql: str, api: LabApi | None = None) -> list[tuple[object, ...]]:
    """Run `sql` over the fixture's two pulls, provisioned from `api` and loaded."""
    store = provisioned(
        tmp_path / "raw", fight_ids=(22, 30), api=api or mythic(debuffs=EGG_DEBUFFS)
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        return con.execute(sql).fetchall()
    finally:
        con.close()


def load_mythic_eggs(tmp_path: Path) -> None:
    """The fixture's two pulls with their eggs, fight 30 at Mythic, loaded into
    `tmp_path`'s lab.duckdb."""
    store = provisioned(
        tmp_path / "raw", fight_ids=(22, 30),
        api=mythic(debuffs=EGG_DEBUFFS, casts=EGG_CASTS),
    )
    load_into(tmp_path / "lab.duckdb", store, "ours", CODE)


def file_ulatek_as_heroic(database: Path) -> None:
    """Change the stored difficulty of fight 30 alone: its eggs stay as they were judged."""
    con = connect(database)
    try:
        con.execute("UPDATE fights SET difficulty = 4 WHERE fight_id = 30")
    finally:
        con.close()


def test_the_debuffs_are_stored_raw_in_their_order(tmp_path: Path) -> None:
    rows = stored(
        tmp_path,
        "SELECT fight_id, seq, ts, event_type, ability_id, source_id, source_instance, "
        "target_id, target_instance, stack FROM debuffs ORDER BY fight_id, seq",
    )

    assert len(rows) == len(EGG_DEBUFFS)
    assert rows[0] == (30, 0, 410_000, "applydebuff", SHELL, 701, 0, 11, 0, None)
    assert rows[-1] == (30, 10, 505_000, "removedebuff", SHELL, 701, 3, 11, 0, 2)


def test_a_pull_at_a_boss_without_an_entry_stores_no_debuff_and_no_egg(tmp_path: Path) -> None:
    assert stored(
        tmp_path,
        "SELECT (SELECT count(*) FROM debuffs WHERE fight_id = 22), "
        "(SELECT count(*) FROM eggs WHERE fight_id = 22)",
    ) == [(0, 0)]


# --- The eggs judged at load


EGG_CASTS: list[dict[str, Any]] = [
    *CAST_ROWS,
    # Emberkin, half a second after taking the first shell: 9.9 yd east of the room's
    # centre and 20 yd north of it, in the quarter the shipped entry calls haut.
    {
        "type": "cast", "sourceID": 11, "targetID": -1, "abilityGameID": 900,
        "timestamp": 410_500, "resourceActor": 1, "hitPoints": 700_000,
        "maxHitPoints": 1_000_000, "x": 990, "y": 157_290,
    },
]


def test_each_egg_of_stage_one_is_stored_in_ms_from_the_pull_s_start(tmp_path: Path) -> None:
    rows = stored(
        tmp_path,
        "SELECT series, carrier_id, applied_ms, pickup_ms, pickup_x, pickup_y, quarter, "
        "also_quarters, end_ms, outcome, cause, cause_read FROM eggs WHERE fight_id = 30 "
        "ORDER BY series, end_ms",
        mythic(debuffs=EGG_DEBUFFS, casts=EGG_CASTS),
    )

    assert rows == [
        (1, 11, 10_000, 10_500, 9.9, 1572.9, "haut", [], 20_000, "hatched", "contact",
         "debuff"),
        (1, 12, 15_000, None, None, None, None, [], 30_000, "delivered", None, None),
        (1, None, None, None, None, None, None, [], 40_000, "ground", None, None),
        (2, 11, 100_000, None, None, None, None, [], 105_000, "delivered", None, None),
    ]


WAVE, VENOM = 1292403, 1297338

COLUMNS = (
    "series", "carrier_id", "applied_ms", "pickup_ms", "pickup_x", "pickup_y", "quarter",
    "also_quarters", "end_ms", "outcome", "cause", "cause_read",
)


def ulatek_pull(api: LabApi) -> PullStreams:
    return fetch_pull(api.source([]), CODE, 30, rules=load_boss_rules())


def egg_rows(api: LabApi, cut_ms: int) -> list[dict[str, Any]]:
    """The eggs of the fixture's Ula'tek pull as they would be stored, judged up to `cut_ms`."""
    pull = ulatek_pull(api)
    key = {"report_code": CODE, "fight_id": 30}
    return EGGS.rows(ulatek_eggs(), pull, pull.answers["eggs"], cut_ms, key)["eggs"]


def test_egg_rows_store_the_line_the_killing_blow_the_hit_and_the_loss() -> None:
    """Each egg's row, field by field, for the states the fixture's own pull does not reach:
    a pickup on the line keeps the quarter it borders, a lost egg says where its cause was
    read, and an egg still in hand at the loss keeps its carrier with no outcome read."""
    api = mythic(
        debuffs=[
            # Emberkin's egg, picked up 1.7 yd from the arm between haut and droite: delivered.
            debuff(SHELL, 11, 410_000),
            debuff(SHELL, 11, 420_000, "removedebuff"),
            # Stonewake's egg, its carrier killed by the venom 0.1 s after it ended.
            debuff(SHELL, 12, 430_000),
            debuff(SHELL, 12, 440_000, "removedebuff"),
            # Emberkin's egg, hatched as the tail's wave struck them, the debuff unread.
            debuff(SHELL, 11, 450_000),
            debuff(SHELL, 11, 460_000, "removedebuff"),
            debuff(HATCH, 11, 460_050),
            debuff(HATCH, 12, 460_050),
            # Stonewake's egg, still in hand when the pull is lost at 480 000.
            debuff(SHELL, 12, 470_000),
            debuff(SHELL, 12, 490_000, "removedebuff"),
        ],
        casts=[
            {
                "type": "cast", "sourceID": 11, "targetID": -1, "abilityGameID": 900,
                "timestamp": 410_500, "resourceActor": 1, "hitPoints": 700_000,
                "maxHitPoints": 1_000_000, "x": 1_276, "y": 156_822,
            },
        ],
        deaths=[
            {
                "type": "death", "sourceID": -1, "targetID": 12, "timestamp": 440_100,
                "killerID": 701, "killerInstance": 2, "killingAbilityGameID": VENOM,
            },
        ],
        hits=[
            {
                "type": "damage", "sourceID": 701, "targetID": 11, "abilityGameID": WAVE,
                "amount": 300, "unmitigatedAmount": 300, "absorbed": 0, "hitType": 1,
                "isAoE": False, "timestamp": 460_100,
            },
        ],
    )
    rows = egg_rows(api, 480_000)

    assert [(row["report_code"], row["fight_id"]) for row in rows] == [(CODE, 30)] * 4
    assert [tuple(row[column] for column in COLUMNS) for row in rows] == [
        (1, 11, 10_000, 10_500, 12.76, 1568.22, "haut", ["droite"], 20_000, "delivered",
         None, None),
        (1, 12, 30_000, None, None, None, None, [], 40_000, "carrier_died", "venom",
         "killing_blow"),
        (1, 11, 50_000, None, None, None, None, [], 60_000, "hatched", "wave", "hit"),
        (1, 12, 70_000, None, None, None, None, [], 90_000, "after_loss", None, None),
    ]


def test_a_lost_pull_s_eggs_are_judged_up_to_its_loss_at_load(tmp_path: Path) -> None:
    """Fight 30 lost at its fourth roster death, 24 s in: Stonewake's egg, ending 30 s in, is
    after the loss, and neither the ground egg at 40 s nor Emberkin's second egg counts."""
    deaths = [
        {
            "type": "death", "sourceID": -1, "targetID": target, "timestamp": at,
            "killerID": 701, "killerInstance": 2, "killingAbilityGameID": 900,
        }
        for target, at in ((11, 421_000), (12, 422_000), (11, 423_000), (12, 424_000))
    ]

    rows = stored(
        tmp_path,
        "SELECT carrier_id, end_ms, outcome FROM eggs WHERE fight_id = 30 ORDER BY series, end_ms",
        mythic(debuffs=EGG_DEBUFFS, deaths=deaths),
    )

    assert rows == [(11, 20_000, "hatched"), (12, 30_000, "after_loss")]


def test_a_hit_the_carrier_takes_places_their_pickup_as_a_cast_does() -> None:
    """The carrier placed by the shell's own tick, a hit they take, and by no cast."""
    api = mythic(
        debuffs=[debuff(SHELL, 11, 410_000), debuff(SHELL, 11, 420_000, "removedebuff")],
        casts=[],
        hits=[
            {
                "type": "damage", "sourceID": 701, "targetID": 11, "abilityGameID": 1307617,
                "amount": 300, "hitType": 1, "isAoE": False, "tick": True, "timestamp": 410_400,
                "resourceActor": 2, "hitPoints": 700_000, "maxHitPoints": 1_000_000,
                "x": 990, "y": 157_290,
            },
        ],
    )
    rows = egg_rows(api, 480_000)

    assert [(row["pickup_ms"], row["quarter"]) for row in rows] == [(10_400, "haut")]


def test_an_egg_hatched_after_stage_one_is_loaded_as_such(tmp_path: Path) -> None:
    """Emberkin's egg, held past Stage One's end at 574 000 and hatched on its delivery."""
    rows = stored(
        tmp_path,
        "SELECT carrier, end_ms, outcome, hatched_after_stage_one FROM egg_detail "
        "WHERE fight_id = 30 ORDER BY end_ms",
        mythic(
            debuffs=[
                debuff(SHELL, 12, 410_000),
                debuff(SHELL, 12, 420_000, "removedebuff"),
                debuff(SHELL, 11, 570_000),
                debuff(SHELL, 11, 574_500, "removedebuff"),
                debuff(HATCH, 11, 574_550),
                debuff(HATCH, 12, 574_550),
            ],
        ),
    )

    assert rows == [
        ("Stonewake", 20_000, "delivered", False),
        ("Emberkin", 174_500, "hatched", True),
    ]


def test_the_judge_reads_no_egg_at_a_difficulty_the_table_does_not_list() -> None:
    """The same debuffs, held by a pull that says it is Heroic: the judge itself leaves them,
    whatever the provisioner asked for."""
    pull = ulatek_pull(mythic(debuffs=EGG_DEBUFFS))
    encounter = pull.loaded.encounter.model_copy(update={"difficulty": 4})
    heroic = pull._replace(loaded=pull.loaded.model_copy(update={"encounter": encounter}))
    key = {"report_code": CODE, "fight_id": 30}

    judged = judge_pull(pull, load_catalogue(), key)

    assert len(judged["eggs"]) == 4
    assert judged["mechanic_pulls"] == [{**key, "mechanic": "eggs", "version": EGGS.version}]
    assert "eggs" not in judge_pull(heroic, load_catalogue(), key)
    assert judge_pull(heroic, load_catalogue(), key)["mechanic_pulls"] == []


def test_a_load_judges_the_eggs_again_from_the_raw_store(tmp_path: Path) -> None:
    store = provisioned(
        tmp_path / "raw", fight_ids=(30,), api=mythic(debuffs=EGG_DEBUFFS, casts=EGG_CASTS)
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        load_report(con, store, "ours", CODE)
        count = con.execute("SELECT count(*) FROM eggs").fetchall()
    finally:
        con.close()

    assert count == [(4,)]


def test_the_egg_tables_hold_the_declared_types(tmp_path: Path) -> None:
    con = connect(tmp_path / "lab.duckdb")
    try:
        types = dict(
            con.execute(
                "SELECT table_name || '.' || column_name, data_type "
                "FROM information_schema.columns WHERE table_name IN ('debuffs', 'eggs')"
            ).fetchall()
        )
    finally:
        con.close()

    assert types["debuffs.event_type"] == "VARCHAR"
    assert types["debuffs.ts"] == "BIGINT"
    assert types["eggs.also_quarters"] == "VARCHAR[]"
    assert types["eggs.pickup_x"] == "DOUBLE"
    assert types["eggs.end_ms"] == "BIGINT"


def test_a_database_without_the_late_hatch_table_gains_it_empty_on_opening(
    tmp_path: Path,
) -> None:
    """A file of the current version made before the table existed opens as it is: the table
    is added empty, and no egg reads as hatched after Stage One."""
    path = tmp_path / "lab.duckdb"
    con = connect(path)
    try:
        put(con, "fights", fight(1))
        put(con, "eggs", stored_egg(1, 1, 11, 20_000, "hatched"))
        con.execute("DROP TABLE eggs_hatched_after_stage_one")
    finally:
        con.close()

    con = connect(path)
    try:
        rows = con.execute("SELECT end_ms, hatched_after_stage_one FROM egg_detail").fetchall()
        version = con.execute("SELECT version FROM lab_schema").fetchall()
    finally:
        con.close()

    assert rows == [(20_000, False)]
    assert version == [(SCHEMA_VERSION,)]


SECOND = "def456"
"""A second report of ours: the fixture answers every report code with the same report."""


def mythic_pull(store: RawStore, code: str, side: Side = "ours") -> None:
    provision_report(
        mythic(debuffs=EGG_DEBUFFS).client(), store, code, fight_ids=(30,), side=side,
        sleep=lambda _: None,
    )


def two_nights(tmp_path: Path) -> tuple[RawStore, Path]:
    """The fixture's Mythic Ula'tek pull, provisioned and loaded under two report codes."""
    store, database = RawStore(tmp_path / "raw"), tmp_path / "lab.duckdb"
    for code in (CODE, SECOND):
        mythic_pull(store, code)
        load_into(database, store, "ours", code)
    return store, database


def rows_of(database: Path, sql: str) -> list[tuple[Any, ...]]:
    con = connect(database)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


READ = "SELECT report_code, mechanic, version FROM mechanic_pulls ORDER BY report_code"


def another_version_made_the_eggs(database: Path) -> None:
    """Their table as a version without a column this one's view names would have left it."""
    con = connect(database)
    con.execute("ALTER TABLE eggs DROP COLUMN cause")
    con.close()


def test_a_database_made_before_the_eggs_had_a_version_opens_and_keeps_them(
    tmp_path: Path,
) -> None:
    """A mechanic's tables raise the lab's schema no more, so a file of its version, 12, that
    lacks the table saying which pulls were read opens and gains it, empty, until a load
    fills it."""
    database = two_nights(tmp_path)[1]
    con = connect(database)
    con.execute("DROP TABLE mechanic_pulls")
    con.close()

    assert SCHEMA_VERSION == 12
    assert rows_of(database, "SELECT count(*) FROM mechanic_pulls") == [(0,)]
    assert rows_of(database, "SELECT count(*) FROM eggs") == [(8,)]


def test_a_load_records_which_version_of_the_eggs_read_each_pull(tmp_path: Path) -> None:
    _, database = two_nights(tmp_path)

    assert rows_of(database, READ) == [(CODE, "eggs", 1), (SECOND, "eggs", 1)]


def test_opening_leaves_another_version_s_tables_as_they_are(tmp_path: Path) -> None:
    _, database = two_nights(tmp_path)
    another_version_made_the_eggs(database)

    assert rows_of(database, "SELECT count(*) FROM eggs") == [(8,)]
    assert len(rows_of(database, READ)) == 2


def test_a_load_of_ours_makes_them_afresh_and_forgets_what_they_held(tmp_path: Path) -> None:
    """The other report's eggs went with the tables, so its pull is no longer recorded as
    read; its fight, and everything the base keeps of it, stays."""
    store, database = two_nights(tmp_path)
    another_version_made_the_eggs(database)

    summary = load_into(database, store, "ours", CODE)

    assert summary.replaced == ("eggs",)
    assert rows_of(database, READ) == [(CODE, "eggs", 1)]
    assert rows_of(database, "SELECT DISTINCT report_code FROM egg_detail") == [(CODE,)]
    assert rows_of(database, "SELECT count(*) FROM fights") == [(2,)]
    assert load_into(database, store, "ours", SECOND).replaced == ()


def test_a_load_that_fails_keeps_the_tables_it_was_replacing(tmp_path: Path) -> None:
    store, database = two_nights(tmp_path)
    another_version_made_the_eggs(database)
    (tmp_path / "raw" / "ours" / CODE / "30" / "Casts.json.gz").write_text("{", encoding="utf-8")

    with pytest.raises(DamagedRawFile):
        load_into(database, store, "ours", CODE)

    assert rows_of(database, "SELECT count(*) FROM eggs") == [(8,)]
    assert len(rows_of(database, READ)) == 2


def test_a_load_of_another_guild_s_kill_replaces_no_table_and_records_no_reading(
    tmp_path: Path,
) -> None:
    store, database = two_nights(tmp_path)
    another_version_made_the_eggs(database)
    mythic_pull(store, "refkillA", side="others")

    summary = load_into(database, store, "others", "refkillA")

    assert (summary.loaded, summary.unread, summary.replaced) == ((30,), (), ())
    assert rows_of(database, "SELECT count(*) FROM eggs") == [(8,)]
    assert len(rows_of(database, READ)) == 2

# ABOUTME: The eggs as the load stores them: our debuffs raw, and each egg judged at load.
# ABOUTME: The fixture's Ula'tek pull carries three eggs and drops one, read back from DuckDB.

from pathlib import Path
from typing import Any

from tests.lab.fixture import CODE, LabApi, provisioned
from wowperf.lab.store import connect, load_report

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
    # Emberkin's second egg, 75 s after the last shell of the first series ended.
    debuff(SHELL, 11, 500_000),
    {**debuff(SHELL, 11, 505_000, "removedebuff"), "sourceInstance": 3, "stack": 2},
]


def stored(tmp_path: Path, sql: str, api: LabApi | None = None) -> list[tuple[object, ...]]:
    """Run `sql` over the fixture's two pulls, provisioned from `api` and loaded."""
    store = provisioned(
        tmp_path / "raw", fight_ids=(22, 30), api=api or LabApi(debuffs=EGG_DEBUFFS)
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        return con.execute(sql).fetchall()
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

# ABOUTME: The boss page's reader on a small database: its difficulty, its scope, what it reads.
# ABOUTME: Our side only, every report at one difficulty, and the pulls left out by report.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.boss_files import boss_files
from tests.lab.rows import (
    CODE,
    actor,
    dealt,
    death,
    fight,
    life,
    player,
    put,
    reach,
    state,
    taken,
    window,
)
from wowperf.lab.adds import AddState
from wowperf.lab.boss import BossChoice, LeftOut, choose_difficulty, left_out_of, read_boss
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.database import Connection
from wowperf.lab.falls import LabKind
from wowperf.lab.reach import Outcome
from wowperf.lab.store import connect

OTHER = "def456"
"""A second report of ours, a day after `CODE`."""
DAY = 86_400_000


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def two_reports(con: Connection) -> None:
    """Ours: fight 1 at Heroic and fight 2 at Mythic on one night, fight 3 at Mythic the next
    day. Another guild's fight 4, at Mythic, holds a name of theirs."""
    put(
        con, "fights",
        fight(1, difficulty=4),
        fight(2),
        fight(3, report_code=OTHER, report_start_ms=DAY, boss_name="Ula'tek, Serpent"),
        fight(4, side="others"),
    )


def test_the_difficulty_is_our_most_recent_pull_s_and_the_boss_is_named_as_it_is(
    con: Connection,
) -> None:
    two_reports(con)

    assert choose_difficulty(con, 3492, None) == BossChoice(3492, "Ula'tek, Serpent", 5)
    assert choose_difficulty(con, 3492, 4) == BossChoice(3492, "Ula'tek", 4)


def test_a_difficulty_we_never_pulled_the_boss_at_is_refused_with_the_ones_we_did(
    con: Connection,
) -> None:
    two_reports(con)

    with pytest.raises(ValueError) as refused:
        choose_difficulty(con, 3492, 3)

    assert "difficulty 3" in str(refused.value)
    assert "4 (1 pull); 5 (2 pulls)" in str(refused.value)


def test_a_boss_we_never_pulled_is_refused_with_the_ones_we_did(con: Connection) -> None:
    two_reports(con)
    put(con, "fights", fight(5, encounter_id=3421, boss_name="Twin Fangs"))

    with pytest.raises(ValueError) as refused:
        choose_difficulty(con, 9999, None)

    assert "no pull of ours at boss 9999" in str(refused.value)
    assert "3421 Twin Fangs (1 pull); 3492 Ula'tek" in str(refused.value)


def test_an_empty_database_is_refused_with_how_to_fill_it(con: Connection) -> None:
    put(con, "fights", fight(4, side="others"))

    with pytest.raises(ValueError, match="wowperf lab provision"):
        choose_difficulty(con, 3492, None)


def test_the_boss_is_read_over_every_report_of_ours_at_one_difficulty(con: Connection) -> None:
    two_reports(con)
    put(
        con, "pull_reach",
        reach(1, "lost", 100_000), reach(2, "reset", 240_000),
        reach(3, "lost", 63_000, 2, report_code=OTHER, since_phase_ms=3_000),
        reach(4, "lost", 50_000),
    )
    put(con, "phase_windows", window(3, 0, 1, 0, 60_000, report_code=OTHER))
    put(
        con, "players",
        player(2, 11, "Emberkin"), player(3, 11, "Emberkin", report_code=OTHER),
        player(4, 11, "Кириллица"),
    )
    put(
        con, "death_kinds",
        death(3, 11, 1, 30_000, report_code=OTHER, is_loss=True), death(4, 11, 1, 20_000),
    )
    put(con, "death_defensives", state(3, 11, 30_000, "Ice Block", "ready", report_code=OTHER))
    put(
        con, "damage_taken",
        taken(3, 1, 28_600, 11, 500_000, report_code=OTHER),
        taken(3, 2, 30_000, 11, 500_000, report_code=OTHER),
    )

    rows = read_boss(con, BossChoice(3492, "Ula'tek", 5))

    assert sorted((n.report_code, n.report_start_ms) for n in rows.nights) == [
        (CODE, 0), (OTHER, DAY),
    ]
    assert [(p.report_code, p.fight_id, p.outcome) for p in rows.pulls] == [
        (CODE, 2, Outcome.RESET), (OTHER, 3, Outcome.LOST),
    ]
    assert rows.pulls[1].phase_name == "Stage Two"
    assert (rows.pulls[1].loss_kind, rows.pulls[1].loss_took_ms) == (LabKind.BURST, 1_400)
    assert [(o.fight_id, o.phase_id, o.opened_at_ms) for o in rows.openings] == [(3, 1, 0)]
    assert [(d.name, d.kind, d.took_ms, d.own_ready) for d in rows.deaths] == [
        ("Emberkin", LabKind.BURST, 1_400, True),
    ]
    assert sorted((p.report_code, p.name, p.pulls) for p in rows.players) == [
        (CODE, "Emberkin", 1), (OTHER, "Emberkin", 1),
    ]
    assert not rows.reads_falls


def test_the_fall_is_read_where_a_pull_was_read_under_a_rule_that_reads_falls(
    con: Connection,
) -> None:
    put(con, "fights", fight(1), fight(2, wipe_call_suicide="fall", wipe_call_lead_ms=15_000))

    assert read_boss(con, BossChoice(3492, "Ula'tek", 5)).reads_falls


def test_the_pulls_at_another_difficulty_are_left_out_by_report(con: Connection) -> None:
    two_reports(con)
    put(
        con, "fights",
        fight(6, difficulty=4), fight(7, difficulty=4, report_code=OTHER, report_start_ms=DAY),
    )

    assert left_out_of(con, BossChoice(3492, "Ula'tek", 5)) == (
        LeftOut(CODE, (1, 6)), LeftOut(OTHER, (7,)),
    )


def test_the_adds_and_the_damage_are_read_over_every_report_of_ours_at_one_difficulty(
    con: Connection,
) -> None:
    two_reports(con)
    put(con, "fights", fight(5, encounter_id=3421, boss_name="Twin Fangs"))
    put(
        con, "pull_reach",
        reach(1, "lost", 100_000), reach(2, "reset", 240_000),
        reach(3, "lost", 63_000, report_code=OTHER), reach(4, "lost", 50_000),
        reach(5, "lost", 70_000),
    )
    for fight_id, code, name in (
        (1, CODE, "Emberkin"), (2, CODE, "Emberkin"), (3, OTHER, "Emberkin"),
        (4, CODE, "Кириллица"), (5, CODE, "Emberkin"),
    ):
        put(
            con, "actors",
            actor(fight_id, 701, "Blightscale Rawling", report_code=code),
            actor(fight_id, 11, name, "Player", report_code=code),
        )
        put(con, "players", player(fight_id, 11, name, report_code=code))
        put(con, "add_lives", life(fight_id, 701, 0, 40_000, None, report_code=code))
        put(con, "damage_done", dealt(fight_id, 0, 45_000, 11, 701, 1_000, report_code=code))

    rows = read_boss(con, BossChoice(3492, "Ula'tek", 5))

    # Fight 1 is Heroic, fight 4 another guild's and fight 5 another boss's: none is read.
    assert sorted((a.report_code, a.fight_id, a.name, a.state_at_loss) for a in rows.adds) == [
        (CODE, 2, "Blightscale Rawling", AddState.ALIVE),
        (OTHER, 3, "Blightscale Rawling", AddState.ALIVE),
    ]
    assert sorted(
        (t.report_code, t.fight_id, t.phase_id, t.spent_ms) for t in rows.phase_time
    ) == [(CODE, 2, None, 240_000), (OTHER, 3, None, 63_000)]
    assert sorted((t.report_code, t.fight_id, t.game_id, t.damage) for t in rows.targets) == [
        (CODE, 2, 900_701, 1_000), (OTHER, 3, 900_701, 1_000),
    ]
    assert sorted((d.report_code, d.name, d.damage) for d in rows.player_damage) == [
        (CODE, "Emberkin", 1_000), (OTHER, "Emberkin", 1_000),
    ]


def test_the_boss_is_read_with_its_spells_its_monsters_and_its_sentences(
    con: Connection, tmp_path: Path
) -> None:
    two_reports(con)
    put(con, "pull_reach", reach(2, "lost", 100_000), reach(4, "lost", 100_000))
    put(con, "actors", actor(2, 701, "Blightscale Rawling"), actor(4, 702, "Blightscale Wretch"))
    put(con, "add_lives", life(2, 701, 0, 40_000, None), life(4, 702, 0, 40_000, None))
    put(con, "death_kinds", death(2, 11, 1, 30_000), death(4, 11, 1, 30_000))
    put(con, "damage_taken", taken(2, 1, 30_000, 11, 1), taken(4, 2, 30_000, 11, 1))
    rules = load_boss_rules(boss_files(
        tmp_path / "bosses",
        one='encounter_id = 3492\n\n[glossary]\nverified = "2026-12-23"\n'
        '\n[glossary.npcs]\n900701 = "Rampe vers le raid."\n',
    ))

    rows = read_boss(con, BossChoice(3492, "Ula'tek", 5), rules)

    assert [(spell.ability_id, spell.casters) for spell in rows.spells] == [
        (900, ("Blightscale Rawling",))
    ]
    assert [(mob.game_id, mob.arrived) for mob in rows.mobs] == [(900_701, 1)]
    assert rows.glossary.mob(900_701) == "Rampe vers le raid."

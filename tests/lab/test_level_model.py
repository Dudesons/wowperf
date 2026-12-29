# ABOUTME: Unit tests for the boss page's section of kills at our level: its states and figures.
# ABOUTME: Our night's facts and the kills' are built in the test; no guild is ever named.

from datetime import UTC, datetime
from typing import Any

import pytest

from tests.lab.test_boss_model import (
    ALIVE,
    KILLED,
    LIVES,
    RAWLINGS,
    SPENT,
    TARGETS,
    ULATEK,
    died,
    lived,
    opening,
    pull,
    spent,
    two_nights,
)
from wowperf.lab.boss_model import (
    AddLifeFacts,
    AddName,
    BossRows,
    ChosenKill,
    ColumnTone,
    CountedDeathFacts,
    LevelHead,
    LevelRows,
    LevelState,
    OpeningFacts,
    OurTempo,
    PhaseTag,
    PhaseTimeFacts,
    ReachFacts,
    TargetDamageFacts,
    TempoLine,
    build_boss_page,
    build_kills_level,
)
from wowperf.lab.death_classes import ClassCount, DeathClass
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import Spread
from wowperf.lab.glossary import Glossary
from wowperf.lab.reach import Outcome


def kill(
    code: str, item_level: float, duration_ms: int, day: int, fastest: bool = False
) -> ChosenKill:
    """Another guild's kill, fight 1 of report `code`, killed at 20:00 UTC on `day` December."""
    start = datetime(2026, 12, day, 20, tzinfo=UTC)
    return ChosenKill(
        report_code=code, fight_id=1, kill_start_ms=int(start.timestamp() * 1000),
        duration_ms=duration_ms, item_level=item_level, fastest=fastest,
    )


# Five kills, the fastest quarter of them rounded up being two: ref2 and ref5.
KILLS = (
    kill("ref1", 335.35, 590_000, 1),
    kill("ref2", 335.55, 520_000, 15, fastest=True),
    kill("ref3", 335.45, 600_000, 3),
    kill("ref4", 335.40, 595_000, 4),
    kill("ref5", 335.50, 560_000, 9, fastest=True),
)


def drawn(**changes: Any) -> LevelRows:
    values: dict[str, Any] = {
        "state": LevelState.DRAWN, "report_code": "b17", "item_level": 335.45, "partition": 2,
        "partition_name": "12.1.5", "kills": KILLS,
    }
    return LevelRows(**{**values, **changes})


def level_rows(level: LevelRows, **changes: Any) -> BossRows:
    """`two_nights`, the 17th the latest, read against `level`."""
    return two_nights(level=level, **changes)


def test_a_page_built_with_no_kill_loaded_says_so() -> None:
    level = build_boss_page(two_nights()).level

    assert (level.state, level.kills, level.min_kills) == (LevelState.NO_KILLS, 0, 3)
    assert (level.head, level.columns) == (None, ())
    # The page chooses at most this many, whatever count the last draw fetched.
    assert level.max_kills == 50


@pytest.mark.parametrize(
    ("rows", "kills"),
    [
        (LevelRows(state=LevelState.NO_ITEM_LEVEL), 0),
        (LevelRows(state=LevelState.TOO_FEW, item_level=335.45, partition=2, kills=KILLS[:2]), 2),
    ],
)
def test_below_a_drawn_comparison_the_section_says_only_why(rows: LevelRows, kills: int) -> None:
    level = build_boss_page(level_rows(rows)).level

    assert (level.state, level.kills, level.min_kills) == (rows.state, kills, 3)
    assert (level.head, level.columns) == (None, ())


def test_the_head_states_the_kills_their_levels_against_ours_their_days_and_partition() -> None:
    head = build_boss_page(level_rows(drawn())).level.head

    assert head == LevelHead(
        kills=5, fastest=2, low="335,35", high="335,55", ours="335,45",
        first="01/12/2026", last="15/12/2026", partition="12.1.5",
    )


def test_a_partition_no_draw_kept_a_name_for_is_named_by_its_number() -> None:
    head = build_boss_page(level_rows(drawn(partition_name=None))).level.head

    assert head is not None
    assert head.partition == "2"


def test_the_columns_are_every_pull_of_our_latest_night_then_the_kills_then_the_fastest() -> None:
    rows = level_rows(drawn())
    # A reset on the 17th counts in our column, as « Ce qui tue » and « Les adds » count it.
    rows = rows.model_copy(
        update={"pulls": (*rows.pulls, pull("b17", 6, Outcome.RESET, reach_ms=30_000))}
    )
    columns = build_boss_page(rows).level.columns

    assert [(c.tone, c.pulls) for c in columns] == [
        (ColumnTone.LATEST, 3), (ColumnTone.KILLS, 5), (ColumnTone.FASTEST, 2),
    ]
    assert columns[0].night is not None and columns[0].night.label == "17/12"
    assert columns[1].night is None and columns[2].night is None


@pytest.mark.parametrize(
    "changes", [{"item_level": None}, {"partition": None}, {"report_code": "zz9"}]
)
def test_a_drawn_comparison_without_our_night_its_level_or_a_partition_is_refused(
    changes: dict[str, Any],
) -> None:
    with pytest.raises(ValueError, match="our night on the page"):
        build_boss_page(level_rows(drawn(**changes)))


STAGES = {1: "Stage One", 2: "Second Stage", 3: "Intermission"}
"""The phases as the kills name them: Stage Two otherwise than our nights do."""

# When Stage Two and the intermission opened on each kill, in seconds from its start.
OPENED = {
    "ref1": (174, 319), "ref2": (174, 318), "ref3": (175, 320), "ref4": (174, 319),
    "ref5": (172, 318),
}


def opened(code: str, phase_id: int, seconds: int) -> OpeningFacts:
    return OpeningFacts(
        report_code=code, fight_id=1, phase_id=phase_id, name=STAGES[phase_id],
        opened_at_ms=seconds * 1000,
    )


def kill_openings() -> tuple[OpeningFacts, ...]:
    return tuple(
        found
        for code, (two, three) in OPENED.items()
        for found in (opened(code, 1, 0), opened(code, 2, two), opened(code, 3, three))
    )


def kill_time() -> tuple[PhaseTimeFacts, ...]:
    """Each kill's time in each phase: Stage One until Stage Two, and so on to the kill."""
    lengths = {kill.report_code: kill.duration_ms // 1000 for kill in KILLS}
    return tuple(
        PhaseTimeFacts(
            report_code=code, fight_id=1, phase_id=phase_id, phase_name=STAGES[phase_id],
            spent_ms=seconds * 1000,
        )
        for code, (two, three) in OPENED.items()
        for phase_id, seconds in ((1, two), (2, three - two), (3, lengths[code] - three))
    )


# The 17th: pull 4 lost in Stage Two at 3:30, pull 5 a kill, pull 6 lost in Stage One at
# 2:30, which slid into Stage Two after its loss.
OUR_OPENINGS = (
    opening("b17", 4, 1, 0), opening("b17", 4, 2, 174_000),
    opening("b17", 5, 1, 0), opening("b17", 5, 2, 180_000),
    opening("b17", 6, 1, 0), opening("b17", 6, 2, 174_000),
)


def tempo_rows(**changes: Any) -> BossRows:
    rows = level_rows(
        drawn(openings=kill_openings(), phase_time=kill_time()), openings=OUR_OPENINGS
    )
    return rows.model_copy(
        update={"pulls": (*rows.pulls, pull("b17", 6, reach_ms=150_000)), **changes}
    )


def test_each_phase_some_column_opened_is_a_line_named_by_us_first_then_by_the_kills() -> None:
    rows = tempo_rows()
    # Our pulls name no phase here: only the openings do, ours before the kills'.
    rows = rows.model_copy(update={
        "pulls": tuple(found.model_copy(update={"phase_name": None}) for found in rows.pulls)
    })
    tempo = build_boss_page(rows).level.tempo

    assert [line.phase for line in tempo] == [
        PhaseTag(phase_id=1, name="Stage One"), PhaseTag(phase_id=2, name="Stage Two"),
        PhaseTag(phase_id=3, name="Intermission"),
    ]


def ours_of(line: TempoLine) -> OurTempo:
    assert line.ours is not None
    return line.ours


def test_our_tempo_reads_a_phase_reached_by_the_loss_and_the_losses_in_it() -> None:
    one, two, three = (ours_of(line) for line in build_boss_page(tempo_rows()).level.tempo)

    assert (one.reached, one.percent, one.lost) == (3, 100, Spread(
        median="2:30", low="2:30", high="2:30", count=1
    ))
    # Pull 6 opened Stage Two after its loss: it did not reach it.
    assert two.opening == Spread(median="2:57", low="2:54", high="3:00", count=2)
    assert (two.reached, two.percent) == (2, 67)
    # The kill ended in Stage Two, and is no loss.
    assert two.lost == Spread(median="3:30", low="3:30", high="3:30", count=1)
    assert (three.opening, three.reached, three.percent, three.lost) == (None, 0, 0, None)
    assert [one.tip_id, two.tip_id, three.tip_id] == ["tip-vt0-n0", "tip-vt1-n0", "tip-vt2-n0"]


def test_the_kills_tempo_reads_when_a_phase_opened_and_the_time_spent_in_it() -> None:
    nearest, fastest = build_boss_page(tempo_rows()).level.tempo[1].kills

    assert nearest.opening == Spread(median="2:54", low="2:52", high="2:55", count=5)
    assert nearest.spent == Spread(median="2:25", low="2:24", high="2:26", count=5)
    # The fastest quarter: ref2 and ref5.
    assert fastest.opening == Spread(median="2:53", low="2:52", high="2:54", count=2)
    assert fastest.spent == Spread(median="2:25", low="2:24", high="2:26", count=2)
    assert (nearest.tip_id, fastest.tip_id) == ("tip-vt1-n1", "tip-vt1-n2")


def test_a_phase_only_we_saw_leaves_the_kills_empty_and_sans_phase_reads_no_reach() -> None:
    rows = tempo_rows()
    rows = rows.model_copy(update={
        "pulls": (
            *rows.pulls,
            pull("b17", 7, reach_ms=260_000, phase_id=9),
            pull("b17", 8, reach_ms=20_000, phase_id=None),
        ),
        # Opened at the very moment of the loss: reached, as `phase_at` reads it.
        "openings": (*rows.openings, opening("b17", 7, 9, 260_000)),
    })
    *_, nine, none = build_boss_page(rows).level.tempo

    assert nine.phase == PhaseTag(phase_id=9, name=None)
    assert [(cell.opening, cell.spent, cell.tip_id) for cell in nine.kills] == [
        (None, None, None), (None, None, None),
    ]
    assert (ours_of(nine).reached, ours_of(nine).percent) == (1, 20)
    assert none.phase == PhaseTag(phase_id=None, name=None)
    assert (ours_of(none).reached, ours_of(none).percent) == (None, None)
    assert ours_of(none).lost == Spread(median="0:20", low="0:20", high="0:20", count=1)


def test_the_last_line_is_how_long_a_kill_took() -> None:
    durations = build_boss_page(tempo_rows()).level.durations
    no_kill = tempo_rows()
    no_kill = no_kill.model_copy(
        update={"pulls": tuple(p for p in no_kill.pulls if p.outcome is not Outcome.KILL)}
    )

    assert [cell.spread for cell in durations] == [
        Spread(median="5:00", low="5:00", high="5:00", count=1),
        Spread(median="9:50", low="8:40", high="10:00", count=5),
        Spread(median="9:00", low="8:40", high="9:20", count=2),
    ]
    assert [cell.tip_id for cell in durations] == ["tip-vu-n0", "tip-vu-n1", "tip-vu-n2"]
    ours = build_boss_page(no_kill).level.durations[0]
    assert (ours.spread, ours.tip_id) == (None, None)


VENOM_EGG = 900_003
"""A type only the kills meet."""


def kill_lives() -> tuple[AddLifeFacts, ...]:
    """On every kill, the Rawlings' three waves: two adds killed, one killed, one alive at
    the kill; a third add in ref2's first wave; a Venom Egg alive at the end of ref1 and
    ref3."""
    lives = [
        found
        for kill in KILLS
        for found in (
            lived(kill.report_code, 1, 0, 40_000, 50_000, 1, KILLED),
            lived(kill.report_code, 1, 1, 41_000, 55_000, 1, KILLED),
            lived(kill.report_code, 1, 2, 134_000, 144_000, 2, KILLED),
            lived(kill.report_code, 1, 3, 300_000, None, 3, ALIVE),
        )
    ]
    lives.append(lived("ref2", 1, 4, 42_000, 60_000, 1, KILLED))
    lives.extend(
        lived(code, 1, 0, 100_000, None, 1, ALIVE, actor_id=704, game_id=VENOM_EGG,
              name="Venom Egg")
        for code in ("ref1", "ref3")
    )
    return tuple(lives)


def add_rows() -> BossRows:
    """`LIVES` on our two nights, and a Hatchling the 16th alone met."""
    hatchling = lived("a16", 3, 3, 50_000, 60_000, 1, KILLED, actor_id=703, game_id=900_004,
                      name="Blightscale Hatchling")
    return level_rows(drawn(adds=kill_lives()), adds=(*LIVES, hatchling))


def test_the_adds_are_the_types_of_les_adds_some_column_met_in_its_order_and_names() -> None:
    page = build_boss_page(add_rows())

    assert [kind.name for kind in page.adds.types] == [
        "Blightscale Rawling", "Blightscale Hatchling", "Blightscale Wretch",
    ]
    # The 16th's Hatchling is in no column of the section.
    assert [(kind.name, kind.shares_name) for kind in page.level.adds] == [
        ("Blightscale Rawling", False), ("Blightscale Wretch", False),
    ]
    rawling, wretch = page.level.adds
    assert [line.wave for line in rawling.waves] == [1, 2, 3]
    assert [line.wave for line in wretch.waves] == [1]


def test_a_type_only_the_kills_meet_is_named_below_the_table() -> None:
    level = build_boss_page(add_rows()).level

    assert level.kill_only == (AddName(game_id=VENOM_EGG, name="Venom Egg", shares_name=False),)


def test_a_wave_s_cells_read_our_latest_night_then_the_kills_then_the_fastest() -> None:
    ours, kills, fastest = build_boss_page(add_rows()).level.adds[0].waves[0].cells

    # The 17th: pull 4 saw one Rawling, killed; the kill saw none. Every kill is fight 1 of
    # its report: a pull is told by its report and its fight.
    assert (ours.pulls, ours.night_pulls, ours.arrived, ours.killed) == (1, 2, 1, 100)
    assert kills.model_dump() == {
        "pulls": 5, "night_pulls": 5, "arrived": 11,
        "per_pull": {"median": "2", "low": "2", "high": "3", "count": 5},
        "killed": 100,
        "arrival": {"median": "0:41", "low": "0:40", "high": "0:42", "count": 11},
        "life": {"median": "0:14", "low": "0:10", "high": "0:18", "count": 11},
        "tip_id": "tip-vw0-1-n1",
    }
    assert (fastest.pulls, fastest.night_pulls, fastest.arrived) == (2, 2, 5)
    assert fastest.per_pull == Spread(median="2,5", low="2", high="3", count=2)
    assert fastest.tip_id == "tip-vw0-1-n2"


def test_a_wave_we_never_reached_reads_empty_and_an_add_alive_at_a_kill_is_not_killed() -> None:
    ours, kills, _ = build_boss_page(add_rows()).level.adds[0].waves[2].cells

    assert (ours.arrived, ours.tip_id) == (0, None)
    assert (kills.arrived, kills.killed, kills.life) == (5, 0, None)
    assert kills.arrival == Spread(median="5:00", low="5:00", high="5:00", count=5)


HEART = 900_005
"""A target of the intermission no add life names: a part of the boss."""


def kill_damage() -> tuple[TargetDamageFacts, ...]:
    """Each kill's damage, at a steady rate through each phase: on Ula'tek 250 k a second in
    Stage One, 300 k on the fastest, and 200 k in Stage Two; 20 k on the Rawlings in Stage
    One; 30 k on the Venom Eggs in Stage Two; 100 k on the heart in the intermission."""
    names = {ULATEK: "Ula'tek", RAWLINGS: "Blightscale Rawling", VENOM_EGG: "Venom Egg",
             HEART: "Venom Heart"}
    fastest = {kill.report_code for kill in KILLS if kill.fastest}
    rates = {
        1: {ULATEK: 250_000, RAWLINGS: 20_000}, 2: {ULATEK: 200_000, VENOM_EGG: 30_000},
        3: {HEART: 100_000},
    }
    return tuple(
        TargetDamageFacts(
            report_code=row.report_code, fight_id=1, phase_id=row.phase_id, game_id=game_id,
            name=names[game_id], is_boss=game_id == ULATEK,
            damage=(
                300_000 if (game_id, row.phase_id) == (ULATEK, 1) and row.report_code in fastest
                else rate
            ) * row.spent_ms // 1000,
        )
        for row in kill_time()
        if row.phase_id is not None
        for game_id, rate in rates[row.phase_id].items()
    )


def damage_rows() -> BossRows:
    """The 17th's kill spent five seconds in the intermission: under the floor, so its cell
    stays empty, where without the floor it would read the rate of a pull that hit nothing."""
    return level_rows(
        drawn(phase_time=kill_time(), targets=kill_damage(), adds=kill_lives()),
        phase_time=(*SPENT, spent("b17", 5, 3, 5_000)), targets=TARGETS, adds=LIVES,
    )


def test_the_damage_reads_each_phase_a_column_spent_the_floor_in_the_boss_first() -> None:
    damage = build_boss_page(damage_rows()).level.damage

    assert [table.phase.name for table in damage] == ["Stage One", "Stage Two", "Intermission"]
    assert [
        [(line.name, line.part_of_boss) for line in table.targets] for table in damage
    ] == [
        [("Ula'tek", True), ("Blightscale Rawling", False)],
        # The Venom Eggs are an add type by the kills' lives alone.
        [("Ula'tek", True), ("Venom Egg", False), ("Blightscale Rawling", False)],
        [("Venom Heart", True)],
    ]


def test_a_target_s_rate_reads_our_latest_night_then_the_kills_then_the_fastest() -> None:
    stage_one, stage_two, intermission = build_boss_page(damage_rows()).level.damage
    boss, rawling = (line.cells for line in stage_one.targets)

    # The 16th's pulls, 100 k and 120 k on Ula'tek, are in no column.
    assert [cell.rate for cell in boss] == [
        Spread(median="200,0 k", low="200,0 k", high="200,0 k", count=2),
        Spread(median="250,0 k", low="250,0 k", high="300,0 k", count=5),
        Spread(median="300,0 k", low="300,0 k", high="300,0 k", count=2),
    ]
    assert [cell.tip_id for cell in boss] == ["tip-vd0-0-n0", "tip-vd0-0-n1", "tip-vd0-0-n2"]
    # Our pulls dealt the Rawlings nothing in Stage One: each counts 0.
    assert rawling[0].rate == Spread(median="0", low="0", high="0", count=2)
    assert stage_two.targets[2].cells[0].rate == Spread(
        median="5,0 k", low="0", high="10,0 k", count=2
    )
    # Our one pull in the intermission spent five seconds there, under the floor.
    ours, kills, _ = intermission.targets[0].cells
    assert (ours.rate, ours.tip_id) == (None, None)
    assert kills.rate == Spread(median="100,0 k", low="100,0 k", high="100,0 k", count=5)


BOLT, LASH, BLIGHT = 900, 901, 902
ABILITIES = {BOLT: "Venom Bolt", LASH: "Tail Lash", BLIGHT: "Blight"}
KINDS = {BOLT: LabKind.BURST, LASH: LabKind.ONE_SHOT, BLIGHT: LabKind.ATTRITION}
TOOK = {BOLT: 1_400, LASH: None, BLIGHT: 4_200}

# Each kill's deaths, by killing ability: 17 in all, the fastest 9.
KILL_DEATHS = {
    "ref1": (BOLT, BOLT),
    "ref2": (BOLT, BOLT, BLIGHT),
    "ref3": (BOLT, BOLT, BOLT, LASH, LASH),
    "ref4": (BOLT,),
    "ref5": (BOLT, BOLT, BOLT, LASH, LASH, BLIGHT),
}


def kill_deaths() -> tuple[CountedDeathFacts, ...]:
    """A kill's deaths, read with no name or server: the reader selects none."""
    return tuple(
        CountedDeathFacts(
            report_code=code, fight_id=1, name=None, server=None, death_order=order,
            at_ms=order * 10_000, kind=KINDS[ability], took_ms=TOOK[ability],
            killing_ability_id=ability, ability_name=ABILITIES[ability], own_ready=False,
        )
        for code, abilities in KILL_DEATHS.items()
        for order, ability in enumerate(abilities, start=1)
    )


def kill_pulls() -> tuple[ReachFacts, ...]:
    return tuple(
        pull(kill.report_code, 1, Outcome.KILL, reach_ms=kill.duration_ms, phase_id=3,
             deaths_before_loss=len(KILL_DEATHS[kill.report_code]))
        for kill in KILLS
    )


def death_rows() -> BossRows:
    """The 17th: two deaths to Blight on pull 4, one to Venom Bolt on the kill. The 16th:
    one to Tail Lash, in no column."""
    ours = (
        died("b17", 4, "Emberkin", 1, 100_000, LabKind.ATTRITION, killing_ability_id=BLIGHT,
             ability_name="Blight"),
        died("b17", 4, "Stonewake", 2, 150_000, LabKind.ATTRITION, killing_ability_id=BLIGHT,
             ability_name="Blight"),
        died("b17", 5, "Bríala", 1, 200_000),
        died("a16", 3, "Emberkin", 1, 50_000, LabKind.ONE_SHOT, killing_ability_id=LASH,
             ability_name="Tail Lash"),
    )
    return level_rows(drawn(pulls=kill_pulls(), deaths=kill_deaths()), deaths=ours)


def test_deaths_per_pull_run_to_the_loss_for_us_and_to_the_kill_for_the_kills() -> None:
    deaths = build_boss_page(death_rows()).level.deaths

    assert deaths is not None
    # The 17th's pulls each count four deaths, as `pull` makes them.
    assert [cell.spread for cell in deaths.per_pull] == [
        Spread(median="4", low="4", high="4", count=2),
        Spread(median="3", low="1", high="6", count=5),
        Spread(median="4,5", low="3", high="6", count=2),
    ]
    assert [cell.tip_id for cell in deaths.per_pull] == ["tip-vm-n0", "tip-vm-n1", "tip-vm-n2"]


def test_each_column_s_deaths_make_one_bar_of_their_classes() -> None:
    deaths = build_boss_page(death_rows()).level.deaths

    assert deaths is not None
    assert [
        [(part.death_class.value, part.count, part.percent) for part in bar.parts]
        for bar in deaths.bars
    ] == [
        [("under_one", 1, 33), ("over_three", 2, 67)],
        [("one_shot", 4, 24), ("one_to_three", 11, 65), ("over_three", 2, 12)],
        [("one_shot", 2, 22), ("one_to_three", 5, 56), ("over_three", 2, 22)],
    ]
    assert [bar.deaths for bar in deaths.bars] == [3, 17, 9]
    assert deaths.bars[1].parts[1].tip_id == "tip-vb1-one_to_three"
    # The legend counts each death of the section once: the fastest are among the kills.
    assert deaths.legend == (
        ClassCount(death_class=DeathClass.SCRIPTED, count=0),
        ClassCount(death_class=DeathClass.ONE_SHOT, count=4),
        ClassCount(death_class=DeathClass.UNDER_ONE, count=1),
        ClassCount(death_class=DeathClass.ONE_TO_THREE, count=11),
        ClassCount(death_class=DeathClass.OVER_THREE, count=4),
    )


def test_the_page_explains_each_class_either_legend_shows_once() -> None:
    """The unknown is in the kills' legend alone, and only where the kills are drawn."""
    base = death_rows()
    unread = kill_deaths()[0].model_copy(update={"kind": LabKind.UNJUDGED, "took_ms": None})
    level = base.level.model_copy(update={"deaths": (unread, *kill_deaths()[1:])})
    shown = build_boss_page(base.model_copy(update={"level": level})).classes

    assert shown == (
        DeathClass.SCRIPTED, DeathClass.ONE_SHOT, DeathClass.UNDER_ONE, DeathClass.ONE_TO_THREE,
        DeathClass.OVER_THREE, DeathClass.UNJUDGED,
    )
    assert build_boss_page(two_nights()).classes == shown[:-1]


def test_the_killers_run_by_our_night_first_each_a_rate_per_pull_of_its_column() -> None:
    deaths = build_boss_page(death_rows()).level.deaths

    assert deaths is not None
    assert [line.ability for line in deaths.killers] == ["Blight", "Venom Bolt", "Tail Lash"]
    blight, _, lash = deaths.killers
    assert [(cell.count, cell.percent, cell.rate) for cell in blight.cells] == [
        (2, 67, "1,00"), (2, 12, "0,40"), (2, 22, "1,00"),
    ]
    assert [cell.tip_id for cell in blight.cells] == ["tip-vk0-n0", "tip-vk0-n1", "tip-vk0-n2"]
    # The 16th's death to Tail Lash is in no column.
    assert (lash.cells[0].count, lash.cells[0].tip_id) == (0, None)


def test_an_ability_that_killed_only_other_guilds_is_explained_by_its_sentence_alone() -> None:
    ours = tuple(death for death in death_rows().deaths if death.killing_ability_id != BOLT)
    words = Glossary(reviewed="23/12/2026", spells={BOLT: "Un trait de venin."})
    page = build_boss_page(
        death_rows().model_copy(update={"deaths": ours, "glossary": words})
    )

    assert (page.spells[BOLT].sentence, page.spells[BOLT].deaths) == ("Un trait de venin.", 0)
    # Blight killed us too: its deaths are ours alone, though the kills had some.
    assert page.spells[BLIGHT].deaths == 2


def test_a_monster_only_the_kills_met_or_hit_is_explained_by_its_sentence_alone() -> None:
    words = Glossary(reviewed="23/12/2026", npcs={VENOM_EGG: "Un œuf.", HEART: "Le cœur."})
    met = build_boss_page(add_rows().model_copy(update={"glossary": words}))
    hit = build_boss_page(damage_rows().model_copy(update={"glossary": words}))

    assert [line.game_id for line in met.level.kill_only] == [VENOM_EGG]
    assert (met.mobs[VENOM_EGG].sentence, met.mobs[VENOM_EGG].arrived) == ("Un œuf.", 0)
    assert HEART not in {line.game_id for table in hit.damage.raid for line in table.targets}
    assert hit.mobs[HEART].sentence == "Le cœur."


def kills_rows() -> LevelRows:
    """The five kills with everything read of them, and no night of ours."""
    return drawn(
        report_code=None, pulls=kill_pulls(), openings=kill_openings(), deaths=kill_deaths(),
        adds=kill_lives(), phase_time=kill_time(), targets=kill_damage(),
    )


def test_the_kills_alone_read_as_they_do_beside_our_night_without_its_column() -> None:
    beside = build_boss_page(
        level_rows(kills_rows().model_copy(update={"report_code": "b17"}))
    ).level
    alone = build_kills_level(kills_rows(), reads_falls=False)

    assert (alone.state, alone.kills, alone.head) == (LevelState.DRAWN, 5, beside.head)
    assert alone.columns == beside.columns[1:]
    assert [line.ours for line in alone.tempo] == [None, None, None]
    assert [[(cell.opening, cell.spent) for cell in line.kills] for line in alone.tempo] == [
        [(cell.opening, cell.spent) for cell in line.kills] for line in beside.tempo
    ]
    assert [cell.spread for cell in alone.durations] == [
        cell.spread for cell in beside.durations[1:]
    ]
    assert [
        [(line.name, [cell.rate for cell in line.cells]) for line in table.targets]
        for table in alone.damage
    ] == [
        [(line.name, [cell.rate for cell in line.cells[1:]]) for line in table.targets]
        for table in beside.damage
    ]
    parts = [[line.part_of_boss for line in table.targets] for table in alone.damage]
    assert parts == [[line.part_of_boss for line in table.targets] for table in beside.damage]
    # The Rawlings are adds and Ula'tek is not: the tables hold both.
    assert {part for table in parts for part in table} == {True, False}
    assert alone.deaths is not None and beside.deaths is not None
    assert [cell.spread for cell in alone.deaths.per_pull] == [
        cell.spread for cell in beside.deaths.per_pull[1:]
    ]


def test_the_kills_alone_list_every_add_they_met_the_most_arrivals_first() -> None:
    level = build_kills_level(kills_rows(), reads_falls=False)

    assert [(kind.name, len(kind.waves)) for kind in level.adds] == [
        ("Blightscale Rawling", 3), ("Venom Egg", 1),
    ]
    # Nothing is left to name as met by the kills only.
    assert level.kill_only == ()
    kills, fastest = level.adds[0].waves[0].cells
    assert (kills.arrived, kills.per_pull.median if kills.per_pull else None) == (11, "2")
    assert (fastest.arrived, fastest.tip_id) == (5, "tip-vw0-1-n1")


def test_an_ability_says_when_it_kills_from_the_start_of_the_fight() -> None:
    deaths = build_kills_level(kills_rows(), reads_falls=False).deaths

    assert deaths is not None
    lash = next(line for line in deaths.killers if line.ability == "Tail Lash")
    # The fourth and fifth deaths of ref3 and of ref5, ten seconds apart.
    assert [cell.at for cell in lash.cells] == [
        Spread(median="0:45", low="0:40", high="0:50", count=4),
        Spread(median="0:45", low="0:40", high="0:50", count=2),
    ]


def test_the_row_of_the_rest_has_no_instant_of_its_own() -> None:
    """« autres » gathers abilities that have nothing in common: their median instant says
    nothing."""
    bolt = kill_deaths()[0].model_copy(
        update={"killing_ability_id": BOLT, "ability_name": "Venom Bolt", "at_ms": 45_000}
    )
    lash = bolt.model_copy(update={"killing_ability_id": LASH, "ability_name": "Tail Lash"})
    deaths = tuple(
        death.model_copy(update={"death_order": order})
        for order, death in enumerate((*[bolt] * 30, lash), start=1)
    )

    found = build_kills_level(
        kills_rows().model_copy(update={"deaths": deaths}), reads_falls=False
    ).deaths

    assert found is not None
    named, rest = found.killers
    assert (named.is_rest, rest.is_rest) == (False, True)
    # Every one of these deaths is on ref1, which is not among the fastest.
    assert [cell.at for cell in named.cells] == [
        Spread(median="0:45", low="0:45", high="0:45", count=30), None,
    ]
    assert [cell.count for cell in rest.cells] == [1, 0]
    assert [cell.at for cell in rest.cells] == [None, None]


@pytest.mark.parametrize("missing", ["item_level", "partition"])
def test_the_kills_alone_need_the_point_they_were_chosen_around(missing: str) -> None:
    with pytest.raises(ValueError, match="need a point and a partition"):
        build_kills_level(
            kills_rows().model_copy(update={missing: None}), reads_falls=False
        )

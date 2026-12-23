# ABOUTME: The night page's builder: pulls, marks, figures, kinds, killers and defensives.
# ABOUTME: Facts in, a frozen page out; every figure formatted here and tested here.

from collections.abc import Sequence
from datetime import UTC, datetime

import pytest

from wowperf.lab.falls import LabKind, LossReason
from wowperf.lab.figures import Spread
from wowperf.lab.night_model import (
    DeathFacts,
    KillerFacts,
    KindCount,
    NightRows,
    PooledFacts,
    PullFacts,
    build_night_page,
)
from wowperf.lab.wipe_calls import Suicide

NIGHT_MS = int(datetime(2026, 12, 17, 19, 30, tzinfo=UTC).timestamp() * 1000)


def pull_facts(
    fight_id: int,
    *,
    start_s: int,
    length_s: int,
    kill: bool = False,
    boss: float | None = 30.0,
    counted: int = 0,
    lost_s: int | None = None,
    reason: LossReason = LossReason.FOURTH_DEATH,
) -> PullFacts:
    return PullFacts(
        fight_id=fight_id, kill=kill, boss_percentage=None if kill else boss,
        start_ms=start_s * 1000, end_ms=(start_s + length_s) * 1000,
        deaths_before_loss=counted, lost_at_ms=None if lost_s is None else lost_s * 1000,
        loss_reason=None if lost_s is None else reason,
    )


def death_facts(
    fight_id: int,
    order: int,
    at_s: int,
    kind: LabKind = LabKind.BURST,
    *,
    player: str = "Emberkin",
    ability: str | None = "Venom Bolt",
    is_loss: bool = False,
    life: int | None = 1_000_000,
) -> DeathFacts:
    return DeathFacts(
        fight_id=fight_id, order=order, at_ms=at_s * 1000, is_loss=is_loss, kind=kind,
        player=player, ability=ability, max_hit_points=life,
        killing_hit=None if life is None else 400_000,
        window_damage=None if life is None else 800_000,
    )


def pooled(
    player: str, ability: str, *, group: str = "own", deaths: int = 1, **states: int
) -> PooledFacts:
    counts = {"ready": 0, "held": 0, "faded": 0, "pressed": 0, "cooldown": 0,
              "unjudged": 0, "unseen": 0, **states}
    return PooledFacts(group=group, player=player, ability=ability, deaths=deaths, **counts)


def night_rows(
    pulls: Sequence[PullFacts] = (),
    deaths: Sequence[DeathFacts] = (),
    killers: Sequence[KillerFacts] = (),
    pooled_rows: Sequence[PooledFacts] = (),
    report_start_ms: int | None = NIGHT_MS,
    suicide: Suicide | None = None,
    lead_ms: int | None = None,
) -> NightRows:
    return NightRows(
        report_code="abc123", boss="Ula'tek", difficulty=5, report_start_ms=report_start_ms,
        pulls=tuple(pulls), deaths=tuple(deaths), killers=tuple(killers),
        pooled=tuple(pooled_rows), left_out=(), suicide=suicide, lead_ms=lead_ms,
    )


def a_night() -> NightRows:
    """A lost wipe, a kill and a short wipe, the longest pull 300 s."""
    return night_rows(
        pulls=[
            pull_facts(3, start_s=2_000, length_s=300, kill=True, counted=1),
            pull_facts(1, start_s=1_000, length_s=240, boss=12.34, counted=4, lost_s=63),
            pull_facts(2, start_s=1_500, length_s=60, boss=55.0),
        ],
        deaths=[
            death_facts(1, 1, 30), death_facts(1, 2, 41, LabKind.ATTRITION),
            death_facts(1, 3, 52), death_facts(1, 4, 63, LabKind.ONE_SHOT, is_loss=True),
            death_facts(3, 1, 150, LabKind.SCRIPTED, player="Stonewake"),
        ],
    )


def test_pulls_are_numbered_in_the_order_they_were_pulled() -> None:
    page = build_night_page(a_night())
    assert [(row.fight_id, row.attempt) for row in page.pulls] == [(1, 1), (2, 2), (3, 3)]


def test_a_lost_wipe_states_its_length_its_boss_health_and_where_it_was_lost() -> None:
    lost = build_night_page(a_night()).pulls[0]
    assert (lost.duration, lost.boss_percent, lost.lost_clock) == ("4:00", "12,3", "1:03")
    assert (lost.width, lost.lost_left) == (80.0, 21.0)
    assert lost.tip_id == "tip-p1"
    assert lost.link == "https://www.warcraftlogs.com/reports/abc123#fight=1"
    assert lost.deaths_before_loss == 4


def test_a_kill_has_no_boss_health_and_no_loss() -> None:
    kill = build_night_page(a_night()).pulls[2]
    assert (kill.kill, kill.boss_percent, kill.lost_clock, kill.lost_left) == (
        True, None, None, None
    )


def test_each_counted_death_is_a_mark_at_its_moment_with_its_shares_of_a_life() -> None:
    first = build_night_page(a_night()).pulls[0].marks[0]
    assert (first.tip_id, first.left, first.clock, first.order) == ("tip-d1-1", 10.0, "0:30", 1)
    assert (first.hit_share, first.window_share) == (40, 80)
    assert [mark.is_loss for mark in build_night_page(a_night()).pulls[0].marks] == [
        False, False, False, True
    ]


def test_a_death_whose_life_was_never_read_has_no_shares() -> None:
    rows = night_rows(
        pulls=[pull_facts(1, start_s=0, length_s=100)],
        deaths=[death_facts(1, 1, 10, LabKind.UNJUDGED, life=None)],
    )
    mark = build_night_page(rows).pulls[0].marks[0]
    assert (mark.hit_share, mark.window_share) == (None, None)


def test_the_header_figures_are_medians_and_ranges() -> None:
    page = build_night_page(a_night())
    assert page.figures.duration == Spread(median="4:00", low="1:00", high="5:00", count=3)
    assert page.figures.first_death == Spread(median="1:30", low="0:30", high="2:30", count=2)
    assert page.figures.lost_at == Spread(median="1:03", low="1:03", high="1:03", count=1)
    assert (page.figures.kills, page.figures.best_wipe) == (1, "12,3")


def test_a_night_with_no_death_and_no_wipe_has_no_such_figures() -> None:
    page = build_night_page(night_rows(pulls=[pull_facts(1, start_s=0, length_s=100, kill=True)]))
    figures = page.figures
    assert (figures.first_death, figures.lost_at, figures.best_wipe) == (None, None, None)


def test_kinds_are_counted_in_a_fixed_order_and_the_unknown_only_when_it_occurs() -> None:
    page = build_night_page(a_night())
    assert page.kind_counts == (
        KindCount(kind=LabKind.SCRIPTED, count=1),
        KindCount(kind=LabKind.ONE_SHOT, count=1),
        KindCount(kind=LabKind.BURST, count=2),
        KindCount(kind=LabKind.ATTRITION, count=1),
    )
    with_unknown = night_rows(deaths=[death_facts(1, 1, 10, LabKind.UNJUDGED, life=None)])
    assert build_night_page(with_unknown).kind_counts[-1] == KindCount(
        kind=LabKind.UNJUDGED, count=1
    )


def test_killing_abilities_come_largest_first_with_their_kinds() -> None:
    killers = [
        KillerFacts(ability="Acidic Expulsion", scripted=0, one_shot=1, burst=0, attrition=0,
                    fall=0, unjudged=0),
        KillerFacts(ability="Venom Bolt", scripted=0, one_shot=0, burst=3, attrition=1,
                    fall=0, unjudged=0),
    ]
    rows = build_night_page(night_rows(killers=killers)).killers
    assert [(row.ability, row.deaths, row.width) for row in rows] == [
        ("Venom Bolt", 4, 100.0), ("Acidic Expulsion", 1, 25.0)
    ]
    assert rows[0].kinds == (
        KindCount(kind=LabKind.BURST, count=3), KindCount(kind=LabKind.ATTRITION, count=1)
    )


@pytest.mark.parametrize("reverse", [False, True])
def test_killers_alike_in_count_and_label_come_in_the_order_of_their_ids_null_first(
    reverse: bool,
) -> None:
    # Each killer has one death of its own kind, so the page shows which row is which.
    killers = [
        KillerFacts(ability="capacité non nommée", ability_id=None, scripted=1, one_shot=0,
                    burst=0, attrition=0, fall=0, unjudged=0),
        KillerFacts(ability="capacité non nommée", ability_id=5, scripted=0, one_shot=1,
                    burst=0, attrition=0, fall=0, unjudged=0),
        KillerFacts(ability="capacité non nommée", ability_id=9, scripted=0, one_shot=0,
                    burst=1, attrition=0, fall=0, unjudged=0),
    ]
    rows = build_night_page(night_rows(killers=killers[::-1] if reverse else killers)).killers
    assert [row.kinds[0].kind for row in rows] == [
        LabKind.SCRIPTED, LabKind.ONE_SHOT, LabKind.BURST
    ]


@pytest.mark.parametrize("reverse", [False, True])
def test_tools_alike_in_every_key_come_in_the_order_of_their_ids(reverse: bool) -> None:
    tools = [
        pooled("Emberkin", "Ice Block", ability_id=ability_id, held=1) for ability_id in (5, 9)
    ]
    page = build_night_page(night_rows(pooled_rows=tools[::-1] if reverse else tools))
    assert [row.ability_id for row in page.defensives] == [5, 9]


def test_defensives_come_readiest_first_and_one_never_seen_is_left_out() -> None:
    rows = night_rows(pooled_rows=[
        pooled("Emberkin", "Ice Block", deaths=3, ready=1, cooldown=2),
        pooled("Stonewake", "Shield Wall", deaths=2, ready=2),
        pooled("Emberkin", "Mirror Image", deaths=3, unseen=3),
        pooled("Emberkin", "healthstone", group="consumable", deaths=2, pressed=1, ready=1),
    ])
    page = build_night_page(rows)
    assert [(row.player, row.ability) for row in page.defensives] == [
        ("Stonewake", "Shield Wall"), ("Emberkin", "Ice Block")
    ]
    assert [(row.player, row.ability) for row in page.consumables] == [
        ("Emberkin", "healthstone")
    ]


def test_the_axis_ticks_every_minute_up_to_the_longest_pull() -> None:
    ticks = build_night_page(a_night()).ticks
    assert [(tick.left, tick.clock) for tick in ticks] == [
        (0.0, "0:00"), (20.0, "1:00"), (40.0, "2:00"), (60.0, "3:00"), (80.0, "4:00"),
        (100.0, "5:00"),
    ]


def test_the_date_is_the_report_s_start_read_in_utc() -> None:
    assert build_night_page(a_night()).date == "17/12/2026"
    assert build_night_page(night_rows(report_start_ms=None)).date is None


def test_the_rules_the_page_states_come_from_the_code_that_applies_them() -> None:
    page = build_night_page(a_night())
    assert (page.call_deaths, page.one_hit_percent, page.window_percent, page.window_seconds) == (
        4, 80, 70, 3
    )


def test_a_pull_states_why_it_was_lost() -> None:
    rows = night_rows(pulls=[
        pull_facts(
            1, start_s=0, length_s=200, counted=1, lost_s=150, reason=LossReason.WIPE_CALL
        ),
        pull_facts(2, start_s=500, length_s=200, counted=4, lost_s=90),
        pull_facts(3, start_s=1_000, length_s=200, kill=True),
    ])

    assert [(row.lost_clock, row.loss_reason) for row in build_night_page(rows).pulls] == [
        ("2:30", LossReason.WIPE_CALL), ("1:30", LossReason.FOURTH_DEATH), (None, None)
    ]


def test_falls_are_counted_after_attrition_on_a_boss_whose_entry_reads_them() -> None:
    rows = night_rows(
        deaths=[death_facts(1, 1, 10), death_facts(1, 2, 20, LabKind.FALL, ability=None)],
        suicide=Suicide.FALL, lead_ms=15_000,
    )

    assert build_night_page(rows).kind_counts == (
        KindCount(kind=LabKind.SCRIPTED, count=0),
        KindCount(kind=LabKind.ONE_SHOT, count=0),
        KindCount(kind=LabKind.BURST, count=1),
        KindCount(kind=LabKind.ATTRITION, count=0),
        KindCount(kind=LabKind.FALL, count=1),
    )


def test_a_boss_whose_entry_reads_falls_shows_the_fall_even_at_zero() -> None:
    rows = night_rows(deaths=[death_facts(1, 1, 10)], suicide=Suicide.FALL, lead_ms=15_000)

    assert KindCount(kind=LabKind.FALL, count=0) in build_night_page(rows).kind_counts


def test_a_boss_without_an_entry_shows_no_fall() -> None:
    kinds = [count.kind for count in build_night_page(a_night()).kind_counts]

    assert LabKind.FALL not in kinds


def test_falls_get_a_bar_of_their_own_apart_from_the_unnamed_abilities() -> None:
    killers = [
        KillerFacts(ability=None, scripted=0, one_shot=0, burst=0, attrition=0, fall=3,
                    unjudged=1),
        KillerFacts(ability="Venom Bolt", scripted=0, one_shot=0, burst=2, attrition=0,
                    fall=0, unjudged=0),
    ]
    rows = build_night_page(night_rows(killers=killers)).killers

    assert [(row.ability, row.is_fall, row.deaths, row.width) for row in rows] == [
        (None, True, 3, 100.0), ("Venom Bolt", False, 2, 66.67), (None, False, 1, 33.33)
    ]
    assert rows[0].kinds == (KindCount(kind=LabKind.FALL, count=3),)
    assert rows[2].kinds == (KindCount(kind=LabKind.UNJUDGED, count=1),)


def test_a_killer_row_holding_only_falls_gives_the_falls_bar_and_no_empty_unnamed_one() -> None:
    killers = [
        KillerFacts(ability=None, scripted=0, one_shot=0, burst=0, attrition=0, fall=3,
                    unjudged=0),
    ]
    rows = build_night_page(night_rows(killers=killers)).killers

    assert [(row.ability, row.is_fall, row.deaths) for row in rows] == [(None, True, 3)]


def test_a_falls_bar_comes_before_an_unnamed_bar_of_the_same_count() -> None:
    killers = [
        KillerFacts(ability=None, scripted=0, one_shot=0, burst=0, attrition=0, fall=2,
                    unjudged=2),
    ]
    rows = build_night_page(night_rows(killers=killers)).killers

    assert [(row.is_fall, row.deaths) for row in rows] == [(True, 2), (False, 2)]


def test_the_fall_and_call_lines_the_page_states_come_from_the_code_that_applies_them() -> None:
    page = build_night_page(night_rows(suicide=Suicide.FALL, lead_ms=15_000))

    assert (page.suicide, page.call_lead) == (Suicide.FALL, "15")
    assert (
        page.edge_percentile, page.look_back_seconds, page.cascade_percent, page.cascade_seconds
    ) == (95, 5, 25, "7,5")
    assert build_night_page(night_rows(suicide=Suicide.FALL, lead_ms=12_500)).call_lead == "12,5"
    without = build_night_page(a_night())
    assert (without.suicide, without.call_lead) == (None, None)

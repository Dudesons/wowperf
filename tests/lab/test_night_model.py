# ABOUTME: The night page's builder: pulls, marks, figures, kinds, killers and defensives.
# ABOUTME: Facts in, a frozen page out; every figure formatted here and tested here.

from collections.abc import Sequence
from datetime import UTC, datetime

import pytest

from tests.lab.contact_nights import contacts, night
from wowperf.domain.season import DefensiveAbility, Defensives
from wowperf.lab.contacts_model import build_contacts
from wowperf.lab.death_classes import ClassCount, DeathClass, DeathSpeed
from wowperf.lab.defensive_tips import DeathPlace
from wowperf.lab.falls import LabKind, LossReason
from wowperf.lab.figures import Spread
from wowperf.lab.glossary import Covers, Glossary
from wowperf.lab.night_model import (
    DeathFacts,
    NightRows,
    PooledFacts,
    PullFacts,
    ToolFacts,
    build_night_page,
)
from wowperf.lab.reductions import FatalBlow, Removed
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
    ability_id: int | None = 900,
    is_loss: bool = False,
    life: int | None = 1_000_000,
    speed: tuple[int, int] | None = None,
) -> DeathFacts:
    """A death of `kind`; a burst or an attrition took `speed`, its milliseconds and its hits,
    by default one that its kind allows."""
    if speed is None and kind in (LabKind.BURST, LabKind.ATTRITION):
        speed = (300, 4) if kind is LabKind.BURST else (4_200, 6)
    took_ms, hits = speed or (None, None)
    return DeathFacts(
        fight_id=fight_id, order=order, at_ms=at_s * 1000, is_loss=is_loss, kind=kind,
        player=player, server="Hyjal", class_name="Mage", spec="Frost", ability=ability,
        ability_id=None if ability is None else ability_id,
        max_hit_points=life, killing_hit=None if life is None else 400_000,
        window_damage=None if life is None else 800_000, took_ms=took_ms, hits=hits,
    )


def tool(
    fight_id: int, order: int, ability: str, state: str, *, group: str = "own"
) -> ToolFacts:
    """The state of a tool of the player of the pull's death `order`, at that death."""
    return ToolFacts(
        fight_id=fight_id, order=order, group=group, ability_id=len(ability), ability=ability,
        state=state,
    )


def pooled(player: str, ability: str, *, deaths: int = 1, **states: int) -> PooledFacts:
    """A player's defensive over their deaths, with the id `tool` gives one of its name."""
    counts = {"ability_id": len(ability), "ready": 0, "held": 0, "faded": 0, "pressed": 0,
              "cooldown": 0, "unjudged": 0, "unseen": 0, **states}
    return PooledFacts(player=player, server="Hyjal", ability=ability, deaths=deaths, **counts)


def night_rows(
    pulls: Sequence[PullFacts] = (),
    deaths: Sequence[DeathFacts] = (),
    tools: Sequence[ToolFacts] = (),
    pooled_rows: Sequence[PooledFacts] = (),
    report_start_ms: int | None = NIGHT_MS,
    suicide: Suicide | None = None,
    lead_ms: int | None = None,
) -> NightRows:
    """A night. A death's pull that `pulls` does not give is one like any other: every death
    the lab reads is in a pull it reads too."""
    unsaid = {death.fight_id for death in deaths} - {pull.fight_id for pull in pulls}
    return NightRows(
        report_code="abc123", boss="Ula'tek", difficulty=5, report_start_ms=report_start_ms,
        pulls=(
            *pulls,
            *(pull_facts(each, start_s=1_000 * each, length_s=300) for each in sorted(unsaid)),
        ),
        deaths=tuple(deaths), tools=tuple(tools),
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


def test_a_mark_says_how_its_death_came() -> None:
    marks = build_night_page(a_night()).pulls[0].marks

    assert [(mark.death_class, mark.speed) for mark in marks] == [
        (DeathClass.UNDER_ONE, DeathSpeed(hits=4, took="0,3")),
        (DeathClass.OVER_THREE, DeathSpeed(hits=6, took="4,2")),
        (DeathClass.UNDER_ONE, DeathSpeed(hits=4, took="0,3")),
        (DeathClass.ONE_SHOT, None),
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


def test_the_night_s_deaths_are_counted_by_class() -> None:
    assert build_night_page(a_night()).classes == (
        ClassCount(death_class=DeathClass.SCRIPTED, count=1),
        ClassCount(death_class=DeathClass.ONE_SHOT, count=1),
        ClassCount(death_class=DeathClass.UNDER_ONE, count=2),
        ClassCount(death_class=DeathClass.ONE_TO_THREE, count=0),
        ClassCount(death_class=DeathClass.OVER_THREE, count=1),
    )


def test_killing_abilities_come_largest_first_with_their_classes() -> None:
    deaths = [
        death_facts(1, 1, 10, LabKind.ONE_SHOT, ability="Acidic Expulsion", ability_id=901),
        *(death_facts(2, order, 10 * order) for order in (1, 2, 3)),
        death_facts(2, 4, 40, LabKind.BURST, speed=(1_800, 5)),
    ]
    rows = build_night_page(night_rows(deaths=deaths)).killers

    assert [(row.ability, row.deaths, row.width) for row in rows] == [
        ("Venom Bolt", 4, 100.0), ("Acidic Expulsion", 1, 25.0)
    ]
    assert rows[0].classes == (
        ClassCount(death_class=DeathClass.UNDER_ONE, count=3),
        ClassCount(death_class=DeathClass.ONE_TO_THREE, count=1),
    )


@pytest.mark.parametrize("reverse", [False, True])
def test_killers_alike_in_count_and_label_come_in_the_order_of_their_ids(reverse: bool) -> None:
    # Each ability has one death of its own class, so the page shows which row is which.
    deaths = [
        death_facts(1, 1, 10, LabKind.SCRIPTED, ability_id=5),
        death_facts(1, 2, 20, LabKind.ONE_SHOT, ability_id=9),
    ]
    rows = build_night_page(night_rows(deaths=deaths[::-1] if reverse else deaths)).killers

    assert [row.classes[0].death_class for row in rows] == [
        DeathClass.SCRIPTED, DeathClass.ONE_SHOT
    ]


@pytest.mark.parametrize("reverse", [False, True])
def test_tools_alike_in_every_key_come_in_the_order_of_their_ids(reverse: bool) -> None:
    tools = [
        pooled("Emberkin", "Ice Block", ability_id=ability_id, held=1) for ability_id in (5, 9)
    ]
    page = build_night_page(night_rows(pooled_rows=tools[::-1] if reverse else tools))
    assert [row.ability_id for row in page.pooled] == [5, 9]


def test_defensives_come_readiest_first_and_one_never_seen_is_left_out() -> None:
    rows = night_rows(pooled_rows=[
        pooled("Emberkin", "Ice Block", deaths=3, ready=1, cooldown=2),
        pooled("Stonewake", "Shield Wall", deaths=2, ready=2),
        pooled("Emberkin", "Mirror Image", deaths=3, unseen=3),
    ])
    assert [(row.player, row.ability) for row in build_night_page(rows).pooled] == [
        ("Stonewake", "Shield Wall"), ("Emberkin", "Ice Block")
    ]


def test_a_press_that_may_not_have_covered_the_blow_and_one_not_judged_read_as_unknown() -> None:
    assert pooled("Emberkin", "Ice Block", deaths=5, pressed=2, unjudged=1, held=2).unknown == 3


def test_each_counted_death_is_read_with_the_tools_of_its_own_player() -> None:
    rows = night_rows(
        deaths=[death_facts(1, 1, 10), death_facts(1, 2, 20, player="Stonewake"),
                death_facts(2, 1, 10)],
        tools=[
            tool(1, 1, "Ice Block", "ready"),
            tool(1, 1, "healthstone", "pressed", group="consumable"),
            tool(1, 2, "Shield Wall", "cooldown"),
            tool(2, 1, "Ice Block", "held"),
        ],
    )
    page = build_night_page(rows)

    assert [(row.player, row.ready, row.active, row.used) for row in page.defensives.rows] == [
        ("Emberkin", 1, 1, 0), ("Stonewake", 0, 0, 1)
    ]
    assert [(row.player, row.deaths, row.drunk) for row in page.consumables.rows] == [
        ("Emberkin", 1, 1)
    ]
    assert (page.consumables.deaths, page.consumables.unsaid) == (3, 2)


def test_a_defensive_s_tooltip_places_its_deaths_by_the_page_s_own_pull_numbers() -> None:
    """The report's second fight is the boss's first pull. A consumable has no tooltip."""
    page = build_night_page(night_rows(
        pulls=[
            pull_facts(5, start_s=2_000, length_s=100), pull_facts(2, start_s=1_000, length_s=100)
        ],
        deaths=[
            death_facts(2, 1, 63), death_facts(5, 1, 75, LabKind.FALL, ability=None),
            death_facts(5, 2, 80, player="Stonewake"),
        ],
        tools=[
            tool(2, 1, "Ice Block", "ready"), tool(5, 1, "Ice Block", "cooldown"),
            tool(2, 1, "Mirror Image", "faded"), tool(5, 1, "Mirror Image", "unseen"),
            tool(5, 1, "healthstone", "ready", group="consumable"),
        ],
    ).model_copy(update={
        "base_defensives": Defensives(entries=(("Mage/Frost", (
            DefensiveAbility(ability_id=9, name="Ice Block", cooldown_seconds=240),
        )),)),
        "defensive_sentences": Glossary(reviewed="24/12/2026", spells={9: "Une prison de glace."}),
    }))

    block, image = (
        page.defensive_tips[("Emberkin", "Hyjal", len(name), name)]
        for name in ("Ice Block", "Mirror Image")
    )
    assert len(page.defensive_tips) == 2
    assert (block.sentence, block.cooldowns) == ("Une prison de glace.", ("4 min",))
    assert block.ready == (
        DeathPlace(
            attempt=1, clock="1:03", ability="Venom Bolt", death_class=DeathClass.UNDER_ONE
        ),
    )
    assert image.untouched == (
        DeathPlace(attempt=2, clock="1:15", ability=None, death_class=DeathClass.FALL),
    )
    assert (image.sentence, image.cooldowns) == (None, ())
    assert page.defensives_reviewed == "24/12/2026"


def test_a_defensive_is_set_against_the_blow_of_its_own_death() -> None:
    """Two deaths of one pull, and the first of another: a blow is that of its pull and order."""
    name = "Ice Block"
    page = build_night_page(night_rows(
        deaths=[death_facts(1, 1, 30), death_facts(1, 2, 60), death_facts(2, 1, 40)],
        tools=[tool(1, 1, name, "ready"), tool(1, 2, name, "ready"), tool(2, 1, name, "ready")],
    ).model_copy(update={
        "defensive_sentences": Glossary(reductions={len(name): Covers.ALL}),
        "removed": (Removed(
            player="Emberkin", server="Hyjal", spec="Frost", defensive=name, area=False,
            share=0.3,
        ),) * 3,
        "blows": (
            FatalBlow(fight_id=1, order=2, size=1_000, overkill=100, area=False),
            FatalBlow(fight_id=2, order=1, size=1_000, overkill=900, area=False),
        ),
    }))
    [tip] = page.defensive_tips.values()

    assert tip.reductions == ("30 %",)
    assert [(spot.attempt, spot.clock, spot.enough) for spot in tip.ready] == [
        (1, "0:30", None), (1, "1:00", True), (2, "0:40", False)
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
    assert page.call_deaths == 4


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


def test_a_boss_whose_entry_reads_falls_shows_the_fall_even_at_zero() -> None:
    fell = death_facts(1, 2, 20, LabKind.FALL, ability=None)
    for deaths, count in (([death_facts(1, 1, 10)], 0), ([death_facts(1, 1, 10), fell], 1)):
        rows = night_rows(deaths=deaths, suicide=Suicide.FALL, lead_ms=15_000)

        assert build_night_page(rows).classes[-1] == ClassCount(
            death_class=DeathClass.FALL, count=count
        )


def test_a_boss_without_an_entry_shows_no_fall() -> None:
    classes = [count.death_class for count in build_night_page(a_night()).classes]

    assert DeathClass.FALL not in classes


def test_falls_get_a_bar_of_their_own_apart_from_the_unnamed_abilities() -> None:
    fell = [death_facts(1, order, order, LabKind.FALL, ability=None) for order in (1, 2, 3)]
    deaths = [
        *fell,
        death_facts(2, 1, 10), death_facts(2, 2, 20),
        death_facts(3, 1, 10, LabKind.UNJUDGED, ability=None, life=None),
    ]
    rows = build_night_page(night_rows(deaths=deaths)).killers

    assert [(row.ability, row.is_fall, row.deaths, row.width) for row in rows] == [
        (None, True, 3, 100.0), ("Venom Bolt", False, 2, 66.67), (None, False, 1, 33.33)
    ]
    assert rows[0].classes == (ClassCount(death_class=DeathClass.FALL, count=3),)
    assert rows[2].classes == (ClassCount(death_class=DeathClass.UNJUDGED, count=1),)


def test_a_falls_bar_comes_before_an_unnamed_bar_of_the_same_count() -> None:
    deaths = [
        death_facts(1, 1, 10, LabKind.UNJUDGED, ability=None, life=None),
        death_facts(1, 2, 20, LabKind.FALL, ability=None),
    ]
    rows = build_night_page(night_rows(deaths=deaths)).killers

    assert [(row.is_fall, row.deaths) for row in rows] == [(True, 1), (False, 1)]


def test_the_fall_and_call_lines_the_page_states_come_from_the_code_that_applies_them() -> None:
    page = build_night_page(night_rows(suicide=Suicide.FALL, lead_ms=15_000))

    assert (page.suicide, page.call_lead) == (Suicide.FALL, "15")
    assert (
        page.edge_percentile, page.look_back_seconds, page.cascade_percent, page.cascade_seconds
    ) == (95, 5, 25, "7,5")
    assert build_night_page(night_rows(suicide=Suicide.FALL, lead_ms=12_500)).call_lead == "12,5"
    without = build_night_page(a_night())
    assert (without.suicide, without.call_lead) == (None, None)


def test_an_ability_measured_that_killed_no_one_tonight_has_its_tooltip_too() -> None:
    measured = build_contacts(night(contacts(901), contacts(900)))
    rows = a_night().model_copy(update={
        "glossary": Glossary(reviewed="23/12/2026", spells={901: "Une flaque."}),
    })

    page = build_night_page(rows, measured)

    assert page.contacts == measured
    assert {key: (each.name, each.deaths) for key, each in page.spells.items()} == {
        # What killed tonight keeps the name its deaths give it.
        900: ("Venom Bolt", 5), 901: ("Bolt 901", 0),
    }
    assert page.spells[901].sentence == "Une flaque."


def test_each_ability_the_page_names_has_one_tooltip_over_every_death_it_made() -> None:
    rows = a_night()
    page = build_night_page(rows.model_copy(update={
        "deaths": (
            *rows.deaths,
            death_facts(2, 1, 20, LabKind.FALL, ability=None),
            death_facts(2, 2, 30, ability="Acid", ability_id=901),
        ),
        "glossary": Glossary(reviewed="23/12/2026", spells={901: "Une flaque."}),
    }))

    assert {key: (each.name, each.deaths) for key, each in page.spells.items()} == {
        900: ("Venom Bolt", 5), 901: ("Acid", 1)
    }
    assert page.spells[901].sentence == "Une flaque."
    assert page.reviewed == "23/12/2026"
    assert [killer.ability_id for killer in page.killers] == [900, None, 901]
    assert [mark.ability_id for mark in page.pulls[1].marks] == [None, 901]

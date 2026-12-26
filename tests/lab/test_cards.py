# ABOUTME: The night's death cards: the life curve, what took it, the end, and what was left.
# ABOUTME: Facts in, frozen cards out; every figure and every order a card shows is tested here.

from collections.abc import Sequence
from typing import Any

import pytest

from tests.lab.card_nights import LIFE, external, heal, hit, press
from tests.lab.test_night_model import death_facts, night_rows, pooled, pull_facts, tool
from wowperf.domain.analysis.what_hit import LISTED_PERCENT, MARKED_PERCENT
from wowperf.domain.report.health_curve import (
    MARK_GAP,
    MARK_LIFT,
    MARK_SIZE,
    PLOT_BOTTOM,
    PLOT_TOP,
    PLOT_X0,
    PLOT_X1,
)
from wowperf.domain.report.model import HealthCurve
from wowperf.lab.card_rows import RUN_UP_MS, CardRows, HitFacts
from wowperf.lab.cards import (
    Card,
    Choice,
    DeathsView,
    HitRow,
    Rest,
    SameDeaths,
    build_deaths,
    percent,
)
from wowperf.lab.death_classes import DeathClass
from wowperf.lab.falls import LabKind
from wowperf.lab.night_model import DeathFacts, NightRows, ToolFacts, build_night_page
from wowperf.lab.spell_facts import SpellFacts

BOLT = SpellFacts(
    ability_id=900, icon="spell_x.jpg", casters=(), over_time=False, share=None, high_share=None
)


def built(rows: NightRows) -> DeathsView:
    view = build_deaths(rows, build_night_page(rows))
    assert view is not None
    return view


def card_of(
    *hits: HitFacts,
    death: DeathFacts | None = None,
    tools: Sequence[ToolFacts] = (),
    more: Sequence[DeathFacts] = (),
    **cards: Any,
) -> Card:
    """The first card of a night whose first death took `hits`."""
    rows = night_rows(deaths=[death or death_facts(1, 1, 30), *more], tools=tools)
    view = built(rows.model_copy(update={
        "cards": CardRows(hits=hits, **cards), "spells": (BOLT,), "phases": {1: "P1", 2: "P2"},
    }))
    return view.pulls[0].cards[0]


def burst(hits: int, took_ms: int = 300) -> DeathFacts:
    return death_facts(1, 1, 30, speed=(took_ms, hits))


@pytest.mark.parametrize(
    ("value", "text"),
    [(0, "0"), (0.02, "moins de 1"), (0.99, "moins de 1"), (1, "1"), (33.6, "34")],
)
def test_a_share_of_a_life_is_whole_and_a_small_one_is_not_none(value: float, text: str) -> None:
    assert percent(value) == text


def test_a_night_nobody_died_on_has_no_deaths_to_show() -> None:
    rows = night_rows(pulls=[pull_facts(1, start_s=1_000, length_s=300)])

    assert build_deaths(rows, build_night_page(rows)) is None


def test_the_cards_come_by_pull_as_the_page_numbers_them_then_by_death() -> None:
    rows = night_rows(
        pulls=[
            pull_facts(7, start_s=3_000, length_s=300, kill=True),
            pull_facts(9, start_s=1_000, length_s=240, boss=12.34),
            pull_facts(8, start_s=2_000, length_s=60),
        ],
        deaths=[death_facts(9, 2, 41), death_facts(9, 1, 30), death_facts(7, 1, 150)],
    )
    view = built(rows)

    assert view.deaths == 3
    assert [(pull.attempt, pull.duration, pull.kill, pull.boss_percent) for pull in view.pulls] == [
        (1, "4:00", False, "12,3"), (3, "5:00", True, None)
    ]
    assert [[(card.key, card.order, card.clock) for card in pull.cards] for pull in view.pulls] == [
        [("1-1", 1, "0:30"), ("1-2", 2, "0:41")], [("3-1", 1, "2:30")]
    ]


def line(curve: HealthCurve | None) -> list[tuple[float, int]]:
    """The corners of a card's line, as seconds before the death and hundredths of a life."""
    assert curve is not None
    return [(seconds(corner.x), hundredths(corner.y)) for corner in curve.points]


def dots(curve: HealthCurve | None) -> list[tuple[float, int]]:
    """The readings of a card's curve, in the same units."""
    assert curve is not None
    return [(seconds(dot.x), hundredths(dot.y)) for dot in curve.readings]


def seconds(x: float) -> float:
    return round(RUN_UP_MS / 1000 * (PLOT_X1 - x) / (PLOT_X1 - PLOT_X0), 1)


def hundredths(y: float) -> int:
    return round(100 * (PLOT_BOTTOM - y) / (PLOT_BOTTOM - PLOT_TOP))


def test_the_line_holds_the_life_a_hit_left_until_the_next_one_lands() -> None:
    curve = card_of(hit(9_000, 5, 95), hit(5_000, 40, 55), hit(0, 55, 0)).curve

    assert line(curve) == [(9, 95), (5, 95), (5, 55), (0, 55), (0, 0)]
    assert dots(curve) == [(9, 95), (5, 55), (0, 0)]


def test_a_life_the_log_states_wins_over_the_arithmetic() -> None:
    curve = card_of(hit(9_000, 10, 90), hit(5_000, 10, 50), hit(0, 50, 0)).curve

    assert line(curve) == [(9, 90), (5, 90), (5, 50), (0, 50), (0, 0)]


def test_a_heal_between_two_readings_lifts_the_line_and_is_no_dot() -> None:
    curve = card_of(
        hit(9_000, 40, 60), hit(3_000, 30, 60), hit(0, 60, 0), heals=(heal(6_000, 300_000),)
    ).curve

    assert line(curve) == [(9, 60), (6, 60), (6, 90), (3, 90), (3, 60), (0, 60), (0, 0)]
    assert dots(curve) == [(9, 60), (3, 60), (0, 0)]


def test_a_hit_whose_life_the_log_does_not_state_is_taken_off_and_is_no_dot() -> None:
    curve = card_of(hit(8_000, 10, 90), hit(4_000, 30, None), hit(0, 60, 0)).curve

    assert line(curve) == [(8, 90), (4, 90), (4, 60), (0, 60), (0, 0)]
    assert dots(curve) == [(8, 90), (0, 0)]


def test_a_soak_and_a_press_move_nothing() -> None:
    still = [hit(8_000, 10, 90), hit(0, 90, 0)]
    curve = card_of(
        *still, heals=(heal(5_000, 200_000, soak=True),), presses=(press(4_000),)
    ).curve

    assert line(curve) == line(card_of(*still).curve)


def test_the_life_never_goes_under_nothing() -> None:
    """More taken than was left, with no life stated: the heal after it is added to nothing."""
    curve = card_of(
        hit(8_000, 80, 20), hit(6_000, 50, None, 901), hit(0, 10, None),
        heals=(heal(4_000, 100_000),),
    ).curve

    assert line(curve) == [(8, 20), (6, 20), (6, 0), (4, 0), (4, 10), (0, 10), (0, 0)]


def test_from_the_killing_blow_on_the_life_is_nothing() -> None:
    """A heal the log writes between the blow and the death brings nobody back."""
    curve = card_of(
        hit(8_000, 50, 50), hit(2_000, 50, 0), hit(500, 1, None, 901),
        heals=(heal(1_000, 300_000),),
    ).curve

    assert line(curve) == [(8, 50), (2, 50), (2, 0), (0, 0)]


def test_a_blow_that_goes_past_nothing_sets_the_line_to_the_life_it_took() -> None:
    curve = card_of(hit(8_000, 50, 50), hit(2_000, 30, 0, overkill=70_000)).curve

    assert line(curve) == [(8, 50), (2, 50), (2, 30), (2, 0), (0, 0)]


def test_of_two_hits_of_the_killing_ability_at_one_instant_the_one_past_nothing_is_the_blow(
) -> None:
    """The line, the sentence and the end of a one-shot all read that one, wherever it is listed."""
    plain, blow = hit(1_000, 10, 85), hit(1_000, 85, 0, overkill=70_000)
    one_shot = death_facts(1, 1, 30, LabKind.ONE_SHOT)

    for pair in ((plain, blow), (blow, plain)):
        card = card_of(hit(8_000, 5, 95), *pair, death=one_shot)
        assert (card.fatal, card.rows[0].last) == ("85", "85")
        assert line(card.curve)[-3:] == [(1, 85), (1, 0), (0, 0)]


def test_a_hit_of_the_named_ability_that_left_some_life_is_not_the_blow() -> None:
    """It did not kill: the walk follows the lives stated after it, and nothing is the end."""
    card = card_of(
        hit(6_000, 20, 80), hit(4_000, 20, 60, 901), hit(2_000, 30, 30, 901),
        death=death_facts(1, 1, 30, LabKind.ONE_SHOT),
    )

    assert line(card.curve) == [
        (6, 80), (4, 80), (4, 60), (2, 60), (2, 30), (0, 30), (0, 0)
    ]
    assert (card.fatal, card.has_last) == (None, False)
    assert [row.last for row in card.rows] == [None, None]


def test_a_death_that_names_no_ability_falls_to_nothing_at_the_death_alone() -> None:
    fall = death_facts(1, 1, 30, LabKind.FALL, ability=None)
    curve = card_of(hit(4_000, 30, 70), death=fall).curve

    assert line(curve) == [(4, 70), (0, 70), (0, 0)]


def test_a_life_above_its_maximum_is_drawn_at_the_maximum() -> None:
    curve = card_of(hit(1_000, 10, 130), hit(0, 60, 0)).curve

    assert line(curve)[0] == dots(curve)[0] == (1, 100)


def test_one_reading_before_the_death_makes_a_line() -> None:
    """The arithmetic runs from it to the death."""
    curve = card_of(hit(5_000, 40, 60), hit(1_000, 20, None)).curve

    assert line(curve) == [(5, 60), (1, 60), (1, 0), (0, 0)]
    assert dots(curve) == [(5, 60)]


@pytest.mark.parametrize("last", [hit(0, 60, 0), hit(0, 60, None)])
def test_a_life_first_read_at_the_death_or_never_makes_no_curve(last: HitFacts) -> None:
    assert card_of(hit(1_000, 10, None), last, heals=(heal(500, 90_000),)).curve is None


def test_a_heavy_hit_carries_its_icon_over_the_life_it_found_and_close_ones_are_lifted() -> None:
    heavy = MARKED_PERCENT
    curve = card_of(
        hit(9_000, heavy - 1, 92), hit(3_000, heavy, 84), hit(2_900, heavy, 76),
        hit(0, 76, 0),
    ).curve

    assert curve is not None
    assert [mark.ability_id for mark in curve.marks] == [900, 900, 900]
    assert [seconds(mark.x + MARK_SIZE / 2) for mark in curve.marks] == [3, 2.9, 0]
    found = [hundredths(mark.y + MARK_GAP + MARK_SIZE) for mark in curve.marks]
    lifted = round(100 * MARK_LIFT / (PLOT_BOTTOM - PLOT_TOP))
    assert found == [92, 84 + lifted, 76]


def test_a_hit_a_shield_took_whole_has_no_icon() -> None:
    """The curve draws the health, and this one cost none, though it took half a life."""
    curve = card_of(
        hit(5_000, 0, 60).model_copy(update={"took": LIFE // 2, "absorbed": LIFE // 2}),
        hit(0, 60, 0),
    ).curve

    assert curve is not None
    assert [seconds(mark.x + MARK_SIZE / 2) for mark in curve.marks] == [0]


@pytest.mark.parametrize(
    ("death", "since"),
    [
        (burst(2, took_ms=2_500), 2.5),
        (burst(2, took_ms=14_000), 10),
        (burst(1, took_ms=0), None),
        (death_facts(1, 1, 30, LabKind.ONE_SHOT), None),
        (death_facts(1, 1, 30, LabKind.UNJUDGED), None),
    ],
)
def test_the_end_is_shaded_over_the_time_it_took(death: DeathFacts, since: float | None) -> None:
    curve = card_of(hit(4_000, 10, 90), hit(0, 90, 0), death=death).curve

    assert curve is not None
    assert (None if curve.zone is None else seconds(curve.zone.x)) == since


def test_each_ability_has_a_row_the_one_that_took_the_end_first() -> None:
    card = card_of(
        hit(9_000, 50, 50, 901), hit(8_000, 30, 60, 901), hit(400, 20, 40, 902),
        hit(100, 25, 15, 900), hit(0, 15, 0, 901),
        death=burst(3),
    )

    assert card.has_last
    assert card.rows == (
        HitRow(ability="Bolt 900", ability_id=900, hits=1, biggest="25", taken="25",
               width=26.3, last="25"),
        HitRow(ability="Bolt 902", ability_id=902, hits=1, biggest="20", taken="20",
               width=21.1, last="20"),
        HitRow(ability="Bolt 901", ability_id=901, hits=3, biggest="50", taken="95",
               width=100, last="15"),
    )


def test_abilities_with_no_part_in_the_end_come_by_what_they_took() -> None:
    card = card_of(
        hit(9_000, 10, 90, 901), hit(8_000, 30, 60, 902), hit(7_000, 10, 50, 903),
        hit(0, 50, 0), death=burst(1, took_ms=0),
    )

    assert [(row.ability_id, row.last) for row in card.rows] == [
        (900, "50"), (902, None), (901, None), (903, None)
    ]


@pytest.mark.parametrize("kind", [LabKind.ONE_SHOT, LabKind.SCRIPTED])
def test_the_end_of_a_death_in_one_blow_is_its_last_blow_alone(kind: LabKind) -> None:
    card = card_of(
        hit(2_000, 30, 70), hit(500, 70, 0), hit(0, 10, 0, 901),
        death=death_facts(1, 1, 30, kind),
    )

    assert [(row.ability_id, row.last) for row in card.rows] == [(900, "70"), (901, None)]


def test_of_two_identical_hits_at_one_instant_one_alone_is_the_end_of_a_one_shot() -> None:
    card = card_of(
        hit(2_000, 20, 80), hit(0, 40, 0), hit(0, 40, 0),
        death=death_facts(1, 1, 30, LabKind.ONE_SHOT),
    )

    assert [(row.hits, row.last) for row in card.rows] == [(3, "40")]


@pytest.mark.parametrize("kind", [LabKind.FALL, LabKind.UNJUDGED])
def test_a_death_whose_end_is_not_known_has_no_such_column(kind: LabKind) -> None:
    card = card_of(hit(500, 40, 60), death=death_facts(1, 1, 30, kind, ability=None))

    assert not card.has_last
    assert [row.last for row in card.rows] == [None]


def test_a_blow_the_log_does_not_hold_leaves_the_end_unknown() -> None:
    card = card_of(hit(500, 40, 60, 901), death=death_facts(1, 1, 30, LabKind.ONE_SHOT))

    assert not card.has_last


def test_an_end_longer_than_the_card_is_all_of_its_hits() -> None:
    card = card_of(hit(9_000, 40, 60), hit(0, 60, 0, 901), death=burst(5, took_ms=12_000))

    assert [row.last for row in card.rows] == ["60", "40"]


def test_a_shield_s_share_counts_and_small_abilities_are_counted_apart() -> None:
    small = {"took": LIFE * LISTED_PERCENT // 100 - 1}
    card = card_of(
        hit(900, 1, 99, 901), hit(800, 0, 99, 902).model_copy(update=small),
        hit(700, 0, 99, 903).model_copy(update=small),
        hit(0, 30, 0).model_copy(update={"took": 500_000}),
    )

    assert [(row.ability_id, row.taken) for row in card.rows] == [(900, "50"), (901, "1")]
    assert card.small == 2


def test_a_life_the_death_does_not_carry_is_the_highest_the_hits_state() -> None:
    card = card_of(
        hit(900, 20, 80), hit(0, 80, 0, max_life=2 * LIFE),
        death=death_facts(1, 1, 30, life=None),
    )

    assert (card.taken, card.rows[0].taken) == ("50", "50")


def test_with_no_life_at_all_nothing_is_set_against_one() -> None:
    card = card_of(hit(0, 80, None), death=death_facts(1, 1, 30, life=None))

    assert (card.taken, card.healed, card.shielded) == (None, None, None)
    assert (card.rows, card.each, card.first_life, card.curve) == ((), (), None, None)


def test_with_no_hit_at_all_there_is_no_figure_though_the_life_is_known() -> None:
    card = card_of(heals=(heal(900, 52_000), heal(800, 310_000, soak=True)))

    assert (card.taken, card.healed, card.shielded) == (None, None, None)
    assert (card.first_life, card.first_at, card.fatal) == (None, None, None)
    assert (card.rows, card.small, card.each, card.curve) == ((), 0, (), None)
    assert not card.has_last


def test_the_sentence_gives_the_first_life_at_its_own_moment_and_the_balance() -> None:
    card = card_of(
        hit(9_800, 5, None), hit(9_400, 20, 60), hit(0, 65, 0),
        heals=(
            heal(9_900, 12_000), heal(8_000, 300_000, soak=True), heal(7_000, 40_000),
            heal(100, 10_000, soak=True),
        ),
    )

    assert (card.first_life, card.first_at) == ("80", "9,4")
    assert (card.taken, card.healed, card.shielded) == ("90", "5", "31")


def test_a_death_nothing_healed_says_none() -> None:
    card = card_of(hit(0, 65, 0))

    assert (card.healed, card.shielded) == ("0", "0")


@pytest.mark.parametrize(
    ("last", "fatal"),
    [
        (hit(0, 12, 0), "12"),
        (hit(0, 0, 0, lost=2_000), "moins de 1"),
        (hit(0, 12, 0, 901), None),
        (hit(0, 12, 3), None),
        (hit(0, 12, None), None),
        # A shield took it whole: it cost no health, and took nothing of what was left.
        (hit(0, 12, 0, lost=0), None),
    ],
)
def test_the_fatal_blow_is_said_only_where_the_log_shows_it_take_the_rest(
    last: HitFacts, fatal: str | None
) -> None:
    assert card_of(hit(500, 40, 60), last).fatal == fatal


def test_the_fatal_blow_is_said_though_another_ability_lands_after_it() -> None:
    assert card_of(hit(40, 60, 0), hit(0, 1, 0, 901)).fatal == "60"


def test_each_hit_is_listed_with_the_life_it_left() -> None:
    card = card_of(hit(1_240, 12, 88), hit(0, 3, None, 901))

    assert [(each.before, each.ability_id, each.taken, each.life) for each in card.each] == [
        ("1,2", 900, "12,0", "88"), ("0,0", 901, "3,0", None)
    ]


def test_the_player_s_defensives_come_by_state_with_their_seconds() -> None:
    card = card_of(tools=[
        tool(1, 1, "Ice Block", "cooldown").model_copy(update={"seconds": 61.0}),
        tool(1, 1, "Mirror Image", "faded").model_copy(update={"seconds": 2.5}),
        tool(1, 1, "Alter Time", "ready"),
        tool(1, 1, "healthstone", "pressed", group="consumable").model_copy(
            update={"seconds": 3.0}
        ),
    ])

    assert [
        (line.state, [(each.ability, each.seconds, each.owner) for each in line.tools])
        for line in card.own
    ] == [
        ("ready", [("Alter Time", None, None)]),
        ("faded", [("Mirror Image", "2,5 s", None)]),
        ("pressed", [("healthstone", "3,0 s", None)]),
        ("cooldown", [("Ice Block", "1 min 01", None)]),
    ]
    assert [line.tools[0].tip_id is None for line in card.own] == [False, False, True, False]


def test_a_defensive_never_seen_at_any_of_the_player_s_deaths_is_left_out() -> None:
    card = card_of(
        tools=[
            tool(1, 1, "Ice Block", "unseen"), tool(1, 2, "Ice Block", "ready"),
            tool(1, 1, "Mirror Image", "unseen"), tool(1, 2, "Mirror Image", "unseen"),
        ],
        more=[death_facts(1, 2, 90)],
    )

    assert [(line.state, [each.ability for each in line.tools]) for line in card.own] == [
        ("unseen", ["Ice Block"])
    ]


def test_what_the_others_could_give_is_named_with_its_owner_and_the_rest_counted() -> None:
    card = card_of(externals=(
        external("pressed", "Bríala", seconds=1.5), external("ready"), external("ready", "Bríala"),
        external("cooldown", seconds=30), external("unjudged"), external("unjudged", "Bríala"),
    ))

    assert [
        (line.state, [(each.ability, each.owner, each.seconds) for each in line.tools])
        for line in card.given
    ] == [
        ("ready", [("Ironbark", "Stonewake", None), ("Ironbark", "Bríala", None)]),
        ("pressed", [("Ironbark", "Bríala", "1,5 s")]),
    ]
    assert card.rest == Rest(cooldown=1, dead=0, unjudged=2)


def test_a_dead_owner_could_give_nothing_but_what_they_gave_is_said() -> None:
    card = card_of(externals=(
        external("ready", dead=True), external("cooldown", "Bríala", dead=True),
        external("pressed", "Emberkin", dead=True),
    ))

    assert [(line.state, len(line.tools)) for line in card.given] == [("pressed", 1)]
    assert card.rest == Rest(cooldown=0, dead=2, unjudged=0)


def test_an_external_its_owner_never_pressed_that_night_is_left_out() -> None:
    """One owner shares the other's name on another server, and never pressed theirs."""
    card = card_of(
        externals=(
            external("unseen"), external("unseen", owner_server="Dalaran"),
            external("unseen", "Bríala"), external("cooldown", order=2),
        ),
        more=[death_facts(1, 2, 90)],
    )

    assert [(line.state, [each.owner for each in line.tools]) for line in card.given] == [
        ("unseen", ["Stonewake"])
    ]
    assert card.rest == Rest(cooldown=0, dead=0, unjudged=0)


def test_a_death_says_its_phase_its_class_and_what_the_filters_read() -> None:
    card = card_of(death=death_facts(1, 1, 30).model_copy(update={"phase_id": 2}))

    assert (card.phase, card.phase_key, card.killer_key, card.player_key) == (
        "P2", "2", "900", "1"
    )
    assert (card.death_class, card.spec) == (DeathClass.UNDER_ONE, "Frost")


def test_the_choices_are_the_players_and_phases_of_the_deaths() -> None:
    first, second = death_facts(1, 1, 30), death_facts(1, 2, 40, player="Bríala")
    rows = night_rows(deaths=[
        first.model_copy(update={"phase_id": 2}), second.model_copy(update={"phase_id": 1}),
        first.model_copy(update={"order": 3, "server": "Dalaran", "phase_id": 1}),
    ]).model_copy(update={"phases": {1: "P1", 2: "P2", 3: "intermission"}})
    view = built(rows)

    assert view.players == (
        Choice(key="1", label="Bríala"), Choice(key="2", label="Emberkin (Dalaran)"),
        Choice(key="3", label="Emberkin (Hyjal)"),
    )
    assert view.player_keys["Emberkin", "Hyjal"] == "3"
    assert view.phases == (Choice(key="1", label="P1"), Choice(key="2", label="P2"))
    assert view.measured == {
        "death.1.900": SameDeaths(deaths=2, phase="1"),
        "death.2.900": SameDeaths(deaths=1, phase="2"),
    }


def test_a_namesake_whose_server_is_not_known_says_so() -> None:
    known = death_facts(1, 1, 30)
    view = built(night_rows(deaths=[
        known, known.model_copy(update={"order": 2, "server": None}),
    ]))

    assert [player.label for player in view.players] == [
        "Emberkin (serveur inconnu)", "Emberkin (Hyjal)"
    ]


def test_a_phase_the_night_has_no_name_for_is_said_to_be_unknown() -> None:
    """A pull lost at the instant a phase opens, where no pull spent time in it."""
    rows = night_rows(deaths=[death_facts(1, 1, 30).model_copy(update={"phase_id": 4})])
    view = built(rows.model_copy(update={"phases": {1: "P1"}}))

    assert view.pulls[0].cards[0].phase == "phase inconnue"
    assert view.phases == (Choice(key="4", label="phase inconnue"),)


def test_on_a_boss_that_names_no_phase_there_is_none_to_choose() -> None:
    view = built(night_rows(deaths=[
        death_facts(1, 1, 30), death_facts(1, 2, 40, ability=None),
    ]))

    assert view.phases == ()
    assert view.measured == {"death.900": SameDeaths(deaths=1, phase="")}


def test_the_page_s_own_defensives_name_the_tooltip_of_a_card() -> None:
    """The card opens the night page's tooltip, never one of its own."""
    rows = night_rows(
        deaths=[death_facts(1, 1, 30)], tools=[tool(1, 1, "Ice Block", "ready")],
        pooled_rows=[pooled("Emberkin", "Ice Block", ready=1)],
    )
    page = build_night_page(rows)
    view = build_deaths(rows, page)

    assert view is not None
    [line] = view.pulls[0].cards[0].own
    assert line.tools[0].tip_id in {tip.tip_id for tip in page.defensive_tips.values()}

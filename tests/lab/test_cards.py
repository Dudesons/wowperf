# ABOUTME: The night's death cards: the life curve, what took it, the end, and what was left.
# ABOUTME: Facts in, frozen cards out; every figure and every order a card shows is tested here.

from collections.abc import Sequence
from typing import Any

import pytest

from tests.lab.card_nights import (
    BARRIER,
    HYMN,
    LIFE,
    TRANQUILITY,
    external,
    heal,
    healer,
    healer_cooldown,
    hit,
    press,
)
from tests.lab.cooldown_nights import rich_cooldowns
from tests.lab.test_night_model import death_facts, night_rows, pooled, pull_facts, tool
from wowperf.domain.analysis.what_hit import LISTED_PERCENT, MARKED_PERCENT
from wowperf.domain.report.health_curve import (
    MARK_GAP,
    MARK_LIFT,
    MARK_SIZE,
    MOMENT_WIDTH,
    PLOT_BOTTOM,
    PLOT_TOP,
    PLOT_X0,
    PLOT_X1,
)
from wowperf.domain.report.model import HealthCurve
from wowperf.lab.card_healers import HealerRow
from wowperf.lab.card_rows import (
    RUN_UP_MS,
    CardRows,
    HealerCooldownFacts,
    HealerFacts,
    HealFacts,
    HitFacts,
)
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
from wowperf.lab.cooldowns_model import build_cooldowns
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


def test_a_life_stated_after_the_killing_blow_leaves_the_line_at_nothing() -> None:
    """The log writes a life on a hit that lands after the killing blow: the line stays at nothing
    from the blow to the death, and that hit's own dot keeps the life it states."""
    curve = card_of(hit(4_000, 60, 0), hit(2_000, 5, 20, 901)).curve

    assert curve is not None
    assert line(curve) == [(4, 0), (0, 0)]
    assert dots(curve) == [(4, 0), (2, 20)]


def test_a_life_stated_after_the_killing_blow_is_written_as_none_too() -> None:
    """A hit after the killing blow reads the walk's life, which is nothing, though the log states
    twenty per cent on it: its row says nothing under one per cent, as the blow's does."""
    card = card_of(hit(4_000, 60, 0), hit(2_000, 5, 20, 901))
    blow, later = card.events.rows

    assert (blow.life, later.life) == ("0 %", "0 %")
    assert later.panel[-1] == "Vie après : 0 %"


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

    assert [row.life for row in card.events.rows] == ["80 %", "60 %", "30 %"]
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
    assert (card.rows, card.first_life, card.curve) == ((), None, None)


def test_with_no_life_at_all_the_events_give_their_amounts_and_no_share() -> None:
    card = card_of(
        hit(5_000, 80, None), death=death_facts(1, 1, 30, life=None),
        heals=(heal(4_000, 30_000), heal(3_000, 20_000)),
    )

    assert told(card) == [
        ("5,0 s", "Bolt 900", None, "800 000 sur la vie", None),
        ("4,0 à 3,0 s", "Soins reçus", None, "2 soins de 1 joueur : Renew +50 000", None),
    ]


def test_with_no_hit_at_all_there_is_no_figure_though_the_life_is_known() -> None:
    card = card_of(heals=(heal(900, 52_000), heal(800, 310_000, soak=True)))

    assert (card.taken, card.healed, card.shielded) == (None, None, None)
    assert (card.first_life, card.first_at, card.fatal) == (None, None, None)
    assert (card.rows, card.small, card.curve) == ((), 0, None)
    assert [row.name for row in card.events.rows] == ["Soins reçus"]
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


def spaced(text: str) -> str:
    """A text with plain spaces between its thousands."""
    return text.replace("\u202f", " ")


def told(card: Card) -> list[tuple[str, str, str | None, str, str | None]]:
    """What each row of a card's events says, column by column."""
    return [
        (row.before, row.name, row.share, spaced(row.detail), row.life)
        for row in card.events.rows
    ]


def test_each_hit_is_a_row_with_what_it_took_and_the_life_after_it() -> None:
    card = card_of(
        hit(1_240, 12, 88, 903), hit(900, 3, None, 901, absorbed=20_000),
        hit(0, 0, 0, ability=None, absorbed=40_000),
    )

    assert told(card) == [
        ("1,2 s", "Bolt 903", "−12,0 %", "120 000 sur la vie", "88 %"),
        ("0,9 s", "Bolt 901", "−5,0 %", "30 000 sur la vie, 20 000 absorbés", "85 %"),
        ("0,0 s", "Capacité non nommée", "−4,0 %", "40 000 absorbés", "0 %"),
    ]


def test_a_life_above_nothing_under_a_hundredth_is_not_written_as_none() -> None:
    card = card_of(hit(5_000, 97, 3).model_copy(update={"life": 3_000}), hit(0, 3, 0))
    above, blow = card.events.rows

    assert (above.life, blow.life) == ("moins de 1 %", "0 %")
    assert above.panel[-1] == "Vie après : moins de 1 %"
    assert blow.panel[-1] == "Vie après : 0 %"


def test_a_hit_too_small_for_a_tenth_is_not_written_as_none() -> None:
    [row] = card_of(hit(0, 0, 50, lost=100)).events.rows

    assert row.share == "moins de 0,1 %"


def test_the_heals_and_soaks_between_two_hits_are_one_row_of_their_ends_and_their_sum() -> None:
    card = card_of(
        hit(9_000, 40, 60), hit(1_000, 5, 65), hit(0, 65, 0),
        heals=(
            heal(8_000, 30_000), heal(7_000, 20_000, caster="Bríala"),
            heal(6_000, 12_000, ability="Holy Nova"), heal(5_000, 10_000, ability="Smite"),
            heal(4_500, 1_000, ability="Leech", caster=None), heal(4_000, 310_000, soak=True),
        ),
    )

    assert told(card)[1] == (
        "8,0 à 4,0 s", "Soins reçus", "+7,3 %",
        "5 soins de 2 joueurs et de lanceurs non joueurs : Renew +5,0 %, Holy Nova +1,2 %, "
        "Smite +1,0 % · boucliers : 310 000 absorbés",
        "67 %",
    )
    assert len(card.events.rows) == 4


@pytest.mark.parametrize(
    ("heals", "row"),
    [
        (
            (heal(5_000, 30_000),),
            ("5,0 s", "Renew", "+3,0 %", "+30 000, lancé par Stonewake", "63 %"),
        ),
        (
            (heal(5_000, 30_000, caster=None),),
            ("5,0 s", "Renew", "+3,0 %", "+30 000, lancé par un non-joueur", "63 %"),
        ),
        (
            (heal(5_000, 30_000, soak=True),),
            ("5,0 s", "Power Word: Shield", None, "30 000 absorbés, lancé par Stonewake", "60 %"),
        ),
        (
            (heal(5_000, 30_000, soak=True), heal(4_990, 10_000, soak=True)),
            ("5,0 s", "Boucliers", None, "40 000 absorbés", "60 %"),
        ),
        (
            (heal(5_000, 30_000, ability=None),),
            ("5,0 s", "Capacité non nommée", "+3,0 %", "+30 000, lancé par Stonewake", "63 %"),
        ),
        (
            (heal(5_000, 30_000, caster=None), heal(4_000, 10_000, caster=None)),
            ("5,0 à 4,0 s", "Soins reçus", "+4,0 %",
             "2 soins de lanceurs non joueurs : Renew +4,0 %", "64 %"),
        ),
        (
            (heal(5_000, 30_000), heal(4_000, 310_000, soak=True)),
            ("5,0 à 4,0 s", "Soins reçus", "+3,0 %",
             "1 soin de 1 joueur : Renew +3,0 % · boucliers : 310 000 absorbés", "63 %"),
        ),
    ],
    ids=["heal", "no player", "soak", "soaks at one tenth", "unnamed", "no player at all", "mixed"],
)
def test_a_heal_a_soak_or_a_run_of_them_says_what_it_gave_and_who_cast_it(
    heals: tuple[HealFacts, ...], row: tuple[str, str, str | None, str, str | None]
) -> None:
    assert told(card_of(hit(9_000, 40, 60), hit(0, 60, 0), heals=heals))[1] == row


@pytest.mark.parametrize("shielder", ["Bríala", None], ids=["another player", "no player"])
def test_who_only_shielded_is_not_counted_among_those_who_healed(shielder: str | None) -> None:
    card = card_of(
        hit(9_000, 40, 60), hit(0, 60, 0),
        heals=(heal(5_000, 30_000), heal(4_000, 310_000, soak=True, caster=shielder)),
    )

    assert told(card)[1][3] == "1 soin de 1 joueur : Renew +3,0 % · boucliers : 310 000 absorbés"


def test_two_casters_of_one_name_are_two_players() -> None:
    card = card_of(
        hit(9_000, 40, 60), hit(0, 60, 0),
        heals=(heal(5_000, 30_000), heal(4_000, 10_000, caster_id=99), heal(3_000, 10_000)),
    )

    assert told(card)[1][3] == "3 soins de 2 joueurs : Renew +5,0 %"


def test_every_press_of_a_defensive_is_a_row_with_or_without_a_window() -> None:
    """Either cuts a run of heals: it tells what the player did between them."""
    card = card_of(
        hit(9_000, 40, 60), hit(0, 60, 0),
        heals=(heal(8_000, 10_000), heal(6_000, 10_000), heal(1_000, 10_000)),
        presses=(press(7_000), press(4_000, covered_ago_ms=(4_000, 1_500))),
    )

    assert [(row.name, row.share, row.detail) for row in card.events.rows if row.share is None] == [
        ("Ice Barrier", None, "le journal ne montre pas son effet"),
        ("Ice Barrier", None, "actif 2,5 s"),
    ]
    assert [row.name for row in card.events.rows] == [
        "Bolt 900", "Renew", "Ice Barrier", "Renew", "Ice Barrier", "Renew", "Bolt 900"
    ]


def test_a_heal_or_a_soak_of_nothing_is_counted_and_not_listed() -> None:
    card = card_of(
        hit(0, 60, 0),
        heals=(heal(900, 0), heal(800, 0, soak=True), heal(700, 5_000)),
    )

    assert card.events.unlisted == 2
    assert [row.name for row in card.events.rows] == ["Renew", "Bolt 900"]


def test_the_events_are_counted_by_what_they_are_not_by_their_rows() -> None:
    card = card_of(
        hit(9_000, 40, 60), hit(0, 60, 0), presses=(press(1_000),),
        heals=(heal(8_000, 10_000), heal(7_000, 10_000, soak=True), heal(6_000, 0)),
    )

    assert card.events.held == "2 coups, 2 soins et boucliers, 1 défensif"


def panels(card: Card) -> list[tuple[str, ...]]:
    return [tuple(spaced(line) for line in row.panel) for row in card.events.rows]


def test_a_hit_s_panel_gives_each_figure_it_has_then_its_moment_and_the_life_after() -> None:
    card = card_of(
        hit(1_240, 30, 40, struck=900_000, mitigated=400_000, absorbed=50_000),
        hit(0, 40, 0, overkill=150_000, is_area=True, is_tick=True),
    )

    assert panels(card) == [
        ("Coup brut : 900 000", "Réduit : 400 000", "Absorbé : 50 000",
         "Pris sur la vie : 300 000", "1,2 s avant la mort", "Vie après : 40 %"),
        ("Coup brut : 400 000", "Pris sur la vie : 400 000", "Excès : 150 000", "De zone",
         "Périodique", "0,0 s avant la mort", "Vie après : 0 %"),
    ]


def test_a_hit_before_any_life_is_known_has_no_life_after_it() -> None:
    card = card_of(hit(5_000, 10, None), hit(1_000, 40, 60))

    assert panels(card)[0] == (
        "Coup brut : 100 000", "Pris sur la vie : 100 000", "5,0 s avant la mort"
    )
    assert card.events.rows[0].life is None


def test_a_run_s_panel_gives_each_heal_and_each_soak_with_who_cast_it() -> None:
    card = card_of(
        hit(9_000, 40, 60), hit(0, 60, 0),
        heals=(heal(8_000, 30_000), heal(7_000, 20_000, caster=None),
               heal(6_000, 5_000, soak=True, caster="Bríala")),
    )

    assert panels(card)[1] == (
        "Renew, Stonewake : +30 000", "Renew, non-joueur : +20 000",
        "Power Word: Shield, Bríala : 5 000 absorbés", "8,0 à 6,0 s avant la mort",
        "Vie après : 65 %",
    )


def test_a_press_s_panel_gives_its_window_and_what_arrived_in_it() -> None:
    """A hit on either edge of the window arrived in it, and one past either did not."""
    card = card_of(
        hit(4_001, 1, 99), hit(4_000, 10, 89, struck=200_000, absorbed=50_000),
        hit(1_500, 5, 84, struck=70_000), hit(1_499, 1, 83), hit(0, 83, 0),
        presses=(press(4_000, covered_ago_ms=(4_000, 1_500)),),
    )

    assert panels(card)[2] == (
        "Actif 2,5 s", "Terminé 1,5 s avant la mort", "Coups bruts pendant : 270 000",
        "Absorbé : 50 000", "Pris sur la vie : 150 000", "4,0 s avant la mort",
        "Vie après : 89 %",
    )


def test_a_press_still_up_at_the_death_says_so_and_one_with_no_window_gives_no_figure() -> None:
    card = card_of(
        hit(9_000, 10, 90, 901),
        presses=(press(4_000, covered_ago_ms=(4_000, 0)), press(3_000)),
    )

    assert panels(card)[1:] == [
        ("Actif 4,0 s", "Encore actif à la mort", "Coups bruts pendant : 0",
         "Pris sur la vie : 0", "4,0 s avant la mort", "Vie après : 90 %"),
        ("Le journal ne montre pas son effet", "3,0 s avant la mort", "Vie après : 90 %"),
    ]


@pytest.mark.parametrize(
    ("state", "said"),
    [("held", "Encore actif à la mort"), ("faded", "Terminé 0,0 s avant la mort")],
)
def test_a_press_the_death_cut_short_is_told_as_the_card_s_own_defensives_tell_it(
    state: str, said: str
) -> None:
    """The log stamps the end of a buff the death strips a few milliseconds before the death."""
    own = tool(1, 1, "Ice Barrier", state).model_copy(update={"ability_id": BARRIER})
    card = card_of(tools=[own], presses=(press(2_500, covered_ago_ms=(2_500, 20)),))

    assert [line.state for line in card.own] == [state]
    assert panels(card)[0][1] == said


def test_of_two_presses_of_a_defensive_still_up_the_last_window_alone_is() -> None:
    own = tool(1, 1, "Ice Barrier", "held").model_copy(update={"ability_id": BARRIER})
    card = card_of(tools=[own], presses=(
        press(9_000, covered_ago_ms=(9_000, 6_000)), press(2_500, covered_ago_ms=(2_500, 20)),
    ))

    assert [panel[1] for panel in panels(card)] == [
        "Terminé 6,0 s avant la mort", "Encore actif à la mort"
    ]


def test_a_row_opens_its_own_panel_then_its_spell_s() -> None:
    card = card_of(
        hit(9_000, 40, 60), hit(5_000, 10, 50, 901, ability=None), hit(0, 50, 0),
        heals=(heal(8_000, 30_000),), presses=(press(7_000),),
        icons={11426: "spell_ice_lament.jpg"},
    )
    rows = card.events.rows

    # The page has a tooltip of the ability it can name, and none of a heal's or a press's.
    assert [row.tips for row in rows] == [
        "t1-1-0 tip-spell-900", "t1-1-1", "t1-1-2", "t1-1-3", "t1-1-4 tip-spell-900"
    ]
    assert [row.key for row in rows] == ["1-1-0", "1-1-1", "1-1-2", "1-1-3", "1-1-4"]
    assert [None if row.icon is None else row.icon.rsplit("/", 1)[1] for row in rows] == [
        "spell_x.jpg", None, "spell_ice_lament.jpg", None, "spell_x.jpg"
    ]


def test_rows_written_as_one_tenth_share_a_point_set_on_it() -> None:
    card = card_of(
        hit(9_000, 10, 90), hit(2_040, 10, 80, 901), hit(1_960, 10, 70), hit(1_940, 10, 60),
        hit(0, 60, 0),
    )
    moments = card.events.moments

    assert [
        (each.before, seconds(each.x + MOMENT_WIDTH / 2), each.row, each.tips) for each in moments
    ] == [
        ("9,0", 9, "1-1-0", "t1-1-0 tip-spell-900"),
        ("2,0", 2, "1-1-1", "t1-1-1 t1-1-2 tip-spell-900"),
        ("1,9", 1.9, "1-1-3", "t1-1-3 tip-spell-900"),
        ("0,0", 0, "1-1-4", "t1-1-4 tip-spell-900"),
    ]
    assert [row.moment for row in card.events.rows] == [
        moments[0].key, moments[1].key, moments[1].key, moments[2].key, moments[3].key
    ]
    assert len({each.key for each in moments}) == 4


def test_a_point_names_a_spell_s_panel_once() -> None:
    card = card_of(hit(9_000, 10, 90), hit(10, 10, 80), hit(0, 80, 0))

    assert card.events.moments[1].tips == "t1-1-1 tip-spell-900 t1-1-2"


def test_a_run_s_point_is_at_its_last_heal() -> None:
    card = card_of(
        hit(9_000, 40, 60), hit(0, 60, 0), heals=(heal(8_000, 30_000), heal(6_000, 30_000)),
    )

    assert [
        (each.before, seconds(each.x + MOMENT_WIDTH / 2)) for each in card.events.moments
    ] == [("9,0", 9), ("6,0", 6), ("0,0", 0)]


def test_a_press_s_window_is_a_bar_that_two_presses_of_one_window_share() -> None:
    window = {"covered_ago_ms": (5_000, 2_000)}
    card = card_of(
        hit(9_000, 40, 60), hit(0, 60, 0),
        presses=(press(5_000, **window), press(4_000, **window), press(1_000)),
    )
    [bar] = card.events.windows

    assert (seconds(bar.x), seconds(bar.x + bar.width), bar.name) == (5, 2, "Ice Barrier")
    assert [row.window for row in card.events.rows] == [None, bar.key, bar.key, None, None]


def test_with_no_curve_the_rows_stay_and_nothing_is_placed() -> None:
    card = card_of(
        hit(1_000, 10, None), hit(0, 60, 0),
        presses=(press(4_000, covered_ago_ms=(4_000, 0)),),
    )

    assert card.curve is None
    assert (card.events.moments, card.events.windows) == ((), ())
    assert [(row.moment, row.window) for row in card.events.rows] == [(None, None)] * 3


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


def healer_row(facts: HealerFacts, *cooldowns: HealerCooldownFacts) -> HealerRow:
    """The row of the one other healer at a death."""
    [row] = card_of(healers=(facts,), healer_cooldowns=cooldowns).healers
    return row


@pytest.mark.parametrize(
    ("class_name", "spec", "said"),
    [("Druid", "Restoration", "Restoration Druid"), ("Druid", None, "Druid"),
     (None, "Holy", "Holy"), (None, None, None)],
)
def test_another_healer_is_named_with_their_specialisation_and_class(
    class_name: str | None, spec: str | None, said: str | None
) -> None:
    row = healer_row(healer(class_name=class_name, spec=spec))

    assert (row.healer, row.spec) == ("Stonewake", said)


@pytest.mark.parametrize(
    ("died_ago_ms", "said"),
    [(None, "En vie"), (8_040, "Mort 8,0 s avant, pas vu agir depuis"),
     (0, "Mort 0,0 s avant, pas vu agir depuis")],
)
def test_another_healer_is_alive_or_dead_since_a_moment(
    died_ago_ms: int | None, said: str
) -> None:
    assert healer_row(healer(died_ago_ms=died_ago_ms)).at_death == said


def test_the_casts_of_another_healer_are_counted_by_where_they_were_aimed() -> None:
    row = healer_row(healer(
        at_player=2, at_self=1, at_other_players=4, at_non_players=3, untargeted=5,
        last_at_player_ago_ms=1_240,
    ))

    assert (row.casts, row.at_player, row.last_at_player) == (
        "15", "2", "le dernier 1,2 s avant sa mort"
    )
    assert row.elsewhere == (
        "1 sur soi", "4 sur d'autres joueurs", "3 sur un ennemi ou un familier", "5 sans cible"
    )


def test_a_healer_who_cast_at_others_alone_aimed_none_at_the_player() -> None:
    row = healer_row(healer(at_other_players=1))

    assert (row.casts, row.at_player, row.last_at_player) == ("1", None, "aucun")
    assert row.elsewhere == ("1 sur d'autres joueurs",)


def test_a_healer_who_cast_nothing_has_no_aim_to_tell() -> None:
    row = healer_row(healer())

    assert (row.casts, row.at_player, row.last_at_player, row.elsewhere) == (
        "aucun", None, None, ()
    )


def test_a_healer_s_cooldown_ready_or_pressed_is_named_and_the_rest_counted() -> None:
    row = healer_row(
        healer(),
        healer_cooldown("within", ability_id=1), healer_cooldown("within", ability_id=2),
        healer_cooldown("pressed", ability="Divine Hymn", ability_id=HYMN, press_ago_ms=3_000),
        healer_cooldown("ready", press_ago_ms=200_000), healer_cooldown("unjudged", ability_id=3),
    )

    assert [(chip.ability, chip.said) for chip in row.chips] == [
        ("Divine Hymn", "pressé 3,0 s avant la mort"), ("Tranquility", "prêt")
    ]
    assert row.rest == "Le reste : 2 dans leur recharge de base, 1 dont on ne sait rien"
    assert row.none is None


def test_a_dead_healer_s_cooldowns_are_counted_as_theirs() -> None:
    row = healer_row(healer(died_ago_ms=5_000), healer_cooldown("dead"))

    assert (row.chips, row.rest, row.none) == (
        (), "Le reste : 1 dont le porteur était mort", None
    )


@pytest.mark.parametrize(
    ("listed", "said"),
    [(2, "aucun pressé dans ce pull"), (1, "aucun pressé dans ce pull"),
     (0, "aucun listé pour cette spécialisation")],
)
def test_a_healer_with_no_cooldown_read_says_why(listed: int, said: str) -> None:
    row = healer_row(healer(listed=listed))

    assert (row.chips, row.rest, row.none) == ((), None, said)


def test_a_healer_s_cooldown_is_theirs_alone_and_of_that_death_alone() -> None:
    rows = card_of(
        healers=(healer(), healer("Bríala", 13)),
        healer_cooldowns=(healer_cooldown("ready", 13), healer_cooldown("ready", order=2)),
    ).healers

    assert [(row.healer, len(row.chips)) for row in rows] == [("Stonewake", 0), ("Bríala", 1)]


def test_a_healer_s_cooldown_has_its_art_and_the_page_s_own_tooltip_where_there_is_one() -> None:
    raid = build_cooldowns(rich_cooldowns(), {1: "P1"}, is_over=True)
    known = raid.tips[0].spell
    rows = night_rows(deaths=[death_facts(1, 1, 30)]).model_copy(update={"cards": CardRows(
        healers=(healer(),),
        healer_cooldowns=(
            healer_cooldown("ready", ability_id=known.ability_id), healer_cooldown("ready"),
        ),
        icons={TRANQUILITY: "spell_nature_tranquility.jpg"},
    )})
    view = build_deaths(rows, build_night_page(rows), raid)

    assert view is not None
    [row] = view.pulls[0].cards[0].healers
    assert [(chip.tip_id, chip.icon) for chip in row.chips] == [
        (known.tip_id, None),
        (None, "https://wow.zamimg.com/images/wow/icons/medium/spell_nature_tranquility.jpg"),
    ]

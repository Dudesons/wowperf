# ABOUTME: The Doomscale eggs' view models: which pulls are drawn, where, and what is counted.
# ABOUTME: Figures, places and counts alone; the sentences are the sections' tests.

import pytest

from tests.lab.mechanics.doomscale.nights import (
    ATTEMPTS,
    CORNERS_UNKNOWN,
    LOST_EARLIER,
    LOST_WITH_AN_EGG,
    NIGHT,
    TOO_EARLY,
)
from tests.lab.mechanics.doomscale.pulls import (
    BRIALA,
    EMBERKIN,
    KILLS,
    KIRILLITSA,
    STONEWAKE,
    carried,
    hatched,
    judged,
    kill,
    on_the_ground,
    rows_of,
)
from tests.lab.mechanics.doomscale.table import HATCH
from wowperf.lab.figures import Spread
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull
from wowperf.lab.mechanics.doomscale.judge import Egg, Fate
from wowperf.lab.mechanics.doomscale.model import (
    Beside,
    BossColumn,
    NightDoomscale,
    PullGroup,
    build_boss_doomscale,
    build_night_doomscale,
    is_drawn,
)


def night(*pulls: DoomscalePull) -> NightDoomscale:
    return build_night_doomscale(rows_of(*pulls), ATTEMPTS)


def group(pull: DoomscalePull, *others: DoomscalePull) -> PullGroup:
    """The pull's lines, drawn beside the others."""
    [found] = [
        each for each in night(pull, *others).pulls if each.attempt == ATTEMPTS[pull.fight_id]
    ]
    return found


def test_the_pulls_are_drawn_in_the_night_s_order_and_the_early_ones_counted() -> None:
    view = build_night_doomscale(NIGHT, ATTEMPTS)

    assert [(pull.attempt, pull.outcome, pull.clock) for pull in view.pulls] == [
        (2, "lost", "4:31"), (5, "lost", "4:17"), (6, "lost", "4:35")
    ]
    assert view.others == 1


@pytest.mark.parametrize(
    ("pull", "drawn"),
    [
        (judged(1, carried("bas droite", EMBERKIN, 260_000, 270_000), reach_ms=260_000), True),
        (judged(1, carried("bas droite", EMBERKIN, 260_000, 270_000), reach_ms=259_999), False),
        (judged(1, hatched("bas droite"), reach_ms=HATCH), True),
        (judged(1, hatched("bas droite"), reach_ms=HATCH - 1), False),
        (judged(1, on_the_ground("bas droite"), reach_ms=260_000), False),
    ],
    ids=["taken at the loss", "taken after it", "hatched at it", "hatched after it", "neither"],
)
def test_a_pull_is_drawn_when_an_egg_was_taken_or_hatched_by_its_loss(
    pull: DoomscalePull, drawn: bool
) -> None:
    assert is_drawn(rows_of(pull), pull) is drawn


def test_a_pull_that_saw_the_hatch_is_drawn_though_none_of_its_eggs_is_known() -> None:
    silent = Egg(corner=None, fate=Fate.UNKNOWN)
    view = night(judged(3, silent, silent, silent, silent))

    assert [(pull.attempt, len(pull.rows)) for pull in view.pulls] == [(2, 4)]
    assert view.others == 0


def test_the_eggs_are_in_the_corners_order_and_say_what_became_of_them() -> None:
    rows = group(LOST_WITH_AN_EGG).rows

    assert [(row.corner, row.fate, row.carrier, row.taken, row.last, row.ended,
             row.is_after_loss) for row in rows] == [
        ("haut gauche", Fate.DELIVERED, "Emberkin", "4:20", "4:31", "4:32", True),
        ("haut droite", Fate.HATCHED, None, None, None, "4:25", False),
        ("bas gauche", Fate.HATCHED, None, None, None, "4:25", False),
        ("bas droite", Fate.CARRIER_DIED, "Кириллица", "4:18", "4:30", "4:31", False),
    ]
    assert [row.tip_id for row in rows] == [f"tip-dm-3-{place}" for place in (1, 2, 3, 4)]


def test_an_egg_of_an_unknown_corner_comes_last() -> None:
    known = judged(1, carried(None, EMBERKIN, 260_000, 270_000), hatched("bas droite"))

    assert [row.corner for row in group(known).rows] == ["bas droite", None]


def test_an_egg_whose_end_the_log_does_not_tell_is_drawn_to_its_last_strike() -> None:
    [unread, *_] = [row for row in group(LOST_EARLIER, CORNERS_UNKNOWN).rows if row.bar]
    whole = group(CORNERS_UNKNOWN, LOST_EARLIER).rows

    assert (unread.last, unread.ended, unread.is_after_loss) == ("4:22", None, True)
    assert unread.bar is not None
    # From 4:16 to 4:22, on tracks from two seconds before 4:16 to two after 4:30.
    assert (unread.bar.left, unread.bar.width) == (11.11, 33.33)
    assert [row.bar is None for row in whole] == [False, True, True, True]


def test_those_beside_are_rounded_and_the_longest_wait_is_said_apart() -> None:
    [_, nobody, some, taken] = group(LOST_WITH_AN_EGG).rows

    assert some.beside == (
        Beside(player="Bríala", yards="3", stood="6"),
        Beside(player="Stonewake", yards="1", stood="11"),
    )
    assert some.longest == "11"
    assert (nobody.beside, nobody.longest) == ((), None)
    assert (taken.beside, taken.longest) == (None, None)


def test_a_moment_falls_where_its_track_says() -> None:
    """The tracks run from two seconds before 4:18 to two after 4:32: eighteen seconds."""
    pull = group(LOST_WITH_AN_EGG)
    [delivered, hatched_alone, _, died] = pull.rows

    assert pull.hatch_left == hatched_alone.mark_left == round(100 * 8_800 / 18_000, 2)
    assert pull.loss_left == round(100 * 15_000 / 18_000, 2)
    assert died.bar is not None and delivered.bar is not None
    assert (died.bar.left, died.bar.width) == (11.11, 70.0)
    assert (delivered.bar.left, delivered.mark_left) == (22.22, None)


def test_a_loss_far_after_the_eggs_is_not_on_their_tracks() -> None:
    late = LOST_WITH_AN_EGG.model_copy(update={"reach_ms": 274_001})

    assert group(late).loss_left is None
    assert group(late).clock == "4:34"
    assert group(late.model_copy(update={"reach_ms": 274_000})).loss_left == 100


def test_a_pull_that_was_not_lost_has_no_loss_line() -> None:
    reset = LOST_WITH_AN_EGG.model_copy(update={"outcome": "reset"})

    assert group(reset).loss_left is None
    assert group(reset).clock == "4:31"


def test_the_clock_s_marks_are_few_and_whole() -> None:
    ticks = build_night_doomscale(NIGHT, ATTEMPTS).ticks

    assert [tick.clock for tick in ticks] == ["4:15", "4:20", "4:25", "4:30", "4:35"]
    # From two seconds before 4:16 to two after 4:33.
    assert (ticks[0].left, ticks[-1].left) == (round(100 * 1_000 / 21_000, 2), 100)


def test_the_kills_eggs_are_lined_up_in_the_order_each_kill_took_them() -> None:
    kills = night(*KILLS).kills

    assert kills is not None and kills.kills == 3
    assert [(row.rank, row.taken, row.delivered) for row in kills.rows] == [
        (1, Spread(median="4:18", low="4:17", high="4:19", count=3),
         Spread(median="4:28", low="4:27", high="4:29", count=3)),
        (2, Spread(median="4:20", low="4:19", high="4:21", count=3),
         Spread(median="4:30", low="4:29", high="4:31", count=3)),
        (3, Spread(median="4:21", low="4:20", high="4:23", count=3),
         Spread(median="4:31", low="4:30", high="4:33", count=3)),
        (4, Spread(median="4:23", low="4:22", high="4:24", count=3),
         Spread(median="4:33", low="4:32", high="4:34", count=3)),
    ]
    # From two seconds before 4:18 to two after 4:33.
    assert (kills.rows[0].bar.left, kills.rows[0].bar.width) == (10.53, 52.63)
    assert kills.hatch_left == round(100 * 8_800 / 19_000, 2)
    assert [row.tip_id for row in kills.rows] == [f"tip-dm-k{rank}" for rank in (1, 2, 3, 4)]


def test_a_kill_that_took_fewer_eggs_counts_on_the_lines_it_has() -> None:
    kills = night(*KILLS, kill("k4", 250_000)).kills

    assert kills is not None
    assert [(row.rank, row.taken.count) for row in kills.rows] == [(1, 4), (2, 3), (3, 3), (4, 3)]


def test_an_egg_a_kill_lost_with_its_carrier_is_taken_and_not_delivered() -> None:
    first, *others = KILLS[0].eggs
    lost = KILLS[0].model_copy(update={
        "eggs": (first.model_copy(update={"fate": Fate.CARRIER_DIED}), *others)
    })
    kills = night(lost, *KILLS[1:]).kills

    assert kills is not None
    assert (kills.rows[0].taken.count, kills.rows[0].delivered.count) == (3, 2)


def test_the_carriers_are_the_roles_that_carry_in_the_most_kills() -> None:
    tank = {EMBERKIN: "tank", STONEWAKE: "healer", BRIALA: "damage", KIRILLITSA: None}
    starts = (258_000, 259_000, 260_000, 262_000)
    usual = night(*KILLS, kill("k4", *starts, roles=tank)).kills
    tied = night(KILLS[0], kill("k4", *starts, roles=tank)).kills

    assert usual is not None and usual.carriers is not None
    assert (usual.carriers.roles, usual.carriers.kills) == ((("healer", 2), ("damage", 2)), 3)
    assert tied is not None and tied.carriers is not None
    assert tied.carriers.roles == (("healer", 2), ("damage", 2))


def test_kills_whose_carriers_the_log_does_not_show_name_no_role() -> None:
    kills = night(kill("k1"), LOST_WITH_AN_EGG).kills

    assert kills is not None
    assert (kills.carriers, kills.rows) == (None, ())


def test_a_night_that_saw_no_egg_has_no_track() -> None:
    view = night()

    assert (view.kills, view.pulls, view.others, view.ticks, view.hatch) == (None, (), 0, (), None)


def test_a_night_lost_too_early_still_has_the_kills_beside_it() -> None:
    alone, beside = night(TOO_EARLY), night(TOO_EARLY, *KILLS)

    assert (alone.pulls, alone.others, alone.ticks, alone.hatch) == ((), 1, (), "4:25")
    assert beside.kills is not None
    assert (beside.pulls, beside.others) == ((), 1)


def test_the_legend_lists_the_states_drawn_alone() -> None:
    assert build_night_doomscale(NIGHT, ATTEMPTS).fates == (
        Fate.DELIVERED, Fate.CARRIER_DIED, Fate.UNKNOWN, Fate.HATCHED
    )
    assert night(CORNERS_UNKNOWN, TOO_EARLY).fates == (Fate.DELIVERED, Fate.HATCHED)


def test_the_rules_figures_are_written_as_the_sentences_state_them() -> None:
    view = night()

    assert (view.hatch_after, view.hatch_within, view.strikes_apart, view.delivered_within) == (
        "90,8", "0,2", "2,5", "3,2"
    )
    assert (view.dead_carrier, view.corner_before, view.corner_after, view.position) == (
        "0,5", "5", "0,5", "3"
    )
    assert (view.corner_yards, view.near_yards, view.least_kills) == ("40", "15", 3)


def test_the_boss_page_counts_each_night_s_eggs_and_the_kills_beside() -> None:
    """Fights 2 and 3 reached the hatch: five eggs of eight hatched on the ground, and one of
    the two delivered was, a second after the loss."""
    other = LOST_EARLIER.model_copy(update={"report_code": "n0"})
    rows = rows_of(*(pull for pull in NIGHT.pulls if pull.fight_id != 1 or not pull.is_ours), other)

    view = build_boss_doomscale(rows, ["n0", "n1", "n9"])

    assert view.nights == (
        BossColumn(saw=1, hatched=0, eggs=0, taken=0, delivered=0),
        BossColumn(saw=3, hatched=2, eggs=8, taken=3, delivered=1),
        BossColumn(saw=0, hatched=0, eggs=0, taken=0, delivered=0),
    )
    assert view.kills == BossColumn(saw=3, hatched=3, eggs=12, taken=12, delivered=12)
    assert build_boss_doomscale(rows_of(other), ["n0"]).kills is None


UNCARRIED = Egg(corner="haut gauche", fate=Fate.DELIVERED, ended_ms=HATCH + 9_000)
"""Delivered, by nobody the log shows."""


def test_an_egg_delivered_with_no_carry_has_neither_bar_nor_mark() -> None:
    [row] = group(judged(3, UNCARRIED)).rows

    assert (row.bar, row.mark_left, row.carrier, row.taken, row.ended) == (
        None, None, None, None, "4:34"
    )


def test_an_egg_delivered_with_no_carry_counts_as_delivered() -> None:
    [counted] = build_boss_doomscale(rows_of(judged(3, UNCARRIED)), ["n1"]).nights

    assert (counted.eggs, counted.delivered) == (1, 1)


def test_a_moment_nothing_draws_does_not_stretch_the_tracks() -> None:
    drawn = hatched("bas droite")

    assert night(judged(3, drawn, UNCARRIED)).ticks == night(judged(3, drawn)).ticks


@pytest.mark.parametrize(
    "egg",
    [UNCARRIED, Egg(corner="haut droite", fate=Fate.UNKNOWN)],
    ids=["delivered with no carry", "gone with nobody seen to take it"],
)
def test_the_legend_has_no_key_for_a_row_with_nothing_on_its_track(egg: Egg) -> None:
    assert night(judged(3, hatched("bas droite"), egg)).fates == (Fate.HATCHED,)


@pytest.mark.parametrize(
    ("reach_ms", "is_after"), [(267_999, True), (268_000, False)], ids=["after", "by then"]
)
def test_an_egg_with_no_end_is_after_the_loss_by_its_last_strike(
    reach_ms: int, is_after: bool
) -> None:
    egg = carried("bas droite", EMBERKIN, 260_000, None, Fate.UNKNOWN, last_ms=268_000)

    [row] = group(judged(3, egg, reach_ms=reach_ms)).rows

    assert (row.ended, row.is_after_loss) == (None, is_after)


def test_a_line_of_the_kills_keeps_its_rank_when_the_one_before_has_no_delivery() -> None:
    kills = [
        each.model_copy(update={"eggs": (
            each.eggs[0], each.eggs[1].model_copy(update={"fate": Fate.CARRIER_DIED}),
            *each.eggs[2:],
        )})
        for each in KILLS
    ]

    found = night(*kills).kills

    assert found is not None
    assert [(row.rank, row.tip_id, row.taken.median) for row in found.rows] == [
        (1, "tip-dm-k1", "4:18"), (3, "tip-dm-k3", "4:21"), (4, "tip-dm-k4", "4:23")
    ]


def test_a_kill_with_no_carrier_seen_has_no_say_in_the_carriers() -> None:
    kills = night(KILLS[0], kill("k4")).kills

    assert kills is not None and kills.kills == 2
    assert kills.carriers is not None
    assert (kills.carriers.roles, kills.carriers.kills) == ((("healer", 2), ("damage", 2)), 1)

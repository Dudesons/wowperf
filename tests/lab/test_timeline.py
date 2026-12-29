# ABOUTME: The damage timeline's rules: damage by second, source and scope, blows, spells, effects.
# ABOUTME: Small hand-made pulls in, plain figures out; every figure is worked out in the test.

import pytest

from wowperf.lab.timeline import (
    Band,
    Blow,
    Sat,
    Scope,
    Series,
    Shown,
    Struck,
    clusters,
    common_spells,
    effects_of,
    night_turns,
    player_scope,
    read_blows,
    read_series,
    read_sources,
    seconds_of,
    spent_by_step,
    turns_of,
)

TANK, HEALER, MAGE, UNKNOWN = 11, 12, 13, 14
ROLES = {TANK: "tank", HEALER: "healer", MAGE: "damage"}


def pulls(*reaches_ms: int, roles: dict[int, str | None] | None = None) -> dict[
    tuple[str, int], Sat
]:
    """Pulls 1, 2 and on, each lost at its own moment."""
    return {
        ("n1", n): Sat(reach_ms, ROLES if roles is None else roles)
        for n, reach_ms in enumerate(reaches_ms, start=1)
    }


def hit(
    pull: int, player: int, source: str, second: int, amount: int, area: int = 0
) -> Struck:
    return Struck(("n1", pull), player, source, second, amount, area)


def series(*amounts: float, source: str = "Bolt", pulls: int = 3) -> Series:
    return Series({source: amounts}, [pulls] * len(amounts))


def test_the_axis_runs_to_the_loss_of_the_longest_pull() -> None:
    assert seconds_of([2_000, 3_001]) == 4
    assert seconds_of([0]) == 1


def test_a_pull_shown_alone_is_its_own_damage_by_scope_and_source() -> None:
    found = read_series(
        [
            hit(1, TANK, "Slam", 0, 100), hit(1, HEALER, "Bolt", 1, 30),
            hit(1, MAGE, "Bolt", 1, 50), hit(1, MAGE, "Fire", 1, 5),
        ],
        pulls(2_000), seconds=3, is_alone=True,
    )

    assert found[Scope.RAID].by_source == {
        "Slam": [100, 0, 0], "Bolt": [0, 80, 0], "Fire": [0, 5, 0],
    }
    assert found[Scope.NO_TANKS].total() == [0, 85, 0]
    assert found[Scope.TANKS].total() == [100, 0, 0]
    assert found[Scope.HEALERS].total() == [0, 30, 0]
    assert found[Scope.DAMAGE].total() == [0, 55, 0]
    assert found[player_scope(MAGE)].total() == [0, 55, 0]
    assert found[Scope.RAID].pulls == [1, 1, 0]


def test_the_tanks_and_the_raid_without_them_make_the_raid_at_every_second() -> None:
    found = read_series(
        [
            hit(n, who, source, second, 7 * n + who + second)
            for n in (1, 2, 3) for who in ROLES for source in ("Bolt", "Slam")
            for second in (0, 1, 2)
        ],
        pulls(3_000, 3_000, 3_000), seconds=3,
    )

    raid = found[Scope.RAID].total()
    assert raid == pytest.approx([
        a + b for a, b in zip(
            found[Scope.TANKS].total(), found[Scope.NO_TANKS].total(), strict=True
        )
    ])
    assert raid == pytest.approx([
        sum(found[player_scope(who)].total()[second] for who in ROLES) for second in range(3)
    ])


def test_a_night_is_the_mean_of_the_pulls_still_going_while_three_are() -> None:
    found = read_series(
        [hit(1, MAGE, "Bolt", 0, 30), hit(1, MAGE, "Bolt", 1, 90), hit(2, MAGE, "Bolt", 2, 90)],
        pulls(1_000, 3_000, 3_000, 3_000), seconds=3,
    )

    # Four pulls in the first second, then three: pull 1 is over, and its later hit counts for
    # nothing.
    assert found[Scope.RAID].pulls == [4, 3, 3]
    assert found[Scope.RAID].total() == [7.5, 0, 30]


def test_a_second_cut_by_the_loss_counts_for_a_pull_alone_and_not_for_a_mean() -> None:
    hits = [hit(n, MAGE, "Bolt", 1, 60) for n in (1, 2, 3)]

    night = read_series(hits, pulls(1_500, 1_500, 1_500), seconds=2)
    alone = read_series(hits[:1], pulls(1_500), seconds=2, is_alone=True)

    assert night[Scope.RAID].pulls == [3, 0]
    assert alone[Scope.RAID].total() == [0, 60]


def test_fewer_than_three_pulls_make_no_mean_even_one() -> None:
    for reaches in ((2_000,), (2_000, 2_000)):
        found = read_series([hit(1, MAGE, "Bolt", 0, 60)], pulls(*reaches), seconds=2)

        assert found[Scope.RAID].pulls == [0, 0]
        assert found[Scope.RAID].total() == [0, 0]


def test_a_player_s_mean_is_over_the_pulls_they_were_in() -> None:
    there: dict[int, str | None] = {HEALER: "healer", MAGE: "damage"}
    held = {
        **pulls(1_000, 1_000, 1_000, roles=there),
        ("n1", 4): Sat(1_000, {HEALER: "healer"}),
    }
    found = read_series([hit(n, MAGE, "Bolt", 0, 60) for n in (1, 2, 3)], held, seconds=1)

    assert found[player_scope(MAGE)].total() == [60]
    assert found[Scope.RAID].total() == [45]


def test_a_player_whose_role_is_unknown_is_in_the_raid_and_no_tank() -> None:
    found = read_series(
        [hit(1, UNKNOWN, "Bolt", 0, 60)], pulls(1_000, roles={UNKNOWN: None}), seconds=1,
        is_alone=True,
    )

    assert set(found) == {Scope.RAID, Scope.NO_TANKS, player_scope(UNKNOWN)}
    assert found[Scope.NO_TANKS].total() == [60]


def test_the_sources_listed_are_those_worth_two_thousandths_of_the_night() -> None:
    """Six heavier sources take the colours, so the two smallest are listed by their share."""
    heavy = dict.fromkeys(("Coil", "Rage", "Slam", "Vein", "Wave"), 100)
    amounts = {"Bolt": 9_461, **heavy, "Drop": 20, "Speck": 19}

    found = read_sources(
        [hit(1, MAGE, name, 0, amount) for name, amount in amounts.items()], pulls(1_000), None
    )

    assert found.listed == ("Bolt", "Coil", "Rage", "Slam", "Vein", "Wave", "Drop")
    assert found.shares["Drop"] == pytest.approx(0.2)


def test_a_source_with_a_colour_is_listed_however_small() -> None:
    found = read_sources(
        [
            hit(1, MAGE, "Bolt", 0, 9_998), hit(1, MAGE, "Speck", 0, 1),
            hit(1, TANK, "Melee", 0, 1),
        ],
        pulls(1_000), None,
    )

    assert found.listed == ("Bolt", "Melee", "Speck")


def test_a_source_is_an_area_s_when_more_than_half_of_it_is() -> None:
    found = read_sources(
        [hit(1, MAGE, "Pool", 0, 100, area=51), hit(1, MAGE, "Bolt", 0, 100, area=50)],
        pulls(1_000), None,
    )

    assert found.area == {"Pool"}


def test_the_six_heaviest_sources_have_a_colour_after_the_constant_one() -> None:
    names = ["Vapors", "Bolt", "Coil", "Slam", "Vein", "Rage", "Wave", "Late"]
    hits = [hit(1, MAGE, name, 0, 100 - at) for at, name in enumerate(names)]
    hits += [hit(1, MAGE, "Wave", second, 1) for second in range(1, 5)]
    curve = read_series(hits, pulls(5_000), seconds=5, is_alone=True)[Scope.NO_TANKS]

    found = read_sources(hits, pulls(5_000), curve)

    # Wave alone hits at every second, and it is among the seven heaviest.
    assert found.tones == ("Wave", "Vapors", "Bolt", "Coil", "Slam", "Vein", "Rage")


@pytest.mark.parametrize(("seconds", "constant"), [(8, "Vapors"), (7, "")])
def test_a_source_is_constant_from_four_seconds_in_five(seconds: int, constant: str) -> None:
    hits = [hit(1, MAGE, "Vapors", second, 1) for second in range(seconds)]
    curve = read_series(hits, pulls(10_000), seconds=10, is_alone=True)[Scope.NO_TANKS]

    assert read_sources(hits, pulls(10_000), curve).tones[0] == constant


def test_with_no_constant_source_its_colour_is_left_unused() -> None:
    hits = [hit(1, MAGE, "Bolt", 0, 100), hit(1, MAGE, "Coil", 1, 50)]
    curve = read_series(hits, pulls(2_000), seconds=2, is_alone=True)[Scope.NO_TANKS]

    assert read_sources(hits, pulls(2_000), curve).tones == ("", "Bolt", "Coil")


EIGHT = ["Vapors", "Bolt", "Coil", "Slam", "Vein", "Rage", "Wave", "Late"]
EIGHT_HITS = [hit(1, MAGE, name, 0, 100 - at) for at, name in enumerate(EIGHT)]


@pytest.mark.parametrize(
    ("killers", "last"),
    [
        (["Late", "Late", "Bolt"], "Late"),
        # Two deaths each: the heavier of the two, which has no colour of its own either.
        (["Late", "Wave", "Late", "Wave"], "Wave"),
        # What kills most has its colour already.
        (["Bolt", "Bolt", "Late"], "Rage"),
        # Falls and unnamed killers reach nothing here.
        (["Chute", "Chute", "Wave"], "Wave"),
        ([], "Rage"),
    ],
)
def test_what_kills_most_takes_the_sixth_colour_where_it_is_too_light_for_one(
    killers: list[str], last: str
) -> None:
    found = read_sources(EIGHT_HITS, pulls(1_000), None, killers)

    assert found.tones == ("", "Vapors", "Bolt", "Coil", "Slam", "Vein", last)
    assert last in found.listed


def test_what_kills_the_tanks_alone_takes_no_colour_of_the_raid_s() -> None:
    hits = [*EIGHT_HITS, hit(1, TANK, "Melee", 0, 900)]

    found = read_sources(hits, pulls(1_000), None, ["Melee", "Melee", "Late"])

    assert found.tones[-1] == "Late"


def test_what_kills_most_keeps_the_muted_colour_where_it_is_the_constant_one() -> None:
    hits = [hit(1, MAGE, "Vapors", second, 1) for second in range(5)]
    curve = read_series(hits, pulls(5_000), seconds=5, is_alone=True)[Scope.NO_TANKS]

    assert read_sources(hits, pulls(5_000), curve, ["Vapors"]).tones == ("Vapors",)


def test_the_tanks_have_colours_of_their_own_and_a_shared_source_keeps_its_own() -> None:
    hits = [
        hit(1, MAGE, "Bolt", 0, 100), hit(1, MAGE, "Coil", 1, 50),
        hit(1, TANK, "Melee", 0, 900), hit(1, TANK, "Coil", 1, 80), hit(1, TANK, "Bite", 1, 70),
    ]
    curve = read_series(hits, pulls(2_000), seconds=2, is_alone=True)[Scope.NO_TANKS]

    found = read_sources(hits, pulls(2_000), curve)

    assert found.tones == ("", "Bolt", "Coil")
    assert found.tank_tones == ("", "Melee", "Coil", "Bite")


def test_a_blow_is_two_and_a_half_times_the_median_second() -> None:
    calm = [100.0] * 9
    ours = series(*calm, 250, *calm)

    assert read_blows(ours, ours) == (Blow(seconds=(9,), source="Bolt"),)
    assert read_blows(series(*calm, 249, *calm), ours) == ()


def test_blows_four_seconds_apart_are_one_group_and_five_are_two() -> None:
    curve = [100.0] * 30
    for second in (3, 7, 12):
        curve[second] = 900

    found = read_blows(series(*curve), series(*curve))

    assert [each.seconds for each in found] == [(3, 7), (12,)]


def test_a_group_is_named_after_what_takes_most_from_us_over_it() -> None:
    calm = [100.0] * 8
    kills = series(*calm, 900, 900, source="Coil")
    ours = Series({"Coil": [*calm, 500, 0], "Slam": [*calm, 0, 600]}, [3] * 10)

    assert [each.source for each in read_blows(kills, ours)] == ["Slam"]


def test_a_blow_past_the_point_where_three_of_ours_still_go_is_not_marked() -> None:
    calm = [100.0] * 9
    ours = Series({"Bolt": [*calm, 0]}, [*[3] * 9, 0])

    assert read_blows(series(*calm, 900), ours) == ()
    # A group that begins while three still go keeps its seconds up to there.
    late = Series({"Bolt": [*[100.0] * 18, 900, 0]}, [*[3] * 19, 0])
    assert read_blows(series(*[100.0] * 18, 900, 900), late) == (
        Blow(seconds=(18,), source="Bolt"),
    )


def test_a_fight_with_no_damage_has_no_blow() -> None:
    silent = Series({}, [3, 3])

    assert read_blows(silent, silent) == ()
    assert read_blows(series(0, 0, pulls=0), silent) == ()


def test_the_median_of_a_blow_is_over_the_seconds_the_kills_still_go() -> None:
    # The kills end at 11 s: a median over the 29 seconds after that would be 0, and the
    # blow at 10 s would not show.
    amounts = [*[100.0] * 10, 900.0, *[0.0] * 29]
    kills = Series({"Bolt": amounts}, [*[3] * 11, *[0] * 29])
    ours = Series({"Bolt": amounts}, [*[3] * 11, *[0] * 29])

    assert read_blows(kills, ours) == (Blow(seconds=(10,), source="Bolt"),)


def test_blows_less_than_fifteen_seconds_apart_share_a_button_of_the_zoom() -> None:
    blows = [Blow(seconds=(at, at + 2), source="Bolt") for at in (10, 26, 43)]

    # From 12 to 26 is 14 s, and from 28 to 43 is 15.
    assert clusters(blows) == ((blows[0], blows[1]), (blows[2],))


def test_starts_of_one_spell_within_six_seconds_are_one_mark() -> None:
    assert turns_of([13_000, 0, 6_000, 19_001]) == [0, 13_000, 19_001]


def test_a_spell_is_kept_where_three_pulls_saw_it() -> None:
    seen = {1: {"Bolt": (0,), "Coil": (0,)}, 2: {"Bolt": (0,), "Coil": (0,)}, 3: {"Bolt": (0,)}}

    assert common_spells(seen) == {"Bolt"}


def test_a_mark_of_the_night_is_the_median_of_its_turn() -> None:
    seen: dict[int, dict[str, tuple[int, ...]]] = {
        1: {"Bolt": (10_000, 60_000)}, 2: {"Bolt": (12_000, 61_000)}, 3: {"Bolt": (20_000,)},
    }

    assert night_turns(seen) == [(12_000, "Bolt")]


def test_two_turns_whose_medians_fall_together_are_one_mark() -> None:
    seen = {n: {"Bolt": (10_000, 16_000)} for n in (1, 2, 3)}

    assert night_turns(seen) == [(10_000, "Bolt")]


def test_an_effect_is_the_band_that_starts_with_the_press() -> None:
    bands = [Band(5_100, 13_100, 1, MAGE), Band(40_000, 41_000, 1, MAGE)]

    assert effects_of([5_000, 60_000], bands, MAGE, 1, infers_before=True) == (
        Shown(5_000, 8_100), Shown(60_000, None),
    )


@pytest.mark.parametrize(("from_ms", "is_its_effect"), [
    (4_699, False), (4_700, True), (6_500, True), (6_501, False),
])
def test_a_band_is_the_press_s_from_just_before_it_to_a_second_and_a_half_after(
    from_ms: int, is_its_effect: bool
) -> None:
    [shown] = effects_of([5_000], [Band(from_ms, 20_000, 1, MAGE)], MAGE, 1, infers_before=True)

    assert (shown.lasted_ms == 15_000) is is_its_effect


def test_an_effect_of_another_id_and_the_same_name_is_the_press_s() -> None:
    bands = [Band(5_000, 15_000, 99, MAGE)]

    assert effects_of([5_000], bands, MAGE, 1, infers_before=True) == (Shown(5_000, 10_000),)


def test_a_band_of_the_button_s_own_id_comes_before_any_other_of_its_name() -> None:
    bands = [Band(5_000, 230_000, 99, MAGE), Band(5_000, 13_000, 1, MAGE)]

    assert effects_of([5_000], bands, MAGE, 1, infers_before=True) == (Shown(5_000, 8_000),)


def test_a_zone_gives_its_own_effect_and_another_player_does_not() -> None:
    zone = [Band(5_000, 13_000, 9, None)]
    theirs = [Band(5_000, 13_000, 1, HEALER)]

    assert effects_of([5_000], zone, MAGE, 1, infers_before=True) == (Shown(5_000, 8_000),)
    assert effects_of([5_000], theirs, MAGE, 1, infers_before=True) == (Shown(5_000, None),)


def test_an_effect_carried_on_by_a_band_that_starts_while_it_runs_lasts_to_its_end() -> None:
    bands = [
        Band(5_000, 9_000, 1, MAGE), Band(8_000, 15_000, 1, MAGE), Band(16_000, 30_000, 1, MAGE)
    ]

    assert effects_of([5_000], bands, MAGE, 1, infers_before=True) == (Shown(5_000, 10_000),)


def test_an_effect_up_as_the_pull_starts_is_a_press_from_before() -> None:
    bands = [Band(0, 6_000, 1, MAGE)]

    assert effects_of([], bands, MAGE, 1, infers_before=True) == (
        Shown(0, 6_000, is_before=True),
    )
    # A press at the start explains it, and a zone nobody of ours laid is not theirs.
    assert effects_of([200], bands, MAGE, 1, infers_before=True) == (Shown(200, 5_800),)
    assert effects_of([], [Band(0, 6_000, 9, None)], MAGE, 1, infers_before=True) == ()


def test_an_effect_up_as_the_pull_starts_is_no_press_where_the_caller_infers_none() -> None:
    """Some effects come without a press: nothing tells one from a press before the pull."""
    bands = [Band(0, 6_000, 1, MAGE)]

    assert effects_of([], bands, MAGE, 1, infers_before=False) == ()
    assert effects_of([30_000], bands, MAGE, 1, infers_before=False) == (Shown(30_000, None),)


@pytest.mark.parametrize(("at_ms", "is_the_same"), [(6_000, True), (6_001, False)])
def test_a_press_while_the_effect_held_since_before_still_runs_is_that_same_press(
    at_ms: int, is_the_same: bool
) -> None:
    bands = [Band(0, 2_000, 1, MAGE), Band(0, 6_000, 1, MAGE)]

    found = effects_of([at_ms], bands, MAGE, 1, infers_before=True)

    before = () if is_the_same else (Shown(0, 6_000, is_before=True),)
    assert found == (*before, Shown(at_ms, None))


def test_presses_a_pull_are_a_mean_over_the_pulls_that_saw_the_whole_step() -> None:
    held = {
        ("n1", 1): (6_000, (500, 5_000)), ("n1", 2): (6_000, (2_999,)),
        ("n1", 3): (6_000, ()), ("n1", 4): (4_000, (3_500,)),
    }

    rates, going = spent_by_step(held, seconds=6, step=3)

    assert going == [4, 3]
    assert rates == pytest.approx([2 / 4, 1 / 3])


def test_a_step_that_fewer_than_three_pulls_saw_has_no_figure() -> None:
    held = {("n1", n): (3_000 * n, (4_000,)) for n in (1, 2, 3)}

    assert spent_by_step(held, seconds=9, step=3) == ([0.0, 0.0, 0.0], [3, 0, 0])


def test_a_press_dated_before_its_pull_is_left_out_of_every_step() -> None:
    held = {("n1", n): (9_000, (-500,)) for n in (1, 2, 3)}

    assert spent_by_step(held, seconds=9, step=3) == ([0.0, 0.0, 0.0], [3, 3, 3])


def test_a_fight_silent_for_more_than_half_of_it_has_no_blow() -> None:
    """Its median second is nothing, and every second would be so many times that."""
    mostly_silent = series(0, 0, 0, 500)

    assert read_blows(mostly_silent, mostly_silent) == ()


@pytest.mark.parametrize("to_ms", [4_900, 5_000])
def test_an_effect_over_by_the_press_has_no_length(to_ms: int) -> None:
    """The band may begin just before the press, and be over by it."""
    bands = [Band(4_800, to_ms, 1, MAGE)]

    assert effects_of([5_000], bands, MAGE, 1, infers_before=True) == (Shown(5_000, None),)

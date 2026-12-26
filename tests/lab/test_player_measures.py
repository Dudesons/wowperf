# ABOUTME: Unit tests of one raider's figures: damage and buffs, read beside players of their spec.
# ABOUTME: Each rule on numbers small enough to check by hand, and each reason there is no band.

import pytest

from wowperf.lab.kill_cut import cut_at
from wowperf.lab.player_measures import (
    Alive,
    Dealt,
    Footing,
    Held,
    PhaseDamage,
    Seat,
    damage_by_seat,
    footing,
    peer_band,
    peers_hold,
    phase_cuts,
    raider_holds,
    time_under,
)
from wowperf.lab.received import Given, RaidWide, ReceivedRules

INFUSION = 10060
RULES = ReceivedRules(
    gives=(Given(ability_id=INFUSION, name="Infusion", lasts_ms=15_000),),
    raid_wide=RaidWide(name="Bloodlust", ability_ids=frozenset({2825})),
)
PRIEST = ("Priest", "Holy")


def seat(fight_id: int, code: str = "ours") -> Seat:
    return (code, fight_id, 11)


def alive(at: Seat, **phases: int) -> Alive:
    """Alive for so long in each phase, as `alive(seat, p1=60_000)`."""
    spent: dict[int | None, int] = {int(name[1:]): ms for name, ms in phases.items()}
    total = sum(spent.values())
    return Alive(seat=at, reach_ms=total, alive_ms=total, phases=spent)


def held(
    at: Seat, start_ms: int, end_ms: int, ability_id: int = INFUSION,
    giver: tuple[str, str] | None = PRIEST,
) -> Held:
    return Held(seat=at, ability_id=ability_id, giver=giver, start_ms=start_ms, end_ms=end_ms)


def test_a_band_is_the_median_the_middle_half_and_the_whole_range() -> None:
    band = peer_band([90, 10, 30, 20, 40])

    assert band is not None
    assert (band.median, band.low_half, band.high_half) == (30, 20, 40)
    assert (band.low, band.high, band.count) == (10, 90, 5)


@pytest.mark.parametrize("values", [[], [1.0], [1.0, 2.0]])
def test_there_is_no_band_below_three_players(values: list[float]) -> None:
    assert peer_band(values) is None


def test_a_phase_barely_entered_does_not_count_for_the_cut() -> None:
    cuts = phase_cuts([alive(seat(1), p1=60_000, p2=9_999), alive(seat(2), p1=30_000, p3=10_000)])

    assert set(cuts) == {1, 3}
    assert (cuts[1].share(30_000), cuts[1].share(30_001)) == (1, 0.5)


def test_our_own_damage_is_whole_and_by_phase_and_target() -> None:
    ours = damage_by_seat(
        [alive(seat(1), p1=60_000, p2=9_999), alive(seat(2), p1=30_000)],
        [
            Dealt(seat(1), 1, 5_000, 701, 600), Dealt(seat(1), 1, 50_000, 702, 300),
            Dealt(seat(1), 1, 55_000, 701, 100),
            # A phase entered for too little counts neither its time nor its damage.
            Dealt(seat(1), 2, 1_000, 701, 9_000),
            Dealt(seat(2), 1, 1_000, 702, 40),
        ],
    )

    assert ours == {
        seat(1): {1: PhaseDamage(lived_ms=60_000, total=1_000, by_target={701: 700, 702: 300})},
        seat(2): {1: PhaseDamage(lived_ms=30_000, total=40, by_target={702: 40})},
    }


def test_a_kill_s_moment_counts_for_the_share_of_our_pulls_still_there() -> None:
    """One of our two pulls ended at 30 s: from then on a peer's time and damage count half,
    and nothing of theirs counts once both of ours are over."""
    peer = seat(9, "theirs")
    cuts = phase_cuts([alive(seat(1), p1=60_000), alive(seat(2), p1=30_000)])

    found = damage_by_seat(
        [alive(peer, p1=90_000, p2=40_000)],
        [
            Dealt(peer, 1, 10_000, 701, 1_000), Dealt(peer, 1, 50_000, 701, 1_000),
            Dealt(peer, 1, 80_000, 701, 1_000),
            # A phase none of our pulls reached is not read.
            Dealt(peer, 2, 1_000, 701, 1_000),
        ],
        cuts,
    )

    assert found == {
        peer: {1: PhaseDamage(lived_ms=45_000, total=1_500, by_target={701: 1_500})}
    }


def test_a_player_who_did_nothing_in_a_phase_they_lived_has_a_figure_of_zero() -> None:
    assert damage_by_seat([alive(seat(1), p1=60_000)], []) == {
        seat(1): {1: PhaseDamage(lived_ms=60_000, total=0, by_target={})}
    }


def test_two_givers_at_once_hold_a_buff_on_a_player_once() -> None:
    bands = [held(seat(1), 0, 10_000), held(seat(1), 5_000, 12_000), held(seat(1), 20_000, 21_000)]

    assert time_under(bands) == 13_000
    # A short stretch within a longer one ends nothing.
    assert time_under([held(seat(1), 0, 10_000), held(seat(1), 2_000, 4_000)]) == 10_000


def test_a_band_counts_for_no_more_than_its_ability_lasts() -> None:
    """The log can write one removal for two givers: the band left open then runs far past it."""
    bands = [held(seat(1), 0, 166_000), held(seat(1), 200_000, 210_000)]

    assert time_under(bands, lasts={INFUSION: 15_000}.get) == 25_000


def test_a_kill_s_buff_counts_for_the_share_of_our_pulls_still_there() -> None:
    cut = cut_at([10_000, 30_000])

    assert time_under([held(seat(1), 5_000, 20_000)], cut) == 5_000 + 5_000


@pytest.mark.parametrize(
    ("on", "pulls", "receives"),
    [((1, 2), 4, True), ((1,), 4, False), ((1, 2), 5, False), ((), 0, False)],
)
def test_the_raider_receives_what_they_held_in_half_their_pulls(
    on: tuple[int, ...], pulls: int, receives: bool
) -> None:
    received = [held(seat(fight), 0, 1_000) for fight in on for _ in range(2)]
    read = {seat(fight) for fight in range(1, pulls + 1)}

    assert raider_holds(RULES, received, read) == (
        frozenset({INFUSION}) if receives else frozenset()
    )


def test_what_the_raider_gave_themself_is_not_received_nor_an_unread_pull_counted() -> None:
    own = [held(seat(fight), 0, 1_000, giver=None) for fight in (1, 2)]

    assert raider_holds(RULES, own, {seat(1), seat(2)}) == frozenset()
    assert raider_holds(RULES, [held(seat(3), 0, 1_000)], {seat(1), seat(2)}) == frozenset()


def test_a_peer_receives_what_another_player_gave_them_even_once() -> None:
    with_it, alone, other = seat(1, "a"), seat(2, "b"), seat(3, "c")

    assert peers_hold(
        RULES,
        [
            held(with_it, 0, 1), held(alone, 0, 9_000, giver=None),
            held(other, 0, 9_000, ability_id=1459), held(seat(4, "d"), 0, 9_000),
        ],
        [with_it, alone, other],
    ) == {with_it: {INFUSION}, alone: frozenset(), other: frozenset()}


@pytest.mark.parametrize(
    ("counts", "expected"),
    [
        ((0, 0, 5, 0), Footing.NO_KILL),
        ((9, 2, 5, 2), Footing.FEW),
        ((9, 3, 0, 0), Footing.UNREAD),
        ((9, 3, 5, 2), Footing.UNEVEN),
        ((9, 3, 5, 3), Footing.EVEN),
    ],
)
def test_a_night_says_what_its_damage_can_be_set_beside(
    counts: tuple[int, int, int, int], expected: Footing
) -> None:
    assert footing(*counts) is expected

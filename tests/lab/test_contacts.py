# ABOUTME: Unit tests of the contacts: what one is, what is marked, and when, on whom and where.
# ABOUTME: Each condition of the page's three marks is held on both sides, one at a time.

from collections.abc import Iterable, Mapping, Sequence

import pytest

from wowperf.lab.contacts import (
    BAR_LEAST_MS,
    CONTACT_GAP_MS,
    EDGE_MS,
    AbilityContacts,
    AbilityDeath,
    AbilityRows,
    Cell,
    Hit,
    HitPlayer,
    Rates,
    Spot,
    contacts_of,
    is_read_on_ticks,
    read_ability,
)
from wowperf.lab.measures import MeasuredAbility, PullKey

NOW, KILLS = "q", "k"
"""Our night and the kills of other guilds, by report code."""

BOLT = MeasuredAbility(
    key="death.1.900", ability_id=900, name="Venom Bolt", phase_id=1, phase="P1"
)
MINUTE = 60_000


def hit(
    n: int,
    at_ms: int,
    player: int = 11,
    night: str = NOW,
    *,
    tick: bool = False,
    phase_id: int | None = 1,
    in_phase_ms: int | None = None,
    spot: tuple[float, float] | None = None,
) -> Hit:
    x, y = spot or (None, None)
    return Hit(
        pull=(night, n), player=player, phase_id=phase_id, at_ms=at_ms,
        in_phase_ms=at_ms if in_phase_ms is None else in_phase_ms, tick=tick, x=x, y=y,
    )


def died(n: int, at_ms: int, player: int = 11, night: str = NOW) -> AbilityDeath:
    return AbilityDeath(pull=(night, n), player=player, in_phase_ms=at_ms)


def pulls(night: str, *lived: int) -> dict[PullKey, int]:
    """Pulls 1, 2 and on of a night, each with how long it lived in the phase."""
    return {(night, n): ms for n, ms in enumerate(lived, start=1)}


def read(
    lived: Mapping[PullKey, int],
    contacts: Iterable[Hit] = (),
    deaths: Sequence[AbilityDeath] = (),
    players: Mapping[PullKey, Sequence[int]] | None = None,
) -> AbilityContacts:
    """The ability over `lived`. Our pulls were played by player 11 alone unless told."""
    kills = {pull for pull in lived if pull[0] == KILLS}
    return read_ability(
        AbilityRows(
            ability=BOLT, on_ticks=False, lived=lived, contacts=list(contacts), deaths=deaths
        ),
        kills,
        players or {pull: [11] for pull in lived if pull not in kills},
    )


def figures(rates: Rates | None) -> tuple[float | None, float | None]:
    assert rates is not None
    return rates.contacts, rates.deaths


def test_a_hit_soon_after_the_player_s_last_one_is_the_same_contact() -> None:
    hits = [hit(1, 0), hit(1, CONTACT_GAP_MS), hit(1, 2 * CONTACT_GAP_MS + 1)]

    assert [found.at_ms for found in contacts_of(hits, False)] == [0, 2 * CONTACT_GAP_MS + 1]


def test_a_beam_of_close_hits_is_one_contact_however_long() -> None:
    assert len(contacts_of([hit(1, at) for at in range(0, 5_000, 250)], False)) == 1


def test_another_player_s_hit_and_another_pull_s_are_contacts_of_their_own() -> None:
    hits = [hit(1, 0), hit(1, 10, player=12), hit(2, 20)]

    assert contacts_of(hits, False) == hits


def test_a_tick_is_no_contact_and_hides_none_unless_the_ability_is_read_on_its_ticks() -> None:
    hits = [hit(1, 0, tick=True), hit(1, 300), hit(1, 1_300, tick=True)]

    assert [found.at_ms for found in contacts_of(hits, False)] == [300]
    assert [found.at_ms for found in contacts_of(hits, True)] == [0, 1_300]


def test_a_contact_is_of_the_phase_it_opens_in() -> None:
    """The next hit lands 300 ms later in the next phase, and a third back in the first phase,
    a minute on, though only 200 ms of that phase had gone by."""
    hits = [
        hit(1, 10_000, phase_id=1),
        hit(1, 10_300, phase_id=2, in_phase_ms=100),
        hit(1, 70_000, phase_id=1, in_phase_ms=10_200),
    ]

    assert contacts_of(hits, False) == [hits[0], hits[2]]


@pytest.mark.parametrize(
    ("deaths", "followed", "on_ticks"), [(4, 2, False), (4, 1, True), (0, 0, False)]
)
def test_an_ability_kills_over_time_when_under_half_its_deaths_follow_a_direct_hit(
    deaths: int, followed: int, on_ticks: bool
) -> None:
    assert is_read_on_ticks(deaths, followed) is on_ticks


def test_contacts_are_for_ten_minutes_and_deaths_for_a_hundred_contacts() -> None:
    """Six contacts in three minutes, over two pulls as one, and one death: 20, and 16.7."""
    found = read(
        pulls(NOW, 2 * MINUTE, MINUTE),
        [*(hit(1, at * 1_000) for at in range(5)), hit(2, 0)], [died(1, 4_000)],
    )

    assert found.pulls == 2
    assert figures(found.ours) == pytest.approx((20, 100 / 6))
    assert (found.kills, found.chance, found.compared) == (None, None, False)


def test_a_death_with_no_contact_before_it_still_counts() -> None:
    """The log named the ability, and the loader keeps what it said: two deaths, one contact."""
    found = read(pulls(NOW, MINUTE), [hit(1, 0)], [died(1, 0), died(1, 9_000, player=12)])

    assert found.ours.deaths == 200


def test_no_contact_gives_no_deaths_for_a_hundred() -> None:
    assert read(pulls(NOW, MINUTE)).ours == Rates(contacts=0, deaths=None)


OURS = (45_000, 90_000, 155_000)
"""Three pulls of ours, all lost before a kill's 300 s."""


def raid_wide(night: str, n: int, spent: int) -> list[Hit]:
    """An ability that hits everyone every ten seconds, and four times as much from 100 s on."""
    return [
        hit(n, at, player, night)
        for at in range(10_000, spent + 1, 10_000)
        for player in range(20 if at >= 100_000 else 5)
    ]


def test_an_ability_that_hits_everyone_comes_out_even_however_short_our_pulls() -> None:
    lived = {**pulls(NOW, *OURS), **pulls(KILLS, 300_000, 300_000, 300_000)}
    contacts = [
        found for (night, n), spent in lived.items() for found in raid_wide(night, n, spent)
    ]

    found = read(lived, contacts)

    assert found.kills is not None
    assert found.ours.contacts == pytest.approx(found.kills.contacts)
    # Read over the whole kill, it would have come out far above us.
    whole = 600_000 * len(raid_wide(KILLS, 1, 300_000)) / 300_000
    assert found.ours.contacts is not None and whole > 1.5 * found.ours.contacts


def test_a_kill_shorter_than_our_longest_pull_counts_for_what_it_lived() -> None:
    """Our pulls end at 40 and 100 s. A kill of 60 s counts for the 40 s and half of the 20 s
    after, so for 50 s; its contact and its death at 50 s for a half each."""
    found = read(
        {**pulls(NOW, 40_000, 100_000), **pulls(KILLS, 60_000)},
        [hit(1, 50_000, night=KILLS), hit(1, 10_000, night=KILLS)],
        [died(1, 50_000, night=KILLS)],
    )

    assert figures(found.kills) == pytest.approx((600_000 * 1.5 / 50_000, 100 / 3))


def test_a_phase_none_of_our_pulls_reached_says_nothing_of_the_kills() -> None:
    found = read(pulls(KILLS, 60_000, 60_000), [hit(1, 1_000, night=KILLS, spot=(0, 0))])

    assert found.pulls == 0
    assert found.ours == found.kills == Rates(contacts=None, deaths=None)
    assert not found.is_marked and not found.compared
    assert found.bars == () and found.most_hit == () and found.places is None


def as_often(night: str, count: int, each: int) -> tuple[dict[PullKey, int], list[Hit]]:
    """`count` pulls of ten minutes with `each` contacts, all in the first minute."""
    return (
        pulls(night, *[10 * MINUTE] * count),
        [hit(n, 1_000 * k, night=night) for n in range(1, count + 1) for k in range(each)],
    )


def one_a_hit(night: str, *moments: Sequence[int]) -> list[Hit]:
    """One contact at each of the `moments` given for pulls 1, 2 and on."""
    return [hit(n, at, night=night) for n, given in enumerate(moments, start=1) for at in given]


@pytest.mark.parametrize(
    ("after", "is_marked"), [(EDGE_MS - 1, False), (EDGE_MS, True)],
    ids=["on that hit", "later"],
)
def test_a_pull_lost_on_a_hit_is_not_hit_more_often_for_it(after: int, is_marked: bool) -> None:
    """Ours take the hit at 30 s and are lost on it, or a while after. Five of the
    kills take it a second before ours do, and the others a second after ours are gone."""
    lost = 30_000 + after
    lived = {**pulls(NOW, *[lost] * 10), **pulls(KILLS, *[10 * MINUTE] * 10)}
    contacts = [
        *one_a_hit(NOW, *[[30_000]] * 10),
        *one_a_hit(KILLS, *[[29_000], [lost + 1_000]] * 5),
    ]

    found = read(lived, contacts)

    assert found.kills is not None and found.kills.contacts and found.ours.contacts
    assert found.ours.contacts == pytest.approx(2 * found.kills.contacts)
    assert found.is_marked is is_marked


@pytest.mark.parametrize(
    ("kill_ms", "is_marked"), [(60_000, False), (120_000, True)],
    ids=["once the kills have left", "while the kills are there"],
)
def test_what_hits_us_once_the_kills_left_the_phase_marks_nothing(
    kill_ms: int, is_marked: bool
) -> None:
    """We stay two minutes in the phase, hit at 20 s as the kills are, then at 80 and 90 s."""
    lived = {**pulls(NOW, *[120_000] * 10), **pulls(KILLS, *[kill_ms] * 10)}
    contacts = [
        *one_a_hit(NOW, *[[20_000, 80_000, 90_000]] * 10), *one_a_hit(KILLS, *[[20_000]] * 10)
    ]

    found = read(lived, contacts)

    assert found.kills is not None and found.kills.contacts and found.ours.contacts
    assert found.ours.contacts >= 1.25 * found.kills.contacts
    assert found.is_marked is is_marked


@pytest.mark.parametrize(
    ("ours", "is_marked"),
    [(25, True), (24, False), (12, False)],
    ids=["a quarter more", "just under", "far fewer"],
)
def test_our_contacts_are_marked_from_a_quarter_more_than_the_kills(
    ours: int, is_marked: bool
) -> None:
    """Twenty pulls a side, all alike: chance explains no gap at all."""
    lived, contacts = as_often(NOW, 20, ours)
    their_lived, their_contacts = as_often(KILLS, 20, 20)

    found = read({**lived, **their_lived}, [*contacts, *their_contacts])

    assert found.is_marked is is_marked
    assert (found.chance is not None) is is_marked


@pytest.mark.parametrize(("ours", "is_marked"), [(1, False), (3, True)])
def test_a_gap_that_chance_makes_is_not_marked_however_wide(ours: int, is_marked: bool) -> None:
    """Five times the kills. One pull of ours is dealt back to us once in eight; three, far
    less often."""
    lived, contacts = as_often(NOW, ours, 50)
    their_lived, their_contacts = as_often(KILLS, 7, 10)

    assert read({**lived, **their_lived}, [*contacts, *their_contacts]).is_marked is is_marked


ROSTER = range(1, 13)
"""Twelve players, so that the six hit most are half of them."""


def spread(
    count: int, first: int, others: int, hit_first: Sequence[int] = range(1, 7)
) -> list[Hit]:
    """`count` pulls where each of `hit_first` takes `first` contacts and the rest `others`."""
    return [
        hit(n, 1_000 * k, player)
        for n in range(1, count + 1)
        for player in ROSTER
        for k in range(first if player in hit_first else others)
    ]


def who(count: int, contacts: list[Hit], *deaths: AbilityDeath) -> tuple[HitPlayer, ...]:
    lived = pulls(NOW, *[MINUTE] * count)
    return read(lived, contacts, deaths, {pull: list(ROSTER) for pull in lived}).most_hit


def test_the_players_hit_most_are_named_from_a_quarter_more_than_their_share() -> None:
    """Five contacts to their three: thirty where an equal share would be twenty-four."""
    found = who(10, spread(10, 5, 3), died(1, 9_000, 2), died(4, 9_000, 2), died(1, 9_000, 9))

    assert found == tuple(
        HitPlayer(player=player, contacts=50, pulls=10, deaths=2 if player == 2 else 0)
        for player in range(1, 7)
    )


def test_a_kill_s_player_who_has_the_id_of_one_of_ours_gives_them_no_death() -> None:
    """An actor id holds within one report only."""
    lived = {**pulls(NOW, *[MINUTE] * 10), **pulls(KILLS, MINUTE)}
    rosters = {pull: list(ROSTER) for pull in lived if pull[0] == NOW}

    found = read(lived, spread(10, 5, 3), [died(1, 9_000, 1, KILLS)], rosters)

    assert [each.deaths for each in found.most_hit] == [0] * 6


def test_players_hit_a_little_more_are_not_named_however_steadily() -> None:
    """Five to their four, in every pull: beyond chance, and only a ninth above an equal share."""
    assert who(40, spread(40, 5, 4)) == ()


def test_an_equal_share_is_over_the_players_of_the_pull() -> None:
    """Five to their four again, among eight players: a share over twelve would name them."""
    lived = pulls(NOW, *[MINUTE] * 40)
    eight = range(1, 9)
    contacts = [found for found in spread(40, 5, 4) if found.player in eight]

    assert read(lived, contacts, (), {pull: list(eight) for pull in lived}).most_hit == ()


def test_players_hit_more_in_one_pull_alone_are_not_named() -> None:
    """Dealing the pull's counts gives the same totals to other players, however wide the gap:
    nothing in it says that these players are the ones hit."""
    assert who(1, spread(1, 9, 0, hit_first=[4])) == ()


def test_the_most_hit_come_first_and_a_player_away_is_out_of_no_pull_they_played() -> None:
    """Player 7 takes most and joined for the last three pulls."""
    contacts = [
        *spread(10, 5, 1),
        *(hit(n, 40_000 + 1_000 * k, 7) for n in (8, 9, 10) for k in range(30)),
    ]
    lived = pulls(NOW, *[MINUTE] * 10)
    rosters = {
        (night, n): [player for player in ROSTER if player != 7 or n >= 8] for night, n in lived
    }
    contacts = [found for found in contacts if found.player in rosters[found.pull]]

    found = read(lived, contacts, (), rosters).most_hit

    assert [(each.player, each.contacts, each.pulls) for each in found] == [
        (7, 93, 3), (1, 50, 10), (2, 50, 10), (3, 50, 10), (4, 50, 10), (5, 50, 10),
    ]


def test_nobody_is_named_where_nobody_is_hit() -> None:
    assert who(3, []) == ()


def test_a_player_never_hit_is_not_among_those_hit_most() -> None:
    """Two players take it all, in every pull."""
    found = who(10, spread(10, 5, 0, hit_first=[3, 8]))

    assert [(each.player, each.contacts) for each in found] == [(3, 50), (8, 50)]


HERE, THERE = (3.0, 3.0), (103.0, -50.0)


def placed(night: str, count: int, here: int, there: int) -> list[Hit]:
    """`count` pulls with so many contacts at each of the two places."""
    return [
        hit(n, 1_000 * k, night=night, spot=HERE if k < here else THERE)
        for n in range(1, count + 1)
        for k in range(here + there)
    ]


def where(ours: int, kills: int, contacts: Iterable[Hit]) -> AbilityContacts:
    return read(
        {**pulls(NOW, *[MINUTE] * ours), **pulls(KILLS, *[MINUTE] * kills)}, contacts
    )


@pytest.mark.parametrize(("there", "is_drawn"), [(2, True), (1, False), (0, False)])
def test_the_places_are_drawn_when_enough_of_our_contacts_land_elsewhere(
    there: int, is_drawn: bool
) -> None:
    """Two in ten beside the kills' none, then one in ten, which is under a tenth beyond what
    luck gives, though luck does not make it; then none."""
    found = where(20, 20, [*placed(NOW, 20, 10 - there, there), *placed(KILLS, 20, 10, 0)])

    assert found.compared
    assert (found.places is not None) is is_drawn


def test_places_a_few_yards_apart_in_one_judged_cell_are_the_same_place() -> None:
    """Two cells of the map, and one of those the places are compared over."""
    near = [hit(n, 0, spot=(3, 3)) for n in range(1, 11)]
    beside = [hit(n, 0, night=KILLS, spot=(9, 9)) for n in range(1, 11)]

    found = where(10, 10, [*near, *beside])

    assert found.compared and found.places is None


def test_places_that_chance_sets_apart_are_not_drawn_however_far() -> None:
    """One pull of ours beside three kills, all of it elsewhere: one deal in four does that."""
    found = where(1, 3, [*placed(NOW, 1, 0, 10), *placed(KILLS, 3, 10, 0)])

    assert found.compared and found.places is None


def test_a_map_shares_each_side_s_contacts_among_cells_of_six_yards() -> None:
    """The log's own axes: a cell left of the origin or under it has a negative number."""
    ours = [
        found
        for n in range(1, 11)
        for found in (
            hit(n, 0, spot=(5.9, 0)), hit(n, 1_000, spot=(6, 0)), hit(n, 2_000, spot=(-0.1, -7)),
            hit(n, 3_000, spot=(11.9, 5.9)), hit(n, 4_000),
        )
    ]
    found = where(10, 10, [*ours, *placed(KILLS, 10, 0, 1), hit(1, 9_000, night=KILLS)])

    assert found.places is not None
    assert found.places.ours == (
        Cell(column=-1, row=-2, share=0.25), Cell(column=0, row=0, share=0.25),
        Cell(column=1, row=0, share=0.5),
    )
    assert found.places.kills == (Cell(column=17, row=-9, share=1),)
    assert (found.places.unplaced, found.places.kills_unplaced) == (10, 1)


def test_a_kill_s_contact_weighs_on_the_map_by_how_many_of_ours_were_still_there() -> None:
    """Half of our pulls are gone by the kills' second contact."""
    lived = {**pulls(NOW, *[10_000, MINUTE] * 5), **pulls(KILLS, *[MINUTE] * 10)}
    theirs = [
        found
        for n in range(1, 11)
        for found in (
            hit(n, 5_000, night=KILLS, spot=(3, 3)), hit(n, 20_000, night=KILLS, spot=(63, 3))
        )
    ]

    found = read(lived, [*placed(NOW, 10, 0, 4), *theirs])

    assert found.places is not None
    assert [cell.column for cell in found.places.kills] == [0, 10]
    assert [cell.share for cell in found.places.kills] == pytest.approx([2 / 3, 1 / 3])


def test_places_we_seldom_live_to_see_set_no_side_apart() -> None:
    """Everyone is hit at one place for ten seconds, then at another. Nine of our ten pulls end
    before that, so the kills' later contacts count for a tenth, as ours do."""
    lived = {**pulls(NOW, *[10_000] * 9, MINUTE), **pulls(KILLS, *[MINUTE] * 10)}
    contacts = [
        hit(n, 1_000 * k, night=night, spot=HERE if k < 10 else THERE)
        for (night, n), ms in lived.items()
        for k in range(ms // 1_000)
    ]

    found = read(lived, contacts)

    assert found.compared and found.places is None


def test_a_kill_s_contact_after_our_pulls_ended_is_on_no_map_and_not_counted_out_of_it() -> None:
    late = [hit(1, 2 * MINUTE, night=KILLS, spot=(300, 300)), hit(2, 2 * MINUTE, night=KILLS)]
    lived = {**pulls(NOW, *[MINUTE] * 5), **pulls(KILLS, *[3 * MINUTE] * 5)}

    found = read(lived, [*placed(NOW, 5, 0, 4), *placed(KILLS, 5, 4, 0), *late])

    assert found.places is not None
    assert found.places.kills == (Cell(column=0, row=0, share=1),)
    assert found.places.kills_unplaced == 0


def test_contacts_the_log_places_nowhere_are_compared_with_nothing() -> None:
    """Neither side, then ours alone."""
    nowhere = [hit(n, 0, night=night) for night in (NOW, KILLS) for n in range(1, 6)]

    for contacts in (nowhere, [*nowhere, *placed(NOW, 5, 4, 0)]):
        found = where(5, 5, contacts)
        assert not found.compared and found.places is None


def test_each_death_s_circle_is_at_its_last_contact() -> None:
    """Of the player who died, in that pull, up to that moment; a death whose last contact has
    no place has no circle."""
    contacts = [
        *placed(NOW, 10, 0, 4), *placed(KILLS, 10, 4, 0),
        hit(1, 10_000, spot=(1, 1)), hit(1, 20_000, spot=(2, 2)), hit(1, 30_000, spot=(9, 9)),
        hit(1, 21_000, player=12, spot=(8, 8)), hit(2, 21_000, spot=(7, 7)),
        hit(3, 20_000, spot=(5, 5)), hit(3, 25_000),
    ]
    lived = {**pulls(NOW, *[MINUTE] * 10), **pulls(KILLS, *[MINUTE] * 10)}

    found = read(
        lived, contacts,
        [died(1, 20_000), died(3, 26_000), died(4, 500, player=13), died(1, 900, night=KILLS)],
    )

    assert found.places is not None
    assert found.places.deaths == (Spot(x=2, y=2),)


def test_a_bar_is_the_contacts_a_minute_of_the_pulls_still_there() -> None:
    """Three pulls reach the third bar and live half of it. The fourth pull alone goes on, and
    one of 10 s does not reach the second bar."""
    lived = pulls(NOW, 25_000, 25_000, 25_000, 60_000, 10_000)
    contacts = [
        hit(1, 0), hit(2, 9_999), hit(1, 10_000), hit(3, 20_000), hit(4, 22_000), hit(4, 40_000)
    ]

    found = read(lived, contacts)

    assert [bar.from_ms for bar in found.bars] == [0, 10_000, 20_000]
    # Two contacts in 50 s, one in 40 s, then two in 25 s of the four pulls still there.
    assert [bar.ours for bar in found.bars] == pytest.approx([2.4, 1.5, 4.8])
    assert [bar.kills for bar in found.bars] == [None, None, None]


def test_the_kills_bars_are_read_at_the_same_moment_with_no_weight() -> None:
    """Two of our five pulls are gone at 15 s, and a kill's contact there still counts whole.
    The kills are drawn as long as three of them are there."""
    lived = {
        **pulls(NOW, 12_000, 12_000, 40_000, 40_000, 40_000),
        **pulls(KILLS, 20_000, 40_000, 40_000),
    }

    found = read(lived, [hit(2, 15_000, night=KILLS), hit(2, 35_000, night=KILLS)])

    assert [bar.kills for bar in found.bars] == [0, 2, None, None]


@pytest.mark.parametrize(("over_ms", "bars"), [(BAR_LEAST_MS // 3, 2), (BAR_LEAST_MS // 3 - 1, 1)])
def test_a_bar_is_not_drawn_over_an_instant(over_ms: int, bars: int) -> None:
    """Three pulls leave a phase just past its first bar, on a hit: read over that instant alone,
    it would come out at hundreds a minute."""
    lived = 10_000 + over_ms

    found = read(pulls(NOW, *[lived] * 3), [hit(n, lived) for n in (1, 2, 3)])

    assert len(found.bars) == bars


def test_two_pulls_are_too_few_for_a_bar() -> None:
    assert read(pulls(NOW, MINUTE, MINUTE), [hit(1, 0)]).bars == ()

# ABOUTME: Unit tests of the contacts: what one is, what is marked, and when, on whom and where.
# ABOUTME: Each condition of the page's three marks is held on both sides, one at a time.

from collections.abc import Iterable, Mapping, Sequence

import pytest

from wowperf.lab.contacts import (
    BAR_LEAST_MS,
    BEFORE_MS,
    CONTACT_GAP_MS,
    EDGE_MS,
    LEAST_CONTACTS,
    MOST_BEFORE,
    AbilityContacts,
    AbilityDeath,
    AbilityRows,
    Before,
    Blows,
    Cell,
    Contact,
    Hit,
    HitPlayer,
    Kind,
    Rates,
    Spot,
    Toll,
    blows_of,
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
    size: int = 0,
    health: int | None = None,
) -> Hit:
    """A hit that took `size` of the thousand health of a player who had `health` left. The
    log gave no reading of it where `health` is None."""
    x, y = spot or (None, None)
    return Hit(
        pull=(night, n), player=player, phase_id=phase_id, at_ms=at_ms,
        in_phase_ms=at_ms if in_phase_ms is None else in_phase_ms, tick=tick, x=x, y=y,
        size=size, health=health, max_health=None if health is None else 1_000,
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
    roles: Mapping[tuple[PullKey, int], str | None] | None = None,
) -> AbilityContacts:
    """The ability over `lived`, each hit of `contacts` a contact of its own. Our pulls were
    played by player 11 alone unless told, and nobody has a role unless told."""
    alone = [found for hit in contacts for found in contacts_of([hit], False)]
    return measure(lived, alone, deaths, players, roles=roles)


def measure(
    lived: Mapping[PullKey, int],
    contacts: Sequence[Contact],
    deaths: Sequence[AbilityDeath] = (),
    players: Mapping[PullKey, Sequence[int]] | None = None,
    *,
    on_ticks: bool = False,
    blows: Mapping[tuple[PullKey, int], Sequence[Blows]] | None = None,
    roles: Mapping[tuple[PullKey, int], str | None] | None = None,
) -> AbilityContacts:
    kills = {pull for pull in lived if pull[0] == KILLS}
    return read_ability(
        AbilityRows(
            ability=BOLT, on_ticks=on_ticks, lived=lived, contacts=contacts, deaths=deaths,
            blows=blows or {}, roles=roles or {},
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

    found = contacts_of(hits, False)

    assert [(each.pull, each.player, each.at_ms) for each in found] == [
        (each.pull, each.player, each.at_ms) for each in hits
    ]


def test_a_contact_takes_all_its_hits_took_from_the_health_its_first_one_found() -> None:
    """300 and 250 of a thousand, from a player who had 900 of it left. A second contact, and
    another player's hit in the middle of the first, are out of it."""
    found = contacts_of(
        [
            hit(1, 0, size=300, health=900), hit(1, 100, player=12, size=50, health=1_000),
            hit(1, 400, size=250, health=600), hit(1, 1_000, size=100, health=650),
        ],
        False,
    )

    assert [(each.player, each.hits) for each in found] == [(11, 2), (12, 1), (11, 1)]
    assert [each.taken for each in found] == pytest.approx([55, 5, 10])
    assert [each.before for each in found] == pytest.approx([90, 100, 65])


def test_a_contact_the_log_gives_no_health_for_keeps_what_can_be_read() -> None:
    """Its size needs one reading among its hits; the health before it, the first one's."""
    [late] = contacts_of([hit(1, 0, size=300), hit(1, 400, size=250, health=600)], False)
    [none] = contacts_of([hit(1, 0, size=300)], False)

    assert (late.taken, late.before) == (55, None)
    assert (none.taken, none.before) == (None, None)


def test_a_tick_in_the_middle_of_a_contact_is_no_hit_of_it_unless_read_on_its_ticks() -> None:
    hits = [
        hit(1, 0, size=100, health=900), hit(1, 200, tick=True, size=50, health=800),
        hit(1, 400, size=100, health=750),
    ]

    [direct], [ticked] = contacts_of(hits, False), contacts_of(hits, True)

    assert (direct.hits, direct.taken) == (2, 20)
    assert (ticked.hits, ticked.taken) == (3, 25)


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

    found = contacts_of(hits, False)

    assert [(each.phase_id, each.in_phase_ms) for each in found] == [(1, 10_000), (1, 10_200)]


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


def one(at_s: int, size: int = 400, health: int | None = 1_000, night: str = NOW) -> list[Hit]:
    """A single hit, `at_s` seconds into pull 1."""
    return [hit(1, at_s * 1_000, night=night, size=size, health=health)]


def two(at_s: int, size: int = 400, health: int = 1_000, night: str = NOW) -> list[Hit]:
    """Two hits of `size` a fifth of a second apart."""
    return [
        hit(1, at_s * 1_000, night=night, size=size, health=health),
        hit(1, at_s * 1_000 + 200, night=night, size=size, health=max(0, health - size)),
    ]


def tolls(
    hits: Iterable[list[Hit]],
    deaths: Sequence[AbilityDeath] = (),
    *,
    on_ticks: bool = False,
    lived: Mapping[PullKey, int] | None = None,
) -> dict[Kind, tuple[Toll, Toll | None]]:
    """What each kind of contact did, ours beside the kills', over one pull of ours of ten
    minutes unless told."""
    contacts = contacts_of([found for given in hits for found in given], on_ticks)
    found = measure(lived or pulls(NOW, 10 * MINUTE), contacts, deaths, on_ticks=on_ticks)
    return {pair.kind: (pair.ours, pair.kills) for pair in found.tolls}


@pytest.mark.parametrize(
    ("ones", "severals", "kinds"),
    [
        (LEAST_CONTACTS, LEAST_CONTACTS, [Kind.ONE, Kind.SEVERAL]),
        (LEAST_CONTACTS - 1, LEAST_CONTACTS, [Kind.EVERY]),
        (LEAST_CONTACTS, LEAST_CONTACTS - 1, [Kind.EVERY]),
        (1, 0, [Kind.EVERY]),
        (0, 0, []),
    ],
)
def test_one_hit_and_several_are_read_apart_where_we_took_enough_of_each(
    ones: int, severals: int, kinds: list[Kind]
) -> None:
    hits = [*map(one, range(ones)), *map(two, range(100, 100 + severals))]

    assert list(tolls(hits)) == kinds


def test_an_ability_read_on_its_ticks_is_never_read_apart() -> None:
    hits = [*map(one, range(30)), *map(two, range(100, 130))]

    assert list(tolls(hits, on_ticks=True)) == [Kind.EVERY]


def test_only_the_kills_taking_several_hits_does_not_split_ours() -> None:
    hits = [*map(one, range(30)), *(two(at, night=KILLS) for at in range(30))]

    assert list(tolls(hits, lived={**pulls(NOW, MINUTE), **pulls(KILLS, MINUTE)})) == [Kind.EVERY]


def test_each_kind_says_how_often_how_much_from_what_health_and_how_deadly() -> None:
    """Thirty contacts of one hit, ten of them on a player under 70 % and one just at it; and
    twenty of two, of which one on a player under it and one the log gives no health for."""
    hits = [
        *(one(at, 300, 699) for at in range(10)), one(10, 350, 700),
        *(one(at, 400, 1_000) for at in range(11, 30)),
        two(100, 450, 650), *(two(at, 450, 1_000) for at in range(101, 119)),
        [hit(1, 119_000), hit(1, 119_100)],
    ]
    deaths = [died(1, 5_000), died(1, 5_500), died(1, 105_200), died(1, 119_050)]

    found = tolls(hits, deaths)

    assert said(found[Kind.ONE][0]) == pytest.approx((60, 40, 100 / 3, 20 / 3))
    assert said(found[Kind.SEVERAL][0]) == pytest.approx((40, 90, 100 / 19, 10))
    assert [kills for _, kills in found.values()] == [None, None]


def said(toll: Toll | None) -> tuple[float | None, ...]:
    assert toll is not None
    return toll.share, toll.taken, toll.hurt, toll.deaths


def test_read_together_the_deaths_are_those_of_the_table_even_with_no_contact_before() -> None:
    """Two contacts and three deaths, one of them of a player the ability never touched."""
    hits = [one(1, 200, 500), two(5, 300, 900)]
    deaths = [died(1, 1_000), died(1, 5_200), died(1, 9_000, player=12)]

    contacts = contacts_of([found for given in hits for found in given], False)
    found = measure(pulls(NOW, MINUTE), contacts, deaths)

    [pair] = found.tolls
    assert found.touches == 2
    assert said(pair.ours) == pytest.approx((100, 40, 50, 150))
    assert pair.ours.deaths == found.ours.deaths


def test_read_apart_a_death_with_no_contact_before_it_is_of_neither_kind() -> None:
    hits = [*map(one, range(20)), *map(two, range(100, 120))]

    found = tolls(hits, [died(1, 1_000), died(1, 50_000, player=12)])

    assert [ours.deaths for ours, _ in found.values()] == [5, 0]


def test_with_no_health_in_the_log_the_two_rows_that_need_it_say_nothing() -> None:
    [(ours, _)] = tolls([[hit(1, 0, size=300)]], [died(1, 0)]).values()

    assert said(ours) == (100, None, None, 100)


def test_a_kill_s_contact_counts_for_the_share_of_ours_still_there() -> None:
    """Half of our pulls end at 100 s. Of the kill's forty contacts, twenty come before, small and
    on players at full health, and twenty after, at half the weight: large, on players
    already hurt, with one death."""
    lived = {**pulls(NOW, 100_000, 10 * MINUTE), **pulls(KILLS, 10 * MINUTE)}
    hits = [
        one(1), *(one(at, 200, 1_000, KILLS) for at in range(20)),
        *(one(at, 800, 500, KILLS) for at in range(110, 130)),
    ]

    [(_, kills)] = tolls(hits, [died(1, 129_000, night=KILLS)], lived=lived).values()

    assert said(kills) == pytest.approx((100, 20, 100 / 3, 100 / 60))


def test_too_few_of_the_kills_contacts_leave_their_share_alone() -> None:
    """Twenty-one contacts of the kill, of which one of two hits: enough of the first kind, and
    not of the second."""
    lived = {**pulls(NOW, 10 * MINUTE), **pulls(KILLS, 10 * MINUTE)}
    hits = [
        *map(one, range(20)), *map(two, range(100, 120)),
        *(one(at, 200, 1_000, KILLS) for at in range(20)), two(100, night=KILLS),
    ]

    found = tolls(hits, [died(1, 100_200, night=KILLS)], lived=lived)

    assert said(found[Kind.ONE][1]) == pytest.approx((2000 / 21, 20, 0, 0))
    share, *others = said(found[Kind.SEVERAL][1])
    assert share == pytest.approx(100 / 21) and others == [None, None, None]


def of_a_kill(count: int, *deaths: AbilityDeath) -> tuple[float | None, ...]:
    """What `count` single hits of a kill say beside one of ours, half a minute after four of our
    five pulls ended, so that each counts for a fifth."""
    lived = {**pulls(NOW, *[30_000] * 4, 10 * MINUTE), **pulls(KILLS, 10 * MINUTE)}
    hits = [one(1), *(one(at, 200, 500, KILLS) for at in range(60, 60 + count))]
    [(_, kills)] = tolls(hits, deaths, lived=lived).values()
    return said(kills)


def test_the_kills_contacts_are_enough_or_not_by_what_they_count_for() -> None:
    """A hundred at a fifth are twenty, and one less is not enough, though it is far over twenty
    before they are weighed."""
    assert of_a_kill(LEAST_CONTACTS * 5) == pytest.approx((100, 20, 100, 0))
    assert of_a_kill(LEAST_CONTACTS * 5 - 1) == (100, None, None, 0)


def test_read_together_the_kills_deaths_are_those_of_the_table_however_few_contacts() -> None:
    lived = {**pulls(NOW, MINUTE), **pulls(KILLS, MINUTE)}
    contacts = [
        found for at in range(10) for night in (NOW, KILLS)
        for found in contacts_of(one(at, night=night), False)
    ]

    found = measure(lived, contacts, [died(1, 5_000, night=KILLS), died(1, 9_000, night=KILLS)])

    [pair] = found.tolls
    assert found.kills is not None and pair.kills is not None
    assert said(pair.kills) == (100, None, None, 20)
    assert pair.kills.deaths == found.kills.deaths


def test_a_kill_that_never_took_the_hit_says_nothing_beside_ours() -> None:
    lived = {**pulls(NOW, MINUTE), **pulls(KILLS, MINUTE)}

    [(ours, kills)] = tolls([one(1)], lived=lived).values()

    assert ours.share == 100
    assert said(kills) == (None, None, None, None)


@pytest.mark.parametrize(
    ("sizes", "middle"), [((100, 900, 300), 30), ((100, 300, 500, 900), 40)]
)
def test_the_life_a_contact_takes_is_a_plain_median_on_our_side(
    sizes: Sequence[int], middle: float
) -> None:
    [(ours, _)] = tolls([one(at, size) for at, size in enumerate(sizes)]).values()

    assert ours.taken == pytest.approx(middle)


def took(ability_id: int, *hits: tuple[int, int]) -> Blows:
    """What an ability took from one player: the moment of each hit, and its size."""
    return blows_of(
        ability_id, f"Bolt {ability_id}", [at for at, _ in hits], [size for _, size in hits]
    )


def before(
    contacts: Iterable[list[Hit]],
    blows: Mapping[tuple[PullKey, int], Sequence[Blows]],
    lived: Mapping[PullKey, int] | None = None,
) -> Before | None:
    """What the players had taken before `contacts`, over one pull of ours unless told."""
    found = contacts_of([hit for given in contacts for hit in given], False)
    return measure(lived or pulls(NOW, 10 * MINUTE), found, blows=blows).before


def listed(found: Before | None) -> list[tuple[int, float, float | None]]:
    assert found is not None
    return [(each.ability_id, each.ours, each.kills) for each in found.abilities]


def test_what_came_before_is_every_hit_of_the_ten_seconds_up_to_the_contact() -> None:
    """One at each end of the window and one past each. The last lands with the contact itself."""
    at = 60_000
    ours = {
        ((NOW, 1), 11): [
            took(901, (at - BEFORE_MS - 1, 100), (at - BEFORE_MS, 200), (at - 1, 50), (at, 400)),
        ],
        # Another player's, and the same player's in another pull.
        ((NOW, 1), 12): [took(902, (at - 1, 900))],
        ((NOW, 2), 11): [took(903, (at - 1, 900))],
    }

    found = before([one(60)], ours)

    assert found is not None
    assert (found.ours, found.kills) == (25, None)
    assert listed(found) == [(901, 25, None)]
    assert found.abilities[0].name == "Bolt 901"


def test_what_came_before_is_a_mean_over_the_contacts_that_have_a_maximum() -> None:
    """Three contacts, half a life before the first, nothing before the second, and no reading
    of the player's maximum on the third."""
    ours = {((NOW, 1), 11): [took(901, (59_000, 500), (299_000, 900))]}

    found = before([one(60), one(180), one(300, health=None)], ours)

    assert listed(found) == [(901, 25, None)]


def test_the_ability_s_own_hits_came_before_too() -> None:
    ours = {((NOW, 1), 11): [took(BOLT.ability_id, (60_000, 400), (65_000, 400))]}

    assert listed(before([one(60), one(65)], ours)) == [(BOLT.ability_id, 20, None)]


def test_a_contact_of_several_hits_is_read_from_its_first() -> None:
    ours = {((NOW, 1), 11): [took(BOLT.ability_id, (60_000, 400), (60_200, 400))]}

    found = before([two(60)], ours)

    assert found is not None
    assert (found.ours, found.abilities) == (0, ())


def beside(ours: Sequence[int], kills: Sequence[int]) -> Before | None:
    """Twenty contacts a side, a minute apart, each two seconds after one hit of each ability
    901, 902 and on, of the sizes given."""
    moments = [60 * n for n in range(1, 21)]
    return before(
        [one(at, night=night) for night in (NOW, KILLS) for at in moments],
        {
            ((night, 1), 11): [
                took(901 + n, *((1_000 * at - 2_000, size) for at in moments))
                for n, size in enumerate(sizes) if size
            ]
            for night, sizes in ((NOW, ours), (KILLS, kills))
        },
        {**pulls(NOW, 30 * MINUTE), **pulls(KILLS, 30 * MINUTE)},
    )


def test_the_widest_gap_with_the_kills_comes_first_whichever_way_it_goes() -> None:
    """The largest of all is nearly the same on both sides, and one is the kills' alone."""
    found = beside([500, 100, 60, 0], [498, 40, 70, 200])

    assert found is not None
    assert (found.ours, found.kills) == pytest.approx((66, 80.8))
    assert [each.ability_id for each in found.abilities] == [904, 902, 903, 901]
    assert [each.ours for each in found.abilities] == pytest.approx([0, 10, 6, 50])
    assert [each.kills for each in found.abilities] == pytest.approx([20, 4, 7, 49.8])


def test_only_the_widest_gaps_are_listed_and_none_that_took_next_to_nothing() -> None:
    """The total still counts those the list leaves out."""
    sizes = [20 + n for n in range(MOST_BEFORE + 1)]

    found = beside(sizes, [0] * len(sizes))

    assert [ability for ability, *_ in listed(found)] == [906, 905, 904, 903, 902]
    assert found is not None and found.ours == pytest.approx(sum(sizes) / 10)
    assert [ability for ability, *_ in listed(beside([10, 9, 0, 0], [0, 0, 10, 9]))] == [901, 903]


def test_the_kills_count_for_what_came_before_by_the_share_of_ours_still_there() -> None:
    """Half of our pulls end at 100 s. The kill took a fifth of a life before each of its twenty
    contacts that came sooner, and half of one before each of the twenty after, which count
    for half."""
    lived = {**pulls(NOW, 100_000, 10 * MINUTE), **pulls(KILLS, 10 * MINUTE)}
    soon, late = range(1, 61, 3), range(110, 170, 3)
    theirs = [took(901, *((1_000 * at - 1, 200) for at in soon))]
    theirs.append(took(902, *((1_000 * at - 1, 500) for at in late)))
    # Each contact also finds those of the nine seconds before it, three seconds apart.
    alone = [one(at, night=KILLS) for at in (*soon, *late)]

    found = before([one(1), *alone], {((KILLS, 1), 11): theirs}, lived)

    whole = 20 + 20 / 2
    first = sum(min(n, 4) for n in range(1, 21)) * 20
    last = sum(min(n, 4) for n in range(1, 21)) * 50 / 2
    assert found is not None
    assert [(each.ability_id, each.ours) for each in found.abilities] == [(902, 0), (901, 0)]
    assert [each.kills for each in found.abilities] == pytest.approx([last / whole, first / whole])


def test_too_few_of_the_kills_contacts_leave_ours_alone_the_most_taken_first() -> None:
    lived = {**pulls(NOW, 30 * MINUTE), **pulls(KILLS, 30 * MINUTE)}
    contacts = [one(60), *(one(60 * n, night=KILLS) for n in range(1, LEAST_CONTACTS))]
    blows = {
        ((NOW, 1), 11): [took(901, (59_000, 100)), took(902, (59_000, 300))],
        ((KILLS, 1), 11): [took(902, (59_000, 900)), took(903, (59_000, 900))],
    }

    found = before(contacts, blows, lived)

    assert found is not None and found.kills is None
    assert listed(found) == [(902, 30, None), (901, 10, None)]


def test_the_kills_contacts_are_enough_whether_or_not_the_log_gives_a_life() -> None:
    """Twenty of them, as the table above counts, of which one says nothing of what came before."""
    lived = {**pulls(NOW, 30 * MINUTE), **pulls(KILLS, 30 * MINUTE)}
    contacts = [
        one(60), one(60, health=None, night=KILLS),
        *(one(60 * n, night=KILLS) for n in range(2, LEAST_CONTACTS + 1)),
    ]

    found = before(contacts, {((KILLS, 1), 11): [took(901, (119_000, 190))]}, lived)

    assert found is not None and found.kills == pytest.approx(1)


@pytest.mark.parametrize(("ours_ms", "health"), [(MINUTE, 1_000), (30 * MINUTE, None)])
def test_kills_touched_after_our_pulls_ended_or_with_no_life_say_nothing_of_what_came_before(
    ours_ms: int, health: int | None
) -> None:
    lived = {**pulls(NOW, ours_ms), **pulls(KILLS, 30 * MINUTE)}
    contacts = [
        one(1), *(one(60 * n, health=health, night=KILLS) for n in range(2, 2 + LEAST_CONTACTS)),
    ]

    found = before(contacts, {((KILLS, 1), 11): [took(901, (119_000, 500))]}, lived)

    assert found == Before(ours=0, kills=None, abilities=())


def test_an_ability_that_touched_no_one_has_nothing_before_it() -> None:
    assert before([], {((NOW, 1), 11): [took(901, (0, 100))]}) is None
    assert before([one(1, health=None)], {((NOW, 1), 11): [took(901, (0, 100))]}) is None

# ABOUTME: Unit tests of the contacts by role: what a role takes, when it is marked, when apart.
# ABOUTME: Each rule is held on both sides of its line, on one role while the others are even.

from collections.abc import Mapping, Sequence

import pytest

from tests.lab.test_contacts import KILLS, MINUTE, NOW, OURS, died, hit, pulls, raid_wide, read
from wowperf.lab.contacts import (
    EDGE_MS,
    LEAST_CONTACTS,
    ROLES,
    AbilityContacts,
    AbilityDeath,
    Hit,
    Rates,
    RoleContacts,
)
from wowperf.lab.measures import PullKey

TANK, HEALER, DAMAGE, STRANGER = 1, 2, 3, 4
"""A player of each role, and one the log gives no role."""

PLAYED = {TANK: "tank", HEALER: "healer", DAMAGE: "damage"}
EVEN = {TANK: 10, HEALER: 10, DAMAGE: 10}


def cast(
    lived: Mapping[PullKey, int], played: Mapping[int, str] = PLAYED
) -> dict[tuple[PullKey, int], str | None]:
    """The same players in the same roles in every pull."""
    return {(pull, player): role for pull in lived for player, role in played.items()}


def alike(
    night: str, count: int, each: Mapping[int, int]
) -> tuple[dict[PullKey, int], list[Hit]]:
    """`count` pulls of ten minutes, where each player of `each` takes that many contacts in the
    first minute."""
    return (
        pulls(night, *[10 * MINUTE] * count),
        [
            hit(n, 1_000 * k, player, night)
            for n in range(1, count + 1)
            for player, times in each.items()
            for k in range(times)
        ],
    )


def beside(
    ours: Mapping[int, int],
    kills: Mapping[int, int] | None = None,
    deaths: Sequence[AbilityDeath] = (),
    *,
    our_pulls: int = 20,
    their_pulls: int = 20,
) -> AbilityContacts:
    """Our pulls beside the kills', all alike on each side: twenty a side leave chance no gap to
    explain. No kill is near us where `kills` is None."""
    lived, contacts = alike(NOW, our_pulls, ours)
    if kills is not None:
        their_lived, their = alike(KILLS, their_pulls, kills)
        lived, contacts = {**lived, **their_lived}, [*contacts, *their]
    return read(lived, contacts, deaths, roles=cast(lived))


def often(found: AbilityContacts) -> list[tuple[str | None, float | None, float | None]]:
    """Each role with its contacts for ten minutes, ours and the kills'."""
    return [
        (each.role, each.ours.contacts, None if each.kills is None else each.kills.contacts)
        for each in found.roles
    ]


def marks(found: AbilityContacts) -> list[bool]:
    return [each.is_marked for each in found.roles]


def apart(found: AbilityContacts) -> list[bool]:
    return [each.is_apart for each in found.roles]


def of(found: AbilityContacts, role: str | None) -> RoleContacts:
    [row] = [each for each in found.roles if each.role == role]
    return row


def test_each_role_has_the_contacts_of_its_players_in_the_order_the_pages_name_them() -> None:
    found = beside({DAMAGE: 5, TANK: 2, HEALER: 3}, {HEALER: 3, DAMAGE: 4, TANK: 2})

    assert often(found) == [("tank", 2, 2), ("healer", 3, 3), ("damage", 5, 4)]
    assert tuple(each.role for each in found.roles) == ROLES


def everyone() -> AbilityContacts:
    """An ability that hits everyone at set moments, over three pulls of ours all lost before a
    kill's 300 s: players 0 and 1 are tanks, 2 to 5 healers, and the fourteen others deal damage.
    A damage dealer of ours dies of it, and two of the kills' tanks, one once our pulls are over."""
    lived = {**pulls(NOW, *OURS), **pulls(KILLS, 300_000, 300_000, 300_000)}
    played = {
        player: "tank" if player < 2 else "healer" if player < 6 else "damage"
        for player in range(20)
    }
    contacts = [
        found for (night, n), spent in lived.items() for found in raid_wide(night, n, spent)
    ]
    deaths = [died(3, 120_000, 7), died(1, 50_000, 0, KILLS), died(2, 200_000, 1, KILLS)]
    return read(lived, contacts, deaths, roles=cast(lived, played))


def totals(side: Sequence[Rates | None]) -> tuple[float, float]:
    """The contacts of a side's rows together, and their deaths: the deaths for a hundred
    contacts, times the contacts."""
    contacts = deaths = 0.0
    for rates in side:
        assert rates is not None and rates.contacts is not None and rates.deaths is not None
        contacts += rates.contacts
        deaths += rates.contacts * rates.deaths
    return contacts, deaths


def test_the_roles_add_up_to_the_ability_s_own_row_on_both_sides() -> None:
    found = everyone()

    assert totals([each.ours for each in found.roles]) == pytest.approx(totals([found.ours]))
    assert totals([each.kills for each in found.roles]) == pytest.approx(totals([found.kills]))
    assert all(deaths for _, deaths in (totals([found.ours]), totals([found.kills])))


def test_a_role_s_kills_are_read_at_the_moments_of_the_raid_s_pulls() -> None:
    """The damage dealers are only hit from 100 s on, where one of our three pulls still is: read
    over the kills' own five minutes, theirs would come out far above ours."""
    found = everyone()

    for each in found.roles:
        assert each.kills is not None
        assert each.ours.contacts == pytest.approx(each.kills.contacts)
        assert not each.is_marked


@pytest.mark.parametrize(
    ("ours", "is_marked"), [(25, True), (24, False)], ids=["a quarter more", "just under"]
)
def test_a_role_is_marked_from_a_quarter_more_than_the_same_role_in_the_kills(
    ours: int, is_marked: bool
) -> None:
    """The two other roles take what the kills' take, and the ability with them is not marked."""
    found = beside({TANK: 20, HEALER: 20, DAMAGE: ours}, {TANK: 20, HEALER: 20, DAMAGE: 20})

    assert marks(found) == [False, False, is_marked]
    assert (of(found, "damage").chance is not None) is is_marked
    assert not found.is_marked


@pytest.mark.parametrize(("our_pulls", "is_marked"), [(1, False), (3, True)])
def test_a_role_s_gap_that_chance_makes_is_not_marked_however_wide(
    our_pulls: int, is_marked: bool
) -> None:
    """Five times the kills' damage dealers. One pull of ours is dealt back to us once in eight;
    three, far less often. A role that is not marked does not stand apart, whatever its ratio."""
    found = beside({**EVEN, DAMAGE: 50}, EVEN, our_pulls=our_pulls, their_pulls=7)

    assert marks(found) == apart(found) == [False, False, is_marked]


@pytest.mark.parametrize(
    ("after", "is_marked"), [(EDGE_MS - 1, False), (EDGE_MS, True)],
    ids=["on that hit", "later"],
)
def test_a_role_is_read_a_second_time_on_its_own_contacts(after: int, is_marked: bool) -> None:
    """Our damage dealer takes the hit at 30 s, and the pull is lost on it or a while after; half
    the kills' take it a second before, the others once ours are gone. Our tank takes three hits
    early where the kills' takes one, which marks the tanks and the ability at both readings."""
    lost = 30_000 + after
    lived = {**pulls(NOW, *[lost] * 10), **pulls(KILLS, *[10 * MINUTE] * 10)}
    contacts = [
        *(hit(n, 30_000, DAMAGE) for n in range(1, 11)),
        *(hit(n, 29_000 if n % 2 else lost + 1_000, DAMAGE, KILLS) for n in range(1, 11)),
        *(hit(n, at, TANK) for n in range(1, 11) for at in (10_000, 11_000, 12_000)),
        *(hit(n, 10_000, TANK, KILLS) for n in range(1, 11)),
    ]

    found = read(lived, contacts, roles=cast(lived))

    assert found.is_marked
    assert marks(found) == [True, False, is_marked]


@pytest.mark.parametrize("player", [TANK, HEALER, DAMAGE])
@pytest.mark.parametrize(
    ("ours", "is_apart"), [(15, True), (14, False)], ids=["half as much again", "just under"]
)
def test_a_marked_role_stands_apart_from_half_as_much_again_as_the_others(
    player: int, ours: int, is_apart: bool
) -> None:
    """The two other roles take what the kills' take: the role's own ratio is the whole gap."""
    found = beside({**EVEN, player: ours}, EVEN)

    here = [each == PLAYED[player] for each in ROLES]
    assert marks(found) == here
    assert apart(found) == [is_there and is_apart for is_there in here]


def test_three_roles_marked_alike_stand_apart_from_nothing() -> None:
    found = beside({TANK: 30, HEALER: 30, DAMAGE: 30}, EVEN)

    assert found.is_marked
    assert marks(found) == [True, True, True]
    assert apart(found) == [False, False, False]


def test_a_role_stands_apart_on_an_ability_that_is_not_marked() -> None:
    """The tanks take nearly all of it, as the kills' do: the damage dealers' excess is lost in
    the ability's own row."""
    found = beside({TANK: 100, HEALER: 2, DAMAGE: 6}, {TANK: 100, HEALER: 2, DAMAGE: 2})

    assert not found.is_marked
    assert (marks(found), apart(found)) == ([False, False, True], [False, False, True])


def test_a_role_the_kills_never_take_a_hit_on_stands_apart_once_marked() -> None:
    found = beside({**EVEN, HEALER: 2}, {**EVEN, HEALER: 0})

    assert often(found)[1] == ("healer", 2, 0)
    assert (marks(found), apart(found)) == ([False, True, False], [False, True, False])


def test_a_role_that_takes_the_ability_alone_stands_apart_once_marked() -> None:
    """Nothing is left of the raid to set it beside, and all of the excess is its own."""
    found = beside({TANK: 15}, {TANK: 10})

    assert found.is_marked
    assert (marks(found), apart(found)) == ([True, False, False], [True, False, False])


def test_no_role_stands_apart_on_an_ability_the_kills_never_take() -> None:
    """Every role of ours is above theirs in the same way, and nothing is left to set one role's
    ratio against the others' by: naming the three would name nobody."""
    found = beside(EVEN, {})

    assert found.is_marked
    assert often(found) == [("tank", 10, 0), ("healer", 10, 0), ("damage", 10, 0)]
    assert marks(found) == [True, True, True]
    assert apart(found) == [False, False, False]


def test_a_role_hit_a_few_times_in_the_night_is_marked_all_the_same() -> None:
    """Our healer is hit once in every second pull, ten times in the night; the kills' twice.
    Nothing asks a role for a count to be marked, where its deaths for a hundred need twenty."""
    lived = {**pulls(NOW, *[10 * MINUTE] * 20), **pulls(KILLS, *[10 * MINUTE] * 20)}
    contacts = [
        *(hit(n, 1_000, HEALER) for n in range(1, 21, 2)),
        *(hit(n, 1_000, HEALER, KILLS) for n in (1, 2)),
        *(hit(n, 2_000, TANK, night) for night in (NOW, KILLS) for n in range(1, 21)),
    ]

    healers = of(read(lived, contacts, [died(1, 9_000, HEALER)], roles=cast(lived)), "healer")

    assert (healers.is_marked, healers.is_apart) == (True, True)
    assert healers.ours == Rates(contacts=0.5, deaths=None)


@pytest.mark.parametrize(
    ("count", "deaths"), [(LEAST_CONTACTS, 5), (LEAST_CONTACTS - 1, None)],
    ids=["twenty contacts", "one fewer"],
)
def test_a_role_s_deaths_for_a_hundred_need_twenty_of_its_contacts(
    count: int, deaths: float | None
) -> None:
    """One damage dealer dies of it. The ability's own row says its deaths however few."""
    found = beside({DAMAGE: count, HEALER: 30}, deaths=[died(1, 59_000, DAMAGE)], our_pulls=1)

    assert of(found, "damage").ours.deaths == deaths
    assert of(found, "healer").ours.deaths == 0
    assert found.ours.deaths == pytest.approx(100 / (count + 30))


@pytest.mark.parametrize(
    ("count", "deaths"), [(2 * LEAST_CONTACTS, 2.5), (2 * LEAST_CONTACTS - 1, None)],
    ids=["worth twenty", "worth a half less"],
)
def test_the_kills_contacts_on_a_role_are_enough_or_not_by_what_they_count_for(
    count: int, deaths: float | None
) -> None:
    """Our pulls end at 40 and 100 s, so a kill's contact at 50 s counts for a half, and so does
    the death of its damage dealer then."""
    lived = {**pulls(NOW, 40_000, 100_000), **pulls(KILLS, 60_000)}
    contacts = [hit(1, 50_000, DAMAGE, KILLS) for _ in range(count)]

    found = read(lived, contacts, [died(1, 50_000, DAMAGE, KILLS)], roles=cast(lived))

    theirs = of(found, "damage").kills
    assert theirs is not None and found.kills is not None
    assert theirs.deaths == deaths
    assert found.kills.deaths == pytest.approx(100 / count)


def test_a_player_counts_under_the_role_of_each_pull() -> None:
    """The same player deals damage in the first pull and heals in the second."""
    lived = pulls(NOW, 10 * MINUTE, 10 * MINUTE)
    contacts = [*(hit(1, at, DAMAGE) for at in range(2)), *(hit(2, at, DAMAGE) for at in range(3))]
    roles: dict[tuple[PullKey, int], str | None] = {
        ((NOW, 1), DAMAGE): "damage", ((NOW, 2), DAMAGE): "healer",
    }

    assert often(read(lived, contacts, roles=roles)) == [
        ("tank", 0, None), ("healer", 1.5, None), ("damage", 1, None)
    ]


@pytest.mark.parametrize(
    ("taken", "deaths", "last"),
    [
        ({TANK: 1}, [], ("damage", 0)),
        ({TANK: 1, STRANGER: 2}, [], (None, 2)),
        ({TANK: 1}, [died(1, 5_000, STRANGER)], (None, 0)),
    ],
    ids=["every player has a role", "one without is hit", "one without dies of it"],
)
def test_a_player_with_no_role_has_a_row_only_where_the_ability_reached_one(
    taken: Mapping[int, int], deaths: Sequence[AbilityDeath], last: tuple[str | None, float]
) -> None:
    found = beside(taken, deaths=deaths, our_pulls=1)

    assert often(found)[:3] == [("tank", 1, None), ("healer", 0, None), ("damage", 0, None)]
    assert often(found)[-1] == (*last, None)
    assert len(found.roles) == (3 if last[0] else 4)


def test_a_kill_s_contact_that_counts_for_nothing_draws_no_row_for_a_player_with_no_role() -> None:
    """The kill's player with no role is hit and dies once our one pull is over: at our moments
    the row would hold nothing on either side."""
    lived = {**pulls(NOW, MINUTE), **pulls(KILLS, 10 * MINUTE)}
    contacts = [hit(1, 1_000, TANK), hit(1, 5 * MINUTE, STRANGER, KILLS)]
    deaths = [died(1, 5 * MINUTE, STRANGER, KILLS)]

    found = read(lived, contacts, deaths, roles=cast(lived))

    assert [each.role for each in found.roles] == list(ROLES)


def test_with_no_kill_near_us_a_role_says_ours_alone_and_nothing_is_marked() -> None:
    found = beside({TANK: 2, DAMAGE: 30})

    assert often(found) == [("tank", 2, None), ("healer", 0, None), ("damage", 30, None)]
    assert [each.kills for each in found.roles] == [None, None, None]
    assert marks(found) == apart(found) == [False, False, False]


def test_a_phase_none_of_our_pulls_reached_has_no_role_to_read() -> None:
    lived = pulls(KILLS, 60_000, 60_000)

    assert read(lived, [hit(1, 1_000, TANK, KILLS)], roles=cast(lived)).roles == ()

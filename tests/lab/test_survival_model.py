# ABOUTME: The view model of a raider's survival: what each row states, and beside whom.
# ABOUTME: Deaths, what was left at them, defensives and hits, on facts small enough to check.

import pytest

from tests.lab.player_page import (
    BARRIER,
    BEFORE,
    BLOCK,
    RUPTURE,
    TONIGHT,
    VENOM,
    WAVES,
    cycle,
    facts,
    lived,
    mate,
    measured,
    other,
    ours,
    own_death,
    page_of,
    peer,
    press,
    presses_of,
    survival,
    tool,
    touches,
)
from wowperf.domain.analysis.recap import COOLDOWN, READY, UNJUDGED, UNSEEN
from wowperf.lab.contacts import Contact
from wowperf.lab.death_classes import DeathClass
from wowperf.lab.player_measures import Seat
from wowperf.lab.player_model import as_json, readings_of
from wowperf.lab.player_moves import read_moves
from wowperf.lab.readings import AmongReading
from wowperf.lab.survival import Fell
from wowperf.lab.survival_model import HitRow, SurvivalBlock

MATES = [lived(mate(actor, n)) for actor in (12, 13, 14) for n in (1, 2)]
OTHERS = [lived(other(n)) for n in range(1, 5)]
"""Four of the role in the kills, alive as long as our pulls."""


def shown(reading: AmongReading) -> tuple[str | None, str | None, str | None]:
    """Tonight's figure, the raid's median and the kills' figure."""
    return (
        reading.marks[-1].text, None if reading.raid is None else reading.raid.median,
        None if reading.kills is None else reading.kills.text,
    )


def fell(seat: Seat, at_ms: int = 50_000, ability_id: int | None = VENOM) -> Fell:
    return Fell(seat, at_ms, ability_id)


def only(block: SurvivalBlock) -> HitRow:
    [row] = block.hits
    return row


def test_deaths_are_read_for_a_hundred_pulls_beside_each_other_and_the_kills_together() -> None:
    page = page_of(
        facts([lived(ours(1)), lived(ours(2)), lived(ours(1, BEFORE))], kills=4),
        survived=survival(
            mates=MATES, role_peers=OTHERS,
            deaths=[
                # Two deaths in one pull, the raider brought back between them.
                fell(ours(1), 20_000), fell(ours(1), 60_000), fell(ours(2)),
                fell(mate(12, 1)), fell(mate(13, 1)), fell(mate(13, 2)), fell(other(1)),
            ],
        ),
    )

    block = page.survival
    # Three in two pulls; one, two and none in two for the others; one in four kills.
    assert shown(block.deaths) == ("150,0", "50,0", "25,0")
    assert [mark.text for mark in block.deaths.marks] == ["0,0", "150,0"]
    assert (block.died, block.others, block.role_peers) == (3, 3, 4)


def test_a_kill_s_death_counts_for_the_pulls_that_reached_it_whenever_we_died() -> None:
    # The raider dies at 10 s of pulls lost at 40 s and 80 s: the pulls' own ends cut the kill.
    mine = [
        lived(ours(1), p1=10_000, reach_ms=40_000), lived(ours(2), p1=10_000, reach_ms=80_000),
    ]
    page = page_of(
        facts(mine),
        survived=survival(
            role_peers=OTHERS, deaths=[fell(other(1), 60_000), fell(other(2), 90_000)]
        ),
    )

    assert shown(page.survival.deaths)[2] == "12,5"


def test_what_killed_the_raider_is_counted_by_night() -> None:
    page = page_of(
        facts([lived(ours(1)), lived(ours(2)), lived(ours(1, BEFORE))]),
        survived=survival(
            deaths=[
                fell(ours(1), ability_id=None), fell(ours(2)), fell(ours(1, BEFORE)),
                fell(mate(12), ability_id=WAVES),
            ],
        ),
    )

    assert [(row.ability, row.deaths) for row in page.survival.causes] == [
        ("Venom Bolt", (1, 1)), (None, (0, 1)),
    ]
    assert [(each.deaths, each.pulls) for each in page.survival.nights] == [(1, 1), (2, 2)]


def test_each_death_of_the_night_says_where_how_fast_and_what_was_left() -> None:
    page = page_of(
        facts([lived(ours(1)), lived(ours(2))]),
        survived=survival(
            own=[
                own_death(
                    1, 65_000, defensives=(tool(BLOCK, READY), tool(BARRIER, UNSEEN)),
                    consumables=(
                        tool("healthstone", READY, 5512), tool("health potion", COOLDOWN, 7),
                    ),
                ),
                own_death(2, ability_id=None, phase_id=None, defensives=(tool(BLOCK, COOLDOWN),)),
            ],
        ),
    )

    first, second = page.survival.listed
    assert (first.attempt, first.clock, first.phase) == (1, "1:05", "P1")
    assert first.ability == "Venom Bolt"
    assert first.link == "https://www.warcraftlogs.com/reports/tonight#fight=1"
    assert (first.death_class, first.speed and first.speed.took) == (DeathClass.UNDER_ONE, "0,8")
    # The barrier was never pressed in a pull they died in: it may not be theirs to press.
    assert (first.defensives.ready, first.defensives.untouched) == ((BLOCK,), ())
    assert first.consumables == ("healthstone",)
    assert (second.phase, second.ability, second.defensives.ready) == (None, None, ())
    assert second.defensives.is_known and second.consumables == ()


def test_a_defensive_that_is_not_judged_is_not_said_to_be_gone() -> None:
    page = page_of(
        facts([lived(ours(1))]),
        survived=survival(own=[own_death(defensives=(tool(BLOCK, UNJUDGED),))]),
    )
    assert not page.survival.listed[0].defensives.is_known


def test_a_defensive_is_read_beside_its_specialisation_and_leaves_the_table_of_spells() -> None:
    mine, peers = [lived(ours(1)), lived(ours(2))], [lived(peer(n)) for n in range(1, 5)]
    page = page_of(
        facts(mine, peers),
        cycle(casts=[
            press(ours(1), 1_000, BLOCK), press(ours(1), 60_000, BLOCK),
            press(ours(1), 5_000, RUPTURE), press(peer(1), 1_000, BLOCK),
            *(press(peer(n), 1_000, BARRIER) for n in (1, 2)),
        ]),
        survival(mates=MATES, role_peers=OTHERS),
    )

    block, barrier = page.survival.defensives
    # Two in 200 s, and one in the 400 s of the four peers.
    assert (block.spell.name, block.lasts, shown(block.rate)) == (
        BLOCK, "4 min", ("6,0", None, "1,5")
    )
    assert (block.presses, block.pressers, block.is_unpressed) == (2, 1, False)
    # Half the peers press it, and the raider never did.
    assert (barrier.spell.name, barrier.is_unpressed, barrier.pressers) == (BARRIER, True, 2)
    listed = [row.spell.name for row in (*page.cycle.spells, *page.cycle.other_spells)]
    assert listed == [RUPTURE]


def test_a_defensive_that_nearly_nobody_presses_has_no_row() -> None:
    mine, peers = [lived(ours(1)), lived(ours(1, BEFORE))], [lived(peer(n)) for n in range(1, 5)]
    page = page_of(
        facts(mine, peers),
        cycle(casts=[press(ours(1, BEFORE), 0, BLOCK), press(peer(1), 0, BARRIER)]),
    )

    assert page.survival.defensives == ()
    assert (page.cycle.spells, page.cycle.other_spells) == ((), ())


def test_a_peer_s_press_counts_at_the_moments_the_raider_was_alive() -> None:
    mine = [lived(ours(1), p1=50_000), lived(ours(2), p1=100_000)]
    peers = [lived(peer(n)) for n in range(1, 5)]
    page = page_of(
        facts(mine, peers),
        cycle(casts=[
            press(ours(1), 0, BLOCK), *(press(peer(n), 60_000, BLOCK) for n in range(1, 5)),
        ]),
    )

    # Four half presses in four times 75 s.
    assert shown(page.survival.defensives[0].rate)[2] == "4,0"


def test_a_defensive_the_peers_press_only_past_the_raider_s_time_has_no_row() -> None:
    mine, peers = [lived(ours(1), p1=50_000)], [lived(peer(n)) for n in range(1, 5)]
    page = page_of(
        facts(mine, peers), cycle(casts=[press(peer(n), 60_000, BLOCK) for n in range(1, 5)])
    )

    assert page.survival.defensives == ()


def test_a_defensive_counts_under_its_listed_id_where_that_one_is_pressed() -> None:
    # The log gives the press again, seconds later, under another id of the same name.
    page = page_of(
        facts([lived(ours(1))]),
        cycle(casts=[
            press(ours(1), 1_000, BLOCK), press(ours(1), 9_000, BLOCK)._replace(ability_id=7),
        ]),
    )

    assert page.survival.defensives[0].presses == 1


def hits(*contacts: list[Contact]) -> dict[tuple[int | None, int], list[Contact]]:
    return {(1, VENOM): [each for found in contacts for each in found]}


def test_hits_are_read_for_ten_minutes_of_the_phase_beside_both() -> None:
    page = page_of(
        facts([lived(ours(1)), lived(ours(2))], kills=4),
        survived=survival(
            mates=MATES, role_peers=OTHERS, abilities=[measured()],
            contacts=hits(
                touches(ours(1), 4), touches(mate(12), 1), touches(mate(13), 2),
                touches(mate(14, 2), 6), touches(other(1), 2),
            ),
        ),
    )

    row = only(page.survival)
    assert (row.ability, row.phase.where, row.contacts) == ("Venom Bolt", ", P1", 4)
    # Four in 200 s, two in 200 s for the median player, and two in the 400 s of the kills.
    assert shown(row.rate) == ("12,0", "6,0", "3,0")
    assert row.rate.raid is not None and row.rate.kills is not None
    assert (row.rate.raid.count, row.rate.kills.count) == (3, 4)


def test_what_hits_a_player_after_their_death_is_not_counted() -> None:
    page = page_of(
        facts([lived(ours(1), p1=60_000, reach_ms=100_000)]),
        survived=survival(
            mates=[lived(mate(actor), p1=60_000, reach_ms=100_000) for actor in (12, 13, 14)],
            abilities=[measured()],
            contacts=hits(*(
                touches(seat, 2, at_ms=59_500) for seat in (ours(1), mate(12), mate(13), mate(14))
            )),
        ),
    )

    assert shown(only(page.survival).rate)[:2] == ("10,0", "10,0")


def test_already_hurt_reads_the_pulls_of_the_night_whose_phase_counts() -> None:
    page = page_of(
        facts([lived(ours(1)), lived(ours(2), p1=5_000), lived(ours(1, BEFORE))]),
        survived=survival(
            abilities=[measured()],
            contacts=hits(
                touches(ours(1), 2, before=50.0), touches(ours(2), 3, before=50.0),
                touches(ours(1, BEFORE), 25, before=50.0),
            ),
        ),
    )

    row = only(page.survival)
    # The second pull ended five seconds into the phase, and the third is another night's.
    assert (row.contacts, row.hurt, row.known) == (2, 2, 2)


def test_a_stay_too_short_to_count_gives_a_percentage_nothing() -> None:
    page = page_of(
        facts([lived(ours(1)), lived(ours(2), p1=5_000)]),
        survived=survival(
            abilities=[measured()],
            contacts=hits(touches(ours(1), 20, before=50.0), touches(ours(2), 4)),
        ),
    )

    assert shown(only(page.survival).hurt_share)[0] == "100,0 %"


def test_a_phase_the_raider_did_not_live_long_enough_in_has_its_row_and_no_figure() -> None:
    page = page_of(
        facts([lived(ours(1))]),
        survived=survival(
            mates=[lived(mate(actor), p2=50_000) for actor in (12, 13, 14)],
            role_peers=[lived(other(n), p2=50_000) for n in range(1, 5)],
            abilities=[measured(WAVES, 2)],
            contacts={(2, WAVES): touches(mate(12), 1, phase_id=2)},
        ),
    )

    row = only(page.survival)
    assert not row.is_counted and shown(row.rate) == (None, "0,0", None)


@pytest.mark.parametrize(("count", "percent"), [(19, None), (20, "100,0 %")])
def test_already_hurt_is_a_count_of_a_count_and_a_percentage_from_twenty(
    count: int, percent: str | None
) -> None:
    page = page_of(
        facts([lived(ours(1))]),
        survived=survival(
            mates=[lived(mate(actor)) for actor in (12, 13, 14)], role_peers=OTHERS,
            abilities=[measured()],
            contacts=hits(
                touches(ours(1), count, before=50.0), touches(ours(1), 3, before=None),
                *(touches(mate(actor), 20) for actor in (12, 13)),
                touches(mate(14), 19), *(touches(other(n), 5, before=50.0) for n in (1, 2, 3)),
                touches(other(4), 5),
            ),
        ),
    )

    row = only(page.survival)
    assert (row.hurt, row.known) == (count, count)
    # Two of the three others took enough hits, one too few for a middle.
    assert shown(row.hurt_share) == (percent, None, "75,0 %")


def test_too_few_beside_leave_the_raider_alone() -> None:
    page = page_of(
        facts([lived(ours(1))], role="tank"),
        survived=survival(
            mates=[lived(mate(12))], role_peers=OTHERS[:2], abilities=[measured()],
            contacts=hits(touches(ours(1), 1)), deaths=[fell(ours(1))],
        ),
    )

    block = page.survival
    assert (block.others, block.role_peers, block.role) == (1, 2, "tank")
    for reading in (block.deaths, only(block).rate):
        assert (reading.raid, reading.kills) == (None, None)


def test_those_who_played_under_half_of_the_raider_s_pulls_are_not_beside_them() -> None:
    page = page_of(
        facts([lived(ours(n)) for n in range(1, 5)]),
        survived=survival(mates=[
            *(lived(mate(actor, n)) for actor in (12, 13) for n in (1, 2)), lived(mate(14, 1)),
        ]),
    )
    assert (page.survival.others, page.survival.deaths.raid) == (2, None)


def test_the_kills_are_cut_at_this_night_s_moments_and_not_at_an_earlier_one_s() -> None:
    """Tonight's pull ends 20 s into Stage Two, and the earlier night's 100 s into it."""
    crowd = [other(n) for n in range(1, 5)]
    page = page_of(
        facts(
            [lived(ours(1), p2=20_000), lived(ours(1, BEFORE), p2=100_000)],
            [lived(peer(n), p2=100_000) for n in range(1, 5)],
        ),
        cycle(casts=[
            press(ours(1), 0, BLOCK), *(press(peer(n), 150_000, BLOCK) for n in range(1, 5)),
        ]),
        survival(
            role_peers=[lived(seat, p2=100_000) for seat in crowd],
            deaths=[fell(seat, 150_000) for seat in crowd], abilities=[measured(phase_id=2)],
            contacts={(2, VENOM): [
                *touches(crowd[0], 1, phase_id=2, at_ms=10_000),
                # 50 s into the phase: past tonight's stay in it, and not past tonight's pull.
                *touches(crowd[1], 1, phase_id=2, at_ms=50_000),
            ]},
        ),
    )

    assert shown(page.survival.deaths)[2] == "0,0"
    assert shown(page.survival.defensives[0].rate)[2] == "0,0"
    # One in the 20 s of each of the four.
    assert shown(only(page.survival).rate)[2] == "7,5"


def test_half_of_the_pulls_is_of_this_night_s_alone() -> None:
    page = page_of(
        facts([lived(ours(1)), *(lived(ours(n, BEFORE)) for n in range(1, 4))]),
        survived=survival(mates=[lived(mate(actor)) for actor in (12, 13, 14)]),
    )
    assert page.survival.others == 3


def test_the_hits_of_an_earlier_night_are_read_too() -> None:
    page = page_of(
        facts([lived(ours(1)), lived(ours(1, BEFORE))]),
        survived=survival(
            abilities=[measured()], contacts=hits(touches(ours(1, BEFORE), 2)),
        ),
    )
    assert [mark.text for mark in only(page.survival).rate.marks] == ["12,0", "0,0"]


def test_the_survival_s_figures_are_in_the_file_each_under_its_own_key() -> None:
    page = page_of(
        facts([lived(ours(1), p2=50_000)], [lived(peer(n)) for n in range(1, 5)], kills=4),
        cycle(casts=presses_of(ours(1), 1, BLOCK)),
        survival(
            mates=MATES, role_peers=OTHERS, abilities=[measured(), measured(phase_id=2)],
            contacts=hits(touches(ours(1), 1)),
        ),
    )

    keys = [reading.key for reading in readings_of(page)]
    assert len(keys) == len(set(keys))
    assert keys[-8:-2] == [
        "player.deaths", "player.defensive.45438", "player.hits.1.900", "player.hurt.1.900",
        "player.hits.2.900", "player.hurt.2.900",
    ]
    written = as_json(page, read_moves(page).figures)
    assert '"raid": {' in written and '"kills": {' in written
    assert TONIGHT in written

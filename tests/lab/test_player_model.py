# ABOUTME: The view model of a raider's page: what each row states, and beside which peers.
# ABOUTME: Each reason there is no band, what the drawing shows, and what the measures file says.

import json

import pytest

from tests.lab.player_page import (
    BEFORE,
    BOSS,
    CLUTCH,
    INFUSION,
    LUST,
    PRIEST,
    RAWLING,
    SHOUT,
    TONIGHT,
    WARRIOR,
    buff,
    facts,
    hit,
    lived,
    ours,
    page_of,
    peer,
)
from wowperf.lab.nights import NightFacts
from wowperf.lab.player_measures import Alive, Footing
from wowperf.lab.player_model import DamageBlock, PlayerPage, as_json, readings_of
from wowperf.lab.player_moves import read_moves
from wowperf.lab.player_rows import OtherSpec
from wowperf.lab.readings import Reading


def damage(page: PlayerPage) -> DamageBlock:
    assert page.damage is not None
    return page.damage


def texts(reading: Reading) -> list[str | None]:
    return [mark.text for mark in reading.marks]


def test_a_night_s_damage_is_one_rate_over_its_pulls_beside_the_peers_middle() -> None:
    page = page_of(
        facts(
            [lived(ours(1)), lived(ours(2), p1=300_000), lived(ours(1, BEFORE))],
            [lived(peer(n), p1=300_000) for n in range(1, 6)],
            [
                hit(ours(1), 10_000_000), hit(ours(2), 6_000_000), hit(ours(1, BEFORE), 2_500_000),
                *(hit(peer(n), n * 2_000_000) for n in range(1, 6)),
            ],
        )
    )

    [row] = damage(page).phases
    assert (row.phase.name, row.pulls, row.lived) == ("P1", 2, "6:40")
    # 16 million in 400 s, and not the mean of 100 k and 20 k. The night before did its 2.5
    # million in the first second, and tonight's pulls last 200 s each on average.
    assert texts(row.rate) == ["12,5 k", "40,0 k"]
    # A peer's 300 s count for the 100 s both pulls had and half of the 200 s one had.
    assert row.rate.band is not None
    assert (row.rate.band.median, row.rate.band.count) == ("30,0 k", 5)
    assert (row.rate.band.low_half, row.rate.band.high_half) == ("20,0 k", "40,0 k")
    assert (row.rate.band.low, row.rate.band.high) == ("10,0 k", "50,0 k")


def test_a_drawing_starts_at_zero_and_ends_at_the_highest_mark_or_middle_half() -> None:
    """The fifth peer did 50 million: drawn to them, every row would be flattened."""
    page = page_of(
        facts(
            [lived(ours(1)), lived(ours(1, BEFORE))],
            [lived(peer(n)) for n in range(1, 6)],
            [
                hit(ours(1), 8_000_000), hit(ours(1, BEFORE), 2_000_000),
                *(hit(peer(n), n * 1_000_000) for n in range(1, 5)), hit(peer(5), 50_000_000),
            ],
        )
    )

    rate = damage(page).phases[0].rate
    assert [mark.left for mark in rate.marks] == [25.0, 100.0]
    assert rate.band is not None
    assert (rate.band.left, rate.band.width, rate.band.middle) == (25.0, 25.0, 37.5)


def test_damage_a_second_is_read_beside_the_peers_who_received_the_same() -> None:
    """Two peers of five had a Power Infusion, as the raider had: too few for a band. The
    shares by target keep all five."""
    page = page_of(
        facts(
            [lived(ours(1))], [lived(peer(n)) for n in range(1, 6)],
            [hit(ours(1), 100), *(hit(peer(n), 100) for n in range(1, 6))],
            [buff(ours(1), 0, 15_000), buff(peer(1), 0, 15_000), buff(peer(2), 0, 15_000)],
        )
    )

    assert page.footing is Footing.UNEVEN
    assert (page.peers.count, page.peers.read, page.peers.alike) == (5, 5, 2)
    assert damage(page).phases[0].rate.band is None
    [target] = damage(page).targets[0].rows
    assert target.rate.band is None
    assert target.share.band is not None and target.share.band.count == 5


def test_a_peer_with_a_power_infusion_is_no_model_for_a_raider_without() -> None:
    page = page_of(
        facts(
            [lived(ours(1))], [lived(peer(n)) for n in range(1, 5)],
            [hit(ours(1), 100), *(hit(peer(n), 1_000_000 * n) for n in range(1, 5))],
            [buff(peer(4), 0, 15_000)],
        )
    )

    assert page.footing is Footing.EVEN
    band = damage(page).phases[0].rate.band
    assert band is not None and (band.count, band.high) == (3, "30,0 k")
    assert page.peers.alike_label == "Mages Givre"


def test_pulls_whose_buffs_were_not_read_leave_the_situation_unknown() -> None:
    mine, peers = [lived(ours(1))], [lived(peer(n)) for n in range(1, 5)]
    page = page_of(
        facts(
            mine, peers, [hit(ours(1), 100), *(hit(each.seat, 100) for each in peers)],
            read=frozenset(each.seat for each in peers),
        )
    )

    assert page.footing is Footing.UNREAD
    assert page.situations[-1].received is None
    assert damage(page).phases[0].rate.band is None
    assert damage(page).targets[0].rows[0].share.band is not None


def test_a_peer_whose_kill_was_not_read_is_in_no_situation() -> None:
    peers = [lived(peer(n)) for n in range(1, 5)]
    read = frozenset({ours(1), peer(1), peer(2)})
    page = page_of(facts([lived(ours(1))], peers, [hit(ours(1), 100)], read=read))

    assert (page.footing, page.peers.read, page.peers.alike) == (Footing.UNEVEN, 2, 2)


@pytest.mark.parametrize(
    ("kills", "peers", "footing"), [(0, 0, Footing.NO_KILL), (50, 2, Footing.FEW)]
)
def test_with_too_few_peers_the_nights_still_stand_side_by_side(
    kills: int, peers: int, footing: Footing
) -> None:
    page = page_of(
        facts(
            [lived(ours(1)), lived(ours(1, BEFORE))], [lived(peer(n)) for n in range(peers)],
            [hit(ours(1), 5_000_000), hit(ours(1, BEFORE), 4_000_000)], kills=kills,
        )
    )

    assert page.footing is footing
    for reading in readings_of(page):
        beside = (
            (reading.band,) if isinstance(reading, Reading) else (reading.raid, reading.kills)
        )
        assert not any(beside)
    assert texts(damage(page).phases[0].rate) == ["40,0 k", "50,0 k"]


def test_a_type_of_enemy_has_its_row_where_either_side_gives_it_enough() -> None:
    """The Rawlings take 1 % of ours and 50 % of the peers'. The nameless one takes 1 % of both,
    and is in the rest."""
    page = page_of(
        facts(
            [lived(ours(1))], [lived(peer(n)) for n in range(1, 4)],
            [
                hit(ours(1), 98, BOSS), hit(ours(1), 1, RAWLING), hit(ours(1), 1, CLUTCH),
                *(hit(peer(n), 49, BOSS) for n in range(1, 4)),
                *(hit(peer(n), 50, RAWLING) for n in range(1, 4)),
                *(hit(peer(n), 1, CLUTCH) for n in range(1, 4)),
            ],
        )
    )

    [table] = damage(page).targets
    assert [
        (row.target.game_id, row.share.marks[-1].text, row.share.band and row.share.band.median)
        for row in table.rows
    ] == [(BOSS, "98,0 %", "49,0 %"), (RAWLING, "1,0 %", "50,0 %"), (None, "1,0 %", "1,0 %")]


def test_two_types_of_one_name_are_told_apart() -> None:
    rows = facts([lived(ours(1))], (), [hit(ours(1), 50, BOSS), hit(ours(1), 50, RAWLING)])
    twins = {**rows.enemies, RAWLING: rows.enemies[BOSS]}
    page = page_of(rows._replace(enemies=twins))

    assert [row.target.shares_name for row in damage(page).targets[0].rows] == [True, True]


def test_a_phase_is_drawn_where_the_raider_was_alive_in_it_ten_seconds_tonight() -> None:
    page = page_of(
        facts(
            [
                lived(ours(1), p2=9_999), lived(ours(2), p1=5_000),
                lived(ours(1, BEFORE), p2=60_000),
            ],
            (), [hit(ours(1), 100), hit(ours(1, BEFORE), 100, phase=2)],
        )
    )

    assert [(row.phase.name, row.pulls) for row in damage(page).phases] == [("P1", 1)]


def test_a_boss_that_names_no_phase_is_read_whole() -> None:
    page = page_of(
        facts([lived(ours(1))._replace(phases={None: 100_000})], (),
              [hit(ours(1), 1_000_000)._replace(phase_id=None)])
    )

    [row] = damage(page).phases
    assert row.phase.is_whole
    assert (row.rate.key, row.rate.label) == ("player.damage", "Dégâts par seconde en vie")
    assert row.rate.marks[-1].text == "10,0 k"


def test_what_others_gave_is_listed_the_deciding_ones_first_then_by_time() -> None:
    short, long = 77, 88
    page = page_of(
        facts(
            [lived(ours(1))], [lived(peer(n)) for n in range(1, 4)],
            held=[
                buff(ours(1), 0, 20_000, short), buff(ours(1), 0, 9_999, 99),
                buff(ours(1), 50_000, 90_000, SHOUT, WARRIOR),
                buff(ours(1), 0, 90_000, LUST),
                *(buff(peer(n), 0, 30_000, long, WARRIOR) for n in range(1, 4)),
            ],
            abilities={
                SHOUT: "Battle Shout", LUST: "Bloodlust", short: "Regrowth", long: "Visage",
                99: "Riptide",
            },
        )
    )

    assert [
        (row.name, row.counts, row.givers, row.is_peers_own, row.time.marks[-1].text)
        for row in page.received
    ] == [
        ("Infusion de puissance", True, (), False, "0,0 %"),
        ("Battle Shout", False, ("Guerrier Armes",), False, "40,0 %"),
        ("Visage", False, ("Guerrier Armes",), True, "0,0 %"),
        ("Regrowth", False, ("Prêtre Sacré",), False, "20,0 %"),
    ]
    assert page.raid_wide.marks[-1].text == "90,0 %"


def test_a_power_infusion_counts_for_no_more_than_it_lasts_and_twice_at_once_for_one() -> None:
    page = page_of(
        facts(
            [lived(ours(1))], (),
            held=[
                buff(ours(1), 0, 90_000),
                buff(ours(1), 5_000, 20_000, giver=("Priest", "Shadow")),
            ],
        )
    )

    [row] = page.received
    assert row.time.marks[-1].text == "20,0 %"
    assert row.givers == ("Prêtre Ombre", "Prêtre Sacré")


def test_only_the_kinds_of_giver_that_gave_most_are_named() -> None:
    kinds = [("Mage", "Fire"), ("Mage", "Arcane"), ("Druid", "Feral"), ("Rogue", "Outlaw")]
    held = [
        buff(ours(1), 20_000 * at, 20_000 * at + 10_000, SHOUT, giver)
        for at, giver in enumerate([*kinds, ("Mage", "Fire")])
    ]
    page = page_of(facts([lived(ours(1))], (), held=held))

    assert page.received[1].givers == ("Mage Feu", "Druide Farouche", "Mage Arcanes")
    assert page.received[1].more == 1


def test_each_night_says_its_own_situation() -> None:
    page = page_of(
        facts(
            [lived(ours(1)), lived(ours(1, BEFORE)), lived(ours(2, BEFORE))], (),
            held=[buff(ours(1, BEFORE), 0, 15_000)],
        )
    )

    assert [(each.night.report_code, each.received) for each in page.situations] == [
        (BEFORE, ("Infusion de puissance",)), (TONIGHT, ())
    ]


def test_what_follows_a_first_death_stops_at_the_loss_and_is_read_at_our_moments() -> None:
    """Both our pulls were lost at 100 s: a peer dead from 50 s on was dead for half of them,
    whatever the 300 s of their kill."""
    page = page_of(
        facts(
            [lived(ours(1), p1=80_000, reach_ms=100_000), lived(ours(2))],
            [lived(peer(n), p1=50_000, reach_ms=300_000) for n in range(1, 4)],
        )
    )

    assert page.after_death.marks[-1].text == "10,0 %"
    assert page.after_death.band is not None and page.after_death.band.median == "50,0 %"


def test_a_healer_has_no_damage_block() -> None:
    page = page_of(facts([lived(ours(1))], (), [hit(ours(1), 100)], role="healer"))

    assert page.is_healer and page.damage is None
    assert [reading.key for reading in readings_of(page)] == [
        "player.after_death", "player.raid_wide", f"player.received.{INFUSION}", "player.silent",
        "player.deaths", "player.silent.running", "player.silent.standing",
    ]


def test_a_night_without_the_raider_or_on_another_specialisation_has_no_column() -> None:
    nights = tuple(
        NightFacts(report_code=code, report_start_ms=86_400_000 * at)
        for at, code in enumerate(("gone", BEFORE, TONIGHT))
    )
    page = page_of(
        facts(
            [lived(ours(1))], (), nights=nights, absent=("gone",),
            other_specs=(OtherSpec(BEFORE, "Fire", 4), OtherSpec(TONIGHT, None, 1)),
        )
    )

    assert [night.report_code for night in page.nights] == [TONIGHT]
    assert [night.report_code for night in page.absent] == ["gone"]
    assert [(each.night.report_code, each.label, each.pulls) for each in page.other_specs] == [
        (BEFORE, "Mage Feu", 4),
        (TONIGHT, None, 1),
    ]


def test_the_measures_file_states_each_figure_as_the_page_writes_it() -> None:
    page = page_of(
        facts(
            [lived(ours(1))], [lived(peer(n)) for n in range(1, 4)],
            [hit(ours(1), 5_000_000), *(hit(peer(n), 4_000_000) for n in range(1, 4))],
            [buff(ours(1), 0, 15_000, giver=PRIEST)],
        )
    )

    written = json.loads(as_json(page, read_moves(page).figures))

    assert (written["player"], written["report"], written["encounter_id"]) == (
        "Emberkin", TONIGHT, 3492
    )
    assert written["footing"] == "uneven"
    assert written["nights"] == [
        {"report": TONIGHT, "label": "02/01", "received": ["Infusion de puissance"]}
    ]
    by_key = {measure["key"]: measure for measure in written["measures"]}
    assert len(by_key) == len(written["measures"]) == len(readings_of(page))
    assert all(key.startswith("player.") for key in by_key)
    assert by_key["player.damage.1"]["nights"] == ["50,0 k"]
    assert by_key["player.damage.1"]["peers"] is None
    assert by_key[f"player.share.1.{BOSS}"]["peers"] == {
        "median": "100,0 %", "low_half": "100,0 %", "high_half": "100,0 %", "low": "100,0 %",
        "high": "100,0 %", "count": 3,
    }


def test_the_givers_of_an_earlier_night_are_not_the_peers_own() -> None:
    mine = [lived(ours(1)), lived(ours(1, BEFORE))]
    held = [buff(ours(1, BEFORE), 0, 15_000)]

    alone = page_of(facts(mine, held=held)).received[0]
    beside = page_of(
        facts(mine, [lived(peer(1))], held=[*held, buff(peer(1), 0, 15_000, giver=WARRIOR)])
    ).received[0]

    assert (alone.givers, alone.is_peers_own) == ((), False)
    assert (beside.givers, beside.is_peers_own) == (("Guerrier Armes",), True)


def test_a_figure_outside_the_named_phases_says_so() -> None:
    whole = page_of(facts([Alive(ours(1), 100_000, 100_000, {None: 100_000})]))
    parted = page_of(
        facts([Alive(ours(1), 300_000, 300_000, {None: 100_000, 1: 100_000, 9: 100_000})])
    )

    assert [row.rate.label for row in damage(whole).phases] == ["Dégâts par seconde en vie"]
    assert [row.rate.label for row in damage(parted).phases] == [
        "Dégâts par seconde en vie, P1", "Dégâts par seconde en vie, phase inconnue",
        "Dégâts par seconde en vie, hors phase",
    ]


def test_an_enemy_hit_on_an_earlier_night_alone_is_in_the_rest() -> None:
    page = page_of(
        facts(
            [lived(ours(1)), lived(ours(1, BEFORE))],
            dealt=[
                hit(ours(1), 100), hit(ours(1, BEFORE), 50),
                hit(ours(1, BEFORE), 50, target=RAWLING),
            ],
        )
    )

    [table] = damage(page).targets
    assert [(row.target.game_id, texts(row.share)) for row in table.rows] == [
        (BOSS, ["50,0 %", "100,0 %"]), (None, ["50,0 %", "0,0 %"])
    ]

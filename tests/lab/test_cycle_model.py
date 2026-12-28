# ABOUTME: The view model of a raider's cycle: which spells have a row, and what each row states.
# ABOUTME: Presses, cooldowns, silences and upkeep, on nights and peers small enough to check.

from typing import Any

import pytest

from tests.lab.player_page import (
    BEFORE,
    BLOCK,
    BOSS,
    CLUTCH,
    GARROTE,
    KINGSBANE,
    POISON,
    RAWLING,
    RUPTURE,
    SHIV,
    add,
    cycle,
    facts,
    hit_whole,
    kept,
    lived,
    on,
    ours,
    page_of,
    peer,
    press,
    presses_of,
    stage_one,
)
from wowperf.lab.cycle import Row, Visit
from wowperf.lab.cycle_model import CycleBlock, UpkeepGroup
from wowperf.lab.cycle_rows import CycleRows
from wowperf.lab.player_measures import Alive, Seat
from wowperf.lab.player_model import readings_of
from wowperf.lab.player_rows import Enemy
from wowperf.lab.readings import Reading

MINE, PEERS = [lived(ours(1))], [lived(peer(n)) for n in range(1, 5)]
"""One pull of ours of 100 s, and four peers alive as long."""
SEATS: list[Seat] = [each.seat for each in (*MINE, *PEERS)]


def played(rows: CycleRows, mine: list[Alive] = MINE, peers: list[Alive] = PEERS,
           **changes: Any) -> CycleBlock:
    return page_of(facts(mine, peers, **changes), rows).cycle


def figure(reading: Reading) -> tuple[str | None, str | None]:
    return reading.marks[-1].text, None if reading.band is None else reading.band.median


def up(groups: tuple[UpkeepGroup, ...]) -> list[tuple[str, str | None, str, str | None]]:
    """Each row as (spell, enemy, where, tonight's figure)."""
    return [
        (group.spell.name, row.target.name, "" if row.phase is None else row.phase.where,
         row.time.marks[-1].text)
        for group in groups for row in group.rows
    ]


def test_a_spell_is_counted_by_the_minute_alive_beside_every_peer() -> None:
    """A 100 s pull and one of 200 s: 10 presses in 300 s are 2 a minute. So are the 5 the night
    before opened with, over pulls of 150 s."""
    mine = [lived(ours(1)), lived(ours(2), p1=200_000), lived(ours(1, BEFORE))]
    block = played(
        cycle(casts=[
            *presses_of(ours(1), 4), *presses_of(ours(2), 6), *presses_of(ours(1, BEFORE), 5),
            *(row for n in range(1, 5) for row in presses_of(peer(n), 5 * n)),
        ]),
        mine,
    )

    [row] = block.spells
    assert (row.spell.name, row.is_unpressed) == (RUPTURE, False)
    assert row.spell.icon is not None and row.spell.icon.endswith("/art.jpg")
    assert [mark.text for mark in row.rate.marks] == ["2,0", "2,0"]
    # A peer's 100 s all count: both our pulls lasted at least that.
    assert row.rate.band is not None
    assert (row.rate.band.low, row.rate.band.median, row.rate.band.high) == ("3,0", "7,5", "12,0")


def test_a_peer_s_press_counts_for_the_share_of_our_pulls_still_there() -> None:
    mine = [lived(ours(1), p1=50_000), lived(ours(2), p1=100_000)]
    casts = [press(peer(n), at) for n in range(1, 5) for at in (10_000, 60_000)]
    block = played(cycle(casts=[press(ours(1), 0), *casts]), mine)

    # One and a half press in the 75 s that count.
    [row] = block.spells
    assert row.rate.band is not None and row.rate.band.median == "1,2"


@pytest.mark.parametrize(("casters", "listed"), [(1, False), (2, True)])
def test_a_spell_the_raider_never_pressed_has_a_row_where_half_the_peers_did(
    casters: int, listed: bool
) -> None:
    block = played(cycle(casts=[
        row for n in range(1, casters + 1) for row in presses_of(peer(n), 8)
    ]))

    assert [(row.spell.name, row.is_unpressed) for row in (*block.spells, *block.other_spells)] == (
        [(RUPTURE, True)] if listed else []
    )


def test_what_was_pressed_on_an_earlier_night_or_once_we_were_gone_has_no_row() -> None:
    mine = [lived(ours(1)), lived(ours(1, BEFORE))]
    peers = [lived(peer(n), p1=300_000) for n in range(1, 5)]
    late = [press(each.seat, 100_001, GARROTE) for each in peers]

    block = played(cycle(casts=[*presses_of(ours(1, BEFORE), 9), *late]), mine, peers)

    assert (block.spells, block.other_spells) == ((), ())


def test_the_spells_pressed_less_than_once_a_minute_are_kept_apart_the_rest_most_first() -> None:
    block = played(cycle(casts=[
        *presses_of(ours(1), 2), *presses_of(ours(1), 5, GARROTE), press(ours(1), 0, POISON),
    ]), [lived(ours(1), p1=120_000)])

    assert [row.spell.name for row in block.spells] == [GARROTE, RUPTURE]
    assert [row.spell.name for row in block.other_spells] == [POISON]


def test_a_cooldown_is_read_against_what_the_pull_allowed_and_leaves_the_spells() -> None:
    """130 s allow three presses of a cooldown of 60 s: one of three, beside three of three."""
    mine = [lived(ours(1), p1=130_000), lived(ours(1, BEFORE), p1=130_000)]
    peers = [lived(peer(n), p1=130_000) for n in range(1, 5)]
    block = played(cycle(casts=[
        press(ours(1), 20_000, KINGSBANE),
        *(press(each.seat, at, KINGSBANE) for each in peers[:3] for at in (5_000, 65_000, 125_000)),
        # Another specialisation's cooldown is a spell like any other here.
        press(ours(1), 0, GARROTE),
    ]), mine, peers)

    [row] = block.cooldowns
    assert (row.spell.name, row.lasts) == (KINGSBANE, "1 min")
    assert [mark.text for mark in row.used.marks] == ["0,0 %", "33,3 %"]
    assert [mark.text for mark in row.first.marks] == [None, "0:20"]
    # The fourth peer never pressed it: they may not have it, and are no measure of it.
    assert row.used.band is not None and row.first.band is not None
    assert (row.used.band.median, row.used.band.count) == ("100,0 %", 3)
    assert (row.first.band.median, row.first.band.count) == ("0:05", 3)
    assert [each.spell.name for each in (*block.spells, *block.other_spells)] == [GARROTE]


def test_a_cooldown_pressed_before_the_pull_counts_as_pressed_at_its_start() -> None:
    """130 s allow three presses: ours are the one before the pull and the one at 70 s. The
    peers press at 5 s, their effect on from there."""
    mine = [lived(ours(1), p1=130_000)]
    peers = [lived(peer(n), p1=130_000) for n in range(1, 5)]
    block = played(cycle(
        casts=[
            press(ours(1), 70_000, KINGSBANE),
            *(press(each.seat, 5_000, KINGSBANE) for each in peers),
        ],
        kept=[
            kept(ours(1), 0, 14_000, KINGSBANE),
            *(kept(each.seat, 5_000, 19_000, KINGSBANE) for each in peers),
        ],
    ), mine, peers)

    [row] = block.cooldowns
    assert figure(row.used) == ("66,7 %", "33,3 %")
    assert figure(row.first) == ("0:00", "0:05")


def test_a_cooldown_pressed_before_the_pull_alone_is_no_cooldown_left_unpressed() -> None:
    block = played(cycle(kept=[kept(ours(1), 0, 14_000, KINGSBANE)]))

    assert [(row.spell.name, row.is_unpressed) for row in block.cooldowns] == [(KINGSBANE, False)]


def test_an_effect_that_comes_during_the_pull_is_no_press_of_its_cooldown() -> None:
    """A talent can give a cooldown's effect: only one on since before the pull hides a press."""
    block = played(cycle(kept=[kept(ours(1), 30_000, 44_000, KINGSBANE)]))

    assert block.cooldowns == ()


@pytest.mark.parametrize("seen_on", [ours(1), peer(1)])
@pytest.mark.parametrize(("until", "used", "first"), [
    (6_000, "50,0 %", "0:50"), (6_001, "100,0 %", "0:00"),
])
def test_an_effect_that_also_comes_unpressed_is_a_press_before_the_pull_only_if_it_lasts_longer(
    seen_on: Seat, until: int, used: str, first: str
) -> None:
    """A talent gives the raider or a peer the effect for 6 s, with no press: one on as a pull
    starts and gone within that may have come the same way."""
    block = played(cycle(
        casts=[press(seat, 50_000, KINGSBANE) for seat in SEATS],
        kept=[
            *(kept(seat, 0, until, KINGSBANE) for seat in SEATS),
            *(kept(seat, 50_000, 64_000, KINGSBANE) for seat in SEATS),
            kept(seen_on, 30_000, 36_000, KINGSBANE),
        ],
    ))

    [row] = block.cooldowns
    assert figure(row.used) == (used, used)
    assert figure(row.first) == (first, first)


def test_a_spell_that_is_no_cooldown_is_not_counted_from_its_effect() -> None:
    """A long buff put on in town is on at every pull, and says nothing of a press."""
    block = played(cycle(kept=[kept(ours(1), 0, 90_000)]))

    assert (block.spells, block.other_spells, block.cooldowns) == ((), (), ())


def test_a_cooldown_no_one_presses_has_no_row() -> None:
    assert played(cycle(casts=presses_of(ours(1), 3))).cooldowns == ()


def test_time_without_a_cast_is_read_from_every_sign_of_life() -> None:
    """Nothing from 0 to 30 s, and from 34 s to the end; the start of a cast at 32 s breaks the
    rest. The peers stop at 90 s."""
    casts = [
        press(ours(1), 30_000), Row(ours(1), 32_000, RUPTURE, False, 1943),
        press(ours(1), 34_000),
        *(press(peer(n), 1_000 * at) for n in range(1, 5) for at in range(0, 91, 3)),
    ]

    assert figure(played(cycle(casts=casts)).silent) == ("96,0 %", "10,0 %")


def test_upkeep_on_a_boss_is_read_by_phase_and_on_an_add_over_its_copies_lives() -> None:
    mine = [lived(ours(1), p1=100_000, p2=50_000)]
    peers = [lived(peer(n), p1=100_000, p2=50_000) for n in range(1, 5)]
    seats = [each.seat for each in (*mine, *peers)]
    visits = {
        (seat[0], seat[1]): [Visit(1, 0, 100_000, 0), Visit(2, 100_000, 150_000, 0)]
        for seat in seats
    }
    block = played(
        cycle(
            casts=presses_of(ours(1), 3), visits=visits, hit=hit_whole(seats),
            on_enemies=[
                on(ours(1), 20_000, 110_000),
                *(on(seat, 0, 60_000) for seat in seats[1:]),
                on(ours(1), 0, 10_000, target=RAWLING, instance=1),
                on(ours(1), 5_000, 30_000, target=RAWLING, instance=1),
            ],
            lives=[add(ours(1), 1, 0, 20_000), add(ours(1), 2, 0, 20_000)],
        ),
        mine, peers,
    )

    assert up(block.dots) == [
        (RUPTURE, "Ula'tek", ", P1", "80,0 %"),
        (RUPTURE, "Blightscale Rawling", "", "50,0 %"),
        (RUPTURE, "Ula'tek", ", P2", "20,0 %"),
    ]
    assert block.not_read == ()
    first = block.dots[0].rows[0].time
    assert first.band is not None and first.band.median == "60,0 %"
    assert first.label == "Part du temps avec Rupture sur Ula'tek, P1"


def test_a_boss_is_read_while_the_raid_hits_it() -> None:
    """The tail comes at 40 s and leaves at 80 s, and the log never says that the debuff did.
    Hit for nine seconds of Stage Two, it is not read there."""
    mine = [lived(ours(1), p1=100_000, p2=50_000)]
    visits = {(ours(1)[0], 1): [Visit(1, 0, 100_000, 0), Visit(2, 100_000, 150_000, 0)]}
    block = played(
        cycle(
            casts=presses_of(ours(1), 3), visits=visits,
            hit={((ours(1)[0], 1), BOSS): [(40_000, 80_000), (100_000, 109_000)]},
            on_enemies=[on(ours(1), 30_000, 50_000), on(ours(1), 70_000, 150_000)],
        ),
        mine,
    )

    assert up(block.dots) == [(RUPTURE, "Ula'tek", ", P1", "50,0 %")]


def test_an_enemy_the_raider_did_not_meet_tonight_has_no_row() -> None:
    """The peers met the boss and the add at our moments, and we neither."""
    block = played(cycle(
        casts=presses_of(ours(1), 3), visits=stage_one(SEATS), hit=hit_whole(SEATS[1:]),
        on_enemies=[
            band for each in PEERS for band in (
                on(each.seat, 0, 90_000), on(each.seat, 0, 9_000, target=RAWLING, instance=1)
            )
        ],
        lives=[add(each.seat, 1, 0, 9_000) for each in PEERS],
    ))

    assert block.dots == ()


def test_a_peer_s_upkeep_counts_at_our_moments_only() -> None:
    """Our pull ends at 100 s: a peer's debuff up from 50 s to 300 s is up half the time."""
    peers = [lived(peer(n), p1=300_000) for n in range(1, 5)]
    seats = [ours(1), *(each.seat for each in peers)]
    block = played(
        cycle(
            casts=presses_of(ours(1), 3), visits=stage_one(seats),
            hit=hit_whole(seats),
            on_enemies=[on(ours(1), 0, 100_000), *(on(e.seat, 50_000, 300_000) for e in peers)],
            kept=[kept(ours(1), 0, 100_000), *(kept(e.seat, 75_000, 300_000) for e in peers)],
        ),
        MINE, peers,
    )

    assert figure(block.dots[0].rows[0].time) == ("100,0 %", "50,0 %")
    assert figure(block.own[0].time) == ("100,0 %", "25,0 %")


def test_what_bears_the_name_of_a_spell_pressed_stands_apart_from_the_procs() -> None:
    block = played(cycle(
        casts=presses_of(ours(1), 3), visits=stage_one(SEATS), hit=hit_whole(SEATS),
        on_enemies=[on(ours(1), 0, 50_000), on(ours(1), 0, 90_000, POISON)],
        kept=[kept(ours(1), 0, 50_000), kept(ours(1), 0, 90_000, POISON)],
    ))

    assert [group.spell.name for group in block.dots] == [RUPTURE]
    assert [group.spell.name for group in block.other_dots] == [POISON]
    assert [row.spell.name for row in block.own] == [RUPTURE]
    assert [row.spell.name for row in block.other_own] == [POISON]


def test_a_defensive_leaves_the_table_of_spells_and_not_what_it_keeps_up() -> None:
    block = played(cycle(
        casts=presses_of(ours(1), 1, BLOCK), visits=stage_one(SEATS), hit=hit_whole(SEATS),
        on_enemies=[on(ours(1), 0, 50_000, BLOCK)], kept=[kept(ours(1), 0, 50_000, BLOCK)],
    ))

    assert (block.spells, block.other_spells) == ((), ())
    assert [row.spell.name for row in block.own] == [BLOCK] and block.other_own == ()
    assert [group.spell.name for group in block.dots] == [BLOCK] and block.other_dots == ()


@pytest.mark.parametrize(("up_ms", "rows"), [(9_900, 0), (10_000, 1)])
def test_an_upkeep_has_its_row_from_a_tenth_of_the_time(up_ms: int, rows: int) -> None:
    block = played(cycle(
        casts=presses_of(ours(1), 3), visits=stage_one(SEATS), hit=hit_whole(SEATS),
        on_enemies=[on(ours(1), 0, up_ms)], kept=[kept(ours(1), 0, up_ms)],
    ))

    assert (len(block.dots), len(block.own)) == (rows, rows)


def test_a_type_whose_deaths_the_log_does_not_give_is_left_out_and_named() -> None:
    block = played(cycle(
        casts=presses_of(ours(1), 3),
        on_enemies=[on(ours(1), 0, 20_000, target=RAWLING, instance=1),
                    on(ours(1), 0, 20_000, target=CLUTCH)],
        lives=[add(ours(1), 1, 0, None), add(ours(1), 2, 0, None), add(ours(1), 3, 0, 9_000)],
    ))

    assert block.dots == ()
    assert block.not_read == ("Blightscale Rawling",)


def test_a_boss_that_names_no_phase_is_read_whole() -> None:
    def whole(seat: Seat) -> Alive:
        return lived(seat)._replace(phases={None: 100_000})

    block = played(
        cycle(casts=presses_of(ours(1), 3), on_enemies=[on(ours(1), 0, 40_000)],
              hit=hit_whole(SEATS)),
        [whole(ours(1))], [whole(each.seat) for each in PEERS],
    )

    assert up(block.dots) == [(RUPTURE, "Ula'tek", "", "40,0 %")]


def test_a_pull_whose_bands_were_not_read_says_nothing_of_upkeep() -> None:
    """The second pull was not read: it is not one where the debuff was never up."""
    mine = [lived(ours(1)), lived(ours(2))]
    rows = cycle(
        casts=presses_of(ours(1), 3), visits=stage_one([*SEATS, ours(2)]),
        hit=hit_whole([*SEATS, ours(2)]),
        on_enemies=[on(ours(1), 0, 40_000)], kept=[kept(ours(1), 0, 40_000)],
    )

    part = played(rows, mine, read=frozenset({ours(1), peer(1), peer(2)}))
    none = played(rows, mine, read=frozenset(SEATS[1:]))

    assert figure(part.dots[0].rows[0].time) == ("40,0 %", None)
    assert figure(part.own[0].time) == ("40,0 %", None)
    assert (none.dots, none.own) == ((), ())


def test_the_cycle_s_readings_are_in_the_page_s_and_each_has_its_own_key() -> None:
    page = page_of(facts(MINE, PEERS), cycle(
        casts=[*presses_of(ours(1), 3), press(ours(1), 0, KINGSBANE)],
        visits=stage_one(SEATS), hit=hit_whole(SEATS),
        on_enemies=[on(ours(1), 0, 50_000), on(ours(1), 0, 90_000, POISON)],
        kept=[kept(ours(1), 0, 50_000), kept(ours(1), 0, 90_000, POISON)],
    ))

    keys = [reading.key for reading in readings_of(page)]
    assert len(keys) == len(set(keys))
    assert {
        "player.casts.1943", "player.cooldown.385627", "player.first.385627", "player.silent",
        f"player.on.{BOSS}.1.1943", f"player.on.{BOSS}.1.2818", "player.own.1943",
        "player.own.2818",
    } <= set(keys)


def test_a_peer_is_cut_at_our_pulls_of_that_night_alone() -> None:
    """The night before ended at 10 s: it says nothing of the moments the page compares."""
    mine = [lived(ours(1)), lived(ours(1, BEFORE), p1=10_000)]
    casts = [press(peer(n), at) for n in range(1, 5) for at in (5_000, 50_000)]

    [row] = played(cycle(casts=[press(ours(1), 0), *casts]), mine).spells

    assert row.rate.band is not None and row.rate.band.median == "1,2"


def test_a_peer_on_a_boss_is_cut_at_our_moments_of_that_phase() -> None:
    """We saw 20 s and 50 s of Stage Two. A peer's debuff up for its first 20 s is up 20 s of the
    35 that count, and not of the 50 that a cut over the whole pull would leave."""
    mine = [lived(ours(1), p1=100_000, p2=20_000), lived(ours(2), p1=100_000, p2=50_000)]
    peers = [lived(peer(n), p1=100_000, p2=50_000) for n in range(1, 5)]
    seats = [each.seat for each in (*mine, *peers)]
    block = played(
        cycle(
            casts=presses_of(ours(1), 3), hit=hit_whole(seats),
            visits={
                (seat[0], seat[1]): [Visit(1, 0, 100_000, 0), Visit(2, 100_000, 150_000, 0)]
                for seat in seats
            },
            on_enemies=[
                on(ours(2), 100_000, 150_000),
                *(on(each.seat, 100_000, 120_000) for each in peers),
            ],
        ),
        mine, peers,
    )

    [row] = block.dots[0].rows
    assert row.phase is not None and row.phase.where == ", P2"
    assert row.time.band is not None and row.time.band.median == "57,1 %"


def test_a_peer_on_an_add_is_cut_at_our_moments() -> None:
    """The add lives 100 s, and half our pulls end at 50 s: 25 s of the 75 that count."""
    mine = [lived(ours(1), p1=50_000), lived(ours(2))]
    block = played(cycle(
        casts=presses_of(ours(1), 3),
        on_enemies=[
            on(each.seat, 50_000, 100_000, target=RAWLING, instance=1) for each in PEERS
        ],
        lives=[add(seat, 1, 0, 100_000) for seat in (*SEATS, ours(2))],
    ), mine)

    [row] = block.dots[0].rows
    assert row.time.band is not None and row.time.band.median == "33,3 %"


def test_each_of_our_pulls_is_read_over_its_own_adds() -> None:
    """20 s of 20, then none of 80 s."""
    block = played(cycle(
        casts=presses_of(ours(1), 3),
        on_enemies=[on(ours(1), 0, 20_000, target=RAWLING, instance=1)],
        lives=[add(ours(1), 1, 0, 20_000), add(ours(2), 1, 0, 80_000)],
    ), [lived(ours(1)), lived(ours(2))])

    assert up(block.dots) == [(RUPTURE, "Blightscale Rawling", "", "20,0 %")]


def test_what_no_phase_covers_is_no_phase_of_the_upkeep() -> None:
    mine = [lived(ours(1))._replace(phases={1: 80_000, None: 20_000})]
    block = played(cycle(
        casts=presses_of(ours(1), 3), visits=stage_one(SEATS, 80_000), hit=hit_whole(SEATS),
        on_enemies=[on(ours(1), 0, 100_000)],
    ), mine)

    assert up(block.dots) == [(RUPTURE, "Ula'tek", ", P1", "100,0 %")]


def test_the_pulses_of_a_cooldown_and_the_echoes_of_a_spell_are_no_presses() -> None:
    casts = [
        press(ours(1), 0, KINGSBANE),
        *(Row(ours(1), at, KINGSBANE, True, 394095) for at in (0, 5_000, 10_000)),
        *(press(ours(1), 20_000 * n) for n in range(5)),
        *(Row(ours(1), 20_000 * n + 700, RUPTURE, True, 9) for n in range(5)),
    ]

    block = played(cycle(casts=casts))

    # One press of the two that 100 s allow.
    assert figure(block.cooldowns[0].used) == ("50,0 %", None)
    assert figure(block.spells[0].rate)[0] == "3,0"


def test_a_cooldown_s_charges_are_allowed_from_the_start() -> None:
    """100 s allow three presses of two charges that take 60 s each."""
    [row] = played(cycle(casts=[press(ours(1), 0, SHIV)])).cooldowns

    assert figure(row.used)[0] == "33,3 %"


def test_a_peer_s_first_press_once_our_pulls_were_over_is_no_measure() -> None:
    peers = [lived(peer(n), p1=300_000) for n in range(1, 5)]
    [row] = played(cycle(casts=[
        press(ours(1), 0, KINGSBANE), *(press(each.seat, 150_000, KINGSBANE) for each in peers),
    ]), MINE, peers).cooldowns

    assert row.first.band is None


def test_a_buff_from_before_the_pull_is_not_read_as_missing() -> None:
    """Put on before the second pull and never touched, it leaves no band there. The aura table
    has it, so the pull says nothing; the third pull has it nowhere, and there it was missing."""
    mine = [lived(ours(n)) for n in (1, 2, 3)]
    block = played(cycle(
        casts=presses_of(ours(1), 3), kept=[kept(ours(1), 0, 100_000)],
        carried=frozenset({(ours(2), RUPTURE)}),
    ), mine, read=frozenset({ours(1), ours(2), ours(3)}))

    assert figure(block.own[0].time) == ("50,0 %", None)


def test_a_peer_never_seen_with_a_buff_is_no_measure_of_it() -> None:
    """The kills have no aura table: nothing tells a peer without the buff from one who had it
    from before the pull to its end."""
    rows = [kept(ours(1), 0, 50_000), *(kept(peer(n), 0, 80_000) for n in (1, 2, 3))]

    [row] = played(cycle(casts=presses_of(ours(1), 3), kept=rows)).own

    assert row.time.band is not None
    assert (row.time.band.median, row.time.band.count) == ("80,0 %", 3)


@pytest.mark.parametrize(("holders", "listed"), [(3, False), (4, True)])
def test_a_buff_the_raider_never_had_has_a_row_where_half_the_peers_had_it(
    holders: int, listed: bool
) -> None:
    peers = [lived(peer(n)) for n in range(1, 9)]
    block = played(cycle(
        casts=presses_of(ours(1), 3),
        kept=[kept(peer(n), 0, 80_000) for n in range(1, holders + 1)],
    ), MINE, peers)

    assert [figure(row.time) for row in block.own] == ([("0,0 %", "80,0 %")] if listed else [])


@pytest.mark.parametrize(("peers", "listed"), [(2, [RUPTURE]), (3, [GARROTE, RUPTURE])])
def test_too_few_peers_add_no_spell(peers: int, listed: list[str]) -> None:
    """Below three there is no figure to say how often they press it."""
    block = played(cycle(casts=[
        *presses_of(ours(1), 3),
        *(row for n in range(1, 4) for row in presses_of(peer(n), 20, GARROTE)),
    ]), MINE, PEERS[:peers])

    assert [row.spell.name for row in (*block.spells, *block.other_spells)] == listed


def test_an_enemy_the_log_does_not_name_is_said_to_have_no_name() -> None:
    block = played(cycle(
        casts=presses_of(ours(1), 3), lives=[add(ours(1), 1, 0, 9_000)],
        on_enemies=[on(ours(1), 0, 9_000, target=RAWLING, instance=1)],
        enemies={RAWLING: Enemy(None, False)},
    ))

    assert block.dots[0].rows[0].time.label == "Part du temps avec Rupture sur PNJ sans nom"

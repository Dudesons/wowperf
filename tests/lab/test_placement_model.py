# ABOUTME: The block on how a raider moves: the silence cut in two, and the runs of their own.
# ABOUTME: From facts written by hand; no database, and nobody of the raid named.

from collections.abc import Sequence
from typing import Any

import pytest

from tests.lab.player_page import (
    BEFORE,
    BOSS,
    CLUTCH,
    RAWLING,
    TONIGHT,
    cycle,
    facts,
    hit,
    lived,
    ours,
    page_of,
    peer,
    placement,
    press,
    run,
    track,
)
from wowperf.lab.cycle import Row
from wowperf.lab.placement import Moment, Moves, Run, Swing
from wowperf.lab.placement_model import (
    BossMark,
    LeapRow,
    Named,
    PlacementBlock,
    RunFooting,
    RunMap,
    Spot,
    build_placement,
)
from wowperf.lab.placement_rows import PlacementRows, Seen, Step, Strike
from wowperf.lab.player_measures import Seat
from wowperf.lab.player_model import played_nights as nights_of
from wowperf.lab.player_rows import Enemy, PlayerRows
from wowperf.lab.readings import Reading

Place = tuple[float, float]


def casting(seat: Seat, silent_until: int = 40) -> list[Row]:
    """A press a second for 100 s, but between the tenth and `silent_until`."""
    return [
        press(seat, 1_000 * at) for at in range(101) if at <= 10 or at >= silent_until
    ]


def moving(seat: Seat, known_until: int = 30) -> list[Step]:
    """Still for ten seconds, then 5 yards a second for ten, then still. The log gives no place
    from `known_until` to the fortieth second."""
    places = [(5.0 * min(max(at - 9, 0), 10), 0.0) for at in range(101)]
    return [
        step if at != 40 else step._replace(yards=None)
        for at, step in enumerate(track(seat, places)) if at < known_until or at >= 40
    ]


def block(
    rows: PlayerRows, placed: PlacementRows, casts: Sequence[Row] = ()
) -> PlacementBlock:
    return page_of(rows, cycle(casts=casts), placed=placed).placement


def split(known_until: int, *seats: Seat, peers: Sequence[Seat] = ()) -> PlacementBlock:
    """Each seat's play alike, the raider's night of tonight known up to `known_until`."""
    return block(
        facts([lived(seat) for seat in seats], [lived(seat) for seat in peers]),
        placement(steps={
            seat: moving(seat, known_until if seat[0] == TONIGHT else 30)
            for seat in (*seats, *peers)
        }),
        [cast for seat in (*seats, *peers) for cast in casting(seat)],
    )


def texts(reading: Reading) -> list[str | None]:
    return [mark.text for mark in reading.marks]


def test_the_silence_is_cut_in_running_and_standing_and_the_rest_has_no_place() -> None:
    page = page_of(
        facts([lived(ours(1))]), cycle(casts=casting(ours(1))),
        placed=placement(steps={ours(1): moving(ours(1))}),
    )

    assert texts(page.cycle.silent) == ["30,0 %"]
    assert texts(page.placement.running) == ["10,0 %"]
    assert texts(page.placement.standing) == ["10,0 %"]
    # A third of the silence has no place, and a third is not too much.
    assert (page.placement.is_split, page.placement.unplaced) == (True, "33,3 %")


def test_a_night_whose_silence_mostly_has_no_place_is_not_cut() -> None:
    found = split(29, ours(1, BEFORE), ours(1))

    assert (found.is_split, found.unplaced) == (False, "36,7 %")
    # The earlier night is read at tonight's moments, and tonight says nothing of them.
    assert texts(found.running) == texts(found.standing) == [None, None]


def test_an_earlier_night_that_is_not_cut_leaves_tonight_s_as_it_is() -> None:
    rows = facts([lived(ours(1, BEFORE)), lived(ours(1))])
    steps = {ours(1, BEFORE): moving(ours(1), 20), ours(1): moving(ours(1))}

    found = block(
        rows, placement(steps=steps), [*casting(ours(1, BEFORE)), *casting(ours(1))]
    )

    assert texts(found.running) == [None, "10,0 %"]


def test_a_peer_whose_silence_mostly_has_no_place_is_left_out_of_the_band() -> None:
    peers = [peer(n) for n in range(4)]
    steps = {seat: moving(seat) for seat in (ours(1), *peers[1:])}

    found = block(
        facts([lived(ours(1))], [lived(seat) for seat in peers]), placement(steps=steps),
        [cast for seat in (ours(1), *peers) for cast in casting(seat)],
    )

    assert found.running.band is not None
    assert (found.running.band.count, found.running.band.median) == (3, "10,0 %")


def test_a_peer_counts_at_the_moments_the_raider_was_alive() -> None:
    """The raider's pulls end at 15 s and at 100 s: half of them are there for the peers' last
    five seconds of running, and for what they live past the first one's end."""
    peers = [peer(n) for n in range(3)]
    found = block(
        facts(
            [lived(ours(1), p1=15_000), lived(ours(2))], [lived(seat) for seat in peers]
        ),
        placement(steps={seat: moving(seat) for seat in peers}),
        [cast for seat in peers for cast in casting(seat)],
    )

    assert found.running.band is not None
    # 5 s whole and 5 s for half, out of 15 s whole and 85 s for half.
    assert found.running.band.median == "13,0 %"


def test_with_no_silence_both_halves_are_nought() -> None:
    found = block(
        facts([lived(ours(1))]), placement(), casting(ours(1), silent_until=11)
    )

    assert texts(found.running) == texts(found.standing) == ["0,0 %"]
    assert found.is_split and found.unplaced is None


CROWD = [peer(n) for n in range(10)]
MINE = [ours(n) for n in range(1, 7)]
OLD = [ours(n, BEFORE) for n in range(1, 6)]


def night(
    yards: float = 30, old: Sequence[Seat] = OLD, crowd: Sequence[Seat] = CROWD,
    mine: Sequence[Seat] = MINE, **placed: object,
) -> PlacementBlock:
    """The raider moves so many yards in the second window of Stage One on every pull, and each
    peer from 0 to 9."""
    return block(
        facts([lived(seat) for seat in (*old, *mine)], [lived(seat) for seat in crowd]),
        placement(**{
            "runs": [
                *(run(seat, yards, 1) for seat in (*old, *mine)),
                *(run(seat, at, 1) for at, seat in enumerate(crowd)),
            ],
            **placed,
        }),
        [cast for seat in (*old, *mine) for cast in casting(seat)],
    )


def test_a_moment_says_when_how_far_and_beside_whom() -> None:
    others = [[Moment(1, 0, 1)], [Moment(1, 2, 2)], [Moment(2, 1, 1)], []]
    # A teammate who leaps then does not run.
    leaper = Moves([], [Moment(1, 1, 1)])
    [row] = night(others=[*(Moves(runs, []) for runs in others), leaper]).moments

    assert (row.clock, row.seconds, row.phase.name) == ("0:05", 5, "P1")
    assert row.yards == ("30", "30")
    # 4.5 yards in the middle, and nine in ten under 8.1.
    assert (row.peers_middle, row.peers_most, row.peers_count) == ("4", "8", 10)
    assert row.mates == 1
    # The raider casts all the way through it. The peers' casts are nowhere in the log.
    assert (row.silent, row.peers_silent) == ("0,0", "5,0")


def test_the_silence_of_a_moment_is_the_part_of_it_that_falls_inside() -> None:
    seats = [*MINE, *CROWD]
    found = block(
        facts([lived(seat) for seat in MINE], [lived(seat) for seat in CROWD]),
        placement(runs=[
            each for window in (1, 2) for each in (
                *(run(seat, 30, window) for seat in MINE),
                *(run(seat, 0, window) for seat in CROWD),
            )
        ]),
        [cast for seat in seats for cast in casting(seat, 13 if seat in CROWD else 14)],
    )

    [row] = found.moments
    # From the tenth second to the fourteenth. The peers' gap of three seconds is no silence.
    assert (row.seconds, row.silent, row.peers_silent) == (10, "4,0", "0,0")
    assert row.yards == ("60",)


def test_a_moment_s_clock_is_the_middle_of_when_it_came() -> None:
    late = [run(seat, 30, 1)._replace(at_ms=5_000 + 2_000 * at) for at, seat in enumerate(MINE)]
    [row] = block(
        facts([lived(seat) for seat in MINE], [lived(seat) for seat in CROWD]),
        placement(runs=[*late, *(run(seat, 0, 1) for seat in CROWD)]),
    ).moments

    # From 0:05 to 0:15 by two seconds.
    assert row.clock == "0:10"


def test_a_boss_that_names_no_phase_has_moments_of_the_whole_fight() -> None:
    rows = facts([lived(seat) for seat in MINE], [lived(seat) for seat in CROWD])
    runs = [
        *(run(seat, 30, 1, None) for seat in MINE), *(run(seat, 0, 1, None) for seat in CROWD)
    ]

    placed = build_placement(rows, placement(runs=runs), cycle(), nights_of(rows), {})

    assert placed.moments[0].phase.is_whole


def test_an_earlier_night_with_too_few_pulls_has_no_yards() -> None:
    [row] = night(old=OLD[:4]).moments

    assert row.yards == (None, "30")


@pytest.mark.parametrize(
    ("changes", "footing", "moments"),
    [
        ({}, RunFooting.READ, 1),
        ({"yards": 5}, RunFooting.READ, 0),
        ({"crowd": CROWD[:9]}, RunFooting.FEW_PEERS, 0),
        ({"crowd": ()}, RunFooting.NO_KILL, 0),
        ({"mine": MINE[:5]}, RunFooting.FEW_PULLS, 0),
        ({"runs": []}, RunFooting.UNTOLD, 0),
    ],
)
def test_the_block_says_whether_it_can_look_for_moments(
    changes: dict[str, object], footing: RunFooting, moments: int
) -> None:
    found = night(**changes)  # type: ignore[arg-type]

    assert (found.footing, len(found.moments)) == (footing, moments)


def places(way: Sequence[Place], ends: Sequence[Place]) -> dict[Seat, list[Step]]:
    """The raider's way over the second window, and where each peer stands as it ends."""
    still = [way[0]] * 5
    return {
        **{seat: track(seat, [*still, *way]) for seat in MINE},
        **{seat: track(seat, [(0.0, 0.0)] * 9 + [end])
           for seat, end in zip(CROWD, ends, strict=False)},
    }


def test_the_map_draws_the_usual_way_and_the_peers_at_one_scale_with_y_up() -> None:
    way = [(0.0, 0.0), (10.0, 0.0), (20.0, 0.0), (20.0, 10.0), (20.0, 20.0)]
    steps = places(way, [(0.0, 30.0)])
    # One pull gone astray does not move the usual way.
    steps[MINE[0]] = track(MINE[0], [(500.0, 500.0)] * 10)

    [row] = night(old=(), steps=steps).moments

    assert row.map is not None
    # Twenty yards across and thirty along, with two yards around them.
    assert (row.map.width, row.map.height) == (24, 34)
    assert row.map.way[0] == Spot(left=2, top=32) and row.map.way[-1] == Spot(left=22, top=12)
    # The second before the moment, and its five.
    assert [(spot.left, spot.top) for spot in row.map.way[:3]] == [(2, 32), (2, 32), (12, 32)]
    assert len(row.map.way) == 6
    assert row.map.peers == (Spot(left=2, top=2),)
    assert row.map.scale == pytest.approx(100 * 10 / 24, abs=0.1)


def test_a_way_of_one_place_has_a_frame_wide_enough_for_the_bar() -> None:
    steps = {seat: track(seat, [(3.0, 4.0)] * 5) for seat in MINE}

    [row] = night(old=(), steps=steps).moments

    assert row.map is not None
    assert (row.map.width, row.map.height, row.map.way) == (24, 24, (Spot(left=12, top=12),))


def test_the_way_is_that_of_the_seconds_that_start_in_the_moment_and_the_one_before() -> None:
    """A moment that opens at 5.4 s is made of the seconds from 6 to 10. A peer the log last
    places two seconds before its end is drawn there, and one three seconds before is not."""
    steps = {seat: track(seat, [(10.0 * at, 0.0) for at in range(12)]) for seat in MINE}
    for seat, last in ((CROWD[0], 8), (CROWD[1], 7)):
        steps[seat] = track(seat, [(10.0 * at, 0.0) for at in range(last + 1)])
    runs = [
        each._replace(at_ms=5_400) for each in (
            *(run(seat, 50, 1) for seat in MINE), *(run(seat, 0, 1) for seat in CROWD)
        )
    ]

    [row] = night(old=(), runs=runs, steps=steps).moments

    assert row.map is not None
    # From 50 yards to 100, two yards inside the frame.
    assert [spot.left for spot in row.map.way] == [2, 12, 22, 32, 42, 52]
    assert [spot.left for spot in row.map.peers] == [32]


def test_a_moment_the_log_hardly_places_has_no_map() -> None:
    steps = {seat: track(seat, [(3.0, 4.0)] * 6) for seat in MINE[:2]}

    [row] = night(old=(), steps=steps).moments

    assert row.map is None


def thrown(
    leaps: Sequence[Seat] = (*OLD, *MINE), crowd: Sequence[Seat] = (), **placed: object
) -> PlacementBlock:
    """The raider moves by 28 yards in the seventh second of the pull on each of `leaps`, and
    two peers of ten or `crowd`. Nobody runs."""
    everyone = [*OLD, *MINE, *CROWD]
    runs = [
        run(seat, 5, 1, fastest=28 if seat in (*leaps, *(crowd or CROWD[:2])) else 6)
        ._replace(fastest_at=7)
        for seat in everyone
    ]
    return block(
        facts([lived(seat) for seat in (*OLD, *MINE)], [lived(seat) for seat in CROWD]),
        placement(**{"runs": runs, **placed}),
        [cast for seat in everyone for cast in casting(seat)],
    )


def one_leap(**placed: object) -> LeapRow:
    [row] = thrown(**placed).leaps  # type: ignore[arg-type]
    return row


def test_a_leap_says_on_how_many_pulls_beside_the_peers_and_how_far() -> None:
    teammates = [Moves([], [Moment(1, 1, 1)]), Moves([Moment(1, 1, 1)], [])]
    found = thrown(leaps=[*OLD[:2], *MINE[:5]], others=teammates)

    [row] = found.leaps
    assert (row.clock, row.phase.name) == ("0:07", "P1")
    assert (row.leaps, row.peers_leaps, row.yards) == (("2 sur 5", "5 sur 6"), "2 sur 10", "28")
    # A teammate who runs then does not leap.
    assert row.mates == 1
    assert found.moments == ()


def test_a_leap_most_peers_make_is_no_row() -> None:
    assert thrown(crowd=CROWD[:3]).leaps == ()


def pulls_at(*moments: int, seats: Sequence[Seat] = MINE) -> list[tuple[tuple[str, int], int]]:
    return [((seat[0], seat[1]), at_ms) for seat in seats for at_ms in moments]


def test_a_leap_says_what_is_cast_and_what_hits_the_raider_at_that_second() -> None:
    row = one_leap(
        casts={"Mephitic Thrash": Seen(801, pulls_at(5_000)), "Later": Seen(802, pulls_at(10_000)),
               "Rarely": Seen(803, pulls_at(6_000, seats=MINE[:2]))},
        hits={"Mephitic Thrash": Seen(801, pulls_at(5_000)), "Early": Seen(804, pulls_at(4_999)),
              "Last": Seen(806, pulls_at(7_999)), "Late": Seen(805, pulls_at(8_000))},
    )

    assert row.around.cast == (Named(name="Mephitic Thrash", ability_id=801),)
    # From two seconds before the seventh, for a throw takes a moment, to its end.
    assert [hit.name for hit in row.hits] == ["Mephitic Thrash", "Last"]


@pytest.mark.parametrize("role", ["tank", "damage"])
def test_before_and_after_a_leap_count_from_its_second(role: str) -> None:
    """The window goes from 5 s to 10 s and the leap is in the seventh second, two seconds into
    it. The phase opened a minute into the pull."""
    late = 60_000
    seats = [*MINE, *CROWD]
    runs = [
        run(seat, 5, 1, fastest=28 if seat in MINE else 0)._replace(
            at_ms=late + 5_000, fastest_at=67
        )
        for seat in seats
    ]
    when = ((6_999, RAWLING), (7_000, CLUTCH), (8_000, BOSS), (17_999, BOSS), (18_000, RAWLING),
            (18_001, RAWLING), (18_002, RAWLING))
    [row] = block(
        facts(
            [lived(seat, p1=200_000) for seat in MINE],
            [lived(seat, p1=200_000) for seat in CROWD], role=role,
            dealt=[hit(seat, 10, enemy, at_ms=at) for seat in MINE for at, enemy in when],
        ),
        placement(
            runs=runs, enemies=ENEMIES,
            swings=swings(*((late + at, enemy) for at, enemy in when)),
        ),
    ).leaps

    assert row.around.before is not None and row.around.after is not None
    assert (row.around.before.game_id, row.around.after.game_id) == (RAWLING, BOSS)


def test_what_hits_the_raider_is_read_on_the_pulls_where_they_leap() -> None:
    [row] = thrown(
        leaps=MINE[:4], hits={"Thrash": Seen(801, pulls_at(7_000, seats=MINE[:2]))}
    ).leaps

    assert row.hits == (Named(name="Thrash", ability_id=801),)


def test_what_is_cast_at_a_leap_is_read_on_every_pull_that_lived_the_moment() -> None:
    [row] = thrown(
        leaps=MINE[:4], casts={"Two of six": Seen(801, pulls_at(7_000, seats=MINE[:2])),
                               "Three of six": Seen(802, pulls_at(7_000, seats=MINE[3:]))},
    ).leaps

    assert row.around.cast == (Named(name="Three of six", ability_id=802),)


def fought(role: str | None, **given: Any) -> tuple[str | None, str | None]:
    """Whom the raider fights before and after a run in the third window, fifteen seconds in."""
    seats = [*MINE, *CROWD]
    dealt, placed = given.pop("dealt", ()), given
    found = block(
        facts(
            [lived(seat) for seat in MINE], [lived(seat) for seat in CROWD], dealt=dealt,
            role=role,
        ),
        placement(runs=[run(seat, 30 if seat in MINE else 0, 3) for seat in seats], **placed),
    )
    [row] = found.moments
    assert found.is_tank == (role == "tank")
    return tuple(  # type: ignore[return-value]
        None if target is None else target.name for target in (row.around.before, row.around.after)
    )


def swings(*struck: tuple[int, int], seats: Sequence[Seat] = MINE) -> dict[Seat, list[Swing]]:
    return {
        seat: [Swing(at_ms, enemy, enemy == BOSS) for at_ms, enemy in struck] for seat in seats
    }


ENEMIES = {BOSS: Enemy("Ula'tek", True), RAWLING: Enemy("Blightscale Rawling", False)}


def test_a_tank_fights_who_strikes_them_before_and_after() -> None:
    struck = swings((4_999, BOSS), (5_000, RAWLING), (14_999, RAWLING), (15_000, CLUTCH),
                    (20_000, BOSS), (30_000, RAWLING), (30_001, RAWLING))

    assert fought("tank", swings=struck, enemies=ENEMIES) == ("Blightscale Rawling", "Ula'tek")


def test_the_others_fight_whom_they_strike_most_and_a_healer_nobody() -> None:
    dealt = [
        each for seat in MINE for each in (
            hit(seat, 900, RAWLING, at_ms=5_000), hit(seat, 500, BOSS, at_ms=14_999),
            hit(seat, 9_999, BOSS, at_ms=4_999), hit(seat, 9_999, BOSS, phase=2, at_ms=6_000),
            hit(seat, 10, BOSS, at_ms=29_999), hit(seat, 9_999, RAWLING, at_ms=30_000),
        )
    ]

    assert fought("damage", dealt=dealt) == ("Blightscale Rawling", "Ula'tek")
    assert fought("healer", dealt=dealt) == (None, None)


def test_pulls_that_do_not_agree_name_nobody() -> None:
    struck = swings((14_000, BOSS), seats=MINE[:2]) | swings((14_000, RAWLING), seats=MINE[2:4])

    assert fought("tank", swings=struck, enemies=ENEMIES) == (None, None)
    half = swings((14_000, BOSS), (21_000, BOSS), seats=MINE[:3])
    assert fought("tank", swings=half, enemies=ENEMIES) == ("Ula'tek", "Ula'tek")


def test_a_tank_s_run_is_set_beside_the_tanks_the_same_enemy_strikes() -> None:
    """Ten peers who stand still on the boss, and ten on the tail who run as the raider does."""
    both = [peer(n) for n in range(20)]
    rows = facts([lived(seat) for seat in MINE], [lived(seat) for seat in both], role="tank")
    runs = [
        *(run(seat, 30, 1, held=BOSS) for seat in MINE),
        *(run(seat, 0 if at < 10 else 30, 1, held=BOSS if at < 10 else RAWLING)
          for at, seat in enumerate(both)),
    ]

    [row] = block(rows, placement(runs=runs)).moments
    assert (row.peers_middle, row.peers_count) == ("0", 10)


def strikes(
    seats: Sequence[Seat], *struck: tuple[int, int, float, float]
) -> dict[tuple[str, int], list[Strike]]:
    return {(seat[0], seat[1]): [Strike(*each) for each in struck] for seat in seats}


STILL = [(0.0, 0.0)] * 10


def drawn(**placed: object) -> RunMap:
    [row] = night(old=(), **placed).moments  # type: ignore[arg-type]
    assert row.map is not None
    return row.map


def test_the_map_marks_where_each_boss_strikes_nearest_the_moment() -> None:
    """From 5 s to 10 s. The latest hit in it counts, then the nearest, up to ten seconds."""
    steps = {seat: track(seat, STILL) for seat in MINE}
    here = drawn(
        steps=steps, enemies=ENEMIES,
        strikes=strikes(MINE, (BOSS, 4_000, 90, 0), (BOSS, 6_000, 50, 0), (BOSS, 9_000, 20, 0),
                        (RAWLING, 20_001, 0, 90)),
    )
    near_by = drawn(
        steps=steps, enemies=ENEMIES,
        strikes=strikes(MINE, (BOSS, 2_000, 90, 0), (BOSS, 4_000, 20, 0), (BOSS, 12_000, 90, 0)),
    )

    # Two yards of margin on each side of twenty.
    mark = BossMark(name="Ula'tek", left=round(100 * 22 / 24, 1), top=50)
    assert here.bosses == near_by.bosses == (mark,)
    assert (here.pulls, here.of_pulls) == (6, 6)


def test_the_map_is_drawn_on_the_pulls_whose_boss_stands_on_the_common_side() -> None:
    """Two pulls and one kill take the boss to the other side of the room. One pull and a kill
    say nothing of where it is, and stay."""
    steps = {
        **{seat: track(seat, [(1.0, 0.0)] * 10) for seat in MINE[:4]},
        **{seat: track(seat, [(-60.0, 0.0)] * 10) for seat in MINE[4:]},
        **{seat: track(seat, [(2.0 + at, 0.0)] * 10) for at, seat in enumerate(CROWD[:3])},
    }
    found = drawn(steps=steps, enemies=ENEMIES, strikes={
        **strikes(MINE[:3], (BOSS, 6_000, 10, 0)), **strikes(MINE[4:], (BOSS, 6_000, -50, 0)),
        **strikes(CROWD[:1], (BOSS, 6_000, 20, 0)), **strikes(CROWD[1:2], (BOSS, 6_000, -50, 0)),
    })

    assert (found.pulls, found.of_pulls) == (4, 6)
    assert len(found.bosses) == 1
    assert len(found.peers) == 2
    # The raider's place and the frame's: from one yard to ten, in 24.
    assert {spot.left for spot in found.way} == {7.5}
    assert [spot.left for spot in found.peers] == [8.5, 10.5]


def test_a_leap_is_told_on_the_way_and_the_dots_grow_with_the_map() -> None:
    way = [(0.0, 0.0), (13.0, 0.0), (27.0, 0.0), (28.0, 0.0), (29.0, 0.0)]
    small = drawn(steps=places(way, []))
    wide = drawn(steps=places([*way[:4], (500.0, 0.0)], []))

    assert [spot.by_leap for spot in small.way] == [False, False, False, True, False, False]
    assert [end.by_leap for _, end in small.steps] == [False, False, True, False, False]
    assert small.dot == 0.6 and wide.dot == pytest.approx(504 / 70, abs=0.01)


def test_two_places_with_a_second_missing_between_them_are_no_leap() -> None:
    way = [(7.0 * at, 0.0) for at in range(5)]
    steps = {
        seat: [step for step in track(seat, [(0.0, 0.0)] * 5 + way) if step.second != 7]
        for seat in MINE
    }

    found = drawn(steps=steps)

    assert len(found.way) == 5
    assert not any(spot.by_leap for spot in found.way)


def test_leaps_that_go_different_ways_are_still_drawn_as_one() -> None:
    """Their middle moves by six yards."""
    ends = dict(zip(MINE[:4], (20.0, 20.0, -20.0, -8.0), strict=True))
    found = thrown(leaps=MINE[:4], steps={
        seat: track(seat, [(0.0 if at < 7 else x, 0.0) for at in range(12)])
        for seat, x in ends.items()
    }).leaps[0].map

    assert found is not None
    assert [(spot.left, spot.by_leap) for spot in found.way] == [
        (9, False), (9, False), (15, True), (15, False), (15, False)
    ]


def test_a_leap_is_drawn_around_its_own_second_on_the_pulls_that_have_it() -> None:
    """It comes in the first second of the moment on a pull, the next on two and the third on
    one; two pulls have none, and stand elsewhere. The moment goes from 5 s to 10 s."""
    seconds = dict(zip(MINE[:4], (5, 6, 6, 7), strict=True))
    steps = {
        seat: track(seat, [(0.0 if at < second else 28.0, 0.0) for at in range(12)])
        for seat, second in seconds.items()
    } | {seat: track(seat, [(0.0, 90.0)] * 12) for seat in MINE[4:]}
    # The way ends at 8 s by the middle of the pulls. This peer is read there, and walks on.
    steps[CROWD[0]] = track(CROWD[0], [(float(at), 0.0) for at in range(12)])
    runs = [
        *(run(seat, 5, 1, fastest=28 if seat in seconds else 0)
          ._replace(fastest_at=seconds.get(seat, 6)) for seat in MINE),
        *(run(seat, 0, 1) for seat in CROWD),
    ]

    [row] = block(
        facts([lived(seat) for seat in MINE], [lived(seat) for seat in CROWD]),
        placement(runs=runs, steps=steps),
    ).leaps

    assert row.map is not None
    assert [(spot.left, spot.by_leap) for spot in row.map.way] == [
        (2, False), (2, False), (30, True), (30, False), (30, False)
    ]
    assert (row.map.pulls, row.map.of_pulls) == (4, 4)
    assert [spot.left for spot in row.map.peers] == [10]


def test_a_peer_far_from_the_way_and_the_bosses_is_counted_and_not_drawn() -> None:
    way = [(0.0, 0.0)] * 5
    found = drawn(
        steps=places(way, [(50.0, 0.0), (50.1, 0.0), (0.0, -20.1), (0.0, -20.0)]),
        strikes=strikes(MINE, (BOSS, 6_000, 30, 0)), enemies=ENEMIES,
    )

    # Twenty yards around what is drawn from nought to thirty.
    assert (len(found.peers), found.far) == (2, 2)
    assert found.width == 54


def test_the_maps_come_in_the_fight_s_order_and_a_leap_in_a_run_shares_its_map() -> None:
    seats = [*MINE, *CROWD]

    def window(at: int, yards: float, fastest: float) -> list[Run]:
        return [
            run(seat, yards if seat in MINE else 0, at, fastest=fastest if seat in MINE else 0)
            for seat in seats
        ]

    found = block(
        facts([lived(seat) for seat in MINE], [lived(seat) for seat in CROWD]),
        placement(
            runs=[*window(1, 30, 0), *window(3, 5, 20), *window(5, 30, 20)],
            steps={seat: track(seat, [(0.0, 0.0)] * 40) for seat in MINE},
        ),
    )

    assert [row.clock for row in found.moments] == ["0:05", "0:25"]
    assert [row.clock for row in found.leaps] == ["0:16", "0:26"]
    assert [row.clock for row in found.drawn] == ["0:05", "0:16", "0:25"]

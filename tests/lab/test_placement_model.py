# ABOUTME: The block on how a raider moves: the silence cut in two, and the runs of their own.
# ABOUTME: From facts written by hand; no database, and nobody of the raid named.

from collections.abc import Sequence

import pytest

from tests.lab.player_page import (
    BEFORE,
    TONIGHT,
    cycle,
    facts,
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
from wowperf.lab.placement import Moment
from wowperf.lab.placement_model import PlacementBlock, RunFooting, Spot
from wowperf.lab.placement_rows import PlacementRows, Step
from wowperf.lab.player_measures import Seat
from wowperf.lab.player_rows import PlayerRows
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
        placement(
            runs=[
                *(run(seat, yards, 1) for seat in (*old, *mine)),
                *(run(seat, at, 1) for at, seat in enumerate(crowd)),
            ],
            **placed,
        ),
        [cast for seat in (*old, *mine) for cast in casting(seat)],
    )


def test_a_moment_says_when_how_far_and_beside_whom() -> None:
    [row] = night(others=[[Moment(1, 0, 1)], [Moment(1, 2, 2)], [Moment(2, 1, 1)], []]).moments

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
    assert len(row.map.way) == 5
    assert row.map.peers == (Spot(left=2, top=2),)
    assert row.map.scale == pytest.approx(100 * 10 / 24, abs=0.1)


def test_a_way_of_one_place_has_a_frame_wide_enough_for_the_bar() -> None:
    steps = {seat: track(seat, [(3.0, 4.0)] * 6) for seat in MINE}

    [row] = night(old=(), steps=steps).moments

    assert row.map is not None
    assert (row.map.width, row.map.height, row.map.way) == (24, 24, (Spot(left=12, top=12),))


def test_a_moment_the_log_hardly_places_has_no_map() -> None:
    steps = {seat: track(seat, [(3.0, 4.0)] * 6) for seat in MINE[:2]}

    [row] = night(old=(), steps=steps).moments

    assert row.map is None

# ABOUTME: Unit tests for each add's life in one pull: its arrival, its death, its wave, its state.
# ABOUTME: Each of the three sightings, a missing instance, the three states, and the wave gap W.

from typing import Any

import pytest

from wowperf.lab.adds import WAVE_GAP_MS, AddLife, AddState, add_lives, add_types, waves

START, END = 1_000_000, 1_300_000
RAWLING, WRETCH, BOSS, OTHER_RAWLING, BOSS_NAMED = 701, 702, 703, 704, 706
RAWLINGS, WRETCHES = 900_001, 900_002

ACTORS: list[dict[str, Any]] = [
    # The log's Environment as 17 December's actors carry it, measured 2026-12-20.
    {"id": -1, "gameID": 0, "name": "Environment", "type": "NPC", "subType": "NPC"},
    {"id": 11, "gameID": 1001, "name": "Emberkin", "type": "Player", "subType": "Mage"},
    {"id": 13, "gameID": 416, "name": "Imp", "type": "Pet", "subType": "Pet", "petOwner": 11},
    {"id": RAWLING, "gameID": RAWLINGS, "name": "Blightscale Rawling", "type": "NPC",
     "subType": "NPC"},
    {"id": OTHER_RAWLING, "gameID": RAWLINGS, "name": "Blightscale Rawling", "type": "NPC",
     "subType": "NPC"},
    {"id": WRETCH, "gameID": WRETCHES, "name": "Blightscale Wretch", "type": "NPC",
     "subType": "NPC"},
    # An NPC with no game id is no creature of the game either.
    {"id": 705, "gameID": 0, "name": "Unnamed", "type": "NPC", "subType": "NPC"},
    {"id": BOSS, "gameID": 257758, "name": "Ula'tek", "type": "NPC", "subType": "Boss"},
    # An NPC bearing the boss's name, with an id and a game id of its own (design section 13).
    {"id": BOSS_NAMED, "gameID": 900_706, "name": "Ula'tek", "type": "NPC", "subType": "NPC"},
]


def event(at_ms: int, **fields: Any) -> dict[str, Any]:
    """A row of the log at `at_ms` into the pull, report-relative as the log gives it."""
    return {"timestamp": START + at_ms, **fields}


def hit(target: int, at_ms: int, instance: int | None = None) -> dict[str, Any]:
    """A hit we deal an NPC; the log leaves the instance out on its first copy."""
    row = event(at_ms, type="damage", sourceID=11, targetID=target)
    return row if instance is None else {**row, "targetInstance": instance}


def cast(source: int, at_ms: int, instance: int | None = None) -> dict[str, Any]:
    row = event(at_ms, type="cast", sourceID=source, targetID=11)
    return row if instance is None else {**row, "sourceInstance": instance}


def struck(source: int, at_ms: int, instance: int | None = None) -> dict[str, Any]:
    """A hit an NPC deals us."""
    row = event(at_ms, type="damage", sourceID=source, targetID=11)
    return row if instance is None else {**row, "sourceInstance": instance}


def death(target: int, at_ms: int, instance: int | None = None) -> dict[str, Any]:
    row = event(at_ms, type="death", sourceID=-1, targetID=target, killerID=11)
    return row if instance is None else {**row, "targetInstance": instance}


def lives(
    done: list[dict[str, Any]] | None = None,
    casts: list[dict[str, Any]] | None = None,
    taken: list[dict[str, Any]] | None = None,
    deaths: list[dict[str, Any]] | None = None,
    cut_ms: int = END,
) -> tuple[AddLife, ...]:
    return add_lives(
        ACTORS, done or [], casts or [], taken or [], deaths or [], START, END, cut_ms
    )


def life(
    instance: int,
    arrival_ms: int,
    death_ms: int | None = None,
    wave: int = 1,
    state: AddState = AddState.ALIVE,
    actor_id: int = RAWLING,
    game_id: int = RAWLINGS,
) -> AddLife:
    return AddLife(
        actor_id=actor_id, game_id=game_id, instance=instance, arrival_ms=arrival_ms,
        death_ms=death_ms, wave=wave, state=state,
    )


@pytest.mark.parametrize(
    ("done", "casts", "taken"),
    [
        ([hit(RAWLING, 40_000)], [], []),
        ([], [cast(RAWLING, 40_000)], []),
        ([], [], [struck(RAWLING, 40_000)]),
    ],
    ids=["a hit we deal it", "a cast it makes", "a hit it deals us"],
)
def test_each_of_the_three_sightings_alone_gives_the_arrival(
    done: list[dict[str, Any]], casts: list[dict[str, Any]], taken: list[dict[str, Any]]
) -> None:
    assert lives(done=done, casts=casts, taken=taken) == (life(0, 40_000),)


@pytest.mark.parametrize(
    ("done_at", "cast_at", "taken_at"),
    [(40_000, 47_100, 50_000), (47_100, 40_000, 50_000), (50_000, 47_100, 40_000)],
    ids=["our hit first", "its cast first", "its hit first"],
)
def test_the_arrival_is_the_earliest_of_the_three(
    done_at: int, cast_at: int, taken_at: int
) -> None:
    found = lives(
        done=[hit(RAWLING, done_at)],
        casts=[cast(RAWLING, cast_at)],
        taken=[struck(RAWLING, taken_at)],
    )

    assert found == (life(0, 40_000),)


def test_a_missing_instance_is_the_first_copy_and_another_instance_another_add() -> None:
    found = lives(
        done=[hit(RAWLING, 40_000), hit(RAWLING, 41_000, instance=2)],
        casts=[cast(RAWLING, 39_000, instance=0)],
    )

    assert found == (life(0, 39_000), life(2, 41_000))


def test_each_state_is_read_at_the_loss() -> None:
    """Lost at 100 s: killed before it, alive at it, arrived after it; a death at the very
    moment of the loss is a kill before it, and an arrival then is there for it."""
    found = lives(
        done=[
            hit(RAWLING, 30_000, 1), hit(RAWLING, 60_000, 2), hit(RAWLING, 70_000, 3),
            hit(RAWLING, 100_000, 4), hit(RAWLING, 120_000, 5),
        ],
        deaths=[
            death(RAWLING, 50_000, 1), death(RAWLING, 150_000, 2),
            death(RAWLING, 100_000, 3),
        ],
        cut_ms=START + 100_000,
    )

    assert [(add.instance, add.death_ms, add.state) for add in found] == [
        (1, 50_000, AddState.KILLED),
        (2, 150_000, AddState.ALIVE),
        (3, 100_000, AddState.KILLED),
        (4, None, AddState.ALIVE),
        (5, None, AddState.AFTER_LOSS),
    ]


def test_on_a_kill_or_a_reset_the_state_is_read_at_the_pull_s_end() -> None:
    found = lives(done=[hit(RAWLING, 280_000)], cut_ms=END)

    assert found == (life(0, 280_000),)


def test_a_boss_an_npc_bearing_its_name_a_player_a_pet_and_the_environment_are_no_adds() -> None:
    found = lives(
        done=[hit(BOSS, 10_000), hit(BOSS_NAMED, 10_000), hit(11, 10_000), hit(13, 10_000)],
        casts=[cast(BOSS, 11_000), cast(BOSS_NAMED, 11_000), cast(13, 11_000)],
        taken=[struck(-1, 12_000), struck(BOSS_NAMED, 12_000), struck(11, 12_000)],
        deaths=[death(BOSS, 200_000), death(BOSS_NAMED, 210_000)],
    )

    assert found == ()
    assert add_types(ACTORS) == {RAWLING: RAWLINGS, OTHER_RAWLING: RAWLINGS, WRETCH: WRETCHES}


def test_only_a_boss_s_whole_name_as_written_leaves_an_npc_out() -> None:
    near = [
        # The boss's name inside a longer one, or in another case: adds.
        {"id": 707, "gameID": 900_707, "name": "Ula'tek's Brood", "type": "NPC",
         "subType": "NPC"},
        {"id": 708, "gameID": 900_708, "name": "ULA'TEK", "type": "NPC", "subType": "NPC"},
        # A boss of another name leaves out no NPC whose name no boss bears.
        {"id": 709, "gameID": 900_709, "name": "Gore Rattle", "type": "NPC", "subType": "Boss"},
    ]

    assert add_types([*ACTORS, *near]) == {
        RAWLING: RAWLINGS, OTHER_RAWLING: RAWLINGS, WRETCH: WRETCHES,
        707: 900_707, 708: 900_708,
    }


def test_the_death_is_the_copy_s_first() -> None:
    found = lives(
        done=[hit(RAWLING, 40_000)],
        # A row of another type in the stream is no death.
        deaths=[
            {**death(RAWLING, 45_000), "type": "damage"},
            death(RAWLING, 58_000),
            death(RAWLING, 52_000),
            death(RAWLING, 60_000),
        ],
    )

    assert found == (life(0, 40_000, 52_000, state=AddState.KILLED),)


def test_an_add_the_log_shows_only_dying_is_not_shown() -> None:
    """Design section 5.2: an add with no hit, no cast and no hit on us is invisible, and
    the page's method says so; a death row alone does not make it an add of the pull."""
    found = lives(done=[hit(RAWLING, 40_000)], deaths=[death(WRETCH, 90_000)])

    assert found == (life(0, 40_000),)


def test_a_row_outside_the_pull_s_window_belongs_to_no_pull() -> None:
    found = lives(
        casts=[cast(RAWLING, -500)],
        done=[
            hit(RAWLING, 40_000),
            hit(WRETCH, END - START),
            hit(WRETCH, END - START + 1, 1),
        ],
        deaths=[death(RAWLING, END - START + 1)],
    )

    # The window's end is in it, a millisecond after is not, for a sighting and for a death.
    assert found == (life(0, 40_000), life(0, END - START, actor_id=WRETCH, game_id=WRETCHES))


def test_a_gap_of_exactly_w_stays_in_the_wave_and_one_just_above_opens_the_next() -> None:
    assert WAVE_GAP_MS == 14_000
    assert waves([0, WAVE_GAP_MS]) == [1, 1]
    assert waves([0, WAVE_GAP_MS + 1]) == [1, 2]


def test_a_single_arrival_is_the_first_wave() -> None:
    assert waves([123_456]) == [1]
    assert waves([]) == []


def test_each_wave_is_counted_from_the_previous_arrival_not_from_the_wave_s_first() -> None:
    """Five arrivals 9 s apart span 36 s and stay one wave: a wave ends at a hollow."""
    assert waves([0, 9_000, 18_000, 27_000, 36_000, 60_000]) == [1, 1, 1, 1, 1, 2]


def test_two_types_in_one_pull_count_their_waves_apart() -> None:
    found = lives(
        done=[
            hit(RAWLING, 40_000, 1), hit(RAWLING, 42_000, 2), hit(RAWLING, 134_000, 3),
            hit(WRETCH, 70_000), hit(WRETCH, 150_000, 1),
        ],
    )

    assert [(add.game_id, add.instance, add.arrival_ms, add.wave) for add in found] == [
        (RAWLINGS, 1, 40_000, 1),
        (RAWLINGS, 2, 42_000, 1),
        (RAWLINGS, 3, 134_000, 2),
        (WRETCHES, 0, 70_000, 1),
        (WRETCHES, 1, 150_000, 2),
    ]


def test_waves_follow_the_arrival_order_not_the_order_the_streams_are_read_in() -> None:
    """The streams are read hits we deal first, then casts, then hits on us: a copy first seen
    by a cast at 40 s comes after one hit at 134 s, and must still be numbered first."""
    found = lives(
        done=[hit(RAWLING, 134_000, 3), hit(OTHER_RAWLING, 45_000)],
        casts=[cast(RAWLING, 40_000, 1)],
    )

    assert found == (
        life(1, 40_000),
        life(0, 45_000, actor_id=OTHER_RAWLING),
        life(3, 134_000, wave=2),
    )


def test_two_actors_of_one_type_share_its_waves() -> None:
    found = lives(done=[hit(RAWLING, 40_000), hit(OTHER_RAWLING, 45_000)])

    assert [(add.actor_id, add.wave) for add in found] == [(RAWLING, 1), (OTHER_RAWLING, 1)]

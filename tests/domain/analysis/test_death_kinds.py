# ABOUTME: Death kinds: scripted, one-shot, burst and attrition at their lines, and the unknowns.
# ABOUTME: Each death's order, and whether it counts before the pull's loss, on hand-built pulls.

from collections.abc import Sequence

from wowperf.domain.analysis.death_kinds import (
    FAST_TENTHS,
    ONE_HIT_SHARE,
    SPEED_LOOK_BACK_MS,
    WINDOW_MS,
    WINDOW_SHARE,
    DeathClass,
    DeathKind,
    Judgement,
    death_class,
    judge_death,
    last_of_life,
    read_deaths,
    tenths,
)
from wowperf.domain.encounter import Encounter, LoadedEncounter
from wowperf.domain.events import DamageTakenEvent, Death, HealthSample
from wowperf.domain.model import Player

LIFE = 1_000_000
START_MS = 10_000
DIES_AT = START_MS + 60_000
VENOM = 900

ROSTER = (
    Player(actor_id=1, name="Emberkin", class_name="Mage", spec="Frost", item_level=700),
    Player(actor_id=2, name="Stonewake", class_name="Warrior", spec="Protection", item_level=700),
    Player(actor_id=3, name="Bríala", class_name="Priest", spec="Holy", item_level=700),
    Player(actor_id=4, name="Кириллица", class_name="Rogue", spec="Subtlety", item_level=700),
)


def died(actor: int = 1, at_ms: int = DIES_AT, ability: int = VENOM) -> Death:
    return Death(
        player_name="Emberkin", actor_id=actor, timestamp_ms=at_ms,
        killing_blow="Venom Bolt", killing_blow_id=ability,
    )


def hit(
    health: int,
    *,
    at_ms: int = DIES_AT,
    absorbed: int = 0,
    overkill: int = 0,
    actor: int = 1,
    ability: int = VENOM,
) -> DamageTakenEvent:
    return DamageTakenEvent(
        actor_id=actor, ability_id=ability, ability_name="Venom Bolt",
        amount=health + absorbed, timestamp_ms=at_ms, health_damage=health,
        absorbed=absorbed, overkill=overkill,
    )


def reading(actor: int = 1, at_ms: int = START_MS, maximum: int = LIFE) -> HealthSample:
    return HealthSample(
        actor_id=actor, timestamp_ms=at_ms, hit_points=maximum, max_hit_points=maximum
    )


ONE_READING = (reading(),)


def a_pull(
    deaths: Sequence[Death],
    hits: Sequence[DamageTakenEvent] = (),
    samples: Sequence[HealthSample] = ONE_READING,
    *,
    kill: bool = True,
) -> LoadedEncounter:
    encounter = Encounter(
        report_code="abc123", fight_id=7, encounter_id=3492, boss_name="Ula'tek",
        difficulty=5, partition=1, size=20, kill=kill, start_ms=START_MS,
        end_ms=START_MS + 300_000, players=ROSTER,
    )
    return LoadedEncounter(
        encounter=encounter, deaths=tuple(deaths), damage_taken=tuple(hits),
        health_samples=tuple(samples),
    )


def kind_of_one(
    hits: Sequence[DamageTakenEvent], samples: Sequence[HealthSample] = ONE_READING
) -> DeathKind:
    (only,) = read_deaths(a_pull([died()], hits, samples))
    return only.kind


def test_two_hits_at_one_instant_are_judged_on_the_one_that_went_past_nothing() -> None:
    # Taken alone, the first is under eighty percent of a life; the second is a
    # whole life past nothing.
    hits = [hit(400_000), hit(300_000, overkill=LIFE)]
    (only,) = read_deaths(a_pull([died()], hits))
    assert (only.kind, only.killing_hit) == (DeathKind.SCRIPTED, 300_000 + LIFE)


def test_the_lines_are_the_ones_the_owner_kept() -> None:
    assert ONE_HIT_SHARE == 0.8
    assert WINDOW_MS == 3_000
    assert WINDOW_SHARE == 0.7


def test_a_killing_blow_whose_overkill_is_a_whole_life_is_scripted() -> None:
    assert kind_of_one([hit(10_000, overkill=LIFE)]) == DeathKind.SCRIPTED


def test_overkill_just_short_of_a_life_is_not_scripted() -> None:
    assert kind_of_one([hit(10_000, overkill=LIFE - 1)]) == DeathKind.ONE_SHOT


def test_one_hit_of_eighty_percent_of_a_life_is_a_one_shot() -> None:
    assert kind_of_one([hit(800_000)]) == DeathKind.ONE_SHOT


def test_one_hit_just_under_eighty_percent_is_not_a_one_shot() -> None:
    assert kind_of_one([hit(799_999)]) == DeathKind.BURST


def test_a_one_shot_counts_what_was_absorbed_and_the_overkill() -> None:
    assert kind_of_one([hit(300_000, absorbed=300_000, overkill=200_000)]) == DeathKind.ONE_SHOT


def test_seventy_percent_of_a_life_in_three_seconds_is_a_burst() -> None:
    hits = [hit(400_000, at_ms=DIES_AT - 2_000), hit(300_000)]
    assert kind_of_one(hits) == DeathKind.BURST


def test_just_under_seventy_percent_in_three_seconds_is_attrition() -> None:
    hits = [hit(400_000, at_ms=DIES_AT - 2_000), hit(299_999)]
    assert kind_of_one(hits) == DeathKind.ATTRITION


def test_the_window_holds_a_hit_three_seconds_before_the_death_and_not_one_earlier() -> None:
    inside = [hit(400_000, at_ms=DIES_AT - WINDOW_MS), hit(300_000)]
    outside = [hit(400_000, at_ms=DIES_AT - WINDOW_MS - 1), hit(300_000)]
    assert kind_of_one(inside) == DeathKind.BURST
    assert kind_of_one(outside) == DeathKind.ATTRITION


def test_the_window_ends_at_the_death() -> None:
    hits = [hit(300_000), hit(500_000, at_ms=DIES_AT + 10, ability=901)]
    assert kind_of_one(hits) == DeathKind.ATTRITION


def test_the_window_counts_absorbs_but_not_overkill() -> None:
    # Counted, the overkill would make this 750,000: a burst.
    hits = [hit(300_000, at_ms=DIES_AT - 2_000), hit(350_000, overkill=100_000)]
    (only,) = read_deaths(a_pull([died()], hits))
    assert only.kind == DeathKind.ATTRITION
    assert only.window_damage == 650_000

    absorbed = [hit(300_000, at_ms=DIES_AT - 2_000), hit(250_000, absorbed=150_000)]
    assert kind_of_one(absorbed) == DeathKind.BURST


def test_hits_on_someone_else_are_not_in_the_window() -> None:
    hits = [hit(400_000, at_ms=DIES_AT - 1_000, actor=2), hit(300_000)]
    assert kind_of_one(hits) == DeathKind.ATTRITION


def test_the_reading_records_the_figures_it_judged_from() -> None:
    hits = [hit(100_000, at_ms=DIES_AT - 1_000), hit(200_000, absorbed=50_000, overkill=30_000)]
    (only,) = read_deaths(a_pull([died()], hits))
    assert (only.max_hit_points, only.killing_hit, only.window_damage) == (LIFE, 280_000, 350_000)


def test_the_life_is_the_last_reading_at_or_before_the_death() -> None:
    samples = (
        reading(at_ms=START_MS, maximum=LIFE),
        reading(at_ms=DIES_AT, maximum=2 * LIFE),
        reading(at_ms=DIES_AT + 1_000, maximum=4 * LIFE),
    )
    (only,) = read_deaths(a_pull([died()], [hit(800_000)], samples))
    assert only.max_hit_points == 2 * LIFE
    # The same hit is a one-shot against the first reading, and 40 % of this one.
    assert only.kind == DeathKind.ATTRITION


def test_a_player_read_only_after_dying_is_judged_against_their_highest_reading() -> None:
    samples = (
        reading(at_ms=DIES_AT + 1_000, maximum=LIFE),
        reading(at_ms=DIES_AT + 2_000, maximum=2 * LIFE),
    )
    (only,) = read_deaths(a_pull([died()], [hit(800_000)], samples))
    assert only.max_hit_points == 2 * LIFE


def test_a_player_whose_health_the_log_never_read_is_unjudged() -> None:
    (only,) = read_deaths(a_pull([died()], [hit(800_000)], samples=()))
    assert only.kind == DeathKind.UNJUDGED
    assert (only.max_hit_points, only.killing_hit, only.window_damage) == (None, None, None)


def test_a_player_is_never_judged_against_another_player_s_health() -> None:
    # Only actor 1 was read; actor 2 died, and their killing blow is in the log.
    (only,) = read_deaths(a_pull([died(actor=2)], [hit(800_000, actor=2)], (reading(actor=1),)))
    assert only.kind == DeathKind.UNJUDGED
    assert only.max_hit_points is None


def test_a_death_naming_no_killing_ability_is_unjudged() -> None:
    (only,) = read_deaths(a_pull([died(ability=0)], [hit(800_000, ability=0)]))
    assert only.kind == DeathKind.UNJUDGED
    assert only.max_hit_points == LIFE


def test_a_killing_blow_the_stream_does_not_carry_is_unjudged() -> None:
    (only,) = read_deaths(a_pull([died(ability=901)], [hit(800_000)]))
    assert only.kind == DeathKind.UNJUDGED


def test_deaths_are_ordered_and_the_fourth_loses_a_wipe() -> None:
    # Listed out of order, as a stream may list them.
    deaths = [
        died(actor=actor, at_ms=START_MS + seconds * 1_000)
        for actor, seconds in ((4, 90), (1, 30), (2, 40), (1, 120), (3, 60))
    ]
    readings = read_deaths(a_pull(deaths, kill=False))
    assert [(r.death.actor_id, r.order, r.before_loss, r.is_loss) for r in readings] == [
        (1, 1, True, False),
        (2, 2, True, False),
        (3, 3, True, False),
        (4, 4, True, True),
        (1, 5, False, False),
    ]


def test_on_a_kill_every_death_counts_and_none_loses_the_pull() -> None:
    deaths = [
        died(actor=actor, at_ms=START_MS + seconds * 1_000)
        for actor, seconds in ((1, 30), (2, 40), (3, 60), (4, 90), (1, 120))
    ]
    readings = read_deaths(a_pull(deaths, kill=True))
    assert all(r.before_loss for r in readings)
    assert not any(r.is_loss for r in readings)


def test_a_wipe_short_of_the_call_counts_every_death() -> None:
    three = [
        died(actor=actor, at_ms=START_MS + seconds * 1_000)
        for actor, seconds in ((1, 30), (2, 40), (3, 60))
    ]
    readings = read_deaths(a_pull(three, kill=False))
    assert [(r.before_loss, r.is_loss) for r in readings] == [(True, False)] * 3


def test_a_death_off_the_roster_is_not_read() -> None:
    readings = read_deaths(a_pull([died(actor=99), died()], [hit(800_000)]))
    assert [r.death.actor_id for r in readings] == [1]


def test_one_death_is_judged_from_its_hits_and_readings_with_no_pull_around_it() -> None:
    """A key has no roster order and no loss: the same lines judge its deaths."""
    hits = (hit(100_000, at_ms=DIES_AT - 1_000), hit(200_000, absorbed=50_000, overkill=30_000))

    assert judge_death(hits, ONE_READING, died()) == Judgement(
        kind=DeathKind.ATTRITION, max_hit_points=LIFE, killing_hit=280_000, window_damage=350_000
    )
    assert judge_death(hits, (), died()) == Judgement(kind=DeathKind.UNJUDGED)
    assert judge_death((), ONE_READING, died()) == Judgement(
        kind=DeathKind.UNJUDGED, max_hit_points=LIFE
    )


def test_a_pull_s_reading_of_a_death_is_that_one_death_s_judgement() -> None:
    hits = [hit(400_000, at_ms=DIES_AT - 2_000), hit(300_000)]
    (only,) = read_deaths(a_pull([died()], hits))
    judged = judge_death(tuple(hits), ONE_READING, died())

    assert (only.kind, only.max_hit_points, only.killing_hit, only.window_damage) == (
        judged.kind, judged.max_hit_points, judged.killing_hit, judged.window_damage
    )


def speed(
    hits: Sequence[DamageTakenEvent],
    kind: DeathKind = DeathKind.BURST,
    *,
    life: int | None = LIFE,
    previous: int | None = None,
) -> tuple[int, int] | None:
    found = last_of_life(tuple(hits), died(), kind, life, previous)
    return None if found is None else (found.took_ms, found.hits)


def test_the_last_of_a_life_runs_back_to_the_hit_that_makes_seventy_percent() -> None:
    """Design `2026-12-23-lab-readability-design.md` section 4.1, on a life of a million: read
    back from the death, the hits are those it takes to reach 700 000, the first left out."""
    hits = [
        hit(900_000, at_ms=DIES_AT - 10_000),
        hit(300_000, at_ms=DIES_AT - 1_200),
        hit(200_000, at_ms=DIES_AT - 500),
        hit(200_000),
        # After the death, and on another player: neither counts.
        hit(900_000, at_ms=DIES_AT + 1),
        hit(900_000, at_ms=DIES_AT - 100, actor=2),
    ]

    assert speed(hits) == (1_200, 3)


def test_the_share_is_reached_at_seventy_percent_and_not_just_under() -> None:
    assert speed([hit(400_000, at_ms=DIES_AT - 2_000), hit(300_000)]) == (2_000, 2)
    assert speed([hit(400_000, at_ms=DIES_AT - 2_000), hit(299_999)]) is None


def test_the_last_of_a_life_counts_shields_and_leaves_overkill_out() -> None:
    absorbed = [hit(0, at_ms=DIES_AT - 1_000, absorbed=500_000), hit(200_000)]
    overkill = [hit(600_000, at_ms=DIES_AT - 3_000), hit(100_000, overkill=900_000)]

    assert speed(absorbed) == (1_000, 2)
    assert speed(overkill) == (3_000, 2)


def test_a_hit_that_took_nothing_is_not_one_of_the_hits_counted() -> None:
    """A blow dodged, parried or met while immune is in the log too."""
    hits = [hit(400_000, at_ms=DIES_AT - 1_000), hit(0, at_ms=DIES_AT - 500), hit(400_000)]

    assert speed(hits) == (1_000, 2)


def test_of_two_hits_at_one_instant_the_later_in_the_stream_is_the_nearer_the_death() -> None:
    assert speed([hit(100_000), hit(800_000)]) == (0, 1)
    assert speed([hit(800_000), hit(100_000)]) == (0, 2)


def test_a_life_is_read_back_a_minute_and_no_further() -> None:
    at_the_line = [hit(600_000, at_ms=DIES_AT - SPEED_LOOK_BACK_MS), hit(100_000)]
    past_it = [hit(600_000, at_ms=DIES_AT - SPEED_LOOK_BACK_MS - 1), hit(100_000)]

    assert SPEED_LOOK_BACK_MS == 60_000
    assert speed(at_the_line, DeathKind.ATTRITION) == (60_000, 2)
    assert speed(past_it, DeathKind.ATTRITION) is None


def test_a_life_is_never_read_back_past_the_player_s_previous_death() -> None:
    hits = [hit(900_000, at_ms=DIES_AT - 30_000), hit(400_000, at_ms=DIES_AT - 1_000),
            hit(400_000)]

    assert speed(hits[:1] + hits[2:], previous=DIES_AT - 30_000) is None
    assert speed(hits, previous=DIES_AT - 30_000) == (1_000, 2)
    assert speed(hits[:1] + hits[2:], previous=DIES_AT - 30_001) == (30_000, 2)


def test_only_a_death_judged_on_its_window_has_a_speed() -> None:
    """A single blow says how it killed by itself, and an unjudged death has no blow to read."""
    hits = [hit(900_000)]

    assert [speed(hits, kind) for kind in DeathKind] == [None, None, (0, 1), (0, 1), None]
    assert speed(hits, life=None) is None


def test_a_time_is_rounded_to_the_tenth_a_half_upwards() -> None:
    assert [tenths(ms) for ms in (0, 49, 50, 949, 950, 3_250)] == [0, 0, 1, 9, 10, 33]


def test_each_kind_has_its_class_and_a_burst_is_cut_at_a_second_as_written() -> None:
    """« 1.0 s » is never filed under a second."""
    assert FAST_TENTHS == 10
    assert [
        death_class(kind, took_ms)
        for kind, took_ms in (
            (DeathKind.SCRIPTED, None),
            (DeathKind.ONE_SHOT, None),
            (DeathKind.BURST, 949),
            (DeathKind.BURST, 950),
            (DeathKind.BURST, 3_000),
            (DeathKind.BURST, None),
            (DeathKind.ATTRITION, 3_001),
            (DeathKind.ATTRITION, None),
            (DeathKind.UNJUDGED, None),
        )
    ] == [
        DeathClass.SCRIPTED, DeathClass.ONE_SHOT, DeathClass.UNDER_ONE, DeathClass.ONE_TO_THREE,
        DeathClass.ONE_TO_THREE, DeathClass.UNJUDGED, DeathClass.OVER_THREE,
        DeathClass.OVER_THREE, DeathClass.UNJUDGED,
    ]

# ABOUTME: Death kinds: scripted, one-shot, burst and attrition at their lines, and the unknowns.
# ABOUTME: Each death's order, and whether it counts before the pull's loss, on hand-built pulls.

from collections.abc import Sequence

from wowperf.domain.analysis.death_kinds import (
    ONE_HIT_SHARE,
    WINDOW_MS,
    WINDOW_SHARE,
    DeathKind,
    Judgement,
    judge_death,
    read_deaths,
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

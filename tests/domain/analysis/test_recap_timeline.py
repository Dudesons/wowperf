# ABOUTME: The last ten seconds of a death as one ordered timeline, with health after each event
# ABOUTME: reconstructed between the player's own readings. Every rule of spec §4.1 and §4.2.

from tests.domain.report.test_build_frame import a_pull, a_run
from wowperf.domain.analysis.recap import (
    ABSORB,
    CAST,
    HEAL,
    HIT,
    RecapEvent,
    lands_nothing,
    lethal_hit,
    listed_events,
    readings_in_window,
    recap_timeline,
    with_health,
)
from wowperf.domain.events import (
    CastEvent,
    DamageTakenEvent,
    Death,
    HealingEvent,
    HealthSample,
)
from wowperf.domain.model import LoadedRun, Player

DEATH_MS = 60_000
DUDE = Player(actor_id=1, name="Stonewake", class_name="DeathKnight", spec="Blood", item_level=680)


def a_death(at_ms: int = DEATH_MS, actor_id: int = 1) -> Death:
    return Death(player_name="Stonewake", actor_id=actor_id, timestamp_ms=at_ms,
                 killing_blow="Frigid Roar", pull_index=0)


def a_hit(at_ms: int, health_damage: int, absorbed: int = 0, actor_id: int = 1,
          ability: str = "Snowdrift") -> DamageTakenEvent:
    return DamageTakenEvent(actor_id=actor_id, ability_id=1, ability_name=ability,
                            amount=health_damage + absorbed, timestamp_ms=at_ms,
                            health_damage=health_damage, absorbed=absorbed)


def a_heal(at_ms: int, amount: int, absorbed: bool = False, actor_id: int = 1,
           ability: str = "Rejuvenation", source_id: int = 2) -> HealingEvent:
    return HealingEvent(actor_id=actor_id, source_id=source_id, ability_id=7,
                        ability_name=ability, amount=amount, timestamp_ms=at_ms,
                        absorbed=absorbed)


def a_cast(at_ms: int, actor_id: int = 1, ability: str = "Death Strike") -> CastEvent:
    return CastEvent(actor_id=actor_id, ability_id=9, ability_name=ability, timestamp_ms=at_ms)


def a_sample(
    at_ms: int, hit_points: int, maximum: int = 100_000, actor_id: int = 1
) -> HealthSample:
    return HealthSample(actor_id=actor_id, timestamp_ms=at_ms, hit_points=hit_points,
                        max_hit_points=maximum)


def loaded(**streams: object) -> LoadedRun:
    return LoadedRun(run=a_run(players=(DUDE,), pulls=(a_pull(0, 0, 120_000),)), **streams)  # type: ignore[arg-type]


def test_the_timeline_holds_hits_absorbs_heals_and_own_casts_inside_the_window_only() -> None:
    run = loaded(
        damage_taken=(a_hit(49_000, 10), a_hit(50_000, 20), a_hit(60_000, 30)),
        healing=(a_heal(52_000, 5), a_heal(53_000, 8, absorbed=True, ability="Blood Shield"),
                 a_heal(61_000, 9)),
        casts=(a_cast(51_000), a_cast(58_000, actor_id=3)),
    )
    kinds = [(e.kind, e.timestamp_ms) for e in recap_timeline(run, a_death())]
    assert kinds == [(HIT, 50_000), (CAST, 51_000), (HEAL, 52_000), (ABSORB, 53_000),
                     (HIT, 60_000)]


def test_events_sharing_a_timestamp_read_hit_absorb_heal_then_cast() -> None:
    run = loaded(
        damage_taken=(a_hit(55_000, 10),),
        healing=(a_heal(55_000, 5), a_heal(55_000, 3, absorbed=True)),
        casts=(a_cast(55_000),),
    )
    assert [e.kind for e in recap_timeline(run, a_death())] == [HIT, ABSORB, HEAL, CAST]


def test_a_hit_carries_its_health_damage_and_absorbed_share_and_a_heal_its_source() -> None:
    run = loaded(damage_taken=(a_hit(55_000, 1_000, absorbed=400),), healing=(a_heal(56_000, 5),))
    hit, heal = recap_timeline(run, a_death())
    assert (hit.amount, hit.absorbed, heal.amount, heal.source_id) == (1_000, 400, 5, 2)


def test_a_hit_carries_the_figures_a_tooltip_needs_beyond_what_reached_health() -> None:
    # `amount` and `absorbed` are already proven above; this covers the fields
    # Task 8 adds for the tooltip -- the ones `a_hit` above never sets.
    run = loaded(
        damage_taken=(
            DamageTakenEvent(actor_id=1, ability_id=1, ability_name="Snowdrift",
                             amount=145_434, timestamp_ms=55_000, health_damage=67_343,
                             mitigated=15_609, overkill=62_482, is_area=True, is_tick=True),
        ),
    )
    hit = recap_timeline(run, a_death())[0]
    assert (hit.unmitigated, hit.mitigated, hit.overkill, hit.is_area, hit.is_tick) == (
        145_434, 15_609, 62_482, True, True,
    )


def test_another_players_events_do_not_enter_the_timeline() -> None:
    run = loaded(
        damage_taken=(a_hit(55_000, 10, actor_id=3),),
        healing=(a_heal(56_000, 5, actor_id=3),),
    )
    assert recap_timeline(run, a_death()) == ()


# --- health -------------------------------------------------------------------


def test_the_anchor_is_the_latest_reading_at_or_before_the_window_opens() -> None:
    events = (RecapEvent(kind=HIT, timestamp_ms=55_000, ability_name="x", amount=10_000),)
    samples = (a_sample(40_000, 90_000), a_sample(50_000, 80_000), a_sample(70_000, 1))
    assert with_health(events, samples, 50_000)[0].health_percent == 70


def test_without_any_reading_before_the_first_event_the_rows_carry_no_health() -> None:
    events = (
        RecapEvent(kind=HIT, timestamp_ms=52_000, ability_name="x", amount=10_000),
        RecapEvent(kind=CAST, timestamp_ms=55_000, ability_name="y"),
        RecapEvent(kind=HIT, timestamp_ms=57_000, ability_name="x", amount=10_000),
    )
    percents = [e.health_percent for e in with_health(events, (a_sample(55_000, 50_000),), 50_000)]
    assert percents == [None, 50, 40]


def test_a_heal_is_capped_at_the_maximum_and_an_absorb_changes_nothing() -> None:
    events = (
        RecapEvent(kind=HEAL, timestamp_ms=51_000, ability_name="h", amount=50_000),
        RecapEvent(kind=ABSORB, timestamp_ms=52_000, ability_name="s", amount=30_000),
    )
    percents = [e.health_percent for e in with_health(events, (a_sample(50_000, 90_000),), 50_000)]
    assert percents == [100, 100]


def test_a_cast_with_no_reading_beside_it_leaves_the_running_health_alone() -> None:
    # A cast is on the timeline for what the player was doing, not for what it
    # cost them. Only a reading of their own moves the value, and this cast
    # carries none: every other test pairs its cast with a sample.
    events = (
        RecapEvent(kind=HIT, timestamp_ms=51_000, ability_name="x", amount=10_000),
        RecapEvent(kind=CAST, timestamp_ms=53_000, ability_name="y"),
        RecapEvent(kind=HIT, timestamp_ms=55_000, ability_name="x", amount=10_000),
    )
    samples = (a_sample(50_000, 100_000),)

    percents = [event.health_percent for event in with_health(events, samples, 50_000)]

    assert percents == [90, 90, 80]


def test_a_reading_inside_the_window_replaces_the_running_value() -> None:
    # The arithmetic drifted (a missed event), the reading wins, silently.
    events = (
        RecapEvent(kind=HIT, timestamp_ms=51_000, ability_name="x", amount=10_000),
        RecapEvent(kind=CAST, timestamp_ms=53_000, ability_name="y"),
        RecapEvent(kind=HIT, timestamp_ms=54_000, ability_name="x", amount=10_000),
    )
    samples = (a_sample(50_000, 100_000), a_sample(53_000, 60_000))
    percents = [e.health_percent for e in with_health(events, samples, 50_000)]
    assert percents == [90, 60, 50]


def test_the_killing_blow_clamps_at_zero_rather_than_going_negative() -> None:
    events = (RecapEvent(kind=HIT, timestamp_ms=60_000, ability_name="x", amount=500_000),)
    assert with_health(events, (a_sample(50_000, 20_000),), 50_000)[0].health_percent == 0


def test_a_heal_after_a_hit_larger_than_the_life_left_adds_from_nothing() -> None:
    # 20,000 left and 500,000 taken: the life is nothing, not 480,000 short of it,
    # so a heal of 30,000 brings it to 30%.
    events = (
        RecapEvent(kind=HIT, timestamp_ms=55_000, ability_name="x", amount=500_000),
        RecapEvent(kind=HEAL, timestamp_ms=56_000, ability_name="h", amount=30_000),
    )
    percents = [e.health_percent for e in with_health(events, (a_sample(50_000, 20_000),), 50_000)]
    assert percents == [0, 30]


def test_a_heal_logged_after_the_killing_blow_leaves_the_life_at_nothing() -> None:
    # The blow takes less than the arithmetic says was left, which is where the
    # death has to win over the walk.
    events = (
        RecapEvent(
            kind=HIT, timestamp_ms=59_900, ability_name="x", amount=10_000, is_killing_blow=True
        ),
        RecapEvent(kind=HEAL, timestamp_ms=59_950, ability_name="h", amount=30_000),
    )
    percents = [e.health_percent for e in with_health(events, (a_sample(50_000, 50_000),), 50_000)]
    assert percents == [0, 0]


def test_a_reading_after_the_killing_blow_leaves_the_life_at_nothing() -> None:
    events = (
        RecapEvent(
            kind=HIT, timestamp_ms=59_900, ability_name="x", amount=50_000, is_killing_blow=True
        ),
        RecapEvent(kind=CAST, timestamp_ms=59_950, ability_name="y"),
    )
    samples = (a_sample(50_000, 50_000), a_sample(59_950, 40_000))
    assert [e.health_percent for e in with_health(events, samples, 50_000)] == [0, 0]


def a_blow(took: int, overkill: int, is_killing_blow: bool = True) -> RecapEvent:
    return RecapEvent(
        kind=HIT, timestamp_ms=59_900, ability_name="x", amount=took, overkill=overkill,
        is_killing_blow=is_killing_blow,
    )


def test_a_killing_blow_with_overkill_says_how_much_life_was_left() -> None:
    # The arithmetic held 50%. What a blow that went past nothing took is all there was.
    (blow,) = with_health((a_blow(30_000, 5_000),), (a_sample(50_000, 50_000),), 50_000)
    assert (blow.life_left, blow.health_percent) == (30, 0)


def test_no_other_hit_says_how_much_life_was_left() -> None:
    # A blow with no overkill may have taken less than was left; a hit survived is not
    # the end of a life; and with no reading there is no maximum to set a share against.
    anchored = (a_sample(50_000, 50_000),)
    for hit, samples in (
        (a_blow(30_000, 0), anchored),
        (a_blow(30_000, 5_000, is_killing_blow=False), anchored),
        (a_blow(30_000, 5_000), ()),
    ):
        (event,) = with_health((hit,), samples, 50_000)
        assert event.life_left is None


def test_a_life_stated_after_a_hit_replaces_the_arithmetic_and_the_maximum() -> None:
    # The arithmetic says 90,000 of 100,000. The hit says 60,000 of 120,000, and the
    # next hit is taken off that, against that maximum.
    events = (
        RecapEvent(
            kind=HIT, timestamp_ms=55_000, ability_name="x", amount=10_000,
            hit_points=60_000, max_hit_points=120_000,
        ),
        RecapEvent(kind=HIT, timestamp_ms=56_000, ability_name="x", amount=30_000),
    )
    percents = [e.health_percent for e in with_health(events, (a_sample(50_000, 100_000),), 50_000)]
    assert percents == [50, 25]


def test_a_life_stated_after_a_hit_anchors_a_walk_with_no_reading() -> None:
    events = (
        RecapEvent(kind=HIT, timestamp_ms=54_000, ability_name="x", amount=10_000),
        RecapEvent(
            kind=HIT, timestamp_ms=55_000, ability_name="x", amount=10_000,
            hit_points=60_000, max_hit_points=100_000,
        ),
        RecapEvent(kind=HIT, timestamp_ms=56_000, ability_name="x", amount=10_000),
    )
    assert [e.health_percent for e in with_health(events, (), 50_000)] == [None, 60, 50]


def test_a_life_stated_by_the_killing_blow_itself_does_not_outlive_it() -> None:
    events = (
        RecapEvent(
            kind=HIT, timestamp_ms=59_900, ability_name="x", amount=10_000, is_killing_blow=True,
            hit_points=40_000, max_hit_points=100_000,
        ),
    )
    assert [e.health_percent for e in with_health(events, (), 50_000)] == [0]


def test_a_killing_blow_on_a_walk_with_no_reading_states_no_life() -> None:
    events = (
        RecapEvent(
            kind=HIT, timestamp_ms=59_900, ability_name="x", amount=10_000, is_killing_blow=True
        ),
        RecapEvent(kind=HEAL, timestamp_ms=59_950, ability_name="h", amount=30_000),
    )
    assert [e.health_percent for e in with_health(events, (), 50_000)] == [None, None]


def test_a_first_reading_after_the_killing_blow_anchors_the_walk_at_nothing() -> None:
    events = (
        RecapEvent(
            kind=HIT, timestamp_ms=59_900, ability_name="x", amount=10_000, is_killing_blow=True
        ),
        RecapEvent(kind=CAST, timestamp_ms=59_950, ability_name="y"),
    )
    samples = (a_sample(59_950, 40_000),)
    assert [e.health_percent for e in with_health(events, samples, 50_000)] == [None, 0]


def test_the_timeline_marks_the_killing_blow_and_no_other_hit() -> None:
    # An earlier hit of the same ability, and a tick of another one after the blow.
    run = loaded(
        damage_taken=(
            a_hit(55_000, 10), a_hit(59_900, 20), a_hit(59_950, 30).model_copy(
                update={"ability_id": 2}
            ),
        ),
    )
    death = a_death().model_copy(update={"killing_blow_id": 1})
    marks = [(e.timestamp_ms, e.is_killing_blow) for e in recap_timeline(run, death)]
    assert marks == [(55_000, False), (59_900, True), (59_950, False)]


def test_of_two_rows_sharing_the_killing_blows_moment_the_one_the_class_reads_is_marked() -> None:
    run = loaded(damage_taken=(a_hit(59_900, 10), a_hit(59_900, 20)))
    death = a_death().model_copy(update={"killing_blow_id": 1})
    lethal = lethal_hit(run.damage_taken, death)
    assert lethal is not None and lethal.health_damage == 10
    marks = [(e.amount, e.is_killing_blow) for e in recap_timeline(run, death)]
    assert marks == [(10, True), (20, False)]


def test_two_equal_rows_sharing_the_killing_blows_moment_are_one_mark() -> None:
    run = loaded(damage_taken=(a_hit(59_900, 10), a_hit(59_900, 10)))
    death = a_death().model_copy(update={"killing_blow_id": 1})
    assert [e.is_killing_blow for e in recap_timeline(run, death)] == [True, False]


def test_no_row_is_marked_where_the_killing_blow_is_unknown_or_before_the_window() -> None:
    run = loaded(damage_taken=(a_hit(49_000, 10), a_hit(59_900, 20).model_copy(
        update={"ability_id": 2}
    )))
    unnamed = a_death()
    before_the_window = a_death().model_copy(update={"killing_blow_id": 1})
    for death in (unnamed, before_the_window):
        assert [e.is_killing_blow for e in recap_timeline(run, death)] == [False]


def test_the_percentage_uses_the_latest_sampled_maximum() -> None:
    events = (RecapEvent(kind=HIT, timestamp_ms=55_000, ability_name="x", amount=0),)
    samples = (a_sample(50_000, 60_000, maximum=120_000),)
    assert with_health(events, samples, 50_000)[0].health_percent == 50


def test_recap_timeline_reads_only_the_dying_players_samples() -> None:
    run = loaded(
        damage_taken=(a_hit(55_000, 10_000),),
        health_samples=(a_sample(50_000, 50_000, actor_id=3), a_sample(50_000, 100_000)),
    )
    assert recap_timeline(run, a_death())[0].health_percent == 90


def test_readings_in_window_keeps_only_the_dying_players_samples() -> None:
    run = loaded(health_samples=(a_sample(55_000, 40_000, actor_id=3), a_sample(55_000, 90_000)))
    assert readings_in_window(run.health_samples, a_death()) == (a_sample(55_000, 90_000),)


def test_readings_in_window_drops_the_anchor_taken_before_the_window_opens() -> None:
    run = loaded(health_samples=(a_sample(49_999, 90_000), a_sample(50_000, 80_000)))
    assert readings_in_window(run.health_samples, a_death()) == (a_sample(50_000, 80_000),)


def test_readings_in_window_returns_them_oldest_first() -> None:
    run = loaded(health_samples=(a_sample(58_000, 20_000), a_sample(52_000, 90_000)))
    readings = readings_in_window(run.health_samples, a_death())
    assert [s.timestamp_ms for s in readings] == [52_000, 58_000]


def test_each_timeline_row_carries_the_ability_it_names() -> None:
    # Each stream's helper hardcodes its own ability id (hit 1, heal 7, cast
    # 9), distinct from one another so a row built from the wrong stream's id
    # cannot pass by coincidence.
    run = loaded(
        damage_taken=(a_hit(55_000, 10_000),),
        healing=(a_heal(56_000, 5_000),),
        casts=(a_cast(57_000),),
    )
    rows = recap_timeline(run, a_death())
    assert [(row.kind, row.ability_id) for row in rows] == [(HIT, 1), (HEAL, 7), (CAST, 9)]


def an_event(kind: str, at_ms: int, amount: int = 10) -> RecapEvent:
    return RecapEvent(kind=kind, timestamp_ms=at_ms, ability_name="Renew", amount=amount)


def test_the_heals_and_the_soaks_between_two_hits_are_listed_as_one_row() -> None:
    events = [
        an_event(HIT, 1), an_event(HEAL, 2), an_event(ABSORB, 3), an_event(HIT, 4),
        an_event(HEAL, 5),
    ]

    rows = listed_events(events, lambda press: True)

    assert [[event.timestamp_ms for event in row] for row in rows] == [[1], [2, 3], [4], [5]]


def test_a_press_is_a_row_and_cuts_a_run_only_where_the_caller_says_so() -> None:
    events = [
        an_event(HEAL, 1), an_event(CAST, 2, 0), an_event(HEAL, 3), an_event(CAST, 4, 0),
        an_event(HEAL, 5),
    ]

    rows = listed_events(events, lambda press: press.timestamp_ms == 4)

    assert [[event.timestamp_ms for event in row] for row in rows] == [[1, 3], [4], [5]]


def test_a_heal_or_a_soak_of_nothing_has_no_row_and_cuts_no_run() -> None:
    events = [an_event(HEAL, 1), an_event(HEAL, 2, 0), an_event(ABSORB, 3, 0), an_event(HEAL, 4)]

    rows = listed_events(events, lambda press: True)

    assert [[event.timestamp_ms for event in row] for row in rows] == [[1, 4]]
    assert [lands_nothing(event) for event in events] == [False, True, True, False]


def test_a_hit_or_a_press_of_no_amount_is_not_a_heal_of_nothing() -> None:
    assert not lands_nothing(an_event(HIT, 1, 0)) and not lands_nothing(an_event(CAST, 1, 0))

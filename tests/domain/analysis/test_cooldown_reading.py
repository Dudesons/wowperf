# ABOUTME: Where one holder's cooldown stood at a moment, read the one way every surface reads it.
# ABOUTME: Pins each reading on a clock whose origin is not zero, so an origin slip cannot pass.

from wowperf.domain.analysis.cooldown_reading import (
    DEATH_ECHO_MS,
    CooldownReading,
    Reading,
    dead_at,
    read_cooldown,
)
from wowperf.domain.events import CastEvent, Death
from wowperf.domain.season import CooldownAbility

ORIGIN = 3_000_000
"""The log's first second, far from zero: real timestamps are report-relative."""

TRANQUILITY = CooldownAbility(
    ability_id=740, name="Tranquility", cooldown_seconds=180.0, group=True
)
DRUID = 1


def at(second: float) -> int:
    return ORIGIN + int(second * 1000)


def press(second: float, actor_id: int = DRUID, ability_id: int = 740) -> CastEvent:
    return CastEvent(
        actor_id=actor_id, ability_id=ability_id, ability_name="Tranquility",
        timestamp_ms=at(second),
    )


def reading_at(
    second: float,
    casts: list[CastEvent],
    *,
    deaths: tuple[Death, ...] = (),
    visible_from_ms: int = ORIGIN,
    given_back_seconds: float | None = None,
) -> CooldownReading:
    """Judged at `second`, pressed-window the ten seconds before it -- a death card's run-up."""
    return read_cooldown(
        TRANQUILITY, DRUID, casts, deaths,
        pressed_from_ms=at(second - 10), judged_at_ms=at(second - 10),
        pressed_until_ms=at(second), visible_from_ms=visible_from_ms,
        given_back_seconds=given_back_seconds,
    )


def test_a_cooldown_never_pressed_in_the_log_is_unseen() -> None:
    other = press(50, ability_id=132158)
    assert reading_at(300, [other]) == CooldownReading(reading=Reading.UNSEEN)


def test_a_press_inside_the_window_is_pressed_and_carries_the_latest_press() -> None:
    assert reading_at(300, [press(293), press(296)]) == CooldownReading(
        reading=Reading.PRESSED, press_ms=at(296)
    )


def test_a_press_one_millisecond_before_the_window_is_not_pressed() -> None:
    before = CastEvent(
        actor_id=DRUID, ability_id=740, ability_name="Tranquility", timestamp_ms=at(290) - 1
    )
    assert reading_at(300, [before]).reading is Reading.WITHIN


def test_ready_only_where_ready_at_says_so() -> None:
    assert reading_at(300, [press(20)]) == CooldownReading(reading=Reading.READY)


def test_a_press_inside_the_base_cooldown_is_within_and_carries_that_press() -> None:
    assert reading_at(300, [press(20), press(200)]) == CooldownReading(
        reading=Reading.WITHIN, press_ms=at(200)
    )


def test_a_press_before_the_visible_origin_is_within_and_keeps_its_timestamp() -> None:
    pre_pull = press(-15)
    reading = reading_at(100, [pre_pull])
    assert reading == CooldownReading(reading=Reading.WITHIN, press_ms=at(-15))


def test_a_base_cooldown_reaching_before_the_log_is_not_judged() -> None:
    assert reading_at(100, [press(250)]) == CooldownReading(reading=Reading.NOT_JUDGED)


def test_the_visible_origin_is_what_decides_not_judged() -> None:
    later_origin = at(60)
    assert reading_at(200, [press(250)], visible_from_ms=later_origin).reading is (
        Reading.NOT_JUDGED
    )
    assert reading_at(200, [press(250)]).reading is Reading.READY


def test_on_a_raid_boss_a_cooldown_of_the_length_given_back_is_ready_from_the_first_second(
) -> None:
    # Tranquility's 180 s, pressed later in the pull and judged ninety seconds in.
    later = [press(250)]
    assert reading_at(100, later, given_back_seconds=180.0) == CooldownReading(
        reading=Reading.READY
    )
    assert reading_at(100, later, given_back_seconds=181.0).reading is Reading.NOT_JUDGED


def test_what_comes_first_still_comes_first_for_a_cooldown_the_game_gives_back() -> None:
    died = Death(player_name="Emberkin", actor_id=DRUID, timestamp_ms=at(50),
                 killing_blow="Venom Bolt")
    other = press(50, ability_id=132158)
    assert reading_at(100, [other], given_back_seconds=180.0).reading is Reading.UNSEEN
    assert reading_at(100, [press(95)], given_back_seconds=180.0).reading is Reading.PRESSED
    assert reading_at(100, [press(20)], given_back_seconds=180.0) == CooldownReading(
        reading=Reading.WITHIN, press_ms=at(20)
    )
    assert reading_at(
        100, [press(250)], deaths=(died,), given_back_seconds=180.0
    ).reading is Reading.DEAD


def test_a_holder_dead_at_the_judged_moment_reads_dead() -> None:
    died = Death(player_name="Emberkin", actor_id=DRUID, timestamp_ms=at(250),
                 killing_blow="Venom Bolt")
    assert reading_at(300, [press(20)], deaths=(died,)) == CooldownReading(reading=Reading.DEAD)


def test_a_press_in_the_window_outranks_a_death() -> None:
    died = Death(player_name="Emberkin", actor_id=DRUID, timestamp_ms=at(250),
                 killing_blow="Venom Bolt")
    assert reading_at(300, [press(20), press(295)], deaths=(died,)).reading is Reading.PRESSED


def died_at(second: float, actor_id: int = DRUID) -> Death:
    return Death(player_name="Emberkin", actor_id=actor_id, timestamp_ms=at(second),
                 killing_blow="Venom Bolt")


def cast_at(timestamp_ms: int, actor_id: int = DRUID) -> CastEvent:
    return CastEvent(
        actor_id=actor_id, ability_id=774, ability_name="Rejuvenation", timestamp_ms=timestamp_ms
    )


def test_dead_until_a_first_cast_says_otherwise() -> None:
    died = died_at(100)
    acted = press(130, ability_id=774)
    assert dead_at(DRUID, at(150), [], [died]) is True
    assert dead_at(DRUID, at(150), [acted], [died]) is False
    assert dead_at(DRUID, at(90), [], [died]) is False


def test_a_cast_the_log_still_writes_just_after_a_death_is_no_return() -> None:
    died = died_at(100)
    echo = cast_at(at(100) + DEATH_ECHO_MS)
    back = cast_at(at(100) + DEATH_ECHO_MS + 1)
    assert DEATH_ECHO_MS == 1_200
    assert dead_at(DRUID, at(150), [echo], [died]) is True
    assert dead_at(DRUID, at(150), [back], [died]) is False


def test_a_cast_later_than_the_judged_moment_brings_nobody_back_yet() -> None:
    assert dead_at(DRUID, at(150), [cast_at(at(150) + 1)], [died_at(100)]) is True
    assert dead_at(DRUID, at(150), [cast_at(at(150))], [died_at(100)]) is False


def test_a_death_at_the_judged_instant_is_not_yet_a_death_before_it() -> None:
    assert dead_at(DRUID, at(100), [], [died_at(100)]) is False
    assert dead_at(DRUID, at(100) + 1, [], [died_at(100)]) is True


def test_another_players_cast_brings_nobody_back() -> None:
    assert dead_at(DRUID, at(150), [cast_at(at(130), actor_id=2)], [died_at(100)]) is True
    assert dead_at(DRUID, at(150), [cast_at(at(130))], [died_at(100, actor_id=2)]) is False


def test_a_player_who_dies_again_after_a_return_is_dead_again() -> None:
    deaths = [died_at(100), died_at(200)]
    back = cast_at(at(130))
    assert dead_at(DRUID, at(150), [back], deaths) is False
    assert dead_at(DRUID, at(250), [back], deaths) is True
    assert dead_at(DRUID, at(250), [back, cast_at(at(220))], deaths) is False


def test_a_player_dead_again_before_any_cast_was_dead_all_along() -> None:
    deaths = [died_at(100), died_at(200)]
    assert dead_at(DRUID, at(150), [], deaths) is True
    assert dead_at(DRUID, at(250), [], deaths) is True

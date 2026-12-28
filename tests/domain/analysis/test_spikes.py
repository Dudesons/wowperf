# ABOUTME: The group's heaviest moments of damage taken, and whether a group cooldown answered each.
# ABOUTME: Pins the curve, the ranking, the floor, the answer set, each state and every wording.

import re

from wowperf.domain.analysis.spikes import (
    ANSWER_LEAD_SECONDS,
    NOT_JUDGED_TITLE,
    SPIKES_ID,
    UNANSWERED_ID,
    UNAVAILABLE_ID,
    Answer,
    analyse_spikes,
    answers_for,
    heaviest_moments,
)
from wowperf.domain.events import CastEvent, DamageTakenEvent, Death
from wowperf.domain.findings import Confidence, Finding
from wowperf.domain.model import Player
from wowperf.domain.season import (
    CooldownAbility,
    ExternalAbility,
    Externals,
    Roles,
    ThroughputCooldowns,
)

DRUID = Player(actor_id=1, name="Emberkin", class_name="Druid", spec="Restoration", item_level=690)
WARRIOR = Player(actor_id=2, name="Stonewake", class_name="Warrior", spec="Arms", item_level=690)
MAGE = Player(actor_id=3, name="Bríala", class_name="Mage", spec="Frost", item_level=690)
ROSTER = (DRUID, WARRIOR, MAGE)
PET = 99

TRANQUILITY = CooldownAbility(
    ability_id=740, name="Tranquility", cooldown_seconds=180.0, group=True
)
SWIFTNESS = CooldownAbility(ability_id=132158, name="Nature's Swiftness", cooldown_seconds=60.0)
RALLYING = ExternalAbility(
    ability_id=97462, name="Rallying Cry", cooldown_seconds=180.0, group=True
)
IRONBARK = ExternalAbility(ability_id=102342, name="Ironbark", cooldown_seconds=90.0)
ZONE = ExternalAbility(
    ability_id=51052, name="Anti-Magic Zone", cooldown_seconds=100.0, group=True, magic_only=True
)

THROUGHPUT = ThroughputCooldowns(
    entries=(("Druid/Restoration", (TRANQUILITY, SWIFTNESS)), ("Mage/Frost", (TRANQUILITY,)))
)
EXTERNALS = Externals(entries=(("Druid/Restoration", (IRONBARK,)), ("Warrior/Arms", (RALLYING,))))
ROLES = Roles(healers=("Druid/Restoration",))
ANSWERS = answers_for(ROSTER, THROUGHPUT, EXTERNALS, ROLES)

ORIGIN = 3_000_000
"""Where every span here starts, and every helper's second 0: a fight or a key begins well
into its report's clock, so a clock printed without subtracting the span's start cannot pass."""


def span_of(seconds: int) -> tuple[int, int]:
    return (ORIGIN, ORIGIN + seconds * 1000)


FIVE_MINUTES = span_of(300)
NINE_MINUTES = span_of(540)


def at(second: float) -> int:
    """The log timestamp of `second` seconds into every span here."""
    return ORIGIN + int(second * 1000)


def hit(actor_id: int, second: float, health: int, *, absorbed: int = 0, overkill: int = 0
        ) -> DamageTakenEvent:
    return DamageTakenEvent(
        actor_id=actor_id, ability_id=1, ability_name="Venom Bolt", amount=health + absorbed,
        timestamp_ms=at(second), health_damage=health, absorbed=absorbed,
        overkill=overkill,
    )


def steady(seconds: int, per_second: int = 100) -> list[DamageTakenEvent]:
    """The mage taking the same damage every second: the median every burst is weighed by."""
    return [hit(MAGE.actor_id, second, per_second) for second in range(seconds)]


def burst(first: int, *, per_second: int = 1000, length: int = 5) -> list[DamageTakenEvent]:
    return [hit(MAGE.actor_id, first + one, per_second) for one in range(length)]


def cast(player: Player, ability: CooldownAbility, second: float) -> CastEvent:
    return CastEvent(
        actor_id=player.actor_id, ability_id=ability.ability_id, ability_name=ability.name,
        timestamp_ms=at(second),
    )


FILLER = cast(MAGE, SWIFTNESS, 1)
"""One unrelated cast, so a fight with no answer pressed still reads as a fight with casts."""


def spikes(
    damage: list[DamageTakenEvent],
    casts: list[CastEvent],
    *,
    span: tuple[int, int] = FIVE_MINUTES,
    combat: tuple[tuple[int, int], ...] | None = None,
    deaths: tuple[Death, ...] = (),
    answers: tuple[Answer, ...] = ANSWERS,
    setting: str = "fight",
    given_back_seconds: float | None = None,
) -> list[Finding]:
    return analyse_spikes(
        damage_taken=damage, casts=casts, deaths=deaths,
        players=ROSTER, answers=answers, span=span,
        combat=combat if combat is not None else (span,), setting=setting,
        given_back_seconds=given_back_seconds,
    )


def a_heavy_moment_left_unanswered(setting: str = "fight") -> list[Finding]:
    """`healing.spikes` and `healing.spikes.unanswered`, exactly as `analyse_spikes` writes them.

    For the builder and render tests: a page must place and draw what the
    analyser emits, and a title typed out to look like it pins only itself.
    """
    casts = [FILLER, cast(DRUID, TRANQUILITY, 5), cast(WARRIOR, RALLYING, 100)]
    return spikes([*steady(300), *burst(200)], casts, setting=setting)


def no_heavy_moment_to_rank(setting: str = "fight") -> Finding:
    """The `healing.spikes.unavailable` notice for a window short of the floor, as written."""
    [notice] = spikes([*steady(300), *burst(100, per_second=90)], [FILLER], setting=setting)
    return notice


def the(findings: list[Finding], finding_id: str) -> Finding:
    [one] = [finding for finding in findings if finding.id == finding_id]
    return one


def test_the_answer_set_is_a_healers_marked_cooldowns_and_anyones_marked_externals() -> None:
    names = [(one.holder, one.ability.name) for one in ANSWERS]
    assert names == [
        ("Restoration Druid, Emberkin", "Tranquility"),
        ("Arms Warrior, Stonewake", "Rallying Cry"),
    ]


def test_a_hit_counts_what_reached_health_and_what_a_shield_took_less_overkill() -> None:
    moments = heaviest_moments(
        [*steady(300), hit(MAGE.actor_id, 100, 700, absorbed=500, overkill=200)],
        frozenset({MAGE.actor_id}), FIVE_MINUTES, (FIVE_MINUTES,),
    )
    [heaviest] = [one for one in moments if one.rank == 1]
    assert heaviest.weight == (500 + 700 + 500 - 200) / 500


def test_a_pet_or_an_npc_taking_damage_is_not_counted() -> None:
    damage = [*steady(300), *(hit(PET, 100 + one, 50_000) for one in range(5))]
    findings = spikes(damage, [FILLER])
    assert the(findings, UNAVAILABLE_ID).title == "No moment of this fight was heavy enough to rank"


def test_a_burst_straddling_a_second_boundary_is_one_whole_window() -> None:
    moments = heaviest_moments(
        [*steady(300), *burst(42)], frozenset({MAGE.actor_id}), FIVE_MINUTES, (FIVE_MINUTES,)
    )
    assert [(one.start_ms, one.end_ms) for one in moments if one.rank == 1] == [(at(42), at(47))]


def test_one_moment_per_started_three_minutes_heaviest_first_never_overlapping() -> None:
    damage = [*steady(540), *burst(100, per_second=3000), *burst(102, per_second=2500),
              *burst(300, per_second=2000), *burst(450, per_second=1500)]
    moments = heaviest_moments(
        damage, frozenset({MAGE.actor_id}), NINE_MINUTES, (NINE_MINUTES,)
    )
    starts = [((one.start_ms - ORIGIN) // 1000, one.rank) for one in moments]
    assert starts == [(100, 1), (300, 2), (450, 3)]


def test_a_window_below_twice_the_median_never_ranks() -> None:
    findings = spikes([*steady(300), *burst(100, per_second=90)], [FILLER])
    assert [one.id for one in findings] == [UNAVAILABLE_ID]


def test_a_window_straddling_two_pulls_neither_ranks_nor_weighs() -> None:
    run = span_of(400)
    pulls = ((at(0), at(100)), (at(200), at(300)))
    damage = [*(hit(MAGE.actor_id, s, 100) for s in (*range(100), *range(200, 300))),
              *burst(98, per_second=5000, length=4)]
    moments = heaviest_moments(damage, frozenset({MAGE.actor_id}), run, pulls)
    assert all(
        any(low <= one.start_ms and one.end_ms <= high for low, high in pulls) for one in moments
    )
    assert [one.weight for one in moments if one.rank == 1] == [(100 * 5 + 5000 * 2) / 500]


def test_a_press_up_to_the_lead_before_the_window_answers_it() -> None:
    before = 200 - ANSWER_LEAD_SECONDS
    findings = spikes([*steady(300), *burst(200)], [FILLER, cast(DRUID, TRANQUILITY, before)])
    assert the(findings, SPIKES_ID).evidence == (
        "3:20 to 3:25, the heaviest (11.0 times the median): answered by Tranquility "
        "(Restoration Druid, Emberkin)",
    )


def test_a_press_one_second_earlier_than_the_lead_is_not_an_answer() -> None:
    before = 200 - ANSWER_LEAD_SECONDS - 1
    findings = spikes([*steady(300), *burst(200)], [FILLER, cast(DRUID, TRANQUILITY, before)])
    assert the(findings, SPIKES_ID).evidence == (
        "3:20 to 3:25, the heaviest (11.0 times the median): nothing pressed, and no answer was "
        "shown ready; Tranquility (Restoration Druid, Emberkin): pressed at 3:09, within its "
        "base cooldown of 3:00",
    )


def test_a_cooldown_ready_and_unpressed_is_held_against_the_group() -> None:
    casts = [FILLER, cast(DRUID, TRANQUILITY, 5), cast(WARRIOR, RALLYING, 100)]
    findings = spikes([*steady(300), *burst(200)], casts)
    assert the(findings, SPIKES_ID).title == (
        "1 heaviest moment: 1 unanswered while cooldowns were ready"
    )
    unanswered = the(findings, UNANSWERED_ID)
    assert unanswered.confidence is Confidence.INFERRED
    assert unanswered.title == (
        "1 of 1 heaviest moment went unanswered while group cooldowns were ready"
    )
    assert unanswered.evidence == (
        "3:20 to 3:25, the heaviest (11.0 times the median): nothing pressed; ready: Tranquility "
        "(Restoration Druid, Emberkin)",
    )


def with_the_zone(
    casts: list[CastEvent], *, second: int = 200, deaths: tuple[Death, ...] = ()
) -> list[Finding]:
    """One heavy moment at `second`, for a group whose Mage also holds the magic-only answer."""
    zone = Answer(actor_id=MAGE.actor_id, holder=f"Frost Mage, {MAGE.name}", ability=ZONE)
    return spikes(
        [*steady(300), *burst(second)], [FILLER, *casts], answers=(*ANSWERS, zone), deaths=deaths
    )


def test_an_answer_to_magic_alone_pressed_for_the_moment_answers_it() -> None:
    findings = with_the_zone([cast(MAGE, ZONE, 195)])
    assert UNANSWERED_ID not in [one.id for one in findings]
    assert the(findings, SPIKES_ID).evidence == (
        "3:20 to 3:25, the heaviest (11.0 times the median): answered by Anti-Magic Zone "
        "(Frost Mage, Bríala)",
    )


def test_an_answer_to_magic_alone_left_unpressed_is_never_held_against_the_group() -> None:
    """The log read here does not tell the damage's school, so it may have had nothing to stop."""
    findings = with_the_zone([cast(MAGE, ZONE, 5)])
    assert UNANSWERED_ID not in [one.id for one in findings]
    assert the(findings, SPIKES_ID).title == (
        "1 heaviest moment: 1 unanswered with no answer shown ready"
    )
    assert the(findings, SPIKES_ID).evidence == (
        "3:20 to 3:25, the heaviest (11.0 times the median): nothing pressed, and no answer was "
        "shown ready; Anti-Magic Zone (Frost Mage, Bríala): not judged, it reduces magic damage "
        "only",
    )


def test_an_answer_to_magic_alone_does_not_excuse_another_that_sat_ready() -> None:
    findings = with_the_zone([cast(MAGE, ZONE, 5), cast(DRUID, TRANQUILITY, 5)])
    assert the(findings, UNANSWERED_ID).evidence == (
        "3:20 to 3:25, the heaviest (11.0 times the median): nothing pressed; ready: Tranquility "
        "(Restoration Druid, Emberkin)",
    )


def test_an_answer_to_magic_alone_on_cooldown_still_states_its_press() -> None:
    findings = with_the_zone([cast(MAGE, ZONE, 150)])
    assert the(findings, SPIKES_ID).evidence == (
        "3:20 to 3:25, the heaviest (11.0 times the median): nothing pressed, and no answer was "
        "shown ready; Anti-Magic Zone (Frost Mage, Bríala): pressed at 2:30, within its base "
        "cooldown of 1:40",
    )


def test_an_answer_to_magic_alone_whose_holder_is_dead_still_says_so() -> None:
    died = Death(player_name=MAGE.name, actor_id=MAGE.actor_id, timestamp_ms=at(190),
                 killing_blow="Venom Bolt")
    findings = with_the_zone([cast(MAGE, ZONE, 5)], deaths=(died,))
    assert the(findings, SPIKES_ID).evidence[0].endswith(
        "Anti-Magic Zone (Frost Mage, Bríala): its holder was dead"
    )


def test_an_answer_to_magic_alone_too_early_to_judge_still_says_so() -> None:
    findings = with_the_zone([cast(MAGE, ZONE, 250)], second=42)
    assert the(findings, SPIKES_ID).evidence[0].endswith(
        "Anti-Magic Zone (Frost Mage, Bríala): not judged, its base cooldown reaches before the "
        "fight's first second"
    )


def test_a_cooldown_whose_window_reaches_before_the_fight_is_not_judged() -> None:
    findings = spikes([*steady(300), *burst(42)], [FILLER, cast(DRUID, TRANQUILITY, 250)])
    assert UNANSWERED_ID not in [one.id for one in findings]
    assert the(findings, SPIKES_ID).evidence == (
        "0:42 to 0:47, the heaviest (11.0 times the median): nothing pressed, and no answer was "
        "shown ready; Tranquility (Restoration Druid, Emberkin): not judged, its base cooldown "
        "reaches before the fight's first second",
    )


def test_on_a_raid_boss_a_cooldown_the_game_gave_back_is_held_ready_early_in_the_pull() -> None:
    """The same moment as above, read with a length: Tranquility is 180 s.

    Without one, as on a key, the moment stays what the test above pins.
    """
    damage, casts = [*steady(300), *burst(42)], [FILLER, cast(DRUID, TRANQUILITY, 250)]
    findings = spikes(damage, casts, given_back_seconds=TRANQUILITY.cooldown_seconds)
    assert the(findings, SPIKES_ID).evidence == (
        "0:42 to 0:47, the heaviest (11.0 times the median): nothing pressed; ready: "
        "Tranquility (Restoration Druid, Emberkin)",
    )
    assert UNANSWERED_ID in [one.id for one in findings]
    longer = spikes(damage, casts, given_back_seconds=TRANQUILITY.cooldown_seconds + 1)
    assert UNANSWERED_ID not in [one.id for one in longer]


def test_on_a_raid_boss_the_detail_says_which_cooldowns_are_judged_all_the_same() -> None:
    casts = [FILLER, cast(DRUID, TRANQUILITY, 5), cast(WARRIOR, RALLYING, 100)]
    findings = spikes([*steady(300), *burst(200)], casts, given_back_seconds=95.0)
    assert (
        "and that base cooldown reached back no further than the fight's first second. On a raid "
        "boss a cooldown whose base is 95 seconds or more is judged from the pull's first second "
        "all the same, because the game gives those back between two pulls: a length measured on "
        "logs of repeated pulls, not a rule the game states, so on the first pull at a boss, or "
        "after a pull of a few seconds, it can read ready a button that was not. Talents that "
        "shorten a cooldown"
    ) in the(findings, UNANSWERED_ID).detail


def test_on_a_raid_boss_the_detail_sets_the_reading_before_a_first_press_apart() -> None:
    """That one reading can be wrong, so "never invented" alone would deny the sentence above it."""
    casts = [FILLER, cast(DRUID, TRANQUILITY, 5), cast(WARRIOR, RALLYING, 100)]
    findings = spikes([*steady(300), *burst(200)], casts, given_back_seconds=95.0)
    assert (
        " Talents that shorten a cooldown are not modelled, a second charge reads as not ready, "
        "and a cooldown never pressed in the log read for the fight is not seen at all, so, that "
        "reading before a cooldown's first press of the pull aside, ready is understated, never "
        "invented. One that reduces magic damage only"
    ) in the(findings, UNANSWERED_ID).detail


def test_a_press_before_a_keys_first_pull_prints_no_negative_clock() -> None:
    """A key's casts are read from the fight's start, its clock from the first pull's."""
    findings = spikes(
        [*steady(300), *burst(42)], [FILLER, cast(DRUID, TRANQUILITY, -20)], setting="run"
    )
    assert the(findings, SPIKES_ID).evidence == (
        "0:42 to 0:47, the heaviest (11.0 times the median): nothing pressed, and no answer was "
        "shown ready; Tranquility (Restoration Druid, Emberkin): pressed before the run's first "
        "second, within its base cooldown of 3:00",
    )


def test_a_cooldown_never_pressed_all_fight_is_not_seen_at_all() -> None:
    findings = spikes([*steady(300), *burst(200)], [FILLER])
    assert the(findings, SPIKES_ID).evidence == (
        "3:20 to 3:25, the heaviest (11.0 times the median): nothing pressed, and no answer was "
        "shown ready",
    )


def test_a_holder_dead_when_the_window_opens_is_not_counted_ready() -> None:
    died = Death(player_name=DRUID.name, actor_id=DRUID.actor_id, timestamp_ms=at(190),
                 killing_blow="Venom Bolt")
    casts = [FILLER, cast(DRUID, TRANQUILITY, 5)]
    findings = spikes([*steady(300), *burst(200)], casts, deaths=(died,))
    assert UNANSWERED_ID not in [one.id for one in findings]
    assert the(findings, SPIKES_ID).evidence[0].endswith(
        "Tranquility (Restoration Druid, Emberkin): its holder was dead"
    )


def test_a_holder_whose_only_cast_since_their_death_is_its_echo_is_still_dead() -> None:
    died = Death(player_name=DRUID.name, actor_id=DRUID.actor_id, timestamp_ms=at(150),
                 killing_blow="Venom Bolt")
    casts = [FILLER, cast(DRUID, TRANQUILITY, 5), cast(DRUID, SWIFTNESS, 151)]
    findings = spikes([*steady(300), *burst(200)], casts, deaths=(died,))
    assert UNANSWERED_ID not in [one.id for one in findings]
    assert the(findings, SPIKES_ID).evidence[0].endswith(
        "Tranquility (Restoration Druid, Emberkin): its holder was dead"
    )


def test_a_cast_after_a_death_is_the_sign_of_life_that_brings_a_holder_back() -> None:
    died = Death(player_name=DRUID.name, actor_id=DRUID.actor_id, timestamp_ms=at(150),
                 killing_blow="Venom Bolt")
    casts = [FILLER, cast(DRUID, TRANQUILITY, 5), cast(DRUID, SWIFTNESS, 180)]
    findings = spikes([*steady(300), *burst(200)], casts, deaths=(died,))
    assert UNANSWERED_ID in [one.id for one in findings]


def test_the_title_counts_every_state_that_occurred_in_a_fixed_order() -> None:
    damage = [*steady(540), *burst(100, per_second=3000), *burst(300, per_second=2000),
              *burst(450, per_second=1500)]
    casts = [FILLER, cast(DRUID, TRANQUILITY, 98), cast(WARRIOR, RALLYING, 60)]
    findings = spikes(damage, casts, span=NINE_MINUTES)
    assert the(findings, SPIKES_ID).title == (
        "3 heaviest moments: 1 answered, 2 unanswered while cooldowns were ready"
    )
    assert the(findings, SPIKES_ID).confidence is Confidence.DERIVED
    assert [line.split(",")[0] for line in the(findings, SPIKES_ID).evidence] == [
        "1:40 to 1:45", "5:00 to 5:05", "7:30 to 7:35",
    ]
    assert "the second heaviest" in the(findings, SPIKES_ID).evidence[1]


def test_a_run_read_without_casts_says_so() -> None:
    findings = spikes([*steady(300), *burst(200)], [], setting="run")
    assert [(one.id, one.title, one.detail) for one in findings] == [(
        UNAVAILABLE_ID, NOT_JUDGED_TITLE,
        "This run was read without its casts, so no press of any cooldown can be seen.",
    )]
    assert findings[0].confidence is Confidence.MEASURED


def test_a_group_holding_no_answer_says_so() -> None:
    findings = spikes([*steady(300), *burst(200)], [FILLER], answers=())
    assert [(one.id, one.title) for one in findings] == [(UNAVAILABLE_ID, NOT_JUDGED_TITLE)]
    assert "whole group's damage" in findings[0].detail


def test_a_median_of_nothing_names_no_multiple() -> None:
    findings = spikes(burst(200), [FILLER, cast(DRUID, TRANQUILITY, 200)])
    assert the(findings, SPIKES_ID).evidence == (
        "3:20 to 3:25, the heaviest (most of this fight's 5-second windows in combat took no "
        "damage): answered by Tranquility (Restoration Druid, Emberkin)",
    )


def test_no_title_detail_or_evidence_carries_a_raw_damage_figure() -> None:
    damage = [*steady(540, per_second=40_000), *burst(100, per_second=900_000),
              *burst(300, per_second=500_000)]
    casts = [FILLER, cast(DRUID, TRANQUILITY, 98), cast(WARRIOR, RALLYING, 60)]
    for finding in spikes(damage, casts, span=NINE_MINUTES):
        for text in (finding.title, finding.detail, *finding.evidence):
            assert not re.search(r"\d{1,3}(,\d{3})+|\d{4,}", text), text


def test_heaviest_first_ranking_and_clock_order_are_independent() -> None:
    damage = [*steady(540), *burst(100, per_second=1500), *burst(300, per_second=3000),
              *burst(450, per_second=2000)]
    moments = heaviest_moments(
        damage, frozenset({MAGE.actor_id}), NINE_MINUTES, (NINE_MINUTES,)
    )
    starts = [((one.start_ms - ORIGIN) // 1000, one.rank) for one in moments]
    assert starts == [(100, 3), (300, 1), (450, 2)]
    casts = [FILLER, cast(DRUID, TRANQUILITY, 98), cast(WARRIOR, RALLYING, 60)]
    findings = spikes(damage, casts, span=NINE_MINUTES)
    evidence_starts = [line.split(",")[0] for line in the(findings, SPIKES_ID).evidence]
    assert evidence_starts == ["1:40 to 1:45", "5:00 to 5:05", "7:30 to 7:35"]
    assert "the third heaviest" in the(findings, SPIKES_ID).evidence[0]
    assert "the heaviest" in the(findings, SPIKES_ID).evidence[1]
    assert "the second heaviest" in the(findings, SPIKES_ID).evidence[2]


def test_exact_detail_text_of_spikes_findings() -> None:
    findings = spikes([*steady(300), *burst(200)], [FILLER])
    assert the(findings, SPIKES_ID).detail == (
        "The damage the group's players took, each hit counted as what reached health plus what "
        "a shield absorbed, less any damage past death, summed over rolling 5-second windows. One "
        "moment is ranked per started 3 minutes of the fight, heaviest first and never "
        "overlapping, and a window counts only at 2 times the median 5-second window or above, "
        "the median taken over the fight's windows spent in combat. A healing or group-wide "
        "defensive cooldown answers a moment when it was pressed from 10 seconds before the "
        "window opened to its close. A cooldown never pressed in the log read for the fight is "
        "not seen, so it is not listed."
    )
    unanswered_casts = [FILLER, cast(DRUID, TRANQUILITY, 5), cast(WARRIOR, RALLYING, 100)]
    findings = spikes([*steady(300), *burst(200)], unanswered_casts)
    assert the(findings, UNANSWERED_ID).detail == (
        "Judged for the group, never for one healer: the group may have planned this moment for a "
        "cooldown that came later. A cooldown reads as ready when its holder pressed it somewhere "
        "in the log read for this fight, had not pressed it within its base cooldown before the "
        "window opened, was alive, and that base cooldown reached back no further than the "
        "fight's first second. Talents that shorten a cooldown are not modelled, a second charge "
        "reads as not ready, and a cooldown never pressed in the log read for the fight is not "
        "seen at all, so ready is understated, never invented. One that reduces magic damage "
        "only, such as Anti-Magic Zone, answers a moment it was pressed for and is never counted "
        "as ready here, because this reading does not tell magic damage from physical. The "
        "10-second lead and the floor of 2 times the median are chosen numbers, not measured ones."
    )
    findings = spikes([*steady(300), *burst(100, per_second=90)], [FILLER])
    assert the(findings, UNAVAILABLE_ID).detail == (
        "No 5-second window of this fight spent in combat reached 2 times the median of those "
        "windows, so none is presented as a heavy moment."
    )


def test_a_fight_whose_windows_took_no_damage_says_so_rather_than_naming_a_median() -> None:
    """Every window totals zero, so every one sits at 2 times a median of zero: none fell short."""
    unfelt = [hit(MAGE.actor_id, second, 0) for second in range(300)]
    findings = spikes([*unfelt, *(hit(PET, 100 + one, 50_000) for one in range(5))], [FILLER])
    assert [(one.id, one.title, one.detail) for one in findings] == [(
        UNAVAILABLE_ID,
        "No moment of this fight was heavy enough to rank",
        "No 5-second window of this fight spent in combat took any damage that reached health "
        "or a shield, so no moment is ranked.",
    )]


def test_a_run_too_short_for_one_whole_window_says_no_window_took_damage() -> None:
    findings = spikes(burst(0, length=4), [FILLER], span=span_of(4), setting="run")
    assert [(one.id, one.detail) for one in findings] == [(
        UNAVAILABLE_ID,
        "No 5-second window of this run spent in combat took any damage that reached health "
        "or a shield, so no moment is ranked.",
    )]


def test_one_title_can_count_all_three_states() -> None:
    damage = [*steady(540), *burst(100, per_second=3000), *burst(300, per_second=2000),
              *burst(450, per_second=1500)]
    casts = [FILLER, cast(DRUID, TRANQUILITY, 98), cast(WARRIOR, RALLYING, 60),
             cast(DRUID, TRANQUILITY, 400), cast(WARRIOR, RALLYING, 400)]
    findings = spikes(damage, casts, span=NINE_MINUTES)
    assert the(findings, SPIKES_ID).title == (
        "3 heaviest moments: 1 answered, 1 unanswered while cooldowns were ready, "
        "1 unanswered with no answer shown ready"
    )
    assert the(findings, SPIKES_ID).evidence[2] == (
        "7:30 to 7:35, the third heaviest (16.0 times the median): nothing pressed, and no "
        "answer was shown ready; Tranquility (Restoration Druid, Emberkin): pressed at 6:40, "
        "within its base cooldown of 3:00; Rallying Cry (Arms Warrior, Stonewake): pressed at "
        "6:40, within its base cooldown of 3:00"
    )


def test_one_moment_per_started_three_minutes() -> None:
    damage = [*steady(300), *burst(50, per_second=2000), *burst(250, per_second=1500)]
    moments = heaviest_moments(
        damage, frozenset({MAGE.actor_id}), FIVE_MINUTES, (FIVE_MINUTES,)
    )
    assert len(moments) == 2


def test_ordinal_suffixes_for_ranks_above_ten() -> None:
    from wowperf.domain.analysis.spikes import _ordinal
    assert _ordinal(1) == ""
    assert _ordinal(2) == "second "
    assert _ordinal(10) == "tenth "
    assert _ordinal(11) == "11th "
    assert _ordinal(12) == "12th "
    assert _ordinal(13) == "13th "
    assert _ordinal(21) == "21st "
    assert _ordinal(22) == "22nd "
    assert _ordinal(23) == "23rd "
    assert _ordinal(24) == "24th "

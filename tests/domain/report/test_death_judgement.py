# ABOUTME: What a death card says of how the player died: the class, the speed, one sentence of
# ABOUTME: figures, and what hit them ability by ability. Read off `build_deaths` on small runs.

import pytest

from tests.domain.report.test_build_deaths import a_loaded_with, a_player
from tests.domain.report.test_build_frame import FETCHED, NO_CONSUMABLES, NO_DEFENSIVES
from tests.domain.report.test_night_build import a_night
from wowperf.domain.events import DamageTakenEvent, Death, HealingEvent, HealthSample
from wowperf.domain.model import LoadedRun
from wowperf.domain.report.build import build_report
from wowperf.domain.report.deaths import build_deaths
from wowperf.domain.report.model import Badge, DeathCard
from wowperf.domain.report.raid_build import build_raid_report
from wowperf.domain.season import Roles

LIFE = 100_000
DIES_AT = 60_000
VENOM = 1
ACID = 2
ROAR = 3
BITE = 4
STING = 5
NAMES = {
    0: "Unknown Ability", VENOM: "Venom Bolt", ACID: "Acid Pool", ROAR: "Frigid Roar",
    BITE: "Bite", STING: "Sting",
}
DERIVED = Badge(label="derived", tint="badge-derived")


def died(at_ms: int = DIES_AT, *, actor: int = 1, ability: int = VENOM) -> Death:
    return Death(
        player_name="Stonewake", actor_id=actor, timestamp_ms=at_ms, killing_blow="Venom Bolt",
        killing_blow_id=ability, pull_index=0,
    )


def hit(
    at_ms: int, health: int, ability: int = VENOM, *, absorbed: int = 0, overkill: int = 0
) -> DamageTakenEvent:
    return DamageTakenEvent(
        actor_id=1, ability_id=ability, ability_name=NAMES[ability], amount=health + absorbed,
        timestamp_ms=at_ms, health_damage=health, absorbed=absorbed, overkill=overkill,
    )


def healed(at_ms: int, amount: int, *, absorbed: bool = False) -> HealingEvent:
    return HealingEvent(
        actor_id=1, source_id=2, ability_id=7, ability_name="Rejuvenation", amount=amount,
        timestamp_ms=at_ms, absorbed=absorbed,
    )


def reading(at_ms: int = 1_000, hit_points: int = LIFE) -> HealthSample:
    """Before the run-up by default, so that it gives the maximum life and no first reading."""
    return HealthSample(
        actor_id=1, timestamp_ms=at_ms, hit_points=hit_points, max_hit_points=LIFE
    )


def a_run_of(
    *hits: DamageTakenEvent,
    deaths: tuple[Death, ...] | None = None,
    healing: tuple[HealingEvent, ...] = (),
    readings: tuple[HealthSample, ...] | None = None,
) -> LoadedRun:
    return a_loaded_with((died(),) if deaths is None else deaths, hits).model_copy(update={
        "healing": healing,
        "health_samples": (reading(),) if readings is None else readings,
    })


def cards_of(loaded: LoadedRun, *, trimmed: bool = False) -> tuple[DeathCard, ...]:
    return build_deaths(loaded, NO_DEFENSIVES, NO_CONSUMABLES, trimmed=trimmed)


def card_of(loaded: LoadedRun, *, trimmed: bool = False) -> DeathCard:
    (card,) = cards_of(loaded, trimmed=trimmed)
    return card


ONE_CLASS_EACH = (
    ((hit(DIES_AT, 10_000, overkill=LIFE),), "scripted", "Lethal mechanic", ""),
    ((hit(DIES_AT, 80_000),), "one_shot", "One-shot", ""),
    ((hit(59_100, 50_000), hit(DIES_AT, 30_000)), "under_one", "In under 1 s", "2 hits in 0.9 s"),
    (
        (hit(58_800, 50_000), hit(DIES_AT, 30_000)),
        "one_to_three", "In 1 to 3 s", "2 hits in 1.2 s",
    ),
    ((hit(56_000, 50_000), hit(DIES_AT, 30_000)), "over_three", "In over 3 s", "2 hits in 4.0 s"),
    ((), "unjudged", "Not judged", ""),
)


@pytest.mark.parametrize("trimmed", [False, True])
@pytest.mark.parametrize(("hits", "death_class", "label", "speed"), ONE_CLASS_EACH)
def test_a_card_says_how_the_death_came_and_how_fast(
    hits: tuple[DamageTakenEvent, ...], death_class: str, label: str, speed: str, trimmed: bool
) -> None:
    card = card_of(a_run_of(*hits), trimmed=trimmed)

    assert (card.death_class, card.class_label, card.speed) == (death_class, label, speed)
    assert card.class_badge == DERIVED


def test_a_life_taken_by_one_hit_has_a_speed_with_no_time() -> None:
    # Under eighty percent of a life, so a burst and not a one-shot.
    assert card_of(a_run_of(hit(DIES_AT, 75_000))).speed == "1 hit"


def test_hits_whose_time_rounds_to_no_tenth_landed_at_the_same_instant() -> None:
    at_once = a_run_of(hit(59_951, 30_000), hit(59_960, 20_000), hit(DIES_AT, 30_000))
    a_tenth = a_run_of(hit(59_950, 30_000), hit(59_960, 20_000), hit(DIES_AT, 30_000))

    assert card_of(at_once).speed == "3 hits at the same instant"
    assert card_of(a_tenth).speed == "3 hits in 0.1 s"


def test_a_life_is_not_read_back_past_the_player_s_latest_death_before_this_one() -> None:
    hits = (hit(54_000, 60_000), hit(DIES_AT, 40_000))
    # Listed out of order, as a stream may list them.
    own = a_run_of(*hits, deaths=(died(55_000), died(40_000), died()))
    another_s = a_run_of(*hits, deaths=(died(55_000, actor=2), died()))

    assert cards_of(own)[-1].speed == ""
    assert cards_of(another_s)[-1].speed == "2 hits in 6.0 s"


def test_the_sentence_holds_the_first_reading_the_blow_the_life_taken_and_what_was_received(
) -> None:
    card = card_of(a_run_of(
        hit(52_000, 95_000, ACID, absorbed=16_000), hit(DIES_AT, 31_000),
        healing=(healed(55_000, 30_000), healed(56_000, 8_000),
                 healed(52_000, 12_000, absorbed=True)),
        readings=(reading(50_400, 84_000), reading(53_000, 20_000)),
    ))

    assert card.sentence == (
        "Health was at 84% 9.6 s before the death. "
        "The killing blow took what was left: 31%. "
        "In 10 seconds: 142% of a life taken, shields included. "
        "Healing received: 38%, shields: 12%."
    )
    assert card.sentence_badge == DERIVED


def test_the_sentence_leaves_the_first_reading_out_where_the_run_up_holds_none() -> None:
    assert card_of(a_run_of(hit(DIES_AT, 80_000))).sentence == (
        "The killing blow took what was left: 80%. "
        "In 10 seconds: 80% of a life taken, shields included. "
        "Healing received: 0%, shields: 0%."
    )


def test_the_sentence_names_no_blow_that_is_unknown_or_took_no_health() -> None:
    unknown = card_of(a_run_of(hit(DIES_AT, 50_000), deaths=(died(ability=0),)))
    soaked = card_of(a_run_of(hit(59_000, 50_000, ACID), hit(DIES_AT, 0, absorbed=9_000)))

    assert "In 10 seconds: 50%" in unknown.sentence
    assert "killing blow" not in unknown.sentence
    assert "In 10 seconds: 59%" in soaked.sentence
    assert "killing blow" not in soaked.sentence


def test_a_run_up_with_no_hit_says_only_what_was_received() -> None:
    card = card_of(a_run_of(healing=(healed(55_000, 38_000),)))

    assert card.sentence == "Healing received: 38%, shields: 0%."


def test_a_share_under_one_percent_is_not_written_as_none() -> None:
    card = card_of(a_run_of(healing=(healed(55_000, 999), healed(56_000, 1_000, absorbed=True))))

    assert card.sentence == "Healing received: under 1%, shields: 1%."


def test_with_nothing_to_state_there_is_no_sentence_and_no_badge() -> None:
    quiet = card_of(a_run_of())
    # Hits and heals, and no life to set them against.
    unread = card_of(a_run_of(
        hit(DIES_AT, 80_000), healing=(healed(55_000, 38_000),), readings=()
    ))

    assert (quiet.sentence, quiet.sentence_badge) == ("", None)
    assert (unread.sentence, unread.sentence_badge) == ("", None)


def test_what_hit_lists_the_ability_that_took_most_of_the_end_first() -> None:
    table = card_of(a_run_of(
        hit(52_000, 50_000), hit(53_000, 5_000, ROAR), hit(53_500, 500, BITE),
        hit(58_000, 20_000), hit(59_000, 10_000), hit(59_500, 30_000, ACID, absorbed=10_000),
        hit(DIES_AT, 30_000),
    )).what_hit

    assert table is not None
    # The last of the life is the two hits the speed counts: 30,000 and 40,000.
    assert [
        (row.ability, row.ability_id, row.hits, row.largest, row.taken, row.width, row.last)
        for row in table.rows
    ] == [
        ("Acid Pool", ACID, 1, "40%", "40%", 36.4, "40%"),
        ("Venom Bolt", VENOM, 4, "50%", "110%", 100.0, "30%"),
        ("Frigid Roar", ROAR, 1, "5%", "5%", 4.5, ""),
    ]
    assert table.has_last
    assert table.small_note == "1 other ability took under 1% of a life."
    assert table.badge == DERIVED


def test_what_hit_counts_several_small_abilities_and_says_nothing_of_none() -> None:
    big = (hit(59_000, 30_000, ACID), hit(DIES_AT, 50_000))
    several = card_of(a_run_of(hit(52_000, 500, BITE), hit(53_000, 999, STING), *big)).what_hit
    none = card_of(a_run_of(*big)).what_hit

    assert several is not None and none is not None
    assert several.small_note == "2 other abilities took under 1% of a life each."
    assert none.small_note == ""


def test_the_end_of_a_one_shot_is_its_killing_blow_alone() -> None:
    table = card_of(a_run_of(
        hit(52_000, 10_000), hit(55_000, 20_000, ACID), hit(DIES_AT, 80_000)
    )).what_hit

    assert table is not None
    assert [(row.ability, row.taken, row.last) for row in table.rows] == [
        ("Venom Bolt", "90%", "80%"), ("Acid Pool", "20%", ""),
    ]


def test_the_end_of_a_one_shot_and_its_sentence_are_the_blow_the_class_was_read_from() -> None:
    # Two hits of the killing ability at one instant. Only the first, with its
    # overkill, is a one-shot: the second alone would not be.
    card = card_of(a_run_of(
        hit(55_000, 20_000, ACID), hit(DIES_AT, 30_000, overkill=60_000), hit(DIES_AT, 40_000)
    ))

    assert card.death_class == "one_shot"
    assert "The killing blow took what was left: 30%." in card.sentence
    assert card.what_hit is not None
    assert [(row.ability, row.taken, row.last) for row in card.what_hit.rows] == [
        ("Venom Bolt", "70%", "30%"), ("Acid Pool", "20%", ""),
    ]


def test_the_end_of_a_lethal_mechanic_is_its_killing_blow_alone() -> None:
    card = card_of(a_run_of(
        hit(52_000, 30_000), hit(55_000, 20_000, ACID), hit(DIES_AT, 10_000, overkill=LIFE)
    ))

    assert card.death_class == "scripted"
    assert card.what_hit is not None
    assert [(row.ability, row.last) for row in card.what_hit.rows] == [
        ("Venom Bolt", "10%"), ("Acid Pool", ""),
    ]


def test_a_killing_blow_that_took_nothing_leaves_what_hit_no_end() -> None:
    # A life of overkill and no health taken: an earlier hit of the same ability
    # is not the blow, and must not be written as the end.
    table = card_of(a_run_of(
        hit(52_000, 30_000), hit(55_000, 20_000, ACID), hit(DIES_AT, 0, overkill=LIFE)
    )).what_hit

    assert table is not None
    assert not table.has_last
    assert [row.last for row in table.rows] == ["", ""]


def test_what_hit_has_no_end_where_the_death_has_no_speed() -> None:
    table = card_of(a_run_of(hit(52_000, 20_000, ACID), hit(DIES_AT, 10_000))).what_hit

    assert table is not None
    assert not table.has_last
    assert [(row.ability, row.last) for row in table.rows] == [
        ("Acid Pool", ""), ("Venom Bolt", ""),
    ]


def test_an_ability_the_log_did_not_name_has_no_icon_id_in_what_hit() -> None:
    table = card_of(a_run_of(hit(52_000, 20_000, 0), hit(DIES_AT, 10_000))).what_hit

    assert table is not None
    assert [(row.ability, row.ability_id) for row in table.rows] == [
        ("Unknown Ability", None), ("Venom Bolt", VENOM),
    ]


def test_what_hit_is_left_off_where_it_would_say_nothing_more() -> None:
    two = (hit(59_000, 40_000, ACID), hit(DIES_AT, 40_000))

    assert card_of(a_run_of(*two)).what_hit is not None
    assert card_of(a_run_of(*two), trimmed=True).what_hit is None
    assert card_of(a_run_of(*two, readings=())).what_hit is None
    # One ability alone hit: the other took neither health nor a shield, or came too early.
    assert card_of(a_run_of(hit(59_000, 0, ACID), hit(DIES_AT, 80_000))).what_hit is None
    assert card_of(a_run_of(hit(49_000, 40_000, ACID), hit(DIES_AT, 80_000))).what_hit is None
    assert card_of(a_run_of(hit(59_000, 0, ACID), hit(DIES_AT, 0))).what_hit is None
    # Two abilities, and neither took enough to be a row.
    assert card_of(a_run_of(hit(59_000, 500, ACID), hit(DIES_AT, 500))).what_hit is None


def test_one_listed_ability_beside_a_small_one_is_still_a_table() -> None:
    # Two abilities hit, so the heading does not say it all: one row, and the note.
    table = card_of(a_run_of(hit(59_000, 500, BITE), hit(DIES_AT, 80_000))).what_hit

    assert table is not None
    assert [row.ability for row in table.rows] == ["Venom Bolt"]
    assert table.small_note == "1 other ability took under 1% of a life."


def test_a_trimmed_card_carries_no_sentence_since_its_run_up_is_not_read() -> None:
    loaded = a_run_of(hit(DIES_AT, 80_000), readings=(reading(55_000),))

    assert card_of(loaded).sentence != ""
    card = card_of(loaded, trimmed=True)
    assert (card.sentence, card.sentence_badge) == ("", None)


TWICE_IN_FOUR_SECONDS = (died(56_000), died())


def test_the_sentence_counts_only_what_came_after_the_player_s_previous_death() -> None:
    loaded = a_run_of(
        hit(52_000, 90_000, ACID), hit(56_000, 10_000, ACID), hit(58_000, 20_000, ACID),
        hit(DIES_AT, 30_000),
        deaths=TWICE_IN_FOUR_SECONDS,
        healing=(healed(53_000, 40_000), healed(54_000, 9_000, absorbed=True),
                 healed(57_000, 5_000), healed(58_000, 2_000, absorbed=True)),
        readings=(reading(51_000, 95_000), reading(57_500, 60_000)),
    )

    assert cards_of(loaded)[-1].sentence == (
        "Health was at 60% 2.5 s before the death. "
        "The killing blow took what was left: 30%. "
        "In the 4.0 seconds since the previous death: 50% of a life taken, shields included. "
        "Healing received: 5%, shields: 2%."
    )


def test_a_previous_death_before_the_run_up_or_another_player_s_changes_no_sentence() -> None:
    hits = (hit(52_000, 60_000, ACID), hit(DIES_AT, 30_000))
    for earlier in (died(50_000), died(56_000, actor=2)):
        card = cards_of(a_run_of(*hits, deaths=(earlier, died())))[-1]
        assert "In 10 seconds: 90% of a life taken" in card.sentence


def test_what_hit_reads_only_the_blows_after_the_player_s_previous_death() -> None:
    table = cards_of(a_run_of(
        hit(52_000, 90_000, ROAR), hit(56_000, 10_000, ACID), hit(58_000, 20_000, ACID),
        hit(DIES_AT, 30_000), deaths=TWICE_IN_FOUR_SECONDS,
    ))[-1].what_hit

    assert table is not None
    assert [(row.ability, row.hits, row.taken) for row in table.rows] == [
        ("Venom Bolt", 1, "30%"), ("Acid Pool", 1, "20%"),
    ]


def test_the_events_and_the_curve_are_not_cut_at_the_previous_death() -> None:
    hits = (hit(52_000, 60_000, ACID), hit(DIES_AT, 30_000))
    cut = cards_of(a_run_of(*hits, deaths=TWICE_IN_FOUR_SECONDS))[-1]
    whole = card_of(a_run_of(*hits))

    assert cut.sentence != whole.sentence
    assert [row.seconds_before for row in cut.timeline] == ["8.0 s", "0.0 s"]
    assert cut.health_curve is not None and whole.health_curve is not None
    # The shaded end is the speed's, which no hit before the previous death counts in.
    assert cut.health_curve.zone is None and whole.health_curve.zone is not None
    # A point holds its rows, whose ids are their own card's.
    assert [point.label for point in cut.health_curve.moments] == [
        point.label for point in whole.health_curve.moments
    ]
    own = {"zone": None, "moments": ()}
    assert cut.health_curve.model_copy(update=own) == whole.health_curve.model_copy(update=own)


def class_methods(methods: tuple[str, ...]) -> list[str]:
    return [line for line in methods if "How a death came" in line]


def test_a_key_s_provenance_says_how_the_class_is_read_when_it_has_a_card() -> None:
    with_a_death = build_report(
        a_run_of(hit(DIES_AT, 80_000)), (), None, None, a_player(), None, FETCHED,
        NO_DEFENSIVES, NO_CONSUMABLES,
    )
    without = build_report(
        a_run_of(deaths=()), (), None, None, a_player(), None, FETCHED, NO_DEFENSIVES,
        NO_CONSUMABLES,
    )

    (method,) = class_methods(with_a_death.provenance.methods)
    for words in (
        "a whole life of overkill", "80% of a life", "70% of a life", "last 3 seconds",
        "over 3 s", "under 1 s", "60 seconds", "Not judged",
    ):
        assert words in method
    assert class_methods(without.provenance.methods) == []


def test_a_raid_pull_s_provenance_says_it_of_full_cards_and_not_of_trimmed_ones() -> None:
    """A trimmed card draws no class, and a trimmed night is held to a budget."""
    loaded = a_night(bosses=(1,)).loaded[0].loaded[0]

    def methods(*, trimmed: bool) -> tuple[str, ...]:
        report = build_raid_report(
            loaded, (), loaded.encounter.players[0], None, FETCHED, NO_DEFENSIVES,
            NO_CONSUMABLES, Roles(), trimmed=trimmed,
        )
        assert report.deaths
        return report.provenance.methods

    assert len(class_methods(methods(trimmed=False))) == 1
    assert methods(trimmed=True) == ()

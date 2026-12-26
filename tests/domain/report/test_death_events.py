# ABOUTME: The event list of a death card: which events get a row, how heals are grouped into runs,
# ABOUTME: what each row took or gave as a share of a life, and what its panel opens on.

from tests.domain.report.test_build_deaths import a_player
from tests.domain.report.test_build_frame import NO_CONSUMABLES, NO_DEFENSIVES, a_pull, a_run
from tests.domain.report.test_death_judgement import ACID, DIES_AT, LIFE, died, hit, reading
from wowperf.domain.auras import Aura, AuraBand, PlayerAuras
from wowperf.domain.events import CastEvent, DamageTakenEvent, HealingEvent, HealthSample
from wowperf.domain.model import LoadedRun
from wowperf.domain.report.deaths import NO_TIMELINE_EVENT, build_deaths
from wowperf.domain.report.health_curve import curve_x
from wowperf.domain.report.model import Badge, DeathCard, RecapRow, Tooltip
from wowperf.domain.report.tooltip import NO_OVERHEAL_FIELD

EMBERKIN = 2
BRIALA = 3
STRANGER = 99
"""An actor the roster does not hold, as a creature that heals is."""

REJUVENATION = (7, "Rejuvenation")
RIPTIDE = (8, "Riptide")
WAVE = (9, "Healing Wave")
MEND = (10, "Mend")
SHIELD = (17, "Power Word: Shield")


def heal(
    at_ms: int, amount: int, ability: tuple[int, str] = REJUVENATION, source: int = EMBERKIN
) -> HealingEvent:
    return HealingEvent(
        actor_id=1, source_id=source, ability_id=ability[0], ability_name=ability[1],
        amount=amount, timestamp_ms=at_ms,
    )


def soak(at_ms: int, amount: int, source: int = EMBERKIN) -> HealingEvent:
    return heal(at_ms, amount, SHIELD, source).model_copy(update={"absorbed": True})


def press(at_ms: int, name: str = "Icebound Fortitude") -> CastEvent:
    return CastEvent(actor_id=1, ability_id=48792, ability_name=name, timestamp_ms=at_ms)


COVERED = PlayerAuras(actor_id=1, on_self=(
    Aura(ability_id=48792, name="Icebound Fortitude", total_uptime_ms=3_000, uses=1,
         bands=(AuraBand(start_ms=56_000, end_ms=59_000),)),
))


def a_card(
    *healing: HealingEvent,
    hits: tuple[DamageTakenEvent, ...] = (),
    casts: tuple[CastEvent, ...] = (),
    auras: tuple[PlayerAuras, ...] = (),
    readings: tuple[HealthSample, ...] = (reading(),),
    trimmed: bool = False,
) -> DeathCard:
    players = (a_player(), a_player(EMBERKIN, "Emberkin"), a_player(BRIALA, "Bríala"))
    loaded = LoadedRun(
        run=a_run(players=players, pulls=(a_pull(0, 0, 120_000),)),
        deaths=(died(),), damage_taken=hits, healing=healing, casts=casts, auras=auras,
        health_samples=readings,
    )
    (card,) = build_deaths(loaded, NO_DEFENSIVES, NO_CONSUMABLES, trimmed=trimmed)
    return card


def said(row: RecapRow) -> tuple[Tooltip, list[tuple[str, str]]]:
    assert row.tooltip is not None
    return row.tooltip, [(line.label, line.value) for line in row.tooltip.lines]


THREE_HEALS_AND_A_SOAK = (
    heal(55_800, 4_100), heal(56_000, 2_000, RIPTIDE, BRIALA), soak(56_500, 12_000),
    heal(56_900, 800, WAVE, BRIALA),
)


def test_heals_and_soaks_between_two_hits_are_one_row() -> None:
    card = a_card(
        *THREE_HEALS_AND_A_SOAK, hits=(hit(52_000, 60_000), hit(DIES_AT, 40_000)),
    )

    assert [row.kind for row in card.timeline] == ["hit", "heals", "hit"]
    row = card.timeline[1]
    assert (row.seconds_before, row.ability, row.share, row.detail, row.health) == (
        "4.2 – 3.1 s",
        "Healing received",
        "+6.9%",
        "3 heals from 2 players: Rejuvenation +4.1%, Riptide +2.0%, Healing Wave +0.8%"
        " · shields soaked 12,000",
        "47%",
    )
    assert (row.ability_id, row.health_percent) == (None, 47)


def test_a_run_s_panel_lists_each_heal_and_each_soak_with_who_cast_it() -> None:
    row = a_card(*THREE_HEALS_AND_A_SOAK, hits=(hit(52_000, 60_000, ACID),)).timeline[1]

    tooltip, lines = said(row)
    assert lines == [
        ("Before the death", "4.2 – 3.1 s"),
        ("Health after", "47%"),
        ("Rejuvenation, from Emberkin", "+4,100"),
        ("Riptide, from Bríala", "+2,000"),
        ("Power Word: Shield, from Emberkin", "12,000 soaked"),
        ("Healing Wave, from Bríala", "+800"),
    ]
    assert tooltip.note == NO_OVERHEAL_FIELD
    assert row.heading == "Healing received"


def test_a_run_names_its_three_largest_abilities_each_summed_over_its_heals() -> None:
    row = a_card(
        heal(55_000, 3_000), heal(55_100, 1_000, MEND), heal(55_200, 5_000, RIPTIDE),
        heal(55_300, 4_000, WAVE), heal(55_400, 3_000),
    ).timeline[0]

    assert row.detail == (
        "5 heals from 1 player: Rejuvenation +6.0%, Riptide +5.0%, Healing Wave +4.0%"
    )


def test_a_run_does_not_count_a_source_off_the_roster_as_a_player() -> None:
    mixed = a_card(heal(55_000, 3_000), heal(55_100, 2_000, source=STRANGER)).timeline[0]
    unknown = a_card(
        heal(55_000, 3_000, source=STRANGER), heal(55_100, 2_000, source=STRANGER)
    ).timeline[0]

    assert mixed.detail.startswith("2 heals from 1 player and an unknown source: ")
    assert unknown.detail.startswith("2 heals from an unknown source: ")


def test_a_run_whose_ends_read_the_same_tenth_is_written_as_one_instant() -> None:
    row = a_card(heal(55_800, 4_000), heal(55_810, 2_000, RIPTIDE)).timeline[0]

    assert (row.kind, row.seconds_before) == ("heals", "4.2 s")


def test_a_run_s_marker_sits_at_its_last_event() -> None:
    row = a_card(*THREE_HEALS_AND_A_SOAK, hits=(hit(52_000, 60_000),)).timeline[1]

    assert row.marker_x == curve_x(56_900, died())


def test_a_run_of_one_keeps_its_own_row_and_its_own_panel() -> None:
    card = a_card(heal(55_800, 4_100), soak(57_000, 12_000), hits=(hit(56_000, 60_000),))

    alone, _, shield = card.timeline
    assert (alone.seconds_before, alone.kind, alone.ability, alone.ability_id, alone.detail) == (
        "4.2 s", "heal", "Rejuvenation", 7, "+4,100 from Emberkin",
    )
    assert said(alone)[1][2:] == [("Healed for", "4,100"), ("From", "Emberkin")]
    assert (shield.kind, shield.ability, shield.detail) == (
        "absorb", "Power Word: Shield", "12,000 soaked",
    )
    assert said(shield)[1][2:] == [("Soaked", "12,000"), ("Shield from", "Emberkin")]


def test_a_run_is_cut_by_a_hit_and_by_a_press_the_card_draws() -> None:
    heals = tuple(heal(at_ms, 1_000) for at_ms in (55_000, 55_100, 56_500, 56_600, 58_000, 58_100))
    card = a_card(
        *heals, hits=(hit(56_000, 9_000),), casts=(press(57_000),), auras=(COVERED,),
    )

    assert [row.kind for row in card.timeline] == ["heals", "hit", "heals", "cast", "heals"]


def test_a_run_is_not_cut_by_a_cast_or_a_heal_of_nothing_the_card_does_not_list() -> None:
    card = a_card(
        heal(55_000, 1_000), heal(55_200, 0), heal(55_400, 1_000),
        casts=(press(55_300, "Frostbolt"),),
    )

    assert [row.kind for row in card.timeline] == ["heals"]
    assert card.timeline[0].detail.startswith("2 heals from 1 player: ")


def test_a_heal_or_a_soak_of_nothing_is_counted_and_not_listed() -> None:
    hits = (hit(DIES_AT, 40_000),)
    none = a_card(heal(55_000, 1_000), hits=hits)
    one = a_card(heal(55_000, 0), hits=hits)
    several = a_card(heal(55_000, 0), heal(55_100, 0), soak(55_200, 0), hits=hits)

    assert none.timeline_unlisted == ""
    assert one.timeline_unlisted == "1 heal that healed nothing is not listed."
    assert several.timeline_unlisted == "3 heals that healed nothing are not listed."
    assert [row.kind for row in several.timeline] == ["hit"]
    assert several.timeline_summary == "Event by event, 1 event"


def test_a_run_up_of_heals_of_nothing_alone_has_no_row_and_still_counts_them() -> None:
    card = a_card(heal(55_000, 0))

    assert (card.timeline, card.timeline_note) == ((), NO_TIMELINE_EVENT)
    assert card.timeline_unlisted == "1 heal that healed nothing is not listed."


def test_a_trimmed_card_counts_no_heal_since_its_run_up_is_not_read() -> None:
    assert a_card(heal(55_000, 0), trimmed=True).timeline_unlisted == ""


def test_a_run_of_soaks_alone_is_shields_and_gives_no_share_of_a_life() -> None:
    row = a_card(soak(55_000, 12_000), soak(56_000, 3_000, BRIALA)).timeline[0]

    assert (row.kind, row.ability, row.heading, row.detail, row.share) == (
        "heals", "Shields", "Shields", "15,000 soaked", "",
    )
    tooltip, lines = said(row)
    assert lines[2:] == [
        ("Power Word: Shield, from Emberkin", "12,000 soaked"),
        ("Power Word: Shield, from Bríala", "3,000 soaked"),
    ]
    assert tooltip.note == ""


def test_each_row_says_what_it_took_or_gave_as_a_share_of_a_life() -> None:
    card = a_card(
        heal(55_000, 4_100), soak(56_500, 2_000), heal(57_500, 1_000), heal(57_600, 2_000),
        hits=(hit(52_000, 10_000, absorbed=2_300), hit(56_000, 0), hit(57_000, 5_000)),
        casts=(press(58_000),), auras=(COVERED,),
    )

    assert [(row.kind, row.share) for row in card.timeline] == [
        ("hit", "\N{MINUS SIGN}12.3%"),
        ("heal", "+4.1%"),
        ("hit", "0.0%"),
        ("absorb", ""),
        ("hit", "\N{MINUS SIGN}5.0%"),
        ("heals", "+3.0%"),
        ("cast", ""),
    ]


def test_with_no_maximum_life_no_row_has_a_share_and_a_run_states_its_amounts() -> None:
    card = a_card(
        heal(55_000, 40_000), heal(55_100, 1_500, RIPTIDE),
        hits=(hit(DIES_AT, 40_000),), readings=(),
    )

    assert [row.share for row in card.timeline] == ["", ""]
    assert card.timeline[0].detail == (
        "2 heals from 1 player: Rejuvenation +40,000, Riptide +1,500"
    )


def test_every_kind_of_panel_opens_on_when_and_on_the_life_after() -> None:
    card = a_card(
        heal(53_000, 10_000), soak(55_000, 2_000), heal(57_500, 1_000), heal(57_600, 2_000),
        hits=(hit(52_000, 60_000, ACID), hit(54_000, 10_000, ACID)), casts=(press(57_000),),
        auras=(COVERED,),
    )

    assert [(row.kind, said(row)[1][:2]) for row in card.timeline] == [
        ("hit", [("Before the death", "8.0 s"), ("Health after", "40%")]),
        ("heal", [("Before the death", "7.0 s"), ("Health after", "50%")]),
        ("hit", [("Before the death", "6.0 s"), ("Health after", "40%")]),
        ("absorb", [("Before the death", "5.0 s"), ("Health after", "40%")]),
        ("cast", [("Before the death", "3.0 s"), ("Health after", "40%")]),
        ("heals", [("Before the death", "2.5 – 2.4 s"), ("Health after", "43%")]),
    ]


def test_a_panel_leaves_the_life_out_where_it_is_unknown() -> None:
    row = a_card(hits=(hit(55_000, 40_000),), readings=()).timeline[0]

    assert [label for label, _ in said(row)[1]] == [
        "Before the death", "Struck for", "Mitigated", "Reached health",
    ]


def test_a_row_s_heading_is_the_name_of_what_it_is_about() -> None:
    card = a_card(
        heal(55_000, 10_000), hits=(hit(52_000, 60_000),), casts=(press(57_000),),
        auras=(COVERED,),
    )

    assert [row.heading for row in card.timeline] == [
        "Venom Bolt", "Rejuvenation", "Icebound Fortitude",
    ]


def test_the_curve_walks_every_heal_a_run_holds_and_every_event_the_list_leaves_out() -> None:
    # The reading at 58 s is taken up at the next event, a cast with no row.
    card = a_card(
        heal(55_000, 10_000), heal(56_000, 10_000), heal(57_000, 10_000),
        hits=(hit(52_000, 60_000, ACID),), casts=(press(58_500, "Frostbolt"),),
        readings=(reading(), reading(58_000, 20_000)),
    )

    assert [row.kind for row in card.timeline] == ["hit", "heals"]
    assert card.health_curve is not None
    turns = {point.x for point in card.health_curve.points}
    assert {curve_x(at_ms, died()) for at_ms in (55_000, 56_000, 57_000, 58_500)} <= turns


def test_a_card_whose_only_known_life_is_on_an_unlisted_event_does_not_deny_its_curve() -> None:
    card = a_card(
        heal(57_000, 0), hits=(hit(52_000, 60_000),), readings=(reading(56_000, LIFE),),
    )

    assert [row.health for row in card.timeline] == [""]
    assert card.health_curve is not None
    assert card.health_note == ""
    assert card.health_badge is not None


def test_the_shares_of_a_life_carry_a_badge_where_a_row_states_one() -> None:
    # The amount is the log's and the maximum it is set against is read off another
    # event, so a share is derived.
    stated = a_card(hits=(hit(52_000, 60_000),))
    no_life = a_card(hits=(hit(52_000, 60_000),), readings=())
    a_press_alone = a_card(casts=(press(57_000),))

    assert stated.share_badge == Badge(label="derived", tint="badge-derived")
    assert [row.share for row in no_life.timeline] == [""]
    assert no_life.share_badge is None
    assert a_press_alone.share_badge is None

# ABOUTME: The rule of a peak: which blows make one, who was ready at it, and when it is kept.
# ABOUTME: Pure: hits built by hand on both sides of each line the rule draws.

from collections.abc import Collection, Mapping
from typing import Any

import pytest

from tests.lab.peak_nights import (
    AT_MS,
    CLOAK,
    PULL,
    SLOW,
    VEIN,
    WALL,
    WALLED,
    blow,
    raid,
    strike,
)
from wowperf.domain.season import DefensiveAbility
from wowperf.lab.measures import MeasuredAbility, Part, PullKey
from wowperf.lab.peaks import (
    AbilityPeaks,
    AbilityStrikes,
    AtPeak,
    Fell,
    Peak,
    Raid,
    Raider,
    Readiness,
    Strike,
    Toll,
    Took,
    blows_of,
    deaths_behind,
    is_heavy,
    peak_key,
    peaks_of,
    read_ability_peaks,
    runs_of,
)

ALL_OF_IT = 1_000_000
"""How long a pull lived in the phase where a test asks nothing of it: past every moment."""


def peaks(strikes: list[Strike], found: Raid | None = None) -> list[Peak]:
    """The peaks of one pull."""
    return peaks_of(AbilityStrikes(VEIN, strikes, {}), found or raid()).get(PULL, [])


def at_peak(strikes: list[Strike], found: Raid | None = None) -> dict[int, AtPeak]:
    [only] = peaks(strikes, found)
    return {each.player: each for each in only.players}


# --- What a peak is


def test_the_hits_within_a_second_of_the_first_are_one_blow() -> None:
    hits = [strike(11, at) for at in (0, 600, 1_000, 1_001, 2_001)]

    assert [[hit.at_ms for hit in found] for found in blows_of(hits)] == [
        [0, 600, 1_000], [1_001, 2_001]
    ]


@pytest.mark.parametrize(("raid_size", "heavy"), [(8, True), (9, False)])
def test_a_blow_is_raid_wide_from_half_of_the_players(raid_size: int, heavy: bool) -> None:
    assert is_heavy(blow(11, 12, 13, 14), raid_size) is heavy


@pytest.mark.parametrize(("raw", "heavy"), [(750, True), (749, False)])
def test_a_blow_is_heavy_from_three_quarters_of_a_life(raw: int, heavy: bool) -> None:
    assert is_heavy(blow(11, 12, 13, 14, raw=raw), 4) is heavy


def test_the_median_player_decides_and_one_hit_twice_is_struck_by_both_hits() -> None:
    light = blow(11, 12, 13, raw=400)

    assert not is_heavy([*light, strike(14)], 4)
    assert is_heavy([*light, strike(14), *blow(11, 12, at_ms=AT_MS + 200, raw=400)], 4)


@pytest.mark.parametrize(
    "unread", [{"health": None, "whole": None}, {"raw": 0}], ids=["no life", "no size"]
)
def test_a_player_whose_life_or_whose_hit_s_size_is_not_given_is_struck_and_not_weighed(
    unread: dict[str, Any],
) -> None:
    others = blow(12, 13, **unread)

    assert is_heavy([strike(11), *others], 6)
    assert not is_heavy([strike(11), *others], 7)
    assert not is_heavy(others, 4)


def test_heavy_blows_five_seconds_apart_are_one_peak() -> None:
    def runs(*moments: int) -> list[list[int]]:
        return [
            [found[0].at_ms for found in run]
            for run in runs_of(blow(11, at_ms=at) for at in moments)
        ]

    # Each blow is held against the one before it, not against the first.
    assert runs(0, 5_000, 10_000, 15_001) == [[0, 5_000, 10_000], [15_001]]


def test_a_light_blow_opens_no_peak_and_joins_none() -> None:
    light = blow(11, 12, 13, 14, at_ms=AT_MS - 2_000, raw=100)
    hits = [*light, *blow(11, 12, 13, 14), *blow(11, 12, 13, 14, at_ms=AT_MS + 2_000)]

    assert [peak.at_ms for peak in peaks(hits)] == [AT_MS]


def test_a_pull_can_peak_twice() -> None:
    hits = [*blow(11, 12), *blow(11, 12, at_ms=AT_MS + 60_000)]

    assert [peak.at_ms for peak in peaks(hits)] == [AT_MS, AT_MS + 60_000]


def test_a_peak_is_read_in_the_phase_it_opens_in() -> None:
    before = blow(11, 12, at_ms=AT_MS - 60_000, phase_id=1)
    # It opens in Stage One and runs into Stage Two: it is Stage One's.
    across = [*blow(11, 12, phase_id=1), *blow(11, 12, at_ms=AT_MS + 1_500)]

    assert peaks([*before, *across]) == []


# --- Who was ready


Presses = Mapping[int, list[int]]

TWICE = DefensiveAbility(
    ability_id=4, name="Survival Instincts", cooldown_seconds=120, charges=2
)


def state(
    *listed: DefensiveAbility,
    worn: str | None = None,
    presses: Presses | None = None,
    night: Collection[int] = (1, 2, 3, 4),
    given_back_seconds: float | None = None,
) -> tuple[Readiness, list[str]]:
    """What player 11 had at the blow: `presses` by ability in this pull, and `night` the
    abilities they pressed in some pull of it."""
    found = at_peak(
        blow(11, 12, worn=frozenset(() if worn is None else (worn,))),
        raid(
            roster={11: Raider("healer", listed), 12: WALLED},
            presses={(PULL, 11, ability): at for ability, at in (presses or {}).items()},
            pressed={("n1", 11): night},
            given_back_seconds=given_back_seconds,
        ),
    )[11]
    return found.state, [name for _, name in found.left]


def test_a_cooldown_the_game_gave_back_is_ready_at_a_blow_before_its_first_press() -> None:
    """Lay on Hands, 300 s, is pressed for the first time after the blow, 200 s into the pull.
    From the length a raid boss gives cooldowns back at, no press before the pull could have
    spent it; under a longer length, or none, it is still not judged."""
    after = {3: [250_000]}

    assert state(SLOW, presses=after, given_back_seconds=300.0) == (
        Readiness.READY, ["Lay on Hands"]
    )
    assert state(SLOW, presses=after, given_back_seconds=301.0) == (Readiness.UNKNOWN, [])
    assert state(SLOW, presses=after) == (Readiness.UNKNOWN, [])


@pytest.mark.parametrize(
    ("listed", "presses", "said"),
    [
        (WALL, {1: [50_000]}, (Readiness.READY, ["Shield Wall"])),
        (WALL, {}, (Readiness.UNTOUCHED, ["Shield Wall"])),
        # Pressed ten seconds before the blow at most, and over by then.
        (WALL, {1: [195_000]}, (Readiness.USED, [])),
        (WALL, {1: [100_000]}, (Readiness.USED, [])),
        # Pressed for the first time after the blow: it may have been spent before the pull.
        (SLOW, {3: [250_000]}, (Readiness.UNKNOWN, [])),
        # One of two charges spent: the other is still there.
        (TWICE, {4: [100_000]}, (Readiness.READY, ["Survival Instincts"])),
    ],
    ids=["ready", "untouched", "over", "recharging", "not judged", "a charge left"],
)
def test_a_player_without_an_aura_is_read_from_their_presses(
    listed: DefensiveAbility, presses: Presses, said: tuple[Readiness, list[str]]
) -> None:
    assert state(listed, presses=presses) == said


def test_an_aura_of_a_defensive_of_their_own_is_what_makes_a_player_ready() -> None:
    assert state(WALL, worn="Shield Wall") == (Readiness.ACTIVE, [])
    # Another specialisation's defensive on them is somebody's help, not theirs.
    assert state(WALL, worn="Cloak of Shadows", presses={1: [100_000]}) == (Readiness.USED, [])


@pytest.mark.parametrize(
    ("worn", "presses", "said"),
    [
        ("Shield Wall", {2: [10_000]}, (Readiness.ACTIVE, [])),
        (None, {2: [10_000]}, (Readiness.READY, ["Cloak of Shadows"])),
        (None, {2: [190_000]}, (Readiness.UNTOUCHED, ["Shield Wall", "Lay on Hands"])),
        (None, {1: [190_000], 2: [190_000], 3: [250_000]}, (Readiness.UNKNOWN, [])),
        (None, {1: [190_000], 2: [190_000], 3: [190_000]}, (Readiness.USED, [])),
    ],
    ids=["active", "ready", "untouched", "not judged", "used"],
)
def test_the_states_are_tried_in_order_over_every_defensive(
    worn: str | None, presses: Presses, said: tuple[Readiness, list[str]]
) -> None:
    assert state(WALL, CLOAK, SLOW, worn=worn, presses=presses) == said


def test_a_defensive_never_pressed_all_night_is_not_theirs() -> None:
    assert state(WALL, CLOAK, presses={2: [190_000]}, night=(2,)) == (Readiness.USED, [])
    assert state(WALL, night=()) == (Readiness.UNKNOWN, [])
    assert state() == (Readiness.UNKNOWN, [])


def test_the_state_is_read_at_the_first_hit_of_the_first_blow() -> None:
    late = frozenset({"Shield Wall"})
    found = at_peak([
        *blow(11, 12), *blow(11, at_ms=AT_MS + 300, worn=late),
        *blow(12, 13, at_ms=AT_MS + 2_000, worn=late),
    ])

    # The third player was struck by the second blow alone, and has no row.
    assert {player: each.state for player, each in found.items()} == {
        11: Readiness.UNKNOWN, 12: Readiness.UNKNOWN
    }


def test_tanks_are_struck_and_have_no_state() -> None:
    [peak] = peaks(
        [*blow(11, 14, absorbed=500), *blow(12, absorbed=0)],
        # Three struck of six: wide only because the tank counts among them.
        raid(roster={
            11: WALLED, 12: WALLED, 13: WALLED, 15: WALLED, 16: WALLED,
            14: Raider("tank", (WALL,)),
        }),
    )

    assert [each.player for each in peak.players] == [11, 12]
    # Nor do their hits count among what the shields took: 500 of one and a half thousand.
    assert (peak.absorbed, peak.size) == (500, 1_500)


def test_a_player_whose_role_the_log_does_not_give_is_no_tank() -> None:
    roster = {11: Raider(None, ()), 12: WALLED}

    assert list(at_peak(blow(11, 12), raid(roster=roster))) == [11, 12]


def test_what_shields_took_is_read_over_every_heavy_blow() -> None:
    [peak] = peaks([
        *blow(11, 12, amount=300, absorbed=100, overkill=50),
        *blow(11, 12, at_ms=AT_MS + 2_000, amount=0, absorbed=1_000),
        *blow(11, 12, at_ms=AT_MS + 3_500, raw=10, absorbed=10_000),
    ])

    assert (peak.absorbed, peak.size) == (2 * 1_100, 2 * 1_450)


@pytest.mark.parametrize(
    ("health", "hurt"), [(700, False), (699, True), (None, None)], ids=["at", "under", "unread"]
)
def test_a_player_is_hurt_under_seven_tenths_of_their_life(
    health: int | None, hurt: bool | None
) -> None:
    whole = None if health is None else 1_000

    assert at_peak([strike(11, health=health, whole=whole), strike(12)])[11].hurt is hurt


# --- Who died there


@pytest.mark.parametrize(
    ("at_ms", "died"),
    [
        # Brought back since: this death is not the peak's.
        (AT_MS - 1, False), (AT_MS, True), (AT_MS + 5_000, True), (AT_MS + 5_001, False),
    ],
)
def test_a_death_at_the_peak_comes_up_to_three_seconds_after_its_last_blow(
    at_ms: int, died: bool
) -> None:
    # The last blow's later hit moves nothing: the three seconds run from its first.
    hits = [*blow(11, 12), *blow(11, 12, at_ms=AT_MS + 2_000), *blow(12, at_ms=AT_MS + 2_900)]
    found = at_peak(hits, raid(deaths={(PULL, 11): [Fell(at_ms, 3)]}))

    assert (found[11].died, found[11].order) == (died, 3 if died else None)
    assert (found[12].died, found[12].order) == (False, None)


def test_a_death_after_the_loss_is_counted_and_has_no_rank() -> None:
    found = at_peak(blow(11, 12), raid(deaths={(PULL, 11): [Fell(AT_MS + 100, None)]}))

    assert (found[11].died, found[11].order) == (True, None)


# --- Which abilities are kept, and what is said of them


UP = frozenset({"Shield Wall"})


def night(
    lived: Mapping[PullKey, int],
    *peaking: PullKey,
    kills: Collection[PullKey] = (),
    nights: tuple[str, ...] = ("n1",),
    is_asked: bool = False,
    ability: MeasuredAbility = VEIN,
    **changes: Any,
) -> AbilityPeaks | None:
    """The pulls of `peaking` each took a blow on two players, the first with a defensive up."""
    hits = [
        hit for pull in peaking
        for hit in (
            strike(11, pull=pull, worn=UP, **changes), strike(12, pull=pull, **changes)
        )
    ]
    return read_ability_peaks(
        AbilityStrikes(ability, hits, lived), raid(pulls=lived), nights, kills, is_asked=is_asked
    )


def pulls(code: str, count: int) -> list[PullKey]:
    return [(code, n) for n in range(1, count + 1)]


def through(*found: PullKey) -> dict[PullKey, int]:
    return {pull: ALL_OF_IT for pull in found}


def test_an_ability_is_kept_from_three_pulls() -> None:
    ours = pulls("n1", 4)

    assert night(through(*ours), *ours[:2]) is None
    kept = night(through(*ours), *ours[:3])
    assert kept is not None and (kept.took, len(kept.peaks)) == (Took(3, 4), 3)


def test_three_peaks_of_one_pull_are_not_three_pulls() -> None:
    [pull] = pulls("n1", 1)
    hits = [
        hit for turn in range(3) for hit in blow(11, 12, at_ms=AT_MS + 60_000 * turn)
    ]

    assert read_ability_peaks(
        AbilityStrikes(VEIN, hits, through(pull)), raid(), ("n1",), ()
    ) is None


def test_with_no_kill_half_of_our_own_pulls_still_in_must_take_it() -> None:
    ours = pulls("n1", 7)

    assert night(through(*ours[:6]), *ours[:3]) is not None
    assert night(through(*ours), *ours[:3]) is None
    # One lost before that moment says nothing of it, and one lost at it was there.
    lost = {**through(*ours[:6]), ours[6]: AT_MS - 1}
    kept = night(lost, *ours[:3])
    assert kept is not None and kept.took == Took(3, 6)
    assert night({**lost, ours[6]: AT_MS}, *ours[:3]) is None


def test_beside_kills_half_of_those_still_in_must_take_it() -> None:
    ours, kills = pulls("n1", 7), pulls("k", 5)

    # Ours alone would not keep it: the kills say that the blow is part of the fight.
    kept = night(through(*ours, *kills[:4]), *ours[:3], *kills[:2], kills=kills)
    assert kept is not None and kept.kills_took == Took(2, 4)
    assert night(through(*ours, *kills), *ours[:3], *kills[:2], kills=kills) is None


def test_a_pull_that_took_the_peak_counts_as_still_in() -> None:
    """A kill can take it sooner than we do, and leave the phase before our moment."""
    ours, kills = pulls("n1", 3), pulls("k", 2)
    lived = {**through(*ours), **{kill: AT_MS - 1 for kill in kills}}

    kept = night(lived, *ours, kills[0], kills=kills)

    assert kept is not None and kept.kills_took == Took(1, 1)


def test_where_no_kill_was_still_in_our_own_pulls_decide_and_the_kills_say_nothing() -> None:
    ours, [kill] = pulls("n1", 3), pulls("k", 1)

    kept = night({**through(*ours), kill: 10}, *ours, kills=[kill])

    assert kept is not None and (kept.kills_took, kept.kills) == (None, None)


def test_an_ability_a_note_follows_is_kept_from_its_first_peak() -> None:
    ours, kills = pulls("n1", 9), pulls("k", 3)
    lived = through(*ours, *kills)

    assert night(lived, ours[0], kills=kills) is None
    kept = night(lived, ours[0], kills=kills, is_asked=True)
    assert kept is not None and (kept.took, kept.kills_took) == (Took(1, 9), Took(0, 3))
    assert night(lived, kills=kills, is_asked=True) is None


def test_each_side_is_read_on_its_own_pulls() -> None:
    last, before, kills = pulls("n2", 3), pulls("n1", 1), pulls("k", 3)
    lived = through(*last, *before, *kills)

    kept = night(lived, *last, *before, *kills, kills=kills, nights=("n0", "n1", "n2"))
    alone = night(lived, *last, *kills, kills=kills, nights=("n1", "n2"))

    assert kept is not None and kept.before is not None and kept.kills is not None
    sides = (kept.night, kept.before, kept.kills)
    assert [side.ready for side in sides] == [50, 50, 50]
    assert [side.dead_ready for side in sides] == [Toll(0, 3), Toll(0, 1), Toll(0, 3)]
    assert [peak.pull for peak in kept.peaks] == last
    assert alone is not None and alone.before is None


def test_the_deaths_are_split_by_whether_a_defensive_was_up() -> None:
    ours = pulls("n1", 3)
    hits = [
        hit for pull in ours
        for hit in (strike(11, pull=pull, worn=UP), strike(12, pull=pull), strike(13, pull=pull))
    ]
    fallen = {(ours[0], 11): [Fell(AT_MS, 1)], (ours[0], 12): [Fell(AT_MS, 2)],
              (ours[1], 12): [Fell(AT_MS, 1)]}

    kept = read_ability_peaks(
        AbilityStrikes(VEIN, hits, through(*ours)), raid(pulls=ours, deaths=fallen), ("n1",), ()
    )

    assert kept is not None
    assert (kept.night.dead_ready, kept.night.dead_without) == (Toll(1, 3), Toll(2, 6))


def test_a_share_nothing_says_is_none() -> None:
    ours = pulls("n1", 3)
    # Every hit was taken whole by nothing at all: no life, no size left once reduced.
    empty: dict[str, Any] = {"health": None, "amount": 0}

    kept = night(through(*ours), *ours, **empty)

    assert kept is not None and (kept.night.hurt, kept.night.shields) == (None, None)


def test_a_kill_s_peak_counts_for_our_pulls_still_there() -> None:
    """Two of our three pulls are lost before the second kill takes it, a minute later."""
    ours, kills = pulls("n1", 3), pulls("k", 2)
    lived = {ours[0]: AT_MS, ours[1]: AT_MS, ours[2]: ALL_OF_IT, **through(*kills)}
    late = AT_MS + 60_000
    hits = [
        *(hit for pull in (*ours, kills[0]) for hit in (
            strike(11, pull=pull, worn=UP), strike(12, pull=pull, worn=UP))),
        *(strike(player, late, pull=kills[1]) for player in (11, 12)),
    ]
    hits.sort(key=lambda hit: (hit.pull, hit.at_ms))

    kept = read_ability_peaks(
        AbilityStrikes(VEIN, hits, lived), raid(pulls=lived), ("n1",), kills
    )

    assert kept is not None and kept.kills is not None
    # Two ready out of two, and none of two that count for a third: 2 of 2.67.
    assert kept.kills.ready == pytest.approx(75)
    assert kept.measure.parts[kills[0]] == Part(2, 2)
    assert kept.measure.parts[kills[1]].out_of == pytest.approx(2 / 3)
    # The deaths are counted whole.
    assert kept.kills.dead_without == Toll(0, 2)


def test_a_kill_s_peak_after_our_last_pull_was_lost_counts_for_nothing() -> None:
    ours, kills = pulls("n1", 3), pulls("k", 2)
    lived = {**{pull: AT_MS for pull in ours}, **through(*kills)}
    hits = [
        hit for pull, at_ms in (
            (kills[0], AT_MS), (kills[1], AT_MS + 1), *((pull, AT_MS) for pull in ours)
        )
        for hit in blow(11, 12, at_ms=at_ms, pull=pull)
    ]

    kept = read_ability_peaks(
        AbilityStrikes(VEIN, hits, lived), raid(pulls=lived), ("n1",), kills
    )

    assert kept is not None and kept.kills is not None
    assert kept.kills.dead_without == Toll(0, 2)


def test_a_moment_is_read_into_the_phase_and_said_on_the_pull_s_clock() -> None:
    """The phase opens 100 s into each pull. One of ours is lost just as the peak would open."""
    ours, [kill] = pulls("n1", 4), pulls("k", 1)
    lived = {**{pull: AT_MS for pull in ours}, kill: ALL_OF_IT}
    hits = [
        hit for pull in (kill, *ours[:3])
        for hit in blow(11, 12, at_ms=AT_MS + 100_000, in_phase_ms=AT_MS, pull=pull)
    ]

    kept = read_ability_peaks(
        AbilityStrikes(VEIN, hits, lived), raid(pulls=lived), ("n1",), [kill]
    )

    assert kept is not None and kept.kills is not None
    assert (kept.at_ms, kept.took) == (AT_MS + 100_000, Took(3, 4))
    assert kept.measure.parts[kill] == Part(0, 2)


def test_a_kill_s_hurt_and_shields_count_for_our_pulls_still_there() -> None:
    """The second kill takes it hurt and behind shields, where one of our three pulls is left."""
    ours, kills = pulls("n1", 3), pulls("k", 2)
    lived = {ours[0]: AT_MS, ours[1]: AT_MS, ours[2]: ALL_OF_IT, **through(*kills)}
    hits = [
        *(hit for pull in (kills[0], *ours) for hit in blow(11, 12, pull=pull)),
        *blow(11, 12, at_ms=AT_MS + 60_000, pull=kills[1], health=100, amount=0, absorbed=500),
    ]

    kept = read_ability_peaks(
        AbilityStrikes(VEIN, hits, lived), raid(pulls=lived), ("n1",), kills
    )

    assert kept is not None and kept.kills is not None
    assert kept.kills.hurt == pytest.approx(25)
    assert kept.kills.shields == pytest.approx(25)


# --- The measure


def test_the_measure_adds_up_the_players_of_each_pull_s_peaks() -> None:
    ours = pulls("n1", 4)
    twice = [strike(11, AT_MS + 60_000, pull=ours[0]), strike(12, AT_MS + 60_000, pull=ours[0])]
    hits = [
        *(hit for pull in ours[:1] for hit in (
            strike(11, pull=pull, worn=UP), strike(12, pull=pull))),
        *twice,
        *(hit for pull in ours[1:3] for hit in (
            strike(11, pull=pull, worn=UP), strike(12, pull=pull))),
    ]

    kept = read_ability_peaks(
        AbilityStrikes(VEIN, hits, through(*ours)), raid(pulls=ours), ("n1",), ()
    )

    # A pull with no peak has no part.
    assert kept is not None and kept.measure.parts == {
        ours[0]: Part(1, 4), ours[1]: Part(1, 2), ours[2]: Part(1, 2)
    }


def test_the_measure_is_named_after_its_ability_and_phase() -> None:
    ours = pulls("n1", 3)
    kept = night(through(*ours), *ours)
    unphased = MeasuredAbility(
        key="death.900", ability_id=900, name=None, phase_id=None, phase=None
    )
    whole = night(through(*ours), *ours, ability=unphased, phase_id=None)

    assert kept is not None and whole is not None
    assert (kept.measure.key, kept.measure.label) == (
        "ready.2.900", "Défensif actif au pic de Blight Vein, en P2"
    )
    assert (whole.measure.key, whole.measure.label) == (
        "ready.900", "Défensif actif au pic d'une capacité non nommée"
    )
    assert peak_key(VEIN) == "ready.2.900"


def test_a_note_that_follows_a_peak_asks_for_its_ability_s_deaths_too() -> None:
    assert deaths_behind(["ready.2.900", "pull.loss", "ready.901"]) == (
        "ready.2.900", "pull.loss", "ready.901", "death.2.900", "death.901"
    )
    assert deaths_behind([]) == ()

# ABOUTME: Unit tests of the measures any boss has, over small nights written in the test.
# ABOUTME: Which pulls each one reads, which phases and abilities are measured, and their names.

import re
from collections.abc import Sequence

import pytest

from wowperf.lab.base_measures import (
    ABILITY_DEATHS,
    ABILITY_ROWS,
    BaseRows,
    DeathFacts,
    LifeFacts,
    PhaseFacts,
    PullFacts,
    base_measures,
    measured_abilities,
    phase_names,
)
from wowperf.lab.figures import Badge
from wowperf.lab.measures import (
    Better,
    Measure,
    MeasuredAbility,
    Part,
    PullKey,
    Verdict,
    read_measure,
)
from wowperf.lab.reach import Outcome

OLDER, BEFORE, NOW, KILLS = "o", "p", "q", "k"
"""Our nights in order, tonight's last, and other guilds' kills, by report code."""


def pull(
    n: int, night: str = NOW, outcome: Outcome = Outcome.LOST, reach_ms: int = 200_000
) -> PullFacts:
    return PullFacts(report_code=night, fight_id=n, outcome=outcome, reach_ms=reach_ms)


def phase(
    n: int, phase_id: int, spent_ms: int, night: str = NOW, is_intermission: bool = False
) -> PhaseFacts:
    return PhaseFacts(
        report_code=night, fight_id=n, phase_id=phase_id, spent_ms=spent_ms,
        is_intermission=is_intermission,
    )


def death(
    n: int, order: int, ability_id: int | None = 900, phase_id: int | None = 1,
    night: str = NOW, at_ms: int = 60_000, own_ready: bool = False,
    in_phase_ms: int | None = None,
) -> DeathFacts:
    """A death `at_ms` into its pull, and as far into its phase unless told."""
    return DeathFacts(
        report_code=night, fight_id=n, death_order=order, at_ms=at_ms, phase_id=phase_id,
        in_phase_ms=at_ms if in_phase_ms is None else in_phase_ms, ability_id=ability_id,
        ability=None if ability_id is None else f"Bolt {ability_id}",
        own_ready=own_ready,
    )


def life(n: int, phase_id: int, left: float, night: str = NOW) -> LifeFacts:
    return LifeFacts(report_code=night, fight_id=n, phase_id=phase_id, left=left)


def measured(rows: BaseRows, asked: Sequence[str] = ()) -> dict[str, Measure]:
    nights: list[set[PullKey]] = [
        {(p.report_code, p.fight_id) for p in rows.pulls if p.report_code == night}
        for night in (OLDER, BEFORE, NOW)
    ]
    found = base_measures(rows, [night for night in nights if night], asked)
    keys = [measure.key for measure in found]
    assert len(keys) == len(set(keys)), "a key names two measures"
    return {measure.key: measure for measure in found}


def test_the_loss_reads_the_lost_pulls_alone() -> None:
    rows = BaseRows(
        pulls=(pull(1), pull(2, outcome=Outcome.RESET), pull(3, outcome=Outcome.KILL)),
    )

    assert measured(rows)["pull.loss"].parts == {(NOW, 1): Part(200_000)}


def test_the_first_death_reads_one_death_a_pull_and_the_kills_too() -> None:
    first = measured(
        BaseRows(
            pulls=(pull(1), pull(2), pull(1, KILLS, Outcome.KILL)),
            deaths=(
                death(1, 1, at_ms=40_000), death(1, 2, at_ms=50_000),
                death(1, 1, night=KILLS, at_ms=90_000),
            ),
        )
    )["death.first"]

    # Pull 2 lost no one, and has no part.
    assert first.parts == {(NOW, 1): Part(40_000), (KILLS, 1): Part(90_000)}
    assert first.against_kills


def test_a_pull_s_deaths_with_a_defensive_ready_are_out_of_all_its_deaths() -> None:
    ready = measured(
        BaseRows(
            pulls=(pull(1), pull(2)),
            deaths=(death(1, 1, own_ready=True), death(1, 2), death(1, 3, own_ready=True)),
        )
    )["death.own_ready"]

    assert ready.parts == {(NOW, 1): Part(2, 3)}
    assert not ready.against_kills


def test_phases_are_numbered_past_the_intermissions() -> None:
    """Coiled Altar's third phase in the log is an intermission, and its fourth its P3."""
    phases = (
        phase(1, 1, 10), phase(1, 2, 10), phase(1, 3, 10, is_intermission=True), phase(1, 4, 10),
    )

    assert phase_names(phases) == {1: "P1", 2: "P2", 3: "intermission", 4: "P3"}
    assert phase_names((*phases, phase(1, 5, 10, is_intermission=True)))[5] == "intermission 2"


def test_a_phase_past_the_first_counts_the_pulls_that_reached_it() -> None:
    found = measured(
        BaseRows(
            pulls=(pull(1), pull(2), pull(1, KILLS, Outcome.KILL)),
            phases=(
                phase(1, 1, 100), phase(1, 2, 60_000), phase(2, 1, 100),
                phase(1, 1, 100, KILLS), phase(1, 2, 100, KILLS), phase(1, 4, 100, KILLS),
            ),
        )
    )

    # No kill has a part, no pull of ours reached the fourth, and the first is reached by all.
    assert found["phase.2.reached"].parts == {(NOW, 1): Part(1), (NOW, 2): Part(0)}
    assert found["phase.2.reached"].label == "Pulls arrivés en P2"
    assert found["phase.2.time"].parts == {(NOW, 1): Part(60_000)}
    assert found["phase.2.time"].label == "Temps tenu en P2"
    assert [key for key in found if key.startswith("phase.")] == [
        "phase.2.reached", "phase.2.time",
    ]


@pytest.mark.parametrize(
    ("pulls", "past", "is_timed"), [(5, 2, True), (4, 2, False), (4, 3, False)]
)
def test_a_phase_half_the_pulls_get_past_is_no_longer_timed(
    pulls: int, past: int, is_timed: bool
) -> None:
    """Its median is then the phase's own length: longer would no longer be better."""
    found = measured(
        BaseRows(
            pulls=tuple(pull(n) for n in range(1, pulls + 1)),
            phases=(
                *(phase(n, k, 100) for n in range(1, pulls + 1) for k in (1, 2)),
                *(phase(n, 3, 100) for n in range(1, past + 1)),
            ),
        )
    )

    assert ("phase.2.time" in found) is is_timed
    assert "phase.2.reached" in found


def in_p2(night: str, reached: int, past: int) -> tuple[list[PullFacts], list[PhaseFacts]]:
    """A night of `reached` pulls that all reached the second phase, `past` of them leaving it."""
    return (
        [pull(n, night) for n in range(1, reached + 1)],
        [
            *(phase(n, k, 100, night) for n in range(1, reached + 1) for k in (1, 2)),
            *(phase(n, 3, 100, night) for n in range(1, past + 1)),
        ],
    )


@pytest.mark.parametrize(
    ("nights", "is_timed"),
    [
        # Both nights compared get past it: an older one that never did keeps nothing.
        (((25, 0), (18, 14), (15, 12)), False),
        # The older night alone got past it, on more pulls than the two others hold.
        (((20, 20), (4, 0), (4, 0)), True),
        # No pull of the nights compared reached it, so none of them got past it.
        (((4, 4), (0, 0), (0, 0)), True),
        # The page's own night got past it, but not half the pulls of the two together.
        (((0, 0), (20, 0), (4, 4)), True),
    ],
    ids=["compared pass", "older passes", "compared never there", "latest alone passes"],
)
def test_getting_past_a_phase_is_counted_over_the_two_nights_compared(
    nights: tuple[tuple[int, int], ...], is_timed: bool
) -> None:
    pulls: list[PullFacts] = []
    phases: list[PhaseFacts] = []
    for night, (reached, past) in zip((OLDER, BEFORE, NOW), nights, strict=True):
        found = in_p2(night, reached, past) if reached else ([pull(1, night)], [
            phase(1, 1, 100, night)
        ])
        pulls += found[0]
        phases += found[1]

    measures = measured(BaseRows(pulls=tuple(pulls), phases=tuple(phases)))

    assert ("phase.2.time" in measures) is is_timed
    assert "phase.2.reached" in measures


def test_a_kill_of_ours_got_past_its_last_phase() -> None:
    found = measured(
        BaseRows(
            pulls=(pull(1, outcome=Outcome.KILL),),
            phases=(phase(1, 1, 100), phase(1, 2, 100)),
        )
    )

    assert "phase.2.reached" in found
    assert "phase.2.time" not in found


def killed(ability_id: int, count: int, phase_id: int | None = 1, night: str = NOW,
           ) -> list[DeathFacts]:
    return [death(1, order, ability_id, phase_id, night) for order in range(1, count + 1)]


def test_an_ability_is_measured_by_phase_over_the_time_spent_in_it_ours_and_the_kills() -> None:
    """Our two pulls lived 50 and 90 s of the phase: a kill's 80 s count for 65, and its death
    at 60 s for a half."""
    found = measured(
        BaseRows(
            pulls=(pull(1), pull(2), pull(1, KILLS, Outcome.KILL)),
            phases=(
                phase(1, 1, 90_000), phase(1, 2, 30_000), phase(2, 1, 50_000),
                phase(1, 1, 80_000, KILLS),
            ),
            deaths=(*killed(900, ABILITY_DEATHS), *killed(900, 1, night=KILLS)),
        )
    )

    bolt = found["death.1.900"]
    assert bolt.parts == {
        (NOW, 1): Part(ABILITY_DEATHS, 90_000), (NOW, 2): Part(0, 50_000),
        (KILLS, 1): Part(0.5, 65_000),
    }
    assert bolt.label == "Morts par Bolt 900, pour 10 min de P1"
    assert bolt.against_kills


def test_the_kills_are_read_at_the_moments_of_the_page_s_own_night() -> None:
    """The night before held twice as long: its pulls are no moment of tonight's."""
    rows = BaseRows(
        pulls=(pull(1, BEFORE), pull(1), pull(1, KILLS, Outcome.KILL)),
        phases=(
            phase(1, 1, 100_000, BEFORE), phase(1, 1, 50_000), phase(1, 1, 120_000, KILLS),
        ),
        deaths=(
            *killed(900, ABILITY_DEATHS), death(1, 1, night=KILLS, at_ms=40_000),
            death(1, 2, night=KILLS, at_ms=70_000),
        ),
    )

    assert measured(rows)["death.1.900"].parts[KILLS, 1] == Part(1, 50_000)


def test_a_kill_s_death_is_placed_by_its_time_in_the_phase_and_not_in_the_pull() -> None:
    """Its second phase came later than ours: 70 s into the pull, 10 s into the phase."""
    rows = BaseRows(
        pulls=(pull(1), pull(1, KILLS, Outcome.KILL)),
        phases=(
            phase(1, 1, 30_000), phase(1, 2, 20_000), phase(1, 1, 60_000, KILLS),
            phase(1, 2, 60_000, KILLS),
        ),
        deaths=(
            *killed(900, ABILITY_DEATHS, phase_id=2),
            death(1, 1, phase_id=2, night=KILLS, at_ms=70_000, in_phase_ms=10_000),
        ),
    )

    assert measured(rows)["death.2.900"].parts[KILLS, 1] == Part(1, 20_000)


def test_a_phase_no_pull_of_the_night_reached_gives_the_kills_no_value() -> None:
    rows = BaseRows(
        pulls=(pull(1, BEFORE), pull(1), pull(1, KILLS, Outcome.KILL)),
        phases=(
            *(phase(1, 1, 50_000, night) for night in (BEFORE, NOW, KILLS)),
            phase(1, 2, 50_000, BEFORE), phase(1, 2, 50_000, KILLS),
        ),
        deaths=(
            *killed(900, ABILITY_DEATHS, phase_id=2, night=BEFORE),
            *killed(900, 1, phase_id=2, night=KILLS),
        ),
    )

    bolt = measured(rows)["death.2.900"]

    assert read_measure(bolt, [[(BEFORE, 1)], [(NOW, 1)]], [(KILLS, 1)]).kills is None


def test_the_abilities_measured_are_named_with_their_phase_in_the_measures_order() -> None:
    rows = BaseRows(
        pulls=(pull(1),),
        phases=(phase(1, 1, 100), phase(1, 2, 100, is_intermission=True), phase(1, 3, 100)),
        deaths=(*killed(901, 5, phase_id=3), *killed(902, 7, phase_id=2), *killed(903, 1)),
    )
    nights = [{(NOW, 1)}]

    found = measured_abilities(rows, nights, asked=("death.1.903",))

    assert found == (
        MeasuredAbility(
            key="death.2.902", ability_id=902, name="Bolt 902", phase_id=2, phase="intermission"
        ),
        MeasuredAbility(
            key="death.3.901", ability_id=901, name="Bolt 901", phase_id=3, phase="P2"
        ),
        MeasuredAbility(
            key="death.1.903", ability_id=903, name="Bolt 903", phase_id=1, phase="P1"
        ),
    )
    assert [ability.key for ability in found] == [
        key for key in measured(rows, asked=("death.1.903",)) if re.match(r"death\.\d", key)
    ]


def test_an_ability_measured_over_the_whole_pull_is_in_no_phase() -> None:
    rows = BaseRows(pulls=(pull(1),), deaths=tuple(killed(900, 5, phase_id=None)))

    [found] = measured_abilities(rows, [{(NOW, 1)}])

    assert (found.key, found.phase_id, found.phase) == ("death.900", None, None)


def test_an_ability_is_measured_where_both_nights_count_enough_of_its_deaths() -> None:
    """Five over the two nights, in one phase: the kills' deaths, and those of another phase,
    make none of them."""
    rows = BaseRows(
        pulls=(pull(1, BEFORE), pull(1), pull(1, KILLS, Outcome.KILL)),
        phases=tuple(phase(1, k, 100, night) for night in (BEFORE, NOW, KILLS) for k in (1, 2)),
        deaths=(
            *killed(901, 2, night=BEFORE), *killed(901, 3),
            *killed(902, 4), *killed(902, 9, night=KILLS),
            *killed(903, 4), *killed(903, 4, phase_id=2),
        ),
    )

    assert [key for key in measured(rows) if key.startswith("death.1") or "death.2" in key] == [
        "death.1.901"
    ]


def test_the_deaths_of_the_night_before_last_choose_no_ability() -> None:
    """They count in its figure once chosen, and not in the choice."""
    rows = BaseRows(
        pulls=(pull(1, OLDER), pull(1, BEFORE), pull(1)),
        phases=tuple(phase(1, 1, 100, night) for night in (OLDER, BEFORE, NOW)),
        deaths=(
            *killed(901, 9, night=OLDER), *killed(901, 4),
            *killed(902, 1, night=OLDER), *killed(902, 5),
        ),
    )

    found = {key: m for key, m in measured(rows).items() if key.startswith("death.1.")}

    assert list(found) == ["death.1.902"]
    assert found["death.1.902"].parts[OLDER, 1] == Part(1, 100)


def test_the_most_frequent_are_kept_and_one_tied_with_the_last_with_them() -> None:
    counts = {901: 9, 902: 9, 903: 8, 904: 7, 905: 7, 906: 6, 907: 6, 908: 5}
    assert len(counts) > ABILITY_ROWS
    rows = BaseRows(
        pulls=(pull(1),), phases=(phase(1, 1, 100),),
        deaths=tuple(d for ability, count in counts.items() for d in killed(ability, count)),
    )

    assert [key for key in measured(rows) if key.startswith("death.1.")] == [
        f"death.1.{ability}" for ability in range(901, 908)
    ]


def test_an_ability_a_note_names_is_measured_however_few_it_killed() -> None:
    rows = BaseRows(
        pulls=(pull(1),), phases=(phase(1, 1, 100), phase(1, 2, 100)),
        deaths=(*killed(901, 1), *killed(902, 1), *killed(903, 6)),
    )

    # One nobody died to is measured by nothing: it has no name to give.
    found = measured(rows, asked=("death.1.902", "death.1.903", "death.2.902", "pull.loss"))

    assert [key for key in found if key.startswith("death.1.")] == ["death.1.903", "death.1.902"]
    assert "death.2.902" not in found


def test_a_death_that_names_no_ability_is_in_no_ability_s_measure() -> None:
    rows = BaseRows(
        pulls=(pull(1),), phases=(phase(1, 1, 100),),
        deaths=tuple(death(1, order, ability_id=None) for order in range(1, 9)),
    )

    assert [key for key in measured(rows) if key.startswith("death.")] == [
        "death.first", "death.own_ready",
    ]


def test_a_death_with_no_phase_on_a_boss_that_has_phases_is_in_no_ability_s_measure() -> None:
    """It is still a death of the pull: the first, here."""
    rows = BaseRows(
        pulls=(pull(1),), phases=(phase(1, 1, 100),),
        deaths=tuple(killed(900, ABILITY_DEATHS, phase_id=None)),
    )

    assert [key for key in measured(rows) if key.startswith("death.")] == [
        "death.first", "death.own_ready",
    ]


def test_a_reset_pull_counts_in_the_phases_it_reached() -> None:
    found = measured(
        BaseRows(
            pulls=(pull(1), pull(2, outcome=Outcome.RESET)),
            phases=(phase(1, 1, 100), phase(2, 1, 100), phase(2, 2, 30_000)),
        )
    )

    assert found["phase.2.reached"].parts == {(NOW, 1): Part(0), (NOW, 2): Part(1)}
    assert found["phase.2.time"].parts == {(NOW, 2): Part(30_000)}


def test_a_boss_with_no_phase_counts_an_ability_s_deaths_over_the_whole_pull() -> None:
    rows = BaseRows(
        pulls=(pull(1), pull(2, reach_ms=40_000)), deaths=tuple(killed(900, 5, phase_id=None))
    )

    found = measured(rows)

    assert found["death.900"].parts == {(NOW, 1): Part(5, 200_000), (NOW, 2): Part(0, 40_000)}
    assert found["death.900"].label == "Morts par Bolt 900, pour 10 min de pull"
    assert not any(key.startswith("phase.") for key in found)


def test_on_a_boss_with_no_phase_a_kill_is_read_while_our_pulls_were_still_going() -> None:
    """Ours ended at 40 and 200 s: a kill of 300 s counts for 120 s, and its two deaths for one
    half and nothing."""
    rows = BaseRows(
        pulls=(
            pull(1, reach_ms=40_000), pull(2, reach_ms=200_000),
            pull(1, KILLS, Outcome.KILL, reach_ms=300_000),
        ),
        deaths=(
            *killed(900, ABILITY_DEATHS, phase_id=None),
            death(1, 1, night=KILLS, phase_id=None, at_ms=100_000),
            death(1, 2, night=KILLS, phase_id=None, at_ms=250_000),
        ),
    )

    assert measured(rows)["death.900"].parts[KILLS, 1] == Part(0.5, 120_000)


def test_a_death_at_the_instant_a_phase_no_pull_lived_in_opens_is_in_no_measure() -> None:
    """`phase_deaths` puts it in the new phase, and `phase_time` has no time there."""
    rows = BaseRows(
        pulls=(pull(1), pull(2)),
        phases=(phase(1, 1, 90_000), phase(2, 1, 90_000)),
        deaths=tuple(
            death(n, order, phase_id=2, at_ms=90_000) for n in (1, 2) for order in (1, 2, 3, 4)
        ),
    )

    assert [key for key in measured(rows) if key.startswith("death.")] == [
        "death.first", "death.own_ready",
    ]


def test_an_ability_killing_in_an_intermission_says_so() -> None:
    rows = BaseRows(
        pulls=(pull(1),),
        phases=(phase(1, 1, 100), phase(1, 2, 100, is_intermission=True)),
        deaths=tuple(killed(900, 5, phase_id=2)),
    )

    assert measured(rows)["death.2.900"].label == (
        "Morts par Bolt 900, pour 10 min d'intermission"
    )


def test_the_boss_s_life_is_measured_where_a_phase_past_the_first_opens() -> None:
    rows = BaseRows(
        pulls=(pull(1), pull(2), pull(1, KILLS, Outcome.KILL)),
        phases=(
            phase(1, 1, 100), phase(1, 2, 100), phase(2, 1, 100),
            phase(1, 1, 100, KILLS), phase(1, 2, 100, KILLS), phase(1, 3, 100, KILLS, True),
        ),
        lives=(
            life(1, 1, 100.0), life(2, 1, 100.0), life(1, 2, 64.3), life(1, 2, 62.1, KILLS),
            life(1, 3, 37.0, KILLS),
        ),
    )
    found = {key: each for key, each in measured(rows).items() if key.startswith("life.")}

    # The intermission is one only the kill reached: nothing of ours to measure there.
    assert set(found) == {"life.2"}
    assert found["life.2"].label == "Vie du boss à l'ouverture de P2"
    assert found["life.2"].parts == {(NOW, 1): Part(64.3), (KILLS, 1): Part(62.1)}
    assert (found["life.2"].better, found["life.2"].badge) == (Better.LOWER, Badge.DERIVED)
    assert found["life.2"].against_kills


def test_the_boss_s_life_at_an_intermission_says_so() -> None:
    rows = BaseRows(
        pulls=(pull(1),),
        phases=(phase(1, 1, 100), phase(1, 2, 100, is_intermission=True)),
        lives=(life(1, 2, 64.3),),
    )

    assert measured(rows)["life.2"].label == "Vie du boss à l'ouverture de l'intermission"


def test_a_boss_left_higher_than_the_night_before_is_worse() -> None:
    before = [life(n, 2, 60 + n / 10, BEFORE) for n in range(1, 12)]
    now = [life(n, 2, 65 + n / 10) for n in range(1, 12)]
    pulls = [pull(n, night) for night in (BEFORE, NOW) for n in range(1, 12)]
    rows = BaseRows(
        pulls=tuple(pulls),
        phases=tuple(phase(p.fight_id, n, 100, p.report_code) for p in pulls for n in (1, 2)),
        lives=(*before, *now),
    )
    nights = [[(night, n) for n in range(1, 12)] for night in (BEFORE, NOW)]

    read = read_measure(measured(rows)["life.2"], nights, ())

    assert read.nights == ("60,6 %", "65,6 %")
    assert read.verdict is Verdict.WORSE

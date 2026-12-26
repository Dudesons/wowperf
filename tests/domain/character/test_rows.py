# ABOUTME: Behaviour tests for the rows of the character page's tables: one ability, run by run.
# ABOUTME: A row joins a direction and a repeat by kind and ability, and counts as the rules count.

import pytest

from tests.domain.character.builders import (
    a_buff,
    a_debuff,
    a_finding,
    a_rate,
    a_run,
    a_stat,
    measures_of,
)
from wowperf.domain.character.model import CharacterRun
from wowperf.domain.character.patterns import (
    DIRECTIONS_WITHHELD_ID,
    consistent_directions,
    gap_words,
    measure_of,
    repeated_judgements,
)
from wowperf.domain.character.rows import MeasureRow, RunReading, measure_rows
from wowperf.domain.comparison.measures import PlayerMeasures, Stretch, Verdict
from wowperf.domain.findings import Finding

STRIKE = 433895
PLAGUE = 55078
VISCERAL = 461130


def boss_gap(ability_id: int = STRIKE) -> Finding:
    """A run's own judgement that the top parses cast it more often on bosses."""
    return a_finding("compare.spells.rate.0.emberkin-0", ability_id=ability_id,
                     ability_name="Vampiric Strike")


def trash_gap(ability_id: int = STRIKE) -> Finding:
    return a_finding("compare.spells.trash.rate.0.emberkin-0", ability_id=ability_id,
                     ability_name="Vampiric Strike")


def rows_of(runs: list[CharacterRun]) -> tuple[MeasureRow, ...]:
    """The rows as the command builds them: from the page's own findings, in its order."""
    return measure_rows(runs, consistent_directions(runs) + repeated_judgements(runs))


def below(index: int, ours: float = 7.0, *, marked: bool = False) -> CharacterRun:
    """A run that cast Vampiric Strike under its median on bosses, and judged it so or level."""
    verdict = Verdict.BELOW if marked else Verdict.LEVEL
    return a_run(
        index,
        findings=(boss_gap(),) if marked else (),
        measures=measures_of(boss=(a_rate(STRIKE, ours, 9.0, verdict=verdict),)),
    )


def test_a_direction_and_a_repeat_about_one_ability_over_one_stretch_are_one_row() -> None:
    runs = [below(i, marked=i < 4) for i in range(6)]

    [row] = rows_of(runs)

    assert (row.kind, row.ability_id, row.name) == ("boss", STRIKE, "Vampiric Strike")
    assert row.finding_ids == (
        f"character.direction.boss.{STRIKE}",
        f"character.repeat.compare.spells.rate.{STRIKE}",
    )


def test_a_row_holds_one_reading_for_each_run_in_the_runs_order() -> None:
    runs = [below(0, 7.0, marked=True), a_run(1), below(2, 6.0, marked=True),
            a_run(3, measures=measures_of()), below(4, 5.0, marked=True)]

    [row] = rows_of(runs)

    assert row.readings == (
        RunReading(ours=7.0, theirs=9.0, verdict=Verdict.BELOW, counts=True),
        None,
        RunReading(ours=6.0, theirs=9.0, verdict=Verdict.BELOW, counts=True),
        None,
        RunReading(ours=5.0, theirs=9.0, verdict=Verdict.BELOW, counts=True),
    )


def test_a_run_that_held_two_rows_for_one_ability_gives_its_first() -> None:
    """A row has one reading a run, so a run's table that named an ability twice gives one."""
    twice = a_run(
        2,
        findings=(boss_gap(),),
        measures=measures_of(boss=(
            a_rate(STRIKE, 5.0, 9.0, verdict=Verdict.BELOW),
            a_rate(STRIKE, 2.0, 9.0, verdict=Verdict.BELOW),
        )),
    )

    [row] = rows_of([below(0, marked=True), below(1, marked=True), twice])

    assert row.readings[2] == RunReading(ours=5.0, theirs=9.0, verdict=Verdict.BELOW, counts=True)
    assert (row.same, row.judged) == (3, 3)


def test_a_tie_sits_on_neither_side() -> None:
    runs = [below(0, marked=True), below(1, marked=True), below(2, marked=True), below(3, 9.0)]

    [row] = rows_of(runs)

    assert (row.below, row.above, row.same, row.judged) == (3, 0, 3, 4)


def test_a_run_that_declined_to_judge_the_row_has_a_reading_that_does_not_count() -> None:
    gap = a_finding("compare.uptime.self.0.emberkin-0", ability_id=VISCERAL,
                    ability_name="Visceral Strength")
    runs = [
        a_run(i, findings=(gap,),
              measures=measures_of(auras=(a_buff(VISCERAL, 0.4, 0.6, verdict=Verdict.BELOW),)))
        for i in range(3)
    ]
    runs.append(a_run(3, measures=measures_of(
        auras=(a_buff(VISCERAL, 0.0, 0.6, verdict=Verdict.UNJUDGED),))))

    [row] = rows_of(runs)

    assert row.readings[3] == RunReading(
        ours=0.0, theirs=0.6, verdict=Verdict.UNJUDGED, counts=False)
    assert (row.below, row.judged, row.marked) == (3, 3, 3)


def test_a_debuff_shared_with_a_teammate_does_not_count_whatever_its_verdict() -> None:
    gap = a_finding("compare.uptime.debuff.0.emberkin-0", ability_id=PLAGUE,
                    ability_name="Blood Plague")
    runs = [
        a_run(i, findings=(gap,),
              measures=measures_of(debuffs=(a_debuff(PLAGUE, 0.5, 0.8, verdict=Verdict.BELOW),)))
        for i in range(3)
    ]
    runs.append(a_run(3, measures=measures_of(
        debuffs=(a_debuff(PLAGUE, 0.1, 0.8, verdict=Verdict.BELOW, shared_with=(701,)),))))

    [row] = rows_of(runs)

    assert row.kind == "debuff"
    assert row.readings[3] == RunReading(
        ours=0.1, theirs=0.8, verdict=Verdict.BELOW, counts=False)
    assert (row.below, row.same, row.judged, row.marked) == (3, 3, 3, 3)
    # The shared run's gap of 70 points is no part of the row's.
    assert row.gap == pytest.approx(0.3)


def test_a_row_sits_on_the_side_most_of_its_runs_sat_on_and_below_on_a_draw() -> None:
    def run(index: int, ours: float) -> CharacterRun:
        verdict = Verdict.BELOW if ours < 5 else Verdict.ABOVE if ours > 15 else Verdict.LEVEL
        finding = "rate" if verdict is Verdict.BELOW else "above"
        return a_run(
            index,
            findings=() if verdict is Verdict.LEVEL else (
                a_finding(f"compare.spells.{finding}.0.emberkin-0", ability_id=STRIKE,
                          ability_name="Vampiric Strike"),),
            measures=measures_of(boss=(a_rate(STRIKE, ours, 9.0, verdict=verdict),)),
        )

    [mostly_above] = rows_of([run(0, 20.0), run(1, 20.0), run(2, 20.0), run(3, 4.0)])
    [drawn] = rows_of([run(0, 20.0), run(1, 20.0), run(2, 20.0),
                       run(3, 4.0), run(4, 4.0), run(5, 4.0)])

    assert (mostly_above.side, mostly_above.same, mostly_above.judged) == (Verdict.ABOVE, 3, 4)
    assert (mostly_above.below, mostly_above.above) == (1, 3)
    assert (drawn.side, drawn.same, drawn.judged) == (Verdict.BELOW, 3, 6)
    # A draw carries both repeats, and is still one row.
    assert drawn.finding_ids == (
        f"character.repeat.compare.spells.above.{STRIKE}",
        f"character.repeat.compare.spells.rate.{STRIKE}",
    )


def test_marked_counts_the_runs_whose_own_comparison_gave_the_rows_side() -> None:
    # Six runs under the median: three judged below, two level, and one run over it judged above.
    runs = [below(i, marked=i < 3) for i in range(5)]
    runs.append(a_run(5, measures=measures_of(
        boss=(a_rate(STRIKE, 20.0, 9.0, verdict=Verdict.ABOVE),))))

    [row] = rows_of(runs)

    assert (row.side, row.same, row.judged) == (Verdict.BELOW, 5, 6)
    assert row.marked == 3


def test_a_rows_gap_is_taken_over_the_runs_on_its_side_alone() -> None:
    runs = [below(0, 6.0, marked=True), below(1, 7.0, marked=True), below(2, 8.0, marked=True)]
    runs.append(a_run(3, measures=measures_of(
        boss=(a_rate(STRIKE, 90.0, 9.0, verdict=Verdict.ABOVE),))))

    [row] = rows_of(runs)

    # (9 - 7) / 9, the middle of the three runs below; the run nine times over is left out.
    assert row.gap == pytest.approx(2 / 9)


def test_a_unanimous_rows_gap_is_its_directions_own_number() -> None:
    runs = [below(i, 7.0 - i / 10) for i in range(6)]
    [direction] = consistent_directions(runs)

    [row] = rows_of(runs)

    assert row.gap is not None
    assert direction.evidence[-1] == f"median gap {gap_words('boss', row.gap)}"


def test_a_share_gap_is_in_points_and_a_rate_gap_is_relative() -> None:
    runs = [
        a_run(i, measures=measures_of(
            trash=(a_rate(STRIKE, 5.0, 10.0, stretch=Stretch.TRASH),),
            auras=(a_buff(VISCERAL, 0.5, 0.6),),
            debuffs=(a_debuff(PLAGUE, 0.2, 0.6),),
        ))
        for i in range(6)
    ]

    gaps = {row.kind: row.gap for row in rows_of(runs)}

    assert gaps == {"trash": pytest.approx(0.5), "buff": pytest.approx(0.1),
                    "debuff": pytest.approx(0.4)}
    assert gap_words("trash", 0.5) == "50%"
    assert gap_words("buff", 0.1) == "10 points"
    assert gap_words("debuff", 0.4) == "40 points"


def test_a_repeat_on_trash_joins_the_trash_row_and_never_the_boss_one() -> None:
    both = measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0),),
        trash=(a_rate(STRIKE, 3.0, 10.0, stretch=Stretch.TRASH, verdict=Verdict.BELOW),),
    )
    runs = [a_run(i, findings=(trash_gap(),), measures=both) for i in range(3)]

    [row] = rows_of(runs)

    assert row.kind == "trash"
    assert row.readings[0] == RunReading(ours=3.0, theirs=10.0, verdict=Verdict.BELOW, counts=True)
    assert row.finding_ids == (f"character.repeat.compare.spells.trash.rate.{STRIKE}",)


@pytest.mark.parametrize(
    ("finding_id", "ability_id", "about"),
    [
        (f"character.direction.boss.{STRIKE}", STRIKE, ("boss", STRIKE)),
        (f"character.direction.trash.{STRIKE}", STRIKE, ("trash", STRIKE)),
        (f"character.direction.buff.{VISCERAL}", VISCERAL, ("buff", VISCERAL)),
        (f"character.direction.debuff.{PLAGUE}", PLAGUE, ("debuff", PLAGUE)),
        (f"character.repeat.compare.spells.rate.{STRIKE}", STRIKE, ("boss", STRIKE)),
        (f"character.repeat.compare.spells.above.{STRIKE}", STRIKE, ("boss", STRIKE)),
        (f"character.repeat.compare.spells.trash.rate.{STRIKE}", STRIKE, ("trash", STRIKE)),
        (f"character.repeat.compare.spells.trash.above.{STRIKE}", STRIKE, ("trash", STRIKE)),
        (f"character.repeat.compare.uptime.self.{VISCERAL}", VISCERAL, ("buff", VISCERAL)),
        (f"character.repeat.compare.uptime.debuff.{PLAGUE}", PLAGUE, ("debuff", PLAGUE)),
        # A cast the top parses made and we never did has no rate of ours to tabulate.
        (f"character.repeat.compare.spells.missing.{STRIKE}", STRIKE, None),
        ("character.direction.stat.haste", None, None),
        ("character.repeat.compare.gear.enchant.7", None, None),
        ("character.repeat.compare.gear.tier", None, None),
        ("character.repeat.trash.overage", None, None),
        (DIRECTIONS_WITHHELD_ID, None, None),
    ],
)
def test_a_finding_names_the_table_and_the_ability_it_is_about_or_neither(
    finding_id: str, ability_id: int | None, about: tuple[str, int] | None
) -> None:
    finding = a_finding(finding_id, slug="", ability_id=ability_id)

    assert measure_of(finding) == about


def test_the_ids_the_two_rules_mint_are_the_ids_the_join_reads() -> None:
    """Minted by the rules themselves, never spelled here: the join cannot drift from them."""
    gap = a_finding("compare.uptime.self.0.emberkin-0", ability_id=VISCERAL,
                    ability_name="Visceral Strength")
    runs = [
        a_run(i, findings=(boss_gap(), trash_gap(), gap), measures=measures_of(
            boss=(a_rate(STRIKE, 7.0, 9.0),),
            trash=(a_rate(STRIKE, 7.0, 9.0, stretch=Stretch.TRASH),),
            auras=(a_buff(VISCERAL, 0.4, 0.6),),
            debuffs=(a_debuff(PLAGUE, 0.4, 0.6),),
            stats=(a_stat("haste", 0.38, 0.30),),
        ))
        for i in range(6)
    ]
    found = consistent_directions(runs) + repeated_judgements(runs)

    joined = {finding.id: measure_of(finding) for finding in found}

    assert joined == {
        f"character.direction.boss.{STRIKE}": ("boss", STRIKE),
        f"character.direction.trash.{STRIKE}": ("trash", STRIKE),
        f"character.direction.buff.{VISCERAL}": ("buff", VISCERAL),
        f"character.direction.debuff.{PLAGUE}": ("debuff", PLAGUE),
        "character.direction.stat.haste": None,
        f"character.repeat.compare.spells.rate.{STRIKE}": ("boss", STRIKE),
        f"character.repeat.compare.spells.trash.rate.{STRIKE}": ("trash", STRIKE),
        f"character.repeat.compare.uptime.self.{VISCERAL}": ("buff", VISCERAL),
    }


def test_findings_that_are_no_row_make_none() -> None:
    missing = a_finding("compare.spells.missing.0.emberkin-0", ability_id=STRIKE,
                        ability_name="Vampiric Strike")
    tier = a_finding("compare.gear.tier.emberkin-0")
    runs = [a_run(i, findings=(missing, tier),
                  measures=measures_of(stats=(a_stat("haste", 0.38, 0.30),)))
            for i in range(6)]
    found = consistent_directions(runs) + repeated_judgements(runs)

    assert len(found) == 3
    assert measure_rows(runs, found) == ()


def test_a_finding_no_run_holds_a_reading_for_makes_no_row() -> None:
    """A run can make the judgement and hand over no measures: there is nothing to tabulate."""
    runs = [a_run(i, findings=(boss_gap(),)) for i in range(3)]
    [repeat] = repeated_judgements(runs)

    assert measure_of(repeat) == ("boss", STRIKE)
    assert measure_rows(runs, [repeat]) == ()


def test_rows_come_in_the_order_of_the_first_finding_each_carries() -> None:
    measures: PlayerMeasures = measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0),),
        auras=(a_buff(VISCERAL, 0.3, 0.6),),
        debuffs=(a_debuff(PLAGUE, 0.5, 0.6),),
    )
    runs = [a_run(i, findings=(boss_gap(),), measures=measures) for i in range(6)]
    found = consistent_directions(runs) + repeated_judgements(runs)

    rows = measure_rows(runs, found)

    # Directions by their median gap: 30 points, then 22%, then 10 points; the repeat about
    # the boss casts joins the row its direction already opened.
    assert [finding.id for finding in found][:3] == [
        f"character.direction.buff.{VISCERAL}",
        f"character.direction.boss.{STRIKE}",
        f"character.direction.debuff.{PLAGUE}",
    ]
    assert [row.kind for row in rows] == ["buff", "boss", "debuff"]
    assert measure_rows(runs, list(reversed(found)))[0].kind == "boss"


def test_a_row_is_named_as_the_first_run_that_holds_it_spells_it() -> None:
    runs = [
        a_run(i, findings=(boss_gap(),), measures=measures_of(
            boss=(a_rate(STRIKE, 7.0, 9.0, name="Heart Strike" if i == 0 else "Vampiric Strike"),)))
        for i in range(3)
    ]

    [row] = rows_of(runs)

    assert row.name == "Heart Strike"


def test_a_row_no_run_counted_for_has_no_gap() -> None:
    gap = a_finding("compare.uptime.debuff.0.emberkin-0", ability_id=PLAGUE,
                    ability_name="Blood Plague")
    runs = [
        a_run(i, findings=(gap,), measures=measures_of(
            debuffs=(a_debuff(PLAGUE, 0.1, 0.8, verdict=Verdict.BELOW, shared_with=(701,)),)))
        for i in range(3)
    ]

    [row] = rows_of(runs)

    assert (row.same, row.judged, row.marked, row.gap) == (0, 0, 0, None)

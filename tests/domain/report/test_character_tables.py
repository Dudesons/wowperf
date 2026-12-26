# ABOUTME: Behaviour tests for the character page's tables: one ability a row, one run a column.
# ABOUTME: Every cell, count and mark is a string or a flag the builder decided, never the template.

from collections.abc import Sequence

from tests.domain.character.builders import (
    a_buff,
    a_debuff,
    a_finding,
    a_rate,
    a_run,
    a_stat,
    measures_of,
)
from tests.domain.report.test_character_build import a_report
from wowperf.domain.character.model import CharacterRun
from wowperf.domain.character.patterns import (
    DIRECTION_DETAIL,
    REPEAT_DETAIL,
    consistent_directions,
    repeated_judgements,
)
from wowperf.domain.comparison.measures import Stretch, Verdict
from wowperf.domain.findings import Finding
from wowperf.domain.report.character_model import (
    CharacterReport,
    RunCell,
    RunsRow,
    all_character_ledger_rows,
)
from wowperf.domain.report.model import Badge, Method

STRIKE = 433895
BOIL = 50842
PLAGUE = 55078
VISCERAL = 461130
NO_READING = "–"


def boss_gap(ability_id: int = STRIKE, name: str = "Vampiric Strike") -> Finding:
    return a_finding("compare.spells.rate.0.emberkin-0", ability_id=ability_id, ability_name=name)


def a_page_of(runs: Sequence[CharacterRun]) -> CharacterReport:
    """The page the command builds: its findings are the runs' own, directions first."""
    return a_report(runs=runs, findings=consistent_directions(runs) + repeated_judgements(runs))


def six_runs() -> list[CharacterRun]:
    """Six runs under their median on four measures. The first four judged the boss casts
    below; the debuff was shared in the last, which also measured no buff."""
    return [
        a_run(i, findings=(boss_gap(),) if i < 4 else (), measures=measures_of(
            boss=(a_rate(STRIKE, 7.0, 9.0,
                         verdict=Verdict.BELOW if i < 4 else Verdict.LEVEL),),
            trash=(a_rate(STRIKE, 5.0, 10.0, stretch=Stretch.TRASH),),
            auras=(a_buff(VISCERAL, 0.48, 0.60),) if i < 5 else (),
            debuffs=(a_debuff(PLAGUE, 0.60, 0.80, verdict=Verdict.BELOW,
                              shared_with=(701,) if i == 5 else ()),),
            stats=(a_stat("haste", 0.38, 0.30),),
        ))
        for i in range(6)
    ]


def the_row(report: CharacterReport, heading: str, name: str = "") -> RunsRow:
    [table] = [table for table in report.tables if table.heading.startswith(heading)]
    [row] = [row for row in table.rows if not name or row.name == name]
    return row


def test_a_family_with_a_row_has_a_table_in_the_page_s_order_whatever_the_rows_order() -> None:
    # The rows come trash first, by their median gap: the tables keep their own order.
    report = a_page_of(six_runs())

    assert [table.heading for table in report.tables] == [
        "Casts on boss pulls, run by run",
        "Casts on shared trash packs, run by run",
    ]
    assert [row.finding_id for table in report.tables for row in table.rows] == [
        f"character.direction.boss.{STRIKE}", f"character.direction.trash.{STRIKE}",
    ]


def test_each_of_the_four_families_has_its_table_and_a_stat_has_none() -> None:
    runs = [
        a_run(i, measures=measures_of(
            boss=(a_rate(STRIKE, 7.0, 9.0),),
            trash=(a_rate(STRIKE, 5.0, 10.0, stretch=Stretch.TRASH),),
            auras=(a_buff(VISCERAL, 0.48, 0.60),),
            debuffs=(a_debuff(PLAGUE, 0.60, 0.80),),
            stats=(a_stat("haste", 0.38, 0.30),),
        ))
        for i in range(6)
    ]

    report = a_page_of(runs)

    assert [table.heading for table in report.tables] == [
        "Casts on boss pulls, run by run",
        "Casts on shared trash packs, run by run",
        "Buff uptime, run by run",
        "Debuff coverage, run by run",
    ]
    assert [row.finding_id for row in report.direction_rows] == ["character.direction.stat.haste"]


def test_a_page_with_no_row_has_no_table() -> None:
    assert a_report().tables == ()
    assert a_report().table_methods == ()


def test_every_table_wears_the_derived_badge() -> None:
    for table in a_page_of(six_runs()).tables:
        assert table.badge == Badge(label="derived", tint="badge-derived")


def test_a_cast_cell_is_ours_against_that_runs_median_a_minute() -> None:
    runs = six_runs()
    runs[1] = a_run(1, measures=measures_of(
        boss=(a_rate(STRIKE, 3.24, 4.55),),
        trash=(a_rate(STRIKE, 5.0, 10.0, stretch=Stretch.TRASH),)))

    row = the_row(a_page_of(runs), "Casts on boss pulls")

    assert [cell.text for cell in row.cells] == [
        "7.0 / 9.0", "3.2 / 4.5", "7.0 / 9.0", "7.0 / 9.0", "7.0 / 9.0", "7.0 / 9.0",
    ]


def test_a_share_cell_is_ours_against_that_runs_median_in_percent() -> None:
    runs = [
        a_run(i, measures=measures_of(
            auras=(a_buff(VISCERAL, 0.62 if i else 0.488, 0.80),),
            debuffs=(a_debuff(PLAGUE, 0.60, 0.80),),
        ))
        for i in range(6)
    ]
    report = a_page_of(runs)

    assert [cell.text for cell in the_row(report, "Buff uptime").cells][:2] == [
        "49% / 80%", "62% / 80%"]
    assert the_row(report, "Debuff coverage").cells[0].text == "60% / 80%"


def test_a_cell_is_marked_where_that_runs_own_comparison_judged_it_below_or_above() -> None:
    runs = six_runs()
    runs[4] = a_run(4, measures=measures_of(
        boss=(a_rate(STRIKE, 20.0, 9.0, verdict=Verdict.ABOVE),)))

    row = the_row(a_page_of(runs), "Casts on boss pulls")

    # Four runs judged it below, one above, and the last sat under its median and was judged
    # level: under the median is not a mark, the run's own verdict is.
    assert [cell.mark for cell in row.cells] == ["below", "below", "below", "below", "above", ""]
    assert not any(cell.dimmed for cell in row.cells)


def test_a_run_that_did_not_count_for_the_row_is_dimmed_and_never_marked() -> None:
    gap = a_finding("compare.uptime.debuff.0.emberkin-0", ability_id=PLAGUE,
                    ability_name="Blood Plague")
    runs = [
        a_run(i, findings=(gap,), measures=measures_of(
            debuffs=(a_debuff(PLAGUE, 0.60, 0.80, verdict=Verdict.BELOW),)))
        for i in range(3)
    ]
    runs.append(a_run(3, measures=measures_of(debuffs=(
        a_debuff(PLAGUE, 0.10, 0.80, verdict=Verdict.BELOW, shared_with=(701,)),))))
    runs.append(a_run(4, measures=measures_of(debuffs=(
        a_debuff(PLAGUE, 0.05, 0.80, verdict=Verdict.BOSSES_ONLY),))))

    row = the_row(a_page_of(runs), "Debuff coverage")

    assert row.cells[2] == RunCell(text="60% / 80%", mark="below")
    assert row.cells[3] == RunCell(text="10% / 80%", dimmed=True)
    assert row.cells[4] == RunCell(text="5% / 80%", dimmed=True)


def test_a_run_with_no_reading_has_a_dash_that_is_neither_marked_nor_dimmed() -> None:
    runs = [a_run(i, findings=(boss_gap(),), measures=measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0, verdict=Verdict.BELOW),))) for i in range(3)]
    runs += [a_run(3), a_run(4, measures=measures_of())]

    row = the_row(a_page_of(runs), "Casts on boss pulls")

    assert row.cells[3] == row.cells[4] == RunCell(text=NO_READING)


def test_the_last_columns_say_the_side_how_many_were_marked_and_the_median_gap() -> None:
    report = a_page_of(six_runs())
    boss = the_row(report, "Casts on boss pulls")
    trash = the_row(report, "Casts on shared trash packs")

    assert (boss.same, boss.marked, boss.gap) == ("Below in 6 of 6", "4", "22%")
    assert (trash.same, trash.marked, trash.gap) == ("Below in 6 of 6", "0", "50%")


def test_a_share_s_gap_is_in_points_and_a_row_above_says_above() -> None:
    runs = [a_run(i, measures=measures_of(auras=(a_buff(VISCERAL, 0.80, 0.60),)))
            for i in range(6)]

    row = the_row(a_page_of(runs), "Buff uptime")

    assert (row.same, row.gap) == ("Above in 6 of 6", "20 points")


def test_a_row_no_run_counted_for_has_a_dash_for_its_gap() -> None:
    gap = a_finding("compare.uptime.debuff.0.emberkin-0", ability_id=PLAGUE,
                    ability_name="Blood Plague")
    runs = [
        a_run(i, findings=(gap,), measures=measures_of(
            debuffs=(a_debuff(PLAGUE, 0.1, 0.8, verdict=Verdict.BELOW, shared_with=(701,)),)))
        for i in range(3)
    ]

    row = the_row(a_page_of(runs), "Debuff coverage")

    assert (row.same, row.marked, row.gap) == ("Below in 0 of 0", "0", NO_READING)


def test_two_rows_of_one_table_that_share_a_name_each_state_their_id() -> None:
    runs = [
        a_run(i, measures=measures_of(boss=(
            a_rate(STRIKE, 7.0, 9.0, name="Blood Boil"),
            a_rate(BOIL, 5.0, 9.0, name="Blood Boil"),
            a_rate(PLAGUE, 6.0, 9.0, name="Heart Strike"),
        )))
        for i in range(6)
    ]

    [table] = a_page_of(runs).tables

    assert [(row.name, row.id_note) for row in table.rows] == [
        ("Blood Boil", f"id {BOIL}"), ("Heart Strike", ""), ("Blood Boil", f"id {STRIKE}"),
    ]


def test_a_name_shared_across_two_tables_states_no_id() -> None:
    # Vampiric Strike has a row on bosses and one on trash: each is alone in its table.
    report = a_page_of(six_runs())

    assert [row.id_note for table in report.tables for row in table.rows] == ["", ""]


def test_a_row_is_anchored_by_its_first_finding_and_carries_the_others() -> None:
    row = the_row(a_page_of(six_runs()), "Casts on boss pulls")

    assert row.finding_id == f"character.direction.boss.{STRIKE}"
    assert row.also == (f"character.repeat.compare.spells.rate.{STRIKE}",)
    assert (row.ability_id, row.name) == (STRIKE, "Vampiric Strike")


def test_a_finding_a_row_carries_is_no_longer_a_card() -> None:
    report = a_page_of(six_runs())
    in_rows = {one for table in report.tables for row in table.rows
               for one in (row.finding_id, *row.also)}

    cards = [row.finding_id for row in all_character_ledger_rows(report)]

    assert in_rows == {
        f"character.direction.boss.{STRIKE}",
        f"character.direction.trash.{STRIKE}",
        f"character.repeat.compare.spells.rate.{STRIKE}",
    }
    # The buff and the debuff were each judged in five runs, one short of a direction.
    assert cards == ["character.direction.stat.haste"]
    assert not in_rows & set(cards)


def test_every_finding_is_a_row_or_a_card_and_never_both_or_neither() -> None:
    runs = six_runs()
    found = consistent_directions(runs) + repeated_judgements(runs)
    report = a_report(runs=runs, findings=found)

    placed = [one for table in report.tables for row in table.rows
              for one in (row.finding_id, *row.also)]
    placed += [row.finding_id for row in all_character_ledger_rows(report)]

    assert sorted(placed) == sorted(finding.id for finding in found)


def test_the_two_methods_are_stated_once_each_for_the_tables_under_a_short_label() -> None:
    assert a_page_of(six_runs()).table_methods == (
        Method(label="Every run, the same side", text=DIRECTION_DETAIL),
        Method(label="Judged again and again", text=REPEAT_DETAIL),
    )


def test_a_method_no_row_carries_is_not_stated() -> None:
    repeats_only = [a_run(i, findings=(boss_gap(),), measures=measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0, verdict=Verdict.BELOW),))) for i in range(3)]
    directions_only = [a_run(i, measures=measures_of(boss=(a_rate(STRIKE, 7.0, 9.0),)))
                       for i in range(6)]

    assert [m.label for m in a_page_of(repeats_only).table_methods] == ["Judged again and again"]
    assert [m.label for m in a_page_of(directions_only).table_methods] == [
        "Every run, the same side"]


def test_the_page_knows_which_kinds_of_finding_its_tables_carry() -> None:
    """A heading over the cards that are left is drawn where it has cards, and its empty state
    only where no row carries a finding of its kind either."""
    both = a_page_of(six_runs())
    neither = a_report()
    repeats_only = a_page_of([a_run(i, findings=(boss_gap(),), measures=measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0, verdict=Verdict.BELOW),))) for i in range(3)])

    assert (both.directions_tabled, both.repeats_tabled) == (True, True)
    assert (neither.directions_tabled, neither.repeats_tabled) == (False, False)
    assert (repeats_only.directions_tabled, repeats_only.repeats_tabled) == (False, True)

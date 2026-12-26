# ABOUTME: Behaviour tests for a character page's figures: what a note of these runs may name.
# ABOUTME: Three counts of the runs, then one figure per row under the key a run gives it.

from tests.domain.character.builders import (
    a_buff,
    a_debuff,
    a_finding,
    a_rate,
    a_run,
    measures_of,
)
from tests.domain.report.test_figures import a_loaded
from wowperf.domain.character.model import CharacterRun, LeftOut, Selection
from wowperf.domain.character.patterns import consistent_directions, repeated_judgements
from wowperf.domain.character.rows import measure_rows
from wowperf.domain.comparison.measures import Stretch, Verdict
from wowperf.domain.findings import Confidence
from wowperf.domain.report.character_figures import CharacterFigure, character_figures
from wowperf.domain.report.figures import run_figures

STRIKE = 433895
PLAGUE = 55078
VISCERAL = 461130
SELECTION = Selection(
    spec="Blood",
    left_out=(LeftOut(dungeon="Murder Row", reason="no ranked run as Blood"),
              LeftOut(dungeon="Kings' Rest", reason="no ranked run as Blood")),
)


def figures_of(runs: list[CharacterRun],
               selection: Selection = SELECTION) -> tuple[CharacterFigure, ...]:
    found = consistent_directions(runs) + repeated_judgements(runs)
    return character_figures(runs, selection, measure_rows(runs, found))


def six_runs() -> list[CharacterRun]:
    """Six runs under their median on four measures; the first four judged the boss casts below."""
    gap = a_finding("compare.spells.rate.0.emberkin-0", ability_id=STRIKE,
                    ability_name="Vampiric Strike")
    return [
        a_run(i, in_time=i != 2, findings=(gap,) if i < 4 else (), measures=measures_of(
            boss=(a_rate(STRIKE, 7.0, 9.0,
                         verdict=Verdict.BELOW if i < 4 else Verdict.LEVEL),),
            trash=(a_rate(STRIKE, 5.0, 10.0, stretch=Stretch.TRASH),),
            auras=(a_buff(VISCERAL, 0.48, 0.60),),
            debuffs=(a_debuff(PLAGUE, 0.60, 0.80),),
        ))
        for i in range(6)
    ]


def test_the_three_counts_of_the_runs_come_first_in_the_tiles_order() -> None:
    first = figures_of(six_runs())[:3]

    assert [(figure.key, figure.label, figure.ours) for figure in first] == [
        ("runs.read", "Runs read", "6"),
        ("runs.timed", "Runs timed", "5"),
        ("dungeons.left_out", "Dungeons left out", "2"),
    ]


def test_a_count_of_the_runs_is_measured_and_has_no_gap_side_or_finding() -> None:
    for figure in figures_of(six_runs())[:3]:
        assert figure.confidence is Confidence.MEASURED
        assert (figure.gap, figure.side, figure.marked, figure.finding_id) == (
            None, None, None, None)


def test_with_no_run_and_no_row_the_counts_are_still_there() -> None:
    found = character_figures([], Selection(spec="Blood"), ())

    assert [(figure.key, figure.ours) for figure in found] == [
        ("runs.read", "0"), ("runs.timed", "0"), ("dungeons.left_out", "0"),
    ]


def test_a_row_has_a_figure_under_the_key_a_run_gives_the_same_ability() -> None:
    keys = [figure.key for figure in figures_of(six_runs())[3:]]

    # In the rows' order: the directions by their median gap, 50%, 22%, 20 points, 12 points.
    assert keys == [
        f"cast.trash.{STRIKE}", f"cast.boss.{STRIKE}", f"debuff.{PLAGUE}", f"buff.{VISCERAL}",
    ]


def test_a_rows_key_is_one_the_runs_own_figures_hold() -> None:
    """The same key names the same ability in a run's findings file and on this page."""
    runs = six_runs()
    of_one_run = {
        figure.key
        for figure in run_figures(a_loaded(), None, runs[0].findings, runs[0].measures,
                                  runs[0].subject_slug)
    }

    of_the_rows = {figure.key for figure in figures_of(runs)[3:]}

    assert len(of_the_rows) == 4
    assert of_the_rows <= of_one_run


def test_a_rows_figure_counts_the_runs_on_its_side_of_those_that_count() -> None:
    by_key = {figure.key: figure for figure in figures_of(six_runs())}

    assert by_key[f"cast.boss.{STRIKE}"] == CharacterFigure(
        key=f"cast.boss.{STRIKE}",
        label="Vampiric Strike, casts a minute on bosses: runs below top parses",
        ours="6 of 6 runs",
        gap="22%",
        confidence=Confidence.DERIVED,
        finding_id=f"character.direction.boss.{STRIKE}",
        side=Verdict.BELOW,
        marked="4 of 6 runs",
    )


def test_a_cast_rates_gap_is_a_percentage_and_a_shares_is_in_points() -> None:
    by_key = {figure.key: figure for figure in figures_of(six_runs())}

    assert by_key[f"cast.trash.{STRIKE}"].gap == "50%"
    assert by_key[f"buff.{VISCERAL}"].gap == "12 points"
    assert by_key[f"debuff.{PLAGUE}"].gap == "20 points"


def test_each_family_is_labelled_by_what_it_measures_and_the_rows_side() -> None:
    above = [
        a_run(i, measures=measures_of(auras=(a_buff(VISCERAL, 0.80, 0.60),)))
        for i in range(6)
    ]
    labels = {figure.key: figure.label for figure in figures_of(six_runs())}

    assert labels[f"cast.trash.{STRIKE}"] == (
        "Vampiric Strike, casts a minute on trash: runs below top parses")
    assert labels[f"buff.{VISCERAL}"] == "Visceral Strength, uptime: runs below top parses"
    assert labels[f"debuff.{PLAGUE}"] == "Blood Plague, uptime on enemies: runs below top parses"
    assert figures_of(above)[3].label == "Visceral Strength, uptime: runs above top parses"
    assert figures_of(above)[3].side is Verdict.ABOVE


def test_a_rows_figure_names_the_first_finding_the_row_carries() -> None:
    gap = a_finding("compare.spells.trash.rate.0.emberkin-0", ability_id=STRIKE,
                    ability_name="Vampiric Strike")
    runs = [
        a_run(i, findings=(gap,), measures=measures_of(
            trash=(a_rate(STRIKE, 3.0, 10.0, stretch=Stretch.TRASH, verdict=Verdict.BELOW),)))
        for i in range(3)
    ]

    figure = figures_of(runs)[3]

    assert figure.finding_id == f"character.repeat.compare.spells.trash.rate.{STRIKE}"
    assert (figure.ours, figure.marked) == ("3 of 3 runs", "3 of 3 runs")


def test_a_row_no_run_counted_for_has_a_figure_with_no_gap() -> None:
    gap = a_finding("compare.uptime.debuff.0.emberkin-0", ability_id=PLAGUE,
                    ability_name="Blood Plague")
    runs = [
        a_run(i, findings=(gap,), measures=measures_of(
            debuffs=(a_debuff(PLAGUE, 0.1, 0.8, verdict=Verdict.BELOW, shared_with=(701,)),)))
        for i in range(3)
    ]

    figure = figures_of(runs)[3]

    assert (figure.ours, figure.gap) == ("0 of 0 runs", None)


def test_a_figure_is_written_to_the_file_as_words_and_no_number() -> None:
    dumped = figures_of(six_runs())[4].model_dump(mode="json")

    assert dumped == {
        "key": f"cast.boss.{STRIKE}",
        "label": "Vampiric Strike, casts a minute on bosses: runs below top parses",
        "ours": "6 of 6 runs",
        "gap": "22%",
        "confidence": "derived",
        "finding_id": f"character.direction.boss.{STRIKE}",
        "side": "below",
        "marked": "4 of 6 runs",
    }

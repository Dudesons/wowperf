# ABOUTME: Behaviour tests for a run page's opening: its tiles, and what the run's note says.
# ABOUTME: Every figure on it is one the run's figures hold, and the note orders the points.

import pytest

from wowperf.domain.comparison.measures import Verdict
from wowperf.domain.findings import Confidence
from wowperf.domain.report.figures import Figure
from wowperf.domain.report.model import Badge, Opening, Said, Strip, Tile, TooltipLine
from wowperf.domain.report.note import NoteError
from wowperf.domain.report.opening import NO_REFERENCE, build_opening, check_note, parse_run_note

DERIVED = Badge(label="derived", tint="badge-derived")
MEASURED = Badge(label="measured", tint="badge-measured")


def compared(key: str, label: str, ours: str, median: str, low: str, high: str,
             **fields: object) -> Figure:
    """A figure beside a sample of five."""
    return Figure(
        key=key, label=label, ours=ours, median=median, low=low, high=high, sample=5,
        confidence=Confidence.DERIVED, **fields,  # type: ignore[arg-type]
    )


TIME = compared("key.time", "Key time", "25:24", "21:25", "20:54", "21:32",
                finding_id="compare.duration")
DEATHS = compared("key.deaths", "Deaths", "2", "0", "0", "2")
DOWNTIME = compared("key.downtime", "Time between packs", "0:57", "1:05", "0:43", "1:11")
KICKS = compared("key.kicks", "Share of enemy casts kicked", "46%", "44%", "42%", "46%")
SHIELD = compared(
    "cast.boss.2001", "Shield Slam, casts a minute on bosses", "1.4", "2.6", "1.9", "3.7",
    verdict=Verdict.BELOW, finding_id="compare.spells.2001.emberkin-0",
    strip=Strip(low="51.4", width="48.6", median="70.3", ours="37.8"),
)
COST = Figure(
    key="cost.deaths.total", label="Time the group played without a dead player", ours="0:22",
    confidence=Confidence.MEASURED, finding_id="deaths.total",
)
ALONE = Figure(key="key.time", label="Key time", ours="31:49", confidence=Confidence.MEASURED)
FIGURES = (SHIELD, COST, KICKS, DOWNTIME, DEATHS, TIME)

NOTE = """\
status = "draft"
headline = "The time was lost inside the pulls"
summary = "The key took {key.time}, against {key.time:median} for the fast runs."

[[work]]
title = "Cast Shield Slam more often on bosses"
why = "{cast.boss.2001} a minute, where the top parses cast it {cast.boss.2001:median}."
measure = "cast.boss.2001"

[[work]]
title = "Two deaths early in the key"
why = "They cost {cost.deaths.total} of play."
measure = "cost.deaths.total"

[[work]]
title = "Call the route before the key starts"
why = "Nothing in the log measures it."
"""


def a_note(text: str = NOTE) -> object:
    return parse_run_note("run.toml", text)


def opening(text: str = NOTE, figures: tuple[Figure, ...] = FIGURES) -> Opening:
    return build_opening(figures, parse_run_note("run.toml", text))


def test_with_no_figure_and_no_note_the_opening_holds_nothing() -> None:
    assert build_opening((), None) == Opening()


def test_the_tiles_are_the_key_s_four_figures_in_the_page_s_order() -> None:
    # The figures arrive in another order, and a player's figure is among them.
    tiles = build_opening(FIGURES, None).tiles

    assert [tile.label for tile in tiles] == [
        "Key time", "Deaths", "Time between packs", "Share of enemy casts kicked",
    ]


def test_a_tile_states_ours_then_the_sample_s_median_and_range() -> None:
    assert build_opening((TIME,), None).tiles == (
        Tile(
            value="25:24", label="Key time", badge=DERIVED,
            median="median of 5 fast runs: 21:25", spread="range 20:54 to 21:32",
        ),
    )


def test_a_run_that_was_not_compared_has_its_own_figure_alone_on_a_tile() -> None:
    assert build_opening((ALONE,), None).tiles == (
        Tile(value="31:49", label="Key time", badge=MEASURED),
    )


def test_without_a_note_the_opening_is_its_tiles_and_orders_nothing() -> None:
    found = build_opening(FIGURES, None)

    assert (found.headline, found.is_draft, found.summary, found.work) == ("", False, (), ())


def test_a_note_gives_the_opening_its_headline() -> None:
    assert opening().headline == "The time was lost inside the pulls"


def test_a_draft_is_marked_and_a_validated_note_is_not() -> None:
    assert opening().is_draft is True
    assert opening(NOTE.replace('"draft"', '"validated"')).is_draft is False


def test_the_summary_is_cut_at_its_figures_each_written_out() -> None:
    assert [part.text for part in opening().summary] == [
        "The key took ", "25:24", ", against ", "21:25", " for the fast runs.",
    ]


def test_a_figure_in_the_prose_carries_its_panel_and_words_carry_none() -> None:
    words, ours, _, median, _ = opening().summary

    assert words == Said(text="The key took ")
    assert ours.heading == median.heading == "Key time"
    # Ours and the median are one figure: the two say the same thing.
    assert ours.tooltip is not None and ours.tooltip == median.tooltip


def test_a_figure_s_panel_states_ours_then_what_stands_beside_it() -> None:
    panel = opening().work[0].why[0].tooltip

    assert panel is not None
    assert panel.lines == (
        TooltipLine(label="This run", value="1.4", tier=DERIVED),
        TooltipLine(label="Median of 5 top parses", value="2.6"),
        TooltipLine(label="Range", value="1.9 to 3.7"),
        TooltipLine(label="Against the sample", value="Below"),
    )
    assert panel.note == ""


def test_a_figure_with_no_verdict_states_none_in_its_panel() -> None:
    panel = opening().summary[1].tooltip

    assert panel is not None
    assert [line.label for line in panel.lines] == ["This run", "Median of 5 fast runs", "Range"]


def test_a_figure_with_nothing_beside_it_says_so_in_its_panel() -> None:
    panel = opening().work[1].why[1].tooltip

    assert panel is not None
    # A measured figure is the panel's default tier, and is not marked.
    assert panel.lines == (TooltipLine(label="This run", value="0:22"),)
    assert panel.note == f"With {NO_REFERENCE}."


def test_the_points_keep_the_note_s_order() -> None:
    assert [point.title for point in opening().work] == [
        "Cast Shield Slam more often on bosses",
        "Two deaths early in the key",
        "Call the route before the key starts",
    ]


def test_a_point_is_followed_by_its_figure_beside_the_sample() -> None:
    follows = opening().work[0].follows

    assert follows is not None
    assert follows.model_dump() == {
        "label": "Shield Slam, casts a minute on bosses",
        "badge": {"label": "derived", "tint": "badge-derived"},
        "ours": "1.4",
        "reference": "median of 5 top parses 2.6",
        "spread": "range 1.9 to 3.7",
        "verdict": "below",
        "finding_id": "compare.spells.2001.emberkin-0",
        "strip": {"low": "51.4", "width": "48.6", "median": "70.3", "ours": "37.8"},
        "mark": "below",
    }


MARKS = {
    Verdict.BELOW: "below",
    Verdict.ABOVE: "above",
    Verdict.LEVEL: "",
    Verdict.UNJUDGED: "",
    Verdict.BOSSES_ONLY: "",
}


@pytest.mark.parametrize("verdict", Verdict)
def test_a_point_s_figure_is_marked_only_where_it_sits_below_or_above(verdict: Verdict) -> None:
    """The mark says a direction: a figure inside the range, or one not judged, has none."""
    judged = SHIELD.model_copy(update={"verdict": verdict})

    point = build_opening((judged, COST, TIME), parse_run_note("run.toml", NOTE)).work[0]

    assert point.follows is not None
    assert point.follows.mark == MARKS[verdict]
    assert point.follows.strip == SHIELD.strip


def test_a_point_followed_by_a_figure_with_no_sample_has_no_strip_and_no_mark() -> None:
    follows = opening().work[1].follows

    assert follows is not None
    assert (follows.strip, follows.mark) == (None, "")


VERDICTS = {
    Verdict.BELOW: "Below",
    Verdict.ABOVE: "Above",
    Verdict.LEVEL: "Level",
    Verdict.UNJUDGED: "Not judged",
    Verdict.BOSSES_ONLY: "Not judged",
}


@pytest.mark.parametrize("verdict", Verdict)
def test_a_point_and_its_figure_s_panel_say_the_comparison_s_verdict(verdict: Verdict) -> None:
    judged = SHIELD.model_copy(update={"verdict": verdict})

    point = build_opening((judged, COST, TIME), parse_run_note("run.toml", NOTE)).work[0]

    assert point.follows is not None
    assert point.follows.verdict == VERDICTS[verdict].lower()
    panel = point.why[0].tooltip
    assert panel is not None
    assert panel.lines[-1] == TooltipLine(label="Against the sample", value=VERDICTS[verdict])


def test_a_point_followed_by_a_cost_shows_it_alone_and_says_so() -> None:
    follows = opening().work[1].follows

    assert follows is not None
    assert (follows.ours, follows.reference) == ("0:22", NO_REFERENCE)
    assert (follows.spread, follows.verdict) == ("", "")
    assert follows.badge == MEASURED


def test_a_point_that_names_no_figure_is_followed_by_none() -> None:
    assert opening().work[2].follows is None


def test_a_figure_no_finding_states_links_to_none() -> None:
    text = NOTE.replace('measure = "cast.boss.2001"', 'measure = "key.deaths"')

    follows = opening(text).work[0].follows

    assert follows is not None and follows.finding_id == ""


def test_a_sample_of_one_is_named_in_the_singular() -> None:
    one = SHIELD.model_copy(update={"sample": 1})

    found = build_opening((one, COST, TIME), parse_run_note("run.toml", NOTE))

    assert found.work[0].follows is not None
    assert found.work[0].follows.reference == "median of 1 top parse 2.6"


def test_a_note_that_names_what_the_run_has_is_let_through() -> None:
    check_note("run.toml", a_note(), FIGURES)  # type: ignore[arg-type]


def test_a_note_naming_a_figure_the_run_does_not_have_is_refused() -> None:
    with pytest.raises(NoteError) as refused:
        check_note("run.toml", a_note(), (TIME, COST))  # type: ignore[arg-type]

    assert str(refused.value).splitlines() == [
        "run.toml: the point « Cast Shield Slam more often on bosses » follows cast.boss.2001, "
        "no measure of this run",
        "run.toml: {cast.boss.2001} names no measure of this run",
        "run.toml: {cast.boss.2001:median} names no measure of this run",
    ]


def test_a_note_naming_a_median_the_run_was_not_given_is_refused() -> None:
    with pytest.raises(NoteError) as refused:
        check_note("run.toml", a_note(), (ALONE, SHIELD, COST))  # type: ignore[arg-type]

    assert str(refused.value) == (
        "run.toml: {key.time:median} has no figure as a sample's median"
    )


def test_a_run_s_note_states_no_figure_of_its_own() -> None:
    with pytest.raises(NoteError) as refused:
        parse_run_note("run.toml", NOTE.replace("They cost", "The 2 deaths cost"))

    assert str(refused.value) == (
        "run.toml, line 12: a note states no figure of its own, it names a measure in "
        "braces: The 2 deaths cost {cost.deaths.total} of play."
    )


def test_a_run_s_note_takes_no_side_but_the_median() -> None:
    # `before` is a night's side, in the lab: a run has no night before it.
    with pytest.raises(NoteError) as refused:
        parse_run_note("run.toml", NOTE.replace("{key.time:median}", "{key.time:before}"))

    assert "braces hold a measure's key, as {key.time} or {key.time:median}" in str(refused.value)

# ABOUTME: A character page's figures: each named value a note of these runs may quote.
# ABOUTME: Pure: three counts of the runs, then one count per row of the page's tables.

from collections.abc import Sequence

from wowperf.domain.base import Frozen
from wowperf.domain.character.model import CharacterRun, Selection
from wowperf.domain.character.patterns import gap_words
from wowperf.domain.character.rows import MeasureRow
from wowperf.domain.comparison.measures import Verdict
from wowperf.domain.findings import Confidence
from wowperf.domain.report.figures import measure_key, measure_label


class CharacterFigure(Frozen):
    """One named value of the runs read, written out.

    `ours` is a count: of the runs, or for a row of the page's tables how many
    runs sat on the row's side of their top parses' median, of those that
    count. A row's figure has the key a run gives the same ability, so one key
    names one thing in a run's findings file and here. `gap` is the row's median
    gap, and None on a count of the runs and on a row no run sat on a side of.
    `side` is the side the row sits on, `marked` in how many runs that run's own
    comparison judged it there, and `finding_id` the first cross-run finding the
    row carries; a count of the runs has none of the three.
    """

    key: str
    label: str
    ours: str
    gap: str | None = None
    confidence: Confidence
    finding_id: str | None = None
    side: Verdict | None = None
    marked: str | None = None


RUNS_READ = "runs.read"
RUNS_TIMED = "runs.timed"
DUNGEONS_LEFT_OUT = "dungeons.left_out"


def character_figures(
    runs: Sequence[CharacterRun], selection: Selection, rows: Sequence[MeasureRow]
) -> tuple[CharacterFigure, ...]:
    """Every figure of a character's page: the three counts of its runs, then one per row.

    `rows` are the page's own, from `measure_rows`, and keep their order. No two
    figures share a key: a row is one ability in one family.
    """
    counts = (
        (RUNS_READ, "Runs read", len(runs)),
        (RUNS_TIMED, "Runs timed", sum(1 for run in runs if run.in_time)),
        (DUNGEONS_LEFT_OUT, "Dungeons left out", len(selection.left_out)),
    )
    return (
        *(
            CharacterFigure(key=key, label=label, ours=str(count), confidence=Confidence.MEASURED)
            for key, label, count in counts
        ),
        *(_row_figure(row) for row in rows),
    )


def _of_runs(count: int, judged: int) -> str:
    return f"{count} of {judged} runs"


def _row_figure(row: MeasureRow) -> CharacterFigure:
    return CharacterFigure(
        key=measure_key(row.kind, row.ability_id),
        label=f"{measure_label(row.kind, row.name)}: runs {row.side.value} top parses",
        ours=_of_runs(row.same, row.judged),
        gap=None if row.gap is None else gap_words(row.kind, row.gap),
        # A count of comparisons, each of them a division: derived, as a direction is.
        confidence=Confidence.DERIVED,
        finding_id=row.finding_ids[0],
        side=row.side,
        marked=_of_runs(row.marked, row.judged),
    )

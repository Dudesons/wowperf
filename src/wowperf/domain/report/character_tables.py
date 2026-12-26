# ABOUTME: Builds the character page's tables: one ability a row, one run a column, per family.
# ABOUTME: Pure: every cell, count and mark is written out here, and the template prints them.

from collections import Counter
from collections.abc import Sequence

from wowperf.domain.character.patterns import RATE_KINDS, ROW_KINDS, gap_words
from wowperf.domain.character.rows import MeasureRow, RunReading
from wowperf.domain.report.character_model import RunCell, RunsRow, RunsTable
from wowperf.domain.report.opening import MARKED
from wowperf.domain.report.players import TABLE_BADGE, VERDICT_LABELS

NO_READING = "–"
"""What stands where there is no figure to write: a run that measured nothing for the row's
ability, or a gap no run sat on a side to give."""

_AGAINST = "ours / the median of that run's top parses."

_TABLES = {
    "boss": (
        "Casts on boss pulls, run by run",
        f"Casts a minute on boss pulls, {_AGAINST}",
    ),
    "trash": (
        "Casts on shared trash packs, run by run",
        f"Casts a minute on the trash packs both routes fought, {_AGAINST}",
    ),
    "buff": (
        "Buff uptime, run by run",
        f"Share of the key's time the buff was up, {_AGAINST}",
    ),
    "debuff": (
        "Debuff coverage, run by run",
        f"Share of the enemies' alive time the debuff was on them, {_AGAINST}",
    ),
}
"""Each family's heading and caption. The headings are a run's own tables', which the reader
has met on the run's page; the caption says what a cell holds."""


def run_tables(rows: Sequence[MeasureRow]) -> tuple[RunsTable, ...]:
    """One table per family that has a row, in the page's order: casts on bosses, casts on
    trash, buffs, debuffs. Inside a table the rows keep the order they came in."""
    built = []
    for kind in ROW_KINDS:
        mine = [row for row in rows if row.kind == kind]
        if not mine:
            continue
        heading, caption = _TABLES[kind]
        shared = {name for name, count in Counter(row.name for row in mine).items() if count > 1}
        built.append(
            RunsTable(
                heading=heading,
                caption=caption,
                badge=TABLE_BADGE,
                rows=tuple(_row(row, named_twice=row.name in shared) for row in mine),
            )
        )
    return tuple(built)


def _row(row: MeasureRow, *, named_twice: bool) -> RunsRow:
    return RunsRow(
        finding_id=row.finding_ids[0],
        also=row.finding_ids[1:],
        ability_id=row.ability_id,
        name=row.name,
        # Two abilities of one name are told apart by the one thing that differs.
        id_note=f"id {row.ability_id}" if named_twice else "",
        cells=tuple(_cell(row.kind, reading) for reading in row.readings),
        same=f"{VERDICT_LABELS[row.side]} in {row.same} of {row.judged}",
        marked=str(row.marked),
        gap=NO_READING if row.gap is None else gap_words(row.kind, row.gap),
    )


def _cell(kind: str, reading: RunReading | None) -> RunCell:
    """A run's cell: ours against its median, marked where the run's own comparison judged
    the row below or above, dimmed where the run did not count for it."""
    if reading is None:
        return RunCell(text=NO_READING)
    if kind in RATE_KINDS:
        text = f"{reading.ours:.1f} / {reading.theirs:.1f}"
    else:
        text = f"{reading.ours:.0%} / {reading.theirs:.0%}"
    if not reading.counts:
        return RunCell(text=text, dimmed=True)
    return RunCell(text=text, mark=reading.verdict.value if reading.verdict in MARKED else "")

# ABOUTME: Builds the character page's view model: sections, run links, ledger strings, provenance.
# ABOUTME: Pure: the CLI hands it the runs and findings, and it decides every word the page prints.

from collections.abc import Sequence

from wowperf.domain.character.ledger import GroupColumn, GroupLedger
from wowperf.domain.character.model import (
    CharacterRun,
    CharacterSubject,
    FailedRun,
    Selection,
)
from wowperf.domain.character.patterns import (
    ANALYSIS_FAMILIES_NOT_COUNTED,
    CHARACTER_FINDINGS_ARE_RANKED_NOT_ADDITIVE,
    COUNTED_NOT_SUMMED,
    DIRECTION_DETAIL,
    DIRECTION_RULE,
    DIRECTIONS_WITHHELD_ID,
    REPEAT_DETAIL,
    REPEAT_RULE,
)
from wowperf.domain.character.rows import measure_rows
from wowperf.domain.character.selection import SELECTION_RULE
from wowperf.domain.comparison.tempo import DURATION_WITHHELD_REASON
from wowperf.domain.findings import Finding, quantity
from wowperf.domain.report.character_figures import CharacterFigure, character_figures
from wowperf.domain.report.character_model import (
    CharacterHeader,
    CharacterProvenance,
    CharacterReport,
    GroupRow,
    RunRow,
)
from wowperf.domain.report.character_opening import build_character_opening
from wowperf.domain.report.character_tables import run_tables
from wowperf.domain.report.ledger import ledger_row
from wowperf.domain.report.model import Method
from wowperf.domain.report.note import Note

SELECTION_QUERIES = ("Zone", "CharacterRuns")
"""The two operations that chose the runs, named as the cost printout names them.

The domain may not import the queries, so it spells their names here, and a
test beside the queries holds the two spellings together.
"""

_DIRECTION = "direction"
_REPEAT = "repeat"
_OTHER = "other"

TABLE_METHODS = (
    (_DIRECTION, "Every run, the same side", DIRECTION_DETAIL),
    (_REPEAT, "Judged again and again", REPEAT_DETAIL),
)
"""What every finding of a kind says of its method, under the kind's name as the rules and
the page's headings spell it. A card states it itself; the tables state it once for all the
rows that carry a finding of the kind."""


def run_file(report_code: str, fight_id: int) -> str:
    """The run report's file name, beside the character page in the same directory."""
    return f"{report_code}-{fight_id}.html"


def page_figures(
    runs: Sequence[CharacterRun], selection: Selection, findings: Sequence[Finding]
) -> tuple[CharacterFigure, ...]:
    """Every figure a note of these runs may name: what `character.json` lists, what the
    note is checked against, and what the page's opening is written from."""
    return character_figures(runs, selection, measure_rows(runs, findings))


def _figure(value: float) -> str:
    """A median that may be a half: `1`, `0.5`, never `1.0`."""
    return f"{value:.1f}".rstrip("0").rstrip(".")


def _section(finding_id: str) -> str:
    """Which list a finding's row goes in.

    The withheld directions are not a direction, but they stand where the
    directions would: under that heading, the empty state would say the
    directions were tested and none held, when none were tested at all.
    """
    if finding_id.startswith("character.direction."):
        return _DIRECTION
    if finding_id.startswith("character.repeat."):
        return _REPEAT
    return _OTHER


def _group_row(run: CharacterRun) -> GroupRow:
    tempo = run.tempo
    label = f"{run.dungeon} +{run.keystone_level}"
    file = run_file(run.report_code, run.fight_id)
    if tempo is None:
        missing = "too few fast runs"
        return GroupRow(label=label, report_file=file, time=missing, deaths=missing,
                        downtime=missing, kick_share=missing, your_deaths=str(run.subject_deaths))
    if tempo.their_time is None:
        time = f"{tempo.our_time:.0f}s; not compared"
        time_note = DURATION_WITHHELD_REASON
    else:
        time = f"{tempo.our_time:.0f}s against {tempo.their_time:.0f}s"
        time_note = ""
    kick = (
        f"none resolved, against {tempo.their_kick_share:.0%}"
        if tempo.our_kick_share is None
        else f"{tempo.our_kick_share:.0%} against {tempo.their_kick_share:.0%}"
    )
    return GroupRow(
        label=label,
        report_file=file,
        time=time,
        time_note=time_note,
        deaths=f"{tempo.our_deaths} against {_figure(tempo.their_deaths)}",
        downtime=f"{tempo.our_downtime:.0f}s against {tempo.their_downtime:.0f}s",
        kick_share=kick,
        your_deaths=str(run.subject_deaths),
    )


def _count(column: GroupColumn) -> str:
    if column.compared == 0:
        return "not compared"
    return (
        f"{column.above} above, {column.below} below, {column.level} on the median, "
        f"of {column.compared} compared"
    )


def build_character_report(
    subject: CharacterSubject,
    selection: Selection,
    runs: Sequence[CharacterRun],
    failed: Sequence[FailedRun],
    findings: Sequence[Finding],
    ledger: GroupLedger,
    note: Note | None,
    fetched_at: str,
) -> CharacterReport:
    """The character page. `note` is the character's, which `check_character_note` has let
    through against `page_figures` of the same runs, or None for a page that opens on its
    tiles."""
    titles = {finding.id: finding.title for finding in findings}
    measured = measure_rows(runs, findings)
    # A finding a table's row carries is drawn there, and is no card as well.
    tabled = {finding_id for row in measured for finding_id in row.finding_ids}
    tabled_kinds = {_section(finding_id) for finding_id in tabled}
    rows = [
        (_section(finding.id), ledger_row(finding, titles))
        for finding in findings
        if finding.id not in tabled
    ]
    read_line = (
        f"{quantity(len(runs), 'run', 'runs')} read, {len(failed)} failed to load, "
        f"{quantity(len(selection.left_out), 'dungeon', 'dungeons')} left out"
    )
    return CharacterReport(
        header=CharacterHeader(
            name=subject.name,
            realm_line=f"{subject.realm} ({subject.region.upper()})",
            zone=subject.zone_name,
            spec=selection.spec,
            read_line=read_line,
        ),
        opening=build_character_opening(character_figures(runs, selection, measured), note),
        tables=run_tables(measured),
        table_methods=tuple(
            Method(label=label, text=text)
            for kind, label, text in TABLE_METHODS
            if kind in tabled_kinds
        ),
        directions_tabled=_DIRECTION in tabled_kinds,
        repeats_tabled=_REPEAT in tabled_kinds,
        direction_rows=tuple(row for section, row in rows if section == _DIRECTION),
        repeat_rows=tuple(row for section, row in rows if section == _REPEAT),
        other_rows=tuple(row for section, row in rows if section == _OTHER),
        group_rows=tuple(_group_row(run) for run in runs),
        group_counts=(
            _count(ledger.time),
            _count(ledger.deaths),
            _count(ledger.downtime),
            _count(ledger.kick_share),
            f"you died in {ledger.subject_died_in} of {quantity(len(runs), 'run', 'runs')}",
        ),
        runs=tuple(
            RunRow(
                dungeon=run.dungeon,
                level=f"+{run.keystone_level}",
                outcome="timed" if run.in_time else "not timed",
                report_file=run_file(run.report_code, run.fight_id),
            )
            for run in runs
        ),
        failed=tuple(
            f"{one.dungeon} +{one.keystone_level} (report {one.report_code}, fight "
            f"{one.fight_id}): {one.reason}"
            for one in failed
        ),
        left_out=tuple(f"{one.dungeon}: {one.reason}" for one in selection.left_out),
        provenance=CharacterProvenance(
            read_line=read_line,
            fetched_at=fetched_at,
            warning=CHARACTER_FINDINGS_ARE_RANKED_NOT_ADDITIVE,
            queries=SELECTION_QUERIES,
            withheld=tuple(finding.title for finding in findings
                           if finding.id == DIRECTIONS_WITHHELD_ID),
            methods=(SELECTION_RULE, REPEAT_RULE, DIRECTION_RULE, COUNTED_NOT_SUMMED,
                     ANALYSIS_FAMILIES_NOT_COUNTED),
        ),
    )

# ABOUTME: The rows of the character page's tables: one ability's measure, run by run, and what
# ABOUTME: the cross-run findings about it count. Pure: every number a row states is made here.

from collections.abc import Sequence

from wowperf.domain.base import Frozen
from wowperf.domain.character.model import CharacterRun
from wowperf.domain.character.patterns import Reading, measure_of, measured, median_gap
from wowperf.domain.comparison.measures import Verdict
from wowperf.domain.findings import Finding


class RunReading(Frozen):
    """One run's figure for a row: ours, that run's median, and how the run judged it.

    `counts` is the directions' own rule: the run's comparison judged the row
    below, above or level, and for a debuff no teammate shared it.
    """

    ours: float
    theirs: float
    verdict: Verdict
    counts: bool


class MeasureRow(Frozen):
    """One ability in one family, across the runs read, with every finding about it.

    `kind` is the family: `boss`, `trash`, `buff` or `debuff`. `readings` holds
    one entry per run in the runs' order, None where that run measured nothing
    for the ability. The counts are taken over the readings that count: `below`
    and `above` are the runs where ours sat under and over that run's median, a
    tie being neither; `side` is BELOW where at least as many sat under as over,
    else ABOVE; `same` is that side's count and `judged` every reading that
    counts. `marked` is how many of them the run's own comparison gave the
    side's verdict. `gap` is the median gap over the runs on the row's side, by
    the directions' own formula, and None where no run sat there.

    `finding_ids` are the cross-run findings the row carries, in the order they
    were handed over.
    """

    kind: str
    ability_id: int
    name: str
    readings: tuple[RunReading | None, ...]
    below: int
    above: int
    side: Verdict
    same: int
    judged: int
    marked: int
    gap: float | None
    finding_ids: tuple[str, ...]


def measure_rows(
    runs: Sequence[CharacterRun], findings: Sequence[Finding]
) -> tuple[MeasureRow, ...]:
    """A row for each ability a cross-run finding is about, in the order of those findings.

    `findings` are the page's own, in the order it lists them: a row stands
    where the first finding it carries stands. A direction and a repeated
    judgement about one ability over one stretch are one row. A finding about an
    ability no run holds a reading for makes no row: there is nothing to
    tabulate, and it stays where the page draws the findings no row carries.
    A row is named as the first run that holds it spells it.
    """
    carried: dict[tuple[str, int], list[str]] = {}
    for finding in findings:
        about = measure_of(finding)
        if about is not None:
            carried.setdefault(about, []).append(finding.id)
    names: dict[tuple[str, int], str] = {}
    readings: dict[tuple[str, int], list[Reading | None]] = {}
    for one in measured(runs):
        if one.ability_id is None or (one.kind, one.ability_id) not in carried:
            continue
        about = (one.kind, one.ability_id)
        names.setdefault(about, one.name)
        per_run = readings.setdefault(about, [None] * len(runs))
        # A run's table holds one row to an ability; were it ever to hold two,
        # the first is the run's reading.
        if per_run[one.run_index] is None:
            per_run[one.run_index] = one.reading
    return tuple(
        _row(kind, ability_id, names[kind, ability_id], readings[kind, ability_id], ids)
        for (kind, ability_id), ids in carried.items()
        if (kind, ability_id) in readings
    )


def _row(kind: str, ability_id: int, name: str, per_run: Sequence[Reading | None],
         finding_ids: Sequence[str]) -> MeasureRow:
    counted = [one for one in per_run if one is not None and one.counts]
    below = [one for one in counted if one.ours < one.theirs]
    above = [one for one in counted if one.ours > one.theirs]
    side, on_side = (Verdict.BELOW, below) if len(below) >= len(above) else (Verdict.ABOVE, above)
    return MeasureRow(
        kind=kind,
        ability_id=ability_id,
        name=name,
        readings=tuple(
            None if one is None
            else RunReading(ours=one.ours, theirs=one.theirs, verdict=one.verdict,
                            counts=one.counts)
            for one in per_run
        ),
        below=len(below),
        above=len(above),
        side=side,
        same=len(on_side),
        judged=len(counted),
        marked=sum(1 for one in counted if one.verdict is side),
        gap=median_gap(kind, on_side) if on_side else None,
        finding_ids=tuple(finding_ids),
    )

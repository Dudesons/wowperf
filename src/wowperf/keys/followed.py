# ABOUTME: A page's opening: its note with the figures written out, and what each point became.
# ABOUTME: A point is judged once, on the first keys counted after the note, against the best.

import math
from collections.abc import Sequence
from datetime import date
from enum import StrEnum
from statistics import mean

from wowperf.domain.base import Frozen
from wowperf.domain.chance import DEALS, as_large
from wowperf.domain.findings import Confidence
from wowperf.domain.report.note import (
    Figures,
    Note,
    NoteStatus,
    Piece,
    check_figures,
    pieces,
)
from wowperf.keys.notes import GRAMMAR
from wowperf.keys.page_model import SHOWN, KeysPage, MeasureRow
from wowperf.keys.samples import Kind

JUDGED_KEYS = 8
"""How many keys a point is judged on, the first counted after its note, and how many must be
counted before it. In a trial of 2027-01-02 on twenty real keys, a gap closed whole was seen 98
times in 100 over eight keys, and one half closed a little over one time in two."""

CHANCE_PERCENT = 5
"""A change is luck when more than this share of the deals make one as large. The lab says ten: a
note has several points, each of which luck could make."""

AGAINST: Kind = "best"
"""The sample a point is judged against, the further of the two from most characters."""


class Outcome(StrEnum):
    """What became of a point. DRAFT: its note is not agreed yet. TOO_FEW_BEFORE: too few keys
    counted up to the note's day. WAITING: too few since. UNCLEAR is a change luck could make,
    which does not say that nothing changed. PASSED is one it could not, from one side of the best
    to the other, that ends neither clearly nearer to them nor clearly further."""

    DRAFT = "draft"
    TOO_FEW_BEFORE = "too_few_before"
    WAITING = "waiting"
    BETTER = "better"
    WORSE = "worse"
    UNCLEAR = "unclear"
    PASSED = "passed"


class Followed(Frozen):
    """The measure a point follows: the page's own figures, and the verdict on the point.

    `theirs` is None beside no best player. `tip` is the sample whose tooltip gives the keys.
    `before` and `after` count the keys on either side of the note's day, the second up to
    `JUDGED_KEYS`. The gaps are the mean of the character's figures less the median of the best,
    in points for a share; they and `chance`, in percent, are there only with a verdict."""

    name: str
    key: str
    family: str
    confidence: Confidence
    ours: str
    theirs: str | None
    tip: Kind
    outcome: Outcome
    before: int
    after: int
    gap_before: str | None = None
    gap_after: str | None = None
    chance: int | None = None


class Point(Frozen):
    title: str
    why: tuple[Piece, ...]
    followed: Followed | None


class NoteOpening(Frozen):
    """What a page opens on. `tips` is, for each measure of the page, the sample whose tooltip the
    character's own figure shows. That of a sample shows the sample's."""

    day: date
    is_draft: bool
    headline: str
    summary: tuple[Piece, ...]
    points: tuple[Point, ...]
    tips: dict[str, Kind]


def _own_side(row: MeasureRow) -> Kind:
    """The sample the character's own figure is read beside: the one points are judged against,
    where the measure is read beside it at all."""
    return AGAINST if AGAINST in row.strips else next(iter(row.strips))


def _rows(page: KeysPage) -> dict[str, tuple[MeasureRow, str, Confidence]]:
    """Each measure of the page by what a note names it by, with its family and its badge."""
    return {
        row.key: (row, family.name, family.confidence)
        for family in page.families
        for row in (
            *family.leaning, *family.others, *family.too_few, *family.unjudged,
            *family.theirs_alone,
        )
    }


def _gap_texts(family: str, before: float, after: float, outcome: Outcome) -> tuple[str, str]:
    """Both gaps with their sign: in points to one decimal where the measure is a share, and to two
    otherwise. Two that a clear verdict sets apart are written to as many as tell them apart."""
    scale, decimals = (100, 1) if family in SHOWN else (1, 2)

    def text(gap: float) -> str:
        shown = f"{abs(scale * gap):.{decimals}f}".rstrip("0").rstrip(".").replace(".", ",")
        return shown if shown == "0" or gap > 0 else f"−{shown}"

    while outcome is not Outcome.UNCLEAR and text(before) == text(after):
        decimals += 1
    return text(before), text(after)


def _chance(before: Sequence[float], after: Sequence[float]) -> int:
    """The percentage of the deals that set the two means as far apart: rounded up, so that it is
    on the same side of `CHANCE_PERCENT` as the verdict, and never none, which a finite number of
    deals cannot say."""
    values = [*before, *after]

    def moved(first: Sequence[int], second: Sequence[int]) -> float:
        return mean(values[i] for i in second) - mean(values[i] for i in first)

    return max(1, math.ceil(100 * as_large(moved, len(before), len(after)) / DEALS))


def _verdict(before: Sequence[float], after: Sequence[float]) -> tuple[Outcome, int]:
    """Whether the mean gap moved, and nearer to the best or further, with the chance that it moves
    as far. Where it went to their other side, nearer is asked of the distance: the gaps since are
    mirrored onto the side they came from, and dealt with the others again."""
    chance = _chance(before, after)
    if chance > CHANCE_PERCENT:
        return Outcome.UNCLEAR, chance
    has_crossed = mean(before) * mean(after) < 0
    if has_crossed and _chance(before, [-gap for gap in after]) > CHANCE_PERCENT:
        return Outcome.PASSED, chance
    is_nearer = abs(mean(after)) < abs(mean(before))
    return Outcome.BETTER if is_nearer else Outcome.WORSE, chance


def _followed(
    page: KeysPage, row: MeasureRow, family: str, confidence: Confidence, day: date,
    is_draft: bool,
) -> Followed:
    strip = row.strips.get(AGAINST)
    counted = [] if strip is None else [
        (page.keys[mark.number - 1].day, mark.gap) for mark in strip.marks if mark.is_counted
    ]
    before = [gap for played, gap in counted if played <= day]
    after = [gap for played, gap in counted if played > day][:JUDGED_KEYS]
    side = _own_side(row)
    found = Followed(
        name=row.name, key=row.key, family=family, confidence=confidence,
        ours=row.strips[side].ours, theirs=None if strip is None else strip.theirs, tip=side,
        outcome=Outcome.DRAFT, before=len(before), after=len(after),
    )
    if is_draft:
        return found
    if len(before) < JUDGED_KEYS:
        return found.model_copy(update={"outcome": Outcome.TOO_FEW_BEFORE})
    if len(after) < JUDGED_KEYS:
        return found.model_copy(update={"outcome": Outcome.WAITING})
    outcome, chance = _verdict(before, after)
    gap_before, gap_after = _gap_texts(family, mean(before), mean(after), outcome)
    return found.model_copy(update={
        "outcome": outcome, "chance": chance, "gap_before": gap_before, "gap_after": gap_after,
    })


def opening_of(source: str, page: KeysPage, note: Note, day: date) -> NoteOpening:
    """The note of `day` over the page's figures. `source` is its file: a measure or a figure the
    page does not have is refused by that name."""
    rows = _rows(page)
    figures: Figures = {
        key: {
            None: row.strips[_own_side(row)].ours,
            **{kind: strip.theirs for kind, strip in row.strips.items()},
        }
        for key, (row, _, _) in rows.items()
    }
    check_figures(source, note, figures, GRAMMAR)
    is_draft = note.status is NoteStatus.DRAFT
    return NoteOpening(
        day=day, is_draft=is_draft, headline=note.headline,
        summary=pieces(note.summary, figures, GRAMMAR),
        points=tuple(
            Point(
                title=point.title, why=pieces(point.why, figures, GRAMMAR),
                followed=None if point.measure is None
                else _followed(page, *rows[point.measure], day, is_draft),
            )
            for point in note.work
        ),
        tips={key: _own_side(row) for key, (row, _, _) in rows.items()},
    )

# ABOUTME: What moved for a raider: the few of their measures that are judged, and what a note says.
# ABOUTME: Pure. It reads the page's own figures, and judges them against the night before.

from collections.abc import Collection, Mapping
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.domain.chance import DEALS
from wowperf.lab import player_notes
from wowperf.lab.cycle_model import KEPT_UP
from wowperf.lab.measures import (
    CHANCE_PERCENT,
    Better,
    Judgement,
    Reading,
    Unit,
    judge,
)
from wowperf.lab.named import NO_TERMS, Term
from wowperf.lab.nights import Night
from wowperf.lab.notes import Note, NoteStatus, Piece
from wowperf.lab.opening_model import (
    Followed,
    Group,
    Point,
    followed_of,
    grouped,
    named_by,
    points_of,
    summary_of,
    terms_of,
)
from wowperf.lab.player_model import PlayerPage, readings_of
from wowperf.lab.player_notes import OwnFigure
from wowperf.lab.readings import AmongReading, OwnReading
from wowperf.lab.readings import Reading as PeerReading


class Moves(NamedTuple):
    """Every figure of the page by its key, with a verdict where it has one, and the keys of
    those that have a good way to move, in the page's order. `is_apart` says that the damage has
    no verdict: what others gave differs between the two nights, or is not known on one."""

    figures: Mapping[str, OwnFigure]
    judged: tuple[str, ...]
    is_apart: bool


class PlayerOpening(Frozen):
    """What a raider's page opens on (design `2026-12-25-lab-player-page-design.md` sections 5.5
    and 5.6). The fields that a night's opening has too are drawn by the same template. `groups`
    are the judged measures, those that moved first. `tips` is every measure drawn, each once, and
    `terms` what each name of a spell or of a monster opens that the points hold."""

    nights: tuple[Night, ...]
    status: NoteStatus | None
    headline: str | None
    summary: tuple[Piece, ...]
    work: tuple[Point, ...]
    followed: tuple[Followed, ...]
    groups: tuple[Group, ...]
    tips: tuple[OwnFigure, ...]
    is_apart: bool
    terms: dict[str, Term]
    is_over: bool = True
    deals: str = f"{DEALS:,}".replace(",", "\u00a0")
    chance_percent: int = CHANCE_PERCENT
    kept_up: int = KEPT_UP


def _is_kept_up(reading: OwnReading) -> bool:
    """Whether the peers keep it up, or with too few of them to say, whether the raider did on
    either of the two last nights."""
    if reading.usual is not None:
        return reading.usual >= KEPT_UP
    return any(value is not None and value >= KEPT_UP for value in reading.values[-2:])


def good_ways(page: PlayerPage) -> dict[str, Better]:
    """The measures that have a good way to move, by key, and which it is. A spell pressed more,
    a hit taken or a defensive used has none: it may be the raider's job, or not."""
    damage = () if page.damage is None else page.damage.phases
    upkeep = (
        *(row.time for group in page.cycle.dots for row in group.rows),
        *(row.time for row in page.cycle.own),
    )
    return {
        **{row.rate.key: Better.HIGHER for row in damage},
        page.cycle.silent.key: Better.LOWER,
        page.survival.deaths.key: Better.LOWER,
        **{row.used.key: Better.HIGHER for row in page.cycle.cooldowns},
        **{reading.key: Better.HIGHER for reading in upkeep if _is_kept_up(reading)},
    }


def _judged(reading: OwnReading, better: Better, nights: tuple[Night, ...]) -> Judgement | None:
    """The verdict against the night before, None where one of the two has no figure to show."""
    if len(nights) < 2 or None in reading.values[-2:]:
        return None
    before, now = (
        [pull for pull in reading.measure.parts if pull[0] == night.report_code]
        for night in nights[-2:]
    )
    return judge(reading.measure.model_copy(update={"better": better}), before, now)


def _figure(
    reading: PeerReading | AmongReading, better: Better, judgement: Judgement | None
) -> OwnFigure:
    sides = (
        {"peers": reading.band and reading.band.median} if isinstance(reading, PeerReading)
        else {
            "raid": reading.raid and reading.raid.median,
            "kills": reading.kills and reading.kills.text,
        }
    )
    return OwnFigure(
        key=reading.key, label=reading.label, better=better, badge=reading.badge,
        nights=tuple(mark.text for mark in reading.marks),
        verdict=None if judgement is None else judgement.verdict,
        chance=None if judgement is None else judgement.chance,
        **sides,
    )


def read_moves(page: PlayerPage, asked: Collection[str] = ()) -> Moves:
    """The page's figures, with a verdict for each that has a good way to move, and for each
    that is `asked` for, since a note follows it. Judged all, luck alone would make some fifteen
    of them clear."""
    ways = good_ways(page)
    received = [each.received for each in page.situations[-2:]]
    is_apart = len(received) > 1 and (None in received or received[0] != received[1])
    figures = {}
    for reading in readings_of(page):
        better = ways.get(reading.key, Better.NEITHER)
        # An amount a second is always the raider's damage.
        is_read = (reading.key in ways or reading.key in asked) and not (
            is_apart and reading.unit is Unit.PER_SECOND
        )
        judgement = _judged(reading, better, page.nights) if is_read else None
        figures[reading.key] = _figure(reading, better, judgement)
    return Moves(figures, tuple(key for key in figures if key in ways), is_apart)


def build_player_opening(
    page: PlayerPage, moves: Moves, note: Note | None = None, previous: Note | None = None,
    lexicon: Mapping[str, Term] = NO_TERMS,
) -> PlayerOpening:
    """What the page opens on. `note` is its own, its figures checked against `moves`, and
    `previous` the validated note of the raider's night before. `lexicon` is what each name a
    point may hold opens."""

    def cut(text: str) -> tuple[Piece, ...]:
        return player_notes.pieces(text, moves.figures)

    figures: Mapping[str, Reading] = moves.figures
    summary, work = summary_of(note, cut), points_of(note, figures, cut)
    followed = followed_of(previous, figures)
    drawn = {*moves.judged, *named_by(summary, work, followed)}
    return PlayerOpening(
        nights=page.nights,
        status=None if note is None else note.status,
        headline=None if note is None else note.headline,
        summary=summary,
        work=work,
        followed=followed,
        groups=grouped([figures[key] for key in moves.judged]),
        tips=tuple(each for key, each in moves.figures.items() if key in drawn),
        is_apart=moves.is_apart,
        terms=terms_of(work, followed, lexicon),
    )

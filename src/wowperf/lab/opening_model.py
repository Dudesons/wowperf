# ABOUTME: The night page's opening: what the note says, what it asked for, and what moves.
# ABOUTME: Pure: it sets the measures, the earlier nights and the two notes in the page's order.

import re
from collections.abc import Callable, Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.domain.chance import DEALS
from wowperf.lab.base_measures import ABILITY_DEATHS, ABILITY_ROWS
from wowperf.lab.cooldown_moments import COVERED
from wowperf.lab.figures import Spread
from wowperf.lab.glossary import NO_GLOSSARY, Glossary
from wowperf.lab.measures import (
    BEST,
    CHANCE_PERCENT,
    NightMeasures,
    Reading,
    Unread,
    Verdict,
)
from wowperf.lab.named import NO_TERMS, Term, cited
from wowperf.lab.night_model import KeyFigures
from wowperf.lab.nights import Night
from wowperf.lab.notes import Note, NoteStatus, Piece, pieces
from wowperf.lab.plan_lines import PLAN

VERDICTS = (Verdict.BETTER, Verdict.WORSE, Verdict.UNCLEAR, None)
"""The order the measures are grouped in, those with no verdict last. One with no good way to
move is in no group."""

PHASE_TIME = re.compile(r"phase\.(\d+)\.time")
"""The key of the time held in a phase, as `lab/base_measures.py` writes it."""

KEYED_ABILITY = re.compile(r"(?:death|ready)\.(?:\d+\.)?(\d+)")
"""The key of one ability's deaths, in a phase or none, as `lab/base_measures.py` writes it, or
of who was ready at its peak, as `lab/peaks.py` does."""

COVERED_SENTENCE = (
    "Un moment est un passage que la plupart des kills proches couvrent avec un cooldown de raid. "
    "Sur ceux que nos pulls ont atteints, la part où nous en posons un aussi, avant la perte. "
    "Les soirées d'avant sont lues aux moments de celle-ci."
)
"""What the measure of `lab/cooldown_moments.py` counts, which its label cannot say."""

PLAN_SENTENCE = (
    "Les lignes du plan de cooldowns posées à l'heure, à quelques secondes près, sur celles que "
    "chaque pull a eu le temps de jouer. Une soirée qui n'avait pas ce plan n'a pas de valeur."
)
LINE_SENTENCE = (
    "Les pulls où ce cooldown part à l'heure du plan, à quelques secondes près, sur ceux qui ont "
    "eu le temps de le voir partir. Pour une ligne du plan de la soirée, les soirées d'avant sont "
    "lues avec le même plan, qu'elles l'aient eu ou non. Une ligne du plan de la prochaine n'est "
    "lue que sur celle-ci : c'est d'où elle part."
)
"""What the measures of `lab/plan_lines.py` count: those of a phase, or of a whole pull, and those
a line of the plan asks for by a name of its own."""

KEYED_PHASE = re.compile(rf"{PLAN}(?:\.\d+)?")
"""The key of a phase's measure of the plan. A line's own holds no figure."""


class Earlier(Frozen):
    """A night before the page's, and its value of each of the header's figures."""

    night: Night
    pulls: str
    kills: str
    best_wipe: str
    duration: str
    first_death: str
    lost_at: str


class Point(Frozen):
    """A point to work on tonight, with the measure that follows it, None where none does."""

    title: str
    why: tuple[Piece, ...]
    reading: Reading | None


class Followed(Frozen):
    """A point of the night before's validated note. `reading` is None where the point named
    no measure, or one that is not among the night's readings; `is_measured` tells the two
    apart. Of the second, `is_passed` marks a time held in a phase whose pulls are still
    counted: at least half of those that reach it now get past it, which ends the measure.
    A reading that is there may still have no figure tonight."""

    title: str
    is_measured: bool
    reading: Reading | None
    is_passed: bool = False


class Group(Frozen):
    """The measures that share a verdict, or that have none."""

    verdict: Verdict | None
    readings: tuple[Reading, ...]


class Opening(Frozen):
    """What the night page opens on (design `2026-12-22-lab-any-boss-design.md` section 8).

    `nights` ends on the page's own, which `is_over` tells from one still being followed.
    `earlier` is the nights before it, the nearest first.
    Without a note, `status` and `headline` are None and the page opens on the boss's name.
    `unread` counts the pulls of `nights` that a mechanic's measures leave out.
    `tips` is every measure drawn, each with one tooltip however often it is named, and
    `sentences` says what the ability does that a measure is about, or what the measure counts
    where its label cannot, by the measure's key. `terms` is what each name of a spell or of a
    monster opens that the points hold, by the name as written. The four last fields are the
    rules' own figures, for the method to state."""

    nights: tuple[Night, ...]
    kills: int
    is_record: bool
    earlier: tuple[Earlier, ...]
    status: NoteStatus | None
    headline: str | None
    summary: tuple[Piece, ...]
    work: tuple[Point, ...]
    followed: tuple[Followed, ...]
    groups: tuple[Group, ...]
    tips: tuple[Reading, ...]
    sentences: dict[str, str]
    unread: tuple[Unread, ...]
    is_over: bool
    terms: dict[str, Term]
    deals: str = f"{DEALS:,}".replace(",", "\u00a0")
    chance_percent: int = CHANCE_PERCENT
    ability_deaths: int = ABILITY_DEATHS
    ability_rows: int = ABILITY_ROWS


def _is_passed(measure: str | None, readings: Mapping[str, Reading]) -> bool:
    """Whether `measure` is a phase's time that is gone while the pulls that reach the phase
    are still counted."""
    if measure is None or measure in readings:
        return False
    found = PHASE_TIME.fullmatch(measure)
    return found is not None and f"phase.{found[1]}.reached" in readings


def _sentences(readings: Sequence[Reading], glossary: Glossary) -> dict[str, str]:
    """What the ability does that a measure is about, where the glossary says it, and what a
    moment covered or a line of the plan is."""
    found = {}
    for reading in readings:
        family = reading.key.split(".")[0]
        if family == COVERED:
            found[reading.key] = COVERED_SENTENCE
        elif family == PLAN:
            found[reading.key] = (
                PLAN_SENTENCE if KEYED_PHASE.fullmatch(reading.key) else LINE_SENTENCE
            )
        keyed = KEYED_ABILITY.fullmatch(reading.key)
        sentence = None if keyed is None else glossary.spell(int(keyed[1]))
        if sentence is not None:
            found[reading.key] = sentence
    return found


def _middle(figure: Spread | None) -> str:
    return "—" if figure is None else figure.median


def _earlier(night: Night, figures: KeyFigures) -> Earlier:
    return Earlier(
        night=night,
        pulls=str(figures.pulls),
        kills=str(figures.kills),
        best_wipe="—" if figures.best_wipe is None else f"{figures.best_wipe} %",
        duration=_middle(figures.duration),
        first_death=_middle(figures.first_death),
        lost_at=_middle(figures.lost_at),
    )


def summary_of(note: Note | None, cut: Callable[[str], tuple[Piece, ...]]) -> tuple[Piece, ...]:
    """What the page opens on under the note's headline, `cut` writing out a note's figures."""
    return () if note is None else cut(note.summary)


def points_of(
    note: Note | None, readings: Mapping[str, Reading], cut: Callable[[str], tuple[Piece, ...]]
) -> tuple[Point, ...]:
    """The points of the page's own note, each with its measure."""
    return () if note is None else tuple(
        Point(
            title=point.title,
            why=cut(point.why),
            reading=None if point.measure is None else readings[point.measure],
        )
        for point in note.work
    )


def followed_of(previous: Note | None, readings: Mapping[str, Reading]) -> tuple[Followed, ...]:
    """The points of the note before, each with what its measure has become."""
    return () if previous is None else tuple(
        Followed(
            title=point.title,
            is_measured=point.measure is not None,
            reading=None if point.measure is None else readings.get(point.measure),
            is_passed=_is_passed(point.measure, readings),
        )
        for point in previous.work
    )


def terms_of(
    work: Sequence[Point], followed: Sequence[Followed], lexicon: Mapping[str, Term]
) -> dict[str, Term]:
    """The names of the lexicon that the points hold, tonight's and those of the note before."""
    titles = [*(point.title for point in work), *(point.title for point in followed)]
    prose = [piece.text for point in work for piece in point.why if piece.key is None]
    return cited([*titles, *prose], lexicon)


def grouped(readings: Sequence[Reading]) -> tuple[Group, ...]:
    """The measures by verdict, those that moved first."""
    return tuple(
        Group(verdict=verdict, readings=found)
        for verdict in VERDICTS
        if (found := tuple(r for r in readings if r.verdict is verdict))
    )


def named_by(
    summary: Sequence[Piece], work: Sequence[Point], followed: Sequence[Followed]
) -> set[str]:
    """The measures the two notes name, by key: each needs its tooltip."""
    named = {piece.key for text in (summary, *(point.why for point in work)) for piece in text}
    named |= {point.reading.key for point in work if point.reading is not None}
    named |= {point.reading.key for point in followed if point.reading is not None}
    return {key for key in named if key is not None}


def build_opening(
    measures: NightMeasures,
    earlier: Sequence[KeyFigures],
    note: Note | None,
    previous: Note | None,
    glossary: Glossary = NO_GLOSSARY,
    *,
    is_over: bool = True,
    lexicon: Mapping[str, Term] = NO_TERMS,
) -> Opening:
    """The opening of a night's page. `earlier` holds the header's figures of each night of
    `measures` before the last, in their order. `note` is tonight's, its figures checked
    against `measures`, and `previous` the validated note of the night before. `glossary` is
    what the boss's file says of its spells, and `lexicon` what each name a point may hold opens.

    A night that is not over keeps its figures and loses its verdicts: looked at again after
    each pull, chance would make a wide gap sooner or later."""
    shown = measures.readings if is_over else tuple(
        reading.model_copy(update={"verdict": None, "chance": None})
        for reading in measures.readings
    )
    readings = {reading.key: reading for reading in shown}
    judged = [reading for reading in shown if reading.key != BEST]

    def cut(text: str) -> tuple[Piece, ...]:
        return pieces(text, readings)

    summary, work = summary_of(note, cut), points_of(note, readings, cut)
    followed = followed_of(previous, readings)
    named = named_by(summary, work, followed)
    tips = tuple(r for r in shown if r.key != BEST or r.key in named)
    return Opening(
        nights=measures.nights,
        kills=measures.kills,
        is_record=measures.is_record,
        earlier=tuple(
            _earlier(night, figures)
            for night, figures in zip(measures.nights[:-1], earlier, strict=True)
        )[::-1],
        status=None if note is None else note.status,
        headline=None if note is None else note.headline,
        summary=summary,
        work=work,
        followed=followed,
        groups=grouped(judged),
        tips=tips,
        sentences=_sentences(tips, glossary),
        unread=measures.unread,
        is_over=is_over,
        terms=terms_of(work, followed, lexicon),
    )

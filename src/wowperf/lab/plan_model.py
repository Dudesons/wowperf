# ABOUTME: A plan of raid cooldowns as the night page draws it: a card by plan, one for a pull.
# ABOUTME: Pure: every figure written out; the template words them, in French.

from collections.abc import Mapping, Sequence
from statistics import median

from wowperf.domain.base import Frozen
from wowperf.lab.cooldown_moments import LEAST_PULLS, MomentReading, Stage
from wowperf.lab.cooldown_plan import PlanLine
from wowperf.lab.death_tools import Player
from wowperf.lab.figures import clock, percent_text, tenths_text
from wowperf.lab.measures import PullKey
from wowperf.lab.nights import Night
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan_lines import (
    CLOSE_MS,
    ON_TIME_MS,
    RARE_PERCENT,
    Doubt,
    Outcome,
    PlanReading,
    Tally,
    without_line,
)
from wowperf.lab.player_rows import Raider
from wowperf.lab.raid_words import Spell, Words
from wowperf.lab.strat import DAY

MISSED = (
    Outcome.LATE, Outcome.EARLY, Outcome.READY, Outcome.RECHARGING, Outcome.DEAD, Outcome.ABSENT,
    Outcome.OTHER_SPEC,
)
"""What a line did when it was not on time, in the order its cell says it."""


class PlanRules(Frozen):
    """The plan's rules, as the page states them."""

    on_time_seconds: int
    close_seconds: int
    least_pulls: int
    rare_percent: int


PLAN_RULES = PlanRules(
    on_time_seconds=ON_TIME_MS // 1000, close_seconds=CLOSE_MS // 1000, least_pulls=LEAST_PULLS,
    rare_percent=RARE_PERCENT,
)


class Asked(Frozen):
    """What a line asks for: a cooldown, of a player, at a moment. `clock` is the moment on the
    clock of its card, the page's or the last pull's own, None in a phase that has no opening on
    it, and `since` the time from that opening, None where the two are the same, as they are for a
    line that names no phase. `phase_id` is the log's number of a phase whose name nobody knows.
    `server` is None for a player tonight's report does not hold, or holds twice, and
    `with_server` says that the line names it."""

    phase_id: int | None
    phase: str | None
    turn: int
    clock: str | None
    since: str | None
    spell: Spell
    player: str
    server: str | None
    with_server: bool


class OutcomeCount(Frozen):
    """The pulls where a line ended one way. `off` is how far from the moment the press was, in
    seconds, the median over the pulls, None where there was no press to speak of."""

    outcome: Outcome
    pulls: int
    off: str | None


class Count(Frozen):
    """How many pulls pressed on time, of those that count."""

    on_time: int
    pulls: int


class LineRow(Frozen):
    """One line of a plan over a night's pulls. `before` is None on the first night, and on the
    card of the next plan. `never` says that its player did not press the button all night."""

    asked: Asked
    count: Count
    missed: tuple[OutcomeCount, ...]
    before: Count | None
    never: bool
    is_rare: bool
    doubts: tuple[Doubt, ...]


class Passage(Frozen):
    """A moment of the kills, on the page's clock. `since` is when it starts and ends from its
    phase's opening, which a line of a plan counts from, None where that is the page's clock."""

    phase: str | None
    turn: int
    start: str
    end: str
    since: tuple[str, str] | None


class PlanCard(Frozen):
    """A plan on a night's page. `share` is that of its lines pressed on time, None where no pull
    counted for one and on the card of the next plan, which the night was not held to, and
    `share_before` the same the night before, None unless it was held to the same plan.
    `flatters_before` says that the plan was written after that night, which was not: a line drawn
    from what it did well is then to its advantage. `bare` are the kills' moments our pulls reached
    where no line asks for anything, None where they reached none. `strategy` is the day of the
    strategy whose reminders make the plan, None for a plan the raid leader wrote."""

    night: Night
    before: Night | None
    strategy: str | None
    is_same_before: bool
    flatters_before: bool
    is_draft: bool
    is_over: bool
    rows: tuple[LineRow, ...]
    total: Count
    share: str | None
    share_before: str | None
    bare: tuple[Passage, ...] | None

    @property
    def names_never(self) -> bool:
        """Whether a line was left ready by a player who never pressed its button all night."""
        return any(
            row.never and each.outcome is Outcome.READY for row in self.rows for each in row.missed
        )


class MissedLine(Frozen):
    """A line of the plan the last pull did not press on time."""

    asked: Asked
    outcome: Outcome
    off: str | None
    never: bool


class PullPlan(Frozen):
    """The plan on one pull: the lines it counts for, and what became of those not on time."""

    count: Count
    missed: tuple[MissedLine, ...]


def _asked(
    line: PlanLine, words: Words, ids: Mapping[str, int], players: Sequence[Player],
    opens: Mapping[Stage, int],
) -> Asked:
    called = [Raider(*player) for player in players if line.is_for(Raider(*player))]
    name, server = called[0] if len(called) == 1 else (line.player, None)
    opens_ms = 0 if line.stage.phase_id is None else opens.get(line.stage)
    since, shown = clock(line.at_ms), None if opens_ms is None else clock(opens_ms + line.at_ms)
    return Asked(
        phase_id=line.stage.phase_id, phase=words.phase(line.stage), turn=line.stage.turn,
        clock=shown, since=None if since == shown else since,
        spell=words.spell(ids[line.cooldown]), player=name, server=server,
        with_server=server is not None and "-" in line.player,
    )


def _all_asked(
    reading: PlanReading, words: Words, opens: Mapping[Stage, int]
) -> list[tuple[int, Asked]]:
    """The lines by their rank in the plan, in the order of the fight, on the clock where each
    phase `opens`. The lines of the phases that do not open come last, each phase kept whole: by
    visit, then by the log's number, then by each line's own time. A line with no phase is the
    very last."""
    ids = {name: ability_id for ability_id, name in words.night.names.items()}
    players = tuple(words.night.players.values())

    def when(each: tuple[int, PlanLine]) -> tuple[bool, int, bool, int, int, int, int]:
        rank, line = each
        phase_id, turn = line.stage
        asks_ms = opens[line.stage] + line.at_ms if line.stage in opens else 0
        return (
            line.stage not in opens, asks_ms, phase_id is None, turn, phase_id or 0,
            line.at_ms, rank,
        )

    return [
        (rank, _asked(line, words, ids, players, opens))
        for rank, line in sorted(enumerate(reading.plan.lines), key=when)
    ]


def off_text(outcome: Outcome, off_ms: Sequence[int]) -> str | None:
    """How far from its moment a press was, in seconds, None where there was none to speak of."""
    if outcome not in (Outcome.EARLY, Outcome.LATE):
        return None
    return tenths_text(abs(median(off_ms)) / 1000)


def outcomes_missed(tally: Tally) -> tuple[OutcomeCount, ...]:
    """What a line did when it was not on time, in the order of `MISSED`."""
    return tuple(
        OutcomeCount(
            outcome=outcome, pulls=tally.times[outcome],
            off=off_text(outcome, tally.off_ms[outcome]),
        )
        for outcome in MISSED if outcome in tally.times
    )


def _count(tally: Tally) -> Count:
    return Count(on_time=tally.on_time, pulls=tally.pulls)


def _total(counts: Sequence[Count]) -> Count:
    return Count(
        on_time=sum(each.on_time for each in counts), pulls=sum(each.pulls for each in counts)
    )


def _share(count: Count) -> str | None:
    return percent_text(100 * count.on_time / count.pulls) if count.pulls else None


def _passage(found: MomentReading, words: Words) -> Passage:
    stage, from_ms, to_ms = found.moment
    since = clock(from_ms), clock(to_ms)
    start, end = clock(found.opens_ms + from_ms), clock(found.opens_ms + to_ms)
    return Passage(
        phase=words.phase(stage), turn=stage.turn, start=start, end=end,
        since=None if since == (start, end) else since,
    )


def build_plan_card(
    reading: PlanReading, words: Words, before: Night | None = None,
    held: frozenset[str] = frozenset(), *, is_over: bool = True, is_next: bool = False,
) -> PlanCard:
    """The card of one plan over the night's pulls. `before` is the night before, read with the
    same plan, and `held` the nights that were asked for it. A night that is not over gives no
    mark, a mark being a verdict. The next plan, `is_next`, gives none either, nor a share: the
    night was not held to it."""
    night = words.night.night
    rows = []
    for rank, asked in _all_asked(reading, words, words.night.reading.opens):
        tally = reading.tally(rank, night.report_code)
        rows.append(
            LineRow(
                asked=asked, count=_count(tally),
                missed=outcomes_missed(tally),
                before=(
                    None if before is None else _count(reading.tally(rank, before.report_code))
                ),
                never=rank in reading.unpressed,
                is_rare=is_over and not is_next and tally.is_rare,
                doubts=reading.doubts.get(rank, ()),
            )
        )
    is_same = before is not None and before.report_code in held
    total = _total([row.count for row in rows])
    moments = words.night.reading.moments
    return PlanCard(
        night=night, before=before, is_same_before=is_same,
        flatters_before=(
            before is not None and not is_same and reading.plan.night == before.report_code
        ),
        strategy=(
            None if reading.plan.written is None else reading.plan.written.strftime(DAY)
        ),
        is_draft=reading.plan.status is NoteStatus.DRAFT, is_over=is_over, rows=tuple(rows),
        total=total, share=None if is_next else _share(total),
        share_before=(
            _share(_total([row.before for row in rows if row.before is not None]))
            if is_same else None
        ),
        bare=tuple(
            _passage(each, words) for each in without_line(moments, reading.plan.lines)
        ) if moments else None,
    )


def build_pull_plan(reading: PlanReading, words: Words, pull: PullKey) -> PullPlan:
    """The plan on one pull, its lines in the order of the fight and on that pull's own clock. A
    line whose player was not there, or could not have pressed it, is not one the pull counts
    for."""
    given = reading.given.get(pull, {})
    [own] = [each for each in words.night.pulls if each.key == pull]
    opens = {stage: stretch.opened_ms for stage, stretch in own.stretches.items()}
    counted = [
        (rank, asked, given[rank]) for rank, asked in _all_asked(reading, words, opens)
        if rank in given and given[rank].counts
    ]
    missed = tuple(
        MissedLine(
            asked=asked, outcome=answer.outcome, off=off_text(answer.outcome, (answer.off_ms,)),
            never=rank in reading.unpressed,
        )
        for rank, asked, answer in counted if answer.outcome is not Outcome.ON_TIME
    )
    return PullPlan(
        count=Count(on_time=len(counted) - len(missed), pulls=len(counted)), missed=missed
    )

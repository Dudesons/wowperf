# ABOUTME: The boss page's view model, and the pure builder that fills it from the lab's rows.
# ABOUTME: Our nights at one boss side by side: where pulls are lost, what kills, each player.

from collections.abc import Sequence
from datetime import UTC, datetime
from enum import StrEnum
from typing import NamedTuple

from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
from wowperf.domain.base import Frozen
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import Spread, clock, percent_text, spread
from wowperf.lab.night_model import REPORT_URL
from wowperf.lab.reach import Outcome


class NightFacts(Frozen):
    """One report of ours holding pulls of the boss at the page's difficulty."""

    report_code: str
    report_start_ms: int | None


class ReachFacts(Frozen):
    """One pull and how far it got, as the `boss_pulls` view reads it."""

    report_code: str
    fight_id: int
    start_ms: int
    end_ms: int
    boss_percentage: float | None
    deaths_before_loss: int
    outcome: Outcome
    reach_ms: int
    phase_id: int | None
    phase_name: str | None
    since_phase_ms: int | None
    loss_kind: LabKind | None
    loss_ability: str | None


class OpeningFacts(Frozen):
    """When one phase first opened in one pull, from the `phase_openings` view."""

    report_code: str
    fight_id: int
    phase_id: int
    name: str | None
    opened_at_ms: int


class CountedDeathFacts(Frozen):
    """One death counted before its pull's loss, from the `counted_deaths` view."""

    report_code: str
    fight_id: int
    name: str | None
    server: str | None
    death_order: int
    at_ms: int
    kind: LabKind
    killing_ability_id: int | None
    ability_name: str | None
    own_ready: bool


class PlayerPullsFacts(Frozen):
    """The pulls one player played in one report, from the `player_pulls` view."""

    report_code: str
    name: str
    server: str | None
    pulls: int
    role: str | None


class BossRows(Frozen):
    """Everything the page reads for one boss at one difficulty, our side only.

    `reads_falls` is whether any of its pulls was read under a rule that reads falls.
    """

    encounter_id: int
    boss: str
    difficulty: int
    nights: tuple[NightFacts, ...]
    pulls: tuple[ReachFacts, ...]
    openings: tuple[OpeningFacts, ...]
    deaths: tuple[CountedDeathFacts, ...]
    players: tuple[PlayerPullsFacts, ...]
    reads_falls: bool


# --- The nights and their heads


class Tone(StrEnum):
    """A night's colour: the latest, the one before it, and every older one."""

    LATEST = "latest"
    PREVIOUS = "previous"
    OLDER = "older"


class Night(Frozen):
    report_code: str
    label: str
    tone: Tone
    link: str


class PhaseTag(Frozen):
    """A phase as the page names it. No id: the log named no phase at that moment. An id
    with no name: the encounter's phase list lacks it."""

    phase_id: int | None
    name: str | None


class PullMark(Frozen):
    """One pull as every chart and its tooltip name it: `clock` is its reach."""

    tip_id: str
    night: Night
    rank: int
    fight_id: int
    link: str
    outcome: Outcome
    clock: str
    phase: PhaseTag
    since_clock: str | None
    loss_kind: LabKind | None
    loss_ability: str | None
    deaths_before_loss: int
    boss_percent: str | None


class NightHead(Frozen):
    """One night's line of the opening table. `best` is its latest loss."""

    night: Night
    pulls: int
    lost: int
    resets: int
    kills: int
    lost_at: Spread | None
    best: PullMark | None


class _NightPulls(NamedTuple):
    """One night with its pulls in the order they were pulled, each with its mark."""

    night: Night
    pulls: tuple[ReachFacts, ...]
    marks: tuple[PullMark, ...]


def _date(report_start_ms: int | None) -> str | None:
    """The night's day and month, read in UTC as the night page reads its date."""
    if report_start_ms is None:
        return None
    return datetime.fromtimestamp(report_start_ms / 1000, tz=UTC).strftime("%d/%m")


def _nights(facts: Sequence[NightFacts]) -> tuple[Night, ...]:
    """Every night by date, the latest last. A night is named by its date, with its report
    code where another night shares the date, and by its code alone where the report gave no
    start; such a night sorts first."""
    ordered = sorted(
        facts,
        key=lambda n: (n.report_start_ms is not None, n.report_start_ms or 0, n.report_code),
    )
    dates = [_date(night.report_start_ms) for night in ordered]
    shared = {date for date in dates if date is not None and dates.count(date) > 1}
    last = len(ordered) - 1
    nights = []
    for index, (night, date) in enumerate(zip(ordered, dates, strict=True)):
        if date is None:
            label = night.report_code
        elif date in shared:
            label = f"{date} · {night.report_code}"
        else:
            label = date
        tone = (
            Tone.LATEST if index == last else Tone.PREVIOUS if index == last - 1 else Tone.OLDER
        )
        nights.append(
            Night(
                report_code=night.report_code, label=label, tone=tone,
                link=f"{REPORT_URL}{night.report_code}",
            )
        )
    return tuple(nights)


def _mark(night_index: int, night: Night, rank: int, pull: ReachFacts) -> PullMark:
    return PullMark(
        tip_id=f"tip-n{night_index}-p{pull.fight_id}",
        night=night,
        rank=rank,
        fight_id=pull.fight_id,
        link=f"{night.link}#fight={pull.fight_id}",
        outcome=pull.outcome,
        clock=clock(pull.reach_ms),
        phase=PhaseTag(phase_id=pull.phase_id, name=pull.phase_name),
        # Only a phase opened after the pull began says how long it had run.
        since_clock=(
            clock(pull.since_phase_ms)
            if pull.since_phase_ms is not None and pull.since_phase_ms < pull.reach_ms
            else None
        ),
        loss_kind=pull.loss_kind,
        loss_ability=pull.loss_ability,
        deaths_before_loss=pull.deaths_before_loss,
        boss_percent=(
            None if pull.outcome is Outcome.KILL or pull.boss_percentage is None
            else percent_text(pull.boss_percentage)
        ),
    )


def _by_night(nights: Sequence[Night], pulls: Sequence[ReachFacts]) -> tuple[_NightPulls, ...]:
    groups = []
    for index, night in enumerate(nights):
        own = sorted(
            (pull for pull in pulls if pull.report_code == night.report_code),
            key=lambda pull: pull.start_ms,
        )
        groups.append(
            _NightPulls(
                night=night,
                pulls=tuple(own),
                marks=tuple(
                    _mark(index, night, rank, pull) for rank, pull in enumerate(own, start=1)
                ),
            )
        )
    return tuple(groups)


def _lost(group: _NightPulls) -> list[tuple[ReachFacts, PullMark]]:
    return [
        (pull, mark)
        for pull, mark in zip(group.pulls, group.marks, strict=True)
        if pull.outcome is Outcome.LOST
    ]


def _count(group: _NightPulls, outcome: Outcome) -> int:
    return sum(1 for pull in group.pulls if pull.outcome is outcome)


def _head(group: _NightPulls) -> NightHead:
    lost = _lost(group)
    best = max(lost, key=lambda found: (found[0].reach_ms, -found[1].rank), default=None)
    return NightHead(
        night=group.night,
        pulls=len(group.pulls),
        lost=len(lost),
        resets=_count(group, Outcome.RESET),
        kills=_count(group, Outcome.KILL),
        lost_at=spread([pull.reach_ms for pull, _ in lost], clock),
        best=None if best is None else best[1],
    )


# --- The page


class BossPage(Frozen):
    encounter_id: int
    boss: str
    difficulty: int
    nights: tuple[Night, ...]
    heads: tuple[NightHead, ...]
    pulls: int
    kills: int
    call_deaths: int


def build_boss_page(rows: BossRows) -> BossPage:
    nights = _nights(rows.nights)
    groups = _by_night(nights, rows.pulls)
    return BossPage(
        encounter_id=rows.encounter_id,
        boss=rows.boss,
        difficulty=rows.difficulty,
        nights=nights,
        heads=tuple(_head(group) for group in groups),
        pulls=sum(len(group.pulls) for group in groups),
        kills=sum(_count(group, Outcome.KILL) for group in groups),
        call_deaths=WIPE_CALL_DEATHS,
    )

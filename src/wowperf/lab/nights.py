# ABOUTME: How the lab's pages name our nights at a boss: a label, a colour and a link each.
# ABOUTME: A night is one of our reports; the pages order them by date, the latest last.

from collections.abc import Sequence
from datetime import UTC, date, datetime
from enum import StrEnum

from wowperf.domain.base import Frozen

REPORT_URL = "https://www.warcraftlogs.com/reports/"


class NightFacts(Frozen):
    """One report of ours holding pulls of the boss at the page's difficulty."""

    report_code: str
    report_start_ms: int | None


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


def day_of(report_start_ms: int | None) -> date | None:
    """The day of a night, read in UTC as the night page reads its date."""
    if report_start_ms is None:
        return None
    return datetime.fromtimestamp(report_start_ms / 1000, tz=UTC).date()


def _date(report_start_ms: int | None) -> str | None:
    """The night's day and month."""
    day = day_of(report_start_ms)
    return None if day is None else day.strftime("%d/%m")


def in_order(facts: Sequence[NightFacts]) -> list[NightFacts]:
    """The nights by date, the latest last, then by report code; one whose report gave no
    start sorts first."""
    return sorted(
        facts,
        key=lambda n: (n.report_start_ms is not None, n.report_start_ms or 0, n.report_code),
    )


def name_nights(facts: Sequence[NightFacts]) -> tuple[Night, ...]:
    """Every night in order, the latest last. A night is named by its date, with its report
    code where another night shares the date, and by its code alone where the report gave no
    start."""
    ordered = in_order(facts)
    dates = [_date(night.report_start_ms) for night in ordered]
    shared = {dated for dated in dates if dated is not None and dates.count(dated) > 1}
    last = len(ordered) - 1
    nights = []
    for index, (night, dated) in enumerate(zip(ordered, dates, strict=True)):
        if dated is None:
            label = night.report_code
        elif dated in shared:
            label = f"{dated} · {night.report_code}"
        else:
            label = dated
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

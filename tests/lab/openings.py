# ABOUTME: The readings, measures and notes the tests of a night's opening are built from.
# ABOUTME: Only what the model takes: no database, and no figure computed.

from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, NightMeasures, Reading, Verdict
from wowperf.lab.nights import NightFacts, name_nights
from wowperf.lab.notes import Note, NoteStatus, WorkPoint

DAY = 86_400_000
FIRST_NIGHT = 1_765_800_000_000
"""15 December 2025, in the afternoon."""


def reading(
    key: str,
    *nights: str | None,
    label: str | None = None,
    kills: str | None = None,
    verdict: Verdict | None = None,
    chance: int | None = None,
    better: Better = Better.LOWER,
    badge: Badge = Badge.MEASURED,
) -> Reading:
    return Reading(
        key=key, label=label or key, better=better, badge=badge, nights=nights, kills=kills,
        verdict=verdict, chance=chance,
    )


def measures(*readings: Reading, kills: int = 0, is_record: bool = False) -> NightMeasures:
    """The measures of the last of as many nights, a day apart, as the readings hold."""
    return NightMeasures(
        encounter_id=3492, boss="Ula'tek", difficulty=5,
        nights=name_nights([
            NightFacts(report_code=f"n{index + 1}", report_start_ms=FIRST_NIGHT + DAY * index)
            for index in range(len(readings[0].nights))
        ]),
        kills=kills, readings=readings, is_record=is_record,
    )


def note(
    *work: WorkPoint, status: NoteStatus = NoteStatus.VALIDATED, summary: str = "La suite."
) -> Note:
    return Note(status=status, headline="La deuxième série tient", summary=summary, work=work)

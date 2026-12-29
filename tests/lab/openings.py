# ABOUTME: Openings and notes the night page's tests are drawn from, built from readings alone.
# ABOUTME: `night_html` draws a night on its first night, for the tests that ask no more of it.

from wowperf.lab.boss_life import LifeState
from wowperf.lab.boss_life_model import BossLifeView
from wowperf.lab.cards import build_deaths
from wowperf.lab.contacts_model import NO_CONTACTS, ContactsView
from wowperf.lab.cooldowns_model import NO_COOLDOWNS, CooldownsView
from wowperf.lab.figures import Badge
from wowperf.lab.glossary import NO_GLOSSARY, Glossary
from wowperf.lab.last_pull import last_pull
from wowperf.lab.measures import Better, NightMeasures, Reading, Unread, Verdict
from wowperf.lab.night_model import KeyFigures, NightRows, build_night_page
from wowperf.lab.nights import NightFacts, name_nights
from wowperf.lab.notes import Note, NoteStatus, WorkPoint
from wowperf.lab.opening_model import Opening, build_opening
from wowperf.lab.pages.render import render_night_page
from wowperf.lab.peaks_model import NO_PEAKS, PeaksView
from wowperf.lab.plan_model import PullPlan
from wowperf.lab.prepull_model import NO_PREPULL, PrepullView
from wowperf.lab.timeline_view import TimelineView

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


def measures(
    *readings: Reading,
    kills: int = 0,
    is_record: bool = False,
    unread: tuple[Unread, ...] = (),
) -> NightMeasures:
    """The measures of the last of as many nights, a day apart, as the readings hold."""
    return NightMeasures(
        encounter_id=3492, boss="Ula'tek", difficulty=5,
        nights=name_nights([
            NightFacts(report_code=f"n{index + 1}", report_start_ms=FIRST_NIGHT + DAY * index)
            for index in range(len(readings[0].nights))
        ]),
        kills=kills, readings=readings, is_record=is_record, unread=unread,
    )


def note(
    *work: WorkPoint, status: NoteStatus = NoteStatus.VALIDATED, summary: str = "La suite."
) -> Note:
    return Note(status=status, headline="La deuxième série tient", summary=summary, work=work)


FIRST = build_opening(
    measures(
        reading("pull.best", "12,3 %", label="Vie du boss au meilleur wipe"),
        reading("pull.loss", "2:40", label="Moment de la perte", better=Better.HIGHER),
    ),
    earlier=(), note=None, previous=None,
)


LIVE = build_opening(
    measures(
        reading("pull.best", "50,0 %", "12,3 %", label="Vie du boss au meilleur wipe"),
        reading("pull.loss", "2:10", "2:40", label="Moment de la perte", better=Better.HIGHER,
                verdict=Verdict.BETTER, chance=2),
    ),
    earlier=(
        KeyFigures(pulls=3, kills=0, best_wipe="50,0", duration=None, first_death=None,
                   lost_at=None),
    ),
    note=None, previous=None, is_over=False,
)
"""A night being followed, with one before it."""


NO_LIFE = BossLifeView(state=LifeState.TOO_FEW, night=FIRST.nights[-1])
"""The section of a night with too few pulls to read the boss's life on."""


def night_html(
    rows: NightRows,
    opening: Opening = FIRST,
    contacts: ContactsView = NO_CONTACTS,
    life: BossLifeView = NO_LIFE,
    peaks: PeaksView = NO_PEAKS,
    cooldowns: CooldownsView = NO_COOLDOWNS,
    plan: PullPlan | None = None,
    timeline: TimelineView | None = None,
    buttons: Glossary = NO_GLOSSARY,
    prepull: PrepullView = NO_PREPULL,
) -> str:
    page = build_night_page(rows, contacts)
    deaths = build_deaths(rows, page, cooldowns, buttons)
    last = None if opening.is_over else last_pull(page, deaths, plan)
    return render_night_page(
        page, opening, deaths, life, last, peaks, cooldowns, timeline, prepull
    )

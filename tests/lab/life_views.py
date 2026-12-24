# ABOUTME: Lives of a boss built by hand, for the tests of the view and of the page.
# ABOUTME: `rich_life` reaches every branch the section words; the rest each leave a part out.

from collections.abc import Mapping, Sequence
from typing import Any

from tests.lab.test_night_model import a_night
from wowperf.lab.boss_life import (
    STEP_MS,
    AddCopy,
    BossLives,
    LifeState,
    Moment,
    NightLives,
    PullLife,
)
from wowperf.lab.boss_life_model import BossLifeView, LifeRows, build_boss_life
from wowperf.lab.glossary import NO_GLOSSARY, Glossary
from wowperf.lab.measures import PullKey
from wowperf.lab.night_model import build_night_page
from wowperf.lab.nights import NightFacts, name_nights

CODE = "abc123"
"""The night `a_night` is: pull 1 is lost, pull 2 a short wipe and pull 3 a kill."""
EARLIER = "n1"
DAY = 86_400_000
NIGHTS = name_nights([
    NightFacts(report_code=EARLIER, report_start_ms=DAY),
    NightFacts(report_code=CODE, report_start_ms=2 * DAY),
])
PHASES = {1: "P1", 2: "P2", 3: "intermission", 4: "P3"}
OPENED_S = {1: 0, 2: 100, 3: 200, 4: 270}
WARDEN, HOUND = 263_001, 263_002


def lived(
    per_step: float, lost_s: int, floor: float = 0, opened_s: Mapping[int, int] = OPENED_S
) -> PullLife:
    """A pull that takes `per_step` percent of the life every five seconds until `floor` is
    left, over at `lost_s`; each phase opens at its second of `opened_s`."""

    def at(ms: int) -> Moment:
        return Moment(ms, max(floor, 100 - per_step * (ms // STEP_MS)))

    lost_ms = 1_000 * lost_s
    return PullLife(
        steps=tuple(at(ms).left for ms in range(0, lost_ms, STEP_MS)),
        end=at(lost_ms),
        openings={
            phase_id: at(1_000 * second)
            for phase_id, second in opened_s.items() if second < lost_s
        },
    )


OURS = {1: lived(1.8, 150, floor=62), 2: lived(1.8, 60), 3: lived(1.9, 240, floor=60)}
BEFORE = [lived(1.5, 160), lived(1.6, 150), lived(1.7, 140), lived(1.7, 40)]
KILLS = [lived(2, 300, floor=50), lived(2.1, 290, floor=45), lived(2.2, 280, floor=40)]


def night(pulls: Mapping[int, PullLife], code: str = CODE, **changes: Any) -> NightLives:
    keyed = {(code, fight_id): pull for fight_id, pull in pulls.items()}
    return NightLives(state=LifeState.READ, pulls=keyed, **changes)


def add(
    pull: PullKey, game_id: int, wave: int, arrival_s: int, took_s: int | None = None,
    dealt: int = 100,
) -> AddCopy:
    """An add of a pull that lasts 150 s."""
    arrival_ms = 1_000 * arrival_s
    return AddCopy(
        pull, game_id, {WARDEN: "Doomscale Warden", HOUND: "Moult Hound"}[game_id], 20, wave,
        arrival_ms, None if took_s is None else arrival_ms + 1_000 * took_s, 150_000, dealt,
    )


def _adds() -> tuple[AddCopy, ...]:
    kills = [
        add((f"k{n}", 1), game_id, wave, arrival_s, took_s=20 * n + 5)
        for n in range(1, 4)
        for game_id, wave, arrival_s in ((WARDEN, 1, 10), (WARDEN, 2, 60), (HOUND, 1, 30))
    ]
    return (
        *kills,
        add((CODE, 1), WARDEN, 1, 10, took_s=34), add((CODE, 3), WARDEN, 1, 10, took_s=80),
        add((CODE, 1), WARDEN, 2, 120, dealt=25), add((CODE, 1), HOUND, 1, 30, took_s=40),
    )


def life_rows(
    ours: NightLives | None = None,
    before: NightLives | None = None,
    kills: Sequence[PullLife] = KILLS,
    adds: Sequence[AddCopy] = (),
    unread_kills: int = 0,
) -> LifeRows:
    """A night, the one before it and three kills; the first of the page where `before` is
    not given."""
    return LifeRows(
        nights=NIGHTS if before is not None else NIGHTS[-1:],
        lives=BossLives(
            nights={
                CODE: ours or night(OURS),
                **({} if before is None else {EARLIER: before}),
            },
            kills={(f"k{n}", 1): kill for n, kill in enumerate(kills, start=1)},
            unread_kills=unread_kills,
        ),
        adds=tuple(adds),
    )


def view(
    rows: LifeRows, glossary: Glossary = NO_GLOSSARY, phases: Mapping[int, str] = PHASES
) -> BossLifeView:
    return build_boss_life(rows, build_night_page(a_night()), phases, glossary)


def rich_life() -> BossLifeView:
    """A night with the one before it, kills, pulls left out for both reasons and kills too, a
    stretch where the life stands still, a phase only the kills reach, and adds with a sentence
    or none."""
    return view(
        life_rows(
            night(OURS, unproven=1, unsized=2),
            before=night(dict(enumerate(BEFORE, start=1)), EARLIER),
            adds=_adds(),
            unread_kills=2,
        ),
        Glossary(npcs={WARDEN: "Un gardien à tuer vite."}),
    )


def close_phases() -> BossLifeView:
    """A pull of 240 s whose intermission opens thirty seconds before P2 does."""
    ours = night({1: lived(1.8, 240, opened_s={1: 0, 2: 130, 3: 100})})
    return view(life_rows(ours, kills=()))


def lone_life() -> BossLifeView:
    """A first night, with no kill beside it."""
    return view(life_rows(night(OURS, unproven=2, unsized=1), kills=()))


def unread_life(state: LifeState) -> BossLifeView:
    return view(life_rows(NightLives(state=state)))

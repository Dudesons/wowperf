# ABOUTME: Unit tests for the boss page's model: nights, the wall, what kills, the players.
# ABOUTME: Facts are built in the test; every figure the page states is checked here.

from typing import Any

from tests.lab.rows import PHASES
from wowperf.lab.boss_model import (
    BossRows,
    CountedDeathFacts,
    NightFacts,
    OpeningFacts,
    PhaseTag,
    PlayerPullsFacts,
    ReachFacts,
    Tone,
    build_boss_page,
)
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import Spread
from wowperf.lab.reach import Outcome

NIGHT_14, NIGHT_16, NIGHT_17 = 1_797_276_600_000, 1_797_449_400_000, 1_797_535_800_000
"""19:30 UTC on the 14th, 16th and 17th of December 2026."""


def night(code: str, start_ms: int | None = NIGHT_17) -> NightFacts:
    return NightFacts(report_code=code, report_start_ms=start_ms)


def pull(
    code: str,
    fight_id: int,
    outcome: Outcome = Outcome.LOST,
    reach_ms: int = 200_000,
    phase_id: int | None = 1,
    **changes: Any,
) -> ReachFacts:
    """A pull of 300 s starting at `fight_id` million ms, lost to a burst unless it says."""
    start = fight_id * 1_000_000
    lost = outcome is Outcome.LOST
    values: dict[str, Any] = {
        "report_code": code, "fight_id": fight_id, "start_ms": start, "end_ms": start + 300_000,
        "boss_percentage": 40.0, "deaths_before_loss": 4, "outcome": outcome,
        "reach_ms": reach_ms, "phase_id": phase_id,
        "phase_name": None if phase_id is None else PHASES.get(phase_id),
        "since_phase_ms": None if phase_id is None else reach_ms,
        "loss_kind": LabKind.BURST if lost else None,
        "loss_ability": "Venom Bolt" if lost else None,
    }
    return ReachFacts(**{**values, **changes})


def opening(code: str, fight_id: int, phase_id: int, at_ms: int) -> OpeningFacts:
    return OpeningFacts(
        report_code=code, fight_id=fight_id, phase_id=phase_id, name=PHASES.get(phase_id),
        opened_at_ms=at_ms,
    )


def died(
    code: str,
    fight_id: int,
    name: str,
    order: int,
    at_ms: int,
    kind: LabKind = LabKind.BURST,
    **changes: Any,
) -> CountedDeathFacts:
    values: dict[str, Any] = {
        "report_code": code, "fight_id": fight_id, "name": name, "server": "Hyjal",
        "death_order": order, "at_ms": at_ms, "kind": kind, "killing_ability_id": 900,
        "ability_name": "Venom Bolt", "own_ready": False,
    }
    return CountedDeathFacts(**{**values, **changes})


def played(code: str, name: str, pulls: int, **changes: Any) -> PlayerPullsFacts:
    values: dict[str, Any] = {
        "report_code": code, "name": name, "server": "Hyjal", "pulls": pulls, "role": "damage",
    }
    return PlayerPullsFacts(**{**values, **changes})


def boss_rows(**changes: Any) -> BossRows:
    values: dict[str, Any] = {
        "encounter_id": 3492, "boss": "Ula'tek", "difficulty": 5, "nights": (), "pulls": (),
        "openings": (), "deaths": (), "players": (), "reads_falls": False,
    }
    return BossRows(**{**values, **changes})


def two_nights(**changes: Any) -> BossRows:
    """The 16th: two pulls lost and a reset. The 17th: a pull lost in Stage Two and a kill."""
    values: dict[str, Any] = {
        "nights": (night("b17", NIGHT_17), night("a16", NIGHT_16)),
        "pulls": (
            pull("a16", 3, reach_ms=150_000),
            pull("a16", 1, reach_ms=120_000),
            pull("a16", 2, Outcome.RESET, reach_ms=300_000),
            pull("b17", 4, reach_ms=210_000, phase_id=2, since_phase_ms=36_000),
            pull("b17", 5, Outcome.KILL, reach_ms=300_000, phase_id=2, boss_percentage=0.0),
        ),
    }
    return boss_rows(**{**values, **changes})


# --- Nights and their heads


def test_nights_run_by_date_named_by_day_and_month_with_the_latest_last() -> None:
    page = build_boss_page(
        boss_rows(nights=(night("c", NIGHT_17), night("a", NIGHT_14), night("b", NIGHT_16)))
    )

    assert [(n.report_code, n.label) for n in page.nights] == [
        ("a", "14/12"), ("b", "16/12"), ("c", "17/12"),
    ]
    assert [n.link for n in page.nights] == [
        f"https://www.warcraftlogs.com/reports/{code}" for code in "abc"
    ]


def test_the_latest_night_the_one_before_it_and_every_older_one_each_have_a_tone() -> None:
    three = build_boss_page(
        boss_rows(nights=(night("c", NIGHT_17), night("a", NIGHT_14), night("b", NIGHT_16)))
    )
    one = build_boss_page(boss_rows(nights=(night("a"),)))

    assert [n.tone for n in three.nights] == [Tone.OLDER, Tone.PREVIOUS, Tone.LATEST]
    assert [n.tone for n in one.nights] == [Tone.LATEST]


def test_two_nights_on_one_date_are_each_named_with_their_report_code() -> None:
    """A year apart, or two logs of one night: the date alone would not tell them apart."""
    a_year_before = NIGHT_17 - 365 * 86_400_000
    page = build_boss_page(
        boss_rows(nights=(night("b", NIGHT_17), night("a", a_year_before), night("c", NIGHT_16)))
    )

    assert [n.label for n in page.nights] == ["17/12 · a", "16/12", "17/12 · b"]


def test_a_night_whose_report_gave_no_start_is_named_by_its_code_and_comes_first() -> None:
    page = build_boss_page(boss_rows(nights=(night("b", NIGHT_17), night("a", None))))

    assert [(n.report_code, n.label) for n in page.nights] == [("a", "a"), ("b", "17/12")]


def test_a_night_s_head_counts_its_outcomes_and_names_its_latest_loss() -> None:
    page = build_boss_page(two_nights())
    sixteenth, seventeenth = page.heads

    assert (sixteenth.pulls, sixteenth.lost, sixteenth.resets, sixteenth.kills) == (3, 2, 1, 0)
    assert sixteenth.lost_at == Spread(median="2:15", low="2:00", high="2:30", count=2)
    assert sixteenth.best is not None
    assert (sixteenth.best.fight_id, sixteenth.best.rank, sixteenth.best.clock) == (3, 3, "2:30")
    assert (seventeenth.pulls, seventeenth.lost, seventeenth.kills) == (2, 1, 1)
    assert (page.pulls, page.kills) == (5, 1)


def test_of_two_losses_at_one_moment_the_best_is_the_one_pulled_first() -> None:
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(pull("a", 2, reach_ms=150_000), pull("a", 1, reach_ms=150_000)),
        )
    )

    best = page.heads[0].best
    assert best is not None
    assert (best.fight_id, best.rank) == (1, 1)


def test_a_night_with_no_loss_names_no_best_pull_and_no_moment() -> None:
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(pull("a", 1, Outcome.KILL, reach_ms=300_000), pull("a", 2, Outcome.RESET)),
        )
    )

    head = page.heads[0]
    assert (head.lost, head.resets, head.kills, head.best, head.lost_at) == (0, 1, 1, None, None)


def test_a_pull_s_mark_names_its_night_its_rank_its_reach_its_phase_and_its_loss() -> None:
    page = build_boss_page(two_nights())
    lost = page.heads[1].best

    assert lost is not None
    assert lost.tip_id == "tip-n1-p4"
    assert lost.night.report_code == "b17"
    assert lost.link == "https://www.warcraftlogs.com/reports/b17#fight=4"
    assert (lost.rank, lost.outcome, lost.clock, lost.since_clock) == (
        1, Outcome.LOST, "3:30", "0:36",
    )
    assert lost.phase == PhaseTag(phase_id=2, name="Stage Two")
    # The first phase opens with the pull: how long it had run is the reach itself.
    assert page.heads[0].best is not None and page.heads[0].best.since_clock is None
    assert (lost.loss_kind, lost.loss_ability, lost.deaths_before_loss) == (
        LabKind.BURST, "Venom Bolt", 4,
    )
    assert lost.boss_percent == "40,0"

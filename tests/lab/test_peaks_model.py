# ABOUTME: The view of the peaks: every figure written out, every player's row in its place.
# ABOUTME: Facts in, a frozen section out; the template only words it.

from tests.lab.peak_nights import (
    CLOAK,
    LISTED,
    NIGHTS,
    PEAKS,
    WALL,
    lone_peaks,
    night_of,
    peaks_of_vein,
    rich_peaks,
)
from wowperf.domain.season import DefensiveAbility, Defensives
from wowperf.lab.glossary import NO_GLOSSARY, Glossary
from wowperf.lab.peak_rows import NightPeaks
from wowperf.lab.peaks import AtPeak, Peak, Readiness, Toll, Took
from wowperf.lab.peaks_model import (
    DRAWN_PEAKS,
    NO_PEAKS,
    LeftTip,
    PeakBlock,
    PeakCell,
    PeakColumn,
    build_peaks,
)

ATTEMPTS = {2: 1, 5: 2}
"""The page numbers its pulls from one: fights 3 and 4 were at another boss."""

WORDS = Glossary(reviewed="24/12/2026", spells={1: "Réduit tous les dégâts."})


def block(night: NightPeaks, attempts: dict[int, int] = ATTEMPTS) -> PeakBlock:
    [only] = build_peaks(night, attempts, LISTED, WORDS).blocks
    return only


def test_a_card_writes_its_figures_out() -> None:
    found = block(rich_peaks())

    assert (found.measure, found.ability_id, found.ability, found.phase, found.clock) == (
        "ready.2.900", 900, "Blight Vein", "P2", "3:38"
    )
    assert (found.took, found.kills_took) == (Took(2, 3), Took(47, 50))
    ours, before, kills = found.sides
    assert (ours.night, before.night, kills.night) == (NIGHTS[1], NIGHTS[0], None)
    assert (ours.ready, ours.hurt, ours.shields) == ("76,5 %", "15,9 %", "5,9 %")
    assert (ours.dead_ready, ours.dead_without) == (Toll(0, 1), Toll(2, 4))
    assert (kills.ready, kills.hurt, kills.dead_ready) == ("91,0 %", None, Toll(0, 763))


def test_a_side_with_no_peak_has_no_column() -> None:
    found = block(lone_peaks())

    assert [side.night for side in found.sides] == [NIGHTS[1]]
    assert found.kills_took is None
    assert build_peaks(lone_peaks(), ATTEMPTS, LISTED, WORDS).kills == 0


def test_a_column_is_a_peak_under_the_page_s_own_pull_number() -> None:
    assert block(rich_peaks()).columns == (
        PeakColumn(attempt=1, clock="3:37", deaths=2), PeakColumn(attempt=2, clock="3:39", deaths=0)
    )


def test_a_cell_says_the_state_and_links_the_death_that_has_a_card() -> None:
    rows = {
        (row.player, row.server): row.cells for row in block(rich_peaks()).players
    }

    assert rows == {
        ("Emberkin", "Hyjal"): (
            PeakCell(state=Readiness.READY, died=True, card="1-2"),
            PeakCell(state=Readiness.UNTOUCHED, died=False, card=None),
        ),
        # The blow of the second pull did not strike them.
        ("Bríala", None): (PeakCell(state=Readiness.ACTIVE, died=False, card=None), None),
        ("Emberkin", "Ysondre"): (
            PeakCell(state=Readiness.USED, died=True, card=None),
            PeakCell(state=Readiness.UNKNOWN, died=False, card=None),
        ),
    }


def test_the_players_with_a_defensive_left_most_often_come_first() -> None:
    rows = block(rich_peaks()).players

    # Then those who most often had none up, whether or not one was left.
    assert [(row.player, row.server, row.left, row.peaks) for row in rows] == [
        ("Emberkin", "Hyjal", 2, 2), ("Emberkin", "Ysondre", 0, 2), ("Bríala", None, 0, 1)
    ]


def test_a_row_names_each_defensive_left_once_with_its_count() -> None:
    [first, *others] = block(rich_peaks()).players

    assert [(tool.name, tool.peaks, tool.tip_id) for tool in first.named] == [
        ("Shield Wall", 2, "tip-left-1"), ("Cloak of Shadows", 1, "tip-left-2")
    ]
    assert [row.named for row in others] == [(), ()]


def many(count: int) -> NightPeaks:
    """One peak a pull, each finding the same player with a defensive left."""
    return night_of(peaks_of_vein(peaks=tuple(
        Peak(
            pull=("n2", n), at_ms=200_000 + n, in_phase_ms=0, absorbed=0, size=1,
            players=(AtPeak(player=11, state=Readiness.READY, left=((1, "Shield Wall"),)),),
        )
        for n in range(1, count + 1)
    )))


def test_only_the_latest_peaks_have_a_column_and_the_row_counts_them_all() -> None:
    count = DRAWN_PEAKS + 2
    found = block(many(count), {n: n for n in range(1, count + 1)})

    assert [column.attempt for column in found.columns] == list(range(3, count + 1))
    [row] = found.players
    assert (found.peaks, row.left, row.peaks, len(row.cells)) == (
        count, count, count, DRAWN_PEAKS
    )
    assert [tool.peaks for tool in row.named] == [count]


def test_the_columns_follow_the_pulls_and_not_the_fight_ids() -> None:
    """Fight 5 was pulled before fight 2, in a report whose ids run the other way."""
    columns = block(rich_peaks(), {5: 1, 2: 2}).columns

    assert [(column.attempt, column.clock) for column in columns] == [(1, "3:39"), (2, "3:37")]


def test_each_defensive_left_has_one_tooltip_with_the_lab_s_sentence() -> None:
    assert build_peaks(rich_peaks(), ATTEMPTS, LISTED, WORDS).tips == (
        LeftTip(tip_id="tip-left-2", name="Cloak of Shadows", sentence=None, cooldowns=("1 min",)),
        LeftTip(
            tip_id="tip-left-1", name="Shield Wall", sentence="Réduit tous les dégâts.",
            cooldowns=("2 min",),
        ),
    )


def test_a_defensive_two_specialisations_have_apart_states_both_cooldowns() -> None:
    short = DefensiveAbility(ability_id=1, name="Shield Wall", cooldown_seconds=90, charges=2)
    listed = Defensives(entries=(("Warrior/Fury", (WALL, CLOAK)), ("Warrior/Protection", (short,))))
    left = ((1, "Shield Wall"),)
    night = night_of(peaks_of_vein(peaks=(
        PEAKS[0].model_copy(update={"players": tuple(
            AtPeak(player=player, state=Readiness.READY, left=left) for player in (11, 12)
        )}),
    ))).model_copy(update={"specs": {11: ("Warrior", "Fury"), 12: ("Warrior", "Protection")}})

    [tip] = build_peaks(night, ATTEMPTS, listed, NO_GLOSSARY).tips

    assert tip.cooldowns == ("1 min 30 pour chacune de ses 2 charges", "2 min")


def test_a_night_with_no_peak_has_no_section() -> None:
    assert build_peaks(night_of(kills=0), ATTEMPTS, LISTED, WORDS) == NO_PEAKS

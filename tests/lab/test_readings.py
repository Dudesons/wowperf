# ABOUTME: One figure of a raider's page beside the raid's others and the kills added up.
# ABOUTME: What is written, what is drawn and where, and when there is too little for a figure.

from wowperf.lab.measures import Part, Unit
from wowperf.lab.nights import NightFacts, name_nights
from wowperf.lab.readings import AmongReading, measure_of, read_among

NIGHTS = name_nights([
    NightFacts(report_code="a", report_start_ms=0),
    NightFacts(report_code="b", report_start_ms=86_400_000),
])


def among(
    parts: dict[tuple[str, int], Part], others: list[float], kills: tuple[Part, int] | None,
    least: int = 0, unit: Unit = Unit.PER_HUNDRED,
) -> AmongReading:
    return read_among(measure_of("k", "l", unit, parts), NIGHTS, others, kills, least)


def test_the_raider_stands_beside_the_others_middle_and_the_kills_one_figure() -> None:
    found = among(
        {("a", 1): Part(0, 1), ("b", 1): Part(1, 1), ("b", 2): Part(0, 1)},
        [10.0, 20.0, 30.0, 40.0, 100.0], (Part(1, 40), 40),
    )

    assert [mark.text for mark in found.marks] == ["0,0", "50,0"]
    assert found.raid is not None and found.kills is not None
    assert (found.raid.median, found.raid.low_half, found.raid.high_half, found.raid.count) == (
        "30,0", "20,0", "40,0", 5
    )
    assert (found.kills.text, found.kills.count) == ("2,5", 40)
    # Drawn from zero to the highest shown, 50: the 100 of one player is on no drawing.
    assert [mark.left for mark in found.marks] == [0.0, 100.0]
    assert (found.raid.left, found.raid.width, found.raid.middle) == (40.0, 40.0, 60.0)
    assert found.kills.left == 5.0
    assert "100,0" not in found.model_dump_json(exclude={"marks"})


def test_two_others_make_no_middle_and_a_figure_may_stand_alone() -> None:
    found = among({("b", 1): Part(1, 1)}, [10.0, 20.0], None)

    assert (found.raid, found.kills) == (None, None)
    assert [mark.text for mark in found.marks] == [None, "100,0"]


def test_under_the_least_there_is_no_percentage_on_either_side() -> None:
    def shown(ours: int, theirs: float) -> tuple[str | None, bool]:
        found = among(
            {("b", 1): Part(5, ours)}, [], (Part(5, theirs), 9), least=20, unit=Unit.PERCENT
        )
        return found.marks[-1].text, found.kills is not None

    assert shown(19, 19.5) == (None, False)
    # A sum of shares misses a round number by a rounding.
    assert shown(20, 20 - 1e-12) == ("25,0 %", True)

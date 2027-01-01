# ABOUTME: What a page of keys sets in front, what it does not count, and how it draws a key.
# ABOUTME: Every figure is made by hand, so that each rule is seen on either side of its edge.

from datetime import date
from typing import Any

import pytest

from tests.keys.drawn import a_key, a_measure, an_item_level, rows, the_sample
from wowperf.keys.page_model import (
    COLUMN,
    HEIGHT,
    INSET,
    KeysPage,
    Side,
    Standing,
    build_page,
    number_text,
    share_text,
)


def six(*ours: float, **fields: Any) -> KeysPage:
    """Six keys and one measure of each."""
    assert len(ours) == 6
    return build_page(rows(
        [a_key(number) for number in range(1, 7)],
        [a_measure(number, ours=one, **fields) for number, one in enumerate(ours, start=1)],
    ))


def names(page: KeysPage) -> dict[str, list[str]]:
    """Where each measure of the first family is drawn."""
    family = page.families[0]
    return {
        place: [one.name for one in getattr(family, place)]
        for place in ("leaning", "others", "too_few", "theirs_alone")
    }


@pytest.mark.parametrize(
    ("ours", "place"),
    [
        ((3, 3, 3, 5, 5, 5), "leaning"),
        ((9, 9, 9, 5, 5, 5), "leaning"),
        ((3, 3, 5, 5, 5, 5), "others"),
        # Out of the range in four keys of six, and on neither side in half of them.
        ((3, 3, 9, 9, 5, 5), "others"),
        # On the edge of the range is in it: one of the sample stands there too.
        ((4, 4, 4, 8, 8, 8), "others"),
    ],
)
def test_a_measure_out_on_one_side_in_half_of_the_keys_is_set_in_front(
    ours: tuple[float, ...], place: str
) -> None:
    assert names(six(*ours)) == {
        "leaning": [], "others": [], "too_few": [], "theirs_alone": [], place: ["Blood Boil"],
    }


def test_under_five_keys_nothing_is_set_in_front() -> None:
    def page(count: int) -> KeysPage:
        numbers = range(1, count + 1)
        return build_page(rows(
            [a_key(number) for number in numbers],
            [a_measure(number, ours=1.0) for number in numbers],
        ))

    assert names(page(4))["others"] == ["Blood Boil"]
    assert names(page(5))["leaning"] == ["Blood Boil"]


@pytest.mark.parametrize("verdict", ["unjudged", "bosses_only"])
def test_what_the_core_does_not_judge_is_drawn_and_never_counted(verdict: str) -> None:
    page = six(0, 0, 0, 0, 0, 0, verdict=verdict)

    assert names(page) == {
        "leaning": [], "others": [], "too_few": [], "theirs_alone": ["Blood Boil"],
    }
    strip = page.families[0].theirs_alone[0].strips["level"]
    assert {one.side for one in strip.marks} == {Side.UNJUDGED}
    assert (strip.below, strip.above, strip.read) == (0, 0, 0)


@pytest.mark.parametrize(
    ("players", "read", "place"),
    [(8, 10, "leaning"), (7, 10, "too_few"), (4, 5, "leaning"), (3, 5, "too_few")],
)
def test_a_key_is_not_counted_on_what_few_of_the_sample_have(
    players: int, read: int, place: str
) -> None:
    numbers = range(1, 7)

    page = build_page(rows(
        [a_key(number) for number in numbers],
        [a_measure(number, ours=1.0, players=players) for number in numbers],
        [the_sample(loaded=read)],
    ))

    assert names(page)[place] == ["Blood Boil"]
    assert sum(map(len, names(page).values())) == 1


def test_each_sample_counts_its_own_players() -> None:
    numbers = range(1, 7)

    page = build_page(rows(
        [a_key(number) for number in numbers],
        [
            a_measure(number, kind=kind, ours=1.0, players=5)
            for number in numbers for kind in ("level", "best")
        ],
        [the_sample(loaded=10), the_sample(kind="best", loaded=5)],
    ))

    strips = page.families[0].leaning[0].strips
    assert (strips["level"].read, strips["best"].read) == (0, 6)


def test_a_measure_never_counted_but_once_seen_is_not_theirs_alone() -> None:
    keys = [a_key(1), a_key(2)]
    found = [a_measure(1, verdict="unjudged", ours=0.0), a_measure(2, players=3)]

    assert names(build_page(rows(keys, found)))["too_few"] == ["Blood Boil"]


def test_a_strip_s_medians_are_over_the_keys_that_are_counted() -> None:
    found = [
        a_measure(1, ours=8.0, their_median=6.0),
        a_measure(2, ours=9.0, their_median=7.0),
        a_measure(3, ours=10.0, their_median=8.0),
        a_measure(4, ours=0.0, their_median=1.0, verdict="unjudged"),
        a_measure(5, ours=0.0, their_median=1.0, players=3),
    ]

    page = build_page(rows([a_key(number) for number in range(1, 6)], found))

    strip = page.families[0].others[0].strips["level"]
    assert (strip.ours, strip.theirs, strip.read) == ("9", "7", 3)


def test_a_strip_with_no_counted_key_has_the_medians_of_those_it_draws() -> None:
    found = [
        a_measure(1, ours=2.0, their_median=6.0, players=3),
        a_measure(2, ours=4.0, their_median=8.0, players=3),
    ]

    page = build_page(rows([a_key(1), a_key(2)], found))

    strip = page.families[0].too_few[0].strips["level"]
    assert (strip.ours, strip.theirs, strip.read) == ("3", "7", 0)


@pytest.mark.parametrize(
    ("verdicts", "place"),
    [
        (("unjudged", "level", "level"), "others"),
        (("unjudged", "unjudged", "unjudged"), "theirs_alone"),
    ],
)
def test_a_cast_missing_from_some_keys_alone_is_not_theirs_alone(
    verdicts: tuple[str, ...], place: str
) -> None:
    found = [
        a_measure(number, ours=0.0 if verdict == "unjudged" else 5.0, verdict=verdict)
        for number, verdict in enumerate(verdicts, start=1)
    ]

    page = build_page(rows([a_key(number) for number in (1, 2, 3)], found))

    assert names(page) == {
        "leaning": [], "others": [], "too_few": [], "theirs_alone": [], place: ["Blood Boil"],
    }


def test_a_class_of_two_words_is_written_in_two() -> None:
    page = build_page(rows([a_key(1, class_name="DemonHunter")], []))

    assert page.class_name == "Demon Hunter"


def test_the_measures_furthest_out_come_first() -> None:
    keys = [a_key(number) for number in range(1, 7)]
    found = [
        a_measure(number, measure=name, ability_id=place, ours=1.0 if number <= out else 5.0)
        for place, (name, out) in enumerate([("Often", 3), ("Always", 6), ("Most", 5)], start=1)
        for number in range(1, 7)
    ]

    assert names(build_page(rows(keys, found)))["leaning"] == ["Always", "Most", "Often"]


def test_a_key_is_drawn_in_its_column_over_the_range_of_its_own_sample() -> None:
    page = six(3, 9, 5, 5, 5, 5)

    strip = page.families[0].others[0].strips["level"]
    first, second = strip.marks[:2]
    assert (first.x, second.x) == (COLUMN / 2, COLUMN * 1.5)
    # The row spans 3 to 9: its lowest is at the foot of the drawing, its highest at the top.
    assert (first.y, second.y) == (HEIGHT - INSET, INSET)
    assert first.top < first.middle < first.bottom < first.y
    assert (first.side, second.side) == (Side.BELOW, Side.ABOVE)
    assert (strip.below, strip.above, strip.read) == (1, 1, 6)
    assert (strip.ours, strip.theirs) == ("5", "6")


def test_a_gap_too_small_to_matter_is_not_drawn_across_the_whole_height() -> None:
    page = six(*[99.4] * 6, their_low=99.6, their_median=99.8, their_high=100.0)

    mark = page.families[0].leaning[0].strips["level"].marks[0]
    assert 0 < mark.y - mark.top < 2


def test_both_samples_of_a_row_share_its_scale() -> None:
    keys = [a_key(1)]
    found = [
        a_measure(1, ours=5.0),
        a_measure(1, kind="best", ours=5.0, their_median=15.0, their_low=10.0, their_high=20.0),
    ]

    page = build_page(rows(keys, found, [the_sample(), the_sample(kind="best")]))

    strips = page.families[0].others[0].strips
    assert strips["level"].marks[0].y == strips["best"].marks[0].y
    assert strips["best"].marks[0].side == Side.BELOW


def test_two_measures_of_one_name_are_told_apart_by_their_number() -> None:
    found = [a_measure(1, ability_id=one) for one in (100, 200)] + [
        a_measure(1, measure="Marrowrend", ability_id=300)
    ]

    page = build_page(rows([a_key(1)], found))

    assert sorted(
        (one.name, one.ability_id or 0) for one in page.families[0].others
    ) == [("Blood Boil", 100), ("Blood Boil", 200), ("Marrowrend", 0)]


@pytest.mark.parametrize(
    ("key", "sample", "standing"),
    [
        ({}, {}, Standing.COMPARED),
        ({"spec": "Frost"}, {}, Standing.OTHER_SPEC),
        ({"encounter_id": 12661}, {}, Standing.NO_SAMPLE),
        ({}, {"loaded": 2}, Standing.TOO_FEW),
        ({"keystone_level": 17}, {}, Standing.TOO_FAR),
        ({}, {}, Standing.UNREAD),
    ],
)
def test_each_key_says_whether_it_is_read_beside_a_sample_or_why_not(
    key: dict[str, Any], sample: dict[str, Any], standing: Standing
) -> None:
    # A measure alone says that a key was read: its log may lack the item levels.
    measured = [] if standing is Standing.UNREAD else [a_measure(1)]
    elsewhere = a_key(2, encounter_id=12699)

    page = build_page(rows([a_key(1, **key), elsewhere], measured, [the_sample(**sample)]))

    assert page.keys[0].beside["level"].standing == standing
    assert page.keys[0].beside["best"].standing in (Standing.NO_SAMPLE, Standing.OTHER_SPEC)
    assert page.keys[0].beside["level"].item_level is None
    assert page.standings("level")[standing] == (2 if standing is Standing.NO_SAMPLE else 1)


def test_a_dungeon_a_log_names_by_its_bosses_goes_by_the_board_s_name() -> None:
    page = build_page(rows([a_key(1, dungeon="Lithiel / Xathuux")], [an_item_level(1)]))

    assert page.keys[0].dungeon == "Den of Nalorakk"


def test_the_talents_are_the_code_most_of_the_best_share() -> None:
    def build(code: str | None, sample: str = "best") -> dict[str, Any]:
        return {
            "encounter_id": 12660, "sample": sample, "talents": code, "drawn": date(2026, 12, 31)
        }

    def found(*codes: str | None) -> tuple[Any, ...]:
        (one,) = build_page(rows(
            [a_key(1)], [], builds=[build("LEVEL", "level"), *(build(code) for code in codes)]
        )).builds
        return one.code, one.sharing, one.players, one.is_ours

    assert found("TOP", "SHARED", None, "SHARED") == ("SHARED", 2, 3, False)
    assert found("OWN", "OWN", "X") == ("OWN", 2, 3, True)
    # Where nobody shares one, the best score's.
    assert found("TOP", "SECOND") == ("TOP", 1, 2, False)


@pytest.mark.parametrize(
    ("value", "text"),
    [(3.0, "3"), (0.342, "0,34"), (0.996, "1,0"), (15.56, "15,6"), (0.0, "0")],
)
def test_a_figure_is_written_in_french(value: float, text: str) -> None:
    assert number_text(value) == text


def test_a_share_is_a_percentage() -> None:
    assert [share_text(one) for one in (0.934, 1.0, 0.0, 0.0042)] == [
        "93,4 %", "100 %", "0 %", "0,40 %"
    ]

# ABOUTME: What a page of keys sets in front, what it does not count, and how it draws a key.
# ABOUTME: Every figure is made by hand, so that each rule is seen on either side of its edge.

from datetime import date
from typing import Any

import pytest

from tests.keys.drawn import (
    a_death_count,
    a_key,
    a_measure,
    an_item_level,
    rows,
    the_sample,
)
from wowperf.adapters.wcl.queries import AURA_TABLE_QUERY, ENEMY_DEBUFFS_QUERY, HEALING_QUERY
from wowperf.domain.loadout import StatBlock
from wowperf.keys.page_model import (
    COLUMN,
    HEIGHT,
    INSET,
    UNSORTED,
    Beside,
    KeysPage,
    Side,
    Standing,
    build_page,
    number_text,
    share_text,
)
from wowperf.storage.files import operation


def six(*ours: float, **fields: Any) -> KeysPage:
    """Six keys and one measure of each."""
    assert len(ours) == 6
    return build_page(rows(
        [a_key(number) for number in range(1, 7)],
        [a_measure(number, ours=one, **fields) for number, one in enumerate(ours, start=1)],
    ))


def names(page: KeysPage) -> dict[str, list[str]]:
    """Where each measure of the first family is drawn, without the places that hold none."""
    family = page.families[0]
    return {
        place: [one.name for one in found]
        for place in ("leaning", "others", "too_few", "unjudged", "theirs_alone")
        if (found := getattr(family, place))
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
    assert names(six(*ours)) == {place: ["Blood Boil"]}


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

    assert names(page) == {"theirs_alone": ["Blood Boil"]}
    strip = page.families[0].theirs_alone[0].strips["level"]
    assert {one.side for one in strip.marks} == {Side.UNJUDGED}
    assert (strip.below, strip.above, strip.read) == (0, 0, 0)


@pytest.mark.parametrize("verdict", ["unjudged", "bosses_only"])
def test_what_they_had_and_the_core_does_not_judge_is_not_theirs_alone(verdict: str) -> None:
    # A share too small to be written is had all the same.
    page = six(0, 0, 0.00001, 0, 0, 0, verdict=verdict, family="debuff")

    assert names(page) == {"unjudged": ["Blood Boil"]}
    strip = page.families[0].unjudged[0].strips["level"]
    assert {one.side for one in strip.marks} == {Side.UNJUDGED}
    assert strip.read == 0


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

    assert names(page) == {place: ["Blood Boil"]}


def test_a_sample_is_those_read_beside_a_key_and_not_those_loaded() -> None:
    found = [
        a_measure(1, ours=1.0, players=7), a_death_count(1, players=7),
        a_measure(2, ours=1.0, players=7), a_death_count(2, players=10),
    ]

    page = build_page(rows([a_key(1), a_key(2)], found, [the_sample(loaded=10)]))

    assert [one.beside["level"].players for one in page.keys] == [7, 10]
    strip = page.families[0].others[0].strips["level"]
    assert [one.side for one in strip.marks] == [Side.BELOW, Side.TOO_FEW]


@pytest.mark.parametrize("family", ["boss", "trash", "buff", "debuff", "stat", "key"])
def test_what_every_player_has_is_counted_however_few_are_known(family: str) -> None:
    found = [an_item_level(1, family=family, players=7), a_death_count(1, players=10)]

    page = build_page(rows([a_key(1)], found))

    (row,) = [
        row for one in page.families for row in one.leaning + one.too_few
        if row.name == "item level"
    ]
    side = Side.BELOW if family in ("stat", "key") else Side.TOO_FEW
    assert [one.side for one in row.strips["level"].marks] == [side]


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

    assert names(page) == {place: ["Blood Boil"]}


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


def test_a_measure_at_zero_everywhere_sits_at_the_foot_of_its_drawing() -> None:
    page = six(*[0.0] * 6, their_low=0.0, their_median=0.0, their_high=0.0)

    for mark in page.families[0].others[0].strips["level"].marks:
        assert (mark.top, mark.middle, mark.bottom, mark.y) == (HEIGHT - INSET,) * 4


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


@pytest.mark.parametrize("measured_first", [1, 2])
def test_one_ability_under_two_names_is_one_row_by_the_latest_key_s(measured_first: int) -> None:
    found = [a_measure(1, measure="Blood Boil"), a_measure(2, measure="Boiling Blood")]
    if measured_first == 2:
        found.reverse()

    page = build_page(rows([a_key(1), a_key(2)], found))

    (row,) = page.families[0].others
    assert (row.name, row.ability_id) == ("Boiling Blood", None)
    assert [one.number for one in row.strips["level"].marks] == [1, 2]


@pytest.mark.parametrize(
    ("key", "sample", "standing"),
    [
        ({}, {}, Standing.COMPARED),
        ({"spec": "Frost"}, {}, Standing.OTHER_SPEC),
        ({"spec": None}, {}, Standing.UNKNOWN_SPEC),
        ({"encounter_id": 12661}, {}, Standing.NO_SAMPLE),
        ({}, {"loaded": 2}, Standing.TOO_FEW),
        ({}, {"identified": 2}, Standing.TOO_FEW),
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
    assert page.keys[0].beside["best"].standing in (
        Standing.NO_SAMPLE, Standing.OTHER_SPEC, Standing.UNKNOWN_SPEC
    )
    assert page.keys[0].beside["level"].item_level is None
    assert page.standings("level")[standing] == (2 if standing is Standing.NO_SAMPLE else 1)


def test_a_key_not_read_beside_a_sample_says_how_many_of_its_players_could_be() -> None:
    page = build_page(rows([a_key(1)], [], [the_sample(identified=2)]))

    assert page.keys[0].beside["level"] == Beside(
        standing=Standing.TOO_FEW, level=19, players=2, wanted=10
    )


def test_a_key_read_beside_a_sample_says_the_item_level_of_its_players() -> None:
    page = build_page(rows([a_key(1)], [an_item_level(1, players=9)]))

    assert page.keys[0].beside["level"] == Beside(
        standing=Standing.COMPARED, level=19, players=10, wanted=10, item_level="333,5"
    )


def test_a_key_names_the_measures_its_missing_streams_leave_out() -> None:
    def lacking(number: int, query: str) -> dict[str, Any]:
        return {"report_code": "own", "fight_id": number, "stream": operation(query)}

    page = build_page(rows(
        [a_key(number) for number in range(1, 6)], [],
        missing_streams=[
            lacking(1, AURA_TABLE_QUERY), lacking(2, ENEMY_DEBUFFS_QUERY),
            lacking(3, ENEMY_DEBUFFS_QUERY), lacking(3, AURA_TABLE_QUERY),
            lacking(4, HEALING_QUERY),
        ],
    ))

    assert [one.unread for one in page.keys] == [
        ("buff",), ("debuff",), ("buff", "debuff"), (), ()
    ]


def test_the_keys_done_in_time_are_those_with_a_chest() -> None:
    page = build_page(rows(
        [a_key(1, chests=2), a_key(2, chests=0), a_key(3, chests=None), a_key(4)], []
    ))

    assert page.in_time == 2
    assert [one.chests for one in page.keys] == [2, 0, 0, 1]


def test_the_days_the_samples_were_drawn_on_are_the_first_and_the_last() -> None:
    def build(day: int) -> dict[str, Any]:
        return {
            "encounter_id": 12660, "sample": "level", "talents": None,
            "drawn": date(2026, 12, day),
        }

    page = build_page(rows([a_key(1)], [], builds=[build(30), build(28), build(29)]))

    assert page.drawn == (date(2026, 12, 28), date(2026, 12, 30))
    assert build_page(rows([a_key(1)], [])).drawn is None


def test_the_figures_every_player_has_are_all_shown_in_one_order() -> None:
    found = [
        *(a_measure(1, family="stat", ability_id=None, measure=name, icon=None)
          for name in ("versatility", "crit", "speed", "mastery", "haste")),
        *(an_item_level(1, measure=name)
          for name in ("item level", "a later figure", "minutes", "interrupts", "party deaths")),
    ]

    page = build_page(rows([a_key(1)], found))

    stats, whole = page.families
    assert [one.name for one in stats.leaning] == [
        "crit", "haste", "mastery", "versatility", "speed"
    ]
    assert [one.name for one in whole.leaning] == [
        "deaths", "party deaths", "interrupts", "minutes", "item level", "a later figure"
    ]
    for family in page.families:
        assert not (family.others or family.too_few or family.unjudged or family.theirs_alone)


def test_the_statistics_go_in_the_order_the_core_gives_them() -> None:
    block = StatBlock(**{name: 1 for name in UNSORTED["stat"]})

    assert tuple(name for name, _ in block.secondaries()) == UNSORTED["stat"]


def test_an_ability_has_its_icon_and_a_figure_of_the_key_none() -> None:
    page = build_page(rows([a_key(1)], [a_measure(1), an_item_level(1)]))

    boss, whole = page.families
    assert boss.others[0].icon == (
        "https://wow.zamimg.com/images/wow/icons/medium/spell_a.jpg"
    )
    assert {one.icon for one in whole.leaning} == {None}


@pytest.mark.parametrize("family", ["buff", "debuff", "stat"])
def test_a_share_of_the_time_or_of_the_ratings_is_drawn_as_a_percentage(family: str) -> None:
    page = build_page(rows([a_key(1)], [a_measure(
        1, family=family, ours=0.934, their_median=0.95, their_low=0.9, their_high=1.0
    )]))

    (row,) = page.families[0].leaning + page.families[0].others
    strip = row.strips["level"]
    (mark,) = strip.marks
    assert (strip.ours, strip.theirs) == ("93,4 %", "95 %")
    assert (mark.ours, mark.median, mark.low, mark.high) == ("93,4 %", "95 %", "90 %", "100 %")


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
    ("codes", "is_ours"),
    [(("THEIRS", "OWN"), [False]), (("OWN", "THEIRS"), [True]),
     (("OWN", "THEIRS", None), [True]), ((None, None), [])],
    ids=["an older key", "the latest key", "the latest that has a code", "no key has one"],
)
def test_the_talents_are_compared_with_those_of_the_latest_key_that_has_a_code(
    codes: tuple[str | None, ...], is_ours: list[bool]
) -> None:
    page = build_page(rows(
        [a_key(number, talents=code) for number, code in enumerate(codes, start=1)], [],
        builds=[{
            "encounter_id": 12660, "sample": "best", "talents": "THEIRS",
            "drawn": date(2026, 12, 31),
        }],
    ))

    assert [one.is_ours for one in page.builds] == is_ours


@pytest.mark.parametrize(
    ("value", "text"),
    [(3.0, "3"), (0.342, "0,34"), (0.996, "1,0"), (15.56, "15,6"), (0.0, "0")],
)
def test_a_figure_is_written_in_french(value: float, text: str) -> None:
    assert number_text(value) == text


def test_a_share_is_a_percentage() -> None:
    assert [share_text(one) for one in (0.934, 1.0, 0.0, 0.0042, 0.0097, 0.0004)] == [
        "93,4 %", "100 %", "0 %", "0,4 %", "1 %", "< 0,1 %"
    ]


@pytest.mark.parametrize(
    ("fields", "key"),
    [
        ({"family": "buff", "ability_id": 195181}, "buff.195181"),
        ({"family": "key", "ability_id": None, "measure": "party deaths"}, "key.party_deaths"),
        ({"family": "trash", "ability_id": None, "measure": "Auto Attack"}, "trash.auto_attack"),
    ],
)
def test_a_measure_has_a_name_a_note_can_write(fields: dict[str, Any], key: str) -> None:
    page = build_page(rows([a_key(1)], [a_measure(1, **fields)]))

    family = next(one for one in page.families if one.name == fields["family"])
    assert key in [one.key for one in (*family.leaning, *family.others)]


def test_a_mark_keeps_its_gap_to_the_median_of_the_sample() -> None:
    strip = six(3, 7, 6, 6, 6, 6).families[0].others[0].strips["level"]

    assert [one.gap for one in strip.marks] == [-3, 1, 0, 0, 0, 0]

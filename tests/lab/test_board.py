# ABOUTME: Behaviour tests for reading a boss's kill board: brackets, pages, the stop, the facts.
# ABOUTME: Our reports, other sizes and a guild's later kills are set aside, and every page is kept.

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tests.lab.boards import BOARD, NO_REPORT, board_answer, board_page, board_row, zone_payload
from tests.lab.fixture import CODE
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.pagination import Execute
from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY, KILL_BOARD_QUERY, operation_name
from wowperf.lab.board import (
    MAX_PAGE,
    BoardRow,
    FirstKill,
    KillFacts,
    Page,
    Zone,
    bracket_order,
    draw_board,
    enough,
    first_kills,
    kill_facts,
    partition_names,
    read_bracket,
    read_earlier,
    read_page,
    sift,
    zone_of,
)
from wowperf.lab.comparable import OurPoint
from wowperf.lab.raw_store import RawStore
from wowperf.storage.files import RawEntry

ULATEK = Zone(low=272.0, high=344.0, bucket=3.0, partition=2, patch="12.1.5")
"""Zone 53's brackets as read on 2026-12-21 (design `2026-12-21-lab-references-design.md`
section 3.2)."""

FIXTURE = Zone(low=680.0, high=720.0, bucket=4.0, partition=2, patch="12.1.5")
"""The fixture boss's zone, `zone_payload`: ten brackets, the sixth from 700 up to 704."""

WHEN = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
POINT = OurPoint(encounter_id=3421, difficulty=4, report_code=CODE, item_level=701.0, size=20)


def at(item_level: float, code: str = "k", guild: int = 1, start: int = 1_000) -> BoardRow:
    return BoardRow(code, 22, guild, start, item_level, 374_000, 2, 20)


def board_source(
    board: dict[int, list[dict[str, Any]]], asked: list[tuple[str, dict[str, Any]]]
) -> Execute:
    def answer(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        name = operation_name(query)
        assert name is not None
        asked.append((name, dict(variables)))
        return board_answer(board, name, variables)

    return answer


def test_a_bracket_is_a_bucket_wide_from_the_zone_s_floor() -> None:
    assert ULATEK.bracket_of(335.45) == 22
    assert ULATEK.bracket_of(335.0) == 22
    assert ULATEK.bracket_of(334.99) == 21
    assert ULATEK.floor_of(22) == 335.0
    assert ULATEK.last == 24


def test_a_zone_of_no_whole_number_of_buckets_ends_on_a_narrower_bracket() -> None:
    """The last bracket, narrower than a bucket, still holds the zone's top item levels."""
    zone = ULATEK._replace(high=345.0)

    assert zone.last == 25
    assert zone.bracket_of(344.5) == 25


def test_an_item_level_outside_the_zone_is_clamped_to_its_first_or_last_bracket() -> None:
    assert ULATEK.bracket_of(250.0) == 1
    assert ULATEK.bracket_of(344.0) == 24
    assert ULATEK.bracket_of(350.0) == 24


def test_the_zone_reads_its_brackets_and_its_default_partition() -> None:
    assert zone_of(zone_payload()) == FIXTURE


def _zone_with(**changes: Any) -> dict[str, Any]:
    payload = zone_payload()
    payload["worldData"]["encounter"]["zone"].update(changes)
    return payload


@pytest.mark.parametrize(
    ("payload", "words"),
    [
        ({"worldData": {"encounter": {"id": 3421, "zone": None}}}, "no zone"),
        (_zone_with(brackets={"min": 2, "max": 20, "bucket": 1, "type": "Keystone Level"}),
         "not item levels"),
        (_zone_with(brackets={"min": 680, "max": 720, "bucket": 0, "type": "Item Level"}),
         "bucket"),
        (_zone_with(partitions=[{"id": 1, "name": "12.1", "default": False}]),
         "0 default partitions"),
        (_zone_with(partitions=[{"id": 1, "name": "12.1", "default": True},
                                {"id": 2, "name": "12.1.5", "default": True}]),
         "2 default partitions"),
    ],
)
def test_a_zone_the_board_cannot_be_read_by_is_refused(
    payload: dict[str, Any], words: str
) -> None:
    with pytest.raises(WclError, match=words):
        zone_of(payload)


@pytest.mark.parametrize("field", ["min", "max", "bucket"])
def test_a_zone_whose_brackets_lack_a_field_is_refused_naming_it(field: str) -> None:
    brackets = {"min": 680, "max": 720, "bucket": 4, "type": "Item Level"}
    del brackets[field]

    with pytest.raises(WclError, match=field):
        zone_of(_zone_with(brackets=brackets))


@pytest.mark.parametrize("field", ["id", "name"])
def test_a_default_partition_lacking_a_field_is_refused_naming_it(field: str) -> None:
    partition = {"id": 2, "name": "12.1.5", "default": True}
    del partition[field]

    with pytest.raises(WclError, match=f"`{field}`"):
        zone_of(_zone_with(partitions=[partition]))


def test_a_page_reads_each_row_s_kill_guild_item_level_duration_deaths_and_size() -> None:
    row = board_row("abc", 7, 701.25, 5_000, fight_id=3, size=25, duration=300_000, deaths=4)

    page = read_page(board_page([row], more=True))

    assert page == Page((BoardRow("abc", 3, 7, 5_000, 701.25, 300_000, 4, 25),), 0, True)


def test_a_row_without_size_is_sized_by_its_four_role_counts() -> None:
    twenty = board_row("abc", 7, 701.0, 5_000)
    # 2 tanks, 4 healers, 12 melee and 7 ranged: a raid of 25 that names no size, so a
    # size of twenty assumed for a row without one is caught.
    twenty_five = board_row("def", 8, 701.0, 5_000)
    twenty_five["melee"] = 12

    page = read_page(board_page([twenty, twenty_five], more=False))

    assert [row.size for row in page.rows] == [20, 25]
    assert not page.more


def test_a_row_naming_no_report_or_no_guild_is_counted_and_left_out() -> None:
    guildless = board_row("abc", 7, 701.0, 5_000)
    guildless["guild"] = None

    page = read_page(board_page([NO_REPORT, guildless, board_row("def", 8, 701.0, 1)], False))

    assert [row.report_code for row in page.rows] == ["def"]
    assert page.unusable == 2


def test_a_row_whose_report_code_is_not_one_is_counted_and_left_out() -> None:
    """The code names a directory of the raw store, so a row naming anything but a report
    code's own alphabet is never used."""
    page = read_page(
        board_page([board_row("../Emberkin", 7, 701.0, 1), board_row("def", 8, 701.0, 1)], False)
    )

    assert [row.report_code for row in page.rows] == ["def"]
    assert page.unusable == 1


@pytest.mark.parametrize("field", ["startTime", "bracketData", "duration"])
def test_a_row_without_its_start_item_level_or_duration_is_refused(field: str) -> None:
    row = board_row("abc", 7, 701.0, 5_000)
    del row[field]

    with pytest.raises(WclError, match=f"`{field}`"):
        read_page(board_page([row], more=False))


def test_the_error_page_21_answers_is_refused_in_its_own_words() -> None:
    """Measured 2026-12-21: the board answers page 21 with an error inside its rankings."""
    payload = {"worldData": {"encounter": {"fightRankings": {
        "error": "The maximum page value supported by the API is 20."
    }}}}

    with pytest.raises(WclError, match="maximum page value"):
        read_page(payload)


def test_a_bracket_is_read_page_after_page_until_the_board_says_no_more() -> None:
    asked: list[tuple[str, dict[str, Any]]] = []
    moments = iter([WHEN, WHEN.replace(second=1)])

    read = read_bracket(board_source(BOARD, asked), 3421, 4, 2, 6, lambda: next(moments))

    assert asked == [
        ("KillBoard", {"encounterId": 3421, "difficulty": 4, "partition": 2, "bracket": 6,
                       "page": page})
        for page in (1, 2)
    ]
    assert [row.report_code for row in read.rows] == [
        CODE, "refkillA", "refkillB", "refkillC", "refkillD", "refkillE",
    ]
    assert read.unusable == 1
    assert [entry.fetched_at for entry in read.entries] == [
        "2026-12-21T10:00:00+00:00", "2026-12-21T10:00:01+00:00",
    ]
    assert [entry.payload for entry in read.entries] == BOARD[6]
    assert all(entry.query == KILL_BOARD_QUERY for entry in read.entries)


def test_a_bracket_is_never_read_past_page_20() -> None:
    endless = {6: [board_page([], more=True, page=number) for number in range(1, 30)]}
    asked: list[tuple[str, dict[str, Any]]] = []

    read = read_bracket(board_source(endless, asked), 3421, 4, 2, 6, lambda: WHEN)

    assert MAX_PAGE == 20
    assert [variables["page"] for _, variables in asked] == list(range(1, 21))
    assert len(read.entries) == 20


def test_the_brackets_beside_ours_are_read_one_below_and_one_above_in_turn() -> None:
    assert list(bracket_order(22, 24)) == [22, 21, 23, 20, 24, *range(19, 0, -1)]
    assert list(bracket_order(1, 4)) == [1, 2, 3, 4]
    assert list(bracket_order(4, 4)) == [4, 3, 2, 1]


def test_our_reports_other_sizes_and_a_guild_s_later_kills_are_set_aside_and_counted() -> None:
    rows = [
        at(701.0, "ours0001", guild=1, start=100),
        at(701.0, "older", guild=1, start=1_000),
        at(701.0, "later", guild=1, start=2_000),
        at(701.0, "bigger", guild=2, start=100)._replace(size=25),
        at(701.5, "sized", guild=2, start=3_000),
        at(700.8, "third", guild=3),
    ]

    result = sift(rows, frozenset({"ours0001"}), 20, 701.0)

    # Ours and other sizes go before a guild keeps its oldest, so neither displaces a kill.
    assert [row.report_code for row in result.candidates] == ["older", "third", "sized"]
    assert (result.ours, result.other_size, result.second_kills) == (1, 1, 1)


def test_a_kill_named_by_two_rows_is_sifted_once_and_its_first_row_stands() -> None:
    """Two rows of one kill, by report code and fight id, are one kill: neither is set aside
    as its guild's later kill, and the first, here the one of 374 seconds, is the one kept."""
    rows = [
        at(701.0, "twice", guild=1),
        at(701.0, "twice", guild=1)._replace(duration_ms=300_000),
        at(701.5, "other", guild=2),
    ]

    result = sift(rows, frozenset(), 20, 701.0)

    assert [(row.report_code, row.duration_ms) for row in result.candidates] == [
        ("twice", 374_000), ("other", 374_000),
    ]
    assert (result.ours, result.other_size, result.second_kills) == (0, 0, 0)


def test_enough_counts_only_candidates_no_farther_than_the_nearest_unread_edge() -> None:
    rows = [at(700.5), at(702.0), at(703.5)]

    # Bracket 6 read alone: bracket 5's edge is 1.0 away, bracket 7's 3.0.
    assert enough(rows, 701.0, FIXTURE, 6, 6, 2)
    assert not enough(rows, 701.0, FIXTURE, 6, 6, 3)
    # Bracket 5 read too: its lower edge is 5.0 away, so bracket 7's 3.0 bounds them.
    assert enough(rows, 701.0, FIXTURE, 5, 6, 3)


def test_the_zone_s_own_edges_bound_nothing() -> None:
    assert enough([at(683.9)], 681.0, FIXTURE, 1, 1, 1)
    assert enough([at(716.5)], 719.0, FIXTURE, 10, 10, 1)
    assert enough([], 701.0, FIXTURE, 1, 10, 50)


def test_a_candidate_on_the_edge_counts_despite_float_noise() -> None:
    """702.1 and bracket 5's edge, 700, both lie 1.05 from 701.05; float arithmetic puts the
    kill a hair farther, and the rounding puts it back on the edge."""
    assert 702.1 - 701.05 > 701.05 - 700.0

    assert enough([at(702.1)], 701.05, FIXTURE, 6, 6, 1)


def test_a_draw_stops_once_the_count_is_held_and_the_bracket_below_the_chosen_is_read(
    tmp_path: Path,
) -> None:
    """Bracket 6 holds the three nearest within bracket 5's edge, and bracket 5, below them, is
    read for a guild's older kill; it holds none."""
    asked: list[tuple[str, dict[str, Any]]] = []
    store = RawStore(tmp_path)

    draw = draw_board(board_source(BOARD, asked), store, POINT, frozenset({CODE}), 3,
                      lambda: WHEN)

    assert [(name, variables.get("bracket")) for name, variables in asked] == [
        ("EncounterZone", None), ("KillBoard", 6), ("KillBoard", 6), ("KillBoard", 5),
    ]
    assert asked[0][1] == {"encounterId": 3421}
    assert (draw.zone, draw.start, draw.brackets) == (FIXTURE, 6, ((6, 2), (5, 1)))
    assert [row.report_code for row in draw.chosen] == ["refkillA", "refkillD", "refkillE"]
    assert (draw.sift.ours, draw.sift.other_size, draw.sift.second_kills) == (1, 1, 1)
    assert draw.unusable == 1
    directory = tmp_path / "others" / "boards" / "3421-4" / "20261221T100000000000Z"
    assert sorted(path.name for path in directory.iterdir()) == [
        "EncounterZone.json", "bracket-5.json", "bracket-6.json",
    ]
    zone = json.loads((directory / "EncounterZone.json").read_text(encoding="utf-8"))
    assert zone["responses"][0]["payload"] == zone_payload()


def test_a_draw_short_of_its_count_reads_every_bracket_of_the_zone(tmp_path: Path) -> None:
    asked: list[tuple[str, dict[str, Any]]] = []

    draw = draw_board(board_source(BOARD, asked), RawStore(tmp_path), POINT,
                      frozenset({CODE}), 4, lambda: WHEN)

    assert [bracket for bracket, _ in draw.brackets] == [6, 5, 7, 4, 8, 3, 9, 2, 10, 1]
    assert [row.report_code for row in draw.chosen] == ["refkillA", "refkillD", "refkillE"]


def test_a_draw_chooses_only_the_count_nearest_of_its_candidates(tmp_path: Path) -> None:
    draw = draw_board(board_source(BOARD, []), RawStore(tmp_path), POINT,
                      frozenset({CODE}), 2, lambda: WHEN)

    assert [row.report_code for row in draw.sift.candidates] == [
        "refkillA", "refkillD", "refkillE",
    ]
    assert [row.report_code for row in draw.chosen] == ["refkillA", "refkillD"]


def one_page(rows: dict[int, list[dict[str, Any]]]) -> dict[int, list[dict[str, Any]]]:
    """A board whose brackets each answer one page of `rows`; every other bracket is empty."""
    return {bracket: [board_page(found, more=False)] for bracket, found in rows.items()}


def test_the_bracket_below_the_chosen_is_not_read_again_when_the_rule_read_it(
    tmp_path: Path,
) -> None:
    """The two nearest sit in bracket 6. Bracket 5, read for the stopping rule, holds neither,
    and it is the one below them: nothing further is read."""
    board = one_page({
        6: [board_row("near", 1, 701.0, 1_000), board_row("upper", 2, 703.9, 1_000)],
        5: [board_row("far", 3, 696.5, 1_000)],
    })

    draw = draw_board(board_source(board, []), RawStore(tmp_path), POINT, frozenset(), 2,
                      lambda: WHEN)

    assert draw.brackets == ((6, 1), (5, 1))
    assert [row.report_code for row in draw.chosen] == ["near", "upper"]


def test_a_draw_whose_chosen_sit_in_the_first_bracket_reads_none_below_it(
    tmp_path: Path,
) -> None:
    board = one_page({
        1: [board_row("first", 1, 681.0, 1_000), board_row("second", 2, 682.0, 1_000)],
    })
    asked: list[tuple[str, dict[str, Any]]] = []

    draw = draw_board(board_source(board, asked), RawStore(tmp_path),
                      POINT._replace(item_level=681.0), frozenset(), 2, lambda: WHEN)

    assert [variables["bracket"] for name, variables in asked if name == "KillBoard"] == [1]
    assert draw.brackets == ((1, 1),)


def test_a_guild_s_older_kill_in_the_bracket_below_takes_the_place_of_its_later_one(
    tmp_path: Path,
) -> None:
    """Guild 1's kill in bracket 6 is its later one. Its older kill sits in bracket 5, farther
    from us, so the next guild's kill is chosen in its place."""
    board = one_page({
        6: [
            board_row("later", 1, 701.0, 5_000),
            board_row("second", 2, 701.2, 1_000),
            board_row("third", 3, 701.5, 1_000),
        ],
        5: [board_row("older", 1, 699.5, 1_000)],
    })

    draw = draw_board(board_source(board, []), RawStore(tmp_path), POINT, frozenset(), 2,
                      lambda: WHEN)

    assert draw.brackets == ((6, 1), (5, 1))
    assert [row.report_code for row in draw.chosen] == ["second", "third"]
    assert [row.report_code for row in draw.sift.candidates] == ["second", "third", "older"]
    assert draw.sift.second_kills == 1


def test_a_draw_reads_on_when_the_bracket_below_breaks_the_stopping_rule(
    tmp_path: Path,
) -> None:
    """Guild 1's older kill in bracket 5 sits 4.5 from us, beyond bracket 7's edge at 3.0: one
    candidate is left within it, so the draw reads bracket 7, in its order, before it stops."""
    board = one_page({
        6: [board_row("later", 1, 701.0, 5_000), board_row("second", 2, 701.5, 1_000)],
        5: [board_row("older", 1, 696.5, 1_000)],
        7: [board_row("upper", 3, 704.5, 1_000)],
    })

    draw = draw_board(board_source(board, []), RawStore(tmp_path), POINT, frozenset(), 2,
                      lambda: WHEN)

    assert draw.brackets == ((6, 1), (5, 1), (7, 1))
    assert [row.report_code for row in draw.chosen] == ["second", "upper"]


def test_a_chosen_kill_found_in_the_bracket_below_has_the_one_below_it_read_too(
    tmp_path: Path,
) -> None:
    """Our 700.1 sits a tenth above bracket 6's floor. Guild 2's kill there is its later one,
    and its older kill, just under the floor in bracket 5, is still among the two nearest: the
    draw reads bracket 4, below that kill, as well."""
    board = one_page({
        6: [board_row("first", 1, 700.1, 1_000), board_row("later", 2, 700.15, 5_000)],
        5: [board_row("older", 2, 699.98, 1_000)],
    })

    draw = draw_board(board_source(board, []), RawStore(tmp_path),
                      POINT._replace(item_level=700.1), frozenset(), 2, lambda: WHEN)

    assert draw.brackets == ((6, 1), (5, 1), (4, 1))
    assert [row.report_code for row in draw.chosen] == ["first", "older"]


def entry(page: dict[str, Any], fetched_at: str, partition: int = 2) -> RawEntry:
    variables = {"encounterId": 3421, "difficulty": 4, "partition": partition, "bracket": 6,
                 "page": 1}
    return RawEntry(KILL_BOARD_QUERY, variables, page, fetched_at)


def test_a_kill_named_by_several_draws_takes_the_facts_of_the_earliest() -> None:
    later = entry(
        board_page([board_row("refkillA", 1, 701.4, 1_000, duration=300_000)], False),
        "2026-12-21T10:00:00+00:00",
        partition=3,
    )
    earlier = entry(
        board_page([board_row("refkillA", 1, 701.0, 1_000)], False),
        "2026-12-14T10:00:00+00:00",
    )

    facts = kill_facts([later, earlier])

    assert facts == {
        ("refkillA", 22): KillFacts(
            report_code="refkillA", fight_id=22, encounter_id=3421, difficulty=4, partition=2,
            bracket=6, guild_id=1, item_level=701.0, duration_ms=374_000, deaths=2,
            kill_start_ms=1_000, first_drawn_at="2026-12-14T10:00:00+00:00",
        )
    }


def board_entry(rows: list[dict[str, Any]], **variables: int) -> RawEntry:
    """One stored page holding `rows`, of the fixture boss's bracket 6 at difficulty 4 and
    partition 2 unless `variables` says otherwise."""
    named = {"encounterId": 3421, "difficulty": 4, "partition": 2, "bracket": 6, "page": 1,
             **variables}
    return RawEntry(
        KILL_BOARD_QUERY, named, board_page(rows, more=False), "2026-12-21T10:00:00+00:00"
    )


def test_a_guild_s_first_kill_is_its_oldest_on_any_stored_page() -> None:
    """Guild 1's oldest kill at partition 2 and size 20 is the one in bracket 5. Its kills in
    partition 3 and at size 25 stand apart, as do guild 2's at another boss and at another
    difficulty. A row naming no report counts nowhere."""
    pages = [
        board_entry([
            board_row("later", 1, 701.0, 5_000), board_row("big", 1, 701.0, 500, size=25),
        ]),
        board_entry([board_row("third", 1, 701.2, 4_000)], page=2),
        board_entry([board_row("older", 1, 699.0, 2_000)], bracket=5),
        board_entry([board_row("patch", 1, 701.0, 1_000)], partition=3),
        board_entry([board_row("boss", 2, 335.0, 3_000)], encounterId=3492),
        board_entry([board_row("normal", 2, 701.0, 6_000), NO_REPORT], difficulty=3),
    ]

    assert first_kills(pages) == [
        FirstKill(3421, 3, 2, 20, 2, 6_000),
        FirstKill(3421, 4, 2, 20, 1, 2_000),
        FirstKill(3421, 4, 2, 25, 1, 500),
        FirstKill(3421, 4, 3, 20, 1, 1_000),
        FirstKill(3492, 4, 2, 20, 2, 3_000),
    ]


def zone_entry(
    encounter_id: int, partitions: list[dict[str, Any]], fetched_at: str
) -> RawEntry:
    """One draw's zone of a boss, naming `partitions` as `ENCOUNTER_ZONE_QUERY` answers them."""
    payload = {"worldData": {"encounter": {"id": encounter_id,
                                           "zone": {"id": 53, "partitions": partitions}}}}
    return RawEntry(ENCOUNTER_ZONE_QUERY, {"encounterId": encounter_id}, payload, fetched_at)


def test_a_partition_takes_its_name_from_the_latest_draw_of_its_boss() -> None:
    later = zone_entry(
        3421, [{"id": 2, "name": "12.1.5", "default": True}], "2026-12-21T10:00:00+00:00"
    )
    earlier = zone_entry(
        3421,
        [
            {"id": 1, "name": "12.1", "default": False},
            {"id": 2, "name": "12.1.5 early", "default": True},
            {"id": 3, "name": None, "default": False},
        ],
        "2026-12-14T10:00:00+00:00",
    )
    other_boss = zone_entry(
        3492, [{"id": 2, "name": "12.2", "default": True}], "2026-12-07T10:00:00+00:00"
    )

    assert partition_names([later, earlier, other_boss]) == {
        (3421, 1): "12.1", (3421, 2): "12.1.5", (3492, 2): "12.2",
    }


def test_the_earlier_rows_come_earliest_fetched_page_first_each_as_often_as_named() -> None:
    """The page fetched on 14 December comes first, whatever order the store gives, and the
    kill both pages name is there twice: the sift, not this reading, counts it once."""
    later = board_entry([board_row("twice", 1, 701.0, 1_000), board_row("later", 2, 701.0, 1_000)])
    earlier = board_entry(
        [board_row("twice", 1, 701.0, 1_000, duration=300_000)], bracket=5
    )._replace(fetched_at="2026-12-14T10:00:00+00:00")

    found = read_earlier([later, earlier], 3421, 4, 2)

    assert found.pages == 2
    assert [(row.report_code, row.duration_ms) for row in found.rows] == [
        ("twice", 300_000), ("twice", 374_000), ("later", 374_000),
    ]


EARLIER = datetime(2026, 12, 20, 10, 0, tzinfo=UTC)
"""When the earlier draw of the tests below began: a day before `WHEN`."""


def keep_earlier(store: RawStore, rows: list[dict[str, Any]], **variables: int) -> None:
    """Keep in `store` one page of an earlier draw holding `rows`, fetched at `EARLIER` and
    filed as `draw_board` files a bracket: the fixture boss's bracket 6 at difficulty 4 and
    partition 2, unless `variables` says otherwise."""
    page = board_entry(rows, **variables)._replace(
        fetched_at=EARLIER.isoformat(timespec="seconds")
    )
    store.save_draw(
        int(page.variables["encounterId"]),
        int(page.variables["difficulty"]),
        EARLIER,
        f"bracket-{page.variables['bracket']}",
        [page],
    )


def test_a_kill_only_an_earlier_draw_names_is_chosen_when_it_is_among_the_nearest(
    tmp_path: Path,
) -> None:
    """The board no longer shows guild 7's kill, 0.1 from us, as when its guild has left the
    bracket's 1000. The earlier draw kept it, so it is a candidate, and chosen beside this
    draw's nearest; the draw counts the one page and the one row it read again."""
    store = RawStore(tmp_path)
    keep_earlier(store, [board_row("gone", 7, 701.1, 1_000)])
    board = one_page({
        6: [board_row("near", 1, 701.0, 1_000), board_row("upper", 2, 703.5, 1_000)],
    })

    draw = draw_board(board_source(board, []), store, POINT, frozenset(), 2, lambda: WHEN)

    assert [row.report_code for row in draw.chosen] == ["near", "gone"]
    assert [row.report_code for row in draw.sift.candidates] == ["near", "gone", "upper"]
    assert (draw.earlier_pages, draw.earlier_rows) == (1, 1)
    assert draw.brackets == ((6, 1), (5, 1))


@pytest.mark.parametrize(
    "variables",
    [{"encounterId": 3492}, {"difficulty": 3}, {"partition": 1}],
    ids=["another-boss", "another-difficulty", "another-partition"],
)
def test_an_earlier_page_of_another_boss_difficulty_or_partition_adds_nothing(
    tmp_path: Path, variables: dict[str, int]
) -> None:
    store = RawStore(tmp_path)
    keep_earlier(store, [board_row("gone", 7, 701.1, 1_000)], **variables)
    board = one_page({
        6: [board_row("near", 1, 701.0, 1_000), board_row("upper", 2, 703.5, 1_000)],
    })

    draw = draw_board(board_source(board, []), store, POINT, frozenset(), 2, lambda: WHEN)

    assert [row.report_code for row in draw.chosen] == ["near", "upper"]
    assert (draw.earlier_pages, draw.earlier_rows) == (0, 0)


def test_a_kill_both_draws_name_counts_once_and_is_not_its_guild_s_later_kill(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    keep_earlier(store, [board_row("both", 1, 701.0, 1_000)])
    board = one_page({
        6: [board_row("both", 1, 701.0, 1_000), board_row("other", 2, 701.5, 1_000)],
    })

    draw = draw_board(board_source(board, []), store, POINT, frozenset(), 2, lambda: WHEN)

    assert [row.report_code for row in draw.chosen] == ["both", "other"]
    assert (draw.sift.ours, draw.sift.other_size, draw.sift.second_kills) == (0, 0, 0)
    assert (draw.earlier_pages, draw.earlier_rows) == (1, 1)


def test_a_kill_both_draws_name_keeps_the_earlier_row_and_has_the_bracket_below_read(
    tmp_path: Path,
) -> None:
    """The two rows of one kill differ, here in duration. The earlier draw's row stands, as
    `kill_facts` keeps the earliest page's facts, and the bracket this draw read the kill in
    still holds it, so the bracket below is read."""
    store = RawStore(tmp_path)
    keep_earlier(store, [board_row("both", 1, 701.0, 1_000, duration=300_000)])
    board = one_page({6: [board_row("both", 1, 701.0, 1_000)]})

    draw = draw_board(board_source(board, []), store, POINT, frozenset(), 1, lambda: WHEN)

    assert [(row.report_code, row.duration_ms) for row in draw.chosen] == [("both", 300_000)]
    assert draw.brackets == ((6, 1), (5, 1))


def test_a_guild_whose_older_kill_an_earlier_draw_saw_loses_the_later_row_this_draw_reads(
    tmp_path: Path,
) -> None:
    """By this draw, guild 1's row shows its later kill, nearer us. The earlier draw saw its
    older kill, so the later row is set aside, and the older kill ranks at its own distance."""
    store = RawStore(tmp_path)
    keep_earlier(store, [board_row("older", 1, 701.5, 1_000)])
    board = one_page({
        6: [
            board_row("later", 1, 701.0, 5_000),
            board_row("second", 2, 701.2, 1_000),
            board_row("third", 3, 701.8, 1_000),
        ],
    })

    draw = draw_board(board_source(board, []), store, POINT, frozenset(), 2, lambda: WHEN)

    assert [row.report_code for row in draw.chosen] == ["second", "older"]
    assert draw.sift.second_kills == 1


def test_earlier_candidates_count_toward_the_stopping_rule_and_our_bracket_is_still_read(
    tmp_path: Path,
) -> None:
    """This board shows one kill within bracket 5's edge, where three are wanted, and the
    earlier draw kept two more. The rule holds after our bracket, and the bracket below the
    one holding this draw's chosen kill is read; bracket 7, which a draw without the earlier
    rows would read next, is not."""
    store = RawStore(tmp_path)
    keep_earlier(
        store, [board_row("first", 1, 701.1, 1_000), board_row("second", 2, 701.3, 1_000)]
    )
    board = one_page({
        6: [board_row("third", 3, 701.2, 1_000)],
        7: [board_row("upper", 4, 704.2, 1_000)],
    })
    asked: list[tuple[str, dict[str, Any]]] = []

    draw = draw_board(board_source(board, asked), store, POINT, frozenset(), 3, lambda: WHEN)

    assert [variables["bracket"] for name, variables in asked if name == "KillBoard"] == [6, 5]
    assert [row.report_code for row in draw.chosen] == ["first", "third", "second"]


def test_a_chosen_kill_only_an_earlier_draw_read_has_no_bracket_read_below_it(
    tmp_path: Path,
) -> None:
    """The one kill chosen is the earlier draw's alone, so no bracket this draw read holds it,
    and the draw stops after our bracket (design
    `2026-12-21-lab-references-earlier-draws-design.md`, "Not in scope")."""
    store = RawStore(tmp_path)
    keep_earlier(store, [board_row("gone", 7, 701.0, 1_000)])
    board = one_page({6: [board_row("upper", 2, 702.5, 1_000)]})

    draw = draw_board(board_source(board, []), store, POINT, frozenset(), 1, lambda: WHEN)

    assert [row.report_code for row in draw.chosen] == ["gone"]
    assert draw.brackets == ((6, 1),)

# ABOUTME: A score board read page by page: its first rows, or those nearest a score.
# ABOUTME: The pages are made by hand, so that each case says where the score falls.

from collections.abc import Sequence
from typing import Any

import pytest

from tests.keys.fixture import ENDED_LONG_AGO, HOUR_MS, board_row
from wowperf.adapters.wcl.errors import BracketMismatch, WclError
from wowperf.keys.board import LAST_PAGE, Board, BoardRow, best_rows, gap, read_page, rows_near
from wowperf.keys.people import KeyId


class Pages:
    """A board of these scores, best first, `size` rows a page, and the pages asked for."""

    def __init__(self, scores: Sequence[float], size: int = 4) -> None:
        self.scores, self.size = scores, size
        self.asked: list[int] = []
        self.variables: dict[str, Any] = {}

    def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        number = variables["page"]
        assert 1 <= number <= LAST_PAGE, "Warcraft Logs refuses a page past the last"
        self.asked.append(number)
        self.variables = variables
        first = (number - 1) * self.size
        held = [
            board_row(first + place, score)
            for place, score in enumerate(self.scores[first:first + self.size])
        ]
        return page_of(held, more=first + self.size < len(self.scores))

    def board(self, region: str | None = "eu") -> Board:
        return Board(self, 12660, 16, "Mage", "Arcane", region)


def page_of(rows: list[dict[str, Any]], *, more: bool = False) -> dict[str, Any]:
    return {"worldData": {"encounter": {"characterRankings": {
        "page": 1, "hasMorePages": more, "count": len(rows), "rankings": rows,
    }}}}


def scores(rows: Sequence[Any] | None) -> list[float]:
    assert rows is not None
    return sorted((row.score for row in rows), reverse=True)


def test_a_board_is_asked_for_by_bracket_and_region() -> None:
    pages = Pages([460.0])

    pages.board().page(1)
    assert pages.variables == {
        "encounterId": 12660, "bracket": 15, "className": "Mage", "specName": "Arcane",
        "serverRegion": "EU", "page": 1,
    }

    pages.board(None).page(1)
    assert pages.variables["serverRegion"] is None


def test_a_row_is_read_as_the_whole_of_what_the_board_gives() -> None:
    row = board_row(0, 460.0, code="ABC123", fight_id=5, name="Someone", server="Hyjal")
    page = read_page(page_of([row]), 16)

    assert page.rows == (BoardRow(
        "Someone", "Hyjal", "eu", 460.0, ENDED_LONG_AGO + 100 * HOUR_MS, 1_920_000,
        KeyId("ABC123", 5),
    ),)


def test_a_row_whose_report_code_is_hidden_is_passed_over() -> None:
    hidden = board_row(1, 459.0, code="a:MZkN1aDcdQjtv6Gn")
    page = read_page(page_of([board_row(0, 460.0), hidden]), 16)

    assert [row.score for row in page.rows] == [460.0]
    assert (page.top, page.bottom) == (460.0, 459.0)


def test_a_row_that_names_no_server_is_passed_over() -> None:
    hidden = board_row(1, 459.0)
    del hidden["server"]
    page = read_page(page_of([board_row(0, 460.0), hidden]), 16)

    assert [row.score for row in page.rows] == [460.0]
    assert (page.top, page.bottom) == (460.0, 459.0)


def test_a_row_without_a_name_is_passed_over() -> None:
    nameless = board_row(1, 459.0)
    del nameless["name"]

    page = read_page(page_of([board_row(0, 460.0), nameless]), 16)

    assert [row.score for row in page.rows] == [460.0]


@pytest.mark.parametrize("lack", ["absent", "null", "another type"])
@pytest.mark.parametrize(
    ("within", "field"),
    [
        (None, "score"), (None, "startTime"), (None, "duration"), ("server", "name"),
        ("server", "region"), ("report", "fightID"),
    ],
)
def test_a_row_without_a_field_that_is_read_is_refused_by_the_field_s_name(
    within: str | None, field: str, lack: str
) -> None:
    broken = board_row(1, 459.0)
    held = broken if within is None else broken[within]
    if lack == "absent":
        del held[field]
    else:
        held[field] = None if lack == "null" else {}

    with pytest.raises(WclError, match=f"`{field}`"):
        read_page(page_of([board_row(0, 460.0), broken, board_row(2, 458.0)]), 16)


@pytest.mark.parametrize("place", [0, 1])
def test_a_page_whose_first_or_last_row_has_no_score_is_refused_though_it_names_no_player(
    place: int,
) -> None:
    rows = [board_row(0, 460.0), board_row(1, 459.0)]
    del rows[place]["score"], rows[place]["server"]

    with pytest.raises(WclError, match="`score`"):
        read_page(page_of(rows), 16)


def test_a_page_that_does_not_say_whether_more_follow_is_refused() -> None:
    page = page_of([board_row(0, 460.0)])
    del page["worldData"]["encounter"]["characterRankings"]["hasMorePages"]

    with pytest.raises(WclError, match="`hasMorePages`"):
        read_page(page, 16)


def test_a_page_of_another_key_level_is_refused() -> None:
    with pytest.raises(BracketMismatch):
        read_page(page_of([board_row(0, 460.0)]), 17)


def test_a_refused_board_says_why() -> None:
    refused = {"worldData": {"encounter": {"characterRankings": {
        "error": "Invalid class and spec specified.",
    }}}}

    with pytest.raises(WclError, match="Invalid class and spec"):
        read_page(refused, 16)


def test_a_score_in_the_middle_is_found_by_halving() -> None:
    pages = Pages([500.0 - place for place in range(80)])

    near = rows_near(pages.board(), 450.0, 2)

    # 450.0 is on page 13, whose last row is as near as the second one wanted: the next page may
    # hold another as near.
    assert scores(near) == [452.0 - place for place in range(8)]
    assert pages.asked == [1, 11, 16, 14, 13, 12]


def test_the_pages_beside_are_read_while_one_may_hold_a_row_as_near() -> None:
    """Ties are many: every row at the distance of the last one wanted has to be there, since the
    key played nearest in time is taken among them."""
    tied = [470.0, 460.0, 460.0, 460.0, 460.0, 460.0, 460.0, 460.0, 450.0, 440.0]

    near = rows_near(Pages(tied, size=2).board(), 460.0, 2)

    assert scores(near).count(460.0) == 7


def test_a_score_above_the_first_row_takes_the_first() -> None:
    pages = Pages([460.0 - place for place in range(20)])

    assert scores(rows_near(pages.board(), 480.0, 2)) == [460.0, 459.0, 458.0, 457.0]
    assert pages.asked == [1]


def test_a_score_under_the_last_row_of_a_board_that_ends_takes_the_last() -> None:
    pages = Pages([460.0 - place for place in range(18)])

    near = rows_near(pages.board(), 400.0, 2)

    assert scores(near)[-2:] == [444.0, 443.0]
    assert pages.asked == [1, 11, 6, 4, 5]


def test_a_score_under_what_the_board_reaches_takes_nobody() -> None:
    """The rows it gives are the best of those left, and no equals."""
    reached = LAST_PAGE * 4
    board = [500.0 - place for place in range(reached + 1)]

    assert rows_near(Pages(board).board(), 500.0 - reached, 2) is None
    assert rows_near(Pages(board[:-1]).board(), 500.0 - reached, 2) is not None


def test_an_empty_board_gives_nobody() -> None:
    assert rows_near(Pages([]).board(), 460.0, 2) == ()
    assert best_rows(Pages([]).board(), 2) == []


def test_the_best_are_the_first_rows_and_no_page_more_than_needed() -> None:
    pages = Pages([460.0 - place for place in range(20)])

    assert scores(best_rows(pages.board(None), 5)) == [460.0 - place for place in range(8)]
    assert pages.asked == [1, 2]


def test_a_page_is_asked_for_once() -> None:
    pages = Pages([460.0 - place for place in range(20)])
    board = pages.board()

    best_rows(board, 8)
    best_rows(board, 8)

    assert pages.asked == [1, 2]


def test_the_best_stop_at_the_last_page_the_board_answers() -> None:
    pages = Pages([500.0 - place for place in range(81)])

    rows = best_rows(pages.board(None), 100)

    assert len(rows) == 80
    assert pages.asked == list(range(1, LAST_PAGE + 1))


def test_a_score_on_the_last_row_of_the_last_page_asks_no_page_past_it() -> None:
    """The board holds a page 21, which Warcraft Logs refuses: the score is taken on page 20."""
    pages = Pages([500.0 - place for place in range(81)])

    near = rows_near(pages.board(), 421.0, 2)

    assert scores(near) == [424.0, 423.0, 422.0, 421.0]
    assert max(pages.asked) == LAST_PAGE


def test_a_gap_is_read_to_the_tenth() -> None:
    assert gap(460.0, 459.96) == gap(460.0, 459.99) == 0.0
    assert gap(460.0, 459.94) == 0.1

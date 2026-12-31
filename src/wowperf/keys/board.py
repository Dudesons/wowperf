# ABOUTME: Reads the score board of one specialisation at one dungeon and one key level.
# ABOUTME: Its first rows, or those nearest a score, asking for as few pages as will do.

from collections.abc import Callable, Sequence
from typing import Any, NamedTuple

from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.pagination import Execute
from wowperf.adapters.wcl.queries import SCORE_BOARD_QUERY
from wowperf.adapters.wcl.rankings import assert_bracket, bracket_for, rankings_block, report_of
from wowperf.keys.people import KeyId
from wowperf.urls import REPORT_CODE

LAST_PAGE = 20
"""The last page a board answers, of 100 rows each: the next one is an error
(`references/mythic-plus.md`)."""


class BoardRow(NamedTuple):
    """One player's best key with a public log, as the board gives it."""

    name: str
    server: str
    region: str
    score: float
    start_time_ms: int
    duration_ms: int
    key: KeyId


class BoardPage(NamedTuple):
    """One page's rows, best first, but for those that name no player: their report's code is not
    one the API answers to either. `top` and `bottom` are the first and the last score of the page,
    theirs included, None on a page past the board's end."""

    rows: tuple[BoardRow, ...]
    top: float | None
    bottom: float | None
    more: bool


def _text(value: Any) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{value!r} is no text")
    return value


def _field[T](held: dict[str, Any], name: str, read: Callable[[Any], T]) -> T:
    """One field of a page, a row or what a row holds, refused by its name where it is absent or
    of another type."""
    try:
        return read(held[name])
    except (KeyError, TypeError, ValueError) as error:
        raise WclError(
            f"Warcraft Logs answered a score board with no readable `{name}`"
        ) from error


def read_page(payload: dict[str, Any], keystone_level: int) -> BoardPage:
    """Read one page of `SCORE_BOARD_QUERY`, refusing one of another key level, and one without a
    field that is read. A row that names no player, or no log, is passed over."""
    block = rankings_block(payload)
    listed = list(block.get("rankings") or ())
    assert_bracket(listed, keystone_level)
    rows = []
    for row in listed:
        report, server = report_of(row), row.get("server")
        if (
            report is None or not server or not row.get("name")
            or not REPORT_CODE.fullmatch(report["code"])
        ):
            continue
        rows.append(
            BoardRow(
                _field(row, "name", _text), _field(server, "name", _text),
                _field(server, "region", _text).lower(), _field(row, "score", float),
                _field(row, "startTime", int), _field(row, "duration", int),
                KeyId(report["code"], _field(report, "fightID", int)),
            )
        )
    return BoardPage(
        tuple(rows),
        _field(listed[0], "score", float) if listed else None,
        _field(listed[-1], "score", float) if listed else None,
        _field(block, "hasMorePages", bool),
    )


class Board:
    """The board of one specialisation at one dungeon and key level, in one region or, with none,
    in the world. Each page is asked for once."""

    def __init__(
        self, ask: Execute, encounter_id: int, keystone_level: int, class_name: str, spec: str,
        region: str | None = None,
    ) -> None:
        self._ask = ask
        self._level = keystone_level
        self._variables = {
            "encounterId": encounter_id, "bracket": bracket_for(keystone_level),
            "className": class_name, "specName": spec,
            "serverRegion": None if region is None else region.upper(),
        }
        self._pages: dict[int, BoardPage] = {}

    def page(self, number: int) -> BoardPage:
        if number not in self._pages:
            payload = self._ask(SCORE_BOARD_QUERY, {**self._variables, "page": number})
            self._pages[number] = read_page(payload, self._level)
        return self._pages[number]


def gap(score: float, other: float) -> float:
    """How far two scores are, to a tenth: a finer difference is a second of the key's time."""
    return round(abs(score - other), 1)


def _page_of(board: Board, score: float) -> int | None:
    """The first page whose last row is at `score` or under it, by halving; the page past the end
    where every row is above it, and None where the board stops before it gets there."""
    first = board.page(1)
    if not first.more or first.bottom is None or first.bottom <= score:
        return 1
    low, high = 2, LAST_PAGE
    while low < high:
        middle = (low + high) // 2
        bottom = board.page(middle).bottom
        if bottom is None or bottom <= score:
            high = middle
        else:
            low = middle + 1
    last = board.page(low)
    return None if last.bottom is not None and last.bottom > score and last.more else low


def rows_near(board: Board, score: float, wanted: int) -> tuple[BoardRow, ...] | None:
    """Rows on either side of a score, enough that the `wanted` nearest are among them with every
    row as near as the last of those, or all the board holds. None where the board stops above
    the score: the rows it gives are then not the nearest there are.

    At the end of the last page the board answers, only the rows above the score can be read:
    those under it, on the page it refuses, may be nearer than some of those given."""
    start = _page_of(board, score)
    if start is None:
        return None
    above = below = start
    rows = list(board.page(start).rows)
    while True:
        # How near the rows of each page beside those read can be at best.
        beside: dict[int, float] = {}
        if above > 1:
            top = board.page(above).top
            beside[above - 1] = 0.0 if top is None else gap(top, score)
        page = board.page(below)
        if below < LAST_PAGE and page.more and page.bottom is not None:
            beside[below + 1] = gap(page.bottom, score)
        gaps = sorted(gap(row.score, score) for row in rows)
        if not beside or (len(gaps) >= wanted and gaps[wanted - 1] < min(beside.values())):
            return tuple(rows)
        following = min(beside, key=lambda number: beside[number])
        rows += board.page(following).rows
        above, below = min(above, following), max(below, following)


def best_rows(board: Board, wanted: int) -> Sequence[BoardRow]:
    """The board's first rows, whole pages of them, `wanted` at least where it holds as many."""
    rows: list[BoardRow] = []
    for number in range(1, LAST_PAGE + 1):
        page = board.page(number)
        rows += page.rows
        if len(rows) >= wanted or not page.more:
            break
    return rows

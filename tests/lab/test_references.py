# ABOUTME: Behaviour tests for drawing kills of other guilds: our point, the draw, and the choice.
# ABOUTME: Synthetic raw files run through the board, the provisioner, the database and the view.

import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pytest

from tests.lab.boards import GUILD, REALM, THEIR_REALM, board_page, board_row
from tests.lab.boss_files import BROKEN_EGGS, use_boss_files
from tests.lab.fixture import CODE, LabApi, provisioned, store_document, stored_document
from tests.lab.rows import fight, player, put
from wowperf.adapters.wcl.client import RateLimitExceeded
from wowperf.lab.boss_data import BossDataError
from wowperf.lab.comparable import Origin, OurPoint
from wowperf.lab.level import read_choice
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore
from wowperf.lab.references import ReferencesOutcome, draw_references, our_point_in
from wowperf.lab.store import connect, load_into, open_reading
from wowperf.storage.budget import Capped, CeilingReached

WHEN = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
LATER = datetime(2026, 12, 21, 11, 0, tzinfo=UTC)


class RefusingReport(LabApi):
    """The fixture, refusing every request about one report code with a 429, as a quota stop
    does to the one kill it reaches."""

    def __init__(self, refused_code: str) -> None:
        super().__init__()
        self.refused_code = refused_code

    def handler(self, request: httpx.Request) -> httpx.Response:
        if request.url.path != "/oauth/token":
            variables = json.loads(request.content)["variables"]
            if variables.get("code") == self.refused_code:
                return httpx.Response(429)
        return super().handler(request)


class FailingReport(LabApi):
    """The fixture, answering every request about one report code with `response`, as the
    API does a report it cannot serve."""

    def __init__(self, failing_code: str, response: httpx.Response) -> None:
        super().__init__()
        self.failing_code = failing_code
        self.response = response

    def handler(self, request: httpx.Request) -> httpx.Response:
        if request.url.path != "/oauth/token":
            variables = json.loads(request.content)["variables"]
            if variables.get("code") == self.failing_code:
                return self.response
        return super().handler(request)


def draw(
    api: LabApi,
    store: RawStore,
    database: Path,
    point: OurPoint,
    ours: frozenset[str],
    when: datetime = WHEN,
    say: Callable[[str], None] = lambda _: None,
    count: int = 3,
    most: float | None = None,
) -> ReferencesOutcome:
    """Draw `count` kills, keeping every wait from the test's run, each line said going to `say`,
    and spending no more than `most` points where it is given."""
    client = api.client()
    return draw_references(
        client if most is None else Capped(client, most), store, database, point, ours, count,
        sleep=lambda _: None, say=say, now=lambda: when,
    )


def lab(tmp_path: Path, **tables: list[dict[str, Any]]) -> Path:
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    try:
        for table, rows in tables.items():
            put(con, table, *rows)
    finally:
        con.close()
    return database


def test_our_point_is_our_latest_night_at_the_boss_its_median_level_and_its_size(
    tmp_path: Path,
) -> None:
    """The latest night's pulls read 701, 704 and no level at difficulty 5; its pull at
    difficulty 4, the older night and another guild's kill are not ours to read."""
    database = lab(
        tmp_path,
        fights=[
            fight(1, report_code="older", report_start_ms=100),
            fight(2, report_code="latest", report_start_ms=900),
            fight(3, report_code="latest", report_start_ms=900),
            fight(4, report_code="latest", report_start_ms=900),
            fight(5, report_code="latest", report_start_ms=900, difficulty=4),
            fight(6, report_code="later", report_start_ms=2_000, encounter_id=3421),
            fight(7, report_code="theirs", report_start_ms=3_000, side="others", kill=True),
        ],
        players=[
            player(1, 11, "Emberkin", report_code="older", item_level=690),
            player(2, 11, "Emberkin", report_code="latest", item_level=700),
            player(2, 12, "Stonewake", report_code="latest", item_level=702),
            player(3, 11, "Emberkin", report_code="latest", item_level=704),
            player(4, 11, "Emberkin", report_code="latest", item_level=None),
            player(5, 11, "Emberkin", report_code="latest", item_level=600),
            player(7, 11, "Bríala", report_code="theirs", item_level=800),
        ],
    )

    point, ours = our_point_in(database, 3492, 5)

    assert point == OurPoint(3492, 5, "latest", 702.5, 20)
    assert ours == frozenset({"older", "latest", "later"})


def test_our_point_reads_the_pulls_of_our_side_only(tmp_path: Path) -> None:
    """A pull of another guild filed under our report's code at the same boss, with a far-off
    item level, moves neither the point's level nor its size."""
    database = lab(
        tmp_path,
        fights=[
            fight(1, report_code="latest", report_start_ms=900),
            fight(2, report_code="latest", report_start_ms=900, side="others", size=10),
        ],
        players=[
            player(1, 11, "Emberkin", report_code="latest", item_level=700),
            player(2, 11, "Stonewake", report_code="latest", item_level=900),
        ],
    )

    point, _ = our_point_in(database, 3492, 5)

    assert point == OurPoint(3492, 5, "latest", 700.0, 20)


def test_without_a_database_the_draw_is_refused_and_names_provision(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no lab database") as refused:
        our_point_in(tmp_path / "lab.duckdb", 3492, None)

    assert "wowperf lab provision" in str(refused.value)


def test_without_a_night_of_ours_at_all_the_draw_is_refused_and_names_provision(
    tmp_path: Path,
) -> None:
    database = lab(tmp_path, fights=[fight(1, side="others")])

    with pytest.raises(ValueError, match="none of our pulls") as refused:
        our_point_in(database, 3492, None)

    assert "wowperf lab provision" in str(refused.value)


def test_without_a_night_of_ours_at_the_boss_the_draw_starts_from_our_night_elsewhere(
    tmp_path: Path,
) -> None:
    database = lab(
        tmp_path, fights=[fight(1, encounter_id=3421)], players=[player(1, 11, "Emberkin")]
    )

    point, ours = our_point_in(database, 3492, None)
    given, _ = our_point_in(database, 3492, None, 705.0)

    assert point == OurPoint(3492, 5, "abc123", 700.0, 20, Origin.ELSEWHERE)
    assert given == OurPoint(3492, 5, "abc123", 705.0, 20, Origin.GIVEN)
    assert ours == frozenset({"abc123"})


def test_a_night_whose_players_carry_no_item_level_is_refused(tmp_path: Path) -> None:
    database = lab(
        tmp_path, fights=[fight(1)], players=[player(1, 11, "Emberkin", item_level=None)]
    )

    with pytest.raises(ValueError, match="carries no item level"):
        our_point_in(database, 3492, 5)


def our_night(tmp_path: Path) -> tuple[RawStore, Path]:
    """The fixture's kill of The Twin Fangs, fight 22, as our night: 701.0 at size 20."""
    store = provisioned(tmp_path / "raw")
    database = tmp_path / "lab.duckdb"
    load_into(database, store, "ours", CODE)
    return store, database


def test_a_draw_fetches_and_loads_the_kills_nearest_our_level_and_the_choice_holds_them(
    tmp_path: Path,
) -> None:
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)

    outcome = draw(LabApi(), store, database, point, ours)

    assert point == OurPoint(3421, 4, CODE, 701.0, 20)
    assert ours == frozenset({CODE})
    assert outcome.draw.brackets == ((6, 2), (5, 1))
    assert [kill.report_code for kill in outcome.draw.chosen] == [
        "refkillA", "refkillD", "refkillE",
    ]
    assert (outcome.kills.fetched, outcome.kills.already, outcome.kills.refused) == (3, 0, ())
    con = connect(database)
    try:
        sides = con.execute(
            "SELECT report_code, side, kill FROM fights ORDER BY report_code"
        ).fetchall()
        choice = read_choice(con, point, 3)
    finally:
        con.close()
    assert sides == [
        (CODE, "ours", True),
        ("refkillA", "others", True),
        ("refkillD", "others", True),
        ("refkillE", "others", True),
    ]
    # Every fixture report is the same report, so the three tie on their players' mean and
    # their start, and the report code orders them.
    assert choice.partition == 2
    assert [kill.report_code for kill in choice.nearest] == ["refkillA", "refkillD", "refkillE"]
    assert [kill.report_code for kill in choice.fastest] == ["refkillA"]
    assert choice.drawn


def said_before_the_first_kill(
    api: LabApi,
    store: RawStore,
    database: Path,
    point: OurPoint,
    when: datetime = WHEN,
    count: int = 3,
) -> list[str]:
    """What a draw says, each line beside the requests made by then, up to the first request
    about a kill."""
    heard: list[tuple[str, list[str]]] = []
    draw(api, store, database, point, frozenset({CODE}), when,
         say=lambda line: heard.append((line, api.operations())), count=count)
    board = {"EncounterZone", "KillBoard"}
    return [line for line, asked in heard if asked and set(asked) <= board]


def test_a_draw_says_the_boss_its_start_and_what_it_will_fetch_before_any_kill(
    tmp_path: Path,
) -> None:
    store, database = our_night(tmp_path)
    point, _ = our_point_in(database, 3421, None)

    first = said_before_the_first_kill(LabApi(), store, database, point)
    con = connect(database)
    try:
        # Every fixture kill is loaded at our own level: one is moved away from it.
        con.execute("UPDATE players SET item_level = 703 WHERE report_code = 'refkillA'")
    finally:
        con.close()
    second = said_before_the_first_kill(LabApi(), store, database, point, LATER)

    start = (
        f"The Twin Fangs, difficulty 4, from our latest night at the boss, {CODE}: item level "
        "701.00, size 20."
    )
    # Three kills of 374 s, at 6 points a minute and 2 a kill.
    assert first == [
        start,
        "3 kills chosen: 0 already here, 3 to fetch whole.",
        "Fetching them should cost about 119 points, at 6 a minute of fight and 2 a kill.",
    ]
    assert second[:3] == [
        start,
        "3 kills chosen: 3 already here, 0 to fetch whole.",
        "Already loaded, in partition 2: the 3 nearest sit within 2.00 of that item level.",
    ]


def test_a_kill_left_without_the_stream_that_says_when_it_ended_is_still_to_fetch_whole(
    tmp_path: Path,
) -> None:
    """A draw stopped partway leaves a kill its directory and no window, and `lab provision`'s
    own fetch takes such a kill whole again (`provision_pull`)."""
    store, database = our_night(tmp_path)
    point, _ = our_point_in(database, 3421, None)
    provision_report(
        LabApi().client(), store, "refkillD", fight_ids=(22,), side="others", now=lambda: WHEN
    )
    store.directory("others", "refkillA", 22).mkdir(parents=True)

    lines = said_before_the_first_kill(LabApi(), store, database, point)

    assert lines[1] == "3 kills chosen: 1 already here, 2 to fetch whole."


def test_a_draw_says_how_many_kills_here_it_asks_for_their_players_details_alone(
    tmp_path: Path,
) -> None:
    """A kill fetched before they were asked for is here, and costs something all the same."""
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    draw(LabApi(), store, database, point, ours)
    for code in ("refkillA", "refkillD"):
        (store.directory("others", code, 22) / "PlayerDetails.json.gz").unlink()
    api = LabApi()

    lines = said_before_the_first_kill(api, store, database, point, LATER)

    assert lines[1:3] == [
        "3 kills chosen: 3 already here, 0 to fetch whole.",
        "2 of those here lack the players' talents and stats, fetched alone: about 4 points.",
    ]
    assert api.operations().count("PlayerDetails") == 2


def test_a_single_kill_already_loaded_is_said_in_the_singular(tmp_path: Path) -> None:
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    draw(LabApi(), store, database, point, ours, count=1)

    lines = said_before_the_first_kill(LabApi(), store, database, point, LATER)

    assert lines[1:4] == [
        "3 kills chosen: 1 already here, 2 to fetch whole.",
        "Fetching them should cost about 79 points, at 6 a minute of fight and 2 a kill.",
        "Already loaded, in partition 2: the nearest sits within 0.00 of that item level.",
    ]


def test_how_near_the_loaded_kills_sit_is_read_over_the_count_asked_alone(
    tmp_path: Path,
) -> None:
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    draw(LabApi(), store, database, point, ours)
    con = connect(database)
    try:
        for code, level in (("refkillD", 702), ("refkillA", 703), ("refkillE", 704)):
            con.execute("UPDATE players SET item_level = ? WHERE report_code = ?", [level, code])
    finally:
        con.close()

    lines = said_before_the_first_kill(LabApi(), store, database, point, LATER, count=1)

    assert lines[2] == (
        "Already loaded, in partition 2: the nearest sits within 1.00 of that item level."
    )


def test_the_partition_said_is_that_of_the_loaded_kills_not_of_the_board_s_zone(
    tmp_path: Path,
) -> None:
    """A partition opens and nothing is drawn in it yet: the zone's default is 2, and the kills
    loaded sit in 1."""
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    draw(LabApi(), store, database, point, ours)
    con = connect(database)
    try:
        con.execute("UPDATE reference_kills SET wcl_partition = 1")
    finally:
        con.close()

    lines = said_before_the_first_kill(LabApi(), store, database, point, LATER)

    assert lines[2] == (
        "Already loaded, in partition 1: the 3 nearest sit within 0.00 of that item level."
    )


@pytest.mark.parametrize(
    ("origin", "words"),
    [
        (Origin.ELSEWHERE, f"from our latest night at this difficulty, {CODE}, on another boss: "
                           "item level 730.00, size 20."),
        (Origin.GIVEN, "from the item level given, 730.00, and size 20, that of our latest night "
                       f"at this difficulty, {CODE}."),
    ],
)
def test_a_start_outside_the_board_s_levels_is_said_with_the_option_that_sets_another(
    tmp_path: Path, origin: Origin, words: str
) -> None:
    store, database = our_night(tmp_path)
    point = OurPoint(3421, 4, CODE, 730.0, 20, origin)

    lines = said_before_the_first_kill(LabApi(), store, database, point)

    assert lines[0].endswith(words)
    assert lines[3] == (
        "That item level is outside the board's, 680.00 to 720.00; --item-level sets another."
    )


def test_our_own_night_outside_the_board_s_levels_is_said_without_the_option(
    tmp_path: Path,
) -> None:
    """`--item-level` is refused at a boss we pulled: naming it there would send to a refusal."""
    store, database = our_night(tmp_path)

    lines = said_before_the_first_kill(
        LabApi(), store, database, OurPoint(3421, 4, CODE, 670.0, 20)
    )

    assert lines[3] == "That item level is outside the board's, 680.00 to 720.00."


def test_what_a_draw_says_names_no_guild_no_realm_and_no_player(tmp_path: Path) -> None:
    store, database = our_night(tmp_path)
    point, _ = our_point_in(database, 3421, None)
    api = LabApi(realms={code: THEIR_REALM for code in ("refkillA", "refkillD", "refkillE")})
    lines: list[str] = []

    draw(api, store, database, point, frozenset({CODE}), say=lines.append)

    con = connect(database)
    try:
        theirs = con.execute(
            "SELECT DISTINCT name, server FROM players WHERE report_code LIKE 'refkill%'"
        ).fetchall()
    finally:
        con.close()
    names = {name for name, _ in theirs}
    assert names and THEIR_REALM in {server for _, server in theirs}
    assert lines
    for hidden in {GUILD, REALM, THEIR_REALM} | names:
        assert not any(hidden in line for line in lines), hidden


def test_a_boss_file_the_lab_cannot_apply_refuses_the_draw_before_any_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every kill a draw fetches is loaded under the lab's data files: a file the lab cannot
    apply is refused before the board is read, not after the draw has spent (design
    `2026-12-22-lab-eggs-design.md` section 5)."""
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    use_boss_files(monkeypatch, tmp_path / "bosses", broken=BROKEN_EGGS)
    api = LabApi()

    with pytest.raises(BossDataError, match="has no shell"):
        draw(api, store, database, point, ours)

    assert api.calls == []
    assert not (tmp_path / "raw" / "others").exists()


def test_a_second_draw_finds_its_kills_already_there_and_asks_only_the_board(
    tmp_path: Path,
) -> None:
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    draw(LabApi(), store, database, point, ours)
    api = LabApi()

    outcome = draw(api, store, database, point, ours, LATER)

    assert api.operations() == ["EncounterZone", "KillBoard", "KillBoard", "KillBoard"]
    assert (outcome.kills.fetched, outcome.kills.already, outcome.kills.refused) == (0, 3, ())
    draws = tmp_path / "raw" / "others" / "boards" / "3421-4"
    assert len(list(draws.iterdir())) == 2


def test_a_kill_an_earlier_draw_loaded_is_set_aside_once_a_later_draw_shows_an_older_one(
    tmp_path: Path,
) -> None:
    """Design `2026-12-21-lab-references-later-kills-design.md` section 2. The first board
    shows guild 1 only its later kill, refkillA; by the second draw, bracket 5 holds its older
    refkillB. Every fixture kill starts at one moment, so without the board's starts the guild
    would keep refkillA by its report code: the choice leaves it out, though it stays loaded."""
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    first = {6: [board_page([
        board_row("refkillA", 1, 701.0, 2_000),
        board_row("refkillD", 3, 700.6, 3_000),
        board_row("refkillE", 4, 701.9, 4_000),
    ], more=False)]}
    draw(LabApi(board=first), store, database, point, ours)
    second = {**first, 5: [board_page([board_row("refkillB", 1, 699.0, 1_000)], more=False)]}

    outcome = draw(LabApi(board=second), store, database, point, ours, LATER)

    assert [kill.report_code for kill in outcome.draw.chosen] == [
        "refkillD", "refkillE", "refkillB",
    ]
    assert outcome.draw.brackets == ((6, 1), (5, 1), (4, 1))
    assert (outcome.kills.fetched, outcome.kills.already) == (1, 2)
    assert loaded_codes(database) == ["refkillA", "refkillB", "refkillD", "refkillE"]
    con = connect(database)
    try:
        choice = read_choice(con, point, 3)
    finally:
        con.close()
    assert sorted(kill.report_code for kill in choice.nearest) == [
        "refkillB", "refkillD", "refkillE",
    ]


def test_a_draw_after_the_board_moved_chooses_the_page_s_kills_and_fetches_only_those(
    tmp_path: Path,
) -> None:
    """Design `2026-12-21-lab-references-earlier-draws-design.md` section 1, as the board moved
    live between two draws. By the second, guild 1's row shows its later refkillB, guild 4's
    refkillE has left the board, and guild 6's refkillC is new. The draw keeps refkillA,
    guild 1's older kill, and refkillE as candidates, chooses refkillA, refkillC and refkillD,
    and fetches refkillC alone.

    Every fixture kill ties on its players' mean item level and on its start, so the page
    orders the loaded kills by report code. The codes follow the board's order, so that the
    page's three are the three nearest on the board."""
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    first = {6: [board_page([
        board_row("refkillA", 1, 701.0, 1_000),
        board_row("refkillD", 3, 700.6, 3_000),
        board_row("refkillE", 4, 701.9, 4_000),
        board_row("refkillF", 5, 702.5, 5_000),
    ], more=False)]}
    draw(LabApi(board=first), store, database, point, ours)
    moved = {6: [board_page([
        board_row("refkillB", 1, 701.2, 6_000),
        board_row("refkillC", 6, 701.1, 7_000),
        board_row("refkillD", 3, 700.6, 3_000),
        board_row("refkillF", 5, 702.5, 5_000),
    ], more=False)]}
    api = LabApi(board=moved)

    outcome = draw(api, store, database, point, ours, LATER)

    chosen = {(kill.report_code, kill.fight_id) for kill in outcome.draw.chosen}
    assert chosen == {("refkillA", 22), ("refkillC", 22), ("refkillD", 22)}
    assert (outcome.kills.fetched, outcome.kills.already, outcome.kills.refused) == (1, 2, ())
    fetched = {variables["code"] for _, variables in api.calls if "code" in variables}
    assert fetched == {"refkillC"}
    assert (outcome.draw.earlier_pages, outcome.draw.earlier_rows) == (2, 4)
    assert outcome.draw.sift.second_kills == 1
    assert loaded_codes(database) == ["refkillA", "refkillC", "refkillD", "refkillE"]
    con = connect(database)
    try:
        choice = read_choice(con, point, 3)
    finally:
        con.close()
    assert {(kill.report_code, kill.fight_id) for kill in choice.nearest} == chosen
    assert fetched <= {kill.report_code for kill in choice.nearest}


def test_a_kill_whose_report_cannot_be_read_is_refused_and_counted(tmp_path: Path) -> None:
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)

    outcome = draw(LabApi(private=True), store, database, point, ours)

    assert (outcome.kills.fetched, outcome.kills.already) == (0, 0)
    assert [(kill.report_code, kill.fight_id) for kill in outcome.kills.refused] == [
        ("refkillA", 22), ("refkillD", 22), ("refkillE", 22),
    ]
    assert all("not accessible" in kill.reason for kill in outcome.kills.refused)
    con = connect(database)
    try:
        assert con.execute("SELECT count(*) FROM fights WHERE side = 'others'").fetchall() == [
            (0,)
        ]
    finally:
        con.close()


def loaded_codes(database: Path) -> list[str]:
    con = open_reading(database)
    try:
        return [
            str(code)
            for (code,) in con.execute(
                "SELECT DISTINCT report_code FROM fights WHERE side = 'others' "
                "ORDER BY report_code"
            ).fetchall()
        ]
    finally:
        con.close()


def test_a_kill_whose_report_answers_a_graphql_error_is_refused_and_the_draw_goes_on(
    tmp_path: Path,
) -> None:
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    api = FailingReport(
        "refkillD", httpx.Response(200, json={"errors": [{"message": "Report is broken"}]})
    )

    outcome = draw(api, store, database, point, ours)

    assert (outcome.kills.fetched, outcome.kills.already) == (2, 0)
    assert [(kill.report_code, kill.fight_id) for kill in outcome.kills.refused] == [
        ("refkillD", 22)
    ]
    assert "Report is broken" in outcome.kills.refused[0].reason
    assert loaded_codes(database) == ["refkillA", "refkillE"]


def test_a_kill_whose_report_answers_an_http_error_is_refused_and_the_draw_goes_on(
    tmp_path: Path,
) -> None:
    """The client raises an HTTP 500 as `httpx.HTTPStatusError`, neither retried nor wrapped."""
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    api = FailingReport("refkillD", httpx.Response(500))

    outcome = draw(api, store, database, point, ours)

    assert (outcome.kills.fetched, outcome.kills.already) == (2, 0)
    assert [(kill.report_code, kill.fight_id) for kill in outcome.kills.refused] == [
        ("refkillD", 22)
    ]
    assert "500" in outcome.kills.refused[0].reason
    assert loaded_codes(database) == ["refkillA", "refkillE"]


def test_a_kill_with_a_malformed_answer_on_disk_is_refused_by_its_file_and_the_draw_goes_on(
    tmp_path: Path,
) -> None:
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    provision_report(
        LabApi().client(), store, "refkillD", fight_ids=(22,), side="others",
        sleep=lambda _: None,
    )
    malformed = tmp_path / "raw" / "others" / "refkillD" / "22" / "Casts.json.gz"
    document = stored_document(malformed)
    document["responses"][0]["payload"] = {"reportData": {"report": {"events": None}}}
    store_document(malformed, document)

    outcome = draw(LabApi(), store, database, point, ours)

    assert (outcome.kills.fetched, outcome.kills.already) == (2, 0)
    [refused] = outcome.kills.refused
    assert (refused.report_code, refused.fight_id) == ("refkillD", 22)
    assert str(malformed) in refused.reason
    assert "Delete it, then run `wowperf lab references <encounter>`" in refused.reason
    assert "lab provision" not in refused.reason
    assert loaded_codes(database) == ["refkillA", "refkillE"]


def test_a_kill_loaded_incomplete_is_said_with_its_report_its_fight_and_the_reason(
    tmp_path: Path,
) -> None:
    """The provisioner and the loader share one definition of a whole pull, so the stream is
    lost between them: the provisioner's own line about the second kill, said once its
    responses are committed, is where the test deletes one of that kill's streams."""
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    said: list[str] = []
    provisioned_kills = []

    def lose_the_second_kills_casts(line: str) -> None:
        said.append(line)
        if line.startswith("Fight 22:"):
            provisioned_kills.append(line)
            if len(provisioned_kills) == 2:
                (tmp_path / "raw" / "others" / "refkillD" / "22" / "Casts.json.gz").unlink()

    outcome = draw_references(
        LabApi().client(), store, database, point, ours, 3,
        sleep=lambda _: None, say=lose_the_second_kills_casts, now=lambda: WHEN,
    )

    spoken = [line for line in said if "incomplete" in line]
    assert len(spoken) == 1
    assert "refkillD" in spoken[0]
    assert "fight 22" in spoken[0]
    assert "Casts" in spoken[0]
    assert "not in the raw store" in spoken[0]
    assert loaded_codes(database) == ["refkillA", "refkillE"]
    assert outcome.kills.refused == ()


def test_a_draw_refused_for_quota_stops_rather_than_counting_a_refusal(tmp_path: Path) -> None:
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    api = LabApi(refusals={("Fights", 0): 99})

    with pytest.raises(RateLimitExceeded):
        draw(api, store, database, point, ours)


def test_a_draw_stopped_for_quota_keeps_the_kills_already_loaded(tmp_path: Path) -> None:
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    api = RefusingReport("refkillD")

    with pytest.raises(RateLimitExceeded):
        draw(api, store, database, point, ours)

    asked = {variables.get("code") for _, variables in api.calls}
    assert "refkillE" not in asked
    con = connect(database)
    try:
        loaded = con.execute(
            "SELECT DISTINCT report_code FROM fights WHERE side = 'others' ORDER BY report_code"
        ).fetchall()
    finally:
        con.close()
    assert loaded == [("refkillA",)]


def test_two_kills_drawn_from_one_report_are_counted_as_its_last_load_left_them(
    tmp_path: Path,
) -> None:
    """The first kill's load finds the second still without its three streams; the draw then
    fetches them, so none is left to count."""
    store, database = our_night(tmp_path)
    provision_report(
        LabApi().client(), store, "refkillA", fight_ids=(30,), side="others",
        sleep=lambda _: None,
    )
    for name in ("EnemyDebuffs.json.gz", "PlayerBuffs.json.gz", "EnemyCastPositions.json"):
        (tmp_path / "raw" / "others" / "refkillA" / "30" / name).unlink()
    point, ours = our_point_in(database, 3421, None)
    board = {6: [board_page([
        board_row("refkillA", 1, 701.0, 1_000),
        board_row("refkillA", 2, 701.1, 2_000, fight_id=30),
    ], more=False)]}

    outcome = draw(LabApi(board=board), store, database, point, ours)

    assert [kill.fight_id for kill in outcome.draw.chosen] == [22, 30]
    assert (outcome.kills.without_upkeep, outcome.kills.without_enemy_places) == (0, 0)


def three_kills(*seconds: int) -> dict[int, list[dict[str, Any]]]:
    """A board of three guilds' kills lasting this long, nearest our level first."""
    rows = [
        board_row(code, guild, level, 1_000 * guild, duration=length * 1_000)
        for (code, guild, level), length in zip(
            (("refkillA", 1, 701.0), ("refkillD", 3, 700.6), ("refkillE", 4, 701.9)),
            seconds, strict=True,
        )
    ]
    return {6: [board_page(rows, more=False)]}


def loaded_kills(database: Path) -> list[str]:
    con = connect(database)
    try:
        return [
            str(code) for (code,) in con.execute(
                "SELECT report_code FROM fights WHERE side = 'others' ORDER BY report_code"
            ).fetchall()
        ]
    finally:
        con.close()


def test_a_kill_whose_estimate_does_not_fit_under_the_ceiling_is_left_and_a_shorter_one_fetched(
    tmp_path: Path,
) -> None:
    """Every request costs 1 point. The first kill, 374 s, is estimated at 39.4 and fits; the
    second, as long, no longer does; the third, a minute long, still does."""
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    api = LabApi(spent=0.0, cost=1.0, board=three_kills(374, 374, 60))

    outcome = draw(api, store, database, point, ours, most=50.0)

    kills = outcome.kills
    assert (kills.fetched, kills.already, kills.refused, kills.left) == (2, 0, (), 1)
    assert loaded_kills(database) == ["refkillA", "refkillE"]
    assert not store.directory("others", "refkillD").exists()
    assert api.spent <= 50.0


def test_a_kill_that_costs_more_than_estimated_stops_at_the_ceiling_and_keeps_what_it_fetched(
    tmp_path: Path,
) -> None:
    """Each kill lasts ten seconds, so is estimated at three points, and each request costs 3."""
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    api = LabApi(spent=0.0, cost=3.0, board=three_kills(10, 10, 10))

    outcome = draw(api, store, database, point, ours, most=40.0)

    assert (outcome.kills.fetched, outcome.kills.left) == (0, 3)
    assert loaded_kills(database) == []
    assert store.directory("others", "refkillA", 22).is_dir()
    assert api.spent <= 40.0


def test_a_board_that_reaches_the_ceiling_stops_the_draw_before_any_kill(tmp_path: Path) -> None:
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    api = LabApi(spent=0.0, cost=3.0)

    with pytest.raises(CeilingReached):
        draw(api, store, database, point, ours, most=12.0)

    assert set(api.operations()) == {"EncounterZone", "KillBoard"}


def test_kills_already_here_are_loaded_with_no_point_left(tmp_path: Path) -> None:
    """The board takes four requests of 1 point, and leaves less than any kill's estimate: the
    kills on disk ask for nothing, so the ceiling holds none of them back."""
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    draw(LabApi(), store, database, point, ours)
    api = LabApi(spent=0.0, cost=1.0)

    outcome = draw(api, store, database, point, ours, LATER, most=12.0)

    assert (outcome.kills.fetched, outcome.kills.already, outcome.kills.left) == (0, 3, 0)

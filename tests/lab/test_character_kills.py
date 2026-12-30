# ABOUTME: Behaviour tests for loading the kills ranked for one character, apart from the drawn.
# ABOUTME: One kill logged twice is told by the clock and by the character already in it.

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.lab.boards import GUILD
from tests.lab.characters import ADDRESS, character_answer, ranked_kill
from tests.lab.fixture import CODE, LabApi, provisioned
from tests.lab.rows import fight, player, put
from wowperf.adapters.wcl.character_runs import RankedRaidKill, RankedRaidKills
from wowperf.lab.character_kills import (
    CharacterOutcome,
    Held,
    LoggedKill,
    fetch_character,
    held_kills,
    sort_kills,
)
from wowperf.lab.comparable import OurPoint
from wowperf.lab.level import read_choice
from wowperf.lab.raw_store import RawStore
from wowperf.lab.references import draw_references, our_point_in
from wowperf.lab.store import connect, load_into
from wowperf.storage.budget import Capped
from wowperf.urls import parse_character_url

WHEN = datetime(2026, 12, 29, 10, 0, tzinfo=UTC)
LATER = datetime(2026, 12, 30, 10, 0, tzinfo=UTC)

DAY = 86_400_000
STARTS = {"theirsA": 1 * DAY, "theirsB": 2 * DAY, "theirsC": 3 * DAY}
"""The start of each report on the clock. The fixture's kill, fight 22, comes a second later."""


LENGTH = 60_000


def a_kill(
    start: int, code: str | None = "theirsA", fight_id: int | None = 22, *, length: int = LENGTH
) -> RankedRaidKill:
    return RankedRaidKill(start, length, code, None if code is None else fight_id)


def logged(kill: RankedRaidKill) -> LoggedKill:
    assert kill.report_code is not None and kill.fight_id is not None
    return LoggedKill(kill.start_time_ms, kill.duration_ms, kill.report_code, kill.fight_id)


def ranked(*kills: RankedRaidKill) -> RankedRaidKills:
    return RankedRaidKills("The Twin Fangs", kills, len(kills))


def test_the_kills_to_load_come_newest_first() -> None:
    old, new = a_kill(DAY, "theirsA"), a_kill(8 * DAY, "theirsB")

    assert sort_kills(ranked(old, new), (), frozenset()).kills == (logged(new), logged(old))


def test_a_kill_with_no_public_log_is_counted_and_never_asked_for() -> None:
    found = sort_kills(ranked(a_kill(1, None), a_kill(DAY)), (), frozenset())

    assert (found.unlogged, found.kills) == (1, (logged(a_kill(DAY)),))


def test_a_kill_of_a_report_of_ours_is_set_aside() -> None:
    found = sort_kills(ranked(a_kill(DAY, "ourNight")), (), frozenset({"ourNight"}))

    assert (found.ours, found.kills) == (1, ())


@pytest.mark.parametrize(
    ("apart", "same"), [(-10_000, True), (0, True), (10_000, True), (10_001, False)]
)
def test_a_kill_held_under_another_report_is_told_by_the_clock(apart: int, same: bool) -> None:
    kill = a_kill(DAY)
    held = (Held("anotherLog", 3, "others", DAY + apart, LENGTH + 5_000),)

    found = sort_kills(ranked(kill), held, frozenset())

    assert (found.elsewhere, found.kills) == ((1, ()) if same else (0, (logged(kill),)))


@pytest.mark.parametrize(
    ("apart", "longer", "same"),
    [
        (27 * 60_000, 17, True), (-27 * 60_000, -200, True), (DAY // 2, 200, True),
        (27 * 60_000, 201, False), (DAY // 2 + 1, 0, False),
    ],
)
def test_a_kill_logged_by_a_clock_that_is_wrong_is_told_by_its_length(
    apart: int, longer: int, same: bool
) -> None:
    """Two logs of one kill of Kith'ix sat 27 minutes apart by the clock and lasted 17 ms apart."""
    kill = a_kill(9 * DAY)
    held = (Held("anotherLog", 3, "others", 9 * DAY + apart, LENGTH + longer),)

    in_the_base = sort_kills(ranked(kill), held, frozenset())
    twin = a_kill(9 * DAY + apart, "theirsB", length=LENGTH + longer)
    in_the_ranking = sort_kills(ranked(kill, twin), (), frozenset())

    assert (in_the_base.elsewhere, in_the_ranking.twice) == ((1, 1) if same else (0, 0))
    assert len(in_the_ranking.kills) == (1 if same else 2)


def test_our_own_kill_in_another_s_log_is_ours() -> None:
    ours = frozenset({"ourNight"})

    found = sort_kills(
        ranked(a_kill(DAY)), (Held("ourNight", 3, "ours", DAY + 400, LENGTH),), ours
    )

    assert (found.ours, found.elsewhere, found.kills) == (1, 0, ())


def test_a_kill_held_under_its_own_report_is_still_asked_for_what_it_lacks() -> None:
    """Whatever other log of it is held beside, it is on disk: loading it again is free."""
    kill = a_kill(DAY)
    held = (
        Held("anotherLog", 3, "others", DAY, LENGTH), Held("theirsA", 22, "others", DAY, LENGTH)
    )

    assert sort_kills(ranked(kill), held, frozenset()).kills == (logged(kill),)


def test_two_ranks_of_one_kill_load_it_once() -> None:
    first, second = a_kill(DAY, "theirsA"), a_kill(DAY + 400, "theirsB")

    found = sort_kills(ranked(first, second), (), frozenset())

    assert (found.twice, len(found.kills)) == (1, 1)


def test_the_kills_held_are_those_the_character_is_in_whatever_the_name_s_case(
    tmp_path: Path,
) -> None:
    """Six pulls: theirs with them, ours with them, and four that are not a kill of theirs at
    this boss and difficulty."""
    con = connect(tmp_path / "lab.duckdb")
    others = {"side": "others", "kill": True, "report_start_ms": DAY}
    put(
        con, "fights",
        fight(1, report_code="with", **others),
        fight(2, report_code="with", **{**others, "side": "ours"}),
        fight(3, report_code="with", **others),
        fight(4, report_code="with", **{**others, "kill": False}),
        fight(5, report_code="with", difficulty=4, **others),
        fight(6, report_code="with", encounter_id=3421, **others),
    )
    put(
        con, "players",
        *(player(n, 11, "Bríala", report_code="with") for n in (1, 2, 4, 5, 6)),
        player(3, 11, "Stonewake", report_code="with"),
    )
    timed = con.execute("SELECT fight_id, start_ms, end_ms - start_ms FROM fights").fetchall()
    at = {fight_id: (DAY + start, length) for fight_id, start, length in timed}

    held = held_kills(con, 3492, 5, "bRÍALA")

    con.close()
    assert set(held) == {
        Held("with", 1, "others", *at[1]), Held("with", 2, "ours", *at[2])
    }


def our_night(tmp_path: Path) -> tuple[RawStore, Path]:
    """The fixture's kill of The Twin Fangs as our night, at zero on the clock."""
    store = provisioned(tmp_path / "raw")
    database = tmp_path / "lab.duckdb"
    load_into(database, store, "ours", CODE)
    return store, database


def fetch(
    api: LabApi,
    store: RawStore,
    database: Path,
    say: Callable[[str], None] = lambda _: None,
    most: float | None = None,
) -> CharacterOutcome:
    client = api.client()
    return fetch_character(
        client if most is None else Capped(client, most), store, database,
        parse_character_url(ADDRESS), 3421, 4,
        reserve=0.2, sleep=lambda _: None, say=say, now=lambda: WHEN,
    )


def test_a_character_s_kills_are_loaded_as_another_guild_s_and_stay_out_of_the_comparisons(
    tmp_path: Path,
) -> None:
    store, database = our_night(tmp_path)
    api = LabApi(starts=STARTS, character=character_answer(
        [ranked_kill("theirsA", DAY + 1_000), ranked_kill("theirsB", 2 * DAY + 1_000)]
    ))

    outcome = fetch(api, store, database)

    assert (outcome.kills.fetched, outcome.kills.already, outcome.kills.refused) == (2, 0, ())
    con = connect(database)
    rows = con.execute(
        "SELECT report_code, side, kill, drawn FROM spell_hits "
        "JOIN fights USING (report_code, fight_id, side, kill) GROUP BY ALL ORDER BY ALL"
    ).fetchall()
    point, _ = our_point_in(database, 3421, 4)
    choice = read_choice(con, point)
    con.close()
    assert [row for row in rows if row[1] == "others"] == [
        ("theirsA", "others", True, False), ("theirsB", "others", True, False)
    ]
    assert (choice.partition, choice.nearest) == (None, ())


def drawn_two_of_three(store: RawStore, database: Path) -> OurPoint:
    """Our point, once a draw of the board has chosen two of its three guilds' kills. The third,
    `refkillE`, is on the stored pages as they are."""
    point, ours = our_point_in(database, 3421, 4)
    draw_references(
        LabApi().client(), store, database, point, ours, 2,
        reserve=0.0, sleep=lambda _: None, say=lambda _: None, now=lambda: WHEN,
    )
    return point


def chosen(database: Path, point: OurPoint) -> tuple[list[str], list[str]]:
    """The kills our night is read against, and those the views call drawn."""
    con = connect(database)
    try:
        nearest = sorted(kill.report_code for kill in read_choice(con, point).nearest)
        views = con.execute(
            "SELECT DISTINCT report_code FROM spell_hits WHERE drawn ORDER BY report_code"
        ).fetchall()
        return nearest, [str(code) for (code,) in views]
    finally:
        con.close()


def test_a_character_s_kill_a_stored_board_page_names_stays_out_until_a_draw_chooses_it(
    tmp_path: Path,
) -> None:
    store, database = our_night(tmp_path)
    point = drawn_two_of_three(store, database)
    before = chosen(database, point)
    api = LabApi(character=character_answer([ranked_kill("refkillE", 9 * DAY)]))

    outcome = fetch(api, store, database)
    fetched = chosen(database, point)
    load_into(database, store, "others", "refkillE")
    loaded_again = chosen(database, point)
    draw_references(
        LabApi().client(), store, database, point, frozenset({CODE}), 3,
        reserve=0.0, sleep=lambda _: None, say=lambda _: None, now=lambda: LATER,
    )

    assert before == (["refkillA", "refkillD"],) * 2
    assert outcome.kills.fetched == 1
    assert fetched == loaded_again == before
    assert chosen(database, point) == (["refkillA", "refkillD", "refkillE"],) * 2


def test_a_drawn_kill_a_character_is_in_stays_drawn(tmp_path: Path) -> None:
    store, database = our_night(tmp_path)
    point = drawn_two_of_three(store, database)
    before = chosen(database, point)

    outcome = fetch(
        LabApi(character=character_answer([ranked_kill("refkillA", 9 * DAY)])), store, database
    )

    assert outcome.kills.already == 1
    assert chosen(database, point) == before


def test_a_character_s_kill_stopped_partway_is_apart_once_finished(tmp_path: Path) -> None:
    """The first run reaches its ceiling inside the kill, and the second finds it on disk."""
    store, database = our_night(tmp_path)
    point = drawn_two_of_three(store, database)
    before = chosen(database, point)
    answer = character_answer([ranked_kill("refkillE", 9 * DAY, duration=10_000)])

    stopped = fetch(LabApi(spent=0.0, cost=3.0, character=answer), store, database, most=30.0)
    on_disk = store.directory("others", "refkillE", 22).is_dir()
    finished = fetch(LabApi(character=answer), store, database)

    assert (stopped.kills.left, on_disk) == (1, True)
    assert finished.kills.fetched + finished.kills.already == 1
    assert chosen(database, point) == before


def test_the_request_names_the_character_as_its_page_does(tmp_path: Path) -> None:
    store, database = our_night(tmp_path)
    api = LabApi(starts=STARTS, character=character_answer([ranked_kill("theirsA", DAY + 1_000)]))

    fetch(api, store, database)

    assert api.calls[0] == ("CharacterKills", {
        "name": "emberkin", "serverSlug": "kirin-tor", "serverRegion": "eu",
        "encounterId": 3421, "difficulty": 4,
    })


def test_a_kill_logged_twice_is_not_paid_for_again(tmp_path: Path) -> None:
    """The second log of it starts 400 ms after the first, and our own kill, a second after zero,
    is in a third."""
    store, database = our_night(tmp_path)
    first = LabApi(starts=STARTS, character=character_answer([ranked_kill("theirsA", DAY + 1_000)]))
    fetch(first, store, database)
    api = LabApi(starts=STARTS, character=character_answer([
        ranked_kill("secondLog", DAY + 1_400),
        ranked_kill("thirdLog", 1_300),
        ranked_kill("theirsC", 3 * DAY + 1_000),
    ]))

    outcome = fetch(api, store, database)

    assert (outcome.found.elsewhere, outcome.found.ours) == (1, 1)
    assert (outcome.kills.fetched, outcome.kills.already) == (1, 0)
    asked = {str(variables.get("code")) for name, variables in api.calls if name == "Fights"}
    assert asked == {"theirsC"}


def test_what_it_is_about_to_load_is_said_before_any_kill_and_names_nobody(
    tmp_path: Path,
) -> None:
    store, database = our_night(tmp_path)
    ranks = [
        ranked_kill("theirsA", DAY + 1_000), ranked_kill("theirsB", 2 * DAY + 1_000),
        ranked_kill("", 9 * DAY),
    ]
    fetch(LabApi(starts=STARTS, character=character_answer(ranks[:1])), store, database)
    api = LabApi(starts=STARTS, character=character_answer(ranks, counted=5))
    heard: list[tuple[str, int]] = []

    fetch(api, store, database, say=lambda line: heard.append((line, len(api.calls))))

    assert [line for line, asked in heard if asked == 1] == [
        "The Twin Fangs, difficulty 4: 3 kills ranked for this character, whatever the patch.",
        "The ranking counts 5 kills and lists 3.",
        "2 kills to load: 1 already here, 1 to fetch whole.",
        "Fetching it should cost about 8 points, at 6 a minute of fight and 2 a kill.",
    ]
    said = " ".join(line for line, _ in heard).casefold()
    assert all(name.casefold() not in said for name in ("Emberkin", "Kirin", GUILD))


def test_a_character_with_no_kill_ranked_there_is_refused(tmp_path: Path) -> None:
    store, database = our_night(tmp_path)

    with pytest.raises(ValueError, match="no kill of The Twin Fangs at difficulty 4") as refused:
        fetch(LabApi(character=character_answer([])), store, database)

    assert "mberkin" not in str(refused.value)


def test_a_character_s_kills_keep_to_the_ceiling(tmp_path: Path) -> None:
    """At 1 point a request, two kills of a minute are estimated at 8 each."""
    store, database = our_night(tmp_path)
    api = LabApi(spent=0.0, cost=1.0, starts=STARTS, character=character_answer(
        [ranked_kill("theirsA", DAY + 1_000), ranked_kill("theirsB", 2 * DAY + 1_000)]
    ))

    outcome = fetch(api, store, database, most=28.0)

    assert (outcome.kills.fetched, outcome.kills.left) == (1, 1)
    assert store.reports("others") == ("theirsB",)
    assert api.spent <= 28.0

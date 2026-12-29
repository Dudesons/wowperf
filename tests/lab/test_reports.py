# ABOUTME: Behaviour tests for listing a boss's public pulls: which pages are read and when the
# ABOUTME: reading stops, what a night logged twice becomes, and what is never asked for.

import pytest

from tests.lab.zone_reports import BOSS, DAY, NIGHT, ZONE, ReportsApi, pull, report
from wowperf.adapters.wcl.errors import WclError
from wowperf.lab.reports import (
    Boss,
    Listing,
    list_reports,
    listing_json,
    provision_command,
    pull_lines,
    read_boss,
    reading_line,
)

AZHEMOTH = Boss(BOSS, "Azhemoth", ZONE, "The Worldcore (PTR)")


def listed(
    api: ReportsApi,
    *,
    difficulty: int | None = None,
    count: int = 5,
    most: float = 40.0,
    reserve: float = 0.2,
    said: list[str] | None = None,
    sleeps: list[float] | None = None,
) -> Listing:
    return list_reports(
        api.client(), AZHEMOTH, difficulty=difficulty, count=count, most=most, reserve=reserve,
        sleep=(sleeps if sleeps is not None else []).append,
        say=(said if said is not None else []).append,
    )


def codes(listing: Listing) -> list[str]:
    return [one.report_code for one in listing.reports]


def test_the_boss_is_read_with_its_name_and_its_zone() -> None:
    api = ReportsApi([])

    assert read_boss(api.client().execute, BOSS) == AZHEMOTH
    assert api.calls == [("EncounterName", {"encounterId": BOSS})]


def test_an_encounter_warcraft_logs_does_not_know_is_refused() -> None:
    with pytest.raises(WclError, match="no encounter 53540"):
        read_boss(ReportsApi([], boss=False).client().execute, BOSS)


def test_a_boss_with_no_zone_is_refused() -> None:
    api = ReportsApi([], boss={"id": BOSS, "name": "Azhemoth", "zone": None})

    with pytest.raises(WclError, match="names no zone"):
        read_boss(api.client().execute, BOSS)


def test_a_report_s_pulls_are_placed_on_the_clock_and_measured() -> None:
    api = ReportsApi([[
        report("testcodeAAAA", NIGHT, pull(4, 600_000, 312.5, percentage=43.21),
               pull(7, 1_200_000, 401, kill=True, difficulty=3, size=14)),
    ]])

    [night] = listed(api).reports

    assert night.report_code == "testcodeAAAA"
    wipe, kill = night.pulls
    assert (wipe.fight_id, wipe.start_ms, wipe.duration_ms) == (4, NIGHT + 600_000, 312_500)
    assert (wipe.kill, wipe.percentage, wipe.difficulty, wipe.size) == (False, 43.21, 4, 20)
    assert (kill.fight_id, kill.kill, kill.difficulty, kill.size) == (7, True, 3, 14)


def test_a_report_without_a_pull_of_the_boss_is_not_listed() -> None:
    api = ReportsApi([[
        report("testcodeAAAA", NIGHT),
        report("testcodeBBBB", NIGHT - DAY, pull(2, 0, 100)),
        {"code": "testcodeCCCC", "startTime": NIGHT, "fights": None},
    ]])

    listing = listed(api)

    assert codes(listing) == ["testcodeBBBB"]
    assert (listing.pages, listing.seen) == (1, 3)


def test_the_zone_the_boss_and_the_page_are_what_is_asked() -> None:
    api = ReportsApi([[report("testcodeAAAA", NIGHT, pull(2, 0, 100))]])

    listed(api)

    assert api.calls == [
        ("ZoneReports", {"zoneId": ZONE, "encounterId": BOSS, "limit": 20, "page": 1})
    ]


def test_the_newest_report_comes_first() -> None:
    api = ReportsApi([[
        report("testcodeOLDD", NIGHT - 2 * DAY, pull(2, 0, 100)),
        report("testcodeNEWW", NIGHT, pull(2, 0, 100)),
        report("testcodeMIDD", NIGHT - DAY, pull(2, 0, 100)),
    ]])

    assert codes(listed(api)) == ["testcodeNEWW", "testcodeMIDD", "testcodeOLDD"]


def test_pages_are_read_until_enough_reports_hold_the_boss() -> None:
    api = ReportsApi([
        [report("testcodeAAAA", NIGHT, pull(2, 0, 100)), report("testcodeXXXX", NIGHT)],
        [report("testcodeBBBB", NIGHT - DAY, pull(2, 0, 100))],
        [report("testcodeCCCC", NIGHT - 2 * DAY, pull(2, 0, 100))],
    ])

    listing = listed(api, count=2, most=100)

    assert [variables["page"] for _, variables in api.calls] == [1, 2]
    assert codes(listing) == ["testcodeAAAA", "testcodeBBBB"]
    assert (listing.pages, listing.seen, listing.stopped) == (2, 3, "found")


def test_only_the_newest_of_those_found_are_kept() -> None:
    api = ReportsApi([[
        report("testcodeOLDD", NIGHT - 2 * DAY, pull(2, 0, 100)),
        report("testcodeNEWW", NIGHT, pull(2, 0, 100)),
        report("testcodeMIDD", NIGHT - DAY, pull(2, 0, 100)),
    ]])

    assert codes(listed(api, count=2)) == ["testcodeNEWW", "testcodeMIDD"]


def test_a_zone_with_no_more_pages_ends_the_reading() -> None:
    api = ReportsApi([
        [report("testcodeAAAA", NIGHT, pull(2, 0, 100))],
        [report("testcodeXXXX", NIGHT)],
    ])

    listing = listed(api, most=100)

    assert api.operations() == ["ZoneReports", "ZoneReports"]
    assert (codes(listing), listing.stopped) == (["testcodeAAAA"], "no more")


def test_a_page_that_would_pass_the_ceiling_is_not_read() -> None:
    """A page is twenty reports at a point each: 40 points pay for two, and not for a third."""
    api = ReportsApi([
        [report("testcodeAAAA", NIGHT, pull(2, 0, 100))],
        [report("testcodeXXXX", NIGHT)],
        [report("testcodeBBBB", NIGHT, pull(2, 0, 100))],
    ])

    listing = listed(api, most=40)

    assert [variables["page"] for _, variables in api.calls] == [1, 2]
    assert (codes(listing), listing.pages, listing.stopped) == (["testcodeAAAA"], 2, "ceiling")


def test_a_difficulty_asked_for_is_sent_to_the_api() -> None:
    api = ReportsApi([[
        report("testcodeAAAA", NIGHT, pull(2, 0, 100, difficulty=4)),
        report("testcodeBBBB", NIGHT - DAY, pull(3, 0, 100, difficulty=5)),
    ]])

    listing = listed(api, difficulty=5)

    assert api.calls == [(
        "ZoneReports",
        {"zoneId": ZONE, "encounterId": BOSS, "difficulty": 5, "limit": 20, "page": 1},
    )]
    assert "difficulty: $difficulty" in api.queries[0]
    assert codes(listing) == ["testcodeBBBB"]


def test_no_difficulty_is_named_in_the_request_when_none_is_asked_for() -> None:
    api = ReportsApi([[report("testcodeAAAA", NIGHT, pull(2, 0, 100))]])

    listed(api)

    assert "$difficulty" not in api.queries[0]


def test_a_night_logged_twice_is_listed_once_under_the_first_code_read() -> None:
    """Two loggers start their reports at different moments, and their clocks differ by a
    fraction of a second: the pulls start at the same seconds and last the same."""
    pulls = [(600_000, 312.5), (1_200_000, 95.0), (1_500_000, 401.2)]
    api = ReportsApi([[
        report("testcodeAAAA", NIGHT, *(
            pull(number, start, seconds) for number, (start, seconds) in enumerate(pulls, 3)
        )),
        report("testcodeOTHR", NIGHT - DAY, pull(1, 0, 50)),
        report("testcodeTWIN", NIGHT + 90_000, *(
            pull(number, start - 90_000 + 400, seconds - 0.3)
            for number, (start, seconds) in enumerate(pulls, 1)
        )),
    ]])

    listing = listed(api)

    assert codes(listing) == ["testcodeAAAA", "testcodeOTHR"]
    assert listing.twice == 1


def test_two_loggers_whose_clocks_differ_by_seconds_logged_one_night() -> None:
    """The first live listing, 2026-12-29: one night under two codes, every pull 9.7 s later
    by one logger's clock than by the other's, and as long to 50 ms."""
    api = ReportsApi([[
        report("testcodeAAAA", NIGHT, pull(1, 78_221, 201.616), pull(2, 413_091, 380.915),
               pull(3, 894_890, 393.792, kill=True)),
        report("testcodeTWIN", NIGHT - 1_218_879, pull(3, 1_287_431, 201.576),
               pull(4, 1_622_271, 380.905), pull(5, 2_104_125, 393.742, kill=True)),
    ]])

    listing = listed(api)

    assert codes(listing) == ["testcodeAAAA"]
    assert listing.twice == 1


def test_two_nights_that_only_resemble_each_other_are_both_listed() -> None:
    api = ReportsApi([[
        report("testcodeAAAA", NIGHT, pull(3, 600_000, 312.5), pull(4, 1_200_000, 95.0)),
        report("testcodeLONG", NIGHT, pull(3, 600_000, 312.5), pull(4, 1_200_000, 99.0)),
        report("testcodeMORE", NIGHT, pull(3, 600_000, 312.5), pull(4, 1_200_000, 95.0),
               pull(5, 1_500_000, 80.0)),
        report("testcodeLATE", NIGHT + 300_000, pull(3, 600_000, 312.5), pull(4, 1_200_000, 95.0)),
        report("testcodeGAPS", NIGHT, pull(3, 605_000, 312.5), pull(4, 1_200_000, 95.0)),
    ]])

    listing = listed(api)

    assert len(listing.reports) == 5
    assert listing.twice == 0


def test_a_night_logged_twice_does_not_count_twice_towards_those_asked_for() -> None:
    api = ReportsApi([
        [report("testcodeAAAA", NIGHT, pull(3, 600_000, 312.5)),
         report("testcodeTWIN", NIGHT, pull(1, 600_000, 312.5))],
        [report("testcodeBBBB", NIGHT - DAY, pull(2, 0, 100))],
    ])

    listing = listed(api, count=2, most=100)

    assert codes(listing) == ["testcodeAAAA", "testcodeBBBB"]


@pytest.mark.parametrize("word", ["guild", "owner", "server", "player", "name", "title", "zone {"])
def test_the_list_asks_for_nothing_that_names_a_guild_an_owner_or_a_player(word: str) -> None:
    api = ReportsApi([[report("testcodeAAAA", NIGHT, pull(2, 0, 100))]])

    listed(api, difficulty=4)

    assert word not in api.queries[0].lower()


def test_at_the_reserve_a_page_waits_for_the_reset_first() -> None:
    api = ReportsApi([[report("testcodeAAAA", NIGHT, pull(2, 0, 100))]], spent=3000.0)
    client = api.client()
    client.rate_limit()
    said: list[str] = []
    sleeps: list[float] = []

    list_reports(
        client, AZHEMOTH, difficulty=None, count=5, most=40, reserve=0.2,
        sleep=sleeps.append, say=said.append,
    )

    assert len(sleeps) == 1
    assert "reserve reached" in said[0]


def test_a_list_warcraft_logs_does_not_give_is_refused() -> None:
    class NoList(ReportsApi):
        def _answer(self, name: str, variables: dict[str, object]) -> dict[str, object]:
            return {"reportData": {"reports": None}}

    with pytest.raises(WclError, match="no list of the reports of zone 60"):
        listed(NoList([]))


NIGHTS = [[
    report("testcodeOLDD", NIGHT - DAY, pull(12, 3_600_000, 95, percentage=7.5, size=14)),
    report("testcodeNEWW", NIGHT, pull(4, 600_000, 312.5, percentage=43.21),
           pull(7, 1_200_000, 401, kill=True)),
    report("testcodeNONE", NIGHT),
]]


def test_each_pull_is_one_line_in_columns() -> None:
    assert pull_lines(listed(ReportsApi(NIGHTS))) == [
        "testcodeNEWW  fight  4  2026-12-28  difficulty 4  size 20  43.2% left  5:12",
        "testcodeNEWW  fight  7  2026-12-28  difficulty 4  size 20  kill        6:41",
        "testcodeOLDD  fight 12  2026-12-27  difficulty 4  size 14  7.5% left   1:35",
    ]


def test_a_pull_s_day_is_its_own_by_the_clock_of_greenwich() -> None:
    """A report started at 20:00 holds a pull five hours in: the day after."""
    api = ReportsApi([[report("testcodeAAAA", NIGHT, pull(9, 5 * 3_600_000, 60))]])

    [line] = pull_lines(listed(api))

    assert "2026-12-29" in line


def test_a_wipe_the_log_gives_no_share_of_is_said_as_one() -> None:
    row = report("testcodeAAAA", NIGHT, {**pull(9, 0, 60), "fightPercentage": None})

    [line] = pull_lines(listed(ReportsApi([[row]])))

    assert "  wipe  " in line


def test_the_command_reads_the_first_kill_listed_as_another_guild_s() -> None:
    assert provision_command(listed(ReportsApi(NIGHTS))) == (
        "wowperf lab provision testcodeNEWW --fight 7 --others"
    )


def test_there_is_no_command_where_no_kill_is_listed() -> None:
    api = ReportsApi([[report("testcodeAAAA", NIGHT, pull(9, 0, 60))]])

    assert provision_command(listed(api)) is None


def test_the_reading_is_summed_up_with_why_it_stopped() -> None:
    twin = report("testcodeTWIN", NIGHT - DAY, pull(1, 3_600_000, 95, percentage=7.5, size=14))

    assert reading_line(listed(ReportsApi([[*NIGHTS[0], twin]])), 40) == (
        "1 page read: 4 reports, 2 with a pull of the boss, 1 more a night already listed "
        "under another code. The zone has no more."
    )
    assert reading_line(listed(ReportsApi([*NIGHTS, *NIGHTS]), count=2), 40) == (
        "1 page read: 3 reports, 2 with a pull of the boss."
    )
    assert reading_line(listed(ReportsApi([*NIGHTS, *NIGHTS, *NIGHTS]), most=45), 45) == (
        "2 pages read: 6 reports, 2 with a pull of the boss, 2 more a night already listed "
        "under another code. The next page would pass --max-points 45; the zone has more."
    )


def test_the_listing_as_json_names_the_boss_the_zone_and_each_pull() -> None:
    assert listing_json(listed(ReportsApi(NIGHTS), count=1)) == {
        "boss": {"id": BOSS, "name": "Azhemoth"},
        "zone": {"id": ZONE, "name": "The Worldcore (PTR)"},
        "reports": [{
            "code": "testcodeNEWW",
            "start": "2026-12-28T20:00:00+00:00",
            "pulls": [
                {"fight": 4, "start": "2026-12-28T20:10:00+00:00", "seconds": 312.5,
                 "difficulty": 4, "size": 20, "kill": False, "percentage": 43.21},
                {"fight": 7, "start": "2026-12-28T20:20:00+00:00", "seconds": 401.0,
                 "difficulty": 4, "size": 20, "kill": True, "percentage": 0.01},
            ],
        }],
        "pages": 1,
        "seen": 3,
        "holding": 2,
        "logged_twice": 0,
        "stopped": "found",
        "command": "wowperf lab provision testcodeNEWW --fight 7 --others",
    }

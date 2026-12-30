# ABOUTME: Behaviour tests for following a report while it is being logged, over a night that grows.
# ABOUTME: Each pull is read once it is over, and what the loop meets on the way does not stop it.

from collections.abc import Callable
from pathlib import Path
from typing import Any

import duckdb
import httpx
import pytest

from tests.lab.fixture import CODE, LabApi
from tests.lab.growing_night import Clock, GrowingNight, Shown
from tests.lab.page_rules import assert_self_contained
from wowperf.adapters.wcl.auth import TokenProvider
from wowperf.adapters.wcl.client import WclClient
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.ingest import IngestError
from wowperf.lab.follow import LOOK, PAUSE, QUIET, TRIES, ctrl_c, follow_report
from wowperf.lab.night import write_night_page
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import LoadSummary, connect, load_into, pull_tables, windows_held
from wowperf.storage.opening import SchemaOutdated, StoreError

ULATEK = 3492
TWIN_FANGS = 3421

FIRST = {30: (1_000, 200_000, False)}
SECOND = {**FIRST, 31: (300_000, 500_000, False)}
THIRD = {**SECOND, 32: (600_000, 700_000, False)}


class Lab:
    """A data directory, what the loop said and loaded, and the pages it wrote."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.database = root / "lab.duckdb"
        self.store = RawStore(root / "raw")
        self.out = root / "out"
        self.said: list[str] = []
        self.loaded: list[int] = []

    def follow(self, api: LabApi, clock: Clock | None = None, **options: Any) -> Clock:
        """Follow `api` for as long as it changes, and the first look that finds it as it was."""
        moves = clock or Clock()
        settings: dict[str, Any] = {"quiet": LOOK, "say": self.said.append, **options}
        follow_report(
            moves.client(api), self.store, self.database, CODE, self.out, sleep=moves.sleep,
            clock=moves.read, on_load=self.keep, **settings,
        )
        return moves

    def keep(self, summary: LoadSummary) -> None:
        self.loaded.extend(summary.loaded)

    def page(self, boss: int = ULATEK) -> str:
        return (self.out / f"{CODE}-{boss}.html").read_text(encoding="utf-8")

    def rows(self) -> dict[str, list[tuple[Any, ...]]]:
        """Every row of every table a pull fills."""
        con = connect(self.database)
        try:
            return {
                table: sorted(con.execute(f"SELECT * FROM {table}").fetchall(), key=repr)
                for table in pull_tables()
            }
        finally:
            con.close()


@pytest.fixture
def lab(tmp_path: Path) -> Lab:
    return Lab(tmp_path / "followed")


def read_at_once(root: Path, night: Shown) -> Lab:
    """The same night, fetched, loaded and drawn by the three commands once it is over."""
    done = Lab(root)
    provision_report(
        GrowingNight(night).client(), done.store, CODE, sleep=lambda _: None
    )
    load_into(done.database, done.store, "ours", CODE)
    write_night_page(done.database, CODE, None, done.out)
    return done


def fetched(api: LabApi, fight_id: int, operation: str = "Casts") -> int:
    return api.operations_of(fight_id).count(operation)


def test_a_night_is_read_pull_by_pull_as_it_is_logged(lab: Lab, tmp_path: Path) -> None:
    """No pull yet, one being fought, over, a second, a third seen once it is over."""
    api = GrowingNight(
        {},
        {30: (1_000, 90_000, True)},
        {30: (1_000, 150_000, True)},
        FIRST,
        FIRST,
        {**FIRST, 31: (300_000, 350_000, True)},
        SECOND,
        THIRD,
    )

    clock = lab.follow(api, quiet=3 * LOOK)

    assert lab.loaded == [30, 31, 32]
    assert [fetched(api, fight) for fight in (30, 31, 32)] == [1, 1, 1]
    assert set(clock.waits) == {LOOK}
    whole = read_at_once(tmp_path / "whole", THIRD)
    assert lab.rows() == whole.rows()
    assert lab.page() == whole.page()


def test_the_page_is_drawn_after_each_pull_and_is_ordinary_once_the_night_is_over(
    lab: Lab,
) -> None:
    drawn: list[str] = []
    clock = Clock(lambda: drawn.append(lab.page()), lambda: drawn.append(lab.page()))

    lab.follow(GrowingNight(FIRST, SECOND), clock)

    assert ["<b>Pull 1</b>" in drawn[0], "<b>Pull 2</b>" in drawn[1]] == [True, True]
    for html in drawn:
        assert_self_contained(html, followed=True)
    assert_self_contained(lab.page())


def test_a_pull_being_fought_costs_nothing_but_the_looks(lab: Lab) -> None:
    api = GrowingNight(*({30: (1_000, end, True)} for end in range(10_000, 60_000, 10_000)))

    lab.follow(api)

    assert set(api.operations()) == {"LiveFights"}
    assert not lab.out.exists()


def test_a_report_with_no_boss_pull_is_waited_on_and_said_once(lab: Lab) -> None:
    lab.follow(GrowingNight({}), quiet=10 * LOOK)

    assert [line for line in lab.said if "No boss pull" in line] == [
        "No boss pull in the report yet; looking every 15 s."
    ]
    assert not lab.database.exists()


def test_a_night_joined_late_is_read_oldest_first_and_says_how_far_it_is(lab: Lab) -> None:
    lab.follow(GrowingNight(THIRD))

    assert lab.loaded == [30, 31, 32]
    assert [line for line in lab.said if line.startswith("Reading")] == [
        "Reading fight 30, 1 of 3.", "Reading fight 31, 2 of 3.", "Reading fight 32, 3 of 3."
    ]


def test_a_night_taken_up_again_reads_nothing_twice_and_draws_its_page(lab: Lab) -> None:
    lab.follow(GrowingNight(SECOND))
    lab.loaded.clear()
    drawn: list[str] = []
    api = GrowingNight(SECOND)

    lab.follow(api, Clock(lambda: drawn.append(lab.page())))

    assert (lab.loaded, set(api.operations())) == ([], {"LiveFights"})
    assert 'id="dernier-pull"' in drawn[0]


def test_a_pull_whose_end_moves_after_it_was_read_is_read_whole_again(
    lab: Lab, tmp_path: Path
) -> None:
    """The list said too soon that it was over: its end moves twice, then stands still."""
    early, later, last = (
        {30: (1_000, end, False)} for end in (90_000, 150_000, 200_000)
    )
    api = GrowingNight(early, later, last, last)

    lab.follow(api)

    assert lab.loaded == [30, 30]
    assert fetched(api, 30, "AuraTable") == 4
    assert "Fight 30 was fetched before it ended; fetching it whole again." in lab.said
    assert lab.rows() == read_at_once(tmp_path / "whole", last).rows()


def test_one_boss_alone_is_followed_when_it_is_named(lab: Lab) -> None:
    night = {22: (1_000, 200_000, False), 30: (300_000, 500_000, False)}

    lab.follow(GrowingNight(night), boss=TWIN_FANGS)

    assert lab.loaded == [22]
    assert [path.name for path in lab.out.glob("*.html")] == [f"{CODE}-{TWIN_FANGS}.html"]


def test_the_page_drawn_is_the_last_pull_s_boss_and_every_boss_has_its_own_at_the_end(
    lab: Lab,
) -> None:
    night = {22: (1_000, 200_000, False), 30: (300_000, 500_000, False)}
    drawn: list[list[str]] = []
    clock = Clock(lambda: drawn.append(sorted(path.name for path in lab.out.glob("*.html"))))

    lab.follow(GrowingNight(night), clock)

    assert drawn == [[f"{CODE}-{ULATEK}.html"]]
    for boss in (TWIN_FANGS, ULATEK):
        assert_self_contained(lab.page(boss))


@pytest.mark.parametrize("looks", [1, 5])
def test_an_hour_without_change_ends_it(lab: Lab, looks: int) -> None:
    api = GrowingNight(*({30: (1_000, 10_000 * (n + 1), True)} for n in range(looks)))

    clock = lab.follow(api, quiet=QUIET)

    assert clock.read() == LOOK * (looks - 1) + QUIET
    assert lab.said[-2:] == [
        "The report has not changed for 60 min: the night is over.",
        "Fight 30 was still in progress at the last look: "
        f"`wowperf lab provision {CODE} --fight 30` reads it once it is over.",
    ]


def test_ctrl_c_leaves_the_ordinary_page_behind(lab: Lab) -> None:
    def interrupt() -> None:
        raise KeyboardInterrupt

    lab.follow(GrowingNight(FIRST), Clock(None, interrupt), quiet=QUIET)

    assert_self_contained(lab.page())
    assert "Stopping" in "\n".join(lab.said)


def test_a_ctrl_c_that_reaches_the_database_in_a_query_is_one_too() -> None:
    """DuckDB says it with an error of its own, seen on 2026-12-25."""
    with pytest.raises(KeyboardInterrupt), ctrl_c():
        raise RuntimeError("Query interrupted")
    with pytest.raises(RuntimeError, match="another"), ctrl_c():
        raise RuntimeError("another error")
    with pytest.raises(WclError), ctrl_c():
        raise WclError("the answer was interrupted")


def test_a_ctrl_c_that_falls_on_the_commit_of_a_load_is_one_too() -> None:
    """The load then fails on having nothing left to roll back, seen on 2026-12-25."""
    con = duckdb.connect()
    with pytest.raises(KeyboardInterrupt), ctrl_c():
        try:
            try:
                raise RuntimeError("Query interrupted")
            finally:
                con.execute("ROLLBACK")
        except duckdb.Error as error:
            raise StoreError("the load failed") from error


def test_a_look_that_fails_is_made_again_a_minute_later(lab: Lab) -> None:
    """Two outages past the client's own two retries, on the second look of the night."""
    api = GrowingNight(FIRST, SECOND)

    def outage() -> None:
        api.outages[("LiveFights", 0)] = 6

    clock = lab.follow(api, Clock(outage), quiet=10 * PAUSE)

    assert lab.loaded == [30, 31]
    assert clock.waits[:4] == [LOOK, PAUSE, PAUSE, LOOK]
    failures = [line for line in lab.said if "520" in line]
    assert len(failures) == 2
    assert all(line.endswith("looking again in 60 s.") for line in failures)
    assert all("\n" not in line for line in failures)


def test_an_outage_as_it_starts_is_waited_out_too(lab: Lab) -> None:
    api = GrowingNight(FIRST, outages={("LiveFights", 0): 3})

    clock = lab.follow(api, quiet=10 * PAUSE)

    assert clock.waits[:2] == [PAUSE, LOOK]
    assert lab.loaded == [30]


def test_an_outage_that_lasts_an_hour_ends_it_like_an_hour_without_change(lab: Lab) -> None:
    api = GrowingNight(FIRST)

    def outage() -> None:
        api.outages[("LiveFights", 0)] = 10_000

    lab.follow(api, Clock(outage), quiet=QUIET)

    assert_self_contained(lab.page())


@pytest.mark.parametrize("answer", ["Fights", "Abilities", "Actors"])
def test_a_report_s_answer_that_fails_is_waited_out_and_is_no_fault_of_the_pull(
    lab: Lab, answer: str
) -> None:
    """Each round meets three outages, more rounds than a pull may fail."""
    rounds = TRIES + 1
    api = GrowingNight(FIRST, outages={(answer, 0): 3 * rounds})

    clock = lab.follow(api, quiet=10 * PAUSE)

    assert clock.waits[: rounds + 1] == [PAUSE] * rounds + [LOOK]
    failures = [line for line in lab.said if "520" in line]
    assert len(failures) == rounds
    assert all(line.endswith("looking again in 60 s.") for line in failures)
    assert lab.loaded == [30]


def test_a_report_hidden_during_the_night_is_looked_at_again(lab: Lab) -> None:
    api = GrowingNight(FIRST, FIRST, SECOND)

    def hide() -> None:
        api.private = True

    def show() -> None:
        api.private = False

    lab.follow(api, Clock(hide, show), quiet=10 * PAUSE)

    assert lab.loaded == [30, 31]
    [refusal] = [line for line in lab.said if "not accessible" in line]
    assert refusal.endswith("looking again in 60 s.")


class NotJson(GrowingNight):
    """A report whose next look, once `broken`, is answered by a page that is not JSON."""

    broken = False

    def handler(self, request: httpx.Request) -> httpx.Response:
        if self.broken and b"LiveFights" in request.content:
            self.broken = False
            return httpx.Response(200, text="<html>maintenance</html>")
        return super().handler(request)


def test_an_answer_that_is_not_json_is_waited_out(lab: Lab) -> None:
    api = NotJson(FIRST, SECOND)

    def spoil() -> None:
        api.broken = True

    clock = lab.follow(api, Clock(spoil), quiet=10 * PAUSE)

    assert lab.loaded == [30, 31]
    assert clock.waits[:3] == [LOOK, PAUSE, LOOK]
    [failure] = [line for line in lab.said if "not JSON" in line]
    assert failure.endswith("looking again in 60 s.")


def test_a_private_report_stops_it_at_once(lab: Lab) -> None:
    clock = Clock()

    with pytest.raises(IngestError, match="not accessible"):
        lab.follow(LabApi(private=True), clock)

    assert (clock.waits, lab.database.exists()) == ([], False)


def test_refused_credentials_stop_it_at_once(lab: Lab) -> None:
    http = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(401)))
    client = WclClient(TokenProvider("id", "secret", http), http)
    clock = Clock()

    with pytest.raises(httpx.HTTPStatusError, match="401"):
        follow_report(
            client, lab.store, lab.database, CODE, lab.out, sleep=clock.sleep, clock=clock.read
        )


def test_a_pull_that_cannot_be_read_three_times_is_left_out_and_the_others_are_read(
    lab: Lab,
) -> None:
    """Each try meets three outages, which outlast the client's own two retries."""
    api = GrowingNight(THIRD, outages={("AuraTable", 31): 3 * TRIES})

    clock = lab.follow(api, quiet=10 * PAUSE)

    assert lab.loaded == [30, 32]
    # One that failed holds up no other: the third is read before it is tried again.
    assert [line.split()[2] for line in lab.said if line.startswith("Reading")] == [
        "30,", "31,", "32,", "31,", "31,"
    ]
    assert clock.waits.count(PAUSE) == TRIES
    assert [line for line in lab.said if "left out" in line] == [
        "Fight 31 could not be read 3 times: left out. "
        f"`wowperf lab provision {CODE} --fight 31` tries it again."
    ]
    assert set(windows_held(lab.database, CODE)) == {30, 32}
    assert_self_contained(lab.page())


def test_an_answer_that_comes_back_malformed_is_asked_for_again(lab: Lab) -> None:
    api = GrowingNight(FIRST, malformed={("Casts", 30): 1})

    clock = lab.follow(api, quiet=10 * PAUSE)

    assert lab.loaded == [30]
    assert clock.waits[:2] == [PAUSE, LOOK]
    assert len([line for line in lab.said if "Fight 30 could not be read:" in line]) == 1


def test_a_pull_the_loader_refuses_is_one_that_cannot_be_read(lab: Lab) -> None:
    """A malformed aura table is kept on disk, so that every try finds it there."""
    api = GrowingNight(FIRST, malformed={("AuraTable", 30): 1})

    clock = lab.follow(api, quiet=10 * PAUSE)

    assert lab.loaded == []
    assert clock.waits.count(PAUSE) == TRIES
    assert len([line for line in lab.said if "left out" in line]) == 1
    assert not lab.out.exists()


def test_a_pull_whose_second_load_is_refused_is_no_longer_held(lab: Lab) -> None:
    """The refused load has deleted the pull's rows: the window it was first read over is read
    again as soon as the list gives it."""
    early, later = ({30: (1_000, end, False)} for end in (90_000, 200_000))
    api = GrowingNight(early, later, later, early)
    held: list[set[int]] = []

    def spoil() -> None:
        api.malformed[("AuraTable", 30)] = 1

    clock = Clock(spoil, None, lambda: held.append(set(windows_held(lab.database, CODE))))

    lab.follow(api, clock, quiet=10 * PAUSE)

    assert held == [set()]
    assert lab.loaded == [30, 30]
    assert windows_held(lab.database, CODE) == {30: (1_000, 90_000)}


def test_a_spent_budget_is_waited_out_and_is_no_fault_of_the_pull(lab: Lab) -> None:
    """Refused past the client's waits and the provisioner's, over and over: more times than
    a pull may fail."""
    api = GrowingNight(FIRST, refusals={("AuraTable", 30): 6 * (TRIES + 1)})

    lab.follow(api, quiet=10 * PAUSE)

    assert lab.loaded == [30]
    assert not [line for line in lab.said if "left out" in line]


def test_the_reserve_is_kept_by_the_looks_too(lab: Lab) -> None:
    clock = lab.follow(GrowingNight({}, spent=3_000.0))

    # The first look read that the reset is 600 s away; the second waits for what is left of it.
    assert clock.waits == [LOOK, 590.0]
    assert any("reserve reached" in line for line in lab.said)


def test_the_reserve_asked_for_is_kept_by_the_reading_of_a_pull(lab: Lab) -> None:
    """The look finds more points spent than the reserve asked for leaves, and fewer than the
    ordinary one does."""
    clock = lab.follow(GrowingNight(FIRST, spent=2_000.0), reserve=0.5)

    assert clock.waits[0] == 605.0
    reading = lab.said.index("Reading fight 30, 1 of 1.")
    assert "the 50% reserve reached" in lab.said[reading + 1]


class OutOfStep(GrowingNight):
    """A report whose short fight list ends each pull a second later than its whole one."""

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        payload = super()._answer(name, variables)
        if name == "LiveFights":
            for fight in payload["reportData"]["report"]["fights"]:
                fight["endTime"] += 1_000
        return payload


def test_two_fight_lists_that_disagree_do_not_have_a_pull_read_for_ever(lab: Lab) -> None:
    clock = lab.follow(OutOfStep(FIRST), quiet=10 * LOOK)

    assert lab.loaded == [30] * TRIES
    assert clock.waits[:TRIES] == [PAUSE] * TRIES
    again = (
        "Fight 30 was read over another window than the live list gives, so it may be short; "
        "reading it again."
    )
    assert [line for line in lab.said if "short" in line] == [
        again,
        again,
        f"Fight 30 is still short after 3 readings: `wowperf lab provision {CODE} --fight 30` "
        "reads it again.",
    ]


def test_a_pull_left_short_holds_up_no_other_of_its_round(lab: Lab) -> None:
    lab.follow(OutOfStep(SECOND), quiet=10 * LOOK)

    assert lab.loaded == [30, 31] * TRIES


class Behind(GrowingNight):
    """A report whose whole fight list shows what the short one showed `lag` seconds ago."""

    def __init__(self, clock: Clock, *looks: Shown, lag: float) -> None:
        super().__init__(*looks)
        self.clock = clock
        self.lag = lag
        self.times: list[float] = []

    def _rows(self, variables: dict[str, Any]) -> list[dict[str, Any]]:
        real = self.looked
        if self.lag:
            then = self.clock.read() - self.lag
            self.looked = max(1, sum(1 for at in self.times if at <= then))
        try:
            return super()._rows(variables)
        finally:
            self.looked = real

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        if name != "LiveFights":
            return super()._answer(name, variables)
        self.times.append(self.clock.read())
        lag, self.lag = self.lag, 0
        try:
            return super()._answer(name, variables)
        finally:
            self.lag = lag


EARLY, LATER = ({30: (1_000, end, False)} for end in (90_000, 200_000))


def test_a_whole_fight_list_that_catches_up_has_the_pull_read_to_its_end(lab: Lab) -> None:
    clock = Clock()
    api = Behind(clock, EARLY, EARLY, LATER, lag=4 * LOOK)

    lab.follow(api, clock, quiet=20 * PAUSE)

    assert windows_held(lab.database, CODE) == {30: (1_000, 200_000)}


def test_a_whole_fight_list_that_never_catches_up_is_said_after_three_readings(
    lab: Lab,
) -> None:
    clock = Clock()
    api = Behind(clock, EARLY, EARLY, LATER, lag=100_000)

    lab.follow(api, clock, quiet=20 * PAUSE)

    assert lab.loaded == [30] * (1 + TRIES)
    assert windows_held(lab.database, CODE) == {30: (1_000, 90_000)}
    [last] = [line for line in lab.said if "still short" in line]
    assert f"`wowperf lab provision {CODE} --fight 30`" in last


class Refused(GrowingNight):
    """A report whose pull 30 places a hit where no column of the database can hold it."""

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        payload = super()._answer(name, variables)
        if name == "DamageTakenPositions" and variables.get("fightId") == 30:
            for row in payload["reportData"]["report"]["events"]["data"]:
                row["x"] = 3_000_000_000
        return payload


def test_a_pull_the_database_refuses_is_left_out_after_three_tries(lab: Lab) -> None:
    lab.follow(Refused(SECOND), quiet=10 * PAUSE)

    assert lab.loaded == [31]
    assert len([line for line in lab.said if "Fight 30 could not be read:" in line]) == TRIES
    assert [line for line in lab.said if "left out" in line] == [
        "Fight 30 could not be read 3 times: left out. "
        f"`wowperf lab provision {CODE} --fight 30` tries it again."
    ]
    assert_self_contained(lab.page())


class Odd(GrowingNight):
    """A report that answers one operation on pull 30, once that pull has reached its end, in a
    shape nothing foresees."""

    def __init__(self, *looks: Shown, operation: str, odd: dict[str, Any]) -> None:
        super().__init__(*looks)
        self.operation = operation
        self.odd = odd

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        payload = super()._answer(name, variables)
        asked = (name, variables.get("fightId"))
        if asked == (self.operation, 30) and self.shown[30] == LATER[30]:
            payload["reportData"]["report"].update(self.odd)
        return payload


RANKED = {"fightID": 30, "difficulty": 4, "size": 20, "kill": True}
UNDATED = {"type": "cast", "sourceID": 11, "targetID": -1, "abilityGameID": 900}
NAMELESS_AURA: dict[str, Any] = {"onSelf": {"data": {"auras": [{}]}}}


@pytest.mark.parametrize(
    ("operation", "odd", "why"),
    [
        ("ReportRankings", {"rankings": {"data": [RANKED]}}, "KeyError: 'partition'"),
        (
            "ReportRankings",
            {"rankings": {"data": [{**RANKED, "partition": None}]}},
            "TypeError: int() argument must be",
        ),
        ("Talents", {"fights": [None]}, "AttributeError: 'NoneType' object has no"),
        (
            "Casts",
            {"events": {"data": [UNDATED], "nextPageTimestamp": None}},
            "KeyError: 'timestamp'",
        ),
        ("AuraTable", NAMELESS_AURA, "KeyError: 'guid'"),
    ],
    ids=["no partition", "a null partition", "a null fight", "an undated cast", "at the load"],
)
def test_a_pull_whose_answer_nothing_foresaw_is_left_out_at_every_start(
    lab: Lab, operation: str, odd: dict[str, Any], why: str
) -> None:
    """The answer is on disk from the first try, so the command started again finds it there."""
    for _ in range(2):
        lab.said.clear()

        lab.follow(Odd(THIRD, operation=operation, odd=odd), quiet=10 * PAUSE)

        refusals = [line for line in lab.said if line.startswith("Fight 30 could not be read")]
        assert len(refusals) == TRIES + 1
        for line in refusals[:TRIES]:
            assert line.startswith(f"Fight 30 could not be read: {why}")
        assert f"`wowperf lab provision {CODE} --fight 30`" in refusals[TRIES]
        assert set(windows_held(lab.database, CODE)) == {31, 32}
        assert "<b>Pull 2</b>" in lab.page()
        assert_self_contained(lab.page())

    assert lab.loaded == [31, 32]


def test_a_load_that_nothing_foresaw_keeps_what_the_database_held_of_the_pull(lab: Lab) -> None:
    """Its rows are put back, so the pull is not read again once the list gives that window."""
    api = Odd(EARLY, LATER, LATER, EARLY, operation="AuraTable", odd=NAMELESS_AURA)

    lab.follow(api, quiet=10 * PAUSE)

    assert len([line for line in lab.said if "KeyError: 'guid'" in line]) == 1
    assert lab.loaded == [30]
    assert windows_held(lab.database, CODE) == {30: (1_000, 90_000)}


def test_a_pull_the_disk_refuses_is_fetched_three_times_and_no_more(lab: Lab) -> None:
    """A file stands where the raw store makes the pull's directory."""
    where = lab.store.directory("ours", CODE, 30)
    where.parent.mkdir(parents=True)
    where.write_text("in the way", "utf-8")
    api = GrowingNight(SECOND)

    lab.follow(api, quiet=10 * PAUSE)

    assert lab.loaded == [31]
    assert fetched(api, 30) == TRIES
    assert len([line for line in lab.said if "left out" in line]) == 1


def test_a_database_open_elsewhere_at_a_load_costs_the_pull_no_try(lab: Lab) -> None:
    lab.root.mkdir()
    connect(lab.database).close()
    others: list[duckdb.DuckDBPyConnection] = []

    def hold() -> None:
        others.append(duckdb.connect(str(lab.database), read_only=True))

    clock = Clock(hold, None, None, None, None, lambda: others[0].close())

    lab.follow(GrowingNight({}, FIRST), clock, quiet=20 * PAUSE)

    assert len([line for line in lab.said if "could not be opened" in line]) > TRIES
    assert lab.loaded == [30]




def test_a_wait_for_the_reset_between_two_pulls_is_no_quiet_of_the_report(lab: Lab) -> None:
    """The reserve is waited for before each pull, longer in all than the quiet that ends the
    night, and nothing was looked at meanwhile: the third pull began during it."""
    api = GrowingNight(SECOND, THIRD, spent=3_000.0)

    clock = lab.follow(api, quiet=600.0)

    assert clock.waits.count(605.0) >= 2
    assert lab.loaded == [30, 31, 32]


class Spends(GrowingNight):
    """A report whose pull 30 takes the hour's points down to the reserve."""

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        if variables.get("fightId") == 30:
            self.spent = 3_000.0
        return super()._answer(name, variables)


def test_a_night_joined_late_shows_what_it_read_before_it_waits_for_the_reset(lab: Lab) -> None:
    api = Spends(THIRD)
    drawn: list[str] = []

    def reset() -> None:
        drawn.append(lab.page())
        api.spent = 100.0

    clock = lab.follow(api, Clock(reset))

    assert clock.waits[0] == 605.0
    assert ["<b>Pull 1</b>" in drawn[0], "<b>Pull 2</b>" in drawn[0]] == [True, False]
    assert_self_contained(drawn[0], followed=True)
    assert lab.loaded == [30, 31, 32]


def hold_as_31_is_read(lab: Lab) -> tuple[Callable[[str], None], Callable[[], None]]:
    """Another program opens the database as the reading of pull 31 begins, and lets it go."""
    others: list[duckdb.DuckDBPyConnection] = []

    def say(line: str) -> None:
        lab.said.append(line)
        if line.startswith("Reading fight 31") and not others:
            others.append(duckdb.connect(str(lab.database), read_only=True))

    return say, lambda: others[0].close()


def test_a_database_open_elsewhere_before_a_wait_costs_the_pull_being_read_no_try(
    lab: Lab,
) -> None:
    api = Spends(THIRD)
    say, let_go = hold_as_31_is_read(lab)

    def reset() -> None:
        let_go()
        api.spent = 100.0

    clock = lab.follow(api, Clock(reset), say=say)

    assert clock.waits[:2] == [605.0, LOOK]
    [failure] = [line for line in lab.said if "could not be opened" in line]
    assert failure.endswith("the page is tried again after the wait.")
    assert len([line for line in lab.said if line.startswith("Reading fight 31")]) == 1
    assert lab.loaded == [30, 31, 32]
    assert "<b>Pull 3</b>" in lab.page()


def test_a_page_that_fails_as_nothing_foresaw_before_a_wait_ends_the_night_after_the_round(
    lab: Lab,
) -> None:
    nest_a_note(lab, ULATEK)

    with pytest.raises(RecursionError):
        lab.follow(Spends(THIRD))

    assert lab.loaded == [30, 31, 32]
    assert not [line for line in lab.said if "could not be read" in line]


def test_a_refusal_that_reaches_the_loop_shows_what_was_read_before_its_wait(lab: Lab) -> None:
    """Pull 31 is refused past the provisioner's own wait, at which the page failed."""
    api = GrowingNight(SECOND, refusals={("AuraTable", 31): 6})
    say, let_go = hold_as_31_is_read(lab)
    drawn: list[bool] = []

    def look() -> None:
        drawn.append((lab.out / f"{CODE}-{ULATEK}.html").exists())

    lab.follow(api, Clock(let_go, look), quiet=10 * PAUSE, say=say)

    assert len([line for line in lab.said if "Refused for quota again" in line]) == 1
    assert drawn == [True]
    assert lab.loaded == [30, 31]


def test_a_page_still_due_is_drawn_before_a_look_waits_for_the_reset(lab: Lab) -> None:
    """The note that held the page up is mended at the wait before the look."""
    note = lab.root / "notes" / f"{CODE}-{ULATEK}.toml"
    note.parent.mkdir(parents=True)
    note.write_text("status = ", "utf-8")
    drawn: list[bool] = []

    def mend() -> None:
        note.write_text('status = "draft"\nheadline = "On tient"\nsummary = "."', "utf-8")

    def look() -> None:
        drawn.append((lab.out / f"{CODE}-{ULATEK}.html").exists())

    clock = lab.follow(GrowingNight(FIRST, spent=3_000.0), Clock(None, mend, look))

    assert clock.waits[:2] == [605.0, LOOK]
    assert clock.waits[2] > PAUSE
    assert drawn == [True]


@pytest.mark.parametrize("line", ["Fight 31: ", "Page written"], ids=["a pull", "a page"])
def test_a_ctrl_c_said_by_the_database_inside_a_round_is_no_failure_of_the_pull(
    lab: Lab, line: str
) -> None:
    """The first falls as pull 31 is read, the second as the page is drawn before the wait."""
    pressed: list[bool] = []

    def say(said: str) -> None:
        lab.said.append(said)
        if said.startswith(line) and not pressed:
            pressed.append(True)
            raise RuntimeError("Query interrupted")

    lab.follow(Spends(SECOND), quiet=10 * PAUSE, say=say)

    assert any(said.startswith("Stopping") for said in lab.said)
    assert lab.loaded == [30]
    assert_self_contained(lab.page())


def test_ctrl_c_at_a_wait_leaves_the_ordinary_page_of_a_boss_loaded_by_another_s_pull(
    lab: Lab,
) -> None:
    """The second pull is on disk already, and the load of the first replaces an outdated table:
    it brings in the second too, whose page is the one drawn before the wait."""
    provision_report(
        GrowingNight(TWO_BOSSES).client(), lab.store, CODE, fight_ids=(30,),
        sleep=lambda _: None,
    )
    con = connect(lab.database)
    con.execute("ALTER TABLE eggs DROP COLUMN cause_read")
    con.close()
    drawn: list[list[str]] = []

    def interrupt() -> None:
        drawn.append([path.name for path in lab.out.glob("*.html")])
        raise KeyboardInterrupt

    lab.follow(GrowingNight(TWO_BOSSES, spent=3_000.0), Clock(None, interrupt))

    assert drawn == [[f"{CODE}-{ULATEK}.html"]]
    assert lab.loaded == [22, 30]
    for boss in (TWIN_FANGS, ULATEK):
        assert_self_contained(lab.page(boss))


def test_a_database_open_elsewhere_when_it_starts_is_waited_for(lab: Lab) -> None:
    lab.root.mkdir()
    connect(lab.database).close()
    other = duckdb.connect(str(lab.database), read_only=True)

    clock = lab.follow(GrowingNight(FIRST), Clock(None, other.close), quiet=10 * PAUSE)

    assert clock.waits[:3] == [PAUSE, PAUSE, LOOK]
    assert lab.loaded == [30]


def test_a_database_open_elsewhere_at_a_load_has_no_answer_fetched_twice(lab: Lab) -> None:
    lab.root.mkdir()
    connect(lab.database).close()
    others: list[duckdb.DuckDBPyConnection] = []
    api = GrowingNight({}, FIRST)

    def hold() -> None:
        others.append(duckdb.connect(str(lab.database), read_only=True))

    clock = lab.follow(
        api, Clock(hold, None, lambda: others[0].close()), quiet=10 * PAUSE
    )

    assert clock.waits[:4] == [LOOK, PAUSE, PAUSE, LOOK]
    assert lab.loaded == [30]
    assert fetched(api, 30) == 1
    assert len([line for line in lab.said if "could not be opened" in line]) == 2
    assert not [line for line in lab.said if "could not be read" in line]


def test_a_database_open_elsewhere_as_the_page_is_written_is_waited_for(lab: Lab) -> None:
    """The note that held the page up is mended while another program has the database open."""
    note = lab.root / "notes" / f"{CODE}-{ULATEK}.toml"
    note.parent.mkdir(parents=True)
    note.write_text("status = ", "utf-8")
    others: list[duckdb.DuckDBPyConnection] = []

    def hold() -> None:
        note.write_text('status = "draft"\nheadline = "On tient"\nsummary = "."', "utf-8")
        others.append(duckdb.connect(str(lab.database), read_only=True))

    clock = lab.follow(
        GrowingNight(FIRST, FIRST, FIRST, SECOND), Clock(hold, lambda: others[0].close()),
        quiet=10 * PAUSE,
    )

    assert clock.waits[:3] == [LOOK, PAUSE, LOOK]
    [failure] = [line for line in lab.said if "could not be opened" in line]
    assert failure.endswith("trying again in 60 s.")
    assert len([line for line in lab.said if line.startswith("Page written")]) == 2
    assert lab.loaded == [30, 31]


def test_a_database_of_another_schema_stops_it_before_anything_is_asked(lab: Lab) -> None:
    lab.root.mkdir()
    con = connect(lab.database)
    con.execute("UPDATE lab_schema SET version = 0")
    con.close()
    api = GrowingNight(FIRST)

    with pytest.raises(SchemaOutdated):
        lab.follow(api)

    assert api.calls == []


def test_a_note_that_breaks_a_rule_is_said_once_and_the_page_waits_for_it(lab: Lab) -> None:
    note = lab.root / "notes" / f"{CODE}-{ULATEK}.toml"

    def broken() -> None:
        note.parent.mkdir(exist_ok=True)
        note.write_text('status = "draft"\nheadline = "En 3 fois"\nsummary = "."', "utf-8")

    def mended() -> None:
        assert "<b>Pull 2</b>" not in lab.page()
        note.write_text('status = "draft"\nheadline = "En trois fois"\nsummary = "."', "utf-8")

    drawn: list[str] = []

    def broken_again() -> None:
        drawn.append(lab.page())
        broken()

    clock = Clock(broken, None, None, mended, broken_again)

    lab.follow(GrowingNight(FIRST, *[SECOND] * 4, THIRD), clock, quiet=5 * LOOK)

    assert lab.loaded == [30, 31, 32]
    assert "En trois fois" in drawn[0] and "<b>Pull 2</b>" in drawn[0]
    # Once each time it broke, then once for the last page, with the command that writes it.
    refusals = [line for line in lab.said if note.name in line]
    assert ["lab night" in line for line in refusals] == [False, False, True]
    assert_self_contained(lab.page(), followed=True)


def test_a_plan_that_breaks_a_rule_is_said_once_and_the_page_waits_for_it(lab: Lab) -> None:
    plan = lab.root / "plans" / f"{CODE}-{ULATEK}.toml"

    def broken() -> None:
        plan.parent.mkdir(exist_ok=True)
        plan.write_text('status = "agreed"\n', encoding="utf-8")

    def mended() -> None:
        assert "<b>Pull 2</b>" not in lab.page()
        plan.write_text('status = "draft"\n', encoding="utf-8")

    lab.follow(
        GrowingNight(FIRST, *[SECOND] * 5), Clock(broken, None, None, mended), quiet=5 * LOOK
    )

    assert lab.loaded == [30, 31]
    assert len([line for line in lab.said if plan.name in line]) == 1
    assert "<b>Pull 2</b>" in lab.page() and "Ce plan n'a pas encore de ligne." in lab.page()


def test_a_second_ctrl_c_stops_it_without_the_last_page(lab: Lab) -> None:
    def interrupt() -> None:
        raise KeyboardInterrupt

    def say(line: str) -> None:
        lab.said.append(line)
        if line.startswith("Stopping"):
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        lab.follow(GrowingNight(FIRST), Clock(None, interrupt), quiet=QUIET, say=say)

    assert_self_contained(lab.page(), followed=True)


def test_ctrl_c_while_catching_up_still_writes_the_page(lab: Lab) -> None:
    """The first pull is loaded, and no page is drawn yet."""

    def say(line: str) -> None:
        lab.said.append(line)
        if line.startswith("Reading fight 31"):
            raise KeyboardInterrupt

    lab.follow(GrowingNight(SECOND), say=say)

    assert lab.loaded == [30]
    assert_self_contained(lab.page())


class NoEnd(GrowingNight):
    """A report whose fight list, once `broken`, gives a pull no end: nothing foresees that."""

    broken = False

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        payload = super()._answer(name, variables)
        if self.broken and name == "LiveFights":
            payload["reportData"]["report"]["fights"][0]["endTime"] = None
        return payload


def test_an_error_nothing_foresaw_leaves_the_ordinary_page_and_is_raised(lab: Lab) -> None:
    api = NoEnd(FIRST)

    def spoil() -> None:
        api.broken = True

    with pytest.raises(TypeError):
        lab.follow(api, Clock(spoil), quiet=QUIET)

    assert_self_contained(lab.page())


TWO_BOSSES = {22: (1_000, 200_000, False), 30: (300_000, 500_000, False)}


def nest_a_note(lab: Lab, boss: int = TWIN_FANGS) -> None:
    """Give a boss a note nested past what its parser can follow: its page fails as nothing
    foresaw."""
    note = lab.root / "notes" / f"{CODE}-{boss}.toml"
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text("a = " + "[" * 100_000, "utf-8")


def test_a_boss_whose_last_page_fails_leaves_the_others_their_own(lab: Lab) -> None:
    nest_a_note(lab)

    with pytest.raises(RecursionError):
        lab.follow(GrowingNight(TWO_BOSSES))

    assert_self_contained(lab.page())
    assert any(f"`wowperf lab night {CODE} --boss {TWIN_FANGS}`" in line for line in lab.said)


def test_the_error_that_ends_the_night_goes_on_past_a_last_page_that_fails(lab: Lab) -> None:
    api = NoEnd(TWO_BOSSES)

    def spoil() -> None:
        nest_a_note(lab)
        api.broken = True

    with pytest.raises(TypeError):
        lab.follow(api, Clock(spoil), quiet=QUIET)

    assert_self_contained(lab.page())


def stop_at_the_first_last_page(lab: Lab) -> Callable[[str], None]:
    """A Ctrl+C, once, as the first of the last pages is said."""
    pressed: list[bool] = []

    def say(line: str) -> None:
        lab.said.append(line)
        if line.startswith("Page of the night written") and not pressed:
            pressed.append(True)
            raise KeyboardInterrupt

    return say


def test_a_first_ctrl_c_during_the_last_pages_still_writes_them(lab: Lab) -> None:
    lab.follow(GrowingNight(TWO_BOSSES), say=stop_at_the_first_last_page(lab))

    assert any("Stopping" in line for line in lab.said)
    for boss in (TWIN_FANGS, ULATEK):
        assert_self_contained(lab.page(boss))


def test_a_last_page_that_fails_after_a_ctrl_c_said_by_the_database_is_no_second_one(
    lab: Lab,
) -> None:
    """The page fails while the Ctrl+C is being dealt with, so that one stands behind its error."""
    note = lab.root / "notes" / f"{CODE}-{TWIN_FANGS}.toml"
    note.parent.mkdir(parents=True)
    note.write_text("status = ", "utf-8")

    def say(line: str) -> None:
        lab.said.append(line)
        if line.startswith("Page written"):
            raise RuntimeError("Query interrupted")

    lab.follow(GrowingNight(TWO_BOSSES), say=say)

    assert any(f"`wowperf lab night {CODE} --boss {TWIN_FANGS}`" in line for line in lab.said)
    assert_self_contained(lab.page())


def test_a_first_ctrl_c_after_an_error_writes_the_pages_and_the_error_goes_on(lab: Lab) -> None:
    api = NoEnd(TWO_BOSSES)

    def spoil() -> None:
        api.broken = True

    with pytest.raises(TypeError):
        lab.follow(api, Clock(spoil), quiet=QUIET, say=stop_at_the_first_last_page(lab))

    for boss in (TWIN_FANGS, ULATEK):
        assert_self_contained(lab.page(boss))


def test_a_pull_still_in_progress_when_the_night_ends_is_named(lab: Lab) -> None:
    lab.follow(GrowingNight(FIRST, {**FIRST, 31: (300_000, 400_000, True)}))

    assert (
        "Fight 31 was still in progress at the last look: "
        f"`wowperf lab provision {CODE} --fight 31` reads it once it is over."
    ) in lab.said


def test_a_wait_for_the_reserve_then_a_failed_look_does_not_end_the_night(lab: Lab) -> None:
    """The wait is longer than the quiet that ends the night, and nothing was looked at
    meanwhile: the second pull is still read."""
    api = GrowingNight(FIRST, SECOND, spent=3_000.0)

    def outage() -> None:
        api.outages[("LiveFights", 0)] = 3

    lab.follow(api, Clock(outage), quiet=600.0)

    assert lab.loaded == [30, 31]


def test_a_pull_arriving_starts_the_quiet_again(lab: Lab) -> None:
    clock = lab.follow(GrowingNight(*[FIRST] * 8, SECOND), quiet=10 * LOOK)

    assert lab.loaded == [30, 31]
    assert clock.read() == 8 * LOOK + 10 * LOOK


def test_a_last_page_that_cannot_be_written_names_the_command_that_writes_it(lab: Lab) -> None:
    held: list[Callable[[], None]] = []

    def hold() -> None:
        held.append(duckdb.connect(str(lab.database), read_only=True).close)

    lab.follow(GrowingNight(FIRST), Clock(None, hold), quiet=3 * LOOK)

    held[0]()
    assert f"`wowperf lab night {CODE} --boss {ULATEK}` writes it." in lab.said[-1]
    assert_self_contained(lab.page(), followed=True)

# ABOUTME: A report read while it can still grow is asked for again, and one that is over is not.
# ABOUTME: Each run is its own repository over one cache, on a clock and a report the test moves.

import copy
import re
from pathlib import Path
from typing import Any

import httpx
import pytest

from tests.adapters.wcl.test_repository import (
    FIGHTS_PAYLOAD,
    a_repository,
    recording_repository,
)
from wowperf.adapters.cache.disk import DiskCache, cache_key
from wowperf.adapters.wcl import queries
from wowperf.adapters.wcl.growing_report import requests_without_the_window
from wowperf.adapters.wcl.queries import FIGHTS_QUERY
from wowperf.adapters.wcl.repository import WclRunRepository

HOUR = 3600.0
DAY = 24 * HOUR
STARTED = 1_800_000_000.0
"""When the report's log began, in seconds. Its fights are dated from there, in milliseconds."""


class GrowingReport:
    """One report a group is still adding keys to, one cache directory, and a clock."""

    def __init__(self, cache_dir: Path) -> None:
        self.cache_dir = cache_dir
        self.payload: dict[str, Any] = copy.deepcopy(FIGHTS_PAYLOAD)
        self.clock = STARTED
        self.calls: list[str] = []
        self._ends_with_its_last_fight()

    @property
    def report(self) -> dict[str, Any]:
        report: dict[str, Any] = self.payload["reportData"]["report"]
        return report

    @property
    def fights(self) -> list[dict[str, Any]]:
        fights: list[dict[str, Any]] = self.report["fights"]
        return fights

    @property
    def end(self) -> float:
        return float(self.report["endTime"]) / 1000

    def _ends_with_its_last_fight(self) -> None:
        self.report["startTime"] = int(STARTED * 1000)
        self.report["endTime"] = int(STARTED * 1000) + max(f["endTime"] for f in self.fights)

    def add_key(self, fight_id: int, *, hours_later: float) -> None:
        """Log one more key, its first second `hours_later` than the report's present end."""
        key = copy.deepcopy(FIGHTS_PAYLOAD["reportData"]["report"]["fights"][0])
        length = key["endTime"]
        start = int((self.end - STARTED + hours_later * HOUR) * 1000)
        self.fights.append({**key, "id": fight_id, "startTime": start, "endTime": start + length})
        self._ends_with_its_last_fight()

    def run(self, *, hours_after_the_end: float) -> WclRunRepository:
        """What one command builds: a repository that has asked for nothing yet."""
        self.clock = self.end + hours_after_the_end * HOUR
        self.calls.clear()
        return recording_repository(
            self.calls, self.cache_dir, fights_payload=self.payload, now=lambda: self.clock
        )


@pytest.fixture
def report(tmp_path: Path) -> GrowingReport:
    return GrowingReport(tmp_path)


@pytest.mark.parametrize("hours_after", [0.1, 39.4, 69.0, 167.0])
def test_a_key_added_after_the_first_run_is_found_by_the_next_one(
    report: GrowingReport, hours_after: float
) -> None:
    """A real report grew after it was read 39.4 hours from its end, and one paused for 69."""
    report.run(hours_after_the_end=hours_after).get("abc123", 36)
    report.add_key(37, hours_later=hours_after + 0.1)

    run = report.run(hours_after_the_end=0.1).get("abc123", 37)

    assert run.fight_id == 37


def test_a_report_first_read_long_after_its_end_is_never_asked_for_again(
    report: GrowingReport,
) -> None:
    report.run(hours_after_the_end=8 * 24).get("abc123", 36)

    report.run(hours_after_the_end=8 * 24 + 1).get("abc123", 36)
    assert report.calls == []

    report.run(hours_after_the_end=400 * 24).get("abc123", 36)
    assert report.calls == []


def test_a_run_again_inside_the_week_costs_the_fight_list_and_nothing_else(
    report: GrowingReport,
) -> None:
    report.run(hours_after_the_end=1).load("abc123", 36)

    report.run(hours_after_the_end=2).load("abc123", 36)

    assert report.calls == ["Fights"]


def test_a_report_read_young_is_asked_for_once_more_when_its_week_is_over(
    report: GrowingReport,
) -> None:
    report.run(hours_after_the_end=1).load("abc123", 36)

    report.run(hours_after_the_end=8 * 24).load("abc123", 36)
    assert report.calls == ["Fights"]

    report.run(hours_after_the_end=9 * 24).load("abc123", 36)
    assert report.calls == []


def test_one_run_asks_for_the_list_once_however_often_it_reads_it(report: GrowingReport) -> None:
    """A night reads it for its shape and again for each pull: a list that changed between
    two of those reads would have one page describe two states of the report."""
    report.run(hours_after_the_end=1).get("abc123", 36)
    repository = report.run(hours_after_the_end=2)

    repository.get("abc123", 36)
    repository.load("abc123", 36)
    repository.debuff_log("abc123", 36)

    assert report.calls.count("Fights") == 1


def test_a_reference_run_is_not_asked_for_again_inside_its_day(report: GrowingReport) -> None:
    """The one-day tier bounds a stale list by itself, and a reference costs what it did."""
    recorded = report.run(hours_after_the_end=1)
    cache = DiskCache(report.cache_dir / "references", DAY, now=lambda: report.clock)
    WclRunRepository(recorded.client, cache).get("abc123", 36)
    report.calls.clear()
    report.clock += 2 * HOUR

    WclRunRepository(recorded.client, cache).get("abc123", 36)

    assert report.calls == []


def test_a_report_that_grew_has_its_names_and_actors_read_again(report: GrowingReport) -> None:
    """Both are kept by report alone, so the key added brings abilities and enemies the
    stored ones have never heard of: an enemy's death then stops the whole run."""
    report.run(hours_after_the_end=0.1).load("abc123", 36)
    report.add_key(37, hours_later=0.2)

    report.run(hours_after_the_end=0.1).load("abc123", 36)

    assert sorted(report.calls) == ["Abilities", "Actors", "Fights"]


def test_a_fight_whose_window_moved_is_read_afresh_and_its_neighbour_is_not(
    report: GrowingReport,
) -> None:
    report.add_key(37, hours_later=0.2)
    first = report.run(hours_after_the_end=0.1)
    first.load("abc123", 36)
    report.calls.clear()
    first.load("abc123", 37)
    of_the_fight = set(report.calls)
    report.fights[1]["endTime"] += 60_000
    report._ends_with_its_last_fight()

    second = report.run(hours_after_the_end=0.1)
    second.load("abc123", 36)
    assert sorted(report.calls) == ["Abilities", "Actors", "Fights"]
    report.calls.clear()
    second.load("abc123", 37)

    assert {"Talents", "PlayerDetails", "Casts", "Deaths"} <= of_the_fight
    # A heal is kept by the seconds before one death, and that death did not move.
    assert set(report.calls) == of_the_fight - {"Healing"}


def test_every_request_that_names_a_fight_without_its_window_is_listed() -> None:
    """A query of this shape added later, and left out of the list, would serve the answer of
    a fight's old window for good."""
    documents = [text for text in vars(queries).values() if isinstance(text, str)]
    documents.append(queries.talents_query([693]))
    without_a_window = {
        name.group(1)
        for text in documents
        if (name := re.search(r"^query (\w+)\(", text.strip()))
        and "$fightId" in text
        and "$startTime" not in text
    }
    # Asked for a reference kill alone, whose cache lives a day.
    without_a_window.remove("ReferenceFight")

    listed = requests_without_the_window("abc123", {"id": 36, "friendlyPlayers": [693, 694]})

    assert {queries.operation_name(query) for query, _ in listed} == without_a_window
    for query, variables in listed:
        header = query[: query.index("{")]
        assert set(re.findall(r"\$(\w+)", header)) == set(variables)


def test_an_answer_kept_by_fight_and_player_is_forgotten_when_the_window_moved(
    report: GrowingReport,
) -> None:
    repository = report.run(hours_after_the_end=0.1)
    repository.get("abc123", 36)
    requests = requests_without_the_window("abc123", report.fights[0])
    keys = [cache_key(query, variables) for query, variables in requests]
    assert keys
    for key in keys:
        repository.cache.store(key, {"of": "the old window"})
    report.fights[0]["endTime"] += 60_000
    report._ends_with_its_last_fight()

    later = report.run(hours_after_the_end=0.1)
    later.get("abc123", 36)

    assert [later.cache.stored(key) for key in keys] == [None] * len(keys)


def test_a_report_that_cannot_be_read_again_says_so_and_keeps_what_was_stored(
    report: GrowingReport,
) -> None:
    """The list held may lack the fight wanted, so it is not served in place of an answer."""
    report.run(hours_after_the_end=1).get("abc123", 36)

    def refused(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        return httpx.Response(200, json={"data": {"reportData": {"report": None}}})

    private = a_repository(refused, report.cache_dir, now=lambda: report.clock)
    with pytest.raises(ValueError, match="Report abc123 was not found"):
        private.get("abc123", 36)

    assert private.cache.stored(cache_key(FIGHTS_QUERY, {"code": "abc123"})) is not None

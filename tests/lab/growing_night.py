# ABOUTME: The lab fixture's report while it is being logged: more pulls, or longer ones, a look on.
# ABOUTME: Its clock moves by the waits alone, so that a night of hours is followed in a moment.

import copy
from collections.abc import Callable
from typing import Any

import pytest

from tests.lab.fixture import LabApi
from wowperf.adapters.wcl.client import WclClient

Shown = dict[int, tuple[int, int, bool]]
"""The boss pulls a report shows at a look: the start and the end of each by fight id, in
milliseconds, and whether it is still being uploaded."""

TWIN_FANGS = 22
"""The fight id that stands for the fixture's kill of the first boss. Any other is a copy of
its wipe on Ula'tek."""

FIRST_START = 1_000
"""Where the fixture's own pull starts, whose events every pull holds, moved to its start."""

FROM_THE_START = (
    "DamageDonePlaces", "EnemyDeaths", "EnemyDebuffs", "PlayerBuffs", "EnemyCastPositions",
)
"""The streams the fixture already places from the start of the window asked for."""


class GrowingNight(LabApi):
    """`looks` is what the report shows at each look, the last standing for good."""

    def __init__(self, *looks: Shown, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.looks = list(looks)
        self.looked = 0

    @property
    def shown(self) -> Shown:
        return self.looks[min(max(self.looked - 1, 0), len(self.looks) - 1)]

    def _rows(self, variables: dict[str, Any]) -> list[dict[str, Any]]:
        report = super()._answer("Fights", variables)["reportData"]["report"]
        kinds = {fight["id"]: fight for fight in report["fights"]}
        rows = []
        for fight_id, (start, end, _) in self.shown.items():
            row = copy.deepcopy(kinds[TWIN_FANGS if fight_id == TWIN_FANGS else 30])
            by = start - row["startTime"]
            for transition in row.get("phaseTransitions") or ():
                transition["startTime"] += by
            rows.append({**row, "id": fight_id, "startTime": start, "endTime": end})
        return rows

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        if name == "LiveFights":
            self.looked += 1
            payload = super()._answer(name, variables)
            for fight in (payload["reportData"]["report"] or {}).get("fights", ()):
                fight["inProgress"] = self.shown[fight["id"]][2]
            return payload
        payload = copy.deepcopy(super()._answer(name, variables))
        if name == "Fights" and payload["reportData"]["report"] is not None:
            payload["reportData"]["report"]["fights"] = self._rows(variables)
        if "fightId" not in variables:
            return payload
        start, end, _ = self.shown[int(variables["fightId"])]
        report = payload["reportData"]["report"]
        if "events" in report:
            rows = report["events"]["data"]
            if name not in FROM_THE_START:
                for row in rows:
                    row["timestamp"] += start - FIRST_START
            report["events"]["data"] = [row for row in rows if row["timestamp"] <= end]
        if name == "AuraTable":
            # Asked for without the pull's end, and cut at it all the same.
            for aura in report["onSelf"]["data"]["auras"]:
                aura["bands"] = [{"startTime": start, "endTime": end}]
        return payload


MOST_WAITS = 1_000
"""More waits than any night of the tests asks for: the longest, a quiet hour, makes some 240."""


class Clock:
    """A clock the loop's waits and the client's move, and what happens at each of the loop's.

    `waits` is every wait of the loop, in seconds. `events` are called one after the other,
    each at the start of one of these waits; None is a wait nothing happens at. A loop that
    never ends fails its test at `MOST_WAITS`, by an error the loop itself cannot catch."""

    def __init__(self, *events: Callable[[], None] | None) -> None:
        self.now = [0.0]
        self.waits: list[float] = []
        self._events = list(events)

    def client(self, api: LabApi) -> WclClient:
        return api.client(now=self.now)

    def read(self) -> float:
        return self.now[0]

    def sleep(self, seconds: float) -> None:
        self.waits.append(seconds)
        if len(self.waits) > MOST_WAITS:
            pytest.fail(f"The loop has waited more than {MOST_WAITS} times: it never ends.")
        event = self._events.pop(0) if self._events else None
        if event is not None:
            event()
        self.now[0] += seconds

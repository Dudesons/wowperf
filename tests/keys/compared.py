# ABOUTME: A character's keys beside a sample, for the tests of the measures and of the page.
# ABOUTME: One report of long keys, where each key's player casts as often as the test says.

from pathlib import Path
from typing import Any

from tests.keys.fixture import CODE, HOUR_MS, MAGE, WARRIOR, WHEN, KeysApi, a_sample, fight, no_wait
from tests.keys.fixture import files_under as files_under
from wowperf.keys.fetch import fetch_keys
from wowperf.keys.people import KeyId, Person
from wowperf.keys.samples import Kind, Sample

OWN, EARLIER = KeyId(CODE, 2), KeyId(CODE, 1)
"""The character's keys: the second is a day's first, played an hour before the other."""

PLAYED = tuple(KeyId(CODE, number) for number in (11, 12, 13, 14))
"""The keys of the players of the samples."""

PACK_MS, BOSS_MS = 90_000, 120_000


def long_fight(fight_id: int, level: int, encounter_id: int = 12660) -> dict[str, Any]:
    """A key with one pack of a minute and a half and one boss of two minutes, which starts as
    many hours into the report as its number."""
    start = fight_id * HOUR_MS
    found = {**fight(fight_id, start, level), "encounterID": encounter_id}
    pack, boss = found["dungeonPulls"]
    found["dungeonPulls"] = [
        {**pack, "startTime": start + 1_000, "endTime": start + 1_000 + PACK_MS},
        {**boss, "startTime": start + 200_000, "endTime": start + 200_000 + BOSS_MS},
    ]
    return found


class ComparedApi(KeysApi):
    """The fixture's API over long keys. `casts` is how often each key's two players cast ability
    100 on the boss, and as often on the pack; five times where it says nothing."""

    def __init__(self, casts: dict[int, int] | None = None, levels: dict[int, int] | None = None,
                 encounters: dict[int, int] | None = None) -> None:
        super().__init__()
        self.casts = casts or {}
        keys = [OWN, EARLIER, *PLAYED]
        self.fights = [
            long_fight(
                key.fight_id, (levels or {}).get(key.fight_id, 16),
                (encounters or {}).get(key.fight_id, 12660),
            )
            for key in sorted(keys)
        ]

    def answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        if name != "Casts":
            return super().answer(name, variables)
        fight_id = int(variables["fightId"])
        start, count = fight_id * HOUR_MS, self.casts.get(fight_id, 5)
        rows = [
            {"type": "cast", "sourceID": source, "abilityGameID": 100,
             "timestamp": start + since + 1_000 * place, "targetID": 702}
            for since in (2_000, 201_000) for place in range(count) for source in (MAGE, WARRIOR)
        ]
        return {"reportData": {"report": {"events": {
            "data": sorted(rows, key=lambda row: int(str(row["timestamp"]))),
            "nextPageTimestamp": None,
        }}}}


def the_character(*keys: KeyId) -> Person:
    return Person("eu", "argent-dawn", "Emberkin", "mine", WHEN.date(), {47: keys or (OWN,)})


def the_sample(*keys: KeyId, kind: Kind = "level", **fields: Any) -> Sample:
    return a_sample(*(keys or PLAYED), kind=kind, **fields)


def fetched(root: Path, api: KeysApi) -> None:
    """Every key of the report, whole, in the raw store under `root`."""
    keys = [KeyId(CODE, one["id"]) for one in api.fights]
    found = fetch_keys(api.client(), files_under(root), keys, sleep=no_wait, now=lambda: WHEN)
    assert set(found.here) == set(keys)

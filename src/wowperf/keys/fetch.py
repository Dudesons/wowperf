# ABOUTME: Fetches a key's answers into the raw store, asking only for what is not there already.
# ABOUTME: The report's own lists are asked for again while the report can still grow.

import time
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any, NamedTuple

import httpx

from wowperf.adapters.wcl.client import RateLimitExceeded
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.growing_report import is_final
from wowperf.adapters.wcl.ingest import IngestError, select_keystone_fight
from wowperf.adapters.wcl.pagination import Execute
from wowperf.adapters.wcl.queries import (
    ABILITIES_QUERY,
    ACTORS_QUERY,
    AFFIXES_QUERY,
    AURA_TABLE_QUERY,
    FIGHTS_QUERY,
)
from wowperf.adapters.wcl.repository import event_variables
from wowperf.keys.people import KeyId
from wowperf.keys.streams import read_key
from wowperf.storage.budget import (
    DEFAULT_RESERVE,
    IN_HAND,
    CeilingReached,
    Client,
    fetching,
    points_left,
    record_fight,
    wait_for_reserve,
)
from wowperf.storage.files import DamagedRawFile, RawEntry, RawFiles, Recording, operation

KEY_POINTS = 30.0
"""What one whole key costs to fetch: 27.6 on average over six, from 24.4 to 33.3, and 2.17 for
the damage by ability (2026-12-30, design section 3 and `references/damage.md`)."""


def _silent(_: str) -> None:
    return None


def _utc_now() -> datetime:
    return datetime.now(UTC)


class Fetched(NamedTuple):
    """What a fetch did, key by key: those whole on disk, those left out under a ceiling, and
    those that failed, with why."""

    here: tuple[KeyId, ...]
    left: tuple[KeyId, ...]
    failed: tuple[tuple[KeyId, str], ...]


def _asking(client: Client) -> Execute:
    """`fetching`, refusing as well a table of auras that came back without its list: it would be
    stored, and every later read of the key would be stopped by it, or find a player who carried
    nothing."""
    ask = fetching(client)

    def fetch(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        payload = ask(query, variables)
        if query != AURA_TABLE_QUERY:
            return payload
        table = payload["reportData"]["report"].get("onSelf") or {}
        if not isinstance((table.get("data") or {}).get("auras"), list):
            raise WclError(
                f"Warcraft Logs answered {operation(query)} for fight {variables['fightId']} "
                "without its table; the answer was not stored, so the next run asks for it again"
            )
        return payload

    return fetch


def refresh_fight_list(
    client: Client, files: RawFiles, report_code: str, now: Callable[[], datetime]
) -> list[dict[str, Any]]:
    """The report's fights, asked for again unless the list on disk can no longer change
    (`growing_report.is_final`, the core's own rule). With a list that changed, the names and the
    actors, which know nothing of what was logged since, are asked for again too: they are
    written first, so that a run stopped between them finds the change again."""
    variables = {"code": report_code}
    held = files.lookup(FIGHTS_QUERY, variables)
    entries = files.entries(report_code, None, operation(FIGHTS_QUERY))
    if held is not None and entries:
        written_at = datetime.fromisoformat(entries[0].fetched_at).timestamp()
        if is_final(held, written_at):
            return list(held["reportData"]["report"]["fights"])
    ask = fetching(client)

    def fresh(query: str) -> RawEntry:
        payload = ask(query, variables)
        return RawEntry(query, variables, payload, now().isoformat(timespec="seconds"))

    listed = fresh(FIGHTS_QUERY)
    if listed.payload != held:
        for query in (ABILITIES_QUERY, ACTORS_QUERY):
            files.replace(fresh(query))
    files.replace(listed)
    return list(listed.payload["reportData"]["report"]["fights"])


def refresh_affixes(
    client: Client, files: RawFiles, affix_ids: Sequence[int], now: Callable[[], datetime]
) -> None:
    """Fetch the game's affixes unless the table on disk names every one of these. The table is
    the game's own and changes when it adds one. One that is no use is not stored: a key then
    names its affixes by their ids."""
    held = files.lookup(AFFIXES_QUERY, {})
    known = {int(row["id"]) for row in held["gameData"]["affixes"]} if held else set()
    if known.issuperset(affix_ids):
        return
    payload = client.execute(AFFIXES_QUERY, {})
    if (payload.get("gameData") or {}).get("affixes"):
        files.replace(
            RawEntry(AFFIXES_QUERY, {}, payload, now().isoformat(timespec="seconds"))
        )


def is_here(files: RawFiles, report_code: str, fight: Mapping[str, Any]) -> bool:
    """Whether the key was fetched over the window the fight list gives it."""
    window = event_variables(report_code, dict(fight))
    return files.window(report_code, int(fight["id"])) == (window["startTime"], window["endTime"])


def _fetch_key(
    client: Client,
    files: RawFiles,
    report_code: str,
    fight: Mapping[str, Any],
    reserve: float,
    sleep: Callable[[float], None],
    say: Callable[[str], None],
    now: Callable[[], datetime],
) -> None:
    """Fetch one key, or what it lacks. One on disk over another window than its report now gives
    it is fetched whole, and what it held goes with the first answers that take its place."""
    fight_id = int(fight["id"])
    wait_for_reserve(client, reserve, sleep, say)
    moved = files.directory(report_code, fight_id).is_dir() and not is_here(
        files, report_code, fight
    )
    if moved:
        say(f"{report_code}/{fight_id} was fetched before its log ended; fetching it whole again.")
    source = Recording(
        files, _asking(client), now, afresh=(report_code, fight_id) if moved else None
    )
    record_fight(
        client, source, fight_id, lambda: read_key(source, report_code, fight_id), sleep, say
    )


def _moved(
    files: RawFiles, report_code: str, fights: Sequence[Mapping[str, Any]]
) -> list[KeyId]:
    """The keys on disk whose bounds are not those the report now gives them, whoever they are
    kept for: the new fight list would leave them out of the base."""
    held = set(files.fight_ids(report_code))
    return [
        KeyId(report_code, int(fight["id"])) for fight in fights
        if int(fight["id"]) in held and not is_here(files, report_code, fight)
    ]


def fetch_keys(
    client: Client,
    files: RawFiles,
    keys: Sequence[KeyId],
    *,
    reserve: float = DEFAULT_RESERVE,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = _silent,
    now: Callable[[], datetime] = _utc_now,
) -> Fetched:
    """Fetch these keys in their order, and any other key of their reports whose bounds moved.

    A key already here whole asks for nothing. One the API fails to give, or whose file here is
    damaged, is named and the next is tried; a budget spent twice over stops the run. Under a
    ceiling in points, a key that does not fit in what is left (`KEY_POINTS`) is left out, and
    those after it are still tried, since one here already may ask for nothing."""
    here: list[KeyId] = []
    left: list[KeyId] = []
    failed: list[tuple[KeyId, str]] = []
    lists: dict[str, list[dict[str, Any]]] = {}
    waiting = list(dict.fromkeys(keys))
    while waiting:
        key = waiting.pop(0)
        try:
            if key.report_code not in lists:
                fights = refresh_fight_list(client, files, key.report_code, now)
                lists[key.report_code] = fights
                waiting += [
                    one for one in _moved(files, key.report_code, fights)
                    if one != key and one not in waiting
                ]
            fight = select_keystone_fight(lists[key.report_code], key.fight_id)
            if (
                not is_here(files, key.report_code, fight)
                and points_left(client) - IN_HAND < KEY_POINTS
            ):
                left.append(key)
                continue
            refresh_affixes(client, files, fight.get("keystoneAffixes") or (), now)
            _fetch_key(client, files, key.report_code, fight, reserve, sleep, say, now)
        except CeilingReached:
            left.append(key)
            continue
        except RateLimitExceeded:
            raise
        except (IngestError, WclError, httpx.HTTPError, DamagedRawFile) as error:
            failed.append((key, str(error)))
            continue
        here.append(key)
    return Fetched(tuple(here), tuple(left), tuple(failed))

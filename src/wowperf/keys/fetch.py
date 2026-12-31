# ABOUTME: Fetches a key's answers into the raw store, asking only for what is not there already.
# ABOUTME: A report's lists are asked for again while it can grow; affixes never fail a key.

import time
from collections.abc import Callable, Collection, Mapping, Sequence
from datetime import UTC, datetime
from functools import partial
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
    HEALING_QUERY,
    RESURRECTS_QUERY,
)
from wowperf.adapters.wcl.repository import event_variables
from wowperf.keys.people import KeyId
from wowperf.keys.streams import KEY_POINTS, UNREADABLE, read_key, why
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
from wowperf.storage.files import RawEntry, RawFiles, Recording, operation

OPENING_POINTS = 10.0
"""What a run spends before its first key: the opening quota read, the zone, and the rankings of
eight dungeons, 1.00 and 8.01 (`references/mythic-plus.md`)."""

LIST_POINTS = 4.0
"""About what a report's lists cost, asked for before its first key."""

FIRST_KEY_CEILING = OPENING_POINTS + LIST_POINTS + KEY_POINTS + IN_HAND
"""The ceiling under which a run that holds nothing yet can fetch its first key."""


def _silent(_: str) -> None:
    return None


def _utc_now() -> datetime:
    return datetime.now(UTC)


class Fetched(NamedTuple):
    """What a fetch did, key by key: those whole on disk, but for the healing of those in
    `unhealed`, those left out under a ceiling, and those that failed, with why. `renewed`
    are those of the first that got an answer in this run, and `refused` those of the last that
    Warcraft Logs refused, or that the ingest did (`IngestError`) over an answer of this run or
    with nothing of the key on disk: any other failure, of the network, of our own code or over
    what was here before, says nothing of the key."""

    here: tuple[KeyId, ...]
    left: tuple[KeyId, ...]
    failed: tuple[tuple[KeyId, str], ...]
    renewed: tuple[KeyId, ...] = ()
    refused: tuple[KeyId, ...] = ()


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
) -> tuple[list[dict[str, Any]], bool]:
    """The report's fights, asked for again unless the list on disk can no longer change
    (`growing_report.is_final`, the core's own rule), and whether they were. With a
    list that changed, the names and the actors, which know nothing of what was logged since, are
    asked for again too: they are written first, so that a run stopped between them finds the
    change again."""
    variables = {"code": report_code}
    held = files.lookup(FIGHTS_QUERY, variables)
    entries = files.entries(report_code, None, operation(FIGHTS_QUERY))
    if held is not None and entries:
        written_at = datetime.fromisoformat(entries[0].fetched_at).timestamp()
        if is_final(held, written_at):
            return list(held["reportData"]["report"]["fights"]), False
    ask = fetching(client)

    def fresh(query: str) -> RawEntry:
        payload = ask(query, variables)
        return RawEntry(query, variables, payload, now().isoformat(timespec="seconds"))

    listed = fresh(FIGHTS_QUERY)
    if listed.payload != held:
        for query in (ABILITIES_QUERY, ACTORS_QUERY):
            files.replace(fresh(query))
    files.replace(listed)
    return list(listed.payload["reportData"]["report"]["fights"]), True


def refresh_affixes(
    client: Client, files: RawFiles, affix_ids: Sequence[int], now: Callable[[], datetime]
) -> bool:
    """Ask for the game's affixes unless the table on disk names every one of these, and say
    whether that was tried. The table is the game's own and changes when it adds one.

    No key fails for want of it, as in the core (`WclRunRepository._affix_names`): an answer
    that is no use, or none at all, is not stored, and a key then names its affixes by their
    ids. Only the quota's refusal goes through: a ceiling reached here stops a new key at its
    next request, and must not leave out one already whole."""
    held = files.lookup(AFFIXES_QUERY, {})
    known = {int(row["id"]) for row in held["gameData"]["affixes"]} if held else set()
    if known.issuperset(affix_ids):
        return False
    try:
        payload = client.execute(AFFIXES_QUERY, {})
    except RateLimitExceeded:
        raise
    except (CeilingReached, WclError, httpx.HTTPError):
        return True
    if (payload.get("gameData") or {}).get("affixes"):
        files.replace(
            RawEntry(AFFIXES_QUERY, {}, payload, now().isoformat(timespec="seconds"))
        )
    return True


def is_here(files: RawFiles, report_code: str, fight: Mapping[str, Any]) -> bool:
    """Whether the key was fetched over the window the fight list gives it. It may still lack a
    stream."""
    window = event_variables(report_code, dict(fight))
    return files.window(report_code, int(fight["id"])) == (window["startTime"], window["endTime"])


def after_the_reserve(
    ask: Execute, wait: Callable[[], None], answered: Callable[[], None]
) -> Execute:
    """`ask`, waiting for the reserve before the first request made through it: a key that asks
    for nothing waits for nothing. `answered` is told of each request that got its answer."""
    waited = False

    def fetch(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        nonlocal waited
        if not waited:
            wait()
            waited = True
        payload = ask(query, variables)
        answered()
        return payload

    return fetch


def _fetch_key(
    client: Client,
    files: RawFiles,
    report_code: str,
    fight: Mapping[str, Any],
    reserve: float,
    sleep: Callable[[float], None],
    say: Callable[[str], None],
    now: Callable[[], datetime],
    asking: Callable[[], None],
    answered: Callable[[], None],
    healing: bool,
) -> int:
    """Fetch one key, or what it lacks, and say how many answers that took. One on disk over
    another window than its report now gives it, or whose files say none, is fetched whole, and
    what it held goes with the first answers that take its place. `asking` is told before the
    first request. Without `healing`, what healed a player before a death is not asked for."""
    fight_id = int(fight["id"])

    def named(line: str) -> None:
        say(f"{report_code}/{fight_id}: {line}")

    moved = files.directory(report_code, fight_id).is_dir() and not is_here(
        files, report_code, fight
    )
    if moved:
        found = (
            "was left without the stream that says when it ended"
            if files.window(report_code, fight_id) is None
            else "was fetched before its log ended"
        )
        named(f"Fight {fight_id} {found}; fetching it whole again.")

    def first() -> None:
        asking()
        wait_for_reserve(client, reserve, sleep, named)

    ask = after_the_reserve(_asking(client), first, answered)
    # The affixes are `refresh_affixes`' to ask for: a key is read without them.
    without: dict[str, str | None] = {AFFIXES_QUERY: None}
    if not healing:
        without[HEALING_QUERY] = None
    source = Recording(
        files, ask, now, afresh=(report_code, fight_id) if moved else None,
        unless=without,
    )

    def read() -> None:
        # First, so that a key stopped partway says over which window it was asked for, and the
        # next run asks only for the rest. The reader is served this same answer.
        source(RESURRECTS_QUERY, event_variables(report_code, dict(fight)))
        read_key(source, report_code, fight_id)

    return record_fight(client, source, fight_id, read, sleep, named)


def _moved(
    files: RawFiles, report_code: str, fights: Sequence[Mapping[str, Any]]
) -> list[KeyId]:
    """The keys on disk whose bounds are not those the report now gives them, whoever they are
    kept for: the new fight list would leave them out of the base. One whose window cannot be
    read is among them, so that it fails under its own name and no other key's."""

    def holds(fight: Mapping[str, Any]) -> bool:
        try:
            return is_here(files, report_code, fight)
        except UNREADABLE:
            return False

    held = set(files.fight_ids(report_code))
    return [
        KeyId(report_code, int(fight["id"])) for fight in fights
        if int(fight["id"]) in held and not holds(fight)
    ]


class _ReportLists:
    """Each report's fight list, read once a run. Where it cannot be asked for, as of a report
    gone or archived, the list held of it is read; with none held, every key of it fails without
    the report being asked for again. `unreached` holds the reports whose list the network kept
    from being asked for again: the one held may lack a key the report has."""

    def __init__(
        self,
        client: Client,
        files: RawFiles,
        say: Callable[[str], None],
        now: Callable[[], datetime],
    ) -> None:
        self._client = client
        self._files = files
        self._say = say
        self._now = now
        self._read: dict[str, tuple[list[dict[str, Any]], bool]] = {}
        self._unreadable: dict[str, IngestError | WclError | httpx.HTTPError] = {}
        self.unreached: set[str] = set()

    def of(self, report_code: str) -> tuple[list[dict[str, Any]], bool, list[KeyId]]:
        """The report's fights, whether this run was given them and, the first time they are
        read, the keys of it that moved."""
        if report_code in self._unreadable:
            raise self._unreadable[report_code]
        if report_code in self._read:
            return *self._read[report_code], []
        fights, given = self._read[report_code] = self._fights(report_code)
        return fights, given, _moved(self._files, report_code, fights)

    def _fights(self, report_code: str) -> tuple[list[dict[str, Any]], bool]:
        try:
            return refresh_fight_list(self._client, self._files, report_code, self._now)
        except RateLimitExceeded:
            raise
        except (IngestError, WclError, httpx.HTTPError) as error:
            held = self._files.lookup(FIGHTS_QUERY, {"code": report_code})
            if held is None:
                self._unreadable[report_code] = error
                raise
            if isinstance(error, httpx.HTTPError):
                self.unreached.add(report_code)
            self._say(
                f"{report_code}: going on with the fight list held, since the report's could "
                f"not be read: {error}"
            )
            return list(held["reportData"]["report"]["fights"]), False


def fetch_keys(
    client: Client,
    files: RawFiles,
    keys: Sequence[KeyId],
    *,
    reserve: float = DEFAULT_RESERVE,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = _silent,
    now: Callable[[], datetime] = _utc_now,
    answered: Callable[[], None] = lambda: None,
    unhealed: Collection[KeyId] = (),
) -> Fetched:
    """Fetch these keys in their order, and any other key of their reports whose bounds moved.

    A key already here whole asks for none of its streams, and never waits for the reserve. One
    the API fails to give, or whose answer or file cannot be read, is named and the next is tried; a
    budget spent twice over stops the run. Under a ceiling in points, a key that does not fit in
    what is left (`KEY_POINTS`) is left out, and those after it are still tried, since one here
    already may ask for nothing. `answered` is told of each answer got for a key, so that a
    caller can say whether the run brought any key further. What healed a player before a death is
    not asked for in the keys of `unhealed`, those here to be compared with alone."""
    here: list[KeyId] = []
    left: list[KeyId] = []
    failed: list[tuple[KeyId, str]] = []
    renewed: list[KeyId] = []
    refused: list[KeyId] = []
    asked: set[KeyId] = set()
    lists = _ReportLists(client, files, say, now)
    affixes_asked = False
    waiting = list(dict.fromkeys(keys))
    while waiting:
        key = waiting.pop(0)
        # Whether what is read of the key came in this run: a list that fails was asked for.
        given = True
        try:
            fights, given, moved = lists.of(key.report_code)
            waiting += [one for one in moved if one != key and one not in waiting]
            fight = select_keystone_fight(fights, key.fight_id)
            given = False
            if (
                not is_here(files, key.report_code, fight)
                and points_left(client) - IN_HAND < KEY_POINTS
            ):
                left.append(key)
                continue
            if not affixes_asked:
                affixes_asked = refresh_affixes(
                    client, files, fight.get("keystoneAffixes") or (), now
                )
            if _fetch_key(
                client, files, key.report_code, fight, reserve, sleep, say, now,
                partial(asked.add, key), answered, healing=key not in unhealed,
            ):
                renewed.append(key)
        except CeilingReached:
            left.append(key)
            continue
        except RateLimitExceeded:
            raise
        except httpx.HTTPError as error:
            failed.append((key, str(error)))
            continue
        except UNREADABLE as error:
            failed.append((key, why(error, files, key)))
            # Over what was here before, the ingest's refusal may be a fault of our own. With
            # nothing of the key here, nothing paid for is lost by taking its word.
            nothing_here = (
                key.report_code not in lists.unreached and not files.directory(*key).is_dir()
            )
            if isinstance(error, WclError) or (
                isinstance(error, IngestError) and (given or key in asked or nothing_here)
            ):
                refused.append(key)
            continue
        here.append(key)
    return Fetched(
        tuple(here), tuple(left), tuple(failed), tuple(renewed), tuple(refused)
    )

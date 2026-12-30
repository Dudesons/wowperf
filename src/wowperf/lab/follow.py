# ABOUTME: Follows one of our reports while it is being logged, reading each pull once it is over.
# ABOUTME: Which pulls to read is a pure rule over the fight list and what the database holds.

import time
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any, NamedTuple

import httpx

from wowperf.adapters.wcl.client import RateLimitExceeded, WclClient
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.ingest import IngestError, boss_fights, select_raid_fight
from wowperf.adapters.wcl.queries import LIVE_FIGHTS_QUERY
from wowperf.adapters.wcl.repository import read_report
from wowperf.lab.judge import load_catalogue
from wowperf.lab.night import write_night_page
from wowperf.lab.provision import provision_pull, refresh_report
from wowperf.lab.raw_store import RawStore, ReplaySource
from wowperf.lab.store import LoadSummary, load_into, windows_held
from wowperf.storage.budget import DEFAULT_RESERVE, fetching, seconds_to_reset, wait_for_reserve
from wowperf.storage.files import NotInRawStore
from wowperf.storage.opening import DatabaseUnavailable, SchemaOutdated, StoreError

LOOK = 15.0
"""Seconds between two looks at the report."""

PAUSE = 60.0
"""Seconds before trying again what has just failed."""

TRIES = 3
"""How many times a pull may be read over one window before it is left out."""

QUIET = 3600.0
"""Seconds without any change to the report after which the night is over."""

Window = tuple[int, int]
"""A pull's start and end, in milliseconds from the start of its report."""


class LivePull(NamedTuple):
    """One boss pull as the live fight list gives it. `in_progress` is the log's own word: the
    pull is still being uploaded, so its end will move."""

    fight_id: int
    encounter_id: int
    window: Window
    in_progress: bool


def boss_pulls(fights: Iterable[dict[str, Any]], boss: int | None) -> tuple[LivePull, ...]:
    """The boss pulls of a live fight list, oldest first; those of `boss` alone when named.

    A list that does not say whether a pull is in progress is read as saying it is over: were
    it not, its end would move, and `pulls_to_read` has it read again.
    """
    pulls = [
        LivePull(
            fight_id=int(fight["id"]),
            encounter_id=int(fight["encounterID"]),
            window=(int(fight["startTime"]), int(fight["endTime"])),
            in_progress=bool(fight.get("inProgress")),
        )
        for fight in boss_fights(list(fights))
        if boss is None or fight["encounterID"] == boss
    ]
    return tuple(sorted(pulls, key=lambda pull: pull.window))


def pulls_to_read(
    pulls: Sequence[LivePull], before: Mapping[int, Window], held: Mapping[int, Window]
) -> tuple[LivePull, ...]:
    """The pulls that are over and that the database does not hold as they are.

    `before` is each pull's window at the look before, and `held` the one it was read over. A
    pull read over another window than the list now gives had not ended when it was read: it
    is read again once two looks in a row give it the same window.
    """
    return tuple(
        pull
        for pull in pulls
        if not pull.in_progress
        and held.get(pull.fight_id) != pull.window
        and (pull.fight_id not in held or before.get(pull.fight_id) == pull.window)
    )


@contextmanager
def ctrl_c() -> Iterator[None]:
    """Raise a Ctrl+C that reaches DuckDB in a query as what it is: DuckDB interrupts the query
    and says it with a bare RuntimeError. The rows of the load it was in are rolled back. Where
    it falls on the commit itself, they stay, and the load fails on having nothing to roll back:
    the RuntimeError then stands behind that error. One that stands behind a KeyboardInterrupt
    is a Ctrl+C already raised, and is not raised twice."""
    try:
        yield
    except Exception as error:
        behind: BaseException | None = error
        while isinstance(behind, Exception):
            if type(behind) is RuntimeError and "interrupted" in str(behind):
                raise KeyboardInterrupt from error
            behind = behind.__cause__ or behind.__context__
        raise


def _said(error: Exception) -> str:
    """The first line of an error, or its name where it says nothing, as a timeout may."""
    return str(error).partition("\n")[0] or type(error).__name__


def _may_pass(error: Exception) -> bool:
    """Whether a request failed for a reason a minute may mend: the network, or the server."""
    if isinstance(error, httpx.HTTPStatusError):
        return error.response.status_code >= httpx.codes.INTERNAL_SERVER_ERROR
    return isinstance(error, httpx.TransportError)


class _Follower:
    """One report being followed: what the last look showed, and what is still to be done."""

    def __init__(
        self,
        client: WclClient,
        store: RawStore,
        database: Path,
        report_code: str,
        out: Path,
        *,
        boss: int | None,
        reserve: float,
        quiet: float,
        sleep: Callable[[float], None],
        clock: Callable[[], float],
        say: Callable[[str], None],
        on_load: Callable[[LoadSummary], None],
    ) -> None:
        self.client = client
        self.store = store
        self.database = database
        self.report_code = report_code
        self.out = out
        self.boss = boss
        self.reserve = reserve
        self.quiet = quiet
        self.sleep = sleep
        self.clock = clock
        self.say = say
        self.on_load = on_load
        # Every list a load reads, so that a broken one is refused before any request.
        self.rules = load_catalogue().bosses
        self.held: Mapping[int, Window] | None = None
        self.fights: list[dict[str, Any]] | None = None
        self.pulls: tuple[LivePull, ...] = ()
        self.before: dict[int, Window] = {}
        self.looked_at = clock()
        self.still = 0.0
        self.tries: Counter[tuple[int, Window]] = Counter()
        self.bosses: dict[int, None] = {}
        self.page_due = True
        self.refusal: str | None = None

    def run(self) -> None:
        """Look, do what the look asks for, and wait, until nothing has changed for `quiet`."""
        while True:
            wait = self.turn()
            if self.still >= self.quiet:
                self.say(
                    f"The report has not changed for {self.quiet / 60:.0f} min: "
                    "the night is over."
                )
                return
            self.sleep(wait)

    def turn(self) -> float:
        """One look and what follows from it. Returns the seconds to wait before the next."""
        try:
            # Before any request, so that a database of another schema costs none.
            self.windows()
            wait_for_reserve(self.client, self.reserve, self.rest, self.say)
            before = self.fights
            pulls = self.look()
            self.count_still(changed=self.fights != before)
            if pulls is None:
                return PAUSE
            self.note_bosses(pulls)
            wait = LOOK if self.read(self.due(pulls)) else PAUSE
            self.draw(pulls)
            return wait
        except RateLimitExceeded:
            seconds = seconds_to_reset(self.client.last_quota)
            self.say(f"Refused for quota again; waiting {seconds:.0f} s for the reset.")
            self.draw_before_a_wait()
            return seconds
        except SchemaOutdated:
            raise
        except (StoreError, OSError) as error:
            self.say(f"{_said(error)}; trying again in {PAUSE:.0f} s.")
            return PAUSE

    def count_still(self, *, changed: bool) -> None:
        """Add the time since the look before to how long the report has stayed as it is.

        A gap counts for `PAUSE` at most. A longer one is a round of reading, a wait for the
        reset or a machine that slept, and none of these says anything of the report.
        """
        now = self.clock()
        self.still = 0.0 if changed else self.still + min(now - self.looked_at, PAUSE)
        self.looked_at = now

    def note_bosses(self, pulls: Iterable[LivePull]) -> None:
        """Keep each boss of which the database holds a pull: its page is written at the end."""
        held = self.windows()
        self.bosses |= dict.fromkeys(
            pull.encounter_id for pull in pulls if pull.fight_id in held
        )

    def windows(self) -> Mapping[int, Window]:
        """The window of each pull the database holds, read again only after a load: a look that
        finds nothing to do leaves the database to others."""
        if self.held is None:
            self.held = windows_held(self.database, self.report_code)
        return self.held

    def look(self) -> tuple[LivePull, ...] | None:
        """The boss pulls the report now shows, None where it could not be read. Before the
        first answer, an error that a minute will not mend is raised: the report is private,
        or the credentials are refused."""
        variables = {"code": self.report_code}
        try:
            payload = fetching(self.client)(LIVE_FIGHTS_QUERY, variables)
        except RateLimitExceeded:
            raise
        except (WclError, IngestError, httpx.HTTPError) as error:
            if self.fights is None and not _may_pass(error):
                raise
            self.say(f"{_said(error)}; looking again in {PAUSE:.0f} s.")
            return None
        fights = payload["reportData"]["report"]["fights"]
        pulls = boss_pulls(fights, self.boss)
        if self.fights is None and not pulls:
            self.say(f"No boss pull in the report yet; looking every {LOOK:.0f} s.")
        self.fights = fights
        self.pulls = pulls
        return pulls

    def due(self, pulls: Sequence[LivePull]) -> list[LivePull]:
        """The pulls to read now: those that failed the fewest times first, so that one that
        cannot be read holds up no other, and the oldest first among them."""
        due = [
            pull
            for pull in pulls_to_read(pulls, self.before, self.windows())
            if self.tries[pull.fight_id, pull.window] < TRIES
        ]
        self.before = {pull.fight_id: pull.window for pull in pulls}
        return sorted(due, key=lambda pull: self.tries[pull.fight_id, pull.window])

    def read(self, due: Sequence[LivePull]) -> bool:
        """Fetch and load each pull of `due`. False where one could not be read, which ends the
        round, since what stopped it may well stop the next; False too where one was left
        short, which does not."""
        if not due:
            return True
        try:
            refresh_report(self.client, self.store, self.report_code)
        except RateLimitExceeded:
            raise
        except (WclError, IngestError, httpx.HTTPError) as error:
            self.say(f"{_said(error)}; looking again in {PAUSE:.0f} s.")
            return False
        fights = read_report(ReplaySource(self.store, "ours"), self.report_code)["fights"]
        whole = True
        for number, pull in enumerate(due, start=1):
            self.say(f"Reading fight {pull.fight_id}, {number} of {len(due)}.")
            failure = self.read_one(pull, fights)
            self.tries[pull.fight_id, pull.window] += 1
            if failure is not None:
                self.say_failure(pull, failure)
                return False
            if self.windows().get(pull.fight_id) != pull.window:
                self.say_short(pull)
                whole = False
        return whole

    def read_one(self, pull: LivePull, fights: list[dict[str, Any]]) -> str | None:
        """Fetch one pull and load it alone. Returns why it could not be, None where it was."""
        fight_id = pull.fight_id
        try:
            with ctrl_c():
                provision_pull(
                    self.client, self.store, self.report_code,
                    select_raid_fight(fights, fight_id),
                    rules=self.rules, reserve=self.reserve, sleep=self.rest, say=self.say,
                )
                # Forgotten whatever becomes of the load: one that leaves the pull out has
                # already deleted its earlier rows.
                self.held = None
                summary = load_into(
                    self.database, self.store, "ours", self.report_code, fight_ids=(fight_id,)
                )
        except (RateLimitExceeded, SchemaOutdated, DatabaseUnavailable):
            # None of these is the pull's doing, so none counts against it.
            raise
        except (
            WclError, httpx.HTTPError, ValueError, NotInRawStore, StoreError, OSError
        ) as error:
            return _said(error)
        except Exception as error:
            # An answer of a shape nothing foresaw. It is on disk by now, so were it to end the
            # night it would end every later start too, at the same pull.
            return f"{type(error).__name__}: {_said(error)}"
        if fight_id not in summary.loaded:
            return dict(summary.incomplete).get(fight_id, "the loader left it out")
        self.bosses[pull.encounter_id] = None
        self.on_load(summary)
        self.page_due = True
        return None

    def rest(self, seconds: float) -> None:
        """Wait for the reset, up to an hour, once the page shows what was read before it."""
        self.draw_before_a_wait()
        self.sleep(seconds)

    def draw_before_a_wait(self) -> None:
        """Write the page if one is due. One that fails, whatever the error, stays due for the
        next `draw`: it is no fault of the pull being read, and the wait goes on."""
        try:
            with ctrl_c():
                self.draw(self.pulls)
        except Exception as error:
            self.say(f"{_said(error)}; the page is tried again after the wait.")

    def say_failure(self, pull: LivePull, why: str) -> None:
        self.say(f"Fight {pull.fight_id} could not be read: {why}")
        if self.tries[pull.fight_id, pull.window] == TRIES:
            self.say(
                f"Fight {pull.fight_id} could not be read {TRIES} times: left out. `wowperf lab "
                f"provision {self.report_code} --fight {pull.fight_id}` tries it again."
            )

    def say_short(self, pull: LivePull) -> None:
        """A pull is fetched over the window the whole fight list gives, which may lag behind
        the live one. It stays due until its tries are spent."""
        if self.tries[pull.fight_id, pull.window] < TRIES:
            self.say(
                f"Fight {pull.fight_id} was read over another window than the live list gives, "
                "so it may be short; reading it again."
            )
        else:
            self.say(
                f"Fight {pull.fight_id} is still short after {TRIES} readings: `wowperf lab "
                f"provision {self.report_code} --fight {pull.fight_id}` reads it again."
            )

    def draw(self, pulls: Sequence[LivePull]) -> None:
        """Write the page of the last pull's boss, once anything new was read. A page refused,
        as by a note that breaks a rule, is tried at each look, and why is said once."""
        held = self.windows()
        shown = [pull.encounter_id for pull in pulls if pull.fight_id in held]
        if not self.page_due or not shown:
            return
        # A load that replaced a mechanic's tables also brings in pulls whose turn has not come.
        self.bosses[shown[-1]] = None
        try:
            written = write_night_page(
                self.database, self.report_code, shown[-1], self.out, is_over=False
            )
        except ValueError as error:
            if str(error) != self.refusal:
                self.say(str(error))
            self.refusal = str(error)
            return
        self.page_due = False
        self.refusal = None
        self.say(f"Page written to {written.path}")

    def close(self) -> Exception | None:
        """Write each boss's page as `lab night` writes it, now that the night is over, and name
        each pull the last look showed in progress.

        No boss's page holds up another's. Returns the first error nothing foresaw, for the
        caller to raise.
        """
        unforeseen: Exception | None = None
        for boss in self.bosses:
            try:
                with ctrl_c():
                    written = write_night_page(self.database, self.report_code, boss, self.out)
            except Exception as error:
                self.say(
                    f"{_said(error)}; `wowperf lab night {self.report_code} --boss {boss}` "
                    "writes it."
                )
                if not isinstance(error, (StoreError, ValueError, OSError)):
                    unforeseen = unforeseen or error
            else:
                self.say(f"Page of the night written to {written.path}")
        for pull in self.pulls:
            if pull.in_progress:
                self.say(
                    f"Fight {pull.fight_id} was still in progress at the last look: `wowperf lab "
                    f"provision {self.report_code} --fight {pull.fight_id}` reads it once it is "
                    "over."
                )
        return unforeseen


def _silent(_: object) -> None:
    return None


def follow_report(
    client: WclClient,
    store: RawStore,
    database: Path,
    report_code: str,
    out: Path,
    *,
    boss: int | None = None,
    reserve: float = DEFAULT_RESERVE,
    quiet: float = QUIET,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    say: Callable[[str], None] = _silent,
    on_load: Callable[[LoadSummary], None] = _silent,
) -> None:
    """Follow one of our reports while it is being logged: read each boss pull into the raw
    store and the database once it is over, and write the night page after each.

    Goes on until the report has not changed for `quiet` seconds, or until Ctrl+C. An error a
    followed night can outlive is said and waited out (design `2026-12-25-lab-follow-design.md`
    section 4.4); any other is raised. However it ends, each boss's page is written a last time
    as an ordinary one; a second Ctrl+C leaves the page as it was.

    `boss` follows one alone. `reserve` is the share of the hourly budget left unspent. `say`
    hears each line, and `on_load` what each load that took a pull in did.
    """
    follower = _Follower(
        client, store, database, report_code, out, boss=boss, reserve=reserve, quiet=quiet,
        sleep=sleep, clock=clock, say=say, on_load=on_load,
    )
    ending: Exception | None = None
    try:
        try:
            with ctrl_c():
                follower.run()
        except Exception as error:
            ending = error
        unforeseen = follower.close()
    except KeyboardInterrupt:
        say("Stopping, once the page of the night is written; Ctrl+C again leaves it.")
        unforeseen = follower.close()
    error_to_raise = ending or unforeseen
    if error_to_raise is not None:
        raise error_to_raise

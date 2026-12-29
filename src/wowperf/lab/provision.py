# ABOUTME: Fetches whole raid nights into the raw store, pull by pull, within the hourly budget.
# ABOUTME: Drives the core's own encounter assembly, so the store holds exactly what it replays.

import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from typing import Any, NamedTuple

from wowperf.adapters.wcl.answers import require_lists
from wowperf.adapters.wcl.client import (
    CYCLE_SECONDS,
    RESET_MARGIN_SECONDS,
    RateLimit,
    RateLimitExceeded,
)
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.ingest import IngestError, boss_fights, select_raid_fight
from wowperf.adapters.wcl.loadouts import listed_players
from wowperf.adapters.wcl.pagination import Execute, fetch_all_events
from wowperf.adapters.wcl.queries import (
    ABILITIES_QUERY,
    ACTORS_QUERY,
    AURA_TABLE_QUERY,
    CASTS_QUERY,
    DAMAGE_DONE_PLACES_QUERY,
    DAMAGE_DONE_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DEATHS_QUERY,
    ENEMY_BUFFS_QUERY,
    ENEMY_CAST_POSITIONS_QUERY,
    ENEMY_CASTS_QUERY,
    ENEMY_DEATHS_QUERY,
    ENEMY_DEBUFFS_QUERY,
    FIGHTS_QUERY,
    HEALING_QUERY,
    INTERRUPTS_QUERY,
    PLAYER_BUFFS_QUERY,
    PLAYER_DEBUFFS_QUERY,
    PLAYER_DETAILS_QUERY,
    RESURRECTS_QUERY,
)
from wowperf.adapters.wcl.repository import (
    assemble_encounter,
    event_variables,
    healing_variables,
    read_report,
    require_report,
)
from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
from wowperf.lab.ceiling import (
    IN_HAND,
    OUR_PULL_POINTS,
    CeilingReached,
    Client,
    estimate,
    points_left,
)
from wowperf.lab.cheat_deaths import debuff_filter, load_cheat_deaths
from wowperf.lab.pull import Event, PullProfile, PullStreams
from wowperf.lab.raw_store import (
    NotInRawStore,
    RawEntry,
    RawStore,
    RecordingSource,
    ReplaySource,
    Side,
)

DEFAULT_RESERVE = 0.2
"""Share of the hourly budget provisioning leaves unspent: 720 of 3600 (design section 7.3).

It keeps a command run by hand possible while a night is being fetched."""


class ProvisionOutcome(NamedTuple):
    """The pulls a run was to provision, how many responses it fetched to do it, and the pulls
    among them it left out under its ceiling in points."""

    pulls: tuple[int, ...]
    fetched: int
    left: tuple[int, ...] = ()


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _silent(_: str) -> None:
    return None


def fetching(client: Client) -> Execute:
    """The network as a payload source, refusing a null report or a malformed answer before it
    is stored: every later run reads the raw store first, so one kept would be read for ever."""

    def fetch(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        payload = client.execute(query, variables)
        require_report(payload, variables)
        require_lists(query, variables, payload)
        if query == PLAYER_DETAILS_QUERY and not listed_players(payload):
            raise WclError(
                f"Warcraft Logs answered PlayerDetails for fight {variables['fightId']} without "
                "any player; the answer was not stored, so the next run asks for it again"
            )
        return payload

    return fetch


OURS = PullProfile(
    skip=frozenset(), auras=True, fresh_report=True, mechanics=True, cheat_deaths=True
)
"""A pull of ours: everything, and what each mechanic asks for. A night of ours can be logged
further, so its report is read afresh on every run."""

REFERENCE = PullProfile(
    skip=frozenset({"report_rankings", "talents", "damage_graph", "healing"}),
    auras=False,
    fresh_report=False,
    mechanics=False,
    cheat_deaths=False,
)
"""A kill of another guild: no aura table, no healing, no report rankings, no talents of the
core's own request, no damage graph and no mechanic's request, which only the findings, the
defensive states and, on our own pulls, the mechanics with tables read. Nor the players' cheat
deaths: no page sets ours beside theirs. A logged kill does not change: its report is read
once."""

PROFILES: dict[Side, PullProfile] = {"ours": OURS, "others": REFERENCE}
"""The profile follows the side, so the provisioner and the loader can never disagree."""


# The streams the lab keeps rows of that are read over the pull's whole window.
# Healing is read per death instead, over the requests the core's assembly makes.
WINDOW_QUERIES = (
    CASTS_QUERY,
    ENEMY_CASTS_QUERY,
    DEATHS_QUERY,
    INTERRUPTS_QUERY,
    RESURRECTS_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    ENEMY_DEATHS_QUERY,
)

ON_DEMAND: dict[str, str | None] = {
    DAMAGE_DONE_PLACES_QUERY: DAMAGE_DONE_QUERY,
    ENEMY_BUFFS_QUERY: None,
}
"""What provisioning a pull does not pay for, though a load reads it where it is: the places of
the enemies on a pull that holds its damage without them, and the enemies' buffs on any pull.
`lab enemies` fetches both (design `2026-12-29-lab-strat-queries-design.md` section 5)."""

# The two streams a pull's bands are paired from (`lab/bands.py`), read over the pull's whole
# window on our pulls and on the kills of other guilds alike. Not among `WINDOW_QUERIES`: a
# pull fetched before the lab asked for them is whole without them.
UPKEEP_QUERIES = (ENEMY_DEBUFFS_QUERY, PLAYER_BUFFS_QUERY)


def report_actors(source: Execute, report_code: str) -> list[dict[str, Any]]:
    """Every actor of the report, typed: players, pets with their owner, NPCs with their
    game id. The fight list carries none of the three (wcl-api skill, "What the damage-done
    stream sums to"), so the adds and the pets are read here."""
    payload = source(ACTORS_QUERY, {"code": report_code})
    report = (payload.get("reportData") or {}).get("report") or {}
    actors = (report.get("masterData") or {}).get("actors")
    if not isinstance(actors, list):
        raise IngestError(f"Report {report_code}'s actor list came back without its actors")
    return actors


def _mechanic_answers(
    source: Execute, report_code: str, fight: dict[str, Any], rules: BossRules
) -> tuple[dict[str, dict[str, list[Event]]], dict[str, str]]:
    """What each mechanic that stores rows of the pull asked for, by its name; and, for each one
    the raw store cannot answer, why. A pull fetched before a mechanic existed holds no answer
    to it, and is whole without it (design `2026-12-22-lab-any-boss-design.md` section 5.1). The
    provisioner's source fetches what the store lacks, so it leaves none unanswered."""
    answers: dict[str, dict[str, list[Event]]] = {}
    unanswered: dict[str, str] = {}
    for mechanic, rule in rules.readings_for(int(fight["encounterID"]), int(fight["difficulty"])):
        if not mechanic.tables:
            continue
        try:
            answers[mechanic.name] = {
                request.name: fetch_all_events(source, request.query, request.variables)
                for request in mechanic.requests(rule, report_code, fight)
            }
        except NotInRawStore as error:
            unanswered[mechanic.name] = str(error)
    return answers, unanswered


def _upkeep(source: Execute, window: dict[str, Any]) -> dict[str, list[Event]] | None:
    """The pull's debuffs on enemies and its buffs, by query, or None when the raw store
    lacks any page of either: a pull fetched before the lab asked for them holds neither, a
    fetch stopped partway holds a part, and the pull is whole without them all the same
    (design `2026-12-25-lab-player-page-design.md` section 7.3). One stream alone is not
    kept: the pull's bands are read together or not at all. The provisioner's source fetches
    what the store lacks, so it never answers None."""
    try:
        return {query: fetch_all_events(source, query, window) for query in UPKEEP_QUERIES}
    except NotInRawStore:
        return None


def _enemy_places(source: Execute, window: dict[str, Any]) -> list[Event] | None:
    """The enemies' casts with the place of each caster, or None when the raw store lacks any
    page of them: a pull fetched before the lab asked for them holds none, and is whole without
    them (design `2026-12-27-lab-caster-places-design.md` section 4). Read apart from the
    buffs, so that a pull lacking either keeps the other. The provisioner's source fetches what
    the store lacks, so it never answers None."""
    try:
        return fetch_all_events(source, ENEMY_CAST_POSITIONS_QUERY, window)
    except NotInRawStore:
        return None


def _damage_done(source: Execute, window: dict[str, Any]) -> list[Event]:
    """Every hit our side dealt, with the place of its target, or without on a pull that holds
    the stream as it was asked for before. The rows are the same, the place apart, measured on
    one kill on 2026-12-29. A pull that holds neither whole lacks the one it would be asked for."""
    try:
        return fetch_all_events(source, DAMAGE_DONE_PLACES_QUERY, window)
    except NotInRawStore as lacking:
        try:
            return fetch_all_events(source, DAMAGE_DONE_QUERY, window)
        except NotInRawStore:
            raise lacking from None


def _enemy_buffs(source: Execute, window: dict[str, Any]) -> list[Event] | None:
    """The buffs on the enemies, or None when the raw store lacks any page of them, as it does
    for every pull `lab enemies` was not asked about: the pull is whole without them."""
    try:
        return fetch_all_events(source, ENEMY_BUFFS_QUERY, window)
    except NotInRawStore:
        return None


def _cheat_deaths(source: Execute, window: dict[str, Any]) -> list[Event] | None:
    """The players' debuffs that say a cheat death triggered, or None when the raw store lacks
    them: a pull fetched before the lab asked for them, or before the list named one of those
    debuffs, is whole without them. The provisioner's source fetches what the store lacks, so it
    never answers None."""
    variables = {**window, "filter": debuff_filter(load_cheat_deaths())}
    try:
        return fetch_all_events(source, PLAYER_DEBUFFS_QUERY, variables)
    except NotInRawStore:
        return None


def details_variables(report_code: str, fight_id: int) -> dict[str, Any]:
    """What a pull's players' details are asked with."""
    return {"code": report_code, "fightId": fight_id}


def _details(source: Execute, report_code: str, fight_id: int) -> dict[str, Any] | None:
    """The players' details, their talents and stats, or None when the raw store lacks them: a
    pull fetched before the lab asked for them is whole without them (design
    `2026-12-29-lab-builds-design.md` section 5.1). The provisioner's source fetches what the
    store lacks, so it never answers None."""
    try:
        return source(PLAYER_DETAILS_QUERY, details_variables(report_code, fight_id))
    except NotInRawStore:
        return None


def fetch_pull(
    source: Execute,
    report_code: str,
    fight_id: int,
    profile: PullProfile = OURS,
    *,
    rules: BossRules,
) -> PullStreams:
    """Ask `source` for everything one pull needs: the core's streams, then the lab's own.

    The one definition of a whole pull. The provisioner fetches through it and
    the loader replays it from the raw store, so a pull is complete exactly when
    every request it makes, by query text and variables, has its answer on disk,
    save six kinds a pull is whole without: a mechanic's (`_mechanic_answers`),
    the debuffs on enemies and the buffs (`_upkeep`), the places of the enemies'
    casters (`_enemy_places`), the buffs on the enemies (`_enemy_buffs`), what the
    cheat deaths are read from (`_cheat_deaths`) and the players' details
    (`_details`). The damage we dealt has its
    answer with the enemies' places or without them (`_damage_done`). The core's streams are asked
    for twice, once by the assembly and once for the lab's rows; the provisioner's
    recording answers the second from what the first fetched, so the network is
    asked once. `profile` leaves parts out.
    `rules` says which mechanics read the pull's boss at its difficulty, and each asks
    for its own streams; a profile without mechanics asks for none of them.
    The debuffs on enemies, the buffs, the casters' places and the players' details are asked
    for on every profile. The cheat deaths are said with who had one and with the buffs that say
    the rest, so a pull lacking its details or its buffs has none.
    """
    loaded = assemble_encounter(source, report_code, fight_id, skip=profile.skip)
    fight = select_raid_fight(read_report(source, report_code)["fights"], fight_id)
    window = event_variables(report_code, fight)
    actors = report_actors(source, report_code)
    events = {query: fetch_all_events(source, query, window) for query in WINDOW_QUERIES}
    events[DAMAGE_DONE_QUERY] = _damage_done(source, window)
    upkeep = _upkeep(source, window)
    enemy_places = _enemy_places(source, window)
    enemy_buffs = _enemy_buffs(source, window)
    cheated = _cheat_deaths(source, window) if profile.cheat_deaths else None
    details = _details(source, report_code, fight_id)
    answers, unanswered = (
        _mechanic_answers(source, report_code, fight, rules) if profile.mechanics else ({}, {})
    )
    events[HEALING_QUERY] = (
        [
            event
            for variables in healing_variables(report_code, fight_id, loaded.deaths)
            for event in fetch_all_events(source, HEALING_QUERY, variables)
        ]
        if profile.healing
        else []
    )
    auras = (
        {
            player.actor_id: source(
                AURA_TABLE_QUERY,
                {"code": report_code, "fightId": fight_id, "actorId": player.actor_id},
            )
            for player in loaded.encounter.players
        }
        if profile.auras
        else {}
    )
    return PullStreams(
        loaded, events, auras, actors, profile, answers, unanswered, upkeep, enemy_places,
        enemy_buffs, cheated if upkeep is not None and details is not None else None, details,
    )


def seconds_to_reset(reading: RateLimit | None) -> float:
    """How long to wait for the reset a reading names, past it by the client's margin.

    With no reading to count from, a whole cycle: the one wait sure to cross a
    reset, as `WclClient` itself reasons. Takes the reading rather than the
    client, so a caller that has just judged one reading waits on that same one.
    """
    remaining = float(reading.points_reset_in) if reading is not None else CYCLE_SECONDS
    return remaining + RESET_MARGIN_SECONDS


def wait_for_reserve(
    client: Client,
    reserve: float,
    sleep: Callable[[float], None],
    say: Callable[[str], None],
) -> None:
    """Wait for the reset when the hour's spend has reached the reserve, and say so."""
    reading = client.last_quota
    if reading is None:
        return
    if reading.points_spent_this_hour < reading.limit_per_hour * (1 - reserve):
        return
    seconds = seconds_to_reset(reading)
    say(
        f"{reading.points_spent_this_hour:.0f} of {reading.limit_per_hour} points spent this "
        f"hour, the {reserve:.0%} reserve reached; waiting {seconds:.0f} s for the reset."
    )
    sleep(seconds)


def refresh_report(
    client: Client,
    store: RawStore,
    report_code: str,
    *,
    side: Side = "ours",
    now: Callable[[], datetime] = _utc_now,
) -> int:
    """Read the report's fight list, ability names and actors into the raw store, and say how
    many answers that fetched: every one of ours, and of another guild's only what the store
    lacks."""
    fetch = fetching(client)
    fetched = 0
    for query in (FIGHTS_QUERY, ABILITIES_QUERY, ACTORS_QUERY):
        variables = {"code": report_code}
        if not PROFILES[side].fresh_report and store.lookup(side, query, variables) is not None:
            continue
        fetched_at = now().isoformat(timespec="seconds")
        store.replace(side, RawEntry(query, variables, fetch(query, variables), fetched_at))
        fetched += 1
    return fetched


def provision_pull(
    client: Client,
    store: RawStore,
    report_code: str,
    fight: dict[str, Any],
    *,
    rules: BossRules,
    side: Side = "ours",
    reserve: float = DEFAULT_RESERVE,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = _silent,
    now: Callable[[], datetime] = _utc_now,
) -> int:
    """Fetch one pull into the raw store, `fight` being its row of the report's fight list, and
    say how many answers that took.

    A stream already on disk is replayed rather than fetched, unless the store does not say that
    the pull was fetched over the window the fight list now gives. Another window means it had
    not ended; none means it was stopped early, or lost the stream that says it. Its aura
    tables, talents and report rankings, asked for without the pull's end, could then be cut
    short for good, so it is fetched whole, and what it held is dropped.

    A pull the API refuses, after the client's own waits, waits for the reset and is asked for
    once more, fetching only what had not yet arrived. One that stops partway, refused again or
    failing any other way, has what it fetched committed before the error goes on: it is not
    done, and the loader names it incomplete, or loads it without its mechanic or its bands
    where those are all it lacks. The next run fetches only what it still lacks, or the whole
    pull where it stopped before any answer said over which window it was fetched.
    A malformed answer is not part of what it fetched, so that the next run asks for it again.
    """
    fight_id = int(fight["id"])
    profile = PROFILES[side]
    wait_for_reserve(client, reserve, sleep, say)
    window = event_variables(report_code, fight)
    stored = store.window(side, report_code, fight_id)
    moved = store.directory(side, report_code, fight_id).is_dir() and stored != (
        window["startTime"], window["endTime"]
    )
    if moved:
        found = (
            "was left without the stream that says when it ended"
            if stored is None
            else "was fetched before it ended"
        )
        say(f"Fight {fight_id} {found}; fetching it whole again.")
    # One recording for the pull, asked again on a retry: what arrived before
    # the refusal is served from what it holds, so a retry that follows an
    # hour's wait pays only for what is still missing.
    source = RecordingSource(
        store, side, fetching(client), now, afresh=(report_code, fight_id) if moved else None,
        unless=ON_DEMAND,
    )
    return record_pull(
        client, source, fight_id,
        lambda: fetch_pull(source, report_code, fight_id, profile, rules=rules), sleep, say,
    )


def record_pull(
    client: Client,
    source: RecordingSource,
    fight_id: int,
    ask: Callable[[], object],
    sleep: Callable[[float], None],
    say: Callable[[str], None],
) -> int:
    """Ask for what a pull needs through its recording, commit what arrived, and say how many
    answers that was. Refused for quota, it waits for the reset and asks once more."""
    try:
        try:
            ask()
        except RateLimitExceeded:
            seconds = seconds_to_reset(client.last_quota)
            say(
                f"Fight {fight_id} was refused for quota; waiting {seconds:.0f} s for the "
                "reset, then fetching what is still missing."
            )
            sleep(seconds)
            ask()
    finally:
        # Committed even when the pull failed: what arrived was paid for. The
        # loader says what such a pull lacks, and the next run completes it.
        count = source.commit()
    say(f"Fight {fight_id}: {count} responses fetched.")
    return count


def pull_estimate(side: Side, fight: dict[str, Any]) -> float:
    """The points one pull should cost to fetch whole, `fight` being its row of the fight list:
    another guild's by its length, on the lean profile, and ours by the pull, since most of
    what ours costs follows its players and its deaths."""
    if side == "ours":
        return OUR_PULL_POINTS
    return estimate(float(fight["endTime"]) - float(fight["startTime"]))


def pull_here(store: RawStore, side: Side, report_code: str, fight: dict[str, Any]) -> bool:
    """Whether the raw store holds the pull over the window the fight list gives it: such a
    pull is asked only for what it lacks."""
    window = event_variables(report_code, fight)
    return store.window(side, report_code, int(fight["id"])) == (
        window["startTime"], window["endTime"]
    )


def provision_report(
    client: Client,
    store: RawStore,
    report_code: str,
    *,
    fight_ids: Sequence[int] = (),
    side: Side = "ours",
    leaving_out: bool = False,
    reserve: float = DEFAULT_RESERVE,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = _silent,
    now: Callable[[], datetime] = _utc_now,
) -> ProvisionOutcome:
    """Fetch every boss pull of a report, or the named ones, into the raw store.

    The side's profile (`PROFILES`) says what a pull fetches. On our side the
    fight list, the ability names and the actors are read afresh on every run,
    so a pull logged since the last one is found with its adds; another guild's
    logged kill does not change, so its report's are read once (`refresh_report`).
    Each pull is committed whole once it has arrived (`provision_pull`). One refused
    for quota, waited for and refused again stops the run, and every pull committed
    before it stays on disk.

    With `leaving_out`, under a ceiling in points, a pull to fetch whole whose estimate
    (`pull_estimate`) does not fit in what is left is left out, and so is one that reaches the
    ceiling partway, which keeps on disk what had arrived; the pulls after it are still tried,
    since one already here may ask for nothing. Without it the ceiling's refusal goes on to the
    caller, as `fetch_kills` expects, which counts its kills itself. The report's own lists are
    read before any pull is judged, and a ceiling they reach stops the run either way.
    """
    # Read before anything is fetched, so that a broken boss file costs nothing. No
    # mechanic with tables reads another guild's kill, so its provision does not read the files; the
    # draw that fetches it reads the whole catalogue before the board (`draw_references`).
    rules = load_boss_rules() if PROFILES[side].mechanics else NO_BOSS_RULES
    fetched = refresh_report(client, store, report_code, side=side, now=now)

    fights = read_report(ReplaySource(store, side), report_code)["fights"]
    pulls = tuple(fight_ids) or tuple(int(fight["id"]) for fight in boss_fights(fights))
    left: list[int] = []
    for fight in [select_raid_fight(fights, fight_id) for fight_id in pulls]:
        if (
            leaving_out
            and not pull_here(store, side, report_code, fight)
            and pull_estimate(side, fight) > points_left(client) - IN_HAND
        ):
            left.append(int(fight["id"]))
            continue
        try:
            fetched += provision_pull(
                client, store, report_code, fight, rules=rules, side=side, reserve=reserve,
                sleep=sleep, say=say, now=now,
            )
        except CeilingReached:
            if not leaving_out:
                raise
            left.append(int(fight["id"]))
    return ProvisionOutcome(pulls, fetched, tuple(left))


def provision_theirs(
    client: Client,
    store: RawStore,
    report_code: str,
    fight_ids: Sequence[int],
    *,
    leaving_out: bool = False,
    reserve: float = DEFAULT_RESERVE,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = _silent,
    now: Callable[[], datetime] = _utc_now,
) -> ProvisionOutcome:
    """Fetch the pulls named of another guild's report, on the side and the profile of other
    guilds' kills (`provision_report`).

    No draw of a kill board chose them, so each is kept apart from what our nights are read
    against, as a character's kills are: a stored board page that names one would else make it
    a reference kill. One that was here already stays as it was, since a draw may have chosen
    it. However the run ended: a pull stopped partway is found here by the next one.
    """
    new = [
        fight_id for fight_id in fight_ids
        if store.window("others", report_code, fight_id) is None
    ]
    try:
        return provision_report(
            client, store, report_code, fight_ids=fight_ids, side="others",
            leaving_out=leaving_out, reserve=reserve, sleep=sleep, say=say, now=now,
        )
    finally:
        for fight_id in new:
            store.set_apart(report_code, fight_id, apart=True)

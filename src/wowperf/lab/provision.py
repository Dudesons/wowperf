# ABOUTME: Fetches whole raid nights into the raw store, pull by pull, within the hourly budget.
# ABOUTME: Drives the core's own encounter assembly, so the store holds exactly what it replays.

import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from typing import Any, NamedTuple

from wowperf.adapters.wcl.client import (
    CYCLE_SECONDS,
    RESET_MARGIN_SECONDS,
    RateLimit,
    RateLimitExceeded,
    WclClient,
)
from wowperf.adapters.wcl.ingest import IngestError, boss_fights, select_raid_fight
from wowperf.adapters.wcl.pagination import Execute, fetch_all_events
from wowperf.adapters.wcl.queries import (
    ABILITIES_QUERY,
    ACTORS_QUERY,
    AURA_TABLE_QUERY,
    CASTS_QUERY,
    DAMAGE_DONE_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DEATHS_QUERY,
    ENEMY_CASTS_QUERY,
    ENEMY_DEATHS_QUERY,
    FIGHTS_QUERY,
    HEALING_QUERY,
    INTERRUPTS_QUERY,
    PLAYER_DEBUFFS_QUERY,
    RESURRECTS_QUERY,
)
from wowperf.adapters.wcl.repository import (
    AssemblyPart,
    assemble_encounter,
    event_variables,
    healing_variables,
    read_report,
    require_report,
)
from wowperf.domain.encounter import LoadedEncounter
from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
from wowperf.lab.mechanics.eggs.rules import egg_filter
from wowperf.lab.raw_store import RawEntry, RawStore, RecordingSource, ReplaySource, Side

DEFAULT_RESERVE = 0.2
"""Share of the hourly budget provisioning leaves unspent: 720 of 3600 (design section 7.3).

It keeps a command run by hand possible while a night is being fetched."""


class ProvisionOutcome(NamedTuple):
    """The pulls a run provisioned, and how many responses it fetched to do it."""

    pulls: tuple[int, ...]
    fetched: int


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _silent(_: str) -> None:
    return None


def _fetching(client: WclClient) -> Execute:
    """The network as a payload source, refusing a null report before it is stored."""

    def fetch(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        payload = client.execute(query, variables)
        require_report(payload, variables)
        return payload

    return fetch


class PullProfile(NamedTuple):
    """What one pull fetches beyond the streams every pull needs (design
    `2026-12-21-lab-references-design.md` section 5.2).

    `skip` names the parts of the core's assembly left out; a skipped `healing`
    leaves out the lab's own healing rows too, which replay the same requests.
    `auras` asks for one aura table per player. `fresh_report` reads the
    report's fight list, abilities and actors again on every run. `debuffs` asks
    for the players' debuffs an egg is read from, on a boss whose file
    in `data/lab/bosses/` names them (design `2026-12-22-lab-eggs-design.md`
    section 4.1).
    """

    skip: frozenset[AssemblyPart]
    auras: bool
    fresh_report: bool
    debuffs: bool

    @property
    def healing(self) -> bool:
        return "healing" not in self.skip

    @property
    def judged(self) -> bool:
        """Whether the core's findings and the defensive states can be read: both read
        the healing and the auras."""
        return self.auras and self.healing


OURS = PullProfile(skip=frozenset(), auras=True, fresh_report=True, debuffs=True)
"""A pull of ours: everything, as before the references existed, and the eggs' debuffs. A
night of ours can be logged further, so its report is read afresh on every run."""

REFERENCE = PullProfile(
    skip=frozenset({"report_rankings", "talents", "damage_graph", "healing"}),
    auras=False,
    fresh_report=False,
    debuffs=False,
)
"""A kill of another guild: no aura table, no healing, no report rankings, no talents, no
damage graph and no debuffs, which only the findings, the defensive states and the eggs of
our own players read. A logged kill does not change, so its report is read once."""

PROFILES: dict[Side, PullProfile] = {"ours": OURS, "others": REFERENCE}
"""The profile follows the side, so the provisioner and the loader can never disagree."""


class PullStreams(NamedTuple):
    """What one pull's requests answered, in the shape the loader reads it.

    `events` holds, for each query the lab keeps rows of, every event it
    answered, in the order its pages and windows were asked for. `auras` holds
    each player's aura table, by actor id. `actors` is the report's actor list,
    the same for every pull of it. `profile` says what was asked for.
    """

    loaded: LoadedEncounter
    events: dict[str, list[dict[str, Any]]]
    auras: dict[int, dict[str, Any]]
    actors: list[dict[str, Any]]
    profile: PullProfile


# The streams the lab keeps rows of that are read over the pull's whole window.
# Healing is read per death instead, over the requests the core's assembly makes.
WINDOW_QUERIES = (
    CASTS_QUERY,
    ENEMY_CASTS_QUERY,
    DEATHS_QUERY,
    INTERRUPTS_QUERY,
    RESURRECTS_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DAMAGE_DONE_QUERY,
    ENEMY_DEATHS_QUERY,
)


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


def debuff_request(
    report_code: str, fight: dict[str, Any], profile: PullProfile, rules: BossRules
) -> dict[str, Any] | None:
    """The variables of the one debuff request a pull makes, or None for a pull that makes
    none: another guild's, one on a boss `rules` holds no eggs for, or at a difficulty they
    were not checked against.

    The one place that decides it, so that the provisioner and the loader, which both
    fetch through `fetch_pull`, ask for the same request and find the same answer.
    """
    if not profile.debuffs:
        return None
    rule = rules.eggs_at(int(fight["encounterID"]), int(fight["difficulty"]))
    if rule is None:
        return None
    return {**event_variables(report_code, fight), "filter": egg_filter(rule)}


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
    every request it makes, by query text and variables, has its answer on disk.
    The core's streams are asked for twice, once by the assembly and once for
    the lab's rows; the provisioner's recording answers the second from what the
    first fetched, so the network is asked once. `profile` leaves parts out.
    `rules` names the abilities the debuff request filters on; with no eggs for the
    pull's boss at its difficulty, or on a profile without debuffs, it is not made, and
    the pull's debuff stream is empty.
    """
    loaded = assemble_encounter(source, report_code, fight_id, skip=profile.skip)
    fight = select_raid_fight(read_report(source, report_code)["fights"], fight_id)
    window = event_variables(report_code, fight)
    actors = report_actors(source, report_code)
    events = {query: fetch_all_events(source, query, window) for query in WINDOW_QUERIES}
    debuffs = debuff_request(report_code, fight, profile, rules)
    events[PLAYER_DEBUFFS_QUERY] = (
        [] if debuffs is None else fetch_all_events(source, PLAYER_DEBUFFS_QUERY, debuffs)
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
    return PullStreams(loaded, events, auras, actors, profile)


def _seconds_to_reset(reading: RateLimit | None) -> float:
    """How long to wait for the reset a reading names, past it by the client's margin.

    With no reading to count from, a whole cycle: the one wait sure to cross a
    reset, as `WclClient` itself reasons. Takes the reading rather than the
    client, so a caller that has just judged one reading waits on that same one.
    """
    remaining = float(reading.points_reset_in) if reading is not None else CYCLE_SECONDS
    return remaining + RESET_MARGIN_SECONDS


def wait_for_reserve(
    client: WclClient,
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
    seconds = _seconds_to_reset(reading)
    say(
        f"{reading.points_spent_this_hour:.0f} of {reading.limit_per_hour} points spent this "
        f"hour, the {reserve:.0%} reserve reached; waiting {seconds:.0f} s for the reset."
    )
    sleep(seconds)


def provision_report(
    client: WclClient,
    store: RawStore,
    report_code: str,
    *,
    fight_ids: Sequence[int] = (),
    side: Side = "ours",
    reserve: float = DEFAULT_RESERVE,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = _silent,
    now: Callable[[], datetime] = _utc_now,
) -> ProvisionOutcome:
    """Fetch every boss pull of a report, or the named ones, into the raw store.

    The side's profile (`PROFILES`) says what a pull fetches. On our side the
    fight list, the ability names and the actors are read afresh on every run,
    so a pull logged since the last one is found with its adds; another guild's
    logged kill does not change, so its report's are read once. Every other
    stream already on disk is replayed rather than fetched. A pull is committed
    whole once it has arrived. A pull the API refuses, after the client's own waits, waits for the
    reset and is asked for once more, fetching only what had not yet arrived;
    refused again, the run stops, and every pull committed before it stays on
    disk. A pull that stops partway, refused or failing any other way, has what
    it fetched committed before the error goes on: it is not done, so the loader
    names it incomplete, and the next run fetches only what it still lacks.
    """
    profile = PROFILES[side]
    # Read before anything is fetched, so that a broken boss file costs nothing. Another
    # guild's kill asks for no debuff, so its provision does not read the files; the draw
    # that fetches it reads the whole catalogue before the board (`draw_references`).
    rules = load_boss_rules() if profile.debuffs else NO_BOSS_RULES
    fetch = _fetching(client)
    fetched = 0
    for query in (FIGHTS_QUERY, ABILITIES_QUERY, ACTORS_QUERY):
        variables = {"code": report_code}
        if not profile.fresh_report and store.lookup(side, query, variables) is not None:
            continue
        fetched_at = now().isoformat(timespec="seconds")
        store.replace(side, RawEntry(query, variables, fetch(query, variables), fetched_at))
        fetched += 1

    fights = read_report(ReplaySource(store, side), report_code)["fights"]
    pulls = tuple(fight_ids) or tuple(int(fight["id"]) for fight in boss_fights(fights))
    for fight_id in pulls:
        select_raid_fight(fights, fight_id)

    for fight_id in pulls:
        wait_for_reserve(client, reserve, sleep, say)
        # One recording for the pull, asked again on a retry: what arrived before
        # the refusal is served from what it holds, so a retry that follows an
        # hour's wait pays only for what is still missing.
        source = RecordingSource(store, side, fetch, now)
        try:
            try:
                fetch_pull(source, report_code, fight_id, profile, rules=rules)
            except RateLimitExceeded:
                seconds = _seconds_to_reset(client.last_quota)
                say(
                    f"Fight {fight_id} was refused for quota; waiting {seconds:.0f} s for the "
                    "reset, then fetching what is still missing."
                )
                sleep(seconds)
                fetch_pull(source, report_code, fight_id, profile, rules=rules)
        finally:
            # Committed even when the pull failed: what arrived was paid for. The
            # loader names such a pull incomplete, and the next run fetches only
            # what it still lacks.
            count = source.commit()
        say(f"Fight {fight_id}: {count} responses fetched.")
        fetched += count
    return ProvisionOutcome(pulls, fetched)

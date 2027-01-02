# ABOUTME: Command-line entry point; the driving adapter that wires ports to implementations.
# ABOUTME: Holds no analysis logic, only construction, argument handling and output.

import csv
import functools
import json
import math
import os
import sys
import time
from collections import Counter
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, NamedTuple, NoReturn

import httpx
import typer

from wowperf.adapters.cache.disk import DiskCache, cache_key
from wowperf.adapters.cache.scan import scan_cache
from wowperf.adapters.config.dotenv import apply_dotenv
from wowperf.adapters.config.toml import (
    load_aura_groups,
    load_consumable_buffs,
    load_consumables,
    load_defensives,
    load_externals,
    load_raid_cooldowns_given_back,
    load_roles,
    load_saving_tools,
    load_season_data,
    load_self_resurrections,
    load_slot_names,
    load_throughput_cooldowns,
)
from wowperf.adapters.render.html import (
    render,
    render_character,
    render_night,
    render_progression,
    render_raid,
)
from wowperf.adapters.render.icons import CdnIcons
from wowperf.adapters.wcl.ability_tables import build_ability_taken_rows
from wowperf.adapters.wcl.auth import TokenProvider
from wowperf.adapters.wcl.character_repository import WclCharacterRepository
from wowperf.adapters.wcl.character_runs import build_ranked_runs, build_zone
from wowperf.adapters.wcl.client import (
    CYCLE_SECONDS,
    TIMEOUT_PAUSE_SECONDS,
    TIMEOUT_RETRIES,
    RateLimit,
    RateLimitExceeded,
    WclClient,
)
from wowperf.adapters.wcl.cost import CostLedger
from wowperf.adapters.wcl.damage_tables import build_target_rows
from wowperf.adapters.wcl.encounter_rankings import WclEncounterRankingRepository
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.ingest import IngestError
from wowperf.adapters.wcl.pace import load_pace_sample
from wowperf.adapters.wcl.queries import (
    ABILITY_TAKEN_TABLE_QUERY,
    DAMAGE_DONE_TARGETS_QUERY,
    ZONE_QUERY,
    character_runs_query,
)
from wowperf.adapters.wcl.ranking_repository import WclRankingRepository
from wowperf.adapters.wcl.repository import RaidReference, WclRunRepository
from wowperf.adapters.wcl.zone_list import load_zone, load_zones
from wowperf.domain.analysis.encounter_service import analyse_encounter
from wowperf.domain.analysis.night_service import analyse_night_boss
from wowperf.domain.analysis.progression_service import analyse_progression
from wowperf.domain.analysis.roster import display_names
from wowperf.domain.analysis.service import analyse
from wowperf.domain.analysis.severity import rank_raid_findings
from wowperf.domain.analysis.spikes import answers_for
from wowperf.domain.aura_groups import AuraGroups
from wowperf.domain.auras import PlayerAuras
from wowperf.domain.character.ledger import group_ledger
from wowperf.domain.character.model import (
    CharacterRun,
    CharacterSubject,
    ChosenRun,
    FailedRun,
    RankedRun,
    Zone,
)
from wowperf.domain.character.patterns import (
    CHARACTER_FINDINGS_ARE_RANKED_NOT_ADDITIVE,
    DIRECTION_RATE_FLOOR,
    DIRECTION_SHARE_FLOOR,
    MIN_DIRECTION_RUNS,
    REPEAT_MIN_RUNS,
    consistent_directions,
    repeated_judgements,
)
from wowperf.domain.character.selection import (
    LEVELS_BELOW_TOP,
    require_mythic_plus,
    select_runs,
)
from wowperf.domain.comparison.alignment import align_pulls
from wowperf.domain.comparison.key_debuffs import KeyDebuffs, key_debuffs
from wowperf.domain.comparison.measures import PlayerMeasures
from wowperf.domain.comparison.mechanics import (
    AbilityTakenRow,
    MechanicsMember,
    MechanicsSample,
    ReferenceKillRow,
    select_reference_kills,
)
from wowperf.domain.comparison.pace import PaceSample, not_fetched
from wowperf.domain.comparison.parse_axis import ParseSubject
from wowperf.domain.comparison.raid_reference import RaidParseRow
from wowperf.domain.comparison.reference import (
    REPORT_URL,
    Comparability,
    ParseRow,
    SpeedRow,
)
from wowperf.domain.comparison.sample import (
    SAMPLE_SIZE,
    ParseMember,
    ParseSample,
    SpeedMember,
    SpeedSample,
)
from wowperf.domain.comparison.service import ComparisonSubject, compare, find_player
from wowperf.domain.comparison.spells import boss_seconds
from wowperf.domain.comparison.tables import comparison_measures
from wowperf.domain.comparison.targets import TargetRow
from wowperf.domain.comparison.tempo import TempoMeasures, tempo_measures
from wowperf.domain.data_audit import (
    AuditEntry,
    audit_lines,
    by_spec,
    never_cast,
    spec_lines,
    unlisted,
    unlisted_lines,
)
from wowperf.domain.debuffs import DebuffLog
from wowperf.domain.encounter import Encounter, LoadedEncounter
from wowperf.domain.findings import Finding, quantity, rank_findings
from wowperf.domain.model import LoadedRun, Player, Run
from wowperf.domain.report.build import build_report
from wowperf.domain.report.character_build import (
    build_character_report,
    page_figures,
    run_file,
)
from wowperf.domain.report.character_opening import check_character_note, parse_character_note
from wowperf.domain.report.figures import Figure, run_figures
from wowperf.domain.report.model import ReferenceRecord, Report
from wowperf.domain.report.night_build import build_night_report
from wowperf.domain.report.note import Note
from wowperf.domain.report.opening import check_note, parse_run_note
from wowperf.domain.report.players import slugs_by_actor
from wowperf.domain.report.progression_build import build_progression_report
from wowperf.domain.report.raid_build import build_raid_report
from wowperf.domain.season import Consumables, Defensives, Externals, Roles, ThroughputCooldowns
from wowperf.domain.zones import ZoneEntry, matching_zones
from wowperf.keys.alone import alone
from wowperf.keys.chosen import choose_keys
from wowperf.keys.draw import starts
from wowperf.keys.fetch import FIRST_KEY_CEILING, LIST_POINTS, after_the_reserve, fetch_keys
from wowperf.keys.followed import NoteOpening, opening_of
from wowperf.keys.load import LoadSummary as KeysLoaded
from wowperf.keys.load import classes_played, keys_in_base, keys_to_load, load_keys
from wowperf.keys.notes import latest_note, notes_folder, parse_keys_note
from wowperf.keys.page_model import KINDS, Standing
from wowperf.keys.page_model import build_page as build_keys_page
from wowperf.keys.page_rows import page_rows_of
from wowperf.keys.pages.render import render_keys_page
from wowperf.keys.people import (
    KeyId,
    Kind,
    Person,
    file_stem,
    keep,
    read_people,
    with_key,
    write_people,
)
from wowperf.keys.purge import (
    Leaving,
    dropping,
    leaving,
    on_disk,
    references_leaving,
    remove,
)
from wowperf.keys.raw import COMPLETED_BY, is_fetched, key_files
from wowperf.keys.raw import RAW as KEYS_RAW
from wowperf.keys.raw import keys_held as keys_in
from wowperf.keys.references import (
    BOARD_POINTS,
    REFERENCE_POINTS,
    Draw,
    Fetching,
    compared_spec,
    descents,
    draw,
    drawings,
    fetch_samples,
    notices,
)
from wowperf.keys.samples import Sample, only_references, read_samples, write_samples
from wowperf.keys.streams import KEY_POINTS
from wowperf.keys.tables import open_question as open_keys
from wowperf.keys.tables import relations as key_relations
from wowperf.lab.ask import ask_for_character, ask_for_kills, ask_for_pulls
from wowperf.lab.audit import read_pressed, read_spec_casts
from wowperf.lab.bases import (
    Asks,
    Coverage,
    asks_boss,
    asks_night,
    asks_player,
    look,
    open_both,
)
from wowperf.lab.board import read_draws
from wowperf.lab.boss import write_boss_page
from wowperf.lab.bucket import BUCKET, SETTINGS, Bucket, open_bucket
from wowperf.lab.character_kills import fetch_character
from wowperf.lab.comparable import DEFAULT_COUNT
from wowperf.lab.compress import FilesDiffer, PlainFile, compress, plain_files
from wowperf.lab.enemies import fetch_enemies, read_asked
from wowperf.lab.export import Exported, export
from wowperf.lab.follow import LOOK, follow_report
from wowperf.lab.judge import load_catalogue
from wowperf.lab.level import asked_difficulty
from wowperf.lab.mirror import (
    Mirrored,
    TheirsHere,
    bring_up_to_date,
    drawing_from_mirror,
    drop_theirs,
    open_mirror,
    reading_mirror,
    theirs_in,
)
from wowperf.lab.missing_night import Known, Wanted, known_here, read_known, read_missing
from wowperf.lab.night import write_night_page
from wowperf.lab.nights import NightFacts, day_of
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan import path_of_draft, write_plan_draft
from wowperf.lab.player import write_player_page
from wowperf.lab.provision import provision_report, provision_theirs
from wowperf.lab.purge import Held, purge, read_aside, read_holdings, read_unplaced
from wowperf.lab.query import functions, relations
from wowperf.lab.raid_cooldowns import load_raid_cooldowns
from wowperf.lab.raw_store import SIDES, RawStore, Side
from wowperf.lab.records import (
    Noted,
    PurgeNotes,
    Recorded,
    Records,
    UnwritableNote,
    UnwritableRecord,
)
from wowperf.lab.references import (
    KillsOutcome,
    ReferencesOutcome,
    draw_references,
    open_ours,
    our_point_in,
    point_text,
)
from wowperf.lab.reports import (
    DEFAULT_MOST,
    DEFAULT_REPORTS,
    PAGE_POINTS,
    asking_json,
    asking_line,
    boss_line,
    list_reports,
    listing_json,
    provision_command,
    pull_lines,
    read_boss,
    reading_line,
)
from wowperf.lab.share import (
    Manifest,
    Theirs,
    UnreadableManifest,
    Withdrawn,
    clear_sending,
    finish_withdrawal,
    left_unsent,
    read_theirs,
    versions,
    withdraw,
)
from wowperf.lab.store import (
    SCHEMA_VERSION,
    LoadSummary,
    drop_loaded_as_theirs,
    load_into,
    open_question,
    open_reading,
    windows_held,
)
from wowperf.lab.strat import STRATS
from wowperf.lab.strat_page import strategy_for, write_strat_page
from wowperf.lab.strat_plan import refuse_night_of_two_plans
from wowperf.storage.budget import (
    DEFAULT_RESERVE,
    IN_HAND,
    Capped,
    CeilingReached,
    Client,
    spent,
    wait_for_reserve,
)
from wowperf.storage.database import Connection
from wowperf.storage.files import DamagedRawFile, NotInRawStore, RawFiles
from wowperf.storage.opening import DatabaseUnavailable, StoreError
from wowperf.storage.question import (
    Answer,
    Relation,
    Written,
    file_format,
    one_select,
    read_answer,
    write_answer,
)
from wowperf.urls import CharacterRef, parse_character_url, parse_report_url

app = typer.Typer(help="Analyse World of Warcraft logs and report what to improve.")
lab_app = typer.Typer(help="The raid lab: whole raid nights in a local database.")
app.add_typer(lab_app, name="lab")
keys_app = typer.Typer(help="A player's own Mythic+ keys, kept in a local database.")
app.add_typer(keys_app, name="keys")

DEFAULT_CACHE_DIR = Path("cache")
DEFAULT_LAB_DIR = Path("lab-data")
LAB_DATABASE = "lab.duckdb"
DEFAULT_KEYS_DIR = Path("keys-data")
KEYS_DATABASE = "keys.duckdb"
KEYS_PEOPLE = "people.toml"
KEYS_SAMPLES = "samples.json"
DEFAULT_KEYS_OUT = Path("out") / "keys"

REFERENCE_CACHE_SUBDIR = "references"
REFERENCE_CACHE_SECONDS = 24 * 3600.0
"""How long a leaderboard row or a reference run's responses are kept.

Long enough for the second run the analyzing-a-run skill relies on, the one that
adds a run's note or a character's, to be served from cache; short
enough that no standing store of other players' logs
accumulates (RPGLogs terms §5d). Our own run's responses never expire, but for
its report's fight list while the report can grow (`growing_report.py`). A
character's list of ranked runs is kept the same day: it changes with every key
they play, and the permanent tier would freeze it.
"""

FINDINGS_ARE_RANKED_NOT_ADDITIVE = (
    "findings are ranked by seconds_lost, not additive: compare.duration measures the "
    "gap against the median of the sample, while every other seconds_lost figure is "
    "priced against a particular run's route, so the two overlap without one "
    "containing the other; time.gap.* and compare.downtime both nest inside "
    "time.residual; deaths.single.*, deaths.chain.* and deaths.repeat.* all nest "
    "inside deaths.total; and compare.route.skipped.* overlaps the waste "
    "trash.overage already reports"
)
"""Why the seconds in this file must never be summed.

Every containment this names is one the report also relies on, in
`report.build.NESTS_INSIDE`; the two are held in step by
`test_cli.test_the_warning_names_exactly_the_nestings_the_report_draws`.
"""

RAID_FINDINGS_ARE_RANKED_NOT_ADDITIVE = (
    "findings are ranked by severity, and their seconds are not additive: "
    "deaths.single.*, deaths.chain.* and deaths.repeat.* all nest inside "
    "deaths.total; severity decides the order and seconds_lost sorts only within "
    "one family, so this order must not be read as a ranking by time"
)
"""Why the seconds in a raid findings file must never be summed.

A sibling of `FINDINGS_ARE_RANKED_NOT_ADDITIVE`, not a reuse of it: this one is
read by `raid`, and `analyse_encounter` runs none of `decompose_time` or
`analyse_trash` -- a boss fight carries no keystone timer and no
enemy-forces requirement (see `analyse_encounter`'s own docstring) -- so
naming compare.duration, time.gap.*, compare.downtime, time.residual,
compare.route.skipped.* or trash.overage here would claim an accounting the
findings file does not hold. Only the deaths.* nesting applies to a raid
fight; `test_cli.test_the_raid_warning_names_only_findings_the_encounter_analyser_emits`
holds this in step with that.

The ordering rule differs from the Mythic+ sibling's, so this one states its
own rather than borrowing the wording: `analyse_encounter` ranks with
`rank_raid_findings`, which sorts by finding family before it ever looks at
`seconds_lost`, where `rank_findings` orders by time alone. A reader who read
`FINDINGS_ARE_RANKED_NOT_ADDITIVE` first and carried its rule across would take
a mechanics finding outranking a longer death for a mistake in the seconds,
when it is the severity table doing exactly what it is for.
"""

PROGRESSION_FINDINGS_ARE_RANKED_NOT_ADDITIVE = (
    "Findings are ranked by severity, never summed. No figure here is a "
    "share of another, and the night's shape is stated as a median and a "
    "range rather than as a trend."
)
"""Why the figures in a progression findings file must never be summed.

A third sibling, not a reuse of either warning above: `analyse_progression`
reads fight metadata only and sets `seconds_lost` on no finding at all, so
there is no nesting to name the way the Mythic+ and raid warnings each do.
What this states instead is the one thing a reader could still get wrong --
that the median and the range progression.cluster reports are a summary of
where attempts sat, never a trend a slope could be drawn through.
"""


@app.callback()
def main() -> None:
    """Analyse World of Warcraft logs and report what to improve.

    Typer collapses a single-command app into a bare invocation; this callback
    keeps `fetch` addressable as a subcommand even before later plans add more.
    """


MOST_TIMEOUT_RETRIES = 5
"""The most `WOWPERF_TIMEOUT_RETRIES` may ask for: each retry may pay for the request once more."""


def _whole_number_setting(name: str, default: int, most: int) -> int:
    """The environment's whole number under `name`, or `default` when it is unset or empty."""
    written = os.environ.get(name, "").strip()
    if not written:
        return default
    if not written.isdecimal() or int(written) > most:
        raise typer.BadParameter(
            f"{name} must be a whole number from 0 to {most}; {written!r} is not"
        )
    return int(written)


def build_client() -> WclClient:
    """A Warcraft Logs client over the credentials in the environment or a `.env` file.

    What it does about a request that times out, or meets a passing server error, is
    read from the same two places.
    """
    # Credentials come from a `.env` in the working directory, which is how a
    # fresh clone is told to hold them, or from the environment, which wins.
    apply_dotenv(Path.cwd() / ".env", os.environ)

    client_id = os.environ.get("WCL_CLIENT_ID")
    client_secret = os.environ.get("WCL_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise typer.BadParameter(
            "Set WCL_CLIENT_ID and WCL_CLIENT_SECRET, either in your environment or "
            "in a .env file in the directory you run this from: copy .env.example to "
            ".env and fill both values in. Create a client at "
            "https://www.warcraftlogs.com/api/clients/"
        )

    timeout_retries = _whole_number_setting(
        "WOWPERF_TIMEOUT_RETRIES", TIMEOUT_RETRIES, MOST_TIMEOUT_RETRIES
    )
    timeout_pause = _whole_number_setting(
        "WOWPERF_TIMEOUT_PAUSE_SECONDS", int(TIMEOUT_PAUSE_SECONDS), int(CYCLE_SECONDS)
    )

    http = httpx.Client(timeout=60.0)
    return WclClient(
        TokenProvider(client_id, client_secret, http),
        http,
        # A wait for the hourly reset can run to an hour, so the reader is
        # told why the command paused and for how long before it sleeps.
        on_wait=lambda line: typer.secho(line, err=True, fg="yellow"),
        timeout_retries=timeout_retries,
        timeout_pause=timeout_pause,
    )


def build_repository(cache_dir: Path) -> WclRunRepository:
    return WclRunRepository(build_client(), DiskCache(cache_dir))


def _aura_icons(auras: PlayerAuras | None) -> dict[int, str]:
    """An aura table's own art, keyed by id, skipping any row it named none for.

    The aura table is the only source for a passive talent's icon: a
    permanently applied aura is never cast, so its id reaches no cast
    dictionary. An empty name is not a file name and is left out rather than
    addressed, which draws a clean gap instead of a broken image.
    """
    if auras is None:
        return {}
    return {aura.ability_id: aura.icon for aura in auras.on_self if aura.icon}


def icon_names(
    loaded: LoadedRun | LoadedEncounter,
    parse_samples: Sequence[ParseSample],
    our_auras: Sequence[PlayerAuras | None] = (),
) -> dict[int, str]:
    """Icons for one run: its own ability dictionary and every parse sample's.

    Nothing here can fail and nothing here is fetched. An icon is an address the
    reader's browser resolves when the page is opened, so building them is string
    work over dictionaries the run already carries -- no request, no cache, and
    no way for a report to be written without its art.

    A comparison names an ability our player never cast, so that ability's file
    name is in the reference's own dictionary and in no other. Every compared
    player's sample is read, not only the subject's: a teammate's comparison
    draws on their own specialisation's references, and a card whose rows the
    resolver has never heard of draws them with no icon at all. Ours is
    overlaid last: where both name an id they name the same file, so the order
    settles determinism rather than correctness.
    """
    names: dict[int, str] = {}
    for sample in parse_samples:
        for member in sample.members:
            names.update(member.ability_icons)
            names.update(_aura_icons(member.auras))
    for auras in our_auras:
        names.update(_aura_icons(auras))
    names.update(loaded.ability_icon_map)
    return names


def build_icons(
    loaded: LoadedRun | LoadedEncounter,
    parse_samples: Sequence[ParseSample],
    our_auras: Sequence[PlayerAuras | None] = (),
) -> CdnIcons:
    """Icons for one run: `icon_names`, resolved behind one CDN."""
    return CdnIcons(icon_names(loaded, parse_samples, our_auras))


def _transient_cache(cache_dir: Path) -> DiskCache:
    """The one-day tier: leaderboards, reference runs, and a character's ranked runs."""
    return DiskCache(cache_dir / REFERENCE_CACHE_SUBDIR, max_age_seconds=REFERENCE_CACHE_SECONDS)


def build_reference_repositories(
    client: WclClient, cache_dir: Path
) -> tuple[WclRankingRepository, WclRunRepository]:
    """The leaderboards and the reference runs, behind the expiring cache."""
    transient = _transient_cache(cache_dir)
    return WclRankingRepository(client, transient), WclRunRepository(client, transient)


def _resets_crossed(resets: int) -> str:
    """The hourly resets a sum of costs ran across, as the sentence that leaves a query out
    before each of them names them."""
    return "the hourly reset" if resets == 1 else f"each of the {resets} hourly resets"


def _quota_sentence(after: RateLimit, costs: CostLedger) -> str:
    """State the cost of a command's own queries, as its ledger priced them.

    Point cost per query is undocumented, so every command reads the quota before
    and after its work, and every query between carries a reading of its own. A
    reading reports the spend before its own query is billed, measured 2026-09-08,
    so the sum covers the opening read and everything after it, but never the
    closing read's own cost. `remaining` is optimistic by that same unbilled
    amount; the figure is the API's own and is not adjusted, because the API does
    not say what the read cost.

    The spend is summed from the ledger rather than read as the closing reading
    less the opening one, so it is the figure the breakdown beneath it lists. The
    counter resets on a fixed hourly cycle, and across a reset those two readings
    say nothing of what lies between them: 100 before and 400 after may be three
    hundred points or three thousand. The ledger loses only the one query whose
    readings straddle each reset, and the sentence says so.
    """
    remaining = after.limit_per_hour - after.points_spent_this_hour
    spent = sum(cost.points for cost in costs.costs())
    resets = costs.resets()
    if resets:
        return (
            f"Rate limit: {spent:.2f} points spent, counting neither the closing quota read "
            f"nor the last query before {_resets_crossed(resets)} this command ran across; "
            f"{remaining:.2f} of {after.limit_per_hour} remain this hour."
        )

    return (
        f"Rate limit: {spent:.2f} points spent, the opening quota read included and the "
        f"closing one not; {remaining:.2f} of {after.limit_per_hour} remain this hour."
    )


def _cost_breakdown(costs: CostLedger) -> str:
    """What this command's points went on, dearest operation first.

    A reading reports the spend before its own query is billed, so the last query
    of a run is unpriced when this is written. The closing note names it, rather
    than leaving a row quietly short of the calls it claims.
    """
    if not costs.costs():
        return ""

    rows = costs.by_operation()

    width = max(len(row.operation) for row in rows)
    lines = ["Where they went:"]
    lines += [
        f"  {row.operation:<{width}}  {row.calls:>3} "
        f"{'call' if row.calls == 1 else 'calls':<5}  {row.points:>8.2f} points"
        for row in rows
    ]

    pending = costs.pending()
    if pending is not None:
        lines.append(
            f"  {pending} ran last, so one of its calls is unpriced: a query's cost "
            "is only known once the next one runs."
        )
    return "\n".join(lines)


@app.command()
def fetch(
    report: str = typer.Argument(..., help="Report URL or code"),
    fight: int | None = typer.Option(None, help="Fight ID; defaults to the only keystone run"),
    cache_dir: Path = typer.Option(DEFAULT_CACHE_DIR, help="Where to cache API responses"),
) -> None:
    """Fetch a Mythic+ run and print it as JSON."""
    # Windows gives the process a locale-dependent stdout encoding (commonly cp1252),
    # which cannot hold the non-ASCII player names and dungeon names real reports
    # contain. Reconfigure to UTF-8 so the JSON reaches stdout intact instead of
    # crashing with a UnicodeEncodeError after the API quota has already been spent.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        code, fight_from_url = parse_report_url(report)
        repository = build_repository(cache_dir)

        repository.rate_limit()  # opens the ledger that _quota_sentence sums
        run = repository.get(code, fight if fight is not None else fight_from_url)
        after = repository.rate_limit()
    except (ValueError, WclError, httpx.HTTPError, OSError) as error:
        # IngestError subclasses ValueError. Anything else keeps its traceback,
        # because an unexpected failure is a bug and should look like one.
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    typer.echo(_quota_sentence(after, repository.client.costs), err=True)
    _echo_cost_breakdown(repository.client.costs)
    typer.echo(run.model_dump_json(indent=2))


def _zone_lines(zones: Sequence[ZoneEntry], *, bosses: bool) -> list[str]:
    """One line a zone, in columns, each followed by its bosses' encounter ids where asked."""
    id_width = max(len(str(zone.id)) for zone in zones)
    name_width = max(len(zone.name) for zone in zones)
    expansion_width = max(len(zone.expansion.name) for zone in zones)
    lines = []
    for zone in zones:
        difficulties = ", ".join(f"{one.id} {one.name}".rstrip() for one in zone.difficulties)
        lines.append(
            f"{zone.id:>{id_width}}  {zone.name:<{name_width}}  "
            f"{zone.expansion.name:<{expansion_width}}  {difficulties}".rstrip()
        )
        if bosses:
            lines += [f"    {boss.id}  {boss.name}" for boss in zone.encounters]
    return lines


@app.command("zones")
def list_zones(
    zone: str | None = typer.Argument(
        None, help="A zone id, or part of a raid's, a dungeon's or a boss's name"
    ),
    as_json: bool = typer.Option(False, "--json", help="Print the zones as JSON, for a script"),
    cache_dir: Path = typer.Option(DEFAULT_CACHE_DIR, help="Where to cache API responses"),
) -> None:
    """List Warcraft Logs' zones, or one zone's bosses with their encounter ids.

    A raid lists the difficulties 3 Normal and 4 Heroic, and nearly always 5 Mythic; a season's
    dungeons list 10 alone. A zone that is not open yet is not in the list: only its id finds it.
    Answers are kept for a day.
    """
    # See the matching comment on `fetch`: names may not fit Windows' own encoding.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        client = build_client()
        client.rate_limit()  # opens the ledger that _quota_sentence sums
        cache = _transient_cache(cache_dir)
        if zone is not None and zone.strip().isdecimal():
            found: tuple[ZoneEntry, ...] = (load_zone(client, cache, int(zone)),)
        else:
            found = load_zones(client, cache)
        typer.echo(_quota_sentence(client.rate_limit(), client.costs), err=True)
        _echo_cost_breakdown(client.costs)
        if zone is not None and not zone.strip().isdecimal():
            found = matching_zones(found, zone)
    except (ValueError, WclError, httpx.HTTPError, OSError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    if as_json:
        rows = [one.model_dump() for one in found]
        typer.echo(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    for line in _zone_lines(found, bosses=zone is not None):
        typer.echo(line)


@app.command("audit-data")
def audit_data(
    cache_dir: Path = typer.Option(DEFAULT_CACHE_DIR, help="The cache of API responses to read"),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raid lab's database lives, read too where there is one"
    ),
) -> None:
    """Check the ability ids in data/defensives.toml, data/externals.toml and
    data/throughput_cooldowns.toml against the ids the cached logs cast, then each against what
    its own specialisation casts in the raid lab's database, where there is one, and list what
    that specialisation presses on the rhythm of a cooldown and no list holds. Offline.
    """
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not cache_dir.is_dir():
        typer.echo(f"No cache directory at {cache_dir}", err=True)
        raise typer.Exit(1)

    cached = scan_cache(cache_dir)
    entries = tuple(
        AuditEntry(
            file=file, spec=spec, ability_id=ability.ability_id, name=ability.name,
            also_cast_as=getattr(ability, "also_cast_as", ()),
        )
        for file, collection in (
            ("defensives", load_defensives().entries),
            ("externals", load_externals().entries),
            ("throughput_cooldowns", load_throughput_cooldowns().entries),
        )
        for spec, abilities in collection
        for ability in abilities
    )
    for line in audit_lines(entries, never_cast(entries, cached.casts, cached.named)):
        typer.echo(line)
    typer.echo(
        f"Read {cached.pages} cached pages: {len(cached.casts)} distinct ability ids cast."
    )
    database = data_dir / LAB_DATABASE
    if not database.is_file():
        typer.echo(f"by specialisation: not checked, no raid lab database at {database}")
        return
    try:
        with closing(open_reading(database)) as con:
            read, pressed = read_spec_casts(con), read_pressed(con)
    except StoreError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error
    for line in spec_lines(by_spec(entries, read.casts, read.named)):
        typer.echo(line)
    consumables = {one for group in load_consumables().categories for one in group.ability_ids}
    for line in unlisted_lines(unlisted(entries, pressed, consumables)):
        typer.echo(line)
    typer.echo(f"Read {read.pulls} raid pulls: {len(read.casts)} specialisations played.")


def _echo_cost_breakdown(costs: CostLedger) -> None:
    breakdown = _cost_breakdown(costs)
    if breakdown:
        typer.echo(breakdown, err=True)


def _roster_hint(names: Mapping[int, str]) -> str:
    """Who is on the roster, for a message that has just refused a name.

    Spelled the way the report spells them, which is also a spelling
    `_resolve_player` accepts: every name printed here resolves, so a reader
    who copies one back into `--player` is never refused a second time. Two
    roster members can share a name, and the raw roster would print that name
    twice, telling a reader neither that there are two nor which of them a
    name would reach.
    """
    roster = ", ".join(sorted(names.values())) or "nobody"
    return f"Pass --player with one of: {roster}"


def _by_display_name(
    players: Sequence[Player], requested: str, names: Mapping[int, str]
) -> Player | None:
    """The roster member a disambiguated spelling names, or None.

    Takes the roster directly rather than a `Run`, so a Mythic+ roster and a
    raid `Encounter`'s roster resolve the same way without either aggregate
    being named here: `Encounter` is deliberately not a `Run` (see its own
    ABOUTME), and this narrows to the value both expose in common.

    Folds case the same way `find_player` does, for the same reason. An empty
    request matches nobody rather than the first member with no spelling of
    their own: equality against an empty string is as indiscriminate as
    membership in one.
    """
    folded = requested.casefold()
    if not folded:
        return None
    return next(
        (player for player in players if names.get(player.actor_id, "").casefold() == folded),
        None,
    )


def _resolve_player(
    players: Sequence[Player],
    owner_name: str | None,
    requested: str | None,
    names: Mapping[int, str],
) -> Player:
    """Whose run this is, for the individual comparison.

    The report owner is the default because it is the only name the log itself
    volunteers. Warcraft Logs lowercases it, so the match folds case.

    A raw roster name is tried first and the disambiguated spelling
    `display_names` gives -- `Emberkin (actor 700)` -- second. Raw first leaves
    the common invocation exactly as it was: a name two members share still
    reaches the first of them rather than becoming an error. The second pass is
    what makes the other one reachable at all, and what keeps `_roster_hint`
    from offering a name this would refuse.
    """
    name = requested or owner_name
    if name is not None:
        found = find_player(players, name) or _by_display_name(players, name, names)
        if found is not None:
            return found

    raise ValueError(f"{name!r} is not in this run's roster. {_roster_hint(names)}")


def _resolve_requested(
    players: Sequence[Player],
    owner_name: str | None,
    requested: Sequence[str],
    everyone: bool,
    names: Mapping[int, str],
) -> tuple[Player, tuple[Player, ...]]:
    """The subject, and every player to compare.

    The subject is the first name given, or the report owner when none is: it
    decides whose card opens the Players tab and whose name the findings file
    carries, and a report with no subject at all would leave both undecided.
    `--all-players` widens who is compared without touching who the subject is,
    so the two flags combine rather than conflict.

    A name the tool cannot honour is refused rather than substituted, and an
    empty one is such a name: `--player "$WHO"` with `WHO` unset would
    otherwise mean the report owner, so a reader who asked for one player
    would silently be charged for two. Only a *supplied* name is checked here
    — with no `--player` at all, `_resolve_player`'s own default still stands.

    Keyed by actor id throughout, so a player named twice — or named and then
    swept up by `--all-players` — is compared once. Two comparisons of one
    player would mint every one of their findings twice under a single id, and
    the page would draw the pair under duplicate element ids.

    Takes the roster and the owner's name directly, rather than a `Run`, so
    `analyze` and `raid` share this one resolver instead of each keeping their
    own copy -- a `Run` and an `Encounter` each expose a roster and an owner
    name, and nothing here reads either aggregate beyond that.
    """
    for name in requested:
        if not name:
            raise ValueError(f"{name!r} is not a name. {_roster_hint(names)}")

    subject = _resolve_player(players, owner_name, requested[0] if requested else None, names)
    named = [subject] + [
        _resolve_player(players, owner_name, name, names) for name in requested[1:]
    ]
    by_actor = {player.actor_id: player for player in named}
    if everyone:
        for player in players:
            by_actor.setdefault(player.actor_id, player)
    return subject, tuple(by_actor.values())


def _record(
    row: SpeedRow | ParseRow,
    axis: str,
    *,
    loaded: bool,
    reason: str = "",
    from_cache: bool = False,
    player_slug: str = "",
    player_name: str = "",
) -> ReferenceRecord:
    """One leaderboard row's outcome, in the shape the report is allowed to keep forever.

    `row` gives up only its code, fight and level — never the team, the
    character name or the score a `SpeedRow`/`ParseRow` also carries, which is
    what keeps a `ReferenceRecord` a link rather than a tabulation of another
    player's run.

    `player_slug` and `player_name` name whose comparison weighed the row, the
    first for matching and the second for reading. Both are empty on the speed
    axis, which is drawn once for the run rather than per player.
    """
    return ReferenceRecord(
        report_code=row.report_code,
        fight_id=row.fight_id,
        keystone_level=row.keystone_level,
        url=REPORT_URL.format(code=row.report_code, fight=row.fight_id),
        axis=axis,
        loaded=loaded,
        reason=reason,
        from_cache=from_cache,
        player_slug=player_slug,
        player_name=player_name,
    )


class RequestedPlayer(NamedTuple):
    """One player a comparison was asked for, and the two strings that name them.

    A bare tuple would put `slug` and `name` side by side as two positional
    strings of the same type, and a caller that swapped them would type-check
    cleanly: the slug would be printed to a reader and the display name stamped
    onto a `ReferenceRecord`, the record the RPGLogs terms section 5d posture
    rests on.
    """

    player: Player
    slug: str
    name: str


def _samples(
    rankings: WclRankingRepository,
    runs: WclRunRepository,
    run: Run,
    subjects: Sequence[RequestedPlayer],
) -> tuple[SpeedSample, dict[int, ParseSample], tuple[ReferenceRecord, ...]]:
    """Up to `SAMPLE_SIZE` references per axis, and a record of every row weighed.

    Each subject arrives as the player, their slug and the name the page
    spells them by. The caller mints both, and this loop only stamps them
    onto the parse records it keeps: computing either here would be a second
    source of a player's identity, and the two could then disagree.

    The speed axis is drawn once, for the run: the route and the tempo are
    facts about the group, and every player is measured against the same fast
    completions. The parse axis is drawn once per subject, because a
    specialisation's leaderboard is the only place its own references live —
    so the result is keyed by actor id, and a player's sample is theirs alone.
    A subject whose specialisation never arrived in the log is not asked
    about: `specName: ""` matches no row at any keystone level, so the whole
    widening loop of queries would be paid for nothing, and
    `compare.parse.unavailable` says why their card is empty.

    A row is skipped, never fatal, for three reasons, and every one of them is
    recorded rather than silently dropped: it is our own report and fight
    (comparing a run against itself would report a perfect route and teach the
    reader nothing); its report failed to load — deleted, private, an
    unfinished fight, a roster gap in its master data, or a transport error
    (`RateLimitExceeded` alone is re-raised: the client raises it only once its
    own waits for the reset are spent, so it is every later request's failure,
    not this row's); or, once loaded, its
    roster names one of our own characters. That last check can only run after
    the load, because the roster arrives with the run and not with the
    leaderboard row — so a self-match still costs one fetch. The alternative is
    worse: at `SAMPLE_SIZE` references instead of one, a reference that is
    quietly the analysed player's own other run is no longer a rounding error,
    and "the fast runs did this" would be a small lie if one of them is you.

    The leaderboard query itself is not guarded here: a `BracketMismatch` there
    means the bracket convention this tool relies on has changed, and that
    must still stop the command.

    Each speed member's `Comparability` and pull alignment are built once,
    here, and stored on the member — not recomputed by whatever renders the
    sample afterwards.
    """
    our_names = frozenset(player.name.casefold() for player in run.players)
    records: list[ReferenceRecord] = []

    speed_members: list[SpeedMember] = []
    for row in rankings.fastest_runs(run.encounter_id, run.keystone_level, minimum=SAMPLE_SIZE):
        if len(speed_members) >= SAMPLE_SIZE:
            break
        if row.report_code == run.report_code and row.fight_id == run.fight_id:
            records.append(
                _record(row, "speed", loaded=False, reason="this is the run under analysis")
            )
            continue
        try:
            theirs, from_cache = runs.load_speed_reference(row.report_code, row.fight_id)
        except RateLimitExceeded:
            raise
        except (IngestError, WclError, httpx.HTTPError) as error:
            records.append(_record(row, "speed", loaded=False, reason=str(error)))
            continue
        if any(player.name.casefold() in our_names for player in theirs.run.players):
            records.append(
                _record(
                    row,
                    "speed",
                    loaded=True,
                    reason="the roster includes one of our own characters",
                    from_cache=from_cache,
                )
            )
            continue
        records.append(_record(row, "speed", loaded=True, from_cache=from_cache))
        speed_members.append(
            SpeedMember(
                row=row,
                run=theirs.run,
                comparability=Comparability(
                    our_level=run.keystone_level, their_level=theirs.run.keystone_level
                ),
                alignment=align_pulls(run, theirs.run),
                deaths=theirs.deaths,
                enemy_cast_rows=theirs.enemy_cast_rows,
                interrupts=theirs.interrupts,
            )
        )

    parse_samples: dict[int, ParseSample] = {}
    for subject, slug, name in subjects:
        if not subject.spec:
            parse_samples[subject.actor_id] = ParseSample()
            continue
        parse_members: list[ParseMember] = []
        for parse_row in rankings.top_parses(
            run.encounter_id,
            run.keystone_level,
            subject.class_name,
            subject.spec,
            minimum=SAMPLE_SIZE,
        ):
            if len(parse_members) >= SAMPLE_SIZE:
                break
            if parse_row.report_code == run.report_code and parse_row.fight_id == run.fight_id:
                records.append(
                    _record(
                        parse_row,
                        "parse",
                        loaded=False,
                        reason="this is the run under analysis",
                        player_slug=slug,
                        player_name=name,
                    )
                )
                continue
            try:
                theirs, from_cache = runs.load_parse_reference(
                    parse_row.report_code, parse_row.fight_id
                )
            except RateLimitExceeded:
                raise
            except (IngestError, WclError, httpx.HTTPError) as error:
                records.append(
                    _record(
                        parse_row,
                        "parse",
                        loaded=False,
                        reason=str(error),
                        player_slug=slug,
                        player_name=name,
                    )
                )
                continue
            if any(player.name.casefold() in our_names for player in theirs.run.players):
                records.append(
                    _record(
                        parse_row,
                        "parse",
                        loaded=True,
                        reason="the roster includes one of our own characters",
                        from_cache=from_cache,
                        player_slug=slug,
                        player_name=name,
                    )
                )
                continue
            records.append(
                _record(
                    parse_row,
                    "parse",
                    loaded=True,
                    from_cache=from_cache,
                    player_slug=slug,
                    player_name=name,
                )
            )
            parse_members.append(
                ParseMember(
                    character_name=parse_row.character_name,
                    report_code=parse_row.report_code,
                    fight_id=parse_row.fight_id,
                    boss_seconds=boss_seconds(theirs.run.pulls),
                    players=theirs.run.players,
                    casts=theirs.casts,
                    ability_icons=theirs.ability_icons,
                    pulls=theirs.run.pulls,
                    fight_ms=theirs.run.fight_ms,
                )
            )
        parse_samples[subject.actor_id] = ParseSample(members=tuple(parse_members))

    return SpeedSample(members=tuple(speed_members)), parse_samples, tuple(records)


def _mechanics_record(
    row: ReferenceKillRow, *, loaded: bool, reason: str = "", from_cache: bool = False
) -> ReferenceRecord:
    """One execution-leaderboard kill's outcome, in the shape `_record` keeps for Mythic+.

    A `ReferenceKillRow` carries no keystone level at all -- a boss kill has
    none -- so `keystone_level` is written as 0 here, a value no real keystone
    level ever is, rather than reusing `size` under a field named for a
    different game mode's number.

    `player_slug` and `player_name` stay at their empty default: the mechanics
    axis is drawn once for the whole encounter, exactly as the speed axis is
    drawn once for the whole run rather than per player, so no candidate here
    was weighed for one particular player.
    """
    return ReferenceRecord(
        report_code=row.report_code,
        fight_id=row.fight_id,
        keystone_level=0,
        url=REPORT_URL.format(code=row.report_code, fight=row.fight_id),
        axis="mechanics",
        loaded=loaded,
        reason=reason,
        from_cache=from_cache,
    )


def _ability_taken(
    client: WclClient, cache: DiskCache, code: str, fight_id: int
) -> tuple[tuple[AbilityTakenRow, ...], bool]:
    """One report's raid-wide damage-taken-by-ability table, cached, and whether it hit.

    Shared by our own report and every reference kill weighed: both read
    `ABILITY_TAKEN_TABLE_QUERY`, aliased `taken`, and neither is scoped by
    `sourceID` -- `compare_mechanics`'s own evidence labels the figure "This
    raid", a statement about the whole encounter on both sides of the
    comparison, not about one player.
    """
    variables = {"code": code, "fightId": fight_id}
    payload, from_cache = cache.get_or_fetch(
        cache_key(ABILITY_TAKEN_TABLE_QUERY, variables),
        lambda: client.execute(ABILITY_TAKEN_TABLE_QUERY, variables),
    )
    return build_ability_taken_rows(payload, "taken"), from_cache


def _reference_kill_rows(
    rankings: WclEncounterRankingRepository, encounter: Encounter
) -> tuple[ReferenceKillRow, ...]:
    """Every execution-leaderboard kill of this boss a comparison may draw, in leaderboard order.

    The one rule `raid` and `night` both select their reference kills by: this
    difficulty (the query's own argument) and partition, and this raid size.
    """
    rows = rankings.reference_kills(
        encounter.encounter_id, encounter.difficulty, encounter.partition
    )
    return select_reference_kills(rows, our_size=encounter.size, limit=None)


def _pace_references(
    rankings: WclEncounterRankingRepository, encounter: Encounter
) -> tuple[ReferenceKillRow, ...]:
    """Every kill a night pull's pace may be read against: `raid`'s rule, without its tables.

    Every row the rule selects, never the fight under analysis, in leaderboard
    order. `_compare_night_pull` puts the mechanics sample's members first and
    these behind them, so a member whose own fight will not load for pace is
    refilled from the rows behind it instead of shrinking the sample:
    `load_pace_sample` stops once it holds `SAMPLE_SIZE`, and a row past a full
    sample costs no request. It reads the board through the same ranking
    repository and one-day cache `_mechanics_sample` just read it through, so
    the second read is served from disk.
    """
    ours = (encounter.report_code, encounter.fight_id)
    return tuple(
        row
        for row in _reference_kill_rows(rankings, encounter)
        if (row.report_code, row.fight_id) != ours
    )


def _mechanics_sample(
    rankings: WclEncounterRankingRepository,
    client: WclClient,
    cache: DiskCache,
    encounter: Encounter,
) -> tuple[MechanicsSample, tuple[ReferenceRecord, ...]]:
    """Up to `SAMPLE_SIZE` execution-leaderboard kills of this boss, and a record of
    every one weighed.

    Mirrors `_samples`: a row naming our own report and fight is never a
    reference for it (comparing a kill against itself would report a perfect
    match and teach the reader nothing), and a row whose ability table failed
    to load -- a GraphQL error, a malformed table, or a transport error -- is
    skipped, never fatal, with the reason recorded rather than silently
    dropped. `RateLimitExceeded` alone is re-raised: the client raises it
    only once its own waits for the reset are spent, so it is every later
    request's failure, not this row's.

    Every size-matching row is offered to the loop, which breaks once it holds
    `SAMPLE_SIZE` members -- `_samples`' own shape, and for its reason: slicing
    to `SAMPLE_SIZE` first would let each discard shrink the sample instead of
    being refilled from the rows behind it. Measured 2026-09-14, size-matching
    rows are scarce (none on one live kill's page, two on a wipe's), so losing
    one to a self-match is most of a sample. The break still caps the fetches:
    at most `SAMPLE_SIZE` tables are loaded successfully, plus whatever failed.

    `select_reference_kills` has already refused a size that does not match
    ours, so what reaches this loop is comparable by construction; only
    reachability is judged here. Difficulty needs no matching filter here:
    `reference_kills` already passes `encounter.difficulty` as the query's own
    argument, so every row it returns is at that difficulty already.
    """
    selected = _reference_kill_rows(rankings, encounter)

    members: list[MechanicsMember] = []
    records: list[ReferenceRecord] = []
    for row in selected:
        if len(members) >= SAMPLE_SIZE:
            break
        if row.report_code == encounter.report_code and row.fight_id == encounter.fight_id:
            records.append(
                _mechanics_record(row, loaded=False, reason="this is the run under analysis")
            )
            continue
        try:
            abilities, from_cache = _ability_taken(client, cache, row.report_code, row.fight_id)
        except RateLimitExceeded:
            raise
        except (IngestError, WclError, httpx.HTTPError) as error:
            records.append(_mechanics_record(row, loaded=False, reason=str(error)))
            continue
        records.append(_mechanics_record(row, loaded=True, from_cache=from_cache))
        members.append(MechanicsMember(row=row, abilities=abilities))

    return MechanicsSample(members=tuple(members)), tuple(records)


class NightPullComparison(NamedTuple):
    """What one night pull is compared with: `raid --fight N`'s samples, but the parse axis."""

    mechanics: MechanicsSample
    our_abilities: tuple[AbilityTakenRow, ...]
    pace: PaceSample
    records: tuple[ReferenceRecord, ...]


def _compare_night_pull(
    repository: WclRunRepository,
    rankings: WclEncounterRankingRepository,
    transient: DiskCache,
    encounter: Encounter,
) -> NightPullComparison:
    """One night pull's mechanics sample and damage pace, each failing on its own.

    The pace references are the mechanics sample's members first, then the
    rest of the board: with no failure that is `raid`'s own sample, and a
    member whose pace graph fails is refilled from the rows behind it rather
    than shrinking the pace sample.

    The board, or our own damage-taken table, not answering leaves this pull
    compared with nothing: there is no other board to fall back on, so pace
    says why and the verdict says no reference kill was drawn. Pace failing
    after the sample loaded is pace's failure alone -- the reference kills
    were drawn, and the verdict and what hit the raid still read them.

    `RateLimitExceeded` is raised only once the client's own waits for the
    reset are spent, so it is not this pull's failure but every remaining
    pull's, as when a pull's streams are loaded: recorded here it would state
    a cause true of none of them in particular, so it is re-raised.
    """
    try:
        mechanics, mechanics_records = _mechanics_sample(
            rankings, repository.client, transient, encounter
        )
        # Our own report's responses never expire, so this is cached beside
        # every other query the night issued for it, not in the transient
        # store the reference kills' tables share.
        our_abilities, _ = _ability_taken(
            repository.client, repository.cache, encounter.report_code, encounter.fight_id
        )
    except RateLimitExceeded:
        raise
    except (ValueError, WclError, httpx.HTTPError, OSError) as error:
        return NightPullComparison(
            MechanicsSample(), (), PaceSample(unavailable=not_fetched(str(error))), ()
        )

    members = tuple(member.row for member in mechanics.members)
    references = members + tuple(
        row for row in _pace_references(rankings, encounter) if row not in members
    )
    try:
        # A reference kill that fails does not raise here -- `load_pace_sample`
        # records it and tries the next -- except on a spent hourly budget,
        # whose `RateLimitExceeded` it lets through to the clause below.
        pace, pace_records = load_pace_sample(
            repository.client, repository.cache, transient, encounter, references
        )
    except RateLimitExceeded:
        raise
    except (ValueError, WclError, httpx.HTTPError, OSError) as error:
        pace, pace_records = PaceSample(unavailable=not_fetched(str(error))), ()
    return NightPullComparison(mechanics, our_abilities, pace, mechanics_records + pace_records)


DAMAGE_METRICS = ("dps", "bossdps")
"""The two throughput metrics a raid comparison reports, in the order it reports them.

Both, because a reader given one figure cannot tell which it is: measured
2026-09-14, the same tank read 59991.46 under `dps` and 44818.48 under
`bossdps`. A statement about what this command reads, not about what it found --
`comparison.compared` and `comparison.sample_size` say that.
"""

SAMPLE_BOARD = "dps"
"""Which of the two boards the reference kills themselves are drawn from.

The boards are not a reordering of each other -- measured 2026-09-14, their top
rows are different reports entirely -- so drawing a sample from each would be
two samples and twice the fetching. One is drawn, and the findings file says
which, rather than leaving a reader to assume.
"""


def _damage_targets(
    client: WclClient, cache: DiskCache, code: str, fight_id: int, actor_id: int
) -> tuple[tuple[TargetRow, ...], bool]:
    """One player's damage-done table split by target, cached, and whether it hit.

    Scoped to one subject by `sourceID`, and one query per subject rather than
    one for the roster: a `viewBy: Target` table's nested arrays cap at five
    rows, so an unscoped call could not answer for twenty players (design
    section 14 item 6).

    Shared by our own report and every reference kill weighed, exactly as
    `_ability_taken` is -- what differs between the two sides is which cache
    they are stored in, which is the caller's decision and not this one's.
    """
    variables = {"code": code, "fightId": fight_id, "sourceId": actor_id}
    payload, from_cache = cache.get_or_fetch(
        cache_key(DAMAGE_DONE_TARGETS_QUERY, variables),
        lambda: client.execute(DAMAGE_DONE_TARGETS_QUERY, variables),
    )
    return build_target_rows(payload, "targets"), from_cache


def _parse_record(
    row: RaidParseRow, *, loaded: bool, reason: str = "", from_cache: bool = False
) -> ReferenceRecord:
    """One raid parse-leaderboard row's outcome, in `_record`'s own shape.

    `keystone_level` is written as 0, for `_mechanics_record`'s reason: a boss
    kill has none, and a raid row's `bracketData` is not one either -- measured
    2026-09-14 it reads 319 to 325, and what it means is unverified.

    `player_slug` and `player_name` stay at their empty default. A raid parse
    sample is drawn once per class-and-specialisation pair and shared by every
    subject of that pair, so no candidate here was weighed for one particular
    player -- unlike the Mythic+ parse axis, where a sample belongs to one
    subject and the record says whose.
    """
    return ReferenceRecord(
        report_code=row.report_code,
        fight_id=row.fight_id,
        keystone_level=0,
        url=REPORT_URL.format(code=row.report_code, fight=row.fight_id),
        axis="parse",
        loaded=loaded,
        reason=reason,
        from_cache=from_cache,
    )


class _SpecReferences(NamedTuple):
    """Everything drawn for one class-and-specialisation pair, shared by its players.

    Two players of one specialisation read the same leaderboards and the same
    reference kills; only their own side differs. Keeping the shared half in one
    value is what makes "one sample per specialisation, not one per player" a
    property of the code rather than of a comment.

    `targets` is index-aligned with `sample.members`: each entry is that
    member's own subject's per-target table, never the reference raid's.
    """

    board: tuple[RaidParseRow, ...] = ()
    boss_board: tuple[RaidParseRow, ...] = ()
    sample: ParseSample = ParseSample()
    targets: tuple[tuple[TargetRow, ...], ...] = ()


def _draw_spec_references(
    rankings: WclEncounterRankingRepository,
    references: WclRunRepository,
    encounter: Encounter,
    class_name: str,
    spec: str,
    records: list[ReferenceRecord],
) -> _SpecReferences:
    """Both boards for one specialisation, and up to `SAMPLE_SIZE` kills off the first.

    Mirrors `_samples`' parse half, and skips a row for the same three reasons,
    each recorded rather than silently dropped: it is our own report and fight,
    its report failed to load -- a transport error included, though never a
    spent hourly budget, which `_samples` re-raises and so does this -- or its
    roster names one of our own characters.
    That last check can only run after the load, because the roster arrives with
    the fight and not with the leaderboard row -- so a self-match still costs
    one fetch, and the alternative is comparing a raid against itself.

    Every row is offered to the loop, which breaks once it holds `SAMPLE_SIZE`
    members, for `_mechanics_sample`'s reason: slicing first would let each
    discard shrink the sample instead of being refilled from the rows behind it.

    The boards are not filtered by raid size. Measured 2026-09-14, our own raid
    was 20 and the top five parse references ran 22 to 30 while the full board
    ran 11 to 30, so a size filter would empty most samples; design section 14.1
    records the confound this leaves standing, and `compare_damage_total`
    medians the board exactly as it arrives.
    """
    board = rankings.top_parses(
        encounter.encounter_id, encounter.difficulty, encounter.partition,
        class_name, spec, "dps",
    )
    boss_board = rankings.top_parses(
        encounter.encounter_id, encounter.difficulty, encounter.partition,
        class_name, spec, "bossdps",
    )

    our_names = frozenset(player.name.casefold() for player in encounter.players)
    members: list[ParseMember] = []
    targets: list[tuple[TargetRow, ...]] = []
    for row in board:
        if len(members) >= SAMPLE_SIZE:
            break
        if row.report_code == encounter.report_code and row.fight_id == encounter.fight_id:
            records.append(
                _parse_record(row, loaded=False, reason="this is the run under analysis")
            )
            continue
        try:
            theirs, from_cache = references.load_raid_parse_reference(
                row.report_code, row.fight_id
            )
        except RateLimitExceeded:
            raise
        except (IngestError, WclError, httpx.HTTPError) as error:
            records.append(_parse_record(row, loaded=False, reason=str(error)))
            continue
        if any(player.name.casefold() in our_names for player in theirs.players):
            records.append(
                _parse_record(
                    row,
                    loaded=True,
                    reason="the roster includes one of our own characters",
                    from_cache=from_cache,
                )
            )
            continue
        records.append(_parse_record(row, loaded=True, from_cache=from_cache))
        members.append(
            ParseMember(
                character_name=row.character_name,
                report_code=row.report_code,
                fight_id=row.fight_id,
                # The leaderboard row's own `duration`, not the fight's
                # timestamps: the row is what named this kill, and reading the
                # length twice is two places for one fact to be got from.
                boss_seconds=row.duration_seconds,
                players=theirs.players,
                casts=theirs.casts,
                ability_icons=theirs.ability_icons,
                auras=_reference_auras(references, row, theirs),
            )
        )
        targets.append(_reference_targets(references, row, theirs))

    return _SpecReferences(
        board=board,
        boss_board=boss_board,
        sample=ParseSample(members=tuple(members)),
        targets=tuple(targets),
    )


def _reference_actor(row: RaidParseRow, theirs: RaidReference) -> Player | None:
    """The reference's own subject, resolved from its own roster.

    Resolved before either per-actor query is paid for: a reference whose roster
    does not name the character its leaderboard row names can never be scoped to
    them, and fetching first would buy two tables with no use. That member still
    counts toward the sample, with no auras and no target table -- dropping it
    would let a title name more references than it measured.
    """
    return find_player(theirs.players, row.character_name)


def _reference_auras(
    references: WclRunRepository, row: RaidParseRow, theirs: RaidReference
) -> PlayerAuras | None:
    their_player = _reference_actor(row, theirs)
    if their_player is None:
        return None
    return _auras(references, row.report_code, row.fight_id, their_player.actor_id)


def _reference_targets(
    references: WclRunRepository, row: RaidParseRow, theirs: RaidReference
) -> tuple[TargetRow, ...]:
    """One reference's per-target table, or nothing where it cannot be had.

    A failure is not fatal and is not recorded as a lost reference either: the
    member is still compared on every other family, and `compare_targets` reads
    an empty table as a reference with no boss row rather than as a zero share.
    `RateLimitExceeded` alone is re-raised, for `_auras`' reason: a spent
    budget is every later member's failure too.
    """
    their_player = _reference_actor(row, theirs)
    if their_player is None:
        return ()
    try:
        rows, _ = _damage_targets(
            references.client, references.cache,
            row.report_code, row.fight_id, their_player.actor_id,
        )
    except RateLimitExceeded:
        raise
    except (IngestError, WclError, httpx.HTTPError):
        return ()
    return rows


def _parse_samples(
    rankings: WclEncounterRankingRepository,
    ours: WclRunRepository,
    references: WclRunRepository,
    loaded: LoadedEncounter,
    subjects: Sequence[Player],
    names: Mapping[int, str],
    aura_groups: AuraGroups,
) -> tuple[tuple[ParseSubject, ...], tuple[ReferenceRecord, ...]]:
    """One external frame per subject, and a record of every reference weighed.

    Drawn once per distinct `(class_name, spec)` pair and shared by every
    subject of it, because a leaderboard belongs to a specialisation and not to
    a player: measured 2026-09-14, a twenty-player roster held nineteen distinct
    pairs, so the saving is small in the worst case and free to have.

    Nothing is fetched for an attempt that did not kill. Every family of this
    axis reads either this report's own rankings row or a sample drawn to stand
    beside it, and a wipe has no row -- `compare_parse_axis` withholds the whole
    frame in one sentence, so a board, five reference reports and their tables
    would be paid for and then discarded. The subjects are still built, or that
    sentence would never be written.

    Nothing is fetched for a player the log records no specialisation for
    either, for the reason `compare_parse_axis` states in the finding it
    returns for them: a specialisation is what a leaderboard is asked for.
    """
    encounter = loaded.encounter
    records: list[ReferenceRecord] = []
    drawn: dict[tuple[str, str], _SpecReferences] = {}
    built: list[ParseSubject] = []
    # The only place this loop mints a slug: `analyse_encounter` stamps it onto
    # every finding this subject's comparison produces, and the report matches
    # their card by it. Read from the whole roster, never from `names`' own
    # spelling -- two roster members can share a display name, and only the
    # roster index tells them apart.
    slugs = slugs_by_actor(encounter.players)

    for player in subjects:
        comparable = loaded.standing is not None and bool(player.spec)
        if comparable:
            key = (player.class_name, player.spec)
            if key not in drawn:
                drawn[key] = _draw_spec_references(
                    rankings, references, encounter, player.class_name, player.spec, records
                )
        spec_references = drawn.get((player.class_name, player.spec), _SpecReferences())
        built.append(
            ParseSubject(
                player=player,
                slug=slugs[player.actor_id],
                display_name=names[player.actor_id],
                our_auras=(
                    _auras(ours, encounter.report_code, encounter.fight_id, player.actor_id)
                    if comparable
                    else None
                ),
                sample=spec_references.sample if comparable else ParseSample(),
                aura_groups=aura_groups,
                board=spec_references.board if comparable else (),
                boss_board=spec_references.boss_board if comparable else (),
                our_targets=(
                    _our_targets(ours, encounter, player.actor_id) if comparable else ()
                ),
                their_targets=spec_references.targets if comparable else (),
            )
        )
    return tuple(built), tuple(records)


def _our_targets(
    ours: WclRunRepository, encounter: Encounter, actor_id: int
) -> tuple[TargetRow, ...]:
    """Our own subject's per-target table, cached beside the rest of our report.

    Not guarded: a failure here is a failure to read our own report, which is
    the same class of problem as our own ability-taken table failing, and that
    one stops the command too. Degrading would leave `compare_targets` saying
    this fight's table carried one target, which would be false of a table that
    was never read.
    """
    rows, _ = _damage_targets(
        ours.client, ours.cache, encounter.report_code, encounter.fight_id, actor_id
    )
    return rows


def _auras(runs: WclRunRepository, code: str, fight_id: int, actor_id: int) -> PlayerAuras | None:
    """One player's auras, or None if they cannot be had.

    A failed aura fetch must not discard the whole report: everything else has
    already been fetched and paid for, and `compare.uptime.unavailable` states
    the gap rather than hiding it. `httpx.HTTPError` covers a non-2xx aura
    response that is not itself a rate limit: `WclClient.execute` raises
    `RateLimitExceeded` (a `WclError`) for 429 before it ever calls
    `raise_for_status`. That one alone is re-raised: the client raises it only
    once its own waits for the reset are spent, so it is every later player's
    failure too, and swallowing it would send each of them into the same
    refusal after the same waits.
    """
    try:
        return runs.auras(code, fight_id, actor_id)
    except RateLimitExceeded:
        raise
    except (IngestError, WclError, httpx.HTTPError):
        return None


def load_run_with_auras(
    runs: WclRunRepository, code: str, fight_id: int, loaded: LoadedRun
) -> LoadedRun:
    """The run, with every roster player's buff bands attached.

    One `AuraTable` query per player, measured at about 1.06 points
    (`.claude/skills/wcl-api/SKILL.md`). A player whose parse comparison
    already fetched theirs costs nothing the second time: our own run's cached
    responses never expire. A player whose fetch fails simply has no bands, and
    the drawings that read them draw nothing rather than guessing a window. A
    spent hourly budget is the one failure that stops the loop, for the reason
    `_auras` gives.
    """
    fetched = tuple(
        one
        for one in (
            _auras(runs, code, fight_id, player.actor_id) for player in loaded.run.players
        )
        if one is not None
    )
    return loaded.model_copy(update={"auras": fetched})


def load_encounter_with_auras(
    runs: WclRunRepository, code: str, fight_id: int, loaded: LoadedEncounter
) -> LoadedEncounter:
    """The fight, with every roster player's buff bands attached.

    One `AuraTable` query per player, about 1.06 points each, so about 21 for a
    twenty-player fight against an hourly budget of 3600. The raid path fetched
    these only for comparable parse subjects, which measured at one table for a
    twenty-player report -- and a held-or-faded answer drawn from bands is
    silent for every player without one.

    A player whose fetch fails simply has no bands, and the states that read
    them say `pressed` rather than guessing. `_auras` already swallows the
    failure for the same reason on the Mythic+ side: a report that has been
    fetched and paid for is not discarded over one player's table. A spent
    hourly budget is the one failure it lets through, because it is every
    later player's failure as well.
    """
    fetched = tuple(
        one
        for one in (
            _auras(runs, code, fight_id, player.actor_id) for player in loaded.players
        )
        if one is not None
    )
    return loaded.model_copy(update={"auras": fetched})


def _fetch_parse_auras(
    sample: ParseSample,
    ours: WclRunRepository,
    references: WclRunRepository,
    our_run: Run,
    subject: Player,
) -> tuple[ParseSample, PlayerAuras | None]:
    """Every parse member's own aura data, and our own side's, fetched at most once.

    A member's counterpart is resolved from that member's own roster,
    `find_player(member.players, member.character_name)`, before paying for
    its aura query: when the reference's own roster does not contain the
    player its leaderboard row names, `find_player` can never resolve them,
    and fetching first would pay for a query with no use. A member whose
    counterpart cannot be resolved, or whose aura fetch fails (`_auras`
    returns `None`), keeps `auras=None` — `compare_uptime_sample` already
    states how many references had no aura data, rather than the whole
    comparison being discarded.

    `our_auras` is our own player's data, shared across every member inside
    `compare_uptime_sample` — not a per-member fetch — so it is fetched
    exactly once, the first time any counterpart resolves at all. A sample in
    which no member's counterpart resolves fetches it not at all.

    A spent hourly budget is not one member's missing aura data: `_auras`
    re-raises `RateLimitExceeded`, and so the loop stops there.
    """
    our_auras: PlayerAuras | None = None
    our_auras_fetched = False
    updated_members: list[ParseMember] = []
    for member in sample.members:
        their_player = find_player(member.players, member.character_name)
        if their_player is None:
            updated_members.append(member)
            continue
        if not our_auras_fetched:
            our_auras = _auras(ours, our_run.report_code, our_run.fight_id, subject.actor_id)
            our_auras_fetched = True
        updated_members.append(
            member.model_copy(
                update={
                    "auras": _auras(
                        references,
                        member.report_code,
                        member.fight_id,
                        their_player.actor_id,
                    )
                }
            )
        )
    return sample.model_copy(update={"members": tuple(updated_members)}), our_auras


def _debuff_log(runs: WclRunRepository, code: str, fight_id: int) -> DebuffLog | None:
    """One fight's enemy-debuff log, or None if it cannot be had.

    Swallowed and re-raised on the same terms as `_auras`: a failed stream must
    not discard a report already paid for, and `compare.uptime.debuff.unavailable`
    states the gap. A spent budget alone is re-raised, because it is every
    later fetch's failure too.
    """
    try:
        return runs.debuff_log(code, fight_id)
    except RateLimitExceeded:
        raise
    except (IngestError, WclError, httpx.HTTPError):
        return None


def _fetch_parse_debuffs(
    sample: ParseSample,
    references: WclRunRepository,
    our_log: Callable[[], DebuffLog | None],
    our_run: Run,
    subject: Player,
) -> tuple[ParseSample, KeyDebuffs | None]:
    """Every parse member's own debuffs over every enemy of its key, and our subject's.

    The rule is `_fetch_parse_auras`'s. A member whose counterpart cannot be
    found in its own roster is left without debuff data, unfetched. Our own
    side is built only once some member's counterpart resolves. `our_log` is
    shared across every subject of one run, because the stream covers the
    whole group: the caller memoises it, so our stream is requested once at
    most. A reference's stream is paid for once, and a later subject drawing
    the same reference reads it back from the disk cache.

    Our side is read with the run's players, so a debuff a teammate's
    application replaces is found shared. A reference is read with none:
    sharing can only lower a reference's share, which moves the median down
    and so never makes ours read wrongly below.
    """
    ours: KeyDebuffs | None = None
    ours_built = False
    members: list[ParseMember] = []
    for member in sample.members:
        their_player = find_player(member.players, member.character_name)
        if their_player is None:
            members.append(member)
            continue
        if not ours_built:
            log = our_log()
            players = frozenset(player.actor_id for player in our_run.players)
            ours = (
                None
                if log is None
                else key_debuffs(log, our_run.pulls, subject.actor_id, players)
            )
            ours_built = True
        their_log = _debuff_log(references, member.report_code, member.fight_id)
        members.append(
            member.model_copy(
                update={
                    "debuffs": None
                    if their_log is None
                    else key_debuffs(
                        their_log, member.pulls, their_player.actor_id, frozenset()
                    )
                }
            )
        )
    return sample.model_copy(update={"members": tuple(members)}), ours


def _parse_sample_size(subject: ComparisonSubject) -> int:
    """How many parse references this player's comparison actually drew.

    A sample nobody could fill and a sample never drawn read the same to a
    reader — the leaderboard offered nothing — so both count zero.
    """
    return len(subject.parse.members) if subject.parse else 0


class RunAnalysis(NamedTuple):
    """Everything one Mythic+ run's analysis produced, before anything is written.

    `analyze` writes it as one findings file and one page; `character` writes it
    the same way and reads it again across runs. The data files the page builder
    needs ride along, so the page is built from exactly what the analysers read.
    """

    loaded: LoadedRun
    findings: list[Finding]
    subject: Player
    subjects: list[ComparisonSubject]
    speed_sample: SpeedSample | None
    compared_slugs: frozenset[str] | None
    reference_records: tuple[ReferenceRecord, ...]
    tables: dict[str, PlayerMeasures]
    defensives: Defensives
    consumables: Consumables
    externals: Externals
    throughput: ThroughputCooldowns
    roles: Roles


def _text_of_note(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        # UnicodeDecodeError's own message never names the file it came from.
        raise ValueError(f"{path}: {error}") from error


def _read_note(
    path: Path | None, parse: Callable[[str, str], Note] = parse_run_note
) -> Note | None:
    """A page's note, refused before anything is fetched if it says what a note may not.

    `parse` is the page's own reading of a note: a run's unless a command names
    another. Read before anything is fetched: a typo in the path must cost
    nothing, and must never quietly produce a report that opens on no note.
    """
    return None if path is None else parse(str(path), _text_of_note(path))


def analyse_run(
    repository: WclRunRepository,
    cache_dir: Path,
    code: str,
    fight_id: int | None,
    *,
    players: Sequence[str] = (),
    all_players: bool = False,
    no_compare: bool = False,
    throughput_ceiling: bool = False,
) -> RunAnalysis:
    """Analyse one Mythic+ run and compare it, exactly as `analyze` does, writing nothing.

    Raises what `analyze` reports: `ValueError`, `WclError`, `httpx.HTTPError`
    and `OSError`. The caller decides whether one failed run stops it.
    """
    loaded = repository.load(code, fight_id)
    # Fetched here, once, so the comparison below and the report builder
    # after it both see the same LoadedRun -- a --no-compare report still
    # gets its own roster's cover windows.
    loaded = load_run_with_auras(repository, code, loaded.run.fight_id, loaded)
    # Loaded once and shared: the analysers and the death cards must read
    # the same cooldowns, or the page and the findings disagree.
    defensives, externals = load_saving_tools()
    consumables = load_consumables()
    consumable_buffs = load_consumable_buffs()
    aura_groups = load_aura_groups()
    throughput = load_throughput_cooldowns()
    roles = load_roles()
    slot_names = load_slot_names()
    # The comparison's combat-potion family reads this one category rather
    # than all of `consumables`: `for_survival()` excludes it (it shares no
    # cooldown with a health potion), but `categories` still carries it.
    combat_potion_ids = next(
        (category.ability_ids for category in consumables.categories
         if category.name == "combat potion"),
        (),
    )
    findings = analyse(
        loaded,
        load_season_data(),
        defensives,
        consumables,
        throughput,
        roles=roles,
        include_cooldown_ceiling=throughput_ceiling,
        answers=answers_for(loaded.run.players, throughput, externals, roles),
    )

    # The roster's own spelling, disambiguated where two members share a
    # name, computed once and read by everything that names a player: the
    # names `--player` accepts, the roster a refusal lists, and the name
    # stamped onto every comparison subject below. One mapping rather than
    # three calls, so a finding's title, a card heading, a provenance row
    # and the argument that asked for them cannot spell a player
    # differently.
    names = display_names(loaded.run.players)
    subject, to_compare = _resolve_requested(
        loaded.run.players, loaded.run.owner_name, players, all_players, names
    )
    speed_sample: SpeedSample | None = None
    # Everyone the comparison was asked for: the subject, then the order
    # the reader named the rest, then whoever `--all-players` swept up.
    # That is not the order the cards come in -- those are the subject
    # first and the roster's own order behind -- so nothing may read this
    # sequence as a card order. It is the one source for *who* was
    # compared: the slugs stamped onto the findings, the slugs the report
    # matches cards by, the JSON's own list, the per-player sample sizes
    # and the page's icons are all read off it, so none of them can drift
    # from another. Empty means the comparison did not run.
    subjects: list[ComparisonSubject] = []
    compared_slugs: frozenset[str] | None = None
    reference_records: tuple[ReferenceRecord, ...] = ()
    tables: dict[str, PlayerMeasures] = {}
    if not no_compare:
        rankings, references = build_reference_repositories(repository.client, cache_dir)
        # The only place this command mints a slug: the comparison stamps a
        # player's slug onto every finding it emits about them, and the report
        # matches their card by it. The name beside it is `names`' spelling,
        # so a provenance row naming a player names the same one their card
        # does -- and the same one `--player` would have to be given.
        slugs = slugs_by_actor(loaded.run.players)
        requested: tuple[RequestedPlayer, ...] = tuple(
            RequestedPlayer(
                player=one, slug=slugs[one.actor_id], name=names[one.actor_id]
            )
            for one in to_compare
        )
        # Every candidate `_samples` weighed comes back as `reference_records`,
        # carried onto both the report's provenance below and the comparison
        # block of the findings JSON.
        speed_sample, parse_samples, reference_records = _samples(
            rankings, references, loaded.run, requested
        )

        # One enemy-debuff stream covers the whole group, so every subject
        # reads the same one: memoised, it is requested once at most (a
        # failure is not cached on disk, so the memo is what stops a second
        # request), and only once some member's counterpart resolves.
        our_debuff_log = functools.cache(
            lambda: _debuff_log(repository, loaded.run.report_code, loaded.run.fight_id)
        )
        for player_to_compare, slug, name in requested:
            sample, our_auras = _fetch_parse_auras(
                parse_samples[player_to_compare.actor_id],
                repository,
                references,
                loaded.run,
                player_to_compare,
            )
            sample, our_debuffs = _fetch_parse_debuffs(
                sample, references, our_debuff_log, loaded.run, player_to_compare
            )
            subjects.append(
                ComparisonSubject(
                    player=player_to_compare,
                    slug=slug,
                    display_name=name,
                    parse=sample,
                    our_auras=our_auras,
                    our_debuffs=our_debuffs,
                    consumable_buffs=consumable_buffs,
                    aura_groups=aura_groups,
                    potion_ids=combat_potion_ids,
                    slot_names=slot_names,
                )
            )
        compared_slugs = frozenset(one.slug for one in subjects)

        findings += compare(ours=loaded, speed=speed_sample, subjects=subjects)
        tables = comparison_measures(ours=loaded, subjects=subjects)
        findings = rank_findings(findings)
    return RunAnalysis(
        loaded=loaded,
        findings=findings,
        subject=subject,
        subjects=subjects,
        speed_sample=speed_sample,
        compared_slugs=compared_slugs,
        reference_records=reference_records,
        tables=tables,
        defensives=defensives,
        consumables=consumables,
        externals=externals,
        throughput=throughput,
        roles=roles,
    )


def _subject_slug(analysis: RunAnalysis) -> str:
    """The subject's fragment id, or nothing where nobody was compared."""
    return analysis.subjects[0].slug if analysis.subjects else ""


def _tempo(analysis: RunAnalysis) -> TempoMeasures | None:
    """The run's group figures beside the fast runs', or None where the run was not
    compared or its sample is below the floor."""
    if analysis.speed_sample is None:
        return None
    return tempo_measures(analysis.loaded, analysis.speed_sample)


def analysis_figures(analysis: RunAnalysis) -> tuple[Figure, ...]:
    """Every figure of one analysed run: what a note about it may name."""
    slug = _subject_slug(analysis)
    return run_figures(
        analysis.loaded, _tempo(analysis), analysis.findings, analysis.tables.get(slug), slug
    )


def run_payload(analysis: RunAnalysis) -> dict[str, Any]:
    """The findings file's contents for one analysed run."""
    run = analysis.loaded.run
    speed_sample = analysis.speed_sample
    subjects = analysis.subjects
    return {
        "report_code": run.report_code,
        "fight_id": run.fight_id,
        "dungeon_name": run.dungeon_name,
        "keystone_level": run.keystone_level,
        "keystone_time_seconds": run.keystone_time_seconds,
        "in_time": run.keystone_bonus >= 1,
        "player": analysis.subject.name,
        "comparison": {
            "compared": bool(
                (speed_sample and speed_sample.members)
                or any(_parse_sample_size(one) for one in subjects)
            ),
            # Who was compared, subject first. An empty list says nobody was
            # asked for, which a reader can now tell from a leaderboard that
            # had nothing to offer without inspecting the findings.
            "players": [one.slug for one in subjects],
            "sample_size": {
                "speed": len(speed_sample.members) if speed_sample else 0,
                # The parse axis is drawn once per player, so its size is a
                # figure per player: one number could only ever describe one
                # of them, and would under-report the rest.
                "parse": {one.slug: _parse_sample_size(one) for one in subjects},
            },
            "references": [
                {
                    "axis": record.axis,
                    "report_code": record.report_code,
                    "fight_id": record.fight_id,
                    "keystone_level": record.keystone_level,
                    "url": record.url,
                    "loaded": record.loaded,
                    "reason": record.reason,
                    "from_cache": record.from_cache,
                    "player_slug": record.player_slug,
                    "player_name": record.player_name,
                }
                for record in analysis.reference_records
            ],
        },
        "findings_are_ranked_not_additive": FINDINGS_ARE_RANKED_NOT_ADDITIVE,
        "findings": [finding.model_dump(mode="json") for finding in analysis.findings],
        # What a note about this run may name in braces, each value written out
        # as the page writes it. A session drafting a note reads its keys here.
        "figures": [figure.model_dump(mode="json") for figure in analysis_figures(analysis)],
        "comparison_tables": {
            slug: measured.model_dump(mode="json") for slug, measured in analysis.tables.items()
        },
    }


def findings_file(report_code: str, fight_id: int) -> str:
    """The run's findings file name: what `write_findings` writes, and what a
    character page's own file names for each of its runs."""
    return f"{report_code}-{fight_id}.findings.json"


def write_findings(analysis: RunAnalysis, out: Path) -> Path:
    """Write the run's findings file under `out`, creating `out`, and return its path."""
    run = analysis.loaded.run
    written = out / findings_file(run.report_code, run.fight_id)
    out.mkdir(parents=True, exist_ok=True)
    # Real rosters contain non-ASCII names; write_text's default encoding is
    # locale-dependent (commonly cp1252 on Windows) and would raise on them.
    written.write_text(
        json.dumps(run_payload(analysis), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return written


def run_report(analysis: RunAnalysis, note: Note | None, fetched_at: str) -> Report:
    """One analysed run's page, before it is rendered. `note` is the run's, already checked
    against its figures, or None for a page that opens on its tiles."""
    return build_report(
        analysis.loaded,
        analysis.findings,
        analysis.speed_sample,
        analysis.compared_slugs,
        analysis.subject,
        note,
        fetched_at,
        analysis.defensives,
        analysis.consumables,
        externals=analysis.externals,
        self_resurrections=load_self_resurrections(),
        throughput=analysis.throughput,
        reference_records=analysis.reference_records,
        comparison_measures=analysis.tables,
        roles=analysis.roles,
        figures=analysis_figures(analysis),
    )


def write_page(analysis: RunAnalysis, out: Path, note: Note | None, fetched_at: str) -> Path:
    """Write the run's report page under `out` and return its path. `note` is the run's,
    already checked against its figures, or None for a page that opens on its tiles."""
    run = analysis.loaded.run
    report_file = out / f"{run.report_code}-{run.fight_id}.html"
    report_file.write_text(
        render(
            run_report(analysis, note, fetched_at),
            icons=build_icons(
                analysis.loaded,
                tuple(one.parse for one in analysis.subjects if one.parse is not None),
                tuple(one.our_auras for one in analysis.subjects),
            ),
        ),
        encoding="utf-8",
    )
    return report_file


@app.command()
def analyze(
    report: str = typer.Argument(..., help="Report URL or code"),
    fight: int | None = typer.Option(None, help="Fight ID; defaults to the only keystone run"),
    throughput_ceiling: bool = typer.Option(
        False,
        "--throughput-ceiling",
        help="Also report throughput cooldowns used far below what their cooldown allowed",
    ),
    player: list[str] = typer.Option(
        [],
        "--player",
        help="Compare this player against top parses of their specialisation. "
        "Repeatable; the first one given is the report's subject. "
        "Defaults to the report owner.",
    ),
    all_players: bool = typer.Option(
        False,
        "--all-players",
        help="Compare every player in the run, not only the subject",
    ),
    no_compare: bool = typer.Option(
        False, "--no-compare", help="Skip both reference runs and analyse in isolation"
    ),
    note: Path | None = typer.Option(
        None,
        help="A note to open the report on: a TOML file holding a headline, a summary "
        "and points to work on, each figure named in braces by its key in the findings file",
    ),
    cache_dir: Path = typer.Option(DEFAULT_CACHE_DIR, help="Where to cache API responses"),
    out: Path = typer.Option(Path("out"), help="Where to write the findings JSON and HTML report"),
) -> None:
    """Analyse a Mythic+ run and write its findings as JSON and an HTML report."""
    # See the matching comment on `fetch`: Windows gives the process a
    # locale-dependent stdout encoding that cannot hold non-ASCII names.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        written_note = _read_note(note)
        code, fight_from_url = parse_report_url(report)
        repository = build_repository(cache_dir)
        repository.rate_limit()  # opens the ledger that _quota_sentence sums
        analysis = analyse_run(
            repository,
            cache_dir,
            code,
            fight if fight is not None else fight_from_url,
            players=player,
            all_players=all_players,
            no_compare=no_compare,
            throughput_ceiling=throughput_ceiling,
        )
        if written_note is not None:
            # Before any file is written: a note that names a figure this run does
            # not have must leave no page behind that opens on half a sentence.
            check_note(str(note), written_note, analysis_figures(analysis))
        after = repository.rate_limit()
    except (ValueError, WclError, httpx.HTTPError, OSError) as error:
        typer.secho(str(error), err=True, fg="red")
        raise typer.Exit(1) from error

    # A guard of its own, because this phase fails differently from the one
    # above: nothing here can be degraded or retried, and a failure can arrive
    # after the findings have been written and announced. `OSError` alone --
    # the API errors the first block names cannot reach a filesystem write.
    try:
        written = write_findings(analysis, out)
        typer.echo(f"{len(analysis.findings)} findings written to {written}")
        report_file = write_page(
            analysis, out, written_note, datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    except OSError as error:
        typer.secho(str(error), err=True, fg="red")
        raise typer.Exit(1) from error

    typer.echo(f"report written to {report_file}")
    typer.echo(_quota_sentence(after, repository.client.costs), err=True)
    _echo_cost_breakdown(repository.client.costs)


NO_ZONE_MESSAGE = (
    "No zone given. Add ?zone=<id> to the character URL or pass --zone: the id is the number "
    "after zone= in the character page's address once a Mythic+ season is selected there."
)


def _character_parts(ref: CharacterRef) -> CharacterRef:
    """The reference, refused if its realm or name could leave the output directory.

    Both are percent-decoded, so a pasted `%2F` arrives as a separator. Neither
    a realm slug nor a character name holds one, and each becomes part of one
    directory name, so a separator is refused before anything is fetched.
    """
    for part in (ref.realm, ref.name):
        if "/" in part or "\\" in part:
            raise ValueError(f"{part!r} is not a realm or character name")
    return ref


def _character_run(analysis: RunAnalysis, chosen: ChosenRun) -> CharacterRun:
    """What one analysed run hands to the cross-run reading."""
    loaded = analysis.loaded
    run = loaded.run
    slug = _subject_slug(analysis)
    return CharacterRun(
        report_code=run.report_code,
        fight_id=run.fight_id,
        dungeon=chosen.dungeon,
        encounter_id=chosen.encounter_id,
        keystone_level=run.keystone_level,
        in_time=run.keystone_bonus >= 1,
        subject_slug=slug,
        subject_deaths=sum(
            1 for death in loaded.deaths if death.actor_id == analysis.subject.actor_id
        ),
        findings=tuple(analysis.findings),
        measures=analysis.tables.get(slug),
        tempo=_tempo(analysis),
    )


@app.command()
def character(
    url: str = typer.Argument(..., help="Warcraft Logs character page URL"),
    zone: int | None = typer.Option(None, help="Zone id; defaults to the URL's ?zone="),
    spec: str | None = typer.Option(
        None, help="Specialisation to read; defaults to the one with the most ranked runs"
    ),
    note: Path | None = typer.Option(
        None,
        help="A note to open the page on: a TOML file holding a headline, a summary "
        "and points to work on, each figure named in braces by its key in character.json",
    ),
    cache_dir: Path = typer.Option(DEFAULT_CACHE_DIR, help="Where to cache API responses"),
    out: Path = typer.Option(Path("out"), help="Where to write the character's directory"),
) -> None:
    """Read one recent high key per dungeon for one character and state what repeats."""
    # See the matching comment on `fetch`: Windows gives the process a
    # locale-dependent stdout encoding that cannot hold non-ASCII names.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    fetched_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    try:
        written_note = _read_note(note, parse_character_note)
        ref = _character_parts(parse_character_url(url))
        zone_id = zone if zone is not None else ref.zone_id
        if zone_id is None:
            raise ValueError(NO_ZONE_MESSAGE)
        repository = build_repository(cache_dir)
        repository.rate_limit()  # opens the ledger that _quota_sentence sums
        characters = WclCharacterRepository(repository.client, _transient_cache(cache_dir))
        found_zone = characters.zone(zone_id)
        # Before the runs are listed: a raid zone's rankings are not keys, and
        # listing them would spend points on runs this command cannot read.
        require_mythic_plus(found_zone)
        selection = select_runs(
            found_zone,
            characters.ranked_runs(ref.name, ref.realm, ref.region, found_zone),
            spec,
        )
        # Not the player slug: it reduces every wholly non-Latin name to one
        # fallback, and two such characters on a realm would share a directory.
        # The realm is already a Warcraft Logs slug and a character name is
        # letters only; `_character_parts` refused a separator in either.
        directory = out / f"{ref.region}-{ref.realm}-{ref.name.casefold()}"
        directory.mkdir(parents=True, exist_ok=True)

        runs: list[CharacterRun] = []
        failed: list[FailedRun] = []
        # Every loaded run's icon names, merged: a cross-run finding names an
        # ability, and only a run's own dictionary knows its art.
        icons: dict[int, str] = {}
        for chosen in selection.chosen:
            label = f"{chosen.dungeon} +{chosen.keystone_level}"
            try:
                analysis = analyse_run(
                    repository, cache_dir, chosen.report_code, chosen.fight_id, players=[ref.name]
                )
            except RateLimitExceeded:
                # A spent budget is not one bad run: every run after it would
                # fail the same way, so the command stops and says so.
                raise
            except (ValueError, WclError, httpx.HTTPError) as error:
                # OSError is left to the guard around the loop: it is the disk
                # or the cache, not this run, and the next write would fail too.
                typer.secho(f"{label}: {error}", err=True, fg="yellow")
                failed.append(FailedRun(
                    dungeon=chosen.dungeon, keystone_level=chosen.keystone_level,
                    report_code=chosen.report_code, fight_id=chosen.fight_id, reason=str(error),
                ))
                continue
            # The findings file first: `write_page` expects its directory to exist
            # and leaves creating it to `write_findings`, so this order is its
            # precondition, kept even though this directory was made above.
            written = write_findings(analysis, directory)
            write_page(analysis, directory, None, fetched_at)
            typer.echo(f"{label}: {len(analysis.findings)} findings written to {written}")
            icons.update(icon_names(
                analysis.loaded,
                tuple(one.parse for one in analysis.subjects if one.parse is not None),
                tuple(one.our_auras for one in analysis.subjects),
            ))
            runs.append(_character_run(analysis, chosen))
        after = repository.rate_limit()
    except (ValueError, WclError, httpx.HTTPError, OSError) as error:
        typer.secho(str(error), err=True, fg="red")
        raise typer.Exit(1) from error

    findings = consistent_directions(runs) + repeated_judgements(runs)
    figures = page_figures(runs, selection, findings)
    if written_note is not None:
        # Before either of the character's own files is written: a note that names a
        # figure these runs do not have must leave no page behind that opens on half
        # a sentence. Each run's own files were written as it was read, and stay.
        try:
            check_character_note(str(note), written_note, figures)
        except ValueError as error:
            typer.secho(str(error), err=True, fg="red")
            raise typer.Exit(1) from error
    ledger = group_ledger(runs)
    subject = CharacterSubject(
        name=ref.name, realm=ref.realm, region=ref.region, zone_name=found_zone.name
    )
    payload = {
        "character": {
            "name": ref.name, "realm": ref.realm, "region": ref.region,
            "zone_id": found_zone.zone_id, "zone_name": found_zone.name, "spec": selection.spec,
        },
        "asked_for": {"url": url, "zone": zone, "spec": spec},
        "runs": [
            {
                "dungeon": run.dungeon, "encounter_id": run.encounter_id,
                "keystone_level": run.keystone_level, "in_time": run.in_time,
                "report_code": run.report_code, "fight_id": run.fight_id,
                "findings_file": findings_file(run.report_code, run.fight_id),
                "report_file": run_file(run.report_code, run.fight_id),
                "subject_deaths": run.subject_deaths,
                "tempo": run.tempo.model_dump(mode="json") if run.tempo else None,
            }
            for run in runs
        ],
        "failed": [one.model_dump(mode="json") for one in failed],
        "left_out": [one.model_dump(mode="json") for one in selection.left_out],
        "rules": {
            "levels_below_top": LEVELS_BELOW_TOP,
            "repeat_min_runs": REPEAT_MIN_RUNS,
            "min_direction_runs": MIN_DIRECTION_RUNS,
            "direction_rate_floor": DIRECTION_RATE_FLOOR,
            "direction_share_floor": DIRECTION_SHARE_FLOOR,
        },
        "findings_are_ranked_not_additive": CHARACTER_FINDINGS_ARE_RANKED_NOT_ADDITIVE,
        "findings": [finding.model_dump(mode="json") for finding in findings],
        # `time_withheld_reason` rides along: it says why a run is missing from
        # the time column when its completion time was withheld.
        "group_ledger": ledger.model_dump(mode="json"),
        # Every value a note of these runs may name, by the key it names it with.
        "figures": [figure.model_dump(mode="json") for figure in figures],
    }
    try:
        written = directory / "character.json"
        written.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        page = directory / "character.html"
        page.write_text(
            render_character(
                build_character_report(
                    subject, selection, runs, failed, findings, ledger, written_note, fetched_at
                ),
                icons=CdnIcons(icons),
            ),
            encoding="utf-8",
        )
    except OSError as error:
        typer.secho(str(error), err=True, fg="red")
        raise typer.Exit(1) from error

    typer.echo(f"{len(findings)} findings written to {written}")
    typer.echo(f"page written to {page}")
    typer.echo(_quota_sentence(after, repository.client.costs), err=True)
    _echo_cost_breakdown(repository.client.costs)


@app.command()
def raid(
    report: str = typer.Argument(..., help="Report URL or code"),
    fight: int | None = typer.Option(None, help="Fight ID; defaults to the only boss fight"),
    player: list[str] = typer.Option(
        [],
        "--player",
        help="Analyse this player as the report's subject. Repeatable; the first "
        "one given is the subject and the rest are named alongside it. "
        "Defaults to the report owner.",
    ),
    all_players: bool = typer.Option(
        False,
        "--all-players",
        help="Name every player in the run in the findings file, not only the subject. "
        "The mechanics comparison is raid-wide either way.",
    ),
    no_compare: bool = typer.Option(
        False, "--no-compare", help="Skip the reference kills and analyse this fight in isolation"
    ),
    cache_dir: Path = typer.Option(DEFAULT_CACHE_DIR, help="Where to cache API responses"),
    out: Path = typer.Option(Path("out"), help="Where to write the findings JSON"),
) -> None:
    """Analyse a raid boss fight and write its findings as JSON.

    A sibling of `analyze`, not a mode of it. A boss fight carries no keystone
    timer, no enemy-forces requirement and no pulls worth ranking a throughput
    cooldown against, so the two flags that need one are not offered here at
    all -- not disabled, simply absent. `--player`, `--all-players` and
    `--no-compare` behave as they do for `analyze`: they choose the report's
    subject and who else is named alongside it, and `--no-compare` skips the
    execution-leaderboard sample the mechanics comparison draws on.

    The mechanics comparison itself is drawn once for the whole encounter, not
    per player -- `compare_mechanics` states its own figure "This raid", the
    same way `analyze`'s speed axis is compared once for the whole run rather
    than per subject. `--player` and `--all-players` decide who the report's
    subject is and who is named in the findings file's `comparison.players`;
    they do not narrow which ability-taken table feeds the comparison.
    """
    # See the matching comment on `fetch`: Windows gives the process a
    # locale-dependent stdout encoding that cannot hold non-ASCII names.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        code, fight_from_url = parse_report_url(report)
        repository = build_repository(cache_dir)
        repository.rate_limit()  # opens the ledger that _quota_sentence sums
        loaded = repository.load_encounter(code, fight if fight is not None else fight_from_url)
        # Fetched here, once, so every consumer below sees the same
        # LoadedEncounter -- a held-or-faded answer drawn from bands is silent
        # for a player whose table was never fetched, and the parse-subject
        # loop below only ever fetched one for a comparable subject.
        loaded = load_encounter_with_auras(repository, code, loaded.encounter.fight_id, loaded)
        # Loaded once and shared, exactly as `analyze` shares them between its
        # analysers and its report builder -- there is no report builder here
        # yet, but a later plan that adds one must still read the same data
        # this command already paid for.
        defensives, externals = load_saving_tools()
        consumables = load_consumables()
        roles = load_roles()
        # It answers the raid's heaviest moments with the externals, which also
        # feed the death recaps: one read each, shared by the analysis and the page.
        throughput = load_throughput_cooldowns()
        # Loaded once and passed to both `analyse_encounter` and
        # `build_raid_report` below, so the per-player pace windows and the
        # death recaps read the same self-resurrection list.
        self_resurrections = load_self_resurrections()
        aura_groups = load_aura_groups()
        # The base cooldown from which the game gives a cooldown back between
        # two pulls of a raid boss. Read once and handed to the analysis and
        # the page alike, so a finding and a card judge one cooldown one way.
        given_back_seconds = load_raid_cooldowns_given_back()

        encounter = loaded.encounter
        # The roster's own spelling, computed once and read by everything that
        # names a player below -- see the matching comment in `analyze`.
        names = display_names(encounter.players)
        subject, to_compare = _resolve_requested(
            encounter.players, encounter.owner_name, player, all_players, names
        )

        mechanics_sample = MechanicsSample()
        our_abilities: tuple[AbilityTakenRow, ...] = ()
        reference_records: tuple[ReferenceRecord, ...] = ()
        parse_subjects: tuple[ParseSubject, ...] = ()
        pace_sample: PaceSample | None = None
        if not no_compare:
            transient = DiskCache(
                cache_dir / REFERENCE_CACHE_SUBDIR, max_age_seconds=REFERENCE_CACHE_SECONDS
            )
            encounter_rankings = WclEncounterRankingRepository(repository.client, transient)
            mechanics_sample, reference_records = _mechanics_sample(
                encounter_rankings, repository.client, transient, encounter
            )
            # A kill and a wipe both read pace, against the mechanics sample's own
            # members, so the page's comparisons stand on one sample. Per-player
            # pace stays a wipe's: `pace_player.py` gates it.
            pace_sample, pace_records = load_pace_sample(
                repository.client,
                repository.cache,
                transient,
                encounter,
                tuple(member.row for member in mechanics_sample.members),
            )
            reference_records += pace_records
            # Our own report's responses never expire, so this is cached
            # beside every other query `load_encounter` already issued for it,
            # not in the transient store the reference kills' tables share.
            our_abilities, _ = _ability_taken(
                repository.client, repository.cache, encounter.report_code, encounter.fight_id
            )
            # The reference reports this axis draws go in the transient store
            # beside the reference kills': they are other players' logs, kept
            # for one comparison and expired, never warehoused.
            parse_subjects, parse_records = _parse_samples(
                encounter_rankings,
                repository,
                WclRunRepository(repository.client, transient),
                loaded,
                to_compare,
                names,
                aura_groups,
            )
            reference_records += parse_records

        compared_slugs: frozenset[str] | None = None
        if parse_subjects:
            compared_slugs = frozenset(one.slug for one in parse_subjects)

        findings = analyse_encounter(
            loaded,
            defensives,
            consumables,
            roles=roles,
            mechanics=mechanics_sample,
            our_abilities=our_abilities,
            parse_subjects=parse_subjects,
            pace=pace_sample,
            self_resurrections=self_resurrections,
            answers=answers_for(encounter.players, throughput, externals, roles),
            given_back_seconds=given_back_seconds,
        )
        after = repository.rate_limit()
    except (ValueError, WclError, httpx.HTTPError, OSError) as error:
        typer.secho(str(error), err=True, fg="red")
        raise typer.Exit(1) from error

    payload = {
        "report_code": encounter.report_code,
        "fight_id": encounter.fight_id,
        "boss_name": encounter.boss_name,
        "difficulty": encounter.difficulty,
        "partition": encounter.partition,
        "size": encounter.size,
        "kill": encounter.kill,
        "fight_percentage": encounter.fight_percentage,
        "duration_seconds": encounter.duration_seconds,
        # Where the partition every leaderboard was queried at came from: this
        # report's own rankings row, or the dated file that stands in when a
        # wipe leaves no row to read one off.
        "partition_source": loaded.partition_source,
        "player": subject.name,
        "comparison": {
            "compared": bool(
                mechanics_sample.members
                or any(one.sample.members for one in parse_subjects)
            ),
            # Who `--player`/`--all-players` named, subject first -- the same
            # promise `analyze`'s own "players" list keeps. Empty only when
            # nobody could be named at all, which never happens here: the
            # subject always resolves to at least the report owner.
            "players": [names[one.actor_id] for one in to_compare],
            # What this command reports throughput on, and which single board
            # its reference kills were drawn from. Both are statements about
            # the method rather than about what was found, so both stand
            # whatever the leaderboards answered.
            "metrics": list(DAMAGE_METRICS),
            "sample_board": SAMPLE_BOARD,
            "sample_size": {
                "mechanics": len(mechanics_sample.members),
                # The parse axis is drawn per specialisation and read per
                # player, so its size is a figure per player: one number could
                # only ever describe one of them.
                "parse": {
                    one.display_name: len(one.sample.members) for one in parse_subjects
                },
            },
            "references": [
                {
                    "axis": record.axis,
                    "report_code": record.report_code,
                    "fight_id": record.fight_id,
                    "keystone_level": record.keystone_level,
                    "url": record.url,
                    "loaded": record.loaded,
                    "reason": record.reason,
                    "from_cache": record.from_cache,
                    "player_slug": record.player_slug,
                    "player_name": record.player_name,
                }
                for record in reference_records
            ],
        },
        "findings_are_ranked_not_additive": RAID_FINDINGS_ARE_RANKED_NOT_ADDITIVE,
        "findings": [finding.model_dump(mode="json") for finding in findings],
        "comparison_tables": {},
    }

    written = out / f"{encounter.report_code}-{encounter.fight_id}.findings.json"
    report_file = out / f"{encounter.report_code}-{encounter.fight_id}.html"
    # A guard of its own, because this phase fails differently from the one
    # above: nothing here can be degraded or retried, and a failure can arrive
    # after the findings have been computed. `OSError` alone -- the API
    # errors the first block names cannot reach a filesystem write.
    try:
        out.mkdir(parents=True, exist_ok=True)
        # Real rosters contain non-ASCII names; write_text's default encoding is
        # locale-dependent (commonly cp1252 on Windows) and would raise on them.
        written.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        typer.echo(f"{len(findings)} findings written to {written}")

        report_file.write_text(
            render_raid(
                build_raid_report(
                    loaded,
                    findings,
                    subject,
                    compared_slugs,
                    datetime.now().strftime("%Y-%m-%d %H:%M"),
                    defensives,
                    consumables,
                    roles=roles,
                    externals=externals,
                    self_resurrections=self_resurrections,
                    reference_records=reference_records,
                    pace=pace_sample,
                    throughput=throughput,
                    given_back_seconds=given_back_seconds,
                ),
                icons=build_icons(
                    loaded,
                    tuple(one.sample for one in parse_subjects),
                    tuple(one.our_auras for one in parse_subjects),
                ),
            ),
            encoding="utf-8",
        )
    except OSError as error:
        typer.secho(str(error), err=True, fg="red")
        raise typer.Exit(1) from error

    typer.echo(f"report written to {report_file}")
    typer.echo(_quota_sentence(after, repository.client.costs), err=True)
    _echo_cost_breakdown(repository.client.costs)


@app.command()
def progression(
    report: str = typer.Argument(..., help="Report URL or code"),
    boss: int | None = typer.Option(
        None, help="Encounter id; required when the report holds more than one boss"
    ),
    difficulty: int | None = typer.Option(
        None, help="Difficulty id; defaults to the boss's own first fight in the report"
    ),
    cache_dir: Path = typer.Option(DEFAULT_CACHE_DIR, help="Where to cache API responses"),
    out: Path = typer.Option(Path("out"), help="Where to write the findings JSON"),
) -> None:
    """Analyse a night of attempts on one raid boss and write its findings as JSON.

    A sibling of `raid`, not a mode of it: `raid` compares one fight against
    other reports' kills, while this compares a report's own attempts at one
    boss against each other, which is what makes it an order of magnitude
    cheaper -- one query answers every fight in the report's metadata at
    once, and each qualifying attempt costs one more pair of streams: its
    deaths and its damage taken. It still draws no external reference, so
    `--player`, `--all-players` and `--no-compare` do not apply here and are
    not offered.

    The page beside the findings carries five tabs -- Summary, Attempts,
    Repeats, Best attempt, Provenance -- which hold the night's shape: how deep
    each attempt got, what kept ending it, and what the deepest one did
    differently. It deliberately redraws no single attempt's anatomy: health
    curves, death cards and defensive states belong to `wowperf raid --fight
    N`, and the findings that want one carry that invocation.
    """
    # See the matching comment on `fetch`: Windows gives the process a
    # locale-dependent stdout encoding that cannot hold non-ASCII names.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        code, _ = parse_report_url(report)
        repository = build_repository(cache_dir)
        repository.rate_limit()  # opens the ledger that _quota_sentence sums
        progression = repository.load_progression(code, boss, difficulty)
        deep = repository.load_progression_attempts(progression)
        findings = rank_raid_findings(analyse_progression(deep))
        after = repository.rate_limit()
    except (ValueError, WclError, httpx.HTTPError, OSError) as error:
        typer.secho(str(error), err=True, fg="red")
        raise typer.Exit(1) from error

    payload = {
        "report_code": progression.report_code,
        "encounter_id": progression.encounter_id,
        "boss_name": progression.boss_name,
        "difficulty": progression.difficulty,
        "size": progression.size,
        "killed": progression.killed,
        "attempts_counted": len(progression.attempts),
        "attempts_discarded": len(progression.discarded),
        "attempts_deepened": len(deep.loaded),
        "separates_wipes": progression.separates_wipes,
        "phases": [phase.model_dump(mode="json") for phase in progression.phases],
        "findings_are_ranked_not_additive": PROGRESSION_FINDINGS_ARE_RANKED_NOT_ADDITIVE,
        "findings": [finding.model_dump(mode="json") for finding in findings],
    }

    written = out / f"{progression.report_code}-{progression.encounter_id}.progression.json"
    # A guard of its own, on the same reasoning `raid`'s write phase carries
    # one: this fails differently from the block above, and can fail after
    # the findings have already been computed.
    try:
        out.mkdir(parents=True, exist_ok=True)
        # Real rosters and boss names contain non-ASCII characters; write_text's
        # default encoding is locale-dependent (commonly cp1252 on Windows) and
        # would raise on them.
        written.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError as error:
        typer.secho(str(error), err=True, fg="red")
        raise typer.Exit(1) from error

    typer.echo(f"{len(findings)} findings written to {written}")

    report_file = out / f"{progression.report_code}-{progression.encounter_id}.progression.html"
    # A second guard, for the same reason the first one exists and `raid`'s
    # write phase carries its own: rendering fails differently from fetching,
    # and it fails after the findings have already been computed and written.
    try:
        report_file.write_text(
            render_progression(
                build_progression_report(
                    deep, findings, datetime.now().strftime("%Y-%m-%d %H:%M")
                ),
                # No icons, because this command fetches none.
                # `load_progression_attempts` reads the report's ability
                # dictionary for its names and drops the icon half, so every
                # `LoadedEncounter` it builds carries an empty `ability_icons`.
                # `build_icons` over the deepest of them would hand
                # `render_progression` a `CdnIcons` that resolves nothing --
                # the same blank page, dressed as an icon source. The `ability`
                # macro renders a bare name without one, which is what the
                # Mythic+ comparison tables drew for months.
                icons=None,
            ),
            encoding="utf-8",
        )
    except OSError as error:
        typer.secho(str(error), err=True, fg="red")
        raise typer.Exit(1) from error

    typer.echo(f"report written to {report_file}")
    typer.echo(_quota_sentence(after, repository.client.costs), err=True)
    _echo_cost_breakdown(repository.client.costs)


@app.command()
def night(
    report: str = typer.Argument(..., help="Report URL or code"),
    deep: list[int] = typer.Option(
        [],
        "--deep",
        help="Draw this pull's whole death anatomy -- its run-up timeline and its health "
        "curve. Repeatable, and priced per pull rather than per night.",
    ),
    no_deaths: bool = typer.Option(
        False,
        "--no-deaths",
        help="Draw no death card at all, which is the cheapest tier a pull can be read at",
    ),
    no_compare: bool = typer.Option(
        False,
        "--no-compare",
        help="Fetch no reference kill: no pull is compared against the kills",
    ),
    difficulty: int | None = typer.Option(
        None,
        help="Difficulty id; skips any boss this report holds only at another difficulty. "
        "Defaults per boss to that boss's own first fight in the report.",
    ),
    cache_dir: Path = typer.Option(DEFAULT_CACHE_DIR, help="Where to cache API responses"),
    out: Path = typer.Option(Path("out"), help="Where to write the findings JSON"),
) -> None:
    """Analyse every boss fight one report holds and write them as one page.

    The fourth sibling of `analyze`, `raid` and `progression`, and the widest:
    `raid` reads one pull, `progression` one boss's pulls, this one the whole
    report. There is no `--fight`, because covering every fight is the point.

    It draws no parse axis. That sample is per player per boss, and across a
    report it would cost an order of magnitude more than everything else here
    put together, so `--player` and `--all-players` are not offered, there
    being no per-player reference for them to widen. The page says once that
    no parse axis was drawn, rather than leaving six families silently
    missing.

    Every other comparison `raid --fight N` draws for a pull, this draws for
    every pull, kills included, on by default: what hit and killed the raid
    against the execution leaderboard's reference kills, the verdict on why a
    wipe ended, the damage pace, and a kill's time. One reference sample per
    boss and raid size serves all of them, shared across that boss's pulls
    through the one-day reference cache; our own damage-taken table is one
    query per pull. `--no-compare` skips all of it and analyses every pull in
    isolation. Two or more compared wipes at one boss also add one line to
    that boss's Attempts tab, counting how many ended behind the kills' pace.

    What a pull costs is chosen per pull, on three rungs: `--no-deaths` draws
    no death card at all, the default trims every card to what each player had
    at the moment of death, and `--deep FIGHT` buys back the named pull's
    timeline and health curve. `--deep` and `--no-deaths` contradict each other
    and are refused together.
    """
    # See the matching comment on `fetch`: Windows gives the process a
    # locale-dependent stdout encoding that cannot hold non-ASCII names.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    # Refused before the repository is built, so a contradiction costs nothing
    # at all: one flag asks for a fuller card on a named pull and the other for
    # no card anywhere, and letting either win silently would draw a night
    # nobody asked for.
    if deep and no_deaths:
        raise typer.BadParameter(
            "--deep asks for a fuller death card on a named pull and --no-deaths asks for "
            "no death card at all; pass one or the other"
        )

    # The tier, read off the flags once. Both `load_night_attempts` and
    # `build_night_report` take this pair, the first to decide what to fetch and
    # the second to decide what to draw, and neither can detect that the other
    # was handed something else: a pull fetched with no cards and drawn with one
    # renders a card with an empty timeline and no explanation on the page at
    # all. One pair of names, read here and passed to both, is what rules that
    # out; `tests/test_cli_night.py` pins it.
    deep_fights = frozenset(deep)
    death_cards = not no_deaths

    try:
        code, _ = parse_report_url(report)
        repository = build_repository(cache_dir)
        repository.rate_limit()  # opens the ledger that _quota_sentence sums
        night = repository.load_night(code, difficulty)
        # `load_night` answers a report with no boss fight with an empty
        # `Night` rather than raising, because only the command knows which
        # report was asked for. Worded as `load_progression` words the same
        # refusal, so the two siblings say one thing about one report.
        if not night.bosses:
            raise ValueError(f"Report {code} holds no boss fight")
        # `--deep` is checked against the attempts this night will actually
        # draw, not against every fight in the report: an id that names a fight
        # too short to read would otherwise be accepted and deepen nothing,
        # which is the flag silently doing nothing at the price of a full run.
        drawable = sorted({one.fight_id for boss in night.bosses for one in boss.attempts})
        unknown = sorted(deep_fights.difference(drawable))
        if unknown:
            named = ", ".join(str(one) for one in unknown)
            if drawable:
                holds = ", ".join(str(one) for one in drawable)
                raise ValueError(
                    f"--deep names fight {named}, which this night has no attempt for; "
                    f"its attempts are {holds}"
                )
            # A night every one of whose fights fell under the duration floor
            # has no id to offer back, and "its attempts are " followed by
            # nothing would read as a bug rather than as an answer.
            raise ValueError(
                f"--deep names fight {named}, and no fight in this report is long enough "
                "to read as an attempt"
            )
        loaded = repository.load_night_attempts(
            night, deep_fights=deep_fights, death_cards=death_cards
        )
        # Loaded once and shared between the pull analyser and the page builder
        # below, exactly as `raid` shares them between its own two readers.
        defensives, externals = load_saving_tools()
        consumables = load_consumables()
        roles = load_roles()
        throughput = load_throughput_cooldowns()
        # One length for the pulls' findings, the bosses' pooled finding and
        # the cards, as `raid` reads it for its own two readers.
        given_back_seconds = load_raid_cooldowns_given_back()
        # Every pull the night drew, in the order the page draws them, walked
        # once and named once: what follows prices icons, findings and the
        # payload off this single list rather than rebuilding it three times.
        drawn = [attempt for boss in loaded.loaded for attempt in boss.attempts_with_events]

        comparisons: dict[int, NightPullComparison] = {}
        if not no_compare:
            # One `DiskCache` and one ranking repository for the whole night,
            # never per boss or per pull: the reference cache is what shares a
            # boss's board and reference kills across its own pulls
            # (`2026-10-01-raid-leader-night-design.md` section 4.1), so
            # nothing here needs to refill or re-share anything itself. Every
            # pull is compared, kills included.
            transient = DiskCache(
                cache_dir / REFERENCE_CACHE_SUBDIR, max_age_seconds=REFERENCE_CACHE_SECONDS
            )
            encounter_rankings = WclEncounterRankingRepository(repository.client, transient)
            for attempt in drawn:
                comparisons[attempt.encounter.fight_id] = _compare_night_pull(
                    repository, encounter_rankings, transient, attempt.encounter
                )
        pace_by_fight = {fight_id: one.pace for fight_id, one in comparisons.items()}
        records_by_fight = {fight_id: one.records for fight_id, one in comparisons.items()}

        # No parse subject: this command compares no player's parse, so
        # handing the analyser none is what leaves that axis undrawn rather
        # than drawn from nothing. Everything else `raid` compares, each pull
        # is handed from its own comparison -- the mechanics sample the verdict
        # and what hit the raid read, our own damage-taken table, and the
        # pace sample -- or an empty sample and no pace on a night read with
        # `--no-compare`. Each pull is handed the answers its own roster
        # holds, because a night's roster can change between one pull and the
        # next.
        findings_by_fight: dict[int, list[Finding]] = {}
        for attempt in drawn:
            comparison = comparisons.get(attempt.encounter.fight_id)
            findings_by_fight[attempt.encounter.fight_id] = analyse_encounter(
                attempt,
                defensives,
                consumables,
                roles=roles,
                mechanics=comparison.mechanics if comparison else MechanicsSample(),
                our_abilities=comparison.our_abilities if comparison else (),
                pace=comparison.pace if comparison else None,
                answers=answers_for(attempt.encounter.players, throughput, externals, roles),
                given_back_seconds=given_back_seconds,
            )
        # Two lists, not one. A boss's findings read its attempts' metadata and
        # a pull's read that pull's own streams; neither is a summary of the
        # other, and section 9 writes both out under the boss they belong to.
        # A boss's list also pools each player's defensives across that boss's
        # pulls, which only the death-card tier has the casts for, and closes
        # on the rollups that count the pulls' own findings -- which is why it
        # is built after them.
        mechanics_compared = frozenset(
            fight_id for fight_id, one in comparisons.items() if one.mechanics.members
        )
        boss_findings = {
            boss.progression.encounter_id: rank_raid_findings(
                analyse_night_boss(
                    boss,
                    defensives,
                    death_cards=death_cards,
                    pace=pace_by_fight,
                    pull_findings=findings_by_fight,
                    mechanics_compared=mechanics_compared,
                    given_back_seconds=given_back_seconds,
                )
            )
            for boss in loaded.loaded
        }
        after = repository.rate_limit()
    except (ValueError, WclError, httpx.HTTPError, OSError) as error:
        typer.secho(str(error), err=True, fg="red")
        raise typer.Exit(1) from error

    payload = {
        "report_code": night.report_code,
        # What was asked for, which is the half a reader cannot recover from
        # the findings themselves -- least of all on a night where every pull
        # failed and there is nothing left to infer it from.
        "asked_for": {
            "difficulty": difficulty,
            "deep_fights": sorted(deep_fights),
            "death_cards": death_cards,
            "compare": not no_compare,
        },
        "bosses_counted": len(night.bosses),
        "pulls_drawn": len(drawn),
        "withheld_pulls": [
            {"fight_id": one.fight_id, "reason": one.reason} for one in loaded.failed_pulls
        ],
        # A warning per family rather than one for the file: the two lists come
        # from two analysers with two different ordering rules, and one sentence
        # over both would state an accounting neither of them keeps.
        "boss_findings_are_ranked_not_additive": PROGRESSION_FINDINGS_ARE_RANKED_NOT_ADDITIVE,
        "pull_findings_are_ranked_not_additive": RAID_FINDINGS_ARE_RANKED_NOT_ADDITIVE,
        "bosses": [
            {
                "encounter_id": boss.progression.encounter_id,
                "boss_name": boss.progression.boss_name,
                "difficulty": boss.progression.difficulty,
                "size": boss.progression.size,
                "killed": boss.progression.killed,
                "attempts_counted": len(boss.progression.attempts),
                "attempts_discarded": len(boss.progression.discarded),
                "attempts_deepened": len(boss.loaded),
                "findings": [
                    finding.model_dump(mode="json")
                    for finding in boss_findings[boss.progression.encounter_id]
                ],
                "pulls": [
                    {
                        "fight_id": attempt.encounter.fight_id,
                        "kill": attempt.encounter.kill,
                        "duration_seconds": attempt.encounter.duration_seconds,
                        "fight_percentage": attempt.encounter.fight_percentage,
                        "findings": [
                            finding.model_dump(mode="json")
                            for finding in findings_by_fight[attempt.encounter.fight_id]
                        ],
                    }
                    for attempt in boss.attempts_with_events
                ],
            }
            for boss in loaded.loaded
        ],
    }
    counted = sum(len(one) for one in boss_findings.values()) + sum(
        len(one) for one in findings_by_fight.values()
    )

    # Built and rendered before either file is written, and guarded on its own.
    # A page that cannot be built must leave nothing behind: written after the
    # findings, it would hand a reader a findings file naming a report that does
    # not exist, and no page to open. `ValueError` alongside `OSError` because
    # `night_frame.night_subject` refuses a pull whose roster is empty -- a shape
    # `Encounter` allows and the loader passes through -- and it names the fight
    # when it does, which is an answer rather than the traceback this would
    # otherwise print after both writes had already claimed to succeed.
    try:
        page = render_night(
            build_night_report(
                loaded,
                findings_by_fight,
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                defensives,
                consumables,
                roles,
                deep_fights=deep_fights,
                death_cards=death_cards,
                findings_by_boss=boss_findings,
                externals=externals,
                self_resurrections=load_self_resurrections(),
                pace_by_fight=pace_by_fight,
                records_by_fight=records_by_fight,
                throughput=throughput,
                given_back_seconds=given_back_seconds,
            ),
            # One ability dictionary answers the whole night --
            # `load_night_attempts` fetches it once per report and hands the same
            # icon half to every pull -- so any drawn pull addresses the art for
            # all of them. None when no pull was drawn at all: there is then no
            # dictionary to read and nothing on the page to address with it.
            icons=build_icons(drawn[0], ()) if drawn else None,
        )
    except (ValueError, OSError) as error:
        typer.secho(str(error), err=True, fg="red")
        raise typer.Exit(1) from error

    written = out / f"{night.report_code}.night.json"
    # A guard of its own, on the same reasoning `progression`'s write phase
    # carries one: this fails differently from the block above, and can fail
    # after every finding has already been computed.
    try:
        out.mkdir(parents=True, exist_ok=True)
        # Real rosters and boss names contain non-ASCII characters; write_text's
        # default encoding is locale-dependent (commonly cp1252 on Windows) and
        # would raise on them.
        written.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError as error:
        typer.secho(str(error), err=True, fg="red")
        raise typer.Exit(1) from error

    typer.echo(f"{counted} findings written to {written}")

    report_file = out / f"{night.report_code}.night.html"
    # A guard of its own again, and for the reason the other two carry theirs:
    # this fails differently from building the page and from writing the
    # findings, and it fails after both have already succeeded.
    try:
        report_file.write_text(page, encoding="utf-8")
    except OSError as error:
        typer.secho(str(error), err=True, fg="red")
        raise typer.Exit(1) from error

    typer.echo(f"report written to {report_file}")
    typer.echo(_quota_sentence(after, repository.client.costs), err=True)
    _echo_cost_breakdown(repository.client.costs)


LAB_RAW_SUBDIR = "raw"
LAB_MIRROR = "mirror"
LAB_SENDING = ".sending"
NO_BUCKET = (
    f"No bucket is named here: set {', '.join(SETTINGS)}, in your environment or in a .env file "
    "(see .env.example)"
)
EVERY_READABLE_VERSION = "every version of the bucket that can be read"
LEFT_IN_BUCKET = (
    "The bucket holds files of other guilds that an export or a purge, stopped partway, left there"
)
NOTHING_REMOVED = (
    "Nothing was removed. Add --yes to remove this for good: a kill fetched again spends quota, "
    "and a page written again has no kills beside our nights, so a night's or a raider's note that "
    "quotes one of their figures is refused."
)
NOTHING_REMOVED_HERE = (
    "Nothing was removed. Add --yes to remove this from this machine: what was sent to the bucket "
    "stays there, and a kill fetched again spends quota. Where a page written again finds no kill, "
    "here or in the bucket, a note that quotes their figures is refused."
)
NOTHING_REMOVED_IN_BUCKET = (
    "Nothing was removed. Add --yes to take this back from the bucket: whoever reads it loses it, "
    "and this machine keeps what it holds, though no export brings back a kill until it is "
    "fetched again, for quota."
)
REMOVED_FROM_BUCKET = (
    "The files of other guilds left in the bucket by an export or a purge, stopped partway, are "
    "removed from"
)
DEFAULT_LAB_OUT = Path("out") / "lab"


def _check_reserve(reserve: float) -> None:
    """Refuse a reserve the lab cannot honour, before anything is fetched.

    At 1 or more, every quota reading is past the threshold, so the run would wait
    for the hourly reset before each pull and then fetch it anyway: one pull an
    hour. Below 0, the threshold sits above the hour's limit, so the run would
    never pause and would spend until the API itself refused it.
    """
    if not 0.0 <= reserve < 1.0:
        raise typer.BadParameter(
            "--reserve is the share of the hourly point budget left unspent, so it must be "
            f"at least 0 and below 1; {reserve} is not"
        )


def _check_item_level(item_level: float | None) -> None:
    """Refuse an item level no kill can sit around, before anything is fetched.

    The board clamps a level outside its brackets to the nearest one, so 0 or less would
    pay for the lowest-geared kills; NaN and infinity have no bracket at all. A level that
    is merely implausible is drawn around, and the draw says it lies outside the board's.
    """
    if item_level is not None and not (math.isfinite(item_level) and item_level > 0):
        raise typer.BadParameter(
            f"--item-level is the item level to draw around, so it must be a number above 0; "
            f"{item_level} is not"
        )


def _check_max_points(most: float | None) -> None:
    """Refuse a ceiling under which not one request would be sent. NaN is above nothing."""
    if most is not None and not (math.isfinite(most) and most > IN_HAND):
        raise typer.BadParameter(
            f"--max-points is the points this run may spend, so it must be a number above "
            f"{IN_HAND:g}, which are kept in hand; {most:g} is not"
        )


class MissingStream(NamedTuple):
    """What a pull is loaded without when its raw store lacks an answer it is whole without:
    the words for it and for what the store lacks, and the pronoun that takes it up."""

    what: str
    pronoun: str


UPKEEP = MissingStream(
    "buffs and debuffs on enemies: the raw store does not hold both streams", "them"
)
ENEMY_PLACES = MissingStream(
    "the places of enemy casters: the raw store does not hold their stream", "it"
)
CHEAT_DEATHS = MissingStream(
    "cheat deaths: the raw store does not hold their streams", "them"
)
PLAYER_DETAILS = MissingStream(
    "the players' talents and stats: the raw store does not hold their answer", "it"
)


def _echo_ours_without(
    stream: MissingStream, count: int, code: str, side: Side = "ours"
) -> None:
    """Say in one line how many pulls of the report were loaded without this, and which command
    fetches it; nothing when every pull holds it."""
    if not count:
        return
    others = "" if side == "ours" else " --others --fight N"
    typer.secho(
        f"{count} pull{'' if count == 1 else 's'} of {code} loaded without {stream.what}; "
        f"`wowperf lab provision {code}{others}` fetches {stream.pronoun}, and spends quota",
        err=True, fg="yellow",
    )


def _echo_theirs_without(stream: MissingStream, count: int) -> None:
    """The same line for the kills of other guilds, counted and never named."""
    if not count:
        return
    typer.secho(
        f"{count} kill{'' if count == 1 else 's'} of other guilds loaded without {stream.what}; "
        f"`wowperf lab references <encounter>` fetches {stream.pronoun} for the kills it draws, "
        "and spends quota",
        err=True, fg="yellow",
    )


def _echo_lab_summary(
    code: str, summary: LoadSummary, database: Path, side: Side = "ours"
) -> None:
    """Say which pulls were left out and why, then what was loaded.

    The reasons come first, so that a load which loaded nothing has already
    said why before it says so. Each command refuses such a load with exit 1
    once its own closing lines are out: "0 pulls loaded" would read as a success.
    A pull loaded without a mechanic is named with why, since its page will count it
    as unread. The pulls loaded without their buffs and their debuffs on enemies are
    counted in one line, with the command that fetches them, those loaded without the
    places of their enemies' casters in another, those loaded without their cheat deaths in a
    third, and those loaded without their players' talents and stats in a fourth. A report
    read as another guild's is said to be, and nothing is said of its cheat deaths, which that
    side is never asked for.
    """
    for fight_id, reason in summary.incomplete:
        typer.secho(f"fight {fight_id} left out: {reason}", err=True, fg="yellow")
    for unread in summary.unread:
        typer.secho(
            f"fight {unread.fight_id} loaded without its {unread.mechanic}: {unread.reason}",
            err=True, fg="yellow",
        )
    _echo_ours_without(UPKEEP, len(summary.without_upkeep), code, side)
    _echo_ours_without(ENEMY_PLACES, len(summary.without_enemy_places), code, side)
    if side == "ours":
        _echo_ours_without(CHEAT_DEATHS, len(summary.without_cheat_deaths), code)
    _echo_ours_without(PLAYER_DETAILS, len(summary.without_details), code, side)
    if not summary.loaded:
        typer.echo(f"No pull of {code} was loaded into {database}", err=True)
        return
    pulls = len(summary.loaded)
    theirs = "" if side == "ours" else ", as another guild's"
    typer.echo(
        f"{pulls} pull{'' if pulls == 1 else 's'} of {code} loaded into {database}{theirs}"
    )


def _fights(fight_ids: Sequence[int]) -> str:
    """Pulls as a line names them: `fight 3`, or `fights 3, 5 and 8`."""
    named = [str(fight_id) for fight_id in fight_ids]
    return (
        f"fight {named[0]}" if len(named) == 1
        else f"fights {', '.join(named[:-1])} and {named[-1]}"
    )


def _echo_left_out(left: Sequence[int], most: float | None) -> None:
    """Say which pulls a run left out under its ceiling in points; nothing when it left none."""
    if not left or most is None:
        return
    typer.secho(
        f"{len(left)} pull{'' if len(left) == 1 else 's'} left out under --max-points "
        f"{most:g}: {_fights(left)}",
        err=True, fg="yellow",
    )


@lab_app.command("provision")
def lab_provision(
    report: str = typer.Argument(..., help="Report URL or code"),
    fight: list[int] = typer.Option(
        [],
        "--fight",
        help="A boss fight to fetch. Repeatable; every boss fight in the report when none "
        "is named",
    ),
    others: bool = typer.Option(
        False, "--others", help="File the report as another guild's: the pulls named with "
        "--fight alone, on the lean profile, among what `lab purge` removes"
    ),
    max_points: float | None = typer.Option(
        None, "--max-points", help="Points this run may spend at most, whatever the hour; above "
        "8, which are kept in hand"
    ),
    ask: bool = typer.Option(
        False, "--ask", help="Fetch no pull: read the report's fight list and print as JSON how "
        "many pulls are here, what the others should cost, and the command that fetches them"
    ),
    reserve: float = typer.Option(
        DEFAULT_RESERVE,
        help="Share of the hourly point budget left unspent, so other commands can still "
        "run; at least 0 and below 1",
    ),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
) -> None:
    """Fetch one of our reports into the lab's raw store, then load it into the database.

    With --others the report is another guild's, such as a pull of a boss on the test server
    that `lab reports` listed: only the pulls named are read, without aura tables, healing or
    a mechanic's requests, and they are no reference kill of any page. `lab query` reads them,
    and `lab enemies` adds where their enemies stood.

    Under --max-points, a pull whose estimate does not fit in what is left is left out, and no
    request is sent once what is left might not pay for it.

    A pull already on disk is asked only for what it lacks, as one fetched before
    the lab read its buffs, its debuffs on enemies or where its enemies stood as
    they cast lacks those, and costs nothing when it lacks nothing. One fetched
    before it ended, or with nothing on disk saying when it ended, is fetched whole
    again. The report's fight list, ability names and actors are read afresh, so a
    pull logged since the last run is found.
    """
    # See the matching comment on `fetch`: Windows gives the process a
    # locale-dependent stdout encoding that cannot hold non-ASCII names.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    _check_reserve(reserve)
    _check_max_points(max_points)

    database = data_dir / LAB_DATABASE
    side: Side = "others" if others else "ours"
    try:
        code, fight_from_url = parse_report_url(report)
        named = tuple(fight) or ((fight_from_url,) if fight_from_url is not None else ())
        store = RawStore(data_dir / LAB_RAW_SUBDIR)
        if others and not named:
            raise ValueError(
                "--others reads the pulls named alone, never every boss pull of another "
                "guild's night: name them with --fight N, repeated for several"
            )
        if others and store.directory("ours", code).is_dir():
            raise ValueError(
                f"Report {code} is one of ours in the raw store at {store.root}, so it is not "
                "read as another guild's"
            )
        # Every pull is loaded under the lab's data files, so one the lab cannot apply is
        # refused before any request, the token's included.
        load_catalogue()
        # Read for its refusal alone, for the same reason: a database of another schema would
        # refuse the load once the night is paid for. One not made yet is not made here.
        windows_held(database, code)
        client = build_client()
        client.rate_limit()  # opens the ledger that _quota_sentence sums
        if ask:
            answer = ask_for_pulls(
                client, store, code, named, side, max_points, reserve, data_dir
            )
            typer.echo(_quota_sentence(client.rate_limit(), client.costs), err=True)
            _echo_cost_breakdown(client.costs)
            typer.echo(json.dumps(answer, ensure_ascii=False, indent=2))
            return
        capped = client if max_points is None else Capped(client, max_points)
        say = functools.partial(typer.echo, err=True)
        outcome = (
            provision_theirs(
                capped, store, code, named, leaving_out=True, reserve=reserve, say=say
            )
            if others
            else provision_report(
                capped, store, code, fight_ids=named, leaving_out=True, reserve=reserve,
                say=say,
            )
        )
        # `provision_report` answers a report with no boss fight with no pulls
        # rather than raising. Refused here, before the load, so that no
        # database is made for a report holding nothing the lab can store.
        # Worded as `night` words the same refusal.
        if not outcome.pulls:
            raise ValueError(f"Report {code} holds no boss fight")
        after = client.rate_limit()
        summary = load_into(database, store, side, code)
    except (
        ValueError, NotInRawStore, WclError, httpx.HTTPError, OSError, StoreError, CeilingReached
    ) as error:
        # IngestError subclasses ValueError, and NotInRawStore is a LookupError,
        # named here for that reason. Anything else keeps its traceback, because
        # an unexpected failure is a bug and should look like one.
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    _echo_left_out(outcome.left, max_points)
    _echo_lab_summary(code, summary, database, side)
    _echo_replaced(summary)
    typer.echo(_quota_sentence(after, client.costs), err=True)
    _echo_cost_breakdown(client.costs)
    if not summary.loaded:
        raise typer.Exit(1)


RELOAD_ADVICE = "; `wowperf lab load --all` reads every other report's pulls into them again"


def _echo_replaced(summary: LoadSummary, advice: str = RELOAD_ADVICE) -> None:
    """Say which mechanics' tables the load made afresh: every other report's rows went with
    them, and the pages count those pulls as unread until they are loaded again. `advice` says
    how, for every command but the one that is doing it."""
    for mechanic in summary.replaced:
        typer.secho(
            f"the {mechanic} tables were made by another version of the lab and were replaced"
            f"{advice}",
            err=True, fg="yellow",
        )


def _spent_so_far(client: WclClient) -> str:
    """What a command that may end at any moment has spent, by the readings its own queries
    carried. It asks for none to close on: at a spent budget that would wait for the reset.

    The readings are of the hourly counter, which every command on the same credentials moves,
    so what another spent between two of them is in the sum, and the line says so."""
    costs = client.costs
    resets = costs.resets()
    crossed = f", nor the last one before {_resets_crossed(resets)}" if resets else ""
    spent = sum(cost.points for cost in costs.costs())
    line = (
        f"Points spent: {spent:.2f}, the last query not counted{crossed}; "
        "what another command spent meanwhile is counted in it"
    )
    quota = client.last_quota
    if quota is None:
        return f"{line}."
    remaining = quota.limit_per_hour - quota.points_spent_this_hour
    return f"{line}; {remaining:.2f} of {quota.limit_per_hour} remain this hour."


@lab_app.command("follow")
def lab_follow(
    report: str = typer.Argument(..., help="Report URL or code"),
    boss: int | None = typer.Option(
        None, "--boss", help="Encounter id of the one boss to follow; every boss when not given"
    ),
    reserve: float = typer.Option(
        DEFAULT_RESERVE,
        help="Share of the hourly point budget left unspent, so other commands can still "
        "run; at least 0 and below 1",
    ),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
    out: Path = typer.Option(DEFAULT_LAB_OUT, help="Where to write the page"),
) -> None:
    """Follow one of our reports while it is being logged: read each boss pull once it is over,
    and write the night page again after each. A page left open in a browser shows the pull that
    just ended by itself. Ctrl+C stops it, and so does an hour without any change; the page left
    behind is then the one `lab night` writes."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    _check_reserve(reserve)

    def timed(line: str) -> str:
        return f"{datetime.now():%H:%M:%S} {line}"

    def say(line: str) -> None:
        typer.echo(timed(line))

    database = data_dir / LAB_DATABASE

    def on_load(summary: LoadSummary) -> None:
        _echo_lab_summary(code, summary, database)
        _echo_replaced(summary)

    try:
        code, _ = parse_report_url(report)
        client = build_client()
        say(
            f"Following {code}, a look every {LOOK:.0f} s. Ctrl+C stops it and writes the page "
            "of the night."
        )
        follow_report(
            client, RawStore(data_dir / LAB_RAW_SUBDIR), database, code, out, boss=boss,
            reserve=reserve, sleep=time.sleep, say=say, on_load=on_load,
        )
    except (ValueError, NotInRawStore, WclError, httpx.HTTPError, OSError, StoreError) as error:
        typer.echo(timed(str(error)), err=True)
        raise typer.Exit(1) from error

    typer.echo(_spent_so_far(client), err=True)
    _echo_cost_breakdown(client.costs)


def _echo_both_sides(store: RawStore, codes: Sequence[str]) -> None:
    """Say how many reports are on both sides of the raw store, and which pulls of each our side
    lacks: they are ours, and only fetching them as ours loads them."""
    if not codes:
        return
    one = len(codes) == 1
    typer.secho(
        f"{len(codes)} report{' is' if one else 's are'} on both sides of the raw store: "
        f"{'it is' if one else 'they are'} read as ours alone",
        err=True, fg="yellow",
    )
    for code in codes:
        ours = store.fight_ids("ours", code)
        lacking = [each for each in store.fight_ids("others", code) if each not in ours]
        if lacking:
            asked = "".join(f" --fight {fight_id}" for fight_id in lacking)
            typer.secho(
                f"{_fights(lacking)} of {code} left out: the raw store holds "
                f"{'it' if len(lacking) == 1 else 'them'} as another guild's alone; "
                f"`wowperf lab provision {code}{asked}` fetches "
                f"{'it' if len(lacking) == 1 else 'them'} as ours, and spends quota",
                err=True, fg="yellow",
            )


def _load_all(database: Path, store: RawStore) -> int:
    """Load every report the raw store holds, ours first, and how many pulls that was.

    A report our side holds is ours whole, whatever the others' side holds of it: that copy is
    not loaded, and the rows an earlier load made of it go. A pull it alone holds is left out,
    since loaded as another guild's it would split the night, and set our own kill among those
    our nights are read against.

    Ours are named and summed up as a single load sums one up, and say which mechanics'
    tables they replaced. The other guilds' are counted and never named, except by the path of
    a damaged file or of one holding a malformed answer, which is what there is to delete. A
    report that cannot be read, its answer missing or malformed, is left out, and the rest are
    loaded.
    """
    # Read once ahead of every report, so that a data file the lab cannot apply is refused
    # here rather than after the first of them.
    load_catalogue()
    ours = store.reports("ours")
    both = [code for code in store.reports("others") if code in ours]
    reports: list[tuple[Side, str]] = [
        (side, code) for side in SIDES for code in store.reports(side)
        if side == "ours" or code not in both
    ]
    if not reports:
        raise NotInRawStore(
            f"The raw store at {store.root} holds no report; fetch one with "
            "`wowperf lab provision <report>` first"
        )
    if any(side == "others" for side, _ in reports):
        # Read ahead for the same reason: each load of theirs reads every draw kept, so one
        # draw file it cannot read would leave out every kill of theirs, one after another.
        read_draws(store)
    _echo_both_sides(store, both)
    if both:
        drop_loaded_as_theirs(database, both)
    pulls = 0
    theirs_left_out = 0
    theirs_without_upkeep = 0
    theirs_without_places = 0
    theirs_without_details = 0
    for number, (side, code) in enumerate(reports, start=1):
        try:
            summary = load_into(database, store, side, code)
        except DamagedRawFile as error:
            typer.secho(str(error), err=True, fg="yellow")
        except (NotInRawStore, IngestError, WclError) as error:
            if side == "ours":
                typer.secho(str(error), err=True, fg="yellow")
            else:
                theirs_left_out += max(len(store.fight_ids(side, code)), 1)
        else:
            pulls += len(summary.loaded)
            if side == "ours":
                _echo_lab_summary(code, summary, database)
                _echo_replaced(summary, advice="")
            else:
                # Each file once: every pull of a report reads its actors from the same one.
                for reason in dict.fromkeys(summary.malformed):
                    typer.secho(reason, err=True, fg="yellow")
                # A report with no pull directory, as an interrupted draw leaves it, has
                # nothing incomplete to count and is still a kill left out.
                unnamed = len(summary.incomplete) - len(summary.malformed)
                theirs_left_out += unnamed if summary.loaded or summary.incomplete else 1
                theirs_without_upkeep += len(summary.without_upkeep)
                theirs_without_places += len(summary.without_enemy_places)
                theirs_without_details += len(summary.without_details)
        typer.echo(f"report {number} of {len(reports)} read", err=True)
    if theirs_left_out:
        typer.secho(
            f"{theirs_left_out} kill{'' if theirs_left_out == 1 else 's'} of other guilds left "
            "out: an answer is missing on disk, or the log cannot be read; "
            "`wowperf lab references <encounter>` fetches a missing answer of a kill it draws, "
            "and spends quota",
            err=True, fg="yellow",
        )
    _echo_theirs_without(UPKEEP, theirs_without_upkeep)
    _echo_theirs_without(ENEMY_PLACES, theirs_without_places)
    _echo_theirs_without(PLAYER_DETAILS, theirs_without_details)
    if pulls:
        typer.echo(f"{pulls} pull{'' if pulls == 1 else 's'} loaded into {database}")
    else:
        typer.echo(f"No pull was loaded into {database}", err=True)
    return pulls


@lab_app.command("load")
def lab_load(
    report: str | None = typer.Argument(None, help="Report URL or code"),
    every: bool = typer.Option(
        False, "--all", help="Load every report of the raw store instead, ours and the kills of "
        "other guilds; it takes minutes"
    ),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
) -> None:
    """Rebuild one report's rows in the database from the raw store, or every report's with
    --all. Offline: spends nothing."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if every == (report is not None):
        raise typer.BadParameter("name one report, or pass --all to load every report on disk")

    database = data_dir / LAB_DATABASE
    store = RawStore(data_dir / LAB_RAW_SUBDIR)
    try:
        if report is None:
            pulls = _load_all(database, store)
        else:
            code, _ = parse_report_url(report)
            summary = load_into(database, store, "ours", code)
            _echo_lab_summary(code, summary, database)
            _echo_replaced(summary)
            pulls = len(summary.loaded)
    except (ValueError, NotInRawStore, WclError, OSError, StoreError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    if not pulls:
        raise typer.Exit(1)


def _echo_note(note: Path, status: NoteStatus | None) -> None:
    if status is None:
        typer.echo(f"no note at {note}: the page opens without one")
    else:
        typer.echo(f"the page opens on the {status} note at {note}")


class Source(StrEnum):
    """Which base a command of the lab reads."""

    LOCAL = "local"
    BUCKET = "bucket"


PAGE_ERRORS = (ValueError, OSError, StoreError, NotInRawStore, WclError, httpx.HTTPError)
"""What a page is refused with in one sentence, the fetch of a missing night included."""

PAGE_SOURCE = "Keep to one base: the local one, or the one shared in the bucket. By default the " \
    "local one where it holds what the page needs, or else both, where a bucket is named"


def shared_bucket() -> Bucket | None:
    """The bucket named in the environment or a `.env` file, None where neither names one."""
    apply_dotenv(Path.cwd() / ".env", os.environ)
    return open_bucket(os.environ)


def _bring_up_to_date(root: Path) -> Mirrored:
    """The mirror of the bucket at `root`, brought up to date, with what was done said on stderr."""
    bucket = shared_bucket()
    if bucket is None:
        raise StoreError(NO_BUCKET)
    mirrored = bring_up_to_date(bucket, root, lambda line: typer.echo(line, err=True))
    if mirrored.offline:
        typer.secho(
            f"the bucket did not answer: this is the mirror of {mirrored.manifest.written_at}",
            err=True, fg="yellow",
        )
    elif mirrored.fetched:
        typer.echo(
            f"mirror brought up to date: {mirrored.fetched} "
            f"folder{'' if mirrored.fetched == 1 else 's'} fetched",
            err=True,
        )
    return mirrored


def _open_shared(root: Path) -> Connection:
    """The shared base, from the mirror of the bucket at `root`, brought up to date."""
    return open_mirror(root, _bring_up_to_date(root).manifest)


WITHOUT_KILLS = "not enough kills of other guilds were found near our night to set the page beside"
"""True of a night with no item level too, which no kill can be near."""

DRAWS_KILLS = "`wowperf lab references <encounter id>` is what draws them, and spends quota"


class Opened(NamedTuple):
    """The base a page is read from: the connection, None for the local base, which the page opens
    itself; the line that says which answered, None where there was no other to ask; how much of
    the page it holds, None where the source was named and nobody looked; and whether it is read
    from a mirror the bucket did not answer for, so that the bucket may hold more."""

    con: Connection | None
    answered: str | None = None
    covers: Coverage | None = None
    is_old: bool = False


def _echo_opened(opened: Opened) -> None:
    if opened.answered is not None:
        typer.echo(opened.answered, err=True)
    if opened.covers is Coverage.OURS_ALONE:
        typer.secho(f"{WITHOUT_KILLS}: {DRAWS_KILLS}", err=True, fg="yellow")


def _bucket_is_named() -> bool:
    try:
        return shared_bucket() is not None
    except StoreError:
        # Named wrongly: whoever reads it says how.
        return True


def _fetch_night(data_dir: Path, wanted: Wanted, known: Known) -> None:
    """Fetch one of our nights that no base holds, and load it into the local one, as
    `lab provision` does, once its fight list has said that a page can be drawn from it."""
    code, database = wanted.report_code, data_dir / LAB_DATABASE
    store = RawStore(data_dir / LAB_RAW_SUBDIR)
    others, ours = (store.directory(side, code).is_dir() for side in ("others", "ours"))
    if others and not ours:
        raise ValueError(
            f"Report {code} is held as another guild's in the raw store at {store.root}, so it is "
            "not read as ours: `wowperf lab load --all` puts it back in the base as theirs, and "
            f"`wowperf lab provision {code}` reads it as ours if it is"
        )
    typer.echo(f"{code} is in no base here: it is read from Warcraft Logs", err=True)
    # Both for their refusal alone, before anything is paid for (see `lab_provision`).
    load_catalogue()
    windows_held(database, code)
    client = build_client()
    client.rate_limit()  # opens the ledger that _quota_sentence sums
    missing = read_missing(client, store, wanted, known)
    typer.echo(
        f"{missing.pulls} boss pull{'' if missing.pulls == 1 else 's'}, {missing.here} already on "
        f"the disk: the rest should cost about {missing.points:.0f} points; a fetch stopped "
        "partway goes on from there when the same command is run again",
        err=True,
    )
    provision_report(client, store, code, say=functools.partial(typer.echo, err=True))
    after = client.rate_limit()
    summary = load_into(database, store, "ours", code)
    _echo_lab_summary(code, summary, database, "ours")
    _echo_replaced(summary)
    typer.echo(_quota_sentence(after, client.costs), err=True)
    _echo_cost_breakdown(client.costs)
    if not summary.loaded:
        raise ValueError(f"No pull of {code} could be loaded, so no page is written")
    typer.echo(
        f"A pull logged since is not looked for again by a page: `wowperf lab provision {code}` "
        "reads it",
        err=True,
    )


@contextmanager
def _base_for_page(
    data_dir: Path, source: Source | None, asks: Asks, wanted: Wanted | None = None
) -> Iterator[Connection | None]:
    """The connection one page is read from (`_opened_for_page`), once the night it is `wanted` for
    has been fetched where no base holds its report. A night held in part is not fetched, nor one
    filed as another guild's, nor any where the source is named or the bucket did not answer."""
    if wanted is not None and source is None:
        with _opened_for_page(data_dir, source, asks) as opened:
            known = (
                known_here(data_dir / LAB_DATABASE, wanted.report_code) if opened.con is None
                else read_known(opened.con, wanted.report_code)
            )
            if known.side is not None:
                _echo_opened(opened)
                yield opened.con
                return
            if opened.is_old:
                raise StoreError(
                    f"{wanted.report_code} is not here, and the bucket, which did not answer, may "
                    f"hold it: nothing is fetched. `wowperf lab provision {wanted.report_code}` "
                    "reads it from Warcraft Logs all the same"
                )
        _fetch_night(data_dir, wanted, known)
    with _opened_for_page(data_dir, source, asks) as opened:
        _echo_opened(opened)
        yield opened.con


def _ask_shared(
    root: Path, database: Path | None, asks: Asks
) -> tuple[Connection, Coverage, bool]:
    """The shared base, read as one with `database` where there is one, how much of a page it holds,
    and whether the bucket did not answer for it; closed again where it cannot be asked."""
    manifest, _, is_old = _bring_up_to_date(root)
    if database is None:
        con = open_mirror(root, manifest)
    else:
        con = open_both(root, manifest, database)
    try:
        with drawing_from_mirror(con, root):
            covers = asks(con)
    except BaseException:
        con.close()
        raise
    return con, covers, is_old


@contextmanager
def _opened_for_page(data_dir: Path, source: Source | None, asks: Asks) -> Iterator[Opened]:
    """The source named, or else the local base alone where it holds all that `asks` looks for or
    no bucket is named, or else both read as one; closed after the page. A shared base that cannot
    be opened or asked stops the page only where the local one holds nothing of it. An error met
    once the page is being drawn from it stops the page, said without any file of the mirror."""
    database, root = data_dir / LAB_DATABASE, data_dir / LAB_MIRROR
    if source is Source.LOCAL:
        yield Opened(None)
        return
    covers = Coverage.NOTHING if source is Source.BUCKET else look(database, asks)
    if covers is Coverage.ENOUGH:
        asked = "the local base answered; --source bucket asks the shared one"
        yield Opened(None, asked if _bucket_is_named() else None, covers)
        return
    if source is None and not _bucket_is_named():
        yield Opened(None, None, covers)
        return
    beside = source is None and database.is_file()
    try:
        con, held, is_old = _ask_shared(root, database if beside else None, asks)
    except StoreError as error:
        if covers is Coverage.NOTHING:
            raise
        alone = f"the local base answered alone, since the shared one could not be read: {error}"
    else:
        with closing(con), drawing_from_mirror(con, root):
            answered = "the local base and the shared one" if beside else "the shared base"
            yield Opened(con, f"{answered} answered", held, is_old)
        return
    yield Opened(None, alone, covers)


@lab_app.command("night")
def lab_night(
    report: str = typer.Argument(..., help="Report URL or code"),
    boss: int | None = typer.Option(
        None, "--boss", help="Encounter id of the boss to draw; required when the report holds "
        "several"
    ),
    source: Source | None = typer.Option(None, "--source", help=PAGE_SOURCE),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
    out: Path = typer.Option(DEFAULT_LAB_OUT, help="Where to write the page"),
) -> None:
    """Write one boss's night page, in French, from the lab's database, and its measures as
    JSON beside it. The page opens on the night's note when there is one. Reads
    the local base, the shared one where that lacks something of the page, and a night neither
    holds from Warcraft Logs, which spends quota; with --source, nothing is fetched."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    # A note or a plan refused is quoted on stderr, in its own French.
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    try:
        code, _ = parse_report_url(report)
        def one_plan(encounter: int, difficulty: int, night: NightFacts, known: Known) -> None:
            refuse_night_of_two_plans(
                data_dir, encounter, difficulty,
                known.nights_with(encounter, difficulty, night),
                known.difficulties_with(encounter, difficulty, night),
                load_raid_cooldowns(load_externals(), load_throughput_cooldowns(), load_roles()),
            )

        wanted = Wanted(code, boss, refuse=one_plan)
        with _base_for_page(data_dir, source, asks_night(code, boss), wanted) as con:
            written = write_night_page(data_dir / LAB_DATABASE, code, boss, out, base=con)
    except PAGE_ERRORS as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    if written.left_out:
        fights = ", ".join(str(fight_id) for fight_id in written.left_out)
        typer.secho(
            f"fights {fights} left out: at another difficulty than the boss's first pull",
            err=True, fg="yellow",
        )
    typer.echo(f"measures written to {written.measures}")
    _echo_note(written.note, written.note_status)
    for notice in written.plans:
        typer.echo(notice)
    typer.echo(f"page written to {written.path}")


@lab_app.command("plan")
def lab_plan(
    report: str = typer.Argument(..., help="Report URL or code"),
    boss: int | None = typer.Option(
        None, "--boss", help="Encounter id of the boss to plan for; required when the report holds "
        "several"
    ),
    source: Source | None = typer.Option(None, "--source", help=PAGE_SOURCE),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
) -> None:
    """Draft a plan of raid cooldowns from what one of our nights did, for the raid leader to
    correct and validate. Writes over no file. Reads
    the local base, the shared one where that lacks something of the page, and a night neither
    holds from Warcraft Logs, which spends quota; with --source, nothing is fetched."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    # A plan refused is quoted on stderr, with the names it holds.
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    try:
        code, _ = parse_report_url(report)
        def no_draft(encounter: int, difficulty: int, night: NightFacts, known: Known) -> None:
            path_of_draft(
                data_dir, encounter, difficulty, known.nights_with(encounter, difficulty, night),
                known.difficulties_with(encounter, difficulty, night),
                load_raid_cooldowns(load_externals(), load_throughput_cooldowns(), load_roles()),
            )

        wanted = Wanted(code, boss, refuse=no_draft)
        with _base_for_page(data_dir, source, asks_night(code, boss), wanted) as con:
            written = write_plan_draft(data_dir / LAB_DATABASE, code, boss, base=con)
    except PAGE_ERRORS as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    lines = f"{written.lines} line{'' if written.lines == 1 else 's'}"
    left_out = f"{written.left_out} habit{'' if written.left_out == 1 else 's'}"
    typer.echo(f"draft written to {written.path}: {lines}, and {left_out} left as comments")


@lab_app.command("strat")
def lab_strat(
    report: str = typer.Argument(..., help="Report URL or code"),
    boss: int | None = typer.Option(
        None, "--boss", help="Encounter id of the boss to draw; required when the report holds "
        "several"
    ),
    strat: Path | None = typer.Option(
        None, "--strat", help="Strategy to read instead of the one the night was held to"
    ),
    source: Source | None = typer.Option(None, "--source", help=PAGE_SOURCE),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
    out: Path = typer.Option(DEFAULT_LAB_OUT, help="Where to write the page"),
) -> None:
    """Set one of our nights at a boss against the strategy raid-strats exported, in French and for
    the officers: who was in each soak, and what became of each reminder. Reads
    the local base, the shared one where that lacks something of the page, and a night neither
    holds from Warcraft Logs, which spends quota; with --source, nothing is fetched."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    # A strategy refused is quoted on stderr, with the names it holds.
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    try:
        code, _ = parse_report_url(report)
        def no_strategy(encounter: int, difficulty: int, night: NightFacts, _: Known) -> None:
            day = day_of(night.report_start_ms)
            strategy_for(data_dir / STRATS, strat, encounter, difficulty, day)

        wanted = Wanted(code, boss, refuse=no_strategy)
        asks = asks_night(code, boss, kills=False)
        with _base_for_page(data_dir, source, asks, wanted) as con:
            written = write_strat_page(data_dir / LAB_DATABASE, code, boss, strat, out, base=con)
    except PAGE_ERRORS as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    page = written.page
    typer.echo(f"the night was read against the strategy at {written.strategy}")
    if page.is_after:
        typer.echo("that strategy was written after the night, which was not held to it")
    if page.unread:
        typer.echo(f"{len(page.unread)} reminders could not be read; the page lists them")
    typer.echo(f"page written to {written.path}")


@lab_app.command("boss")
def lab_boss(
    encounter: int = typer.Argument(..., help="Encounter id of the boss"),
    difficulty: int | None = typer.Option(
        None, "--difficulty", help="Difficulty id to draw; defaults to that of our latest pull "
        "of the boss, or of any boss where we never pulled this one"
    ),
    item_level: float | None = typer.Option(
        None, "--item-level", help="Item level to choose the kills around, for a boss we have "
        "not pulled at the difficulty, as for `lab references`"
    ),
    source: Source | None = typer.Option(None, "--source", help=PAGE_SOURCE),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
    out: Path = typer.Option(DEFAULT_LAB_OUT, help="Where to write the page"),
) -> None:
    """Write one boss's page across our nights, in French, from the lab's database. Of a boss we
    have not pulled at the difficulty, the page shows how the kills `lab references` drew kill it,
    until our first pull. Spends nothing: reads the local base, and the shared one where that
    lacks something of the page."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _check_item_level(item_level)

    try:
        with _base_for_page(data_dir, source, asks_boss(encounter, difficulty, item_level)) as con:
            written = write_boss_page(
                data_dir / LAB_DATABASE, encounter, difficulty, out, item_level, base=con
            )
    except (ValueError, OSError, StoreError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    for left_out in written.left_out:
        fights = ", ".join(str(fight_id) for fight_id in left_out.fight_ids)
        typer.secho(
            f"report {left_out.report_code}: fights {fights} left out, at another difficulty "
            f"than {written.difficulty}",
            err=True, fg="yellow",
        )
    if written.kills_alone is not None:
        typer.echo(
            f"no pull of ours at difficulty {written.difficulty}: the page shows "
            f"{written.kills_alone} kills of other guilds"
        )
    typer.echo(f"page written to {written.path}")


@lab_app.command("player")
def lab_player(
    name: str = typer.Argument(..., help="One of our raiders: Name, or Name-Server where two "
                               "servers share the name"),
    boss: int | None = typer.Option(
        None, "--boss", help="Encounter id of the boss; defaults to that of their latest pull"
    ),
    night: str | None = typer.Option(
        None, "--night", help="Report URL or code of the night; defaults to that of their latest "
        "pull of the boss"
    ),
    source: Source | None = typer.Option(None, "--source", help=PAGE_SOURCE),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
    out: Path = typer.Option(DEFAULT_LAB_OUT, help="Where to write the page"),
) -> None:
    """Write one raider's page at a boss, in French, from the lab's database, and its measures
    as JSON beside it: what others gave them, their damage, their cycle and their survival,
    beside the players of their specialisation in the kills near the night, and what moved
    since their night before. The page opens on the raider's note when there is one. Reads
    the local base, the shared one where that lacks something of the page, and a night of
    --night neither holds from Warcraft Logs, which spends quota; with --source, nothing
    is fetched."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    # A refusal lists our raiders, whose names the console's own encoding may not hold.
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    try:
        code = None if night is None else parse_report_url(night)[0]
        wanted = None if code is None else Wanted(code, boss, name)
        with _base_for_page(data_dir, source, asks_player(name, boss, code), wanted) as con:
            written = write_player_page(data_dir / LAB_DATABASE, name, boss, code, out, base=con)
    except PAGE_ERRORS as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    if written.choice.left_out:
        fights = ", ".join(str(fight_id) for fight_id in written.choice.left_out)
        typer.secho(
            f"fights {fights} left out: at another difficulty than their first pull of the boss",
            err=True, fg="yellow",
        )
    typer.echo(f"{written.choice.boss_name}, report {written.choice.report_code}")
    typer.echo(f"measures written to {written.measures}")
    _echo_note(written.note, written.note_status)
    typer.echo(f"page written to {written.path}")


def _span(levels: Sequence[float]) -> str:
    return f"{min(levels):.2f} to {max(levels):.2f}"


def _echo_draw(outcome: ReferencesOutcome) -> None:
    """Say what a draw read and what became of the kills it chose, naming no guild, server
    or player: the report codes alone address the kills."""
    point, draw = outcome.point, outcome.draw
    typer.echo(
        f"{draw.boss}, from {point_text(point)}; bracket {draw.start} of {draw.zone.last}, "
        f"patch {draw.zone.patch} (partition {draw.zone.partition})."
    )
    read = ", ".join(
        f"{bracket} ({pages} page{'' if pages == 1 else 's'})" for bracket, pages in draw.brackets
    )
    typer.echo(f"Brackets read: {read}.")
    if draw.earlier_pages:
        pages, rows = draw.earlier_pages, draw.earlier_rows
        typer.echo(
            f"Earlier draws read again: {pages} page{'' if pages == 1 else 's'}, "
            f"{rows} row{'' if rows == 1 else 's'}."
        )
    else:
        typer.echo("Earlier draws read again: none.")
    sift = draw.sift
    typer.echo(
        f"{len(sift.candidates)} candidates; set aside: {sift.ours} of ours, "
        f"{sift.other_size} at another size, {sift.second_kills} a guild's later kill, "
        f"{draw.unusable} naming no report code or guild."
    )
    if draw.chosen:
        candidates = _span([row.item_level for row in sift.candidates])
        chosen = _span([row.item_level for row in draw.chosen])
        typer.echo(
            f"Item levels: candidates {candidates}, the {len(draw.chosen)} chosen {chosen}."
        )
    _echo_kills(outcome.kills, len(draw.chosen))


def _echo_kills(outcome: KillsOutcome, asked: int) -> None:
    """Say what became of the kills a command was to fetch, by their report codes alone."""
    left = f", {outcome.left} left out under --max-points" if outcome.left else ""
    typer.echo(
        f"{asked} kill{'' if asked == 1 else 's'}: {outcome.fetched} fetched, "
        f"{outcome.already} already there, {len(outcome.refused)} refused{left}."
    )
    for refused in outcome.refused:
        typer.secho(
            f"{refused.report_code} fight {refused.fight_id} refused: {refused.reason}",
            err=True,
            fg="yellow",
        )
    _echo_theirs_without(UPKEEP, outcome.without_upkeep)
    _echo_theirs_without(ENEMY_PLACES, outcome.without_enemy_places)
    _echo_theirs_without(PLAYER_DETAILS, outcome.without_details)


REFERENCES_REFUSED = (
    ValueError, NotInRawStore, WclError, httpx.HTTPError, OSError, StoreError, CeilingReached
)
"""What stops `lab references`, said in one line rather than as a traceback."""


@lab_app.command("references")
def lab_references(
    encounter: int = typer.Argument(..., help="Encounter id of the boss"),
    difficulty: int | None = typer.Option(
        None, "--difficulty", help="Difficulty id to draw at; defaults to that of our latest "
        "pull of the boss, or of any boss where we never pulled this one"
    ),
    item_level: float | None = typer.Option(
        None, "--item-level", help="Item level to draw around, for a boss we have not pulled at "
        "the difficulty; defaults to that of our latest night there, whatever its bosses"
    ),
    count: int | None = typer.Option(
        None, "--count", show_default=str(DEFAULT_COUNT), help="How many kills nearest our item "
        "level to draw and fetch; at least 1"
    ),
    character: str | None = typer.Option(
        None, "--character", help="Fetch every kill of the boss Warcraft Logs ranks for this "
        "character instead, by the address of their page; the pages leave them out of what our "
        "nights are read against"
    ),
    max_points: float | None = typer.Option(
        None, "--max-points", help="Points this run may spend at most, whatever the hour; above "
        "8, which are kept in hand"
    ),
    ask: bool = typer.Option(
        False, "--ask", help="Fetch nothing: print as JSON how many of the kills are here, what "
        "the others should cost, and the command that fetches them"
    ),
    reserve: float = typer.Option(
        DEFAULT_RESERVE,
        help="Share of the hourly point budget left unspent, so other commands can still "
        "run; at least 0 and below 1",
    ),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
) -> None:
    """Draw the kills of other guilds nearest our latest night at a boss from its kill board,
    and fetch them into the lab as another guild's, then load them. For a boss we have not
    pulled at the difficulty, the draw starts from our latest night there, whatever its bosses,
    or from --item-level.

    Once the board is read, and before a kill is fetched, it says which boss it is, where it
    starts from and how many kills it is about to fetch; Ctrl+C stops it, and keeps every kill
    already fetched.

    A kill already on disk is asked only for what it lacks, as one fetched before the lab read
    its buffs, its debuffs on enemies or where its enemies stood as they cast lacks those, and
    costs nothing when it lacks nothing.
    One with nothing on disk saying when it ended is fetched whole again. Nothing is fetched
    without a night of ours at the difficulty in the lab's database. No guild, server or player
    is named.

    With --character, the kills are those ranked for one character at the difficulty, whatever
    their raid size and patch, and one the lab holds from another log is not fetched again.

    Under --max-points, a kill whose estimate does not fit in what is left is left out, and no
    request is sent once what is left might not pay for it.
    """
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if character is not None and (count is not None or item_level is not None):
        raise typer.BadParameter(
            "--count and --item-level choose among the kills of the board, and --character reads "
            "every kill of one character: give one or the other"
        )
    ref = None if character is None else _character_asked(character)
    if count is None:
        count = DEFAULT_COUNT
    if count < 1:
        raise typer.BadParameter(
            f"--count is how many kills to draw, so it must be at least 1; {count} is not"
        )
    _check_reserve(reserve)
    _check_item_level(item_level)
    _check_max_points(max_points)

    database = data_dir / LAB_DATABASE
    if ask:
        try:
            with closing(open_question(database)) as con:
                answer = (
                    ask_for_kills(
                        con, encounter, difficulty, item_level, count, max_points, reserve,
                        data_dir,
                    )
                    if ref is None
                    else ask_for_character(
                        con, encounter, difficulty, ref.name, max_points, reserve, data_dir
                    )
                )
        except (ValueError, StoreError) as error:
            typer.echo(str(error), err=True)
            raise typer.Exit(1) from error
        typer.echo(json.dumps(answer, ensure_ascii=False, indent=2))
        return
    if ref is not None:
        _fetch_character(ref, encounter, difficulty, max_points, reserve, data_dir)
        return

    try:
        # Our point and the lab's data files are read first, so that a refusal over either
        # makes no request at all, the token's included.
        point, ours = our_point_in(database, encounter, difficulty, item_level)
        load_catalogue()
        client = build_client()
        client.rate_limit()  # opens the ledger that _quota_sentence sums
        outcome = draw_references(
            client if max_points is None else Capped(client, max_points),
            RawStore(data_dir / LAB_RAW_SUBDIR),
            database,
            point,
            ours,
            count,
            reserve=reserve,
            sleep=time.sleep,
            say=lambda line: typer.echo(line, err=True),
            now=lambda: datetime.now(UTC),
        )
        after = client.rate_limit()
    except REFERENCES_REFUSED as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    _echo_draw(outcome)
    typer.echo(_quota_sentence(after, client.costs), err=True)
    _echo_cost_breakdown(client.costs)
    # "0 kills" would read as a success, as "0 pulls loaded" would for `lab provision`.
    if not outcome.kills.fetched + outcome.kills.already:
        raise typer.Exit(1)


def _character_asked(address: str) -> CharacterRef:
    """The character an address names. The refusal does not repeat it: it may name them."""
    try:
        return parse_character_url(address)
    except ValueError as error:
        raise typer.BadParameter(
            "--character is the address of a Warcraft Logs character page, "
            "https://www.warcraftlogs.com/character/<region>/<realm>/<name>"
        ) from error


def _fetch_character(
    ref: CharacterRef,
    encounter: int,
    difficulty: int | None,
    max_points: float | None,
    reserve: float,
    data_dir: Path,
) -> None:
    """Fetch every kill ranked for a character, and say what became of them, naming nobody."""
    database = data_dir / LAB_DATABASE
    try:
        with closing(open_ours(database)) as con:
            level = asked_difficulty(con, encounter, difficulty)
        load_catalogue()
        client = build_client()
        client.rate_limit()  # opens the ledger that _quota_sentence sums
        outcome = fetch_character(
            client if max_points is None else Capped(client, max_points),
            RawStore(data_dir / LAB_RAW_SUBDIR),
            database,
            ref,
            encounter,
            level,
            reserve=reserve,
            sleep=time.sleep,
            say=lambda line: typer.echo(line, err=True),
            now=lambda: datetime.now(UTC),
        )
        after = client.rate_limit()
    except REFERENCES_REFUSED as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    found, kills = outcome.found, outcome.kills
    typer.echo(
        f"{outcome.boss}. Set aside: {found.unlogged} with no public log, {found.ours} of ours, "
        f"{found.elsewhere} already here in another log, {found.twice} ranked twice."
    )
    _echo_kills(kills, len(found.kills))
    typer.echo(_quota_sentence(after, client.costs), err=True)
    _echo_cost_breakdown(client.costs)
    # Nothing left to load is a success, where nothing loaded of what there was is none.
    if found.kills and not kills.fetched + kills.already:
        raise typer.Exit(1)


@lab_app.command("reports")
def lab_reports(
    encounter: int = typer.Argument(..., help="Encounter id of the boss, a test server's too"),
    difficulty: int | None = typer.Option(
        None, "--difficulty", help="Difficulty id of the pulls to list; every one when not given"
    ),
    count: int = typer.Option(
        DEFAULT_REPORTS, "--count", help="How many reports holding the boss to list; at least 1"
    ),
    max_points: float = typer.Option(
        DEFAULT_MOST, "--max-points", help="Points the pages read may cost at most, at a point "
        f"a report; at least {PAGE_POINTS:g}, a page's"
    ),
    ask: bool = typer.Option(
        False, "--ask", help="Read no report: name the boss and its zone, and say what a page "
        "costs"
    ),
    as_json: bool = typer.Option(False, "--json", help="Print the answer as JSON, for a script"),
    reserve: float = typer.Option(
        DEFAULT_RESERVE,
        help="Share of the hourly point budget left unspent, so other commands can still "
        "run; at least 0 and below 1",
    ),
) -> None:
    """List the public pulls of one boss, newest report first, from its zone's reports: for a
    boss with no kill board to draw from, as on the test server.

    One line a pull: its report's code, its fight, its day, its difficulty, the raid's size, a
    kill or the share of the fight left, and its length. Pages of 20 reports are read until
    --count of them hold the boss, the zone has no more, or the next page would pass
    --max-points. A night logged twice is listed once. No guild, server or player is asked for,
    and nothing is kept on disk: `lab provision <code> --fight N --others` reads a pull listed.
    """
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if count < 1:
        raise typer.BadParameter(
            f"--count is how many reports to list, so it must be at least 1; {count} is not"
        )
    if not (math.isfinite(max_points) and max_points >= PAGE_POINTS):
        raise typer.BadParameter(
            f"--max-points is what the pages read may cost, so it must be a number of at least "
            f"{PAGE_POINTS:g}, what one page costs; {max_points:g} is not"
        )
    _check_reserve(reserve)

    listing = None
    try:
        client = build_client()
        client.rate_limit()  # opens the ledger that _quota_sentence sums
        boss = read_boss(client.execute, encounter)
        if not ask:
            listing = list_reports(
                client, boss, difficulty=difficulty, count=count, most=max_points,
                reserve=reserve, sleep=time.sleep, say=lambda line: typer.echo(line, err=True),
            )
        after = client.rate_limit()
    except (ValueError, WclError, httpx.HTTPError, OSError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    if listing is None:
        if as_json:
            typer.echo(json.dumps(
                asking_json(boss, count, max_points), ensure_ascii=False, indent=2
            ))
        else:
            typer.echo(boss_line(boss))
            typer.echo(asking_line(count, max_points))
    elif as_json:
        typer.echo(json.dumps(listing_json(listing), ensure_ascii=False, indent=2))
    else:
        typer.echo(boss_line(boss))
        for line in pull_lines(listing):
            typer.echo(line)
        command = provision_command(listing)
        if command is not None:
            typer.echo(
                "The first kill listed, read as another guild's pull (add --ask to be told its "
                "cost first):"
            )
            typer.echo(f"  {command}")
        elif listing.reports:
            typer.echo(
                "No kill is listed. `wowperf lab provision <code> --fight N --others` reads a "
                "pull as another guild's."
            )
    if listing is not None:
        typer.echo(reading_line(listing, max_points), err=True)
    typer.echo(_quota_sentence(after, client.costs), err=True)
    _echo_cost_breakdown(client.costs)
    # An empty list would read as a success, as "0 pulls loaded" would for `lab provision`.
    if listing is not None and not listing.reports:
        typer.echo(
            "No public report read holds a pull of this boss; a higher --max-points reads "
            "further where the zone has more",
            err=True,
        )
        raise typer.Exit(1)


@lab_app.command("enemies")
def lab_enemies(
    report: str = typer.Argument(..., help="Report URL or code, ours or another guild's"),
    fight: list[int] = typer.Option(
        [], "--fight", help="A pull the lab holds. Repeatable; the one the URL names when none "
        "is given"
    ),
    max_points: float | None = typer.Option(
        None, "--max-points", help="Points this run may spend at most, whatever the hour; above "
        "8, which are kept in hand"
    ),
    reserve: float = typer.Option(
        DEFAULT_RESERVE,
        help="Share of the hourly point budget left unspent, so other commands can still "
        "run; at least 0 and below 1",
    ),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
) -> None:
    """Fetch where the enemies of chosen pulls stood and the buffs they held, then load those
    pulls again, for `lab query` to read.

    Each pull must be in the lab already, ours or another guild's. It is asked only for what it
    lacks: a pull fetched since the lab reads places lacks its enemies' buffs alone, an older one
    both. What the run should cost is said before anything is fetched.

    Under --max-points, a pull whose estimate does not fit in what is left is left out, and no
    request is sent once what is left might not pay for it.
    """
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    _check_reserve(reserve)
    _check_max_points(max_points)
    database = data_dir / LAB_DATABASE
    try:
        code, fight_from_url = parse_report_url(report)
        named = tuple(fight) or ((fight_from_url,) if fight_from_url is not None else ())
        if not named:
            raise ValueError("Name the pulls to read: --fight N, repeated for several")
        # Every refusal comes before any request, the token's included.
        load_catalogue()
        windows_held(database, code)
        store = RawStore(data_dir / LAB_RAW_SUBDIR)
        asked = read_asked(store, code, named)
        client = build_client()
        client.rate_limit()  # opens the ledger that _quota_sentence sums
        outcome = fetch_enemies(
            client if max_points is None else Capped(client, max_points),
            store,
            database,
            asked,
            reserve=reserve,
            sleep=time.sleep,
            say=lambda line: typer.echo(line, err=True),
            now=lambda: datetime.now(UTC),
        )
        after = client.rate_limit()
    except (*REFERENCES_REFUSED, DamagedRawFile) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    left = f", {outcome.left} left out under --max-points" if outcome.left else ""
    typer.echo(f"{outcome.fetched} fetched, {outcome.already} already there{left}.")
    loaded = sum(len(summary.loaded) for summary in outcome.summaries)
    typer.echo(f"{loaded} pull{'' if loaded == 1 else 's'} loaded into {database}")
    for summary in outcome.summaries:
        for fight_id, reason in summary.incomplete:
            typer.secho(f"Fight {fight_id} was not loaded: {reason}", err=True, fg="yellow")
        _echo_replaced(summary)
    typer.echo(_quota_sentence(after, client.costs), err=True)
    _echo_cost_breakdown(client.costs)
    if not loaded:
        raise typer.Exit(1)


def _their_holding(held: Held) -> str:
    boss = f"boss {held.encounter_id}" + (f" ({held.boss})" if held.boss else "")
    return (
        f"{boss}: {held.kills} kill{'' if held.kills == 1 else 's'} and "
        f"{held.draws} board draw{'' if held.draws == 1 else 's'}, {held.size / 1e6:.1f} MB"
    )


@contextmanager
def _base_to_ask(data_dir: Path, source: Source | None) -> Iterator[Connection]:
    """The base one question is asked of, closed after it: the source named, or else the local
    base, unless there is none and a bucket is named. Beside a mirror it is said when nothing named
    the local base, which then answers in the place of the shared one."""
    database = data_dir / LAB_DATABASE
    root = data_dir / LAB_MIRROR
    unnamed = source is None
    if source is None:
        local = database.is_file() or shared_bucket() is None
        source = Source.LOCAL if local else Source.BUCKET
    if source is Source.LOCAL:
        with closing(open_question(database)) as con:
            yield con
        if unnamed and root.is_dir():
            typer.echo("the local base answered; --source bucket asks the shared one", err=True)
        return
    with closing(_open_shared(root)) as con, reading_mirror(con, root):
        yield con


def _statement(
    sql: str | None, file: Path | None, out: Path | None, command: str
) -> str | None:
    """The one statement a base is asked, or None for its schema. Whatever can be refused
    without the base is, before it is opened."""
    if file is not None:
        try:
            sql = file.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as error:
            raise ValueError(f"{file} is not UTF-8; save it as UTF-8") from error
    if out is not None:
        file_format(out)
    return None if sql is None else one_select(sql, command)


def _check_question(
    sql: str | None, file: Path | None, schema: bool, out: Path | None
) -> None:
    """Refuse a question that is not one."""
    if sum((sql is not None, file is not None, schema)) != 1:
        raise typer.BadParameter("give one statement, or --file, or --schema")
    if schema and out is not None:
        raise typer.BadParameter("--schema is only printed: leave out --out")


def _echo_relations(held: Sequence[Relation]) -> None:
    """Print each table and view of a base with its columns."""
    for relation in held:
        typer.echo(f"{'view' if relation.is_view else 'table'} {relation.name}")
        if relation.note:
            typer.echo(f"  {relation.note}")
        typer.echo(f"  {', '.join(f'{name} {kind}' for name, kind in relation.columns)}")


def _echo_answer(answer: Answer, limit: int) -> None:
    """Print the rows as CSV, and say on stderr that there are more."""
    lines = csv.writer(sys.stdout, lineterminator="\n")
    lines.writerow(answer.columns)
    lines.writerows(["NULL" if value is None else value for value in row] for row in answer.rows)
    if answer.cut:
        typer.echo(
            f"only the first {limit} rows are printed; --limit prints more, and --out FILE "
            "writes them all",
            err=True,
        )


def _echo_written(written: Written, out: Path) -> None:
    """Say what was written, and the columns of the file."""
    typer.echo(f"{written.rows} row{'' if written.rows == 1 else 's'} written to {out}")
    typer.echo(", ".join(f"{name} {kind}" for name, kind in written.columns))


@lab_app.command("query")
def lab_query(
    sql: str | None = typer.Argument(None, help="One statement, a SELECT or a WITH that reads"),
    file: Path | None = typer.Option(None, "--file", help="Read the statement from this file"),
    schema: bool = typer.Option(
        False, "--schema", help="Print every table, view and function with its columns"
    ),
    out: Path | None = typer.Option(
        None, "--out", help="Write the whole answer to this file: .csv, .json or .parquet"
    ),
    limit: int = typer.Option(200, "--limit", min=1, help="How many rows to print"),
    source: Source | None = typer.Option(
        None, "--source", help="The local base, or the one shared in the bucket; by default the "
        "local one, or the shared one where there is no local one and a bucket is named"
    ),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
) -> None:
    """Ask the lab's base one question, read-only, and print the answer as CSV. A figure read
    this way is exploratory: no test holds it.

    Spends no quota. The local base is read offline; the shared one is read from a mirror under
    --data-dir, which is brought up to date first, or read as it stands where the bucket does not
    answer. What it fetches is counted on stderr, and so is said there which base answered where
    both are here and no --source is given.
    """
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    _check_question(sql, file, schema, out)
    try:
        sql = _statement(sql, file, out, "lab query")
        with _base_to_ask(data_dir, source) as con:
            if sql is None:
                held, asked = relations(con), functions(con)
            elif out is None:
                answer = read_answer(con, sql, limit)
            else:
                written = write_answer(con, sql, out)
    except (ValueError, OSError, StoreError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    if sql is None:
        _echo_relations(held)
        for function in asked:
            typer.echo(f"function {function.name}({function.parameters})")
            typer.echo(f"  {function.note}")
            typer.echo(f"  {', '.join(f'{name} {kind}' for name, kind in function.columns)}")
    elif out is None:
        _echo_answer(answer, limit)
    else:
        _echo_written(written, out)


def _reports_named(given: Sequence[str]) -> list[str]:
    """The code of each report given to `--report`. A refusal does not repeat what was given,
    which may name another guild's report."""
    try:
        return [parse_report_url(one)[0] for one in given]
    except ValueError as error:
        raise ValueError(
            "A --report given is not a Warcraft Logs report code or URL: nothing was sent"
        ) from error


@lab_app.command("export")
def lab_export(
    report: list[str] = typer.Option(
        [], "--report", help="Report URL or code to send alone; repeatable"
    ),
    ours_only: bool = typer.Option(
        False, "--ours-only", help="Send our own reports alone; what the bucket holds of other "
        "guilds stays"
    ),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
) -> None:
    """Send the lab's base to the private bucket, for the raid's officers to read with
    `lab query` and the lab's pages: each report whose rows the bucket lacks or holds otherwise,
    the kills of other guilds included, unless --ours-only is given. Several people may send, at
    the same time too: a report never loses what the bucket holds of it, and a kill that was
    purged goes again only once it has been fetched again.

    Run it once the raid is over: it holds the base open until it ends, and a load or a page
    started meanwhile waits a minute at most, then fails; `lab follow` says so and tries again.

    Spends no quota. No report of another guild is named.
    """
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    records = Records(data_dir)
    try:
        codes = _reports_named(report)
        bucket = shared_bucket()
        if bucket is None:
            raise StoreError(NO_BUCKET)
        records.check(SCHEMA_VERSION)
        with closing(open_reading(data_dir / LAB_DATABASE)) as con:
            exported, manifest = export(
                con, bucket, data_dir / LAB_SENDING, RawStore(data_dir / LAB_RAW_SUBDIR),
                only=codes, ours_only=ours_only,
                say=lambda line: typer.echo(line, err=True), before_sending=records.widen,
            )
    except (ValueError, OSError, StoreError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    typer.echo(
        f"{exported.ours} of our reports and {exported.others} of other guilds sent, "
        f"{exported.size / 1e6:.1f} MB"
    )
    if exported.board_sent:
        typer.echo("the kill boards' tables sent")
    _echo_not_sent(exported)

    def bring_down(left: Manifest) -> None:
        records.replace(left, exported.lying)

    if (kept := _record_taken_back(bring_down, manifest, set())) is not None:
        remedy = (
            ". Once it can be written, the next `wowperf lab export` puts it right"
            if isinstance(kept, UnwritableRecord) else ""
        )
        typer.echo(f"The export is done, but not its record{remedy}", err=True)
        raise typer.Exit(1) from kept
    try:
        held = ", ".join(str(version) for version in versions(bucket))
    except StoreError as error:
        typer.secho(
            f"The export is done, but the bucket did not say which schema versions it holds: "
            f"{error}",
            err=True, fg="yellow",
        )
        return
    typer.echo(f"the bucket holds schema version {held or 'none'}")


def _echo_not_sent(exported: Exported) -> None:
    """Say what an export left alone, and what to do about it."""
    if exported.fuller:
        typer.echo(
            f"{exported.fuller} report{'' if exported.fuller == 1 else 's'} left as the bucket "
            "holds them: it has all that is here and more"
        )
    if exported.later:
        one = exported.later == 1
        typer.echo(
            f"{exported.later} of the bucket's reports and kill boards "
            f"{'was' if one else 'were'} written by a later version of wowperf and "
            f"{'is left as it is' if one else 'are left as they are'}: update this one before it "
            f"can add to {'it' if one else 'them'}"
        )
    if exported.held_as_ours:
        one = exported.held_as_ours == 1
        typer.echo(
            f"{exported.held_as_ours} report{'' if one else 's'} held here as another guild's "
            f"{'was' if one else 'were'} not sent: the bucket holds {'it' if one else 'them'} as "
            "ours"
        )
    for split in exported.split:
        commands = [f"provision {split.report_code}"] if split.provision else []
        if split.enemies:
            fights = "".join(f" --fight {fight_id}" for fight_id in split.enemies)
            commands.append(f"enemies {split.report_code}{fights}")
        typer.echo(
            f"Report {split.report_code} was not sent: the bucket has something of it that is not "
            "here, and the other way round. Run "
            f"{', then '.join(f'`wowperf lab {command}`' for command in commands)}, then this again"
        )
    for each in exported.held_back:
        typer.echo(
            f"{each.kills} kill{'' if each.kills == 1 else 's'} of other guilds at boss "
            f"{each.encounter_id} not sent: purged for everyone on {each.purged_at:%Y-%m-%d}. "
            f"`wowperf lab purge --boss {each.encounter_id} --only here` removes every kill of "
            "that boss from this machine, those fetched since included, which would cost quota "
            "again"
        )


def _record_taken_back(
    bring_down: Callable[[Manifest], None], left: Manifest, said: set[str]
) -> UnreadableManifest | UnwritableRecord | None:
    """Bring a version's record down to what the bucket still holds of it, by `bring_down`:
    `Records.take_back` after a withdrawal, `Records.replace` after an export's sweep. One that
    cannot be read or written is left as it is, and why is given back: that stops no withdrawal.
    It is said too, unless `said`, which holds the refusals already printed, has it."""
    try:
        bring_down(left)
    except (UnreadableManifest, UnwritableRecord) as error:
        if str(error) not in said:
            said.add(str(error))
            typer.secho(
                f"{error}: it still says what it said before this, and may name more than the "
                "bucket holds",
                err=True, fg="yellow",
            )
        return error
    return None


@lab_app.command("compress")
def lab_compress(
    yes: bool = typer.Option(
        False, "--yes", help="Compress them; without it, the command only says how many there are"
    ),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
) -> None:
    """Compress the large streams of the raw store that are still there as plain JSON, ours and
    the other guilds'. A plain file is removed only once its compressed copy gives back the same
    bytes. The lab reads either, so nothing needs loading again.

    Offline. Run it while no other lab command is running.
    """
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    store = RawStore(data_dir / LAB_RAW_SUBDIR)
    files = plain_files(store)
    if not files:
        typer.echo(f"The raw store at {store.root} holds no plain file to compress.")
        return
    for operation in sorted({file.operation for file in files}):
        typer.echo(f"{operation}: {_weighed([f for f in files if f.operation == operation])}")
    typer.echo(f"In all, {_weighed(files)} of plain JSON")
    if not yes:
        typer.echo(
            "Nothing was changed. Add --yes to compress them. A version of wowperf older than this "
            "command does not see a compressed file of these streams, whichever command wrote it: "
            "it would fetch the pull again, and spend quota."
        )
        return

    done = 0
    freed = 0
    differ = 0
    for number, file in enumerate(files, start=1):
        try:
            freed += compress(file.path)
            done += 1
        except FilesDiffer as error:
            differ += 1
            typer.secho(str(error), err=True, fg="yellow")
        except OSError as error:
            typer.echo(
                f"{error}\n{done} of {len(files)} files were compressed before that, and no "
                "answer was lost. Run the same command again to go on.",
                err=True,
            )
            raise typer.Exit(1) from error
        if number % 100 == 0:
            typer.echo(f"file {number} of {len(files)} read", err=True)
    typer.echo(f"{done} file{'' if done == 1 else 's'} compressed, {freed / 1e6:.1f} MB given back")
    if differ:
        raise typer.Exit(1)


def _weighed(files: Sequence[PlainFile]) -> str:
    """How many raw files these are, and what they weigh."""
    size = sum(file.size for file in files)
    return f"{len(files)} file{'' if len(files) == 1 else 's'}, {size / 1e6:.1f} MB"


class Where(StrEnum):
    """The one place a purge is kept to."""

    HERE = "here"
    BUCKET = "bucket"


class _Noting:
    """The note this machine keeps of the purge a command makes of the bucket, from before anything
    is removed until the bucket has been through whole: what makes its boss known to the same
    command, run again. It stops no purge: what the disk refuses is said, and that is all."""

    def __init__(self, notes: PurgeNotes, boss: int | None) -> None:
        self._notes, self._boss = notes, boss
        self._started = False

    def start(self) -> None:
        """Note the purge, once, where a bucket is named."""
        if self._started or not _bucket_named():
            return
        self._started = True
        try:
            self._notes.start(self._boss)
        except UnwritableNote as error:
            typer.secho(
                f"{error}: should the bucket stop this purge, the same command may not know what "
                "is left to finish there",
                err=True, fg="yellow",
            )

    def end(self) -> None:
        try:
            self._notes.end(self._boss)
        except UnwritableNote as error:
            typer.secho(
                f"{error}: this purge is done in the bucket, and a count will say that it is still "
                "to finish until that file is gone",
                err=True, fg="yellow",
            )


@lab_app.command("purge")
def lab_purge(
    boss: int | None = typer.Option(
        None, "--boss", help="Encounter id of the only boss to purge; every boss by default"
    ),
    yes: bool = typer.Option(
        False, "--yes", help="Remove it, for good; without it, the command only says what would go"
    ),
    only: Where | None = typer.Option(
        None, "--only", help="here, to leave the shared bucket as it is, or bucket, to take them "
        "back from it alone and keep this machine's; both by default"
    ),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
) -> None:
    """Remove what the lab holds of other guilds: their kills, the draws of the kill boards and
    every row made from them. Our nights, the notes, the plans and the pages already written stay.
    The mirror of the shared base loses all it holds of them, at every boss, and what an export
    that was stopped had written before sending it goes too.

    Where a bucket is named, what it holds of them goes too, after the rest and for everybody who
    reads it: the only step that is not offline. The bucket remembers it, and no export brings back
    what was fetched before. Where the bucket stops it, the same command run again finishes it.
    --only here leaves the bucket alone, and --only bucket this machine.

    No guild or player is named, and no report but ours.
    """
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    records = Records(data_dir)
    recorded = records.read_all()
    notes = PurgeNotes(data_dir)
    noted, noting = notes.read(), _Noting(notes, boss)
    if noted.unreadable is not None and only is not Where.HERE:
        typer.secho(
            f"{noted.unreadable}: whether a purge started on this machine is still to finish in "
            "the bucket is not known",
            err=True, fg="yellow",
        )
    if only is Where.BUCKET:
        _purge_bucket_alone(records, recorded, noted, noting, boss, yes=yes)
        return
    root = data_dir / LAB_MIRROR
    store, database = RawStore(data_dir / LAB_RAW_SUBDIR), data_dir / LAB_DATABASE
    sending = data_dir / LAB_SENDING
    here: _Here | None = None
    blocked: Exception | None = None
    try:
        here = _purge_sending(
            sending,
            _purge_here(store, database, boss, None if only is Where.HERE else noting, yes=yes),
            yes=yes,
        )
    except (ValueError, OSError, StoreError) as error:
        blocked = error
        typer.echo(str(error), err=True)
    # Before any way out, so that none can pass over it.
    stays = _echo_staying(store, database, sending, boss, blocked)
    if here is None:
        _echo_mirror(root, _in_mirror(root))
        if yes and only is None:
            _echo_bucket_left(records, recorded, boss)
        raise typer.Exit(1) from blocked

    mirror = _in_mirror(root)
    known_here = boss is None or here.held or bool(
        recorded.kills(boss) or (mirror is not None and mirror.kills(boss))
        or (only is None and noted.covers(boss))
    )
    if yes and known_here and only is None:
        noting.start()
    emptied = mirror is not None
    if yes and known_here and mirror is not None:
        emptied = _empty_mirror(root, mirror)

    if only is Where.HERE:
        _end_purge_here(boss, here, root, mirror, known=known_here, stays=stays, yes=yes)
        if yes and not emptied:
            raise typer.Exit(1)
        return

    # Nothing is taken back from the bucket before what the store and the database hold has gone.
    bucket: Bucket | None = None
    theirs: Theirs | None = None
    refused: Exception | None = None
    try:
        bucket = shared_bucket()
        theirs = None if bucket is None else read_theirs(bucket)
    except (ValueError, OSError, StoreError) as error:
        refused = error

    held_there = boss is not None and theirs is not None and theirs.kills(boss) > 0
    if yes and held_there and not known_here:
        noting.start()
        if mirror is not None:
            emptied = _empty_mirror(root, mirror)
    if boss is not None and not (known_here or held_there):
        _echo_records(records, recorded, None, theirs, bucket_named=refused is not None)
        _refuse_boss(boss, here, root, mirror, bucket, theirs, refused, yes=yes)
        return
    _echo_records(records, recorded, boss, theirs, bucket_named=refused is not None)
    if not yes or (bucket is None and refused is None):
        _echo_noted(noted, boss, theirs)

    held_here = here.held or mirror is None or bool(mirror.paths)
    if not (held_here or here.finished or stays):
        left = _any_left(theirs, recorded) or noted.bosses or noted.unreadable
        if refused is None and not left and not (yes and bucket):
            typer.echo("The lab holds nothing of other guilds.")
            if bucket is not None:
                _echo_binding(boss)
            return
        typer.echo(f"Nothing of other guilds{_at(boss)} is held on this machine.")

    if yes:
        if refused is not None:
            _refuse_unfinished(refused, "", emptied=emptied and not stays)
        if bucket is not None and theirs is not None:
            _purge_bucket(
                bucket, theirs, records, recorded, noting, boss, emptied=emptied and not stays
            )
        if not emptied:
            raise typer.Exit(1)
        return
    listed = here.held or here.aside or (mirror is not None and bool(mirror.paths))
    _echo_mirror(root, mirror)
    if refused is not None:
        typer.secho(f"{refused}; what the bucket holds is not known", err=True, fg="yellow")
    if theirs is not None:
        listed = _echo_shared(theirs, boss) or listed
    if listed:
        typer.echo(NOTHING_REMOVED)


class _Here(NamedTuple):
    """What a purge met on this machine: whether it held anything to remove, whether it finished
    an earlier purge or export that was stopped, or left it for a run with `--yes`, and all that is
    held of other guilds, boss by boss."""

    held: bool
    finished: bool
    aside: bool
    listing: tuple[str, ...]


def _end_purge_here(
    boss: int | None, here: _Here, root: Path, mirror: TheirsHere | None, *, known: bool,
    stays: bool, yes: bool,
) -> None:
    """End a purge kept to this machine: what is left to say of it, the bucket not being asked."""
    if boss is not None and not known:
        _refuse_boss(boss, here, root, mirror, None, None, None, yes=yes, here_only=True)
        return
    held = here.held or mirror is None or bool(mirror.paths)
    if not (held or here.finished or stays):
        typer.echo(f"Nothing of other guilds{_at(boss)} is held on this machine.")
    if yes:
        if _bucket_named():
            typer.echo("The bucket was left as it is, for the rest of the raid")
        return
    _echo_mirror(root, mirror)
    if held or here.aside:
        typer.echo(NOTHING_REMOVED_HERE)


def _purge_bucket_alone(
    records: Records, recorded: Recorded, noted: Noted, noting: _Noting, boss: int | None, *,
    yes: bool,
) -> None:
    """Take the kills of other guilds back from the bucket and leave this machine's as they are."""
    named = True
    try:
        bucket = shared_bucket()
        if bucket is None:
            named = False
            raise StoreError(NO_BUCKET)
        theirs = read_theirs(bucket)
    except (ValueError, OSError, StoreError) as error:
        _echo_records(records, recorded, boss, None, bucket_named=named)
        if yes:
            _refuse_unfinished(error, "", emptied=False)
        typer.echo(f"{error}; what the bucket holds is not known", err=True)
        raise typer.Exit(1) from error
    _echo_records(records, recorded, boss, theirs, bucket_named=True)
    # A purge at this boss that was stopped may have left no kill of it named: this machine's
    # record may still name one, or its own note of that purge says it.
    if boss is not None and not (
        theirs.kills(boss) or recorded.kills(boss) or noted.covers(boss)
    ):
        held = _of_theirs(theirs, None) or "nothing of other guilds"
        typer.echo(f"The bucket holds no kill at boss {boss}; it holds: {held}", err=True)
        if theirs.unreadable is not None:
            _echo_unreadable(theirs.unreadable)
        # Files no manifest names belong to no boss: they go whichever one is refused.
        ended = bool(theirs.unnamed) and _end_left_in_bucket(bucket, yes=yes)
        if not ended or theirs.unreadable is not None:
            raise typer.Exit(1)
        return
    if not yes:
        _echo_noted(noted, boss, theirs)
        if _echo_shared(theirs, boss):
            typer.echo(NOTHING_REMOVED_IN_BUCKET)
        if boss is not None and not theirs.kills(boss) and theirs.unreadable is not None:
            raise typer.Exit(1)
        return
    _purge_bucket(bucket, theirs, records, recorded, noting, boss, emptied=False)
    typer.echo("What this machine holds of other guilds was left as it is")


def _purge_here(
    store: RawStore, database: Path, boss: int | None, noting: _Noting | None, *, yes: bool
) -> _Here:
    """Say what this machine holds of other guilds, at this boss or at any, and remove it with
    `yes`, once `noting` has noted the purge, None for one that leaves the bucket alone."""
    # What a purge that was stopped had already moved aside belongs to no boss any more.
    finished = yes and store.finish_removal()
    if finished:
        typer.echo("Finished an earlier purge that was stopped.")
    aside = read_aside(store)
    holdings = read_holdings(store, database)
    going = [held for held in holdings.bosses if boss in (None, held.encounter_id)]
    unplaced = _of_no_known_boss(holdings.unplaced)
    listing = [
        f"{held.encounter_id} ({held.boss})" if held.boss else str(held.encounter_id)
        for held in holdings.bosses
    ]
    if holdings.unplaced:
        listing.append(unplaced)
    if (stray := holdings.size - (aside or 0)) and not listing:
        listing.append(f"{stray / 1e6:.1f} MB of files that belong to no kill")
    met = _Here(
        held=False, finished=finished, aside=aside is not None, listing=tuple(listing)
    )
    if not going and (boss is not None or not (holdings.unplaced or holdings.size)):
        return met
    for held in going:
        typer.echo(_their_holding(held))
    if boss is None:
        if holdings.unplaced:
            typer.echo(unplaced)
        typer.echo(f"In all, {holdings.size / 1e6:.1f} MB of raw files")
    if yes:
        if noting is not None:
            noting.start()
        freed, unloaded = purge(store, database, boss)
        typer.echo(f"Removed, {freed / 1e6:.1f} MB given back")
        for code in unloaded:
            typer.echo(
                f"Report {code} is one of ours, and not every pull of it is loaded now: run "
                f"`wowperf lab load {code}`"
            )
    return met._replace(held=True)


def _purge_sending(sending: Path, here: _Here, *, yes: bool) -> _Here:
    """What a purge met on this machine, `here`, with the files an export that was killed left,
    removed with `yes`. It comes once the base has been opened: an export that is running holds
    it, and these files are then its own."""
    if not left_unsent(sending):
        return here
    if not yes:
        return here._replace(aside=True)
    clear_sending(sending)
    typer.echo("Removed the files an export that was stopped had left on this machine.")
    return here._replace(finished=True)


def _of_no_known_boss(kills: int) -> str:
    return f"{kills} kill{'' if kills == 1 else 's'} whose files do not say of which boss"


def _echo_staying(
    store: RawStore, database: Path, sending: Path, boss: int | None, blocked: Exception | None
) -> bool:
    """Say what stays on this machine of other guilds that no boss is known for, and whether any
    does: what a stopped export or purge had left, and, with a boss, the kills only a purge without
    one removes. `blocked` is what stopped this purge here, already said: a base that would not
    open is not waited for again."""
    stays = False
    try:
        if left_unsent(sending):
            stays = True
            typer.echo(
                "Files an export writes before it sends them are on this machine, as one that was "
                "stopped leaves them, and may be of other guilds: any purge with --yes removes "
                "them, whatever the boss"
            )
        if (aside := read_aside(store)) is not None:
            stays = True
            typer.echo(
                "A purge that was stopped left files of other guilds aside on this machine, "
                f"{aside / 1e6:.1f} MB: any purge with --yes removes them, whatever the boss"
            )
        if boss is not None and isinstance(blocked, DatabaseUnavailable):
            return True
        unplaced = 0 if boss is None else read_unplaced(store, database)
    except (ValueError, OSError, StoreError) as error:
        if str(error) != str(blocked):
            typer.echo(str(error), err=True)
        return True
    if unplaced:
        typer.echo(
            f"{_of_no_known_boss(unplaced)} stay{'s' if unplaced == 1 else ''}: only a purge "
            f"without --boss removes {'it' if unplaced == 1 else 'them'}"
        )
    return stays or unplaced > 0


def _at(boss: int | None) -> str:
    return "" if boss is None else f" at boss {boss}"


def _of_theirs(held: Theirs | Recorded, boss: int | None) -> str:
    """What the bucket, or a record of it, names of other guilds that a purge takes back; empty
    where it names nothing of it."""
    return _counted(held.kills(boss), held.board, boss)


def _counted(kills: int, board: bool, boss: int | None) -> str:
    parts = []
    if kills:
        reports = "" if boss is None else f" in the reports with a kill of boss {boss}"
        parts.append(f"{kills} kill{'' if kills == 1 else 's'} of other guilds{reports}")
    if board:
        parts.append("the kill boards' tables")
    return " and ".join(parts)


def _in_mirror(root: Path) -> TheirsHere | None:
    """What the mirror of the shared base holds of other guilds, None where it cannot be told,
    which is said."""
    try:
        return theirs_in(root)
    except StoreError as error:
        typer.echo(str(error), err=True)
        return None


def _echo_mirror(root: Path, mirror: TheirsHere | None) -> None:
    if mirror is not None and mirror.paths:
        typer.echo(
            f"The mirror of the shared base at {root} holds files of other guilds: a purge removes "
            "them all, at every boss, and the next `lab query` or page of the lab that reads the "
            "shared base fetches again what the bucket still holds"
        )


def _empty_mirror(root: Path, mirror: TheirsHere) -> bool:
    """Remove what the mirror holds of other guilds, and say whether all of it has gone."""
    if not mirror.paths:
        return True
    try:
        drop_theirs(root)
    except StoreError as error:
        typer.echo(str(error), err=True)
        return False
    typer.echo(
        f"The files of other guilds are removed from the mirror of the shared base at {root}"
    )
    return True


def _any_left(theirs: Theirs | None, recorded: Recorded) -> bool:
    """Whether the bucket holds, or may hold, something of other guilds."""
    if recorded.kills() or recorded.board or recorded.unreadable:
        return True
    return theirs is not None and bool(
        theirs.kills() or theirs.board or theirs.unnamed or theirs.unreadable
    )


def _refuse_boss(
    boss: int, here: _Here, root: Path, mirror: TheirsHere | None, bucket: Bucket | None,
    theirs: Theirs | None, refused: Exception | None, *, yes: bool, here_only: bool = False,
) -> None:
    """Refuse a boss nothing is held at, naming what is held at the others, the mirror's and the
    bucket's too. With `yes`, files no manifest names go from the bucket all the same: they belong
    to no boss any more, as those a stopped purge had moved aside on this machine. A run that
    finished such a purge, or a count that found one to finish, is not refused, and says what
    else is held."""
    met = here.finished or here.aside
    listing = list(here.listing)
    if mirror is None or mirror.paths:
        listing.append(f"files of theirs in the mirror of the shared base at {root}")
    held = ", ".join(listing)
    if not met:
        on = " on this machine" if here_only else ""
        typer.echo(
            f"The lab holds nothing of other guilds at boss {boss}{on}; it holds: "
            f"{held or 'nothing of theirs at any boss'}",
            err=True,
        )
    elif held:
        typer.echo(f"The lab still holds of other guilds: {held}")
    failed = not met or refused is not None or mirror is None
    if refused is not None:
        typer.echo(f"{refused}; what the bucket holds is not known", err=True)
    if theirs is not None:
        if there := _of_theirs(theirs, None):
            typer.echo(f"The bucket holds {there}, and no kill at boss {boss}", err=True)
        if theirs.unreadable is not None:
            failed = True
            _echo_unreadable(theirs.unreadable)
        # Files no manifest names belong to no boss: they go whichever one is refused.
        if bucket is not None and theirs.unnamed and not _end_left_in_bucket(bucket, yes=yes):
            failed = True
    if failed:
        raise typer.Exit(1)


def _end_left_in_bucket(bucket: Bucket, *, yes: bool) -> bool:
    """Remove with `yes` the files no manifest names, which the bucket was read to hold, or else
    say that they are there. False where a removal was stopped, and some may be there still."""
    if not yes:
        typer.echo(LEFT_IN_BUCKET)
        return True
    try:
        finish_withdrawal(bucket)
    except UnreadableManifest:
        typer.echo(f"{REMOVED_FROM_BUCKET} {EVERY_READABLE_VERSION}")
    except StoreError as error:
        typer.echo(f"{LEFT_IN_BUCKET}, and some may be there still: {error}", err=True)
        return False
    else:
        typer.echo(f"{REMOVED_FROM_BUCKET} the bucket")
    return True


def _echo_unreadable(unreadable: UnreadableManifest) -> None:
    typer.secho(
        f"{unreadable}. What they hold of other guilds is not known", err=True, fg="yellow"
    )


def _echo_shared(theirs: Theirs, boss: int | None) -> bool:
    """Say what a purge would take back from the bucket, and whether there is any."""
    held = _of_theirs(theirs, boss)
    if held:
        typer.echo(f"The bucket holds {held}, to take back from it for everybody who reads it")
    if theirs.unnamed:
        typer.echo(LEFT_IN_BUCKET)
    if theirs.unreadable is not None:
        _echo_unreadable(theirs.unreadable)
    elif not (held or theirs.unnamed):
        typer.echo(f"The bucket holds nothing of other guilds{_at(boss)}")
    if not theirs.kills(boss):
        _echo_binding(boss)
    return bool(held or theirs.unnamed)


def _echo_binding(boss: int | None) -> None:
    """Say that a purge of kills the bucket does not hold is no empty one."""
    typer.echo(
        f"With --yes this purge{_at(boss)} is written in the bucket all the same: no export, "
        "whoever runs it, sends a kill fetched before it"
    )


def _echo_noted(noted: Noted, boss: int | None, theirs: Theirs | None) -> None:
    """Say which purges of the bucket, at this boss or at any, were started here and are not known
    to have ended: what the bucket names does not tell, as a purge takes the names out first. One
    cannot end while a version of the bucket, `theirs`, cannot be read."""
    once = (
        " once every version of the bucket can be read"
        if theirs is not None and theirs.unreadable is not None else ""
    )
    for each in sorted(noted.bosses, key=lambda one: -1 if one is None else one):
        if boss is None or each in (None, boss):
            option = "" if each is None else f" --boss {each}"
            typer.secho(
                f"A purge of the bucket{_at(each)} was started on this machine and is not known to "
                f"have ended: `wowperf lab purge --only bucket{option} --yes` finishes it{once}",
                err=True, fg="yellow",
            )


def _echo_records(
    records: Records, recorded: Recorded, boss: int | None, theirs: Theirs | None, *,
    bucket_named: bool,
) -> None:
    """Say what this machine's records name that the bucket was not seen to hold: all of it where
    it could not be asked, or is not named here, and else what it lacks, at whatever boss. A record
    that cannot be read is said too."""
    unknown = (
        "the bucket may still hold kills of other guilds" if theirs is None
        else "some may be in another bucket"
    )
    said = [
        f"{error}: what this machine sent at that schema version is not known, and {unknown}"
        for error in recorded.unreadable
    ]
    if theirs is None:
        if held := _of_theirs(recorded, boss):
            said.append(f"The bucket still holds {held}, by this machine's record of what it sent")
        if said and not bucket_named:
            said.append(
                f"The bucket is not named here: set {', '.join(SETTINGS)}, then run this again"
            )
    elif lacking := theirs.lacking(recorded.manifests):
        files = " and ".join(str(records.path(each.schema_version)) for each in lacking)
        named = _of_theirs(Recorded(lacking, ()), None)
        said.append(
            f"This machine's record names {named} that the bucket does not hold. Either they were "
            "removed from it by hand, or by a purge. Or they were sent to another bucket and are "
            f"still there: name it in {BUCKET}, then run this again. Or an export was stopped "
            "before it sent them: `wowperf lab export`, run whole to its end, puts the record of "
            f"schema version {SCHEMA_VERSION} right. Whichever it was, once no other bucket holds "
            "them, and once the bucket holds nothing else of other guilds at its schema version, "
            f"move away {files}"
        )
    for line in said:
        typer.secho(line, err=True, fg="yellow")


def _bucket_named() -> bool:
    """Whether a bucket is named here, even wrongly. It asks the bucket nothing."""
    try:
        return shared_bucket() is not None
    except (ValueError, OSError, StoreError):
        return True


def _echo_bucket_left(records: Records, recorded: Recorded, boss: int | None) -> None:
    """Say that a purge stopped on this machine took nothing back from the bucket."""
    named = _bucket_named()
    if named:
        typer.echo(
            "Nothing was taken back from the bucket: that comes once what is held here has gone",
            err=True,
        )
    _echo_records(records, recorded, boss, None, bucket_named=named)


def _refuse_unfinished(error: Exception, held: str, *, emptied: bool) -> NoReturn:
    """End a purge the bucket stopped. `held` is what it was read to hold, empty where it was not
    read, and `emptied` whether nothing that was to go is left on this machine."""
    typer.echo(
        f"{'This machine\'s part is done, but the' if emptied else 'The'} bucket may still hold "
        "kills of other guilds"
        f"{f' (last known there: {held})' if held else ''}: {error}. Run the same command again "
        "once that is put right.",
        err=True,
    )
    raise typer.Exit(1) from error


def _purge_bucket(
    bucket: Bucket, theirs: Theirs, records: Records, recorded: Recorded, noting: _Noting,
    boss: int | None, *, emptied: bool,
) -> None:
    """Take back what the bucket holds of other guilds, `theirs` being what it was read to hold,
    and bring the records down to what is left there. No record stops it. What a record names and
    the bucket did not hold stays in it, as it may be in another. The purge stays noted here until
    every version has been through it: one that cannot be read keeps the note."""
    noting.start()
    said = {str(error) for error in recorded.unreadable}
    lacking = {each.schema_version: each for each in theirs.lacking(recorded.manifests)}

    def take_back(left: Manifest) -> None:
        if (elsewhere := lacking.get(left.schema_version)) is not None:
            left = left.model_copy(update={
                "reports": (*left.reports, *elsewhere.reports),
                "board": left.board or elsewhere.board,
            })
        _record_taken_back(records.take_back, left, said)

    taken = Withdrawn(theirs.kills(boss), theirs.board)
    unreadable: UnreadableManifest | None = None
    try:
        taken = withdraw(bucket, boss, taken_back=take_back)
    except UnreadableManifest as error:
        unreadable = error
    except StoreError as error:
        _refuse_unfinished(error, _of_theirs(theirs, boss), emptied=emptied)
    else:
        noting.end()

    place = "the bucket" if unreadable is None else EVERY_READABLE_VERSION
    named = _counted(taken.kills, taken.board, boss)
    if named:
        mirrors = (
            "an officer's mirror drops them the next time `wowperf lab query` or a page of the lab "
            "reads the shared base"
        )
        typer.echo(f"{named} taken back from {place}; {mirrors}")
    if theirs.unnamed:
        typer.echo(f"{REMOVED_FROM_BUCKET} {place}")
    if unreadable is None and not (named or theirs.unnamed):
        typer.echo(f"The bucket holds nothing of other guilds{_at(boss)}")
    if unreadable is None:
        fetched = (
            "What was fetched before now is" if boss is None
            else f"The kills at boss {boss} fetched before now are"
        )
        typer.echo(f"{fetched} not sent again, whoever exports")
    else:
        here = "this machine's part is done, and " if emptied else ""
        typer.echo(
            f"The rest is done: {here}the kills of other guilds{_at(boss)} are out of {place}.",
            err=True,
        )
        typer.echo(str(unreadable), err=True)
        raise typer.Exit(1) from unreadable


class _KeysHeld(NamedTuple):
    """Where the keys are kept, who they are kept for, and the samples they are in."""

    people_file: Path
    samples_file: Path
    database: Path
    files: RawFiles
    people: tuple[Person, ...]
    samples: tuple[Sample, ...]


def _keys_held(data_dir: Path) -> _KeysHeld:
    people_file, samples_file = data_dir / KEYS_PEOPLE, data_dir / KEYS_SAMPLES
    return _KeysHeld(
        people_file, samples_file, data_dir / KEYS_DATABASE,
        key_files(data_dir / KEYS_RAW), read_people(people_file),
        read_samples(samples_file),
    )


def _ranked_keys(
    client: Client, ref: CharacterRef, zone_id: int
) -> tuple[Zone, tuple[RankedRun, ...]]:
    """A Mythic+ zone, and every key the character is ranked for in its dungeons."""
    zone = build_zone(client.execute(ZONE_QUERY, {"zoneId": zone_id}))
    require_mythic_plus(zone)
    query = character_runs_query([one.encounter_id for one in zone.dungeons])
    asked = {"name": ref.name, "serverSlug": ref.realm, "serverRegion": ref.region}
    return zone, build_ranked_runs(client.execute(query, asked), zone.dungeons)


def _echo_loaded(
    summary: KeysLoaded, unfetched: Collection[tuple[KeyId, str]] = ()
) -> None:
    """Say how many keys the base read, and name each it left out, kept as it was or read without
    a stream. One of `unfetched`, which this run failed to fetch, is named with that instead of
    with the rows it keeps."""
    typer.echo(f"{quantity(len(summary.loaded), 'key', 'keys')} loaded")
    for key, why in summary.left_out:
        typer.secho(f"{key} was left out of the base: {why}", err=True, fg="yellow")
    named = {key for key, _ in unfetched}
    for key, why in summary.outdated:
        if key not in named:
            typer.secho(
                f"{key} was not loaded again, and the base keeps what it held of it: {why}",
                err=True, fg="yellow",
            )
    for key, streams in summary.lacking:
        typer.secho(
            f"{key} was loaded without {', '.join(streams)}: {COMPLETED_BY}", err=True, fg="yellow"
        )
    for key, why in summary.unmeasured:
        typer.secho(
            f"{key} is in the base but could not be compared. Until it can be, its measures, or "
            f"its part in those of the keys it is compared with, are missing: {why}",
            err=True, fg="yellow",
        )


def _echo_left(
    left: int, max_points: float | None, further: bool, run_spent: float,
    first: float = FIRST_KEY_CEILING,
) -> None:
    """Say what a ceiling left out, or a board that could not be read where there is none, and
    whether the same command would get any further. Where it would not, name about what ceiling
    would: what this run spent, and room for one key."""
    if not left:
        return
    keys = quantity(left, "key", "keys")
    under = "" if max_points is None else f", under --max-points {max_points:g}"
    typer.secho(
        f"{keys} left for another run{under}: the same command goes on from here"
        if further or max_points is None else
        f"{keys} left: no key fits under --max-points {max_points:g} after what the run spends "
        "first; about "
        f"{math.ceil(max(first, run_spent + KEY_POINTS + IN_HAND))} would fetch one",
        err=True, fg="yellow",
    )


def _echo_spent(client: WclClient) -> None:
    """Read the quota and say what the run spent. What was fetched is loaded by now, so a read
    that fails is said and stops nothing."""
    try:
        typer.echo(_quota_sentence(client.rate_limit(), client.costs), err=True)
    except (WclError, httpx.HTTPError) as error:
        typer.echo(f"Rate limit: the closing quota read failed: {error}", err=True)
    _echo_cost_breakdown(client.costs)


@keys_app.command("add")
def keys_add(
    ctx: typer.Context,
    url: str = typer.Argument(..., help="Warcraft Logs character page URL"),
    zone: int | None = typer.Option(None, help="Zone id; defaults to the URL's ?zone="),
    guest: bool = typer.Option(
        False, "--guest", help="Somebody else's character, whose keys `keys purge` can remove"
    ),
    level: list[int] = typer.Option(
        [], "--level", help="Keep the ranked keys of this level. Repeatable; without it, the "
        "highest level of each dungeon and the one below"
    ),
    ask: bool = typer.Option(
        False, "--ask", help="Keep nothing: say which keys would be, and about what they cost"
    ),
    max_points: float | None = typer.Option(
        None, "--max-points", help="Points this run may spend at most, whatever the hour: "
        f"{IN_HAND:g} are kept in hand, a new key takes about {KEY_POINTS:.0f}, and about "
        f"{FIRST_KEY_CEILING:.0f} fetch a first one"
    ),
    reserve: float = typer.Option(
        DEFAULT_RESERVE,
        help="Share of the hourly point budget left unspent, so other commands can still "
        "run; at least 0 and below 1",
    ),
    data_dir: Path = typer.Option(DEFAULT_KEYS_DIR, help="Where the keys and the base live"),
) -> None:
    """Keep a character's ranked Mythic+ keys that have a public log, and load them in the base.

    A key already here is asked only for what it lacks; its report's fight list is asked for
    again while the report can still grow. One fetched before its log ended is fetched whole
    again. A command that was stopped goes on where it was when it is run again.
    """
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    _check_reserve(reserve)
    _check_max_points(max_points)
    kind: Kind = "guest" if guest else "mine"
    say = functools.partial(typer.echo, err=True)
    try:
        ref = parse_character_url(url)
        zone_id = zone if zone is not None else ref.zone_id
        if zone_id is None:
            raise ValueError(NO_ZONE_MESSAGE)
        if not ask:
            ctx.with_resource(alone(data_dir, make=True))
        kept = _keys_held(data_dir)
        person = next((one for one in kept.people if one.is_at(ref)), None)
        if person is not None and person.kind != kind:
            raise ValueError(
                f"{person.name} is kept as {person.kind} in {kept.people_file}: run it "
                f"{'with' if person.kind == 'guest' else 'without'} --guest"
            )
        # Opened for its refusals alone: a base of another schema, or a damaged one, would
        # refuse the load once the keys are paid for.
        if kept.database.exists():
            open_keys(kept.database).close()
        client = build_client()
        client.rate_limit()  # opens the ledger that _quota_sentence sums
        found_zone, ranked = _ranked_keys(client, ref, zone_id)
        chosen = choose_keys(ranked, level)
        if not chosen.keys:
            raise ValueError(
                f"No ranked key of {ref.name} in {found_zone.name} to keep: "
                f"{len(ranked)} ranked, {chosen.without_log} of those asked for with no public log"
            )
        names = {one.encounter_id: one.name for one in found_zone.dungeons}
        absent = [one for one in chosen.keys if not is_fetched(kept.files, one.key)]
        for one in chosen.keys:
            here = "to fetch" if one in absent else "here"
            typer.echo(f"{names[one.encounter_id]} +{one.keystone_level}  {one.key}  {here}")
        if chosen.without_log:
            typer.echo(f"{chosen.without_log} more have no public log")
        if ask:
            typer.echo(
                f"{quantity(len(absent), 'key', 'keys')} to fetch, about "
                f"{len(absent) * KEY_POINTS:.0f} points"
            )
            _echo_spent(client)
            return

        # Written before anything is fetched, so that no key is ever here for nobody.
        person = person or Person(
            ref.region, ref.realm, ref.name, kind, datetime.now().date(), {}
        )
        for one in chosen.keys:
            person = with_key(person, zone_id, one.key)
        people = keep(kept.people, person)
        write_people(kept.people_file, people)
        capped = client if max_points is None else Capped(client, max_points)
        answers: list[None] = []
        fetched = fetch_keys(
            capped, kept.files, [one.key for one in chosen.keys], reserve=reserve, say=say,
            answered=lambda: answers.append(None),
            unhealed=only_references(people, kept.samples),
        )
        loading = keys_to_load(
            kept.database, kept.files, people, kept.samples, fetched.here, fetched.left
        )
        summary = load_keys(
            kept.database, kept.files, people, kept.samples, loading, say=say
        )
    except (ValueError, WclError, httpx.HTTPError, OSError, StoreError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    _echo_loaded(summary, fetched.failed)
    for key, why in fetched.failed:
        # An answer that breaks its reader does so at the load too, and is said once.
        if (key, why) not in summary.left_out:
            typer.secho(f"{key} was not fetched whole: {why}", err=True, fg="yellow")
    _echo_left(len(fetched.left), max_points, bool(answers), spent(client))
    _echo_spent(client)
    if not summary.loaded:
        raise typer.Exit(1)


def _describe(sample: Sample) -> str:
    """One sample in a line: where it was drawn, how many players it holds, and why no more."""
    side = "at their level" if sample.kind == "level" else "the best"
    held, scores = len(sample.references), [one.score for one in sample.references]
    of = f"{held} of {quantity(sample.wanted, 'player', 'players')}"
    ranged = f", scores {min(scores):.1f} to {max(scores):.1f}" if scores else ""
    unread = f", {sample.unreadable} passed over, unreadable" if sample.unreadable else ""
    why = f": {sample.missing}" if sample.missing else ""
    return f"{sample.dungeon} +{sample.keystone_level}, {side}: {of}{ranged}{unread}{why}"


def _echo_drawn(done: Draw, gone: Leaving) -> None:
    """Say each sample drawn, and what goes with those of another key level they replace."""
    for one in done.drawn:
        typer.echo(_describe(one.sample))
    if gone.samples_gone:
        them = "it" if gone.samples_gone == 1 else "them"
        typer.echo(
            f"{quantity(gone.samples_gone, 'sample was', 'samples were')} drawn at another key "
            f"level: {quantity(len(gone.keys), 'key goes', 'keys go')} with {them}"
        )


def _echo_failed(fetched: Fetching, summary: KeysLoaded) -> None:
    """Name each key whose player was left, each not fetched whole, and a board that failed."""
    for key, why in fetched.refused:
        typer.secho(
            f"{key} could not be read, and its player was left: {why}", err=True, fg="yellow"
        )
    for key, why in fetched.unfetched:
        # An answer that breaks its reader does so at the load too, and is said once.
        if (key, why) not in summary.left_out:
            typer.secho(f"{key} was not fetched whole: {why}", err=True, fg="yellow")
    if fetched.stopped is not None and not isinstance(fetched.stopped, CeilingReached):
        typer.secho(f"A board could not be read: {fetched.stopped}", err=True, fg="yellow")


def _echo_price(done: Draw, files: RawFiles) -> None:
    """Say how many keys of these samples are not here, and about what they and the boards cost."""
    absent = {key for one in done.drawn for key in one.sample.held if not is_fetched(files, key)}
    boards = sum(one.read for one in done.drawn)
    again = (
        f", and about {boards * BOARD_POINTS:.0f} for the boards, which the draw reads again"
        if boards else ""
    )
    typer.echo(
        f"{quantity(len(absent), 'key', 'keys')} to fetch, about "
        f"{len(absent) * REFERENCE_POINTS:.0f} points{again}"
    )


def _echo_undrawn(undrawn: int, max_points: float | None, run_spent: float) -> None:
    """Say how many samples a ceiling left without their board, and about which one reads them:
    what this run spent, and room for those boards."""
    if undrawn and max_points is not None:
        typer.secho(
            f"{quantity(undrawn, 'sample', 'samples')} left to draw, under --max-points "
            f"{max_points:g}: about {math.ceil(run_spent + undrawn * BOARD_POINTS + IN_HAND)} "
            "would read their boards",
            err=True, fg="yellow",
        )


def _echo_standing(
    done: Draw, fetched: Fetching, files: RawFiles, loaded: Collection[KeyId]
) -> None:
    """Say how many of the samples have every player they want, how many of their keys are here,
    whole or in the base from an earlier run (`loaded`), and which samples came up short."""
    samples = [one.sample for one in done.drawn]
    if not samples and not done.undrawn:
        return
    held = {key for one in samples for key in one.held}
    lacking = fetched.left | {key for key, _ in fetched.unfetched}
    here = sum(key in loaded or is_fetched(files, key) and key not in lacking for key in held)
    short = [one for one in samples if len(one.references) < one.wanted]
    typer.echo(
        f"{len(samples) - len(short)} of {len(samples) + len(done.undrawn)} samples have all "
        f"their players; {here} of their {len(held)} keys are here"
    )
    for one in short:
        typer.echo(f"  short: {_describe(one)}")


def _echo_rest(
    done: Draw, fetched: Fetching, max_points: float | None, run_spent: float, answered: bool
) -> int:
    """Say what is left for another run, samples to draw and keys to fetch, and give how many of
    the first a ceiling left. `answered` says that a key got an answer in this run."""
    capped = isinstance(fetched.stopped, CeilingReached)
    halted = fetched.stopped is not None and not capped
    # Under a ceiling met while players were replaced, the samples still short of some without
    # their board read wait for it too.
    waiting = sum(one.short and not one.read for one in done.drawn) if capped else 0
    undrawn = len(done.undrawn) + waiting
    _echo_undrawn(undrawn, max_points, run_spent)
    # A board read for a sample now whole is paid for once: the next run has that much more to
    # spend. One that came up short is read again at every run.
    paid = any(one.read and not one.short for one in done.drawn)
    # A run with more room reads the boards left, then a report's lists, before it fetches a key.
    before = undrawn * BOARD_POINTS + LIST_POINTS if undrawn else 0.0
    _echo_left(
        len(fetched.left), max_points, answered or halted or paid, run_spent + before, first=0.0
    )
    return undrawn


@keys_app.command("references")
def keys_references(
    ctx: typer.Context,
    url: str = typer.Argument(
        ..., help="Warcraft Logs page URL of a character whose keys are kept"
    ),
    zone: int | None = typer.Option(None, help="Zone id; defaults to the URL's ?zone="),
    spec: str | None = typer.Option(
        None, help="The specialisation compared; defaults to the one most of their keys are in"
    ),
    count: int = typer.Option(
        10, "--count", min=1, max=20, help="Players a sample, two samples a dungeon"
    ),
    ask: bool = typer.Option(
        False, "--ask", help="Keep nothing: say what would be drawn, and about what it costs"
    ),
    max_points: float | None = typer.Option(
        None, "--max-points", help="Points this run may spend at most, whatever the hour: "
        f"{IN_HAND:g} are kept in hand, and a new key takes about {REFERENCE_POINTS:.0f}"
    ),
    reserve: float = typer.Option(
        DEFAULT_RESERVE,
        help="Share of the hourly point budget left unspent, so other commands can still "
        "run; at least 0 and below 1",
    ),
    data_dir: Path = typer.Option(DEFAULT_KEYS_DIR, help="Where the keys and the base live"),
) -> None:
    """Draw and keep the two samples a character is compared with, in each dungeon: the players
    nearest their score in their region, and the best of the world, at the level of their best key.

    A sample stays as it was drawn until that level changes, and one of another season until it is
    purged. A command that was stopped, by a ceiling or by an error, keeps what it drew and goes
    on from there when it is run again. `keys purge --references` removes them.
    """
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    _check_reserve(reserve)
    _check_max_points(max_points)
    say = functools.partial(typer.echo, err=True)
    try:
        ref = parse_character_url(url)
        zone_id = zone if zone is not None else ref.zone_id
        if zone_id is None:
            raise ValueError(NO_ZONE_MESSAGE)
        if not ask:
            ctx.with_resource(alone(data_dir))
        kept = _keys_held(data_dir)
        person = next((one for one in kept.people if one.is_at(ref)), None)
        if person is None or not person.keys.get(zone_id):
            raise ValueError(
                f"No key of {ref.name} is kept for zone {zone_id}: `wowperf keys add` keeps them, "
                "and the samples are drawn from the best one of each dungeon"
            )
        classes = classes_played(kept.database, person)
        client = build_client()
        client.rate_limit()  # opens the ledger that _quota_sentence sums
        capped = client if max_points is None else Capped(client, max_points)
        found_zone, ranked = _ranked_keys(capped, ref, zone_id)
        holds = frozenset(person.keys[zone_id])
        mine = [one for one in ranked if (one.report_code, one.fight_id) in holds]
        played = compared_spec(ranked, mine, spec)
        if played not in classes:
            raise ValueError(
                f"The base does not say which class {ref.name} plays {played} with: "
                "`wowperf keys load` fills it again"
            )
        best, best_logged = starts(ranked, played, holds)
        for line in notices(found_zone, mine, played, best, best_logged):
            say(line)
        waiting = after_the_reserve(
            capped.execute, lambda: wait_for_reserve(capped, reserve, time.sleep, say),
            lambda: None,
        )
        today = datetime.now().date()
        done = draw(
            drawings(
                capped.execute if ask else waiting, person, found_zone, classes[played], played,
                best, ranked, kept.samples, count,
            ),
            today,
        )
        replaced = done.replaced(kept.samples)
        gone = dropping(kept.people, kept.samples, person, replaced)
        _echo_drawn(done, gone)
        for line in descents(replaced, mine, best):
            say(line)
        for other in sorted({
            one.zone_id for one in kept.samples if one.is_for(person) and one.zone_id != zone_id
        }):
            say(
                f"Samples of zone {other} are here too: `wowperf keys purge --references "
                f"--character {url} --zone {other} --yes` removes them"
            )
        if ask and done.error is None:
            _echo_price(done, kept.files)
            _echo_undrawn(len(done.undrawn), max_points, spent(client))
            _echo_spent(client)
            return
        if gone.samples_gone and not ask:
            remove(kept.people_file, kept.samples_file, kept.database, kept.files, gone)
        if done.error is not None:
            if not ask:
                write_samples(kept.samples_file, done.over(gone.samples))
            say(str(done.error))
            _echo_spent(client)
            raise typer.Exit(1)

        answers: list[None] = []
        loaded = keys_in_base(kept.database)
        fetched = fetch_samples(
            capped, kept.files, kept.people, gone.samples, done.drawn,
            functools.partial(write_samples, kept.samples_file), loaded,
            today=today, reserve=reserve, say=say, answered=lambda: answers.append(None),
        )
        loading = keys_to_load(
            kept.database, kept.files, kept.people, fetched.samples, (), fetched.left
        )
        summary = load_keys(
            kept.database, kept.files, kept.people, fetched.samples, loading, say=say
        )
    except (ValueError, WclError, httpx.HTTPError, OSError, StoreError, CeilingReached) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    _echo_loaded(summary, fetched.unfetched)
    _echo_failed(fetched, summary)
    _echo_standing(done, fetched, kept.files, loaded)
    undrawn = _echo_rest(done, fetched, max_points, spent(client), bool(answers))
    _echo_spent(client)
    if not summary.loaded and (fetched.left or undrawn or fetched.unfetched or fetched.refused):
        raise typer.Exit(1)


@keys_app.command("load")
def keys_load(
    ctx: typer.Context,
    data_dir: Path = typer.Option(DEFAULT_KEYS_DIR, help="Where the keys and the base live"),
) -> None:
    """Rebuild the base from the raw answers and the files of people and of samples. Offline."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    try:
        ctx.with_resource(alone(data_dir))
        kept = _keys_held(data_dir)
        if not keys_in(kept.files):
            raise ValueError(
                f"No key is kept under {data_dir}: `wowperf keys add <character-url>` keeps some"
            )
        summary = load_keys(
            kept.database, kept.files, kept.people, kept.samples,
            say=functools.partial(typer.echo, err=True),
        )
    except (ValueError, OSError, StoreError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error
    _echo_loaded(summary)
    if not summary.loaded:
        raise typer.Exit(1)


@keys_app.command("query")
def keys_query(
    sql: str | None = typer.Argument(None, help="One statement, a SELECT or a WITH that reads"),
    file: Path | None = typer.Option(None, "--file", help="Read the statement from this file"),
    schema: bool = typer.Option(
        False, "--schema", help="Print every table and view with its columns"
    ),
    out: Path | None = typer.Option(
        None, "--out", help="Write the whole answer to this file: .csv, .json or .parquet"
    ),
    limit: int = typer.Option(200, "--limit", min=1, help="How many rows to print"),
    data_dir: Path = typer.Option(DEFAULT_KEYS_DIR, help="Where the keys and the base live"),
) -> None:
    """Ask the base of keys one question, read-only, and print the answer as CSV. A figure read
    this way is exploratory: no test holds it. Offline.
    """
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    _check_question(sql, file, schema, out)
    try:
        sql = _statement(sql, file, out, "keys query")
        con = open_keys(data_dir / KEYS_DATABASE)
        try:
            if sql is None:
                _echo_relations(key_relations(con))
            elif out is None:
                _echo_answer(read_answer(con, sql, limit), limit)
            else:
                _echo_written(write_answer(con, sql, out), out)
        finally:
            con.close()
    except (ValueError, OSError, StoreError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


def _keys_page_path(out: Path, ref: CharacterRef) -> Path:
    """Where the page of a character's keys goes under `out`, however the address writes the
    capitals of their name."""
    return out / f"{file_stem(ref)}.html"


def _note_in_words(opening: NoteOpening) -> str:
    """A note's status, and how many of its points stand at each outcome."""
    if opening.is_draft:
        return "a draft: its points are not judged"
    found = Counter(
        "without a measure" if one.followed is None
        else one.followed.outcome.value.replace("_", " ")
        for one in opening.points
    )
    counted = ", ".join(f"{count} {why}" for why, count in found.items())
    return f"validated: {counted or 'no point'}"


@keys_app.command("page")
def keys_page(
    url: str = typer.Argument(
        ..., help="Warcraft Logs page URL of a character whose keys are kept"
    ),
    zone: int | None = typer.Option(
        None, help="Zone id; defaults to the URL's ?zone=, or to that of their latest key"
    ),
    spec: str | None = typer.Option(
        None, help="The specialisation compared; defaults to the one most of their keys are in"
    ),
    data_dir: Path = typer.Option(DEFAULT_KEYS_DIR, help="Where the keys and the base live"),
    out: Path = typer.Option(
        DEFAULT_KEYS_OUT, help="Where to write the page: one file a character, replaced whatever "
        "the season or the specialisation"
    ),
) -> None:
    """Write one character's page, in French: each of their keys beside their two samples, for
    every measure of the comparison, in the order they were played. It opens on their latest note,
    under `notes/`, and judges each of its points once. Names no other player. Offline."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    try:
        ref = parse_character_url(url)
        rows = page_rows_of(
            data_dir / KEYS_DATABASE, ref, zone if zone is not None else ref.zone_id, spec
        )
        page = build_keys_page(rows)
        folder = notes_folder(data_dir, ref)
        named = latest_note(folder, rows.zone_id, rows.spec)
        opening = None
        if named is not None:
            note = parse_keys_note(str(named.path), _text_of_note(named.path))
            opening = opening_of(str(named.path), page, note, named.day)
        path = _keys_page_path(out, ref)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_keys_page(page, opening), encoding="utf-8", newline="\n")
    except (ValueError, OSError, StoreError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error
    for kind in KINDS:
        read = page.standings(kind)
        others = "".join(
            f", {read[why]} {why.value.replace('_', ' ')}"
            for why in Standing if why is not Standing.COMPARED and read[why]
        )
        typer.echo(
            f"{read[Standing.COMPARED]} of {quantity(len(page.keys), 'key', 'keys')} read beside "
            f"the sample `{kind}`{others}"
        )
    if named is None or opening is None:
        would_be = folder / f"{rows.zone_id}-{rows.spec.casefold()}-<day>.toml"
        typer.echo(f"Opens on no note: one would be {would_be}")
    else:
        typer.echo(f"Opens on {named.path}, {_note_in_words(opening)}")
    typer.echo(f"Wrote {path}")


@keys_app.command("purge")
def keys_purge(
    ctx: typer.Context,
    character: str | None = typer.Option(
        None, "--character", help="The guest to remove, by their Warcraft Logs page URL; with "
        "--references, whose samples to remove, of the zone the address names if it names one"
    ),
    references: bool = typer.Option(
        False, "--references", help="Remove the players drawn for comparison, and no character"
    ),
    zone: int | None = typer.Option(
        None, "--zone", help="With --references, only the samples of this zone, whatever zone "
        "the address names"
    ),
    yes: bool = typer.Option(
        False, "--yes", help="Remove them, for good; without it, only say what would go"
    ),
    data_dir: Path = typer.Option(DEFAULT_KEYS_DIR, help="Where the keys and the base live"),
) -> None:
    """Remove a guest, their name, their keys, their samples and the notes on them, or the samples
    alone. A key somebody else needs stays, and so does a page already written. Offline."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    if character is None and not references:
        raise typer.BadParameter("give --character, --references or both")
    if zone is not None and not references:
        raise typer.BadParameter("--zone goes with --references")
    try:
        if yes:
            ctx.with_resource(alone(data_dir))
        kept = _keys_held(data_dir)
        ref = None if character is None else parse_character_url(character)
        if references:
            if zone is None and ref is not None:
                zone = ref.zone_id
            gone = references_leaving(kept.people, kept.samples, ref, zone)
        elif ref is not None:
            gone = leaving(kept.people, kept.samples, ref)
        held = on_disk(kept.files, gone.keys)
        notes = None if ref is None or references else notes_folder(data_dir, ref)
        noted = 0 if notes is None else len(list(notes.glob("*.toml")))
        if yes:
            remove(kept.people_file, kept.samples_file, kept.database, kept.files, gone, notes)
    except (ValueError, OSError, StoreError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error
    keys = quantity(len(gone.keys), "key", "keys")
    shared = f"{len(gone.shared)} kept for another reason too"
    partly = held != len(gone.keys)
    samples = quantity(gone.samples_gone, "sample", "samples")
    about = quantity(noted, "note", "notes")
    # A page names no player of a sample: only a guest's removal leaves one that is about them.
    page = None if ref is None or references else (
        f"No page is removed: one that `wowperf keys page` wrote of {gone.who} stays until you "
        f"delete it, at {_keys_page_path(DEFAULT_KEYS_OUT, ref)} unless --out named another folder"
    )
    if yes:
        on_it = f", {held} of them on disk" if partly else ""
        too = f"; {samples} removed" if gone.samples_gone else ""
        too += f"; {about} removed" if noted else ""
        typer.echo(f"{gone.who}: {keys} removed{on_it}, {shared}{too}")
        if notes is not None and notes.exists():
            typer.echo(f"{notes} is not empty and stays: what it holds beside the notes is yours")
        if page is not None:
            typer.echo(page)
        return
    too = f"; {samples} to remove" if gone.samples_gone else ""
    too += f"; {about} to remove" if noted else ""
    typer.echo(f"{gone.who}: {keys} to remove, {shared}{too}")
    if partly:
        typer.echo(
            f"{held} of those {len(gone.keys)} {'is' if held == 1 else 'are'} on disk: the rest "
            "were never fetched"
        )
    if page is not None:
        typer.echo(page)
    typer.echo("Nothing was removed: --yes removes them, for good.")


if __name__ == "__main__":
    app()

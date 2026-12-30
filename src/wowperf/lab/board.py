# ABOUTME: Reads a boss's kill board, one item-level bracket at a time, for the kills nearest ours.
# ABOUTME: Keeps every page it reads in the raw store, and names the facts each stored page gives.

import math
from collections.abc import Callable, Iterable, Iterator, Sequence
from datetime import datetime
from typing import Any, NamedTuple

from wowperf.adapters.wcl.encounter_rankings import raid_size
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.pagination import Execute
from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY, KILL_BOARD_QUERY
from wowperf.adapters.wcl.rankings import rankings_block, report_of
from wowperf.lab.comparable import TIE_DIGITS, OurPoint, distance, nearest, oldest_per_guild
from wowperf.lab.raw_store import RawStore
from wowperf.storage.files import RawEntry
from wowperf.urls import REPORT_CODE

MAX_PAGE = 20
"""The last page a board answers. Measured 2026-12-21: page 21 answers an error inside the
rankings JSON (design `2026-12-21-lab-references-design.md` section 3.1)."""

ITEM_LEVEL_BRACKETS = "Item Level"
"""The type a raid zone's brackets carry, measured 2026-12-21 on zone 53 (design section 3.2)."""


class Zone(NamedTuple):
    """A boss's zone as the board reads it: its item-level brackets, each `bucket` wide from
    `low`, and its default partition, the patch every draw reads."""

    low: float
    high: float
    bucket: float
    partition: int
    patch: str

    @property
    def last(self) -> int:
        """The zone's last bracket, the one reaching `high`."""
        return max(1, math.ceil((self.high - self.low) / self.bucket))

    def bracket_of(self, item_level: float) -> int:
        """The bracket holding this item level, clamped to the zone's first and last."""
        bracket = math.floor((item_level - self.low) / self.bucket) + 1
        return min(max(bracket, 1), self.last)

    def floor_of(self, bracket: int) -> float:
        """The lowest item level a bracket holds; the one above it starts where it ends."""
        return self.low + (bracket - 1) * self.bucket


def zone_of(payload: dict[str, Any]) -> Zone:
    """Read `ENCOUNTER_ZONE_QUERY`'s answer, refusing a zone whose board cannot be read by
    item level or whose patch is not one default partition."""
    encounter = (payload.get("worldData") or {}).get("encounter") or {}
    zone = encounter.get("zone")
    if not zone:
        raise WclError(f"Warcraft Logs gave boss {encounter.get('id')} no zone")
    brackets = zone.get("brackets")
    if not isinstance(brackets, dict) or brackets.get("type") != ITEM_LEVEL_BRACKETS:
        raise WclError(f"The zone's brackets are not item levels: {brackets!r}")
    bucket = float(_required(brackets, "bucket", "The zone's brackets"))
    if bucket <= 0:
        raise WclError(f"The zone's brackets have a bucket of {bucket}, so none can be read")
    defaults = [partition for partition in zone.get("partitions") or () if partition.get("default")]
    if len(defaults) != 1:
        raise WclError(f"The zone names {len(defaults)} default partitions, not one")
    return Zone(
        float(_required(brackets, "min", "The zone's brackets")),
        float(_required(brackets, "max", "The zone's brackets")),
        bucket,
        int(_required(defaults[0], "id", "The default partition")),
        str(_required(defaults[0], "name", "The default partition")),
    )


class BoardRow(NamedTuple):
    """One kill as a board row gives it. No guild, server or player name is read."""

    report_code: str
    fight_id: int
    guild_id: int
    kill_start_ms: int
    item_level: float
    duration_ms: int
    deaths: int
    size: int


class Page(NamedTuple):
    """One page's kills, how many of its rows named no report code or no guild, and whether
    the board holds more pages."""

    rows: tuple[BoardRow, ...]
    unusable: int
    more: bool


def _required(block: dict[str, Any], field: str, owner: str = "A kill board row") -> Any:
    value = block.get(field)
    if value is None:
        raise WclError(f"{owner} carried no `{field}`")
    return value


def read_page(payload: dict[str, Any]) -> Page:
    """Read one page of `KILL_BOARD_QUERY`. A row naming no report cannot be fetched, nor one
    whose code is not a report code's own alphabet, since the code names a directory of the raw
    store; and a row naming no guild cannot be kept as its guild's one kill. All three are
    counted and left out."""
    block = rankings_block(payload)
    rows: list[BoardRow] = []
    unusable = 0
    for row in block.get("rankings") or ():
        report = report_of(row)
        guild = row.get("guild") or {}
        if (
            report is None
            or not REPORT_CODE.fullmatch(str(report["code"]))
            or guild.get("id") is None
        ):
            unusable += 1
            continue
        rows.append(
            BoardRow(
                report_code=str(report["code"]),
                fight_id=int(_required(report, "fightID")),
                guild_id=int(guild["id"]),
                kill_start_ms=int(_required(row, "startTime")),
                item_level=float(_required(row, "bracketData")),
                duration_ms=int(_required(row, "duration")),
                deaths=int(row.get("deaths") or 0),
                size=raid_size(row),
            )
        )
    return Page(tuple(rows), unusable, bool(block.get("hasMorePages")))


class Draws(NamedTuple):
    """What every draw kept: its board pages and its zones, as `RawStore` lists each."""

    pages: list[RawEntry]
    zones: list[RawEntry]


def read_draws(store: RawStore) -> Draws:
    """Every draw kept, whichever boss it was made for. One file the lab cannot read, a page
    `read_page` refuses included, raises `DamagedRawFile` by its name: every load of another
    guild's report reads them all, so leaving out what that file spoils would leave out every
    reference kill."""
    return Draws(store.board_pages(read_page), store.board_zones())


class BracketRead(NamedTuple):
    """One bracket of the board as read: its pages as raw entries, and their kills."""

    bracket: int
    entries: tuple[RawEntry, ...]
    rows: tuple[BoardRow, ...]
    unusable: int


def read_bracket(
    source: Execute,
    encounter_id: int,
    difficulty: int,
    partition: int,
    bracket: int,
    now: Callable[[], datetime],
) -> BracketRead:
    """Read one bracket's `speed` board page after page while it holds more, never past
    `MAX_PAGE`."""
    entries: list[RawEntry] = []
    rows: list[BoardRow] = []
    unusable = 0
    for number in range(1, MAX_PAGE + 1):
        variables = {
            "encounterId": encounter_id,
            "difficulty": difficulty,
            "partition": partition,
            "bracket": bracket,
            "page": number,
        }
        payload = source(KILL_BOARD_QUERY, variables)
        page = read_page(payload)
        entries.append(
            RawEntry(KILL_BOARD_QUERY, variables, payload, now().isoformat(timespec="seconds"))
        )
        rows.extend(page.rows)
        unusable += page.unusable
        if not page.more:
            break
    return BracketRead(bracket, tuple(entries), tuple(rows), unusable)


def bracket_order(start: int, last: int) -> Iterator[int]:
    """Our bracket, then the brackets beside it, one below and one above in turn, until no
    bracket is left on either side."""
    yield start
    for step in range(1, last):
        for bracket in (start - step, start + step):
            if 1 <= bracket <= last:
                yield bracket


def _kill(row: BoardRow) -> tuple[str, int]:
    """The kill a row names, as rows are told apart: by report code and fight id."""
    return (row.report_code, row.fight_id)


class Sift(NamedTuple):
    """The candidates, ranked nearest first, and how many kills were set aside: as ours, at
    another raid size, or as a guild's kill other than its oldest."""

    candidates: tuple[BoardRow, ...]
    ours: int
    other_size: int
    second_kills: int


def sift(rows: Iterable[BoardRow], ours: frozenset[str], size: int, item_level: float) -> Sift:
    """Design section 4, in its order, over each kill once: where several rows name one kill,
    the first stands, so the caller gives the earliest fetched first (design
    `2026-12-21-lab-references-earlier-draws-design.md` section 3). A candidate is not a report
    of ours and has our raid size; of a guild's candidates, its oldest is kept; and they rank
    by distance to us."""
    first: dict[tuple[str, int], BoardRow] = {}
    for row in rows:
        first.setdefault(_kill(row), row)
    kills = list(first.values())
    theirs = [row for row in kills if row.report_code not in ours]
    sized = [row for row in theirs if row.size == size]
    kept = oldest_per_guild(sized)
    return Sift(
        tuple(nearest(kept, item_level)),
        len(kills) - len(theirs),
        len(theirs) - len(sized),
        len(sized) - len(kept),
    )


def enough(
    candidates: Sequence[BoardRow],
    item_level: float,
    zone: Zone,
    lowest: int,
    highest: int,
    count: int,
) -> bool:
    """Whether `count` candidates sit no farther from us than the nearest edge of any unread
    bracket, the brackets from `lowest` to `highest` having been read. No unread bracket can
    hold a nearer kill than these, so reading on would change nothing."""
    edges: list[float] = []
    if lowest > 1:
        edges.append(item_level - zone.floor_of(lowest))
    if highest < zone.last:
        edges.append(zone.floor_of(highest + 1) - item_level)
    if not edges:
        return True
    edge = round(min(edges), TIE_DIGITS)
    return sum(1 for row in candidates if distance(row, item_level) <= edge) >= count


def _lookahead(reads: Sequence[BracketRead], chosen: Sequence[BoardRow]) -> int | None:
    """The bracket just below the lowest one this draw read that holds a chosen kill: where
    that kill's guild may hold an older one, which the board shows only there (design
    `2026-12-21-lab-references-later-kills-design.md` section 4). A chosen kill is found by its
    report code and fight id, since the row an earlier draw kept of it stands over this draw's.
    None when no bracket this draw read holds a chosen kill, or when the lowest that does is
    the zone's first."""
    kept = {_kill(row) for row in chosen}
    holding = [read.bracket for read in reads if kept.intersection(map(_kill, read.rows))]
    if not holding or min(holding) == 1:
        return None
    return min(holding) - 1


def _next_bracket(
    reads: Sequence[BracketRead],
    candidates: Sequence[BoardRow],
    order: Iterator[int],
    item_level: float,
    zone: Zone,
    count: int,
) -> int | None:
    """The bracket to read next, or None when the draw is done. Once the `count` nearest are
    known, it is the lookahead bracket, unless that one is read or does not exist; until then,
    the next unread bracket of `bracket_order`."""
    done = {read.bracket for read in reads}
    if enough(candidates, item_level, zone, min(done), max(done), count):
        below = _lookahead(reads, candidates[:count])
        return None if below is None or below in done else below
    return next((bracket for bracket in order if bracket not in done), None)


class Earlier(NamedTuple):
    """What earlier draws kept of one boss's board at one difficulty and partition: how many
    stored pages, and every row on them, earliest-fetched page first, a kill as often as the
    pages name it."""

    pages: int
    rows: tuple[BoardRow, ...]


def read_earlier(
    pages: Iterable[RawEntry], encounter_id: int, difficulty: int, partition: int
) -> Earlier:
    """The rows of every stored page whose variables name this boss, difficulty and partition
    (design `2026-12-21-lab-references-earlier-draws-design.md` section 3), the pages in the
    order they were fetched, as `kill_facts` reads them. A page of another boss, difficulty or
    partition adds nothing, and a row naming no report code or no guild is left out, as
    `read_page` leaves it out of every draw."""
    wanted = (encounter_id, difficulty, partition)
    kept = sorted(
        (
            page
            for page in pages
            if (
                int(page.variables["encounterId"]),
                int(page.variables["difficulty"]),
                int(page.variables["partition"]),
            )
            == wanted
        ),
        key=lambda page: page.fetched_at,
    )
    return Earlier(len(kept), tuple(row for page in kept for row in read_page(page.payload).rows))


def boss_name(payload: dict[str, Any]) -> str:
    """The boss a page of `KILL_BOARD_QUERY` is about, as Warcraft Logs names it."""
    encounter = (payload.get("worldData") or {}).get("encounter") or {}
    return str(_required(encounter, "name", "The kill board's boss"))


class BoardDraw(NamedTuple):
    """One draw: the zone it read, the bracket it started from, each bracket read with its
    number of pages, in the order read, what the rows came to, the kills it chose, how many
    stored pages of earlier draws it read again, and their rows, and the boss's name."""

    zone: Zone
    start: int
    brackets: tuple[tuple[int, int], ...]
    sift: Sift
    unusable: int
    chosen: tuple[BoardRow, ...]
    earlier_pages: int
    earlier_rows: int
    boss: str


def draw_board(
    source: Execute,
    store: RawStore,
    point: OurPoint,
    ours: frozenset[str],
    count: int,
    now: Callable[[], datetime],
) -> BoardDraw:
    """Read the board around our item level until the `count` nearest candidates are known
    and the bracket below the lowest holding one of them is read, keeping the zone and every
    bracket read in the raw store, and choose them. The rows every earlier draw of the boss
    kept at the zone's partition are sifted with this draw's, so a kill the board no longer
    shows stays a candidate (design `2026-12-21-lab-references-earlier-draws-design.md`
    section 3)."""
    drawn_at = now()
    variables = {"encounterId": point.encounter_id}
    payload = source(ENCOUNTER_ZONE_QUERY, variables)
    fetched_at = drawn_at.isoformat(timespec="seconds")
    store.save_draw(
        point.encounter_id,
        point.difficulty,
        drawn_at,
        "EncounterZone",
        [RawEntry(ENCOUNTER_ZONE_QUERY, variables, payload, fetched_at)],
    )
    zone = zone_of(payload)
    # Read before this draw keeps any bracket, so that none of its own pages is among them.
    earlier = read_earlier(
        read_draws(store).pages, point.encounter_id, point.difficulty, zone.partition
    )
    start = zone.bracket_of(point.item_level)
    order = bracket_order(start, zone.last)
    reads: list[BracketRead] = []
    sifted = Sift((), 0, 0, 0)
    bracket: int | None = next(order)
    while bracket is not None:
        read = read_bracket(
            source, point.encounter_id, point.difficulty, zone.partition, bracket, now
        )
        store.save_draw(
            point.encounter_id, point.difficulty, drawn_at, f"bracket-{bracket}", read.entries
        )
        reads.append(read)
        sifted = sift(
            (*earlier.rows, *(row for read in reads for row in read.rows)),
            ours,
            point.size,
            point.item_level,
        )
        bracket = _next_bracket(reads, sifted.candidates, order, point.item_level, zone, count)
    return BoardDraw(
        zone,
        start,
        tuple((read.bracket, len(read.entries)) for read in reads),
        sifted,
        sum(read.unusable for read in reads),
        sifted.candidates[:count],
        earlier.pages,
        len(earlier.rows),
        boss_name(reads[0].entries[0].payload),
    )


class KillFacts(NamedTuple):
    """What the board said of one kill, as `reference_kills` keeps it."""

    report_code: str
    fight_id: int
    encounter_id: int
    difficulty: int
    partition: int
    bracket: int
    guild_id: int
    item_level: float
    duration_ms: int
    deaths: int
    kill_start_ms: int
    first_drawn_at: str


def kill_facts(pages: Iterable[RawEntry]) -> dict[tuple[str, int], KillFacts]:
    """Every kill the stored board pages name, by report code and fight id. A kill named by
    several draws takes the facts of the earliest page naming it, by fetch time (design
    section 5.3)."""
    facts: dict[tuple[str, int], KillFacts] = {}
    for entry in sorted(pages, key=lambda page: page.fetched_at):
        variables = entry.variables
        for row in read_page(entry.payload).rows:
            key = (row.report_code, row.fight_id)
            if key in facts:
                continue
            facts[key] = KillFacts(
                report_code=row.report_code,
                fight_id=row.fight_id,
                encounter_id=int(variables["encounterId"]),
                difficulty=int(variables["difficulty"]),
                partition=int(variables["partition"]),
                bracket=int(variables["bracket"]),
                guild_id=row.guild_id,
                item_level=row.item_level,
                duration_ms=row.duration_ms,
                deaths=row.deaths,
                kill_start_ms=row.kill_start_ms,
                first_drawn_at=entry.fetched_at,
            )
    return facts


class FirstKill(NamedTuple):
    """A guild's oldest kill on the stored board pages at one boss, difficulty, partition and
    raid size, as `guild_first_kills` keeps it. The guild is an id, never a name."""

    encounter_id: int
    difficulty: int
    partition: int
    size: int
    guild_id: int
    kill_start_ms: int


def first_kills(pages: Iterable[RawEntry]) -> list[FirstKill]:
    """Each guild's oldest kill on the stored board pages, whichever draw and bracket named it
    (design `2026-12-21-lab-references-later-kills-design.md` section 5). Kept by raid size,
    as the draw's sift keeps a guild's oldest at our size alone: a kill at another size never
    sets aside one at ours."""
    oldest: dict[tuple[int, int, int, int, int], int] = {}
    for entry in pages:
        variables = entry.variables
        for row in read_page(entry.payload).rows:
            key = (
                int(variables["encounterId"]),
                int(variables["difficulty"]),
                int(variables["partition"]),
                row.size,
                row.guild_id,
            )
            oldest[key] = min(oldest.get(key, row.kill_start_ms), row.kill_start_ms)
    return [FirstKill(*key, start) for key, start in sorted(oldest.items())]


def partition_names(zones: Iterable[RawEntry]) -> dict[tuple[int, int], str]:
    """Each partition's name by boss and partition id, as the stored zone files give it. Where
    two draws name one partition differently, the latest draw's name stands (design
    `2026-12-21-lab-references-later-kills-design.md` section 5). A partition given no id or
    no name is left out."""
    names: dict[tuple[int, int], str] = {}
    for entry in sorted(zones, key=lambda zone: zone.fetched_at):
        encounter_id = int(entry.variables["encounterId"])
        encounter = (entry.payload.get("worldData") or {}).get("encounter") or {}
        for partition in (encounter.get("zone") or {}).get("partitions") or ():
            if partition.get("id") is None or partition.get("name") is None:
                continue
            names[(encounter_id, int(partition["id"]))] = str(partition["name"])
    return names

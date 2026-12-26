# ABOUTME: The character report's view model: every judgement its four-tab page makes.
# ABOUTME: Reuses LedgerRow whole; run reports are linked by file name, never fetched.

from collections.abc import Iterator

from wowperf.domain.base import Frozen
from wowperf.domain.report.model import Badge, LedgerRow, Method, Opening


class CharacterHeader(Frozen):
    """The facts printed above the character page's tabs, already strings."""

    name: str
    realm_line: str
    zone: str
    spec: str
    read_line: str


class RunRow(Frozen):
    """One read run on the Runs tab, linked to its own report beside the page."""

    dungeon: str
    level: str
    outcome: str
    report_file: str


class GroupRow(Frozen):
    """One run's row in the group ledger: ours against the fast runs' median, per column.

    `time_note` is empty unless the run's completion time was withheld, where
    it carries the reason the tempo findings give, so the cell that says "not
    compared" says why.
    """

    label: str
    report_file: str
    time: str
    time_note: str = ""
    deaths: str
    downtime: str
    kick_share: str
    your_deaths: str


class RunCell(Frozen):
    """One run's cell in a row of a table: ours against that run's median, written out.

    `mark` is "below" or "above" where that run's own comparison gave the row
    that verdict, and empty otherwise: sitting under a median is not a mark.
    `dimmed` says the run did not count for the row. A run with no reading for
    the ability has a dash for its text, and is neither marked nor dimmed.
    """

    text: str
    mark: str = ""
    dimmed: bool = False


class RunsRow(Frozen):
    """One ability across the runs read, and the place of every finding about it.

    `finding_id` is the first finding the row carries, and the row's anchor;
    `also` are the others, each anchored inside the row. `id_note` states the
    ability's id where another row of the same table shares its name, and is
    empty otherwise. `cells` holds one cell per run, in the order of the page's
    runs. `same` says the side the row sits on and in how many of the runs that
    count, `marked` how many of them their own comparison marked on that side,
    and `gap` the median gap over the runs on that side.
    """

    finding_id: str
    also: tuple[str, ...] = ()
    ability_id: int
    name: str
    id_note: str = ""
    cells: tuple[RunCell, ...]
    same: str
    marked: str
    gap: str


class RunsTable(Frozen):
    """One family's rows, run by run: casts on bosses, casts on trash, buffs or debuffs.

    The caption says what a cell holds. Every figure of the table is a count of
    comparisons or a gap between two of their figures, so its badge is derived.
    """

    heading: str
    caption: str
    badge: Badge
    rows: tuple[RunsRow, ...]


class CharacterProvenance(Frozen):
    """`queries` names the operations that chose the runs; each run's own page
    states what was read for it. `withheld` carries the title of the finding that
    withholds the directions when too few runs loaded, and is empty otherwise."""

    read_line: str
    fetched_at: str
    warning: str
    queries: tuple[str, ...]
    withheld: tuple[str, ...] = ()
    methods: tuple[str, ...] = ()


class CharacterReport(Frozen):
    header: CharacterHeader
    # What the Summary opens on: three counts of the runs as tiles, and what the
    # character's note says where the command was given one.
    opening: Opening
    # One table per family that has a row, in the page's order. A finding a row
    # carries is drawn there and in none of the three lists of cards below.
    tables: tuple[RunsTable, ...] = ()
    # What the findings the tables carry all say of their method, once for each
    # kind some row carries, under that kind's name.
    table_methods: tuple[Method, ...] = ()
    # Whether some row carries a direction, and whether one carries a repeated
    # judgement: a kind with no card left is not a kind that found nothing.
    directions_tabled: bool = False
    repeats_tabled: bool = False
    direction_rows: tuple[LedgerRow, ...] = ()
    repeat_rows: tuple[LedgerRow, ...] = ()
    # Every finding neither list above claimed -- none today, the withheld
    # directions standing among the directions -- so a new family can never
    # vanish from the page.
    other_rows: tuple[LedgerRow, ...] = ()
    group_rows: tuple[GroupRow, ...] = ()
    group_counts: tuple[str, ...] = ()
    runs: tuple[RunRow, ...] = ()
    failed: tuple[str, ...] = ()
    left_out: tuple[str, ...] = ()
    provenance: CharacterProvenance


def all_character_ledger_rows(report: CharacterReport) -> Iterator[LedgerRow]:
    """Every finding row on the character page, in the order the page draws them.

    A finding a table's row carries has no row here: it is drawn in `tables`.
    """
    yield from report.direction_rows
    yield from report.repeat_rows
    yield from report.other_rows

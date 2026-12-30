# ABOUTME: The raid lab's raw store: every API response it fetched, one file per stream.
# ABOUTME: Replays those responses to the core's assembly, and fetches only what is not on disk.

import shutil
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.queries import (
    AURA_TABLE_QUERY,
    CASTS_QUERY,
    DAMAGE_DONE_PLACES_QUERY,
    DAMAGE_DONE_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DAMAGE_TAKEN_QUERY,
    ENEMY_DEBUFFS_QUERY,
    HEALING_QUERY,
    PLAYER_BUFFS_QUERY,
    PLAYER_DETAILS_QUERY,
)
from wowperf.storage.files import DamagedRawFile, RawEntry, RawFiles, Replay, operation

Side = Literal["ours", "others"]
SIDES: tuple[Side, ...] = ("ours", "others")

BOARDS: Literal["boards"] = "boards"
"""The directory, under `others/`, of every draw of a kill board. No report code is a word."""

DRAWN = "%Y%m%dT%H%M%S%fZ"
"""How the moment a draw began names its directory: names sort as the moments do."""

REMOVED = ".removed"
"""The directory, under `others/`, of what is being removed from it. No report code holds a dot."""

APART = "apart"
"""The empty file, in a kill's directory, that says a character's ranking named it and no draw of
a board chose it, so that no comparison reads it, a board page naming it or not."""

Kept = Side | Literal["boards"]
"""What a file was kept for: a report of ours, another guild's, or a draw of a kill board."""


COMPRESSED = frozenset(
    {
        operation(AURA_TABLE_QUERY),
        operation(CASTS_QUERY),
        operation(DAMAGE_DONE_QUERY),
        operation(DAMAGE_DONE_PLACES_QUERY),
        operation(DAMAGE_TAKEN_POSITIONS_QUERY),
        operation(DAMAGE_TAKEN_QUERY),
        operation(ENEMY_DEBUFFS_QUERY),
        operation(HEALING_QUERY),
        operation(PLAYER_BUFFS_QUERY),
        operation(PLAYER_DETAILS_QUERY),
    }
)
"""The streams kept under gzip. The damage-done stream, 36.8 MB as JSON and 1.9 MB
compressed for one 266 s pull (design `2026-12-20-lab-across-nights-design.md` section 13,
the owner's decision of 2026-12-20), and the same stream with the places, half as heavy again
(1.08 MB for 0.71 on one kill, measured 2026-12-29). The buffs on players and the debuffs on
enemies, 6.6 MB and 1.9 MB as JSON for one 282 s pull, 0.43 MB and 0.10 MB compressed
(measured 2026-12-25, the `lab-player-streams` plan, pull request #118). The hits taken,
with their places and without, the casts, the healing and the aura tables: 4.0 of the
4.8 GB of the owner's store as JSON, and 6 to 8 % of that compressed, 19 % for the aura
tables (measured 2026-12-28 on twelve files of each; design
`2026-12-19-raid-lab-design.md` section 6.1). The players' details, 189 KB for one pull
and 22 KB compressed (measured 2026-12-29 on one). Every other stream weighs little and stays
plain JSON, readable as it is.

The hits, the casts, the healing and the aura tables were kept as plain JSON before, so a store
may hold either file of one: both are read (`_kept_in`), and `lab compress` turns the plain ones
into the others."""


def file_name(operation: str) -> str:
    """The file one stream is written to: `<operation>.json`, or `.json.gz` when compressed."""
    return f"{operation}.json.gz" if operation in COMPRESSED else f"{operation}.json"


# `lab provision` files a report as ours, so it is the remedy on our side alone: named for
# another guild's file, it would file that guild's kill as one of ours.
REMEDIES: dict[Kept, str] = {
    "ours": "run `wowperf lab provision` for its report again: that fetches what the file held, "
    "or its whole pull.",
    "others": "run `wowperf lab references <encounter>`: a kill drawn again is fetched again, "
    "and spends quota.",
    BOARDS: "run `wowperf lab references <encounter>`: a new draw reads the board again, and "
    "spends quota.",
}


class RawStore:
    """`<root>/<side>/<report>/[<fight>/]<operation>.json`, one file per stream: the files of
    `storage/files.py` on each side, and under `others/` the draws of the kill boards.

    The streams `COMPRESSED` names are written under gzip. A night, a guild or a boss can be read
    or purged by its directory (design section 6.1).
    """

    def __init__(self, root: Path) -> None:
        self._root = root
        places: dict[Kept, Path] = {
            "ours": root / "ours", "others": root / "others", BOARDS: root / "others" / BOARDS
        }
        self._files = {
            kept: RawFiles(
                place, compressed=COMPRESSED.__contains__, remedy=REMEDIES[kept],
                spared=frozenset({APART}),
            )
            for kept, place in places.items()
        }

    @property
    def root(self) -> Path:
        return self._root

    def files(self, side: Side) -> RawFiles:
        """One side's files, for what replays or records them."""
        return self._files[side]

    def directory(self, side: Side, report_code: str, fight_id: int | None = None) -> Path:
        """Where one report is kept, or one of its pulls."""
        return self._files[side].directory(report_code, fight_id)

    def stream_path(self, side: Side, operation: str, variables: Mapping[str, Any]) -> Path:
        """The file that holds this request's stream, or that it would be written to."""
        return self._files[side].stream_path(operation, variables)

    def lookup(
        self, side: Side, query: str, variables: Mapping[str, Any]
    ) -> dict[str, Any] | None:
        """The stored answer to exactly this query and these variables, or None
        (`RawFiles.lookup`)."""
        return self._files[side].lookup(query, variables)

    def save(self, side: Side, entries: Sequence[RawEntry]) -> None:
        """Add responses to their streams (`RawFiles.save`)."""
        self._files[side].save(entries)

    def replace_pull(
        self, side: Side, report_code: str, fight_id: int, entries: Sequence[RawEntry]
    ) -> None:
        """Make these responses the pull's only ones (`RawFiles.replace_fight`). The mark that
        keeps a kill out of the comparisons stays."""
        self._files[side].replace_fight(report_code, fight_id, entries)

    def replace(self, side: Side, entry: RawEntry) -> None:
        """Make this response the stream's only one: for what must be read afresh each run."""
        self._files[side].replace(entry)

    def set_apart(self, report_code: str, fight_id: int, apart: bool) -> None:
        """Keep another guild's kill out of what our nights are read against, or let it in. A
        kill nothing was stored of has no directory, and nothing is written for it."""
        directory = self.directory("others", report_code, fight_id)
        if not apart:
            (directory / APART).unlink(missing_ok=True)
        elif directory.is_dir():
            (directory / APART).touch()

    def is_apart(self, side: Side, report_code: str, fight_id: int) -> bool:
        """Whether `set_apart` keeps this pull out of the comparisons: never one of ours."""
        return side == "others" and (self.directory(side, report_code, fight_id) / APART).exists()

    def window(
        self, side: Side, report_code: str, fight_id: int
    ) -> tuple[float, float] | None:
        """The start and the end over which a stored pull was fetched, or None where the store
        does not say."""
        return self._files[side].window(report_code, fight_id)

    def entries(
        self, side: Side, report_code: str, fight_id: int | None, operation: str
    ) -> list[RawEntry] | None:
        """Every stored response of one stream, in arrival order, or None with no file."""
        return self._files[side].entries(report_code, fight_id, operation)

    def draw_directory(self, encounter_id: int, difficulty: int, drawn_at: datetime) -> Path:
        """`others/boards/<encounter>-<difficulty>/<start>/`, one directory per draw of one
        boss's board, named by the UTC moment it began, to the microsecond, so that the draws
        of a boss sort in the order they were made."""
        stamp = drawn_at.astimezone(UTC).strftime(DRAWN)
        return self._root / "others" / BOARDS / f"{encounter_id}-{difficulty}" / stamp

    def draw_directories(self) -> tuple[tuple[int, Path], ...]:
        """Each directory `draw_directory` files a boss's draws in, with the boss's id."""
        found = []
        for directory in sorted((self._root / "others" / BOARDS).glob("*-*")):
            boss, _, _ = directory.name.partition("-")
            if directory.is_dir() and boss.isdigit():
                found.append((int(boss), directory))
        return tuple(found)

    def fetched_since(self, report_code: str, fight_id: int, moment: datetime) -> bool:
        """Whether every answer kept of another guild's pull was fetched after a moment. One with
        no answer here has no date, and was not."""
        directory = self.directory("others", report_code, fight_id)
        paths = [
            path for path in directory.glob("*") if path.name.endswith((".json", ".json.gz"))
        ] if directory.is_dir() else []
        found = False
        # The smallest first: an earlier answer is found without opening the streams.
        for path in sorted(paths, key=lambda each: each.stat().st_size):
            document = self._files["others"].document(path)
            for response in () if document is None else document["responses"]:
                if datetime.fromisoformat(response["fetched_at"]) <= moment:
                    return False
                found = True
        return found

    def drawn_since(self, encounter_id: int, moment: datetime) -> bool:
        """Whether every draw kept of a boss's kill boards began after a moment, and there is
        one."""
        draws = [
            draw.name for boss, directory in self.draw_directories() if boss == encounter_id
            for draw in directory.iterdir() if draw.is_dir()
        ]
        since = moment.astimezone(UTC).strftime(DRAWN)
        return bool(draws) and min(draws) > since

    def everything_of_theirs(self) -> tuple[Path, ...]:
        """All that is kept of other guilds, whatever its name: their reports, the board draws,
        and anything put there by hand."""
        others = self._root / "others"
        if not others.is_dir():
            return ()
        return tuple(sorted(path for path in others.iterdir() if path.name != REMOVED))

    def moved_aside(self) -> Path | None:
        """The directory of what a removal that was stopped had moved aside, None where none is."""
        aside = self._root / "others" / REMOVED
        return aside if aside.exists() else None

    def finish_removal(self) -> bool:
        """Delete what a removal that was stopped had moved aside, and say whether it had."""
        aside = self.moved_aside()
        if aside is None:
            return False
        shutil.rmtree(aside)
        return True

    def remove_of_theirs(self, paths: Sequence[Path]) -> None:
        """Remove these files and directories of `others/`, each of them whole or not at all.

        Each is moved aside before anything in it is deleted: one that cannot be moved, since
        another program has a file of it open, stays complete, so a second call still reads
        what it is.
        """
        self.finish_removal()
        aside = self._root / "others" / REMOVED
        if not paths:
            return
        aside.mkdir()
        try:
            for number, path in enumerate(paths):
                path.rename(aside / str(number))
        finally:
            shutil.rmtree(aside)

    def save_draw(
        self,
        encounter_id: int,
        difficulty: int,
        drawn_at: datetime,
        name: str,
        entries: Sequence[RawEntry],
    ) -> Path:
        """Keep one file of a draw, `<name>.json`: the zone it read, or one bracket's pages.

        Never replaced: a guild's row can change between two draws, and what each read is
        kept (design `2026-12-21-lab-references-design.md` section 5.1).
        """
        if not entries:
            raise ValueError(f"A draw file holds at least one response, and {name} has none")
        query = entries[0].query
        if any(entry.query != query for entry in entries):
            raise ValueError(f"Two query texts were fetched for one draw file, {name}")
        path = self.draw_directory(encounter_id, difficulty, drawn_at) / f"{name}.json"
        if path.exists():
            raise FileExistsError(f"The draw file {path} exists, and a draw is never replaced")
        self._files[BOARDS].write(path, query, entries)
        return path

    def board_pages(self, read: Callable[[dict[str, Any]], object]) -> list[RawEntry]:
        """Every kill board page of every draw, boss by boss, each boss's draws in the order
        they were made. The zone each draw read is not a page.

        `read` is how the lab reads a page. One it refuses with a `WclError` is named by its
        file here, where the file is known, rather than wherever its rows are next read.
        """
        pages = self._draw_entries("bracket-*.json")
        for path, page in pages:
            try:
                read(page.payload)
            except WclError as error:
                problem = f"holds a kill board page the lab cannot read ({error})"
                raise DamagedRawFile(self._files[BOARDS].damage(path, problem)) from error
        return [page for _, page in pages]

    def board_zones(self) -> list[RawEntry]:
        """The zone every draw read, boss by boss, each boss's draws in the order they were
        made."""
        return [zone for _, zone in self._draw_entries("EncounterZone.json")]

    def _draw_entries(self, name: str) -> list[tuple[Path, RawEntry]]:
        """The responses of every draw file matching `name`, in path order, each with the
        file it is in."""
        entries: list[tuple[Path, RawEntry]] = []
        for path in sorted((self._root / "others" / BOARDS).glob(f"*/*/{name}")):
            entries.extend((path, each) for each in self._files[BOARDS].responses(path) or ())
        return entries

    def reports(self, side: Side) -> tuple[str, ...]:
        """The code of every report kept on this side, in order. The kill boards' draws, kept
        beside the other guilds' reports, are not one, nor is a directory no code can name."""
        return tuple(code for code in self._files[side].reports() if code != BOARDS)

    def fight_ids(self, side: Side, report_code: str) -> tuple[int, ...]:
        """The pulls of one report that have a directory, in fight order."""
        return self._files[side].fight_ids(report_code)


class ReplaySource(Replay):
    """One side of the raw store as a payload source, which never reaches the network."""

    def __init__(self, store: RawStore, side: Side) -> None:
        # `lab provision` files a report as ours, so it is the remedy on our side alone:
        # named for another guild's kill, it would file that kill as one of ours.
        super().__init__(store.files(side), _provision_it if side == "ours" else lambda _: "")


def _provision_it(variables: Mapping[str, Any]) -> str:
    return f"; `wowperf lab provision {variables['code']}` fetches it, and spends quota"

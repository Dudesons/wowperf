# ABOUTME: The raid lab's raw store: every API response it fetched, one file per stream.
# ABOUTME: Replays those responses to the core's assembly, and fetches only what is not on disk.

import gzip
import json
import shutil
import zlib
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, NamedTuple, cast

from wowperf.adapters.cache.disk import write_atomically
from wowperf.adapters.wcl.answers import missing_list
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.pagination import Execute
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
    RESURRECTS_QUERY,
    operation_name,
)
from wowperf.urls import REPORT_CODE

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


class NotInRawStore(LookupError):
    """A request the raw store holds no response for."""


class DamagedRawFile(ValueError):
    """A raw store file that cannot be read as the store writes them."""


class MalformedAnswer(DamagedRawFile):
    """A raw store file written whole around an answer the lab cannot read. It spoils the
    pulls that read it, and no other."""


class RawEntry(NamedTuple):
    """One request and its response, as the store keeps them."""

    query: str
    variables: dict[str, Any]
    payload: dict[str, Any]
    fetched_at: str


def canonical(variables: Mapping[str, Any]) -> str:
    """One spelling per set of variables, whatever order its keys came in."""
    return json.dumps(variables, sort_keys=True, separators=(",", ":"))


def _operation(query: str) -> str:
    name = operation_name(query)
    if name is None:
        raise ValueError(
            "The raw store files a response under its query's operation name, and this "
            "query has none"
        )
    return name


COMPRESSED = frozenset(
    {
        _operation(AURA_TABLE_QUERY),
        _operation(CASTS_QUERY),
        _operation(DAMAGE_DONE_QUERY),
        _operation(DAMAGE_DONE_PLACES_QUERY),
        _operation(DAMAGE_TAKEN_POSITIONS_QUERY),
        _operation(DAMAGE_TAKEN_QUERY),
        _operation(ENEMY_DEBUFFS_QUERY),
        _operation(HEALING_QUERY),
        _operation(PLAYER_BUFFS_QUERY),
        _operation(PLAYER_DETAILS_QUERY),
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


WINDOWED = _operation(RESURRECTS_QUERY)
"""The stream whose request says over which window a pull was fetched: the smallest of those
asked for over the whole pull. The talents, the report rankings and the aura tables are asked for
without it, so a stored pull is only as good as what this stream says of it: the provisioner
fetches whole again one whose window is not the fight's, or is not said at all."""


def file_name(operation: str) -> str:
    """The file one stream is written to: `<operation>.json`, or `.json.gz` when compressed."""
    return f"{operation}.json.gz" if operation in COMPRESSED else f"{operation}.json"


def _kept_in(directory: Path, operation: str) -> Path:
    """The file one stream is read from: the one it is written to, unless a compressed stream
    is there as plain JSON alone. Where both are, a save stopped before it removed the plain
    one, and the compressed one holds all it did."""
    written = directory / file_name(operation)
    plain = directory / f"{operation}.json"
    return plain if not written.exists() and plain.exists() else written


def _response(entry: RawEntry) -> dict[str, Any]:
    return {"variables": entry.variables, "fetched_at": entry.fetched_at, "payload": entry.payload}


def well_formed(document: Any) -> bool:
    """Whether a parsed file holds a query text and its responses, as `_write` lays them out."""
    if not isinstance(document, dict):
        return False
    responses = document.get("responses")
    return (
        isinstance(document.get("query"), str)
        and isinstance(responses, list)
        and all(
            isinstance(response, dict)
            and isinstance(response.get("variables"), dict)
            and isinstance(response.get("payload"), dict)
            and isinstance(response.get("fetched_at"), str)
            for response in responses
        )
    )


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


def _damage(kept: Kept, path: Path, problem: str) -> str:
    """What is wrong with a stored file, and what to do about it."""
    return f"The raw store file {path} {problem}. Delete it, then {REMEDIES[kept]}"


class RawStore:
    """`<root>/<side>/<report>/[<fight>/]<operation>.json`, one file per stream.

    The streams `COMPRESSED` names are written to `<operation>.json.gz` instead, the same
    document under gzip. One still there as plain JSON is read as well, until something is
    saved to it or `lab compress` converts it.

    A request carrying a `fightId` belongs to that pull's directory, and one
    without belongs to the report's. A file holds one query text and every
    response fetched for it, in the order they arrived: the pages of a stream,
    the windows of the healing stream, one aura table per player. Addressed by
    run rather than by a hash of the query, so that a night, a guild or a boss
    can be read or purged by its directory (design section 6.1).
    """

    def __init__(self, root: Path) -> None:
        self._root = root

    @property
    def root(self) -> Path:
        return self._root

    def directory(self, side: Side, report_code: str, fight_id: int | None = None) -> Path:
        """Where one report is kept, or one of its pulls."""
        # A code read from a kill board is the API's to choose: refused unless it is one
        # path segment of a report code's own alphabet, so no path leaves `<root>/<side>/`.
        if not REPORT_CODE.fullmatch(report_code):
            raise ValueError(
                f"{report_code!r} is not a report code, so it names no directory of the raw store"
            )
        report = self._root / side / report_code
        return report if fight_id is None else report / str(fight_id)

    def stream_path(self, side: Side, operation: str, variables: Mapping[str, Any]) -> Path:
        """The file that holds this request's stream, or that it would be written to."""
        fight_id = variables.get("fightId")
        directory = self.directory(
            side, str(variables["code"]), None if fight_id is None else int(fight_id)
        )
        return _kept_in(directory, operation)

    @staticmethod
    def _read(kept: Kept, path: Path) -> dict[str, Any] | None:
        if not path.exists():
            return None
        raw = path.read_bytes()
        if path.suffix == ".gz":
            try:
                raw = gzip.decompress(raw)
            except (gzip.BadGzipFile, EOFError, zlib.error) as error:
                # Not gzip at all, cut short, or a corrupt deflate stream.
                raise DamagedRawFile(
                    _damage(kept, path, f"is not a whole gzip file ({error})")
                ) from error
        try:
            document = json.loads(raw.decode("utf-8"))
        except ValueError as error:
            # JSONDecodeError and UnicodeDecodeError both subclass ValueError.
            raise DamagedRawFile(
                _damage(kept, path, f"is not valid JSON ({error})")
            ) from error
        if not well_formed(document):
            raise DamagedRawFile(
                _damage(kept, path, "does not hold a query text and its responses")
            )
        return cast(dict[str, Any], document)

    @staticmethod
    def _write(path: Path, query: str, responses: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        document = {"operation": _operation(query), "query": query, "responses": responses}
        text = json.dumps(document)
        if path.suffix == ".gz":
            # No timestamp in the header, so the same responses write the same bytes.
            write_atomically(path, gzip.compress(text.encode("utf-8"), compresslevel=6, mtime=0))
        else:
            write_atomically(path, text)

    def _keep(self, path: Path, query: str, responses: list[dict[str, Any]]) -> None:
        """Write the stream found at `path` under the name it is written to, and only then
        remove the plain JSON it was found in, where that is another file."""
        written = path.with_name(file_name(_operation(query)))
        self._write(written, query, responses)
        if path != written:
            path.unlink()

    def lookup(
        self, side: Side, query: str, variables: Mapping[str, Any]
    ) -> dict[str, Any] | None:
        """The stored answer to exactly this query and these variables, or None.

        A file written for another query text answers nothing: a response to an
        older selection may lack a field the current one reads. An answer the lab
        cannot read is refused by the name of its file, whether a load replays it or
        a provision is about to fetch what is missing: it is on disk, so it would be
        served again on every run.
        """
        path = self.stream_path(side, _operation(query), variables)
        return self.answer(side, path, self.document(side, path), query, variables)

    def document(self, side: Side, path: Path) -> dict[str, Any] | None:
        """One stream's whole file, or None with no file."""
        return self._read(side, path)

    @staticmethod
    def answer(
        side: Side,
        path: Path,
        document: Mapping[str, Any] | None,
        query: str,
        variables: Mapping[str, Any],
    ) -> dict[str, Any] | None:
        """What `lookup` answers, from the stream's file already read."""
        if document is None or document["query"] != query:
            return None
        wanted = canonical(variables)
        for response in document["responses"]:
            if canonical(response["variables"]) != wanted:
                continue
            payload = cast(dict[str, Any], response["payload"])
            missing = missing_list(query, payload)
            if missing is not None:
                raise MalformedAnswer(
                    _damage(side, path, f"holds an answer without its `{missing}`")
                )
            return payload
        return None

    def save(self, side: Side, entries: Sequence[RawEntry]) -> None:
        """Add responses to their streams, each file rewritten whole and atomically.

        A response to a request the stream already answers replaces the stored
        one, so that saving the same responses twice stores each of them once.
        """
        grouped: dict[Path, list[RawEntry]] = {}
        for entry in entries:
            path = self.stream_path(side, _operation(entry.query), entry.variables)
            grouped.setdefault(path, []).append(entry)
        for path, group in grouped.items():
            query = group[0].query
            if any(entry.query != query for entry in group):
                raise ValueError(f"Two query texts were fetched for one stream, {path.name}")
            document = self._read(side, path)
            stored = document["responses"] if document and document["query"] == query else []
            fresh = {canonical(entry.variables): _response(entry) for entry in group}
            kept = [
                response for response in stored if canonical(response["variables"]) not in fresh
            ]
            self._keep(path, query, [*kept, *fresh.values()])

    def replace_pull(
        self, side: Side, report_code: str, fight_id: int, entries: Sequence[RawEntry]
    ) -> None:
        """Make these responses the pull's only ones: for a stored pull that does not cover its
        fight.

        The stream that says over which window it was fetched goes last, so that a removal
        stopped partway leaves the old window, or none, and the pull is fetched whole again.
        """
        stored = self.directory(side, report_code, fight_id).iterdir()
        for path in sorted(stored, key=lambda path: path.name == file_name(WINDOWED)):
            if path.name != APART:
                path.unlink()
        self.save(side, entries)

    def replace(self, side: Side, entry: RawEntry) -> None:
        """Make this response the stream's only one: for what must be read afresh each run."""
        path = self.stream_path(side, _operation(entry.query), entry.variables)
        self._keep(path, entry.query, [_response(entry)])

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
        does not say. A pull read twice while it grew holds both windows, the first one first."""
        stored = self.entries(side, report_code, fight_id, WINDOWED)
        if not stored:
            return None
        return float(stored[0].variables["startTime"]), float(stored[0].variables["endTime"])

    def entries(
        self, side: Side, report_code: str, fight_id: int | None, operation: str
    ) -> list[RawEntry] | None:
        """Every stored response of one stream, in arrival order, or None with no file."""
        path = _kept_in(self.directory(side, report_code, fight_id), operation)
        document = self._read(side, path)
        if document is None:
            return None
        return [
            RawEntry(
                document["query"],
                response["variables"],
                response["payload"],
                response["fetched_at"],
            )
            for response in document["responses"]
        ]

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
            document = self._read("others", path)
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
        self._write(path, query, [_response(entry) for entry in entries])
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
                raise DamagedRawFile(_damage(BOARDS, path, problem)) from error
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
            document = self._read(BOARDS, path)
            if document is None:
                continue
            entries.extend(
                (
                    path,
                    RawEntry(
                        document["query"],
                        response["variables"],
                        response["payload"],
                        response["fetched_at"],
                    ),
                )
                for response in document["responses"]
            )
        return entries

    def reports(self, side: Side) -> tuple[str, ...]:
        """The code of every report kept on this side, in order. The kill boards' draws, kept
        beside the other guilds' reports, are not one, nor is a directory no code can name."""
        directory = self._root / side
        if not directory.is_dir():
            return ()
        return tuple(
            sorted(
                path.name
                for path in directory.iterdir()
                if path.is_dir() and path.name != BOARDS and REPORT_CODE.fullmatch(path.name)
            )
        )

    def fight_ids(self, side: Side, report_code: str) -> tuple[int, ...]:
        """The pulls of one report that have a directory, in fight order."""
        report = self.directory(side, report_code, None)
        if not report.is_dir():
            return ()
        pulls = (path for path in report.iterdir() if path.is_dir() and path.name.isdigit())
        return tuple(sorted(int(path.name) for path in pulls))


class ReplaySource:
    """A payload source answering from the raw store alone: it never reaches the network.

    It keeps the last stream it read. A stream's pages are asked for one after another, and its
    file holds them all: read again for each, the damage done of one kill was unpacked and
    parsed 33 times. Only the last is kept, since a pull's streams together weigh far more.
    So one replay is for a store nothing writes to while it reads.
    """

    def __init__(self, store: RawStore, side: Side) -> None:
        self._store = store
        self._side = side
        self._last: tuple[Path, dict[str, Any] | None] | None = None

    def _document(self, path: Path) -> dict[str, Any] | None:
        if self._last is None or self._last[0] != path:
            # Let go before the next is read, so that two are never held at once.
            self._last = None
            self._last = path, self._store.document(self._side, path)
        return self._last[1]

    def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        operation = _operation(query)
        path = self._store.stream_path(self._side, operation, variables)
        payload = self._store.answer(self._side, path, self._document(path), query, variables)
        if payload is None:
            # `lab provision` files a report as ours, so it is the remedy on our side alone:
            # named for another guild's kill, it would file that kill as one of ours.
            remedy = (
                f"; `wowperf lab provision {variables['code']}` fetches it, and spends quota"
                if self._side == "ours"
                else ""
            )
            raise NotInRawStore(
                f"{operation} {canonical(variables)} is not in the raw store at {path}{remedy}"
            )
        return payload


class RecordingSource:
    """A payload source that answers from the store first and fetches the rest.

    What it fetches is held back until `commit`, which rewrites each stream's
    file whole and atomically, so no file is ever half-written. A pull can
    still be partly on disk until it is finished, as when a commit fails after
    writing some of its streams: a later recording over the same store fetches only
    what is missing.

    `afresh` names a pull, by its report and its fight, whose stored answers are not to be
    served: `commit` puts what was fetched in their place, and leaves them where nothing was.
    Once they are replaced, what is stored is what this recording fetched: it is served, and
    a later commit adds to it.

    `unless` names the queries this recording may do without: one paired with another query is
    not fetched where the store answers that one over the same variables, and one paired with
    None never is. It is then `NotInRawStore`, as to a replay. An answer `afresh` sets aside
    stands for nothing here either.
    """

    def __init__(
        self,
        store: RawStore,
        side: Side,
        fetch: Execute,
        now: Callable[[], datetime],
        afresh: tuple[str, int] | None = None,
        unless: Mapping[str, str | None] | None = None,
    ) -> None:
        self._store = store
        self._side = side
        self._fetch = fetch
        self._now = now
        self._afresh = afresh
        self._unless = dict(unless or {})
        self._held: list[RawEntry] = []

    def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        wanted = canonical(variables)
        for entry in self._held:
            if entry.query == query and canonical(entry.variables) == wanted:
                return entry.payload
        stored = self._stored(query, variables)
        if stored is not None:
            return stored
        if query in self._unless:
            instead = self._unless[query]
            if instead is None or self._stored(instead, variables) is not None:
                raise NotInRawStore(
                    f"{_operation(query)} {wanted} is not in the raw store, and is not fetched here"
                )
        payload = self._fetch(query, variables)
        fetched_at = self._now().isoformat(timespec="seconds")
        self._held.append(RawEntry(query, dict(variables), payload, fetched_at))
        return payload

    def _stored(self, query: str, variables: dict[str, Any]) -> dict[str, Any] | None:
        if self._afresh is not None and "fightId" in variables:
            return None
        return self._store.lookup(self._side, query, variables)

    def commit(self) -> int:
        """Write everything fetched since the last commit; how many responses that was."""
        if self._afresh is not None and self._held:
            self._store.replace_pull(self._side, *self._afresh, self._held)
            self._afresh = None
        else:
            self._store.save(self._side, self._held)
        written = len(self._held)
        self._held = []
        return written

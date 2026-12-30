# ABOUTME: Raw answers of Warcraft Logs on disk: one file per stream, by report and by fight.
# ABOUTME: Replays them to an assembly, and fetches only what is not on disk.

import gzip
import json
import shutil
import zlib
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any, NamedTuple, cast

from wowperf.adapters.cache.disk import write_atomically
from wowperf.adapters.wcl.answers import missing_list
from wowperf.adapters.wcl.pagination import Execute
from wowperf.adapters.wcl.queries import RESURRECTS_QUERY, operation_name
from wowperf.urls import REPORT_CODE


class NotInRawStore(LookupError):
    """A request the raw store holds no answer to, under its exact query and variables.
    `operation` names the stream it is missing from, where one request is concerned."""

    def __init__(self, message: str, operation: str = "") -> None:
        super().__init__(message)
        self.operation = operation


class DamagedRawFile(ValueError):
    """A raw store file that cannot be read as the store writes them."""


class MalformedAnswer(DamagedRawFile):
    """A raw store file written whole around an answer its reader cannot read. It
    spoils the fights that read it, and no other."""


class RawEntry(NamedTuple):
    """One request and its response, as the store keeps them."""

    query: str
    variables: dict[str, Any]
    payload: dict[str, Any]
    fetched_at: str


def canonical(variables: Mapping[str, Any]) -> str:
    """One spelling per set of variables, whatever order its keys came in."""
    return json.dumps(variables, sort_keys=True, separators=(",", ":"))


def operation(query: str) -> str:
    name = operation_name(query)
    if name is None:
        raise ValueError(
            "The raw store files a response under its query's operation name, and this "
            "query has none"
        )
    return name


WINDOWED = operation(RESURRECTS_QUERY)
"""The stream whose request says over which window a fight was fetched: the smallest of those
asked for over the whole fight. The talents, the report rankings and the aura tables are asked for
without it, so a stored fight is only as good as what this stream says of it: whoever fetches it
fetches whole again one whose window is not the fight's, or is not said at all."""


def stream_file_name(operation: str, compressed: bool) -> str:
    """The file one stream is written to: `<operation>.json`, or `.json.gz` when compressed."""
    return f"{operation}.json.gz" if compressed else f"{operation}.json"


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


class RawFiles:
    """`<root>/<report>/[<fight>/]<operation>.json`, one file per stream, and `.json.gz` for each
    stream `compressed` answers True to: the same document under gzip. One of those still there as
    plain JSON is read as well, until something is saved to it.

    A request carrying a `fightId` belongs to that fight's directory, and one without belongs to
    the report's. A file holds one query text and every response fetched for it, in the order they
    arrived: the pages of a stream, the windows of the healing stream, one aura table per player.
    Addressed by run rather than by a hash of the query, so that a report can be read or removed
    by its directory. A request that names no report belongs to the root: what the game says of
    itself, such as its affixes.

    `earlier` names, for a query, the older texts of it whose answers its reader still accepts.
    An answer kept under one of them is served, and stays beside what is fetched under the text
    of today. The next save of its stream writes it again under today's text, so an older text
    once accepted has to be accepted under every later one. `remedy` is what to do once a
    damaged file is deleted. `spared` names the files of a fight's directory that hold no
    answer, which `replace_fight` leaves where they are.
    """

    def __init__(
        self,
        root: Path,
        *,
        compressed: Callable[[str], bool],
        remedy: str,
        spared: frozenset[str] = frozenset(),
        earlier: Mapping[str, frozenset[str]] | None = None,
    ) -> None:
        self._root = root
        self._compressed = compressed
        self._remedy = remedy
        self._spared = spared
        self._earlier = dict(earlier or {})

    @property
    def root(self) -> Path:
        return self._root

    def damage(self, path: Path, problem: str) -> str:
        """What is wrong with a stored file, and what to do about it."""
        return f"The raw store file {path} {problem}. Delete it, then {self._remedy}"

    def file_name(self, operation: str) -> str:
        """The file one stream is written to."""
        return stream_file_name(operation, self._compressed(operation))

    def _kept_in(self, directory: Path, operation: str) -> Path:
        """The file one stream is read from: the one it is written to, unless a compressed stream
        is there as plain JSON alone. Where both are, a save stopped before it removed the plain
        one, and the compressed one holds all it did."""
        written = directory / self.file_name(operation)
        plain = directory / stream_file_name(operation, compressed=False)
        return plain if not written.exists() and plain.exists() else written

    def directory(self, report_code: str, fight_id: int | None = None) -> Path:
        """Where one report is kept, or one of its fights."""
        # A code read from a board is the API's to choose: refused unless it is one path segment
        # of a report code's own alphabet, so no path leaves the root.
        if not REPORT_CODE.fullmatch(report_code):
            raise ValueError(
                f"{report_code!r} is not a report code, so it names no directory of the raw store"
            )
        report = self._root / report_code
        return report if fight_id is None else report / str(fight_id)

    def stream_path(self, operation: str, variables: Mapping[str, Any]) -> Path:
        """The file that holds this request's stream, or that it would be written to."""
        fight_id = variables.get("fightId")
        directory = self._root if "code" not in variables else self.directory(
            str(variables["code"]), None if fight_id is None else int(fight_id)
        )
        return self._kept_in(directory, operation)

    def _reads(self, query: str, stored: str) -> bool:
        """Whether the reader of `query` accepts an answer kept under the text `stored`."""
        return stored == query or stored in self._earlier.get(query, frozenset())

    def document(self, path: Path) -> dict[str, Any] | None:
        """One stream's whole file, or None with no file."""
        if not path.exists():
            return None
        raw = path.read_bytes()
        if path.suffix == ".gz":
            try:
                raw = gzip.decompress(raw)
            except (gzip.BadGzipFile, EOFError, zlib.error) as error:
                # Not gzip at all, cut short, or a corrupt deflate stream.
                raise DamagedRawFile(
                    self.damage(path, f"is not a whole gzip file ({error})")
                ) from error
        try:
            document = json.loads(raw.decode("utf-8"))
        except ValueError as error:
            # JSONDecodeError and UnicodeDecodeError both subclass ValueError.
            raise DamagedRawFile(self.damage(path, f"is not valid JSON ({error})")) from error
        if not well_formed(document):
            raise DamagedRawFile(self.damage(path, "does not hold a query text and its responses"))
        return cast(dict[str, Any], document)

    def write(self, path: Path, query: str, entries: Sequence[RawEntry]) -> None:
        """Write one file whole, holding these responses and no other."""
        self._write(path, query, [_response(entry) for entry in entries])

    @staticmethod
    def _write(path: Path, query: str, responses: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        document = {"operation": operation(query), "query": query, "responses": responses}
        text = json.dumps(document)
        if path.suffix == ".gz":
            # No timestamp in the header, so the same responses write the same bytes.
            write_atomically(path, gzip.compress(text.encode("utf-8"), compresslevel=6, mtime=0))
        else:
            write_atomically(path, text)

    def _keep(self, path: Path, query: str, responses: list[dict[str, Any]]) -> None:
        """Write the stream found at `path` under the name it is written to, and only then
        remove the plain JSON it was found in, where that is another file."""
        written = path.with_name(self.file_name(operation(query)))
        self._write(written, query, responses)
        if path != written:
            path.unlink()

    def lookup(self, query: str, variables: Mapping[str, Any]) -> dict[str, Any] | None:
        """The stored answer to exactly this query and these variables, or None.

        A file written for another query text answers nothing: a response to an
        older selection may lack a field the current one reads. An answer its reader
        cannot read is refused by the name of its file, whether a load replays it or
        a fetch is about to complete it: it is on disk, so it would be served again
        on every run.
        """
        path = self.stream_path(operation(query), variables)
        return self.answer(path, self.document(path), query, variables)

    def answer(
        self,
        path: Path,
        document: Mapping[str, Any] | None,
        query: str,
        variables: Mapping[str, Any],
    ) -> dict[str, Any] | None:
        """What `lookup` answers, from the stream's file already read."""
        if document is None or not self._reads(query, document["query"]):
            return None
        wanted = canonical(variables)
        for response in document["responses"]:
            if canonical(response["variables"]) != wanted:
                continue
            payload = cast(dict[str, Any], response["payload"])
            missing = missing_list(query, payload)
            if missing is not None:
                raise MalformedAnswer(
                    self.damage(path, f"holds an answer without its `{missing}`")
                )
            return payload
        return None

    def save(self, entries: Sequence[RawEntry]) -> None:
        """Add responses to their streams, each file rewritten whole and atomically.

        A response to a request the stream already answers replaces the stored
        one, so that saving the same responses twice stores each of them once.
        """
        grouped: dict[Path, list[RawEntry]] = {}
        for entry in entries:
            path = self.stream_path(operation(entry.query), entry.variables)
            grouped.setdefault(path, []).append(entry)
        for path, group in grouped.items():
            query = group[0].query
            if any(entry.query != query for entry in group):
                raise ValueError(f"Two query texts were fetched for one stream, {path.name}")
            document = self.document(path)
            stored = (
                document["responses"] if document and self._reads(query, document["query"]) else []
            )
            fresh = {canonical(entry.variables): _response(entry) for entry in group}
            kept = [
                response for response in stored if canonical(response["variables"]) not in fresh
            ]
            self._keep(path, query, [*kept, *fresh.values()])

    def outdates(self, entry: RawEntry) -> bool:
        """Whether saving this response would drop answers its stream holds under a text its
        reader no longer accepts."""
        document = self.document(self.stream_path(operation(entry.query), entry.variables))
        return document is not None and not self._reads(entry.query, document["query"])

    def replace(self, entry: RawEntry) -> None:
        """Make this response the stream's only one: for what must be read afresh each run."""
        path = self.stream_path(operation(entry.query), entry.variables)
        self._keep(path, entry.query, [_response(entry)])

    def replace_fight(
        self, report_code: str, fight_id: int, entries: Sequence[RawEntry]
    ) -> None:
        """Make these responses the fight's only ones: for a stored fight that does not cover the
        window its report now gives.

        The stream that says over which window it was fetched goes last, so that a removal
        stopped partway leaves the old window, or none, and the fight is fetched whole again.
        """
        stored = self.directory(report_code, fight_id).iterdir()
        for path in sorted(stored, key=lambda path: path.name == self.file_name(WINDOWED)):
            if path.name not in self._spared:
                path.unlink()
        self.save(entries)

    def remove_fight(self, report_code: str, fight_id: int) -> None:
        """Remove one fight, and its report's own answers where none of its fights is left. A
        fight that was never fetched, or is gone already, may have left those behind it."""
        fight, report = self.directory(report_code, fight_id), self.directory(report_code, None)
        if fight.is_dir():
            shutil.rmtree(fight)
        if report.is_dir() and not self.fight_ids(report_code):
            shutil.rmtree(report)

    def entries(
        self, report_code: str, fight_id: int | None, operation: str
    ) -> list[RawEntry] | None:
        """Every stored response of one stream, in arrival order, or None with no file."""
        return self.responses(self._kept_in(self.directory(report_code, fight_id), operation))

    def responses(self, path: Path) -> list[RawEntry] | None:
        """Every response of one file, in arrival order, or None with no file."""
        document = self.document(path)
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

    def window(self, report_code: str, fight_id: int) -> tuple[float, float] | None:
        """The start and the end over which a stored fight was fetched, or None where the store
        does not say. A fight read twice while it grew holds both windows, the first one first."""
        stored = self.entries(report_code, fight_id, WINDOWED)
        if not stored:
            return None
        return float(stored[0].variables["startTime"]), float(stored[0].variables["endTime"])

    def reports(self) -> tuple[str, ...]:
        """The code of every report kept here, in order. A directory no code can name is not one."""
        if not self._root.is_dir():
            return ()
        return tuple(
            sorted(
                path.name for path in self._root.iterdir()
                if path.is_dir() and REPORT_CODE.fullmatch(path.name)
            )
        )

    def fight_ids(self, report_code: str) -> tuple[int, ...]:
        """The fights of one report that have a directory, in fight order."""
        report = self.directory(report_code)
        if not report.is_dir():
            return ()
        fights = (path for path in report.iterdir() if path.is_dir() and path.name.isdigit())
        return tuple(sorted(int(path.name) for path in fights))


class Replay:
    """A payload source answering from the files alone: it never reaches the network.

    It keeps the last stream it read. A stream's pages are asked for one after another, and its
    file holds them all: read again for each, the damage done of one kill was unpacked and
    parsed 33 times. Only the last is kept, since a fight's streams together weigh far more.
    So one replay is for a store nothing writes to while it reads.

    `remedy` says, for the variables of a request with no answer, what fetches it.
    """

    def __init__(
        self, files: RawFiles, remedy: Callable[[Mapping[str, Any]], str] = lambda _: ""
    ) -> None:
        self._files = files
        self._remedy = remedy
        self._last: tuple[Path, dict[str, Any] | None] | None = None

    def _document(self, path: Path) -> dict[str, Any] | None:
        if self._last is None or self._last[0] != path:
            # Let go before the next is read, so that two are never held at once.
            self._last = None
            self._last = path, self._files.document(path)
        return self._last[1]

    def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        name = operation(query)
        path = self._files.stream_path(name, variables)
        payload = self._files.answer(path, self._document(path), query, variables)
        if payload is None:
            raise NotInRawStore(
                f"{name} {canonical(variables)} is not in the raw store at "
                f"{path}{self._remedy(variables)}",
                name,
            )
        return payload


class Recording:
    """A payload source that answers from the store first and fetches the rest.

    What it fetches is held back until `commit`, which rewrites each stream's
    file whole and atomically, so no file is ever half-written. A fight can
    still be partly on disk until it is finished, as when a commit fails after
    writing some of its streams: a later recording over the same store fetches only
    what is missing.

    `afresh` names a fight, by its report and its fight, whose stored answers are not to be
    served: `commit` puts what was fetched in their place, and leaves them where nothing was.
    It does so even for a fight that stopped partway: the old answers go, so none of the new
    ones is held back for their sake.
    Once they are replaced, what is stored is what this recording fetched: it is served, and
    a later commit adds to it.

    `unless` names the queries this recording may do without: one paired with another query is
    not fetched where the store answers that one over the same variables, and one paired with
    None never is. It is then `NotInRawStore`, as to a replay. An answer `afresh` sets aside
    stands for nothing here either.
    """

    def __init__(
        self,
        files: RawFiles,
        fetch: Execute,
        now: Callable[[], datetime],
        afresh: tuple[str, int] | None = None,
        unless: Mapping[str, str | None] | None = None,
    ) -> None:
        self._files = files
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
                    f"{operation(query)} {wanted} is not in the raw store, and is not fetched here",
                    operation(query),
                )
        payload = self._fetch(query, variables)
        fetched_at = self._now().isoformat(timespec="seconds")
        self._held.append(RawEntry(query, dict(variables), payload, fetched_at))
        return payload

    def _stored(self, query: str, variables: dict[str, Any]) -> dict[str, Any] | None:
        if self._afresh is not None and "fightId" in variables:
            return None
        return self._files.lookup(query, variables)

    def commit(self, *, finished: bool = True) -> int:
        """Write everything fetched since the last commit; how many responses that was.

        Unless the fight is `finished`, a response that would drop older answers of its stream
        is left out: they are replaced once all that takes their place is in hand. A fight still
        `afresh` is the exception: its old answers go whether or not it is finished, so all
        that was fetched takes their place."""
        if not finished and self._afresh is None:
            self._held = [entry for entry in self._held if not self._files.outdates(entry)]
        if self._afresh is not None and self._held:
            self._files.replace_fight(*self._afresh, self._held)
            self._afresh = None
        else:
            self._files.save(self._held)
        written = len(self._held)
        self._held = []
        return written

# A base of Mythic+ keys, slice 1: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A player's Mythic+ keys, and a guest's, are kept on the machine and answer any question offline, in a base apart from the raid's.

**Architecture:** What the lab already does to keep a base (opening it, its raw answers, the point budget, one shut-off question) moves to `src/wowperf/storage/`, with no change to what the lab writes. The core's assembly of a key becomes a function over any source of answers, as a raid fight's already is. A new component, `src/wowperf/keys/`, fetches a character's keys through both, stores the answers, and fills DuckDB tables from them.

**Tech Stack:** Python 3.12, DuckDB, Pydantic, Typer, httpx, pytest with xdist. No new dependency.

**Spec:** `docs/plans/2026-12-30-mplus-keys-base-design.md`, agreed with the owner on 2026-12-30. This plan builds its slice 1 (section 11) and no other.

**Where this code comes from.** Every block below was built in a throwaway copy of `main`, brought up to `8cc0b98f`, and cut in tasks; the lint, the type check and the tests of each task pass at the end of that task, and the counts quoted are those. In tasks 6 to 13 each task's tests were seen failing before its code. Applied one after the other to a clean `8cc0b98f`, the blocks give back the same tree. Three checks used real data, before `main` moved from `21f3fcd0`: 19 real keys replayed offline read the same through `assemble_run` as through `main`'s `load`; a real night page, its measures and a real boss page came out of the lab byte for byte the same after tasks 1 to 4; and one live run added a real key, asked about it and reloaded it. That run also found that a removal left the fight list of keys never fetched: task 12 holds the correction, and task 14 runs the live test again.

## Global Constraints

- **Two pull requests.** Tasks 1 to 5 are the first, on a branch cut from `main`: a move, with no change of behaviour. Tasks 6 to 14 are the second, on a branch cut from the first. Tasks in order: each needs the one before.
- **Nothing reaches Warcraft Logs, a bucket, `lab-data/` or `keys-data/`** but where task 5 and task 14 say so. No test of the offline suite does.
- `uv` only. Before anything: `uv sync`. In Git Bash, `export PYTHONUTF8=1`.
- Read `.claude/rules/code.md` and `.claude/rules/lab.md` before touching `src/` or `tests/`. A subagent may not load them by itself: name them in its brief.
- To apply a block, save it to a file and `git apply` it, or edit by hand. Read it either way: it is the change under review. Where a block does not apply because `main` moved, the block says what to write, and the tests say whether it is right.
- Every code file opens on two `ABOUTME: ` lines. Lines of code are 100 characters at most.
- No real character name in `tests/`: `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` alone. No real character is named in a document or a commit either.
- A **party** is the five people of a key; a **sample** is players a comparison draws on. Never "group" for either.
- `CLAUDE.md` stays under 24,000 bytes (`tests/test_claude_md.py`).
- Commit messages in plain ASCII English, imperative mood, no prefix; the body says why. Never `--no-verify`, `--no-hooks` or `--no-pre-commit-hook`. Stage files by name.
- The check of every task, all clean before its commit: `uv run ruff check .`, `uv run mypy`, and the tests the task names. The whole suite, `uv run pytest -q -n auto --dist worksteal`, before each pull request.

## What this plan settles against the design

- **`people.toml` names each character's keys too**, by zone. The raw store says nothing of who a key is for, so nothing else could say it, and the base needs a table for it, `people_keys`.
- **Two more tables.** `healing` holds what landed on a player in the run-up to each death, since the core reads it. `missing_streams` names what a key was loaded without, so that an empty table is not read as nothing having happened. `measures`, `reference_keys` and the draws under `raw/boards/` belong to slices 2 and 3.
- **`keys add` keeps keys of any specialisation**, and takes `--zone` where the address names none, as `character` does.
- **The party's damage by ability comes from one table**, at 2.17 points, and not from one per player.
- **No query names an earlier text yet**: the mechanism of design section 5 is there and tested, and the first query whose text changes will use it.

## The files

| File | Task | What it is responsible for |
| --- | --- | --- |
| `src/wowperf/storage/database.py` | 1 | tables declared by name, and rows (moved whole from `lab/`) |
| `src/wowperf/storage/opening.py` | 1 | opening a base, waiting for the file, refusing another version |
| `src/wowperf/storage/findings.py` | 1 | a finding as a row |
| `src/wowperf/storage/question.py` | 2 | one `SELECT`, shut off from the disk and the network |
| `src/wowperf/storage/files.py` | 3, 7 | raw answers on disk, their replay and their recording |
| `src/wowperf/storage/budget.py` | 4, 7 | the hourly reserve, the ceiling in points, the loop that fetches a fight |
| `src/wowperf/adapters/wcl/repository.py` | 6 | `assemble_run` and `read_debuff_log`, over any source |
| `src/wowperf/keys/people.py`, `chosen.py` | 8 | who is followed and their keys; which ranked keys are kept |
| `src/wowperf/keys/raw.py`, `streams.py` | 9 | where a key's answers are; every stream of one key |
| `src/wowperf/keys/fetch.py` | 10 | fetching keys, and fetching again one whose log grew |
| `src/wowperf/keys/tables.py`, `judge.py`, `rows.py`, `load.py` | 11 | the schema, the core's findings, a key as rows, the load |
| `src/wowperf/keys/purge.py` | 12 | a guest's removal |
| `src/wowperf/cli.py`, the rules, `CLAUDE.md` | 13 | the four commands and what is written of them |

---

# First pull request: the storage leaves the lab

These four moves change no behaviour, so the tests that hold them are the lab's own, already written. Each task writes the new modules, points every import at them with one script, then applies the edits the script cannot make. About 130 files change by an import alone: the script is what is reviewed for those.

### Task 1: Opening a base

**Files:**
- Create: `src/wowperf/storage/__init__.py` (empty), `src/wowperf/storage/opening.py`, `src/wowperf/storage/findings.py`, `.superpowers/move_names.py` (git-ignored, never committed)
- Move: `src/wowperf/lab/database.py` to `src/wowperf/storage/database.py`
- Modify: `src/wowperf/lab/store.py`, `src/wowperf/lab/judge.py`, and every file that imports a moved name
- Test: `tests/test_boundaries.py`, `tests/lab/test_store.py`, `tests/lab/test_waiting.py`, `tests/lab/test_purge.py`, `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `storage.database` with `FIGHT_KEY` (was `PULL_KEY`), `EVENT_KEY`, `Column`, `Row`, `Connection`, `insert`, `create_views`; `storage.opening` with `StoreError`, `SchemaOutdated`, `DatabaseUnavailable`, `WAIT_SECONDS`, `Blueprint(called, maker, versions, version, tables, declared, make_views, outdated, missing, writing, unversioned)`, and `connect`, `open_base`, `open_reading`, `open_question`, each `(path: Path, base: Blueprint) -> Connection`; `storage.findings` with `FINDINGS` and `finding_rows(findings, key) -> list[Row]`. `lab.store` keeps its own functions of the same names, which take a path alone.

- [ ] **Step 1: See the lab's tests pass before anything moves**

Run: `uv run pytest -q -n 4 tests/test_boundaries.py tests/lab/test_store.py tests/lab/test_waiting.py tests/lab/test_judge.py tests/lab/test_database.py`
Expected: all pass.

- [ ] **Step 2: Move one module and write the others**

```bash
mkdir -p src/wowperf/storage .superpowers
touch src/wowperf/storage/__init__.py
git mv src/wowperf/lab/database.py src/wowperf/storage/database.py
```

````diff
diff --git a/src/wowperf/storage/findings.py b/src/wowperf/storage/findings.py
new file mode 100644
index 00000000..0d437170
--- /dev/null
+++ b/src/wowperf/storage/findings.py
@@ -0,0 +1,58 @@
+# ABOUTME: The findings of one fight as rows of a base: the table's columns, and one row each.
+# ABOUTME: The same for a raid boss's pull and for a Mythic+ key, since the core returns both.
+
+import json
+from collections.abc import Sequence
+
+from wowperf.domain.findings import Finding
+from wowperf.storage.database import FIGHT_KEY, Column, Row
+
+FINDINGS: tuple[Column, ...] = (
+    *FIGHT_KEY,
+    ("seq", "INTEGER"),
+    ("finding_id", "VARCHAR"),
+    ("title", "VARCHAR"),
+    ("detail", "VARCHAR"),
+    ("confidence", "VARCHAR"),
+    ("seconds_lost", "DOUBLE"),
+    ("evidence", "VARCHAR"),
+    ("facts", "VARCHAR"),
+    ("pull_index", "INTEGER"),
+    ("ability_id", "BIGINT"),
+    ("ability_name", "VARCHAR"),
+    ("quantifier", "VARCHAR"),
+    ("player_slug", "VARCHAR"),
+)
+"""One row per finding the core returns for the fight, in its order. Evidence and facts are kept
+as JSON text: SQL reads them with `CAST(evidence AS JSON)`."""
+
+
+def finding_rows(findings: Sequence[Finding], key: Row) -> list[Row]:
+    """One row per finding, in the order the core returned them.
+
+    The core writes "" for a finding about no ability, no aggregate or no one
+    player; absent is stored NULL, as everywhere in a base, so it never reads
+    as a value.
+    """
+    rows: list[Row] = []
+    for seq, finding in enumerate(findings):
+        dumped = finding.model_dump(mode="json")
+        rows.append(
+            {
+                **key,
+                "seq": seq,
+                "finding_id": finding.id,
+                "title": finding.title,
+                "detail": finding.detail,
+                "confidence": finding.confidence.value,
+                "seconds_lost": finding.seconds_lost,
+                "evidence": json.dumps(dumped["evidence"]),
+                "facts": json.dumps(dumped["facts"]),
+                "pull_index": finding.pull_index,
+                "ability_id": finding.ability_id,
+                "ability_name": finding.ability_name or None,
+                "quantifier": finding.quantifier or None,
+                "player_slug": finding.player_slug or None,
+            }
+        )
+    return rows
diff --git a/src/wowperf/storage/opening.py b/src/wowperf/storage/opening.py
new file mode 100644
index 00000000..a82061e8
--- /dev/null
+++ b/src/wowperf/storage/opening.py
@@ -0,0 +1,247 @@
+# ABOUTME: Opens a base of this project: made where it is missing, refused under another version.
+# ABOUTME: Waits for a file another process holds, and can open one that nobody's question changes.
+
+import hashlib
+import re
+import time
+from collections.abc import Callable, Collection
+from pathlib import Path
+from typing import Any, NamedTuple, Protocol
+
+import duckdb
+
+from wowperf.storage.database import Connection, Tables, create_missing_tables, create_tables
+
+
+class StoreError(Exception):
+    """The database refused to open or to load. Carries DuckDB's own message."""
+
+
+class SchemaOutdated(StoreError):
+    """The database was made under another schema version than this code reads."""
+
+
+class DatabaseUnavailable(StoreError):
+    """The database file could not be opened, so nothing was read from it or written to it."""
+
+
+HELD_ELSEWHERE = ("Cannot open file", "Could not set lock on file")
+"""How DuckDB 2.0.1 begins its refusal of a file another process holds, on Windows and on Linux.
+On Windows it then names that process only if it still holds the file by the time DuckDB looks,
+so its name is no sign to go by. A file that is no database is refused in other words, and is not
+worth waiting on."""
+
+WAIT_SECONDS = 60.0
+"""How long an opening waits for the file: loading one of our nights holds it some 35 s, and the
+slowest question asked of the base took 7 s (measured 2026-12-28 on the owner's machine)."""
+
+RETRY_SECONDS = 0.1
+
+OFFLINE: dict[str, Any] = {
+    "autoinstall_known_extensions": False, "autoload_known_extensions": False,
+}
+"""How a base is opened where a question written elsewhere runs. By default DuckDB answers `FROM
+'https://...'` by downloading an extension into the user's home, loading it and making the
+request, and a question is to do none of the three."""
+
+
+class MakesViews(Protocol):
+    """Makes every view and function of a base, in it or in this connection alone."""
+
+    def __call__(self, con: Connection, *, temporary: bool = False) -> None: ...
+
+
+class Blueprint(NamedTuple):
+    """What one base holds and how it speaks of itself: the raid lab's, or the Mythic+ keys'.
+
+    `tables` and `declared` are asked each time, since what they read may be another module's.
+    `declared` is everything the code declares of the base, for the mark that says nothing is to
+    be made (`_mark`)."""
+
+    called: str
+    """What a message calls the base, such as `lab database`."""
+    maker: str
+    """Who makes one, such as `the lab`."""
+    versions: str
+    """The table that records the schema version the base was made under."""
+    version: int
+    tables: Callable[[], Tables]
+    declared: Callable[[], object]
+    make_views: MakesViews
+    outdated: Callable[[Path, int], str]
+    """How to rebuild a base of another version."""
+    missing: Callable[[Path], str]
+    """What to do where there is no base."""
+    writing: str
+    """The command that may be holding the file, such as `wowperf lab load`."""
+    unversioned: Callable[[Collection[str]], int | None] = lambda tables: None
+    """The version of a base that records none, told from its tables, or None for a new one."""
+
+
+def patiently(database: Path, opened: Callable[[], Connection]) -> Connection:
+    """Open the database by `opened`, trying again while another process holds the file, up to
+    `WAIT_SECONDS`; DuckDB's own refusal is raised after that, or at once for any other reason."""
+    until = time.monotonic() + WAIT_SECONDS
+    while True:
+        try:
+            return opened()
+        except duckdb.IOException as error:
+            held = database.is_file() and any(said in str(error) for said in HELD_ELSEWHERE)
+            if not held or time.monotonic() >= until:
+                raise
+        time.sleep(RETRY_SECONDS)
+
+
+def _schema_version(con: Connection, base: Blueprint) -> int | None:
+    """The version the database was made under, or None for a new database."""
+    tables = {
+        name
+        for (name,) in con.execute(
+            "SELECT table_name FROM information_schema.tables "
+            "WHERE table_schema = 'main' AND table_type = 'BASE TABLE' "
+            "AND table_catalog = current_database()"
+        ).fetchall()
+    }
+    if base.versions in tables:
+        row = con.execute(f"SELECT max(version) FROM {base.versions}").fetchone()
+        return None if row is None or row[0] is None else int(row[0])
+    return base.unversioned(tables)
+
+
+_LEFT_OUT = re.compile(r"EXCLUDE \(([^)]*)\)")
+"""The columns a view leaves out, as DuckDB writes the view back."""
+
+
+def _settled(sql: str) -> str:
+    """A view's text with the columns it leaves out in one order. DuckDB keeps them in none: on
+    Linux it writes them back otherwise once the file has been read again."""
+    return _LEFT_OUT.sub(lambda found: " ".join(sorted(found[1].split(", "))), sql)
+
+
+def _mark(con: Connection, base: Blueprint) -> str:
+    """What tells a database this code has nothing to make in: what the code declares, with the
+    tables and views the database holds. Both, since a code that leaves no mark, or a hand, may
+    have changed the database since.
+
+    The functions it holds are left out: reading them costs more than the rest together, and a
+    question, which alone asks them, makes its own."""
+    held = con.execute(
+        "SELECT table_name, sql FROM duckdb_tables() WHERE NOT internal UNION ALL "
+        "SELECT view_name, sql FROM duckdb_views() WHERE NOT internal ORDER BY ALL"
+    ).fetchall()
+    settled = [(name, _settled(sql)) for name, sql in held]
+    return hashlib.sha256(repr((base.declared(), settled)).encode("utf-8")).hexdigest()
+
+
+def _marked(con: Connection, base: Blueprint) -> str | None:
+    """The mark the last code to make this database's tables and views left in it."""
+    row = con.execute(
+        "SELECT comment FROM duckdb_tables() WHERE table_name = ? AND NOT internal",
+        [base.versions],
+    ).fetchone()
+    return None if row is None else row[0]
+
+
+def connect(path: Path, base: Blueprint) -> Connection:
+    """Open a base, creating its tables and views where they are missing or are not those of
+    this code (`_mark`).
+
+    A database made under another schema version is refused with how to rebuild
+    it. It is never deleted here: its owner may keep tables of their own in it.
+    """
+    path.parent.mkdir(parents=True, exist_ok=True)
+    con = duckdb.connect(str(path))
+    try:
+        # One transaction for the whole setup: each statement left to commit alone waits for the
+        # disk, some fifty times, and a setup cut short would leave a database made in part.
+        con.execute("BEGIN TRANSACTION")
+        found = _schema_version(con, base)
+        if found is not None and found != base.version:
+            raise SchemaOutdated(base.outdated(path, found))
+        if found is None or _marked(con, base) != _mark(con, base):
+            create_tables(con, base.tables())
+            if found is None:
+                con.execute(f"CREATE TABLE {base.versions} (version INTEGER)")
+                con.execute(f"INSERT INTO {base.versions} VALUES (?)", [base.version])
+            base.make_views(con)
+            con.execute(f"COMMENT ON TABLE {base.versions} IS '{_mark(con, base)}'")
+        con.execute("COMMIT")
+    except BaseException:
+        # An open connection holds the file's lock: one left behind by a failed
+        # setup would lock every other process out for as long as it lived.
+        con.close()
+        raise
+    return con
+
+
+def open_base(database: Path, base: Blueprint) -> Connection:
+    """`connect`, once no other process holds the file, with DuckDB's own refusal said as a
+    `StoreError`: the file held for longer than `WAIT_SECONDS`, or no database at all."""
+    try:
+        return patiently(database, lambda: connect(database, base))
+    except duckdb.Error as error:
+        raise DatabaseUnavailable(
+            f"The {base.called} at {database} could not be opened: {error}"
+        ) from error
+
+
+def open_reading(database: Path, base: Blueprint) -> Connection:
+    """Open the database to read it alone, once no other process is writing it.
+
+    Nothing is created: its tables and its views are those `connect` last made. One of another
+    schema version is refused, as `connect` refuses it. What is asked of it cannot fetch anything
+    from an address nor install an extension (`OFFLINE`).
+    """
+    if not database.is_file():
+        raise DatabaseUnavailable(base.missing(database))
+    try:
+        con = patiently(
+            database, lambda: duckdb.connect(str(database), read_only=True, config=OFFLINE)
+        )
+    except duckdb.Error as error:
+        raise DatabaseUnavailable(
+            f"The {base.called} at {database} could not be opened, and a `{base.writing}` may "
+            f"be writing it: {error}"
+        ) from error
+    try:
+        checked(con, database, base)
+    except BaseException:
+        con.close()
+        raise
+    return con
+
+
+def checked(con: Connection, database: Path, base: Blueprint) -> None:
+    """Refuse the database `con` is the current one of if it is no base of this kind, or was made
+    under another schema version than this code reads. Nothing is written, and `con` is left
+    open."""
+    try:
+        found = _schema_version(con, base)
+    except duckdb.Error as error:
+        raise DatabaseUnavailable(
+            f"The schema version of the {base.called} at {database} could not be read: {error}"
+        ) from error
+    if found == base.version:
+        return
+    if found is None:
+        raise DatabaseUnavailable(f"The database at {database} is not one {base.maker} made")
+    raise SchemaOutdated(base.outdated(database, found))
+
+
+def open_question(database: Path, base: Blueprint) -> Connection:
+    """`open_reading`, with this code's own views and macros, and a table it declares and the
+    database lacks, empty, as `connect` would have made them.
+
+    They are this connection's alone, so that a question is answered by the rules of the code it
+    is asked through, whatever code last wrote the database, and the file is left as it was."""
+    con = open_reading(database, base)
+    try:
+        create_missing_tables(con, base.tables())
+        base.make_views(con, temporary=True)
+    except duckdb.Error as error:
+        con.close()
+        raise StoreError(
+            f"The views of {base.maker} could not be made over the database at {database}: "
+            f"{error}"
+        ) from error
+    return con
````

- [ ] **Step 3: Point every import at them**

Save this as `.superpowers/move_names.py`. Tasks 2 to 4 run it again with another word.

````python
# ABOUTME: Points every import of a name that left the lab at the module of `wowperf.storage` it is in.
# ABOUTME: Run once a task from the repository's root: `uv run python move_names.py base`, and so on.

import re
import subprocess
import sys
from pathlib import Path

RENAMED = {"PULL_KEY": "FIGHT_KEY", "RecordingSource": "Recording", "record_pull": "record_fight"}

MOVES = {
    "base": {
        ("database", "*"): "database",
        ("store", "FINDINGS"): "findings",
        ("judge", "finding_rows"): "findings",
        **{
            ("store", name): "opening"
            for name in (
                "StoreError", "SchemaOutdated", "DatabaseUnavailable", "HELD_ELSEWHERE",
                "WAIT_SECONDS", "RETRY_SECONDS", "OFFLINE",
            )
        },
    },
    "question": {
        ("query", name): "question"
        for name in (
            "FORMATS", "QueryRefused", "Answer", "Written", "Relation", "one_select",
            "file_format", "read_answer", "write_answer",
        )
    },
    "files": {
        ("raw_store", name): "files"
        for name in (
            "NotInRawStore", "DamagedRawFile", "MalformedAnswer", "RawEntry", "canonical",
            "well_formed", "RecordingSource",
        )
    },
    "budget": {
        **{
            ("ceiling", name): "budget"
            for name in (
                "IN_HAND", "DEAREST_REQUEST", "CeilingReached", "Client", "Metered", "Capped",
                "spent", "points_left",
            )
        },
        **{
            ("provision", name): "budget"
            for name in (
                "DEFAULT_RESERVE", "fetching", "seconds_to_reset", "wait_for_reserve",
                "record_pull",
            )
        },
    },
}

IMPORT = re.compile(r"^( *)from wowperf\.lab\.(\w+) import (\([^)]*\)|[^\n(]+)\n", re.MULTILINE)
RECORDED = re.compile(r"\bRecording\((\s*)(\w+), (\"\w+\"|\w+), ")


def moved(match: re.Match[str], moves: dict[tuple[str, str], str]) -> str:
    """One import statement, split between what stays in the lab and what left it."""
    indent, module, listed = match[1], match[2], match[3].strip("()\n ")
    homes: dict[str, list[str]] = {}
    for one in filter(None, (name.strip() for name in listed.replace("\n", " ").split(","))):
        name = one.split(" as ")[0]
        home = moves.get((module, name)) or moves.get((module, "*"))
        there = f"wowperf.lab.{module}" if home is None else f"wowperf.storage.{home}"
        homes.setdefault(there, []).append(one)
    if list(homes) == [f"wowperf.lab.{module}"]:
        return match[0]
    lines = []
    for there, names in homes.items():
        line = f"{indent}from {there} import {', '.join(names)}\n"
        if len(line) > 101:
            line = f"{indent}from {there} import (\n{indent}    {', '.join(names)},\n{indent})\n"
        lines.append(line)
    return "".join(lines)


def main() -> None:
    moves = MOVES[sys.argv[1]]
    renamed = {
        old: new for old, new in RENAMED.items()
        if any(name == old for _, name in moves) or (old == "PULL_KEY" and sys.argv[1] == "base")
    }
    listed = subprocess.run(
        ["git", "ls-files", "-co", "--exclude-standard", "src/wowperf", "tests"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout.splitlines()
    for path in map(Path, listed):
        if path.suffix != ".py" or not path.exists():
            continue
        text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
        changed = IMPORT.sub(lambda match: moved(match, moves), text)
        for old, new in renamed.items():
            changed = re.sub(rf"\b{old}\b", new, changed)
        if sys.argv[1] == "files" and "storage" not in path.parts:
            changed = RECORDED.sub(r"Recording(\1\2.files(\3), ", changed)
        if changed != text:
            path.write_bytes(changed.encode("utf-8"))


main()
````

Run: `uv run python .superpowers/move_names.py base`, then `uv run ruff check --select I --fix .`, which sorts the imports it wrote.
Expected: `git status --short` lists about a hundred files, and `uv run mypy` fails until step 4.

- [ ] **Step 4: Apply what the script cannot do**

The lab's own definitions go, its functions pass its `Blueprint`, the tests that patch a wait patch it where it now is, and the boundary tests let DuckDB into `storage`.

````diff
diff --git a/src/wowperf/lab/judge.py b/src/wowperf/lab/judge.py
index 275cb0e4..202114f0 100644
--- a/src/wowperf/lab/judge.py
+++ b/src/wowperf/lab/judge.py
@@ -1,7 +1,6 @@
 # ABOUTME: One pull's judgements: the core's findings, death kinds, defensives, adds, mechanics.
 # ABOUTME: Each runs tested Python, the core's or the lab's own; this module only makes rows.
 
-import json
 from collections.abc import Collection, Mapping, Sequence
 from typing import NamedTuple
 
@@ -44,6 +43,7 @@ from wowperf.lab.falls import LabReading, positions_of, read_lab_deaths
 from wowperf.lab.pull import PullStreams
 from wowperf.lab.reach import phase_windows, reach_of
 from wowperf.storage.database import Row
+from wowperf.storage.findings import finding_rows
 
 
 class Catalogue(NamedTuple):
@@ -85,37 +85,6 @@ def with_auras(pull: PullStreams) -> LoadedEncounter:
     return pull.loaded.model_copy(update={"auras": auras})
 
 
-def finding_rows(findings: list[Finding], key: Row) -> list[Row]:
-    """One row per finding, in the order the core returned them.
-
-    The core writes "" for a finding about no ability, no aggregate or no one
-    player; absent is stored NULL, as everywhere in the lab, so it never reads
-    as a value.
-    """
-    rows: list[Row] = []
-    for seq, finding in enumerate(findings):
-        dumped = finding.model_dump(mode="json")
-        rows.append(
-            {
-                **key,
-                "seq": seq,
-                "finding_id": finding.id,
-                "title": finding.title,
-                "detail": finding.detail,
-                "confidence": finding.confidence.value,
-                "seconds_lost": finding.seconds_lost,
-                "evidence": json.dumps(dumped["evidence"]),
-                "facts": json.dumps(dumped["facts"]),
-                "pull_index": finding.pull_index,
-                "ability_id": finding.ability_id,
-                "ability_name": finding.ability_name or None,
-                "quantifier": finding.quantifier or None,
-                "player_slug": finding.player_slug or None,
-            }
-        )
-    return rows
-
-
 def _speed_of(
     lab: LabReading, readings: tuple[LabReading, ...], damage_taken: Sequence[DamageTakenEvent]
 ) -> LastOfLife | None:
diff --git a/src/wowperf/lab/store.py b/src/wowperf/lab/store.py
index f179d3c8..405ee6b4 100644
--- a/src/wowperf/lab/store.py
+++ b/src/wowperf/lab/store.py
@@ -1,9 +1,6 @@
 # ABOUTME: The raid lab's DuckDB schema, and the loader that fills it from the raw store.
 # ABOUTME: Rows keep what ingestion drops; beside them, the core's judgements of each pull.
 
-import hashlib
-import re
-import time
 from collections.abc import Callable, Sequence
 from pathlib import Path
 from typing import Any, NamedTuple
@@ -51,14 +48,9 @@ from wowperf.lab.mechanics.base import Mechanic
 from wowperf.lab.provision import PROFILES, fetch_pull
 from wowperf.lab.pull import PullStreams
 from wowperf.lab.questions import MACROS, QUESTION_VIEWS
-from wowperf.lab.raw_store import (
-    MalformedAnswer,
-    NotInRawStore,
-    RawStore,
-    ReplaySource,
-    Side,
-)
+from wowperf.lab.raw_store import MalformedAnswer, NotInRawStore, RawStore, ReplaySource, Side
 from wowperf.lab.views import VIEWS
+from wowperf.storage import opening
 from wowperf.storage.database import (
     EVENT_KEY,
     FIGHT_KEY,
@@ -66,12 +58,13 @@ from wowperf.storage.database import (
     Connection,
     Row,
     create_macros,
-    create_missing_tables,
     create_tables,
     create_views,
     holds,
     insert,
 )
+from wowperf.storage.findings import FINDINGS
+from wowperf.storage.opening import Blueprint, DatabaseUnavailable, StoreError, checked, patiently
 
 # Declared, never inferred: inference typed some ids HUGEINT in the spike (design
 # section 10). Timestamps are milliseconds, as the log gives them, and stay so.
@@ -201,24 +194,7 @@ TABLES: dict[str, tuple[Column, ...]] = {
         ("start_ms", "BIGINT"),
         ("end_ms", "BIGINT"),
     ),
-    # One row per finding the core returns for the pull, in its order. Evidence and
-    # facts are kept as JSON text: SQL reads them with `CAST(evidence AS JSON)`.
-    "findings": (
-        *FIGHT_KEY,
-        ("seq", "INTEGER"),
-        ("finding_id", "VARCHAR"),
-        ("title", "VARCHAR"),
-        ("detail", "VARCHAR"),
-        ("confidence", "VARCHAR"),
-        ("seconds_lost", "DOUBLE"),
-        ("evidence", "VARCHAR"),
-        ("facts", "VARCHAR"),
-        ("pull_index", "INTEGER"),
-        ("ability_id", "BIGINT"),
-        ("ability_name", "VARCHAR"),
-        ("quantifier", "VARCHAR"),
-        ("player_slug", "VARCHAR"),
-    ),
+    "findings": FINDINGS,
     # Every roster death, with how it happened: the core's kind
     # (`domain/analysis/death_kinds.py`), refined into a fall on a boss whose `[wipe_call]`
     # reads falls (`lab/falls.py`). `before_loss` is the cut the night page counts up
@@ -628,18 +604,6 @@ external never pressed is judged where its talent was taken
 (`docs/plans/2026-12-30-own-externals-design.md`)."""
 
 
-class StoreError(Exception):
-    """The database refused to open or to load. Carries DuckDB's own message."""
-
-
-class SchemaOutdated(StoreError):
-    """The database was made under another schema version than this code reads."""
-
-
-class DatabaseUnavailable(StoreError):
-    """The database file could not be opened, so nothing was read from it or written to it."""
-
-
 class Unread(NamedTuple):
     """A pull loaded without a mechanic that reads its boss, and why."""
 
@@ -828,23 +792,6 @@ EVENT_STREAMS: tuple[tuple[str, str, Callable[[Row], Row]], ...] = (
 )
 
 
-def _schema_version(con: Connection) -> int | None:
-    """The version the database was made under, or None for a new database."""
-    tables = {
-        name
-        for (name,) in con.execute(
-            "SELECT table_name FROM information_schema.tables "
-            "WHERE table_schema = 'main' AND table_type = 'BASE TABLE' "
-            "AND table_catalog = current_database()"
-        ).fetchall()
-    }
-    if "lab_schema" in tables:
-        row = con.execute("SELECT max(version) FROM lab_schema").fetchone()
-        return None if row is None or row[0] is None else int(row[0])
-    # Slice 1 made its tables and recorded no version.
-    return 1 if "fights" in tables else None
-
-
 def _outdated(path: Path, found: int) -> str:
     return (
         f"The lab database at {path} holds schema version {found}, and this wowperf "
@@ -857,40 +804,6 @@ def _outdated(path: Path, found: int) -> str:
     )
 
 
-HELD_ELSEWHERE = ("Cannot open file", "Could not set lock on file")
-"""How DuckDB 2.0.1 begins its refusal of a file another process holds, on Windows and on Linux.
-On Windows it then names that process only if it still holds the file by the time DuckDB looks,
-so its name is no sign to go by. A file that is no database is refused in other words, and is not
-worth waiting on."""
-
-WAIT_SECONDS = 60.0
-"""How long an opening waits for the file: loading one of our nights holds it some 35 s, and the
-slowest question asked of the base took 7 s (measured 2026-12-28 on the owner's machine)."""
-
-RETRY_SECONDS = 0.1
-
-OFFLINE: dict[str, Any] = {
-    "autoinstall_known_extensions": False, "autoload_known_extensions": False,
-}
-"""How a base is opened where a question written elsewhere runs. By default DuckDB answers `FROM
-'https://...'` by downloading an extension into the user's home, loading it and making the
-request, and a question is to do none of the three."""
-
-
-def _patiently(database: Path, opened: Callable[[], Connection]) -> Connection:
-    """Open the database by `opened`, trying again while another process holds the file, up to
-    `WAIT_SECONDS`; DuckDB's own refusal is raised after that, or at once for any other reason."""
-    until = time.monotonic() + WAIT_SECONDS
-    while True:
-        try:
-            return opened()
-        except duckdb.IOException as error:
-            held = database.is_file() and any(said in str(error) for said in HELD_ELSEWHERE)
-            if not held or time.monotonic() >= until:
-                raise
-        time.sleep(RETRY_SECONDS)
-
-
 def _views() -> dict[str, str]:
     """Each view of the lab that no mechanic declares, in the order they are made."""
     return {
@@ -914,73 +827,40 @@ def make_views(con: Connection, *, temporary: bool = False) -> None:
             create_views(con, mechanic.views, temporary=temporary)
 
 
-_LEFT_OUT = re.compile(r"EXCLUDE \(([^)]*)\)")
-"""The columns a view leaves out, as DuckDB writes the view back."""
-
-
-def _settled(sql: str) -> str:
-    """A view's text with the columns it leaves out in one order. DuckDB keeps them in none: on
-    Linux it writes them back otherwise once the file has been read again."""
-    return _LEFT_OUT.sub(lambda found: " ".join(sorted(found[1].split(", "))), sql)
+def _declared() -> object:
+    """Everything this code declares of the base."""
+    return declared_tables(), _views(), MACROS, [each.views for each in mechanics.MECHANICS]
 
 
-def _mark(con: Connection) -> str:
-    """What tells a database this code has nothing to make in: what the code declares, with the
-    tables and views the database holds. Both, since a code that leaves no mark, or a hand, may
-    have changed the database since.
-
-    The functions it holds are left out: reading them costs more than the rest together, and
-    `lab query`, which alone asks them, makes its own."""
-    declared = (
-        declared_tables(), _views(), MACROS, [mechanic.views for mechanic in mechanics.MECHANICS]
+def _missing(database: Path) -> str:
+    return (
+        f"There is no lab database at {database}: `wowperf lab provision <report>` makes one, "
+        "and `wowperf lab query` and the lab's pages read the raid's shared one where a bucket "
+        "is named (WOWPERF_R2_ENDPOINT and the three beside it in .env.example)"
     )
-    held = con.execute(
-        "SELECT table_name, sql FROM duckdb_tables() WHERE NOT internal UNION ALL "
-        "SELECT view_name, sql FROM duckdb_views() WHERE NOT internal ORDER BY ALL"
-    ).fetchall()
-    settled = [(name, _settled(sql)) for name, sql in held]
-    return hashlib.sha256(repr((declared, settled)).encode("utf-8")).hexdigest()
 
 
-def _marked(con: Connection) -> str | None:
-    """The mark the last code to make this database's tables and views left in it."""
-    row = con.execute(
-        "SELECT comment FROM duckdb_tables() WHERE table_name = 'lab_schema' AND NOT internal"
-    ).fetchone()
-    return None if row is None else row[0]
+LAB = Blueprint(
+    called="lab database",
+    maker="the lab",
+    versions="lab_schema",
+    version=SCHEMA_VERSION,
+    tables=declared_tables,
+    declared=_declared,
+    make_views=make_views,
+    outdated=_outdated,
+    missing=_missing,
+    writing="wowperf lab load",
+    # Slice 1 made its tables and recorded no version.
+    unversioned=lambda tables: 1 if "fights" in tables else None,
+)
+"""The lab's base, as `storage/opening.py` opens one."""
 
 
 def connect(path: Path) -> Connection:
-    """Open the lab database, creating its tables and views where they are missing or are not
-    those of this code (`_mark`).
-
-    A database made under another schema version is refused with how to rebuild
-    it. It is never deleted here: the owner may keep tables of his own in it. Nor is
-    a mechanic's table replaced here: only a load does that (`_replace_outdated`).
-    """
-    path.parent.mkdir(parents=True, exist_ok=True)
-    con = duckdb.connect(str(path))
-    try:
-        # One transaction for the whole setup: each statement left to commit alone waits for the
-        # disk, some fifty times, and a setup cut short would leave a database made in part.
-        con.execute("BEGIN TRANSACTION")
-        found = _schema_version(con)
-        if found is not None and found != SCHEMA_VERSION:
-            raise SchemaOutdated(_outdated(path, found))
-        if found is None or _marked(con) != _mark(con):
-            create_tables(con, declared_tables())
-            if found is None:
-                con.execute("CREATE TABLE lab_schema (version INTEGER)")
-                con.execute("INSERT INTO lab_schema VALUES (?)", [SCHEMA_VERSION])
-            make_views(con)
-            con.execute(f"COMMENT ON TABLE lab_schema IS '{_mark(con)}'")
-        con.execute("COMMIT")
-    except BaseException:
-        # An open connection holds the file's lock: one left behind by a failed
-        # setup would lock every other process out for as long as it lived.
-        con.close()
-        raise
-    return con
+    """Open the lab database, creating what it lacks (`opening.connect`). A mechanic's table made
+    by another version of it is not replaced here: only a load does that (`_replace_outdated`)."""
+    return opening.connect(path, LAB)
 
 
 def _reference_row(facts: KillFacts) -> Row:
@@ -1375,60 +1255,13 @@ def load_report(
 
 
 def open_base(database: Path) -> Connection:
-    """`connect`, once no other process holds the file, with DuckDB's own refusal said as a
-    `StoreError`: the file held for longer than `WAIT_SECONDS`, or no database at all."""
-    try:
-        return _patiently(database, lambda: connect(database))
-    except duckdb.Error as error:
-        raise DatabaseUnavailable(
-            f"The lab database at {database} could not be opened: {error}"
-        ) from error
+    """`connect`, once no other process holds the file (`opening.open_base`)."""
+    return opening.open_base(database, LAB)
 
 
 def open_reading(database: Path) -> Connection:
-    """Open the database to read it alone, once no other process is writing it.
-
-    Nothing is created: its tables and its views are those `connect` last made. One of another
-    schema version is refused, as `connect` refuses it. What is asked of it cannot fetch anything
-    from an address nor install an extension (`OFFLINE`).
-    """
-    if not database.is_file():
-        raise DatabaseUnavailable(
-            f"There is no lab database at {database}: `wowperf lab provision <report>` makes one, "
-            "and `wowperf lab query` and the lab's pages read the raid's shared one where a bucket "
-            "is named (WOWPERF_R2_ENDPOINT and the three beside it in .env.example)"
-        )
-    try:
-        con = _patiently(
-            database, lambda: duckdb.connect(str(database), read_only=True, config=OFFLINE)
-        )
-    except duckdb.Error as error:
-        raise DatabaseUnavailable(
-            f"The lab database at {database} could not be opened, and a `wowperf lab load` may be "
-            f"writing it: {error}"
-        ) from error
-    try:
-        _checked(con, database)
-    except BaseException:
-        con.close()
-        raise
-    return con
-
-
-def _checked(con: Connection, database: Path) -> None:
-    """Refuse the database `con` is the current one of if the lab did not make it, or made it under
-    another schema version than this code reads. Nothing is written, and `con` is left open."""
-    try:
-        found = _schema_version(con)
-    except duckdb.Error as error:
-        raise DatabaseUnavailable(
-            f"The schema version of the lab database at {database} could not be read: {error}"
-        ) from error
-    if found == SCHEMA_VERSION:
-        return
-    if found is None:
-        raise DatabaseUnavailable(f"The database at {database} is not one the lab made")
-    raise SchemaOutdated(_outdated(database, found))
+    """Open the lab database to read it alone (`opening.open_reading`)."""
+    return opening.open_reading(database, LAB)
 
 
 def attach_base(con: Connection, database: Path, name: str) -> None:
@@ -1439,34 +1272,21 @@ def attach_base(con: Connection, database: Path, name: str) -> None:
     quoted = database.resolve().as_posix().replace("'", "''")
     home = con.execute("SELECT current_database()").fetchall()[0][0]
     try:
-        _patiently(database, lambda: con.execute(f"ATTACH '{quoted}' AS {name} (READ_ONLY)"))
+        patiently(database, lambda: con.execute(f"ATTACH '{quoted}' AS {name} (READ_ONLY)"))
         con.execute(f"USE {name}")
     except duckdb.Error as error:
         raise DatabaseUnavailable(
             f"The lab database at {database} could not be read beside the shared one: {error}"
         ) from error
     try:
-        _checked(con, database)
+        checked(con, database, LAB)
     finally:
         con.execute(f"USE {home}")
 
 
 def open_question(database: Path) -> Connection:
-    """`open_reading`, with this code's own views and macros, and a table it declares and the
-    database lacks, empty, as `connect` would have made them.
-
-    They are this connection's alone, so that a question is answered by the rules of the code it
-    is asked through, whatever code last wrote the database, and the file is left as it was."""
-    con = open_reading(database)
-    try:
-        create_missing_tables(con, declared_tables())
-        make_views(con, temporary=True)
-    except duckdb.Error as error:
-        con.close()
-        raise StoreError(
-            f"The views of the lab could not be made over the database at {database}: {error}"
-        ) from error
-    return con
+    """`open_reading`, with this code's own views and macros (`opening.open_question`)."""
+    return opening.open_question(database, LAB)
 
 
 def windows_held(database: Path, report_code: str) -> dict[int, tuple[int, int]]:
diff --git a/src/wowperf/storage/database.py b/src/wowperf/storage/database.py
index 433380a6..9241c7d2 100644
--- a/src/wowperf/storage/database.py
+++ b/src/wowperf/storage/database.py
@@ -1,5 +1,5 @@
-# ABOUTME: How the lab talks to DuckDB: a table's declaration, its rows, and rows read by name.
-# ABOUTME: Names no table of its own, so the store and every mechanic declare theirs through it.
+# ABOUTME: How a base talks to DuckDB: a table's declaration, its rows, and rows read by name.
+# ABOUTME: Names no table, so whatever keeps a base declares its own through it.
 
 import json
 import tempfile
diff --git a/tests/lab/test_lab_cli.py b/tests/lab/test_lab_cli.py
index 478d3c4a..b8699970 100644
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -5183,7 +5183,7 @@ def test_a_purge_at_one_boss_waits_once_for_a_base_held_elsewhere(
     tmp_path: Path, monkeypatch: pytest.MonkeyPatch
 ) -> None:
     two_bosses_of_theirs(tmp_path)
-    monkeypatch.setattr("wowperf.lab.store.WAIT_SECONDS", 0.3)
+    monkeypatch.setattr("wowperf.storage.opening.WAIT_SECONDS", 0.3)
     waits = 0
 
     def counted(database: Path) -> Any:
@@ -5260,7 +5260,7 @@ def test_a_purge_that_cannot_open_the_base_leaves_an_export_its_files(
     """The export may be running, and it holds the base for its whole length."""
     two_bosses_of_theirs(tmp_path)
     left = left_by_a_killed_export(tmp_path)
-    monkeypatch.setattr("wowperf.lab.store.WAIT_SECONDS", 0.3)
+    monkeypatch.setattr("wowperf.storage.opening.WAIT_SECONDS", 0.3)
 
     with holding.held(tmp_path / "lab.duckdb", "reading", 60):
         result = purged(tmp_path, "--yes")
diff --git a/tests/lab/test_purge.py b/tests/lab/test_purge.py
index 153eb0fb..eb58e39f 100644
--- a/tests/lab/test_purge.py
+++ b/tests/lab/test_purge.py
@@ -317,7 +317,7 @@ def test_a_database_another_process_holds_stops_the_purge_before_any_file_goes(
 ) -> None:
     store, database = lab
     before = files(store.root)
-    monkeypatch.setattr("wowperf.lab.store.WAIT_SECONDS", 0.3)
+    monkeypatch.setattr("wowperf.storage.opening.WAIT_SECONDS", 0.3)
 
     with (
         held(database, "writing", 60),
@@ -343,7 +343,7 @@ def test_a_copy_that_cannot_be_opened_leaves_the_database_as_it_was_and_no_copy_
             raise duckdb.IOException(f'IO Error: Cannot open file "{path}"')
         return opened(path, **options)
 
-    monkeypatch.setattr("wowperf.lab.store.WAIT_SECONDS", 0.0)
+    monkeypatch.setattr("wowperf.storage.opening.WAIT_SECONDS", 0.0)
     monkeypatch.setattr(duckdb, "connect", refusing_the_copy)
 
     with pytest.raises(StoreError, match="was left as it was.* Cannot open file"):
diff --git a/tests/lab/test_store.py b/tests/lab/test_store.py
index 927d6001..c633b50c 100644
--- a/tests/lab/test_store.py
+++ b/tests/lab/test_store.py
@@ -28,13 +28,7 @@ from tests.lab.view_names import LAB_VIEWS
 from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY, KILL_BOARD_QUERY
 from wowperf.lab import store as lab_store
 from wowperf.lab.provision import provision_report
-from wowperf.lab.raw_store import (
-    DamagedRawFile,
-    NotInRawStore,
-    RawEntry,
-    RawStore,
-    file_name,
-)
+from wowperf.lab.raw_store import DamagedRawFile, NotInRawStore, RawEntry, RawStore, file_name
 from wowperf.lab.store import (
     SCHEMA_VERSION,
     connect,
@@ -45,7 +39,7 @@ from wowperf.lab.store import (
     windows_held,
 )
 from wowperf.storage.database import Connection
-from wowperf.storage.opening import DatabaseUnavailable, SchemaOutdated, StoreError
+from wowperf.storage.opening import HELD_ELSEWHERE, DatabaseUnavailable, SchemaOutdated, StoreError
 
 LOCK_PROBE = (
     "import sys\n"
@@ -1115,12 +1109,12 @@ def test_a_load_stops_waiting_and_says_the_database_is_held(
     database = tmp_path / "lab.duckdb"
     raw = provisioned(tmp_path / "raw")
     connect(database).close()
-    monkeypatch.setattr(lab_store, "WAIT_SECONDS", 0.3)
+    monkeypatch.setattr("wowperf.storage.opening.WAIT_SECONDS", 0.3)
 
     with held(database, "reading", 60), pytest.raises(DatabaseUnavailable) as refused:
         load_into(database, raw, "ours", CODE)
 
-    assert any(said in str(refused.value) for said in lab_store.HELD_ELSEWHERE)
+    assert any(said in str(refused.value) for said in HELD_ELSEWHERE)
 
 
 def test_a_file_that_is_no_database_is_not_waited_on(
@@ -1129,7 +1123,7 @@ def test_a_file_that_is_no_database_is_not_waited_on(
     database = tmp_path / "lab.duckdb"
     database.write_text("not a database", encoding="utf-8")
     monkeypatch.setattr(
-        "wowperf.lab.store.time.sleep", lambda _: pytest.fail("waited on a file no one holds")
+        "wowperf.storage.opening.time.sleep", lambda _: pytest.fail("waited on a file no one holds")
     )
 
     with pytest.raises(DatabaseUnavailable, match="could not be opened"):
@@ -1184,7 +1178,7 @@ def test_a_question_neither_reaches_the_network_nor_installs_an_extension(
         }
         return opened(path, read_only=read_only, config={**(config or {}), **kept_here})
 
-    monkeypatch.setattr("wowperf.lab.store.duckdb.connect", without_network)
+    monkeypatch.setattr("wowperf.storage.opening.duckdb.connect", without_network)
 
     con = open_reading(database)
     try:
diff --git a/tests/lab/test_waiting.py b/tests/lab/test_waiting.py
index 86301ff2..041444d7 100644
--- a/tests/lab/test_waiting.py
+++ b/tests/lab/test_waiting.py
@@ -74,7 +74,7 @@ def test_a_wait_that_runs_out_is_said_by_every_command(
     tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
 ) -> None:
     database = our_night(tmp_path)
-    monkeypatch.setattr("wowperf.lab.store.WAIT_SECONDS", 0.3)
+    monkeypatch.setattr("wowperf.storage.opening.WAIT_SECONDS", 0.3)
     commands: dict[str, Callable[[Path], object]] = {
         **READERS,
         "references": lambda database: our_point_in(database, BOSS, None),
diff --git a/tests/test_boundaries.py b/tests/test_boundaries.py
index 2b03bedf..c11e38d7 100644
--- a/tests/test_boundaries.py
+++ b/tests/test_boundaries.py
@@ -103,7 +103,8 @@ def test_a_root_with_no_python_file_is_refused_rather_than_found_clean(tmp_path:
 
 def test_the_domain_imports_nothing_that_touches_the_outside() -> None:
     banned = (
-        "wowperf.adapters", "wowperf.lab", "wowperf.cli", "httpx", "jinja2", "typer", "duckdb",
+        "wowperf.adapters", "wowperf.lab", "wowperf.storage", "wowperf.cli",
+        "httpx", "jinja2", "typer", "duckdb",
     )
 
     assert violations(SOURCE / "domain", banned) == []
@@ -113,8 +114,20 @@ def test_only_the_lab_and_the_composition_root_import_the_lab() -> None:
     assert violations(SOURCE, ("wowperf.lab",), exempt=(SOURCE / "lab", SOURCE / "cli.py")) == []
 
 
-def test_duckdb_is_imported_under_the_lab_only() -> None:
-    assert violations(SOURCE, ("duckdb",), exempt=(SOURCE / "lab",)) == []
+def test_duckdb_is_imported_by_the_components_that_keep_a_base_only() -> None:
+    kept = (SOURCE / "lab", SOURCE / "storage")
+
+    assert violations(SOURCE, ("duckdb",), exempt=kept) == []
+
+
+def test_only_a_component_that_keeps_a_base_and_the_composition_root_import_the_storage() -> None:
+    exempt = (SOURCE / "storage", SOURCE / "lab", SOURCE / "cli.py")
+
+    assert violations(SOURCE, ("wowperf.storage",), exempt=exempt) == []
+
+
+def test_the_storage_knows_none_of_the_components_it_serves() -> None:
+    assert violations(SOURCE / "storage", ("wowperf.lab", "wowperf.cli")) == []
 
 
 def test_the_bucket_s_client_is_imported_by_one_module() -> None:
````

- [ ] **Step 5: See everything pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 8 tests/test_boundaries.py tests/lab/test_store.py tests/lab/test_waiting.py tests/lab/test_judge.py tests/lab/test_database.py tests/lab/test_purge.py tests/lab/test_lab_cli.py`
Expected: all pass.

- [ ] **Step 6: Commit**

`git status --short` must list files under `src/wowperf/` and `tests/` alone; the import changes are too many to name one by one, so stage those two folders.

```bash
git add src/wowperf tests
git commit -F - <<'MESSAGE'
Move the opening of a base out of the lab

A second component is about to keep a base of its own. How a file is opened,
waited for and refused is the same for both, and names nothing of a raid.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 2: One question, shut off

`one_select` now takes the command's name, which its refusals quote.

**Files:**
- Create: `src/wowperf/storage/question.py`
- Modify: `src/wowperf/lab/query.py`, `src/wowperf/cli.py`, and every file that imports a moved name
- Test: `tests/lab/test_query.py`

**Interfaces:**
- Consumes: `.superpowers/move_names.py` of task 1. If it is gone, take it from that task's step 3.
- Produces: `storage.question` with `QueryRefused`, `Answer(columns, rows, cut)`, `Written(rows, columns)`, `Relation(name, is_view, columns, note)`, `one_select(sql: str, command: str) -> str`, `file_format(path)`, `read_answer(con, sql, limit) -> Answer`, `write_answer(con, sql, out) -> Written`, `relations(con, notes, declared) -> tuple[Relation, ...]`. `lab.query.relations(con)` and `functions(con)` stay.

- [ ] **Step 1: Write the module**

````diff
diff --git a/src/wowperf/storage/question.py b/src/wowperf/storage/question.py
new file mode 100644
index 00000000..8b2aecc9
--- /dev/null
+++ b/src/wowperf/storage/question.py
@@ -0,0 +1,142 @@
+# ABOUTME: One read-only question to a base: a single SELECT, its rows printed or written.
+# ABOUTME: Also what a base holds, its tables and its views, for whoever writes the question.
+
+from collections.abc import Collection, Mapping
+from pathlib import Path
+from typing import Any, NamedTuple
+
+import duckdb
+
+from wowperf.storage.database import Column, Connection
+from wowperf.storage.opening import StoreError
+
+FORMATS = {
+    ".csv": "FORMAT csv, HEADER", ".json": "FORMAT json, ARRAY", ".parquet": "FORMAT parquet",
+}
+"""How an answer is written, by the extension of its file."""
+
+
+class QueryRefused(StoreError):
+    """A statement no base is asked, or one it could not answer."""
+
+
+class Answer(NamedTuple):
+    """The first rows of an answer, and whether it held more."""
+
+    columns: tuple[str, ...]
+    rows: list[tuple[Any, ...]]
+    cut: bool
+
+
+class Written(NamedTuple):
+    """An answer written whole to a file: how many rows, and its columns."""
+
+    rows: int
+    columns: tuple[Column, ...]
+
+
+class Relation(NamedTuple):
+    """One table or one view of the base. `note` is empty for a table."""
+
+    name: str
+    is_view: bool
+    note: str
+    columns: tuple[Column, ...]
+
+
+def one_select(sql: str, command: str) -> str:
+    """The statement, or a `QueryRefused`: it takes one, and it only reads.
+
+    DuckDB's own parser says so, and no base is open yet. It counts as a `SELECT` what only
+    reads: `FROM fights`, `WITH`, `VALUES`, `DESCRIBE` and `SUMMARIZE` too.
+    """
+    try:
+        statements = duckdb.extract_statements(sql)
+    except duckdb.Error as error:
+        raise QueryRefused(str(error)) from error
+    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
+        raise QueryRefused(f"{command} runs one statement, a SELECT or a WITH that reads")
+    return sql
+
+
+def file_format(out: Path) -> str:
+    """How to write this file, or a `QueryRefused` naming the extensions there are."""
+    try:
+        return FORMATS[out.suffix.lower()]
+    except KeyError:
+        raise QueryRefused(f"{out} must end in one of {', '.join(FORMATS)}") from None
+
+
+def _confine(con: Connection, out: Path | None = None) -> None:
+    """Leave the connection the base and nothing else of the disk, for good: the statement that
+    follows may come from someone else, and DuckDB reads any file named in a `SELECT`.
+
+    `out` stays open to it, with the file DuckDB writes beside it before taking the place of one
+    already there. So does any folder whoever opened the connection put in `allowed_directories`.
+    A connection confined takes no other setting, this one's included: it answers one question.
+    """
+    if out is not None:
+        allowed = (out, out.with_name(f"tmp_{out.name}"))
+        con.execute("SET allowed_paths = $1", [[path.as_posix() for path in allowed]])
+    con.execute("SET enable_external_access = false")
+    con.execute("SET lock_configuration = true")
+
+
+def read_answer(con: Connection, sql: str, limit: int) -> Answer:
+    """The first `limit` rows of one statement's answer. The connection answers no other."""
+    try:
+        _confine(con)
+        cursor = con.execute(sql)
+        rows = cursor.fetchmany(limit + 1)
+    except duckdb.Error as error:
+        raise QueryRefused(str(error)) from error
+    names = tuple(column[0] for column in cursor.description or ())
+    return Answer(names, rows[:limit], len(rows) > limit)
+
+
+def write_answer(con: Connection, sql: str, out: Path) -> Written:
+    """Write one statement's whole answer to a file, in the format its extension names. The
+    connection answers no other."""
+    options = file_format(out)
+    try:
+        _confine(con, out)
+        answer = con.sql(sql)
+        # The statement is a parameter, never pasted into this one, where a comment or a semicolon
+        # ending it would take the rest.
+        copied = con.execute(
+            f"COPY (FROM query($1)) TO $2 ({options})", [sql, out.as_posix()]
+        ).fetchone()
+    except duckdb.Error as error:
+        raise QueryRefused(str(error)) from error
+    kinds = [str(kind) for kind in answer.types]
+    return Written(copied[0] if copied else 0, tuple(zip(answer.columns, kinds, strict=True)))
+
+
+def relations(
+    con: Connection, notes: Mapping[str, str], declared: Collection[str]
+) -> tuple[Relation, ...]:
+    """Every table, then every view, by name, with its columns in their order. A name `declared`
+    holds is a table, even where a mirror makes it of files, and `notes` says what a view holds.
+    Where the connection made its own of a name the base holds, its own is the one that answers,
+    and the one told."""
+    views = {
+        name
+        for (name,) in con.execute(
+            "SELECT table_name FROM information_schema.tables "
+            "WHERE table_schema = 'main' AND table_type = 'VIEW'"
+        ).fetchall()
+        if name not in declared
+    }
+    columns: dict[str, list[Column]] = {}
+    for name, column, kind in con.execute(
+        "SELECT table_name, column_name, data_type FROM information_schema.columns "
+        "WHERE table_schema = 'main' "
+        "QUALIFY table_catalog = 'temp' "
+        "OR NOT bool_or(table_catalog = 'temp') OVER (PARTITION BY table_name) "
+        "ORDER BY table_name, ordinal_position"
+    ).fetchall():
+        columns.setdefault(name, []).append((column, kind))
+    return tuple(
+        Relation(name, name in views, notes.get(name, ""), tuple(columns[name]))
+        for name in sorted(columns, key=lambda name: (name in views, name))
+    )
````

- [ ] **Step 2: Point every import at it**

Run: `uv run python .superpowers/move_names.py question`, then `uv run ruff check --select I --fix .`

- [ ] **Step 3: Apply what the script cannot do**

````diff
diff --git a/src/wowperf/cli.py b/src/wowperf/cli.py
index 03668b62..2458103f 100644
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -4560,7 +4560,7 @@ def lab_query(
                 raise ValueError(f"{file} is not UTF-8; save it as UTF-8") from error
         # Whatever can be refused without the base is, before it is opened.
         if sql is not None:
-            sql = one_select(sql)
+            sql = one_select(sql, "lab query")
         if out is not None:
             file_format(out)
         with _base_to_ask(data_dir, source) as con:
diff --git a/src/wowperf/lab/query.py b/src/wowperf/lab/query.py
index 12cedc98..bd7b5c0f 100644
--- a/src/wowperf/lab/query.py
+++ b/src/wowperf/lab/query.py
@@ -1,51 +1,16 @@
-# ABOUTME: One read-only question to the lab's base: a single SELECT, its rows printed or written.
-# ABOUTME: Also what the base holds, its tables, its views and its functions, for whoever writes it.
+# ABOUTME: What the lab's base holds, for whoever writes a question to it: its tables and views,
+# ABOUTME: each with its note, and its functions with the columns they answer.
 
-from pathlib import Path
-from typing import Any, NamedTuple
-
-import duckdb
+from typing import NamedTuple
 
 from wowperf.lab import mechanics
 from wowperf.lab.listed_cooldowns import LISTED_NOTE
 from wowperf.lab.questions import MACROS, QUESTION_NOTES
 from wowperf.lab.store import POSITIONS_NOTE, declared_tables
 from wowperf.lab.views import VIEW_NOTES
+from wowperf.storage import question
 from wowperf.storage.database import Column, Connection
-from wowperf.storage.opening import StoreError
-
-FORMATS = {
-    ".csv": "FORMAT csv, HEADER", ".json": "FORMAT json, ARRAY", ".parquet": "FORMAT parquet",
-}
-"""How an answer is written, by the extension of its file."""
-
-
-class QueryRefused(StoreError):
-    """A statement `lab query` does not run, or one the base could not answer."""
-
-
-class Answer(NamedTuple):
-    """The first rows of an answer, and whether it held more."""
-
-    columns: tuple[str, ...]
-    rows: list[tuple[Any, ...]]
-    cut: bool
-
-
-class Written(NamedTuple):
-    """An answer written whole to a file: how many rows, and its columns."""
-
-    rows: int
-    columns: tuple[Column, ...]
-
-
-class Relation(NamedTuple):
-    """One table or one view of the base. `note` is empty for a table."""
-
-    name: str
-    is_view: bool
-    note: str
-    columns: tuple[Column, ...]
+from wowperf.storage.question import Relation
 
 
 class Function(NamedTuple):
@@ -57,74 +22,6 @@ class Function(NamedTuple):
     columns: tuple[Column, ...]
 
 
-def one_select(sql: str) -> str:
-    """The statement, or a `QueryRefused`: it takes one, and it only reads.
-
-    DuckDB's own parser says so, and no base is open yet. It counts as a `SELECT` what only
-    reads: `FROM fights`, `WITH`, `VALUES`, `DESCRIBE` and `SUMMARIZE` too.
-    """
-    try:
-        statements = duckdb.extract_statements(sql)
-    except duckdb.Error as error:
-        raise QueryRefused(str(error)) from error
-    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
-        raise QueryRefused("lab query runs one statement, a SELECT or a WITH that reads")
-    return sql
-
-
-def file_format(out: Path) -> str:
-    """How to write this file, or a `QueryRefused` naming the extensions there are."""
-    try:
-        return FORMATS[out.suffix.lower()]
-    except KeyError:
-        raise QueryRefused(f"{out} must end in one of {', '.join(FORMATS)}") from None
-
-
-def _confine(con: Connection, out: Path | None = None) -> None:
-    """Leave the connection the base and nothing else of the disk, for good: the statement that
-    follows may come from someone else, and DuckDB reads any file named in a `SELECT`.
-
-    `out` stays open to it, with the file DuckDB writes beside it before taking the place of one
-    already there. So does any folder whoever opened the connection put in `allowed_directories`.
-    A connection confined takes no other setting, this one's included: it answers one question.
-    """
-    if out is not None:
-        allowed = (out, out.with_name(f"tmp_{out.name}"))
-        con.execute("SET allowed_paths = $1", [[path.as_posix() for path in allowed]])
-    con.execute("SET enable_external_access = false")
-    con.execute("SET lock_configuration = true")
-
-
-def read_answer(con: Connection, sql: str, limit: int) -> Answer:
-    """The first `limit` rows of one statement's answer. The connection answers no other."""
-    try:
-        _confine(con)
-        cursor = con.execute(sql)
-        rows = cursor.fetchmany(limit + 1)
-    except duckdb.Error as error:
-        raise QueryRefused(str(error)) from error
-    names = tuple(column[0] for column in cursor.description or ())
-    return Answer(names, rows[:limit], len(rows) > limit)
-
-
-def write_answer(con: Connection, sql: str, out: Path) -> Written:
-    """Write one statement's whole answer to a file, in the format its extension names. The
-    connection answers no other."""
-    options = file_format(out)
-    try:
-        _confine(con, out)
-        answer = con.sql(sql)
-        # The statement is a parameter, never pasted into this one, where a comment or a semicolon
-        # ending it would take the rest.
-        copied = con.execute(
-            f"COPY (FROM query($1)) TO $2 ({options})", [sql, out.as_posix()]
-        ).fetchone()
-    except duckdb.Error as error:
-        raise QueryRefused(str(error)) from error
-    kinds = [str(kind) for kind in answer.types]
-    return Written(copied[0] if copied else 0, tuple(zip(answer.columns, kinds, strict=True)))
-
-
 def view_notes() -> dict[str, str]:
     """What each view of the lab holds, the mechanics' views included."""
     notes = {
@@ -136,32 +33,8 @@ def view_notes() -> dict[str, str]:
 
 
 def relations(con: Connection) -> tuple[Relation, ...]:
-    """Every table, then every view, by name, with its columns in their order. A table of the lab
-    is one in the mirror too, where it is made of files (`mirror.py`). Where the connection made its
-    own of a name the base holds, its own is the one that answers, and the one told."""
-    notes = view_notes()
-    declared = declared_tables()
-    views = {
-        name
-        for (name,) in con.execute(
-            "SELECT table_name FROM information_schema.tables "
-            "WHERE table_schema = 'main' AND table_type = 'VIEW'"
-        ).fetchall()
-        if name not in declared
-    }
-    columns: dict[str, list[Column]] = {}
-    for name, column, kind in con.execute(
-        "SELECT table_name, column_name, data_type FROM information_schema.columns "
-        "WHERE table_schema = 'main' "
-        "QUALIFY table_catalog = 'temp' "
-        "OR NOT bool_or(table_catalog = 'temp') OVER (PARTITION BY table_name) "
-        "ORDER BY table_name, ordinal_position"
-    ).fetchall():
-        columns.setdefault(name, []).append((column, kind))
-    return tuple(
-        Relation(name, name in views, notes.get(name, ""), tuple(columns[name]))
-        for name in sorted(columns, key=lambda name: (name in views, name))
-    )
+    """Every table of the lab's base, then every view, by name (`question.relations`)."""
+    return question.relations(con, view_notes(), declared_tables())
 
 
 def functions(con: Connection) -> tuple[Function, ...]:
diff --git a/tests/lab/test_query.py b/tests/lab/test_query.py
index 8aa72050..3a13d82c 100644
--- a/tests/lab/test_query.py
+++ b/tests/lab/test_query.py
@@ -37,7 +37,7 @@ def con(tmp_path: Path) -> Iterator[Connection]:
     ],
 )
 def test_one_statement_that_reads_is_kept_as_written(sql: str) -> None:
-    assert one_select(sql) == sql
+    assert one_select(sql, "lab query") == sql
 
 
 @pytest.mark.parametrize(
@@ -50,12 +50,12 @@ def test_one_statement_that_reads_is_kept_as_written(sql: str) -> None:
 )
 def test_anything_else_is_refused(sql: str) -> None:
     with pytest.raises(QueryRefused, match="one statement, a SELECT or a WITH"):
-        one_select(sql)
+        one_select(sql, "lab query")
 
 
 def test_a_statement_that_does_not_parse_is_refused_in_duckdb_s_words() -> None:
     with pytest.raises(QueryRefused, match="syntax error"):
-        one_select("SELEC 1")
+        one_select("SELEC 1", "lab query")
 
 
 @pytest.mark.parametrize(
@@ -167,7 +167,7 @@ def test_a_question_reads_no_file_beside_the_base(
     (tmp_path / "outside.csv").write_text("secret\nhush\n", encoding="utf-8")
 
     with pytest.raises(QueryRefused, match="Cannot access file") as refused:
-        read_answer(con, one_select(sql.format(folder=tmp_path.as_posix())), limit=5)
+        read_answer(con, one_select(sql.format(folder=tmp_path.as_posix()), "lab query"), limit=5)
 
     assert "hush" not in str(refused.value)
 
@@ -180,7 +180,7 @@ def test_an_answer_written_to_a_file_holds_nothing_read_beside_the_base(
     out = tmp_path / "answer.csv"
 
     with pytest.raises(QueryRefused, match="Cannot access file"):
-        write_answer(con, one_select(sql.format(folder=tmp_path.as_posix())), out)
+        write_answer(con, one_select(sql.format(folder=tmp_path.as_posix()), "lab query"), out)
 
     assert not out.exists()
 
@@ -221,7 +221,7 @@ def test_an_answer_takes_the_place_of_the_one_before(
 def test_whatever_reads_can_be_written_too(con: Connection, tmp_path: Path, sql: str) -> None:
     out = tmp_path / "answer.csv"
 
-    assert write_answer(con, one_select(sql), out).rows == 1
+    assert write_answer(con, one_select(sql, "lab query"), out).rows == 1
 
 
 def test_a_folder_allowed_by_whoever_opened_the_base_stays_readable_alone(tmp_path: Path) -> None:
````

- [ ] **Step 4: See everything pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 8 tests/lab/test_query.py tests/lab/test_mirror.py tests/lab/test_lab_cli.py tests/test_boundaries.py`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf tests
git commit -F - <<'MESSAGE'
Move the one question a base answers out of the lab

The confinement of a statement is a safety rule, and a second base must not
have a second copy of it. The refusal names the command it was asked through.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 3: The raw answers

The lab keeps two sides, ours and other guilds': each is now one `RawFiles` under its own root.

**Files:**
- Create: `src/wowperf/storage/files.py`
- Modify: `src/wowperf/lab/raw_store.py`, and every file that imports a moved name
- Test: `tests/lab/test_raw_store.py`, `tests/lab/test_export.py`

**Interfaces:**
- Consumes: `.superpowers/move_names.py` of task 1. If it is gone, take it from that task's step 3.
- Produces: `storage.files` with `NotInRawStore`, `DamagedRawFile`, `MalformedAnswer`, `RawEntry(query, variables, payload, fetched_at)`, `canonical`, `operation(query) -> str`, `RawFiles(root, *, compressed, remedy, spared)`, `Replay(files, remedy)` and `Recording(files, fetch, now, afresh=None, unless=...)`, the last two called as `source(query, variables)`. `lab.raw_store.RawStore` keeps its methods and gains `files(side) -> RawFiles`; `RecordingSource(store, side, ...)` becomes `Recording(store.files(side), ...)`.

- [ ] **Step 1: Write the module**

````diff
diff --git a/src/wowperf/storage/files.py b/src/wowperf/storage/files.py
new file mode 100644
index 00000000..21aabe21
--- /dev/null
+++ b/src/wowperf/storage/files.py
@@ -0,0 +1,428 @@
+# ABOUTME: Raw answers of Warcraft Logs on disk: one file per stream, by report and by fight.
+# ABOUTME: Replays them to an assembly, and fetches only what is not on disk.
+
+import gzip
+import json
+import zlib
+from collections.abc import Callable, Mapping, Sequence
+from datetime import datetime
+from pathlib import Path
+from typing import Any, NamedTuple, cast
+
+from wowperf.adapters.cache.disk import write_atomically
+from wowperf.adapters.wcl.answers import missing_list
+from wowperf.adapters.wcl.pagination import Execute
+from wowperf.adapters.wcl.queries import RESURRECTS_QUERY, operation_name
+from wowperf.urls import REPORT_CODE
+
+
+class NotInRawStore(LookupError):
+    """A request the raw store holds no response for."""
+
+
+class DamagedRawFile(ValueError):
+    """A raw store file that cannot be read as the store writes them."""
+
+
+class MalformedAnswer(DamagedRawFile):
+    """A raw store file written whole around an answer its reader cannot read. It
+    spoils the fights that read it, and no other."""
+
+
+class RawEntry(NamedTuple):
+    """One request and its response, as the store keeps them."""
+
+    query: str
+    variables: dict[str, Any]
+    payload: dict[str, Any]
+    fetched_at: str
+
+
+def canonical(variables: Mapping[str, Any]) -> str:
+    """One spelling per set of variables, whatever order its keys came in."""
+    return json.dumps(variables, sort_keys=True, separators=(",", ":"))
+
+
+def operation(query: str) -> str:
+    name = operation_name(query)
+    if name is None:
+        raise ValueError(
+            "The raw store files a response under its query's operation name, and this "
+            "query has none"
+        )
+    return name
+
+
+WINDOWED = operation(RESURRECTS_QUERY)
+"""The stream whose request says over which window a fight was fetched: the smallest of those
+asked for over the whole fight. The talents, the report rankings and the aura tables are asked for
+without it, so a stored fight is only as good as what this stream says of it: whoever fetches it
+fetches whole again one whose window is not the fight's, or is not said at all."""
+
+
+def _response(entry: RawEntry) -> dict[str, Any]:
+    return {"variables": entry.variables, "fetched_at": entry.fetched_at, "payload": entry.payload}
+
+
+def well_formed(document: Any) -> bool:
+    """Whether a parsed file holds a query text and its responses, as `_write` lays them out."""
+    if not isinstance(document, dict):
+        return False
+    responses = document.get("responses")
+    return (
+        isinstance(document.get("query"), str)
+        and isinstance(responses, list)
+        and all(
+            isinstance(response, dict)
+            and isinstance(response.get("variables"), dict)
+            and isinstance(response.get("payload"), dict)
+            and isinstance(response.get("fetched_at"), str)
+            for response in responses
+        )
+    )
+
+
+class RawFiles:
+    """`<root>/<report>/[<fight>/]<operation>.json`, one file per stream, and `.json.gz` for each
+    stream `compressed` answers True to: the same document under gzip. One of those still there as
+    plain JSON is read as well, until something is saved to it.
+
+    A request carrying a `fightId` belongs to that fight's directory, and one without belongs to
+    the report's. A file holds one query text and every response fetched for it, in the order they
+    arrived: the pages of a stream, the windows of the healing stream, one aura table per player.
+    Addressed by run rather than by a hash of the query, so that a report can be read or removed
+    by its directory.
+
+    `remedy` is what to do once a damaged file is deleted. `spared` names the files of a fight's
+    directory that hold no answer, which `replace_fight` leaves where they are.
+    """
+
+    def __init__(
+        self,
+        root: Path,
+        *,
+        compressed: Callable[[str], bool],
+        remedy: str,
+        spared: frozenset[str] = frozenset(),
+    ) -> None:
+        self._root = root
+        self._compressed = compressed
+        self._remedy = remedy
+        self._spared = spared
+
+    @property
+    def root(self) -> Path:
+        return self._root
+
+    def damage(self, path: Path, problem: str) -> str:
+        """What is wrong with a stored file, and what to do about it."""
+        return f"The raw store file {path} {problem}. Delete it, then {self._remedy}"
+
+    def file_name(self, operation: str) -> str:
+        """The file one stream is written to."""
+        return f"{operation}.json.gz" if self._compressed(operation) else f"{operation}.json"
+
+    def _kept_in(self, directory: Path, operation: str) -> Path:
+        """The file one stream is read from: the one it is written to, unless a compressed stream
+        is there as plain JSON alone. Where both are, a save stopped before it removed the plain
+        one, and the compressed one holds all it did."""
+        written = directory / self.file_name(operation)
+        plain = directory / f"{operation}.json"
+        return plain if not written.exists() and plain.exists() else written
+
+    def directory(self, report_code: str, fight_id: int | None = None) -> Path:
+        """Where one report is kept, or one of its fights."""
+        # A code read from a board is the API's to choose: refused unless it is one path segment
+        # of a report code's own alphabet, so no path leaves the root.
+        if not REPORT_CODE.fullmatch(report_code):
+            raise ValueError(
+                f"{report_code!r} is not a report code, so it names no directory of the raw store"
+            )
+        report = self._root / report_code
+        return report if fight_id is None else report / str(fight_id)
+
+    def stream_path(self, operation: str, variables: Mapping[str, Any]) -> Path:
+        """The file that holds this request's stream, or that it would be written to."""
+        fight_id = variables.get("fightId")
+        directory = self.directory(
+            str(variables["code"]), None if fight_id is None else int(fight_id)
+        )
+        return self._kept_in(directory, operation)
+
+    def document(self, path: Path) -> dict[str, Any] | None:
+        """One stream's whole file, or None with no file."""
+        if not path.exists():
+            return None
+        raw = path.read_bytes()
+        if path.suffix == ".gz":
+            try:
+                raw = gzip.decompress(raw)
+            except (gzip.BadGzipFile, EOFError, zlib.error) as error:
+                # Not gzip at all, cut short, or a corrupt deflate stream.
+                raise DamagedRawFile(
+                    self.damage(path, f"is not a whole gzip file ({error})")
+                ) from error
+        try:
+            document = json.loads(raw.decode("utf-8"))
+        except ValueError as error:
+            # JSONDecodeError and UnicodeDecodeError both subclass ValueError.
+            raise DamagedRawFile(self.damage(path, f"is not valid JSON ({error})")) from error
+        if not well_formed(document):
+            raise DamagedRawFile(self.damage(path, "does not hold a query text and its responses"))
+        return cast(dict[str, Any], document)
+
+    def write(self, path: Path, query: str, entries: Sequence[RawEntry]) -> None:
+        """Write one file whole, holding these responses and no other."""
+        self._write(path, query, [_response(entry) for entry in entries])
+
+    @staticmethod
+    def _write(path: Path, query: str, responses: list[dict[str, Any]]) -> None:
+        path.parent.mkdir(parents=True, exist_ok=True)
+        document = {"operation": operation(query), "query": query, "responses": responses}
+        text = json.dumps(document)
+        if path.suffix == ".gz":
+            # No timestamp in the header, so the same responses write the same bytes.
+            write_atomically(path, gzip.compress(text.encode("utf-8"), compresslevel=6, mtime=0))
+        else:
+            write_atomically(path, text)
+
+    def _keep(self, path: Path, query: str, responses: list[dict[str, Any]]) -> None:
+        """Write the stream found at `path` under the name it is written to, and only then
+        remove the plain JSON it was found in, where that is another file."""
+        written = path.with_name(self.file_name(operation(query)))
+        self._write(written, query, responses)
+        if path != written:
+            path.unlink()
+
+    def lookup(self, query: str, variables: Mapping[str, Any]) -> dict[str, Any] | None:
+        """The stored answer to exactly this query and these variables, or None.
+
+        A file written for another query text answers nothing: a response to an
+        older selection may lack a field the current one reads. An answer its reader
+        cannot read is refused by the name of its file, whether a load replays it or
+        a fetch is about to complete it: it is on disk, so it would be served again
+        on every run.
+        """
+        path = self.stream_path(operation(query), variables)
+        return self.answer(path, self.document(path), query, variables)
+
+    def answer(
+        self,
+        path: Path,
+        document: Mapping[str, Any] | None,
+        query: str,
+        variables: Mapping[str, Any],
+    ) -> dict[str, Any] | None:
+        """What `lookup` answers, from the stream's file already read."""
+        if document is None or document["query"] != query:
+            return None
+        wanted = canonical(variables)
+        for response in document["responses"]:
+            if canonical(response["variables"]) != wanted:
+                continue
+            payload = cast(dict[str, Any], response["payload"])
+            missing = missing_list(query, payload)
+            if missing is not None:
+                raise MalformedAnswer(
+                    self.damage(path, f"holds an answer without its `{missing}`")
+                )
+            return payload
+        return None
+
+    def save(self, entries: Sequence[RawEntry]) -> None:
+        """Add responses to their streams, each file rewritten whole and atomically.
+
+        A response to a request the stream already answers replaces the stored
+        one, so that saving the same responses twice stores each of them once.
+        """
+        grouped: dict[Path, list[RawEntry]] = {}
+        for entry in entries:
+            path = self.stream_path(operation(entry.query), entry.variables)
+            grouped.setdefault(path, []).append(entry)
+        for path, group in grouped.items():
+            query = group[0].query
+            if any(entry.query != query for entry in group):
+                raise ValueError(f"Two query texts were fetched for one stream, {path.name}")
+            document = self.document(path)
+            stored = document["responses"] if document and document["query"] == query else []
+            fresh = {canonical(entry.variables): _response(entry) for entry in group}
+            kept = [
+                response for response in stored if canonical(response["variables"]) not in fresh
+            ]
+            self._keep(path, query, [*kept, *fresh.values()])
+
+    def replace(self, entry: RawEntry) -> None:
+        """Make this response the stream's only one: for what must be read afresh each run."""
+        path = self.stream_path(operation(entry.query), entry.variables)
+        self._keep(path, entry.query, [_response(entry)])
+
+    def replace_fight(
+        self, report_code: str, fight_id: int, entries: Sequence[RawEntry]
+    ) -> None:
+        """Make these responses the fight's only ones: for a stored fight that does not cover the
+        window its report now gives.
+
+        The stream that says over which window it was fetched goes last, so that a removal
+        stopped partway leaves the old window, or none, and the fight is fetched whole again.
+        """
+        stored = self.directory(report_code, fight_id).iterdir()
+        for path in sorted(stored, key=lambda path: path.name == self.file_name(WINDOWED)):
+            if path.name not in self._spared:
+                path.unlink()
+        self.save(entries)
+
+    def entries(
+        self, report_code: str, fight_id: int | None, operation: str
+    ) -> list[RawEntry] | None:
+        """Every stored response of one stream, in arrival order, or None with no file."""
+        return self.responses(self._kept_in(self.directory(report_code, fight_id), operation))
+
+    def responses(self, path: Path) -> list[RawEntry] | None:
+        """Every response of one file, in arrival order, or None with no file."""
+        document = self.document(path)
+        if document is None:
+            return None
+        return [
+            RawEntry(
+                document["query"],
+                response["variables"],
+                response["payload"],
+                response["fetched_at"],
+            )
+            for response in document["responses"]
+        ]
+
+    def window(self, report_code: str, fight_id: int) -> tuple[float, float] | None:
+        """The start and the end over which a stored fight was fetched, or None where the store
+        does not say. A fight read twice while it grew holds both windows, the first one first."""
+        stored = self.entries(report_code, fight_id, WINDOWED)
+        if not stored:
+            return None
+        return float(stored[0].variables["startTime"]), float(stored[0].variables["endTime"])
+
+    def reports(self) -> tuple[str, ...]:
+        """The code of every report kept here, in order. A directory no code can name is not one."""
+        if not self._root.is_dir():
+            return ()
+        return tuple(
+            sorted(
+                path.name for path in self._root.iterdir()
+                if path.is_dir() and REPORT_CODE.fullmatch(path.name)
+            )
+        )
+
+    def fight_ids(self, report_code: str) -> tuple[int, ...]:
+        """The fights of one report that have a directory, in fight order."""
+        report = self.directory(report_code)
+        if not report.is_dir():
+            return ()
+        fights = (path for path in report.iterdir() if path.is_dir() and path.name.isdigit())
+        return tuple(sorted(int(path.name) for path in fights))
+
+
+class Replay:
+    """A payload source answering from the files alone: it never reaches the network.
+
+    It keeps the last stream it read. A stream's pages are asked for one after another, and its
+    file holds them all: read again for each, the damage done of one kill was unpacked and
+    parsed 33 times. Only the last is kept, since a fight's streams together weigh far more.
+    So one replay is for a store nothing writes to while it reads.
+
+    `remedy` says, for the variables of a request with no answer, what fetches it.
+    """
+
+    def __init__(
+        self, files: RawFiles, remedy: Callable[[Mapping[str, Any]], str] = lambda _: ""
+    ) -> None:
+        self._files = files
+        self._remedy = remedy
+        self._last: tuple[Path, dict[str, Any] | None] | None = None
+
+    def _document(self, path: Path) -> dict[str, Any] | None:
+        if self._last is None or self._last[0] != path:
+            # Let go before the next is read, so that two are never held at once.
+            self._last = None
+            self._last = path, self._files.document(path)
+        return self._last[1]
+
+    def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
+        name = operation(query)
+        path = self._files.stream_path(name, variables)
+        payload = self._files.answer(path, self._document(path), query, variables)
+        if payload is None:
+            raise NotInRawStore(
+                f"{name} {canonical(variables)} is not in the raw store at "
+                f"{path}{self._remedy(variables)}"
+            )
+        return payload
+
+
+class Recording:
+    """A payload source that answers from the store first and fetches the rest.
+
+    What it fetches is held back until `commit`, which rewrites each stream's
+    file whole and atomically, so no file is ever half-written. A fight can
+    still be partly on disk until it is finished, as when a commit fails after
+    writing some of its streams: a later recording over the same store fetches only
+    what is missing.
+
+    `afresh` names a fight, by its report and its fight, whose stored answers are not to be
+    served: `commit` puts what was fetched in their place, and leaves them where nothing was.
+    Once they are replaced, what is stored is what this recording fetched: it is served, and
+    a later commit adds to it.
+
+    `unless` names the queries this recording may do without: one paired with another query is
+    not fetched where the store answers that one over the same variables, and one paired with
+    None never is. It is then `NotInRawStore`, as to a replay. An answer `afresh` sets aside
+    stands for nothing here either.
+    """
+
+    def __init__(
+        self,
+        files: RawFiles,
+        fetch: Execute,
+        now: Callable[[], datetime],
+        afresh: tuple[str, int] | None = None,
+        unless: Mapping[str, str | None] | None = None,
+    ) -> None:
+        self._files = files
+        self._fetch = fetch
+        self._now = now
+        self._afresh = afresh
+        self._unless = dict(unless or {})
+        self._held: list[RawEntry] = []
+
+    def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
+        wanted = canonical(variables)
+        for entry in self._held:
+            if entry.query == query and canonical(entry.variables) == wanted:
+                return entry.payload
+        stored = self._stored(query, variables)
+        if stored is not None:
+            return stored
+        if query in self._unless:
+            instead = self._unless[query]
+            if instead is None or self._stored(instead, variables) is not None:
+                raise NotInRawStore(
+                    f"{operation(query)} {wanted} is not in the raw store, and is not fetched here"
+                )
+        payload = self._fetch(query, variables)
+        fetched_at = self._now().isoformat(timespec="seconds")
+        self._held.append(RawEntry(query, dict(variables), payload, fetched_at))
+        return payload
+
+    def _stored(self, query: str, variables: dict[str, Any]) -> dict[str, Any] | None:
+        if self._afresh is not None and "fightId" in variables:
+            return None
+        return self._files.lookup(query, variables)
+
+    def commit(self) -> int:
+        """Write everything fetched since the last commit; how many responses that was."""
+        if self._afresh is not None and self._held:
+            self._files.replace_fight(*self._afresh, self._held)
+            self._afresh = None
+        else:
+            self._files.save(self._held)
+        written = len(self._held)
+        self._held = []
+        return written
````

- [ ] **Step 2: Point every import at it**

Run: `uv run python .superpowers/move_names.py files`, then `uv run ruff check --select I --fix .`

- [ ] **Step 3: Apply what the script cannot do**

````diff
diff --git a/src/wowperf/lab/raw_store.py b/src/wowperf/lab/raw_store.py
index 9241fe3b..66f8fe99 100644
--- a/src/wowperf/lab/raw_store.py
+++ b/src/wowperf/lab/raw_store.py
@@ -1,19 +1,13 @@
 # ABOUTME: The raid lab's raw store: every API response it fetched, one file per stream.
 # ABOUTME: Replays those responses to the core's assembly, and fetches only what is not on disk.
 
-import gzip
-import json
 import shutil
-import zlib
 from collections.abc import Callable, Mapping, Sequence
 from datetime import UTC, datetime
 from pathlib import Path
-from typing import Any, Literal, NamedTuple, cast
+from typing import Any, Literal
 
-from wowperf.adapters.cache.disk import write_atomically
-from wowperf.adapters.wcl.answers import missing_list
 from wowperf.adapters.wcl.errors import WclError
-from wowperf.adapters.wcl.pagination import Execute
 from wowperf.adapters.wcl.queries import (
     AURA_TABLE_QUERY,
     CASTS_QUERY,
@@ -25,10 +19,8 @@ from wowperf.adapters.wcl.queries import (
     HEALING_QUERY,
     PLAYER_BUFFS_QUERY,
     PLAYER_DETAILS_QUERY,
-    RESURRECTS_QUERY,
-    operation_name,
 )
-from wowperf.urls import REPORT_CODE
+from wowperf.storage.files import DamagedRawFile, RawEntry, RawFiles, Replay, operation
 
 Side = Literal["ours", "others"]
 SIDES: tuple[Side, ...] = ("ours", "others")
@@ -50,55 +42,18 @@ Kept = Side | Literal["boards"]
 """What a file was kept for: a report of ours, another guild's, or a draw of a kill board."""
 
 
-class NotInRawStore(LookupError):
-    """A request the raw store holds no response for."""
-
-
-class DamagedRawFile(ValueError):
-    """A raw store file that cannot be read as the store writes them."""
-
-
-class MalformedAnswer(DamagedRawFile):
-    """A raw store file written whole around an answer the lab cannot read. It spoils the
-    pulls that read it, and no other."""
-
-
-class RawEntry(NamedTuple):
-    """One request and its response, as the store keeps them."""
-
-    query: str
-    variables: dict[str, Any]
-    payload: dict[str, Any]
-    fetched_at: str
-
-
-def canonical(variables: Mapping[str, Any]) -> str:
-    """One spelling per set of variables, whatever order its keys came in."""
-    return json.dumps(variables, sort_keys=True, separators=(",", ":"))
-
-
-def _operation(query: str) -> str:
-    name = operation_name(query)
-    if name is None:
-        raise ValueError(
-            "The raw store files a response under its query's operation name, and this "
-            "query has none"
-        )
-    return name
-
-
 COMPRESSED = frozenset(
     {
-        _operation(AURA_TABLE_QUERY),
-        _operation(CASTS_QUERY),
-        _operation(DAMAGE_DONE_QUERY),
-        _operation(DAMAGE_DONE_PLACES_QUERY),
-        _operation(DAMAGE_TAKEN_POSITIONS_QUERY),
-        _operation(DAMAGE_TAKEN_QUERY),
-        _operation(ENEMY_DEBUFFS_QUERY),
-        _operation(HEALING_QUERY),
-        _operation(PLAYER_BUFFS_QUERY),
-        _operation(PLAYER_DETAILS_QUERY),
+        operation(AURA_TABLE_QUERY),
+        operation(CASTS_QUERY),
+        operation(DAMAGE_DONE_QUERY),
+        operation(DAMAGE_DONE_PLACES_QUERY),
+        operation(DAMAGE_TAKEN_POSITIONS_QUERY),
+        operation(DAMAGE_TAKEN_QUERY),
+        operation(ENEMY_DEBUFFS_QUERY),
+        operation(HEALING_QUERY),
+        operation(PLAYER_BUFFS_QUERY),
+        operation(PLAYER_DETAILS_QUERY),
     }
 )
 """The streams kept under gzip. The damage-done stream, 36.8 MB as JSON and 1.9 MB
@@ -119,49 +74,11 @@ may hold either file of one: both are read (`_kept_in`), and `lab compress` turn
 into the others."""
 
 
-WINDOWED = _operation(RESURRECTS_QUERY)
-"""The stream whose request says over which window a pull was fetched: the smallest of those
-asked for over the whole pull. The talents, the report rankings and the aura tables are asked for
-without it, so a stored pull is only as good as what this stream says of it: the provisioner
-fetches whole again one whose window is not the fight's, or is not said at all."""
-
-
 def file_name(operation: str) -> str:
     """The file one stream is written to: `<operation>.json`, or `.json.gz` when compressed."""
     return f"{operation}.json.gz" if operation in COMPRESSED else f"{operation}.json"
 
 
-def _kept_in(directory: Path, operation: str) -> Path:
-    """The file one stream is read from: the one it is written to, unless a compressed stream
-    is there as plain JSON alone. Where both are, a save stopped before it removed the plain
-    one, and the compressed one holds all it did."""
-    written = directory / file_name(operation)
-    plain = directory / f"{operation}.json"
-    return plain if not written.exists() and plain.exists() else written
-
-
-def _response(entry: RawEntry) -> dict[str, Any]:
-    return {"variables": entry.variables, "fetched_at": entry.fetched_at, "payload": entry.payload}
-
-
-def well_formed(document: Any) -> bool:
-    """Whether a parsed file holds a query text and its responses, as `_write` lays them out."""
-    if not isinstance(document, dict):
-        return False
-    responses = document.get("responses")
-    return (
-        isinstance(document.get("query"), str)
-        and isinstance(responses, list)
-        and all(
-            isinstance(response, dict)
-            and isinstance(response.get("variables"), dict)
-            and isinstance(response.get("payload"), dict)
-            and isinstance(response.get("fetched_at"), str)
-            for response in responses
-        )
-    )
-
-
 # `lab provision` files a report as ours, so it is the remedy on our side alone: named for
 # another guild's file, it would file that guild's kill as one of ours.
 REMEDIES: dict[Kept, str] = {
@@ -174,180 +91,64 @@ REMEDIES: dict[Kept, str] = {
 }
 
 
-def _damage(kept: Kept, path: Path, problem: str) -> str:
-    """What is wrong with a stored file, and what to do about it."""
-    return f"The raw store file {path} {problem}. Delete it, then {REMEDIES[kept]}"
-
-
 class RawStore:
-    """`<root>/<side>/<report>/[<fight>/]<operation>.json`, one file per stream.
-
-    The streams `COMPRESSED` names are written to `<operation>.json.gz` instead, the same
-    document under gzip. One still there as plain JSON is read as well, until something is
-    saved to it or `lab compress` converts it.
-
-    A request carrying a `fightId` belongs to that pull's directory, and one
-    without belongs to the report's. A file holds one query text and every
-    response fetched for it, in the order they arrived: the pages of a stream,
-    the windows of the healing stream, one aura table per player. Addressed by
-    run rather than by a hash of the query, so that a night, a guild or a boss
-    can be read or purged by its directory (design section 6.1).
+    """`<root>/<side>/<report>/[<fight>/]<operation>.json`, one file per stream: the files of
+    `storage/files.py` on each side, and under `others/` the draws of the kill boards.
+
+    The streams `COMPRESSED` names are written under gzip. A night, a guild or a boss can be read
+    or purged by its directory (design section 6.1).
     """
 
     def __init__(self, root: Path) -> None:
         self._root = root
+        places: dict[Kept, Path] = {
+            "ours": root / "ours", "others": root / "others", BOARDS: root / "others" / BOARDS
+        }
+        self._files = {
+            kept: RawFiles(
+                place, compressed=COMPRESSED.__contains__, remedy=REMEDIES[kept],
+                spared=frozenset({APART}),
+            )
+            for kept, place in places.items()
+        }
 
     @property
     def root(self) -> Path:
         return self._root
 
+    def files(self, side: Side) -> RawFiles:
+        """One side's files, for what replays or records them."""
+        return self._files[side]
+
     def directory(self, side: Side, report_code: str, fight_id: int | None = None) -> Path:
         """Where one report is kept, or one of its pulls."""
-        # A code read from a kill board is the API's to choose: refused unless it is one
-        # path segment of a report code's own alphabet, so no path leaves `<root>/<side>/`.
-        if not REPORT_CODE.fullmatch(report_code):
-            raise ValueError(
-                f"{report_code!r} is not a report code, so it names no directory of the raw store"
-            )
-        report = self._root / side / report_code
-        return report if fight_id is None else report / str(fight_id)
+        return self._files[side].directory(report_code, fight_id)
 
     def stream_path(self, side: Side, operation: str, variables: Mapping[str, Any]) -> Path:
         """The file that holds this request's stream, or that it would be written to."""
-        fight_id = variables.get("fightId")
-        directory = self.directory(
-            side, str(variables["code"]), None if fight_id is None else int(fight_id)
-        )
-        return _kept_in(directory, operation)
-
-    @staticmethod
-    def _read(kept: Kept, path: Path) -> dict[str, Any] | None:
-        if not path.exists():
-            return None
-        raw = path.read_bytes()
-        if path.suffix == ".gz":
-            try:
-                raw = gzip.decompress(raw)
-            except (gzip.BadGzipFile, EOFError, zlib.error) as error:
-                # Not gzip at all, cut short, or a corrupt deflate stream.
-                raise DamagedRawFile(
-                    _damage(kept, path, f"is not a whole gzip file ({error})")
-                ) from error
-        try:
-            document = json.loads(raw.decode("utf-8"))
-        except ValueError as error:
-            # JSONDecodeError and UnicodeDecodeError both subclass ValueError.
-            raise DamagedRawFile(
-                _damage(kept, path, f"is not valid JSON ({error})")
-            ) from error
-        if not well_formed(document):
-            raise DamagedRawFile(
-                _damage(kept, path, "does not hold a query text and its responses")
-            )
-        return cast(dict[str, Any], document)
-
-    @staticmethod
-    def _write(path: Path, query: str, responses: list[dict[str, Any]]) -> None:
-        path.parent.mkdir(parents=True, exist_ok=True)
-        document = {"operation": _operation(query), "query": query, "responses": responses}
-        text = json.dumps(document)
-        if path.suffix == ".gz":
-            # No timestamp in the header, so the same responses write the same bytes.
-            write_atomically(path, gzip.compress(text.encode("utf-8"), compresslevel=6, mtime=0))
-        else:
-            write_atomically(path, text)
-
-    def _keep(self, path: Path, query: str, responses: list[dict[str, Any]]) -> None:
-        """Write the stream found at `path` under the name it is written to, and only then
-        remove the plain JSON it was found in, where that is another file."""
-        written = path.with_name(file_name(_operation(query)))
-        self._write(written, query, responses)
-        if path != written:
-            path.unlink()
+        return self._files[side].stream_path(operation, variables)
 
     def lookup(
         self, side: Side, query: str, variables: Mapping[str, Any]
     ) -> dict[str, Any] | None:
-        """The stored answer to exactly this query and these variables, or None.
-
-        A file written for another query text answers nothing: a response to an
-        older selection may lack a field the current one reads. An answer the lab
-        cannot read is refused by the name of its file, whether a load replays it or
-        a provision is about to fetch what is missing: it is on disk, so it would be
-        served again on every run.
-        """
-        path = self.stream_path(side, _operation(query), variables)
-        return self.answer(side, path, self.document(side, path), query, variables)
-
-    def document(self, side: Side, path: Path) -> dict[str, Any] | None:
-        """One stream's whole file, or None with no file."""
-        return self._read(side, path)
-
-    @staticmethod
-    def answer(
-        side: Side,
-        path: Path,
-        document: Mapping[str, Any] | None,
-        query: str,
-        variables: Mapping[str, Any],
-    ) -> dict[str, Any] | None:
-        """What `lookup` answers, from the stream's file already read."""
-        if document is None or document["query"] != query:
-            return None
-        wanted = canonical(variables)
-        for response in document["responses"]:
-            if canonical(response["variables"]) != wanted:
-                continue
-            payload = cast(dict[str, Any], response["payload"])
-            missing = missing_list(query, payload)
-            if missing is not None:
-                raise MalformedAnswer(
-                    _damage(side, path, f"holds an answer without its `{missing}`")
-                )
-            return payload
-        return None
+        """The stored answer to exactly this query and these variables, or None
+        (`RawFiles.lookup`)."""
+        return self._files[side].lookup(query, variables)
 
     def save(self, side: Side, entries: Sequence[RawEntry]) -> None:
-        """Add responses to their streams, each file rewritten whole and atomically.
-
-        A response to a request the stream already answers replaces the stored
-        one, so that saving the same responses twice stores each of them once.
-        """
-        grouped: dict[Path, list[RawEntry]] = {}
-        for entry in entries:
-            path = self.stream_path(side, _operation(entry.query), entry.variables)
-            grouped.setdefault(path, []).append(entry)
-        for path, group in grouped.items():
-            query = group[0].query
-            if any(entry.query != query for entry in group):
-                raise ValueError(f"Two query texts were fetched for one stream, {path.name}")
-            document = self._read(side, path)
-            stored = document["responses"] if document and document["query"] == query else []
-            fresh = {canonical(entry.variables): _response(entry) for entry in group}
-            kept = [
-                response for response in stored if canonical(response["variables"]) not in fresh
-            ]
-            self._keep(path, query, [*kept, *fresh.values()])
+        """Add responses to their streams (`RawFiles.save`)."""
+        self._files[side].save(entries)
 
     def replace_pull(
         self, side: Side, report_code: str, fight_id: int, entries: Sequence[RawEntry]
     ) -> None:
-        """Make these responses the pull's only ones: for a stored pull that does not cover its
-        fight.
-
-        The stream that says over which window it was fetched goes last, so that a removal
-        stopped partway leaves the old window, or none, and the pull is fetched whole again.
-        """
-        stored = self.directory(side, report_code, fight_id).iterdir()
-        for path in sorted(stored, key=lambda path: path.name == file_name(WINDOWED)):
-            if path.name != APART:
-                path.unlink()
-        self.save(side, entries)
+        """Make these responses the pull's only ones (`RawFiles.replace_fight`). The mark that
+        keeps a kill out of the comparisons stays."""
+        self._files[side].replace_fight(report_code, fight_id, entries)
 
     def replace(self, side: Side, entry: RawEntry) -> None:
         """Make this response the stream's only one: for what must be read afresh each run."""
-        path = self.stream_path(side, _operation(entry.query), entry.variables)
-        self._keep(path, entry.query, [_response(entry)])
+        self._files[side].replace(entry)
 
     def set_apart(self, report_code: str, fight_id: int, apart: bool) -> None:
         """Keep another guild's kill out of what our nights are read against, or let it in. A
@@ -366,29 +167,14 @@ class RawStore:
         self, side: Side, report_code: str, fight_id: int
     ) -> tuple[float, float] | None:
         """The start and the end over which a stored pull was fetched, or None where the store
-        does not say. A pull read twice while it grew holds both windows, the first one first."""
-        stored = self.entries(side, report_code, fight_id, WINDOWED)
-        if not stored:
-            return None
-        return float(stored[0].variables["startTime"]), float(stored[0].variables["endTime"])
+        does not say."""
+        return self._files[side].window(report_code, fight_id)
 
     def entries(
         self, side: Side, report_code: str, fight_id: int | None, operation: str
     ) -> list[RawEntry] | None:
         """Every stored response of one stream, in arrival order, or None with no file."""
-        path = _kept_in(self.directory(side, report_code, fight_id), operation)
-        document = self._read(side, path)
-        if document is None:
-            return None
-        return [
-            RawEntry(
-                document["query"],
-                response["variables"],
-                response["payload"],
-                response["fetched_at"],
-            )
-            for response in document["responses"]
-        ]
+        return self._files[side].entries(report_code, fight_id, operation)
 
     def draw_directory(self, encounter_id: int, difficulty: int, drawn_at: datetime) -> Path:
         """`others/boards/<encounter>-<difficulty>/<start>/`, one directory per draw of one
@@ -416,7 +202,7 @@ class RawStore:
         found = False
         # The smallest first: an earlier answer is found without opening the streams.
         for path in sorted(paths, key=lambda each: each.stat().st_size):
-            document = self._read("others", path)
+            document = self._files["others"].document(path)
             for response in () if document is None else document["responses"]:
                 if datetime.fromisoformat(response["fetched_at"]) <= moment:
                     return False
@@ -493,7 +279,7 @@ class RawStore:
         path = self.draw_directory(encounter_id, difficulty, drawn_at) / f"{name}.json"
         if path.exists():
             raise FileExistsError(f"The draw file {path} exists, and a draw is never replaced")
-        self._write(path, query, [_response(entry) for entry in entries])
+        self._files[BOARDS].write(path, query, entries)
         return path
 
     def board_pages(self, read: Callable[[dict[str, Any]], object]) -> list[RawEntry]:
@@ -509,7 +295,7 @@ class RawStore:
                 read(page.payload)
             except WclError as error:
                 problem = f"holds a kill board page the lab cannot read ({error})"
-                raise DamagedRawFile(_damage(BOARDS, path, problem)) from error
+                raise DamagedRawFile(self._files[BOARDS].damage(path, problem)) from error
         return [page for _, page in pages]
 
     def board_zones(self) -> list[RawEntry]:
@@ -522,153 +308,27 @@ class RawStore:
         file it is in."""
         entries: list[tuple[Path, RawEntry]] = []
         for path in sorted((self._root / "others" / BOARDS).glob(f"*/*/{name}")):
-            document = self._read(BOARDS, path)
-            if document is None:
-                continue
-            entries.extend(
-                (
-                    path,
-                    RawEntry(
-                        document["query"],
-                        response["variables"],
-                        response["payload"],
-                        response["fetched_at"],
-                    ),
-                )
-                for response in document["responses"]
-            )
+            entries.extend((path, each) for each in self._files[BOARDS].responses(path) or ())
         return entries
 
     def reports(self, side: Side) -> tuple[str, ...]:
         """The code of every report kept on this side, in order. The kill boards' draws, kept
         beside the other guilds' reports, are not one, nor is a directory no code can name."""
-        directory = self._root / side
-        if not directory.is_dir():
-            return ()
-        return tuple(
-            sorted(
-                path.name
-                for path in directory.iterdir()
-                if path.is_dir() and path.name != BOARDS and REPORT_CODE.fullmatch(path.name)
-            )
-        )
+        return tuple(code for code in self._files[side].reports() if code != BOARDS)
 
     def fight_ids(self, side: Side, report_code: str) -> tuple[int, ...]:
         """The pulls of one report that have a directory, in fight order."""
-        report = self.directory(side, report_code, None)
-        if not report.is_dir():
-            return ()
-        pulls = (path for path in report.iterdir() if path.is_dir() and path.name.isdigit())
-        return tuple(sorted(int(path.name) for path in pulls))
+        return self._files[side].fight_ids(report_code)
 
 
-class ReplaySource:
-    """A payload source answering from the raw store alone: it never reaches the network.
-
-    It keeps the last stream it read. A stream's pages are asked for one after another, and its
-    file holds them all: read again for each, the damage done of one kill was unpacked and
-    parsed 33 times. Only the last is kept, since a pull's streams together weigh far more.
-    So one replay is for a store nothing writes to while it reads.
-    """
+class ReplaySource(Replay):
+    """One side of the raw store as a payload source, which never reaches the network."""
 
     def __init__(self, store: RawStore, side: Side) -> None:
-        self._store = store
-        self._side = side
-        self._last: tuple[Path, dict[str, Any] | None] | None = None
-
-    def _document(self, path: Path) -> dict[str, Any] | None:
-        if self._last is None or self._last[0] != path:
-            # Let go before the next is read, so that two are never held at once.
-            self._last = None
-            self._last = path, self._store.document(self._side, path)
-        return self._last[1]
-
-    def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
-        operation = _operation(query)
-        path = self._store.stream_path(self._side, operation, variables)
-        payload = self._store.answer(self._side, path, self._document(path), query, variables)
-        if payload is None:
-            # `lab provision` files a report as ours, so it is the remedy on our side alone:
-            # named for another guild's kill, it would file that kill as one of ours.
-            remedy = (
-                f"; `wowperf lab provision {variables['code']}` fetches it, and spends quota"
-                if self._side == "ours"
-                else ""
-            )
-            raise NotInRawStore(
-                f"{operation} {canonical(variables)} is not in the raw store at {path}{remedy}"
-            )
-        return payload
-
+        # `lab provision` files a report as ours, so it is the remedy on our side alone:
+        # named for another guild's kill, it would file that kill as one of ours.
+        super().__init__(store.files(side), _provision_it if side == "ours" else lambda _: "")
 
-class Recording:
-    """A payload source that answers from the store first and fetches the rest.
 
-    What it fetches is held back until `commit`, which rewrites each stream's
-    file whole and atomically, so no file is ever half-written. A pull can
-    still be partly on disk until it is finished, as when a commit fails after
-    writing some of its streams: a later recording over the same store fetches only
-    what is missing.
-
-    `afresh` names a pull, by its report and its fight, whose stored answers are not to be
-    served: `commit` puts what was fetched in their place, and leaves them where nothing was.
-    Once they are replaced, what is stored is what this recording fetched: it is served, and
-    a later commit adds to it.
-
-    `unless` names the queries this recording may do without: one paired with another query is
-    not fetched where the store answers that one over the same variables, and one paired with
-    None never is. It is then `NotInRawStore`, as to a replay. An answer `afresh` sets aside
-    stands for nothing here either.
-    """
-
-    def __init__(
-        self,
-        store: RawStore,
-        side: Side,
-        fetch: Execute,
-        now: Callable[[], datetime],
-        afresh: tuple[str, int] | None = None,
-        unless: Mapping[str, str | None] | None = None,
-    ) -> None:
-        self._store = store
-        self._side = side
-        self._fetch = fetch
-        self._now = now
-        self._afresh = afresh
-        self._unless = dict(unless or {})
-        self._held: list[RawEntry] = []
-
-    def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
-        wanted = canonical(variables)
-        for entry in self._held:
-            if entry.query == query and canonical(entry.variables) == wanted:
-                return entry.payload
-        stored = self._stored(query, variables)
-        if stored is not None:
-            return stored
-        if query in self._unless:
-            instead = self._unless[query]
-            if instead is None or self._stored(instead, variables) is not None:
-                raise NotInRawStore(
-                    f"{_operation(query)} {wanted} is not in the raw store, and is not fetched here"
-                )
-        payload = self._fetch(query, variables)
-        fetched_at = self._now().isoformat(timespec="seconds")
-        self._held.append(RawEntry(query, dict(variables), payload, fetched_at))
-        return payload
-
-    def _stored(self, query: str, variables: dict[str, Any]) -> dict[str, Any] | None:
-        if self._afresh is not None and "fightId" in variables:
-            return None
-        return self._store.lookup(self._side, query, variables)
-
-    def commit(self) -> int:
-        """Write everything fetched since the last commit; how many responses that was."""
-        if self._afresh is not None and self._held:
-            self._store.replace_pull(self._side, *self._afresh, self._held)
-            self._afresh = None
-        else:
-            self._store.save(self._side, self._held)
-        written = len(self._held)
-        self._held = []
-        return written
+def _provision_it(variables: Mapping[str, Any]) -> str:
+    return f"; `wowperf lab provision {variables['code']}` fetches it, and spends quota"
diff --git a/tests/lab/test_export.py b/tests/lab/test_export.py
index 26cc8959..de6c0b76 100644
--- a/tests/lab/test_export.py
+++ b/tests/lab/test_export.py
@@ -512,10 +512,10 @@ def fetched_again(lab: Path, when: datetime) -> None:
     raw = RawStore(lab / "raw")
     for code in raw.reports("others"):
         for path in (lab / "raw" / "others" / code).rglob("*.json*"):
-            document = raw.document("others", path)
-            assert document is not None
-            responses = [{**each, "fetched_at": when.isoformat()} for each in document["responses"]]
-            raw._write(path, document["query"], responses)
+            kept = raw.files("others").responses(path)
+            assert kept
+            dated = [each._replace(fetched_at=when.isoformat()) for each in kept]
+            raw.files("others").write(path, kept[0].query, dated)
     for _, directory in raw.draw_directories():
         for draw in directory.iterdir():
             draw.rename(directory / when.strftime("%Y%m%dT%H%M%S%fZ"))
diff --git a/tests/lab/test_raw_store.py b/tests/lab/test_raw_store.py
index fd54c6cb..80b414d3 100644
--- a/tests/lab/test_raw_store.py
+++ b/tests/lab/test_raw_store.py
@@ -169,7 +169,7 @@ def test_an_answer_set_aside_does_not_stand_in_for_another(tmp_path: Path) -> No
 
 def test_a_request_repeated_before_commit_reaches_the_network_once(tmp_path: Path) -> None:
     network = Network()
-    source = Recording(RawStore(tmp_path), "ours", network, lambda: WHEN)
+    source = Recording(RawStore(tmp_path).files("ours"), network, lambda: WHEN)
 
     source(CASTS, PULL)
     source(CASTS, PULL)
@@ -637,7 +637,7 @@ def test_a_plain_stream_outlives_a_save_that_could_not_be_written(
     def refuse(path: Path, content: str | bytes) -> None:
         raise OSError("No space left on device")
 
-    monkeypatch.setattr("wowperf.lab.raw_store.write_atomically", refuse)
+    monkeypatch.setattr("wowperf.storage.files.write_atomically", refuse)
     with pytest.raises(OSError):
         store.save("ours", [entry(CASTS, {**PULL, "startTime": 1500.0}, 2)])
 
````

- [ ] **Step 4: See everything pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 8 tests/lab/test_raw_store.py tests/lab/test_export.py tests/lab/test_compress.py tests/lab/test_provision.py tests/lab/test_store.py`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf tests
git commit -F - <<'MESSAGE'
Move the raw answers of a report out of the lab

The files, their compression, their replay and their recording say nothing of
a raid. The two sides, ours and other guilds', stay the lab's.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 4: The point budget

What a raid pull should cost stays in the lab; how a run is held to its points leaves it.

**Files:**
- Create: `src/wowperf/storage/budget.py`
- Modify: `src/wowperf/lab/provision.py`, `src/wowperf/lab/ceiling.py`, and every file that imports a moved name
- Test: `tests/lab/test_provision.py`, `tests/lab/test_ceiling.py`

**Interfaces:**
- Consumes: `.superpowers/move_names.py` of task 1. If it is gone, take it from that task's step 3.
- Produces: `storage.budget` with `DEFAULT_RESERVE`, `IN_HAND`, `DEAREST_REQUEST`, `CeilingReached`, the protocols `Client` and `Metered`, `Capped(client, most)`, `spent(client)`, `points_left(client)`, `fetching(client) -> Execute`, `seconds_to_reset(reading)`, `wait_for_reserve(client, reserve, sleep, say)` and `record_fight(client, source, fight_id, ask, sleep, say) -> int` (was `record_pull`). `lab.ceiling` keeps the lab's estimates.

- [ ] **Step 1: Write the module**

````diff
diff --git a/src/wowperf/storage/budget.py b/src/wowperf/storage/budget.py
new file mode 100644
index 00000000..1d573970
--- /dev/null
+++ b/src/wowperf/storage/budget.py
@@ -0,0 +1,182 @@
+# ABOUTME: What a run may spend of the hourly points: a share left for others, and a ceiling.
+# ABOUTME: Refuses a request once what is left might not pay for it, the closing read included.
+
+import math
+from collections.abc import Callable
+from typing import Any, Protocol
+
+from wowperf.adapters.wcl.answers import require_lists
+from wowperf.adapters.wcl.client import (
+    CYCLE_SECONDS,
+    RESET_MARGIN_SECONDS,
+    RateLimit,
+    RateLimitExceeded,
+)
+from wowperf.adapters.wcl.cost import CostLedger
+from wowperf.adapters.wcl.errors import WclError
+from wowperf.adapters.wcl.loadouts import listed_players
+from wowperf.adapters.wcl.pagination import Execute
+from wowperf.adapters.wcl.queries import PLAYER_DETAILS_QUERY
+from wowperf.adapters.wcl.repository import require_report
+from wowperf.storage.files import Recording
+
+DEFAULT_RESERVE = 0.2
+"""Share of the hourly budget a long fetch leaves unspent: 720 of 3600
+(design `2026-12-19-raid-lab-design.md` section 7.3).
+
+It keeps a command run by hand possible while a night or a character's keys are being fetched."""
+
+DEAREST_REQUEST = 3.5
+"""What one request may cost at most: the dearest page of events on record cost 3.3 (design
+`2026-12-29-lab-strat-queries-design.md` section 4)."""
+
+IN_HAND = 8.0
+"""Points a run under a ceiling keeps in hand. A request is priced by the next one's answer, so
+two may be unpaid for when a third is judged, and the closing quota read costs 1 more."""
+
+
+class CeilingReached(Exception):
+    """A request not sent, since what is left of a run's ceiling might not pay for it. It is no
+    `WclError`: nothing refused the fight it was for."""
+
+
+class Client(Protocol):
+    """What fetching a pull asks of a client: its answers, and its latest quota reading."""
+
+    def execute(
+        self, query: str, variables: dict[str, Any] | None = None
+    ) -> dict[str, Any]: ...
+
+    @property
+    def last_quota(self) -> RateLimit | None: ...
+
+
+class Metered(Client, Protocol):
+    """A client that also says what each of its queries cost, and how many are not told yet."""
+
+    @property
+    def costs(self) -> CostLedger: ...
+
+    @property
+    def unread(self) -> int: ...
+
+
+def spent(client: Metered) -> float:
+    """What a run has spent, over every hour it ran through. The last query before each reset
+    has no price of its own, so it counts for the dearest there is, and so does each request
+    whose answer carried no reading, until one comes: whether a failed one is charged is not
+    known. The counter is the API client's, not the run's: what anything else spends on it
+    meanwhile is in here too."""
+    ledger = client.costs
+    unpriced = ledger.resets() + client.unread
+    return sum(cost.points for cost in ledger.costs()) + unpriced * DEAREST_REQUEST
+
+
+class Capped:
+    """A client that sends no request once less than `IN_HAND` points are left of `most`.
+
+    A request is judged once, and the client may send it again after a timeout or a server error:
+    the ceiling can be passed by what those retries cost, if they are charged at all."""
+
+    def __init__(self, client: Metered, most: float) -> None:
+        self._client = client
+        self.most = most
+
+    @property
+    def left(self) -> float:
+        return self.most - spent(self._client)
+
+    @property
+    def last_quota(self) -> RateLimit | None:
+        return self._client.last_quota
+
+    def execute(self, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
+        if self.left < IN_HAND:
+            raise CeilingReached(
+                f"--max-points {self.most:g} is reached: {spent(self._client):.2f} points "
+                f"are spent, and {IN_HAND:g} are kept in hand for what is not yet counted"
+            )
+        return self._client.execute(query, variables)
+
+
+def points_left(client: Client) -> float:
+    """What a client may still spend: no end of points where nothing caps it."""
+    return client.left if isinstance(client, Capped) else math.inf
+
+
+def fetching(client: Client) -> Execute:
+    """The network as a payload source, refusing a null report or a malformed answer before it
+    is stored: every later run reads the raw store first, so one kept would be read for ever."""
+
+    def fetch(query: str, variables: dict[str, Any]) -> dict[str, Any]:
+        payload = client.execute(query, variables)
+        require_report(payload, variables)
+        require_lists(query, variables, payload)
+        if query == PLAYER_DETAILS_QUERY and not listed_players(payload):
+            raise WclError(
+                f"Warcraft Logs answered PlayerDetails for fight {variables['fightId']} without "
+                "any player; the answer was not stored, so the next run asks for it again"
+            )
+        return payload
+
+    return fetch
+
+
+def seconds_to_reset(reading: RateLimit | None) -> float:
+    """How long to wait for the reset a reading names, past it by the client's margin.
+
+    With no reading to count from, a whole cycle: the one wait sure to cross a
+    reset, as `WclClient` itself reasons. Takes the reading rather than the
+    client, so a caller that has just judged one reading waits on that same one.
+    """
+    remaining = float(reading.points_reset_in) if reading is not None else CYCLE_SECONDS
+    return remaining + RESET_MARGIN_SECONDS
+
+
+def wait_for_reserve(
+    client: Client,
+    reserve: float,
+    sleep: Callable[[float], None],
+    say: Callable[[str], None],
+) -> None:
+    """Wait for the reset when the hour's spend has reached the reserve, and say so."""
+    reading = client.last_quota
+    if reading is None:
+        return
+    if reading.points_spent_this_hour < reading.limit_per_hour * (1 - reserve):
+        return
+    seconds = seconds_to_reset(reading)
+    say(
+        f"{reading.points_spent_this_hour:.0f} of {reading.limit_per_hour} points spent this "
+        f"hour, the {reserve:.0%} reserve reached; waiting {seconds:.0f} s for the reset."
+    )
+    sleep(seconds)
+
+
+def record_fight(
+    client: Client,
+    source: Recording,
+    fight_id: int,
+    ask: Callable[[], object],
+    sleep: Callable[[float], None],
+    say: Callable[[str], None],
+) -> int:
+    """Ask for what a fight needs through its recording, commit what arrived, and say how many
+    answers that was. Refused for quota, it waits for the reset and asks once more."""
+    try:
+        try:
+            ask()
+        except RateLimitExceeded:
+            seconds = seconds_to_reset(client.last_quota)
+            say(
+                f"Fight {fight_id} was refused for quota; waiting {seconds:.0f} s for the "
+                "reset, then fetching what is still missing."
+            )
+            sleep(seconds)
+            ask()
+    finally:
+        # Committed even when the fight failed: what arrived was paid for. The
+        # loader says what such a fight lacks, and the next run completes it.
+        count = source.commit()
+    say(f"Fight {fight_id}: {count} responses fetched.")
+    return count
````

- [ ] **Step 2: Point every import at it**

Run: `uv run python .superpowers/move_names.py budget`, then `uv run ruff check --select I --fix .`

- [ ] **Step 3: Apply what the script cannot do**

````diff
diff --git a/src/wowperf/lab/ceiling.py b/src/wowperf/lab/ceiling.py
index 1354d012..921eb970 100644
--- a/src/wowperf/lab/ceiling.py
+++ b/src/wowperf/lab/ceiling.py
@@ -1,19 +1,5 @@
-# ABOUTME: Holds a run to a number of points, whatever hour it spends them in, and estimates a kill.
-# ABOUTME: Refuses a request once what is left might not pay for it, the closing read included.
-
-import math
-from typing import Any, Protocol
-
-from wowperf.adapters.wcl.client import RateLimit
-from wowperf.adapters.wcl.cost import CostLedger
-
-DEAREST_REQUEST = 3.5
-"""What one request may cost at most: the dearest page of events on record cost 3.3 (design
-`2026-12-29-lab-strat-queries-design.md` section 4)."""
-
-IN_HAND = 8.0
-"""Points a run under a ceiling keeps in hand. A request is priced by the next one's answer, so
-two may be unpaid for when a third is judged, and the closing quota read costs 1 more."""
+# ABOUTME: What one pull should cost to fetch whole: another guild's kill, and one of ours.
+# ABOUTME: Read before a pull is fetched, to leave out one that does not fit under a ceiling.
 
 POINTS_A_MINUTE = 6.0
 """What another guild's kill costs to fetch whole, by the minute it lasts: just above 5.9, 58
@@ -35,75 +21,6 @@ A pull with many deaths costs more and a short one with none less, and a kill's
 three times a wipe's."""
 
 
-class CeilingReached(Exception):
-    """A request not sent, since what is left of a run's ceiling might not pay for it. It is no
-    `WclError`: nothing refused the kill it was for."""
-
-
-class Client(Protocol):
-    """What fetching a pull asks of a client: its answers, and its latest quota reading."""
-
-    def execute(
-        self, query: str, variables: dict[str, Any] | None = None
-    ) -> dict[str, Any]: ...
-
-    @property
-    def last_quota(self) -> RateLimit | None: ...
-
-
-class Metered(Client, Protocol):
-    """A client that also says what each of its queries cost, and how many are not told yet."""
-
-    @property
-    def costs(self) -> CostLedger: ...
-
-    @property
-    def unread(self) -> int: ...
-
-
 def estimate(duration_ms: float) -> float:
     """The points another guild's kill of this length should cost to fetch whole."""
     return duration_ms / 60_000 * POINTS_A_MINUTE + POINTS_FOR_DETAILS
-
-
-def spent(client: Metered) -> float:
-    """What a run has spent, over every hour it ran through. The last query before each reset
-    has no price of its own, so it counts for the dearest there is, and so does each request
-    whose answer carried no reading, until one comes: whether a failed one is charged is not
-    known. The counter is the API client's, not the run's: what anything else spends on it
-    meanwhile is in here too."""
-    ledger = client.costs
-    unpriced = ledger.resets() + client.unread
-    return sum(cost.points for cost in ledger.costs()) + unpriced * DEAREST_REQUEST
-
-
-class Capped:
-    """A client that sends no request once less than `IN_HAND` points are left of `most`.
-
-    A request is judged once, and the client may send it again after a timeout or a server error:
-    the ceiling can be passed by what those retries cost, if they are charged at all."""
-
-    def __init__(self, client: Metered, most: float) -> None:
-        self._client = client
-        self.most = most
-
-    @property
-    def left(self) -> float:
-        return self.most - spent(self._client)
-
-    @property
-    def last_quota(self) -> RateLimit | None:
-        return self._client.last_quota
-
-    def execute(self, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
-        if self.left < IN_HAND:
-            raise CeilingReached(
-                f"--max-points {self.most:g} is reached: {spent(self._client):.2f} points "
-                f"are spent, and {IN_HAND:g} are kept in hand for what is not yet counted"
-            )
-        return self._client.execute(query, variables)
-
-
-def points_left(client: Client) -> float:
-    """What a client may still spend: no end of points where nothing caps it."""
-    return client.left if isinstance(client, Capped) else math.inf
diff --git a/src/wowperf/lab/provision.py b/src/wowperf/lab/provision.py
index 3821fc8f..69d9f284 100644
--- a/src/wowperf/lab/provision.py
+++ b/src/wowperf/lab/provision.py
@@ -6,16 +6,7 @@ from collections.abc import Callable, Sequence
 from datetime import UTC, datetime
 from typing import Any, NamedTuple
 
-from wowperf.adapters.wcl.answers import require_lists
-from wowperf.adapters.wcl.client import (
-    CYCLE_SECONDS,
-    RESET_MARGIN_SECONDS,
-    RateLimit,
-    RateLimitExceeded,
-)
-from wowperf.adapters.wcl.errors import WclError
 from wowperf.adapters.wcl.ingest import IngestError, boss_fights, select_raid_fight
-from wowperf.adapters.wcl.loadouts import listed_players
 from wowperf.adapters.wcl.pagination import Execute, fetch_all_events
 from wowperf.adapters.wcl.queries import (
     ABILITIES_QUERY,
@@ -44,21 +35,24 @@ from wowperf.adapters.wcl.repository import (
     event_variables,
     healing_variables,
     read_report,
-    require_report,
 )
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
 from wowperf.lab.ceiling import OUR_PULL_POINTS, estimate
 from wowperf.lab.cheat_deaths import debuff_filter, load_cheat_deaths
 from wowperf.lab.pull import Event, PullProfile, PullStreams
 from wowperf.lab.raw_store import RawStore, ReplaySource, Side
-from wowperf.storage.budget import IN_HAND, CeilingReached, Client, points_left
+from wowperf.storage.budget import (
+    DEFAULT_RESERVE,
+    IN_HAND,
+    CeilingReached,
+    Client,
+    fetching,
+    points_left,
+    record_fight,
+    wait_for_reserve,
+)
 from wowperf.storage.files import NotInRawStore, RawEntry, Recording
 
-DEFAULT_RESERVE = 0.2
-"""Share of the hourly budget provisioning leaves unspent: 720 of 3600 (design section 7.3).
-
-It keeps a command run by hand possible while a night is being fetched."""
-
 
 class ProvisionOutcome(NamedTuple):
     """The pulls a run was to provision, how many responses it fetched to do it, and the pulls
@@ -77,24 +71,6 @@ def _silent(_: str) -> None:
     return None
 
 
-def fetching(client: Client) -> Execute:
-    """The network as a payload source, refusing a null report or a malformed answer before it
-    is stored: every later run reads the raw store first, so one kept would be read for ever."""
-
-    def fetch(query: str, variables: dict[str, Any]) -> dict[str, Any]:
-        payload = client.execute(query, variables)
-        require_report(payload, variables)
-        require_lists(query, variables, payload)
-        if query == PLAYER_DETAILS_QUERY and not listed_players(payload):
-            raise WclError(
-                f"Warcraft Logs answered PlayerDetails for fight {variables['fightId']} without "
-                "any player; the answer was not stored, so the next run asks for it again"
-            )
-        return payload
-
-    return fetch
-
-
 OURS = PullProfile(
     skip=frozenset(), auras=True, fresh_report=True, mechanics=True, cheat_deaths=True
 )
@@ -321,37 +297,6 @@ def fetch_pull(
     )
 
 
-def seconds_to_reset(reading: RateLimit | None) -> float:
-    """How long to wait for the reset a reading names, past it by the client's margin.
-
-    With no reading to count from, a whole cycle: the one wait sure to cross a
-    reset, as `WclClient` itself reasons. Takes the reading rather than the
-    client, so a caller that has just judged one reading waits on that same one.
-    """
-    remaining = float(reading.points_reset_in) if reading is not None else CYCLE_SECONDS
-    return remaining + RESET_MARGIN_SECONDS
-
-
-def wait_for_reserve(
-    client: Client,
-    reserve: float,
-    sleep: Callable[[float], None],
-    say: Callable[[str], None],
-) -> None:
-    """Wait for the reset when the hour's spend has reached the reserve, and say so."""
-    reading = client.last_quota
-    if reading is None:
-        return
-    if reading.points_spent_this_hour < reading.limit_per_hour * (1 - reserve):
-        return
-    seconds = seconds_to_reset(reading)
-    say(
-        f"{reading.points_spent_this_hour:.0f} of {reading.limit_per_hour} points spent this "
-        f"hour, the {reserve:.0%} reserve reached; waiting {seconds:.0f} s for the reset."
-    )
-    sleep(seconds)
-
-
 def refresh_report(
     client: Client,
     store: RawStore,
@@ -433,35 +378,6 @@ def provision_pull(
     )
 
 
-def record_fight(
-    client: Client,
-    source: Recording,
-    fight_id: int,
-    ask: Callable[[], object],
-    sleep: Callable[[float], None],
-    say: Callable[[str], None],
-) -> int:
-    """Ask for what a pull needs through its recording, commit what arrived, and say how many
-    answers that was. Refused for quota, it waits for the reset and asks once more."""
-    try:
-        try:
-            ask()
-        except RateLimitExceeded:
-            seconds = seconds_to_reset(client.last_quota)
-            say(
-                f"Fight {fight_id} was refused for quota; waiting {seconds:.0f} s for the "
-                "reset, then fetching what is still missing."
-            )
-            sleep(seconds)
-            ask()
-    finally:
-        # Committed even when the pull failed: what arrived was paid for. The
-        # loader says what such a pull lacks, and the next run completes it.
-        count = source.commit()
-    say(f"Fight {fight_id}: {count} responses fetched.")
-    return count
-
-
 def pull_estimate(side: Side, fight: dict[str, Any]) -> float:
     """The points one pull should cost to fetch whole, `fight` being its row of the fight list:
     another guild's by its length, on the lean profile, and ours by the pull, since most of
````

- [ ] **Step 4: See everything pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 8 tests/lab/test_ceiling.py tests/lab/test_provision.py tests/lab/test_provision_ceiling.py tests/lab/test_enemies.py tests/lab/test_references.py tests/lab/test_follow.py tests/lab/test_missing_night.py`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf tests
git commit -F - <<'MESSAGE'
Move the point budget out of the lab

The reserve, the ceiling and the wait for a reset hold any command that spends
points. What a pull should cost stays the lab's: a key costs something else.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 5: The documents, and the lab's pages byte for byte

**Files:**
- Modify: `CLAUDE.md`, `.claude/rules/lab.md`, `docs/how-it-works.md`
- Test: `tests/test_claude_md.py`

**Interfaces:** none.

- [ ] **Step 1: Write them**

The paragraph on mechanics moves whole from `CLAUDE.md` to the lab's rule, which pays for the one on `storage/`.

````diff
diff --git a/.claude/rules/lab.md b/.claude/rules/lab.md
index b4c84e04..ec03e0a0 100644
--- a/.claude/rules/lab.md
+++ b/.claude/rules/lab.md
@@ -1,6 +1,7 @@
 ---
 paths:
   - "src/wowperf/lab/**/*"
+  - "src/wowperf/storage/**/*"
   - "tests/lab/**/*"
   - "data/lab/**/*"
 ---
@@ -10,6 +11,26 @@ paths:
 `CLAUDE.md` holds the lab's invariants and its boundaries, under "The lab component". This file
 holds what each part of the lab reads and decides, and each of its commands in full.
 
+## What it shares with any base
+
+`src/wowperf/storage/` holds what keeping a base takes and names nothing of a raid: tables declared by name
+(`database.py`), opening a file another process may hold and refusing one of another schema (`opening.py`, through a
+`Blueprint` that each component fills), the raw answers under `<report>/<fight>` (`files.py`), the hourly reserve, the
+ceiling in points and the loop that fetches a fight (`budget.py`), one `SELECT` shut off from the disk and the network
+(`question.py`), and a finding as a row (`findings.py`). `store.py`, `raw_store.py`, `provision.py`, `ceiling.py`,
+`query.py` and `judge.py` give it what is the lab's: its schema, its two sides, its requests, its estimates and its
+functions. A change there is a change to every component that keeps a base.
+
+## Mechanics
+
+The lab reads any boss with no file and no code of its own. What only one boss has is a mechanic: a
+table of its own in the boss's file, and a folder under `src/wowperf/lab/mechanics/` that provides
+its rule, its requests, its database tables, its judgement of a pull and its sections of the two
+pages (`mechanics/base.py`). Only `mechanics/__init__.py` imports that folder, and a mechanic
+never imports another; the same boundary tests hold it. A mechanic whose tables or judgement change
+raises its own `version`, not the lab's schema's: the pages then say how many pulls the earlier
+version read, until `lab load` reads them again (`docs/plans/2026-12-22-lab-any-boss-design.md` §5).
+
 ## What each part reads and decides
 
 A mechanic may store nothing, as the Doomscale eggs of Ula'tek's Stage Two do: it is then judged when a page is
@@ -257,11 +278,11 @@ long to 0.2 s, since a logger's clock can be wrong: it is not fetched again. A k
 our own raid whose night was never provisioned is not told from another guild's, and would be filed as theirs. The
 ranking is kept nowhere, since it names guilds, and no line printed names the character.
 
-`--max-points` (`ceiling.py`) counts what the run spends, over an hour's reset too, and keeps 8 points in hand, since a
+`--max-points` (`Capped`, `storage/budget.py`) counts what the run spends, over an hour's reset too, and keeps 8 points in hand, since a
 request's cost is known only from the next one's answer. One answered without a quota reading counts for 3.5 until the
 next reading; the client's own retries of one request, after a timeout or a server error, are judged once together, and
-could pass the ceiling if Warcraft Logs charges them, which is not known. A kill is estimated at 6 points a minute of fight, and 2 for
-its players' details. `--ask` (`ask.py`) makes no request and reads no credentials: it counts what is held, those held
+could pass the ceiling if Warcraft Logs charges them, which is not known. A kill is estimated at 6 points a minute of
+fight, and 2 for its players' details (`ceiling.py`). `--ask` (`ask.py`) makes no request and reads no credentials: it counts what is held, those held
 without their players' details, which a draw asks for alone, and cannot say which kills are missing
 (`docs/plans/2026-12-29-lab-strat-queries-design.md` §4).
 
@@ -272,7 +293,7 @@ already what they will be. The zone comes from the boss, and its public reports
 nested, a point a report. The list states neither a total nor a last page, and its rows are in no order of date: pages
 are read until enough reports hold the boss, and the newest of those found are kept. Two reports are one night logged
 twice when they hold as many pulls of the boss, each starting and lasting the same to a second (`same_night`). Its
-ceiling counts each page at its estimate, 20 points, and not the run's readings as `ceiling.py` does: a page is priced
+ceiling counts each page at its estimate, 20 points, and not the run's readings as `Capped` does: a page is priced
 only by the next request's answer, and costs more than the 8 points that rule keeps in hand. No guild, owner, server or
 player is asked for, and nothing is kept: not in the raw store, and in no cache.
 
@@ -340,7 +361,7 @@ needs no load, no page and no command, only a checkout that has it. A load, a pa
 wait there. A question cannot fetch from an address off the machine:
 DuckDB does that by an extension, and `open_reading` lets it install and load none (`OFFLINE`). Nor can it read a
 file beside the base: `read_answer` and `write_answer` shut the connection off from the disk before the statement
-runs, `--out`'s file excepted (`_confine`), and that connection answers no other. Whoever opens a base made of files
+runs, `--out`'s file excepted (`_confine`, `storage/question.py`), and that connection answers no other. Whoever opens a base made of files
 puts their folder in `allowed_directories` first. It is no sandbox: a question can still fill the memory. A figure
 read through it is `exploratory`: a question asked again and again becomes a tested view. Each view says what it
 holds in `VIEW_NOTES` (`views.py`) or `QUESTION_NOTES` (`questions.py`), `positions` in `POSITIONS_NOTE`
diff --git a/CLAUDE.md b/CLAUDE.md
index ce03b99f..99a8503b 100644
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -19,7 +19,7 @@ files it binds:
 | `.claude/rules/code.md` | `src/`, `tests/` | how code is written here, and what a test must be |
 | `.claude/rules/core.md` | the domain, the adapters, `cli.py`, their tests, `data/*.toml` | what the ingest, the analysers, the comparison and the pages each do |
 | `.claude/rules/ci.md` | `.github/workflows/`, `tests/parts.py`, `tests/conftest.py` | the jobs of the gate, and what to do when it is slow or red |
-| `.claude/rules/lab.md` | `src/wowperf/lab/`, `tests/lab/`, `data/lab/` | what each part of the raid lab reads and decides, and its commands in full |
+| `.claude/rules/lab.md` | `src/wowperf/lab/`, `src/wowperf/storage/`, `tests/lab/`, `data/lab/` | what each part of the raid lab reads and decides, and its commands in full |
 
 ---
 
@@ -99,8 +99,10 @@ table says otherwise:
 | The page's script | shows, hides and highlights, and shows, hides and positions pre-rendered tooltips, which start hidden; the page hides nothing else before it runs | what `.claude/rules/lab.md` lists under "What a page's script may do"; `tests/lab/page_rules.py` holds the lab's pages to the rest |
 
 The core never imports the lab. `src/wowperf/cli.py`, the composition root, is the one module
-outside `src/wowperf/lab/` that may, to register its commands. DuckDB and `obstore`
-are imported under `src/wowperf/lab/` alone. `tests/test_boundaries.py` enforces both.
+outside `src/wowperf/lab/` that may, to register its commands. What keeping a base takes, whatever it
+holds, is in `src/wowperf/storage/`: opening one, its raw answers, the point budget, one question. It
+knows no component, and the core never imports it. DuckDB is imported there and in the lab alone,
+`obstore` in the lab alone. `tests/test_boundaries.py` enforces all of it.
 
 Every page starts from the **common base**, `src/wowperf/adapters/render/base/`: `base.css`,
 the palette and the parts any page draws, and `tips.js`, the tooltip engine. It is the one folder
@@ -110,13 +112,8 @@ stays in its own `theme.css`, and what only the core draws in `report.css.j2`
 (`docs/plans/2026-12-25-common-page-base-design.md`). Every panel of a page sits in one box,
 which the engine places, and a host names one panel or several, shown in the order named.
 
-The lab reads any boss with no file and no code of its own. What only one boss has is a mechanic: a
-table of its own in the boss's file, and a folder under `src/wowperf/lab/mechanics/` that provides
-its rule, its requests, its database tables, its judgement of a pull and its sections of the two
-pages (`mechanics/base.py`). Only `mechanics/__init__.py` imports that folder, and a mechanic
-never imports another; the same boundary tests hold it. A mechanic whose tables or judgement change
-raises its own `version`, not the lab's schema's: the pages then say how many pulls the earlier
-version read, until `lab load` reads them again (`docs/plans/2026-12-22-lab-any-boss-design.md` §5).
+The lab reads any boss with no file and no code of its own. What only one boss has is a mechanic, in
+a folder of its own under `src/wowperf/lab/mechanics/`, and a mechanic never imports another.
 
 What each part of the lab reads and decides, and each of its commands in full, is in
 `.claude/rules/lab.md`.
diff --git a/docs/how-it-works.md b/docs/how-it-works.md
index 401708fc..a794bf06 100644
--- a/docs/how-it-works.md
+++ b/docs/how-it-works.md
@@ -416,8 +416,15 @@ src/wowperf/
 │   ├── cache/             disk.py: content-addressed JSON, one file per key; scan.py reads it for `audit-data`
 │   ├── config/            .env in any encoding; data/*.toml -> value objects
 │   └── render/            html.py + icons.py + the Jinja templates; base/ is what every page starts from
+├── storage/               what keeping a base takes, whoever keeps it; it knows no component
+│   ├── database.py        tables declared by name, and rows
+│   ├── opening.py         opening a base, waiting for the file, refusing another schema version
+│   ├── files.py           raw answers on disk, one file per stream, their recording and their replay
+│   ├── budget.py          the share of the hourly points left unspent, and the ceiling of one run
+│   ├── question.py        one read-only `SELECT`, shut off from the disk and the network
+│   └── findings.py        a finding as a row
 └── lab/                   the raid lab, `wowperf lab …` — a component apart
-    ├── raw_store.py       every API response the lab fetched, one file per stream, the large ones under gzip, replayed offline
+    ├── raw_store.py       the two sides of the raw store, ours and other guilds', each a folder of `storage/files.py`
     ├── provision.py       fetches whole nights into the raw store — `lab provision`
     ├── missing_night.py   a night of ours a page asks for and no base holds, read from its fight list
     ├── follow.py          reads a report while it is being logged — `lab follow`
@@ -438,8 +445,8 @@ src/wowperf/
 
 The lab is a separate component inside the repository (`docs/plans/2026-12-19-raid-lab-design.md`).
 The core never imports it: `cli.py`, the composition root, is the one module outside `lab/` that
-may, to register its commands, and DuckDB and `obstore` are imported under `lab/` alone.
-`tests/test_boundaries.py` enforces both. The one folder of the core a lab template can name is
+may, to register its commands. DuckDB is imported under `lab/` and `storage/`, and `obstore` under `lab/`
+alone. `tests/test_boundaries.py` enforces all of it. The one folder of the core a lab template can name is
 `adapters/render/base/`, the stylesheet and the tooltip script every page starts from. The lab's
 data files are under `data/lab/`; its raw store, its database, the notes and the plans are under
 `lab-data/`, which is git-ignored. So are the copy of the shared base (`mirror/`), the records of
diff --git a/tests/test_claude_md.py b/tests/test_claude_md.py
index 0f99d3f4..d24813d8 100644
--- a/tests/test_claude_md.py
+++ b/tests/test_claude_md.py
@@ -23,7 +23,9 @@ RULE_PATHS = {
         "src/wowperf/cli.py", "src/wowperf/domain/**/*", "src/wowperf/adapters/**/*",
         "tests/domain/**/*", "tests/adapters/**/*", "data/*.toml",
     ),
-    "lab.md": ("src/wowperf/lab/**/*", "tests/lab/**/*", "data/lab/**/*"),
+    "lab.md": (
+        "src/wowperf/lab/**/*", "src/wowperf/storage/**/*", "tests/lab/**/*", "data/lab/**/*",
+    ),
 }
 
 # A row of a table of commands: `uv run wowperf <command> ...` in its first cell.
````

- [ ] **Step 2: Check them**

Run: `uv run pytest -q tests/test_claude_md.py tests/test_skills.py`
Expected: all pass.

- [ ] **Step 3: Compare the lab's pages with `main`'s**

The design asks that every file of the lab's pages keep the same bytes. Work on two private copies, never on `lab-data/` itself: opening a base may write its views again. Work from a folder with no `.env`, so that no bucket is read. In a scratch folder, for `old` and `new` alike: copy `lab-data/lab.duckdb`, `notes/`, `plans/`, `strats/`, `raid.md` and one night's folder of `raw/ours/`, a night the base holds; then, `old` with `PYTHONPATH` on a checkout of `main` and `new` with it on this branch, run

```bash
python -m wowperf.cli lab night <report> --boss <encounter> --data-dir lab-data --out out --source local
python -m wowperf.cli lab boss <encounter> --difficulty 5 --data-dir lab-data --out out --source local
```

and `cmp` each file of the two `out/`.
Expected: no difference. It took 48 s, both sides at once, the day this was written. If no `lab-data/` is within reach, say so and leave the step open for the owner: it is not passed by default.

- [ ] **Step 4: Run the whole suite**

Run: `uv run pytest -q -n auto --dist worksteal`
Expected: all pass, as many tests as on `main`, and one more for each boundary test task 1 added.

- [ ] **Step 5: Commit**

```bash
git add CLAUDE.md .claude/rules/lab.md docs/how-it-works.md tests/test_claude_md.py
git commit -F - <<'MESSAGE'
Say what the lab shares with any base

The rule is read with the files it binds, and storage/ is now one of them.
CLAUDE.md is at its byte budget, so the detail of a mechanic goes to the rule.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

The first pull request ends here. The owner merges it.

---

# Second pull request: the keys


### Task 6: Assemble a key from any source of answers

A raid fight is assembled by `assemble_encounter`, over any source; a key is assembled inside `WclRunRepository._load`. That assembly becomes `assemble_run`, and the repository a thin caller of it. No request changes, nor their order.

**Files:**
- Modify: `src/wowperf/adapters/wcl/repository.py`
- Create, test: `tests/adapters/wcl/test_assemble_run.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `Profile = Literal["full", "speed", "parse"]`; `RunPart = Literal["talents", "loadouts", "damage_graph", "healing"]`; `assemble_run(query: Execute, report_code: str, fight_id: int | None, *, affix_names: Callable[[Sequence[int]], tuple[str, ...]], profile: Profile = "full", skip: frozenset[RunPart] = frozenset()) -> LoadedRun`; `read_debuff_log(query, report_code, fight_id) -> DebuffLog`.

- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/adapters/wcl/test_assemble_run.py b/tests/adapters/wcl/test_assemble_run.py
new file mode 100644
index 00000000..bbeca024
--- /dev/null
+++ b/tests/adapters/wcl/test_assemble_run.py
@@ -0,0 +1,115 @@
+# ABOUTME: The assembly of a key runs over any payload source, not only the API behind the cache.
+# ABOUTME: The base of keys replays stored answers through it, so it must match `load`.
+
+from collections.abc import Callable
+from typing import Any
+
+import pytest
+
+from tests.adapters.wcl.test_repository import recording_repository
+from wowperf.adapters.wcl.queries import ENEMY_DEBUFFS_QUERY, operation_name
+from wowperf.adapters.wcl.repository import (
+    Profile,
+    RunPart,
+    assemble_run,
+    read_debuff_log,
+)
+from wowperf.domain.model import LoadedRun
+
+CODE, KEY = "abc123", 36
+
+
+def fixture_source(asked: list[str]) -> Callable[[str, dict[str, Any]], dict[str, Any]]:
+    """The key's fixture as a plain function: its own API's answers, with no cache between."""
+    client = recording_repository([])._client
+
+    def source(query: str, variables: dict[str, Any]) -> dict[str, Any]:
+        name = operation_name(query)
+        assert name is not None
+        asked.append(name)
+        return client.execute(query, variables)
+
+    return source
+
+
+def by_id(affix_ids: Any) -> tuple[str, ...]:
+    """The names `load` gives the fixture's affixes: its table lacks the third."""
+    known = {9: "Tyrannical", 10: "Fortified"}
+    return tuple(known.get(one, str(one)) for one in affix_ids)
+
+
+def assembled(
+    asked: list[str] | None = None,
+    profile: Profile = "full",
+    skip: frozenset[RunPart] = frozenset(),
+) -> LoadedRun:
+    return assemble_run(
+        fixture_source([] if asked is None else asked), CODE, KEY,
+        affix_names=by_id, profile=profile, skip=skip,
+    )
+
+
+def test_a_plain_source_builds_the_run_load_builds() -> None:
+    assert assembled() == recording_repository([]).load(CODE, KEY)
+
+
+def test_each_reference_s_profile_builds_what_its_own_loader_builds() -> None:
+    repository = recording_repository([])
+
+    assert assembled(profile="speed") == repository.load_speed_reference(CODE, KEY)[0]
+    assert assembled(profile="parse") == repository.load_parse_reference(CODE, KEY)[0]
+
+
+def test_each_stream_lands_in_its_own_field() -> None:
+    """Pinned to the fixture's own rows: the equality above cannot catch a stream wired into the
+    wrong field, since `load` runs this same assembly."""
+    loaded = assembled()
+
+    (player,) = loaded.run.players
+    assert (player.actor_id, player.talent_import_string) == (693, "C4DAAAAA")
+    assert player.loadout is not None and player.loadout.stats is not None
+    assert player.loadout.stats.crit == 904
+    assert loaded.run.affix_names == ("Tyrannical", "Fortified", "147")
+    assert [(one.actor_id, one.ability_id) for one in loaded.casts] == [(693, 100)]
+    assert [(one.actor_id, one.timestamp_ms) for one in loaded.deaths] == [(693, 5_000)]
+    assert [(one.source_id, one.ability_id) for one in loaded.enemy_cast_rows] == [(699, 200)]
+    assert [one.interrupted_ability_id for one in loaded.interrupts] == [400]
+    assert [(one.actor_id, one.game_id) for one in loaded.enemy_deaths] == [(702, 244889)]
+    assert [(one.actor_id, one.amount) for one in loaded.damage_taken] == [(693, 1_000)]
+    assert [one.amounts for one in loaded.damage_done] == [(600,)]
+    assert [(one.ability_id, one.amount) for one in loaded.healing] == [(774, 9_100)]
+    assert [(one.caster_id, one.actor_id) for one in loaded.resurrections] == [(7, 693)]
+    assert [one.hit_points for one in loaded.health_samples] == [61_200]
+
+
+SKIPPED: list[tuple[RunPart, str, Callable[[LoadedRun], object]]] = [
+    ("talents", "Talents", lambda loaded: loaded.run.players[0].talent_import_string),
+    ("loadouts", "PlayerDetails", lambda loaded: loaded.run.players[0].loadout),
+    ("damage_graph", "DamageDoneGraph", lambda loaded: loaded.damage_done or None),
+    ("healing", "Healing", lambda loaded: loaded.healing or None),
+]
+
+
+@pytest.mark.parametrize(("part", "operation", "read"), SKIPPED, ids=[one[0] for one in SKIPPED])
+def test_a_part_skipped_is_never_asked_for_and_nothing_else_changes(
+    part: RunPart, operation: str, read: Callable[[LoadedRun], object]
+) -> None:
+    everything: list[str] = []
+    assembled(everything)
+    asked: list[str] = []
+
+    loaded = assembled(asked, skip=frozenset({part}))
+
+    assert read(loaded) is None
+    assert asked == [name for name in everything if name != operation]
+    assert everything.count(operation) == 1
+
+
+def test_the_debuff_log_is_the_one_the_repository_reads() -> None:
+    asked: list[str] = []
+
+    log = read_debuff_log(fixture_source(asked), CODE, KEY)
+
+    assert log == recording_repository([]).debuff_log(CODE, KEY)
+    assert len(log.events) == 2
+    assert operation_name(ENEMY_DEBUFFS_QUERY) in asked
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n 4 tests/adapters/wcl/test_assemble_run.py`
Expected: an import error, `cannot import name 'Profile'`.

- [ ] **Step 3: Write the code**

````diff
diff --git a/src/wowperf/adapters/wcl/repository.py b/src/wowperf/adapters/wcl/repository.py
index 5e029f31..17486d5a 100644
--- a/src/wowperf/adapters/wcl/repository.py
+++ b/src/wowperf/adapters/wcl/repository.py
@@ -1,7 +1,7 @@
 # ABOUTME: Assembles a Run from Warcraft Logs, caching every response it fetches.
 # ABOUTME: Satisfies the RunRepository port so services never learn where a run came from.
 
-from collections.abc import Sequence
+from collections.abc import Callable, Sequence
 from typing import Any, Literal, NamedTuple, cast
 
 import httpx
@@ -63,14 +63,17 @@ from wowperf.domain.comparison.raid_reference import ReportRankings
 from wowperf.domain.debuffs import DebuffLog
 from wowperf.domain.encounter import Encounter, LoadedEncounter
 from wowperf.domain.events import CastEvent, Death, HealingEvent
-from wowperf.domain.loadout import Loadout
 from wowperf.domain.model import LoadedRun, Player, Pull, Run
 from wowperf.domain.night import FailedPull, LoadedNight, Night
 from wowperf.domain.progression import LoadedProgression, Progression, build_progression
 
 # `full` loads everything our own run needs. `speed` and `parse` are the two
 # trimmed reference profiles, each fetching only the streams its own axis reads.
-_Profile = Literal["full", "speed", "parse"]
+Profile = Literal["full", "speed", "parse"]
+
+RunPart = Literal["talents", "loadouts", "damage_graph", "healing"]
+"""A part of `assemble_run` a caller may leave out. The base of keys leaves out one its raw store
+lacks; the core's commands leave out none."""
 
 AssemblyPart = Literal["report_rankings", "talents", "damage_graph", "healing"]
 """A part of `assemble_encounter` a caller may leave out. The raid lab's reference kills
@@ -440,6 +443,157 @@ def assemble_encounter(
     )
 
 
+def read_actors(query: Execute, report_code: str) -> list[dict[str, Any]]:
+    """Every actor row of the report, untyped, as the actors query returns them."""
+    report = query(ACTORS_QUERY, {"code": report_code})["reportData"]["report"]
+    actors = (report.get("masterData") or {}).get("actors")
+    if actors is None:
+        raise WclError(f"Report {report_code} returned no masterData.actors block")
+    return cast(list[dict[str, Any]], actors)
+
+
+def assemble_run(
+    query: Execute,
+    report_code: str,
+    fight_id: int | None,
+    *,
+    affix_names: Callable[[Sequence[int]], tuple[str, ...]],
+    profile: Profile = "full",
+    skip: frozenset[RunPart] = frozenset(),
+) -> LoadedRun:
+    """The streams one profile reads of a Mythic+ key, as the analysers read them.
+
+    `query` answers one GraphQL request with its `data` block. `load` passes the API behind the
+    response cache; the base of keys passes its raw store. The same requests, in the same order,
+    build the same `LoadedRun` wherever their answers come from.
+
+    `affix_names` is asked apart: the affix table is the game's and no report's, and each caller
+    keeps it in its own way.
+
+    A part named in `skip` is never asked for, and reads as a log that gives none: no talents, no
+    gear or ratings, no damage graph and no healing. What each profile leaves out is said by
+    `load_speed_reference` and `load_parse_reference`.
+    """
+    report = read_report(query, report_code)
+    fight = select_keystone_fight(report["fights"], fight_id)
+    # Route, tempo and confounds never read a player's talent build, so a
+    # speed reference leaves the aliased per-player talentImportCode query
+    # unfetched; build_run accepts no talents just as readily as some.
+    talents = (
+        {} if profile == "speed" or "talents" in skip
+        else read_talents(query, report_code, fight)
+    )
+    # Gear and stat ratings, at 2.00 points, measured 2026-09-14. A report that returns nothing
+    # usable yields an empty map, and every consumer reads that as unknown.
+    loadouts = (
+        {} if profile == "speed" or "loadouts" in skip
+        else build_loadouts(
+            query(PLAYER_DETAILS_QUERY, {"code": report_code, "fightId": fight["id"]})
+        )
+    )
+    run = build_run(report, fight, talents, loadouts)
+    run = run.model_copy(update={"affix_names": affix_names(run.affix_ids)})
+
+    ability_names, ability_icons = read_ability_dictionary(query, report_code)
+
+    window = event_variables(report_code, fight)
+
+    if profile == "parse":
+        cast_events = fetch_all_events(query, CASTS_QUERY, window)
+        return LoadedRun(
+            run=run,
+            casts=build_casts(cast_events, run.pulls, ability_names),
+            ability_icons=ability_icons,
+        )
+
+    death_events = fetch_all_events(query, DEATHS_QUERY, window)
+    enemy_cast_events = fetch_all_events(query, ENEMY_CASTS_QUERY, window)
+    interrupt_events = fetch_all_events(query, INTERRUPTS_QUERY, window)
+    # A speed reference never fetches its own cast stream either, even
+    # though build_deaths below takes one: it only uses it to time how long
+    # a death kept the player out (seconds_until_next_action), a reading no
+    # speed comparison reads. An empty tuple costs that one reading and
+    # nothing else.
+    cast_events = fetch_all_events(query, CASTS_QUERY, window) if profile == "full" else []
+    casts = build_casts(cast_events, run.pulls, ability_names)
+    player_names = {player.actor_id: player.name for player in run.players}
+    deaths = build_deaths(death_events, run.pulls, casts, player_names, ability_names)
+    enemy_cast_rows = build_enemy_cast_rows(enemy_cast_events, run.pulls, ability_names)
+    interrupts = build_interrupts(interrupt_events, run.pulls, player_names)
+
+    if profile == "speed":
+        return LoadedRun(
+            run=run,
+            deaths=deaths,
+            enemy_cast_rows=enemy_cast_rows,
+            interrupts=interrupts,
+            ability_icons=ability_icons,
+        )
+
+    enemy_death_events = fetch_all_events(query, ENEMY_DEATHS_QUERY, window)
+    damage_taken_events = fetch_all_events(query, DAMAGE_TAKEN_QUERY, window)
+    # Pre-aggregated by the API, so one call rather than a paginated stream.
+    # One response carries a series for every player, which is why widening
+    # to the whole roster costs nothing more here.
+    damage_done = (
+        () if "damage_graph" in skip else build_damage_done(query(DAMAGE_DONE_GRAPH_QUERY, window))
+    )
+    resurrections = build_resurrections(
+        fetch_all_events(query, RESURRECTS_QUERY, window), ability_names
+    )
+    # Every actor and not the NPCs alone: a death can target a Pet actor as well, since a
+    # mechanic that encases a player is modelled as a hostile pet owned by that player.
+    game_ids = {actor["id"]: actor["gameID"] for actor in read_actors(query, report_code)}
+    enemy_deaths = build_enemy_deaths(enemy_death_events, run, game_ids, dict(run.npc_count_map))
+    damage_taken = build_damage_taken(damage_taken_events, run.pulls, ability_names)
+
+    # One healing window per stretch of run-ups, scoped to the dying player.
+    # Resurrections are fetched once above, fight-wide, because the All
+    # stream ignores `targetID` while a server-side filter on
+    # `type = 'resurrect'` costs one point for the whole fight rather than
+    # one point per death.
+    healing: list[HealingEvent] = []
+    if "healing" not in skip:
+        for scoped in healing_variables(report_code, run.fight_id, deaths):
+            healing.extend(
+                build_healing(fetch_all_events(query, HEALING_QUERY, scoped), ability_names)
+            )
+
+    return LoadedRun(
+        run=run,
+        casts=casts,
+        deaths=deaths,
+        enemy_cast_rows=enemy_cast_rows,
+        interrupts=interrupts,
+        enemy_deaths=enemy_deaths,
+        damage_taken=damage_taken,
+        damage_done=damage_done,
+        health_samples=build_health_samples(cast_events),
+        healing=tuple(healing),
+        resurrections=resurrections,
+        ability_icons=ability_icons,
+    )
+
+
+def read_debuff_log(query: Execute, report_code: str, fight_id: int) -> DebuffLog:
+    """One keystone fight's enemy-debuff stream, with the actors that read it per player.
+
+    The fight's enemy deaths ride along, because a council boss's life ends at its death. Where
+    the whole key was read, they are here already and cost nothing; a reference pays about one
+    point.
+    """
+    report = read_report(query, report_code)
+    fight = select_keystone_fight(report["fights"], fight_id)
+    ability_names, _ = read_ability_dictionary(query, report_code)
+    window = event_variables(report_code, fight)
+    events = fetch_all_events(query, ENEMY_DEBUFFS_QUERY, window)
+    death_events = fetch_all_events(query, ENEMY_DEATHS_QUERY, window)
+    return build_debuff_log(
+        events, read_actors(query, report_code), ability_names, int(fight["endTime"]),
+        death_events=death_events,
+    )
+
+
 class WclRunRepository:
     def __init__(self, client: WclClient, cache: DiskCache) -> None:
         self._client = client
@@ -566,27 +720,6 @@ class WclRunRepository:
         run = build_run(report, select_keystone_fight(report["fights"], fight_id))
         return run.model_copy(update={"affix_names": self._affix_names(run.affix_ids)})
 
-    def _actor_game_ids(
-        self, report_code: str, hits: list[bool] | None = None
-    ) -> dict[int, int]:
-        """Map every actor in the report to its game id, so an enemy death always resolves.
-
-        A death can target a Pet actor as well as an NPC one: a dungeon mechanic
-        that encases a player is modelled as a hostile pet owned by that player.
-        Fetching every actor, not only type "NPC", is what makes that resolve.
-        """
-        return {actor["id"]: actor["gameID"] for actor in self._actors(report_code, hits)}
-
-    def _actors(self, report_code: str, hits: list[bool] | None = None) -> list[dict[str, Any]]:
-        """Every actor row of the report, untyped, as the actors query returns them."""
-        payload = self._query(ACTORS_QUERY, {"code": report_code}, hits)
-        report = payload["reportData"]["report"]
-        master = report.get("masterData") or {}
-        actors = master.get("actors")
-        if actors is None:
-            raise WclError(f"Report {report_code} returned no masterData.actors block")
-        return cast(list[dict[str, Any]], actors)
-
     def _talents(
         self, report_code: str, fight: dict[str, Any], hits: list[bool] | None = None
     ) -> dict[int, str]:
@@ -599,19 +732,6 @@ class WclRunRepository:
         """See `read_ability_dictionary`."""
         return read_ability_dictionary(self._execute_with(hits), report_code)
 
-    def _loadouts(
-        self, report_code: str, fight: dict[str, Any], hits: list[bool] | None = None
-    ) -> dict[int, Loadout]:
-        """Gear and stat ratings per player, keyed by actor id.
-
-        Costs 2.00 points, measured 2026-09-14. A report that returns nothing
-        usable yields an empty map, and every consumer reads that as unknown.
-        """
-        payload = self._query(
-            PLAYER_DETAILS_QUERY, {"code": report_code, "fightId": fight["id"]}, hits
-        )
-        return build_loadouts(payload)
-
     def load(self, report_code: str, fight_id: int | None) -> LoadedRun:
         """Every stream the analysers and the death cards read."""
         loaded, _ = self._load(report_code, fight_id, profile="full")
@@ -1136,106 +1256,12 @@ class WclRunRepository:
         )
 
     def _load(
-        self, report_code: str, fight_id: int | None, *, profile: _Profile
+        self, report_code: str, fight_id: int | None, *, profile: Profile
     ) -> tuple[LoadedRun, bool]:
         hits: list[bool] = []
-        report = self._report(report_code, hits)
-        fight = select_keystone_fight(report["fights"], fight_id)
-        # Route, tempo and confounds never read a player's talent build, so a
-        # speed reference leaves the aliased per-player talentImportCode query
-        # unfetched; build_run accepts no talents just as readily as some.
-        talents = {} if profile == "speed" else self._talents(report_code, fight, hits)
-        loadouts = {} if profile == "speed" else self._loadouts(report_code, fight, hits)
-        run = build_run(report, fight, talents, loadouts)
-        run = run.model_copy(update={"affix_names": self._affix_names(run.affix_ids, hits)})
-
-        ability_names, ability_icons = self._ability_dictionary(report_code, hits)
-
-        event_variables = {
-            "code": report_code,
-            "fightId": run.fight_id,
-            "startTime": float(fight["startTime"]),
-            "endTime": float(fight["endTime"]),
-        }
-
-        def query(one_query: str, variables: dict[str, Any]) -> dict[str, Any]:
-            return self._query(one_query, variables, hits)
-
-        if profile == "parse":
-            cast_events = fetch_all_events(query, CASTS_QUERY, event_variables)
-            loaded = LoadedRun(
-                run=run,
-                casts=build_casts(cast_events, run.pulls, ability_names),
-                ability_icons=ability_icons,
-            )
-            return loaded, all(hits)
-
-        death_events = fetch_all_events(query, DEATHS_QUERY, event_variables)
-        enemy_cast_events = fetch_all_events(query, ENEMY_CASTS_QUERY, event_variables)
-        interrupt_events = fetch_all_events(query, INTERRUPTS_QUERY, event_variables)
-        # A speed reference never fetches its own cast stream either, even
-        # though build_deaths below takes one: it only uses it to time how long
-        # a death kept the player out (seconds_until_next_action), a reading no
-        # speed comparison reads. An empty tuple costs that one reading and
-        # nothing else.
-        cast_events = (
-            fetch_all_events(query, CASTS_QUERY, event_variables) if profile == "full" else []
-        )
-        casts = build_casts(cast_events, run.pulls, ability_names)
-        player_names = {player.actor_id: player.name for player in run.players}
-        deaths = build_deaths(death_events, run.pulls, casts, player_names, ability_names)
-        enemy_cast_rows = build_enemy_cast_rows(enemy_cast_events, run.pulls, ability_names)
-        interrupts = build_interrupts(interrupt_events, run.pulls, player_names)
-
-        if profile == "speed":
-            loaded = LoadedRun(
-                run=run,
-                deaths=deaths,
-                enemy_cast_rows=enemy_cast_rows,
-                interrupts=interrupts,
-                ability_icons=ability_icons,
-            )
-            return loaded, all(hits)
-
-        enemy_death_events = fetch_all_events(query, ENEMY_DEATHS_QUERY, event_variables)
-        damage_taken_events = fetch_all_events(query, DAMAGE_TAKEN_QUERY, event_variables)
-        # Pre-aggregated by the API, so one call rather than a paginated stream.
-        # One response carries a series for every player, which is why widening
-        # to the whole roster costs nothing more here.
-        damage_done = build_damage_done(query(DAMAGE_DONE_GRAPH_QUERY, event_variables))
-        resurrections = build_resurrections(
-            fetch_all_events(query, RESURRECTS_QUERY, event_variables), ability_names
-        )
-        actor_game_ids = self._actor_game_ids(report_code, hits)
-        enemy_deaths = build_enemy_deaths(
-            enemy_death_events, run, actor_game_ids, dict(run.npc_count_map)
-        )
-        damage_taken = build_damage_taken(damage_taken_events, run.pulls, ability_names)
-
-        # One healing window per stretch of run-ups, scoped to the dying player.
-        # Resurrections are fetched once above, fight-wide, because the All
-        # stream ignores `targetID` while a server-side filter on
-        # `type = 'resurrect'` costs one point for the whole fight rather than
-        # one point per death.
-        healing: list[HealingEvent] = []
-        for scoped in healing_variables(report_code, run.fight_id, deaths):
-            healing.extend(
-                build_healing(fetch_all_events(query, HEALING_QUERY, scoped), ability_names)
-            )
-
-        loaded = LoadedRun(
-            run=run,
-            casts=casts,
-            deaths=deaths,
-            enemy_cast_rows=enemy_cast_rows,
-            interrupts=interrupts,
-            enemy_deaths=enemy_deaths,
-            damage_taken=damage_taken,
-            damage_done=damage_done,
-            health_samples=build_health_samples(cast_events),
-            healing=tuple(healing),
-            resurrections=resurrections,
-            ability_icons=ability_icons,
+        loaded = assemble_run(
+            self._execute_with(hits), report_code, fight_id, profile=profile,
+            affix_names=lambda affix_ids: self._affix_names(affix_ids, hits),
         )
         return loaded, all(hits)
 
@@ -1258,36 +1284,11 @@ class WclRunRepository:
         return build_player_auras(payload, actor_id)
 
     def debuff_log(self, report_code: str, fight_id: int) -> DebuffLog:
-        """One keystone fight's enemy-debuff stream, with the actors that read it per player.
+        """One keystone fight's enemy-debuff stream (`read_debuff_log`).
 
         Fetched on its own, like `auras`, rather than folded into `load`: only a
         compared run reads it, and one stream serves every player in the group,
         so the caller fetches it once per run. The fight's window and its end
         come from the report the cache already holds.
-
-        The fight's enemy deaths ride along, because a council boss's life ends
-        at its death. On our own run, the full load already read them, so it
-        costs nothing; a reference pays about one point.
         """
-        report = self._report(report_code)
-        fight = select_keystone_fight(report["fights"], fight_id)
-        ability_names, _ = self._ability_dictionary(report_code)
-        variables = {
-            "code": report_code,
-            "fightId": fight["id"],
-            "startTime": float(fight["startTime"]),
-            "endTime": float(fight["endTime"]),
-        }
-
-        def query(one_query: str, query_variables: dict[str, Any]) -> dict[str, Any]:
-            return self._query(one_query, query_variables)
-
-        events = fetch_all_events(query, ENEMY_DEBUFFS_QUERY, variables)
-        death_events = fetch_all_events(query, ENEMY_DEATHS_QUERY, variables)
-        return build_debuff_log(
-            events,
-            self._actors(report_code),
-            ability_names,
-            int(fight["endTime"]),
-            death_events=death_events,
-        )
+        return read_debuff_log(self._query, report_code, fight_id)
````

- [ ] **Step 4: See them pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 8 tests/adapters/wcl/test_assemble_run.py tests/adapters/wcl/test_repository.py`
Expected: 78 passed.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/adapters/wcl/repository.py tests/adapters/wcl/test_assemble_run.py
git commit -F - <<'MESSAGE'
Assemble a key from any source of answers

The base of keys replays stored answers through the same assembly as analyze,
so that a key cannot read one way on a page and another way in the base.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 7: Older texts, the game's own answers, and a removal

A guest's report may be archived when a query's text changes, so what is stored goes only once all that replaces it is in hand. A request that names no report, such as the game's affixes, is kept at the root. A fight can be removed.

**Files:**
- Modify: `src/wowperf/storage/files.py`, `src/wowperf/storage/budget.py`
- Create, test: `tests/storage/__init__.py` (empty), `tests/storage/test_files.py`

**Interfaces:**
- Consumes: tasks 3 and 4.
- Produces: `RawFiles(..., earlier: Mapping[str, frozenset[str]] | None = None)`; `RawFiles.outdates(entry: RawEntry) -> bool`; `RawFiles.remove_fight(report_code: str, fight_id: int) -> None`; `NotInRawStore(message, operation="")` with `.operation`; `Recording.commit(*, finished: bool = True) -> int`, which `record_fight` calls with whether every answer came.

- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/storage/__init__.py b/tests/storage/__init__.py
new file mode 100644
index 00000000..e69de29b
diff --git a/tests/storage/test_files.py b/tests/storage/test_files.py
new file mode 100644
index 00000000..00f13731
--- /dev/null
+++ b/tests/storage/test_files.py
@@ -0,0 +1,106 @@
+# ABOUTME: What the raw files do that no component's own tests cover: older texts, and a removal.
+# ABOUTME: The rest is held by the lab's raw store tests, which run over the same class.
+
+from datetime import UTC, datetime
+from pathlib import Path
+from typing import Any
+
+import pytest
+
+from wowperf.storage.files import NotInRawStore, RawEntry, RawFiles, Recording, Replay
+
+OLD = "query Casts($code: String!, $fightId: Int!, $actor: Int!) { old }"
+NEW = "query Casts($code: String!, $fightId: Int!, $actor: Int!) { new }"
+AFFIXES = "query Affixes { gameData }"
+WHEN = datetime(2026, 12, 30, tzinfo=UTC)
+
+
+def files(root: Path, earlier: dict[str, frozenset[str]] | None = None) -> RawFiles:
+    return RawFiles(root, compressed=lambda _: True, remedy="fetch it again", earlier=earlier)
+
+
+def asked(actor: int, fight: int = 1, code: str = "abc123") -> dict[str, Any]:
+    return {"code": code, "fightId": fight, "actor": actor}
+
+
+def entry(query: str, actor: int, marker: str, fight: int = 1) -> RawEntry:
+    return RawEntry(query, asked(actor, fight), {"marker": marker}, WHEN.isoformat())
+
+
+def recording(kept: RawFiles) -> Recording:
+    return Recording(
+        kept, lambda _, variables: {"marker": f"new {variables['actor']}"}, lambda: WHEN
+    )
+
+
+def test_an_answer_kept_under_a_text_its_reader_still_accepts_is_served_and_stays(
+    tmp_path: Path,
+) -> None:
+    files(tmp_path).save([entry(OLD, 1, "old 1")])
+    kept = files(tmp_path, {NEW: frozenset({OLD})})
+    source = recording(kept)
+
+    assert source(NEW, asked(1)) == {"marker": "old 1"}
+    assert source(NEW, asked(2)) == {"marker": "new 2"}
+    source.commit()
+
+    assert Replay(kept)(NEW, asked(1)) == {"marker": "old 1"}
+    assert Replay(kept)(NEW, asked(2)) == {"marker": "new 2"}
+
+
+def test_an_answer_kept_under_any_other_text_is_not(tmp_path: Path) -> None:
+    kept = files(tmp_path)
+    kept.save([entry(OLD, 1, "old 1")])
+
+    with pytest.raises(NotInRawStore) as refused:
+        Replay(kept)(NEW, asked(1))
+
+    assert refused.value.operation == "Casts"
+
+
+def test_older_answers_go_only_once_all_that_replace_them_are_in_hand(tmp_path: Path) -> None:
+    kept = files(tmp_path)
+    kept.save([entry(OLD, 1, "old 1"), entry(OLD, 2, "old 2")])
+    source = recording(kept)
+    source(NEW, asked(1))
+
+    assert source.commit(finished=False) == 0
+    assert Replay(kept)(OLD, asked(2)) == {"marker": "old 2"}
+
+    source = recording(kept)
+    source(NEW, asked(1))
+    source(NEW, asked(2))
+    assert source.commit() == 2
+    assert Replay(kept)(NEW, asked(2)) == {"marker": "new 2"}
+
+
+def test_an_unfinished_fight_keeps_what_drops_nothing(tmp_path: Path) -> None:
+    kept = files(tmp_path)
+    source = recording(kept)
+    source(NEW, asked(1))
+
+    assert source.commit(finished=False) == 1
+    assert Replay(kept)(NEW, asked(1)) == {"marker": "new 1"}
+
+
+def test_a_request_that_names_no_report_is_kept_at_the_root(tmp_path: Path) -> None:
+    kept = files(tmp_path)
+    kept.save([RawEntry(AFFIXES, {}, {"gameData": 1}, WHEN.isoformat())])
+
+    assert kept.lookup(AFFIXES, {}) == {"gameData": 1}
+    assert (tmp_path / "Affixes.json.gz").is_file()
+    assert kept.reports() == ()
+
+
+def test_a_fight_removed_takes_the_report_s_answers_with_the_last_one(tmp_path: Path) -> None:
+    kept = files(tmp_path)
+    fights = RawEntry("query Fights { f }", {"code": "abc123"}, {"f": 1}, WHEN.isoformat())
+    kept.save([entry(NEW, 1, "one"), entry(NEW, 1, "two", fight=2), fights])
+
+    kept.remove_fight("abc123", 1)
+    assert kept.fight_ids("abc123") == (2,)
+    assert kept.lookup("query Fights { f }", {"code": "abc123"}) == {"f": 1}
+
+    kept.remove_fight("abc123", 2)
+    assert kept.reports() == ()
+    assert not kept.directory("abc123", None).exists()
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n 4 tests/storage/test_files.py`
Expected: the tests of `earlier`, `operation`, `finished`, the root and `remove_fight` fail; none for a reason of its own.

- [ ] **Step 3: Write the code**

````diff
diff --git a/src/wowperf/storage/budget.py b/src/wowperf/storage/budget.py
index 1d573970..860f796f 100644
--- a/src/wowperf/storage/budget.py
+++ b/src/wowperf/storage/budget.py
@@ -163,6 +163,7 @@ def record_fight(
 ) -> int:
     """Ask for what a fight needs through its recording, commit what arrived, and say how many
     answers that was. Refused for quota, it waits for the reset and asks once more."""
+    finished = False
     try:
         try:
             ask()
@@ -174,9 +175,10 @@ def record_fight(
             )
             sleep(seconds)
             ask()
+        finished = True
     finally:
         # Committed even when the fight failed: what arrived was paid for. The
         # loader says what such a fight lacks, and the next run completes it.
-        count = source.commit()
+        count = source.commit(finished=finished)
     say(f"Fight {fight_id}: {count} responses fetched.")
     return count
diff --git a/src/wowperf/storage/files.py b/src/wowperf/storage/files.py
index 21aabe21..d5ac0ad8 100644
--- a/src/wowperf/storage/files.py
+++ b/src/wowperf/storage/files.py
@@ -3,6 +3,7 @@
 
 import gzip
 import json
+import shutil
 import zlib
 from collections.abc import Callable, Mapping, Sequence
 from datetime import datetime
@@ -17,7 +18,12 @@ from wowperf.urls import REPORT_CODE
 
 
 class NotInRawStore(LookupError):
-    """A request the raw store holds no response for."""
+    """A request the raw store holds no answer to, under its exact query and variables.
+    `operation` names the stream it is missing from, where one request is concerned."""
+
+    def __init__(self, message: str, operation: str = "") -> None:
+        super().__init__(message)
+        self.operation = operation
 
 
 class DamagedRawFile(ValueError):
@@ -91,10 +97,13 @@ class RawFiles:
     the report's. A file holds one query text and every response fetched for it, in the order they
     arrived: the pages of a stream, the windows of the healing stream, one aura table per player.
     Addressed by run rather than by a hash of the query, so that a report can be read or removed
-    by its directory.
+    by its directory. A request that names no report belongs to the root: what the game says of
+    itself, such as its affixes.
 
-    `remedy` is what to do once a damaged file is deleted. `spared` names the files of a fight's
-    directory that hold no answer, which `replace_fight` leaves where they are.
+    `earlier` names, for a query, the older texts of it whose answers its reader still accepts.
+    An answer kept under one of them is served, and stays beside what is fetched under the text
+    of today. `remedy` is what to do once a damaged file is deleted. `spared` names the files of
+    a fight's directory that hold no answer, which `replace_fight` leaves where they are.
     """
 
     def __init__(
@@ -104,11 +113,13 @@ class RawFiles:
         compressed: Callable[[str], bool],
         remedy: str,
         spared: frozenset[str] = frozenset(),
+        earlier: Mapping[str, frozenset[str]] | None = None,
     ) -> None:
         self._root = root
         self._compressed = compressed
         self._remedy = remedy
         self._spared = spared
+        self._earlier = dict(earlier or {})
 
     @property
     def root(self) -> Path:
@@ -144,11 +155,15 @@ class RawFiles:
     def stream_path(self, operation: str, variables: Mapping[str, Any]) -> Path:
         """The file that holds this request's stream, or that it would be written to."""
         fight_id = variables.get("fightId")
-        directory = self.directory(
+        directory = self._root if "code" not in variables else self.directory(
             str(variables["code"]), None if fight_id is None else int(fight_id)
         )
         return self._kept_in(directory, operation)
 
+    def _reads(self, query: str, stored: str) -> bool:
+        """Whether the reader of `query` accepts an answer kept under the text `stored`."""
+        return stored == query or stored in self._earlier.get(query, frozenset())
+
     def document(self, path: Path) -> dict[str, Any] | None:
         """One stream's whole file, or None with no file."""
         if not path.exists():
@@ -214,7 +229,7 @@ class RawFiles:
         variables: Mapping[str, Any],
     ) -> dict[str, Any] | None:
         """What `lookup` answers, from the stream's file already read."""
-        if document is None or document["query"] != query:
+        if document is None or not self._reads(query, document["query"]):
             return None
         wanted = canonical(variables)
         for response in document["responses"]:
@@ -244,13 +259,21 @@ class RawFiles:
             if any(entry.query != query for entry in group):
                 raise ValueError(f"Two query texts were fetched for one stream, {path.name}")
             document = self.document(path)
-            stored = document["responses"] if document and document["query"] == query else []
+            stored = (
+                document["responses"] if document and self._reads(query, document["query"]) else []
+            )
             fresh = {canonical(entry.variables): _response(entry) for entry in group}
             kept = [
                 response for response in stored if canonical(response["variables"]) not in fresh
             ]
             self._keep(path, query, [*kept, *fresh.values()])
 
+    def outdates(self, entry: RawEntry) -> bool:
+        """Whether saving this response would drop answers its stream holds under a text its
+        reader no longer accepts."""
+        document = self.document(self.stream_path(operation(entry.query), entry.variables))
+        return document is not None and not self._reads(entry.query, document["query"])
+
     def replace(self, entry: RawEntry) -> None:
         """Make this response the stream's only one: for what must be read afresh each run."""
         path = self.stream_path(operation(entry.query), entry.variables)
@@ -271,6 +294,15 @@ class RawFiles:
                 path.unlink()
         self.save(entries)
 
+    def remove_fight(self, report_code: str, fight_id: int) -> None:
+        """Remove one fight, and its report's own answers where none of its fights is left. A
+        fight that was never fetched, or is gone already, may have left those behind it."""
+        fight, report = self.directory(report_code, fight_id), self.directory(report_code, None)
+        if fight.is_dir():
+            shutil.rmtree(fight)
+        if report.is_dir() and not self.fight_ids(report_code):
+            shutil.rmtree(report)
+
     def entries(
         self, report_code: str, fight_id: int | None, operation: str
     ) -> list[RawEntry] | None:
@@ -352,7 +384,8 @@ class Replay:
         if payload is None:
             raise NotInRawStore(
                 f"{name} {canonical(variables)} is not in the raw store at "
-                f"{path}{self._remedy(variables)}"
+                f"{path}{self._remedy(variables)}",
+                name,
             )
         return payload
 
@@ -404,7 +437,8 @@ class Recording:
             instead = self._unless[query]
             if instead is None or self._stored(instead, variables) is not None:
                 raise NotInRawStore(
-                    f"{operation(query)} {wanted} is not in the raw store, and is not fetched here"
+                    f"{operation(query)} {wanted} is not in the raw store, and is not fetched here",
+                    operation(query),
                 )
         payload = self._fetch(query, variables)
         fetched_at = self._now().isoformat(timespec="seconds")
@@ -416,8 +450,13 @@ class Recording:
             return None
         return self._files.lookup(query, variables)
 
-    def commit(self) -> int:
-        """Write everything fetched since the last commit; how many responses that was."""
+    def commit(self, *, finished: bool = True) -> int:
+        """Write everything fetched since the last commit; how many responses that was.
+
+        Unless the fight is `finished`, a response that would drop older answers of its stream
+        is left out: they are replaced once all that takes their place is in hand."""
+        if not finished:
+            self._held = [entry for entry in self._held if not self._files.outdates(entry)]
         if self._afresh is not None and self._held:
             self._files.replace_fight(*self._afresh, self._held)
             self._afresh = None
````

- [ ] **Step 4: See them pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 8 tests/storage tests/lab/test_raw_store.py tests/lab/test_provision.py`
Expected: 162 passed.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/storage/files.py src/wowperf/storage/budget.py tests/storage/__init__.py tests/storage/test_files.py
git commit -F - <<'MESSAGE'
Keep an older answer until its replacement is in hand

A raid night of ours can be fetched again when a query's text changes. The
report of a guest's key may be archived by then, and what was stored of it
would be lost for a request that fails.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 8: Who is followed, and which keys are kept

`people.toml` is written by the commands and readable by hand. The choice of keys is the rule `wowperf character` follows, over every specialisation.

**Files:**
- Create: `src/wowperf/keys/__init__.py` (empty), `src/wowperf/keys/people.py`, `src/wowperf/keys/chosen.py`
- Test: `tests/keys/__init__.py` (empty), `tests/keys/test_people.py`, `tests/keys/test_chosen.py`, `tests/test_boundaries.py`

**Interfaces:**
- Consumes: the core's `RankedRun`, `LEVELS_BELOW_TOP` and `CharacterRef`.
- Produces: `KeyId(report_code: str, fight_id: int)`, printed `<report>/<fight>`; `Kind = Literal["mine", "guest"]`; `Person(region, realm, name, kind, added: date, keys: Mapping[int, tuple[KeyId, ...]])` with `is_at(ref) -> bool` and `held -> frozenset[KeyId]`; `PeopleFileError(ValueError)`; `read_people(path)`, `write_people(path, people)`, `with_key(person, zone_id, key) -> Person`, `keep(people, person) -> tuple[Person, ...]`; `ChosenKey(key, encounter_id, keystone_level, start_time_ms)`; `Chosen(keys, without_log)`; `choose_keys(runs, levels=()) -> Chosen`.

- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/keys/__init__.py b/tests/keys/__init__.py
new file mode 100644
index 00000000..e69de29b
diff --git a/tests/keys/test_chosen.py b/tests/keys/test_chosen.py
new file mode 100644
index 00000000..421615d1
--- /dev/null
+++ b/tests/keys/test_chosen.py
@@ -0,0 +1,43 @@
+# ABOUTME: Which ranked keys are kept: each dungeon's highest level and the one below.
+# ABOUTME: Newest first, once each, and those without a public log counted.
+
+from wowperf.domain.character.model import RankedRun
+from wowperf.keys.chosen import choose_keys
+from wowperf.keys.people import KeyId
+
+
+def run(
+    encounter: int, level: int, start: int, code: str | None, spec: str = "Arcane"
+) -> RankedRun:
+    return RankedRun(
+        encounter_id=encounter, keystone_level=level, spec=spec, start_time_ms=start,
+        report_code=code, fight_id=None if code is None else 1,
+    )
+
+
+RUNS = [
+    run(1, 16, 10, "a"), run(1, 15, 30, "b"), run(1, 14, 40, "c"), run(1, 16, 50, None),
+    run(2, 12, 20, "d", spec="Fire"), run(2, 11, 5, "e"),
+]
+
+
+def test_each_dungeon_gives_its_highest_level_and_the_one_below_newest_first() -> None:
+    chosen = choose_keys(RUNS)
+
+    assert [one.key.report_code for one in chosen.keys] == ["b", "d", "a", "e"]
+    assert chosen.without_log == 1
+
+
+def test_levels_named_replace_the_rule() -> None:
+    chosen = choose_keys(RUNS, [14, 11])
+
+    assert [one.key.report_code for one in chosen.keys] == ["c", "e"]
+    assert chosen.without_log == 0
+
+
+def test_a_key_ranked_twice_is_kept_once() -> None:
+    assert [one.key for one in choose_keys([RUNS[0], RUNS[0]]).keys] == [KeyId("a", 1)]
+
+
+def test_nothing_ranked_is_nothing_to_keep() -> None:
+    assert choose_keys([]) == ((), 0)
diff --git a/tests/keys/test_people.py b/tests/keys/test_people.py
new file mode 100644
index 00000000..58e3dc42
--- /dev/null
+++ b/tests/keys/test_people.py
@@ -0,0 +1,72 @@
+# ABOUTME: The file of people: written, read back, and refused where a hand broke it.
+# ABOUTME: Also how one character takes the place of who they were, whatever their name's case.
+
+from datetime import date
+from pathlib import Path
+
+import pytest
+
+from wowperf.keys.people import (
+    KeyId,
+    PeopleFileError,
+    Person,
+    keep,
+    read_people,
+    with_key,
+    write_people,
+)
+from wowperf.urls import CharacterRef
+
+DAY = date(2026, 12, 30)
+OURS = Person("eu", "argent-dawn", "Bríala", "mine", DAY, {47: (KeyId("abc123", 36),)})
+GUEST = Person("eu", "гордунни", "Кириллица", "guest", DAY, {})
+
+
+def test_what_is_written_is_read_back(tmp_path: Path) -> None:
+    write_people(tmp_path / "keys" / "people.toml", [OURS, GUEST])
+
+    assert read_people(tmp_path / "keys" / "people.toml") == (OURS, GUEST)
+
+
+def test_no_file_is_nobody(tmp_path: Path) -> None:
+    assert read_people(tmp_path / "people.toml") == ()
+
+
+@pytest.mark.parametrize(
+    ("text", "said"),
+    [
+        ("not toml", "cannot be read"),
+        ('[[character]]\nregion = "eu"', "lacks its 'realm'|lacks its 'kind'"),
+        ('[[character]]\nregion="eu"\nrealm="r"\nname="n"\nkind="friend"\nadded=2026-12-30',
+         "must be mine or guest"),
+        ('[[character]]\nregion="eu"\nrealm="r"\nname="n"\nkind="mine"\nadded="today"',
+         "must be a day"),
+        ('[[character]]\nregion="eu"\nrealm="r"\nname="n"\nkind="mine"\nadded=2026-12-30\n'
+         '[character.keys]\n47=["../36"]', "is not a key"),
+    ],
+)
+def test_a_file_a_hand_broke_is_refused_by_its_name(
+    tmp_path: Path, text: str, said: str
+) -> None:
+    path = tmp_path / "people.toml"
+    path.write_text(text, encoding="utf-8")
+
+    with pytest.raises(PeopleFileError, match=said) as refused:
+        read_people(path)
+
+    assert str(path) in str(refused.value)
+
+
+def test_a_key_is_added_once() -> None:
+    more = with_key(OURS, 47, KeyId("abc123", 40))
+
+    assert more.held == {KeyId("abc123", 36), KeyId("abc123", 40)}
+    assert with_key(more, 47, KeyId("abc123", 40)) == more
+
+
+def test_a_character_takes_the_place_of_who_they_were() -> None:
+    renamed_case = OURS._replace(name="BRÍALA", keys={})
+
+    assert keep([OURS, GUEST], renamed_case) == (renamed_case, GUEST)
+    assert keep([OURS], GUEST) == (OURS, GUEST)
+    assert OURS.is_at(CharacterRef("eu", "argent-dawn", "bríala", None))
diff --git a/tests/test_boundaries.py b/tests/test_boundaries.py
index c11e38d7..618a28e4 100644
--- a/tests/test_boundaries.py
+++ b/tests/test_boundaries.py
@@ -103,8 +103,8 @@ def test_a_root_with_no_python_file_is_refused_rather_than_found_clean(tmp_path:
 
 def test_the_domain_imports_nothing_that_touches_the_outside() -> None:
     banned = (
-        "wowperf.adapters", "wowperf.lab", "wowperf.storage", "wowperf.cli",
-        "httpx", "jinja2", "typer", "duckdb",
+        "wowperf.adapters", "wowperf.lab", "wowperf.keys", "wowperf.storage",
+        "wowperf.cli", "httpx", "jinja2", "typer", "duckdb",
     )
 
     assert violations(SOURCE / "domain", banned) == []
@@ -114,20 +114,25 @@ def test_only_the_lab_and_the_composition_root_import_the_lab() -> None:
     assert violations(SOURCE, ("wowperf.lab",), exempt=(SOURCE / "lab", SOURCE / "cli.py")) == []
 
 
+def test_only_the_keys_and_the_composition_root_import_the_keys() -> None:
+    """The lab is not exempt: neither component imports the other."""
+    assert violations(SOURCE, ("wowperf.keys",), exempt=(SOURCE / "keys", SOURCE / "cli.py")) == []
+
+
 def test_duckdb_is_imported_by_the_components_that_keep_a_base_only() -> None:
-    kept = (SOURCE / "lab", SOURCE / "storage")
+    kept = (SOURCE / "lab", SOURCE / "keys", SOURCE / "storage")
 
     assert violations(SOURCE, ("duckdb",), exempt=kept) == []
 
 
 def test_only_a_component_that_keeps_a_base_and_the_composition_root_import_the_storage() -> None:
-    exempt = (SOURCE / "storage", SOURCE / "lab", SOURCE / "cli.py")
+    exempt = (SOURCE / "storage", SOURCE / "lab", SOURCE / "keys", SOURCE / "cli.py")
 
     assert violations(SOURCE, ("wowperf.storage",), exempt=exempt) == []
 
 
 def test_the_storage_knows_none_of_the_components_it_serves() -> None:
-    assert violations(SOURCE / "storage", ("wowperf.lab", "wowperf.cli")) == []
+    assert violations(SOURCE / "storage", ("wowperf.lab", "wowperf.keys", "wowperf.cli")) == []
 
 
 def test_the_bucket_s_client_is_imported_by_one_module() -> None:
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n 4 tests/keys tests/test_boundaries.py`
Expected: import errors, `No module named 'wowperf.keys'`.

- [ ] **Step 3: Write the code**

````diff
diff --git a/src/wowperf/keys/__init__.py b/src/wowperf/keys/__init__.py
new file mode 100644
index 00000000..e69de29b
diff --git a/src/wowperf/keys/chosen.py b/src/wowperf/keys/chosen.py
new file mode 100644
index 00000000..3daf77d5
--- /dev/null
+++ b/src/wowperf/keys/chosen.py
@@ -0,0 +1,51 @@
+# ABOUTME: Which of a character's ranked keys are kept: the top level of each dungeon and the next.
+# ABOUTME: Whatever the specialisation: the page and the questions sort them by it afterwards.
+
+from collections.abc import Collection, Sequence
+from typing import NamedTuple
+
+from wowperf.domain.character.model import RankedRun
+from wowperf.domain.character.selection import LEVELS_BELOW_TOP
+from wowperf.keys.people import KeyId
+
+
+class ChosenKey(NamedTuple):
+    key: KeyId
+    encounter_id: int
+    keystone_level: int
+    start_time_ms: int
+
+
+class Chosen(NamedTuple):
+    """The keys to keep, newest first, and how many more the rule names that have no public log."""
+
+    keys: tuple[ChosenKey, ...]
+    without_log: int
+
+
+def choose_keys(runs: Sequence[RankedRun], levels: Collection[int] = ()) -> Chosen:
+    """The ranked keys at these levels or, when none is named, at the highest level of each
+    dungeon and down to `LEVELS_BELOW_TOP` below it."""
+    top: dict[int, int] = {}
+    for run in runs:
+        top[run.encounter_id] = max(run.keystone_level, top.get(run.encounter_id, 0))
+    wanted = [
+        run for run in runs
+        if (
+            run.keystone_level in levels if levels
+            else run.keystone_level >= top[run.encounter_id] - LEVELS_BELOW_TOP
+        )
+    ]
+    found = {
+        KeyId(run.report_code, run.fight_id): run
+        for run in wanted
+        if run.report_code is not None and run.fight_id is not None
+    }
+    keys = [
+        ChosenKey(key, run.encounter_id, run.keystone_level, run.start_time_ms)
+        for key, run in found.items()
+    ]
+    return Chosen(
+        tuple(sorted(keys, key=lambda one: one.start_time_ms, reverse=True)),
+        sum(1 for run in wanted if run.report_code is None or run.fight_id is None),
+    )
diff --git a/src/wowperf/keys/people.py b/src/wowperf/keys/people.py
new file mode 100644
index 00000000..0f606260
--- /dev/null
+++ b/src/wowperf/keys/people.py
@@ -0,0 +1,134 @@
+# ABOUTME: The file of the characters followed: whose they are, since when, and their keys.
+# ABOUTME: The raw answers say nothing of who a key is kept for, so this file alone does.
+
+import json
+import re
+import tomllib
+from collections.abc import Iterable, Mapping
+from datetime import date
+from pathlib import Path
+from typing import Literal, NamedTuple, get_args
+
+from wowperf.adapters.cache.disk import write_atomically
+from wowperf.urls import REPORT_CODE, CharacterRef
+
+Kind = Literal["mine", "guest"]
+
+
+class KeyId(NamedTuple):
+    """One key, by its report and its fight there."""
+
+    report_code: str
+    fight_id: int
+
+    def __str__(self) -> str:
+        return f"{self.report_code}/{self.fight_id}"
+
+
+class Person(NamedTuple):
+    """One character followed, and their keys by the zone they were ranked in."""
+
+    region: str
+    realm: str
+    name: str
+    kind: Kind
+    added: date
+    keys: Mapping[int, tuple[KeyId, ...]]
+
+    def is_at(self, ref: CharacterRef) -> bool:
+        return (self.region, self.realm, self.name.casefold()) == (
+            ref.region, ref.realm, ref.name.casefold()
+        )
+
+    @property
+    def held(self) -> frozenset[KeyId]:
+        return frozenset(key for keys in self.keys.values() for key in keys)
+
+
+class PeopleFileError(ValueError):
+    """A file of people that cannot be read as one."""
+
+
+def _key(value: object) -> KeyId:
+    match = re.fullmatch(rf"({REPORT_CODE.pattern})/(\d+)", str(value))
+    if match is None:
+        raise ValueError(f"{value!r} is not a key, written <report>/<fight>")
+    return KeyId(match[1], int(match[2]))
+
+
+def _person(row: Mapping[str, object]) -> Person:
+    kind, added, keys = row["kind"], row["added"], row.get("keys", {})
+    if kind not in get_args(Kind):
+        raise ValueError(f"kind is {kind!r}, and must be mine or guest")
+    if type(added) is not date:
+        raise ValueError(f"added is {added!r}, and must be a day, such as 2026-12-30")
+    if not isinstance(keys, dict):
+        raise ValueError("keys must name the keys of each zone")
+    return Person(
+        str(row["region"]), str(row["realm"]), str(row["name"]),
+        "mine" if kind == "mine" else "guest", added,
+        {int(zone): tuple(_key(one) for one in listed) for zone, listed in keys.items()},
+    )
+
+
+def read_people(path: Path) -> tuple[Person, ...]:
+    """Everybody followed, in the file's order; nobody where there is no file."""
+    if not path.exists():
+        return ()
+    try:
+        document = tomllib.loads(path.read_text(encoding="utf-8-sig"))
+        return tuple(_person(row) for row in document.get("character", ()))
+    except KeyError as error:
+        raise PeopleFileError(f"{path}: a character lacks its {error}") from error
+    except (ValueError, TypeError, AttributeError) as error:
+        # TOMLDecodeError and UnicodeDecodeError both subclass ValueError.
+        raise PeopleFileError(f"{path} cannot be read: {error}") from error
+
+
+def write_people(path: Path, people: Iterable[Person]) -> None:
+    """Write the file whole. A comment a hand left in it is not kept."""
+    lines = [
+        "# The characters whose Mythic+ keys are kept here, written by `wowperf keys`.",
+        "# Under [character.keys], each zone's id names the keys kept: <report>/<fight>.",
+    ]
+    for one in people:
+        lines += [
+            "",
+            "[[character]]",
+            # A JSON string is a TOML basic string.
+            *(
+                f"{field} = {json.dumps(value, ensure_ascii=False)}"
+                for field, value in (
+                    ("region", one.region), ("realm", one.realm), ("name", one.name),
+                    ("kind", one.kind),
+                )
+            ),
+            f"added = {one.added.isoformat()}",
+            "",
+            "[character.keys]",
+        ]
+        for zone, keys in sorted(one.keys.items()):
+            lines.append(f"{zone} = [")
+            lines += [f'    "{key}",' for key in sorted(keys)]
+            lines.append("]")
+    path.parent.mkdir(parents=True, exist_ok=True)
+    write_atomically(path, "\n".join(lines) + "\n")
+
+
+def with_key(person: Person, zone_id: int, key: KeyId) -> Person:
+    """The same character, with one key more."""
+    kept = person.keys.get(zone_id, ())
+    return person if key in kept else person._replace(
+        keys={**person.keys, zone_id: (*kept, key)}
+    )
+
+
+def keep(people: Iterable[Person], person: Person) -> tuple[Person, ...]:
+    """Everybody, `person` taking the place of who they were, or the last one."""
+    ref = CharacterRef(person.region, person.realm, person.name, None)
+    others = list(people)
+    for number, one in enumerate(others):
+        if one.is_at(ref):
+            others[number] = person
+            return tuple(others)
+    return (*others, person)
````

- [ ] **Step 4: See them pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 8 tests/keys tests/test_boundaries.py`
Expected: 30 passed.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/keys/__init__.py src/wowperf/keys/people.py src/wowperf/keys/chosen.py tests/keys/__init__.py tests/keys/test_people.py tests/keys/test_chosen.py tests/test_boundaries.py
git commit -F - <<'MESSAGE'
Say whose Mythic+ keys are kept, and which

The raw answers name no owner, since one key can be there for two people. A
small file says who is followed and which keys are theirs.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 9: Every stream of one key

One function lists what is read of a key. Fetching runs it over the API and loading over the disk, so neither can want what the other lacks. The party's damage by ability comes from one table, whose fields were read live on 2026-12-30.

**Files:**
- Create: `src/wowperf/keys/raw.py`, `src/wowperf/keys/streams.py`
- Modify: `src/wowperf/adapters/wcl/queries.py`, `src/wowperf/adapters/wcl/growing_report.py`
- Test: `tests/keys/fixture.py`, `tests/keys/test_streams.py`

**Interfaces:**
- Consumes: `assemble_run`, `read_debuff_log` (6); `RawFiles`, `NotInRawStore.operation` (7); `KeyId` (8).
- Produces: `DAMAGE_BY_ABILITY_QUERY`; `key_files(root: Path) -> RawFiles`; `keys_held(files) -> tuple[KeyId, ...]`; `AbilityDamage(actor_id, player_name, ability_id, ability_name, amount)`; `KeyStreams(loaded, servers, report_start_ms, debuffs, damage, lacking)`; `read_key(source: Execute, report_code: str, fight_id: int) -> KeyStreams`. In the tests, `KeysApi`, with `client()`, `asked`, `outages`, `null`, `gone`, `started`, `fights` and `ranks`.

- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/keys/fixture.py b/tests/keys/fixture.py
new file mode 100644
index 00000000..9e1ba17e
--- /dev/null
+++ b/tests/keys/fixture.py
@@ -0,0 +1,218 @@
+# ABOUTME: A small Warcraft Logs for the keys' tests: one report, two keys, a party of two.
+# ABOUTME: Answers every operation a key asks for, records each, and can refuse or fail some.
+
+import copy
+import json
+import re
+from collections.abc import Callable
+from datetime import UTC, datetime
+from pathlib import Path
+from typing import Any
+
+import httpx
+
+from wowperf.adapters.wcl.auth import TokenProvider
+from wowperf.adapters.wcl.client import WclClient
+from wowperf.keys.raw import key_files
+from wowperf.storage.files import RawFiles
+
+CODE = "abc123"
+WHEN = datetime(2026, 12, 30, 20, 0, tzinfo=UTC)
+ENDED_LONG_AGO = 1_700_000_000_000
+"""The report's start, in epoch ms: read at `WHEN`, its fight list can no longer change."""
+
+MAGE, WARRIOR = 693, 694
+FIRST, SECOND = 36, 40
+"""The two keys: the first at +16, the second at +15, an hour later."""
+
+HOUR_MS = 3_600_000
+CHARACTER_URL = "https://www.warcraftlogs.com/character/eu/argent-dawn/Emberkin?zone=47"
+GUEST_URL = "https://www.warcraftlogs.com/character/eu/argent-dawn/Stonewake?zone=47"
+
+
+def fight(fight_id: int, start: int, level: int) -> dict[str, Any]:
+    return {
+        "id": fight_id, "name": "Den of Nalorakk", "encounterID": 12660,
+        "startTime": start, "endTime": start + 1_920_000, "kill": True,
+        "keystoneLevel": level, "keystoneAffixes": [9, 10], "keystoneTime": 1_909_000,
+        "keystoneBonus": 1, "countReached": 744, "countRequired": 729,
+        "npcCountMap": {"241874": 5, "244889": 35},
+        "friendlyPlayers": [MAGE, WARRIOR], "friendlySpecs": ["Arcane", "Protection"],
+        "friendlyItemLevels": [318, 321],
+        "dungeonPulls": [
+            {"id": 1, "name": "Trash", "encounterID": 0, "startTime": start + 1_000,
+             "endTime": start + 5_000, "kill": True, "x": 10, "y": 20,
+             "enemyNPCs": [{"id": 699, "gameID": 241874}]},
+            {"id": 2, "name": "Boss", "encounterID": 99001, "startTime": start + 9_000,
+             "endTime": start + 20_000, "kill": True, "x": 30, "y": 40,
+             "enemyNPCs": [{"id": 702, "gameID": 244889}]},
+        ],
+    }
+
+
+def report_of(**fields: Any) -> dict[str, Any]:
+    return {"reportData": {"report": fields}}
+
+
+def event_rows(name: str, start: int) -> list[dict[str, Any]]:
+    """Each stream's rows for the key that starts at `start`, in the log's own milliseconds."""
+    rows: dict[str, list[dict[str, Any]]] = {
+        "Casts": [
+            {"type": "cast", "sourceID": MAGE, "abilityGameID": 100, "timestamp": 2_000,
+             "targetID": 699, "hitPoints": 61_200, "maxHitPoints": 99_000},
+            {"type": "cast", "sourceID": WARRIOR, "abilityGameID": 101, "timestamp": 2_500},
+        ],
+        "Deaths": [{"type": "death", "sourceID": -1, "targetID": MAGE, "timestamp": 4_800,
+                    "killingAbilityGameID": 500}],
+        "EnemyCasts": [{"type": "begincast", "sourceID": 699, "abilityGameID": 200,
+                        "timestamp": 3_000}],
+        "Interrupts": [{"type": "interrupt", "abilityGameID": 300, "extraAbilityGameID": 200,
+                        "sourceID": WARRIOR, "targetID": 699, "targetInstance": 1,
+                        "timestamp": 3_500}],
+        "EnemyDeaths": [{"type": "death", "targetID": 702, "timestamp": 15_000}],
+        "DamageTaken": [{"type": "damage", "abilityGameID": 500, "targetID": MAGE,
+                         "sourceID": 699, "amount": 700, "unmitigatedAmount": 1_000,
+                         "absorbed": 100, "mitigated": 200, "buffs": "774.100.",
+                         "timestamp": 4_000}],
+        "Healing": [{"type": "heal", "abilityGameID": 774, "sourceID": WARRIOR,
+                     "targetID": MAGE, "amount": 300, "timestamp": 4_500}],
+        "Resurrects": [{"type": "resurrect", "abilityGameID": 61999, "sourceID": WARRIOR,
+                        "targetID": MAGE, "timestamp": 9_000}],
+        "EnemyDebuffs": [
+            {"type": "applydebuff", "abilityGameID": 55078, "sourceID": WARRIOR,
+             "targetID": 702, "timestamp": 10_000},
+            {"type": "removedebuff", "abilityGameID": 55078, "sourceID": WARRIOR,
+             "targetID": 702, "timestamp": 15_000},
+        ],
+    }
+    return [{**row, "timestamp": start + row["timestamp"]} for row in rows[name]]
+
+
+class KeysApi:
+    """The API, as a plain `Client` and as the transport of a real one.
+
+    `asked` lists each operation with the fight it names, 0 where it names none. `outages` maps
+    such a pair to how many times it fails, by an error of the API's. `null` names the operations
+    whose table comes back null. `gone` answers a null report, as an archived one does.
+    `ranks` is what the character's rankings hold, by dungeon."""
+
+    def __init__(self) -> None:
+        self.asked: list[tuple[str, int]] = []
+        self.outages: dict[tuple[str, int], int] = {}
+        self.gone = False
+        self.null: set[str] = set()
+        self.started = ENDED_LONG_AGO
+        self.fights = [fight(FIRST, 0, 16), fight(SECOND, HOUR_MS, 15)]
+        self.ranks = [self.rank(FIRST, 16, 0), self.rank(SECOND, 15, HOUR_MS)]
+        self.spent = 10.0
+        self.cost = 1.0
+
+    def rank(
+        self, fight_id: int | None, level: int, start: int, code: str = CODE
+    ) -> dict[str, Any]:
+        return {
+            "bracketData": level, "spec": "Arcane", "startTime": ENDED_LONG_AGO + start,
+            "report": {"code": code, "fightID": fight_id},
+        }
+
+    def count(self, name: str) -> int:
+        return sum(1 for asked, _ in self.asked if asked == name)
+
+    def answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
+        """The `data` block of one operation."""
+        if self.gone and "code" in variables:
+            return {"reportData": {"report": None}}
+        of_fight = {one["id"]: one["startTime"] for one in self.fights}
+        start = of_fight.get(variables.get("fightId"), 0)
+        whole: dict[str, Callable[[], dict[str, Any]]] = {
+            "Fights": lambda: report_of(
+                code=CODE, title="Keys", startTime=self.started,
+                endTime=self.started + max(one["endTime"] for one in self.fights),
+                fights=self.fights,
+                masterData={"actors": [
+                    {"id": MAGE, "name": "Emberkin", "subType": "Mage", "server": "ArgentDawn"},
+                    {"id": WARRIOR, "name": "Stonewake", "subType": "Warrior", "server": "Hyjal"},
+                ]},
+            ),
+            "Abilities": lambda: report_of(masterData={"abilities": [
+                {"gameID": 100, "name": "Arcane Blast", "icon": "spell_a.jpg"},
+                {"gameID": 500, "name": "Shadow Crash", "icon": "spell_b.jpg"},
+                {"gameID": 55078, "name": "Rend", "icon": "spell_c.jpg"},
+            ]}),
+            "Actors": lambda: report_of(masterData={"actors": [
+                {"id": 699, "gameID": 241874, "type": "NPC", "subType": "NPC", "name": "Add"},
+                {"id": 702, "gameID": 244889, "type": "NPC", "subType": "Boss", "name": "Boss"},
+            ]}),
+            "Talents": lambda: report_of(
+                fights=[{"id": variables["fightId"], f"a{MAGE}": "C4DAAAAA"}]
+            ),
+            "PlayerDetails": lambda: report_of(playerDetails={"data": {"playerDetails": {"dps": [
+                {"id": MAGE, "combatantInfo": {
+                    "gear": [], "stats": {"Crit": {"min": 904, "max": 904},
+                                          "Haste": {"min": 1_200, "max": 1_200}},
+                }},
+            ]}}}),
+            "DamageDoneGraph": lambda: report_of(graph={"data": {
+                "series": [], "startTime": 0, "endTime": 0,
+            }}),
+            "AuraTable": lambda: report_of(onSelf={"data": {"auras": [
+                {"guid": 774, "name": "Rejuvenation", "totalUptime": 3_000, "totalUses": 1,
+                 "bands": [{"startTime": start + 1_000, "endTime": start + 4_000}]},
+            ]}}),
+            "DamageByAbility": lambda: report_of(byAbility={"data": {"entries": [
+                {"guid": 100, "name": "Arcane Blast", "total": 900, "sources": [
+                    {"name": "Emberkin", "total": 900, "type": "Mage"},
+                ]},
+                {"guid": 1, "name": "Melee", "total": 60, "sources": [
+                    {"name": "Stonewake", "total": 50, "type": "Warrior"},
+                    {"name": "Emberkin", "total": 10, "type": "Mage"},
+                ]},
+            ]}}),
+            "Affixes": lambda: {"gameData": {"affixes": [
+                {"id": 9, "name": "Tyrannical"}, {"id": 10, "name": "Fortified"},
+            ]}},
+            "Zone": lambda: {"worldData": {"zone": {
+                "id": 47, "name": "Season 1", "expansion": {"id": 6, "name": "Midnight"},
+                "difficulties": [{"id": 10, "name": "Dungeon"}],
+                "encounters": [{"id": 12660, "name": "Den of Nalorakk"}],
+            }}},
+            "CharacterRuns": lambda: {"characterData": {"character": {
+                "id": 1, "hidden": False, "e12660": {"ranks": self.ranks},
+            }}},
+            "RateLimit": dict,
+        }
+        if name in self.null:
+            return report_of(onSelf=None, byAbility=None)
+        if name in whole:
+            return whole[name]()
+        return report_of(events={"data": event_rows(name, start), "nextPageTimestamp": None})
+
+    def handler(self, request: httpx.Request) -> httpx.Response:
+        if request.url.path == "/oauth/token":
+            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
+        body = json.loads(request.content)
+        found = re.search(r"query\s+(\w+)", body["query"])
+        assert found is not None
+        name, variables = found[1], body.get("variables") or {}
+        key = (name, int(variables.get("fightId") or 0))
+        if name != "RateLimit":
+            self.asked.append(key)
+        if self.outages.get(key, 0):
+            self.outages[key] -= 1
+            return httpx.Response(200, json={"errors": [{"message": "the query failed"}]})
+        quota = {"limitPerHour": 3600, "pointsSpentThisHour": self.spent, "pointsResetIn": 1_800}
+        self.spent += self.cost
+        data = copy.deepcopy(self.answer(name, variables))
+        return httpx.Response(200, json={"data": {**data, "rateLimitData": quota}})
+
+    def client(self) -> WclClient:
+        http = httpx.Client(transport=httpx.MockTransport(self.handler))
+        return WclClient(TokenProvider("id", "secret", http), http)
+
+
+def no_wait(_: float) -> None:
+    raise AssertionError("nothing here waits for a reset")
+
+
+def files_under(root: Path) -> RawFiles:
+    return key_files(root / "raw")
diff --git a/tests/keys/test_streams.py b/tests/keys/test_streams.py
new file mode 100644
index 00000000..d70f27cf
--- /dev/null
+++ b/tests/keys/test_streams.py
@@ -0,0 +1,102 @@
+# ABOUTME: One key read through a payload source: every stream, and what it is read without.
+# ABOUTME: Tests the party's damage by ability too, which comes from one table for everybody.
+
+from collections.abc import Callable
+from typing import Any
+
+import pytest
+
+from tests.keys.fixture import CODE, FIRST, MAGE, SECOND, WARRIOR, KeysApi
+from wowperf.adapters.wcl.queries import operation_name
+from wowperf.domain.model import Player
+from wowperf.keys.streams import AbilityDamage, build_damage_by_ability, read_key
+from wowperf.storage.files import NotInRawStore
+
+
+def source(*lacking: str) -> Callable[[str, dict[str, Any]], dict[str, Any]]:
+    """The fixture's answers, as a raw store without the streams named would give them."""
+    api = KeysApi()
+
+    def answer(query: str, variables: dict[str, Any]) -> dict[str, Any]:
+        name = operation_name(query)
+        assert name is not None
+        if name in lacking:
+            raise NotInRawStore(f"{name} is not here", name)
+        return api.answer(name, variables)
+
+    return answer
+
+
+def test_a_key_is_read_whole() -> None:
+    read = read_key(source(), CODE, FIRST)
+
+    assert read.lacking == ()
+    assert [one.keystone_level for one in (read.loaded.run,)] == [16]
+    assert read.loaded.run.affix_names == ("Tyrannical", "Fortified")
+    assert [len(one.on_self) for one in read.loaded.auras] == [1, 1]
+    assert read.servers == {MAGE: "ArgentDawn", WARRIOR: "Hyjal"}
+    assert read.debuffs is not None and len(read.debuffs.events) == 2
+    assert read.damage == (
+        AbilityDamage(MAGE, "Emberkin", 100, "Arcane Blast", 900),
+        AbilityDamage(WARRIOR, "Stonewake", 1, "Melee", 50),
+        AbilityDamage(MAGE, "Emberkin", 1, "Melee", 10),
+    )
+
+
+def test_the_second_key_of_a_report_reads_its_own_window() -> None:
+    read = read_key(source(), CODE, SECOND)
+
+    assert [one.timestamp_ms for one in read.loaded.deaths] == [3_604_800]
+
+
+@pytest.mark.parametrize(
+    ("name", "empty"),
+    [
+        ("Talents", lambda read: read.loaded.players[0].talent_import_string is None),
+        ("PlayerDetails", lambda read: read.loaded.players[0].loadout is None),
+        ("DamageDoneGraph", lambda read: read.loaded.damage_done == ()),
+        ("Healing", lambda read: read.loaded.healing == ()),
+        ("AuraTable", lambda read: read.loaded.auras == ()),
+        ("EnemyDebuffs", lambda read: read.debuffs is None),
+        ("DamageByAbility", lambda read: read.damage is None),
+    ],
+)
+def test_a_key_is_read_without_a_stream_it_can_do_without_and_names_it(
+    name: str, empty: Callable[[Any], bool]
+) -> None:
+    read = read_key(source(name), CODE, FIRST)
+
+    assert read.lacking == (name,)
+    assert empty(read)
+    assert len(read.loaded.casts) == 2
+
+
+def test_several_missing_streams_are_all_named() -> None:
+    read = read_key(source("Talents", "Healing", "DamageByAbility"), CODE, FIRST)
+
+    assert read.lacking == ("Talents", "Healing", "DamageByAbility")
+
+
+@pytest.mark.parametrize("name", ["Fights", "Casts", "Deaths", "DamageTaken", "Resurrects"])
+def test_a_key_is_not_read_without_a_stream_that_would_make_it_look_quiet(name: str) -> None:
+    with pytest.raises(NotInRawStore, match=name):
+        read_key(source(name), CODE, FIRST)
+
+
+def test_affixes_read_as_their_ids_where_the_game_s_table_is_not_here() -> None:
+    assert read_key(source("Affixes"), CODE, FIRST).loaded.run.affix_names == ("9", "10")
+
+
+def test_damage_of_two_players_of_one_name_and_class_belongs_to_neither() -> None:
+    twins = [
+        Player(actor_id=one, name="Emberkin", class_name="Mage", spec="Fire", item_level=1)
+        for one in (1, 2)
+    ]
+    payload = {"reportData": {"report": {"byAbility": {"data": {"entries": [
+        {"guid": 5, "name": "Fireball",
+         "sources": [{"name": "Emberkin", "type": "Mage", "total": 7}]},
+    ]}}}}}
+
+    assert build_damage_by_ability(payload, twins) == (
+        AbilityDamage(None, "Emberkin", 5, "Fireball", 7),
+    )
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n 4 tests/keys/test_streams.py`
Expected: import errors, `cannot import name 'AbilityDamage'` or no module `wowperf.keys.raw`.

- [ ] **Step 3: Write the code**

````diff
diff --git a/src/wowperf/adapters/wcl/growing_report.py b/src/wowperf/adapters/wcl/growing_report.py
index 0754544d..0fac789e 100644
--- a/src/wowperf/adapters/wcl/growing_report.py
+++ b/src/wowperf/adapters/wcl/growing_report.py
@@ -9,6 +9,7 @@ from wowperf.adapters.wcl.queries import (
     ABILITY_TAKEN_TABLE_QUERY,
     ACTORS_QUERY,
     AURA_TABLE_QUERY,
+    DAMAGE_BY_ABILITY_QUERY,
     DAMAGE_DONE_TARGETS_QUERY,
     NPC_ACTORS_QUERY,
     PLAYER_DETAILS_QUERY,
@@ -73,6 +74,7 @@ def requests_without_the_window(report_code: str, fight: dict[str, Any]) -> list
     requests: list[Request] = [
         (PLAYER_DETAILS_QUERY, of_fight),
         (ABILITY_TAKEN_TABLE_QUERY, of_fight),
+        (DAMAGE_BY_ABILITY_QUERY, of_fight),
         (talents_query(players), of_fight),
         (REPORT_RANKINGS_QUERY, {**of_fight, "metric": "dps"}),
         (REPORT_RANKINGS_QUERY, {**of_fight, "metric": "bossdps"}),
diff --git a/src/wowperf/adapters/wcl/queries.py b/src/wowperf/adapters/wcl/queries.py
index 71047ebc..0159f20d 100644
--- a/src/wowperf/adapters/wcl/queries.py
+++ b/src/wowperf/adapters/wcl/queries.py
@@ -869,6 +869,21 @@ query DamageDoneTargets($code: String!, $fightId: Int!, $sourceId: Int!) {
 """
 
 
+# A whole Mythic+ party's damage by ability, in one table: each row's `sources` name who dealt it,
+# by name and class, their pets' share included. They stop at five, and a party is five: on a raid
+# they would leave players out. Measured 2026-12-30 at 2.17 points, against 1 to 2 for each player
+# asked for alone, with the same figures -- see `.claude/skills/wcl-api/references/damage.md`.
+DAMAGE_BY_ABILITY_QUERY = """
+query DamageByAbility($code: String!, $fightId: Int!) {
+  reportData {
+    report(code: $code, allowUnlisted: true) {
+      byAbility: table(fightIDs: [$fightId], dataType: DamageDone, viewBy: Ability)
+    }
+  }
+}
+"""
+
+
 def talents_query(actor_ids: Sequence[int]) -> str:
     """One aliased `talentImportCode` per player.
 
diff --git a/src/wowperf/keys/raw.py b/src/wowperf/keys/raw.py
new file mode 100644
index 00000000..94d70cf9
--- /dev/null
+++ b/src/wowperf/keys/raw.py
@@ -0,0 +1,22 @@
+# ABOUTME: Where the raw answers of the keys are, and which keys they are of.
+# ABOUTME: A key is kept once, whoever it is kept for: nothing here says who.
+
+from pathlib import Path
+
+from wowperf.keys.people import KeyId
+from wowperf.storage.files import RawFiles
+
+
+def key_files(root: Path) -> RawFiles:
+    """The raw answers of every key, each stream under gzip."""
+    return RawFiles(
+        root, compressed=lambda _: True,
+        remedy="run `wowperf keys add` for its character again, which fetches it and spends quota",
+    )
+
+
+def keys_held(files: RawFiles) -> tuple[KeyId, ...]:
+    """Every key with a directory in the raw store."""
+    return tuple(
+        KeyId(code, fight_id) for code in files.reports() for fight_id in files.fight_ids(code)
+    )
diff --git a/src/wowperf/keys/streams.py b/src/wowperf/keys/streams.py
new file mode 100644
index 00000000..c52d88f4
--- /dev/null
+++ b/src/wowperf/keys/streams.py
@@ -0,0 +1,159 @@
+# ABOUTME: Everything the base keeps of one Mythic+ key, read through any payload source.
+# ABOUTME: Fetching a key and loading it both call this, so neither can want what the other lacks.
+
+from collections.abc import Callable, Sequence
+from typing import Any, NamedTuple
+
+from wowperf.adapters.wcl.ingest import build_player_auras, select_keystone_fight
+from wowperf.adapters.wcl.pagination import Execute
+from wowperf.adapters.wcl.queries import (
+    AFFIXES_QUERY,
+    AURA_TABLE_QUERY,
+    DAMAGE_BY_ABILITY_QUERY,
+    DAMAGE_DONE_GRAPH_QUERY,
+    ENEMY_DEBUFFS_QUERY,
+    HEALING_QUERY,
+    PLAYER_DETAILS_QUERY,
+)
+from wowperf.adapters.wcl.repository import RunPart, assemble_run, read_debuff_log, read_report
+from wowperf.domain.auras import PlayerAuras
+from wowperf.domain.debuffs import DebuffLog
+from wowperf.domain.model import LoadedRun, Player
+from wowperf.storage.files import NotInRawStore, operation
+
+DONE_WITHOUT: dict[str, RunPart] = {
+    "Talents": "talents",
+    operation(PLAYER_DETAILS_QUERY): "loadouts",
+    operation(DAMAGE_DONE_GRAPH_QUERY): "damage_graph",
+    operation(HEALING_QUERY): "healing",
+}
+"""The streams of the core's assembly a key is read without, by the part each one is. Any other
+it lacks stops the key: read without its casts or its deaths, it would look like a quiet one."""
+
+
+class AbilityDamage(NamedTuple):
+    """What one player did with one ability over the key, their pets' share included.
+    `actor_id` is None where the party does not say whose it is (`_dealer`)."""
+
+    actor_id: int | None
+    player_name: str
+    ability_id: int
+    ability_name: str
+    amount: int
+
+
+class KeyStreams(NamedTuple):
+    """One key as its answers tell it. `debuffs` and `damage` are None where the raw store lacks
+    them, and `lacking` names every stream the key was read without."""
+
+    loaded: LoadedRun
+    servers: dict[int, str]
+    report_start_ms: int
+    debuffs: DebuffLog | None
+    damage: tuple[AbilityDamage, ...] | None
+    lacking: tuple[str, ...]
+
+
+def affix_names(source: Execute, affix_ids: Sequence[int]) -> tuple[str, ...]:
+    """The affixes by name, or by their id as text where the game's table is not here or does
+    not list one: a header of ids is better than a key left out."""
+    try:
+        rows = source(AFFIXES_QUERY, {})["gameData"]["affixes"]
+    except NotInRawStore:
+        rows = []
+    names = {int(row["id"]): str(row["name"]) for row in rows}
+    return tuple(names.get(affix_id, str(affix_id)) for affix_id in affix_ids)
+
+
+def _assembled(source: Execute, report_code: str, fight_id: int, lacking: list[str]) -> LoadedRun:
+    """The key as the core assembles it, without the parts the raw store lacks, each named."""
+    skip: frozenset[RunPart] = frozenset()
+    while True:
+        try:
+            return assemble_run(
+                source, report_code, fight_id, skip=skip,
+                affix_names=lambda affix_ids: affix_names(source, affix_ids),
+            )
+        except NotInRawStore as error:
+            part = DONE_WITHOUT.get(error.operation)
+            if part is None:
+                raise
+            lacking.append(error.operation)
+            skip |= {part}
+
+
+def _dealer(players: Sequence[Player], name: str, class_name: str) -> int | None:
+    """The one member of the party of this name and class: the table says no more of whose damage
+    it is. None where two share both."""
+    found = [one.actor_id for one in players if (one.name, one.class_name) == (name, class_name)]
+    return found[0] if len(found) == 1 else None
+
+
+def build_damage_by_ability(
+    payload: dict[str, Any], players: Sequence[Player]
+) -> tuple[AbilityDamage, ...]:
+    """Each player's damage by ability, from one table for the whole party.
+
+    A row's `sources` stop at five, and a party is five, so one request answers for everybody
+    (`wcl-api` skill, `references/damage.md`)."""
+    rows = payload["reportData"]["report"]["byAbility"]["data"].get("entries") or ()
+    return tuple(
+        AbilityDamage(
+            _dealer(players, str(one["name"]), str(one["type"])), str(one["name"]),
+            int(row["guid"]), str(row["name"]), int(one["total"]),
+        )
+        for row in rows
+        for one in row["sources"]
+    )
+
+
+def read_key(source: Execute, report_code: str, fight_id: int) -> KeyStreams:
+    """Every stream of one key. Over a raw store that lacks one the key can be read without, it
+    is left out and named; over the network, everything is asked for."""
+    lacking: list[str] = []
+
+    def optional[T](query: str, ask: Callable[[], T]) -> T | None:
+        try:
+            return ask()
+        except NotInRawStore as error:
+            if error.operation != operation(query):
+                raise
+            lacking.append(error.operation)
+            return None
+
+    report = read_report(source, report_code)
+    fight = select_keystone_fight(report["fights"], fight_id)
+    loaded = _assembled(source, report_code, fight_id, lacking)
+    players = loaded.run.players
+
+    def auras() -> tuple[PlayerAuras, ...]:
+        return tuple(
+            build_player_auras(
+                source(
+                    AURA_TABLE_QUERY,
+                    {"code": report_code, "fightId": fight_id, "actorId": player.actor_id},
+                ),
+                player.actor_id,
+            )
+            for player in players
+        )
+
+    def damage() -> tuple[AbilityDamage, ...]:
+        payload = source(DAMAGE_BY_ABILITY_QUERY, {"code": report_code, "fightId": fight_id})
+        return build_damage_by_ability(payload, players)
+
+    present = set(fight.get("friendlyPlayers") or ())
+    return KeyStreams(
+        loaded=loaded.model_copy(update={"auras": optional(AURA_TABLE_QUERY, auras) or ()}),
+        servers={
+            actor["id"]: actor["server"]
+            for actor in (report.get("masterData") or {}).get("actors") or ()
+            if actor["id"] in present and actor.get("server")
+        },
+        report_start_ms=int(report["startTime"]),
+        debuffs=optional(
+            ENEMY_DEBUFFS_QUERY, lambda: read_debuff_log(source, report_code, fight_id)
+        ),
+        damage=optional(DAMAGE_BY_ABILITY_QUERY, damage),
+        lacking=tuple(lacking),
+    )
````

- [ ] **Step 4: See them pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 8 tests/keys tests/adapters/wcl/test_growing_report.py tests/adapters/wcl/test_queries.py`
Expected: 67 passed.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/keys/raw.py src/wowperf/keys/streams.py src/wowperf/adapters/wcl/queries.py src/wowperf/adapters/wcl/growing_report.py tests/keys/fixture.py tests/keys/test_streams.py
git commit -F - <<'MESSAGE'
Read every stream of one Mythic+ key

Fetching a key and loading it read the same list of streams. A key lacking one
it can be read without is read, and names it: an empty table must not pass for
a quiet key.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 10: Fetching keys

A key already here asks for nothing, one that lacks a stream asks for that stream, and one whose log grew is fetched whole again. A key that fails is named and the next is tried.

**Files:**
- Create: `src/wowperf/keys/fetch.py`
- Test: `tests/keys/test_fetch.py`

**Interfaces:**
- Consumes: `read_key`, `key_files`, `KeysApi` (9); `record_fight`, `Capped`, `points_left` (4, 7).
- Produces: `KEY_POINTS = 30.0`; `Fetched(here, left, failed)`; `refresh_fight_list(client, files, report_code, now) -> list[dict]`; `refresh_affixes(client, files, affix_ids, now)`; `is_here(files, report_code, fight) -> bool`; `fetch_keys(client, files, keys, *, reserve, sleep, say, now) -> Fetched`.

- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/keys/test_fetch.py b/tests/keys/test_fetch.py
new file mode 100644
index 00000000..fd88acdc
--- /dev/null
+++ b/tests/keys/test_fetch.py
@@ -0,0 +1,197 @@
+# ABOUTME: Fetching keys into the raw store: whole, once, again when a log grew, or under a ceiling.
+# ABOUTME: Over the fixture's API, through the project's own client.
+
+from datetime import datetime
+from pathlib import Path
+
+import pytest
+
+from tests.keys.fixture import CODE, FIRST, SECOND, WHEN, KeysApi, files_under, no_wait
+from wowperf.adapters.wcl.queries import AURA_TABLE_QUERY, DEATHS_QUERY, FIGHTS_QUERY
+from wowperf.keys import streams
+from wowperf.keys.fetch import KEY_POINTS, Fetched, fetch_keys
+from wowperf.keys.people import KeyId
+from wowperf.keys.streams import read_key
+from wowperf.storage.budget import Capped, Client
+from wowperf.storage.files import RawFiles, Replay
+
+ONE, TWO = KeyId(CODE, FIRST), KeyId(CODE, SECOND)
+
+
+def fetch(client: Client, files: RawFiles, *keys: KeyId) -> Fetched:
+    return fetch_keys(client, files, keys, sleep=no_wait, now=lambda: WHEN)
+
+
+def test_a_fetched_key_is_read_back_whole_without_the_network(tmp_path: Path) -> None:
+    api, files = KeysApi(), files_under(tmp_path)
+
+    fetched = fetch(api.client(), files, ONE)
+
+    assert fetched == Fetched((ONE,), (), ())
+    assert read_key(Replay(files), CODE, FIRST).lacking == ()
+    assert files.fight_ids(CODE) == (FIRST,)
+
+
+def test_every_stream_is_compressed_and_the_game_s_own_sits_at_the_root(tmp_path: Path) -> None:
+    api, files = KeysApi(), files_under(tmp_path)
+
+    fetch(api.client(), files, ONE)
+
+    kept = [path for path in (tmp_path / "raw").rglob("*") if path.is_file()]
+    assert {path.suffix for path in kept} == {".gz"}
+    assert (tmp_path / "raw" / "Affixes.json.gz").is_file()
+
+
+def test_a_key_already_here_asks_for_nothing(tmp_path: Path) -> None:
+    api, files = KeysApi(), files_under(tmp_path)
+    fetch(api.client(), files, ONE, TWO)
+    api.asked.clear()
+
+    fetched = fetch(api.client(), files, ONE, TWO)
+
+    assert fetched.here == (ONE, TWO)
+    assert api.asked == []
+
+
+def test_a_stream_missing_from_a_key_is_the_only_one_asked_for(tmp_path: Path) -> None:
+    api, files = KeysApi(), files_under(tmp_path)
+    fetch(api.client(), files, ONE)
+    (files.directory(CODE, FIRST) / "DamageByAbility.json.gz").unlink()
+    api.asked.clear()
+
+    fetch(api.client(), files, ONE)
+
+    assert api.asked == [("DamageByAbility", FIRST)]
+
+
+def test_the_fight_list_is_asked_for_again_while_the_report_can_grow(tmp_path: Path) -> None:
+    api, files = KeysApi(), files_under(tmp_path)
+    api.started = int(WHEN.timestamp() * 1000) - 10_000_000
+    fetch(api.client(), files, ONE)
+    api.asked.clear()
+
+    fetch(api.client(), files, ONE)
+
+    assert api.asked == [("Fights", 0)]
+
+
+def test_a_list_that_changed_has_the_names_and_the_actors_asked_for_again(tmp_path: Path) -> None:
+    api, files = KeysApi(), files_under(tmp_path)
+    api.started = int(WHEN.timestamp() * 1000) - 10_000_000
+    second = api.fights.pop()
+    fetch(api.client(), files, ONE)
+    api.fights.append(second)
+    api.asked.clear()
+
+    fetch(api.client(), files, ONE)
+
+    assert api.asked == [("Fights", 0), ("Abilities", 0), ("Actors", 0)]
+
+
+def test_a_key_whose_bounds_moved_is_fetched_whole_again_whoever_it_is_for(
+    tmp_path: Path,
+) -> None:
+    """Only the second key is asked for: the first, on disk for somebody else, moved."""
+    api, files = KeysApi(), files_under(tmp_path)
+    api.started = int(WHEN.timestamp() * 1000) - 10_000_000
+    fetch(api.client(), files, ONE)
+    api.fights[0]["endTime"] += 60_000
+    said: list[str] = []
+
+    fetched = fetch_keys(
+        api.client(), files, [TWO], sleep=no_wait, say=said.append, now=lambda: WHEN
+    )
+
+    assert fetched.here == (TWO, ONE)
+    assert files.window(CODE, FIRST) == (0.0, 1_980_000.0)
+    assert any("before its log ended" in one for one in said)
+    assert read_key(Replay(files), CODE, FIRST).lacking == ()
+
+
+def test_a_key_that_fails_is_named_and_the_next_one_is_fetched(tmp_path: Path) -> None:
+    api, files = KeysApi(), files_under(tmp_path)
+    api.outages[("Deaths", FIRST)] = 1
+
+    fetched = fetch(api.client(), files, ONE, TWO)
+
+    assert fetched.here == (TWO,)
+    assert fetched.failed == ((ONE, "the query failed"),)
+    api.asked.clear()
+    assert fetch(api.client(), files, ONE).here == (ONE,)
+    assert ("Casts", FIRST) in api.asked
+
+
+@pytest.mark.parametrize("name", ["AuraTable", "DamageByAbility"])
+def test_a_table_that_comes_back_null_is_not_stored(tmp_path: Path, name: str) -> None:
+    api, files = KeysApi(), files_under(tmp_path)
+    api.null = {name}
+
+    fetched = fetch(api.client(), files, ONE)
+
+    assert [key for key, _ in fetched.failed] == [ONE]
+    api.null = set()
+    assert fetch(api.client(), files, ONE).here == (ONE,)
+
+
+def test_a_report_that_is_gone_keeps_what_was_stored_of_it(tmp_path: Path) -> None:
+    api, files = KeysApi(), files_under(tmp_path)
+    api.started = int(WHEN.timestamp() * 1000) - 10_000_000
+    fetch(api.client(), files, ONE)
+    api.gone = True
+
+    fetched = fetch(api.client(), files, ONE)
+
+    assert [key for key, _ in fetched.failed] == [ONE]
+    assert files.lookup(FIGHTS_QUERY, {"code": CODE}) is not None
+    assert read_key(Replay(files), CODE, FIRST).lacking == ()
+
+
+def test_under_a_ceiling_a_key_that_does_not_fit_is_left_and_one_here_is_not(
+    tmp_path: Path,
+) -> None:
+    api, files = KeysApi(), files_under(tmp_path)
+    fetch(api.client(), files, TWO)
+    client = api.client()
+    client.rate_limit()
+
+    fetched = fetch(Capped(client, KEY_POINTS), files, ONE, TWO)
+
+    assert fetched == Fetched((TWO,), (ONE,), ())
+
+
+def test_a_new_text_of_a_query_replaces_the_answers_only_once_all_are_in_hand(
+    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    """The aura tables, one a player, are kept under an older text; the second one fails."""
+    api, files = KeysApi(), files_under(tmp_path)
+    fetch(api.client(), files, ONE)
+    old = AURA_TABLE_QUERY
+    monkeypatch.setattr(streams, "AURA_TABLE_QUERY", old + "\n# another text\n")
+    answered = api.answer
+    given: list[str] = []
+
+    def one_only(name: str, variables: dict[str, object]) -> dict[str, object]:
+        given.append(name)
+        if given.count("AuraTable") == 2:
+            return {"reportData": {"report": None}}
+        return answered(name, variables)
+
+    monkeypatch.setattr(api, "answer", one_only)
+    failed = fetch(api.client(), files, ONE)
+
+    held = files.entries(CODE, FIRST, "AuraTable")
+    assert [key for key, _ in failed.failed] == [ONE]
+    assert held is not None and [one.query for one in held] == [old, old]
+    assert fetch(api.client(), files, ONE).here == (ONE,)
+    held = files.entries(CODE, FIRST, "AuraTable")
+    assert held is not None and {one.query for one in held} == {old + "\n# another text\n"}
+
+
+def test_an_answer_says_when_it_was_fetched(tmp_path: Path) -> None:
+    api, files = KeysApi(), files_under(tmp_path)
+
+    fetch(api.client(), files, ONE)
+
+    held = files.entries(CODE, FIRST, "Deaths")
+    assert held is not None and held[0].query == DEATHS_QUERY
+    assert datetime.fromisoformat(held[0].fetched_at) == WHEN
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n 4 tests/keys/test_fetch.py`
Expected: an import error, `No module named 'wowperf.keys.fetch'`.

- [ ] **Step 3: Write the code**

````diff
diff --git a/src/wowperf/keys/fetch.py b/src/wowperf/keys/fetch.py
new file mode 100644
index 00000000..b387c1e0
--- /dev/null
+++ b/src/wowperf/keys/fetch.py
@@ -0,0 +1,223 @@
+# ABOUTME: Fetches a key's answers into the raw store, asking only for what is not there already.
+# ABOUTME: The report's own lists are asked for again while the report can still grow.
+
+import time
+from collections.abc import Callable, Mapping, Sequence
+from datetime import UTC, datetime
+from typing import Any, NamedTuple
+
+import httpx
+
+from wowperf.adapters.wcl.client import RateLimitExceeded
+from wowperf.adapters.wcl.errors import WclError
+from wowperf.adapters.wcl.growing_report import is_final
+from wowperf.adapters.wcl.ingest import IngestError, select_keystone_fight
+from wowperf.adapters.wcl.pagination import Execute
+from wowperf.adapters.wcl.queries import (
+    ABILITIES_QUERY,
+    ACTORS_QUERY,
+    AFFIXES_QUERY,
+    AURA_TABLE_QUERY,
+    DAMAGE_BY_ABILITY_QUERY,
+    FIGHTS_QUERY,
+)
+from wowperf.adapters.wcl.repository import event_variables
+from wowperf.keys.people import KeyId
+from wowperf.keys.streams import read_key
+from wowperf.storage.budget import (
+    DEFAULT_RESERVE,
+    IN_HAND,
+    CeilingReached,
+    Client,
+    fetching,
+    points_left,
+    record_fight,
+    wait_for_reserve,
+)
+from wowperf.storage.files import DamagedRawFile, RawEntry, RawFiles, Recording, operation
+
+KEY_POINTS = 30.0
+"""What one whole key costs to fetch: 27.6 on average over six, from 24.4 to 33.3, and 2.17 for
+the damage by ability (2026-12-30, design section 3 and `references/damage.md`)."""
+
+
+TABLES = {AURA_TABLE_QUERY: "onSelf", DAMAGE_BY_ABILITY_QUERY: "byAbility"}
+"""The tables a key asks for, by the alias each answer carries it under."""
+
+
+def _silent(_: str) -> None:
+    return None
+
+
+def _utc_now() -> datetime:
+    return datetime.now(UTC)
+
+
+class Fetched(NamedTuple):
+    """What a fetch did, key by key: those whole on disk, those left out under a ceiling, and
+    those that failed, with why."""
+
+    here: tuple[KeyId, ...]
+    left: tuple[KeyId, ...]
+    failed: tuple[tuple[KeyId, str], ...]
+
+
+def _asking(client: Client) -> Execute:
+    """`fetching`, refusing a table that came back null as well: it would be stored, and then
+    stop every later read of the key."""
+    ask = fetching(client)
+
+    def fetch(query: str, variables: dict[str, Any]) -> dict[str, Any]:
+        payload = ask(query, variables)
+        alias = TABLES.get(query)
+        table = payload["reportData"]["report"].get(alias) if alias is not None else None
+        if alias is not None and not isinstance((table or {}).get("data"), dict):
+            raise WclError(
+                f"Warcraft Logs answered {operation(query)} for fight {variables['fightId']} "
+                "without its table; the answer was not stored, so the next run asks for it again"
+            )
+        return payload
+
+    return fetch
+
+
+def refresh_fight_list(
+    client: Client, files: RawFiles, report_code: str, now: Callable[[], datetime]
+) -> list[dict[str, Any]]:
+    """The report's fights, asked for again unless the list on disk can no longer change
+    (`growing_report.is_final`, the core's own rule). With a list that changed, the names and the
+    actors, which know nothing of what was logged since, are asked for again too: they are
+    written first, so that a run stopped between them finds the change again."""
+    variables = {"code": report_code}
+    held = files.lookup(FIGHTS_QUERY, variables)
+    entries = files.entries(report_code, None, operation(FIGHTS_QUERY))
+    if held is not None and entries:
+        written_at = datetime.fromisoformat(entries[0].fetched_at).timestamp()
+        if is_final(held, written_at):
+            return list(held["reportData"]["report"]["fights"])
+    ask = fetching(client)
+
+    def fresh(query: str) -> RawEntry:
+        payload = ask(query, variables)
+        return RawEntry(query, variables, payload, now().isoformat(timespec="seconds"))
+
+    listed = fresh(FIGHTS_QUERY)
+    if listed.payload != held:
+        for query in (ABILITIES_QUERY, ACTORS_QUERY):
+            files.replace(fresh(query))
+    files.replace(listed)
+    return list(listed.payload["reportData"]["report"]["fights"])
+
+
+def refresh_affixes(
+    client: Client, files: RawFiles, affix_ids: Sequence[int], now: Callable[[], datetime]
+) -> None:
+    """Fetch the game's affixes unless the table on disk names every one of these. The table is
+    the game's own and changes when it adds one. One that is no use is not stored: a key then
+    names its affixes by their ids."""
+    held = files.lookup(AFFIXES_QUERY, {})
+    known = {int(row["id"]) for row in held["gameData"]["affixes"]} if held else set()
+    if known.issuperset(affix_ids):
+        return
+    payload = client.execute(AFFIXES_QUERY, {})
+    if (payload.get("gameData") or {}).get("affixes"):
+        files.replace(
+            RawEntry(AFFIXES_QUERY, {}, payload, now().isoformat(timespec="seconds"))
+        )
+
+
+def is_here(files: RawFiles, report_code: str, fight: Mapping[str, Any]) -> bool:
+    """Whether the key was fetched over the window the fight list gives it."""
+    window = event_variables(report_code, dict(fight))
+    return files.window(report_code, int(fight["id"])) == (window["startTime"], window["endTime"])
+
+
+def _fetch_key(
+    client: Client,
+    files: RawFiles,
+    report_code: str,
+    fight: Mapping[str, Any],
+    reserve: float,
+    sleep: Callable[[float], None],
+    say: Callable[[str], None],
+    now: Callable[[], datetime],
+) -> None:
+    """Fetch one key, or what it lacks. One on disk over another window than its report now gives
+    it is fetched whole, and what it held is dropped once its replacement has arrived."""
+    fight_id = int(fight["id"])
+    wait_for_reserve(client, reserve, sleep, say)
+    moved = files.directory(report_code, fight_id).is_dir() and not is_here(
+        files, report_code, fight
+    )
+    if moved:
+        say(f"{report_code}/{fight_id} was fetched before its log ended; fetching it whole again.")
+    source = Recording(
+        files, _asking(client), now, afresh=(report_code, fight_id) if moved else None
+    )
+    record_fight(
+        client, source, fight_id, lambda: read_key(source, report_code, fight_id), sleep, say
+    )
+
+
+def _moved(
+    files: RawFiles, report_code: str, fights: Sequence[Mapping[str, Any]]
+) -> list[KeyId]:
+    """The keys on disk whose bounds are not those the report now gives them, whoever they are
+    kept for: the new fight list would leave them out of the base."""
+    held = set(files.fight_ids(report_code))
+    return [
+        KeyId(report_code, int(fight["id"])) for fight in fights
+        if int(fight["id"]) in held and not is_here(files, report_code, fight)
+    ]
+
+
+def fetch_keys(
+    client: Client,
+    files: RawFiles,
+    keys: Sequence[KeyId],
+    *,
+    reserve: float = DEFAULT_RESERVE,
+    sleep: Callable[[float], None] = time.sleep,
+    say: Callable[[str], None] = _silent,
+    now: Callable[[], datetime] = _utc_now,
+) -> Fetched:
+    """Fetch these keys in their order, and any other key of their reports whose bounds moved.
+
+    A key already here whole asks for nothing. One the API fails to give, or whose file here is
+    damaged, is named and the next is tried; a budget spent twice over stops the run. Under a
+    ceiling in points, a key that does not fit in what is left (`KEY_POINTS`) is left out, and
+    those after it are still tried, since one here already may ask for nothing."""
+    here: list[KeyId] = []
+    left: list[KeyId] = []
+    failed: list[tuple[KeyId, str]] = []
+    lists: dict[str, list[dict[str, Any]]] = {}
+    waiting = list(dict.fromkeys(keys))
+    while waiting:
+        key = waiting.pop(0)
+        try:
+            if key.report_code not in lists:
+                fights = refresh_fight_list(client, files, key.report_code, now)
+                lists[key.report_code] = fights
+                waiting += [
+                    one for one in _moved(files, key.report_code, fights)
+                    if one != key and one not in waiting
+                ]
+            fight = select_keystone_fight(lists[key.report_code], key.fight_id)
+            if (
+                not is_here(files, key.report_code, fight)
+                and points_left(client) - IN_HAND < KEY_POINTS
+            ):
+                left.append(key)
+                continue
+            refresh_affixes(client, files, fight.get("keystoneAffixes") or (), now)
+            _fetch_key(client, files, key.report_code, fight, reserve, sleep, say, now)
+        except CeilingReached:
+            left.append(key)
+            continue
+        except RateLimitExceeded:
+            raise
+        except (IngestError, WclError, httpx.HTTPError, DamagedRawFile) as error:
+            failed.append((key, str(error)))
+            continue
+        here.append(key)
+    return Fetched(tuple(here), tuple(left), tuple(failed))
````

- [ ] **Step 4: See them pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 8 tests/keys`
Expected: 44 passed.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/keys/fetch.py tests/keys/test_fetch.py
git commit -F - <<'MESSAGE'
Fetch a character's keys, once each

A key costs about thirty points, so nothing here is paid for twice but a key
whose log was still growing when it was fetched.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 11: The base

Every table is filled from the raw answers and `people.toml`, in one transaction. The findings are the core's own.

**Files:**
- Create: `src/wowperf/keys/tables.py`, `src/wowperf/keys/judge.py`, `src/wowperf/keys/rows.py`, `src/wowperf/keys/load.py`
- Test: `tests/keys/test_load.py`

**Interfaces:**
- Consumes: `Blueprint` and `finding_rows` (1); `relations` (2); `read_key`, `keys_held` (9); `Person` (8).
- Produces: `SCHEMA_VERSION = 1`; `KEY_TABLES`, `PEOPLE_TABLES`; `open_base(database)`, `open_question(database)`, `relations(con)`; `Catalogue`, `load_catalogue()`, `judge(loaded, catalogue) -> list[Finding]`; `key_rows(streams, catalogue, zone_id) -> dict[str, list[Row]]`; `LoadSummary(loaded, left_out, lacking)`; `load_keys(database, files, people, keys=None) -> LoadSummary`; `forget_keys(database, people, keys)`; `actor_of(person, players) -> int | None`.

- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/keys/test_load.py b/tests/keys/test_load.py
new file mode 100644
index 00000000..2967d6f2
--- /dev/null
+++ b/tests/keys/test_load.py
@@ -0,0 +1,261 @@
+# ABOUTME: The base filled from the raw answers: every table read back, and what is left out named.
+# ABOUTME: Rebuilt whole or key by key, and as it was when a load fails.
+
+from datetime import date, datetime
+from pathlib import Path
+
+import pytest
+
+from tests.keys.fixture import (
+    CODE,
+    FIRST,
+    MAGE,
+    SECOND,
+    WARRIOR,
+    WHEN,
+    KeysApi,
+    files_under,
+    no_wait,
+)
+from wowperf.keys import load
+from wowperf.keys.fetch import fetch_keys
+from wowperf.keys.load import LoadSummary, actor_of, forget_keys, load_keys
+from wowperf.keys.people import KeyId, Person
+from wowperf.keys.tables import KEY_TABLES, SCHEMA_VERSION, open_base, open_question
+from wowperf.storage.files import RawFiles
+from wowperf.storage.opening import SchemaOutdated, StoreError
+
+ONE, TWO = KeyId(CODE, FIRST), KeyId(CODE, SECOND)
+DAY = date(2026, 12, 30)
+OURS = Person("eu", "argent-dawn", "Emberkin", "mine", DAY, {47: (ONE, TWO)})
+GUEST = Person("eu", "hyjal", "Stonewake", "guest", DAY, {47: (ONE,)})
+
+
+@pytest.fixture
+def files(tmp_path: Path) -> RawFiles:
+    """The raw store with both keys, whole."""
+    kept = files_under(tmp_path)
+    fetched = fetch_keys(
+        KeysApi().client(), kept, [ONE, TWO], sleep=no_wait, now=lambda: WHEN
+    )
+    assert fetched.here == (ONE, TWO)
+    return kept
+
+
+@pytest.fixture
+def base(tmp_path: Path) -> Path:
+    return tmp_path / "keys.duckdb"
+
+
+def ask(base: Path, sql: str) -> list[tuple[object, ...]]:
+    con = open_question(base)
+    try:
+        return con.execute(sql).fetchall()
+    finally:
+        con.close()
+
+
+def test_every_table_is_filled_from_the_raw_answers(files: RawFiles, base: Path) -> None:
+    summary = load_keys(base, files, [OURS, GUEST])
+
+    assert summary == LoadSummary((ONE, TWO), (), ())
+    one = f"report_code = '{CODE}' AND fight_id = {FIRST}"
+    found = {
+        table: ask(base, f"SELECT {columns} FROM {table} WHERE {one} ORDER BY ALL")
+        for table, columns in {
+            "keys": "zone_id, encounter_id, dungeon, keystone_level, affixes, started_at, "
+            "start_ms, end_ms, keystone_time_ms, chests, forces_reached, forces_required",
+            "packs": "pack, name, encounter_id, is_boss, killed, start_ms, end_ms, x, y, "
+            "enemy_game_ids",
+            "players": "actor_id, name, server, class_name, spec, role, item_level, talents, "
+            "crit, haste, mastery, versatility",
+            "casts": "seq, ts, pack, actor_id, ability_id, ability_name, target_id",
+            "damage_taken": "seq, ts, pack, actor_id, source_id, ability_id, ability_name, "
+            "amount, health_damage, absorbed, mitigated, buff_ids",
+            "deaths": "seq, ts, pack, actor_id, killing_ability_id, killing_ability",
+            "resurrections": "seq, ts, actor_id, caster_id, ability_id",
+            "healing": "ts, actor_id, source_id, ability_id, amount, absorbed",
+            "enemy_casts": "seq, ts, pack, source_id, ability_id, is_start",
+            "enemy_deaths": "seq, ts, pack, actor_id, game_id, forces",
+            "interrupts": "seq, ts, pack, actor_id, interrupted_ability_id, target_id, "
+            "target_instance",
+            "buff_bands": "actor_id, ability_id, ability_name, start_ms, end_ms",
+            "debuff_bands": "actor_id, ability_id, ability_name, target_game_id, start_ms, "
+            "end_ms",
+            "damage_by_ability": "actor_id, player_name, ability_id, ability_name, amount",
+            "missing_streams": "stream",
+        }.items()
+    }
+    assert found == {
+        "keys": [(47, 12660, "Den of Nalorakk", 16, ["Tyrannical", "Fortified"],
+                  datetime(2023, 11, 14, 22, 13, 20), 0, 1_920_000, 1_909_000, 1, 744, 729)],
+        "packs": [(0, "Trash", 0, False, True, 1_000, 5_000, 10, 20, [241874]),
+                  (1, "Boss", 99001, True, True, 9_000, 20_000, 30, 40, [244889])],
+        "players": [
+            (MAGE, "Emberkin", "ArgentDawn", "Mage", "Arcane", "damage", 318, "C4DAAAAA",
+             904, 1_200, 0, 0),
+            (WARRIOR, "Stonewake", "Hyjal", "Warrior", "Protection", "tank", 321, None,
+             None, None, None, None),
+        ],
+        "casts": [(0, 2_000, 0, MAGE, 100, "Arcane Blast", 699),
+                  (1, 2_500, 0, WARRIOR, 101, "Unknown ability 101", None)],
+        "damage_taken": [(0, 4_000, 0, MAGE, 699, 500, "Shadow Crash", 1_000, 700, 100, 200,
+                          [774, 100])],
+        "deaths": [(0, 4_800, 0, MAGE, 500, "Shadow Crash")],
+        "resurrections": [(0, 9_000, MAGE, WARRIOR, 61999)],
+        "healing": [(4_500, MAGE, WARRIOR, 774, 300, False)],
+        "enemy_casts": [(0, 3_000, 0, 699, 200, True)],
+        "enemy_deaths": [(0, 15_000, 1, 702, 244889, 35)],
+        "interrupts": [(0, 3_500, 0, WARRIOR, 200, 699, 1)],
+        "buff_bands": [(MAGE, 774, "Rejuvenation", 1_000, 4_000),
+                       (WARRIOR, 774, "Rejuvenation", 1_000, 4_000)],
+        "debuff_bands": [(WARRIOR, 55078, "Rend", 244889, 10_000, 15_000)],
+        "damage_by_ability": [(MAGE, "Emberkin", 1, "Melee", 10),
+                              (MAGE, "Emberkin", 100, "Arcane Blast", 900),
+                              (WARRIOR, "Stonewake", 1, "Melee", 50)],
+        "missing_streams": [],
+    }
+    assert set(found) | {"findings"} == set(KEY_TABLES)
+
+
+def test_the_findings_are_the_core_s_each_with_its_badge(files: RawFiles, base: Path) -> None:
+    load_keys(base, files, [OURS])
+
+    badges = ask(base, "SELECT DISTINCT confidence FROM findings ORDER BY 1")
+    assert badges and {one for (one,) in badges} <= {"measured", "derived", "inferred"}
+    assert ask(base, "SELECT count(DISTINCT fight_id) FROM findings") == [(2,)]
+
+
+def test_the_view_reads_each_character_s_keys_with_who_they_were(
+    files: RawFiles, base: Path
+) -> None:
+    load_keys(base, files, [OURS, GUEST])
+
+    assert ask(
+        base,
+        "SELECT character, kind, fight_id, keystone_level, spec, own_deaths, party_deaths "
+        "FROM runs ORDER BY character, fight_id",
+    ) == [
+        ("Emberkin", "mine", FIRST, 16, "Arcane", 1, 1),
+        ("Emberkin", "mine", SECOND, 15, "Arcane", 1, 1),
+        ("Stonewake", "guest", FIRST, 16, "Protection", 0, 1),
+    ]
+
+
+def test_a_key_loaded_twice_has_its_rows_once(files: RawFiles, base: Path) -> None:
+    load_keys(base, files, [OURS])
+    before = {table: ask(base, f"SELECT * FROM {table} ORDER BY ALL") for table in KEY_TABLES}
+
+    load_keys(base, files, [OURS], [TWO])
+
+    assert before == {
+        table: ask(base, f"SELECT * FROM {table} ORDER BY ALL") for table in KEY_TABLES
+    }
+
+
+def test_a_key_lacking_a_stream_it_can_do_without_is_loaded_and_named(
+    files: RawFiles, base: Path
+) -> None:
+    (files.directory(CODE, FIRST) / "DamageByAbility.json.gz").unlink()
+
+    summary = load_keys(base, files, [OURS])
+
+    assert summary == LoadSummary((ONE, TWO), (), ((ONE, ("DamageByAbility",)),))
+    assert ask(base, "SELECT fight_id, stream FROM missing_streams") == [
+        (FIRST, "DamageByAbility")
+    ]
+
+
+@pytest.mark.parametrize("damage", ["missing", "broken"])
+def test_a_key_that_cannot_be_read_is_named_and_its_old_rows_go(
+    files: RawFiles, base: Path, damage: str
+) -> None:
+    load_keys(base, files, [OURS])
+    stream = files.directory(CODE, FIRST) / "Casts.json.gz"
+    if damage == "missing":
+        stream.unlink()
+    else:
+        stream.write_bytes(b"not gzip")
+
+    summary = load_keys(base, files, [OURS])
+
+    assert summary.loaded == (TWO,)
+    assert [key for key, _ in summary.left_out] == [ONE]
+    assert "Casts" in summary.left_out[0][1]
+    assert ask(base, "SELECT DISTINCT fight_id FROM casts") == [(SECOND,)]
+
+
+def test_a_whole_load_forgets_a_key_no_longer_in_the_raw_store(
+    files: RawFiles, base: Path
+) -> None:
+    load_keys(base, files, [OURS])
+    files.remove_fight(CODE, FIRST)
+
+    load_keys(base, files, [OURS])
+
+    assert ask(base, "SELECT fight_id FROM keys") == [(SECOND,)]
+
+
+def test_a_load_that_fails_leaves_the_base_as_it_was(
+    files: RawFiles, base: Path, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    load_keys(base, files, [OURS])
+
+    def refuse(*_: object) -> None:
+        raise RuntimeError("stopped")
+
+    monkeypatch.setattr(load, "_put_people", refuse)
+    with pytest.raises(RuntimeError, match="stopped"):
+        load_keys(base, files, [])
+
+    assert ask(base, "SELECT count(*) FROM keys") == [(2,)]
+    assert ask(base, "SELECT name FROM people") == [("Emberkin",)]
+
+
+def test_a_base_of_another_version_is_refused_with_how_to_rebuild_it(
+    files: RawFiles, base: Path
+) -> None:
+    load_keys(base, files, [OURS])
+    con = open_base(base)
+    con.execute("UPDATE keys_schema SET version = ?", [SCHEMA_VERSION + 1])
+    con.close()
+
+    for opened in (lambda: load_keys(base, files, [OURS]), lambda: open_question(base)):
+        with pytest.raises(SchemaOutdated, match="wowperf keys load"):
+            opened()
+
+
+def test_no_base_is_said_with_the_command_that_makes_one(base: Path) -> None:
+    with pytest.raises(StoreError, match="wowperf keys add"):
+        open_question(base)
+
+
+def test_keys_are_forgotten_and_the_others_stay(files: RawFiles, base: Path) -> None:
+    load_keys(base, files, [OURS, GUEST])
+
+    forget_keys(base, [OURS._replace(keys={47: (TWO,)})], [ONE])
+
+    assert ask(base, "SELECT name, fight_id FROM people_keys") == [("Emberkin", SECOND)]
+    for table in ("keys", "casts", "findings"):
+        assert ask(base, f"SELECT DISTINCT fight_id FROM {table}") == [(SECOND,)]
+
+
+def member(actor: int, name: str, server: str | None) -> dict[str, object]:
+    return {"actor_id": actor, "name": name, "server": server}
+
+
+@pytest.mark.parametrize(
+    ("players", "actor"),
+    [
+        ([member(1, "EMBERKIN", "Hyjal"), member(2, "Stonewake", None)], 1),
+        ([member(1, "Emberkin", "Hyjal"), member(2, "Emberkin", "ArgentDawn")], 2),
+        ([member(1, "Emberkin", "Hyjal"), member(2, "Emberkin", None)], None),
+        ([member(2, "Stonewake", None)], None),
+        ([], None),
+    ],
+    ids=["one of the name", "two, told by realm", "two, no realm", "renamed", "nobody"],
+)
+def test_who_a_character_is_in_a_party(
+    players: list[dict[str, object]], actor: int | None
+) -> None:
+    assert actor_of(OURS, players) == actor
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n 4 tests/keys/test_load.py`
Expected: an import error, `cannot import name 'load' from 'wowperf.keys'`.

- [ ] **Step 3: Write the code**

````diff
diff --git a/src/wowperf/keys/judge.py b/src/wowperf/keys/judge.py
new file mode 100644
index 00000000..262aeb2e
--- /dev/null
+++ b/src/wowperf/keys/judge.py
@@ -0,0 +1,62 @@
+# ABOUTME: What the core judges of one key, from the same data files as `wowperf analyze` reads.
+# ABOUTME: Offline and alone: nothing here compares the key with another player's.
+
+from typing import NamedTuple
+
+from wowperf.adapters.config.toml import (
+    load_consumables,
+    load_defensives,
+    load_externals,
+    load_roles,
+    load_season_data,
+    load_throughput_cooldowns,
+)
+from wowperf.domain.analysis.service import analyse
+from wowperf.domain.analysis.spikes import answers_for
+from wowperf.domain.findings import Finding
+from wowperf.domain.model import LoadedRun
+from wowperf.domain.season import (
+    Consumables,
+    Defensives,
+    Externals,
+    Roles,
+    SeasonData,
+    ThroughputCooldowns,
+)
+
+
+class Catalogue(NamedTuple):
+    """The hand-kept data every judgement reads, loaded once for a whole load."""
+
+    season: SeasonData
+    defensives: Defensives
+    externals: Externals
+    consumables: Consumables
+    throughput: ThroughputCooldowns
+    roles: Roles
+
+
+def load_catalogue() -> Catalogue:
+    return Catalogue(
+        season=load_season_data(),
+        defensives=load_defensives(),
+        externals=load_externals(),
+        consumables=load_consumables(),
+        throughput=load_throughput_cooldowns(),
+        roles=load_roles(),
+    )
+
+
+def judge(loaded: LoadedRun, catalogue: Catalogue) -> list[Finding]:
+    """The findings of the key's own analysis, as `wowperf analyze --no-compare` ranks them."""
+    return analyse(
+        loaded,
+        catalogue.season,
+        catalogue.defensives,
+        catalogue.consumables,
+        catalogue.throughput,
+        roles=catalogue.roles,
+        answers=answers_for(
+            loaded.run.players, catalogue.throughput, catalogue.externals, catalogue.roles
+        ),
+    )
diff --git a/src/wowperf/keys/load.py b/src/wowperf/keys/load.py
new file mode 100644
index 00000000..c36296b5
--- /dev/null
+++ b/src/wowperf/keys/load.py
@@ -0,0 +1,140 @@
+# ABOUTME: Fills the base from the raw answers and the file of people, without the network.
+# ABOUTME: One key or all of them, in one transaction: a load that stops leaves the base as it was.
+
+import re
+from collections.abc import Callable, Collection, Iterable, Sequence
+from pathlib import Path
+from typing import NamedTuple
+
+import duckdb
+
+from wowperf.adapters.wcl.errors import WclError
+from wowperf.adapters.wcl.ingest import IngestError
+from wowperf.keys.judge import load_catalogue
+from wowperf.keys.people import KeyId, Person
+from wowperf.keys.raw import keys_held
+from wowperf.keys.rows import key_rows
+from wowperf.keys.streams import read_key
+from wowperf.keys.tables import KEY_TABLES, PEOPLE_TABLES, open_base
+from wowperf.storage.database import Connection, Row, insert
+from wowperf.storage.files import DamagedRawFile, MalformedAnswer, NotInRawStore, RawFiles, Replay
+from wowperf.storage.opening import StoreError
+
+
+class LoadSummary(NamedTuple):
+    """What a load did: the keys it read, those it left out and why, and those it read without a
+    stream, with the streams' names."""
+
+    loaded: tuple[KeyId, ...]
+    left_out: tuple[tuple[KeyId, str], ...]
+    lacking: tuple[tuple[KeyId, tuple[str, ...]], ...]
+
+
+def _plain(name: str) -> str:
+    """A realm as letters and digits alone: a page's address says `argent-dawn` where the log
+    says `ArgentDawn` or `Argent Dawn`."""
+    return re.sub(r"[\W_]", "", name.casefold())
+
+
+def actor_of(person: Person, players: Sequence[Row]) -> int | None:
+    """Who a character is in one key's party: the one of their name, or the one of their name and
+    realm where two share it. None where neither tells, as after a change of name."""
+    named = [row for row in players if row["name"].casefold() == person.name.casefold()]
+    if len(named) > 1:
+        named = [row for row in named if _plain(row["server"] or "") == _plain(person.realm)]
+    return int(named[0]["actor_id"]) if len(named) == 1 else None
+
+
+def _put_people(con: Connection, people: Iterable[Person]) -> None:
+    """Fill the tables of people again, each of their keys with who they are in it."""
+    parties: dict[KeyId, list[Row]] = {}
+    for code, fight_id, actor_id, name, server in con.execute(
+        "SELECT report_code, fight_id, actor_id, name, server FROM players"
+    ).fetchall():
+        parties.setdefault(KeyId(code, fight_id), []).append(
+            {"actor_id": actor_id, "name": name, "server": server}
+        )
+    rows: dict[str, list[Row]] = {"people": [], "people_keys": []}
+    for one in people:
+        who = {"region": one.region, "realm": one.realm, "name": one.name}
+        rows["people"].append({**who, "kind": one.kind, "added": one.added.isoformat()})
+        rows["people_keys"] += [
+            {**who, **key._asdict(), "actor_id": actor_of(one, parties.get(key, ()))}
+            for key in sorted(one.held)
+        ]
+    for table, columns in PEOPLE_TABLES.items():
+        con.execute(f"DELETE FROM {table}")
+        insert(con, table, columns, rows[table])
+
+
+def _forget(con: Connection, keys: Collection[KeyId]) -> None:
+    for table in KEY_TABLES:
+        for key in keys:
+            con.execute(f"DELETE FROM {table} WHERE report_code = ? AND fight_id = ?", [*key])
+
+
+def _fill(
+    con: Connection, files: RawFiles, people: Sequence[Person], keys: Collection[KeyId] | None
+) -> LoadSummary:
+    catalogue = load_catalogue()
+    zones = {key: zone for one in people for zone, held in one.keys.items() for key in held}
+    source = Replay(files)
+    loaded, left_out, lacking = [], [], []
+    if keys is None:
+        for table in KEY_TABLES:
+            con.execute(f"DELETE FROM {table}")
+    for key in sorted(keys_held(files) if keys is None else keys):
+        _forget(con, [key])
+        try:
+            streams = read_key(source, *key)
+        except (NotInRawStore, IngestError, WclError, MalformedAnswer, DamagedRawFile) as error:
+            left_out.append((key, str(error)))
+            continue
+        for table, rows in key_rows(streams, catalogue, zones.get(key)).items():
+            insert(con, table, KEY_TABLES[table], rows)
+        loaded.append(key)
+        if streams.lacking:
+            lacking.append((key, streams.lacking))
+    _put_people(con, people)
+    return LoadSummary(tuple(loaded), tuple(left_out), tuple(lacking))
+
+
+def _changed[T](database: Path, change: str, act: Callable[[Connection], T]) -> T:
+    """Do one thing to the base, whole or not at all, the file open for no longer than that."""
+    con = open_base(database)
+    try:
+        con.execute("BEGIN TRANSACTION")
+        try:
+            done = act(con)
+            con.execute("COMMIT")
+        except BaseException:
+            con.execute("ROLLBACK")
+            raise
+        return done
+    except duckdb.Error as error:
+        raise StoreError(f"{change} in {database} failed: {error}") from error
+    finally:
+        con.close()
+
+
+def load_keys(
+    database: Path, files: RawFiles, people: Sequence[Person],
+    keys: Collection[KeyId] | None = None,
+) -> LoadSummary:
+    """Replace the rows of these keys with what the raw store holds of them, or of every key
+    there is when none is named, and the tables of people with what the file says.
+
+    A key lacking a stream it can be read without is loaded, and named; one lacking any other,
+    or holding an answer or a file that cannot be read, is left out and named."""
+    return _changed(database, "Loading the keys", lambda con: _fill(con, files, people, keys))
+
+
+def forget_keys(database: Path, people: Sequence[Person], keys: Collection[KeyId]) -> None:
+    """Take these keys' rows out of the base, and fill the tables of people again."""
+
+    def forget(con: Connection) -> None:
+        _forget(con, keys)
+        _put_people(con, people)
+
+    if database.exists():
+        _changed(database, "Removing keys", forget)
diff --git a/src/wowperf/keys/rows.py b/src/wowperf/keys/rows.py
new file mode 100644
index 00000000..e15a4125
--- /dev/null
+++ b/src/wowperf/keys/rows.py
@@ -0,0 +1,135 @@
+# ABOUTME: One key's streams as rows of the base's tables.
+# ABOUTME: Read from the core's own events, so a row and the core's page of a key cannot disagree.
+
+from collections.abc import Iterable
+from datetime import UTC, datetime
+
+from wowperf.domain.base import Frozen
+from wowperf.domain.debuffs import pair_debuffs
+from wowperf.domain.model import LoadedRun, Player
+from wowperf.domain.season import Roles
+from wowperf.keys.judge import Catalogue, judge
+from wowperf.keys.streams import KeyStreams
+from wowperf.storage.database import Row
+from wowperf.storage.findings import finding_rows
+
+
+def _event_rows(key: Row, events: Iterable[Frozen]) -> list[Row]:
+    """Each event as a row under its own fields' names, numbered in the log's order. A field the
+    table does not declare is left out by the insert."""
+    rows = []
+    for seq, event in enumerate(events):
+        held = dict(event)
+        rows.append(
+            {**key, "seq": seq, "ts": held.pop("timestamp_ms"),
+             "pack": held.pop("pull_index", None), **held}
+        )
+    return rows
+
+
+def _key_row(streams: KeyStreams, key: Row, zone_id: int | None) -> Row:
+    run = streams.loaded.run
+    start_ms, end_ms = run.fight_ms if run.fight_ms is not None else run.window_ms
+    started_at = datetime.fromtimestamp((streams.report_start_ms + start_ms) / 1000, UTC)
+    return {
+        **key,
+        "zone_id": zone_id,
+        "encounter_id": run.encounter_id,
+        "dungeon": run.dungeon_name,
+        "keystone_level": run.keystone_level,
+        "affixes": list(run.affix_names),
+        "started_at": started_at.strftime("%Y-%m-%d %H:%M:%S"),
+        "start_ms": start_ms,
+        "end_ms": end_ms,
+        "keystone_time_ms": run.keystone_time_ms,
+        "chests": run.keystone_bonus,
+        "forces_reached": run.count_reached,
+        "forces_required": run.count_required,
+    }
+
+
+def _pack_rows(loaded: LoadedRun, key: Row) -> list[Row]:
+    return [
+        {
+            **key, "pack": pull.index, "name": pull.name, "encounter_id": pull.encounter_id,
+            "is_boss": pull.is_boss, "killed": pull.killed, "start_ms": pull.start_ms,
+            "end_ms": pull.end_ms, "x": pull.x, "y": pull.y,
+            "enemy_game_ids": list(pull.signature),
+        }
+        for pull in loaded.run.pulls
+    ]
+
+
+def _player_row(player: Player, key: Row, server: str | None, roles: Roles) -> Row:
+    stats = None if player.loadout is None else player.loadout.stats
+    return {
+        **key,
+        "actor_id": player.actor_id,
+        "name": player.name,
+        "server": server,
+        "class_name": player.class_name,
+        "spec": player.spec,
+        "role": roles.role_of(player.class_name, player.spec),
+        "item_level": player.item_level,
+        "talents": player.talent_import_string,
+        "crit": None if stats is None else stats.crit,
+        "haste": None if stats is None else stats.haste,
+        "mastery": None if stats is None else stats.mastery,
+        "versatility": None if stats is None else stats.versatility,
+    }
+
+
+def _debuff_rows(streams: KeyStreams, key: Row) -> list[Row]:
+    if streams.debuffs is None:
+        return []
+    names = dict(streams.debuffs.ability_names)
+    intervals, _ = pair_debuffs(streams.debuffs)
+    return [
+        {
+            **key, "actor_id": one.owner_id, "ability_id": one.ability_id,
+            "ability_name": names.get(one.ability_id), "target_game_id": one.target_game_id,
+            "target_instance": one.target_instance, "start_ms": one.start_ms,
+            "end_ms": one.end_ms,
+        }
+        for one in intervals
+    ]
+
+
+def key_rows(
+    streams: KeyStreams, catalogue: Catalogue, zone_id: int | None
+) -> dict[str, list[Row]]:
+    """The rows of `KEY_TABLES` for one key, by table."""
+    loaded = streams.loaded
+    key: Row = {"report_code": loaded.run.report_code, "fight_id": loaded.run.fight_id}
+    deaths = [
+        {**row, "killing_ability_id": row["killing_blow_id"] or None,
+         "killing_ability": row["killing_blow"] or None}
+        for row in _event_rows(key, loaded.deaths)
+    ]
+    return {
+        "keys": [_key_row(streams, key, zone_id)],
+        "packs": _pack_rows(loaded, key),
+        "players": [
+            _player_row(player, key, streams.servers.get(player.actor_id), catalogue.roles)
+            for player in loaded.run.players
+        ],
+        "casts": _event_rows(key, loaded.casts),
+        "damage_taken": _event_rows(key, loaded.damage_taken),
+        "deaths": deaths,
+        "resurrections": _event_rows(key, loaded.resurrections),
+        "healing": _event_rows(key, loaded.healing),
+        "enemy_casts": _event_rows(key, loaded.enemy_cast_rows),
+        "enemy_deaths": _event_rows(key, loaded.enemy_deaths),
+        "interrupts": _event_rows(key, loaded.interrupts),
+        "buff_bands": [
+            {**key, "actor_id": one.actor_id, "ability_id": aura.ability_id,
+             "ability_name": aura.name, "start_ms": band.start_ms, "end_ms": band.end_ms}
+            for one in loaded.auras
+            for aura in one.on_self
+            for band in aura.bands
+        ],
+        "debuff_bands": _debuff_rows(streams, key),
+        "damage_by_ability": [{**key, **one._asdict()} for one in streams.damage or ()],
+        "findings": finding_rows(judge(loaded, catalogue), key),
+        "missing_streams": [{**key, "stream": name} for name in streams.lacking],
+    }
diff --git a/src/wowperf/keys/tables.py b/src/wowperf/keys/tables.py
new file mode 100644
index 00000000..a0fc9b87
--- /dev/null
+++ b/src/wowperf/keys/tables.py
@@ -0,0 +1,261 @@
+# ABOUTME: What the base of Mythic+ keys holds: its tables, its view, and how it is opened.
+# ABOUTME: Every row comes from the raw answers and the file of people, so it can be rebuilt.
+
+from collections.abc import Mapping
+from pathlib import Path
+
+from wowperf.storage import opening, question
+from wowperf.storage.database import EVENT_KEY, FIGHT_KEY, Column, Connection, create_views
+from wowperf.storage.findings import FINDINGS
+from wowperf.storage.opening import Blueprint
+from wowperf.storage.question import Relation
+
+SCHEMA_VERSION = 1
+"""Raised when a table's columns or what fills them change: a base of another version is refused,
+with how to rebuild it."""
+
+_PACK: tuple[Column, ...] = (("pack", "INTEGER"),)
+"""Which pull of the key the row fell in, counted from 0; NULL between two."""
+
+KEY_TABLES: dict[str, tuple[Column, ...]] = {
+    # A time ending in `_ms` or named `ts` counts from the report's start, as the log does.
+    # `started_at` is the key's own start on the clock, in UTC. `chests` is 0 on a key over time.
+    "keys": (
+        *FIGHT_KEY,
+        ("zone_id", "INTEGER"),
+        ("encounter_id", "INTEGER"),
+        ("dungeon", "VARCHAR"),
+        ("keystone_level", "INTEGER"),
+        ("affixes", "VARCHAR[]"),
+        ("started_at", "TIMESTAMP"),
+        ("start_ms", "BIGINT"),
+        ("end_ms", "BIGINT"),
+        ("keystone_time_ms", "BIGINT"),
+        ("chests", "INTEGER"),
+        ("forces_reached", "INTEGER"),
+        ("forces_required", "INTEGER"),
+    ),
+    "packs": (
+        *FIGHT_KEY,
+        *_PACK,
+        ("name", "VARCHAR"),
+        ("encounter_id", "INTEGER"),
+        ("is_boss", "BOOLEAN"),
+        ("killed", "BOOLEAN"),
+        ("start_ms", "BIGINT"),
+        ("end_ms", "BIGINT"),
+        ("x", "INTEGER"),
+        ("y", "INTEGER"),
+        ("enemy_game_ids", "BIGINT[]"),
+    ),
+    "players": (
+        *FIGHT_KEY,
+        ("actor_id", "INTEGER"),
+        ("name", "VARCHAR"),
+        ("server", "VARCHAR"),
+        ("class_name", "VARCHAR"),
+        ("spec", "VARCHAR"),
+        ("role", "VARCHAR"),
+        ("item_level", "INTEGER"),
+        ("talents", "VARCHAR"),
+        ("crit", "INTEGER"),
+        ("haste", "INTEGER"),
+        ("mastery", "INTEGER"),
+        ("versatility", "INTEGER"),
+    ),
+    "casts": (
+        *EVENT_KEY,
+        *_PACK,
+        ("actor_id", "INTEGER"),
+        ("ability_id", "BIGINT"),
+        ("ability_name", "VARCHAR"),
+        ("target_id", "INTEGER"),
+    ),
+    # `amount` is the hit before anything reduced it; what reached the player's health, what a
+    # shield soaked and what was reduced stand beside it.
+    "damage_taken": (
+        *EVENT_KEY,
+        *_PACK,
+        ("actor_id", "INTEGER"),
+        ("source_id", "INTEGER"),
+        ("ability_id", "BIGINT"),
+        ("ability_name", "VARCHAR"),
+        ("amount", "BIGINT"),
+        ("health_damage", "BIGINT"),
+        ("absorbed", "BIGINT"),
+        ("mitigated", "BIGINT"),
+        ("overkill", "BIGINT"),
+        ("is_area", "BOOLEAN"),
+        ("is_tick", "BOOLEAN"),
+        ("buff_ids", "BIGINT[]"),
+    ),
+    "deaths": (
+        *EVENT_KEY,
+        *_PACK,
+        ("actor_id", "INTEGER"),
+        ("killing_ability_id", "BIGINT"),
+        ("killing_ability", "VARCHAR"),
+        ("seconds_until_next_action", "DOUBLE"),
+    ),
+    "resurrections": (
+        *EVENT_KEY,
+        ("actor_id", "INTEGER"),
+        ("caster_id", "INTEGER"),
+        ("ability_id", "BIGINT"),
+        ("ability_name", "VARCHAR"),
+    ),
+    # Not the key's healing: what landed on a dying player in the run-up to each of their deaths.
+    # `absorbed` marks a hit a shield soaked, `ability_name` being the shield's.
+    "healing": (
+        *EVENT_KEY,
+        ("actor_id", "INTEGER"),
+        ("source_id", "INTEGER"),
+        ("ability_id", "BIGINT"),
+        ("ability_name", "VARCHAR"),
+        ("amount", "BIGINT"),
+        ("absorbed", "BOOLEAN"),
+    ),
+    "enemy_casts": (
+        *EVENT_KEY,
+        *_PACK,
+        ("source_id", "INTEGER"),
+        ("source_instance", "INTEGER"),
+        ("ability_id", "BIGINT"),
+        ("ability_name", "VARCHAR"),
+        ("is_start", "BOOLEAN"),
+    ),
+    "enemy_deaths": (
+        *EVENT_KEY,
+        *_PACK,
+        ("actor_id", "INTEGER"),
+        ("game_id", "BIGINT"),
+        ("forces", "INTEGER"),
+    ),
+    "interrupts": (
+        *EVENT_KEY,
+        *_PACK,
+        ("actor_id", "INTEGER"),
+        ("interrupted_ability_id", "BIGINT"),
+        ("target_id", "INTEGER"),
+        ("target_instance", "INTEGER"),
+    ),
+    "buff_bands": (
+        *FIGHT_KEY,
+        ("actor_id", "INTEGER"),
+        ("ability_id", "BIGINT"),
+        ("ability_name", "VARCHAR"),
+        ("start_ms", "BIGINT"),
+        ("end_ms", "BIGINT"),
+    ),
+    # Whose debuff sat on which copy of which enemy. A pet's is its owner's.
+    "debuff_bands": (
+        *FIGHT_KEY,
+        ("actor_id", "INTEGER"),
+        ("ability_id", "BIGINT"),
+        ("ability_name", "VARCHAR"),
+        ("target_game_id", "BIGINT"),
+        ("target_instance", "INTEGER"),
+        ("start_ms", "BIGINT"),
+        ("end_ms", "BIGINT"),
+    ),
+    "damage_by_ability": (
+        *FIGHT_KEY,
+        ("actor_id", "INTEGER"),
+        ("player_name", "VARCHAR"),
+        ("ability_id", "BIGINT"),
+        ("ability_name", "VARCHAR"),
+        ("amount", "BIGINT"),
+    ),
+    "findings": FINDINGS,
+    # Each stream a key was loaded without, by its query's name: its table is empty for that key
+    # because nothing is known, not because nothing happened.
+    "missing_streams": (*FIGHT_KEY, ("stream", "VARCHAR")),
+}
+"""The tables a key's own answers fill, deleted and filled again together."""
+
+PEOPLE_TABLES: dict[str, tuple[Column, ...]] = {
+    "people": (
+        ("region", "VARCHAR"),
+        ("realm", "VARCHAR"),
+        ("name", "VARCHAR"),
+        ("kind", "VARCHAR"),
+        ("added", "DATE"),
+    ),
+    # `actor_id` is who they are in the key, NULL where the party holds no one of their name.
+    "people_keys": (
+        *FIGHT_KEY,
+        ("region", "VARCHAR"),
+        ("realm", "VARCHAR"),
+        ("name", "VARCHAR"),
+        ("actor_id", "INTEGER"),
+    ),
+}
+"""The tables `people.toml` fills."""
+
+TABLES: Mapping[str, tuple[Column, ...]] = {**KEY_TABLES, **PEOPLE_TABLES}
+
+VIEWS = {
+    "runs": """
+        SELECT p.name AS character, p.realm, p.region, p.kind, k.*, a.actor_id, a.class_name,
+               a.spec, a.role, a.item_level,
+               (SELECT count(*) FROM deaths d
+                WHERE d.report_code = k.report_code AND d.fight_id = k.fight_id
+                  AND d.actor_id = pk.actor_id) AS own_deaths,
+               (SELECT count(*) FROM deaths d
+                WHERE d.report_code = k.report_code AND d.fight_id = k.fight_id) AS party_deaths
+        FROM people_keys pk
+        JOIN people p USING (region, realm, name)
+        JOIN keys k USING (report_code, fight_id)
+        LEFT JOIN players a ON a.report_code = pk.report_code AND a.fight_id = pk.fight_id
+                           AND a.actor_id = pk.actor_id
+    """,
+}
+
+VIEW_NOTES = {
+    "runs": "one row for each key of each character followed: the key, who they were in it, "
+    "and the deaths, their own and the party's",
+}
+
+
+def make_views(con: Connection, *, temporary: bool = False) -> None:
+    create_views(con, VIEWS, temporary=temporary)
+
+
+def _rebuild(path: Path, found: int) -> str:
+    return (
+        f"The base of keys at {path} holds schema version {found}, and this wowperf reads version "
+        f"{SCHEMA_VERSION}. Delete {path}, then run `wowperf keys load`, which rebuilds it "
+        "offline from the raw answers. It is not deleted for you, because it may hold tables of "
+        "your own."
+    )
+
+
+KEYS = Blueprint(
+    called="base of keys",
+    maker="`wowperf keys`",
+    versions="keys_schema",
+    version=SCHEMA_VERSION,
+    tables=lambda: TABLES,
+    declared=lambda: (TABLES, VIEWS),
+    make_views=make_views,
+    outdated=_rebuild,
+    missing=lambda path: (
+        f"There is no base of keys at {path}: `wowperf keys add <character-url>` makes one"
+    ),
+    writing="wowperf keys load",
+)
+
+
+def open_base(database: Path) -> Connection:
+    """The base open to write, made where it is missing (`opening.open_base`)."""
+    return opening.open_base(database, KEYS)
+
+
+def open_question(database: Path) -> Connection:
+    """The base open to read alone, with this code's view (`opening.open_question`)."""
+    return opening.open_question(database, KEYS)
+
+
+def relations(con: Connection) -> tuple[Relation, ...]:
+    """Every table of the base, then its view, by name (`question.relations`)."""
+    return question.relations(con, VIEW_NOTES, TABLES)
````

- [ ] **Step 4: See them pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 8 tests/keys`
Expected: 61 passed.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/keys/tables.py src/wowperf/keys/judge.py src/wowperf/keys/rows.py src/wowperf/keys/load.py tests/keys/test_load.py
git commit -F - <<'MESSAGE'
Fill a base of Mythic+ keys from what was fetched

The base is rebuilt offline from the raw answers, so its tables can change
without paying for a key again. What the core judged of a key is stored with
its badge, and never judged again in SQL.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 12: A guest's removal

The raw answers go first, then the rows, then the name, so that a removal that stopped is finished by the same command. A key kept for somebody else stays. A key that was never fetched may have left its report's own answers: they go too, which only a live run showed.

**Files:**
- Create: `src/wowperf/keys/purge.py`
- Test: `tests/keys/test_purge.py`

**Interfaces:**
- Consumes: `remove_fight` (7); `forget_keys` (11); `write_people` (8).
- Produces: `Leaving(person, keys, shared)`; `leaving(people, ref: CharacterRef) -> Leaving`, a `ValueError` for somebody unknown or `mine`; `remove_guest(path, database, files, people, gone)`.

- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/keys/test_purge.py b/tests/keys/test_purge.py
new file mode 100644
index 00000000..f3a06f60
--- /dev/null
+++ b/tests/keys/test_purge.py
@@ -0,0 +1,93 @@
+# ABOUTME: A guest removed: their keys, but for those kept for somebody else too.
+# ABOUTME: Finished by the same command when it stopped, and never applied to one's own keys.
+
+from datetime import date
+from pathlib import Path
+
+import pytest
+
+from tests.keys.fixture import CODE, FIRST, SECOND, WHEN, KeysApi, files_under, no_wait
+from wowperf.keys import purge
+from wowperf.keys.fetch import fetch_keys, refresh_fight_list
+from wowperf.keys.load import load_keys
+from wowperf.keys.people import KeyId, Person, read_people, write_people
+from wowperf.keys.purge import leaving, remove_guest
+from wowperf.keys.tables import open_question
+from wowperf.urls import CharacterRef
+
+ONE, TWO = KeyId(CODE, FIRST), KeyId(CODE, SECOND)
+DAY = date(2026, 12, 30)
+OURS = Person("eu", "argent-dawn", "Emberkin", "mine", DAY, {47: (ONE,)})
+GUEST = Person("eu", "hyjal", "Stonewake", "guest", DAY, {47: (ONE, TWO)})
+THEM = CharacterRef("eu", "hyjal", "stonewake", None)
+
+
+def test_a_key_kept_for_somebody_else_too_stays() -> None:
+    assert leaving([OURS, GUEST], THEM) == (GUEST, (TWO,), (ONE,))
+
+
+def test_one_s_own_character_is_not_removed() -> None:
+    with pytest.raises(ValueError, match="kept as yours"):
+        leaving([OURS], CharacterRef("eu", "argent-dawn", "Emberkin", None))
+
+
+def test_nobody_of_that_name_is_said() -> None:
+    with pytest.raises(ValueError, match="No key is kept for stonewake"):
+        leaving([OURS], THEM)
+
+
+def test_a_guest_leaves_the_raw_store_the_base_and_the_file_even_after_a_stop(
+    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    files, path, base = files_under(tmp_path), tmp_path / "people.toml", tmp_path / "keys.duckdb"
+    fetch_keys(KeysApi().client(), files, [ONE, TWO], sleep=no_wait, now=lambda: WHEN)
+    people = (OURS, GUEST)
+    write_people(path, people)
+    load_keys(base, files, people)
+
+    def stop(*_: object) -> None:
+        raise OSError("the disk is full")
+
+    with monkeypatch.context() as broken:
+        broken.setattr(purge, "forget_keys", stop)
+        with pytest.raises(OSError, match="full"):
+            remove_guest(path, base, files, people, leaving(people, THEM))
+    assert read_people(path) == people
+
+    remove_guest(path, base, files, people, leaving(read_people(path), THEM))
+
+    assert read_people(path) == (OURS,)
+    assert files.fight_ids(CODE) == (FIRST,)
+    con = open_question(base)
+    try:
+        assert con.execute("SELECT fight_id FROM keys").fetchall() == [(FIRST,)]
+        assert con.execute("SELECT name FROM people").fetchall() == [("Emberkin",)]
+    finally:
+        con.close()
+
+
+def test_a_key_that_was_never_fetched_leaves_nothing_of_its_report(tmp_path: Path) -> None:
+    """As under a ceiling: the report's own answers came, and none of the key's."""
+    api, files = KeysApi(), files_under(tmp_path)
+    refresh_fight_list(api.client(), files, CODE, lambda: WHEN)
+    assert files.directory(CODE, None).is_dir()
+
+    remove_guest(
+        tmp_path / "people.toml", tmp_path / "keys.duckdb", files, [GUEST],
+        leaving([GUEST], THEM),
+    )
+
+    assert not files.directory(CODE, None).exists()
+
+
+def test_a_guest_s_last_key_takes_its_report_s_folder_with_it(tmp_path: Path) -> None:
+    files = files_under(tmp_path)
+    fetch_keys(KeysApi().client(), files, [ONE, TWO], sleep=no_wait, now=lambda: WHEN)
+
+    remove_guest(
+        tmp_path / "people.toml", tmp_path / "keys.duckdb", files, [GUEST],
+        leaving([GUEST], THEM),
+    )
+
+    assert files.reports() == ()
+    assert not (tmp_path / "keys.duckdb").exists()
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n 4 tests/keys/test_purge.py`
Expected: an import error, `cannot import name 'purge' from 'wowperf.keys'`.

- [ ] **Step 3: Write the code**

````diff
diff --git a/src/wowperf/keys/purge.py b/src/wowperf/keys/purge.py
new file mode 100644
index 00000000..018043f2
--- /dev/null
+++ b/src/wowperf/keys/purge.py
@@ -0,0 +1,47 @@
+# ABOUTME: Takes one guest out: their keys, but for those kept for somebody else too.
+# ABOUTME: Counts before it removes, and can be run again where it was stopped.
+
+from collections.abc import Sequence
+from pathlib import Path
+from typing import NamedTuple
+
+from wowperf.keys.load import forget_keys
+from wowperf.keys.people import KeyId, Person, write_people
+from wowperf.storage.files import RawFiles
+from wowperf.urls import CharacterRef
+
+
+class Leaving(NamedTuple):
+    """What goes with a guest, and what stays although it is theirs."""
+
+    person: Person
+    keys: tuple[KeyId, ...]
+    shared: tuple[KeyId, ...]
+
+
+def leaving(people: Sequence[Person], ref: CharacterRef) -> Leaving:
+    """The keys that go with this guest: theirs, and nobody else's."""
+    found = next((one for one in people if one.is_at(ref)), None)
+    if found is None:
+        raise ValueError(f"No key is kept for {ref.name} ({ref.region}, {ref.realm})")
+    if found.kind == "mine":
+        raise ValueError(
+            f"{found.name} is kept as yours, not as a guest: nothing is removed. Set their kind "
+            "to guest in people.toml first if that is what you want"
+        )
+    others = frozenset(key for one in people if one is not found for key in one.held)
+    return Leaving(
+        found, tuple(sorted(found.held - others)), tuple(sorted(found.held & others))
+    )
+
+
+def remove_guest(
+    path: Path, database: Path, files: RawFiles, people: Sequence[Person], gone: Leaving
+) -> None:
+    """Remove the guest: the raw answers, the rows, and last their name, so that a removal that
+    stopped is finished by the same command."""
+    staying = [one for one in people if one != gone.person]
+    for key in gone.keys:
+        files.remove_fight(*key)
+    forget_keys(database, staying, gone.keys)
+    write_people(path, staying)
````

- [ ] **Step 4: See them pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 8 tests/keys`
Expected: 67 passed.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/keys/purge.py tests/keys/test_purge.py
git commit -F - <<'MESSAGE'
Remove a guest and the keys nobody else needs

Somebody who asks for their runs to be read can ask for them to go. A key they
shared with the owner, or with another guest, is not theirs alone.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 13: The four commands, and what is written of them

`lab query` and `keys query` print through the same helpers. The documents pay for their new lines: the paragraph on the common page base, and what each end-to-end test reads, move to `.claude/rules/code.md`, which is read with every source file and every test.

**Files:**
- Modify: `src/wowperf/cli.py`, `.gitignore`, `.env.example`, `README.md`, `docs/how-it-works.md`, `CLAUDE.md`, `.claude/rules/code.md`, `.claude/skills/wcl-api/SKILL.md`, `.claude/skills/wcl-api/references/damage.md`, `tests/test_claude_md.py`
- Create: `.claude/rules/keys.md`
- Test: `tests/keys/test_keys_cli.py`, `tests/e2e/test_keys_e2e.py`

**Interfaces:**
- Consumes: everything above.
- Produces: `wowperf keys add`, `keys load`, `keys query`, `keys purge`.

- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/e2e/test_keys_e2e.py b/tests/e2e/test_keys_e2e.py
new file mode 100644
index 00000000..3a02811e
--- /dev/null
+++ b/tests/e2e/test_keys_e2e.py
@@ -0,0 +1,57 @@
+# ABOUTME: One real key kept by `wowperf keys add`, asked about offline, then removed.
+# ABOUTME: Excluded from the default suite because it needs a network and spends API quota.
+
+"""Asserts shapes and invariants only, never a name: the character is a real person, named only
+in the untracked `.env`. The ceiling leaves room for the rankings and for one key."""
+
+import csv
+import io
+import os
+from pathlib import Path
+
+import pytest
+from typer.testing import CliRunner
+
+from wowperf.adapters.config.dotenv import apply_dotenv
+from wowperf.cli import app
+from wowperf.keys.tables import KEY_TABLES
+
+pytestmark = pytest.mark.e2e
+
+QUIET = {"deaths", "resurrections", "healing", "missing_streams"}
+"""The tables a good key may leave empty: nobody died in it, or nothing is missing."""
+
+
+def test_a_real_key_is_kept_asked_about_and_removed(tmp_path: Path) -> None:
+    apply_dotenv(Path.cwd() / ".env", os.environ)
+    url = os.environ.get("WOWPERF_E2E_CHARACTER")
+    if not url:
+        pytest.fail(
+            "Set WOWPERF_E2E_CHARACTER in .env to a character URL with ?zone=<id>; "
+            "see .env.example."
+        )
+
+    def keys(*arguments: str) -> str:
+        result = CliRunner().invoke(app, ["keys", *arguments, "--data-dir", str(tmp_path)])
+        assert result.exit_code == 0, f"{result.stderr}\n{result.exception!r}"
+        return result.stdout
+
+    added = keys("add", url, "--guest", "--max-points", "60", "--reserve", "0")
+    assert "1 key loaded" in added
+
+    counts = " UNION ALL ".join(f"SELECT '{table}', count(*) FROM {table}" for table in KEY_TABLES)
+    rows = dict(list(csv.reader(io.StringIO(keys("query", counts))))[1:])
+    assert {table for table, count in rows.items() if count == "0"} <= QUIET
+    assert rows["players"] == "5"
+    assert rows["missing_streams"] == "0"
+    [_, known] = csv.reader(io.StringIO(keys("query", "SELECT count(actor_id) FROM people_keys")))
+    assert known == ["1"], "the character was not found in the party of their own key"
+    [_, apart] = csv.reader(io.StringIO(keys(
+        "query",
+        "SELECT count(*) FROM damage_by_ability WHERE actor_id IS NULL",
+    )))
+    assert apart == ["0"]
+
+    assert "0 keys loaded" not in keys("load")
+    keys("purge", "--character", url, "--yes")
+    assert not any((tmp_path / "raw").glob("*/*"))
diff --git a/tests/keys/test_keys_cli.py b/tests/keys/test_keys_cli.py
new file mode 100644
index 00000000..fc8b715b
--- /dev/null
+++ b/tests/keys/test_keys_cli.py
@@ -0,0 +1,242 @@
+# ABOUTME: The four commands of `wowperf keys`, through the real wiring over the fixture's API.
+# ABOUTME: What each prints, what each refuses before spending, and what it leaves on disk.
+
+from pathlib import Path
+
+import httpx
+import pytest
+from typer.testing import CliRunner, Result
+
+from tests.keys.fixture import CHARACTER_URL, CODE, FIRST, GUEST_URL, SECOND, KeysApi
+from wowperf.cli import app
+from wowperf.keys.people import read_people
+from wowperf.keys.tables import open_base
+
+runner = CliRunner()
+
+
+@pytest.fixture
+def api(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> KeysApi:
+    """The fixture's API behind every client the commands build, from an empty folder."""
+    served = KeysApi()
+    real_client = httpx.Client
+    monkeypatch.setattr(
+        httpx, "Client",
+        lambda *_, **__: real_client(transport=httpx.MockTransport(served.handler)),
+    )
+    monkeypatch.setenv("WCL_CLIENT_ID", "id")
+    monkeypatch.setenv("WCL_CLIENT_SECRET", "secret")
+    monkeypatch.chdir(tmp_path)
+    return served
+
+
+def keys(*arguments: str) -> Result:
+    return runner.invoke(app, ["keys", *arguments])
+
+
+def test_keys_are_added_then_asked_about_offline(api: KeysApi) -> None:
+    added = keys("add", CHARACTER_URL)
+
+    assert added.exit_code == 0, added.output
+    assert f"Den of Nalorakk +16  {CODE}/{FIRST}  to fetch" in added.output
+    assert "2 keys loaded" in added.output
+    assert "points" in added.output
+    api.asked.clear()
+
+    asked = keys("query", "SELECT character, keystone_level FROM runs ORDER BY 2")
+
+    assert asked.exit_code == 0, asked.output
+    assert asked.stdout == "character,keystone_level\nEmberkin,15\nEmberkin,16\n"
+    assert api.asked == []
+
+
+def test_a_second_run_asks_for_the_rankings_alone(api: KeysApi) -> None:
+    keys("add", CHARACTER_URL)
+    api.asked.clear()
+
+    again = keys("add", CHARACTER_URL)
+
+    assert again.exit_code == 0, again.output
+    assert f"{CODE}/{FIRST}  here" in again.output
+    assert {name for name, _ in api.asked} == {"Zone", "CharacterRuns"}
+
+
+def test_ask_names_the_keys_and_their_price_and_keeps_nothing(api: KeysApi) -> None:
+    asked = keys("add", CHARACTER_URL, "--ask")
+
+    assert asked.exit_code == 0, asked.output
+    assert "2 keys to fetch, about 60 points" in asked.output
+    assert {name for name, _ in api.asked} == {"Zone", "CharacterRuns"}
+    assert not Path("keys-data").exists()
+
+
+def test_a_level_named_replaces_the_rule(api: KeysApi) -> None:
+    added = keys("add", CHARACTER_URL, "--level", "15")
+
+    assert "1 key loaded" in added.output
+    assert [one.held for one in read_people(Path("keys-data/people.toml"))] == [
+        frozenset({(CODE, SECOND)})
+    ]
+
+
+def test_a_key_with_no_public_log_is_counted(api: KeysApi) -> None:
+    api.ranks.append(api.rank(None, 16, 5, code=""))
+
+    assert "1 more have no public log" in keys("add", CHARACTER_URL, "--ask").output
+
+
+def test_nothing_to_keep_is_an_error_that_writes_nothing(api: KeysApi) -> None:
+    api.ranks = []
+
+    refused = keys("add", CHARACTER_URL)
+
+    assert refused.exit_code == 1
+    assert "No ranked key of Emberkin in Season 1" in refused.output
+    assert not Path("keys-data").exists()
+
+
+def test_a_key_that_fails_is_named_and_the_other_is_kept(api: KeysApi) -> None:
+    api.outages[("Deaths", FIRST)] = 1
+
+    added = keys("add", CHARACTER_URL)
+
+    assert added.exit_code == 0, added.output
+    assert "1 key loaded" in added.output
+    assert f"{CODE}/{FIRST} was not fetched: the query failed" in added.output
+    assert "2 keys loaded" in keys("add", CHARACTER_URL).output
+
+
+def test_under_a_ceiling_what_does_not_fit_is_left_for_another_run(api: KeysApi) -> None:
+    left = keys("add", CHARACTER_URL, "--max-points", "20")
+
+    assert left.exit_code == 1
+    assert "2 keys left for another run" in left.output
+
+
+@pytest.mark.parametrize(
+    ("arguments", "said"),
+    [
+        ((CHARACTER_URL.split("?")[0],), "--zone"),
+        (("https://example.com/x",), "character"),
+        ((CHARACTER_URL, "--reserve", "2"), "reserve"),
+    ],
+)
+def test_what_cannot_be_asked_is_refused_before_anything_is_spent(
+    api: KeysApi, arguments: tuple[str, ...], said: str
+) -> None:
+    refused = keys("add", *arguments)
+
+    assert refused.exit_code != 0
+    assert said in refused.output
+    assert api.asked == []
+
+
+def test_a_character_is_not_added_under_the_other_kind(api: KeysApi) -> None:
+    keys("add", CHARACTER_URL)
+    api.asked.clear()
+
+    refused = keys("add", CHARACTER_URL, "--guest")
+
+    assert refused.exit_code == 1
+    assert "is kept as mine" in refused.output and "without --guest" in refused.output
+    assert api.asked == []
+
+
+def test_a_base_of_another_version_is_refused_before_anything_is_spent(api: KeysApi) -> None:
+    keys("add", CHARACTER_URL)
+    con = open_base(Path("keys-data/keys.duckdb"))
+    con.execute("UPDATE keys_schema SET version = 99")
+    con.close()
+    api.asked.clear()
+
+    refused = keys("add", CHARACTER_URL)
+
+    assert refused.exit_code == 1 and "wowperf keys load" in refused.output
+    assert api.asked == []
+
+
+def test_the_base_is_rebuilt_from_the_raw_answers(api: KeysApi) -> None:
+    keys("add", CHARACTER_URL)
+    Path("keys-data/keys.duckdb").unlink()
+    api.asked.clear()
+
+    loaded = keys("load")
+
+    assert loaded.exit_code == 0 and "2 keys loaded" in loaded.output
+    assert api.asked == []
+
+
+def test_a_base_made_again_by_an_add_holds_everybody_s_keys(api: KeysApi) -> None:
+    keys("add", CHARACTER_URL)
+    Path("keys-data/keys.duckdb").unlink()
+
+    added = keys("add", GUEST_URL, "--guest", "--level", "15")
+
+    assert "2 keys loaded" in added.output
+
+
+def test_a_load_with_nothing_kept_says_how_to_keep_some(api: KeysApi) -> None:
+    refused = keys("load")
+
+    assert refused.exit_code == 1 and "wowperf keys add" in refused.output
+
+
+def test_a_guest_is_counted_then_removed(api: KeysApi) -> None:
+    keys("add", CHARACTER_URL)
+    keys("add", GUEST_URL, "--guest", "--level", "15")
+
+    counted = keys("purge", "--character", GUEST_URL)
+    assert "0 keys to remove, 1 kept for somebody else too" in counted.output
+    assert "Nothing was removed" in counted.output
+    assert len(read_people(Path("keys-data/people.toml"))) == 2
+
+    removed = keys("purge", "--character", GUEST_URL, "--yes")
+    assert removed.exit_code == 0 and "0 keys removed" in removed.output
+    assert [one.name for one in read_people(Path("keys-data/people.toml"))] == ["Emberkin"]
+
+
+def test_one_s_own_keys_are_not_purged(api: KeysApi) -> None:
+    keys("add", CHARACTER_URL)
+
+    refused = keys("purge", "--character", CHARACTER_URL, "--yes")
+
+    assert refused.exit_code == 1 and "kept as yours" in refused.output
+
+
+def test_the_schema_names_every_table_and_the_view(api: KeysApi) -> None:
+    keys("add", CHARACTER_URL)
+
+    schema = keys("query", "--schema")
+
+    assert "table damage_by_ability" in schema.output
+    assert "view runs\n  one row for each key" in schema.output
+
+
+@pytest.mark.parametrize(
+    ("arguments", "said"),
+    [
+        ((), "give one statement"),
+        (("SELECT 1", "--schema"), "give one statement"),
+        (("DROP TABLE keys",), "SELECT"),
+        (("SELECT * FROM read_csv('x.csv')",), "disabled"),
+        (("SELECT 1", "--out", "x.txt"), ".parquet"),
+    ],
+)
+def test_a_question_that_is_not_one_is_refused(
+    api: KeysApi, arguments: tuple[str, ...], said: str
+) -> None:
+    keys("add", CHARACTER_URL)
+
+    refused = keys("query", *arguments)
+
+    assert refused.exit_code != 0
+    assert said in refused.output
+
+
+def test_an_answer_is_written_to_a_file(api: KeysApi) -> None:
+    keys("add", CHARACTER_URL)
+
+    written = keys("query", "SELECT dungeon FROM keys", "--out", "answer.csv")
+
+    assert "2 rows written to answer.csv" in written.output
+    assert Path("answer.csv").read_text(encoding="utf-8").splitlines()[0] == "dungeon"
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n 4 tests/keys/test_keys_cli.py`
Expected: every test that runs a command fails, `No such command 'keys'`.

- [ ] **Step 3: Write the code**

````diff
diff --git a/.claude/rules/code.md b/.claude/rules/code.md
index 43d99b42..b0b08bde 100644
--- a/.claude/rules/code.md
+++ b/.claude/rules/code.md
@@ -49,8 +49,38 @@ Before implementing new functionality:
 
 - For code modification and refactoring, use standard editing tools rather than sed/awk.
 
+# The common page base
+
+Every page starts from the **common base**, `src/wowperf/adapters/render/base/`: `base.css`,
+the palette and the parts any page draws, and `tips.js`, the tooltip engine. It is the one folder
+of the core a template of the lab can name, as `base/…`, and it holds those two files only;
+`tests/lab/test_kit.py` and `tests/adapters/render/test_base.py` hold both. What only the lab draws
+stays in its own `theme.css`, and what only the core draws in `report.css.j2`
+(`docs/plans/2026-12-25-common-page-base-design.md`). Every panel of a page sits in one box,
+which the engine places, and a host names one panel or several, shown in the order named.
+
 # Testing
 
+## The reports the end-to-end tests read
+
+- The five players on report `6Kx1P9GbNXrcLdHa` are real people. Refer to them by class, spec,
+  role or index — in code, in tests, in commit messages and in documents.
+- The twenty players on report `cW38jmwdnZfbHVL4` are real people. The raid end-to-end tests
+  run against it: **fight 2 is the canonical kill and fight 30 the canonical wipe**, and
+  `.env.example` carries both as `WOWPERF_E2E_RAID_KILL` and `WOWPERF_E2E_RAID_WIPE`. Point
+  them at a different fight and tests unrelated to your change will fail. Refer to the players
+  by class, spec, role or index — in code, in tests, in commit messages and in documents.
+- The twenty players on report `6jHcTvtB4XAMGZag` are real people. It is a Mythic night, and the
+  council end-to-end test reads **fight 8** (an Entombed Sentinels wipe): a Heroic board offers
+  no reference kill at size 20 for that boss, so only a Mythic pull reaches the summing. Refer to
+  the players by class, spec, role or index — in code, in tests, in commit messages and in
+  documents.
+- The twenty players on report `jMB8vZQWh7N6PyD1` are real people. It is one of the repository
+  owner's Mythic Ula'tek nights, and the lab's end-to-end test reads **fight 21**, a pull that
+  reached Stage Two, for the eggs: the canonical wipe is a Heroic pull, which the egg entry does
+  not read (`data/lab/bosses/ulatek.toml`, `[eggs]`, `difficulties`). Refer to the players by
+  class, spec, role or index — in code, in tests, in commit messages and in documents.
+
 ## Principles
 
 - ALL TEST FAILURES ARE YOUR RESPONSIBILITY TO RESOLVE OR ESCALATE, even if they're not your fault. The Broken Windows theory is real.
diff --git a/.claude/rules/keys.md b/.claude/rules/keys.md
new file mode 100644
index 00000000..ffd73df5
--- /dev/null
+++ b/.claude/rules/keys.md
@@ -0,0 +1,60 @@
+---
+paths:
+  - "src/wowperf/keys/**/*"
+  - "src/wowperf/storage/**/*"
+  - "tests/keys/**/*"
+  - "tests/storage/**/*"
+---
+
+# The base of Mythic+ keys, in detail
+
+`CLAUDE.md` holds the component's invariants, under "The keys component", and the row of each command. What it shares
+with the lab, `src/wowperf/storage/`, is described in `.claude/rules/lab.md`, "What it shares with any base".
+
+A **party** is the five people of a key. A **sample** is players a comparison draws on. Never "group" for either.
+
+## What is kept
+
+Everything is under `keys-data/`, which git ignores, and the base is rebuilt from the rest without the network.
+
+- **The raw answers**, `raw/<report>/<fight>/<stream>.json.gz`, and at the root of `raw/` what the game says of itself
+  (its affixes). A key is stored once, and nothing there says who it is for.
+- **`people.toml`** (`people.py`): each character followed, by region, realm and name, `mine` or `guest`, the day they
+  were added, and the keys kept for them by zone. The commands write it whole, so a comment left in it goes. It is
+  written before a key is fetched and after one is removed: no key is ever here for nobody.
+- **`keys.duckdb`** (`tables.py`). One schema version: a change to a table, or to what fills it, raises
+  `SCHEMA_VERSION`, and a base of another version is refused with the command that rebuilds it.
+
+## How a key is read
+
+`read_key` (`streams.py`) asks for every stream of one key through whatever source it is given, and is the one list of
+them: `keys add` runs it over the API and records what it asks for, `keys load` runs it over the raw answers. The core's
+part is `assemble_run`, which `analyze` runs too, so a key reads here as it reads on the core's page. Beside it: the
+aura tables, the debuffs on enemies, and the party's damage by ability, in one table since its `sources` stop at five.
+
+A stream in `DONE_WITHOUT`, the auras, the debuffs and the damage by ability may be missing: the key is loaded without
+it and `missing_streams` names it, so that an empty table is not read as nothing having happened. Any other missing
+stream leaves the key out, named.
+
+**A query whose text changes** is asked again, and what was stored under the older text goes only once the whole key is
+in hand (`Recording.commit`): a guest's report may be archived by then. A reader that still accepts an older text names
+it in `RawFiles`' `earlier`.
+
+`keys add` asks for a report's fight list again until it is final, by the core's own rule (`growing_report.is_final`).
+A key whose bounds moved, whoever it is kept for, is fetched whole again, and said.
+
+## What is chosen
+
+`choose_keys`: the highest level of each dungeon and the one below, whatever the specialisation, or the levels of
+`--level`; only ranked keys with a public log, newest first, once each. Those without one are counted.
+
+Who a character is in a key is told by their name in its party, and by their realm where two share it; `actor_id` is
+NULL in `people_keys` where neither tells.
+
+The findings are the core's own, by `analyse`, each with its badge. None is written again in SQL, and a figure read
+through `keys query` is exploratory.
+
+## What it costs
+
+About 30 points a key (`KEY_POINTS`), and 10 for the zone and the rankings, asked for afresh at every `keys add`,
+`--ask` included. Under `--max-points` a key that does not fit in what is left is left for another run.
diff --git a/.claude/skills/wcl-api/SKILL.md b/.claude/skills/wcl-api/SKILL.md
index 9e9f8c73..064dcf60 100644
--- a/.claude/skills/wcl-api/SKILL.md
+++ b/.claude/skills/wcl-api/SKILL.md
@@ -75,6 +75,7 @@ title opens a paragraph: search `references/` for it.
 | `hostilityType` does not exclude friendly sources | `references/damage.md` |
 | A damage-taken table's damage is mitigated | `references/damage.md` |
 | A damage-done table split by target names the boss itself | `references/damage.md` |
+| A party's damage by ability comes from one table | `references/damage.md` |
 | A damage graph can be scoped to the boss, and the boss is found by `subType` and name | `references/damage.md` |
 | What the damage-done stream sums to, and where the tables fall short | `references/damage.md` |
 | Damage-taken events name their source, and some of it is friendly | `references/damage.md` |
@@ -214,7 +215,9 @@ of 2026-12-19. `wowperf lab purge` removes what is other guilds' from it
 (`docs/plans/2026-12-19-raid-lab-design.md` §7.6). By their decision of 2026-12-28 `wowperf lab export`
 shares them with the raid's officers alone, in a private bucket, and the purge takes them back from
 it (`docs/plans/2026-12-28-lab-shared-base-design.md` §6). By that of 2026-12-30 the officers may send
-theirs there too (`docs/plans/2026-12-30-lab-several-exporters-design.md`). §2c binds both: each person
+theirs there too (`docs/plans/2026-12-30-lab-several-exporters-design.md`). `wowperf keys` keeps a
+player's own keys and a guest's, on the machine alone, by their decision of the same day, and
+`wowperf keys purge` removes a guest (`docs/plans/2026-12-30-mplus-keys-base-design.md` §9). §2c binds all: each person
 fetches with one API client, their own, never several credentials.
 
 ## Corrections to widespread errors
diff --git a/.claude/skills/wcl-api/references/damage.md b/.claude/skills/wcl-api/references/damage.md
index de0f2c2a..9626e252 100644
--- a/.claude/skills/wcl-api/references/damage.md
+++ b/.claude/skills/wcl-api/references/damage.md
@@ -143,6 +143,23 @@ occurred), so nothing may assume an index. `comparison/targets._boss_share` read
 there has never been another, so the behaviour is unobserved rather than known to be safe. A
 two-boss encounter — a council fight — is the shape that would test it, and none has been read.
 
+## A party's damage by ability comes from one table
+
+Verified 2026-12-30 on report `6Kx1P9GbNXrcLdHa` fight 36, a party of five. `table(dataType: DamageDone, viewBy: Ability,
+fightIDs: [Int])` answers `{data: {entries: [...]}}` with one row per ability (76 there), each with `guid`, `name`,
+`total` and **`sources`**: who dealt it, by `name` and `type` (the class), with `total`, `totalReduced` and `icon`, and
+**no actor id**.
+
+- **`sources` stops at five**, as the lists of the tables by target do. A party is five, so nobody is missing; on a raid
+  players would be.
+- **A pet's damage is its owner's**, folded into the owner's own row.
+- **The sources of a row sum to its `total`**, and each player's rows equal, to the point, the same table asked for with
+  that player's `sourceID`, rows of zero damage aside.
+- Each player's sum stands 0.1 to 0.5% above the total rebuilt from the damage graph.
+- **It costs 2.17 points**, against 1 to 2 for each player asked for alone.
+
+`DAMAGE_BY_ABILITY_QUERY` asks for it, for `wowperf keys` alone.
+
 ## A damage graph can be scoped to the boss, and the boss is found by `subType` and name
 
 Introspected and measured 2026-09-27 against the canonical raid report.
diff --git a/.env.example b/.env.example
index ff3e0fd4..a3e2b6e9 100644
--- a/.env.example
+++ b/.env.example
@@ -61,7 +61,9 @@ WOWPERF_E2E_RAID_WIPE=https://www.warcraftlogs.com/reports/cW38jmwdnZfbHVL4#figh
 # ?zone=<id>. Left empty here on purpose -- a character URL names a real person, and CLAUDE.md
 # keeps real names out of the repository. Prefer a character with fewer than six dungeons ranked
 # in that zone: the run stays cheap and reaches the withheld-directions state. A cold run costs
-# about 136 points a dungeon (1090.57 for eight, measured 2026-10-14).
+# about 136 points a dungeon (1090.57 for eight, measured 2026-10-14). The end-to-end test of
+# `wowperf keys` reads the same one, keeps one key of theirs in a temporary folder and removes it,
+# under a ceiling of 60 points.
 
 WOWPERF_E2E_CHARACTER=
 
diff --git a/.gitignore b/.gitignore
index 93b929f2..5ed06999 100644
--- a/.gitignore
+++ b/.gitignore
@@ -8,6 +8,7 @@ __pycache__/
 /cache/
 out/
 /lab-data/
+/keys-data/
 dist/
 
 # Other players' logs, fetched for one comparison and never warehoused. These
diff --git a/CLAUDE.md b/CLAUDE.md
index 99a8503b..835c901f 100644
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -11,7 +11,7 @@ Personal working preferences belong in your own `~/.claude/CLAUDE.md`.
 
 ## Where the rest of the rules are
 
-This file holds what is true whatever you came to do. The rest is in four rules, each read with the
+This file holds what is true whatever you came to do. The rest is in five rules, each read with the
 files it binds:
 
 | Rule | Read it before you touch | It holds |
@@ -19,6 +19,7 @@ files it binds:
 | `.claude/rules/code.md` | `src/`, `tests/` | how code is written here, and what a test must be |
 | `.claude/rules/core.md` | the domain, the adapters, `cli.py`, their tests, `data/*.toml` | what the ingest, the analysers, the comparison and the pages each do |
 | `.claude/rules/ci.md` | `.github/workflows/`, `tests/parts.py`, `tests/conftest.py` | the jobs of the gate, and what to do when it is slow or red |
+| `.claude/rules/keys.md` | `src/wowperf/keys/`, `src/wowperf/storage/`, their tests | what the base of Mythic+ keys holds, and its commands |
 | `.claude/rules/lab.md` | `src/wowperf/lab/`, `src/wowperf/storage/`, `tests/lab/`, `data/lab/` | what each part of the raid lab reads and decides, and its commands in full |
 
 ---
@@ -65,7 +66,7 @@ settled". Where a design and the code disagree, the code is the record.
   whole offline suite green, and only the distribution said so.
 - **Never accumulate a corpus of other players' logs.** RPGLogs terms §5d prohibit it.
   Reference runs are fetched for one comparison and cached locally, never warehoused. This
-  binds the core; the lab below is scoped apart.
+  binds the core; the lab and the keys below are scoped apart.
 - **No hardcoded season data.** Zone, encounter, and affix IDs resolve from `worldData` and
   `gameData` at runtime. Constants with no API source live in `data/season.toml` with a
   verified-on date.
@@ -101,16 +102,11 @@ table says otherwise:
 The core never imports the lab. `src/wowperf/cli.py`, the composition root, is the one module
 outside `src/wowperf/lab/` that may, to register its commands. What keeping a base takes, whatever it
 holds, is in `src/wowperf/storage/`: opening one, its raw answers, the point budget, one question. It
-knows no component, and the core never imports it. DuckDB is imported there and in the lab alone,
-`obstore` in the lab alone. `tests/test_boundaries.py` enforces all of it.
+knows no component, and the core never imports it. DuckDB is imported there, in the lab and in the keys
+alone, `obstore` in the lab alone. `tests/test_boundaries.py` enforces all of it.
 
-Every page starts from the **common base**, `src/wowperf/adapters/render/base/`: `base.css`,
-the palette and the parts any page draws, and `tips.js`, the tooltip engine. It is the one folder
-of the core a template of the lab can name, as `base/…`, and it holds those two files only;
-`tests/lab/test_kit.py` and `tests/adapters/render/test_base.py` hold both. What only the lab draws
-stays in its own `theme.css`, and what only the core draws in `report.css.j2`
-(`docs/plans/2026-12-25-common-page-base-design.md`). Every panel of a page sits in one box,
-which the engine places, and a host names one panel or several, shown in the order named.
+Every page starts from the **common base**, `src/wowperf/adapters/render/base/`, the one folder of the
+core a template of the lab can name (`.claude/rules/code.md`).
 
 The lab reads any boss with no file and no code of its own. What only one boss has is a mechanic, in
 a folder of its own under `src/wowperf/lab/mechanics/`, and a mechanic never imports another.
@@ -118,6 +114,13 @@ a folder of its own under `src/wowperf/lab/mechanics/`, and a mechanic never imp
 What each part of the lab reads and decides, and each of its commands in full, is in
 `.claude/rules/lab.md`.
 
+### The keys component
+
+`src/wowperf/keys/`, run as `wowperf keys`, keeps a player's Mythic+ keys, and a guest's, in a base of
+their own under `keys-data/` (`docs/plans/2026-12-30-mplus-keys-base-design.md`). Neither it nor the lab
+imports the other. Every invariant above binds it but one: it keeps other players' logs, on this machine
+alone and with a purge, by the owner's decision of 2026-12-30.
+
 ## Commands
 
 `uv` is the only Python toolchain used here — no pip, no poetry, no hand-managed virtualenv.
@@ -138,6 +141,10 @@ What each part of the lab reads and decides, and each of its commands in full, i
 | `uv run wowperf character <character-url> [--zone ID] [--spec NAME] [--note FILE] [--cache-dir DIR] [--out DIR]` | Analyse one recent high key per dungeon for one character and write `character.json` and `character.html` under `--out/<region>-<realm>-<name>/`, beside each run's own findings file and report; `--note` opens the page on a note |
 | `uv run wowperf zones [<zone>] [--json] [--cache-dir DIR]` | List Warcraft Logs' zones, or the bosses and encounter ids of those a name or an id finds, an unopened one by id alone; spends quota |
 | `uv run wowperf audit-data [--cache-dir DIR] [--data-dir DIR]` | Check the ids in `data/defensives.toml`, `data/externals.toml` and `data/throughput_cooldowns.toml` against the cached logs, naming each entry never cast and what its name was cast as, then by specialisation in the lab's base, if any, with buttons on no list; offline |
+| `uv run wowperf keys add <character-url> [--zone ID] [--guest] [--level N]... [--ask] [--max-points N] [--reserve F] [--data-dir DIR]` | Keep a character's ranked keys that have a public log, under `--data-dir` (default `keys-data/`); spends quota, leaving `--reserve`; `--ask` only counts |
+| `uv run wowperf keys load [--data-dir DIR]` | Rebuild the base of keys from the raw answers; offline |
+| `uv run wowperf keys query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--data-dir DIR]` | Ask the base of keys one `SELECT`, read-only; offline |
+| `uv run wowperf keys purge --character URL [--yes] [--data-dir DIR]` | Remove a guest and the keys nobody else needs; without `--yes` it only counts; for good |
 | `uv run wowperf lab provision <url> [--fight N]... [--others] [--max-points N] [--ask] [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the lab's raw store under `--data-dir` (default `lab-data/`), then into `lab.duckdb` beside it; `--others` files the named ones as another guild's; spends quota, leaving `--reserve`; `--ask` only counts |
 | `uv run wowperf lab follow <url> [--boss ID] [--reserve F] [--data-dir DIR] [--out DIR]` | Follow one of our reports while it is being logged: read each boss pull once it is over, and write its boss's night page again; spends quota, until Ctrl+C or an hour without a change |
 | `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the lab's database from its raw store; offline |
@@ -155,12 +162,12 @@ What each part of the lab reads and decides, and each of its commands in full, i
 | `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Gzip the raw store's large streams still in plain JSON; only counts without `--yes` |
 | `uv run wowperf lab purge [--boss ID] [--only here\|bucket] [--yes] [--data-dir DIR]` | Remove what the lab holds of other guilds, at one boss or at every one, then in the shared bucket too, for everybody; without `--yes` it only counts; for good |
 
-Five commands read a report and take a report URL or a bare report code; `character` takes a
-character page URL instead, with `?zone=` or `--zone` naming the season. Each prints what
+Five commands read a report and take a report URL or a bare report code; `character` and `keys` take
+a character page URL instead, with `?zone=` or `--zone` naming the season. Each prints what
 the run spent from the hourly point budget, broken down by operation.
-Of the lab's commands, those whose row says so spend quota and print it the same way. A page
-may fetch a night no base holds, unless given `--source`. The others are offline, but for the
-raid's bucket.
+Of the lab's commands and the keys', those whose row says so spend quota and print it the same way. A
+page of the lab may fetch a night no base holds, unless given `--source`. The others are offline, but
+for the raid's bucket.
 
 `.github/workflows/gate.yml` runs the lint, the type check, the offline suite in parts and the build of
 the wheel on every push to `main` and every pull request (`.claude/rules/ci.md`). A pull request that
@@ -208,23 +215,10 @@ The method is in `.claude/skills/testing/test-driven-development/SKILL.md`.
   `Bríala` and `Кириллица` — plus the accent-stripped spelling of one of those where a test needs
   two distinct names that reduce to one slug. Real names reach this repository through findings
   files and rendered reports, and the fixtures are the one place they can be kept out for good.
-- The five players on report `6Kx1P9GbNXrcLdHa` are real people. Refer to them by class, spec,
-  role or index — in code, in tests, in commit messages and in documents.
-- The twenty players on report `cW38jmwdnZfbHVL4` are real people. The raid end-to-end tests
-  run against it: **fight 2 is the canonical kill and fight 30 the canonical wipe**, and
-  `.env.example` carries both as `WOWPERF_E2E_RAID_KILL` and `WOWPERF_E2E_RAID_WIPE`. Point
-  them at a different fight and tests unrelated to your change will fail. Refer to the players
-  by class, spec, role or index — in code, in tests, in commit messages and in documents.
-- The twenty players on report `6jHcTvtB4XAMGZag` are real people. It is a Mythic night, and the
-  council end-to-end test reads **fight 8** (an Entombed Sentinels wipe): a Heroic board offers
-  no reference kill at size 20 for that boss, so only a Mythic pull reaches the summing. Refer to
-  the players by class, spec, role or index — in code, in tests, in commit messages and in
-  documents.
-- The twenty players on report `jMB8vZQWh7N6PyD1` are real people. It is one of the repository
-  owner's Mythic Ula'tek nights, and the lab's end-to-end test reads **fight 21**, a pull that
-  reached Stage Two, for the eggs: the canonical wipe is a Heroic pull, which the egg entry does
-  not read (`data/lab/bosses/ulatek.toml`, `[eggs]`, `difficulties`). Refer to the players by
-  class, spec, role or index — in code, in tests, in commit messages and in documents.
+- The players on reports `6Kx1P9GbNXrcLdHa`, `cW38jmwdnZfbHVL4`, `6jHcTvtB4XAMGZag` and
+  `jMB8vZQWh7N6PyD1`, which the end-to-end tests read, are real people. Refer to them by class, spec,
+  role or index — in code, in tests, in commit messages and in documents. `.claude/rules/code.md` says
+  which fight of each a test reads, and why.
 
 ---
 
diff --git a/README.md b/README.md
index e92d3e30..19c9889c 100644
--- a/README.md
+++ b/README.md
@@ -160,6 +160,23 @@ load is listed with its reason and the page counts what loaded; a spent point bu
 command rather than writing a page the budget shrank. A page needs at least six loaded runs to state
 a consistent direction and says so when it has fewer.
 
+## Keeping your keys
+
+`character` reads one key per dungeon and keeps nothing. `wowperf keys` keeps them, in a local DuckDB
+database under `keys-data/`, so that a question can be asked across weeks of keys with no connection:
+
+```bash
+uv run wowperf keys add https://www.warcraftlogs.com/character/eu/<realm>/<name>?zone=<id> --ask
+uv run wowperf keys query "SELECT dungeon, keystone_level, own_deaths FROM runs ORDER BY started_at"
+```
+
+`keys add` keeps the ranked keys that have a public log, at the highest level of each dungeon and the one
+below, or at each `--level` given. A key costs about 30 points of the hourly 3600, and one already here
+costs nothing: `--ask` says which would be fetched and keeps none, and `--max-points` caps a run, which
+the same command then goes on from. `--guest` keeps somebody else's keys, who asked you to read them, and
+`keys purge --character <url> --yes` removes them again. `keys query --schema` lists what can be asked,
+and `keys load` rebuilds the database from the answers already fetched. Nothing leaves your machine.
+
 ## The raid lab
 
 `wowperf lab` is a component apart, for a raid leader working on one guild's progression. The
diff --git a/docs/how-it-works.md b/docs/how-it-works.md
index a794bf06..8a813aa4 100644
--- a/docs/how-it-works.md
+++ b/docs/how-it-works.md
@@ -423,6 +423,12 @@ src/wowperf/
 │   ├── budget.py          the share of the hourly points left unspent, and the ceiling of one run
 │   ├── question.py        one read-only `SELECT`, shut off from the disk and the network
 │   └── findings.py        a finding as a row
+├── keys/                  a base of Mythic+ keys, `wowperf keys …` — a component apart
+│   ├── people.py · chosen.py    who is followed and their keys, and which ranked keys are kept
+│   ├── streams.py         every stream of one key, read from the API or from the raw answers
+│   ├── fetch.py · raw.py  fetches the keys not here yet, and where their answers are
+│   ├── tables.py · rows.py · judge.py · load.py    the schema, and what fills it — `keys load`
+│   └── purge.py           a guest's removal — `keys purge`
 └── lab/                   the raid lab, `wowperf lab …` — a component apart
     ├── raw_store.py       the two sides of the raw store, ours and other guilds', each a folder of `storage/files.py`
     ├── provision.py       fetches whole nights into the raw store — `lab provision`
@@ -445,7 +451,7 @@ src/wowperf/
 
 The lab is a separate component inside the repository (`docs/plans/2026-12-19-raid-lab-design.md`).
 The core never imports it: `cli.py`, the composition root, is the one module outside `lab/` that
-may, to register its commands. DuckDB is imported under `lab/` and `storage/`, and `obstore` under `lab/`
+may, to register its commands. DuckDB is imported under `lab/`, `keys/` and `storage/`, and `obstore` under `lab/`
 alone. `tests/test_boundaries.py` enforces all of it. The one folder of the core a lab template can name is
 `adapters/render/base/`, the stylesheet and the tooltip script every page starts from. The lab's
 data files are under `data/lab/`; its raw store, its database, the notes and the plans are under
@@ -507,6 +513,15 @@ The other commands are shorter variations:
 | `character` | one `LoadedRun` per chosen dungeon | `analyze`'s own analysis for each run, then the cross-run counts | `character.json` + 4-tab HTML, plus each run's findings JSON and HTML |
 | `audit-data` | the response cache, offline | the ability ids in `defensives.toml`, `externals.toml` and `throughput_cooldowns.toml` against the ids the cached logs cast | the entries never cast, to stdout |
 
+The base of Mythic+ keys has its commands under `wowperf keys`:
+
+| Command | Reads | Writes |
+| --- | --- | --- |
+| `keys add` | a character's ranked keys, then each one not here yet, from the API | the raw answers, who they are for, then the base |
+| `keys load` | the raw answers | the base, whole |
+| `keys query` | the base | the answer to one `SELECT`, printed or written to a file |
+| `keys purge` | who is followed | nothing: it removes a guest, and the keys nobody else needs |
+
 The raid lab's commands sit under `wowperf lab`, and write their pages in French:
 
 | Command | Reads | Writes |
diff --git a/src/wowperf/cli.py b/src/wowperf/cli.py
index 7319d954..715814ea 100644
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -8,7 +8,7 @@ import math
 import os
 import sys
 import time
-from collections.abc import Callable, Iterator, Mapping, Sequence
+from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
 from contextlib import closing, contextmanager
 from datetime import UTC, datetime
 from enum import StrEnum
@@ -46,6 +46,7 @@ from wowperf.adapters.render.icons import CdnIcons
 from wowperf.adapters.wcl.ability_tables import build_ability_taken_rows
 from wowperf.adapters.wcl.auth import TokenProvider
 from wowperf.adapters.wcl.character_repository import WclCharacterRepository
+from wowperf.adapters.wcl.character_runs import build_ranked_runs, build_zone
 from wowperf.adapters.wcl.client import (
     CYCLE_SECONDS,
     TIMEOUT_PAUSE_SECONDS,
@@ -60,7 +61,12 @@ from wowperf.adapters.wcl.encounter_rankings import WclEncounterRankingRepositor
 from wowperf.adapters.wcl.errors import WclError
 from wowperf.adapters.wcl.ingest import IngestError
 from wowperf.adapters.wcl.pace import load_pace_sample
-from wowperf.adapters.wcl.queries import ABILITY_TAKEN_TABLE_QUERY, DAMAGE_DONE_TARGETS_QUERY
+from wowperf.adapters.wcl.queries import (
+    ABILITY_TAKEN_TABLE_QUERY,
+    DAMAGE_DONE_TARGETS_QUERY,
+    ZONE_QUERY,
+    character_runs_query,
+)
 from wowperf.adapters.wcl.ranking_repository import WclRankingRepository
 from wowperf.adapters.wcl.repository import RaidReference, WclRunRepository
 from wowperf.adapters.wcl.zone_list import load_zone, load_zones
@@ -132,7 +138,7 @@ from wowperf.domain.data_audit import (
 )
 from wowperf.domain.debuffs import DebuffLog
 from wowperf.domain.encounter import Encounter, LoadedEncounter
-from wowperf.domain.findings import Finding, rank_findings
+from wowperf.domain.findings import Finding, quantity, rank_findings
 from wowperf.domain.model import LoadedRun, Player, Run
 from wowperf.domain.report.build import build_report
 from wowperf.domain.report.character_build import (
@@ -151,6 +157,16 @@ from wowperf.domain.report.progression_build import build_progression_report
 from wowperf.domain.report.raid_build import build_raid_report
 from wowperf.domain.season import Consumables, Defensives, Externals, Roles, ThroughputCooldowns
 from wowperf.domain.zones import ZoneEntry, matching_zones
+from wowperf.keys.chosen import choose_keys
+from wowperf.keys.fetch import KEY_POINTS, fetch_keys
+from wowperf.keys.load import LoadSummary as KeysLoaded
+from wowperf.keys.load import load_keys
+from wowperf.keys.people import KeyId, Kind, Person, keep, read_people, with_key, write_people
+from wowperf.keys.purge import leaving, remove_guest
+from wowperf.keys.raw import key_files
+from wowperf.keys.raw import keys_held as keys_in
+from wowperf.keys.tables import open_question as open_keys
+from wowperf.keys.tables import relations as key_relations
 from wowperf.lab.ask import ask_for_character, ask_for_kills, ask_for_pulls
 from wowperf.lab.audit import read_pressed, read_spec_casts
 from wowperf.lab.bases import (
@@ -250,18 +266,32 @@ from wowperf.lab.strat_page import strategy_for, write_strat_page
 from wowperf.lab.strat_plan import refuse_night_of_two_plans
 from wowperf.storage.budget import DEFAULT_RESERVE, IN_HAND, Capped, CeilingReached
 from wowperf.storage.database import Connection
-from wowperf.storage.files import DamagedRawFile, NotInRawStore
+from wowperf.storage.files import DamagedRawFile, NotInRawStore, RawFiles
 from wowperf.storage.opening import DatabaseUnavailable, StoreError
-from wowperf.storage.question import file_format, one_select, read_answer, write_answer
+from wowperf.storage.question import (
+    Answer,
+    Relation,
+    Written,
+    file_format,
+    one_select,
+    read_answer,
+    write_answer,
+)
 from wowperf.urls import CharacterRef, parse_character_url, parse_report_url
 
 app = typer.Typer(help="Analyse World of Warcraft logs and report what to improve.")
 lab_app = typer.Typer(help="The raid lab: whole raid nights in a local database.")
 app.add_typer(lab_app, name="lab")
+keys_app = typer.Typer(help="A player's own Mythic+ keys, kept in a local database.")
+app.add_typer(keys_app, name="keys")
 
 DEFAULT_CACHE_DIR = Path("cache")
 DEFAULT_LAB_DIR = Path("lab-data")
 LAB_DATABASE = "lab.duckdb"
+DEFAULT_KEYS_DIR = Path("keys-data")
+KEYS_DATABASE = "keys.duckdb"
+KEYS_RAW_SUBDIR = "raw"
+KEYS_PEOPLE = "people.toml"
 
 REFERENCE_CACHE_SUBDIR = "references"
 REFERENCE_CACHE_SECONDS = 24 * 3600.0
@@ -4518,6 +4548,59 @@ def _base_to_ask(data_dir: Path, source: Source | None) -> Iterator[Connection]:
         yield con
 
 
+def _statement(
+    sql: str | None, file: Path | None, out: Path | None, command: str
+) -> str | None:
+    """The one statement a base is asked, or None for its schema. Whatever can be refused
+    without the base is, before it is opened."""
+    if file is not None:
+        try:
+            sql = file.read_text(encoding="utf-8-sig")
+        except UnicodeDecodeError as error:
+            raise ValueError(f"{file} is not UTF-8; save it as UTF-8") from error
+    if out is not None:
+        file_format(out)
+    return None if sql is None else one_select(sql, command)
+
+
+def _check_question(
+    sql: str | None, file: Path | None, schema: bool, out: Path | None
+) -> None:
+    """Refuse a question that is not one."""
+    if sum((sql is not None, file is not None, schema)) != 1:
+        raise typer.BadParameter("give one statement, or --file, or --schema")
+    if schema and out is not None:
+        raise typer.BadParameter("--schema is only printed: leave out --out")
+
+
+def _echo_relations(held: Sequence[Relation]) -> None:
+    """Print each table and view of a base with its columns."""
+    for relation in held:
+        typer.echo(f"{'view' if relation.is_view else 'table'} {relation.name}")
+        if relation.note:
+            typer.echo(f"  {relation.note}")
+        typer.echo(f"  {', '.join(f'{name} {kind}' for name, kind in relation.columns)}")
+
+
+def _echo_answer(answer: Answer, limit: int) -> None:
+    """Print the rows as CSV, and say on stderr that there are more."""
+    lines = csv.writer(sys.stdout, lineterminator="\n")
+    lines.writerow(answer.columns)
+    lines.writerows(["NULL" if value is None else value for value in row] for row in answer.rows)
+    if answer.cut:
+        typer.echo(
+            f"only the first {limit} rows are printed; --limit prints more, and --out FILE "
+            "writes them all",
+            err=True,
+        )
+
+
+def _echo_written(written: Written, out: Path) -> None:
+    """Say what was written, and the columns of the file."""
+    typer.echo(f"{written.rows} row{'' if written.rows == 1 else 's'} written to {out}")
+    typer.echo(", ".join(f"{name} {kind}" for name, kind in written.columns))
+
+
 @lab_app.command("query")
 def lab_query(
     sql: str | None = typer.Argument(None, help="One statement, a SELECT or a WITH that reads"),
@@ -4549,21 +4632,9 @@ def lab_query(
         if hasattr(stream, "reconfigure"):
             stream.reconfigure(encoding="utf-8")
 
-    if sum((sql is not None, file is not None, schema)) != 1:
-        raise typer.BadParameter("give one statement, or --file, or --schema")
-    if schema and out is not None:
-        raise typer.BadParameter("--schema is only printed: leave out --out")
+    _check_question(sql, file, schema, out)
     try:
-        if file is not None:
-            try:
-                sql = file.read_text(encoding="utf-8-sig")
-            except UnicodeDecodeError as error:
-                raise ValueError(f"{file} is not UTF-8; save it as UTF-8") from error
-        # Whatever can be refused without the base is, before it is opened.
-        if sql is not None:
-            sql = one_select(sql, "lab query")
-        if out is not None:
-            file_format(out)
+        sql = _statement(sql, file, out, "lab query")
         with _base_to_ask(data_dir, source) as con:
             if sql is None:
                 held, asked = relations(con), functions(con)
@@ -4576,30 +4647,15 @@ def lab_query(
         raise typer.Exit(1) from error
 
     if sql is None:
-        for relation in held:
-            typer.echo(f"{'view' if relation.is_view else 'table'} {relation.name}")
-            if relation.note:
-                typer.echo(f"  {relation.note}")
-            typer.echo(f"  {', '.join(f'{name} {kind}' for name, kind in relation.columns)}")
+        _echo_relations(held)
         for function in asked:
             typer.echo(f"function {function.name}({function.parameters})")
             typer.echo(f"  {function.note}")
             typer.echo(f"  {', '.join(f'{name} {kind}' for name, kind in function.columns)}")
     elif out is None:
-        lines = csv.writer(sys.stdout, lineterminator="\n")
-        lines.writerow(answer.columns)
-        lines.writerows(
-            ["NULL" if value is None else value for value in row] for row in answer.rows
-        )
-        if answer.cut:
-            typer.echo(
-                f"only the first {limit} rows are printed; --limit prints more, and --out FILE "
-                "writes them all",
-                err=True,
-            )
+        _echo_answer(answer, limit)
     else:
-        typer.echo(f"{written.rows} row{'' if written.rows == 1 else 's'} written to {out}")
-        typer.echo(", ".join(f"{name} {kind}" for name, kind in written.columns))
+        _echo_written(written, out)
 
 
 def _reports_named(given: Sequence[str]) -> list[str]:
@@ -5462,5 +5518,256 @@ def _purge_bucket(
         raise typer.Exit(1) from unreadable
 
 
+class _KeysHeld(NamedTuple):
+    """Where the keys are kept, and who they are kept for."""
+
+    people_file: Path
+    database: Path
+    files: RawFiles
+    people: tuple[Person, ...]
+
+
+def _keys_held(data_dir: Path) -> _KeysHeld:
+    people_file = data_dir / KEYS_PEOPLE
+    return _KeysHeld(
+        people_file, data_dir / KEYS_DATABASE, key_files(data_dir / KEYS_RAW_SUBDIR),
+        read_people(people_file),
+    )
+
+
+def _echo_loaded(summary: KeysLoaded) -> None:
+    """Say how many keys the base read, and name each it left out or read without a stream."""
+    typer.echo(f"{quantity(len(summary.loaded), 'key', 'keys')} loaded")
+    for key, why in summary.left_out:
+        typer.secho(f"{key} was left out of the base: {why}", err=True, fg="yellow")
+    for key, streams in summary.lacking:
+        typer.secho(
+            f"{key} was loaded without {', '.join(streams)}: `wowperf keys add` for its character "
+            "fetches what is missing",
+            err=True, fg="yellow",
+        )
+
+
+@keys_app.command("add")
+def keys_add(
+    url: str = typer.Argument(..., help="Warcraft Logs character page URL"),
+    zone: int | None = typer.Option(None, help="Zone id; defaults to the URL's ?zone="),
+    guest: bool = typer.Option(
+        False, "--guest", help="Somebody else's character, whose keys `keys purge` can remove"
+    ),
+    level: list[int] = typer.Option(
+        [], "--level", help="Keep the ranked keys of this level. Repeatable; without it, the "
+        "highest level of each dungeon and the one below"
+    ),
+    ask: bool = typer.Option(
+        False, "--ask", help="Keep nothing: say which keys would be, and about what they cost"
+    ),
+    max_points: float | None = typer.Option(
+        None, "--max-points", help="Points this run may spend at most, whatever the hour; above "
+        "8, which are kept in hand"
+    ),
+    reserve: float = typer.Option(
+        DEFAULT_RESERVE,
+        help="Share of the hourly point budget left unspent, so other commands can still "
+        "run; at least 0 and below 1",
+    ),
+    data_dir: Path = typer.Option(DEFAULT_KEYS_DIR, help="Where the keys and the base live"),
+) -> None:
+    """Keep a character's ranked Mythic+ keys that have a public log, and load them in the base.
+
+    A key already here is asked only for what it lacks, and costs nothing when it lacks nothing.
+    One fetched before its log ended is fetched whole again. A command that was stopped goes on
+    where it was when it is run again.
+    """
+    for stream in (sys.stdout, sys.stderr):
+        if hasattr(stream, "reconfigure"):
+            stream.reconfigure(encoding="utf-8")
+
+    _check_reserve(reserve)
+    _check_max_points(max_points)
+    kind: Kind = "guest" if guest else "mine"
+    say = functools.partial(typer.echo, err=True)
+    try:
+        ref = parse_character_url(url)
+        zone_id = zone if zone is not None else ref.zone_id
+        if zone_id is None:
+            raise ValueError(NO_ZONE_MESSAGE)
+        kept = _keys_held(data_dir)
+        person = next((one for one in kept.people if one.is_at(ref)), None)
+        if person is not None and person.kind != kind:
+            raise ValueError(
+                f"{person.name} is kept as {person.kind} in {kept.people_file}: run it "
+                f"{'with' if person.kind == 'guest' else 'without'} --guest"
+            )
+        # Opened for its refusals alone: a base of another schema, or a damaged one, would
+        # refuse the load once the keys are paid for.
+        if kept.database.exists():
+            open_keys(kept.database).close()
+        client = build_client()
+        client.rate_limit()  # opens the ledger that _quota_sentence sums
+        found_zone = build_zone(client.execute(ZONE_QUERY, {"zoneId": zone_id}))
+        require_mythic_plus(found_zone)
+        query = character_runs_query([one.encounter_id for one in found_zone.dungeons])
+        ranked = build_ranked_runs(
+            client.execute(
+                query, {"name": ref.name, "serverSlug": ref.realm, "serverRegion": ref.region}
+            ),
+            found_zone.dungeons,
+        )
+        chosen = choose_keys(ranked, level)
+        if not chosen.keys:
+            raise ValueError(
+                f"No ranked key of {ref.name} in {found_zone.name} to keep: "
+                f"{len(ranked)} ranked, {chosen.without_log} of those asked for with no public log"
+            )
+        names = {one.encounter_id: one.name for one in found_zone.dungeons}
+        absent = [
+            one for one in chosen.keys if kept.files.window(*one.key) is None
+        ]
+        for one in chosen.keys:
+            here = "to fetch" if one in absent else "here"
+            typer.echo(f"{names[one.encounter_id]} +{one.keystone_level}  {one.key}  {here}")
+        if chosen.without_log:
+            typer.echo(f"{chosen.without_log} more have no public log")
+        if ask:
+            typer.echo(
+                f"{quantity(len(absent), 'key', 'keys')} to fetch, about "
+                f"{len(absent) * KEY_POINTS:.0f} points"
+            )
+            typer.echo(_quota_sentence(client.rate_limit(), client.costs), err=True)
+            return
+
+        # Written before anything is fetched, so that no key is ever here for nobody.
+        person = person or Person(
+            ref.region, ref.realm, ref.name, kind, datetime.now().date(), {}
+        )
+        for one in chosen.keys:
+            person = with_key(person, zone_id, one.key)
+        people = keep(kept.people, person)
+        write_people(kept.people_file, people)
+        capped = client if max_points is None else Capped(client, max_points)
+        fetched = fetch_keys(
+            capped, kept.files, [one.key for one in chosen.keys], reserve=reserve, say=say
+        )
+        after = client.rate_limit()
+        loading: Collection[KeyId] = fetched.here
+        if not kept.database.exists():
+            # A base made now holds nobody else's keys either: it takes every key kept.
+            undone = {*fetched.left, *(key for key, _ in fetched.failed)}
+            loading = [key for key in keys_in(kept.files) if key not in undone]
+        summary = load_keys(kept.database, kept.files, people, loading)
+    except (ValueError, WclError, httpx.HTTPError, OSError, StoreError) as error:
+        typer.echo(str(error), err=True)
+        raise typer.Exit(1) from error
+
+    _echo_loaded(summary)
+    for key, why in fetched.failed:
+        typer.secho(f"{key} was not fetched: {why}", err=True, fg="yellow")
+    if fetched.left:
+        typer.secho(
+            f"{quantity(len(fetched.left), 'key', 'keys')} left for another run, under "
+            f"--max-points {max_points:g}: the same command goes on from here",
+            err=True, fg="yellow",
+        )
+    typer.echo(_quota_sentence(after, client.costs), err=True)
+    _echo_cost_breakdown(client.costs)
+    if not summary.loaded:
+        raise typer.Exit(1)
+
+
+@keys_app.command("load")
+def keys_load(
+    data_dir: Path = typer.Option(DEFAULT_KEYS_DIR, help="Where the keys and the base live"),
+) -> None:
+    """Rebuild the base from the raw answers and the file of people. Offline."""
+    for stream in (sys.stdout, sys.stderr):
+        if hasattr(stream, "reconfigure"):
+            stream.reconfigure(encoding="utf-8")
+
+    try:
+        kept = _keys_held(data_dir)
+        if not keys_in(kept.files):
+            raise ValueError(
+                f"No key is kept under {data_dir}: `wowperf keys add <character-url>` keeps some"
+            )
+        summary = load_keys(kept.database, kept.files, kept.people)
+    except (ValueError, OSError, StoreError) as error:
+        typer.echo(str(error), err=True)
+        raise typer.Exit(1) from error
+    _echo_loaded(summary)
+    if not summary.loaded:
+        raise typer.Exit(1)
+
+
+@keys_app.command("query")
+def keys_query(
+    sql: str | None = typer.Argument(None, help="One statement, a SELECT or a WITH that reads"),
+    file: Path | None = typer.Option(None, "--file", help="Read the statement from this file"),
+    schema: bool = typer.Option(
+        False, "--schema", help="Print every table and view with its columns"
+    ),
+    out: Path | None = typer.Option(
+        None, "--out", help="Write the whole answer to this file: .csv, .json or .parquet"
+    ),
+    limit: int = typer.Option(200, "--limit", min=1, help="How many rows to print"),
+    data_dir: Path = typer.Option(DEFAULT_KEYS_DIR, help="Where the keys and the base live"),
+) -> None:
+    """Ask the base of keys one question, read-only, and print the answer as CSV. A figure read
+    this way is exploratory: no test holds it. Offline.
+    """
+    for stream in (sys.stdout, sys.stderr):
+        if hasattr(stream, "reconfigure"):
+            stream.reconfigure(encoding="utf-8")
+
+    _check_question(sql, file, schema, out)
+    try:
+        sql = _statement(sql, file, out, "keys query")
+        con = open_keys(data_dir / KEYS_DATABASE)
+        try:
+            if sql is None:
+                _echo_relations(key_relations(con))
+            elif out is None:
+                _echo_answer(read_answer(con, sql, limit), limit)
+            else:
+                _echo_written(write_answer(con, sql, out), out)
+        finally:
+            con.close()
+    except (ValueError, OSError, StoreError) as error:
+        typer.echo(str(error), err=True)
+        raise typer.Exit(1) from error
+
+
+@keys_app.command("purge")
+def keys_purge(
+    character: str = typer.Option(
+        ..., "--character", help="The guest to remove, by their Warcraft Logs page URL"
+    ),
+    yes: bool = typer.Option(
+        False, "--yes", help="Remove them, for good; without it, only say what would go"
+    ),
+    data_dir: Path = typer.Option(DEFAULT_KEYS_DIR, help="Where the keys and the base live"),
+) -> None:
+    """Remove a guest: their name and their keys, but for those kept for somebody else too.
+    Offline."""
+    for stream in (sys.stdout, sys.stderr):
+        if hasattr(stream, "reconfigure"):
+            stream.reconfigure(encoding="utf-8")
+
+    try:
+        kept = _keys_held(data_dir)
+        gone = leaving(kept.people, parse_character_url(character))
+        if yes:
+            remove_guest(kept.people_file, kept.database, kept.files, kept.people, gone)
+    except (ValueError, OSError, StoreError) as error:
+        typer.echo(str(error), err=True)
+        raise typer.Exit(1) from error
+    typer.echo(
+        f"{gone.person.name}: {quantity(len(gone.keys), 'key', 'keys')} "
+        f"{'removed' if yes else 'to remove'}, {len(gone.shared)} kept for somebody else too"
+    )
+    if not yes:
+        typer.echo("Nothing was removed: --yes removes them, for good.")
+
+
 if __name__ == "__main__":
     app()
diff --git a/tests/test_claude_md.py b/tests/test_claude_md.py
index d24813d8..81c30a35 100644
--- a/tests/test_claude_md.py
+++ b/tests/test_claude_md.py
@@ -23,6 +23,10 @@ RULE_PATHS = {
         "src/wowperf/cli.py", "src/wowperf/domain/**/*", "src/wowperf/adapters/**/*",
         "tests/domain/**/*", "tests/adapters/**/*", "data/*.toml",
     ),
+    "keys.md": (
+        "src/wowperf/keys/**/*", "src/wowperf/storage/**/*", "tests/keys/**/*",
+        "tests/storage/**/*",
+    ),
     "lab.md": (
         "src/wowperf/lab/**/*", "src/wowperf/storage/**/*", "tests/lab/**/*", "data/lab/**/*",
     ),
````

- [ ] **Step 4: See them pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 8 tests/keys tests/test_claude_md.py tests/test_skills.py tests/test_boundaries.py`
Expected: 228 passed.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/cli.py .gitignore .env.example README.md docs/how-it-works.md CLAUDE.md .claude/rules/code.md .claude/rules/keys.md .claude/skills/wcl-api/SKILL.md .claude/skills/wcl-api/references/damage.md tests/test_claude_md.py tests/keys/test_keys_cli.py tests/e2e/test_keys_e2e.py
git commit -F - <<'MESSAGE'
Add wowperf keys: add, load, query and purge

A player's keys and a guest's are kept on the machine and asked any question
offline. The live test keeps one real key in a temporary folder and removes it.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 14: The live run, and the end of the plan

**Files:**
- Modify: `docs/plans/2026-12-30-mplus-keys-base-design.md`, `docs/plans/2026-12-19-raid-lab-design.md`, `docs/plans/README.md`
- Delete: `docs/plans/2026-12-30-mplus-keys-base-plan.md`

**Interfaces:** none.

- [ ] **Step 1: Run the whole suite**

Run: `uv run pytest -q -n auto --dist worksteal`
Expected: all pass.

- [ ] **Step 2: Run the live test**

It needs the owner's credentials and `WOWPERF_E2E_CHARACTER`, spends 60 points at most, writes to a temporary folder, and removes what it kept.

Run: `uv run pytest -q -m e2e tests/e2e/test_keys_e2e.py`
Expected: 1 passed. A failure is a defect to fix with an offline test first, not a reason to weaken this one.

- [ ] **Step 3: Close the plan**

In the design: `Nothing is built.` in its status becomes `Slice 1 is built; slices 2 to 4 are not.`, and "What this plan settles against the design", above, goes in whole as a last section, `## 15. What its plans settled`, under a line that names this plan and its date. Record there what the live test spent.

In `2026-12-19-raid-lab-design.md`, the note of section 4.3 that begins "To be amended" says what is now true:

```markdown
> **Amended by `docs/plans/2026-12-30-mplus-keys-base-design.md`, section 4**: DuckDB is imported under
> `lab`, `keys` and `storage`, the last holding what the two components share.
```

In `docs/plans/README.md`, the row of `mplus-keys-base` says `slice 1 is built` in place of `nothing is built`.

Then `git rm docs/plans/2026-12-30-mplus-keys-base-plan.md`, and see that nothing still names it: `uv run python -m tests.design_index docs/plans` prints no complaint.

- [ ] **Step 4: Commit**

```bash
git add docs/plans/2026-12-30-mplus-keys-base-design.md docs/plans/2026-12-19-raid-lab-design.md docs/plans/README.md
git rm -q --cached --ignore-unmatch docs/plans/2026-12-30-mplus-keys-base-plan.md
git commit -F - <<'MESSAGE'
Close the plan of the base of Mythic+ keys

Its last task is built. What it settled against the design is in the design.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

- [ ] **Step 5: Keep the owner's own keys, on their word**

The slice is done once the owner's keys are kept and a question over them is answered offline. `uv run wowperf keys add <their character page> --ask` says which keys and about what they cost; the real run, some 30 points a key, waits for their yes.

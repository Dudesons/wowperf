# Reading and Sharing the Lab's Base: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One command asks the lab's base a question, `wowperf lab query`, and another shares that base with the raid's officers through a private bucket, `wowperf lab export`, from which `wowperf lab purge` can take other guilds' kills back.

**Architecture:** `lab query` opens the DuckDB file read-only for one statement, and waits for a load to let go of it. `lab export` writes one Parquet file per table and per report into a folder named by a digest of its rows, and a manifest that names every folder. An officer's `lab query` keeps a local mirror of what the manifest names, and makes this code's own views over it.

**Tech Stack:** Python 3.12, DuckDB 2.0.1, pydantic, typer, `obstore` 0.12.1 (new), pytest. The bucket is Cloudflare R2, reached by its S3 interface.

**Spec:** `docs/plans/2026-12-28-lab-shared-base-design.md`

## Global Constraints

- Two pull requests, one after the other and never stacked: tasks 1 to 3 on a branch `lab-query`, then, once it is merged, tasks 4 to 10 on a branch `lab-export` cut from `main`.
- Nothing is pushed, no pull request is opened and no Warcraft Logs quota is spent without the owner's word.
- **No kill of another guild leaves the machine before the owner has read RPGLogs' terms himself** (design, section 6). Until then: `--ours-only`, and the test bucket.
- `CLAUDE.md` stays under 24,000 bytes (`tests/test_claude_md.py`), and each command has a row there and in `.claude/rules/lab.md` naming exactly its flags. Its line saying the lab "never leaves the machine" changes in the second pull request, not before.
- DuckDB and `obstore` are imported under `src/wowperf/lab/` alone, `obstore` in `bucket.py` alone.
- No setting's value is ever printed, and no token is pasted in a conversation. No message names a report of another guild.
- No offline test reaches a bucket: a folder stands for it (`obstore.store.LocalStore`).
- No real character name in `tests/`. Every code file opens on two `ABOUTME:` lines. English, evergreen comments.
- Commit messages in plain ASCII, imperative, no `feat:` prefix, the body saying why. Files staged by name.
- Read `.claude/rules/code.md` and `.claude/rules/lab.md` before task 1. The method of TDD is in `.claude/skills/testing/test-driven-development/SKILL.md`.

## How to read this plan

The code below was built and run in a throwaway copy on 2026-12-28, one commit per task, each passing its own tests, the lint and the type check; the whole offline suite passed after task 3 and after task 9. A `diff` block is what to change in a file that exists, against the file as the task before left it: if `main` has moved, place the change by its context. Where a step and the repository disagree, stop and say so.

## File Structure

| File | Its one responsibility |
| --- | --- |
| `src/wowperf/lab/store.py` (modify) | opening the base: waiting for whoever holds it, and `open_reading` |
| `src/wowperf/lab/query.py` (create) | one read-only statement, its answer, and what the base holds |
| `src/wowperf/lab/views.py`, `mechanics/base.py`, `mechanics/eggs/` (modify) | each view's description, as data beside it |
| `src/wowperf/lab/bucket.py` (create) | the bucket's settings, and files in and out; it knows no table |
| `src/wowperf/lab/share.py` (create) | what goes in the bucket and where: digests, manifest, export, withdrawal |
| `src/wowperf/lab/mirror.py` (create) | an officer's copy, and the base read from it |
| `src/wowperf/cli.py` (modify) | `lab query`, `lab export`, and the bucket's part of `lab purge` |
| `tests/lab/two_sides.py` (create) | the small lab of two sides, out of `test_purge.py`, for three test files |
| `tests/lab/conftest.py` (create) | keeps every test of the lab away from the bucket a `.env` names |

---

## Part A: `lab query` (first pull request)

**Built on 2026-12-28.** Where the code and the text below differ, the code is the record. The reviews changed six things:

- `open_reading` closes the base and says so where its schema version cannot be read.
- `write_answer` reads its answer under the name `lab_query_answer`: DuckDB looks among the base's tables first, and one of the owner's named `answer` was written out in place of the answer.
- `relations` asks the catalog what is a view, so a view of the owner's own is listed as one. Task 6 depends on it.
- The tests of a refusal keep hold of the exception, without which the base was let go of by chance.
- `open_reading` opens the base with DuckDB's installing and loading of extensions both off (`OFFLINE`, `store.py`): by default `FROM 'https://...'` downloads an extension and makes the request. Task 6 opens the mirror the same way.
- Every command that opens the base waits for it, not the loads alone: `_open` is public, `open_base`, and `lab night`, `lab boss`, `lab player`, `lab plan`, `lab references` and `lab purge` go through it. The helper that holds the file from a second process is in `tests/lab/holding.py`.

Later the same day a question was shut off from the disk beside the base (`_confine`, `query.py`), since a `SELECT` could read any file. `write_answer` now gives the statement to DuckDB's `query`, the lock hiding `lab_query_answer` from it. Task 6's `open_mirror` must put the mirror's folder in `allowed_directories` before it returns, or no question can read it.

### Task 1: Wait for the base, and open it to read alone

DuckDB refuses a file another process holds. On Windows its message names that process only if it still holds the file when DuckDB looks, so the wait goes by how the refusal begins.

**Files:**
- Modify: `src/wowperf/lab/store.py`
- Test: `tests/lab/test_store.py`

**Interfaces:**
- Consumes: `connect(path) -> Connection`, `_schema_version(con) -> int | None`, `DatabaseUnavailable`, `SchemaOutdated`, all in `store.py` already.
- Produces: `open_reading(database: Path) -> Connection`; `WAIT_SECONDS: float` and `RETRY_SECONDS: float`, which a test shortens by `monkeypatch`; `_open`, which every load goes through, now waits.

- [ ] **Step 1: Write the failing tests**

In `tests/lab/test_store.py`:

```diff
@@ -3,7 +3,8 @@
 
 import subprocess
 import sys
-from collections.abc import Callable
+from collections.abc import Callable, Iterator
+from contextlib import contextmanager
 from datetime import UTC, datetime
 from pathlib import Path
 from typing import Any
@@ -23,6 +24,7 @@ from tests.lab.fixture import (
 )
 from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY, KILL_BOARD_QUERY
 from wowperf.lab import mechanics
+from wowperf.lab import store as lab_store
 from wowperf.lab.provision import provision_report
 from wowperf.lab.raw_store import (
     DamagedRawFile,
@@ -33,12 +35,14 @@ from wowperf.lab.raw_store import (
 )
 from wowperf.lab.store import (
     SCHEMA_VERSION,
+    DatabaseUnavailable,
     SchemaOutdated,
     StoreError,
     connect,
     declared_tables,
     load_into,
     load_report,
+    open_reading,
     windows_held,
 )
 from wowperf.lab.views import VIEWS
@@ -53,6 +57,30 @@ LOCK_PROBE = (
 )
 
 
+HOLD = (
+    "import sys\n"
+    "import time\n"
+    "import duckdb\n"
+    "con = duckdb.connect(sys.argv[1], read_only=sys.argv[2] == 'reading')\n"
+    "print('held', flush=True)\n"
+    "time.sleep(float(sys.argv[3]))\n"
+)
+
+
+@contextmanager
+def held(database: Path, how: str, seconds: float) -> Iterator[None]:
+    """The database held by another process for that long, `reading` or `writing`."""
+    with subprocess.Popen(
+        [sys.executable, "-c", HOLD, str(database), how, str(seconds)],
+        stdout=subprocess.PIPE, text=True,
+    ) as holder:
+        assert holder.stdout is not None and holder.stdout.readline().strip() == "held"
+        try:
+            yield
+        finally:
+            holder.kill()
+
+
 def loaded_rows(tmp_path: Path, sql: str) -> list[tuple[object, ...]]:
     store = provisioned(tmp_path / "raw")
     con = connect(tmp_path / "lab.duckdb")
@@ -978,3 +1006,95 @@ def test_a_load_of_our_own_report_leaves_the_board_tables_as_they_were(
     assert firsts_after == firsts
     assert names == [(3421, 1, "12.1"), (3421, 2, "12.1.5")]
     assert names_after == names
+
+
+def test_a_load_waits_for_a_reader_to_let_go_of_the_database(tmp_path: Path) -> None:
+    database = tmp_path / "lab.duckdb"
+    raw = provisioned(tmp_path / "raw")
+    connect(database).close()
+
+    with held(database, "reading", 1.5):
+        summary = load_into(database, raw, "ours", CODE)
+
+    assert summary.loaded == (22,)
+
+
+def test_a_load_stops_waiting_and_says_the_database_is_held(
+    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    database = tmp_path / "lab.duckdb"
+    raw = provisioned(tmp_path / "raw")
+    connect(database).close()
+    monkeypatch.setattr(lab_store, "WAIT_SECONDS", 0.3)
+
+    with held(database, "reading", 60), pytest.raises(DatabaseUnavailable) as refused:
+        load_into(database, raw, "ours", CODE)
+
+    assert any(said in str(refused.value) for said in lab_store.HELD_ELSEWHERE)
+
+
+def test_a_file_that_is_no_database_is_not_waited_on(
+    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    database = tmp_path / "lab.duckdb"
+    database.write_text("not a database", encoding="utf-8")
+    monkeypatch.setattr(
+        "wowperf.lab.store.time.sleep", lambda _: pytest.fail("waited on a file no one holds")
+    )
+
+    with pytest.raises(DatabaseUnavailable, match="could not be opened"):
+        open_reading(database)
+
+
+def test_a_reader_waits_for_a_load_to_finish(tmp_path: Path) -> None:
+    database = tmp_path / "lab.duckdb"
+    connect(database).close()
+
+    with held(database, "writing", 1.5):
+        con = open_reading(database)
+
+    try:
+        assert con.execute("SELECT count(*) FROM fights").fetchone() == (0,)
+    finally:
+        con.close()
+
+
+def test_a_database_opened_to_read_takes_no_change(tmp_path: Path) -> None:
+    database = tmp_path / "lab.duckdb"
+    connect(database).close()
+    before = database.read_bytes()
+
+    con = open_reading(database)
+    try:
+        with pytest.raises(duckdb.Error, match="read-only"):
+            con.execute("CREATE TABLE mine (a INTEGER)")
+    finally:
+        con.close()
+
+    assert database.read_bytes() == before
+
+
+def test_reading_refuses_a_database_of_another_schema_and_lets_go_of_it(tmp_path: Path) -> None:
+    database = tmp_path / "lab.duckdb"
+    con = connect(database)
+    con.execute("UPDATE lab_schema SET version = 9")
+    con.close()
+
+    with pytest.raises(SchemaOutdated, match="holds schema version 9"):
+        open_reading(database)
+
+    duckdb.connect(str(database)).close()
+
+
+def test_reading_where_there_is_no_database_makes_none(tmp_path: Path) -> None:
+    with pytest.raises(DatabaseUnavailable, match="There is no lab database"):
+        open_reading(tmp_path / "lab.duckdb")
+
+    assert not (tmp_path / "lab.duckdb").exists()
+
+
+def test_reading_refuses_a_database_the_lab_did_not_make(tmp_path: Path) -> None:
+    duckdb.connect(str(tmp_path / "lab.duckdb")).close()
+
+    with pytest.raises(DatabaseUnavailable, match="not one the lab made"):
+        open_reading(tmp_path / "lab.duckdb")
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_store.py -n 4`
Expected: an `ImportError` on `open_reading`.

- [ ] **Step 3: Write the waiting and the read-only opening**

In `src/wowperf/lab/store.py`:

```diff
@@ -1,6 +1,7 @@
 # ABOUTME: The raid lab's DuckDB schema, and the loader that fills it from the raw store.
 # ABOUTME: Rows keep what ingestion drops; beside them, the core's judgements of each pull.
 
+import time
 from collections.abc import Callable, Sequence
 from pathlib import Path
 from typing import Any, NamedTuple
@@ -733,6 +734,45 @@ def _schema_version(con: Connection) -> int | None:
     return 1 if "fights" in tables else None
 
 
+def _outdated(path: Path, found: int) -> str:
+    return (
+        f"The lab database at {path} holds schema version {found}, and this wowperf "
+        f"reads version {SCHEMA_VERSION}. Delete {path}, then run `wowperf lab load "
+        "--all`, which rebuilds it offline from the raw store, our reports and the kills "
+        "of other guilds, and fetches nothing. A pull of ours that it leaves out for "
+        "want of an answer needs `wowperf lab provision <report>`, which fetches what is "
+        "missing and spends quota. It is not deleted for you, because it may hold tables "
+        "of your own."
+    )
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
+
+def _patiently(database: Path, opened: Callable[[], Connection]) -> Connection:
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
 def connect(path: Path) -> Connection:
     """Open the lab database, creating its tables and views where they are missing.
 
@@ -748,15 +788,7 @@ def connect(path: Path) -> Connection:
         con.execute("BEGIN TRANSACTION")
         found = _schema_version(con)
         if found is not None and found != SCHEMA_VERSION:
-            raise SchemaOutdated(
-                f"The lab database at {path} holds schema version {found}, and this wowperf "
-                f"reads version {SCHEMA_VERSION}. Delete {path}, then run `wowperf lab load "
-                "--all`, which rebuilds it offline from the raw store, our reports and the kills "
-                "of other guilds, and fetches nothing. A pull of ours that it leaves out for "
-                "want of an answer needs `wowperf lab provision <report>`, which fetches what is "
-                "missing and spends quota. It is not deleted for you, because it may hold tables "
-                "of your own."
-            )
+            raise SchemaOutdated(_outdated(path, found))
         create_tables(con, declared_tables())
         if found is None:
             con.execute("CREATE TABLE lab_schema (version INTEGER)")
@@ -1088,16 +1120,42 @@ def load_report(
 
 
 def _open(database: Path) -> Connection:
-    """`connect`, with DuckDB's own refusal said as a `StoreError`: the file held by another
-    process, or no database at all."""
+    """`connect`, once no other process holds the file, with DuckDB's own refusal said as a
+    `StoreError`: the file held for longer than `WAIT_SECONDS`, or no database at all."""
     try:
-        return connect(database)
+        return _patiently(database, lambda: connect(database))
     except duckdb.Error as error:
         raise DatabaseUnavailable(
             f"The lab database at {database} could not be opened: {error}"
         ) from error
 
 
+def open_reading(database: Path) -> Connection:
+    """Open the database to read it alone, once no other process is writing it.
+
+    Nothing is created: its tables and its views are those `connect` last made. One of another
+    schema version is refused, as `connect` refuses it.
+    """
+    if not database.is_file():
+        raise DatabaseUnavailable(
+            f"There is no lab database at {database}; `wowperf lab provision <report>` makes one"
+        )
+    try:
+        con = _patiently(database, lambda: duckdb.connect(str(database), read_only=True))
+    except duckdb.Error as error:
+        raise DatabaseUnavailable(
+            f"The lab database at {database} could not be opened, and a `wowperf lab load` may be "
+            f"writing it: {error}"
+        ) from error
+    found = _schema_version(con)
+    if found == SCHEMA_VERSION:
+        return con
+    con.close()
+    if found is None:
+        raise DatabaseUnavailable(f"The database at {database} is not one the lab made")
+    raise SchemaOutdated(_outdated(database, found))
+
+
 def windows_held(database: Path, report_code: str) -> dict[int, tuple[int, int]]:
     """The start and the end, by fight, of each pull of ours the database holds of the report.
     A database not made yet holds none, and is not made here."""
```

- [ ] **Step 4: Run the tests, the lint and the types**

Run: `uv run pytest tests/lab/test_store.py -n 4`, then `uv run ruff check .`, then `uv run mypy`
Expected: every test passes, `All checks passed!`, `Success: no issues found`.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/lab/store.py tests/lab/test_store.py
```

```bash
git commit -F - <<'EOF'
Wait for the lab's base while another process holds it

A question asked while a report loaded was refused, and a question held open
made a load fail: one refusal ends the whole of lab load --all. Each now waits
for the other, up to a minute.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
EOF
```

### Task 2: One statement that reads, and what the base holds

DuckDB's own parser says what a statement is, before any base is open. A list of words to forbid would miss one.

**Files:**
- Create: `src/wowperf/lab/query.py`
- Modify: `src/wowperf/lab/store.py`
- Modify: `src/wowperf/lab/views.py`
- Modify: `src/wowperf/lab/mechanics/base.py`
- Modify: `src/wowperf/lab/mechanics/eggs/tables.py`
- Modify: `src/wowperf/lab/mechanics/eggs/mechanic.py`
- Test: `tests/lab/test_query.py`

**Interfaces:**
- Consumes: `open_reading` (task 1); `Column` and `Connection` of `lab/database.py`; `VIEWS` of `lab/views.py`; `mechanics.MECHANICS`.
- Produces: `one_select(sql: str) -> str`; `file_format(out: Path) -> str`; `read_answer(con, sql: str, limit: int) -> Answer`; `write_answer(con, sql: str, out: Path) -> Written`; `relations(con) -> tuple[Relation, ...]`; `view_notes() -> dict[str, str]`; `QueryRefused(StoreError)`; `POSITIONS_NOTE` in `store.py`, `VIEW_NOTES` in `views.py` and in `mechanics/eggs/tables.py`, `Mechanic.view_notes`.

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_query.py`:

```python
# ABOUTME: Behaviour tests for the questions asked of the lab's base: what runs, and what is said.
# ABOUTME: Also what `--schema` says of the base, each view with the note its code carries.

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import fight, put
from wowperf.lab import mechanics
from wowperf.lab.database import Connection
from wowperf.lab.query import (
    QueryRefused,
    one_select,
    read_answer,
    relations,
    view_notes,
    write_answer,
)
from wowperf.lab.store import connect, declared_tables
from wowperf.lab.views import VIEWS

THREE = "SELECT fight_id, boss_name FROM fights ORDER BY fight_id"


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        put(con, "fights", fight(1), fight(2), fight(3))
        yield con
    finally:
        con.close()


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT 1", "WITH a AS (SELECT 1) SELECT * FROM a", "FROM range(3)", "SELECT 1;",
        "SELECT 1; -- the end",
    ],
)
def test_one_statement_that_reads_is_kept_as_written(sql: str) -> None:
    assert one_select(sql) == sql


@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO fights VALUES (1)", "WITH a AS (SELECT 1) INSERT INTO fights SELECT * FROM a",
        "DELETE FROM fights", "CREATE TABLE mine (a INTEGER)", "COPY fights TO 'fights.csv'",
        "ATTACH 'other.duckdb'", "SET threads = 1", "SELECT 1; SELECT 2", "", "-- nothing",
    ],
)
def test_anything_else_is_refused(sql: str) -> None:
    with pytest.raises(QueryRefused, match="one statement, a SELECT or a WITH"):
        one_select(sql)


def test_a_statement_that_does_not_parse_is_refused_in_duckdb_s_words() -> None:
    with pytest.raises(QueryRefused, match="syntax error"):
        one_select("SELEC 1")


def test_an_answer_is_cut_at_the_limit_and_says_so(con: Connection) -> None:
    cut = read_answer(con, THREE, limit=2)
    whole = read_answer(con, THREE, limit=3)

    assert cut.columns == ("fight_id", "boss_name")
    assert [row[0] for row in cut.rows] == [1, 2]
    assert cut.cut
    assert [row[0] for row in whole.rows] == [1, 2, 3]
    assert not whole.cut


def test_a_column_the_base_lacks_is_said_in_duckdb_s_words(con: Connection) -> None:
    with pytest.raises(QueryRefused, match="guild_name"):
        read_answer(con, "SELECT guild_name FROM fights", limit=2)


@pytest.mark.parametrize("extension", [".csv", ".json", ".parquet"])
def test_an_answer_is_written_whole_whatever_ends_the_statement(
    con: Connection, tmp_path: Path, extension: str
) -> None:
    out = tmp_path / f"l'answer{extension}"

    written = write_answer(con, f"{THREE}; -- the end", out)

    assert written.rows == 3
    assert written.columns == (("fight_id", "INTEGER"), ("boss_name", "VARCHAR"))
    quoted = out.as_posix().replace("'", "''")
    assert con.execute(f"SELECT fight_id FROM '{quoted}'").fetchall() == [(1,), (2,), (3,)]


def test_json_is_one_array_that_any_reader_takes(con: Connection, tmp_path: Path) -> None:
    write_answer(con, "SELECT fight_id FROM fights ORDER BY 1", tmp_path / "answer.json")

    assert json.loads((tmp_path / "answer.json").read_text(encoding="utf-8")) == [
        {"fight_id": 1}, {"fight_id": 2}, {"fight_id": 3},
    ]


def test_a_file_of_another_kind_is_refused_and_nothing_is_written(
    con: Connection, tmp_path: Path
) -> None:
    with pytest.raises(QueryRefused, match=".csv, .json, .parquet"):
        write_answer(con, THREE, tmp_path / "answer.xlsx")

    assert not (tmp_path / "answer.xlsx").exists()


def test_the_schema_names_every_table_then_every_view_with_its_note(con: Connection) -> None:
    held = relations(con)

    views = {"positions", *VIEWS}.union(*(mechanic.views for mechanic in mechanics.MECHANICS))
    assert {relation.name for relation in held if relation.is_view} == views
    assert {relation.name for relation in held if not relation.is_view} == {
        *declared_tables(), "lab_schema",
    }
    assert [relation.is_view for relation in held] == sorted(relation.is_view for relation in held)
    assert [relation.name for relation in held if relation.is_view and not relation.note] == []
    fights = next(relation for relation in held if relation.name == "fights")
    assert fights.columns == declared_tables()["fights"]


def test_a_note_is_of_a_view_there_is() -> None:
    views = {"positions", *VIEWS}.union(*(mechanic.views for mechanic in mechanics.MECHANICS))

    assert set(view_notes()) == views


def test_a_table_of_the_owner_s_own_is_listed_as_a_table(con: Connection) -> None:
    con.execute("CREATE TABLE my_notes (name VARCHAR)")

    mine = next(relation for relation in relations(con) if relation.name == "my_notes")

    assert mine.columns == (("name", "VARCHAR"),)
    assert not mine.is_view and mine.note == ""
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_query.py`
Expected: `ModuleNotFoundError: No module named 'wowperf.lab.query'`.

- [ ] **Step 3: Move each view's comment into data**

The words do not change: each comment above a view becomes that view's note, which `--schema` prints.

In `src/wowperf/lab/store.py`:

```diff
@@ -476,12 +476,6 @@ def pull_tables() -> tuple[str, ...]:
     )
 
 
-# Where a player stood, in hundredths of a yard: a cast places its caster on rows
-# whose resourceActor is 1, a hit places its victim on rows whose resourceActor
-# is 2 (`.claude/skills/wcl-api/SKILL.md`, "Positions, and what the resource
-# flag adds").
-# `falls.positions_of` reads the same rule in Python; `tests/lab/test_falls.py` holds
-# the two equal.
 POSITIONS_VIEW = """
 CREATE OR REPLACE VIEW positions AS
 SELECT report_code, fight_id, source_id AS actor_id, ts, x, y, 'cast' AS source
@@ -492,6 +486,13 @@ SELECT report_code, fight_id, target_id AS actor_id, ts, x, y, 'hit' AS source
 FROM damage_taken
 WHERE resource_actor = 2 AND x IS NOT NULL AND y IS NOT NULL
 """
+POSITIONS_NOTE = (
+    "Where a player stood, in hundredths of a yard: a cast places its caster on rows whose "
+    "resourceActor is 1, a hit places its victim on rows whose resourceActor is 2 "
+    '(`.claude/skills/wcl-api/SKILL.md`, "Positions, and what the resource flag adds"). '
+    "`falls.positions_of` reads the same rule in Python; `tests/lab/test_falls.py` holds the two "
+    "equal."
+)
 SCHEMA_VERSION = 10
 """Raised whenever a table of the base changes shape, and whenever the rule of a judgement
 stored at load changes with the columns unmoved: the findings, the defensives and the healers
```

In `src/wowperf/lab/views.py`:

```diff
@@ -6,11 +6,6 @@ TOOK_SOMETHING = "coalesce(t.amount, 0) + coalesce(t.absorbed, 0) > 0"
 dodged, parried or met while immune is in the log too, and took nothing."""
 
 VIEWS: dict[str, str] = {
-    # Where each enemy stood as its cast ended, in hundredths of a yard, and which way it faced,
-    # in radians from +x towards +y, from 0 up to a full turn: the log's `facing` is hundredths
-    # of a radian the other way round, and past one turn at times (`.claude/skills/wcl-api/
-    # references/events.md`, "Positions, and what the resource flag adds"). Every cast has its
-    # row, its place NULL where the log gives none or gives its target's.
     "caster_places": """
 SELECT report_code, fight_id, seq, ts, event_type, source_id, source_instance, target_id,
        ability_id,
@@ -20,9 +15,6 @@ SELECT report_code, fight_id, seq, ts, event_type, source_id, source_instance, t
             THEN fmod(fmod(-facing / 100, 2 * pi()) + 2 * pi(), 2 * pi()) END AS direction
 FROM enemy_cast_positions
 """,
-    # One row per pull: its length, its roster deaths, those counted before the
-    # loss, the loss's moment into the pull where it was lost, and why it was lost
-    # there: its fourth death, or the wipe call before it.
     "wipe_summary": """
 SELECT f.report_code, f.fight_id, f.side, f.encounter_id, f.boss_name, f.difficulty, f.kill,
        f.boss_percentage, f.start_ms, f.end_ms, f.end_ms - f.start_ms AS duration_ms,
@@ -35,8 +27,6 @@ LEFT JOIN death_kinds d ON d.report_code = f.report_code AND d.fight_id = f.figh
 GROUP BY f.report_code, f.fight_id, f.side, f.encounter_id, f.boss_name, f.difficulty,
          f.kill, f.boss_percentage, f.start_ms, f.end_ms
 """,
-    # Every roster death with its player, its killing ability's name and its moment, and how
-    # long it took.
     "death_detail": """
 SELECT d.report_code, d.fight_id, f.side, f.encounter_id, f.difficulty, d.actor_id,
        p.name, p.server, p.class_name, p.spec, p.role, d.death_order, d.ts,
@@ -50,8 +40,6 @@ LEFT JOIN players p
 LEFT JOIN abilities a
   ON a.report_code = d.report_code AND a.ability_id = d.killing_ability_id
 """,
-    # What killed, before each pull's loss, by kind. A fall names no ability, so falls
-    # are counted in the row whose ability is NULL, beside any other unnamed death.
     "killing_abilities": """
 SELECT report_code, side, encounter_id, difficulty, killing_ability_id, ability_name,
        count(*) AS deaths,
@@ -65,10 +53,6 @@ FROM death_detail
 WHERE before_loss
 GROUP BY report_code, side, encounter_id, difficulty, killing_ability_id, ability_name
 """,
-    # Each saving tool's states over the deaths before each loss, keyed by the dying
-    # player's name and server: an actor id holds within one report only. An external
-    # is also keyed by its owner, the teammate who held it; own and consumable rows
-    # have no owner and pool as before.
     "pooled_defensives": """
 SELECT x.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server, x.grp,
        x.owner_id, x.ability_id, x.name AS ability_name,
@@ -91,8 +75,6 @@ WHERE d.before_loss
 GROUP BY x.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server, x.grp,
          x.owner_id, x.ability_id, x.name
 """,
-    # One row per pull for the comparison of nights: its summary, how far it got and the
-    # phase it was in then (`pull_reach`), and the death it was lost at, where it was lost.
     "boss_pulls": """
 SELECT w.report_code, w.fight_id, w.side, w.encounter_id, w.boss_name, w.difficulty, w.kill,
        w.boss_percentage, w.start_ms, w.end_ms, w.deaths_before_loss, w.loss_reason,
@@ -105,8 +87,6 @@ JOIN pull_reach r ON r.report_code = w.report_code AND r.fight_id = w.fight_id
 LEFT JOIN death_detail l
   ON l.report_code = w.report_code AND l.fight_id = w.fight_id AND l.is_loss
 """,
-    # When each phase first opened in each pull, from the pull's start. The boss page draws
-    # a phase's rule at the median of these over the pulls that reached the phase.
     "phase_openings": """
 SELECT w.report_code, w.fight_id, f.side, f.encounter_id, f.difficulty, w.phase_id,
        min(w.name) AS name, min(w.start_ms) - f.start_ms AS opened_at_ms
@@ -115,9 +95,6 @@ JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id
 GROUP BY w.report_code, w.fight_id, f.side, f.encounter_id, f.difficulty, w.phase_id,
          f.start_ms
 """,
-    # Every death counted up to its pull's loss, with the player's name and server, which
-    # key a player across reports, and whether one of their own defensives was ready and
-    # unpressed at it: the death card's state, judged at load and only read here.
     "counted_deaths": """
 SELECT d.report_code, d.fight_id, d.side, d.encounter_id, d.difficulty, d.actor_id, d.name,
        d.server, d.role, d.death_order, d.at_ms, d.kind, d.took_ms, d.hits,
@@ -131,8 +108,6 @@ SELECT d.report_code, d.fight_id, d.side, d.encounter_id, d.difficulty, d.actor_
 FROM death_detail d
 WHERE d.before_loss
 """,
-    # Each window of a pull, with how long the pull had already lived in its phase when it
-    # opened: a pull may come back to a phase, and a moment in a phase is the time lived in it.
     "phase_visits": """
 SELECT w.report_code, w.fight_id, w.seq, w.phase_id, w.start_ms,
        coalesce(sum(w.end_ms - w.start_ms) OVER (
@@ -141,10 +116,6 @@ SELECT w.report_code, w.fight_id, w.seq, w.phase_id, w.start_ms,
        ), 0)::BIGINT AS lived_ms
 FROM phase_windows w
 """,
-    # Every death counted up to its pull's loss, with the phase it came in, as the hits of
-    # `target_damage` are given theirs, and how far into that phase, or into the pull where no
-    # phase was open. No player: the measures count deaths, ours and another guild's, and name
-    # no one.
     "phase_deaths": """
 SELECT d.report_code, d.fight_id, d.side, d.encounter_id, d.difficulty, d.death_order,
        d.at_ms, v.phase_id,
@@ -156,9 +127,6 @@ ASOF LEFT JOIN phase_visits v
   ON v.report_code = d.report_code AND v.fight_id = d.fight_id
  AND f.start_ms + d.at_ms >= v.start_ms
 """,
-    # The pulls each player played in each report, keyed by name and server, since an
-    # actor id holds within one report only, with the role of their latest pull whose spec
-    # the log gave: `arg_max` passes over a NULL role (DuckDB 2.0.1, 2026-12-20).
     "player_pulls": """
 SELECT p.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server,
        count(*) AS pulls, arg_max(p.role, f.start_ms) AS role
@@ -166,7 +134,6 @@ FROM players p
 JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id
 GROUP BY p.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server
 """,
-    # Each add's life as the load judged it (`lab/adds.py`), with its pull and its name.
     "boss_adds": """
 SELECT l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.actor_id, l.game_id,
        a.name, l.instance, l.arrival_ms, l.death_ms, l.wave, l.state_at_loss
@@ -175,9 +142,6 @@ JOIN fights f ON f.report_code = l.report_code AND f.fight_id = l.fight_id
 JOIN actors a
   ON a.report_code = l.report_code AND a.fight_id = l.fight_id AND a.actor_id = l.actor_id
 """,
-    # The time each pull spent in each phase up to its loss, or its end on a kill or a
-    # reset: each window clipped at that moment. The reach no window covers is a row of its
-    # own with no phase, as a whole pull is on a boss that names none.
     "phase_time": """
 WITH reached AS (
   SELECT f.report_code, f.fight_id, f.side, f.encounter_id, f.difficulty, r.reach_ms,
@@ -206,10 +170,6 @@ LEFT JOIN windowed w ON w.report_code = c.report_code AND w.fight_id = c.fight_i
 GROUP BY c.report_code, c.fight_id, c.side, c.encounter_id, c.difficulty, c.reach_ms
 HAVING c.reach_ms - coalesce(sum(w.spent_ms), 0) > 0
 """,
-    # Our damage to each enemy type in each phase of each pull, up to its loss: `amount` plus
-    # `absorbed`, over the rows that are not a second attribution (wcl-api skill, "What the
-    # damage-done stream sums to"). A hit is in the phase of the latest window opened at or
-    # before it, the rule `domain/phase_windows.phase_at` reads; with no window, in none.
     "target_damage": """
 WITH hits AS (
   SELECT d.report_code, d.fight_id, d.ts, d.target_id,
@@ -236,10 +196,6 @@ WHERE a.actor_type = 'NPC' AND p.ts <= f.start_ms + r.reach_ms
 GROUP BY p.report_code, p.fight_id, f.side, f.encounter_id, f.difficulty, p.phase_id,
          a.game_id
 """,
-    # Every hit we dealt, and whose damage it is as Warcraft Logs attributes it: a player's own
-    # and their pets', folded by `pet_owner`, plus the support they gave, less the support given
-    # them or their pets, which is a row of its own with a negative amount. Neither cut at a
-    # loss nor kept to the enemies: whatever reads it does both.
     "player_hits": """
 WITH credited AS (
   SELECT d.report_code, d.fight_id, d.ts, d.target_id, d.source_id AS actor_id,
@@ -257,9 +213,6 @@ FROM credited c
 LEFT JOIN actors o
   ON o.report_code = c.report_code AND o.fight_id = c.fight_id AND o.actor_id = c.actor_id
 """,
-    # Each player's damage to each enemy type in each phase, over each report's pulls, each
-    # cut at its loss, as `player_hits` attributes it. A hit on a friendly target counts for no
-    # one. Keyed by name and server.
     "player_damage": """
 WITH phased AS (
   SELECT o.report_code, o.fight_id, o.ts, o.target_id, o.actor_id, o.damage, w.phase_id
@@ -281,20 +234,11 @@ WHERE t.actor_type = 'NPC' AND p.ts <= f.start_ms + r.reach_ms
 GROUP BY p.report_code, f.side, f.encounter_id, f.difficulty, pl.name, pl.server, p.phase_id,
          t.game_id
 """,
-    # A pull's item level: its players' mean, where the log gives one. Ours and the kills of
-    # other guilds are measured by this one formula (design
-    # `2026-12-21-lab-references-design.md` section 6).
     "pull_item_levels": """
 SELECT p.report_code, p.fight_id, avg(p.item_level) AS item_level
 FROM players p
 GROUP BY p.report_code, p.fight_id
 """,
-    # Every loaded kill of another guild a draw named, as `lab/comparable.py` chooses from it:
-    # the board's partition and guild, and the pull's own start, duration and item level,
-    # read as ours are. A kill whose players carry no item level cannot be placed, and is
-    # left out. Beside them, the kill's start as the board gave it, and the start of its
-    # guild's oldest kill on the board at its boss, difficulty, partition and size, NULL
-    # where no stored page names the guild there.
     "reference_pulls": """
 SELECT k.report_code, k.fight_id, f.encounter_id, f.difficulty, f.size, k.wcl_partition,
        k.guild_id, f.report_start_ms + f.start_ms AS kill_start_ms,
@@ -310,3 +254,101 @@ LEFT JOIN guild_first_kills g
 WHERE f.side = 'others' AND f.kill AND i.item_level IS NOT NULL
 """,
 }
+
+VIEW_NOTES: dict[str, str] = {
+    "caster_places": (
+        "Where each enemy stood as its cast ended, in hundredths of a yard, and which way it "
+        "faced, in radians from +x towards +y, from 0 up to a full turn: the log's `facing` is "
+        "hundredths of a radian the other way round, and past one turn at times "
+        '(`.claude/skills/wcl-api/references/events.md`, "Positions, and what the resource flag '
+        'adds"). Every cast has its row, its place NULL where the log gives none or gives its '
+        "target's."
+    ),
+    "wipe_summary": (
+        "One row per pull: its length, its roster deaths, those counted before the loss, the "
+        "loss's moment into the pull where it was lost, and why it was lost there: its fourth "
+        "death, or the wipe call before it."
+    ),
+    "death_detail": (
+        "Every roster death with its player, its killing ability's name and its moment, and how "
+        "long it took."
+    ),
+    "killing_abilities": (
+        "What killed, before each pull's loss, by kind. A fall names no ability, so falls are "
+        "counted in the row whose ability is NULL, beside any other unnamed death."
+    ),
+    "pooled_defensives": (
+        "Each saving tool's states over the deaths before each loss, keyed by the dying "
+        "player's name and server: an actor id holds within one report only. An external is "
+        "also keyed by its owner, the teammate who held it; own and consumable rows have no "
+        "owner and pool as before."
+    ),
+    "boss_pulls": (
+        "One row per pull for the comparison of nights: its summary, how far it got and the "
+        "phase it was in then (`pull_reach`), and the death it was lost at, where it was lost."
+    ),
+    "phase_openings": (
+        "When each phase first opened in each pull, from the pull's start. The boss page draws "
+        "a phase's rule at the median of these over the pulls that reached the phase."
+    ),
+    "counted_deaths": (
+        "Every death counted up to its pull's loss, with the player's name and server, which "
+        "key a player across reports, and whether one of their own defensives was ready and "
+        "unpressed at it: the death card's state, judged at load and only read here."
+    ),
+    "phase_visits": (
+        "Each window of a pull, with how long the pull had already lived in its phase when it "
+        "opened: a pull may come back to a phase, and a moment in a phase is the time lived in "
+        "it."
+    ),
+    "phase_deaths": (
+        "Every death counted up to its pull's loss, with the phase it came in, as the hits of "
+        "`target_damage` are given theirs, and how far into that phase, or into the pull where "
+        "no phase was open. No player: the measures count deaths, ours and another guild's, and "
+        "name no one."
+    ),
+    "player_pulls": (
+        "The pulls each player played in each report, keyed by name and server, since an actor "
+        "id holds within one report only, with the role of their latest pull whose spec the log "
+        "gave: `arg_max` passes over a NULL role (DuckDB 2.0.1, 2026-12-20)."
+    ),
+    "boss_adds": (
+        "Each add's life as the load judged it (`lab/adds.py`), with its pull and its name."
+    ),
+    "phase_time": (
+        "The time each pull spent in each phase up to its loss, or its end on a kill or a "
+        "reset: each window clipped at that moment. The reach no window covers is a row of its "
+        "own with no phase, as a whole pull is on a boss that names none."
+    ),
+    "target_damage": (
+        "Our damage to each enemy type in each phase of each pull, up to its loss: `amount` "
+        'plus `absorbed`, over the rows that are not a second attribution (wcl-api skill, "What '
+        'the damage-done stream sums to"). A hit is in the phase of the latest window opened at '
+        "or before it, the rule `domain/phase_windows.phase_at` reads; with no window, in none."
+    ),
+    "player_hits": (
+        "Every hit we dealt, and whose damage it is as Warcraft Logs attributes it: a player's "
+        "own and their pets', folded by `pet_owner`, plus the support they gave, less the "
+        "support given them or their pets, which is a row of its own with a negative amount. "
+        "Neither cut at a loss nor kept to the enemies: whatever reads it does both."
+    ),
+    "player_damage": (
+        "Each player's damage to each enemy type in each phase, over each report's pulls, each "
+        "cut at its loss, as `player_hits` attributes it. A hit on a friendly target counts for "
+        "no one. Keyed by name and server."
+    ),
+    "pull_item_levels": (
+        "A pull's item level: its players' mean, where the log gives one. Ours and the kills of "
+        "other guilds are measured by this one formula (design "
+        "`2026-12-21-lab-references-design.md` section 6)."
+    ),
+    "reference_pulls": (
+        "Every loaded kill of another guild a draw named, as `lab/comparable.py` chooses from "
+        "it: the board's partition and guild, and the pull's own start, duration and item "
+        "level, read as ours are. A kill whose players carry no item level cannot be placed, "
+        "and is left out. Beside them, the kill's start as the board gave it, and the start of "
+        "its guild's oldest kill on the board at its boss, difficulty, partition and size, NULL "
+        "where no stored page names the guild there."
+    ),
+}
+"""What each view holds, for whoever reads this file and for `lab query --schema`."""
```

In `src/wowperf/lab/mechanics/base.py`:

```diff
@@ -43,6 +43,8 @@ class Mechanic[Rule: MechanicRule, Facts](ABC):
     section 7): it asks for nothing, stores nothing, and has no pull a load could have missed,
     so its `version` tells no pull from another.
 
+    `view_notes` says what each of its views holds, by the view's name, for `lab query --schema`.
+
     `pages` is the folder of six templates and a style, all required: `night_section`,
     `night_method`, `night_tips`, `boss_section`, `boss_method` and `boss_level`
     (`.html.j2`), and `style.css`. Each template is given `section`, the mechanic's
@@ -60,6 +62,7 @@ class Mechanic[Rule: MechanicRule, Facts](ABC):
     pages: Path
     tables: Tables = {}
     views: Mapping[str, str] = {}
+    view_notes: Mapping[str, str] = {}
 
     @abstractmethod
     def rule_of(self, where: str, table: dict[str, Any]) -> Rule:
```

In `src/wowperf/lab/mechanics/eggs/tables.py`:

```diff
@@ -53,8 +53,6 @@ TABLES: dict[str, tuple[Column, ...]] = {
 }
 
 VIEWS: dict[str, str] = {
-    # Each stored egg with its pull's side, boss and difficulty, its carrier's name, NULL
-    # for an egg on the ground, and whether its hatch was read past Stage One's end.
     "egg_detail": """
 SELECT e.report_code, e.fight_id, f.side, f.encounter_id, f.difficulty, e.series,
        p.name AS carrier, e.applied_ms, e.pickup_ms, e.pickup_x, e.pickup_y, e.quarter,
@@ -68,9 +66,6 @@ LEFT JOIN eggs_hatched_after_stage_one h
   ON h.report_code = e.report_code AND h.fight_id = e.fight_id
  AND h.carrier_id = e.carrier_id AND h.applied_ms = e.applied_ms
 """,
-    # The adds of each type that arrived in each pull's first Stage One, the window the eggs
-    # are read in, by its loss: phase 1 opens it, an intermission never does, and the first
-    # such window of the pull is the one read (`judge.py`, `stage_one`).
     "stage_one_arrivals": """
 WITH first_stage AS (
   SELECT report_code, fight_id, arg_min(start_ms, seq) AS start_ms,
@@ -91,6 +86,19 @@ GROUP BY l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.game
 """,
 }
 
+VIEW_NOTES: dict[str, str] = {
+    "egg_detail": (
+        "Each stored egg with its pull's side, boss and difficulty, its carrier's name, NULL "
+        "for an egg on the ground, and whether its hatch was read past Stage One's end."
+    ),
+    "stage_one_arrivals": (
+        "The adds of each type that arrived in each pull's first Stage One, the window the eggs "
+        "are read in, by its loss: phase 1 opens it, an intermission never does, and the first "
+        "such window of the pull is the one read (`judge.py`, `stage_one`)."
+    ),
+}
+"""What each view holds, for whoever reads this file and for `lab query --schema`."""
+
 
 def debuff_rows(events: Iterable[Event], key: Row) -> list[Row]:
     return [
```

In `src/wowperf/lab/mechanics/eggs/mechanic.py`:

```diff
@@ -30,6 +30,7 @@ from wowperf.lab.mechanics.eggs.model import (
 from wowperf.lab.mechanics.eggs.rules import EggRule, egg_filter, egg_rule
 from wowperf.lab.mechanics.eggs.tables import (
     TABLES,
+    VIEW_NOTES,
     VIEWS,
     debuff_rows,
     egg_rows,
@@ -53,6 +54,7 @@ class Eggs(Mechanic[EggRule, EggRows]):
     pages = Path(__file__).parent / "pages"
     tables = TABLES
     views = VIEWS
+    view_notes = VIEW_NOTES
 
     def rule_of(self, where: str, table: dict[str, Any]) -> EggRule:
         return egg_rule(where, table)
```

- [ ] **Step 4: Write the query module**

Create `src/wowperf/lab/query.py`:

```python
# ABOUTME: One read-only question to the lab's base: a single SELECT, its rows printed or written.
# ABOUTME: Also what the base holds, table by table and view by view, for whoever writes it.

from pathlib import Path
from typing import Any, NamedTuple

import duckdb

from wowperf.lab import mechanics
from wowperf.lab.database import Column, Connection
from wowperf.lab.store import POSITIONS_NOTE, StoreError
from wowperf.lab.views import VIEW_NOTES

FORMATS = {
    ".csv": "FORMAT csv, HEADER", ".json": "FORMAT json, ARRAY", ".parquet": "FORMAT parquet",
}
"""How an answer is written, by the extension of its file."""


class QueryRefused(StoreError):
    """A statement `lab query` does not run, or one the base could not answer."""


class Answer(NamedTuple):
    """The first rows of an answer, and whether it held more."""

    columns: tuple[str, ...]
    rows: list[tuple[Any, ...]]
    cut: bool


class Written(NamedTuple):
    """An answer written whole to a file: how many rows, and its columns."""

    rows: int
    columns: tuple[Column, ...]


class Relation(NamedTuple):
    """One table or one view of the base. `note` is empty for a table."""

    name: str
    is_view: bool
    note: str
    columns: tuple[Column, ...]


def one_select(sql: str) -> str:
    """The statement, or a `QueryRefused`: it takes one, and it only reads.

    DuckDB's own parser says so, and no base is open yet. It counts as a `SELECT` what only
    reads: `FROM fights`, `WITH`, `VALUES`, `DESCRIBE` and `SUMMARIZE` too.
    """
    try:
        statements = duckdb.extract_statements(sql)
    except duckdb.Error as error:
        raise QueryRefused(str(error)) from error
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise QueryRefused("lab query runs one statement, a SELECT or a WITH that reads")
    return sql


def file_format(out: Path) -> str:
    """How to write this file, or a `QueryRefused` naming the extensions there are."""
    try:
        return FORMATS[out.suffix.lower()]
    except KeyError:
        raise QueryRefused(f"{out} must end in one of {', '.join(FORMATS)}") from None


def read_answer(con: Connection, sql: str, limit: int) -> Answer:
    """The first `limit` rows of one statement's answer."""
    try:
        cursor = con.execute(sql)
        rows = cursor.fetchmany(limit + 1)
    except duckdb.Error as error:
        raise QueryRefused(str(error)) from error
    names = tuple(column[0] for column in cursor.description or ())
    return Answer(names, rows[:limit], len(rows) > limit)


def write_answer(con: Connection, sql: str, out: Path) -> Written:
    """Write one statement's whole answer to a file, in the format its extension names."""
    options = file_format(out)
    target = out.as_posix().replace("'", "''")
    try:
        # DuckDB finds `answer` by its Python name, so the statement is never pasted into another
        # one, where a comment or a semicolon ending it would take the rest.
        answer = con.sql(sql)
        copied = con.execute(f"COPY (FROM answer) TO '{target}' ({options})").fetchone()
    except duckdb.Error as error:
        raise QueryRefused(str(error)) from error
    kinds = [str(kind) for kind in answer.types]
    return Written(
        copied[0] if copied else 0, tuple(zip(answer.columns, kinds, strict=True))
    )


def view_notes() -> dict[str, str]:
    """What each view of the lab holds, the mechanics' views included."""
    notes = {"positions": POSITIONS_NOTE, **VIEW_NOTES}
    for mechanic in mechanics.MECHANICS:
        notes.update(mechanic.view_notes)
    return notes


def relations(con: Connection) -> tuple[Relation, ...]:
    """Every table, then every view, by name, with its columns in their order."""
    notes = view_notes()
    columns: dict[str, list[Column]] = {}
    for name, column, kind in con.execute(
        "SELECT table_name, column_name, data_type FROM information_schema.columns "
        "WHERE table_schema = 'main' ORDER BY table_name, ordinal_position"
    ).fetchall():
        columns.setdefault(name, []).append((column, kind))
    return tuple(
        Relation(name, name in notes, notes.get(name, ""), tuple(columns[name]))
        for name in sorted(columns, key=lambda name: (name in notes, name))
    )
```

- [ ] **Step 5: Run the tests, the lint and the types**

Run: `uv run pytest tests/lab/test_query.py tests/lab/test_views.py tests/lab/test_falls.py tests/lab/mechanics -n auto --dist worksteal`, then `uv run ruff check .`, then `uv run mypy`
Expected: every test passes, `All checks passed!`, `Success: no issues found`.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/lab/query.py src/wowperf/lab/store.py src/wowperf/lab/views.py src/wowperf/lab/mechanics/base.py src/wowperf/lab/mechanics/eggs/tables.py src/wowperf/lab/mechanics/eggs/mechanic.py tests/lab/test_query.py
```

```bash
git commit -F - <<'EOF'
Answer one read-only statement over the lab's base

Another repository described the base's tables by hand and opened the file
itself. The description of each view was a comment, which no command could
print: it is now data beside the view.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
EOF
```

### Task 3: The command `lab query`

**Files:**
- Modify: `src/wowperf/cli.py`
- Modify: `CLAUDE.md`
- Modify: `.claude/rules/lab.md`
- Modify: `README.md`
- Modify: `docs/how-it-works.md`
- Test: `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: everything task 2 produces; `open_reading`; `DEFAULT_LAB_DIR` and `LAB_DATABASE` of `cli.py`.
- Produces: `wowperf lab query [SQL] [--file FILE] [--schema] [--out FILE] [--limit N] [--data-dir DIR]`; in the tests, `query(tmp_path, *asked)`, which tasks 7 and 8 use.

- [ ] **Step 1: Write the failing tests**

In `tests/lab/test_lab_cli.py`:

```diff
@@ -2202,3 +2202,95 @@ def test_a_draw_whose_every_kill_holds_its_streams_says_nothing_of_them(
     assert result.exit_code == 0, result.stderr
     assert "without buffs" not in result.stdout + result.stderr
     assert "without the places" not in result.stdout + result.stderr
+
+
+def query(tmp_path: Path, *asked: str) -> Any:
+    return runner.invoke(app, ["lab", "query", *asked, "--data-dir", str(tmp_path)])
+
+
+def test_query_prints_an_answer_as_csv_without_touching_the_network(
+    lab_api: LabApi, tmp_path: Path
+) -> None:
+    loaded_lab(tmp_path)
+    lab_api.calls.clear()
+
+    result = query(
+        tmp_path, "SELECT fight_id, boss_name, NULL AS nothing, 'a,b' AS pair FROM fights"
+    )
+
+    assert result.exit_code == 0, result.stderr
+    assert result.stdout == 'fight_id,boss_name,nothing,pair\n22,The Twin Fangs,NULL,"a,b"\n'
+    assert result.stderr == ""
+    assert lab_api.calls == []
+
+
+def test_query_cuts_a_long_answer_and_says_so_apart_from_the_rows(tmp_path: Path) -> None:
+    loaded_lab(tmp_path)
+
+    result = query(tmp_path, "SELECT * FROM range(5) ORDER BY 1", "--limit", "2")
+
+    assert result.stdout == "range\n0\n1\n"
+    assert "only the first 2 rows are printed" in result.stderr
+
+
+def test_query_writes_the_whole_answer_whatever_the_limit(tmp_path: Path) -> None:
+    loaded_lab(tmp_path)
+    out = tmp_path / "answer.csv"
+
+    result = query(tmp_path, "SELECT * FROM range(5) ORDER BY 1", "--limit", "2", "--out", str(out))
+
+    assert result.exit_code == 0, result.stderr
+    assert result.stdout.splitlines() == [f"5 rows written to {out}", "range BIGINT"]
+    assert out.read_text(encoding="utf-8").splitlines() == ["range", "0", "1", "2", "3", "4"]
+
+
+def test_query_reads_its_statement_from_a_file(tmp_path: Path) -> None:
+    loaded_lab(tmp_path)
+    asked = tmp_path / "asked.sql"
+    asked.write_text("SELECT fight_id\nFROM fights -- ours\n", encoding="utf-8")
+
+    assert query(tmp_path, "--file", str(asked)).stdout == "fight_id\n22\n"
+
+
+def test_query_prints_the_schema_with_each_view_s_note(tmp_path: Path) -> None:
+    loaded_lab(tmp_path)
+
+    lines = query(tmp_path, "--schema").stdout.splitlines()
+
+    fights = lines.index("table fights")
+    assert lines[fights + 1].startswith("  report_code VARCHAR, fight_id INTEGER, side VARCHAR")
+    places = lines.index("view caster_places")
+    assert lines[places + 1].startswith("  Where each enemy stood as its cast ended")
+    assert lines[places + 2].startswith("  report_code VARCHAR, fight_id INTEGER, seq INTEGER")
+
+
+@pytest.mark.parametrize(
+    "asked", [(), ("SELECT 1", "--schema"), ("SELECT 1", "--file", "asked.sql")]
+)
+def test_query_takes_one_question(tmp_path: Path, asked: tuple[str, ...]) -> None:
+    result = query(tmp_path, *asked)
+
+    assert result.exit_code == 2
+    assert "give one statement, or --file, or --schema" in plain(result.stderr)
+
+
+def test_query_refuses_a_change_before_it_looks_for_the_base(tmp_path: Path) -> None:
+    result = query(tmp_path / "none", "DELETE FROM fights")
+
+    assert result.exit_code == 1
+    assert "one statement, a SELECT or a WITH" in result.stderr
+
+
+def test_query_refuses_a_file_of_another_kind_before_it_looks_for_the_base(tmp_path: Path) -> None:
+    result = query(tmp_path / "none", "SELECT 1", "--out", "answer.xlsx")
+
+    assert result.exit_code == 1
+    assert ".csv, .json, .parquet" in result.stderr
+
+
+def test_query_without_a_database_says_how_to_make_one(tmp_path: Path) -> None:
+    result = query(tmp_path, "SELECT 1")
+
+    assert result.exit_code == 1
+    assert "There is no lab database" in result.stderr
+    assert "wowperf lab provision" in result.stderr
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_lab_cli.py -k query -n 4`
Expected: exit code 2, `No such command 'query'`.

- [ ] **Step 3: Write the command**

In `src/wowperf/cli.py`:

```diff
@@ -1,6 +1,7 @@
 # ABOUTME: Command-line entry point; the driving adapter that wires ports to implementations.
 # ABOUTME: Holds no analysis logic, only construction, argument handling and output.
 
+import csv
 import functools
 import json
 import os
@@ -148,9 +149,16 @@ from wowperf.lab.plan import write_plan_draft
 from wowperf.lab.player import write_player_page
 from wowperf.lab.provision import DEFAULT_RESERVE, provision_report
 from wowperf.lab.purge import Held, purge, read_holdings
+from wowperf.lab.query import (
+    file_format,
+    one_select,
+    read_answer,
+    relations,
+    write_answer,
+)
 from wowperf.lab.raw_store import SIDES, DamagedRawFile, NotInRawStore, RawStore, Side
 from wowperf.lab.references import ReferencesOutcome, draw_references, our_point_in
-from wowperf.lab.store import LoadSummary, StoreError, load_into, windows_held
+from wowperf.lab.store import LoadSummary, StoreError, load_into, open_reading, windows_held
 from wowperf.urls import CharacterRef, parse_character_url, parse_report_url
 
 app = typer.Typer(help="Analyse World of Warcraft logs and report what to improve.")
@@ -3534,6 +3542,77 @@ def _their_holding(held: Held) -> str:
     )
 
 
+@lab_app.command("query")
+def lab_query(
+    sql: str | None = typer.Argument(None, help="One statement, a SELECT or a WITH that reads"),
+    file: Path | None = typer.Option(None, "--file", help="Read the statement from this file"),
+    schema: bool = typer.Option(
+        False, "--schema", help="Print every table and view with its columns instead"
+    ),
+    out: Path | None = typer.Option(
+        None, "--out", help="Write the whole answer to this file: .csv, .json or .parquet"
+    ),
+    limit: int = typer.Option(200, "--limit", min=1, help="How many rows to print"),
+    data_dir: Path = typer.Option(
+        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
+    ),
+) -> None:
+    """Ask the lab's base one question, read-only, and print the answer as CSV. A figure read
+    this way is exploratory: no test holds it.
+
+    Offline: spends nothing.
+    """
+    for stream in (sys.stdout, sys.stderr):
+        if hasattr(stream, "reconfigure"):
+            stream.reconfigure(encoding="utf-8")
+
+    if sum((sql is not None, file is not None, schema)) != 1:
+        raise typer.BadParameter("give one statement, or --file, or --schema")
+    try:
+        if file is not None:
+            sql = file.read_text(encoding="utf-8-sig")
+        # Whatever can be refused without the base is, before it is opened.
+        if sql is not None:
+            sql = one_select(sql)
+        if out is not None:
+            file_format(out)
+        con = open_reading(data_dir / LAB_DATABASE)
+        try:
+            if sql is None:
+                held = relations(con)
+            elif out is None:
+                answer = read_answer(con, sql, limit)
+            else:
+                written = write_answer(con, sql, out)
+        finally:
+            con.close()
+    except (ValueError, OSError, StoreError) as error:
+        typer.echo(str(error), err=True)
+        raise typer.Exit(1) from error
+
+    if sql is None:
+        for relation in held:
+            typer.echo(f"{'view' if relation.is_view else 'table'} {relation.name}")
+            if relation.note:
+                typer.echo(f"  {relation.note}")
+            typer.echo(f"  {', '.join(f'{name} {kind}' for name, kind in relation.columns)}")
+    elif out is None:
+        lines = csv.writer(sys.stdout, lineterminator="\n")
+        lines.writerow(answer.columns)
+        lines.writerows(
+            ["NULL" if value is None else value for value in row] for row in answer.rows
+        )
+        if answer.cut:
+            typer.echo(
+                f"only the first {limit} rows are printed; --limit prints more, and --out FILE "
+                "writes them all",
+                err=True,
+            )
+    else:
+        typer.echo(f"{written.rows} row{'' if written.rows == 1 else 's'} written to {out}")
+        typer.echo(", ".join(f"{name} {kind}" for name, kind in written.columns))
+
+
 @lab_app.command("compress")
 def lab_compress(
     yes: bool = typer.Option(
```

- [ ] **Step 4: Document it, and make room in CLAUDE.md**

`CLAUDE.md` is one byte under its limit. What a page's script may do moves word for word to `.claude/rules/lab.md`, which leaves 23,426 bytes with the new row.

In `CLAUDE.md`:

```diff
@@ -98,7 +98,7 @@ table says otherwise:
 | Page language | English | French |
 | Boss knowledge | none | in the component's own data files, one per boss, under `data/lab/bosses/` |
 | A figure comes from tested code | always | always, or the figure carries the badge `exploratory` |
-| The page's script | shows, hides and highlights, and shows, hides and positions pre-rendered tooltips, which start hidden; the page hides nothing else before it runs | shows, hides and positions pre-rendered tooltips, which start hidden (design §8.2); on a night page it also shows one of three views, one death's card, and the deaths that fit what is chosen, none of them hidden before it runs, and in the timeline one pull, one scope and one source of those drawn with the legend that fits, and when asked the kills' line and the boss's spells, and on a card the way back to it, which alone start hidden, widening and sliding its band by two numbers, highlights the link returned to, scrolls to it or to the card, and rewrites the page's own address (`replaceState`), on a death card lights the point and the bar a row names and, on a click on the curve or at a row's address, opens the folded list, scrolls to the row and marks it, a click leaving the address the card's, and on the page of a night being followed reads that page's own file again; `tests/lab/page_rules.py` holds the lab's pages to the rest |
+| The page's script | shows, hides and highlights, and shows, hides and positions pre-rendered tooltips, which start hidden; the page hides nothing else before it runs | what `.claude/rules/lab.md` lists under "What a page's script may do"; `tests/lab/page_rules.py` holds the lab's pages to the rest |
 
 The core never imports the lab. `src/wowperf/cli.py`, the composition root, is the one module
 outside `src/wowperf/lab/` that may, to register its commands. DuckDB is imported under
@@ -152,6 +152,7 @@ the bands and the raider's page — and each of its commands in full, is in `.cl
 | `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights and against the kills of other guilds, as `boss-<encounter>-<difficulty>.html` under `--out`; offline |
 | `uv run wowperf lab player <name> [--boss ID] [--night REPORT] [--data-dir DIR] [--out DIR]` | Write one raider's page at a boss, beside the players of their specialisation in the kills, as `<name>-<encounter>.html` and `<name>-<encounter>.measures.json` under `--out`'s `players/`; offline |
 | `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board, `--count` of them (default 50), and fetch each into the raw store as another guild's; spends quota, leaving `--reserve` unspent |
+| `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--data-dir DIR]` | Ask the lab's base one `SELECT`, read-only, and print or write the answer; the one door to it from outside this repository; offline |
 | `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Gzip the raw store's large streams still in plain JSON; only counts without `--yes` |
 | `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the lab holds of other guilds, at one boss or at every one; without `--yes` it only counts what would go; for good; offline |
 
```

In `.claude/rules/lab.md`:

```diff
@@ -175,6 +175,18 @@ what others gave differs between the two nights. An earlier night's rate is read
 `notes/players/<name>-<code>-<encounter>.toml` beside the database (`player_notes.py`), follows the rules of a
 night's, is drafted by the `drafting-a-player-note` skill, and is refused when it names another raider of ours.
 
+## What a page's script may do
+
+It shows, hides and positions pre-rendered tooltips, which start hidden (design §8.2); on a night page it also shows one of three views, one death's card, and the deaths that fit what is chosen, none of them hidden before it runs, and in the timeline one pull, one scope and one source of those drawn with the legend that fits, and when asked the kills' line and the boss's spells, and on a card the way back to it, which alone start hidden, widening and sliding its band by two numbers, highlights the link returned to, scrolls to it or to the card, and rewrites the page's own address (`replaceState`), on a death card lights the point and the bar a row names and, on a click on the curve or at a row's address, opens the folded list, scrolls to the row and marks it, a click leaving the address the card's, and on the page of a night being followed reads that page's own file again. `tests/lab/page_rules.py` holds the lab's pages to the rest.
+
+## Asking the base a question
+
+`lab query` (`query.py`) is how anything outside this repository reads the base: `raid-strats` does. It opens the
+file to read alone, checks the schema version, and holds it for one statement. A load and a question each wait for
+the other, up to `WAIT_SECONDS` (`store.py`). A figure read through it is `exploratory`: a question asked again and
+again becomes a tested view. Each view says what it holds in `VIEW_NOTES`, or in its mechanic's `view_notes`, which
+`--schema` prints.
+
 ## The commands, in full
 
 | Command | Role |
@@ -188,6 +200,7 @@ night's, is drafted by the `drafting-a-player-note` skill, and is refused when i
 | `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss and how fast, each player's deaths and each add type's waves over the latest four nights, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night, and on one whose file holds a `[doomscale]` how many of those eggs were taken and delivered; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab player <name> [--boss ID] [--night REPORT] [--data-dir DIR] [--out DIR]` | Write one raider's page at a boss, in French and for them to read, from the raid lab's database: what other players gave them, their damage by phase and by target, and their cycle, which is their spells by the minute, their damage cooldowns, the time without a cast and what they keep up on enemies and on themself, over that night and the two before it, beside the players of their specialisation in the kills of other guilds nearest that night's item level; then their survival, which is their deaths before each loss, what they had left at each death of that night, their defensives, and how often each ability the night page measures touches them and finds them already hurt, the deaths and the hits beside the others of their role in the raid and beside the players of that role in those kills; then how they move, which is their time without a cast spent running or standing, and the moments where they run well beyond those players of their specialisation, or are thrown or leap where few of those are, on both halves of the night's pulls, a tank beside the tanks the same enemy strikes, each with what is cast then, whom they fight before and after, its map with the bosses and how many of the raid move apart from their own peers then; it opens on the raider's note when `notes/players/` under `--data-dir` holds one, then on what became of the points of the validated note of their night before, and on the few measures with a good way to move, each with a verdict against that night, the earlier nights read at this one's moments; damage a second is read beside those who received the same as they did, Power Infusion first, and where fewer than three did the page says so instead; it names no other raider, guild, server or player; `<name>` is `Name`, or `Name-Server` where two servers share it; the boss and the night default to those of their latest pull, and a healer's page has no damage; a pull of that night at another difficulty than their first is left out, and said; writes `<name>-<encounter>.html` and `<name>-<encounter>.measures.json`, the name in lower case with its accents kept, under `--out`'s `players/` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each into the raid lab's raw store as another guild's, with its buffs, its debuffs on enemies and its enemy casters' places as ours have them, and without aura tables, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, unless it lacks one of those streams, which is then fetched alone, or nothing there says when it ended, and it is then fetched whole again, and no guild, server or player is named |
+| `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--data-dir DIR]` | Ask the raid lab's database one question, a single `SELECT` or `WITH` given as the argument or in `--file`, and print its answer as CSV on stdout, NULL written `NULL`, cut at `--limit` rows (default 200) with a line on stderr saying so; or write the whole of it to `--out`, as CSV, JSON or Parquet by the file's extension, and print how many rows and which columns; or, with `--schema`, print every table and every view with its columns, their types and what each view holds; anything but one statement that reads is refused before the database is opened; it waits up to a minute for a load to let go of the file, and changes nothing; a figure read this way is exploratory; offline, spends nothing |
 | `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Put under gzip the streams of the raid lab's raw store the lab keeps compressed (`COMPRESSED`, `raw_store.py`) and that are still there as plain JSON, ours and the other guilds': each file's own bytes, the plain one removed only once its compressed copy is on the disk and gives them back, so that a run stopped partway is finished by another; a plain file with an answer its compressed one lacks is left beside it and named, and the command exits 1; the lab reads either file, so nothing is loaded again, but a version of wowperf without this command sees none of these streams once compressed, and would fetch those pulls again, whether this command wrote them or `lab provision`, `lab follow` or `lab references` did, which write them compressed from the first; without `--yes` it only counts; run it while no other lab command is running; offline, spends nothing |
 | `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the raid lab holds of other guilds, at one boss or at every one: their kills, the draws of the kill boards and every row made from either, then write the database afresh so that it gives its space back; our nights, the notes, the plans and the pages already written stay; without `--yes` it only counts what would go; for good, since a kill fetched again spends quota, and a night's or a raider's note that quotes the kills is then refused; offline, spends nothing |
 
@@ -201,4 +214,4 @@ fetched for; `lab references` files each kill it draws as another guild's; `lab
 `lab plan`, and both for `lab night`.
 `lab provision`, `lab follow` and `lab references` print their spend broken down by operation, `lab load`
 reads only the lab's raw store, and none of `lab load`, `lab night`, `lab plan`, `lab boss`, `lab player`,
-`lab compress` and `lab purge` spends anything.
+`lab query`, `lab compress` and `lab purge` spends anything.
```

In `README.md`:

```diff
@@ -167,6 +167,7 @@ item level, and answers the recurring questions from it, offline. Its pages are
 | `lab boss <encounter>` | the database | one boss's page across your nights |
 | `lab player <name>` | the database, and the raider's note where there is one | one raider's page at a boss, and its measures as JSON |
 | `lab plan <url>` | the database | a draft plan of raid cooldowns, over no existing file |
+| `lab query "<sql>"` | the database | the answer to one `SELECT`, printed or written to a file |
 | `lab compress` | the raw store | the large streams still there as plain JSON, under gzip; it only counts them without `--yes` |
 | `lab purge` | the raw store and the database | nothing: it removes what the lab holds of other guilds, and only counts it without `--yes` |
 
```

In `docs/how-it-works.md`:

```diff
@@ -423,6 +423,7 @@ src/wowperf/
     ├── references.py      draws and fetches the kills of other guilds near our level — `lab references`
     ├── store.py           the DuckDB schema, and the loader that fills it from the raw store — `lab load`
     ├── views.py           the stored judgements counted and joined, never re-judged
+    ├── query.py           one read-only question to the database, and what it holds — `lab query`
     ├── night.py · boss.py · player.py · plan.py · compress.py · purge.py    the command each is named after
     ├── *_rows.py          what one block of a page reads from the database
     ├── *_model.py         that block's pure view model, every figure written out
@@ -505,6 +506,7 @@ The raid lab's commands sit under `wowperf lab`, and write their pages in French
 | `lab boss` | the database | one boss's page across our nights |
 | `lab player` | the database, and the raider's note where there is one | one raider's page at a boss + its measures as JSON |
 | `lab plan` | the database | a draft plan of raid cooldowns, over no existing file |
+| `lab query` | the database | the answer to one `SELECT`, printed or written to a file |
 | `lab compress` | the raw store | the large streams still there as plain JSON, under gzip |
 | `lab purge` | the raw store and the database | nothing: it removes what the lab holds of other guilds |
 
```

- [ ] **Step 5: Run the tests, the lint and the types**

Run: `uv run pytest tests/lab/test_lab_cli.py tests/test_claude_md.py tests/test_skills.py -n auto --dist worksteal`, then `uv run ruff check .`, then `uv run mypy`
Expected: every test passes, `All checks passed!`, `Success: no issues found`.

- [ ] **Step 6: Ask the real base the three questions of the design**

Read-only, on the owner's machine: `uv run wowperf lab query --schema`, then a pull's positions, a night's deaths, and the casts of Caustic Waves by side. Report how long each took. The trial's figures, inside one open connection, were 0.01 s each.

- [ ] **Step 7: Commit**

```bash
git add src/wowperf/cli.py CLAUDE.md .claude/rules/lab.md README.md docs/how-it-works.md tests/lab/test_lab_cli.py
```

```bash
git commit -F - <<'EOF'
Add lab query, the one way into the lab's base from outside

raid-strats opened the DuckDB file by its path, checked its schema with a copy
of ours and imported a private function of the command line. One command now
holds that contract, and holds the file for one statement only.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
EOF
```

- [ ] **Step 8: Run the whole suite, then hand the pull request to the owner**

Run: `uv run pytest -n auto --dist worksteal`
Expected: every test passes, with no warning. Push and open the pull request on the owner's word alone.

---

## Part B: the shared base (second pull request)

Cut `lab-export` from `main` once the first pull request is merged. Before task 4's last step the owner has made, in Cloudflare R2: two private buckets, one for the base and one for the live test; a token "Object Read & Write" and a token "Object Read only", both limited to these two buckets. The five settings of `.env.example` are filled in `.env` by the owner.

### Task 4: The bucket

**Built on 2026-12-28, and its gate passed the same day.** The code is the record: the reviews found five defects in the text below, all of them put right in `bucket.py`.

- No message repeats the client's own words, which hold the endpoint and the bucket's name.
- `BucketUnreachable` is kept for a request that got no whole answer, or a 429 or a 5xx; a refusal is a `BucketError`, of a listing as of a read.
- The `AWS_` variables that would move, unsign or add to a request are set aside.
- A setting that cannot be right is refused by its name; the client ends in a panic on some of them.
- `tests/lab/answering.py` is a server on this machine that answers what a test sets.

**Files:**
- Create: `src/wowperf/lab/bucket.py`
- Modify: `pyproject.toml`, `uv.lock`, `.env.example`
- Test: `tests/lab/test_bucket.py`, `tests/test_boundaries.py`

**Interfaces:**
- Consumes: `StoreError` of `lab/store.py`.
- Produces: `SETTINGS: tuple[str, ...]`, `BUCKET: str`; `BucketError(StoreError)`, `BucketUnreachable(BucketError)`; `Bucket(store)` with `read(name) -> bytes | None`, `write(name, content)`, `send(files: Mapping[str, Path])`, `fetch(files: Mapping[str, Path])`, `names(folder) -> list[str]`, `folders() -> list[str]`, `remove(names)`; `open_bucket(environ: Mapping[str, str]) -> Bucket | None`.

- [ ] **Step 1: Add the client**

Run: `uv add "obstore>=0.12.1"`
Expected: `pyproject.toml` and `uv.lock` change, and no other package is added.

In `pyproject.toml`:

```diff
@@ -9,6 +9,7 @@ dependencies = [
     "duckdb>=2.0.1",
     "httpx>=0.27",
     "jinja2>=3.1",
+    "obstore>=0.12.1",
     "pydantic>=2.7",
     "typer>=0.12",
 ]
```

- [ ] **Step 2: Write the failing tests**

Create `tests/lab/test_bucket.py`:

```python
# ABOUTME: Behaviour tests for the bucket: which settings name one, and how a refusal is said.
# ABOUTME: Its files in and out are held by the export's and the mirror's tests, over a folder.

from pathlib import Path

import pytest
from obstore.store import LocalStore

from wowperf.lab.bucket import SETTINGS, Bucket, BucketError, BucketUnreachable, open_bucket

NAMED = {name: f"value-of-{name}" for name in SETTINGS}


def test_no_setting_at_all_is_no_bucket() -> None:
    assert open_bucket({}) is None


def test_a_missing_setting_is_named_and_no_value_is_repeated() -> None:
    given = {name: value for name, value in NAMED.items() if name != "WOWPERF_R2_BUCKET"}

    with pytest.raises(BucketError) as refused:
        open_bucket(given)

    assert "lack WOWPERF_R2_BUCKET;" in str(refused.value)
    assert "value-of" not in str(refused.value)


def test_a_bucket_that_does_not_answer_is_told_apart_from_one_that_refuses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Port 9 discards: nothing listens there on a machine that runs these tests.
    monkeypatch.setattr("wowperf.lab.bucket.RETRIES", 0)
    settings = {**NAMED, "WOWPERF_R2_ENDPOINT": "https://127.0.0.1:9", "WOWPERF_R2_BUCKET": "lab"}
    bucket = open_bucket(settings)
    assert bucket is not None

    with pytest.raises(BucketUnreachable, match="did not answer") as refused:
        bucket.read("manifest.json")

    assert "value-of" not in str(refused.value)


def test_a_file_the_bucket_lacks_reads_as_none(tmp_path: Path) -> None:
    bucket = Bucket(LocalStore(str(tmp_path)))

    assert bucket.read("manifest.json") is None
    bucket.write("v1/manifest.json", b"{}")
    assert bucket.read("v1/manifest.json") == b"{}"
    assert (bucket.folders(), bucket.names("v1")) == (["v1"], ["v1/manifest.json"])


def test_a_file_gone_while_it_is_fetched_is_the_bucket_s_error(tmp_path: Path) -> None:
    bucket = Bucket(LocalStore(str(tmp_path)))

    with pytest.raises(BucketError, match="has just gone"):
        bucket.fetch({"v1/ours/a.parquet": tmp_path / "a.parquet"})
```

In `tests/test_boundaries.py`:

```diff
@@ -117,6 +117,10 @@ def test_duckdb_is_imported_under_the_lab_only() -> None:
     assert violations(SOURCE, ("duckdb",), exempt=(SOURCE / "lab",)) == []
 
 
+def test_the_bucket_s_client_is_imported_by_one_module() -> None:
+    assert violations(SOURCE, ("obstore",), exempt=(SOURCE / "lab" / "bucket.py",)) == []
+
+
 def mechanic_folders(mechanics: Path) -> list[Path]:
     """Each mechanic's package under `mechanics`; none at all is refused, as `violations` does."""
     folders = sorted(path.parent for path in mechanics.glob("*/__init__.py"))
```

- [ ] **Step 3: Run them and see them fail**

Run: `uv run pytest tests/lab/test_bucket.py`
Expected: `ModuleNotFoundError: No module named 'wowperf.lab.bucket'`.

- [ ] **Step 4: Write the bucket**

Create `src/wowperf/lab/bucket.py`:

```python
# ABOUTME: The private bucket the lab's base is shared through: its settings, and files in and out.
# ABOUTME: It knows no table and no report: what goes in it, and where, is `share.py`'s to say.

from collections.abc import Callable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path
from typing import TYPE_CHECKING

import obstore
from obstore.exceptions import (
    BaseError,
    GenericError,
    PermissionDeniedError,
    UnauthenticatedError,
)
from obstore.store import ObjectStore, S3Store

from wowperf.lab.store import StoreError

if TYPE_CHECKING:
    # Told to the type checker alone: obstore 0.12.1 has no such name at run time.
    from obstore.store import S3Credential

ENDPOINT = "WOWPERF_R2_ENDPOINT"
BUCKET = "WOWPERF_R2_BUCKET"
KEY_ID = "WOWPERF_R2_ACCESS_KEY_ID"
SECRET = "WOWPERF_R2_SECRET_ACCESS_KEY"
SETTINGS = (ENDPOINT, BUCKET, KEY_ID, SECRET)

AT_ONCE = 8
"""How many files go or come at the same time: a night is some thirty, most of them small."""

RETRIES = 3
"""How many times a request the bucket does not answer is asked again."""


class BucketError(StoreError):
    """The bucket cannot be used as it is set up, or refused what was asked of it."""


class BucketUnreachable(BucketError):
    """The bucket did not answer, as with no connection. What was read of it before still holds."""


@contextmanager
def _asked(what: str) -> Iterator[None]:
    """Say a refusal of the bucket in the lab's words. Only the first line of the client's own is
    kept: the rest is its internals."""
    try:
        yield
    except (PermissionDeniedError, UnauthenticatedError) as error:
        raise BucketError(
            f"The bucket refused to {what}: its token may only read, be revoked, or be for "
            f"another bucket ({KEY_ID}, {SECRET}, {BUCKET})"
        ) from error
    except FileNotFoundError as error:
        raise BucketError(
            f"The bucket could not {what}: it is not there, or a file of it has just gone "
            f"({BUCKET}, {ENDPOINT})"
        ) from error
    except GenericError as error:
        said = str(error).partition("\n")[0]
        raise BucketUnreachable(f"The bucket did not answer, asked to {what}: {said}") from error
    except BaseError as error:
        said = str(error).partition("\n")[0]
        raise BucketError(f"The bucket could not {what}: {said}") from error


class Bucket:
    """Files under names, in a bucket or, in the tests, in a folder: the same calls reach both."""

    def __init__(self, store: ObjectStore) -> None:
        self._store = store

    def read(self, name: str) -> bytes | None:
        """One file's content, or None where the bucket holds none of that name."""
        with _asked(f"read {name}"):
            try:
                return bytes(obstore.get(self._store, name).bytes())
            except FileNotFoundError:
                return None

    def write(self, name: str, content: bytes) -> None:
        with _asked(f"write {name}"):
            obstore.put(self._store, name, content)

    def send(self, files: Mapping[str, Path]) -> None:
        """Write each local file under its name; the first refusal stops the lot."""

        def one(name: str) -> None:
            with _asked(f"write {name}"):
                obstore.put(self._store, name, files[name])

        self._each(one, list(files))

    def fetch(self, files: Mapping[str, Path]) -> None:
        """Write each named file of the bucket to its local path, whose folder exists."""

        def one(name: str) -> None:
            with _asked(f"read {name}"):
                content = bytes(obstore.get(self._store, name).bytes())
            files[name].write_bytes(content)

        self._each(one, list(files))

    @staticmethod
    def _each(one: Callable[[str], None], names: Sequence[str]) -> None:
        with ThreadPoolExecutor(AT_ONCE) as pool:
            for _ in pool.map(one, names):
                pass

    def names(self, folder: str) -> list[str]:
        """Every file under a folder, at any depth."""
        with _asked(f"list {folder}"):
            return [entry["path"] for page in obstore.list(self._store, folder) for entry in page]

    def folders(self) -> list[str]:
        """The folders at the top of the bucket."""
        with _asked("list its folders"):
            return sorted(obstore.list_with_delimiter(self._store)["common_prefixes"])

    def remove(self, names: Sequence[str]) -> None:
        with _asked("remove files"):
            if names:
                obstore.delete(self._store, names)


def open_bucket(environ: Mapping[str, str]) -> Bucket | None:
    """The bucket the settings name, None where none of them is set, or a `BucketError` naming
    those that are missing. No value is ever repeated in a message."""
    missing = [name for name in SETTINGS if not environ.get(name)]
    if len(missing) == len(SETTINGS):
        return None
    if missing:
        raise BucketError(f"The bucket's settings lack {', '.join(missing)}; see .env.example")

    # Given by a provider and not as arguments: the client would add to those an
    # AWS_SESSION_TOKEN found in the environment, another account's (obstore 0.12.1, 2026-12-28).
    def credentials() -> "S3Credential":
        return {
            "access_key_id": environ[KEY_ID],
            "secret_access_key": environ[SECRET],
            "token": None,
            "expires_at": None,
        }

    return Bucket(
        S3Store(
            environ[BUCKET],
            endpoint=environ[ENDPOINT],
            region="auto",
            credential_provider=credentials,
            retry_config={"max_retries": RETRIES, "retry_timeout": timedelta(seconds=30)},
        )
    )
```

- [ ] **Step 5: Name the settings**

In `.env.example`:

```diff
@@ -25,6 +25,19 @@ WCL_CLIENT_SECRET=
 # WOWPERF_TIMEOUT_RETRIES=2
 # WOWPERF_TIMEOUT_PAUSE_SECONDS=30
 
+# The private Cloudflare R2 bucket the raid lab's base is shared through. All four or none: without
+# them `lab query` reads the local base alone. An officer is given a token that only reads; whoever
+# runs `lab export` or `lab purge` needs one that writes. The endpoint is
+# https://<account id>.r2.cloudflarestorage.com, as Cloudflare shows it beside the token.
+
+WOWPERF_R2_ENDPOINT=
+WOWPERF_R2_BUCKET=
+WOWPERF_R2_ACCESS_KEY_ID=
+WOWPERF_R2_SECRET_ACCESS_KEY=
+
+# A second bucket, empty, for the end-to-end test of the sharing alone: it removes what it finds.
+WOWPERF_E2E_R2_BUCKET=
+
 # The subjects the end-to-end suite runs against. `uv run pytest` ignores these;
 # only `uv run pytest -m e2e` reads them, and it fails with instructions rather
 # than guessing when they are unset.
```

- [ ] **Step 6: Run the tests, the lint and the types**

Run: `uv run pytest tests/lab/test_bucket.py tests/test_boundaries.py`, then `uv run ruff check .`, then `uv run mypy`
Expected: every test passes, `All checks passed!`, `Success: no issues found`.

- [ ] **Step 7: Commit**

```bash
git add src/wowperf/lab/bucket.py pyproject.toml uv.lock .env.example tests/lab/test_bucket.py tests/test_boundaries.py
```

```bash
git commit -F - <<'EOF'
Reach a private bucket for the lab's base

The purge of other guilds' kills must remove files from it, and DuckDB does so
only as a side effect of overwriting a folder. obstore has a call for it,
brings in no package the project lacks, and gives a folder the same calls, so
the tests run the real client.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
EOF
```

- [ ] **Step 8: GATE: check the real bucket before going on**

Nothing of the lab is sent: twenty megabytes of noise, in the test bucket. Save this outside the repository as `gate.py` and run it from the repository's root with `uv run python <path>/gate.py`:

```python
import os
import time
from pathlib import Path

from wowperf.adapters.config.dotenv import apply_dotenv
from wowperf.lab.bucket import BUCKET, BucketError, open_bucket

apply_dotenv(Path.cwd() / ".env", os.environ)
os.environ[BUCKET] = os.environ["WOWPERF_E2E_R2_BUCKET"]
bucket = open_bucket(os.environ)
assert bucket is not None
noise, name = os.urandom(20_000_000), "gate/noise.bin"
print("folders:", bucket.folders())
try:
    started = time.monotonic()
    bucket.write(name, noise)
    print(f"written in {time.monotonic() - started:.1f} s")
except BucketError as refused:
    print("write refused:", refused)
else:
    started = time.monotonic()
    assert bucket.read(name) == noise
    print(f"read back whole in {time.monotonic() - started:.1f} s")
    bucket.remove([name])
    assert bucket.read(name) is None
    print("removed")
```

With the writing token, expected: `written`, `read back whole`, `removed`. The owner then runs it in a terminal of their own with the reading token's two values in the environment, which come before `.env`: `write refused`. **If the writing token cannot remove, stop:** the purge depends on it, and the token's permission is the owner's to change. Tell the owner the figures.

### Task 5: Export and withdrawal

The order is the safety: files, then the manifest that names them, then the sweep of what nothing names. A withdrawal writes its manifest first and removes after. Whatever stops in between, the next run finishes.

**Files:**
- Create: `src/wowperf/lab/share.py`
- Create: `tests/lab/two_sides.py`, out of `tests/lab/test_purge.py`
- Modify: `tests/lab/test_purge.py`
- Test: `tests/lab/test_share.py`

**Interfaces:**
- Consumes: `Bucket`, `BucketError` (task 4); `open_reading` (task 1); `declared_tables()`, `BOARD_TABLES`, `SCHEMA_VERSION` of `store.py`; `holds(con, tables)` of `database.py`.
- Produces: `Shared`, `SharedBoard`, `Manifest` (`.reports`, `.board`, `.written_at`, `.theirs(encounter_id=None)`), `Exported(ours, others, size, withdrawn)`; `MANIFEST: str`; `version_folder(version: int) -> str`; `versions(bucket) -> tuple[int, ...]`; `read_manifest(bucket, version: int) -> Manifest | None`; `export(con, bucket, *, only=(), ours_only=False, say=...) -> tuple[Exported, Manifest]`; `shared_kills(bucket, encounter_id=None) -> int`; `finish_withdrawal(bucket) -> None`; `withdraw(bucket, encounter_id=None) -> int`. In the tests, `build_two_sides(root: Path) -> Path`, `TWINS`, `ULATEK`, `BOTH`, `ONE`.

- [ ] **Step 1: Move the small lab of two sides to its own file**

Create `tests/lab/two_sides.py`:

```python
# ABOUTME: A small lab of two bosses on both sides: our two pulls, and three kills of two reports.
# ABOUTME: Raw store, board draws and database, for what tells ours from the other guilds'.

from datetime import UTC, datetime
from pathlib import Path

from tests.lab.boards import board_page, board_row, zone_payload
from tests.lab.fixture import CODE, LabApi, provisioned
from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY, KILL_BOARD_QUERY
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawEntry, RawStore
from wowperf.lab.store import load_into

TWINS, ULATEK = 3421, 3492
"""The bosses of the fixture's fights 22 and 30."""
BOTH, ONE = "refkillA", "refkillB"
"""Two reports of other guilds: the first holds a kill of each boss, the second one of the twins."""


def drawn(store: RawStore, encounter_id: int) -> None:
    """One draw of a boss's kill board, naming the kills of the two reports, and its zone."""
    when = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
    variables = {
        "encounterId": encounter_id, "difficulty": 4, "partition": 2, "bracket": 6, "page": 1,
    }
    rows = [board_row(BOTH, 1, 701.0, 1_000), board_row(ONE, 2, 701.0, 2_000)]
    page = RawEntry(KILL_BOARD_QUERY, variables, board_page(rows, more=False), when.isoformat())
    store.save_draw(encounter_id, 4, when, "bracket-6", [page])
    payload = zone_payload()
    payload["worldData"]["encounter"]["id"] = encounter_id
    zone = RawEntry(
        ENCOUNTER_ZONE_QUERY, {"encounterId": encounter_id}, payload, when.isoformat()
    )
    store.save_draw(encounter_id, 4, when, "EncounterZone", [zone])


def their_report(store: RawStore, code: str, fight_ids: tuple[int, ...]) -> None:
    provision_report(
        LabApi().client(), store, code, fight_ids=fight_ids, side="others", sleep=lambda _: None,
    )


def build_two_sides(root: Path) -> Path:
    """Our two pulls, then a draw of each boss and the three kills of two reports, all loaded."""
    store = provisioned(root / "raw", fight_ids=(22, 30))
    drawn(store, TWINS)
    drawn(store, ULATEK)
    their_report(store, BOTH, (22, 30))
    their_report(store, ONE, (22,))
    load_into(root / "lab.duckdb", store, "ours", CODE)
    for code in (BOTH, ONE):
        load_into(root / "lab.duckdb", store, "others", code)
    return root
```

In `tests/lab/test_purge.py`:

```diff
@@ -6,21 +6,19 @@ import os
 import shutil
 from collections.abc import Iterator
 from contextlib import contextmanager
-from datetime import UTC, datetime
 from pathlib import Path
 from typing import Any
 
 import duckdb
 import pytest
 
-from tests.lab.boards import board_page, board_row, zone_payload
-from tests.lab.fixture import CODE, LabApi, provisioned
+from tests.lab.fixture import CODE
 from tests.lab.holding import held
-from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY, FIGHTS_QUERY, KILL_BOARD_QUERY
+from tests.lab.two_sides import BOTH, ONE, TWINS, ULATEK, build_two_sides, their_report
+from wowperf.adapters.wcl.queries import FIGHTS_QUERY
 from wowperf.lab.night import write_night_page
-from wowperf.lab.provision import provision_report
 from wowperf.lab.purge import Held, purge, read_holdings
-from wowperf.lab.raw_store import RawEntry, RawStore
+from wowperf.lab.raw_store import RawStore
 from wowperf.lab.store import (
     BOARD_TABLES,
     UPKEEP_TABLES,
@@ -29,48 +27,10 @@ from wowperf.lab.store import (
     pull_tables,
 )
 
-TWINS, ULATEK = 3421, 3492
-"""The bosses of the fixture's fights 22 and 30."""
-BOTH, ONE = "refkillA", "refkillB"
-"""Two reports of other guilds: the first holds a kill of each boss, the second one of the twins."""
-
-
-def drawn(store: RawStore, encounter_id: int) -> None:
-    """One draw of a boss's kill board, naming the kills of the two reports, and its zone."""
-    when = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
-    variables = {
-        "encounterId": encounter_id, "difficulty": 4, "partition": 2, "bracket": 6, "page": 1,
-    }
-    rows = [board_row(BOTH, 1, 701.0, 1_000), board_row(ONE, 2, 701.0, 2_000)]
-    page = RawEntry(KILL_BOARD_QUERY, variables, board_page(rows, more=False), when.isoformat())
-    store.save_draw(encounter_id, 4, when, "bracket-6", [page])
-    payload = zone_payload()
-    payload["worldData"]["encounter"]["id"] = encounter_id
-    zone = RawEntry(
-        ENCOUNTER_ZONE_QUERY, {"encounterId": encounter_id}, payload, when.isoformat()
-    )
-    store.save_draw(encounter_id, 4, when, "EncounterZone", [zone])
-
-
-def their_report(store: RawStore, code: str, fight_ids: tuple[int, ...]) -> None:
-    provision_report(
-        LabApi().client(), store, code, fight_ids=fight_ids, side="others", sleep=lambda _: None,
-    )
-
 
 @pytest.fixture(scope="module")
 def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
-    """Our two pulls, then a draw of each boss and the three kills of two reports, all loaded."""
-    root = tmp_path_factory.mktemp("lab")
-    store = provisioned(root / "raw", fight_ids=(22, 30))
-    drawn(store, TWINS)
-    drawn(store, ULATEK)
-    their_report(store, BOTH, (22, 30))
-    their_report(store, ONE, (22,))
-    load_into(root / "lab.duckdb", store, "ours", CODE)
-    for code in (BOTH, ONE):
-        load_into(root / "lab.duckdb", store, "others", code)
-    return root
+    return build_two_sides(tmp_path_factory.mktemp("lab"))
 
 
 @pytest.fixture
```

Run: `uv run pytest tests/lab/test_purge.py -n 4`
Expected: every test passes, as before: nothing but the place of the fixture changed.

- [ ] **Step 2: Write the failing tests**

Create `tests/lab/test_share.py`:

```python
# ABOUTME: Behaviour tests for the shared base: what an export sends, takes back and leaves alone.
# ABOUTME: A folder stands for the bucket: the same client writes both, the last hop aside.

import json
import shutil
from pathlib import Path

import pytest
from obstore.store import LocalStore

from tests.lab.fixture import CODE
from tests.lab.two_sides import BOTH, ONE, TWINS, ULATEK, build_two_sides
from wowperf.lab.bucket import Bucket, BucketError
from wowperf.lab.share import (
    Exported,
    Manifest,
    export,
    finish_withdrawal,
    read_manifest,
    shared_kills,
    versions,
    withdraw,
)
from wowperf.lab.store import SCHEMA_VERSION, StoreError, connect, open_reading

TOP = f"v{SCHEMA_VERSION}"


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_two_sides(tmp_path_factory.mktemp("lab"))


@pytest.fixture
def database(built: Path, tmp_path: Path) -> Path:
    """A copy of the base for one test to change, in a folder whose name holds a quote."""
    (tmp_path / "l'atelier").mkdir()
    return Path(shutil.copy(built / "lab.duckdb", tmp_path / "l'atelier" / "lab.duckdb"))


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    return tmp_path / "bucket"


@pytest.fixture
def bucket(folder: Path) -> Bucket:
    return Bucket(LocalStore(str(folder), mkdir=True))


def sent(database: Path, bucket: Bucket, *only: str, ours_only: bool = False) -> Exported:
    con = open_reading(database)
    try:
        return export(con, bucket, only=only, ours_only=ours_only)[0]
    finally:
        con.close()


def files(folder: Path) -> dict[str, int]:
    """Every file of the bucket, with when it was written."""
    return {
        path.relative_to(folder).as_posix(): path.stat().st_mtime_ns
        for path in folder.rglob("*") if path.is_file()
    }


def reports(folder: Path) -> set[str]:
    """The report each file belongs to, as its side and its code."""
    return {
        "/".join(name.split("/")[1:3]) for name in files(folder)
        if name.split("/")[1] in ("ours", "others")
    }


def manifest_of(bucket: Bucket) -> Manifest:
    manifest = read_manifest(bucket, SCHEMA_VERSION)
    assert manifest is not None
    return manifest


def test_an_export_sends_every_report_on_its_side_and_the_boards(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    exported = sent(database, bucket)

    assert (exported.ours, exported.others, exported.withdrawn) == (1, 2, 0)
    assert exported.size == sum(
        path.stat().st_size for path in folder.rglob("*.parquet")
    )
    assert reports(folder) == {f"ours/{CODE}", f"others/{BOTH}", f"others/{ONE}"}
    manifest = manifest_of(bucket)
    assert [(r.report_code, r.pulls, r.encounters) for r in manifest.reports] == [
        (CODE, 2, (TWINS, ULATEK)), (BOTH, 2, (TWINS, ULATEK)), (ONE, 1, (TWINS,)),
    ]
    assert manifest.board is not None
    assert manifest.board.tables == ("guild_first_kills", "partitions")


def test_the_manifest_names_exactly_the_files_there_are(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)

    manifest = manifest_of(bucket)
    assert manifest.board is not None
    named = [(report.folder, report.tables) for report in manifest.reports]
    named.append((manifest.board.folder, manifest.board.tables))
    assert set(files(folder)) == {
        f"{TOP}/manifest.json",
        *(f"{TOP}/{where}/{table}.parquet" for where, tables in named for table in tables),
    }


def test_an_export_run_twice_writes_nothing_the_second_time(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    before = files(folder)

    again = sent(database, bucket)

    assert again == Exported(0, 0, 0, 0)
    assert files(folder) == before


def test_a_report_whose_rows_changed_is_sent_again_alone_and_its_former_files_go(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    before = files(folder)
    con = connect(database)
    con.execute("UPDATE deaths SET killer_id = 4242 WHERE report_code = ?", [ONE])
    assert con.execute(
        "SELECT count(*) FROM deaths WHERE report_code = ?", [ONE]
    ).fetchone() != (0,)
    con.close()

    exported = sent(database, bucket)

    assert (exported.ours, exported.others) == (0, 1)
    after = files(folder)
    assert not [name for name in before if f"/{ONE}/" in name and name in after]
    assert len([name for name in after if f"/{ONE}/" in name]) == len(
        [name for name in before if f"/{ONE}/" in name]
    )
    kept = {name for name in before if f"/{ONE}/" not in name and "manifest" not in name}
    assert {name: after[name] for name in kept} == {name: before[name] for name in kept}


def test_a_report_read_under_another_version_of_a_mechanic_is_sent_again(
    database: Path, bucket: Bucket, monkeypatch: pytest.MonkeyPatch
) -> None:
    from wowperf.lab import mechanics

    sent(database, bucket)
    monkeypatch.setattr(mechanics.MECHANICS[0], "version", 99)

    assert sent(database, bucket).ours == 1


def test_only_the_named_reports_are_sent(database: Path, bucket: Bucket, folder: Path) -> None:
    exported = sent(database, bucket, CODE)

    assert (exported.ours, exported.others) == (1, 0)
    assert reports(folder) == {f"ours/{CODE}"}
    assert manifest_of(bucket).board is None


def test_a_report_the_base_does_not_hold_is_refused_before_anything_is_sent(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    with pytest.raises(StoreError, match="holds no report nosuchreport"):
        sent(database, bucket, CODE, "nosuchreport")

    assert files(folder) == {}


def test_ours_only_sends_no_file_of_another_guild(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    exported = sent(database, bucket, ours_only=True)

    assert (exported.ours, exported.others) == (1, 0)
    assert {name.split("/")[1] for name in files(folder)} == {"ours", "manifest.json"}
    assert not any(code in (folder / TOP / "manifest.json").read_text() for code in (BOTH, ONE))


def test_ours_only_takes_back_what_an_earlier_export_sent_of_them(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)

    exported = sent(database, bucket, ours_only=True)

    assert exported == Exported(0, 0, 0, 3)
    assert {name.split("/")[1] for name in files(folder)} == {"ours", "manifest.json"}
    assert shared_kills(bucket) == 0


def test_a_report_only_the_bucket_holds_is_left_there(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    con = connect(database)
    con.execute("DELETE FROM fights WHERE report_code = ?", [ONE])
    con.close()

    sent(database, bucket)

    assert f"others/{ONE}" in reports(folder)
    assert ONE in {report.report_code for report in manifest_of(bucket).reports}


def test_files_an_export_stopped_partway_had_sent_go_with_the_next(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    bucket.write(f"{TOP}/ours/{CODE}/abandoned/deaths.parquet", b"half a night")

    sent(database, bucket)

    assert not [name for name in files(folder) if "abandoned" in name]


def test_an_export_stopped_between_two_reports_goes_on_from_there(
    database: Path, bucket: Bucket
) -> None:
    class Stopped(Exception):
        pass

    def stop(line: str) -> None:
        raise Stopped(line)

    con = open_reading(database)
    try:
        with pytest.raises(Stopped, match="report 1 of 3 sent"):
            export(con, bucket, say=stop)
    finally:
        con.close()
    assert [report.report_code for report in manifest_of(bucket).reports] == [CODE]

    exported = sent(database, bucket)

    assert (exported.ours, exported.others) == (0, 2)


def test_a_withdrawal_leaves_no_kill_s_file_and_a_manifest_that_names_none(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)

    assert shared_kills(bucket) == 3
    assert withdraw(bucket) == 3

    assert reports(folder) == {f"ours/{CODE}"}
    assert not [name for name in files(folder) if "/board/" in name]
    assert [report.report_code for report in manifest_of(bucket).reports] == [CODE]


def test_a_withdrawal_at_one_boss_leaves_the_reports_of_the_others(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)

    # The report that holds a kill of each boss goes whole.
    assert shared_kills(bucket, ULATEK) == 2
    assert withdraw(bucket, ULATEK) == 2

    assert reports(folder) == {f"ours/{CODE}", f"others/{ONE}"}
    again = sent(database, bucket)
    assert (again.ours, again.others) == (0, 1)
    assert manifest_of(bucket).board is not None


def test_a_withdrawal_stopped_after_its_manifest_is_finished_by_the_same_one(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    left = {name for name in files(folder) if "/others/" in name}
    contents = {name: (folder / name).read_bytes() for name in left}
    withdraw(bucket)
    for name, content in contents.items():
        bucket.write(name, content)

    assert withdraw(bucket) == 0

    assert not [name for name in files(folder) if "/others/" in name]


def test_a_withdrawal_reaches_every_schema_version_the_bucket_holds(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    older = f"v{SCHEMA_VERSION - 1}"
    shutil.copytree(folder / TOP, folder / older)
    manifest = json.loads((folder / older / "manifest.json").read_text(encoding="utf-8"))
    manifest["schema_version"] = SCHEMA_VERSION - 1
    (folder / older / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    assert versions(bucket) == (SCHEMA_VERSION - 1, SCHEMA_VERSION)
    assert withdraw(bucket) == 6

    assert not [name for name in files(folder) if "/others/" in name or "/board/" in name]
    assert (folder / older / "ours" / CODE).is_dir()


def test_a_manifest_another_version_wrote_is_refused_by_its_name(bucket: Bucket) -> None:
    bucket.write(f"{TOP}/manifest.json", b'{"reports": "everything"}')

    with pytest.raises(BucketError, match=f"{TOP}/manifest.json in the bucket cannot be read"):
        read_manifest(bucket, SCHEMA_VERSION)


def test_a_manifest_cannot_name_a_folder_outside_its_own(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    path = folder / TOP / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["reports"][0]["folder"] = "ours/../../elsewhere"
    path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(BucketError, match="cannot be read"):
        read_manifest(bucket, SCHEMA_VERSION)


def test_a_stopped_withdrawal_is_finished_without_its_manifest_naming_a_kill(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    sent(database, bucket)
    bucket.write(f"{TOP}/others/{ONE}/abandoned/deaths.parquet", b"a kill")
    before = {name for name in files(folder) if "abandoned" not in name}

    finish_withdrawal(bucket)

    assert set(files(folder)) == before


def test_files_no_manifest_ever_named_go_with_a_withdrawal(bucket: Bucket, folder: Path) -> None:
    bucket.write(f"{TOP}/others/{ONE}/abandoned/deaths.parquet", b"a kill")

    assert withdraw(bucket) == 0

    assert files(folder) == {}


def test_a_mechanic_whose_tables_another_version_made_is_left_out(
    database: Path, bucket: Bucket, folder: Path
) -> None:
    con = connect(database)
    con.execute("DROP VIEW IF EXISTS egg_carriers")
    con.execute("DROP TABLE eggs")
    con.execute("CREATE TABLE eggs (report_code VARCHAR, fight_id INTEGER, former INTEGER)")
    con.execute("INSERT INTO eggs VALUES (?, 22, 1)", [CODE])
    con.close()

    assert sent(database, bucket).ours == 1

    [ours] = [report for report in manifest_of(bucket).reports if report.side == "ours"]
    assert "eggs" not in ours.mechanics
    assert not [name for name in files(folder) if name.endswith("/eggs.parquet")]
```

- [ ] **Step 3: Run them and see them fail**

Run: `uv run pytest tests/lab/test_share.py`
Expected: `ModuleNotFoundError: No module named 'wowperf.lab.share'`.

- [ ] **Step 4: Write the export and the withdrawal**

Create `src/wowperf/lab/share.py`:

```python
# ABOUTME: Shares the lab's base through the bucket: Parquet files per report, and a manifest.
# ABOUTME: Sends what changed, takes back the kills of other guilds, removes what nothing names.

import hashlib
import json
import re
import tempfile
from collections.abc import Callable, Collection, Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any, NamedTuple

import duckdb
from pydantic import StringConstraints, ValidationError

from wowperf.domain.base import Frozen
from wowperf.lab import mechanics
from wowperf.lab.bucket import Bucket, BucketError
from wowperf.lab.database import Column, Connection, holds
from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.raw_store import Side
from wowperf.lab.store import (
    BOARD_TABLES,
    SCHEMA_VERSION,
    StoreError,
    declared_tables,
)

MANIFEST = "manifest.json"
Folder = Annotated[str, StringConstraints(pattern=r"^(ours|others|board)(/[A-Za-z0-9]+)+$")]
"""A folder under a version's: it becomes a path on an officer's machine, so its shape is held."""


class Shared(Frozen):
    """One report as the bucket holds it. `digest` tells its rows from any other's, and names its
    folder: a report whose rows changed goes in a new one, and no file is ever changed.
    `mechanics` is the version of each mechanic whose tables were sent, which says what columns
    those have; the version that read each pull is a row of `mechanic_pulls`, as in the base.
    `tables` are the tables it has a file for, which are those it has a row in."""

    report_code: str
    side: Side
    digest: str
    folder: Folder
    pulls: int
    encounters: tuple[int, ...]
    mechanics: dict[str, int]
    tables: tuple[str, ...]


class SharedBoard(Frozen):
    """The kill boards' tables as the bucket holds them."""

    digest: str
    folder: Folder
    tables: tuple[str, ...]


class Manifest(Frozen):
    """What the bucket holds for one schema version. A file it does not name is not there."""

    schema_version: int
    written_at: str
    reports: tuple[Shared, ...] = ()
    board: SharedBoard | None = None

    def theirs(self, encounter_id: int | None = None) -> tuple[Shared, ...]:
        """The reports of other guilds that hold a kill of this boss, or of any."""
        return tuple(
            report for report in self.reports
            if report.side == "others"
            and (encounter_id is None or encounter_id in report.encounters)
        )


class Exported(NamedTuple):
    """What one export sent, by side, and how many kills of other guilds it took back."""

    ours: int
    others: int
    size: int
    withdrawn: int


def version_folder(version: int) -> str:
    return f"v{version}"


def versions(bucket: Bucket) -> tuple[int, ...]:
    """The schema versions the bucket holds files of, oldest first."""
    found = (re.fullmatch(r"v(\d+)", folder) for folder in bucket.folders())
    return tuple(sorted(int(match[1]) for match in found if match))


def read_manifest(bucket: Bucket, version: int) -> Manifest | None:
    """What the bucket says it holds for a schema version, None where it says nothing."""
    name = f"{version_folder(version)}/{MANIFEST}"
    content = bucket.read(name)
    if content is None:
        return None
    try:
        return Manifest.model_validate_json(content)
    except ValidationError as error:
        raise BucketError(
            f"{name} in the bucket cannot be read: another version of wowperf may have written it"
        ) from error


def _nothing(version: int) -> Manifest:
    """What a version without a manifest holds: files an export stopped at its start had sent."""
    return Manifest(schema_version=version, written_at="")


def _write_manifest(bucket: Bucket, manifest: Manifest) -> Manifest:
    """Write the manifest, dated now. Once it is written, a reader sees what it names."""
    dated = manifest.model_copy(
        update={"written_at": datetime.now(UTC).isoformat(timespec="seconds")}
    )
    bucket.write(
        f"{version_folder(dated.schema_version)}/{MANIFEST}",
        dated.model_dump_json(indent=1).encode("utf-8"),
    )
    return dated


def _sweep(bucket: Bucket, manifest: Manifest) -> None:
    """Remove every file of this version the manifest does not name: a report's former rows, what
    was taken back, and what an export stopped partway had sent."""
    top = version_folder(manifest.schema_version)
    named = {f"{top}/{report.folder}" for report in manifest.reports}
    if manifest.board is not None:
        named.add(f"{top}/{manifest.board.folder}")
    bucket.remove([
        name for name in bucket.names(top)
        if name != f"{top}/{MANIFEST}" and name.rpartition("/")[0] not in named
    ])


def _digest(content: object) -> str:
    return hashlib.sha256(json.dumps(content, sort_keys=True).encode("utf-8")).hexdigest()[:20]


def _names(columns: Iterable[Column]) -> str:
    return ", ".join(name for name, _ in columns)


def _sent_mechanics(con: Connection) -> tuple[Mechanic[Any, Any], ...]:
    """The mechanics whose tables the base holds as this code declares them. Those another version
    made wait for a load, as `connect` leaves them, and are not sent."""
    return tuple(each for each in mechanics.MECHANICS if holds(con, each.tables))


def _report_tables(con: Connection) -> dict[str, tuple[Column, ...]]:
    """The tables an export sends one report at a time, with their columns."""
    sent = _sent_mechanics(con)
    left_out = {
        table for each in mechanics.MECHANICS if each not in sent for table in each.tables
    }
    return {
        table: columns for table, columns in declared_tables().items()
        if table not in BOARD_TABLES and table not in left_out
    }


def _report_digests(con: Connection) -> dict[str, dict[str, tuple[int, int]]]:
    """For each report, each table it has a row in: how many, and the sum of their hashes, which
    the order of the rows does not move."""
    found: dict[str, dict[str, tuple[int, int]]] = {}
    for table, columns in _report_tables(con).items():
        for code, rows, total in con.execute(
            f"SELECT report_code, count(*), sum(hash({_names(columns)})::HUGEINT) "
            f"FROM {table} GROUP BY report_code"
        ).fetchall():
            found.setdefault(code, {})[table] = (rows, int(total))
    return found


def held_reports(con: Connection) -> tuple[Shared, ...]:
    """Every report the base holds a pull of, ours first, as an export would send it. A report
    with a pull of ours is ours whole: it is our own log."""
    made_by = {mechanic.name: mechanic.version for mechanic in _sent_mechanics(con)}
    digests = _report_digests(con)
    reports = []
    for code, ours, pulls, encounters in con.execute(
        "SELECT report_code, bool_or(side = 'ours'), count(*), "
        "list_sort(list_distinct(list(encounter_id))) FROM fights GROUP BY report_code "
        "ORDER BY 2 DESC, 1"
    ).fetchall():
        side: Side = "ours" if ours else "others"
        digest = _digest([digests[code], made_by])
        reports.append(
            Shared(
                report_code=code, side=side, digest=digest, folder=f"{side}/{code}/{digest}",
                pulls=pulls, encounters=tuple(encounters), mechanics=made_by,
                tables=tuple(sorted(digests[code])),
            )
        )
    return tuple(reports)


def held_board(con: Connection) -> SharedBoard | None:
    """The kill boards' tables as an export would send them, None where they are empty."""
    held = {}
    for table in BOARD_TABLES:
        rows, total = con.execute(
            f"SELECT count(*), sum(hash({_names(declared_tables()[table])})::HUGEINT) FROM {table}"
        ).fetchall()[0]
        if rows:
            held[table] = (rows, int(total))
    if not held:
        return None
    digest = _digest(held)
    return SharedBoard(digest=digest, folder=f"board/{digest}", tables=tuple(sorted(held)))


def _write_files(
    con: Connection, directory: Path, tables: Iterable[str], report_code: str | None
) -> dict[str, Path]:
    """One Parquet file per table, of one report's rows or of every row."""
    files = {}
    for table in tables:
        columns = declared_tables()[table]
        order = [name for name, _ in columns if name in ("fight_id", "seq")]
        path = directory / f"{table}.parquet"
        target = path.as_posix().replace("'", "''")
        # The report's code is a literal: COPY takes no parameter (DuckDB 2.0.1).
        kept = "" if report_code is None else (
            " WHERE report_code = '" + report_code.replace("'", "''") + "'"
        )
        con.execute(
            f"COPY (SELECT {_names(columns)} FROM {table}{kept}"
            f"{' ORDER BY ' + ', '.join(order) if order else ''}) "
            f"TO '{target}' (FORMAT parquet, COMPRESSION zstd)"
        )
        files[path.name] = path
    return files


def _send(
    con: Connection, bucket: Bucket, folder: str, tables: Iterable[str], report_code: str | None
) -> int:
    """Send one folder's files, and say how many bytes they are."""
    with tempfile.TemporaryDirectory() as directory:
        files = _write_files(con, Path(directory), tables, report_code)
        size = sum(path.stat().st_size for path in files.values())
        bucket.send({f"{folder}/{name}": path for name, path in files.items()})
    return size


def export(
    con: Connection,
    bucket: Bucket,
    *,
    only: Collection[str] = (),
    ours_only: bool = False,
    say: Callable[[str], None] = lambda _: None,
) -> tuple[Exported, Manifest]:
    """Send what the base holds and the bucket does not, or holds with other rows.

    `only` keeps to the reports it names. `ours_only` sends nothing of other guilds, and takes
    back what the bucket holds of them, at every schema version. The manifest is written after
    each report's files, so that a reader never sees a night half sent, and an export stopped
    partway goes on from there. A report the base does not hold is left in the bucket: another
    officer may have sent it.
    """
    try:
        held = held_reports(con)
        board = None if ours_only or only else held_board(con)
    except duckdb.Error as error:
        raise StoreError(f"The lab's database could not be read: {error}") from error
    if unknown := sorted(set(only) - {report.report_code for report in held}):
        raise StoreError(f"The lab's database holds no report {', '.join(unknown)}")
    withdrawn = withdraw(bucket) if ours_only else 0
    manifest = read_manifest(bucket, SCHEMA_VERSION) or _nothing(SCHEMA_VERSION)
    top = version_folder(SCHEMA_VERSION)
    there = {report.report_code: report.digest for report in manifest.reports}
    going = [
        report for report in held
        if (not only or report.report_code in only)
        and not (ours_only and report.side == "others")
        and there.get(report.report_code) != report.digest
    ]
    size = 0
    try:
        for number, report in enumerate(going, start=1):
            size += _send(
                con, bucket, f"{top}/{report.folder}", report.tables, report.report_code
            )
            kept = [
                other for other in manifest.reports if other.report_code != report.report_code
            ]
            manifest = _write_manifest(
                bucket, manifest.model_copy(update={"reports": (*kept, report)})
            )
            say(f"report {number} of {len(going)} sent")
        if board is not None and board != manifest.board:
            size += _send(con, bucket, f"{top}/{board.folder}", board.tables, None)
            manifest = _write_manifest(bucket, manifest.model_copy(update={"board": board}))
    except duckdb.Error as error:
        raise StoreError(f"Writing the export's files failed: {error}") from error
    _sweep(bucket, manifest)
    ours = sum(report.side == "ours" for report in going)
    return Exported(ours, len(going) - ours, size, withdrawn), manifest


def shared_kills(bucket: Bucket, encounter_id: int | None = None) -> int:
    """How many pulls of other guilds the bucket holds, in the reports with a kill of this boss or
    of any, at every schema version it has files of."""
    return sum(
        report.pulls
        for version in versions(bucket)
        if (manifest := read_manifest(bucket, version)) is not None
        for report in manifest.theirs(encounter_id)
    )


def finish_withdrawal(bucket: Bucket) -> None:
    """Remove what no manifest names, at every schema version: the kills an earlier withdrawal had
    already taken out of the manifest when it was stopped, among them."""
    for version in versions(bucket):
        _sweep(bucket, read_manifest(bucket, version) or _nothing(version))


def withdraw(bucket: Bucket, encounter_id: int | None = None) -> int:
    """Take the kills of other guilds out of the bucket, at one boss or at all of them, with the
    kill boards' tables, at every schema version it holds. How many pulls that was.

    A report goes whole, a kill of another boss in it included, and so do the boards: an export
    sends again what the base still holds. The manifest goes first, so that no reader is told of
    a file that has gone, and the same call finishes one that was stopped.
    """
    taken = 0
    for version in versions(bucket):
        manifest = read_manifest(bucket, version) or _nothing(version)
        going = manifest.theirs(encounter_id)
        if going or manifest.board is not None:
            manifest = _write_manifest(
                bucket,
                manifest.model_copy(
                    update={
                        "reports": tuple(r for r in manifest.reports if r not in going),
                        "board": None,
                    }
                ),
            )
        _sweep(bucket, manifest)
        taken += sum(report.pulls for report in going)
    return taken
```

- [ ] **Step 5: Run the tests, the lint and the types**

Run: `uv run pytest tests/lab/test_share.py tests/lab/test_purge.py -n auto --dist worksteal`, then `uv run ruff check .`, then `uv run mypy`
Expected: every test passes, `All checks passed!`, `Success: no issues found`.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/lab/share.py tests/lab/two_sides.py tests/lab/test_purge.py tests/lab/test_share.py
```

```bash
git commit -F - <<'EOF'
Export the lab's base to the bucket, and take kills back

The base lived on one machine, so the raid's other officers could not ask it
anything. A folder is named by a digest of its rows, so no file is ever changed
and a reader never sees half of two exports.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
EOF
```

### Task 6: An officer's mirror

**Files:**
- Create: `src/wowperf/lab/mirror.py`
- Modify: `src/wowperf/lab/query.py`
- Test: `tests/lab/test_mirror.py`

**Interfaces:**
- Consumes: `Bucket`, `BucketUnreachable` (task 4); `Manifest`, `MANIFEST`, `read_manifest`, `version_folder`, `versions`, `export`, `withdraw` (task 5); `relations` (task 2); `create_views`, `holds`, `insert` of `database.py`; `POSITIONS_VIEW`, `VIEWS`.
- Produces: `Mirrored(manifest, fetched, offline)`; `bring_up_to_date(bucket, root: Path) -> Mirrored`; `open_mirror(root: Path, manifest: Manifest) -> Connection`.

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_mirror.py`:

```python
# ABOUTME: Behaviour tests for an officer's mirror: the shared base read as the base itself is.
# ABOUTME: Every table and view is compared with the base's; then what is fetched, kept and dropped.

import shutil
from pathlib import Path

import pytest
from obstore.store import LocalStore

from tests.lab.fixture import CODE
from tests.lab.two_sides import BOTH, ONE, build_two_sides
from wowperf.lab import mechanics
from wowperf.lab.bucket import Bucket, BucketError, BucketUnreachable
from wowperf.lab.database import Connection, insert
from wowperf.lab.mirror import bring_up_to_date, open_mirror
from wowperf.lab.query import relations
from wowperf.lab.share import export, withdraw
from wowperf.lab.store import SCHEMA_VERSION, connect, declared_tables, open_reading
from wowperf.lab.views import VIEWS

TOP = f"v{SCHEMA_VERSION}"
VIEW_NAMES = ("positions", *VIEWS, *(view for m in mechanics.MECHANICS for view in m.views))


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The small lab of two sides, with a row in every table, and a bucket it was exported to."""
    root = build_two_sides(tmp_path_factory.mktemp("lab"))
    fill_empty_tables(root / "lab.duckdb")
    send(root / "lab.duckdb", Bucket(LocalStore(str(root / "bucket"), mkdir=True)))
    return root


@pytest.fixture
def lab(built: Path, tmp_path: Path) -> Path:
    """A copy of both for one test to change, in a folder whose name holds a quote."""
    root = tmp_path / "l'atelier"
    shutil.copytree(built, root, ignore=shutil.ignore_patterns("raw"))
    return root


ANY = {
    "VARCHAR": "any", "VARCHAR[]": ["any"], "INTEGER": 7, "BIGINT": 8, "DOUBLE": 0.5,
    "BOOLEAN": True,
}


def fill_empty_tables(database: Path) -> None:
    """One row of our pull 22 in each table the fixture's pulls leave empty, whatever it says:
    a table empty on both sides would read the same however it was shared."""
    con = connect(database)
    try:
        for table, columns in declared_tables().items():
            if con.execute(f"SELECT count(*) FROM {table}").fetchone() == (0,):
                row = {name: ANY[kind] for name, kind in columns}
                insert(con, table, columns, [{**row, "report_code": CODE, "fight_id": 22}])
    finally:
        con.close()


def send(database: Path, bucket: Bucket) -> None:
    con = open_reading(database)
    try:
        export(con, bucket)
    finally:
        con.close()


def shared(lab: Path) -> Bucket:
    return Bucket(LocalStore(str(lab / "bucket")))


class Unanswering(Bucket):
    """A bucket out of reach, as with no connection."""

    def read(self, name: str) -> bytes | None:
        raise BucketUnreachable("The bucket did not answer")


def content(con: Connection, name: str) -> tuple[list[tuple[str, str]], list[str]]:
    """A table's or a view's columns with their types, and its rows in no order."""
    cursor = con.execute(f"SELECT * FROM {name}")
    columns = [(column[0], str(column[1])) for column in cursor.description or ()]
    return columns, sorted(repr(row) for row in cursor.fetchall())


def rows(root: Path, bucket: Bucket, sql: str) -> list[tuple[object, ...]]:
    con = open_mirror(root, bring_up_to_date(bucket, root).manifest)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def folders(root: Path) -> set[str]:
    return {
        path.parent.relative_to(root).as_posix().rpartition("/")[0]
        for path in root.rglob("*.parquet")
    }


def test_every_table_and_view_reads_as_it_does_in_the_base(lab: Path) -> None:
    root = lab / "mirror"
    mirror = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
    base = open_reading(lab / "lab.duckdb")
    try:
        for name in (*declared_tables(), *VIEW_NAMES):
            assert content(mirror, name) == content(base, name), name
        # What the comparison above would pass on, were both sides empty.
        assert [name for name in declared_tables() if not content(base, name)[1]] == []
    finally:
        mirror.close()
        base.close()


def test_the_schema_reads_the_same_on_both_sides(lab: Path) -> None:
    root = lab / "mirror"
    mirror = open_mirror(root, bring_up_to_date(shared(lab), root).manifest)
    base = open_reading(lab / "lab.duckdb")
    try:
        assert relations(mirror) == tuple(
            relation for relation in relations(base) if relation.name != "lab_schema"
        )
    finally:
        mirror.close()
        base.close()


def test_a_mirror_up_to_date_fetches_nothing(lab: Path) -> None:
    first = bring_up_to_date(shared(lab), lab / "mirror")
    again = bring_up_to_date(shared(lab), lab / "mirror")

    # Three reports and the boards.
    assert (first.fetched, again.fetched) == (4, 0)
    assert not again.offline


def test_a_report_sent_again_is_read_with_its_new_rows_alone(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    con = connect(lab / "lab.duckdb")
    con.execute("UPDATE fights SET boss_name = 'Renamed' WHERE report_code = ?", [ONE])
    con.close()
    send(lab / "lab.duckdb", shared(lab))

    mirrored = bring_up_to_date(shared(lab), root)

    assert mirrored.fetched == 1
    assert rows(
        root, shared(lab), f"SELECT boss_name FROM fights WHERE report_code = '{ONE}'"
    ) == [("Renamed",)]


def test_a_report_taken_back_is_dropped_before_anything_is_read(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    assert folders(root) == {
        f"{TOP}/ours/{CODE}", f"{TOP}/others/{BOTH}", f"{TOP}/others/{ONE}", f"{TOP}/board",
    }
    withdraw(shared(lab))

    assert rows(root, shared(lab), "SELECT DISTINCT side FROM fights") == [("ours",)]
    assert folders(root) == {f"{TOP}/ours/{CODE}"}
    assert rows(root, shared(lab), "SELECT count(*) FROM guild_first_kills") == [(0,)]


def test_the_mirror_of_another_schema_version_goes_too(lab: Path) -> None:
    root = lab / "mirror"
    former = root / f"v{SCHEMA_VERSION - 1}" / "others" / BOTH / "abc"
    former.mkdir(parents=True)
    (former / "fights.parquet").write_bytes(b"rows")

    bring_up_to_date(shared(lab), root)

    assert [path.name for path in root.iterdir()] == [TOP]


def test_a_fetch_stopped_partway_is_fetched_again_whole(lab: Path) -> None:
    root = lab / "mirror"

    class Stopping(Bucket):
        def fetch(self, files: object) -> None:
            for path in dict(files).values():  # type: ignore[call-overload]
                path.write_bytes(b"half")
                raise BucketUnreachable("The bucket did not answer")

    with pytest.raises(BucketUnreachable):
        bring_up_to_date(Stopping(LocalStore(str(lab / "bucket"))), root)

    assert rows(root, shared(lab), "SELECT count(*) FROM fights") == [(5,)]


def test_a_mirror_half_brought_up_to_date_is_not_read_as_if_it_were_whole(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    con = connect(lab / "lab.duckdb")
    con.execute("UPDATE fights SET boss_name = 'Renamed' WHERE report_code = ?", [ONE])
    con.close()
    send(lab / "lab.duckdb", shared(lab))

    class Falling(Bucket):
        def fetch(self, files: object) -> None:
            raise BucketUnreachable("The bucket did not answer")

    with pytest.raises(BucketUnreachable):
        bring_up_to_date(Falling(LocalStore(str(lab / "bucket"))), root)

    with pytest.raises(BucketUnreachable):
        bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), root)


def test_a_mirror_up_to_date_is_not_written_again(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    before = {path: path.stat().st_mtime_ns for path in root.rglob("*")}

    bring_up_to_date(shared(lab), root)

    assert {path: path.stat().st_mtime_ns for path in root.rglob("*")} == before


def test_a_mirror_is_read_as_it_stands_where_the_bucket_does_not_answer(lab: Path) -> None:
    root = lab / "mirror"
    bring_up_to_date(shared(lab), root)
    unanswering = Unanswering(LocalStore(str(lab / "bucket")))

    mirrored = bring_up_to_date(unanswering, root)

    assert mirrored.offline
    assert rows(root, unanswering, "SELECT count(*) FROM fights") == [(5,)]


def test_with_no_mirror_yet_a_bucket_that_does_not_answer_is_an_error(lab: Path) -> None:
    with pytest.raises(BucketUnreachable):
        bring_up_to_date(Unanswering(LocalStore(str(lab / "bucket"))), lab / "mirror")


def test_a_bucket_without_this_schema_version_names_those_it_has(lab: Path) -> None:
    (lab / "bucket" / TOP).rename(lab / "bucket" / "v9")

    with pytest.raises(BucketError, match=f"schema version {SCHEMA_VERSION}.* it holds: 9"):
        bring_up_to_date(shared(lab), lab / "mirror")


def test_an_empty_bucket_says_it_holds_none(lab: Path, tmp_path: Path) -> None:
    empty = Bucket(LocalStore(str(tmp_path / "empty"), mkdir=True))

    with pytest.raises(BucketError, match="it holds: none"):
        bring_up_to_date(empty, lab / "mirror")


def test_a_mechanic_s_rows_of_another_version_are_left_out(
    lab: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    eggs = next(mechanic for mechanic in mechanics.MECHANICS if "eggs" in mechanic.tables)
    root = lab / "mirror"
    assert rows(root, shared(lab), "SELECT count(*) > 0 FROM eggs") == [(True,)]

    monkeypatch.setattr(eggs, "version", 99)

    assert rows(root, shared(lab), "SELECT count(*) FROM eggs") == [(0,)]
    assert rows(root, shared(lab), "SELECT count(*) FROM fights") == [(5,)]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_mirror.py`
Expected: `ModuleNotFoundError: No module named 'wowperf.lab.mirror'`.

- [ ] **Step 3: Write the mirror**

Create `src/wowperf/lab/mirror.py`:

```python
# ABOUTME: An officer's copy of the shared base: the bucket's files on disk, read as the base is.
# ABOUTME: It fetches what it lacks, drops what the manifest no longer names, and adds no row.

import shutil
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.lab import mechanics
from wowperf.lab.bucket import Bucket, BucketError, BucketUnreachable
from wowperf.lab.database import Column, Connection, create_views, holds
from wowperf.lab.share import (
    MANIFEST,
    Manifest,
    read_manifest,
    version_folder,
    versions,
)
from wowperf.lab.store import (
    BOARD_TABLES,
    OFFLINE,
    POSITIONS_VIEW,
    SCHEMA_VERSION,
    StoreError,
    declared_tables,
)
from wowperf.lab.views import VIEWS


class Mirrored(NamedTuple):
    """The mirror as it now stands: what it holds, how many folders were fetched for it, and
    whether the bucket did not answer, so that it stands as it was last read."""

    manifest: Manifest
    fetched: int
    offline: bool


def _named(manifest: Manifest) -> dict[str, tuple[str, ...]]:
    """Each folder the manifest names, with the tables it holds."""
    named = {report.folder: report.tables for report in manifest.reports}
    if manifest.board is not None:
        named[manifest.board.folder] = manifest.board.tables
    return named


def _drop_unnamed(root: Path, manifest: Manifest) -> None:
    """Remove every folder of the mirror the manifest does not name, and every other version's:
    a report taken back from the bucket goes from here too."""
    top = root / version_folder(manifest.schema_version)
    named = {top / folder for folder in _named(manifest)}
    try:
        for path in root.iterdir() if root.is_dir() else ():
            if path != top:
                shutil.rmtree(path)
        held = {path.parent for path in top.rglob("*.parquet")} if top.is_dir() else set()
        for path in held - named:
            shutil.rmtree(path)
    except OSError as error:
        raise StoreError(
            f"A file of the mirror at {root} could not be removed ({error.strerror}): another "
            "program may have it open. Close it, then ask again."
        ) from error


def bring_up_to_date(bucket: Bucket, root: Path) -> Mirrored:
    """Make the mirror hold what the bucket's manifest names, no more and no less.

    What the manifest no longer names goes before anything is read. A folder is fetched beside
    its place and moved into it whole, so one stopped partway is fetched again. The mirror's own
    manifest goes first and comes back last: where the bucket does not answer, a whole mirror is
    read as it stands, and a half of one is not.
    """
    top = root / version_folder(SCHEMA_VERSION)
    kept = top / MANIFEST
    try:
        manifest = read_manifest(bucket, SCHEMA_VERSION)
        if manifest is None:
            others = ", ".join(str(version) for version in versions(bucket)) or "none"
            raise BucketError(
                f"The bucket holds no base of schema version {SCHEMA_VERSION}, the one this "
                f"wowperf reads; it holds: {others}. Update wowperf, or ask whoever exports it to"
            )
    except BucketUnreachable:
        if not kept.is_file():
            raise
        return Mirrored(Manifest.model_validate_json(kept.read_bytes()), 0, offline=True)

    lacking = {
        folder: tables for folder, tables in _named(manifest).items()
        if not (top / folder).is_dir()
    }
    content = manifest.model_dump_json(indent=1).encode("utf-8")
    if not lacking and kept.is_file() and kept.read_bytes() == content:
        return Mirrored(manifest, 0, offline=False)
    kept.unlink(missing_ok=True)
    _drop_unnamed(root, manifest)
    for folder, tables in lacking.items():
        partial = top / f"{folder}.partial"
        shutil.rmtree(partial, ignore_errors=True)
        partial.mkdir(parents=True)
        bucket.fetch({
            f"{top.name}/{folder}/{table}.parquet": partial / f"{table}.parquet"
            for table in tables
        })
        partial.rename(top / folder)
    top.mkdir(parents=True, exist_ok=True)
    kept.write_bytes(content)
    return Mirrored(manifest, len(lacking), offline=False)


def _files(root: Path, manifest: Manifest, table: str) -> list[str]:
    """The files that hold a table's rows. A mechanic's files another version of it wrote are left
    out: their columns may differ."""
    top = root / version_folder(manifest.schema_version)
    if table in BOARD_TABLES:
        board = manifest.board
        return (
            [(top / board.folder / f"{table}.parquet").as_posix()]
            if board is not None and table in board.tables else []
        )
    owner = next((m for m in mechanics.MECHANICS if table in m.tables), None)
    return [
        (top / report.folder / f"{table}.parquet").as_posix()
        for report in manifest.reports
        if table in report.tables
        and (owner is None or report.mechanics.get(owner.name) == owner.version)
    ]


def _table_view(columns: tuple[Column, ...], files: list[str]) -> str:
    """A table's rows over its files, or no row of the same columns where there is no file."""
    if not files:
        empty = ", ".join(f"CAST(NULL AS {kind}) AS {name}" for name, kind in columns)
        return f"SELECT {empty} WHERE false"
    quoted = ", ".join("'" + file.replace("'", "''") + "'" for file in files)
    return f"SELECT {', '.join(name for name, _ in columns)} FROM read_parquet([{quoted}])"


def open_mirror(root: Path, manifest: Manifest) -> Connection:
    """A database in memory with every table of the lab, read from the mirror's files, and every
    view of it, made as `connect` makes them."""
    con = duckdb.connect(config=OFFLINE)
    try:
        create_views(con, {
            table: _table_view(columns, _files(root, manifest, table))
            for table, columns in declared_tables().items()
        })
        con.execute(POSITIONS_VIEW)
        create_views(con, VIEWS)
        for mechanic in mechanics.MECHANICS:
            if holds(con, mechanic.tables):
                create_views(con, mechanic.views)
    except duckdb.Error as error:
        con.close()
        raise StoreError(f"The mirror at {root} could not be read: {error}") from error
    return con
```

The connection takes `OFFLINE` because an officer's question runs on it, and must no more reach the network than one asked of the local base.

- [ ] **Step 4: Count a table of the lab as one in the mirror too**

The mirror makes every table a view over files, and `relations` asks the catalog: `test_the_schema_reads_the_same_on_both_sides` is the one test that still fails.

In `src/wowperf/lab/query.py`:

```diff
@@ -8,7 +8,7 @@ import duckdb
 
 from wowperf.lab import mechanics
 from wowperf.lab.database import Column, Connection
-from wowperf.lab.store import POSITIONS_NOTE, StoreError
+from wowperf.lab.store import POSITIONS_NOTE, StoreError, declared_tables
 from wowperf.lab.views import VIEW_NOTES
 
 FORMATS = {
@@ -108,14 +108,17 @@ def view_notes() -> dict[str, str]:
 
 
 def relations(con: Connection) -> tuple[Relation, ...]:
-    """Every table, then every view, by name, with its columns in their order."""
+    """Every table, then every view, by name, with its columns in their order. A table of the lab
+    is one in the mirror too, where it is made of files (`mirror.py`)."""
     notes = view_notes()
+    declared = declared_tables()
     views = {
         name
         for (name,) in con.execute(
             "SELECT table_name FROM information_schema.tables "
             "WHERE table_schema = 'main' AND table_type = 'VIEW'"
         ).fetchall()
+        if name not in declared
     }
     columns: dict[str, list[Column]] = {}
     for name, column, kind in con.execute(
```

- [ ] **Step 5: Run the tests, the lint and the types**

Run: `uv run pytest tests/lab/test_mirror.py tests/lab/test_query.py -n 4`, then `uv run ruff check .`, then `uv run mypy`
Expected: every test passes, `All checks passed!`, `Success: no issues found`.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/lab/mirror.py src/wowperf/lab/query.py tests/lab/test_mirror.py
```

```bash
git commit -F - <<'EOF'
Read the shared base from a local mirror

Read straight from the bucket, one night's deaths took 229 requests. A mirror
answers from disk, works without a connection, and drops a kill taken back
before anything is read.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
EOF
```

### Task 7: `lab export`, and `lab query --source`

**Files:**
- Modify: `src/wowperf/cli.py`, `src/wowperf/lab/store.py`
- Modify: `CLAUDE.md`
- Modify: `.claude/rules/lab.md`
- Modify: `README.md`
- Modify: `docs/how-it-works.md`
- Create: `tests/lab/conftest.py`
- Test: `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: `open_bucket`, `SETTINGS` (task 4); `export`, `versions` (task 5); `bring_up_to_date`, `open_mirror` (task 6); `apply_dotenv`, `parse_report_url`.
- Produces: `wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]`; `lab query --source local|bucket`; in `cli.py`, `shared_bucket() -> Bucket | None`, which the tests replace, and `LAB_SHARED`, the last manifest this machine wrote; in the tests, `shared_folder` and `exported(tmp_path, *asked)`.

- [ ] **Step 1: Keep the tests away from a real bucket**

First, before any command can reach one:

Create `tests/lab/conftest.py`:

```python
# ABOUTME: Keeps every offline test of the lab away from the bucket a developer's .env names.
# ABOUTME: `lab purge --yes` runs in these tests, and would take the raid's shared kills with it.

import pytest


@pytest.fixture(autouse=True)
def _no_bucket_of_ours(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("wowperf.cli.shared_bucket", lambda: None)
```

- [ ] **Step 2: Write the failing tests**

In `tests/lab/test_lab_cli.py`:

```diff
@@ -14,6 +14,7 @@ from typing import Any
 
 import httpx
 import pytest
+from obstore.store import LocalStore
 from typer.testing import CliRunner
 
 from tests.lab.boards import GUILD, REALM, THEIR_REALM, board_page, board_row
@@ -24,10 +25,11 @@ from tests.test_cli import plain
 from wowperf.adapters.wcl.client import RateLimitExceeded
 from wowperf.adapters.wcl.queries import KILL_BOARD_QUERY
 from wowperf.cli import app
+from wowperf.lab.bucket import Bucket
 from wowperf.lab.player import file_name
 from wowperf.lab.provision import provision_report
 from wowperf.lab.raw_store import RawEntry, RawStore
-from wowperf.lab.store import connect, load_into
+from wowperf.lab.store import SCHEMA_VERSION, connect, load_into
 
 runner = CliRunner()
 
@@ -2294,3 +2296,97 @@ def test_query_without_a_database_says_how_to_make_one(tmp_path: Path) -> None:
     assert result.exit_code == 1
     assert "There is no lab database" in result.stderr
     assert "wowperf lab provision" in result.stderr
+
+
+@pytest.fixture
+def shared_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
+    """A folder in the place of the bucket the settings would name."""
+    folder = tmp_path / "bucket"
+    monkeypatch.setattr(
+        "wowperf.cli.shared_bucket", lambda: Bucket(LocalStore(str(folder), mkdir=True))
+    )
+    return folder
+
+
+def exported(tmp_path: Path, *asked: str) -> Any:
+    return runner.invoke(app, ["lab", "export", *asked, "--data-dir", str(tmp_path)])
+
+
+def test_export_says_what_it_sent_and_names_no_report_of_another_guild(
+    shared_folder: Path, tmp_path: Path
+) -> None:
+    two_bosses_of_theirs(tmp_path)
+
+    first = exported(tmp_path)
+    again = exported(tmp_path)
+
+    assert first.exit_code == 0, first.stderr
+    assert re.search(r"^1 of our reports and 2 of other guilds sent, \d+\.\d MB\n", first.stdout)
+    assert f"the bucket holds schema version {SCHEMA_VERSION}" in first.stdout
+    assert "report 3 of 3 sent" in first.stderr
+    assert "0 of our reports and 0 of other guilds sent" in again.stdout
+    assert "refkill" not in first.stdout + first.stderr
+
+
+def test_export_ours_only_says_what_it_took_back(shared_folder: Path, tmp_path: Path) -> None:
+    two_bosses_of_theirs(tmp_path)
+    exported(tmp_path)
+
+    result = exported(tmp_path, "--ours-only")
+
+    assert result.exit_code == 0, result.stderr
+    assert "2 kills of other guilds taken back from the bucket" in result.stdout
+    assert not list(shared_folder.rglob("others/*/*/*.parquet"))
+
+
+def test_export_takes_a_report_s_url(shared_folder: Path, tmp_path: Path) -> None:
+    two_bosses_of_theirs(tmp_path)
+
+    result = exported(tmp_path, "--report", f"https://www.warcraftlogs.com/reports/{CODE}")
+
+    assert result.exit_code == 0, result.stderr
+    assert "1 of our reports and 0 of other guilds sent" in result.stdout
+
+
+def test_an_officer_with_no_base_reads_the_shared_one(shared_folder: Path, tmp_path: Path) -> None:
+    two_bosses_of_theirs(tmp_path)
+    exported(tmp_path)
+    officer = tmp_path / "officer"
+
+    first = query(officer, "SELECT side, count(*) AS pulls FROM fights GROUP BY 1 ORDER BY 1")
+    again = query(officer, "SELECT count(*) AS places FROM positions")
+
+    assert first.exit_code == 0, first.stderr
+    assert first.stdout == "side,pulls\nothers,2\nours,1\n"
+    assert "mirror brought up to date: 3 folders fetched" in first.stderr
+    assert again.stderr == ""
+    assert not (officer / "lab.duckdb").exists()
+
+
+def test_the_local_base_is_read_first_and_the_shared_one_on_request(
+    shared_folder: Path, tmp_path: Path
+) -> None:
+    two_bosses_of_theirs(tmp_path)
+    exported(tmp_path, "--ours-only")
+    asked = "SELECT count(*) AS pulls FROM fights"
+
+    assert query(tmp_path, asked).stdout == "pulls\n3\n"
+    assert query(tmp_path, asked, "--source", "bucket").stdout == "pulls\n1\n"
+    assert query(tmp_path, asked, "--source", "local").stdout == "pulls\n3\n"
+
+
+def test_with_neither_a_base_nor_a_bucket_both_ways_out_are_said(tmp_path: Path) -> None:
+    result = query(tmp_path, "SELECT 1")
+
+    assert result.exit_code == 1
+    assert "wowperf lab provision" in result.stderr
+    assert "WOWPERF_R2_ENDPOINT" in result.stderr
+
+
+def test_export_without_a_bucket_names_the_settings(tmp_path: Path) -> None:
+    loaded_lab(tmp_path)
+
+    result = exported(tmp_path)
+
+    assert result.exit_code == 1
+    assert "WOWPERF_R2_ENDPOINT, WOWPERF_R2_BUCKET" in result.stderr
```

- [ ] **Step 3: Run them and see them fail**

Run: `uv run pytest tests/lab/test_lab_cli.py -k "export or officer or source or shared" -n 4`
Expected: every test errors, `wowperf.cli` having no attribute `shared_bucket`.

- [ ] **Step 4: Write the commands**

In `src/wowperf/cli.py`:

```diff
@@ -9,6 +9,7 @@ import sys
 import time
 from collections.abc import Callable, Mapping, Sequence
 from datetime import UTC, datetime
+from enum import StrEnum
 from pathlib import Path
 from typing import Any, NamedTuple
 
@@ -139,10 +140,13 @@ from wowperf.domain.report.raid_build import build_raid_report
 from wowperf.domain.season import Consumables, Defensives, Externals, Roles, ThroughputCooldowns
 from wowperf.lab.board import read_draws
 from wowperf.lab.boss import write_boss_page
+from wowperf.lab.bucket import SETTINGS, Bucket, open_bucket
 from wowperf.lab.comparable import DEFAULT_COUNT
 from wowperf.lab.compress import FilesDiffer, PlainFile, compress, plain_files
+from wowperf.lab.database import Connection
 from wowperf.lab.follow import LOOK, follow_report
 from wowperf.lab.judge import load_catalogue
+from wowperf.lab.mirror import bring_up_to_date, open_mirror
 from wowperf.lab.night import write_night_page
 from wowperf.lab.notes import NoteStatus
 from wowperf.lab.plan import write_plan_draft
@@ -158,6 +162,7 @@ from wowperf.lab.query import (
 )
 from wowperf.lab.raw_store import SIDES, DamagedRawFile, NotInRawStore, RawStore, Side
 from wowperf.lab.references import ReferencesOutcome, draw_references, our_point_in
+from wowperf.lab.share import export, versions
 from wowperf.lab.store import LoadSummary, StoreError, load_into, open_reading, windows_held
 from wowperf.urls import CharacterRef, parse_character_url, parse_report_url
 
@@ -2886,6 +2891,10 @@ def night(
 DEFAULT_LAB_DIR = Path("lab-data")
 LAB_RAW_SUBDIR = "raw"
 LAB_DATABASE = "lab.duckdb"
+LAB_MIRROR = "mirror"
+LAB_SHARED = "shared.json"
+"""The manifest of the bucket as this machine last wrote it: what a purge without the bucket's
+settings can still say is there."""
 DEFAULT_LAB_OUT = Path("out") / "lab"
 
 
@@ -3542,6 +3551,39 @@ def _their_holding(held: Held) -> str:
     )
 
 
+class Source(StrEnum):
+    """Where `lab query` reads the base from."""
+
+    LOCAL = "local"
+    BUCKET = "bucket"
+
+
+def shared_bucket() -> Bucket | None:
+    """The bucket named in the environment or a `.env` file, None where neither names one."""
+    apply_dotenv(Path.cwd() / ".env", os.environ)
+    return open_bucket(os.environ)
+
+
+def _open_shared(data_dir: Path) -> Connection:
+    """The shared base, from the mirror of the bucket under `data_dir`, brought up to date."""
+    bucket = shared_bucket()
+    if bucket is None:
+        raise StoreError(
+            f"No bucket is named here: set {', '.join(SETTINGS)}, in your environment or in a "
+            ".env file (see .env.example)"
+        )
+    root = data_dir / LAB_MIRROR
+    mirrored = bring_up_to_date(bucket, root)
+    if mirrored.offline:
+        typer.secho(
+            f"the bucket did not answer: this is the mirror of {mirrored.manifest.written_at}",
+            err=True, fg="yellow",
+        )
+    elif mirrored.fetched:
+        typer.echo(f"mirror brought up to date: {mirrored.fetched} folders fetched", err=True)
+    return open_mirror(root, mirrored.manifest)
+
+
 @lab_app.command("query")
 def lab_query(
     sql: str | None = typer.Argument(None, help="One statement, a SELECT or a WITH that reads"),
@@ -3553,6 +3595,10 @@ def lab_query(
         None, "--out", help="Write the whole answer to this file: .csv, .json or .parquet"
     ),
     limit: int = typer.Option(200, "--limit", min=1, help="How many rows to print"),
+    source: Source | None = typer.Option(
+        None, "--source", help="The local base, or the one shared in the bucket; the local one "
+        "by default, where there is one"
+    ),
     data_dir: Path = typer.Option(
         DEFAULT_LAB_DIR, help="Where the raw store and the database live"
     ),
@@ -3560,7 +3606,8 @@ def lab_query(
     """Ask the lab's base one question, read-only, and print the answer as CSV. A figure read
     this way is exploratory: no test holds it.
 
-    Offline: spends nothing.
+    Spends no quota. The local base is read offline; the shared one is read from a mirror under
+    --data-dir, which is brought up to date first.
     """
     for stream in (sys.stdout, sys.stderr):
         if hasattr(stream, "reconfigure"):
@@ -3576,7 +3623,11 @@ def lab_query(
             sql = one_select(sql)
         if out is not None:
             file_format(out)
-        con = open_reading(data_dir / LAB_DATABASE)
+        database = data_dir / LAB_DATABASE
+        if source is None:
+            local = database.is_file() or shared_bucket() is None
+            source = Source.LOCAL if local else Source.BUCKET
+        con = open_reading(database) if source is Source.LOCAL else _open_shared(data_dir)
         try:
             if sql is None:
                 held = relations(con)
@@ -3613,6 +3664,58 @@ def lab_query(
         typer.echo(", ".join(f"{name} {kind}" for name, kind in written.columns))
 
 
+@lab_app.command("export")
+def lab_export(
+    report: list[str] = typer.Option(
+        [], "--report", help="Report URL or code to send alone; repeatable"
+    ),
+    ours_only: bool = typer.Option(
+        False, "--ours-only", help="Send nothing of other guilds, and take back what the bucket "
+        "holds of them"
+    ),
+    data_dir: Path = typer.Option(
+        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
+    ),
+) -> None:
+    """Send the lab's base to the private bucket, for the raid's officers to read with
+    `lab query`: each report whose rows the bucket lacks or holds otherwise, and nothing else.
+
+    Spends no quota. No report of another guild is named.
+    """
+    if hasattr(sys.stdout, "reconfigure"):
+        sys.stdout.reconfigure(encoding="utf-8")
+
+    try:
+        codes = [parse_report_url(one)[0] for one in report]
+        bucket = shared_bucket()
+        if bucket is None:
+            raise StoreError(
+                f"No bucket is named here: set {', '.join(SETTINGS)}, in your environment or in "
+                "a .env file (see .env.example)"
+            )
+        con = open_reading(data_dir / LAB_DATABASE)
+        try:
+            exported, manifest = export(
+                con, bucket, only=codes, ours_only=ours_only,
+                say=lambda line: typer.echo(line, err=True),
+            )
+        finally:
+            con.close()
+        (data_dir / LAB_SHARED).write_text(manifest.model_dump_json(indent=1), encoding="utf-8")
+        held = versions(bucket)
+    except (ValueError, OSError, StoreError) as error:
+        typer.echo(str(error), err=True)
+        raise typer.Exit(1) from error
+
+    typer.echo(
+        f"{exported.ours} of our reports and {exported.others} of other guilds sent, "
+        f"{exported.size / 1e6:.1f} MB"
+    )
+    if exported.withdrawn:
+        typer.echo(f"{exported.withdrawn} kills of other guilds taken back from the bucket")
+    typer.echo(f"the bucket holds schema version {', '.join(str(version) for version in held)}")
+
+
 @lab_app.command("compress")
 def lab_compress(
     yes: bool = typer.Option(
```

In `src/wowperf/lab/store.py`:

```diff
@@ -1147,7 +1147,9 @@ def open_reading(database: Path) -> Connection:
     """
     if not database.is_file():
         raise DatabaseUnavailable(
-            f"There is no lab database at {database}; `wowperf lab provision <report>` makes one"
+            f"There is no lab database at {database}: `wowperf lab provision <report>` makes one, "
+            "and `wowperf lab query` reads the raid's shared one where a bucket is named "
+            "(WOWPERF_R2_ENDPOINT and the three beside it in .env.example)"
         )
     try:
         con = _patiently(
```

- [ ] **Step 5: Document them**

"Never leaves the machine" stops being true here, and so changes here.

In `CLAUDE.md`:

```diff
@@ -94,15 +94,15 @@ table says otherwise:
 
 | Invariant | Core | Lab |
 | --- | --- | --- |
-| No corpus of other players' logs | yes | no: a local store that never leaves the machine, with a purge, by the repository owner's decision of 2026-12-19. RPGLogs §2c still binds both: one API client, never several credentials |
+| No corpus of other players' logs | yes | no: a local store with a purge, by the repository owner's decision of 2026-12-19, shared with the raid's officers alone through a private bucket the purge reaches, by theirs of 2026-12-28. RPGLogs §2c still binds both: one API client, never several credentials |
 | Page language | English | French |
 | Boss knowledge | none | in the component's own data files, one per boss, under `data/lab/bosses/` |
 | A figure comes from tested code | always | always, or the figure carries the badge `exploratory` |
 | The page's script | shows, hides and highlights, and shows, hides and positions pre-rendered tooltips, which start hidden; the page hides nothing else before it runs | what `.claude/rules/lab.md` lists under "What a page's script may do"; `tests/lab/page_rules.py` holds the lab's pages to the rest |
 
 The core never imports the lab. `src/wowperf/cli.py`, the composition root, is the one module
-outside `src/wowperf/lab/` that may, to register its commands. DuckDB is imported under
-`src/wowperf/lab/` alone. `tests/test_boundaries.py` enforces both.
+outside `src/wowperf/lab/` that may, to register its commands. DuckDB and `obstore`
+are imported under `src/wowperf/lab/` alone. `tests/test_boundaries.py` enforces both.
 
 Every page starts from the **common base**, `src/wowperf/adapters/render/base/`: `base.css`,
 the palette and the parts any page draws, and `tips.js`, the tooltip engine. It is the one folder
@@ -152,7 +152,8 @@ the bands and the raider's page — and each of its commands in full, is in `.cl
 | `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights and against the kills of other guilds, as `boss-<encounter>-<difficulty>.html` under `--out`; offline |
 | `uv run wowperf lab player <name> [--boss ID] [--night REPORT] [--data-dir DIR] [--out DIR]` | Write one raider's page at a boss, beside the players of their specialisation in the kills, as `<name>-<encounter>.html` and `<name>-<encounter>.measures.json` under `--out`'s `players/`; offline |
 | `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board, `--count` of them (default 50), and fetch each into the raw store as another guild's; spends quota, leaving `--reserve` unspent |
-| `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--data-dir DIR]` | Ask the lab's base one `SELECT`, read-only, and print or write the answer; the one door to it from outside this repository; offline |
+| `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--source local\|bucket] [--data-dir DIR]` | Ask the lab's base one `SELECT`, read-only, and print or write the answer; the one door to it from outside this repository; offline, unless the base is the shared one |
+| `uv run wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]` | Send the lab's base to the private bucket the officers read, what changed alone; `--ours-only` takes the other guilds' kills back from it |
 | `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Gzip the raw store's large streams still in plain JSON; only counts without `--yes` |
 | `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the lab holds of other guilds, at one boss or at every one; without `--yes` it only counts what would go; for good; offline |
 
```

In `.claude/rules/lab.md`:

```diff
@@ -189,7 +189,18 @@ holds in `VIEW_NOTES` (`views.py`), `positions` in `POSITIONS_NOTE` (`store.py`)
 read through it is `exploratory`: a question asked again and again becomes a tested view. Each view says what it
 holds in `VIEW_NOTES` (`views.py`), `positions` in `POSITIONS_NOTE` (`store.py`), and a mechanic's in its
 `view_notes`; `--schema` prints them all.
 
+## Sharing the base
+
+`lab export` (`share.py`) writes one Parquet file per table and per report to a private Cloudflare R2 bucket
+(`bucket.py`), and a manifest that names every one. A report's folder is named by a digest of its rows, so no file is
+ever changed: rows that differ go in a new folder, the manifest is written after them, and what it no longer names is
+swept. The digest is DuckDB's own hash, so another version of DuckDB may send everything again. An officer's
+`lab query` keeps a mirror under `--data-dir` (`mirror.py`): it fetches what the manifest names and it lacks, drops
+what the manifest no longer names, and makes this code's views over the files. A mechanic's files another
+version of it wrote are left out of the mirror; which version read each pull is in `mechanic_pulls`, as in the base. One person exports at a time: nothing locks the manifest.
+No test may reach the bucket: `tests/lab/conftest.py` keeps the one a `.env` names away from them.
+
 ## The commands, in full
 
 | Command | Role |
@@ -200,7 +211,8 @@ again becomes a tested view. Each view says what it holds in `VIEW_NOTES`, or in
 | `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss and how fast, each player's deaths and each add type's waves over the latest four nights, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night, and on one whose file holds a `[doomscale]` how many of those eggs were taken and delivered; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab player <name> [--boss ID] [--night REPORT] [--data-dir DIR] [--out DIR]` | Write one raider's page at a boss, in French and for them to read, from the raid lab's database: what other players gave them, their damage by phase and by target, and their cycle, which is their spells by the minute, their damage cooldowns, the time without a cast and what they keep up on enemies and on themself, over that night and the two before it, beside the players of their specialisation in the kills of other guilds nearest that night's item level; then their survival, which is their deaths before each loss, what they had left at each death of that night, their defensives, and how often each ability the night page measures touches them and finds them already hurt, the deaths and the hits beside the others of their role in the raid and beside the players of that role in those kills; then how they move, which is their time without a cast spent running or standing, and the moments where they run well beyond those players of their specialisation, or are thrown or leap where few of those are, on both halves of the night's pulls, a tank beside the tanks the same enemy strikes, each with what is cast then, whom they fight before and after, its map with the bosses and how many of the raid move apart from their own peers then; it opens on the raider's note when `notes/players/` under `--data-dir` holds one, then on what became of the points of the validated note of their night before, and on the few measures with a good way to move, each with a verdict against that night, the earlier nights read at this one's moments; damage a second is read beside those who received the same as they did, Power Infusion first, and where fewer than three did the page says so instead; it names no other raider, guild, server or player; `<name>` is `Name`, or `Name-Server` where two servers share it; the boss and the night default to those of their latest pull, and a healer's page has no damage; a pull of that night at another difficulty than their first is left out, and said; writes `<name>-<encounter>.html` and `<name>-<encounter>.measures.json`, the name in lower case with its accents kept, under `--out`'s `players/` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each into the raid lab's raw store as another guild's, with its buffs, its debuffs on enemies and its enemy casters' places as ours have them, and without aura tables, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, unless it lacks one of those streams, which is then fetched alone, or nothing there says when it ended, and it is then fetched whole again, and no guild, server or player is named |
-| `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--data-dir DIR]` | Ask the raid lab's database one question, a single `SELECT` or `WITH` given as the argument or in `--file`, and print its answer as CSV on stdout, NULL written `NULL`, cut at `--limit` rows (default 200) with a line on stderr saying so; or write the whole of it to `--out`, as CSV, JSON or Parquet by the file's extension, and print how many rows and which columns; or, with `--schema`, print every table and every view with its columns, their types and what each view holds; anything but one statement that reads is refused before the database is opened; it waits up to a minute for a load to let go of the file, and changes nothing; a figure read this way is exploratory; offline, spends nothing |
+| `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--source local\|bucket] [--data-dir DIR]` | Ask the raid lab's database one question, a single `SELECT` or `WITH` given as the argument or in `--file`, and print its answer as CSV on stdout, NULL written `NULL`, cut at `--limit` rows (default 200) with a line on stderr saying so; or write the whole of it to `--out`, as CSV, JSON or Parquet by the file's extension, and print how many rows and which columns; or, with `--schema`, print every table and every view with its columns, their types and what each view holds; anything but one statement that reads is refused before the database is opened; it waits up to a minute for a load to let go of the file, and changes nothing; a figure read this way is exploratory; `--source bucket`, the default where there is no local database and a bucket is named, reads the one `lab export` shared, from a mirror under `--data-dir` it brings up to date first, or as it stands where the bucket does not answer, which it says; offline but for that, spends nothing |
+| `uv run wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]` | Send the raid lab's database to the private bucket named by the four `WOWPERF_R2_` settings of the environment or `.env`, for the raid's officers to read with `lab query`: every report, ours and the kills of other guilds, whose rows the bucket lacks or holds otherwise, and the kill boards' tables, or the reports `--report` names alone; nothing is sent twice, and a run stopped partway goes on from there; `--ours-only` sends nothing of other guilds and takes back what the bucket holds of them; prints how many reports and bytes went and the schema versions the bucket holds, an older one staying until it is removed by hand; names no report of another guild; spends no quota |
 | `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Put under gzip the streams of the raid lab's raw store the lab keeps compressed (`COMPRESSED`, `raw_store.py`) and that are still there as plain JSON, ours and the other guilds': each file's own bytes, the plain one removed only once its compressed copy is on the disk and gives them back, so that a run stopped partway is finished by another; a plain file with an answer its compressed one lacks is left beside it and named, and the command exits 1; the lab reads either file, so nothing is loaded again, but a version of wowperf without this command sees none of these streams once compressed, and would fetch those pulls again, whether this command wrote them or `lab provision`, `lab follow` or `lab references` did, which write them compressed from the first; without `--yes` it only counts; run it while no other lab command is running; offline, spends nothing |
 | `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the raid lab holds of other guilds, at one boss or at every one: their kills, the draws of the kill boards and every row made from either, then write the database afresh so that it gives its space back; our nights, the notes, the plans and the pages already written stay; without `--yes` it only counts what would go; for good, since a kill fetched again spends quota, and a night's or a raider's note that quotes the kills is then refused; offline, spends nothing |
 
@@ -214,4 +226,4 @@ fetched for; `lab references` files each kill it draws as another guild's; `lab
 `lab plan`, and both for `lab night`.
 `lab provision`, `lab follow` and `lab references` print their spend broken down by operation, `lab load`
 reads only the lab's raw store, and none of `lab load`, `lab night`, `lab plan`, `lab boss`, `lab player`,
-`lab query`, `lab compress` and `lab purge` spends anything.
+`lab query`, `lab export`, `lab compress` and `lab purge` spends anything.
```

In `README.md`:

```diff
@@ -168,13 +168,15 @@ item level, and answers the recurring questions from it, offline. Its pages are
 | `lab player <name>` | the database, and the raider's note where there is one | one raider's page at a boss, and its measures as JSON |
 | `lab plan <url>` | the database | a draft plan of raid cooldowns, over no existing file |
 | `lab query "<sql>"` | the database | the answer to one `SELECT`, printed or written to a file |
+| `lab export` | the database | the same rows as files in a private bucket, for the raid's officers |
 | `lab compress` | the raw store | the large streams still there as plain JSON, under gzip; it only counts them without `--yes` |
 | `lab purge` | the raw store and the database | nothing: it removes what the lab holds of other guilds, and only counts it without `--yes` |
 
-Only the first three touch the network. They print what they spent, and `--reserve` leaves a
+Only the first three ask Warcraft Logs for anything. They print what they spent, and `--reserve` leaves a
 share of the hourly budget unspent so that other commands can still run. The rest read the
 database and spend nothing. Every one takes `--data-dir` (default `lab-data/`), and those that
-write a page take `--out` (default `out/lab/`). `lab references` needs a night of yours at the
+write a page take `--out` (default `out/lab/`). `lab export`, and `lab query` and `lab purge` where a
+bucket is named in `.env`, reach that bucket. `lab references` needs a night of yours at the
 boss in the database first.
 
 A night page says what killed and how fast, whether the raid is hit too often or does not survive
```

In `docs/how-it-works.md`:

```diff
@@ -424,6 +424,7 @@ src/wowperf/
     ├── store.py           the DuckDB schema, and the loader that fills it from the raw store — `lab load`
     ├── views.py           the stored judgements counted and joined, never re-judged
     ├── query.py           one read-only question to the database, and what it holds — `lab query`
+    ├── bucket.py · share.py · mirror.py    the database shared as files, and an officer's copy of them — `lab export`
     ├── night.py · boss.py · player.py · plan.py · compress.py · purge.py    the command each is named after
     ├── *_rows.py          what one block of a page reads from the database
     ├── *_model.py         that block's pure view model, every figure written out
@@ -507,11 +508,13 @@ The raid lab's commands sit under `wowperf lab`, and write their pages in French
 | `lab player` | the database, and the raider's note where there is one | one raider's page at a boss + its measures as JSON |
 | `lab plan` | the database | a draft plan of raid cooldowns, over no existing file |
 | `lab query` | the database | the answer to one `SELECT`, printed or written to a file |
+| `lab export` | the database | the same rows as files in a private bucket, for the raid's officers |
 | `lab compress` | the raw store | the large streams still there as plain JSON, under gzip |
 | `lab purge` | the raw store and the database | nothing: it removes what the lab holds of other guilds |
 
-Only `lab provision`, `lab follow` and `lab references` touch the network. The others read the
-lab's own store and spend nothing.
+Only `lab provision`, `lab follow` and `lab references` ask Warcraft Logs for anything. The others read
+the lab's own store and spend nothing; `lab export`, and `lab query` and `lab purge` where a bucket is
+named, reach that bucket too.
 
 `raid` drops time decomposition, trash efficiency and the activity half of the player analysis — a
 boss fight has no keystone timer, no enemy-forces requirement, and no pull windows.
```

- [ ] **Step 6: Run the tests, the lint and the types**

Run: `uv run pytest tests/lab/test_lab_cli.py tests/lab/test_mirror.py tests/test_claude_md.py tests/test_skills.py -n auto --dist worksteal`, then `uv run ruff check .`, then `uv run mypy`
Expected: every test passes, `All checks passed!`, `Success: no issues found`.

- [ ] **Step 7: Commit**

```bash
git add src/wowperf/cli.py src/wowperf/lab/store.py CLAUDE.md .claude/rules/lab.md README.md docs/how-it-works.md tests/lab/conftest.py tests/lab/test_lab_cli.py
```

```bash
git commit -F - <<'EOF'
Add lab export, and read the shared base with lab query

An officer with a reading token and no lab of their own asks the same questions
of the same views. The lab's tests are kept away from the bucket a .env names:
one of them purges.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
EOF
```

### Task 8: The purge reaches the bucket

What is held on the machine goes first, whatever the bucket answers. The same command then finishes the bucket's part, even once nothing is held here any more.

**Files:**
- Modify: `src/wowperf/cli.py`, `CLAUDE.md`, `.claude/rules/lab.md`
- Test: `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: `shared_kills`, `finish_withdrawal`, `withdraw`, `read_manifest` (task 5); `shared_bucket`, `LAB_SHARED` (task 7).
- Produces: `lab purge`, whose flags do not change, also takes the kills back from the bucket.

- [ ] **Step 1: Write the failing tests**

In `tests/lab/test_lab_cli.py`:

```diff
@@ -25,7 +25,7 @@ from tests.test_cli import plain
 from wowperf.adapters.wcl.client import RateLimitExceeded
 from wowperf.adapters.wcl.queries import KILL_BOARD_QUERY
 from wowperf.cli import app
-from wowperf.lab.bucket import Bucket
+from wowperf.lab.bucket import Bucket, BucketError
 from wowperf.lab.player import file_name
 from wowperf.lab.provision import provision_report
 from wowperf.lab.raw_store import RawEntry, RawStore
@@ -2390,3 +2390,127 @@ def test_export_without_a_bucket_names_the_settings(tmp_path: Path) -> None:
 
     assert result.exit_code == 1
     assert "WOWPERF_R2_ENDPOINT, WOWPERF_R2_BUCKET" in result.stderr
+
+
+def test_purge_counts_then_takes_back_what_the_bucket_holds(
+    shared_folder: Path, tmp_path: Path
+) -> None:
+    two_bosses_of_theirs(tmp_path)
+    exported(tmp_path)
+    purge = ["lab", "purge", "--data-dir", str(tmp_path)]
+
+    counted = runner.invoke(app, purge)
+    assert "The bucket holds 2 kills of other guilds" in counted.stdout
+    assert len(list(shared_folder.glob("*/others/*"))) == 2
+
+    purged = runner.invoke(app, [*purge, "--yes"])
+
+    assert purged.exit_code == 0, purged.stderr
+    assert "2 kills taken back from the bucket" in purged.stdout
+    assert not list(shared_folder.rglob("others/*/*/*.parquet"))
+    assert "refkill" not in purged.stdout + purged.stderr
+
+
+def test_a_purge_the_bucket_refused_is_finished_by_the_same_command(
+    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    two_bosses_of_theirs(tmp_path)
+    exported(tmp_path)
+    purge = ["lab", "purge", "--yes", "--data-dir", str(tmp_path)]
+
+    class ReadOnly(Bucket):
+        def write(self, name: str, content: bytes) -> None:
+            raise BucketError("The bucket refused to write")
+
+    with monkeypatch.context() as refusing:
+        refusing.setattr(
+            "wowperf.cli.shared_bucket", lambda: ReadOnly(LocalStore(str(shared_folder)))
+        )
+        refused = runner.invoke(app, purge)
+    finished = runner.invoke(app, purge)
+
+    assert refused.exit_code == 1
+    assert "the bucket still holds 2 of these kills" in refused.stderr
+    assert fights_in(tmp_path / "lab.duckdb") == [(22,)]
+    assert finished.exit_code == 0, finished.stderr
+    assert "2 kills taken back from the bucket" in finished.stdout
+
+
+def test_a_purge_goes_on_here_where_the_bucket_does_not_answer(
+    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    two_bosses_of_theirs(tmp_path)
+    exported(tmp_path)
+
+    class Unanswering(Bucket):
+        def folders(self) -> list[str]:
+            raise BucketError("The bucket did not answer")
+
+    with monkeypatch.context() as away:
+        away.setattr(
+            "wowperf.cli.shared_bucket", lambda: Unanswering(LocalStore(str(shared_folder)))
+        )
+        result = runner.invoke(app, ["lab", "purge", "--yes", "--data-dir", str(tmp_path)])
+
+    assert result.exit_code == 1
+    assert fights_in(tmp_path / "lab.duckdb") == [(22,)]
+    assert "the bucket may still hold their kills" in result.stderr
+
+
+def test_a_purge_at_one_boss_reaches_the_bucket_once_nothing_is_held_here(
+    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    two_bosses_of_theirs(tmp_path)
+    exported(tmp_path)
+    purge = ["lab", "purge", "--yes", "--boss", "3492", "--data-dir", str(tmp_path)]
+    with monkeypatch.context() as unnamed:
+        unnamed.setattr("wowperf.cli.shared_bucket", lambda: None)
+        assert runner.invoke(app, purge).exit_code == 0
+
+    result = runner.invoke(app, purge)
+
+    assert result.exit_code == 0, result.stderr
+    assert "1 kill taken back from the bucket" in result.stdout
+
+
+def test_a_purge_removes_the_files_an_earlier_one_left_in_the_bucket(
+    shared_folder: Path, tmp_path: Path
+) -> None:
+    two_bosses_of_theirs(tmp_path)
+    exported(tmp_path)
+    purge = ["lab", "purge", "--yes", "--data-dir", str(tmp_path)]
+    runner.invoke(app, purge)
+    left = shared_folder / f"v{SCHEMA_VERSION}" / "others" / "refkillA" / "abc" / "deaths.parquet"
+    left.parent.mkdir(parents=True)
+    left.write_bytes(b"a kill")
+
+    result = runner.invoke(app, purge)
+
+    assert result.exit_code == 0, result.stderr
+    assert not left.exists()
+
+
+def test_a_purge_that_reached_the_bucket_leaves_nothing_to_say_later(
+    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    two_bosses_of_theirs(tmp_path)
+    exported(tmp_path)
+    purge = ["lab", "purge", "--yes", "--data-dir", str(tmp_path)]
+    runner.invoke(app, purge)
+    monkeypatch.setattr("wowperf.cli.shared_bucket", lambda: None)
+
+    assert "still holds" not in runner.invoke(app, purge).stderr
+
+
+def test_a_purge_without_the_bucket_s_settings_says_what_it_still_holds(
+    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    two_bosses_of_theirs(tmp_path)
+    exported(tmp_path)
+    monkeypatch.setattr("wowperf.cli.shared_bucket", lambda: None)
+
+    result = runner.invoke(app, ["lab", "purge", "--yes", "--data-dir", str(tmp_path)])
+
+    assert result.exit_code == 0, result.stderr
+    assert "The bucket still holds 2 kills of other guilds" in result.stderr
+    assert "WOWPERF_R2_ENDPOINT" in result.stderr
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_lab_cli.py -k purge -n 4`
Expected: 6 fail, the kills still being in the bucket or nothing being said of it. Those of the local purge pass, and so does `test_a_purge_that_reached_the_bucket_leaves_nothing_to_say_later`, which guards the code of the next step.

- [ ] **Step 3: Write it**

In `src/wowperf/cli.py`:

```diff
@@ -162,8 +162,23 @@ from wowperf.lab.query import (
 )
 from wowperf.lab.raw_store import SIDES, DamagedRawFile, NotInRawStore, RawStore, Side
 from wowperf.lab.references import ReferencesOutcome, draw_references, our_point_in
-from wowperf.lab.share import export, versions
-from wowperf.lab.store import LoadSummary, StoreError, load_into, open_reading, windows_held
+from wowperf.lab.share import (
+    Manifest,
+    export,
+    finish_withdrawal,
+    read_manifest,
+    shared_kills,
+    versions,
+    withdraw,
+)
+from wowperf.lab.store import (
+    SCHEMA_VERSION,
+    LoadSummary,
+    StoreError,
+    load_into,
+    open_reading,
+    windows_held,
+)
 from wowperf.urls import CharacterRef, parse_character_url, parse_report_url
 
 app = typer.Typer(help="Analyse World of Warcraft logs and report what to improve.")
@@ -3795,7 +3810,8 @@ def lab_purge(
     """Remove what the lab holds of other guilds: their kills, the draws of the kill boards and
     every row made from them. Our nights, the notes, the plans and the pages already written stay.
 
-    Offline. No guild, report or player is named.
+    Where a bucket is named here, what it holds of them goes too, after the rest: the only step
+    that is not offline. No guild, report or player is named.
     """
     if hasattr(sys.stdout, "reconfigure"):
         sys.stdout.reconfigure(encoding="utf-8")
@@ -3803,6 +3819,8 @@ def lab_purge(
     store = RawStore(data_dir / LAB_RAW_SUBDIR)
     database = data_dir / LAB_DATABASE
     try:
+        bucket = shared_bucket()
+        shared = _shared_with_officers(bucket, boss, finish=yes)
         # What a purge that was stopped had already moved aside belongs to no boss any more.
         finished = yes and store.finish_removal()
         if finished:
@@ -3813,9 +3831,12 @@ def lab_purge(
         unplaced = (
             f"{holdings.unplaced} kill{'' if one else 's'} whose files do not say of which boss"
         )
-        if not going and finished:
+        # Where the bucket did not say what it holds, it is asked again once this is done.
+        ended = not going and shared == 0
+        if ended and finished:
+            _echo_left_in_bucket(data_dir, bucket)
             return
-        if not going and boss is not None:
+        if ended and boss is not None:
             listing = [
                 f"{held.encounter_id} ({held.boss})" if held.boss else str(held.encounter_id)
                 for held in holdings.bosses
@@ -3826,8 +3847,9 @@ def lab_purge(
                 f"The lab holds nothing of other guilds at boss {boss}; it holds: "
                 f"{', '.join(listing) or 'nothing of theirs at any boss'}"
             )
-        if not (going or holdings.unplaced or holdings.size):
+        if ended and not (holdings.unplaced or holdings.size):
             typer.echo("The lab holds nothing of other guilds.")
+            _echo_left_in_bucket(data_dir, bucket)
             return
         for held in going:
             typer.echo(_their_holding(held))
@@ -3840,6 +3862,11 @@ def lab_purge(
                 f"{unplaced} stay{'s' if one else ''}: only a purge without --boss removes "
                 f"{'it' if one else 'them'}"
             )
+        if shared:
+            typer.echo(
+                f"The bucket holds {shared} kill{'' if shared == 1 else 's'} of other guilds in "
+                "the reports to take back from it"
+            )
         if not yes:
             typer.echo(
                 "Nothing was removed. Add --yes to remove this for good: a kill fetched again "
@@ -3858,6 +3885,58 @@ def lab_purge(
             f"Report {code} is one of ours, and not every pull of it is loaded now: run "
             f"`wowperf lab load {code}`"
         )
+    if bucket is None:
+        _echo_left_in_bucket(data_dir, bucket)
+        return
+    try:
+        taken = withdraw(bucket, boss)
+        manifest = read_manifest(bucket, SCHEMA_VERSION)
+    except StoreError as error:
+        left = f"still holds {shared} of these kills" if shared else "may still hold their kills"
+        typer.echo(
+            f"The lab's own copy is gone, and the bucket {left}: {error}. Run the same command "
+            "again once that is put right.",
+            err=True,
+        )
+        raise typer.Exit(1) from error
+    last = data_dir / LAB_SHARED
+    if manifest is not None and last.is_file():
+        last.write_text(manifest.model_dump_json(indent=1), encoding="utf-8")
+    if taken:
+        typer.echo(
+            f"{taken} kill{'' if taken == 1 else 's'} taken back from the bucket; an officer's "
+            "mirror drops them at its next `wowperf lab query`"
+        )
+
+
+def _shared_with_officers(bucket: Bucket | None, boss: int | None, *, finish: bool) -> int | None:
+    """How many kills of other guilds the bucket holds at this boss or at any, 0 without a bucket.
+    None where it does not say, which stops nothing: what is held here goes all the same. With
+    `finish`, the files an earlier purge that was stopped had left there go first."""
+    if bucket is None:
+        return 0
+    try:
+        if finish:
+            finish_withdrawal(bucket)
+        return shared_kills(bucket, boss)
+    except StoreError as error:
+        typer.secho(f"{error}; what it holds is not known", err=True, fg="yellow")
+        return None
+
+
+def _echo_left_in_bucket(data_dir: Path, bucket: Bucket | None) -> None:
+    """Say what an earlier export left in a bucket this purge has no settings to reach."""
+    last = data_dir / LAB_SHARED
+    if bucket is not None or not last.is_file():
+        return
+    manifest = Manifest.model_validate_json(last.read_bytes())
+    if kills := sum(report.pulls for report in manifest.theirs()):
+        typer.secho(
+            f"The bucket still holds {kills} kills of other guilds, as this machine last wrote it "
+            f"({manifest.written_at}), and is not named here: set {', '.join(SETTINGS)}, then run "
+            "this again",
+            err=True, fg="yellow",
+        )
 
 
 if __name__ == "__main__":
```

- [ ] **Step 4: Document it**

In `CLAUDE.md`:

```diff
@@ -155,7 +155,7 @@ the bands and the raider's page — and each of its commands in full, is in `.cl
 | `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--source local\|bucket] [--data-dir DIR]` | Ask the lab's base one `SELECT`, read-only, and print or write the answer; the one door to it from outside this repository; offline, unless the base is the shared one |
 | `uv run wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]` | Send the lab's base to the private bucket the officers read, what changed alone; `--ours-only` takes the other guilds' kills back from it |
 | `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Gzip the raw store's large streams still in plain JSON; only counts without `--yes` |
-| `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the lab holds of other guilds, at one boss or at every one; without `--yes` it only counts what would go; for good; offline |
+| `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the lab holds of other guilds, at one boss or at every one; in the shared bucket too; without `--yes` it only counts what would go; for good |
 
 Five commands read a report and take a report URL or a bare report code; `character` takes a
 character page URL instead, with `?zone=` or `--zone` naming the season. Each prints what
```

In `.claude/rules/lab.md`:

```diff
@@ -214,7 +214,7 @@ No test may reach the bucket: `tests/lab/conftest.py` keeps the one a `.env` nam
 | `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--source local\|bucket] [--data-dir DIR]` | Ask the raid lab's database one question, a single `SELECT` or `WITH` given as the argument or in `--file`, and print its answer as CSV on stdout, NULL written `NULL`, cut at `--limit` rows (default 200) with a line on stderr saying so; or write the whole of it to `--out`, as CSV, JSON or Parquet by the file's extension, and print how many rows and which columns; or, with `--schema`, print every table and every view with its columns, their types and what each view holds; anything but one statement that reads is refused before the database is opened; it waits up to a minute for a load to let go of the file, and changes nothing; a figure read this way is exploratory; `--source bucket`, the default where there is no local database and a bucket is named, reads the one `lab export` shared, from a mirror under `--data-dir` it brings up to date first, or as it stands where the bucket does not answer, which it says; offline but for that, spends nothing |
 | `uv run wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]` | Send the raid lab's database to the private bucket named by the four `WOWPERF_R2_` settings of the environment or `.env`, for the raid's officers to read with `lab query`: every report, ours and the kills of other guilds, whose rows the bucket lacks or holds otherwise, and the kill boards' tables, or the reports `--report` names alone; nothing is sent twice, and a run stopped partway goes on from there; `--ours-only` sends nothing of other guilds and takes back what the bucket holds of them; prints how many reports and bytes went and the schema versions the bucket holds, an older one staying until it is removed by hand; names no report of another guild; spends no quota |
 | `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Put under gzip the streams of the raid lab's raw store the lab keeps compressed (`COMPRESSED`, `raw_store.py`) and that are still there as plain JSON, ours and the other guilds': each file's own bytes, the plain one removed only once its compressed copy is on the disk and gives them back, so that a run stopped partway is finished by another; a plain file with an answer its compressed one lacks is left beside it and named, and the command exits 1; the lab reads either file, so nothing is loaded again, but a version of wowperf without this command sees none of these streams once compressed, and would fetch those pulls again, whether this command wrote them or `lab provision`, `lab follow` or `lab references` did, which write them compressed from the first; without `--yes` it only counts; run it while no other lab command is running; offline, spends nothing |
-| `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the raid lab holds of other guilds, at one boss or at every one: their kills, the draws of the kill boards and every row made from either, then write the database afresh so that it gives its space back; our nights, the notes, the plans and the pages already written stay; without `--yes` it only counts what would go; for good, since a kill fetched again spends quota, and a night's or a raider's note that quotes the kills is then refused; offline, spends nothing |
+| `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the raid lab holds of other guilds, at one boss or at every one: their kills, the draws of the kill boards and every row made from either, then write the database afresh so that it gives its space back; our nights, the notes, the plans and the pages already written stay; then take the same kills, with every kill board's tables, back from the bucket where one is named, or say how many an export from this machine left there; without `--yes` it only counts what would go; for good, since a kill fetched again spends quota, and a night's or a raider's note that quotes the kills is then refused; offline but for the bucket, spends nothing |
 
 The raid lab's `lab provision`, `lab follow`, `lab load`,
 `lab night` and `lab plan` also take a report URL or a bare report code; `lab boss` and `lab references` take an
```

- [ ] **Step 5: Run the tests, the lint and the types**

Run: `uv run pytest tests/lab/test_lab_cli.py tests/lab/test_purge.py tests/test_claude_md.py -n auto --dist worksteal`, then `uv run ruff check .`, then `uv run mypy`
Expected: every test passes, `All checks passed!`, `Success: no issues found`.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/cli.py CLAUDE.md .claude/rules/lab.md tests/lab/test_lab_cli.py
```

```bash
git commit -F - <<'EOF'
Make the purge reach the shared bucket

Other guilds' kills are kept on the condition that they can be removed. Shared
in a bucket, a purge of this machine alone would have left them there.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
EOF
```

### Task 9: The live test

**Files:**
- Create: `tests/e2e/test_lab_bucket_e2e.py`

**Interfaces:**
- Consumes: everything tasks 4 to 6 produce; `build_two_sides`.
- Produces: nothing a later task uses.

- [ ] **Step 1: Write the test**

Create `tests/e2e/test_lab_bucket_e2e.py`:

```python
# ABOUTME: End-to-end: a small lab shared through a real bucket, mirrored, and taken back from it.
# ABOUTME: Needs the four WOWPERF_R2_ settings and a bucket of its own; spends no quota. Marked e2e.

import os
from pathlib import Path

import pytest

from tests.lab.two_sides import build_two_sides
from wowperf.adapters.config.dotenv import apply_dotenv
from wowperf.lab.bucket import BUCKET, SETTINGS, Bucket, open_bucket
from wowperf.lab.mirror import bring_up_to_date, open_mirror
from wowperf.lab.share import export, shared_kills, version_folder, withdraw
from wowperf.lab.store import SCHEMA_VERSION, open_reading

OWN = "WOWPERF_E2E_R2_BUCKET"
TOP = version_folder(SCHEMA_VERSION)


@pytest.fixture
def bucket() -> Bucket:
    """The end-to-end test's own bucket, never the one the raid's base is shared through."""
    apply_dotenv(Path.cwd() / ".env", os.environ)
    own = os.environ.get(OWN)
    if not own:
        pytest.fail(f"Set {OWN} to an empty bucket of its own, beside {', '.join(SETTINGS)}")
    if own == os.environ.get(BUCKET):
        pytest.fail(f"{OWN} names the bucket the base is shared through, which this test empties")
    opened = open_bucket({**os.environ, BUCKET: own})
    assert opened is not None
    return opened


@pytest.mark.e2e
def test_a_base_goes_through_the_bucket_and_its_kills_come_back_out(
    bucket: Bucket, tmp_path: Path
) -> None:
    root = build_two_sides(tmp_path / "lab")
    base = open_reading(root / "lab.duckdb")
    try:
        exported, _ = export(base, bucket)
        again, _ = export(base, bucket)
        assert exported.ours + exported.others == 3
        assert (again.ours, again.others, again.size) == (0, 0, 0)

        mirrored = bring_up_to_date(bucket, tmp_path / "mirror")
        assert not mirrored.offline
        mirror = open_mirror(tmp_path / "mirror", mirrored.manifest)
        try:
            for name in ("fights", "damage_done", "positions", "death_detail"):
                asked = f"SELECT * FROM {name} ORDER BY ALL"
                assert mirror.execute(asked).fetchall() == base.execute(asked).fetchall()
        finally:
            mirror.close()
    finally:
        base.close()

    assert withdraw(bucket) == 3
    assert shared_kills(bucket) == 0
    assert not [name for name in bucket.names(TOP) if "/others/" in name or "/board/" in name]
    bucket.remove(bucket.names(TOP))
    assert bucket.folders() == []
```

- [ ] **Step 2: Run it against the test bucket**

Run: `uv run pytest tests/e2e/test_lab_bucket_e2e.py -m e2e`
Expected: 1 passed. It sends made-up rows only, spends no quota, and fails by name where a setting is missing.

- [ ] **Step 3: Run the whole offline suite, the lint and the types**

Run: `uv run pytest -n auto --dist worksteal`, then `uv run ruff check .`, then `uv run mypy`
Expected: every test passes, `All checks passed!`, `Success: no issues found`.

- [ ] **Step 4: Commit**

```bash
git add tests/e2e/test_lab_bucket_e2e.py
```

```bash
git commit -F - <<'EOF'
Test the sharing against a real bucket

A folder stands for the bucket everywhere else, so nothing else would notice a
token that cannot remove a file or an endpoint that lists otherwise.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
EOF
```

### Task 10: The real base, and closing the plan

**Files:**
- Modify: `docs/plans/2026-12-28-lab-shared-base-design.md`, `docs/plans/2026-12-19-raid-lab-design.md`, `docs/plans/README.md`
- Delete: this plan

**Interfaces:**
- Consumes: the commands of tasks 3, 7 and 8.
- Produces: the design, true of what was built.

- [ ] **Step 1: Send our nights alone, on the owner's word**

Run: `uv run wowperf lab export --ours-only`, twice, with `WOWPERF_R2_BUCKET` set for these runs alone to what the owner's `.env` gives `WOWPERF_E2E_R2_BUCKET`, the test bucket. Its name is written nowhere else.
Expected: 8 or more of our reports and 0 of other guilds, some 180 MB; then 0 and 0. Note how long the first took.

- [ ] **Step 2: Read them back as an officer would**

With the reading token, and a folder that holds no lab: `uv run wowperf lab query --data-dir <empty folder> --schema`, then the three questions of task 3 with `--out` on each side.
Expected: the same rows as `--source local` for our nights. Note the time of the first call, which fetches everything, and of the next.

- [ ] **Step 3: Take kills back for real, with made-up ones**

Task 9 has done it on the real bucket. **The kills of other guilds are not sent here.** Their first export is the owner's to run, `uv run wowperf lab export` with the settings as their `.env` holds them, once the terms are read.

- [ ] **Step 4: Empty the test bucket**

Our nights are still in it from step 1, and the live test of task 9 refuses a bucket that holds a file. No command of the lab removes our reports, `lab purge` included: the owner empties the bucket from Cloudflare's own page. The record step 1 left on this machine, `shared/v<N>.json` under `--data-dir`, names our nights alone, and the first export to the base's own bucket brings it up to that one.

Run, on the owner's word: `uv run pytest tests/e2e/test_lab_bucket_e2e.py -m e2e`
Expected: 1 passed.

- [ ] **Step 5: Close the plan**

In the design: the status says what is built, a section "What its plans settled" holds what the build changed and the figures measured on the real bucket, and section 11's list of what was left to check becomes its answers. In `2026-12-19-raid-lab-design.md`, the note of 2026-12-28 loses "not yet run on the real base". In `docs/plans/README.md`, the row's last cell names the two pull requests. Delete this plan with `git rm`, and have whatever names it name the pull request.

Run: `uv run python -m tests.design_index docs/plans`
Expected: `the index and every document named under docs/plans agree with the folder`.

- [ ] **Step 6: Commit, then hand the pull request to the owner**

```bash
git add docs/plans/2026-12-28-lab-shared-base-design.md docs/plans/2026-12-19-raid-lab-design.md docs/plans/README.md
```

```bash
git commit -F - <<'EOF'
Close the plan of the lab's shared base

The build is done; what it settled against the design is in the design.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
EOF
```

The change to `raid-strats` (design, section 8) is its own pull request, in that repository, after this one is merged.

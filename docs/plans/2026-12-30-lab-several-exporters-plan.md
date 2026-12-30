# An export several people can run: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The raid's officers send to the shared bucket beside the owner, at the same time too, and no report loses what the bucket holds of it, no purged kill comes back, and the manifest never names a file that is gone.

**Architecture:** The manifest is written only over the version that was read, and whoever is refused reads it again and decides again. A new module, `copies.py`, says what was read of each pull in two copies of one report, and joins two copies of another guild's. `export.py`, taken out of `share.py`, sends with those two; `share.py` keeps the manifest and the purge, which the manifest now remembers.

**Tech Stack:** Python, `obstore` (conditional `put`), DuckDB over Parquet files, Pydantic, Typer, pytest with xdist.

**Spec:** `docs/plans/2026-12-30-lab-several-exporters-design.md`, approved by the owner on 2026-12-30, the four choices of its section 9 included.

**It is built on pull request #198**, whose code `main` lacks on the day this is written: not one task applies before it is merged. The five patches were checked to apply on `main` (`00f26c25`) and that pull request (`9b87a30a`) put together.

**Where this code comes from.** Every block below was built and run in a throwaway copy of `9b87a30a`, then cut in tasks and played again in a clean one, task after task, each task's tests seen failing before its code. The outputs quoted are those of that second run. The live test and the bucket itself were never run. Where a block does not apply because `main` moved, the block says what to write, and the tests say whether it is right.

## Global Constraints

- **One pull request**, on a branch cut from `main` once #198 is merged. Tasks in order: each needs the one before.
- **Nothing reaches the real bucket, Warcraft Logs or `lab-data/`** but in task 6, on the owner's word for each step.
- `uv` only. Before anything: `uv sync`. In Git Bash, `export PYTHONUTF8=1`.
- Read `.claude/rules/code.md` and `.claude/rules/lab.md` before touching `src/` or `tests/`. A subagent may not load them by itself: name them in its brief.
- To apply a block, save it to a file and `git apply` it, or edit by hand. Read it either way: it is the change under review.
- Every code file opens on two `ABOUTME: ` lines. Lines of code are 100 characters at most.
- No real character name in `tests/`: `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` alone.
- No line the lab prints names another guild's report, nor a guild, a server or a player.
- `CLAUDE.md` stays under 24,000 bytes (`tests/test_claude_md.py`): it ends at 23,993, so a line added on `main` meanwhile has to be paid for.
- Commit messages in plain ASCII English, imperative mood, no prefix; the body says why. Never `--no-verify`, `--no-hooks` or `--no-pre-commit-hook`. Stage files by name.
- The check of every task, all three clean before its commit: `uv run ruff check .`, `uv run mypy`, and the tests the task names. The whole suite, `uv run pytest -q -n auto --dist worksteal`, before the pull request.

## The files

| File | Task | What it is responsible for |
| --- | --- | --- |
| `src/wowperf/lab/bucket.py` | 1 | a file read with its tag, written over that tag alone, and the dates of a folder |
| `tests/lab/folder_bucket.py` (new) | 1 | the tests' folder as a bucket that judges the condition |
| `src/wowperf/lab/copies.py` (new) | 2 | a copy of a report, what was read in it, whether it has all of another, and two made one |
| `src/wowperf/lab/raw_store.py` | 2 | whether what is kept of a kill, or of a boss's boards, was fetched since a moment |
| `src/wowperf/lab/share.py` | 4 | the manifest, its change under condition, and the purge |
| `src/wowperf/lab/export.py` (new) | 4 | what is sent, joined, left alone, held back and swept |
| `src/wowperf/lab/records.py` | 4 | a record that keeps naming what a sweep left |
| `src/wowperf/cli.py` | 3, 4 | `lab purge --only`, and what `lab export` says it did not send |

---

### Task 1: A write only over what was read

`obstore` puts a file on a condition, a tag or nothing there, and its folder on disk does not know the first. The tests keep their folder, since they look at the files and age them, so `FolderBucket` judges the condition itself, and one test holds it to what the store in memory does.

**Files:**
- Modify: `src/wowperf/lab/bucket.py`
- Test: `tests/lab/folder_bucket.py` (new), `tests/lab/test_bucket.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `Bucket.read_tagged(name: str) -> tuple[bytes, str] | None`; `Bucket.write_over(name: str, content: bytes, tag: str | None) -> bool`, False where it was refused; `Bucket.dates(folder: str) -> dict[str, datetime]`; `class FileGone(BucketError)`, raised where the bucket answers that a file is not there; in the tests, `FolderBucket(store)`.

- [ ] **Step 1: Write the failing tests**

````diff
--- /dev/null
+++ b/tests/lab/folder_bucket.py
@@ -0,0 +1,29 @@
+# ABOUTME: A folder that stands for the bucket, so that a test can look at its files and age them.
+# ABOUTME: obstore's folder has no write on a condition: this one judges it as the bucket does.
+
+import threading
+
+import obstore
+from obstore.exceptions import AlreadyExistsError, PreconditionError
+
+from wowperf.lab.bucket import Bucket
+
+_ONE_AT_A_TIME = threading.Lock()
+
+
+class FolderBucket(Bucket):
+    """The bucket's own calls over a folder, but for the write on a condition."""
+
+    def _put_over(self, name: str, content: bytes, tag: str | None) -> None:
+        with _ONE_AT_A_TIME:
+            try:
+                there = obstore.head(self._store, name)["e_tag"]
+            except FileNotFoundError:
+                there = None
+            if tag is None and there is not None:
+                raise AlreadyExistsError("there is one")
+            if tag is not None and there is None:
+                raise FileNotFoundError(name)
+            if tag != there:
+                raise PreconditionError("it is another version")
+            obstore.put(self._store, name, content)
````

````diff
--- a/tests/lab/test_bucket.py
+++ b/tests/lab/test_bucket.py
@@ -8,14 +8,16 @@ from pathlib import Path
 
 import obstore
 import pytest
-from obstore.store import LocalStore
+from obstore.store import LocalStore, MemoryStore, ObjectStore
 
 from tests.lab.answering import NAME, Answering, answering
+from tests.lab.folder_bucket import FolderBucket
 from wowperf.lab.bucket import (
     SETTINGS,
     Bucket,
     BucketError,
     BucketUnreachable,
+    FileGone,
     _s3_bucket,
     _s3_store,
     open_bucket,
@@ -33,6 +35,9 @@ ASKED: dict[str, Callable[[Bucket], object]] = {
     "names": lambda bucket: bucket.names("v1"),
     "folders": lambda bucket: bucket.folders(),
     "write": lambda bucket: bucket.write("v1/manifest.json", b"{}"),
+    "write over": lambda bucket: bucket.write_over("v1/manifest.json", b"{}", '"tag"'),
+    "read tagged": lambda bucket: bucket.read_tagged("v1/manifest.json"),
+    "dates": lambda bucket: bucket.dates("v1"),
     "remove": lambda bucket: bucket.remove(["v1/manifest.json"]),
 }
 
@@ -195,7 +200,7 @@ def test_any_other_answer_is_a_refusal_and_not_a_silence(
     # A server's own words, made to look like the client's.
     server.body = b"<Error><Message>Server returned non-2xx status code: 503</Message></Error>"
 
-    assert type(failure(server, asked)) is BucketError
+    assert type(failure(server, asked)) is (FileGone if status == 404 else BucketError)
 
 
 @pytest.mark.parametrize("asked", list(ASKED))
@@ -400,3 +405,48 @@ def test_a_refused_file_is_not_named(
         getattr(server.bucket(), asked)({"v1/others/theirCode/deaths.parquet": local})
 
     assert "theirCode" not in str(refused.value)
+
+
+@pytest.mark.parametrize("folder", [False, True], ids=["memory", "folder"])
+def test_a_file_is_written_only_over_the_version_that_was_read(
+    tmp_path: Path, folder: bool
+) -> None:
+    """The store in memory judges the condition as the bucket does, and the tests' folder as it."""
+    store: ObjectStore = LocalStore(str(tmp_path)) if folder else MemoryStore()
+    bucket = FolderBucket(store) if folder else Bucket(store)
+    name = "v1/manifest.json"
+
+    assert bucket.read_tagged(name) is None
+    assert bucket.write_over(name, b"first", None)
+    assert not bucket.write_over(name, b"another first", None)
+    first = bucket.read_tagged(name)
+    assert first is not None and first[0] == b"first"
+    assert bucket.write_over(name, b"the second", first[1])
+    assert not bucket.write_over(name, b"over the first", first[1])
+    second = bucket.read_tagged(name)
+    assert second is not None and second[0] == b"the second"
+    bucket.remove([name])
+    assert not bucket.write_over(name, b"over nothing", second[1])
+    assert bucket.read(name) is None
+
+
+def test_the_condition_is_the_bucket_s_to_judge(server: Answering) -> None:
+    server.status = 412
+
+    assert not server.bucket().write_over("v1/manifest.json", b"{}", '"tag"')
+    assert not server.bucket().write_over("v1/manifest.json", b"{}", None)
+
+    over, first = (request.headers for request in server.seen)
+    assert (over["if-match"], over.get("if-none-match")) == ('"tag"', None)
+    assert (first.get("if-match"), first["if-none-match"]) == (None, "*")
+
+
+def test_each_file_has_the_date_it_was_written(tmp_path: Path) -> None:
+    bucket = Bucket(LocalStore(str(tmp_path)))
+    bucket.write("v1/ours/a.parquet", b"rows")
+    bucket.write("v10/b.parquet", b"another version's")
+
+    [(name, written)] = bucket.dates("v1").items()
+
+    assert name == "v1/ours/a.parquet"
+    assert abs(written.timestamp() - (tmp_path / name).stat().st_mtime) < 1
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n auto --dist worksteal tests/lab/test_bucket.py`
Expected: `1 error`, `cannot import name 'FileGone' from 'wowperf.lab.bucket'`.

- [ ] **Step 3: Write the code**

````diff
--- a/src/wowperf/lab/bucket.py
+++ b/src/wowperf/lab/bucket.py
@@ -5,13 +5,13 @@ import re
 from collections.abc import Callable, Iterator, Mapping, Sequence
 from concurrent.futures import ThreadPoolExecutor
 from contextlib import contextmanager
-from datetime import timedelta
+from datetime import datetime, timedelta
 from pathlib import Path
 from typing import TYPE_CHECKING
 from urllib.parse import urlsplit
 
 import obstore
-from obstore.exceptions import BaseError
+from obstore.exceptions import AlreadyExistsError, BaseError, PreconditionError
 from obstore.store import ObjectStore, S3Store
 
 from wowperf.lab.store import StoreError
@@ -49,6 +49,10 @@ class BucketError(StoreError):
     """The bucket cannot be used as it is set up, or refused what was asked of it."""
 
 
+class FileGone(BucketError):
+    """The bucket is not there, or a file of it that was named has gone."""
+
+
 class BucketUnreachable(BucketError):
     """The bucket did not answer, as with no connection. What was read of it before still holds."""
 
@@ -92,7 +96,7 @@ def _said(what: str, error: Exception) -> BucketError:
             f"another bucket ({KEY_ID}, {SECRET}, {BUCKET})"
         )
     if status == 404 or isinstance(error, FileNotFoundError):
-        return BucketError(
+        return FileGone(
             f"The bucket could not {what}{http}: it is not there, or a file of it has just gone "
             f"({BUCKET}, {ENDPOINT})"
         )
@@ -125,10 +129,42 @@ class Bucket:
             except FileNotFoundError:
                 return None
 
+    def read_tagged(self, name: str) -> tuple[bytes, str] | None:
+        """One file's content with the tag of that very version of it, None where there is none."""
+        with _asked(f"read {name}"):
+            try:
+                answer = obstore.get(self._store, name)
+            except FileNotFoundError:
+                return None
+            tag = answer.meta["e_tag"]
+            if tag is None:
+                raise BucketError(f"The bucket gave no tag for {name}, so it cannot be changed")
+            return bytes(answer.bytes()), tag
+
     def write(self, name: str, content: bytes) -> None:
         with _asked(f"write {name}"):
             obstore.put(self._store, name, content)
 
+    def write_over(self, name: str, content: bytes, tag: str | None) -> bool:
+        """Write a file only over the version `tag` names, or only where there is none with no
+        tag, and say whether it was written. The bucket judges it at the moment of the write. A
+        write whose answer is lost is sent again by the client, and can so be refused because of
+        itself: whoever is refused reads the file before believing it."""
+        with _asked(f"write {name}"):
+            try:
+                self._put_over(name, content, tag)
+            except (AlreadyExistsError, PreconditionError):
+                return False
+            except FileNotFoundError:
+                # The version named has gone. With no tag, the bucket itself is missing.
+                if tag is None:
+                    raise
+                return False
+        return True
+
+    def _put_over(self, name: str, content: bytes, tag: str | None) -> None:
+        obstore.put(self._store, name, content, mode="create" if tag is None else {"e_tag": tag})
+
     def send(self, files: Mapping[str, Path]) -> None:
         """Write each local file under its name; the first refusal stops the lot.
 
@@ -163,6 +199,15 @@ class Bucket:
         with _asked(f"list {folder}"):
             return [entry["path"] for page in obstore.list(self._store, folder) for entry in page]
 
+    def dates(self, folder: str) -> dict[str, datetime]:
+        """Every file under a folder, at any depth, with when it was written, by the bucket's own
+        clock."""
+        with _asked(f"list {folder}"):
+            return {
+                entry["path"]: entry["last_modified"]
+                for page in obstore.list(self._store, folder) for entry in page
+            }
+
     def folders(self) -> list[str]:
         """The folders at the top of the bucket."""
         with _asked("list its folders"):
````

- [ ] **Step 4: See them pass**

Run: the command of step 2. Expected: `123 passed`. Then `uv run ruff check .` and `uv run mypy`.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/lab/bucket.py tests/lab/folder_bucket.py tests/lab/test_bucket.py
git commit -m "Write a file of the bucket only over the version that was read" -m "Two exports at once each wrote the manifest over the other's, and the last one won."
```

---

### Task 2: What was read of each pull, in two copies of one report

A row count does not say who has more: a pull read without a stream has rows in every other table. `READ` lists the tables whose rows say what was read of a pull, with the version of the mechanic that read it, and `SILENT` the others. A test refuses a table that is in neither, so whoever adds one has to say.

**Files:**
- Create: `src/wowperf/lab/copies.py`
- Modify: `src/wowperf/lab/bases.py`, `src/wowperf/lab/raw_store.py`
- Test: `tests/lab/test_copies.py` (new), `tests/lab/test_raw_store.py`

**Interfaces:**
- Consumes: nothing of task 1.
- Produces: `READ`, `SILENT`; `Copy(rows, mechanics)`; `held_copy(report_code, tables, sent, without=()) -> Copy`; `fetched_copy(root, report, tables) -> Copy`; `read_parts(con, copy) -> Parts`; `has_all(one, other) -> bool`; `joined(here, there, parts_here, parts_there) -> Copy`; `RawStore.fetched_since(report_code, fight_id, moment) -> bool`; `RawStore.drawn_since(encounter_id, moment) -> bool`; `board_view(table, both) -> str`, public in `bases.py`.

- [ ] **Step 1: Write the failing tests**

````diff
--- /dev/null
+++ b/tests/lab/test_copies.py
@@ -0,0 +1,93 @@
+# ABOUTME: Behaviour tests for two copies of one report: what was read in each, and the two as one.
+# ABOUTME: Each copy is a base's own, with some of its pulls or of its tables left out.
+
+from collections.abc import Iterator
+
+import pytest
+
+from tests.lab.two_sides import BOTH, build_two_sides
+from wowperf.lab import mechanics
+from wowperf.lab.copies import READ, SILENT, Copy, has_all, held_copy, joined, read_parts
+from wowperf.lab.database import Connection
+from wowperf.lab.store import BOARD_TABLES, declared_tables, open_reading
+
+OF_MECHANICS = {table for each in mechanics.MECHANICS for table in each.tables}
+OF_REPORTS = {
+    table: columns for table, columns in declared_tables().items() if table not in BOARD_TABLES
+}
+EVERY = {each.name for each in mechanics.MECHANICS}
+
+
+@pytest.fixture(scope="module")
+def con(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Connection]:
+    opened = open_reading(build_two_sides(tmp_path_factory.mktemp("lab")) / "lab.duckdb")
+    yield opened
+    opened.close()
+
+
+def of_both(*without: int, lacking: str = "") -> Copy:
+    """The kills of one report of another guild, but for some, or for what a table holds."""
+    tables = {table: columns for table, columns in OF_REPORTS.items() if table != lacking}
+    return held_copy(BOTH, tables, EVERY, without)
+
+
+def rows(con: Connection, copy: Copy) -> dict[str, list[tuple[object, ...]]]:
+    found = {
+        table: con.execute(f"SELECT * FROM ({query}) ORDER BY ALL").fetchall()
+        for table, query in copy.rows.items()
+    }
+    return {table: each for table, each in found.items() if each}
+
+
+def test_every_table_says_whether_it_tells_what_was_read() -> None:
+    """A stream added later is listed on one side or the other, so that none is forgotten."""
+    assert not set(READ) & SILENT
+    assert set(READ) | SILENT == set(OF_REPORTS) - OF_MECHANICS
+
+
+@pytest.mark.parametrize(
+    ("one", "other", "expected"),
+    [
+        ({1: {("fights", ""): 1}}, {1: {("fights", ""): 1}}, True),
+        ({1: {("fights", ""): 1}}, {}, True),
+        ({1: {("fights", ""): 1}}, {2: {("fights", ""): 1}}, False),
+        ({1: {("mechanic_pulls", "eggs"): 2}}, {1: {("mechanic_pulls", "eggs"): 1}}, True),
+        ({1: {("mechanic_pulls", "eggs"): 1}}, {1: {("mechanic_pulls", "eggs"): 2}}, False),
+        ({1: {("mechanic_pulls", "eggs"): 9}}, {1: {("mechanic_pulls", "other"): 1}}, False),
+    ],
+)
+def test_a_copy_has_all_of_another_where_it_read_each_part_as_late(
+    one: dict[int, dict[tuple[str, str], int]], other: dict[int, dict[tuple[str, str], int]],
+    expected: bool,
+) -> None:
+    assert has_all(one, other) is expected
+
+
+def test_a_copy_leaves_a_pull_out_of_every_table_but_the_spells_names(con: Connection) -> None:
+    whole, less = rows(con, of_both()), rows(con, of_both(30))
+
+    assert less["abilities"] == whole["abilities"]
+    for table, every in whole.items():
+        if table != "abilities":
+            place = [name for name, _ in OF_REPORTS[table]].index("fight_id")
+            assert less.get(table, []) == [row for row in every if row[place] != 30], table
+
+
+def test_two_copies_with_a_pull_each_make_the_whole_report(con: Connection) -> None:
+    here, there = of_both(30), of_both(22)
+
+    both = joined(here, there, read_parts(con, here), read_parts(con, there))
+
+    assert rows(con, both) == rows(con, of_both())
+
+
+@pytest.mark.parametrize("poorer_here", [True, False])
+def test_a_pull_comes_from_the_copy_that_read_more_of_it(
+    con: Connection, poorer_here: bool
+) -> None:
+    whole, poorer = of_both(), of_both(lacking="upkeep_pulls")
+    here, there = (poorer, whole) if poorer_here else (whole, poorer)
+
+    both = joined(here, there, read_parts(con, here), read_parts(con, there))
+
+    assert rows(con, both) == rows(con, whole)
````

````diff
--- a/tests/lab/test_raw_store.py
+++ b/tests/lab/test_raw_store.py
@@ -3,7 +3,7 @@
 
 import gzip
 import json
-from datetime import UTC, datetime
+from datetime import UTC, datetime, timedelta
 from pathlib import Path
 from typing import Any
 
@@ -891,3 +891,29 @@ def test_a_report_code_that_is_not_one_path_segment_is_refused_before_any_path(
         store.fight_ids("others", code)
 
     assert list(tmp_path.rglob("*")) == []
+
+
+def test_a_kill_was_fetched_since_a_moment_only_where_every_answer_was(tmp_path: Path) -> None:
+    store = RawStore(tmp_path)
+    later = WHEN + timedelta(days=1)
+    store.save("others", [
+        RawEntry(CASTS, PULL, {"rows": []}, later.isoformat()),
+        RawEntry(DAMAGE, PULL, {"rows": ["the one that was there first"]}, WHEN.isoformat()),
+    ])
+
+    assert store.fetched_since("abc123", 22, WHEN - timedelta(seconds=1))
+    assert not store.fetched_since("abc123", 22, WHEN)
+    assert not store.fetched_since("abc123", 23, WHEN - timedelta(days=9))
+
+
+def test_a_boss_s_boards_were_drawn_since_a_moment_only_where_every_draw_was(
+    tmp_path: Path,
+) -> None:
+    store = RawStore(tmp_path)
+    for boss, day in ((3492, 0), (3492, 2), (3421, 2)):
+        store.draw_directory(boss, 5, WHEN + timedelta(days=day)).mkdir(parents=True)
+
+    between = WHEN + timedelta(days=1)
+    assert (store.drawn_since(3492, between), store.drawn_since(3421, between)) == (False, True)
+    assert store.drawn_since(3492, WHEN - timedelta(microseconds=1))
+    assert not store.drawn_since(9999, between)
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n auto --dist worksteal tests/lab/test_copies.py tests/lab/test_raw_store.py`
Expected: `2 failed, 78 passed, 1 error`: no module `wowperf.lab.copies`, and no `fetched_since` nor `drawn_since`.

- [ ] **Step 3: Write the code**

````diff
--- a/src/wowperf/lab/bases.py
+++ b/src/wowperf/lab/bases.py
@@ -197,7 +197,7 @@ def _read_added(
     )
 
 
-def _board_view(table: str, both: str) -> str:
+def board_view(table: str, both: str) -> str:
     """A kill board's table over the rows of the two, `priority` 0 for the shared one's: each
     guild's oldest kill, and one name for each partition."""
     if table == "guild_first_kills":
@@ -250,7 +250,7 @@ def _table_over_both(
         return shared
     names = ", ".join(name for name, _ in columns)
     if table in BOARD_TABLES:
-        return _board_view(
+        return board_view(
             table,
             f"SELECT *, 0 AS priority FROM ({shared}) "
             f"UNION ALL SELECT {names}, 1 FROM {LOCAL}.main.{table}",
````

````diff
--- /dev/null
+++ b/src/wowperf/lab/copies.py
@@ -0,0 +1,161 @@
+# ABOUTME: Two copies of one report, the local base's and the bucket's: what was read in each.
+# ABOUTME: Says which has more, and reads the two copies of another guild's report as one.
+
+from collections.abc import Collection, Mapping
+from pathlib import Path
+from typing import NamedTuple
+
+import duckdb
+
+from wowperf.lab import mechanics
+from wowperf.lab.database import Column, Connection
+from wowperf.lab.mirror import rows_in_files
+from wowperf.lab.share import Shared
+from wowperf.lab.store import StoreError, declared_tables
+
+READ = {
+    "fights": ("''", "1"),
+    "mechanic_pulls": ("mechanic", "version"),
+    "upkeep_pulls": ("''", "version"),
+    "enemy_buff_pulls": ("''", "version"),
+    "cheat_death_pulls": ("''", "1"),
+    "detail_pulls": ("''", "1"),
+    "enemy_cast_positions": ("''", "1"),
+    "enemy_positions": ("''", "1"),
+}
+"""The tables whose rows say what was read of a pull, each with what tells its parts apart and
+with the version that read them: a later version has more."""
+
+SILENT = frozenset({
+    "players", "abilities", "casts", "enemy_casts", "deaths", "damage_taken", "interrupts",
+    "resurrections", "healing", "auras", "findings", "death_kinds", "death_defensives",
+    "death_healers", "death_healer_cooldowns", "phase_windows", "pull_reach", "actors",
+    "damage_done", "enemy_deaths", "add_lives", "reference_kills", "enemy_debuff_bands",
+    "buff_bands", "enemy_buff_bands", "cheat_deaths", "player_talents", "player_stats",
+})
+"""The tables that say nothing of it: come with every pull, or told by a table of `READ`. A rule
+that is corrected may well leave a pull fewer rows, so their number is never a sign."""
+
+Parts = Mapping[int, Mapping[tuple[str, str], int]]
+"""For each pull by its fight id, each part that was read of it, with the version that read it."""
+
+
+class Copy(NamedTuple):
+    """One copy of a report: for each table, a query that gives its rows, and the mechanics whose
+    tables it can give."""
+
+    rows: Mapping[str, str]
+    mechanics: Collection[str]
+
+
+def _names(columns: tuple[Column, ...]) -> str:
+    return ", ".join(name for name, _ in columns)
+
+
+def held_copy(
+    report_code: str, tables: Mapping[str, tuple[Column, ...]], sent: Collection[str],
+    without: Collection[int] = (),
+) -> Copy:
+    """The local base's copy of a report, `without` the pulls named, over `tables`, those an
+    export sends, `sent` being the mechanics among them."""
+    # The report's code is a literal: COPY takes no parameter (DuckDB 2.0.1).
+    code = "'" + report_code.replace("'", "''") + "'"
+    left_out = ", ".join(str(fight_id) for fight_id in sorted(without))
+    return Copy({
+        table: f"SELECT {_names(columns)} FROM {table} WHERE report_code = {code}" + (
+            f" AND fight_id NOT IN ({left_out})" if left_out and table != "abilities" else ""
+        )
+        for table, columns in tables.items()
+    }, sent)
+
+
+def fetched_copy(root: Path, report: Shared, tables: Collection[str]) -> Copy:
+    """The bucket's copy of a report, over those of its files that were fetched under `root`. A
+    mechanic's tables another version of it wrote are left out: their columns may differ."""
+    readable = {
+        each.name for each in mechanics.MECHANICS
+        if report.mechanics.get(each.name, each.version) == each.version
+    }
+    unread = {
+        table for each in mechanics.MECHANICS if each.name not in readable
+        for table in each.tables
+    }
+    declared = declared_tables()
+    return Copy({
+        table: rows_in_files(
+            declared[table], [(root / report.folder / f"{table}.parquet").as_posix()]
+        )
+        for table in tables if table in report.tables and table in declared and table not in unread
+    }, readable)
+
+
+def read_parts(con: Connection, copy: Copy) -> Parts:
+    """What was read of each pull of a copy. What it says of a mechanic whose tables it cannot
+    give is not counted."""
+    found: dict[int, dict[tuple[str, str], int]] = {}
+    for table, (part, version) in READ.items():
+        if table not in copy.rows:
+            continue
+        try:
+            rows = con.execute(
+                f"SELECT DISTINCT fight_id, {part}, {version} FROM ({copy.rows[table]})"
+            ).fetchall()
+        except (duckdb.Error, UnicodeDecodeError) as error:
+            # Its own words name the file, and so the report.
+            raise StoreError(
+                "A copy of a report could not be read: the bucket holds a damaged file, or the "
+                "base does"
+            ) from error
+        for fight_id, name, read_by in rows:
+            if table != "mechanic_pulls" or name in copy.mechanics:
+                found.setdefault(fight_id, {})[(table, name)] = read_by
+    return found
+
+
+def _pull_has_all(
+    one: Mapping[tuple[str, str], int], other: Mapping[tuple[str, str], int]
+) -> bool:
+    return all(one.get(part, 0) >= version for part, version in other.items())
+
+
+def has_all(one: Parts, other: Parts) -> bool:
+    """Whether a copy has every part the other has, read by the same version or a later one."""
+    return all(_pull_has_all(one.get(fight_id, {}), parts) for fight_id, parts in other.items())
+
+
+def joined(here: Copy, there: Copy, parts_here: Parts, parts_there: Parts) -> Copy:
+    """The two copies of another guild's report as one: every pull of either, whole from the copy
+    that has more of it, from here where both have the same, and from the bucket where each has
+    something the other lacks. A kill either side drew is a reference, by its earliest draw."""
+    from_there = [
+        fight_id for fight_id, parts in parts_there.items()
+        if fight_id not in parts_here or not _pull_has_all(parts_here[fight_id], parts)
+    ]
+    chosen = ", ".join(str(fight_id) for fight_id in sorted(from_there)) or "NULL"
+    rows = {}
+    for table, columns in declared_tables().items():
+        names = _names(columns)
+        ours, theirs = here.rows.get(table), there.rows.get(table)
+        if table == "abilities" and ours and theirs:
+            rows[table] = (
+                f"{ours} UNION ALL SELECT {names} FROM ({theirs}) AS added WHERE NOT EXISTS "
+                f"(SELECT 1 FROM ({ours}) AS held WHERE held.ability_id = added.ability_id)"
+            )
+        elif table == "reference_kills" and ours and theirs:
+            rows[table] = (
+                f"SELECT {names} FROM (SELECT *, 0 AS side FROM ({ours}) UNION ALL "
+                f"SELECT *, 1 FROM ({theirs})) QUALIFY row_number() OVER "
+                "(PARTITION BY fight_id ORDER BY first_drawn_at, side) = 1"
+            )
+        elif table in ("abilities", "reference_kills"):
+            if ours or theirs:
+                rows[table] = ours or theirs or ""
+        else:
+            kept = [f"SELECT {names} FROM ({ours}) WHERE fight_id NOT IN ({chosen})"] if (
+                ours and from_there
+            ) else [ours] if ours else []
+            if theirs and from_there:
+                kept.append(f"SELECT {names} FROM ({theirs}) WHERE fight_id IN ({chosen})")
+            if kept:
+                rows[table] = " UNION ALL ".join(kept)
+    return Copy(rows, set(here.mechanics) | set(there.mechanics))
````

````diff
--- a/src/wowperf/lab/raw_store.py
+++ b/src/wowperf/lab/raw_store.py
@@ -36,6 +36,9 @@ SIDES: tuple[Side, ...] = ("ours", "others")
 BOARDS: Literal["boards"] = "boards"
 """The directory, under `others/`, of every draw of a kill board. No report code is a word."""
 
+DRAWN = "%Y%m%dT%H%M%S%fZ"
+"""How the moment a draw began names its directory: names sort as the moments do."""
+
 REMOVED = ".removed"
 """The directory, under `others/`, of what is being removed from it. No report code holds a dot."""
 
@@ -391,7 +394,7 @@ class RawStore:
         """`others/boards/<encounter>-<difficulty>/<start>/`, one directory per draw of one
         boss's board, named by the UTC moment it began, to the microsecond, so that the draws
         of a boss sort in the order they were made."""
-        stamp = drawn_at.astimezone(UTC).strftime("%Y%m%dT%H%M%S%fZ")
+        stamp = drawn_at.astimezone(UTC).strftime(DRAWN)
         return self._root / "others" / BOARDS / f"{encounter_id}-{difficulty}" / stamp
 
     def draw_directories(self) -> tuple[tuple[int, Path], ...]:
@@ -403,6 +406,33 @@ class RawStore:
                 found.append((int(boss), directory))
         return tuple(found)
 
+    def fetched_since(self, report_code: str, fight_id: int, moment: datetime) -> bool:
+        """Whether every answer kept of another guild's pull was fetched after a moment. One with
+        no answer here has no date, and was not."""
+        directory = self.directory("others", report_code, fight_id)
+        paths = [
+            path for path in directory.glob("*") if path.name.endswith((".json", ".json.gz"))
+        ] if directory.is_dir() else []
+        found = False
+        # The smallest first: an earlier answer is found without opening the streams.
+        for path in sorted(paths, key=lambda each: each.stat().st_size):
+            document = self._read("others", path)
+            for response in () if document is None else document["responses"]:
+                if datetime.fromisoformat(response["fetched_at"]) <= moment:
+                    return False
+                found = True
+        return found
+
+    def drawn_since(self, encounter_id: int, moment: datetime) -> bool:
+        """Whether every draw kept of a boss's kill boards began after a moment, and there is
+        one."""
+        draws = [
+            draw.name for boss, directory in self.draw_directories() if boss == encounter_id
+            for draw in directory.iterdir() if draw.is_dir()
+        ]
+        since = moment.astimezone(UTC).strftime(DRAWN)
+        return bool(draws) and min(draws) > since
+
     def everything_of_theirs(self) -> tuple[Path, ...]:
         """All that is kept of other guilds, whatever its name: their reports, the board draws,
         and anything put there by hand."""
````

- [ ] **Step 4: See them pass**

Run: the command of step 2. Expected: `91 passed`. Then `uv run ruff check .` and `uv run mypy`.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/lab/bases.py src/wowperf/lab/copies.py src/wowperf/lab/raw_store.py tests/lab/test_copies.py tests/lab/test_raw_store.py
git commit -m "Say what was read of each pull in two copies of one report" -m "Two people's bases hold the same report, each with something the other may lack, and a count of rows does not tell which."
```

---

### Task 3: A purge of this machine alone, or of the bucket alone

A purge now takes the kills from everybody who reads the bucket, so whoever only wants room on their disk needs `--only here`, and `--only bucket` takes the place of `lab export --ours-only`, which stops taking anything back in task 4.

**Files:**
- Modify: `.claude/rules/lab.md`, `CLAUDE.md`, `src/wowperf/cli.py`
- Test: `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `lab purge --only here|bucket` (`class Where(StrEnum)`), `_end_purge_here`, `_purge_bucket_alone`, `NOTHING_REMOVED`.

- [ ] **Step 1: Write the failing tests**

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -3533,6 +3533,56 @@ class InBatches(Bucket):
         raise BucketError("The bucket refused to remove files")
 
 
+def test_purge_only_here_leaves_the_bucket_for_the_rest_of_the_raid(
+    shared_folder: Path, tmp_path: Path
+) -> None:
+    two_bosses_of_theirs(tmp_path)
+    exported(tmp_path)
+    there = every_file(shared_folder)
+
+    counted = purged(tmp_path, "--only", "here")
+    done = purged(tmp_path, "--only", "here", "--yes")
+    again = purged(tmp_path, "--only", "here", "--yes")
+
+    assert (counted.exit_code, done.exit_code, again.exit_code) == (0, 0, 0), done.stderr
+    assert "The bucket holds" not in counted.stdout
+    assert counted.stdout.splitlines()[-1].startswith("Nothing was removed. Add --yes")
+    assert done.stdout.splitlines()[-1] == "The bucket was left as it is, for the rest of the raid"
+    assert "Nothing of other guilds is held on this machine." in again.stdout
+    assert of_theirs_here(tmp_path) == [] and every_file(shared_folder) == there
+    assert_nothing_is_understated(shared_folder, tmp_path)
+
+
+def test_purge_only_here_refuses_a_boss_held_nowhere_here(
+    shared_folder: Path, tmp_path: Path
+) -> None:
+    two_bosses_of_theirs(tmp_path)
+
+    result = purged(tmp_path, "--only", "here", "--boss", "9999", "--yes")
+
+    assert result.exit_code == 1
+    assert "nothing of other guilds at boss 9999" in result.stderr
+
+
+def test_purge_only_bucket_leaves_what_is_here(shared_folder: Path, tmp_path: Path) -> None:
+    two_bosses_of_theirs(tmp_path)
+    exported(tmp_path)
+    here = [every_file(tmp_path / "raw"), fights_in(tmp_path / "lab.duckdb")]
+
+    counted = purged(tmp_path, "--only", "bucket")
+    assert kills_there(shared_folder)
+    unknown = purged(tmp_path, "--only", "bucket", "--boss", "9999", "--yes")
+    assert kills_there(shared_folder)
+    done = purged(tmp_path, "--only", "bucket", "--yes")
+
+    assert (counted.exit_code, unknown.exit_code, done.exit_code) == (0, 1, 0), done.stderr
+    assert "for everybody who reads it" in counted.stdout
+    assert "The bucket holds no kill at boss 9999; it holds: 2 kills" in unknown.stderr
+    assert not kills_there(shared_folder)
+    assert [every_file(tmp_path / "raw"), fights_in(tmp_path / "lab.duckdb")] == here
+    assert last_sent(tmp_path) == [("ours", CODE)]
+
+
 def test_purge_counts_then_takes_back_what_the_bucket_holds(
     shared_folder: Path, tmp_path: Path
 ) -> None:
@@ -3544,6 +3594,7 @@ def test_purge_counts_then_takes_back_what_the_bucket_holds(
 
     assert counted.exit_code == 0, counted.stderr
     assert "The bucket holds 2 kills of other guilds" in counted.stdout
+    assert "to take back from it for everybody who reads it" in counted.stdout
     assert counted.stdout.splitlines()[-1].startswith("Nothing was removed. Add --yes")
     assert [every_file(tmp_path / name) for name in ("bucket", "shared", "raw")] == before
     assert len(fights_in(tmp_path / "lab.duckdb")) == 3
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n auto --dist worksteal tests/lab/test_lab_cli.py tests/test_claude_md.py -k purge`
Expected: `4 failed, 55 passed`: `No such option: --only`, and a count that does not say for whom.

- [ ] **Step 3: Write the code and the two rows that name the flag**

````diff
--- a/.claude/rules/lab.md
+++ b/.claude/rules/lab.md
@@ -387,7 +387,7 @@ keeps the one a `.env` names away from them.
 | `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--source local\|bucket] [--data-dir DIR]` | Ask the raid lab's database one question, a single `SELECT` or `WITH` given as the argument or in `--file`, and print its answer as CSV on stdout, NULL written `NULL`, cut at `--limit` rows (default 200) with a line on stderr saying so; or write the whole of it to `--out`, as CSV, JSON or Parquet by the file's extension, and print how many rows and which columns; or, with `--schema`, print every table, every view and every function with its columns, their types and what each view and function answers; anything but one statement that reads is refused before the database is opened; it waits up to a minute for a load to let go of the file, and changes nothing; a figure read this way is exploratory; `--source bucket`, the default where there is no local database and a bucket is named, reads the one `lab export` shared, from a mirror under `--data-dir` it brings up to date first, counting on stderr each folder it fetches, or as it stands where the bucket does not answer, which it says; without `--source`, where both a local database and a mirror are there, a line on stderr says that the local one answered; offline but for that, spends nothing |
 | `uv run wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]` | Send the raid lab's database to the private bucket named by the four `WOWPERF_R2_` settings of the environment or `.env`, for the raid's officers to read with `lab query` and the lab's pages: every report, ours and the kills of other guilds too, whose rows the bucket lacks or holds otherwise, and the kill boards' tables, or the reports `--report` names alone; `--ours-only` sends nothing of other guilds and takes back what the bucket holds of them, and where an older schema version there cannot be read it does the rest, says so and exits 1; nothing is sent twice, and a run stopped partway goes on from there; run it once the raid is over, since it holds the database open for its whole length, and a `lab load` or a page waits for it a minute at most, then fails, where `lab follow` says so and tries again; prints how many reports and bytes went and the schema versions the bucket holds, an older one staying until it is removed by hand; names no report of another guild; spends no quota |
 | `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Put under gzip the streams of the raid lab's raw store the lab keeps compressed (`COMPRESSED`, `raw_store.py`) and that are still there as plain JSON, ours and the other guilds': each file's own bytes, the plain one removed only once its compressed copy is on the disk and gives them back, so that a run stopped partway is finished by another; a plain file with an answer its compressed one lacks is left beside it and named, and the command exits 1; the lab reads either file, so nothing is loaded again, but a version of wowperf without this command sees none of these streams once compressed, and would fetch those pulls again, whether this command wrote them or `lab provision`, `lab follow` or `lab references` did, which write them compressed from the first; without `--yes` it only counts; run it while no other lab command is running; offline, spends nothing |
-| `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the raid lab holds of other guilds, at one boss or at every one: their kills, the draws of the kill boards and every row made from either, then write the database afresh so that it gives its space back; our nights, the notes, the plans and the pages already written stay; then take the same kills, with every kill board's tables, back from the bucket where one is named, or say how many this machine's records say are left there; the mirror of the shared base under `--data-dir` loses all it holds of other guilds, whatever the boss, and what an export that was stopped had written before sending it goes too; a bucket that does not answer, refuses or is wrongly set stops nothing here, and the command then says that the bucket may still hold them and exits 1, as it does once the rest is done where a schema version there cannot be read, and the same command finishes it; without `--yes` it only counts what would go, there too; for good, since a kill fetched again spends quota, and a night's or a raider's note that quotes the kills is then refused; offline but for the bucket, spends nothing |
+| `uv run wowperf lab purge [--boss ID] [--only here\|bucket] [--yes] [--data-dir DIR]` | Remove what the raid lab holds of other guilds, at one boss or at every one: their kills, the draws of the kill boards and every row made from either, then write the database afresh so that it gives its space back; our nights, the notes, the plans and the pages already written stay; then take the same kills, with every kill board's tables, back from the bucket where one is named, or say how many this machine's records say are left there; with `--only here` leave the bucket as it is, and with `--only bucket` this machine; the mirror of the shared base under `--data-dir` loses all it holds of other guilds, whatever the boss, and what an export that was stopped had written before sending it goes too; a bucket that does not answer, refuses or is wrongly set stops nothing here, and the command then says that the bucket may still hold them and exits 1, as it does once the rest is done where a schema version there cannot be read, and the same command finishes it; without `--yes` it only counts what would go, there too; for good, since a kill fetched again spends quota, and a night's or a raider's note that quotes the kills is then refused; offline but for the bucket, spends nothing |
 
 The raid lab's `lab provision`, `lab follow`, `lab load`, `lab enemies`,
 `lab night`, `lab plan` and `lab strat` also take a report URL or a bare report code; `lab boss`, `lab references` and
````

````diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -156,7 +156,7 @@ What each part of the lab reads and decides, and each of its commands in full, i
 | `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--source local\|bucket] [--data-dir DIR]` | Ask the lab's base one `SELECT`, read-only, and print or write the answer |
 | `uv run wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]` | Send what changed in the lab's base, other guilds' kills included, to the private bucket the officers read; `--ours-only` takes theirs back from it |
 | `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Gzip the raw store's large streams still in plain JSON; only counts without `--yes` |
-| `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the lab holds of other guilds, at one boss or at every one, then in the shared bucket too; without `--yes` it only counts; for good |
+| `uv run wowperf lab purge [--boss ID] [--only here\|bucket] [--yes] [--data-dir DIR]` | Remove what the lab holds of other guilds, at one boss or at every one, then in the shared bucket too, for everybody; without `--yes` it only counts; for good |
 
 Five commands read a report and take a report URL or a bare report code; `character` takes a
 character page URL instead, with `?zone=` or `--zone` naming the season. Each prints what
````

````diff
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -3054,6 +3054,11 @@ EVERY_READABLE_VERSION = "every version of the bucket that can be read"
 LEFT_IN_BUCKET = (
     "The bucket holds files of other guilds that an export or a purge, stopped partway, left there"
 )
+NOTHING_REMOVED = (
+    "Nothing was removed. Add --yes to remove this for good: a kill fetched again spends quota, "
+    "and a page written again has no kills beside our nights, so a night's or a raider's note that "
+    "quotes one of their figures is refused."
+)
 REMOVED_FROM_BUCKET = (
     "The files of other guilds left in the bucket by an export or a purge, stopped partway, are "
     "removed from"
@@ -4627,6 +4632,13 @@ def _weighed(files: Sequence[PlainFile]) -> str:
     return f"{len(files)} file{'' if len(files) == 1 else 's'}, {size / 1e6:.1f} MB"
 
 
+class Where(StrEnum):
+    """The one place a purge is kept to."""
+
+    HERE = "here"
+    BUCKET = "bucket"
+
+
 @lab_app.command("purge")
 def lab_purge(
     boss: int | None = typer.Option(
@@ -4635,6 +4647,10 @@ def lab_purge(
     yes: bool = typer.Option(
         False, "--yes", help="Remove it, for good; without it, the command only says what would go"
     ),
+    only: Where | None = typer.Option(
+        None, "--only", help="here, to leave the shared bucket as it is, or bucket, to take them "
+        "back from it alone and keep this machine's; both by default"
+    ),
     data_dir: Path = typer.Option(
         DEFAULT_LAB_DIR, help="Where the raw store and the database live"
     ),
@@ -4644,8 +4660,9 @@ def lab_purge(
     The mirror of the shared base loses all it holds of them, at every boss, and what an export
     that was stopped had written before sending it goes too.
 
-    Where a bucket is named, what it holds of them goes too, after the rest: the only step that is
-    not offline. Where the bucket stops it, the same command run again finishes it.
+    Where a bucket is named, what it holds of them goes too, after the rest and for everybody who
+    reads it: the only step that is not offline. Where the bucket stops it, the same command run
+    again finishes it. --only here leaves the bucket alone, and --only bucket this machine.
 
     No guild or player is named, and no report but ours.
     """
@@ -4654,6 +4671,9 @@ def lab_purge(
 
     records = Records(data_dir)
     recorded = records.read_all()
+    if only is Where.BUCKET:
+        _purge_bucket_alone(records, recorded, boss, yes=yes)
+        return
     root = data_dir / LAB_MIRROR
     store, database = RawStore(data_dir / LAB_RAW_SUBDIR), data_dir / LAB_DATABASE
     sending = data_dir / LAB_SENDING
@@ -4668,7 +4688,7 @@ def lab_purge(
     stays = _echo_staying(store, database, sending, boss, blocked)
     if here is None:
         _echo_mirror(root, _in_mirror(root))
-        if yes:
+        if yes and only is None:
             _echo_bucket_left(records, recorded, boss)
         raise typer.Exit(1) from blocked
 
@@ -4680,6 +4700,12 @@ def lab_purge(
     if yes and known_here and mirror is not None:
         emptied = _empty_mirror(root, mirror)
 
+    if only is Where.HERE:
+        _end_purge_here(boss, here, root, mirror, known=known_here, stays=stays, yes=yes)
+        if not emptied:
+            raise typer.Exit(1)
+        return
+
     # Nothing is taken back from the bucket before what the store and the database hold has gone.
     bucket: Bucket | None = None
     theirs: Theirs | None = None
@@ -4723,11 +4749,7 @@ def lab_purge(
     if theirs is not None:
         listed = _echo_shared(theirs, boss) or listed
     if listed:
-        typer.echo(
-            "Nothing was removed. Add --yes to remove this for good: a kill fetched again "
-            "spends quota, and a page written again has no kills beside our nights, so a "
-            "night's or a raider's note that quotes one of their figures is refused."
-        )
+        typer.echo(NOTHING_REMOVED)
 
 
 class _Here(NamedTuple):
@@ -4741,6 +4763,52 @@ class _Here(NamedTuple):
     listing: tuple[str, ...]
 
 
+def _end_purge_here(
+    boss: int | None, here: _Here, root: Path, mirror: TheirsHere | None, *, known: bool,
+    stays: bool, yes: bool,
+) -> None:
+    """End a purge kept to this machine: what is left to say of it, the bucket not being asked."""
+    if boss is not None and not known:
+        _refuse_boss(boss, here, root, mirror, None, None, None, yes=yes)
+        return
+    held = here.held or mirror is None or bool(mirror.paths)
+    if not (held or here.finished or stays):
+        typer.echo(f"Nothing of other guilds{_at(boss)} is held on this machine.")
+    if yes:
+        typer.echo("The bucket was left as it is, for the rest of the raid")
+        return
+    _echo_mirror(root, mirror)
+    if held or here.aside:
+        typer.echo(NOTHING_REMOVED)
+
+
+def _purge_bucket_alone(
+    records: Records, recorded: Recorded, boss: int | None, *, yes: bool
+) -> None:
+    """Take the kills of other guilds back from the bucket and leave this machine's as they are."""
+    try:
+        bucket = shared_bucket()
+        if bucket is None:
+            raise StoreError(NO_BUCKET)
+        theirs = read_theirs(bucket)
+    except (ValueError, OSError, StoreError) as error:
+        typer.echo(str(error), err=True)
+        raise typer.Exit(1) from error
+    _echo_records(records, recorded, boss, theirs, bucket_named=True)
+    if boss is not None and not theirs.kills(boss):
+        held = _of_theirs(theirs, None) or "nothing of other guilds"
+        typer.echo(f"The bucket holds no kill at boss {boss}; it holds: {held}", err=True)
+        if theirs.unreadable is not None:
+            _echo_unreadable(theirs.unreadable)
+        raise typer.Exit(1)
+    if not yes:
+        if _echo_shared(theirs, boss):
+            typer.echo(NOTHING_REMOVED)
+        return
+    _purge_bucket(bucket, theirs, records, recorded, boss, emptied=False)
+    typer.echo("What this machine holds of other guilds was left as it is")
+
+
 def _purge_here(store: RawStore, database: Path, boss: int | None, *, yes: bool) -> _Here:
     """Say what this machine holds of other guilds, at this boss or at any, and remove it with
     `yes`."""
@@ -4956,7 +5024,7 @@ def _echo_shared(theirs: Theirs, boss: int | None) -> bool:
     """Say what a purge would take back from the bucket, and whether there is any."""
     held = _of_theirs(theirs, boss)
     if held:
-        typer.echo(f"The bucket holds {held}, to take back from it")
+        typer.echo(f"The bucket holds {held}, to take back from it for everybody who reads it")
     if theirs.unnamed:
         typer.echo(LEFT_IN_BUCKET)
     if theirs.unreadable is not None:
````

- [ ] **Step 4: See them pass**

Run: the command of step 2. Expected: `59 passed`. Then `uv run ruff check .` and `uv run mypy`.

- [ ] **Step 5: Commit**

```bash
git add .claude/rules/lab.md CLAUDE.md src/wowperf/cli.py tests/lab/test_lab_cli.py
git commit -m "Let a purge stop at this machine, or at the bucket" -m "The bucket's copy is the whole raid's, so making room on one disk must not take the kills from everybody."
```

---

### Task 4: The export several people can run

The largest task, and not cut further: the manifest's new fields, the purge that writes them and the export that obeys them are read by the same tests, which run one at each step of the other. Review it in this order: `change_manifest`, then `_Sending._settle` and `_offer`, then `withdraw` and `_clear`, then `sweep`.

What to hold in mind while reading it:
- `change_manifest` asks its `change` again each time the write is refused, and once a file it read has gone (`FileGone`) if the manifest moved. `change` returning None leaves the manifest alone.
- A report's files are sent before the manifest names them, in a folder of their own, a digest and a random part. What was sent before `withdrawn` or `cleared` changed is void, and is sent again under another name.
- The purge lists the files, then writes the manifest, then removes those of the list it does not name. In another order it would remove what somebody has just sent.
- `Exported.lying` is what the sweep left though no manifest names it. The record keeps naming it, so that it never says less than the bucket holds.

**Files:**
- Create: `src/wowperf/lab/export.py`
- Modify: `src/wowperf/cli.py`, `src/wowperf/lab/records.py`, `src/wowperf/lab/share.py`
- Test: `tests/e2e/test_lab_bucket_e2e.py`, `tests/lab/test_bases.py`, `tests/lab/test_export.py` (new), `tests/lab/test_lab_cli.py`, `tests/lab/test_mirror.py`, `tests/lab/test_page_bases.py`, `tests/lab/test_records.py`, `tests/lab/test_share.py`

**Interfaces:**
- Consumes: everything tasks 1 and 2 produce, and `Where` of task 3.
- Produces: in `export.py`, `export(con, bucket, sending, raw, *, only=(), ours_only=False, say=..., before_sending=...) -> tuple[Exported, Manifest]`, `Exported(ours, others, size, board_sent, fuller, split, held_back, lying)`, `HeldBack(encounter_id, kills, purged_at)`, `held_reports(con)`, `held_board(con)`; in `share.py`, `Purged(encounter_id, at)`, `Manifest.withdrawn`, `.cleared`, `.purged_at(encounter_id)`, `.report(code)`, `change_manifest(bucket, version, change) -> Manifest`, `unnamed(files, manifest)`, `withdraw(bucket, encounter_id=None, *, taken_back=...) -> Withdrawn`; `Records.replace(left, lying=())`.

- [ ] **Step 1: Write the failing tests**

````diff
--- a/tests/e2e/test_lab_bucket_e2e.py
+++ b/tests/e2e/test_lab_bucket_e2e.py
@@ -12,8 +12,10 @@ from tests.lab.two_sides import build_two_sides
 from wowperf.adapters.config.dotenv import apply_dotenv
 from wowperf.cli import app
 from wowperf.lab.bucket import BUCKET, SETTINGS, Bucket, BucketError, open_bucket
+from wowperf.lab.export import export
 from wowperf.lab.mirror import bring_up_to_date, open_mirror
-from wowperf.lab.share import export, read_theirs, version_folder, withdraw
+from wowperf.lab.raw_store import RawStore
+from wowperf.lab.share import read_manifest, read_theirs, version_folder, withdraw
 from wowperf.lab.store import BOARD_TABLES, SCHEMA_VERSION, open_reading
 
 OWN = "WOWPERF_E2E_R2_BUCKET"
@@ -65,7 +67,7 @@ def test_a_base_goes_through_the_bucket_and_its_kills_come_back_out(
 
     base = open_reading(root / "lab.duckdb")
     try:
-        again, _ = export(base, bucket, root / ".sending")
+        again, _ = export(base, bucket, root / ".sending", RawStore(root / "raw"))
         assert (again.ours, again.others, again.size) == (0, 0, 0)
 
         mirrored = bring_up_to_date(bucket, tmp_path / "mirror")
@@ -94,5 +96,25 @@ def test_a_base_goes_through_the_bucket_and_its_kills_come_back_out(
     theirs = read_theirs(bucket)
     assert theirs.unreadable is None and theirs.kills() == 0 and not theirs.unnamed
     assert not [name for name in bucket.names(TOP) if "/others/" in name or "/board/" in name]
+    remembered = read_manifest(bucket, SCHEMA_VERSION)
+    assert remembered is not None and remembered.withdrawn
     bucket.remove(bucket.names(TOP))
     assert bucket.names("") == []
+
+
+@pytest.mark.e2e
+def test_the_bucket_takes_a_write_only_over_what_was_read(bucket: Bucket) -> None:
+    """What the memory of the other tests is trusted to do as the bucket does."""
+    name = f"{TOP}/condition.json"
+
+    assert bucket.write_over(name, b"1", None)
+    assert not bucket.write_over(name, b"2", None)
+    first = bucket.read_tagged(name)
+    assert first is not None and first[0] == b"1"
+    assert bucket.write_over(name, b"3", first[1])
+    assert not bucket.write_over(name, b"4", first[1])
+    second = bucket.read_tagged(name)
+    assert second is not None and second[0] == b"3"
+    bucket.remove([name])
+    assert not bucket.write_over(name, b"5", second[1])
+    assert bucket.read(name) is None
````

````diff
--- a/tests/lab/test_bases.py
+++ b/tests/lab/test_bases.py
@@ -12,6 +12,7 @@ from obstore.store import LocalStore
 
 from tests.lab.built_once import copy_of
 from tests.lab.fixture import CODE
+from tests.lab.folder_bucket import FolderBucket
 from tests.lab.holding import held
 from tests.lab.rows import put
 from tests.lab.shared_night import (
@@ -35,7 +36,6 @@ from wowperf.lab.bases import (
     look,
     open_both,
 )
-from wowperf.lab.bucket import Bucket
 from wowperf.lab.database import Connection
 from wowperf.lab.mirror import bring_up_to_date
 from wowperf.lab.raw_store import Side
@@ -59,7 +59,7 @@ def a_lab(root: Path, build: Callable[[Path], None]) -> Path:
 
 def both(database: Path, sent: Path, root: Path) -> Connection:
     """`database` and the export of `sent`, read as one."""
-    bucket = Bucket(LocalStore(str(root / "bucket"), mkdir=True))
+    bucket = FolderBucket(LocalStore(str(root / "bucket"), mkdir=True))
     send(sent, bucket)
     mirror = root / "mirror"
     return open_both(mirror, bring_up_to_date(bucket, mirror).manifest, database)
@@ -473,7 +473,7 @@ def test_a_mechanic_s_tables_of_another_version_are_left_out_of_a_report_read_fr
             here, "DROP VIEW IF EXISTS egg_outcomes CASCADE",
             "ALTER TABLE eggs ADD COLUMN another INTEGER",
         )
-    bucket = Bucket(LocalStore(str(tmp_path / "bucket"), mkdir=True))
+    bucket = FolderBucket(LocalStore(str(tmp_path / "bucket"), mkdir=True))
     send(there, bucket)
     manifest = bring_up_to_date(bucket, tmp_path / "mirror").manifest
     if another == "there":
````

````diff
--- /dev/null
+++ b/tests/lab/test_export.py
@@ -0,0 +1,600 @@
+# ABOUTME: Behaviour tests for an export beside others: nothing is lost, nothing purged comes back.
+# ABOUTME: Another export or a purge is made to run at each step of one, by hand and not by chance.
+
+import shutil
+from collections.abc import Callable, Iterator, Mapping, Sequence
+from concurrent.futures import ThreadPoolExecutor
+from datetime import UTC, datetime, timedelta
+from functools import partial
+from itertools import count
+from pathlib import Path
+from typing import Any
+
+import pytest
+from obstore.store import LocalStore, MemoryStore
+
+from tests.lab.fixture import CODE
+from tests.lab.folder_bucket import FolderBucket
+from tests.lab.two_sides import BOTH, ONE, TWINS, ULATEK, build_two_sides
+from wowperf.lab import mechanics, share
+from wowperf.lab.bucket import Bucket, BucketError
+from wowperf.lab.copies import READ
+from wowperf.lab.export import Exported, export
+from wowperf.lab.mirror import bring_up_to_date, open_mirror
+from wowperf.lab.raw_store import RawStore
+from wowperf.lab.share import Manifest, change_manifest, read_manifest, withdraw
+from wowperf.lab.store import (
+    SCHEMA_VERSION,
+    connect,
+    declared_tables,
+    open_reading,
+)
+
+TOP = f"v{SCHEMA_VERSION}"
+LATER = datetime.now(UTC) + timedelta(days=30)
+
+
+@pytest.fixture(scope="module")
+def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
+    return build_two_sides(tmp_path_factory.mktemp("lab"))
+
+
+@pytest.fixture(autouse=True)
+def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
+    monkeypatch.setattr(share, "WAIT", 0.0)
+
+
+@pytest.fixture
+def owner(built: Path, tmp_path: Path) -> Path:
+    return machine(built, tmp_path / "owner")
+
+
+@pytest.fixture
+def officer(built: Path, tmp_path: Path) -> Path:
+    return machine(built, tmp_path / "officer")
+
+
+@pytest.fixture
+def bucket(tmp_path: Path) -> Bucket:
+    return FolderBucket(LocalStore(str(tmp_path / "bucket"), mkdir=True))
+
+
+def machine(built: Path, root: Path) -> Path:
+    """A lab of its own, with the same base and the same raw store."""
+    root.mkdir()
+    shutil.copy(built / "lab.duckdb", root)
+    shutil.copytree(built / "raw", root / "raw")
+    return root
+
+
+def change(lab: Path, *statements: str) -> None:
+    con = connect(lab / "lab.duckdb")
+    for statement in statements:
+        con.execute(statement)
+    con.close()
+
+
+def without(lab: Path, report_code: str, fight_id: int) -> None:
+    """Take one pull out of a base, whole."""
+    change(lab, *(
+        f"DELETE FROM {table} WHERE report_code = '{report_code}' AND fight_id = {fight_id}"
+        for table, columns in declared_tables().items() if ("fight_id", "INTEGER") in columns
+    ))
+
+
+def sent(lab: Path, bucket: Bucket, **options: Any) -> Exported:
+    con = open_reading(lab / "lab.duckdb")
+    try:
+        return export(con, bucket, lab / ".sending", RawStore(lab / "raw"), **options)[0]
+    finally:
+        con.close()
+
+
+def manifest_of(bucket: Bucket) -> Manifest:
+    manifest = read_manifest(bucket, SCHEMA_VERSION)
+    assert manifest is not None
+    return manifest
+
+
+def asked(bucket: Bucket, root: Path, question: str) -> list[tuple[Any, ...]]:
+    """What an officer who reads the bucket is answered, and that every file it names is there."""
+    manifest = bring_up_to_date(bucket, root).manifest
+    con = open_mirror(root, manifest)
+    try:
+        return con.execute(question).fetchall()
+    finally:
+        con.close()
+
+
+PULLS = "SELECT report_code, fight_id FROM fights ORDER BY ALL"
+EVERY_PULL = sorted([(CODE, 22), (CODE, 30), (BOTH, 22), (BOTH, 30), (ONE, 22)])
+
+
+def test_a_night_with_fewer_pulls_does_not_replace_the_whole_one(
+    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
+) -> None:
+    sent(owner, bucket)
+    without(officer, CODE, 30)
+
+    exported = sent(officer, bucket)
+
+    assert (exported.ours, exported.fuller, exported.split) == (0, 1, ())
+    assert asked(bucket, tmp_path / "mirror", PULLS) == EVERY_PULL
+
+
+def test_a_night_with_more_pulls_takes_the_place_of_the_poorer_one(
+    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
+) -> None:
+    without(officer, CODE, 30)
+    sent(officer, bucket)
+
+    exported = sent(owner, bucket)
+
+    assert (exported.ours, exported.fuller, exported.split) == (1, 0, ())
+    assert asked(bucket, tmp_path / "mirror", PULLS) == EVERY_PULL
+
+
+def test_two_nights_that_each_lack_a_pull_are_not_mixed(
+    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
+) -> None:
+    without(owner, CODE, 22)
+    without(officer, CODE, 30)
+    sent(owner, bucket)
+
+    exported = sent(officer, bucket)
+
+    assert (exported.ours, exported.fuller, exported.split) == (0, 0, (CODE,))
+    ours = f"SELECT fight_id FROM fights WHERE report_code = '{CODE}'"
+    assert asked(bucket, tmp_path / "mirror", ours) == [(30,)]
+
+
+FILLED = {
+    "mechanic_pulls": f"INSERT INTO mechanic_pulls VALUES ('{CODE}', 22, 'eggs', 1)",
+    "enemy_buff_pulls": f"INSERT INTO enemy_buff_pulls VALUES ('{CODE}', 22, 1, 0, 0, 0)",
+    "enemy_positions": f"INSERT INTO enemy_positions VALUES ('{CODE}', 22, 1, 1, 0, 0, 0)",
+}
+
+
+@pytest.mark.parametrize("table", sorted(set(READ) - {"fights"}))
+def test_a_night_read_without_a_stream_does_not_replace_the_one_read_with_it(
+    owner: Path, officer: Path, bucket: Bucket, table: str
+) -> None:
+    held = f"SELECT count(*) FROM {table} WHERE report_code = '{CODE}'"
+    con = connect(owner / "lab.duckdb")
+    if con.execute(held).fetchall() == [(0,)]:
+        con.execute(FILLED[table])
+    con.close()
+    change(officer, f"DELETE FROM {table}")
+    sent(owner, bucket)
+    before = manifest_of(bucket).report(CODE)
+
+    exported = sent(officer, bucket, only=[CODE])
+
+    assert (exported.ours, exported.fuller) == (0, 1)
+    assert manifest_of(bucket).report(CODE) == before
+
+
+@pytest.mark.parametrize("table", ["mechanic_pulls", "upkeep_pulls", "enemy_buff_pulls"])
+def test_a_night_read_by_an_earlier_version_does_not_replace_one_read_by_a_later(
+    owner: Path, officer: Path, bucket: Bucket, table: str
+) -> None:
+    for lab in (owner, officer):
+        change(lab, *([FILLED[table]] if table in FILLED else []))
+    change(owner, f"UPDATE {table} SET version = version + 1")
+    sent(owner, bucket)
+
+    assert sent(officer, bucket, only=[CODE]).fuller == 1
+    change(officer, f"UPDATE {table} SET version = version + 2")
+    assert sent(officer, bucket, only=[CODE]).ours == 1
+
+
+def test_the_kills_of_two_bases_in_one_report_are_sent_as_one(
+    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
+) -> None:
+    without(owner, BOTH, 22)
+    without(officer, BOTH, 30)
+    # Each names a spell the other does not, as two readings of other pulls do.
+    for lab, spell in ((owner, 41), (officer, 42)):
+        change(lab, f"INSERT INTO abilities BY NAME SELECT '{BOTH}' AS report_code, "
+               f"{spell} AS ability_id, 'Spell' AS name")
+    sent(owner, bucket)
+
+    assert sent(officer, bucket).others == 1
+
+    mirror = tmp_path / "mirror"
+    assert asked(bucket, mirror, PULLS) == EVERY_PULL
+    named = f"SELECT ability_id FROM abilities WHERE report_code = '{BOTH}' AND name = 'Spell'"
+    assert sorted(asked(bucket, mirror, named)) == [(41,), (42,)]
+    [there] = [each for each in manifest_of(bucket).reports if each.report_code == BOTH]
+    assert (there.pulls, there.encounters) == (2, (TWINS, ULATEK))
+    # Neither has anything to add any more, whatever its own rows are.
+    before = manifest_of(bucket)
+    assert sent(owner, bucket)[:3] == sent(officer, bucket)[:3] == (0, 0, 0)
+    assert manifest_of(bucket) == before
+
+
+def test_a_kill_comes_whole_from_the_side_that_read_more_of_it(
+    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
+) -> None:
+    change(owner, "DELETE FROM detail_pulls", "UPDATE deaths SET killer_id = 1")
+    change(officer, "UPDATE deaths SET killer_id = 2")
+    sent(owner, bucket)
+    sent(officer, bucket)
+    sent(owner, bucket)
+
+    killers = (
+        f"SELECT DISTINCT killer_id FROM deaths WHERE report_code = '{ONE}'"
+    )
+    assert asked(bucket, tmp_path / "mirror", killers) == [(2,)]
+
+
+def test_a_kill_either_side_drew_is_a_reference_by_its_earliest_draw(
+    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
+) -> None:
+    earlier, later = "2026-12-01T00:00:00+00:00", "2026-12-02T00:00:00+00:00"
+    change(owner, f"DELETE FROM reference_kills WHERE report_code = '{ONE}'",
+           f"UPDATE reference_kills SET first_drawn_at = '{later}'")
+    change(officer, f"UPDATE reference_kills SET first_drawn_at = '{earlier}'")
+    drawn = "SELECT report_code, fight_id, first_drawn_at FROM reference_kills ORDER BY ALL"
+    sent(owner, bucket)
+    sent(officer, bucket)
+
+    found = asked(bucket, tmp_path / "mirror", drawn)
+
+    assert {code for code, _, _ in found} == {BOTH, ONE}
+    assert {when for _, _, when in found} == {earlier}
+    assert sent(owner, bucket)[:3] == (0, 0, 0)
+
+
+def test_the_kill_boards_of_two_bases_are_sent_as_one(
+    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
+) -> None:
+    change(owner, f"DELETE FROM guild_first_kills WHERE encounter_id = {ULATEK}",
+           "UPDATE guild_first_kills SET kill_start_ms = 5")
+    change(officer, "UPDATE guild_first_kills SET kill_start_ms = 7")
+    sent(owner, bucket)
+
+    assert sent(officer, bucket).board_sent
+
+    oldest = "SELECT DISTINCT encounter_id, kill_start_ms FROM guild_first_kills ORDER BY ALL"
+    assert asked(bucket, tmp_path / "mirror", oldest) == [(TWINS, 5), (ULATEK, 7)]
+    assert not sent(owner, bucket).board_sent
+
+
+def test_a_report_read_by_a_later_mechanic_is_left_as_it_is(
+    owner: Path, officer: Path, bucket: Bucket, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    eggs = mechanics.named("eggs")
+    change(owner, f"INSERT INTO eggs (report_code, fight_id) VALUES ('{ONE}', 22)")
+    monkeypatch.setattr(eggs, "version", eggs.version + 1)
+    sent(owner, bucket)
+    monkeypatch.undo()
+    before = manifest_of(bucket).report(ONE)
+    change(officer, "UPDATE deaths SET killer_id = 2")
+
+    assert sent(officer, bucket, only=[ONE]).fuller == 1
+
+    assert manifest_of(bucket).report(ONE) == before
+
+
+# A purge that lasts.
+
+
+def fetched_again(lab: Path, when: datetime) -> None:
+    """Date every answer and every draw of other guilds' in a raw store."""
+    raw = RawStore(lab / "raw")
+    for code in raw.reports("others"):
+        for path in (lab / "raw" / "others" / code).rglob("*.json*"):
+            document = raw.document("others", path)
+            assert document is not None
+            responses = [{**each, "fetched_at": when.isoformat()} for each in document["responses"]]
+            raw._write(path, document["query"], responses)
+    for _, directory in raw.draw_directories():
+        for draw in directory.iterdir():
+            draw.rename(directory / when.strftime("%Y%m%dT%H%M%S%fZ"))
+
+
+def of_theirs(bucket: Bucket) -> list[str]:
+    return [name for name in bucket.names(TOP) if "/others/" in name or "/board/" in name]
+
+
+def test_what_was_purged_does_not_come_back_with_another_s_export(
+    owner: Path, officer: Path, bucket: Bucket
+) -> None:
+    sent(owner, bucket)
+    withdraw(bucket)
+
+    exported = sent(officer, bucket)
+
+    assert (exported.others, exported.board_sent) == (0, False)
+    assert [(each.encounter_id, each.kills) for each in exported.held_back] == [
+        (TWINS, 2), (ULATEK, 1),
+    ]
+    assert of_theirs(bucket) == []
+
+
+def test_a_kill_fetched_again_after_a_purge_is_sent(
+    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
+) -> None:
+    sent(owner, bucket)
+    withdraw(bucket)
+    fetched_again(officer, LATER)
+
+    exported = sent(officer, bucket)
+
+    assert (exported.others, exported.board_sent, exported.held_back) == (2, True, ())
+    assert asked(bucket, tmp_path / "mirror", PULLS) == EVERY_PULL
+
+
+def test_a_kill_with_no_raw_file_here_is_not_sent_after_a_purge(
+    officer: Path, bucket: Bucket
+) -> None:
+    withdraw(bucket)
+    fetched_again(officer, LATER)
+    shutil.rmtree(officer / "raw" / "others" / ONE)
+
+    exported = sent(officer, bucket)
+
+    assert [(each.encounter_id, each.kills) for each in exported.held_back] == [(TWINS, 1)]
+    assert {each.report_code for each in manifest_of(bucket).theirs()} == {BOTH}
+
+
+def test_a_purge_at_one_boss_lets_the_kills_of_the_others_go(
+    owner: Path, officer: Path, bucket: Bucket, tmp_path: Path
+) -> None:
+    sent(owner, bucket)
+    withdraw(bucket, TWINS)
+
+    exported = sent(officer, bucket)
+
+    assert exported.others == 1 and exported.board_sent
+    mirror = tmp_path / "mirror"
+    kills = "SELECT report_code, fight_id FROM fights WHERE side = 'others'"
+    assert asked(bucket, mirror, kills) == [(BOTH, 30)]
+    assert asked(bucket, mirror, "SELECT DISTINCT encounter_id FROM guild_first_kills") == [
+        (ULATEK,)
+    ]
+    assert sent(owner, bucket)[:4] == (0, 0, 0, False)
+
+
+def test_a_purge_of_one_boss_leaves_the_others_purges_remembered(bucket: Bucket) -> None:
+    withdraw(bucket, TWINS)
+    twins = manifest_of(bucket).purged_at(TWINS)
+    withdraw(bucket, ULATEK)
+
+    assert twins is not None and manifest_of(bucket).purged_at(TWINS) == twins
+    assert manifest_of(bucket).purged_at(1) is None
+
+    withdraw(bucket)
+    [purge] = manifest_of(bucket).withdrawn
+    assert purge.encounter_id is None and purge.at > twins
+
+
+def test_a_new_schema_version_starts_with_the_purges_of_the_one_before(
+    officer: Path, bucket: Bucket, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    earlier = Manifest(schema_version=SCHEMA_VERSION - 1, written_at="")
+    withdraw(bucket)
+    purge = manifest_of(bucket).withdrawn
+    bucket.remove(bucket.names(TOP))
+    bucket.write(
+        f"v{SCHEMA_VERSION - 1}/manifest.json",
+        earlier.model_copy(update={"withdrawn": purge}).model_dump_json().encode(),
+    )
+
+    assert sent(officer, bucket).others == 0
+
+    assert manifest_of(bucket).withdrawn == purge
+
+
+# Others at the same time.
+
+
+class Interrupted(FolderBucket):
+    """Lets somebody else do something whole, once, just before the n-th call."""
+
+    def __init__(self, folder: Path, at: int, meanwhile: Callable[[], object]) -> None:
+        super().__init__(LocalStore(str(folder), mkdir=True))
+        self._left, self._meanwhile = at, meanwhile
+
+    @property
+    def reached(self) -> bool:
+        return self._left <= 0
+
+    def _step(self) -> None:
+        self._left -= 1
+        if self._left == 0:
+            self._meanwhile()
+
+    def read_tagged(self, name: str) -> tuple[bytes, str] | None:
+        self._step()
+        return super().read_tagged(name)
+
+    def write_over(self, name: str, content: bytes, tag: str | None) -> bool:
+        self._step()
+        return super().write_over(name, content, tag)
+
+    def send(self, files: Mapping[str, Path]) -> None:
+        self._step()
+        super().send(files)
+
+    def fetch(self, files: Mapping[str, Path]) -> None:
+        self._step()
+        super().fetch(files)
+
+    def names(self, folder: str) -> list[str]:
+        self._step()
+        return super().names(folder)
+
+    def dates(self, folder: str) -> dict[str, datetime]:
+        self._step()
+        return super().dates(folder)
+
+    def remove(self, names: Sequence[str]) -> None:
+        self._step()
+        super().remove(names)
+
+
+def whole(bucket: Bucket) -> None:
+    """Every file the manifest names is there."""
+    manifest, there = manifest_of(bucket), set(bucket.names(TOP))
+    named = [(each.folder, each.tables) for each in manifest.reports]
+    if manifest.board is not None:
+        named.append((manifest.board.folder, manifest.board.tables))
+    for folder, tables in named:
+        assert {f"{TOP}/{folder}/{table}.parquet" for table in tables} <= there
+
+
+def each_step(
+    tmp_path: Path, act: Callable[[Bucket], object], meanwhile: Callable[[Bucket], object],
+    start: Callable[[Bucket], object] = lambda _: None,
+) -> Iterator[Bucket]:
+    """The bucket after `act`, with `meanwhile` done whole just before each of its calls."""
+    first = tmp_path / "start"
+    first.mkdir()
+    start(FolderBucket(LocalStore(str(first))))
+    for step in count(1):
+        folder = tmp_path / f"step{step}"
+        shutil.copytree(first, folder)
+        bucket = FolderBucket(LocalStore(str(folder)))
+        interrupted = Interrupted(folder, step, partial(meanwhile, bucket))
+        act(interrupted)
+        if not interrupted.reached:
+            assert step > 4
+            return
+        whole(bucket)
+        yield bucket
+        shutil.rmtree(folder)
+
+
+def test_an_export_at_any_step_of_another_loses_nothing_of_either(
+    owner: Path, officer: Path, tmp_path: Path
+) -> None:
+    """The officer lacks one of our pulls, and each has a kill the other lacks."""
+    without(officer, CODE, 30)
+    without(owner, BOTH, 22)
+    change(officer, f"DELETE FROM fights WHERE report_code = '{ONE}'")
+    want = {(CODE, 2), (BOTH, 2), (ONE, 1)}
+
+    for bucket in each_step(
+        tmp_path, lambda one: sent(owner, one), lambda one: sent(officer, one)
+    ):
+        assert {(r.report_code, r.pulls) for r in manifest_of(bucket).reports} == want
+        assert manifest_of(bucket).board is not None
+
+
+def test_a_report_replaced_while_it_is_being_fetched_is_decided_again(
+    built: Path, owner: Path, officer: Path, tmp_path: Path
+) -> None:
+    """The owner reads the poorer copies the officer sent, and the third, who has everything,
+    replaces them and removes their files."""
+    third = machine(built, tmp_path / "third")
+    without(officer, CODE, 30)
+    without(officer, BOTH, 30)
+    without(owner, BOTH, 22)
+    change(third, "UPDATE deaths SET killer_id = 3")
+
+    for bucket in each_step(
+        tmp_path, lambda one: sent(owner, one), lambda one: sent(third, one),
+        start=lambda one: sent(officer, one),
+    ):
+        pulls = {r.report_code: r.pulls for r in manifest_of(bucket).reports}
+        assert pulls == {CODE: 2, BOTH: 2, ONE: 1}
+
+
+def test_a_file_the_manifest_names_and_the_bucket_lost_is_said_at_once(
+    owner: Path, officer: Path, bucket: Bucket
+) -> None:
+    sent(owner, bucket)
+    there = manifest_of(bucket).report(CODE)
+    assert there is not None
+    bucket.remove([f"{TOP}/{there.folder}/fights.parquet"])
+    change(officer, "UPDATE deaths SET killer_id = 3")
+
+    with pytest.raises(BucketError, match="has just gone"):
+        sent(officer, bucket)
+
+
+def test_a_purge_at_any_step_of_an_export_leaves_no_kill_and_no_missing_file(
+    owner: Path, tmp_path: Path
+) -> None:
+    for bucket in each_step(tmp_path, lambda one: sent(owner, one), withdraw):
+        assert [each.report_code for each in manifest_of(bucket).reports] == [CODE]
+        assert of_theirs(bucket) == []
+
+
+def test_an_export_at_any_step_of_a_purge_leaves_no_kill_and_no_missing_file(
+    owner: Path, officer: Path, tmp_path: Path
+) -> None:
+    for bucket in each_step(
+        tmp_path, withdraw, lambda one: sent(officer, one), start=lambda one: sent(owner, one)
+    ):
+        assert [each.report_code for each in manifest_of(bucket).reports] == [CODE]
+        assert of_theirs(bucket) == []
+
+
+def test_kills_fetched_again_and_sent_at_any_step_of_a_purge_keep_their_files(
+    owner: Path, officer: Path, tmp_path: Path
+) -> None:
+    """The officer sends the very rows the purge is taking out, which it may not remove again."""
+    fetched_again(officer, LATER)
+    kept = set()
+
+    for bucket in each_step(
+        tmp_path, withdraw, lambda one: sent(officer, one), start=lambda one: sent(owner, one)
+    ):
+        kept.add(len(manifest_of(bucket).theirs()))
+
+    assert kept == {0, 2}
+
+
+def test_exports_at_once_over_the_store_s_own_conditional_write_lose_nothing(
+    built: Path, tmp_path: Path
+) -> None:
+    """The folder of the other tests judges the condition itself: this store does as R2 does."""
+    store = MemoryStore()
+    labs = [machine(built, tmp_path / name) for name in ("one", "two", "three")]
+    without(labs[0], BOTH, 22)
+    without(labs[1], BOTH, 30)
+    without(labs[2], CODE, 22)
+
+    with ThreadPoolExecutor(len(labs)) as pool:
+        list(pool.map(lambda lab: sent(lab, Bucket(store)), labs))
+
+    whole(Bucket(store))
+    assert asked(Bucket(store), tmp_path / "mirror", PULLS) == EVERY_PULL
+
+
+def test_a_write_that_landed_and_was_told_refused_is_not_done_twice(
+    owner: Path, tmp_path: Path
+) -> None:
+    class AnswerLost(FolderBucket):
+        def write_over(self, name: str, content: bytes, tag: str | None) -> bool:
+            super().write_over(name, content, tag)
+            return False
+
+    bucket = AnswerLost(LocalStore(str(tmp_path / "bucket"), mkdir=True))
+
+    exported = sent(owner, bucket)
+
+    assert (exported.ours, exported.others, exported.board_sent) == (1, 2, True)
+    folders = {name.rpartition("/")[0] for name in bucket.names(TOP)} - {TOP}
+    assert len(folders) == 4
+
+
+def test_a_manifest_others_keep_changing_is_given_up_and_said(
+    bucket: Bucket, tmp_path: Path
+) -> None:
+    asked_for = []
+
+    class Busy(FolderBucket):
+        def write_over(self, name: str, content: bytes, tag: str | None) -> bool:
+            asked_for.append(name)
+            return False
+
+    with pytest.raises(BucketError, match="somebody else is sending"):
+        change_manifest(
+            Busy(LocalStore(str(tmp_path / "bucket"))), SCHEMA_VERSION, lambda manifest: manifest
+        )
+
+    assert len(asked_for) == share.TRIES
````

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -27,6 +27,7 @@ from tests.lab.boss_files import BROKEN_EGGS, use_boss_files
 from tests.lab.built_once import copy_of
 from tests.lab.characters import ADDRESS, character_answer, ranked_kill
 from tests.lab.fixture import CODE, LabApi, provisioned, store_document, stored_document
+from tests.lab.folder_bucket import FolderBucket
 from tests.lab.links import linked
 from tests.lab.page_rules import assert_self_contained
 from tests.lab.test_mirror import held
@@ -2786,7 +2787,7 @@ def shared_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
     """A folder in the place of the bucket the settings would name."""
     folder = tmp_path / "bucket"
     monkeypatch.setattr(
-        "wowperf.cli.shared_bucket", lambda: Bucket(LocalStore(str(folder), mkdir=True))
+        "wowperf.cli.shared_bucket", lambda: FolderBucket(LocalStore(str(folder), mkdir=True))
     )
     return folder
 
@@ -2806,21 +2807,28 @@ def test_export_says_what_it_sent_and_names_no_report_of_another_guild(
     assert first.exit_code == 0, first.stderr
     assert re.search(r"^1 of our reports and 2 of other guilds sent, \d+\.\d MB\n", first.stdout)
     assert f"the bucket holds schema version {SCHEMA_VERSION}" in first.stdout
-    assert "report 3 of 3 sent" in first.stderr
+    assert "report 3 of 3 done" in first.stderr
     assert "0 of our reports and 0 of other guilds sent" in again.stdout
     assert "refkill" not in first.stdout + first.stderr
 
 
-def test_export_ours_only_says_what_it_took_back(shared_folder: Path, tmp_path: Path) -> None:
+def test_export_ours_only_sends_ours_and_leaves_the_kills_there(
+    shared_folder: Path, tmp_path: Path
+) -> None:
     two_bosses_of_theirs(tmp_path)
     exported(tmp_path)
+    there = kills_there(shared_folder)
+    our_night_changed(tmp_path)
+    con = connect(tmp_path / "lab.duckdb")
+    con.execute("UPDATE deaths SET killer_id = 4242")
+    con.close()
 
     result = exported(tmp_path, "--ours-only")
 
     assert result.exit_code == 0, result.stderr
-    assert "2 kills of other guilds taken back from the bucket" in result.stdout
-    assert not list(shared_folder.rglob("others/*/*/*.parquet"))
-    assert last_sent(tmp_path) == [("ours", CODE)]
+    assert "1 of our reports and 0 of other guilds sent" in result.stdout
+    assert kills_there(shared_folder) == there
+    assert len(last_sent(tmp_path)) == 3
 
 
 def test_export_takes_a_report_s_url(shared_folder: Path, tmp_path: Path) -> None:
@@ -2858,7 +2866,7 @@ def assert_nothing_is_understated(folder: Path, tmp_path: Path) -> None:
     assert kills_there(folder) <= recorded
 
 
-class Failing(Bucket):
+class Failing(FolderBucket):
     """Stops halfway through its n-th sending of files, or at any removal."""
 
     def __init__(self, folder: Path, *, at_send: int = 0, at_removal: bool = False) -> None:
@@ -2912,27 +2920,31 @@ def test_two_exports_stopped_in_a_row_forget_no_kill(
     assert again.exit_code == 1
     assert_nothing_is_understated(shared_folder, tmp_path)
 
-    assert exported(tmp_path, "--ours-only").exit_code == 0
+    assert purged(tmp_path, "--only", "bucket", "--yes").exit_code == 0
     assert not kills_there(shared_folder)
     assert last_sent(tmp_path) == [("ours", CODE)]
 
 
-def test_an_ours_only_stopped_before_its_sweep_forgets_no_kill(
+def test_a_purge_stopped_before_it_removes_a_file_forgets_no_kill(
     shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
 ) -> None:
     two_bosses_of_theirs(tmp_path)
     exported(tmp_path)
     our_night_changed(tmp_path)
 
-    stopped = exported_through(
-        monkeypatch, Failing(shared_folder, at_removal=True), tmp_path, "--ours-only"
-    )
+    with monkeypatch.context() as through:
+        through.setattr(
+            "wowperf.cli.shared_bucket", lambda: Failing(shared_folder, at_removal=True)
+        )
+        stopped = purged(tmp_path, "--only", "bucket", "--yes")
     assert stopped.exit_code == 1
     assert_nothing_is_understated(shared_folder, tmp_path)
 
     # The manifest names no kill any more, and their files are there.
     exported_through(monkeypatch, Failing(shared_folder, at_send=1), tmp_path, "--report", CODE)
     assert_nothing_is_understated(shared_folder, tmp_path)
+    assert exported(tmp_path, "--report", CODE).exit_code == 0
+    assert_nothing_is_understated(shared_folder, tmp_path)
 
 
 def made_older(folder: Path, tmp_path: Path) -> None:
@@ -2960,14 +2972,14 @@ def test_an_export_after_a_schema_bump_keeps_the_record_of_the_older_version(
     }
     assert_nothing_is_understated(shared_folder, tmp_path)
 
-    assert exported(tmp_path, "--ours-only").exit_code == 0
+    assert purged(tmp_path, "--only", "bucket", "--yes").exit_code == 0
 
     assert not kills_there(shared_folder)
     assert Records(tmp_path).read_all().kills() == 0
     assert last_sent(tmp_path, SCHEMA_VERSION - 1) == [("ours", CODE)]
 
 
-def test_ours_only_leaves_the_record_of_a_version_it_could_not_read(
+def test_a_purge_leaves_the_record_of_a_version_it_could_not_read(
     shared_folder: Path, tmp_path: Path
 ) -> None:
     two_bosses_of_theirs(tmp_path)
@@ -2975,7 +2987,7 @@ def test_ours_only_leaves_the_record_of_a_version_it_could_not_read(
     made_older(shared_folder, tmp_path)
     (shared_folder / f"v{SCHEMA_VERSION - 1}" / "manifest.json").write_bytes(b"{}")
 
-    assert exported(tmp_path, "--ours-only").exit_code == 1
+    assert purged(tmp_path, "--only", "bucket", "--yes").exit_code == 1
 
     assert_nothing_is_understated(shared_folder, tmp_path)
 
@@ -2999,7 +3011,7 @@ def test_an_export_stops_before_sending_over_a_record_it_cannot_read(
     assert record.read_bytes() == b'{"reports": "refkillA"}'
 
 
-def test_ours_only_says_which_older_record_it_could_not_bring_up_to_date(
+def test_a_purge_says_which_older_record_it_could_not_bring_up_to_date(
     shared_folder: Path, tmp_path: Path
 ) -> None:
     two_bosses_of_theirs(tmp_path)
@@ -3008,7 +3020,7 @@ def test_ours_only_says_which_older_record_it_could_not_bring_up_to_date(
     record = tmp_path / "shared" / f"v{SCHEMA_VERSION - 1}.json"
     record.write_bytes(b"{}")
 
-    result = exported(tmp_path, "--ours-only")
+    result = purged(tmp_path, "--only", "bucket", "--yes")
 
     assert result.exit_code == 0, result.stderr
     assert not kills_there(shared_folder)
@@ -3031,7 +3043,7 @@ def held_open(monkeypatch: pytest.MonkeyPatch, record: Path, *, after: int = 0)
     monkeypatch.setattr("wowperf.adapters.cache.disk.os.replace", refusing)
 
 
-def test_ours_only_goes_on_past_an_older_record_the_disk_refuses_to_change(
+def test_a_purge_goes_on_past_an_older_record_the_disk_refuses_to_change(
     shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
 ) -> None:
     two_bosses_of_theirs(tmp_path)
@@ -3045,7 +3057,7 @@ def test_ours_only_goes_on_past_an_older_record_the_disk_refuses_to_change(
 
     with monkeypatch.context() as holding:
         held_open(holding, record)
-        result = exported(tmp_path, "--ours-only")
+        result = purged(tmp_path, "--only", "bucket", "--yes")
 
     assert result.exit_code == 0, result.stderr
     assert not kills_there(shared_folder)
@@ -3054,8 +3066,9 @@ def test_ours_only_goes_on_past_an_older_record_the_disk_refuses_to_change(
     assert last_sent(tmp_path) == [("ours", CODE)]
     assert ("others", "refkillA") in last_sent(tmp_path, SCHEMA_VERSION - 1)
 
-    assert exported(tmp_path, "--ours-only").exit_code == 0
-    assert last_sent(tmp_path, SCHEMA_VERSION - 1) == [("ours", CODE)]
+    # The bucket holds them no more, and the next purge says what to do with that record.
+    again = purged(tmp_path, "--only", "bucket", "--yes")
+    assert "This machine's record names 2 kills of other guilds that the bucket" in again.stderr
 
 
 def test_a_finished_export_whose_record_cannot_be_cut_down_says_what_it_sent(
@@ -3086,13 +3099,14 @@ def test_a_finished_export_whose_record_cannot_be_cut_down_says_what_it_sent(
 
 
 @pytest.mark.parametrize("ours", ["changed", "unchanged"])
-def test_an_ours_only_whose_record_cannot_be_written_says_once_why_and_what_it_did(
+def test_an_export_whose_record_cannot_be_written_says_once_why_and_what_it_did(
     shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ours: str
 ) -> None:
     two_bosses_of_theirs(tmp_path)
     exported(tmp_path)
     if ours == "changed":
         our_night_changed(tmp_path)
+    before = kills_there(shared_folder)
     record = tmp_path / "shared" / f"v{SCHEMA_VERSION}.json"
 
     with monkeypatch.context() as holding:
@@ -3100,52 +3114,12 @@ def test_an_ours_only_whose_record_cannot_be_written_says_once_why_and_what_it_d
         result = exported(tmp_path, "--ours-only")
 
     assert result.exit_code == 1
-    assert not kills_there(shared_folder)
+    assert kills_there(shared_folder) == before
     assert result.stderr.count(f"{record} could not be written (Access is denied)") == 1
-    stopped = "The kills of other guilds are out of the bucket, but our reports were not all sent"
-    assert (stopped in result.stderr) == (ours == "changed")
+    # Nothing goes before it is noted.
     assert ("The export is done, but not its record" in result.stderr) == (ours == "unchanged")
 
-    assert exported(tmp_path, "--ours-only").exit_code == 0
-    assert last_sent(tmp_path) == [("ours", CODE)]
-
-
-def test_an_ours_only_stopped_at_our_night_says_the_kills_are_out(
-    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
-) -> None:
-    two_bosses_of_theirs(tmp_path)
-    exported(tmp_path)
-    our_night_changed(tmp_path)
-
-    result = exported_through(
-        monkeypatch, Failing(shared_folder, at_send=1), tmp_path, "--ours-only"
-    )
-
-    assert result.exit_code == 1
-    assert not kills_there(shared_folder)
-    said = result.stderr.splitlines()
-    assert said[-2].startswith("The kills of other guilds are out of the bucket, but our reports")
-    assert said[-1] == "The bucket did not answer"
-
-
-def test_an_ours_only_stopped_beside_an_unreadable_version_does_not_say_all_kills_are_out(
-    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
-) -> None:
-    two_bosses_of_theirs(tmp_path)
-    exported(tmp_path)
-    our_night_changed(tmp_path)
-    older = older_version_unreadable(shared_folder)
-
-    result = exported_through(
-        monkeypatch, Failing(shared_folder, at_send=1), tmp_path, "--ours-only"
-    )
-
-    assert result.exit_code == 1
-    assert kills_there(shared_folder) == {(SCHEMA_VERSION - 1, "refkillC")}
-    assert "are out of every version of the bucket that can be read, but our" in result.stderr
-    assert f"{older}/manifest.json in the bucket cannot be read" in result.stderr
-    assert "The bucket did not answer" in result.stderr
-    assert "refkill" not in result.stdout + result.stderr
+    assert ("1 of our" in exported(tmp_path, "--ours-only").stdout) == (ours == "changed")
 
 
 def test_an_export_that_moves_only_the_kill_boards_says_so(
@@ -3160,21 +3134,20 @@ def test_an_export_that_moves_only_the_kill_boards_says_so(
     con.close()
 
     sent, again = exported(tmp_path), exported(tmp_path)
-    taken = exported(tmp_path, "--ours-only")
 
-    assert (sent.exit_code, taken.exit_code) == (0, 0), sent.stderr + taken.stderr
+    assert (sent.exit_code, again.exit_code) == (0, 0), sent.stderr + again.stderr
     assert "0 of our reports and 0 of other guilds sent" in sent.stdout
     assert "the kill boards' tables sent" in sent.stdout
     assert "kill boards" not in again.stdout
-    assert "the kill boards' tables taken back from the bucket" in taken.stdout
 
 
 def test_an_export_that_cannot_list_the_versions_has_said_what_it_sent(
     shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
 ) -> None:
     two_bosses_of_theirs(tmp_path)
+    exported(tmp_path, "--report", CODE)
 
-    class Unlisted(Bucket):
+    class Unlisted(FolderBucket):
         def folders(self) -> list[str]:
             raise BucketUnreachable("The bucket did not answer")
 
@@ -3183,7 +3156,7 @@ def test_an_export_that_cannot_list_the_versions_has_said_what_it_sent(
     )
 
     assert result.exit_code == 0
-    assert "1 of our reports and 2 of other guilds sent" in result.stdout
+    assert "0 of our reports and 2 of other guilds sent" in result.stdout
     assert "the bucket did not say which schema versions it holds" in result.stderr
 
 
@@ -3249,22 +3222,18 @@ def older_version_unreadable(folder: Path) -> str:
     return older.name
 
 
-def test_export_ours_only_says_the_rest_is_done_where_an_older_version_cannot_be_read(
+def test_an_older_version_that_cannot_be_read_stops_no_export(
     shared_folder: Path, tmp_path: Path
 ) -> None:
     two_bosses_of_theirs(tmp_path)
-    exported(tmp_path, "--report", "refkillA")
     older = older_version_unreadable(shared_folder)
+    before = every_file(shared_folder / older)
 
-    result = exported(tmp_path, "--ours-only")
+    result = exported(tmp_path)
 
-    assert result.exit_code == 1
-    done, why = result.stderr.splitlines()[-2:]
-    assert done.startswith("The rest is done: ")
-    assert f"{older}/manifest.json in the bucket cannot be read" in why
-    assert "refkill" not in result.stdout + result.stderr
-    assert list(shared_folder.glob(f"v{SCHEMA_VERSION}/ours/{CODE}/*/fights.parquet"))
-    assert not list(shared_folder.glob(f"v{SCHEMA_VERSION}/others/*/*/*.parquet"))
+    assert result.exit_code == 0, result.stderr
+    assert "1 of our reports and 2 of other guilds sent" in result.stdout
+    assert every_file(shared_folder / older) == before
 
 
 def test_export_says_nothing_is_done_where_this_version_cannot_be_read(
@@ -3364,7 +3333,7 @@ def test_an_officer_out_of_reach_of_the_bucket_is_told_of_when_the_mirror_is(
     asked = "SELECT count(*) AS pulls FROM fights"
     query(officer, asked)
 
-    class Unanswering(Bucket):
+    class Unanswering(FolderBucket):
         def read(self, name: str) -> bytes | None:
             raise BucketUnreachable("The bucket did not answer")
 
@@ -3508,24 +3477,24 @@ def of_theirs_here(tmp_path: Path) -> list[object]:
 UNFINISHED = "Run the same command again once that is put right."
 
 
-class ReadOnly(Bucket):
+class ReadOnly(FolderBucket):
     """A bucket whose token may only read."""
 
-    def write(self, name: str, content: bytes) -> None:
+    def write_over(self, name: str, content: bytes, tag: str | None) -> bool:
         raise BucketError("The bucket refused to write")
 
     def remove(self, names: Sequence[str]) -> None:
         raise BucketError("The bucket refused to remove files")
 
 
-class Unlisted(Bucket):
+class Unlisted(FolderBucket):
     """A bucket out of reach, as with no connection."""
 
     def folders(self) -> list[str]:
         raise BucketUnreachable("The bucket did not answer")
 
 
-class InBatches(Bucket):
+class InBatches(FolderBucket):
     """Removes files as S3 does, some at a time, and is refused once the first ones have gone."""
 
     def remove(self, names: Sequence[str]) -> None:
@@ -3583,6 +3552,45 @@ def test_purge_only_bucket_leaves_what_is_here(shared_folder: Path, tmp_path: Pa
     assert last_sent(tmp_path) == [("ours", CODE)]
 
 
+def test_an_export_after_a_purge_says_what_stays_out_and_how_to_remove_it_here(
+    shared_folder: Path, tmp_path: Path
+) -> None:
+    two_bosses_of_theirs(tmp_path)
+    purged(tmp_path, "--only", "bucket", "--yes")
+
+    result = exported(tmp_path)
+
+    assert result.exit_code == 0, result.stderr
+    today = datetime.now(UTC).strftime("%Y-%m-%d")
+    assert (
+        f"1 kill of other guilds at boss 3421 not sent: purged for everyone on {today}. "
+        "`wowperf lab purge --boss 3421 --only here` removes it from this machine"
+    ) in result.stdout
+    assert not kills_there(shared_folder)
+    assert "refkill" not in result.stdout + result.stderr
+
+
+def test_an_export_says_which_reports_it_left_as_the_bucket_holds_them(
+    shared_folder: Path, tmp_path: Path
+) -> None:
+    two_bosses_of_theirs(tmp_path)
+    exported(tmp_path)
+    con = connect(tmp_path / "lab.duckdb")
+    con.execute("DELETE FROM upkeep_pulls WHERE report_code = ?", [CODE])
+    con.close()
+
+    fuller = exported(tmp_path)
+    con = connect(tmp_path / "lab.duckdb")
+    con.execute("INSERT INTO enemy_buff_pulls VALUES (?, 22, 1, 0, 0, 0)", [CODE])
+    con.close()
+    split = exported(tmp_path)
+
+    assert (fuller.exit_code, split.exit_code) == (0, 0)
+    assert "1 report left as the bucket holds them: it has all that is here" in fuller.stdout
+    assert f"Report {CODE} was not sent" in split.stdout
+    assert f"`wowperf lab provision {CODE}`" in split.stdout
+
+
 def test_purge_counts_then_takes_back_what_the_bucket_holds(
     shared_folder: Path, tmp_path: Path
 ) -> None:
@@ -3605,7 +3613,8 @@ def test_purge_counts_then_takes_back_what_the_bucket_holds(
     assert done.stderr == ""
     said = done.stdout.splitlines()
     assert [line.split(",")[0] for line in said if line.startswith("Removed")]
-    assert said[-1].startswith("2 kills of other guilds taken back from the bucket; an officer's")
+    assert said[-2].startswith("2 kills of other guilds taken back from the bucket; an officer's")
+    assert said[-1] == "What was fetched before now is not sent again, whoever exports"
     assert not kills_there(shared_folder) and not of_theirs_here(tmp_path)
     assert last_sent(tmp_path) == [("ours", CODE)]
 
@@ -3662,7 +3671,7 @@ def test_the_bucket_is_asked_nothing_before_what_is_held_here_has_gone(
 
     def opened() -> Bucket:
         held_then.append(of_theirs_here(tmp_path))
-        return Bucket(LocalStore(str(shared_folder)))
+        return FolderBucket(LocalStore(str(shared_folder)))
 
     monkeypatch.setattr("wowperf.cli.shared_bucket", opened)
 
@@ -3948,7 +3957,11 @@ def test_files_left_in_the_bucket_go_and_a_boss_held_nowhere_is_refused_all_the_
         assert "to take back" not in said.stdout and "Add --yes" not in said.stdout
     assert "holds files of other guilds that" in counted.stdout
     assert "files of other guilds left in the bucket" in result.stdout
-    assert every_file(shared_folder) == before
+    after = every_file(shared_folder)
+    assert after.keys() == before.keys()
+    assert {name for name in after if after[name] != before[name]} == {
+        f"v{SCHEMA_VERSION}/manifest.json"
+    }
 
 
 def test_the_kill_boards_alone_are_counted_and_taken_back(
@@ -3975,7 +3988,7 @@ def test_a_purge_of_another_bucket_says_what_this_machine_sent_elsewhere(
     """A bucket's name changed in the settings: nothing sent to the former one is reached."""
     two_bosses_of_theirs(tmp_path)
     exported(tmp_path)
-    another = Bucket(LocalStore(str(tmp_path / "another"), mkdir=True))
+    another = FolderBucket(LocalStore(str(tmp_path / "another"), mkdir=True))
     if version != "not there":
         shutil.copytree(shared_folder, tmp_path / "another", dirs_exist_ok=True)
         withdraw(another)
@@ -4099,7 +4112,7 @@ def test_a_kill_whose_files_a_purge_by_boss_could_not_remove_is_said_to_stay(
         (tmp_path / "shared").rename(tmp_path / "moved")
     kill = tmp_path / "raw" / "others" / "refkillB"
     (kill / "Fights.json").unlink()
-    bucket = Bucket(LocalStore(str(shared_folder))) if knows == "the bucket" else None
+    bucket = FolderBucket(LocalStore(str(shared_folder))) if knows == "the bucket" else None
     asked = ("--boss", "3492")
 
     with monkeypatch.context() as blocked:
@@ -4147,7 +4160,7 @@ def test_a_count_says_what_a_stopped_purge_had_moved_aside(
 ) -> None:
     two_bosses_of_theirs(tmp_path)
     exported(tmp_path)
-    theirs = Bucket(LocalStore(str(shared_folder)))
+    theirs = FolderBucket(LocalStore(str(shared_folder)))
     purged_through(monkeypatch, theirs if known_to == "nothing" else None, tmp_path, "--yes")
     bucket = None if known_to == "a record" else theirs
     aside = tmp_path / "raw" / "others" / ".removed"
@@ -4192,7 +4205,7 @@ def test_a_kill_an_export_never_sent_is_one_of_the_reasons_the_bucket_lacks_it(
 ) -> None:
     two_bosses_of_theirs(tmp_path)
 
-    class NoneOfTheirs(Bucket):
+    class NoneOfTheirs(FolderBucket):
         def send(self, files: Mapping[str, Path]) -> None:
             if any("/others/" in name for name in files):
                 raise BucketUnreachable("The bucket did not answer")
@@ -4216,7 +4229,7 @@ def test_the_advice_on_an_older_version_s_record_forgets_no_kill_still_in_the_bu
     """An export stopped once the first kill was sent, then the schema version raised."""
     two_bosses_of_theirs(tmp_path)
 
-    class StoppedAtTheSecond(Bucket):
+    class StoppedAtTheSecond(FolderBucket):
         def send(self, files: Mapping[str, Path]) -> None:
             if any("/refkillB/" in name for name in files):
                 raise BucketUnreachable("The bucket did not answer")
@@ -4252,9 +4265,8 @@ def test_the_advice_on_an_older_version_s_record_forgets_no_kill_still_in_the_bu
     assert (later.stdout, later.stderr) == ("The lab holds nothing of other guilds.\n", "")
 
 
-@pytest.mark.parametrize("act", ["purge", "export"])
 def test_a_version_that_lost_its_manifest_keeps_our_reports_in_its_record(
-    shared_folder: Path, tmp_path: Path, act: str
+    shared_folder: Path, tmp_path: Path
 ) -> None:
     """Their files are still in the bucket, as a withdrawal removes none of ours."""
     two_bosses_of_theirs(tmp_path)
@@ -4263,7 +4275,7 @@ def test_a_version_that_lost_its_manifest_keeps_our_reports_in_its_record(
     older = SCHEMA_VERSION - 1
     (shared_folder / f"v{older}" / "manifest.json").unlink()
 
-    done = purged(tmp_path, "--yes") if act == "purge" else exported(tmp_path, "--ours-only")
+    done = purged(tmp_path, "--yes")
 
     assert done.exit_code == 0, done.stderr
     assert list((shared_folder / f"v{older}" / "ours").rglob("*.parquet"))
@@ -4291,7 +4303,7 @@ def test_a_purge_empties_the_mirror_beside_the_base_of_theirs(
     exported(tmp_path)
     assert query(tmp_path, *ASKED_OF_THE_MIRROR).stdout.splitlines()[-1] == "2"
     before = every_file(tmp_path / "mirror")
-    bucket = Bucket(LocalStore(str(shared_folder))) if named else None
+    bucket = FolderBucket(LocalStore(str(shared_folder))) if named else None
 
     counted = purged_through(monkeypatch, bucket, tmp_path, *asked)
 
@@ -4303,7 +4315,7 @@ def test_a_purge_empties_the_mirror_beside_the_base_of_theirs(
     assert "removed from the mirror" in done.stdout
     assert not mirrored(tmp_path)
 
-    class Away(Bucket):
+    class Away(FolderBucket):
         def read(self, name: str) -> bytes | None:
             raise BucketUnreachable("The bucket did not answer")
 
@@ -4382,29 +4394,6 @@ def test_a_mirror_that_is_a_link_is_a_failure_of_a_purge_that_only_finished_anot
     assert result.exit_code == 1 and "is a link" in result.stderr
 
 
-def test_an_ours_only_the_bucket_stops_at_its_last_sweep_does_not_say_reports_are_missing(
-    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
-) -> None:
-    two_bosses_of_theirs(tmp_path)
-    exported(tmp_path)
-
-    class StoppedOnceOut(Bucket):
-        def remove(self, names: Sequence[str]) -> None:
-            if not kills_there(shared_folder):
-                raise BucketUnreachable("The bucket did not answer")
-            super().remove(names)
-
-    result = exported_through(
-        monkeypatch, StoppedOnceOut(LocalStore(str(shared_folder))), tmp_path, "--ours-only"
-    )
-
-    assert result.exit_code == 1
-    assert (
-        "The kills of other guilds are out of the bucket, but the export of our reports did not end"
-    ) in result.stderr
-    assert "not all sent" not in result.stderr
-
-
 @pytest.mark.parametrize("named", [True, False], ids=["a bucket", "no bucket"])
 def test_a_purge_this_machine_refuses_says_the_bucket_was_left(
     shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, named: bool
@@ -4416,7 +4405,7 @@ def test_a_purge_this_machine_refuses_says_the_bucket_was_left(
     con.close()
     before = every_file(shared_folder)
 
-    bucket = Bucket(LocalStore(str(shared_folder))) if named else None
+    bucket = FolderBucket(LocalStore(str(shared_folder))) if named else None
     result = purged_through(monkeypatch, bucket, tmp_path, "--yes")
 
     assert result.exit_code == 1
````

````diff
--- a/tests/lab/test_mirror.py
+++ b/tests/lab/test_mirror.py
@@ -15,6 +15,7 @@ import pytest
 from obstore.store import LocalStore
 
 from tests.lab.fixture import CODE
+from tests.lab.folder_bucket import FolderBucket
 from tests.lab.links import linked
 from tests.lab.rows import put
 from tests.lab.two_sides import BOTH, ONE, build_two_sides
@@ -22,6 +23,7 @@ from tests.lab.view_names import LAB_VIEWS
 from wowperf.lab import mechanics
 from wowperf.lab.bucket import Bucket, BucketError, BucketUnreachable
 from wowperf.lab.database import Connection, insert
+from wowperf.lab.export import export
 from wowperf.lab.mirror import (
     bring_up_to_date,
     drawing_from_mirror,
@@ -31,7 +33,8 @@ from wowperf.lab.mirror import (
     theirs_in,
 )
 from wowperf.lab.query import QueryRefused, functions, read_answer, relations, write_answer
-from wowperf.lab.share import export, withdraw
+from wowperf.lab.raw_store import RawStore
+from wowperf.lab.share import withdraw
 from wowperf.lab.store import (
     SCHEMA_VERSION,
     StoreError,
@@ -48,7 +51,7 @@ def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
     """The small lab of two sides, with a row in every table, and a bucket it was exported to."""
     root = build_two_sides(tmp_path_factory.mktemp("lab"))
     fill_empty_tables(root / "lab.duckdb")
-    send(root / "lab.duckdb", Bucket(LocalStore(str(root / "bucket"), mkdir=True)))
+    send(root / "lab.duckdb", FolderBucket(LocalStore(str(root / "bucket"), mkdir=True)))
     return root
 
 
@@ -91,16 +94,16 @@ def fill_empty_tables(database: Path) -> None:
 def send(database: Path, bucket: Bucket) -> None:
     con = open_reading(database)
     try:
-        export(con, bucket, database.parent / ".sending")
+        export(con, bucket, database.parent / ".sending", RawStore(database.parent / "raw"))
     finally:
         con.close()
 
 
 def shared(lab: Path) -> Bucket:
-    return Bucket(LocalStore(str(lab / "bucket")))
+    return FolderBucket(LocalStore(str(lab / "bucket")))
 
 
-class Unanswering(Bucket):
+class Unanswering(FolderBucket):
     """A bucket out of reach, as with no connection."""
 
     def read(self, name: str) -> bytes | None:
@@ -222,7 +225,7 @@ def test_the_mirror_of_another_schema_version_goes_too(lab: Path) -> None:
 def test_a_fetch_stopped_partway_is_fetched_again_whole(lab: Path) -> None:
     root = lab / "mirror"
 
-    class Stopping(Bucket):
+    class Stopping(FolderBucket):
         def fetch(self, files: object) -> None:
             for path in dict(files).values():  # type: ignore[call-overload]
                 path.write_bytes(b"half")
@@ -242,7 +245,7 @@ def test_a_mirror_half_brought_up_to_date_is_not_read_as_if_it_were_whole(lab: P
     con.close()
     send(lab / "lab.duckdb", shared(lab))
 
-    class Falling(Bucket):
+    class Falling(FolderBucket):
         def fetch(self, files: object) -> None:
             raise BucketUnreachable("The bucket did not answer")
 
@@ -287,7 +290,7 @@ def test_a_bucket_without_this_schema_version_names_those_it_has(lab: Path) -> N
 
 
 def test_an_empty_bucket_says_it_holds_none(lab: Path, tmp_path: Path) -> None:
-    empty = Bucket(LocalStore(str(tmp_path / "empty"), mkdir=True))
+    empty = FolderBucket(LocalStore(str(tmp_path / "empty"), mkdir=True))
 
     with pytest.raises(BucketError, match="it holds: none"):
         bring_up_to_date(empty, lab / "mirror")
@@ -403,7 +406,7 @@ def test_a_folder_that_lacks_a_file_is_fetched_again(lab: Path) -> None:
 
 
 def test_a_file_that_cannot_be_written_is_said_in_the_lab_s_words(lab: Path) -> None:
-    class Full(Bucket):
+    class Full(FolderBucket):
         def fetch(self, files: Mapping[str, Path]) -> None:
             raise OSError(28, "No space left on device")
 
@@ -444,7 +447,7 @@ class Stopped(Exception):
     """A run cut at one of its calls to the bucket."""
 
 
-class Stopping(Bucket):
+class Stopping(FolderBucket):
     """Counts the calls, and stops at the n-th: before it, or with half its files fetched."""
 
     def __init__(self, folder: Path, stop_at: int) -> None:
@@ -1003,7 +1006,7 @@ def test_a_folder_named_as_a_partition_gives_the_rows_no_column(lab: Path) -> No
 
 
 def test_a_bucket_that_answers_no_manifest_is_not_taken_as_out_of_reach(lab: Path) -> None:
-    class Falling(Bucket):
+    class Falling(FolderBucket):
         def read(self, name: str) -> bytes | None:
             return None
 
````

````diff
--- a/tests/lab/test_page_bases.py
+++ b/tests/lab/test_page_bases.py
@@ -15,6 +15,7 @@ from typer.testing import CliRunner
 
 from tests.lab.built_once import copy_of
 from tests.lab.fixture import CODE, LabApi
+from tests.lab.folder_bucket import FolderBucket
 from tests.lab.shared_night import (
     build_kills_alone,
     build_night_alone,
@@ -57,19 +58,19 @@ def lab_api(monkeypatch: pytest.MonkeyPatch) -> LabApi:
     return wire(monkeypatch, LabApi())
 
 
-class Refusing(Bucket):
+class Refusing(FolderBucket):
     """A bucket that fails when it is asked anything."""
 
     def read(self, name: str) -> bytes | None:
         raise AssertionError(f"the shared base was asked for {name}")
 
 
-class Away(Bucket):
+class Away(FolderBucket):
     def read(self, name: str) -> bytes | None:
         raise BucketUnreachable("The bucket did not answer")
 
 
-class Revoked(Bucket):
+class Revoked(FolderBucket):
     def read(self, name: str) -> bytes | None:
         raise BucketError("The bucket refused the key")
 
@@ -83,7 +84,7 @@ def share(
     root.mkdir()
     copy_of(build, root)
     folder = str(tmp_path / "bucket")
-    send(root / "lab.duckdb", Bucket(LocalStore(folder, mkdir=True)))
+    send(root / "lab.duckdb", FolderBucket(LocalStore(folder, mkdir=True)))
     monkeypatch.setattr("wowperf.cli.shared_bucket", lambda: kind(LocalStore(folder)))
 
 
````

````diff
--- a/tests/lab/test_records.py
+++ b/tests/lab/test_records.py
@@ -62,18 +62,21 @@ def test_a_record_replaced_says_just_what_is_left(records: Records) -> None:
     assert records.read(10) == manifest(10, OTHER)
 
 
-def test_a_record_replaced_keeps_the_reports_of_ours_the_bucket_no_longer_names(
+def test_a_record_replaced_keeps_what_the_sweep_left_and_no_manifest_names(
     records: Records,
 ) -> None:
-    """An export's sweep leaves their files. The former rows of one that is named have gone."""
+    """A report of ours it never removes, and what an export stopped the same day had sent."""
     lost, former, later = (
         report(code, digest, 3, ULATEK, side="ours")
         for code, digest in (("ourA", "eee"), ("ourB", "fff"), ("ourB", "ggg"))
     )
-    records.widen(manifest(10, lost, former, FORMER))
-    records.replace(manifest(10, later))
+    board = SharedBoard(digest="ddd", folder="board/ddd", tables=("partitions",))
+    records.widen(manifest(10, lost, former, FORMER, OTHER, board=board))
+    records.replace(manifest(10, later), (lost.folder, OTHER.folder, board.folder, "ours/x/y"))
 
-    assert records.read(10) == manifest(10, later, lost)
+    assert records.read(10) == manifest(10, later, lost, OTHER, board=board)
+    records.replace(manifest(10, later))
+    assert records.read(10) == manifest(10, later)
 
 
 def test_a_record_after_a_withdrawal_still_names_every_report_of_ours(records: Records) -> None:
````

````diff
--- a/tests/lab/test_share.py
+++ b/tests/lab/test_share.py
@@ -3,9 +3,11 @@
 
 import itertools
 import json
+import os
 import re
 import shutil
 from collections.abc import Callable, Mapping, Sequence
+from datetime import datetime
 from pathlib import Path
 from typing import Any
 
@@ -13,15 +15,15 @@ import pytest
 from obstore.store import LocalStore
 
 from tests.lab.fixture import CODE
+from tests.lab.folder_bucket import FolderBucket
 from tests.lab.links import linked
 from tests.lab.two_sides import BOTH, ONE, TWINS, ULATEK, build_two_sides
 from wowperf.lab.bucket import Bucket, BucketError, BucketUnreachable
+from wowperf.lab.export import Exported, export
+from wowperf.lab.raw_store import RawStore
 from wowperf.lab.share import (
-    Exported,
     Manifest,
-    SendingStopped,
     Withdrawn,
-    export,
     finish_withdrawal,
     is_link,
     left_unsent,
@@ -33,6 +35,7 @@ from wowperf.lab.share import (
 from wowperf.lab.store import SCHEMA_VERSION, StoreError, connect, open_reading
 
 TOP = f"v{SCHEMA_VERSION}"
+RAW = RawStore(Path("no raw store"))
 
 
 @pytest.fixture(scope="module")
@@ -54,13 +57,13 @@ def folder(tmp_path: Path) -> Path:
 
 @pytest.fixture
 def bucket(folder: Path) -> Bucket:
-    return Bucket(LocalStore(str(folder), mkdir=True))
+    return FolderBucket(LocalStore(str(folder), mkdir=True))
 
 
 def sent(database: Path, bucket: Bucket, *only: str, ours_only: bool = False) -> Exported:
     con = open_reading(database)
     try:
-        return export(con, bucket, sending(database), only=only, ours_only=ours_only)[0]
+        return export(con, bucket, sending(database), RAW, only=only, ours_only=ours_only)[0]
     finally:
         con.close()
 
@@ -78,6 +81,13 @@ def files(folder: Path) -> dict[str, int]:
     }
 
 
+def aged(folder: Path, name: str, days: float) -> None:
+    """Make a file of the bucket this much older than it is."""
+    path = folder / name
+    then = path.stat().st_mtime - days * 86_400
+    os.utime(path, (then, then))
+
+
 def reports(folder: Path) -> set[str]:
     """The report each file belongs to, as its side and its code."""
     return {
@@ -97,7 +107,7 @@ def test_an_export_sends_every_report_on_its_side_and_the_boards(
 ) -> None:
     exported = sent(database, bucket)
 
-    assert (exported.ours, exported.others, exported.withdrawn) == (1, 2, 0)
+    assert (exported.ours, exported.others) == (1, 2)
     assert exported.size == sum(
         path.stat().st_size for path in folder.rglob("*.parquet")
     )
@@ -133,7 +143,7 @@ def test_an_export_run_twice_writes_nothing_the_second_time(
 
     again = sent(database, bucket)
 
-    assert again == Exported(0, 0, 0, 0)
+    assert again == Exported(0, 0, 0)
     assert files(folder) == before
 
 
@@ -210,16 +220,15 @@ def test_ours_only_sends_no_file_of_another_guild(
     assert not any(code in (folder / TOP / "manifest.json").read_text() for code in (BOTH, ONE))
 
 
-def test_ours_only_takes_back_what_an_earlier_export_sent_of_them(
+def test_ours_only_leaves_what_the_bucket_holds_of_other_guilds(
     database: Path, bucket: Bucket, folder: Path
 ) -> None:
     sent(database, bucket)
+    before = files(folder)
 
-    exported = sent(database, bucket, ours_only=True)
+    assert sent(database, bucket, ours_only=True) == Exported(0, 0, 0)
 
-    assert exported == Exported(0, 0, 0, 3, board_withdrawn=True)
-    assert {name.split("/")[1] for name in files(folder)} == {"ours", "manifest.json"}
-    assert read_theirs(bucket).kills() == 0
+    assert files(folder) == before
 
 
 def test_a_report_only_the_bucket_holds_is_left_there(
@@ -239,11 +248,16 @@ def test_a_report_only_the_bucket_holds_is_left_there(
 def test_files_an_export_stopped_partway_had_sent_go_with_the_next(
     database: Path, bucket: Bucket, folder: Path
 ) -> None:
-    bucket.write(f"{TOP}/ours/{CODE}/abandoned/deaths.parquet", b"half a night")
+    young, old = (f"{TOP}/ours/{CODE}/{name}/deaths.parquet" for name in ("young", "old"))
+    for name in (young, old):
+        bucket.write(name, b"half a night")
+    aged(folder, young, 0.9)
+    aged(folder, old, 1.1)
 
     sent(database, bucket)
 
-    assert not [name for name in files(folder) if "abandoned" in name]
+    # The younger one may be somebody's, on its way.
+    assert [name in files(folder) for name in (young, old)] == [True, False]
 
 
 def test_an_export_over_a_lost_manifest_keeps_the_reports_of_ours_this_base_lacks(
@@ -254,6 +268,7 @@ def test_an_export_over_a_lost_manifest_keeps_the_reports_of_ours_this_base_lack
     names = [f"{TOP}/{where}/abc/deaths.parquet" for where in ("ours/nightZ", "others/refkillZ")]
     for name in names:
         bucket.write(name, b"another base's")
+        aged(folder, name, 2)
 
     # The second export finds the manifest the first one made, which names neither.
     for _ in range(2):
@@ -262,17 +277,35 @@ def test_an_export_over_a_lost_manifest_keeps_the_reports_of_ours_this_base_lack
         assert [name in files(folder) for name in names] == [True, False]
 
 
-def test_a_report_that_turns_out_to_be_another_guild_s_leaves_nothing_among_ours(
+def test_a_night_filed_here_as_another_guild_s_leaves_ours_in_the_bucket(
     database: Path, bucket: Bucket, folder: Path
 ) -> None:
+    """An officer who drew our own kill has it as another guild's."""
     sent(database, bucket)
+    before = files(folder)
     con = connect(database)
     con.execute("UPDATE fights SET side = 'others' WHERE report_code = ?", [CODE])
     con.close()
 
+    assert sent(database, bucket) == Exported(0, 0, 0)
+
+    assert files(folder) == before
+
+
+def test_a_night_of_ours_takes_the_place_of_the_same_one_filed_as_another_guild_s(
+    database: Path, bucket: Bucket, folder: Path
+) -> None:
+    con = connect(database)
+    con.execute("UPDATE fights SET side = 'others' WHERE report_code = ?", [CODE])
+    con.close()
     sent(database, bucket)
+    con = connect(database)
+    con.execute("UPDATE fights SET side = 'ours' WHERE report_code = ?", [CODE])
+    con.close()
+
+    assert (sent(database, bucket).ours, len(manifest_of(bucket).reports)) == (1, 3)
 
-    assert reports(folder) == {f"others/{CODE}", f"others/{BOTH}", f"others/{ONE}"}
+    assert reports(folder) == {f"ours/{CODE}", f"others/{BOTH}", f"others/{ONE}"}
 
 
 def test_an_export_stopped_between_two_reports_goes_on_from_there(
@@ -286,8 +319,8 @@ def test_an_export_stopped_between_two_reports_goes_on_from_there(
 
     con = open_reading(database)
     try:
-        with pytest.raises(Stopped, match="report 1 of 3 sent"):
-            export(con, bucket, sending(database), say=stop)
+        with pytest.raises(Stopped, match="report 1 of 3 done"):
+            export(con, bucket, sending(database), RAW, say=stop)
     finally:
         con.close()
     assert [report.report_code for report in manifest_of(bucket).reports] == [CODE]
@@ -314,7 +347,7 @@ def test_an_export_tells_of_a_report_before_any_of_its_files_goes(
 
     try:
         with pytest.raises(Stopped):
-            export(con, bucket, sending(database), before_sending=note)
+            export(con, bucket, sending(database), RAW, before_sending=note)
     finally:
         con.close()
 
@@ -337,7 +370,7 @@ def test_an_export_tells_of_a_report_s_former_rows_too_until_they_are_swept(
     told: list[Manifest] = []
     con = open_reading(database)
     try:
-        _, manifest = export(con, bucket, sending(database), before_sending=told.append)
+        _, manifest = export(con, bucket, sending(database), RAW, before_sending=told.append)
     finally:
         con.close()
 
@@ -371,12 +404,12 @@ def test_an_export_tells_of_the_boards_and_nothing_where_nothing_goes(
     told: list[Manifest] = []
     con = open_reading(database)
     try:
-        _, manifest = export(con, bucket, sending(database), before_sending=told.append)
+        _, manifest = export(con, bucket, sending(database), RAW, before_sending=told.append)
         assert len(told) == 4
         assert told[-1].board == manifest.board is not None
         assert told[-1].reports == manifest.reports
 
-        export(con, bucket, sending(database), before_sending=told.append)
+        export(con, bucket, sending(database), RAW, before_sending=told.append)
         assert len(told) == 4
     finally:
         con.close()
@@ -480,7 +513,7 @@ def test_files_no_manifest_ever_named_go_with_a_withdrawal(bucket: Bucket, folde
 
     assert withdraw(bucket).kills == 0
 
-    assert files(folder) == {}
+    assert set(files(folder)) == {f"{TOP}/manifest.json"}
 
 
 def test_a_mechanic_whose_tables_another_version_made_is_left_out(
@@ -596,14 +629,11 @@ def test_ours_only_sends_our_reports_beside_an_unreadable_version(
     con = connect(database)
     con.execute("UPDATE deaths SET killer_id = 4242 WHERE report_code = ?", [CODE])
     con.close()
-    before = manifest_of(bucket).reports[0]
+    before = under(folder, OLDER)
 
-    with pytest.raises(BucketError, match=f"{OLDER}/manifest.json"):
-        sent(database, bucket, ours_only=True)
+    assert sent(database, bucket, ours_only=True).ours == 1
 
-    [ours] = manifest_of(bucket).reports
-    assert ours.report_code == CODE and ours.digest != before.digest
-    assert not of_others(folder, TOP)
+    assert under(folder, OLDER) == before
 
 
 def test_ours_only_sends_nothing_over_an_unreadable_current_version(
@@ -614,7 +644,7 @@ def test_ours_only_sends_nothing_over_an_unreadable_current_version(
     (folder / TOP / "manifest.json").write_bytes(UNREADABLE)
     before = under(folder, TOP)
 
-    with pytest.raises(BucketError, match=f"v1/manifest.json.*{TOP}/manifest.json"):
+    with pytest.raises(BucketError, match=f"{TOP}/manifest.json"):
         sent(database, bucket, ours_only=True)
 
     assert under(folder, TOP) == before
@@ -623,11 +653,11 @@ def test_ours_only_sends_nothing_over_an_unreadable_current_version(
 def test_a_bucket_that_does_not_answer_stops_a_withdrawal_at_once(
     database: Path, bucket: Bucket, folder: Path
 ) -> None:
-    class Silent(Bucket):
-        def read(self, name: str) -> bytes | None:
+    class Silent(FolderBucket):
+        def read_tagged(self, name: str) -> tuple[bytes, str] | None:
             if name.startswith(f"{OLDER}/"):
                 raise BucketUnreachable("The bucket did not answer")
-            return super().read(name)
+            return super().read_tagged(name)
 
     sent(database, bucket)
     copied_to(folder, OLDER)
@@ -748,19 +778,6 @@ def test_a_version_s_folder_written_otherwise_is_named_and_left(
     assert not of_others(folder, TOP)
 
 
-def test_ours_only_sends_our_reports_beside_a_folder_written_otherwise(
-    database: Path, bucket: Bucket, folder: Path
-) -> None:
-    sent(database, bucket)
-    copied_to(folder, f"v0{SCHEMA_VERSION}")
-    (folder / TOP / "manifest.json").unlink()
-
-    with pytest.raises(BucketError, match=f"v0{SCHEMA_VERSION}/"):
-        sent(database, bucket, ours_only=True)
-
-    assert [report.report_code for report in manifest_of(bucket).reports] == [CODE]
-
-
 def test_a_kill_held_at_two_versions_counts_once_at_its_larger_count(
     database: Path, bucket: Bucket, folder: Path
 ) -> None:
@@ -821,34 +838,7 @@ def test_a_version_that_lost_its_manifest_keeps_our_files(
 
     act(bucket)
 
-    assert set(files(folder)) == ours
-
-
-@pytest.mark.parametrize("stopped", ["read", "remove"])
-def test_an_ours_only_the_bucket_stops_beside_its_sending_tells_the_kills_are_out(
-    database: Path, bucket: Bucket, folder: Path, stopped: str
-) -> None:
-    """At the manifest read again once the kills are out, and at the sweep that ends it."""
-    sent(database, bucket)
-
-    class StoppedOnceOut(Bucket):
-        def _met(self, call: str) -> None:
-            if call == stopped and not of_others(folder, TOP):
-                raise BucketUnreachable("The bucket did not answer")
-
-        def read(self, name: str) -> bytes | None:
-            self._met("read")
-            return super().read(name)
-
-        def remove(self, names: Sequence[str]) -> None:
-            self._met("remove")
-            super().remove(names)
-
-    with pytest.raises(SendingStopped, match="did not answer") as raised:
-        sent(database, StoppedOnceOut(LocalStore(str(folder))), ours_only=True)
-
-    assert raised.value.what == "the export of our reports did not end"
-    assert raised.value.left is None
+    assert set(files(folder)) == {*ours, f"{TOP}/manifest.json"}
 
 
 def test_ours_only_refuses_a_named_report_of_another_guild_without_repeating_it(
@@ -889,7 +879,7 @@ def test_what_an_export_writes_before_it_goes_is_in_its_own_folder(
     """An export that is killed leaves there what it was sending, and nowhere else."""
     beside: list[Path] = []
 
-    class Watched(Bucket):
+    class Watched(FolderBucket):
         def send(self, files: Mapping[str, Path]) -> None:
             beside.extend(files.values())
             assert left_unsent(sending(database))
@@ -909,7 +899,7 @@ def test_an_export_starts_by_emptying_its_folder_even_with_nothing_to_send(
     left.parent.mkdir(parents=True)
     left.write_bytes(b"a kill")
 
-    assert sent(database, bucket) == Exported(0, 0, 0, 0)
+    assert sent(database, bucket) == Exported(0, 0, 0)
 
     assert not left.exists()
 
@@ -940,7 +930,7 @@ def test_a_board_whose_rows_changed_is_sent_again(
     former = manifest_of(bucket).board
     assert former is not None
     con = connect(database)
-    con.execute("UPDATE partitions SET name = 'renamed'")
+    con.execute("UPDATE guild_first_kills SET kill_start_ms = kill_start_ms - 1")
     con.close()
 
     exported = sent(database, bucket)
@@ -956,7 +946,7 @@ class Stopped(Exception):
     """A run cut at one of its calls to the bucket."""
 
 
-class Stopping(Bucket):
+class Stopping(FolderBucket):
     """Counts the calls, and stops at the n-th: before it, or halfway through what takes files."""
 
     def __init__(self, folder: Path, stop_at: int = 0) -> None:
@@ -977,9 +967,21 @@ class Stopping(Bucket):
         self._called()
         return super().read(name)
 
-    def write(self, name: str, content: bytes) -> None:
+    def read_tagged(self, name: str) -> tuple[bytes, str] | None:
+        self._called()
+        return super().read_tagged(name)
+
+    def write_over(self, name: str, content: bytes, tag: str | None) -> bool:
         self._called(call="write")
-        super().write(name, content)
+        return super().write_over(name, content, tag)
+
+    def fetch(self, files: Mapping[str, Path]) -> None:
+        self._called()
+        super().fetch(files)
+
+    def dates(self, folder: str) -> dict[str, datetime]:
+        self._called()
+        return super().dates(folder)
 
     def send(self, files: Mapping[str, Path]) -> None:
         some = dict(list(files.items())[: len(files) // 2])
@@ -1010,15 +1012,17 @@ def every_named_file_is_there(folder: Path) -> None:
                 assert (path.parent / where / f"{table}.parquet").is_file(), (where, table)
 
 
-def state(folder: Path) -> tuple[set[str], object]:
-    """The files and what the manifests name, their dates aside."""
+def state(folder: Path) -> tuple[set[tuple[str, str]], object]:
+    """The files, each by its report and its table, and what the manifests name, their dates and
+    the folders' random parts aside."""
     manifests = {}
     for path in folder.glob("v*/manifest.json"):
         manifest = Manifest.model_validate_json(path.read_bytes())
         manifests[path.parent.name] = (
-            {(report.report_code, report.folder) for report in manifest.reports}, manifest.board,
+            {(report.report_code, report.digest) for report in manifest.reports},
+            manifest.board and manifest.board.digest,
         )
-    return set(files(folder)), manifests
+    return {(name.rpartition("/")[0][:-8], Path(name).name) for name in files(folder)}, manifests
 
 
 @pytest.mark.parametrize("run", ["first", "changed", "ours_only", "withdraw"])
@@ -1035,7 +1039,7 @@ def test_a_run_stopped_at_any_call_names_no_missing_file_and_the_next_one_finish
         sent(database, Stopping(start))
         con = connect(database)
         con.execute("UPDATE deaths SET killer_id = 4242 WHERE report_code IN (?, ?)", [CODE, ONE])
-        con.execute("UPDATE partitions SET name = 'renamed'")
+        con.execute("UPDATE guild_first_kills SET kill_start_ms = kill_start_ms - 1")
         con.close()
     con = open_reading(database)
 
@@ -1043,7 +1047,7 @@ def test_a_run_stopped_at_any_call_names_no_missing_file_and_the_next_one_finish
         if run == "withdraw":
             withdraw(bucket)
         else:
-            export(con, bucket, sending(database), ours_only=run == "ours_only")
+            export(con, bucket, sending(database), RAW, ours_only=run == "ours_only")
 
     try:
         shutil.copytree(start, wanted)
@@ -1056,6 +1060,10 @@ def test_a_run_stopped_at_any_call_names_no_missing_file_and_the_next_one_finish
                 break
             except Stopped:
                 every_named_file_is_there(cut)
+            # A day later, what it had sent is nobody's.
+            for name in files(cut):
+                if "manifest" not in name:
+                    aged(cut, name, 2)
             act(Stopping(cut))
             assert state(cut) == state(wanted), stop_at
     finally:
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n auto --dist worksteal tests/lab/test_export.py tests/lab/test_share.py tests/lab/test_records.py tests/lab/test_mirror.py tests/lab/test_bases.py tests/lab/test_page_bases.py tests/lab/test_lab_cli.py tests/test_boundaries.py`
Expected: `1 failed, 24 passed, 6 errors`: no module `wowperf.lab.export`, and `Records.replace()` takes one argument too few.

- [ ] **Step 3: Write the code**

````diff
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -162,6 +162,7 @@ from wowperf.lab.comparable import DEFAULT_COUNT
 from wowperf.lab.compress import FilesDiffer, PlainFile, compress, plain_files
 from wowperf.lab.database import Connection
 from wowperf.lab.enemies import fetch_enemies, read_asked
+from wowperf.lab.export import Exported, export
 from wowperf.lab.follow import LOOK, follow_report
 from wowperf.lab.judge import load_catalogue
 from wowperf.lab.level import asked_difficulty
@@ -215,12 +216,10 @@ from wowperf.lab.reports import (
 )
 from wowperf.lab.share import (
     Manifest,
-    SendingStopped,
     Theirs,
     UnreadableManifest,
     Withdrawn,
     clear_sending,
-    export,
     finish_withdrawal,
     left_unsent,
     read_theirs,
@@ -4458,8 +4457,8 @@ def lab_export(
         [], "--report", help="Report URL or code to send alone; repeatable"
     ),
     ours_only: bool = typer.Option(
-        False, "--ours-only", help="Send nothing of other guilds, and take back what the bucket "
-        "holds of them"
+        False, "--ours-only", help="Send our own reports alone; what the bucket holds of other "
+        "guilds stays"
     ),
     data_dir: Path = typer.Option(
         DEFAULT_LAB_DIR, help="Where the raw store and the database live"
@@ -4467,7 +4466,9 @@ def lab_export(
 ) -> None:
     """Send the lab's base to the private bucket, for the raid's officers to read with
     `lab query` and the lab's pages: each report whose rows the bucket lacks or holds otherwise,
-    the kills of other guilds included, unless --ours-only is given.
+    the kills of other guilds included, unless --ours-only is given. Several people may send, at
+    the same time too: a report never loses what the bucket holds of it, and a kill that was
+    purged goes again only once it has been fetched again.
 
     Run it once the raid is over: it holds the base open until it ends, and a load or a page
     started meanwhile waits a minute at most, then fails; `lab follow` says so and tries again.
@@ -4478,11 +4479,6 @@ def lab_export(
         sys.stdout.reconfigure(encoding="utf-8")
 
     records = Records(data_dir)
-    said: set[str] = set()
-
-    def take_back(left: Manifest) -> None:
-        _record_taken_back(records.take_back, left, said)
-
     try:
         codes = _reports_named(report)
         bucket = shared_bucket()
@@ -4491,44 +4487,26 @@ def lab_export(
         records.check(SCHEMA_VERSION)
         with closing(open_reading(data_dir / LAB_DATABASE)) as con:
             exported, manifest = export(
-                con, bucket, data_dir / LAB_SENDING, only=codes, ours_only=ours_only,
+                con, bucket, data_dir / LAB_SENDING, RawStore(data_dir / LAB_RAW_SUBDIR),
+                only=codes, ours_only=ours_only,
                 say=lambda line: typer.echo(line, err=True), before_sending=records.widen,
-                taken_back=take_back,
             )
     except (ValueError, OSError, StoreError) as error:
-        if isinstance(error, UnreadableManifest) and SCHEMA_VERSION not in error.versions:
-            typer.echo(
-                "The rest is done: what was to be sent has been, and the kills of other guilds "
-                f"are out of {EVERY_READABLE_VERSION}.",
-                err=True,
-            )
-        if isinstance(error, SendingStopped):
-            typer.echo(
-                "The kills of other guilds are out of "
-                f"{'the bucket' if error.left is None else EVERY_READABLE_VERSION}, but "
-                f"{error.what}. Run the same command again once that is put right.",
-                err=True,
-            )
-            if error.left is not None:
-                typer.echo(str(error.left), err=True)
-        if str(error) not in said:
-            typer.echo(str(error), err=True)
+        typer.echo(str(error), err=True)
         raise typer.Exit(1) from error
 
     typer.echo(
         f"{exported.ours} of our reports and {exported.others} of other guilds sent, "
         f"{exported.size / 1e6:.1f} MB"
     )
-    if exported.withdrawn:
-        typer.echo(
-            f"{exported.withdrawn} kill{'' if exported.withdrawn == 1 else 's'} of other guilds "
-            "taken back from the bucket"
-        )
     if exported.board_sent:
         typer.echo("the kill boards' tables sent")
-    if exported.board_withdrawn:
-        typer.echo("the kill boards' tables taken back from the bucket")
-    if (kept := _record_taken_back(records.replace, manifest, said)) is not None:
+    _echo_not_sent(exported)
+
+    def bring_down(left: Manifest) -> None:
+        records.replace(left, exported.lying)
+
+    if (kept := _record_taken_back(bring_down, manifest, set())) is not None:
         remedy = (
             ". Once it can be written, the next `wowperf lab export` puts it right"
             if isinstance(kept, UnwritableRecord) else ""
@@ -4547,6 +4525,28 @@ def lab_export(
     typer.echo(f"the bucket holds schema version {held or 'none'}")
 
 
+def _echo_not_sent(exported: Exported) -> None:
+    """Say what an export left alone, and what to do about it."""
+    if exported.fuller:
+        typer.echo(
+            f"{exported.fuller} report{'' if exported.fuller == 1 else 's'} left as the bucket "
+            "holds them: it has all that is here and more"
+        )
+    for code in exported.split:
+        typer.echo(
+            f"Report {code} was not sent: the bucket has something of it that is not here, and the "
+            f"other way round. Run `wowperf lab provision {code}`, then this again"
+        )
+    for each in exported.held_back:
+        them = "it" if each.kills == 1 else "them"
+        typer.echo(
+            f"{each.kills} kill{'' if each.kills == 1 else 's'} of other guilds at boss "
+            f"{each.encounter_id} not sent: purged for everyone on {each.purged_at:%Y-%m-%d}. "
+            f"`wowperf lab purge --boss {each.encounter_id} --only here` removes {them} from this "
+            "machine"
+        )
+
+
 def _record_taken_back(
     bring_down: Callable[[Manifest], None], left: Manifest, said: set[str]
 ) -> UnreadableManifest | UnwritableRecord | None:
@@ -4661,8 +4661,9 @@ def lab_purge(
     that was stopped had written before sending it goes too.
 
     Where a bucket is named, what it holds of them goes too, after the rest and for everybody who
-    reads it: the only step that is not offline. Where the bucket stops it, the same command run
-    again finishes it. --only here leaves the bucket alone, and --only bucket this machine.
+    reads it: the only step that is not offline. The bucket remembers it, and no export brings back
+    what was fetched before. Where the bucket stops it, the same command run again finishes it.
+    --only here leaves the bucket alone, and --only bucket this machine.
 
     No guild or player is named, and no report but ours.
     """
@@ -4727,7 +4728,7 @@ def lab_purge(
 
     held_here = here.held or mirror is None or bool(mirror.paths)
     if not (held_here or here.finished or stays):
-        if refused is None and not _any_left(theirs, recorded):
+        if refused is None and not _any_left(theirs, recorded) and not (yes and bucket):
             typer.echo("The lab holds nothing of other guilds.")
             return
         typer.echo(f"Nothing of other guilds{_at(boss)} is held on this machine.")
@@ -5138,6 +5139,7 @@ def _purge_bucket(
         typer.echo(f"{REMOVED_FROM_BUCKET} {place}")
     if unreadable is None and not (named or theirs.unnamed):
         typer.echo(f"The bucket holds nothing of other guilds{_at(boss)}")
+    typer.echo("What was fetched before now is not sent again, whoever exports")
 
     if unreadable is not None:
         here = "this machine's part is done, and " if emptied else ""
````

````diff
--- /dev/null
+++ b/src/wowperf/lab/export.py
@@ -0,0 +1,514 @@
+# ABOUTME: Sends the lab's base to the bucket, beside others who send theirs: what it lacks alone.
+# ABOUTME: A report never loses what the bucket holds of it, and what was purged does not come back.
+
+import hashlib
+import json
+import secrets
+import tempfile
+from collections.abc import Callable, Collection, Iterable, Mapping
+from datetime import datetime, timedelta
+from pathlib import Path
+from typing import Any, NamedTuple
+
+import duckdb
+
+from wowperf.lab import mechanics
+from wowperf.lab.bases import board_view
+from wowperf.lab.bucket import Bucket
+from wowperf.lab.copies import READ, Copy, fetched_copy, has_all, held_copy, joined, read_parts
+from wowperf.lab.database import Column, Connection, holds
+from wowperf.lab.mechanics.base import Mechanic
+from wowperf.lab.mirror import rows_in_files
+from wowperf.lab.raw_store import RawStore, Side
+from wowperf.lab.share import (
+    MANIFEST,
+    Manifest,
+    Shared,
+    SharedBoard,
+    change_manifest,
+    clear_sending,
+    dated,
+    read_manifest,
+    unnamed,
+    version_folder,
+)
+from wowperf.lab.store import BOARD_TABLES, SCHEMA_VERSION, StoreError, declared_tables
+
+STALE = timedelta(days=1)
+"""How much older than the manifest a file it does not name must be before an export removes it:
+a younger one may be somebody's, on its way."""
+
+
+class HeldBack(NamedTuple):
+    """The kills of one boss an export did not send, since they were fetched before a purge."""
+
+    encounter_id: int
+    kills: int
+    purged_at: datetime
+
+
+class Exported(NamedTuple):
+    """What one export did. `ours` and `others` count the reports sent of each side, `size` the
+    bytes of the files sent, and `board_sent` says whether the kill boards' tables were.
+
+    `fuller` counts the reports left alone because the bucket holds all this base has of them and
+    more, or was read by a later wowperf, and `split` names those of ours left alone because each
+    side has something the other lacks. `held_back` is what a purge keeps out, and `lying` the
+    folders no manifest names that are still in the bucket: too young to be removed, or ours."""
+
+    ours: int
+    others: int
+    size: int
+    board_sent: bool = False
+    fuller: int = 0
+    split: tuple[str, ...] = ()
+    held_back: tuple[HeldBack, ...] = ()
+    lying: tuple[str, ...] = ()
+
+
+def _digest(content: object) -> str:
+    return hashlib.sha256(json.dumps(content, sort_keys=True).encode("utf-8")).hexdigest()[:20]
+
+
+def _own_folder(under: str, digest: str) -> str:
+    """A folder no other sending has, the same rows sent by somebody else included."""
+    return f"{under}/{digest}{secrets.token_hex(4)}"
+
+
+def _names(columns: Iterable[Column]) -> str:
+    return ", ".join(name for name, _ in columns)
+
+
+def _sent_mechanics(con: Connection) -> tuple[Mechanic[Any, Any], ...]:
+    """The mechanics whose tables the base holds as this code declares them. Those another version
+    made wait for a load, as `connect` leaves them, and are not sent."""
+    return tuple(each for each in mechanics.MECHANICS if holds(con, each.tables))
+
+
+def _report_tables(sent: Collection[Mechanic[Any, Any]]) -> dict[str, tuple[Column, ...]]:
+    """The tables an export sends one report at a time, with their columns."""
+    left_out = {
+        table for each in mechanics.MECHANICS if each not in sent for table in each.tables
+    }
+    return {
+        table: columns for table, columns in declared_tables().items()
+        if table not in BOARD_TABLES and table not in left_out
+    }
+
+
+def _check_tables(con: Connection) -> None:
+    """Refuse a base that lacks a table this code declares. A mechanic's tables are not asked for:
+    a mechanic without them is left out, as one with another version's."""
+    present = {
+        name for (name,) in con.execute(
+            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
+        ).fetchall()
+    }
+    of_mechanics = {table for each in mechanics.MECHANICS for table in each.tables}
+    if lacking := sorted(set(declared_tables()) - of_mechanics - present):
+        raise StoreError(
+            f"The lab's database lacks {', '.join(lacking)}, which this version of wowperf "
+            "declares: `wowperf lab load --all` adds what is missing and fills it, offline"
+        )
+
+
+Weights = dict[str, tuple[int, int]]
+"""Each table with a row: how many, and the sum of their hashes, which their order does not
+move."""
+
+
+def _weighed(con: Connection, rows: Mapping[str, str]) -> Weights:
+    found = {}
+    for table, query in rows.items():
+        count, total = con.execute(
+            f"SELECT count(*), sum(hash({_names(declared_tables()[table])})::HUGEINT) "
+            f"FROM ({query})"
+        ).fetchall()[0]
+        if count:
+            found[table] = (count, int(total))
+    return found
+
+
+def _shared(
+    report_code: str, side: Side, pulls: int, encounters: Iterable[int], weights: Weights,
+    sent: Iterable[Mechanic[Any, Any]],
+) -> Shared:
+    """A report as the manifest would name it. Its folder is given as it is sent."""
+    made_by = {each.name: each.version for each in sent if set(each.tables) & set(weights)}
+    digest = _digest([weights, made_by])
+    return Shared(
+        report_code=report_code, side=side, digest=digest, folder=f"{side}/{report_code}/{digest}",
+        pulls=pulls, encounters=tuple(encounters), mechanics=made_by,
+        tables=tuple(sorted(weights)),
+    )
+
+
+def held_reports(con: Connection) -> tuple[Shared, ...]:
+    """Every report the base holds a pull of, ours first, as an export would send it whole. A
+    report with a pull of ours is ours whole: it is our own log."""
+    sent = _sent_mechanics(con)
+    weights: dict[str, Weights] = {}
+    for table, columns in _report_tables(sent).items():
+        for code, rows, total in con.execute(
+            f"SELECT report_code, count(*), sum(hash({_names(columns)})::HUGEINT) "
+            f"FROM {table} GROUP BY report_code"
+        ).fetchall():
+            weights.setdefault(code, {})[table] = (rows, int(total))
+    return tuple(
+        _shared(code, "ours" if ours else "others", pulls, encounters, weights[code], sent)
+        for code, ours, pulls, encounters in con.execute(
+            "SELECT report_code, bool_or(side = 'ours'), count(*), "
+            "list_sort(list_distinct(list(encounter_id))) FROM fights GROUP BY report_code "
+            "ORDER BY 2 DESC, 1"
+        ).fetchall()
+    )
+
+
+class _Offer(NamedTuple):
+    """What is to be sent in a report's place, or in the boards', and the rows of each table."""
+
+    named: Shared | SharedBoard
+    rows: Mapping[str, str]
+
+
+class _Sending:
+    """One export: what it reads, what it has sent, and what it found it should not send."""
+
+    def __init__(
+        self, con: Connection, bucket: Bucket, folder: Path, raw: RawStore,
+        before_sending: Callable[[Manifest], None],
+    ) -> None:
+        self._con, self._bucket, self._folder, self._raw = con, bucket, folder, raw
+        self._before_sending = before_sending
+        self._mechanics = _sent_mechanics(con)
+        self._tables = _report_tables(self._mechanics)
+        self._top = version_folder(SCHEMA_VERSION)
+        self.size = 0
+        self.fuller: set[str] = set()
+        self.split: set[str] = set()
+        self.held_back: dict[tuple[str, int], tuple[int, datetime]] = {}
+        # The folders this export sent or took the name of, which are its own to remove.
+        self._own: set[str] = set()
+
+    def report(self, report: Shared) -> bool:
+        """Send one report where the bucket lacks something of it, and say whether it was."""
+
+        def offer(manifest: Manifest) -> _Offer | None:
+            self.fuller.discard(report.report_code)
+            self.split.discard(report.report_code)
+            there = manifest.report(report.report_code)
+            if there is not None and there.digest == report.digest:
+                return None
+            return self._offer(report, there, manifest)
+
+        return self._settle(
+            offer, lambda manifest: manifest.report(report.report_code),
+            f"{report.side}/{report.report_code}",
+        )
+
+    def board(self, board: SharedBoard) -> bool:
+        """Send the kill boards' tables where the bucket lacks something of them."""
+
+        def offer(manifest: Manifest) -> _Offer | None:
+            if manifest.board is not None and manifest.board.digest == board.digest:
+                return None
+            return self._board_offer(manifest)
+
+        return self._settle(offer, lambda manifest: manifest.board, "board")
+
+    def _settle(
+        self, offer: Callable[[Manifest], _Offer | None],
+        held: Callable[[Manifest], Shared | SharedBoard | None], under: str,
+    ) -> bool:
+        """Decide, send and name, until the bucket takes the manifest. What was sent is named
+        again only where what the bucket holds in its place has not changed, nor what was purged,
+        nor `cleared`: files sent before that may be gone, so they are sent again under another
+        name."""
+        sent: Shared | SharedBoard | None = None
+        decided: object = None
+
+        def change(manifest: Manifest) -> Manifest | None:
+            nonlocal sent, decided
+            there = held(manifest)
+            now = (there, manifest.withdrawn, manifest.cleared)
+            if sent is None or decided != now:
+                sent, decided = None, now
+                wanted = offer(manifest)
+                if wanted is None:
+                    return None
+                sent = wanted.named.model_copy(
+                    update={"folder": _own_folder(under, wanted.named.digest)}
+                )
+                self._send(manifest, sent, wanted.rows)
+            return _naming(manifest, sent)
+
+        written = change_manifest(self._bucket, SCHEMA_VERSION, change)
+        # Read from what `change` last set: mypy narrows it to its first value.
+        last: Any = sent
+        if last is None or last != held(written):
+            return False
+        former: Any = decided
+        if former[0] is not None:
+            self._own.add(former[0].folder)
+        return True
+
+    def _send(
+        self, manifest: Manifest, named: Shared | SharedBoard, rows: Mapping[str, str]
+    ) -> None:
+        """Write the files and send them, once `before_sending` has been told."""
+        beside = manifest.model_copy(
+            update={"reports": (*manifest.reports, named)} if isinstance(named, Shared)
+            else {"board": named}
+        )
+        self._before_sending(dated(beside))
+        self._own.add(named.folder)
+        self._folder.mkdir(parents=True, exist_ok=True)
+        with tempfile.TemporaryDirectory(dir=self._folder) as directory:
+            files = {}
+            for table in named.tables:
+                order = [
+                    name for name, _ in declared_tables()[table] if name in ("fight_id", "seq")
+                ]
+                path = Path(directory) / f"{table}.parquet"
+                target = path.as_posix().replace("'", "''")
+                self._con.execute(
+                    f"COPY (SELECT * FROM ({rows[table]})"
+                    f"{' ORDER BY ' + ', '.join(order) if order else ''}) "
+                    f"TO '{target}' (FORMAT parquet, COMPRESSION zstd)"
+                )
+                files[f"{self._top}/{named.folder}/{path.name}"] = path
+            size = sum(path.stat().st_size for path in files.values())
+            self._bucket.send(files)
+        self.size += size
+
+    def _fetch(self, root: Path, folder: str, tables: Iterable[str]) -> None:
+        (root / folder).mkdir(parents=True, exist_ok=True)
+        self._bucket.fetch({
+            f"{self._top}/{folder}/{table}.parquet": root / folder / f"{table}.parquet"
+            for table in tables
+        })
+
+    def _fetched(self, report: Shared, tables: Iterable[str]) -> Copy:
+        """The bucket's copy of a report, over the tables named that it has a file for. Its files
+        stay in the export's folder until it ends."""
+        wanted = [table for table in tables if table in report.tables]
+        root = self._folder / "there"
+        self._fetch(root, report.folder, wanted)
+        return fetched_copy(root, report, wanted)
+
+    def _offer(
+        self, report: Shared, there: Shared | None, manifest: Manifest
+    ) -> _Offer | None:
+        """What to send of a report whose rows are not the bucket's, None where nothing is."""
+        code = report.report_code
+        if there is not None and there.side == "ours" and report.side == "others":
+            return None
+        out = self._purged(report, manifest)
+        if len(out) == report.pulls:
+            return None
+        here = held_copy(code, self._tables, {each.name for each in self._mechanics}, out)
+        if there is None or there.side != report.side:
+            return _Offer(self._described(report, here) if out else report, here.rows)
+        if report.side == "ours":
+            parts_here, parts_there = (
+                read_parts(self._con, copy) for copy in (here, self._fetched(there, READ))
+            )
+            if has_all(parts_here, parts_there):
+                return _Offer(report, here.rows)
+            (self.fuller if has_all(parts_there, parts_here) else self.split).add(code)
+            return None
+        known = {each.name: each.version for each in mechanics.MECHANICS}
+        if any(version > known.get(name, 0) for name, version in there.mechanics.items()):
+            self.fuller.add(code)
+            return None
+        copy = self._fetched(there, there.tables)
+        both = joined(here, copy, read_parts(self._con, here), read_parts(self._con, copy))
+        named = self._described(report, both)
+        return None if named.digest == there.digest else _Offer(named, both.rows)
+
+    def _described(self, report: Shared, copy: Copy) -> Shared:
+        pulls, encounters = self._con.execute(
+            "SELECT count(*), list_sort(list_distinct(list(encounter_id))) "
+            f"FROM ({copy.rows['fights']})"
+        ).fetchall()[0]
+        return _shared(
+            report.report_code, report.side, pulls, encounters,
+            _weighed(self._con, copy.rows), self._mechanics,
+        )
+
+    def _purged(self, report: Shared, manifest: Manifest) -> set[int]:
+        """The pulls of another guild's report that a purge keeps out: those of a boss that was
+        purged, fetched before that or on no known day."""
+        out: set[int] = set()
+        if report.side == "ours":
+            return out
+        for boss in report.encounters:
+            self.held_back.pop((report.report_code, boss), None)
+            moment = manifest.purged_at(boss)
+            if moment is None:
+                continue
+            kills = {
+                fight_id for (fight_id,) in self._con.execute(
+                    "SELECT fight_id FROM fights WHERE report_code = ? AND encounter_id = ?",
+                    [report.report_code, boss],
+                ).fetchall()
+                if not self._raw.fetched_since(report.report_code, fight_id, moment)
+            }
+            if kills:
+                self.held_back[(report.report_code, boss)] = (len(kills), moment)
+            out |= kills
+        return out
+
+    def _board_offer(self, manifest: Manifest) -> _Offer | None:
+        """The kill boards' tables, the bucket's and the local ones as one, without what a purge
+        keeps out."""
+        out = [
+            boss for (boss,) in self._con.execute(" UNION ".join(
+                f"SELECT encounter_id FROM {table}" for table in BOARD_TABLES
+            )).fetchall()
+            if (moment := manifest.purged_at(boss)) is not None
+            and not self._raw.drawn_since(boss, moment)
+        ]
+        there = manifest.board
+        root = self._folder / "there"
+        if there is not None:
+            self._fetch(root, there.folder, there.tables)
+        rows = {}
+        for table in BOARD_TABLES:
+            columns = declared_tables()[table]
+            kept = f" WHERE encounter_id NOT IN ({', '.join(map(str, out))})" if out else ""
+            both = f"SELECT {_names(columns)}, 1 AS priority FROM {table}{kept}"
+            if there is not None and table in there.tables:
+                file = (root / there.folder / f"{table}.parquet").as_posix()
+                both += f" UNION ALL SELECT *, 0 FROM ({rows_in_files(columns, [file])})"
+            rows[table] = f"SELECT {_names(columns)} FROM ({board_view(table, both)})"
+        named = _described_board(_weighed(self._con, rows))
+        if named is None or (there is not None and named.digest == there.digest):
+            return None
+        return _Offer(named, rows)
+
+    def sweep(self) -> tuple[Manifest, tuple[str, ...]]:
+        """Remove the files no manifest names that are this export's own, sent and not named or
+        named before it took their place, and those a day older than the manifest. The reports
+        filed as ours it names nowhere stay: a manifest that was lost may have named them. Gives
+        the manifest back, and the folders it does not name that stay."""
+        dates = self._bucket.dates(self._top)
+        manifest = read_manifest(self._bucket, SCHEMA_VERSION) or Manifest(
+            schema_version=SCHEMA_VERSION, written_at=""
+        )
+        written = dates.get(f"{self._top}/{MANIFEST}")
+        ours = f"{self._top}/ours/"
+        known = tuple(f"{ours}{report.report_code}/" for report in manifest.reports)
+        own = {f"{self._top}/{folder}" for folder in self._own}
+        lying = unnamed(dates, manifest)
+        going = [
+            name for name in lying
+            if name.rpartition("/")[0] in own or (
+                written is not None and written - dates[name] > STALE
+                and (not name.startswith(ours) or name.startswith(known))
+            )
+        ]
+        self._bucket.remove(going)
+        stay = {name.rpartition("/")[0] for name in set(lying) - set(going)}
+        return manifest, tuple(sorted(folder.removeprefix(f"{self._top}/") for folder in stay))
+
+
+def _naming(manifest: Manifest, named: Shared | SharedBoard) -> Manifest:
+    """The manifest with this report in the place of its former self, or these boards."""
+    if isinstance(named, SharedBoard):
+        return manifest.model_copy(update={"board": named})
+    kept = [each for each in manifest.reports if each.report_code != named.report_code]
+    return manifest.model_copy(update={"reports": (*kept, named)})
+
+
+def _described_board(weights: Weights) -> SharedBoard | None:
+    if not weights:
+        return None
+    digest = _digest(weights)
+    return SharedBoard(digest=digest, folder=f"board/{digest}", tables=tuple(sorted(weights)))
+
+
+def held_board(con: Connection) -> SharedBoard | None:
+    """The kill boards' tables as the base holds them, None where they are empty."""
+    return _described_board(_weighed(con, {
+        table: f"SELECT {_names(declared_tables()[table])} FROM {table}" for table in BOARD_TABLES
+    }))
+
+
+def _held_back(found: Mapping[tuple[str, int], tuple[int, datetime]]) -> tuple[HeldBack, ...]:
+    bosses: dict[int, HeldBack] = {}
+    for (_, boss), (kills, moment) in sorted(found.items()):
+        former = bosses.get(boss, HeldBack(boss, 0, moment))
+        bosses[boss] = HeldBack(boss, former.kills + kills, max(former.purged_at, moment))
+    return tuple(bosses.values())
+
+
+def export(
+    con: Connection,
+    bucket: Bucket,
+    sending: Path,
+    raw: RawStore,
+    *,
+    only: Collection[str] = (),
+    ours_only: bool = False,
+    say: Callable[[str], None] = lambda _: None,
+    before_sending: Callable[[Manifest], None] = lambda _: None,
+) -> tuple[Exported, Manifest]:
+    """Send what the base holds and the bucket does not, while others may be sending too.
+
+    The files are written in `sending`, a folder of the export's own, before they go: it is emptied
+    first, since an export that was killed leaves there what it was sending. `raw` is the raw
+    store, which says when each kill and each draw was fetched.
+
+    `only` keeps to the reports it names, and `ours_only` to our own. The manifest is written after
+    each report's files, so that a reader never sees a night half sent, and an export stopped
+    partway goes on from there. A report the base does not hold is left in the bucket: another
+    officer may have sent it. A night of ours takes the bucket's place only where nothing of it is
+    lost, and the two copies of another guild's report are sent as one.
+
+    `before_sending` is given, before the files of a report or of the boards go, all that the
+    bucket's manifest names with them: a report's former rows stay beside the ones about to go,
+    since they are in the bucket until the sweep at the end.
+    """
+    clear_sending(sending)
+    try:
+        _check_tables(con)
+        held = held_reports(con)
+        board = None if ours_only or only else held_board(con)
+    except duckdb.Error as error:
+        raise StoreError(f"The lab's database could not be read: {error}") from error
+    # Neither refusal repeats a code: it may be that of another guild's report.
+    if unknown := len(set(only) - {report.report_code for report in held}):
+        raise StoreError(
+            f"{unknown} of the reports named {'is' if unknown == 1 else 'are'} not in the lab's "
+            "database: nothing was sent"
+        )
+    if ours_only and any(r.side == "others" and r.report_code in only for r in held):
+        raise StoreError(
+            "--ours-only sends nothing of other guilds, and a report named is another guild's: "
+            "nothing was sent"
+        )
+    manifest = read_manifest(bucket, SCHEMA_VERSION)
+    there = {} if manifest is None else {each.report_code: each.digest for each in manifest.reports}
+    going = [
+        report for report in held
+        if (not only or report.report_code in only)
+        and not (ours_only and report.side == "others")
+        and there.get(report.report_code) != report.digest
+    ]
+    run = _Sending(con, bucket, sending, raw, before_sending)
+    sent: dict[Side, int] = {"ours": 0, "others": 0}
+    try:
+        for number, report in enumerate(going, start=1):
+            sent[report.side] += run.report(report)
+            say(f"report {number} of {len(going)} done")
+        board_sent = board is not None and run.board(board)
+    except duckdb.Error as error:
+        raise StoreError(f"Writing the export's files failed: {error}") from error
+    finally:
+        clear_sending(sending)
+    left, lying = run.sweep()
+    return Exported(
+        sent["ours"], sent["others"], run.size, board_sent, len(run.fuller),
+        tuple(sorted(run.split)), _held_back(run.held_back), lying,
+    ), left
````

````diff
--- a/src/wowperf/lab/records.py
+++ b/src/wowperf/lab/records.py
@@ -2,7 +2,7 @@
 # ABOUTME: A purge that cannot reach the bucket has nothing else to say what is left there.
 
 import re
-from collections.abc import Callable
+from collections.abc import Callable, Collection
 from pathlib import Path
 from typing import NamedTuple
 
@@ -114,28 +114,35 @@ class Records:
             })
         self._write(coming)
 
-    def replace(self, left: Manifest) -> None:
-        """Make its version's record say just what the bucket holds, once it has been swept of the
-        rest: what the manifest names, and each report of ours the record named that it names
-        nowhere, whose files the sweep leaves."""
-        codes = {report.report_code for report in left.reports}
-        self._bring_down(left, lambda report: report.report_code not in codes)
+    def replace(self, left: Manifest, lying: Collection[str] = ()) -> None:
+        """Make its version's record say what the bucket holds once an export has swept it: what
+        the manifest names, and what the record named whose folder is in `lying`, those the sweep
+        left though no manifest names them."""
+        self._bring_down(left, lambda report: report.folder in lying, lying)
 
     def take_back(self, left: Manifest) -> None:
         """Make its version's record say what a withdrawal left in the bucket: what the manifest
         names, and every report of ours the record named, since a withdrawal removes no file of
         ours, named or not."""
         named = {report.folder for report in left.reports}
-        self._bring_down(left, lambda report: report.folder not in named)
+        self._bring_down(
+            left, lambda report: report.side == "ours" and report.folder not in named
+        )
 
-    def _bring_down(self, left: Manifest, stays: Callable[[Shared], bool]) -> None:
-        """Write what the manifest names, and the reports of ours the record named that `stays`
-        says are there still. A record that cannot be read is not written over."""
+    def _bring_down(
+        self, left: Manifest, stays: Callable[[Shared], bool], lying: Collection[str] = ()
+    ) -> None:
+        """Write what the manifest names, and the reports the record named that `stays` says are
+        there still, the kill boards too where their folder is in `lying`. A record that cannot be
+        read is not written over."""
         former = self.read(left.schema_version)
-        still = () if former is None else tuple(
-            report for report in former.reports if report.side == "ours" and stays(report)
-        )
-        self._write(left.model_copy(update={"reports": (*left.reports, *still)}))
+        still: tuple[Shared, ...] = ()
+        board = left.board
+        if former is not None:
+            still = tuple(report for report in former.reports if stays(report))
+            if board is None and former.board is not None and former.board.folder in lying:
+                board = former.board
+        self._write(left.model_copy(update={"reports": (*left.reports, *still), "board": board}))
 
     def _write(self, manifest: Manifest) -> None:
         path = self.path(manifest.schema_version)
````

````diff
--- a/src/wowperf/lab/share.py
+++ b/src/wowperf/lab/share.py
@@ -1,31 +1,21 @@
-# ABOUTME: Shares the lab's base through the bucket: Parquet files per report, and a manifest.
-# ABOUTME: Sends what changed, takes back the kills of other guilds, removes what nothing names.
+# ABOUTME: What the bucket holds of the lab's base: a manifest per schema version, and its changes.
+# ABOUTME: Changes it one writer after the other, and takes back the kills of other guilds.
 
-import hashlib
-import json
+import random
 import re
 import shutil
-import tempfile
-from collections.abc import Callable, Collection, Iterable
+import time
+from collections.abc import Callable, Iterable
 from datetime import UTC, datetime
 from pathlib import Path
-from typing import Annotated, Any, NamedTuple
+from typing import Annotated, NamedTuple
 
-import duckdb
 from pydantic import ConfigDict, StringConstraints, ValidationError
 
 from wowperf.domain.base import Frozen
-from wowperf.lab import mechanics
-from wowperf.lab.bucket import Bucket, BucketError
-from wowperf.lab.database import Column, Connection, holds
-from wowperf.lab.mechanics.base import Mechanic
+from wowperf.lab.bucket import Bucket, BucketError, FileGone
 from wowperf.lab.raw_store import Side
-from wowperf.lab.store import (
-    BOARD_TABLES,
-    SCHEMA_VERSION,
-    StoreError,
-    declared_tables,
-)
+from wowperf.lab.store import SCHEMA_VERSION, StoreError
 
 MANIFEST = "manifest.json"
 Folder = Annotated[str, StringConstraints(pattern=r"^(ours|others|board)(/[A-Za-z0-9]+)+$")]
@@ -33,6 +23,11 @@ Folder = Annotated[str, StringConstraints(pattern=r"^(ours|others|board)(/[A-Za-
 Table = Annotated[str, StringConstraints(pattern=r"^[a-z_]+$")]
 """A table's name, held to its shape for the same reason: it names a file."""
 
+TRIES = 30
+"""How many times a change of the manifest is decided again before it is given up."""
+WAIT = 1.0
+"""How long, in seconds, a sender whose write was refused waits at most before the next try."""
+
 
 class UnreadableManifest(BucketError):
     """A manifest this code cannot go by, so that nothing of its schema version is touched."""
@@ -42,17 +37,6 @@ class UnreadableManifest(BucketError):
         self.versions = versions
 
 
-class SendingStopped(StoreError):
-    """An export of our reports alone that stopped before its end, once the kills of other guilds
-    had been taken back: from every schema version, or from all but those `left` names. `what` says
-    what it had not done, and the message why it stopped."""
-
-    def __init__(self, message: str, what: str, left: UnreadableManifest | None) -> None:
-        super().__init__(message)
-        self.what = what
-        self.left = left
-
-
 class _Written(Frozen):
     """A part of the manifest. A field this code does not know is refused: dropped, it would
     be lost at the next write."""
@@ -61,8 +45,9 @@ class _Written(Frozen):
 
 
 class Shared(_Written):
-    """One report as the bucket holds it. `digest` tells its rows from any other's, and names its
-    folder: a report whose rows changed goes in a new one, and no file is ever changed.
+    """One report as the bucket holds it. `digest` tells its rows from any other's. Each sending of
+    it has a folder of its own, named by the digest and a random part: no file is ever changed, and
+    nobody's files are another's to remove.
     `mechanics` is the version of each mechanic with a table among those sent, which says what
     columns it has; the version that read each pull is a row of `mechanic_pulls`, as in the base.
     `tables` are the tables it has a file for, which are those it has a row in."""
@@ -85,13 +70,36 @@ class SharedBoard(_Written):
     tables: tuple[Table, ...]
 
 
+class Purged(_Written):
+    """The last purge of the kills of other guilds at one boss, or at every one where
+    `encounter_id` is None. What was fetched before it is not sent again."""
+
+    encounter_id: int | None
+    at: datetime
+
+
 class Manifest(_Written):
-    """What the bucket holds for one schema version. A file it does not name is not there."""
+    """What the bucket holds for one schema version. A file it does not name is not there.
+
+    `cleared` is when somebody was last about to remove the files of other guilds it did not name,
+    whatever their age: what was sent before that and is not named yet may be gone."""
 
     schema_version: int
     written_at: str
     reports: tuple[Shared, ...] = ()
     board: SharedBoard | None = None
+    withdrawn: tuple[Purged, ...] = ()
+    cleared: datetime | None = None
+
+    def purged_at(self, encounter_id: int) -> datetime | None:
+        """When the kills of other guilds at this boss were last purged, None where never."""
+        return max(
+            (each.at for each in self.withdrawn if each.encounter_id in (None, encounter_id)),
+            default=None,
+        )
+
+    def report(self, report_code: str) -> Shared | None:
+        return next((each for each in self.reports if each.report_code == report_code), None)
 
     def theirs(self, encounter_id: int | None = None) -> tuple[Shared, ...]:
         """The reports of other guilds that hold a kill of this boss, or of any."""
@@ -102,20 +110,6 @@ class Manifest(_Written):
         )
 
 
-class Exported(NamedTuple):
-    """What one export did. `ours` and `others` count the reports sent of each side, `size` the
-    bytes of the files sent, `withdrawn` the kills of other guilds taken back, each a pull and
-    counted once however many schema versions held it. The last two say whether the kill boards'
-    tables were sent, and whether they were taken back."""
-
-    ours: int
-    others: int
-    size: int
-    withdrawn: int
-    board_sent: bool = False
-    board_withdrawn: bool = False
-
-
 class Withdrawn(NamedTuple):
     """What a withdrawal took back: how many kills of other guilds, each a pull and counted once
     however many schema versions held it, and whether it took the kill boards' tables."""
@@ -219,13 +213,18 @@ def read_manifest(bucket: Bucket, version: int) -> Manifest | None:
     return parse_manifest(content, f"{name} in the bucket", version)
 
 
-def _each_version(bucket: Bucket, act: Callable[[int], None]) -> None:
-    """Do `act` for every schema version the bucket holds files of. One whose manifest cannot be
-    read is left as it is, and so is a folder whose number is written otherwise, as `v010/`,
-    where no file would be looked for: all of them are named once the others are done. A bucket
-    that refuses or does not answer stops it at once."""
+def _each_version(
+    bucket: Bucket, act: Callable[[int], None], also: int | None = None
+) -> None:
+    """Do `act` for every schema version the bucket holds files of, and for `also`. One whose
+    manifest cannot be read is left as it is, and so is a folder whose number is written otherwise,
+    as `v010/`, where no file would be looked for: all of them are named once the others are done.
+    A bucket that refuses or does not answer stops it at once."""
     left: list[UnreadableManifest] = []
-    for version, folder in _version_folders(bucket):
+    folders = _version_folders(bucket)
+    if also is not None and (also, version_folder(also)) not in folders:
+        folders = sorted([*folders, (also, version_folder(also))])
+    for version, folder in folders:
         if folder != version_folder(version):
             left.append(UnreadableManifest(
                 f"{folder}/ is not how wowperf names version {version}'s folder, "
@@ -260,152 +259,92 @@ def _nothing(version: int) -> Manifest:
     return Manifest(schema_version=version, written_at="")
 
 
-def _dated(manifest: Manifest) -> Manifest:
+def _first_manifest(bucket: Bucket, version: int) -> Manifest:
+    """What the first manifest of a version starts from: nothing but the purges the earlier ones
+    remember, those that can be read."""
+    purges: dict[int | None, Purged] = {}
+    for earlier in versions(bucket):
+        if earlier >= version:
+            continue
+        try:
+            manifest = read_manifest(bucket, earlier) or _nothing(earlier)
+        except UnreadableManifest:
+            continue
+        for each in manifest.withdrawn:
+            former = purges.get(each.encounter_id)
+            purges[each.encounter_id] = each if former is None else max(
+                each, former, key=lambda purge: purge.at
+            )
+    return _nothing(version).model_copy(update={"withdrawn": tuple(purges.values())})
+
+
+def dated(manifest: Manifest) -> Manifest:
     return manifest.model_copy(
         update={"written_at": datetime.now(UTC).isoformat(timespec="seconds")}
     )
 
 
-def _write_manifest(bucket: Bucket, manifest: Manifest) -> Manifest:
-    """Write the manifest, dated now. Once it is written, a reader sees what it names."""
-    dated = _dated(manifest)
-    bucket.write(
-        f"{version_folder(dated.schema_version)}/{MANIFEST}",
-        dated.model_dump_json(indent=1).encode("utf-8"),
+def change_manifest(
+    bucket: Bucket, version: int, change: Callable[[Manifest], Manifest | None]
+) -> Manifest:
+    """Change a version's manifest, and give it back as it then stands.
+
+    `change` is given the manifest just read, and gives back the one to write, or None to leave it.
+    The bucket takes the write only where nobody has written since: otherwise `change` is asked
+    again with what is there, so it decides afresh each time and may be asked several times. It is
+    asked again too where a file it read has gone because somebody has replaced it since.
+    """
+    name = f"{version_folder(version)}/{MANIFEST}"
+    for _ in range(TRIES):
+        read = bucket.read_tagged(name)
+        content, tag = (None, None) if read is None else read
+        former = (
+            _first_manifest(bucket, version) if content is None
+            else parse_manifest(content, f"{name} in the bucket", version)
+        )
+        try:
+            changed = change(former)
+        except FileGone:
+            if bucket.read_tagged(name) == read:
+                raise
+            continue
+        if changed is None:
+            return former
+        written = dated(changed)
+        going = written.model_dump_json(indent=1).encode("utf-8")
+        # A write that landed and whose answer was lost was sent again, and refused by itself.
+        if bucket.write_over(name, going, tag) or bucket.read(name) == going:
+            return written
+        time.sleep(random.uniform(0, WAIT))
+    raise BucketError(
+        f"The bucket's manifest was changed by others {TRIES} times while this was being written: "
+        "somebody else is sending. Run the same command again"
     )
-    return dated
 
 
-def _unnamed(bucket: Bucket, manifest: Manifest) -> list[str]:
-    """Every file of this version the manifest does not name: a report's former rows, what was
-    taken back, and what an export stopped partway had sent."""
+def unnamed(files: Iterable[str], manifest: Manifest) -> list[str]:
+    """Those of these files of this version the manifest does not name: a report's former rows,
+    what was taken back, what an export stopped partway had sent, and what one is sending."""
     top = version_folder(manifest.schema_version)
     named = {f"{top}/{report.folder}" for report in manifest.reports}
     if manifest.board is not None:
         named.add(f"{top}/{manifest.board.folder}")
     return [
-        name for name in bucket.names(top)
+        name for name in files
         if name != f"{top}/{MANIFEST}" and name.rpartition("/")[0] not in named
     ]
 
 
-def _sweep(bucket: Bucket, manifest: Manifest) -> None:
-    """Remove every file of this version the manifest does not name, but the reports filed as ours
-    it names nowhere: a manifest that was lost may have named them, and this base not hold them."""
-    ours = f"{version_folder(manifest.schema_version)}/ours/"
-    known = tuple(f"{ours}{report.report_code}/" for report in manifest.reports)
-    bucket.remove([
-        name for name in _unnamed(bucket, manifest)
-        if not name.startswith(ours) or name.startswith(known)
-    ])
-
-
-def _unnamed_of_theirs(bucket: Bucket, manifest: Manifest) -> list[str]:
-    """The files of other guilds, and of the kill boards, that this version's manifest does not
-    name."""
+def _unnamed_of_theirs(files: Iterable[str], manifest: Manifest) -> list[str]:
+    """Those of these files that are of other guilds, or of the kill boards, and that this
+    version's manifest does not name."""
     top = version_folder(manifest.schema_version)
     return [
-        name for name in _unnamed(bucket, manifest)
+        name for name in unnamed(files, manifest)
         if name.startswith((f"{top}/others/", f"{top}/board/"))
     ]
 
 
-def _digest(content: object) -> str:
-    return hashlib.sha256(json.dumps(content, sort_keys=True).encode("utf-8")).hexdigest()[:20]
-
-
-def _names(columns: Iterable[Column]) -> str:
-    return ", ".join(name for name, _ in columns)
-
-
-def _sent_mechanics(con: Connection) -> tuple[Mechanic[Any, Any], ...]:
-    """The mechanics whose tables the base holds as this code declares them. Those another version
-    made wait for a load, as `connect` leaves them, and are not sent."""
-    return tuple(each for each in mechanics.MECHANICS if holds(con, each.tables))
-
-
-def _report_tables(con: Connection) -> dict[str, tuple[Column, ...]]:
-    """The tables an export sends one report at a time, with their columns."""
-    sent = _sent_mechanics(con)
-    left_out = {
-        table for each in mechanics.MECHANICS if each not in sent for table in each.tables
-    }
-    return {
-        table: columns for table, columns in declared_tables().items()
-        if table not in BOARD_TABLES and table not in left_out
-    }
-
-
-def _report_digests(con: Connection) -> dict[str, dict[str, tuple[int, int]]]:
-    """For each report, each table it has a row in: how many, and the sum of their hashes, which
-    the order of the rows does not move."""
-    found: dict[str, dict[str, tuple[int, int]]] = {}
-    for table, columns in _report_tables(con).items():
-        for code, rows, total in con.execute(
-            f"SELECT report_code, count(*), sum(hash({_names(columns)})::HUGEINT) "
-            f"FROM {table} GROUP BY report_code"
-        ).fetchall():
-            found.setdefault(code, {})[table] = (rows, int(total))
-    return found
-
-
-def _check_tables(con: Connection) -> None:
-    """Refuse a base that lacks a table this code declares. A mechanic's tables are not asked for:
-    a mechanic without them is left out, as one with another version's."""
-    present = {
-        name for (name,) in con.execute(
-            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
-        ).fetchall()
-    }
-    of_mechanics = {table for each in mechanics.MECHANICS for table in each.tables}
-    if lacking := sorted(set(declared_tables()) - of_mechanics - present):
-        raise StoreError(
-            f"The lab's database lacks {', '.join(lacking)}, which this version of wowperf "
-            "declares: `wowperf lab load --all` adds what is missing and fills it, offline"
-        )
-
-
-def held_reports(con: Connection) -> tuple[Shared, ...]:
-    """Every report the base holds a pull of, ours first, as an export would send it. A report
-    with a pull of ours is ours whole: it is our own log."""
-    sent = _sent_mechanics(con)
-    digests = _report_digests(con)
-    reports = []
-    for code, ours, pulls, encounters in con.execute(
-        "SELECT report_code, bool_or(side = 'ours'), count(*), "
-        "list_sort(list_distinct(list(encounter_id))) FROM fights GROUP BY report_code "
-        "ORDER BY 2 DESC, 1"
-    ).fetchall():
-        side: Side = "ours" if ours else "others"
-        made_by = {
-            each.name: each.version for each in sent if set(each.tables) & set(digests[code])
-        }
-        digest = _digest([digests[code], made_by])
-        reports.append(
-            Shared(
-                report_code=code, side=side, digest=digest, folder=f"{side}/{code}/{digest}",
-                pulls=pulls, encounters=tuple(encounters), mechanics=made_by,
-                tables=tuple(sorted(digests[code])),
-            )
-        )
-    return tuple(reports)
-
-
-def held_board(con: Connection) -> SharedBoard | None:
-    """The kill boards' tables as an export would send them, None where they are empty."""
-    held = {}
-    for table in BOARD_TABLES:
-        rows, total = con.execute(
-            f"SELECT count(*), sum(hash({_names(declared_tables()[table])})::HUGEINT) FROM {table}"
-        ).fetchall()[0]
-        if rows:
-            held[table] = (rows, int(total))
-    if not held:
-        return None
-    digest = _digest(held)
-    return SharedBoard(digest=digest, folder=f"board/{digest}", tables=tuple(sorted(held)))
-
-
 def is_link(path: Path) -> bool:
     return path.is_symlink() or path.is_junction()
 
@@ -443,187 +382,58 @@ def clear_sending(sending: Path) -> None:
         ) from refused[0]
 
 
-def _write_files(
-    con: Connection, directory: Path, tables: Iterable[str], report_code: str | None
-) -> dict[str, Path]:
-    """One Parquet file per table, of one report's rows or of every row."""
-    files = {}
-    for table in tables:
-        columns = declared_tables()[table]
-        order = [name for name, _ in columns if name in ("fight_id", "seq")]
-        path = directory / f"{table}.parquet"
-        target = path.as_posix().replace("'", "''")
-        # The report's code is a literal: COPY takes no parameter (DuckDB 2.0.1).
-        kept = "" if report_code is None else (
-            " WHERE report_code = '" + report_code.replace("'", "''") + "'"
-        )
-        con.execute(
-            f"COPY (SELECT {_names(columns)} FROM {table}{kept}"
-            f"{' ORDER BY ' + ', '.join(order) if order else ''}) "
-            f"TO '{target}' (FORMAT parquet, COMPRESSION zstd)"
-        )
-        files[path.name] = path
-    return files
-
-
-def _send(
-    con: Connection, bucket: Bucket, sending: Path, folder: str, tables: Iterable[str],
-    report_code: str | None,
-) -> int:
-    """Send one folder's files, and say how many bytes they are."""
-    sending.mkdir(parents=True, exist_ok=True)
-    with tempfile.TemporaryDirectory(dir=sending) as directory:
-        files = _write_files(con, Path(directory), tables, report_code)
-        size = sum(path.stat().st_size for path in files.values())
-        bucket.send({f"{folder}/{name}": path for name, path in files.items()})
-    return size
-
-
-def export(
-    con: Connection,
-    bucket: Bucket,
-    sending: Path,
-    *,
-    only: Collection[str] = (),
-    ours_only: bool = False,
-    say: Callable[[str], None] = lambda _: None,
-    before_sending: Callable[[Manifest], None] = lambda _: None,
-    taken_back: Callable[[Manifest], None] = lambda _: None,
-) -> tuple[Exported, Manifest]:
-    """Send what the base holds and the bucket does not, or holds with other rows.
-
-    The files are written in `sending`, a folder of the export's own, before they go: it is emptied
-    first, since an export that was killed leaves there what it was sending.
-
-    `only` keeps to the reports it names. `ours_only` sends nothing of other guilds, and takes
-    back what the bucket holds of them, at every schema version. The manifest is written after
-    each report's files, so that a reader never sees a night half sent, and an export stopped
-    partway goes on from there. A report the base does not hold is left in the bucket: another
-    officer may have sent it.
-
-    `before_sending` is given, before the files of a report or of the boards go, all that the
-    bucket's manifest names with them: a report's former rows stay beside the ones about to go,
-    since they are in the bucket until the sweep at the end. `taken_back` is `withdraw`'s.
-
-    With `ours_only`, a schema version whose manifest cannot be read does not keep our reports
-    from being sent, unless it is this one: it is raised once they have gone. Whatever stops the
-    export once the kills are out is raised as `SendingStopped`.
-    """
-    clear_sending(sending)
-    try:
-        _check_tables(con)
-        held = held_reports(con)
-        board = None if ours_only or only else held_board(con)
-    except duckdb.Error as error:
-        raise StoreError(f"The lab's database could not be read: {error}") from error
-    # Neither refusal repeats a code: it may be that of another guild's report.
-    if unknown := len(set(only) - {report.report_code for report in held}):
-        raise StoreError(
-            f"{unknown} of the reports named {'is' if unknown == 1 else 'are'} not in the lab's "
-            "database: nothing was sent"
-        )
-    if ours_only and any(r.side == "others" and r.report_code in only for r in held):
-        raise StoreError(
-            "--ours-only sends nothing of other guilds, and a report named is another guild's: "
-            "nothing was sent"
-        )
-    withdrawn = Withdrawn(0, board=False)
-    left: UnreadableManifest | None = None
-    if ours_only:
-        try:
-            withdrawn = withdraw(bucket, taken_back=taken_back)
-        except UnreadableManifest as error:
-            if SCHEMA_VERSION in error.versions:
-                raise
-            left = error
-    unended = "the export of our reports did not end"
-    try:
-        manifest = read_manifest(bucket, SCHEMA_VERSION) or _nothing(SCHEMA_VERSION)
-    except StoreError as error:
-        if ours_only:
-            raise SendingStopped(str(error), unended, left) from error
-        raise
-    top = version_folder(SCHEMA_VERSION)
-    there = {report.report_code: report.digest for report in manifest.reports}
-    going = [
-        report for report in held
-        if (not only or report.report_code in only)
-        and not (ours_only and report.side == "others")
-        and there.get(report.report_code) != report.digest
-    ]
-    size = 0
-    board_sent = False
-    try:
-        for number, report in enumerate(going, start=1):
-            before_sending(
-                _dated(manifest.model_copy(update={"reports": (*manifest.reports, report)}))
-            )
-            size += _send(
-                con, bucket, sending, f"{top}/{report.folder}", report.tables, report.report_code
-            )
-            kept = [
-                other for other in manifest.reports if other.report_code != report.report_code
-            ]
-            manifest = _write_manifest(
-                bucket, manifest.model_copy(update={"reports": (*kept, report)})
-            )
-            say(f"report {number} of {len(going)} sent")
-        if board is not None and board != manifest.board:
-            naming_it = manifest.model_copy(update={"board": board})
-            before_sending(_dated(naming_it))
-            size += _send(con, bucket, sending, f"{top}/{board.folder}", board.tables, None)
-            manifest = _write_manifest(bucket, naming_it)
-            board_sent = True
-    except (duckdb.Error, StoreError, OSError) as error:
-        local = isinstance(error, duckdb.Error)
-        why = f"Writing the export's files failed: {error}" if local else str(error)
-        if ours_only:
-            raise SendingStopped(why, "our reports were not all sent", left) from error
-        if local:
-            raise StoreError(why) from error
-        raise
-    try:
-        _sweep(bucket, manifest)
-    except StoreError as error:
-        if ours_only:
-            raise SendingStopped(str(error), unended, left) from error
-        raise
-    if left is not None:
-        raise left
-    ours = sum(report.side == "ours" for report in going)
-    return Exported(
-        ours, len(going) - ours, size, withdrawn.kills, board_sent, withdrawn.board
-    ), manifest
-
-
 def read_theirs(bucket: Bucket) -> Theirs:
     """What the bucket holds of other guilds, at every schema version. It changes nothing, and a
     version whose manifest cannot be read keeps none of the others from being told."""
     held: list[Manifest] = []
-    unnamed: list[str] = []
+    lying: list[str] = []
 
     def read(version: int) -> None:
         manifest = read_manifest(bucket, version) or _nothing(version)
         held.append(manifest)
-        unnamed.extend(_unnamed_of_theirs(bucket, manifest))
+        lying.extend(_unnamed_of_theirs(bucket.names(version_folder(version)), manifest))
 
     unreadable: UnreadableManifest | None = None
     try:
         _each_version(bucket, read)
     except UnreadableManifest as error:
         unreadable = error
-    return Theirs(tuple(held), tuple(unnamed), unreadable)
+    return Theirs(tuple(held), tuple(lying), unreadable)
+
+
+def _clear(
+    bucket: Bucket, version: int, change: Callable[[Manifest, list[str]], Manifest | None]
+) -> Manifest:
+    """Change a version's manifest, `change` being given its files too, then remove the files of
+    other guilds that were there before and that it does not name, whatever their age. Whoever is
+    sending finds `cleared` changed, and sends again: what is sent after the files were listed is
+    not touched."""
+    there: list[str] = []
+
+    def clear(manifest: Manifest) -> Manifest | None:
+        there[:] = bucket.names(version_folder(version))
+        changed = change(manifest, there)
+        if changed is None:
+            there.clear()
+            return None
+        return changed.model_copy(update={"cleared": datetime.now(UTC)})
+
+    written = change_manifest(bucket, version, clear)
+    bucket.remove(_unnamed_of_theirs(there, written))
+    return written
 
 
 def finish_withdrawal(bucket: Bucket) -> None:
     """Remove what no manifest names of other guilds, at every schema version: the kills an earlier
     withdrawal had already taken out of the manifest when it was stopped, among them."""
-    _each_version(
-        bucket,
-        lambda version: bucket.remove(
-            _unnamed_of_theirs(bucket, read_manifest(bucket, version) or _nothing(version))
-        ),
-    )
+
+    def finish(version: int) -> None:
+        def change(manifest: Manifest, there: list[str]) -> Manifest | None:
+            return manifest if _unnamed_of_theirs(there, manifest) else None
+
+        _clear(bucket, version, change)
+
+    _each_version(bucket, finish)
 
 
 def withdraw(
@@ -633,10 +443,13 @@ def withdraw(
     taken_back: Callable[[Manifest], None] = lambda _: None,
 ) -> Withdrawn:
     """Take the kills of other guilds out of the bucket, at one boss or at all of them, with the
-    kill boards' tables, at every schema version it holds.
+    kill boards' tables, at every schema version it holds, and write in each version's manifest
+    that they were purged, so that no export brings back what was fetched before. It is written
+    even where there was nothing to take, and at this version even where the bucket holds none of
+    it: another officer may hold such kills.
 
     A report goes whole, a kill of another boss in it included, and so do the boards: an export
-    sends again what the base still holds. The manifest goes first, so that no reader is told of
+    sends again what may still be sent. The manifest goes first, so that no reader is told of
     a file that has gone, and the same call finishes one that was stopped.
 
     No file of ours is removed, named or not: a version may have lost its manifest.
@@ -645,26 +458,30 @@ def withdraw(
     is left: not that of a version which could not be read, nor of one where the withdrawal was
     stopped.
     """
-    former: list[Manifest] = []
+    taken: list[Manifest] = []
 
     def take(version: int) -> None:
-        manifest = read_manifest(bucket, version) or _nothing(version)
-        former.append(manifest)
-        going = manifest.theirs(encounter_id)
-        if going or manifest.board is not None:
-            manifest = _write_manifest(
-                bucket,
-                manifest.model_copy(
-                    update={
-                        "reports": tuple(r for r in manifest.reports if r not in going),
-                        "board": None,
-                    }
-                ),
+        former = _nothing(version)
+
+        def change(manifest: Manifest, _there: list[str]) -> Manifest:
+            nonlocal former
+            former = manifest
+            going = manifest.theirs(encounter_id)
+            others = () if encounter_id is None else tuple(
+                each for each in manifest.withdrawn if each.encounter_id != encounter_id
             )
-        bucket.remove(_unnamed_of_theirs(bucket, manifest))
-        taken_back(manifest)
+            purge = Purged(encounter_id=encounter_id, at=datetime.now(UTC))
+            return manifest.model_copy(update={
+                "reports": tuple(r for r in manifest.reports if r not in going),
+                "board": None,
+                "withdrawn": (*others, purge),
+            })
+
+        written = _clear(bucket, version, change)
+        taken.append(former)
+        taken_back(written)
 
-    _each_version(bucket, take)
+    _each_version(bucket, take, also=SCHEMA_VERSION)
     return Withdrawn(
-        distinct_kills(former, encounter_id), any(each.board is not None for each in former)
+        distinct_kills(taken, encounter_id), any(each.board is not None for each in taken)
     )
````

- [ ] **Step 4: See them pass**

Run: the command of step 2. Expected: `629 passed`, in about a minute and a half on six workers. Then `uv run ruff check .` and `uv run mypy`.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/cli.py src/wowperf/lab/export.py src/wowperf/lab/records.py src/wowperf/lab/share.py tests/e2e/test_lab_bucket_e2e.py tests/lab/test_bases.py tests/lab/test_export.py tests/lab/test_lab_cli.py tests/lab/test_mirror.py tests/lab/test_page_bases.py tests/lab/test_records.py tests/lab/test_share.py
git commit -m "Let several people export the lab's base to one bucket" -m "The officers are to send theirs too. A report never loses what the bucket holds of it, and what was purged stays out until it is fetched again."
```

---

### Task 5: The documents

**Files:**
- Modify: `.claude/rules/lab.md`, `.claude/skills/wcl-api/SKILL.md`, `CLAUDE.md`, `README.md`, `docs/how-it-works.md`

**Interfaces:**
- Consumes: the commands as tasks 3 and 4 left them.
- Produces: nothing code reads.

- [ ] **Step 1: Write them**

````diff
--- a/.claude/rules/lab.md
+++ b/.claude/rules/lab.md
@@ -333,23 +333,41 @@ declares and of the tables and views the base holds, so that a base another code
 
 ## Sharing the base
 
-`lab export` (`share.py`) writes one Parquet file per table and per report to a private Cloudflare R2 bucket
-(`bucket.py`), and a manifest that names every one. A report's folder is named by a digest of its rows, so no file is
-ever changed: rows that differ go in a new folder, the manifest is written after them, and what it no longer names is
-swept at the end, except a report of ours it names nowhere, which a lost manifest may have named and this base lack.
-The files are written in `.sending/`, under `--data-dir`, before they go: an export starts by emptying it, since one
-that was killed leaves a kill's there. The digest is DuckDB's own hash, so another version of DuckDB may send
-everything again. What this machine left in the bucket is recorded beside the base, one file per schema version
-(`records.py`, `shared/v<N>.json`): the record is widened before a file goes and cut down only once the bucket is
-swept, so it may name too much and never too little, wherever an export stopped. An export stops at a record of its own
-version it cannot read, and none is written over. A record does not say which bucket it is of.
+`lab export` (`export.py`) writes one Parquet file per table and per report to a private Cloudflare R2 bucket
+(`bucket.py`), and a manifest (`share.py`) that names every one. Several people may send, at the same time too. The
+manifest is written only over the one that was read (`change_manifest`), and a sender who is refused reads it again and
+decides again. Each sending of a report has a folder of its own, a digest of its rows and a random part, so no file is
+ever changed and nobody's files are another's. The digest is DuckDB's own hash, so another version of DuckDB may send
+everything again.
+
+Where the bucket holds other rows of a report, **its parts** say who has more (`copies.py`): `READ` lists the tables
+whose rows say what was read of a pull, and `SILENT` the others, so a table added to the lab goes in one of the two. A
+night of ours takes the bucket's place only where nothing of it is lost; one that lacks a part leaves the bucket's, and
+where each side has something the other lacks, the bucket's stays and the export says which report to provision. A night
+filed as ours is kept over the same one filed as another guild's, so one filed by mistake as ours leaves the bucket by
+hand alone. The two copies of another guild's report are sent as one, pull by pull, and so are the kill boards.
+
+An export ends by removing the files it sent and did not name, those its own replaced, and any other the manifest does
+not name once it is a day older than it, except a report of ours the manifest names nowhere, which a lost manifest may
+have named. The files are written in `.sending/`, under `--data-dir`, before they go: an export starts by emptying it,
+since one that was killed leaves a kill's there. What this machine left in the bucket is recorded beside the base, one
+file per schema version (`records.py`, `shared/v<N>.json`): the record is widened before a file goes and cut down only
+once the bucket is swept, so it may name too much and never too little, wherever an export stopped. An export stops at
+a record of its own version it cannot read, and none is written over. A record does not say which bucket it is of.
+
+**A purge is remembered** in the manifest, boss by boss or for all, and binds whoever exports, the one who purged
+included: a kill goes again only where every answer the raw store keeps of it was fetched since (`fetched_since`), and
+a boss's boards only where every draw was (`drawn_since`). A purge lists the files, writes the manifest, then removes
+those of other guilds listed that it does not name. A sender who finds the manifest's `withdrawn` or `cleared` changed
+sends its files again under another name, since they may have gone. A new schema version starts with the purges of the
+earlier ones.
 
 An officer's `lab query`, or a page of the lab that reads the shared base, keeps a mirror under `--data-dir`
 (`mirror.py`): it fetches what the manifest names and it lacks, drops what the manifest no longer names, and makes this
 code's views over the files; a question to it is asked inside `reading_mirror`, so that a damaged file is said without
 the report it is of. Each folder fetched is counted on stderr. Where `lab query` is given no `--source` and a local base
-stands beside a mirror, the local base answers, and a line on stderr says so. A mechanic's files another version of it wrote are left out of the mirror; which version read each pull
-is in `mechanic_pulls`, as in the base.
+stands beside a mirror, the local base answers, and a line on stderr says so. A mechanic's files another version of it
+wrote are left out of the mirror; which version read each pull is in `mechanic_pulls`, as in the base.
 
 `lab purge` asks the bucket to remove nothing before what is held here has gone: the store's, the database's, and all
 the mirror under the same `--data-dir` holds of other guilds, whatever the boss, since it refills from the bucket. The
@@ -365,8 +383,12 @@ for (`_echo_staying`): the files a stopped purge had moved aside and those a sto
 any run with `--yes` removes, and, with `--boss`, the kills no file says the boss of, which only a run without it
 removes. Those of `.sending/` go once the base has been opened, since an export that is running holds it.
 
-One person exports at a time: nothing locks the manifest. No test may reach the bucket: `tests/lab/conftest.py`
-keeps the one a `.env` names away from them.
+`--only here` keeps a purge to this machine, and `--only bucket` to the bucket, which goes for everybody who reads it.
+
+A wowperf from before the purges were remembered refuses such a manifest and says to update. No test may reach the
+bucket: `tests/lab/conftest.py` keeps the one a `.env` names away from them. `obstore`'s folder has no write on a
+condition, so the tests that look at files use `tests/lab/folder_bucket.py`, which judges it itself, and
+`tests/lab/test_bucket.py` holds it to what the store in memory does.
 
 ## The commands, in full
 
@@ -385,9 +407,9 @@ keeps the one a `.env` names away from them.
 | `uv run wowperf lab reports <encounter> [--difficulty N] [--count N] [--max-points N] [--ask] [--json] [--reserve F]` | List the public pulls of one boss that no kill board holds, such as a test server's: say the boss's name and its zone's, read from the encounter id, then read the zone's public reports in pages of 20, each with its pulls of the boss, at `--difficulty` alone where one is given, until `--count` reports hold the boss (default 5), the zone has no more, or the next page's estimate would pass `--max-points` (default 40, and at least a page's 20); print one line a pull, newest report first: the report's code, the fight, the day by UTC, the difficulty, the raid's size, a kill or the share of the fight left, and its length, then the `lab provision` command that reads the first kill listed as another guild's; list a night logged twice once, under the first code read; ask for no guild, owner, server or player, and keep nothing on disk, in no cache either; say on stderr how far it read and why it stopped; with `--ask`, read the boss and its zone alone and say what a page costs; with `--json`, print either answer for a script; leaves a share of the hourly budget unspent; a list with no pull exits 1 |
 | `uv run wowperf lab enemies <url> --fight N... [--max-points N] [--reserve F] [--data-dir DIR]` | Fetch, for the pulls named with `--fight`, or the one the URL names, what the raid lab lacks of where their enemies stood and of the buffs on them, then load those pulls again, for `lab query` to read; the pulls must be in the lab already, ours or another guild's, and one that is not, that was fetched before it ended or that is not whole stops the run before any request, with the command that fetches it; say on stderr what it should cost before anything is fetched, about a point for the buffs of a pull and 1.1 a page for the places of one fetched without them; leaves a share of the hourly budget unspent, and under `--max-points` leaves out each pull whose estimate does not fit in what is left, and stops before a request that might not; a pull that lacks nothing costs nothing and is loaded again |
 | `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--source local\|bucket] [--data-dir DIR]` | Ask the raid lab's database one question, a single `SELECT` or `WITH` given as the argument or in `--file`, and print its answer as CSV on stdout, NULL written `NULL`, cut at `--limit` rows (default 200) with a line on stderr saying so; or write the whole of it to `--out`, as CSV, JSON or Parquet by the file's extension, and print how many rows and which columns; or, with `--schema`, print every table, every view and every function with its columns, their types and what each view and function answers; anything but one statement that reads is refused before the database is opened; it waits up to a minute for a load to let go of the file, and changes nothing; a figure read this way is exploratory; `--source bucket`, the default where there is no local database and a bucket is named, reads the one `lab export` shared, from a mirror under `--data-dir` it brings up to date first, counting on stderr each folder it fetches, or as it stands where the bucket does not answer, which it says; without `--source`, where both a local database and a mirror are there, a line on stderr says that the local one answered; offline but for that, spends nothing |
-| `uv run wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]` | Send the raid lab's database to the private bucket named by the four `WOWPERF_R2_` settings of the environment or `.env`, for the raid's officers to read with `lab query` and the lab's pages: every report, ours and the kills of other guilds too, whose rows the bucket lacks or holds otherwise, and the kill boards' tables, or the reports `--report` names alone; `--ours-only` sends nothing of other guilds and takes back what the bucket holds of them, and where an older schema version there cannot be read it does the rest, says so and exits 1; nothing is sent twice, and a run stopped partway goes on from there; run it once the raid is over, since it holds the database open for its whole length, and a `lab load` or a page waits for it a minute at most, then fails, where `lab follow` says so and tries again; prints how many reports and bytes went and the schema versions the bucket holds, an older one staying until it is removed by hand; names no report of another guild; spends no quota |
+| `uv run wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]` | Send the raid lab's database to the private bucket named by the four `WOWPERF_R2_` settings of the environment or `.env`, for the raid's officers to read with `lab query` and the lab's pages: every report, ours and the kills of other guilds too, whose rows the bucket lacks or holds otherwise, and the kill boards' tables, or the reports `--report` names alone; `--ours-only` sends nothing of other guilds and leaves what the bucket holds of them; others may be sending at the same time, and a report never loses what the bucket holds of it: say how many were left alone because the bucket has more of them, and each night of ours where each side has something the other lacks, with the `lab provision` to run; the kills a purge took out of the bucket stay out until they are fetched again, and it says how many, of which boss, since when, and how to remove them here; nothing is sent twice, and a run stopped partway goes on from there; run it once the raid is over, since it holds the database open for its whole length, and a `lab load` or a page waits for it a minute at most, then fails, where `lab follow` says so and tries again; prints how many reports and bytes went and the schema versions the bucket holds, an older one staying until it is removed by hand; names no report of another guild; spends no quota |
 | `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Put under gzip the streams of the raid lab's raw store the lab keeps compressed (`COMPRESSED`, `raw_store.py`) and that are still there as plain JSON, ours and the other guilds': each file's own bytes, the plain one removed only once its compressed copy is on the disk and gives them back, so that a run stopped partway is finished by another; a plain file with an answer its compressed one lacks is left beside it and named, and the command exits 1; the lab reads either file, so nothing is loaded again, but a version of wowperf without this command sees none of these streams once compressed, and would fetch those pulls again, whether this command wrote them or `lab provision`, `lab follow` or `lab references` did, which write them compressed from the first; without `--yes` it only counts; run it while no other lab command is running; offline, spends nothing |
-| `uv run wowperf lab purge [--boss ID] [--only here\|bucket] [--yes] [--data-dir DIR]` | Remove what the raid lab holds of other guilds, at one boss or at every one: their kills, the draws of the kill boards and every row made from either, then write the database afresh so that it gives its space back; our nights, the notes, the plans and the pages already written stay; then take the same kills, with every kill board's tables, back from the bucket where one is named, or say how many this machine's records say are left there; with `--only here` leave the bucket as it is, and with `--only bucket` this machine; the mirror of the shared base under `--data-dir` loses all it holds of other guilds, whatever the boss, and what an export that was stopped had written before sending it goes too; a bucket that does not answer, refuses or is wrongly set stops nothing here, and the command then says that the bucket may still hold them and exits 1, as it does once the rest is done where a schema version there cannot be read, and the same command finishes it; without `--yes` it only counts what would go, there too; for good, since a kill fetched again spends quota, and a night's or a raider's note that quotes the kills is then refused; offline but for the bucket, spends nothing |
+| `uv run wowperf lab purge [--boss ID] [--only here\|bucket] [--yes] [--data-dir DIR]` | Remove what the raid lab holds of other guilds, at one boss or at every one: their kills, the draws of the kill boards and every row made from either, then write the database afresh so that it gives its space back; our nights, the notes, the plans and the pages already written stay; then take the same kills, with every kill board's tables, back from the bucket where one is named, for everybody who reads it, and write there that they were purged, so that no export brings back what was fetched before, or say how many this machine's records say are left there; with `--only here` leave the bucket as it is, and with `--only bucket` this machine; the mirror of the shared base under `--data-dir` loses all it holds of other guilds, whatever the boss, and what an export that was stopped had written before sending it goes too; a bucket that does not answer, refuses or is wrongly set stops nothing here, and the command then says that the bucket may still hold them and exits 1, as it does once the rest is done where a schema version there cannot be read, and the same command finishes it; without `--yes` it only counts what would go, there too; for good, since a kill fetched again spends quota, and a night's or a raider's note that quotes the kills is then refused; offline but for the bucket, spends nothing |
 
 The raid lab's `lab provision`, `lab follow`, `lab load`, `lab enemies`,
 `lab night`, `lab plan` and `lab strat` also take a report URL or a bare report code; `lab boss`, `lab references` and
````

````diff
--- a/.claude/skills/wcl-api/SKILL.md
+++ b/.claude/skills/wcl-api/SKILL.md
@@ -211,9 +211,10 @@ cached only as long as it stays useful locally.
 raid nights and a sample of other guilds' kills in a local store, by the repository owner's decision
 of 2026-12-19. `wowperf lab purge` removes what is other guilds' from it
 (`docs/plans/2026-12-19-raid-lab-design.md` §7.6). By their decision of 2026-12-28 `wowperf lab export`
-shares them with the raid's officers alone, in a private bucket; `--ours-only` takes them back from
-it, and so does the purge (`docs/plans/2026-12-28-lab-shared-base-design.md` §6). §2c binds both: one
-API client, never several credentials.
+shares them with the raid's officers alone, in a private bucket, and the purge takes them back from
+it (`docs/plans/2026-12-28-lab-shared-base-design.md` §6). By that of 2026-12-30 the officers may send
+theirs there too (`docs/plans/2026-12-30-lab-several-exporters-design.md`). §2c binds both: each person
+fetches with one API client, their own, never several credentials.
 
 ## Corrections to widespread errors
 
````

````diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -92,7 +92,7 @@ table says otherwise:
 
 | Invariant | Core | Lab |
 | --- | --- | --- |
-| No corpus of other players' logs | yes | no: a local store with a purge, by the repository owner's decision of 2026-12-19, shared with the raid's officers alone through a private bucket the purge reaches, by theirs of 2026-12-28. RPGLogs §2c still binds both: one API client, never several credentials |
+| No corpus of other players' logs | yes | no: a local store with a purge, by the repository owner's decision of 2026-12-19, shared with the raid's officers alone through a private bucket the purge reaches, by theirs of 2026-12-28, which officers may send to, by theirs of 2026-12-30. RPGLogs §2c still binds both: one API client a person |
 | Page language | English | French |
 | Boss knowledge | none | in the component's own data files, one per boss, under `data/lab/bosses/` |
 | A figure comes from tested code | always | always, or the figure carries the badge `exploratory` |
@@ -154,7 +154,7 @@ What each part of the lab reads and decides, and each of its commands in full, i
 | `uv run wowperf lab reports <encounter> [--difficulty N] [--count N] [--max-points N] [--ask] [--json] [--reserve F]` | List a boss's public pulls from its zone's reports, as on the test server, with no kill board; spends quota |
 | `uv run wowperf lab enemies <url> --fight N... [--max-points N] [--reserve F] [--data-dir DIR]` | Fetch where the enemies of pulls already here stood, and their buffs, for `lab query`; spends quota |
 | `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--source local\|bucket] [--data-dir DIR]` | Ask the lab's base one `SELECT`, read-only, and print or write the answer |
-| `uv run wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]` | Send what changed in the lab's base, other guilds' kills included, to the private bucket the officers read; `--ours-only` takes theirs back from it |
+| `uv run wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]` | Send what changed in the lab's base, other guilds' kills included, to the private bucket the officers read; `--ours-only` sends none of theirs |
 | `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Gzip the raw store's large streams still in plain JSON; only counts without `--yes` |
 | `uv run wowperf lab purge [--boss ID] [--only here\|bucket] [--yes] [--data-dir DIR]` | Remove what the lab holds of other guilds, at one boss or at every one, then in the shared bucket too, for everybody; without `--yes` it only counts; for good |
 
````

````diff
--- a/README.md
+++ b/README.md
@@ -200,7 +200,8 @@ of the two, the shared one with `--source bucket`, or with no `--source` where t
 database: once an officer has a database of their own, it answers in the place of the shared one,
 and a line says so. Run `lab export` once the raid is over: it holds the database open for its whole
 length, and a load or a page waits for it a minute at most, then fails; `lab follow` says so and
-tries again.
+tries again. Several people may send, each with a token that writes, at the same time too: a report
+never loses what the bucket holds of it, and each says what it left alone and why.
 
 A night page says what killed and how fast, whether the raid is hit too often or does not survive
 the hit, who had a defensive up at each blow that strikes half the raid, and what the raid's
@@ -217,11 +218,12 @@ One invariant differs here, on purpose. The rest of the tool fetches a reference
 comparison and never keeps a collection of other players' logs. The lab does keep other guilds'
 kills, in a local store, by the repository owner's decision of 2026-12-19, and `lab purge` removes
 them from it. By their decision of 2026-12-28 `lab export` shares them with the raid's officers
-alone, in the private bucket, and `lab export --ours-only` takes them back from there. One API client
-still serves everything.
+alone, in the private bucket, and by that of 2026-12-30 the officers may send theirs too; `lab purge`
+takes them back from there. Each person has one API client, their own.
 
-`lab purge` takes them back from the bucket too, after it has removed them from the store and the
-database. Where the bucket does not answer or refuses, it says that they may still be there and
+`lab purge` takes them back from the bucket too, for everybody who reads it, after it has removed
+them from the store and the database; `--only here` leaves the bucket alone, and `--only bucket`
+this machine. The bucket remembers a purge, and a kill fetched before it is not sent again. Where the bucket does not answer or refuses, it says that they may still be there and
 exits 1, and the same command finishes it. Where no bucket is named, it says what this machine
 recorded sending there. What an export that was killed had written under `--data-dir` and not sent
 goes with any `lab purge --yes`, or with the next export. The copy of the shared base that
````

````diff
--- a/docs/how-it-works.md
+++ b/docs/how-it-works.md
@@ -424,7 +424,8 @@ src/wowperf/
     ├── store.py           the DuckDB schema, and the loader that fills it from the raw store — `lab load`
     ├── views.py           the stored judgements counted and joined, never re-judged
     ├── query.py           one read-only question to the database, and what it holds — `lab query`
-    ├── bucket.py · share.py · mirror.py    the database shared as files, and an officer's copy of them — `lab export`
+    ├── bucket.py · share.py · mirror.py    the database shared as files, and an officer's copy of them
+    ├── export.py · copies.py    sends what the bucket lacks, beside others who send — `lab export`
     ├── records.py         what this machine sent to the bucket, one file per schema version
     ├── night.py · boss.py · player.py · plan.py · compress.py · purge.py    the command each is named after
     ├── *_rows.py          what one block of a page reads from the database
````

- [ ] **Step 2: Check them**

Run: `uv run pytest -q tests/test_claude_md.py tests/test_skills.py`
Expected: `109 passed`.

- [ ] **Step 3: Run the whole suite**

Run: `uv run pytest -q -n auto --dist worksteal`
Expected: `9846 passed`, about three minutes in three parts of four workers each (`--part 1/3`, and so on). The number moves with what `main` gained meanwhile; no failure does not.

- [ ] **Step 4: Commit**

```bash
git add .claude/rules/lab.md .claude/skills/wcl-api/SKILL.md CLAUDE.md README.md docs/how-it-works.md
git commit -m "Say that several people send to the lab's bucket" -m "The rule said that one person exports at a time."
```

---

### Task 6: The real base, the real bucket, and the end of the plan

Each of the first three steps is run **on the owner's word**, asked for by itself. The first two change nothing of theirs.

**Files:**
- Modify: `docs/plans/2026-12-30-lab-several-exporters-design.md`, `docs/plans/2026-12-28-lab-shared-base-design.md`, `docs/plans/README.md`
- Delete: this plan

- [ ] **Step 1: Rehearse the first export on the real base**

Save this outside the repository and run it from its root, with the lab's folder and an empty one of your own: `uv run python rehearse.py <lab-data> <empty folder>`. It reads the base and the mirror, writes in the second folder alone, and prints counts, never a report's code. The mirror has to be up to date: any `lab query --source bucket` brings it there.

````python
"""What the first export would do to the bucket, read from the mirror. It writes only in the folder given."""
import collections, pathlib, sys, time
from obstore.store import LocalStore
sys.path.insert(0, ".")
from tests.lab.folder_bucket import FolderBucket
from wowperf.lab import export as ex
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import open_reading
from wowperf.lab.share import read_manifest
lab, tmp = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
class Rehearsal(FolderBucket):
    memory = {}; sent = 0; fetched = 0; gone = []
    def read(self, name): return self.memory[name] if name in self.memory else super().read(name)
    def read_tagged(self, name):
        return (self.memory[name], "m") if name in self.memory else super().read_tagged(name)
    def write_over(self, name, content, tag): self.memory[name] = content; return True
    def write(self, *a): raise SystemExit("no write")
    def send(self, files): self.sent += len(files)
    def fetch(self, files): self.fetched += len(files); super().fetch(files)
    def remove(self, names): self.gone += names
bucket = Rehearsal(LocalStore(str(lab / "mirror")))
before = read_manifest(bucket, 11)
t = time.time(); con = open_reading(lab / "lab.duckdb")
done, after = ex.export(con, bucket, tmp / ".sending", RawStore(lab / "raw"))
con.close()
b = {r.report_code: r for r in before.reports}; a = {r.report_code: r for r in after.reports}
print(f"{time.time()-t:.1f} s", done._replace(split=len(done.split), lying=len(done.lying)))
print("bucket had", len(b), collections.Counter(r.side for r in b.values()), "now", len(a), collections.Counter(r.side for r in a.values()))
print("same", sum(a[c] == r for c, r in b.items()), "new", collections.Counter(r.side for c, r in a.items() if c not in b), "replaced", [(b[c].side, b[c].pulls, r.pulls) for c, r in a.items() if c in b and b[c] != r])
print("board same", before.board == after.board, "files sent", bucket.sent, "fetched", bucket.fetched, "would remove", len(bucket.gone))
````

On 2026-12-30 it said: 168 reports in the bucket, 176 after; 167 the same, 8 new, one of another guild from 1 pull to 3; none split, none fuller, the boards the same; 217 files of 16.2 MB to send. A night of ours that is replaced, split or left out is a question for the owner before anything is sent.

- [ ] **Step 2: Run the live test, in the test bucket**

It needs an empty bucket of its own, named by `WOWPERF_E2E_R2_BUCKET`, and refuses the one the officers read.

Run: `uv run pytest -m e2e tests/e2e/test_lab_bucket_e2e.py`
Expected: `2 passed`. One of them, new, writes a manifest twice from nothing, over the right tag, over an old one, and over one that has gone: Cloudflare's page gives no status for the last. If that one is not refused as a False, `write_over` has to learn the status it was given, with a case in `tests/lab/test_bucket.py`.

- [ ] **Step 3: Before the first real export**

Everybody who reads or sends updates `wowperf` first: an older one refuses the new manifest and says to update. Then `uv run wowperf lab export`, by the owner, and set what it prints beside step 1. Only after that does an officer get a token that writes, which the owner makes themself.

- [ ] **Step 4: Close the plan**

Move what the build settled against the design into the design, under "What its plans settled", with the figures of steps 1 to 3. Set the two designs' status, and their rows in `docs/plans/README.md`, to built, by the number of the pull request. Have whatever names this plan name the pull request instead, and delete it.

Run: `uv run python -m tests.design_index docs/plans`, which prints nothing when the index is right.

- [ ] **Step 5: Commit**

```bash
git add docs/plans/README.md docs/plans/2026-12-30-lab-several-exporters-design.md docs/plans/2026-12-28-lab-shared-base-design.md
git rm docs/plans/2026-12-30-lab-several-exporters-plan.md
git commit -m "Close the plan of the export several people can run" -m "It is built, and the design holds what the build settled."
```
